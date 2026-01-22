import asyncio
import logging
from typing import List, Dict, Optional, Tuple
from datetime import datetime, timedelta

import firebase_admin
from firebase_admin import credentials, firestore
from google.cloud.firestore_v1.base_query import FieldFilter

logger = logging.getLogger(__name__)

class FirebaseDB:
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not hasattr(self, 'initialized'):
            self.initialized = True
            self.db = None
            self._initialize_firebase()
    
    def _initialize_firebase(self):
        """Инициализация Firebase"""
        try:
            cred = credentials.Certificate("serviceAccountKey.json")
            firebase_admin.initialize_app(cred)
            self.db = firestore.client()
            logger.info("✅ Firebase успешно инициализирован")
        except Exception as e:
            logger.error(f"❌ Ошибка инициализации Firebase: {e}")
            raise
    
    async def get_user_by_telegram_id(self, telegram_id: int) -> Optional[Dict]:
        """Получить данные пользователя по telegram_id"""
        try:
            players_ref = self.db.collection("players")
            query_ref = players_ref.where(
                filter=FieldFilter("telegram_id", "==", str(telegram_id))
            )
            docs = query_ref.stream()
            
            for doc in docs:
                data = doc.to_dict()
                data["id"] = doc.id
                return data
            
            return None
        except Exception as e:
            logger.error(f"Ошибка получения пользователя: {e}")
            return None
    
    async def create_user(self, telegram_id: int, username: str) -> bool:
        """Создать нового пользователя"""
        try:
            user_data = {
                "telegram_id": str(telegram_id),
                "username": username,
                "first_seen": firestore.SERVER_TIMESTAMP,
                "last_update": firestore.SERVER_TIMESTAMP,
                "totalBeans": 0,
                "dragonLevel": 1,
                "totalCoffeeMade": 0,
                "dracoinsEarnedTotal": 0,
                "playTime": 0,
                "beans": 0,
                "totalClicks": 0,
                "upgradesBought": 0,
                "maxBeans": 0,
                "newYearBonus": 1.0
            }
            
            # Проверяем, нет ли уже пользователя
            existing_user = await self.get_user_by_telegram_id(telegram_id)
            if existing_user:
                logger.info(f"Пользователь {telegram_id} уже существует")
                return True
            
            # Создаем нового пользователя
            players_ref = self.db.collection("players")
            doc_ref = players_ref.document()
            doc_ref.set(user_data)
            
            logger.info(f"✅ Создан новый пользователь: {telegram_id}")
            return True
            
        except Exception as e:
            logger.error(f"Ошибка создания пользователя: {e}")
            return False
    
    async def update_user_game_data(self, telegram_id: int, game_data: Dict) -> bool:
        """Обновить игровые данные пользователя"""
        try:
            user_data = await self.get_user_by_telegram_id(telegram_id)
            if not user_data:
                logger.warning(f"Пользователь {telegram_id} не найден")
                return False
            
            user_ref = self.db.collection("players").document(user_data["id"])
            
            # Подготавливаем данные для обновления
            update_data = {
                "last_update": firestore.SERVER_TIMESTAMP,
                **game_data
            }
            
            user_ref.update(update_data)
            
            # Также обновляем лидерборд
            await self.update_leaderboard(telegram_id, user_data.get("username", "Игрок"), game_data)
            
            logger.info(f"✅ Обновлены данные пользователя {telegram_id}")
            return True
            
        except Exception as e:
            logger.error(f"Ошибка обновления данных: {e}")
            return False
    
    async def update_leaderboard(self, telegram_id: int, username: str, game_data: Dict) -> bool:
        """Обновить запись в лидерборде"""
        try:
            leaderboard_ref = self.db.collection("leaderboard")
            user_ref = leaderboard_ref.document(str(telegram_id))
            
            leaderboard_data = {
                "telegram_id": str(telegram_id),
                "username": username,
                "score": game_data.get("totalBeans", 0),
                "dragonLevel": game_data.get("dragonLevel", 1),
                "totalCoffeeMade": game_data.get("totalCoffeeMade", 0),
                "dracoinsEarnedTotal": game_data.get("dracoinsEarnedTotal", 0),
                "playTime": game_data.get("playTime", 0),
                "last_update": firestore.SERVER_TIMESTAMP
            }
            
            user_ref.set(leaderboard_data, merge=True)
            return True
            
        except Exception as e:
            logger.error(f"Ошибка обновления лидерборда: {e}")
            return False
    
    async def get_user_stats(self, telegram_id: int) -> Optional[Dict]:
        """Получить статистику пользователя"""
        try:
            user_data = await self.get_user_by_telegram_id(telegram_id)
            if not user_data:
                return None
            
            # Получаем позицию в рейтинге
            rank = await self.get_user_rank(telegram_id, user_data.get("totalBeans", 0))
            
            stats = {
                "username": user_data.get("username", "Игрок"),
                "totalBeans": user_data.get("totalBeans", 0),
                "dragonLevel": user_data.get("dragonLevel", 1),
                "totalCoffeeMade": user_data.get("totalCoffeeMade", 0),
                "dracoinsEarnedTotal": user_data.get("dracoinsEarnedTotal", 0),
                "playTime": user_data.get("playTime", 0),
                "beans": user_data.get("beans", 0),
                "totalClicks": user_data.get("totalClicks", 0),
                "upgradesBought": user_data.get("upgradesBought", 0),
                "maxBeans": user_data.get("maxBeans", 0),
                "newYearBonus": user_data.get("newYearBonus", 1.0),
                "rank": rank,
                "last_update": user_data.get("last_update")
            }
            
            return stats
            
        except Exception as e:
            logger.error(f"Ошибка получения статистики: {e}")
            return None
    
    async def get_user_rank(self, telegram_id: int, user_score: int) -> int:
        """Получить позицию пользователя в рейтинге"""
        try:
            leaderboard_ref = self.db.collection("leaderboard")
            
            # Считаем количество игроков с большим score
            query_ref = leaderboard_ref.where(
                filter=FieldFilter("score", ">", user_score)
            )
            docs = query_ref.stream()
            
            count = sum(1 for _ in docs)
            return count + 1  # Ранг = количество игроков выше + 1
            
        except Exception as e:
            logger.error(f"Ошибка получения ранга: {e}")
            return 0
    
    async def get_leaderboard(self, period: str = "global", limit: int = 10, offset: int = 0) -> Tuple[List[Dict], int]:
        """
        Получить лидерборд
        
        period: "global", "weekly", "monthly"
        limit: количество записей
        offset: смещение для пагинации
        """
        try:
            leaderboard_ref = self.db.collection("leaderboard")
            query_ref = leaderboard_ref.order_by("score", direction=firestore.Query.DESCENDING)
            
            # Применяем фильтр по периоду
            if period != "global":
                days = 30 if period == "monthly" else 7
                start_date = datetime.now() - timedelta(days=days)
                query_ref = query_ref.where("last_update", ">=", start_date)
            
            # Получаем общее количество
            total_docs = query_ref.stream()
            total_count = sum(1 for _ in total_docs)
            
            # Получаем данные с пагинацией
            query_ref = query_ref.limit(limit).offset(offset)
            docs = query_ref.stream()
            
            leaderboard = []
            rank = offset + 1
            
            for doc in docs:
                data = doc.to_dict()
                data["rank"] = rank
                leaderboard.append(data)
                rank += 1
            
            return leaderboard, total_count
            
        except Exception as e:
            logger.error(f"Ошибка получения лидерборда: {e}")
            return [], 0
    
    async def get_top_players(self, period: str = "global", limit: int = 10) -> List[Dict]:
        """Получить топ игроков (упрощенная версия)"""
        try:
            leaderboard, _ = await self.get_leaderboard(period, limit, 0)
            return leaderboard
        except Exception as e:
            logger.error(f"Ошибка получения топ игроков: {e}")
            return []
    
    async def search_user(self, username: str, limit: int = 10) -> List[Dict]:
        """Поиск пользователя по имени"""
        try:
            leaderboard_ref = self.db.collection("leaderboard")
            
            # Поиск по username (регистронезависимый)
            query_ref = leaderboard_ref.order_by("username")
            docs = query_ref.stream()
            
            results = []
            username_lower = username.lower()
            
            for doc in docs:
                data = doc.to_dict()
                if username_lower in data.get("username", "").lower():
                    results.append(data)
                    if len(results) >= limit:
                        break
            
            return results
            
        except Exception as e:
            logger.error(f"Ошибка поиска пользователя: {e}")
            return []