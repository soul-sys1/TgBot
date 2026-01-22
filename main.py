import asyncio
import logging
from datetime import datetime, timedelta
from typing import Optional

from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command, CommandStart
from aiogram.types import Message, CallbackQuery
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties

from config import Config
from database import FirebaseDB
from keyboards import Keyboards, format_number

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("bot.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Инициализация
bot = Bot(token=Config.BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()
db = FirebaseDB()

# ---------- ФОРМАТТЕРЫ ----------
def format_time(seconds: int) -> str:
    """Форматирование времени"""
    hours, remainder = divmod(seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    
    if hours > 0:
        return f"{hours}ч {minutes}м"
    elif minutes > 0:
        return f"{minutes}м {seconds}с"
    else:
        return f"{seconds}с"

def format_stats(stats: dict) -> str:
    """Форматирование статистики"""
    if not stats:
        return "❌ Статистика не найдена. Сначала поиграйте в игре!"
    
    text = f"👤 <b>СТАТИСТИКА ИГРОКА</b>\n"
    text += f"└ <code>@{stats['username']}</code>\n\n"
    
    text += f"🐉 <b>Уровень дракона:</b> {stats['dragonLevel']}\n"
    text += f"🌱 <b>Всего зёрен:</b> {format_number(stats['totalBeans'])}\n"
    text += f"💰 <b>Текущие зёрна:</b> {format_number(stats['beans'])}\n"
    text += f"☕ <b>Приготовлено кофе:</b> {format_number(stats['totalCoffeeMade'])}\n"
    text += f"🪙 <b>Заработано Dracoin:</b> {format_number(stats['dracoinsEarnedTotal'])}\n"
    text += f"🖱️ <b>Всего кликов:</b> {format_number(stats['totalClicks'])}\n"
    text += f"🛠️ <b>Куплено улучшений:</b> {stats['upgradesBought']}\n"
    text += f"📈 <b>Максимум зёрен:</b> {format_number(stats['maxBeans'])}\n"
    text += f"🎁 <b>Новогодний бонус:</b> x{stats['newYearBonus']:.1f}\n"
    text += f"⏱️ <b>Время игры:</b> {format_time(stats['playTime'])}\n\n"
    
    if stats['rank'] > 0:
        text += f"🏆 <b>Глобальный рейтинг:</b> #{stats['rank']}"
    else:
        text += f"🏆 <b>Глобальный рейтинг:</b> не определен"
    
    # Добавляем время последнего обновления
    if stats.get('last_update'):
        if isinstance(stats['last_update'], datetime):
            last_update = stats['last_update']
        else:
            # Если это timestamp из Firestore
            last_update = stats['last_update']
        text += f"\n\n🕒 <i>Обновлено: {last_update.strftime('%d.%m.%Y %H:%M')}</i>"
    
    return text

def format_leaderboard(players: list, page: int, total_pages: int, period: str, user_rank: Optional[int] = None) -> str:
    """Форматирование лидерборда"""
    period_names = {
        "global": "🌍 Глобальный рейтинг",
        "weekly": "📆 Рейтинг за неделю",
        "monthly": "📅 Рейтинг за месяц"
    }
    
    period_name = period_names.get(period, "Рейтинг")
    
    text = f"<b>{period_name}</b>\n"
    text += f"Страница {page + 1}/{total_pages}\n\n"
    
    medals = ["🥇", "🥈", "🥉"]
    
    for i, player in enumerate(players):
        rank = player.get("rank", i + 1)
        username = player.get("username", "Игрок")
        score = player.get("score", 0)
        level = player.get("dragonLevel", 1)
        
        medal = medals[rank - 1] if rank <= 3 else f"{rank}."
        
        text += f"{medal} <b>{username}</b>\n"
        text += f"   └ Ур. {level} | 🌱 {format_number(score)}\n"
    
    if user_rank and user_rank > 10:
        text += f"\n...\n"
        text += f"👤 <b>Ваша позиция:</b> #{user_rank}"
    
    return text

# ---------- ОБРАБОТЧИКИ КОМАНД ----------
@dp.message(CommandStart())
async def cmd_start(message: Message):
    """Обработка команды /start"""
    user_id = message.from_user.id
    username = message.from_user.username or message.from_user.first_name
    
    logger.info(f"Новый пользователь: {user_id} ({username})")
    
    # Создаем или обновляем пользователя
    await db.create_user(user_id, username)
    
    # Приветственное сообщение
    welcome_text = (
        "🐉 <b>Добро пожаловать в Новогодний Кофейный Кликер!</b>\n\n"
        "Кликай на дракона, собирай кофейные зёрна и становись лучшим!\n\n"
        "📊 <i>В этом боте ты можешь:</i>\n"
        "• Смотреть свою статистику\n"
        "• Сравнивать результаты с другими\n"
        "• Переходить прямо в игру\n\n"
        "🎮 <b>Начни играть прямо сейчас!</b>"
    )
    
    await message.answer(
        welcome_text,
        reply_markup=Keyboards.main_menu(),
        parse_mode=ParseMode.HTML
    )

@dp.message(Command("stats"))
async def cmd_stats(message: Message):
    """Команда /stats"""
    user_id = message.from_user.id
    
    # Получаем статистику
    stats = await db.get_user_stats(user_id)
    
    if stats:
        await message.answer(
            format_stats(stats),
            reply_markup=Keyboards.refresh_button("stats"),
            parse_mode=ParseMode.HTML
        )
    else:
        await message.answer(
            "❌ Статистика не найдена. Сначала поиграйте в игре!\n\n"
            "Нажмите кнопку ниже, чтобы начать играть:",
            reply_markup=Keyboards.main_menu()
        )

@dp.message(Command("top"))
async def cmd_top(message: Message):
    """Команда /top"""
    await message.answer(
        "🏆 <b>Выберите тип рейтинга:</b>",
        reply_markup=Keyboards.top_menu(),
        parse_mode=ParseMode.HTML
    )

@dp.message(Command("help"))
async def cmd_help(message: Message):
    """Команда /help"""
    help_text = (
        "🐉 <b>Помощь по боту Новогодний Кофейный Кликер</b>\n\n"
        
        "📋 <b>Основные команды:</b>\n"
        "/start - Главное меню\n"
        "/stats - Ваша статистика\n"
        "/top - Топ игроков\n"
        "/help - Эта справка\n\n"
        
        "🎮 <b>Как начать играть:</b>\n"
        "1. Нажмите кнопку «ПЕРЕЙТИ К ИГРЕ»\n"
        "2. Игра откроется прямо в Telegram\n"
        "3. Кликайте на дракона и собирайте зёрна\n"
        "4. Ваша статистика автоматически сохраняется\n\n"
        
        "📊 <b>Статистика:</b>\n"
        "• Все собранные зёрна\n"
        "• Уровень дракона\n"
        "• Приготовленные напитки\n"
        "• Заработанные Dracoin\n"
        "• Рейтинг среди всех игроков\n\n"
        
        "🏆 <b>Рейтинги:</b>\n"
        "• Глобальный - все игроки\n"
        "• За месяц - активность за 30 дней\n"
        "• За неделю - активность за 7 дней\n\n"
        
        "❓ <b>Проблемы:</b>\n"
        "Если игра не загружается, откройте её в браузере:\n"
        f"<code>{Config.GAME_URL}</code>"
    )
    
    await message.answer(
        help_text,
        reply_markup=Keyboards.back_button("main"),
        parse_mode=ParseMode.HTML,
        disable_web_page_preview=True
    )

# ---------- ОБРАБОТЧИКИ CALLBACK-КНОПОК ----------
@dp.callback_query(F.data == "stats")
async def callback_stats(callback: CallbackQuery):
    """Кнопка МОЯ СТАТИСТИКА"""
    user_id = callback.from_user.id
    
    stats = await db.get_user_stats(user_id)
    
    if stats:
        await callback.message.edit_text(
            format_stats(stats),
            reply_markup=Keyboards.refresh_button("stats"),
            parse_mode=ParseMode.HTML
        )
    else:
        await callback.answer("❌ Статистика не найдена", show_alert=True)
    
    await callback.answer()

@dp.callback_query(F.data == "top_menu")
async def callback_top_menu(callback: CallbackQuery):
    """Кнопка ТОП ИГРОКОВ - меню выбора"""
    await callback.message.edit_text(
        "🏆 <b>Выберите тип рейтинга:</b>",
        reply_markup=Keyboards.top_menu(),
        parse_mode=ParseMode.HTML
    )
    await callback.answer()

@dp.callback_query(F.data.startswith("top_"))
async def callback_top(callback: CallbackQuery):
    """Обработка всех топов"""
    data = callback.data
    
    # Определяем период и страницу
    if data.startswith("top_global"):
        period = "global"
        page = int(data.split("_")[2]) if len(data.split("_")) > 2 else 0
    elif data.startswith("top_monthly"):
        period = "monthly"
        page = int(data.split("_")[2]) if len(data.split("_")) > 2 else 0
    elif data.startswith("top_weekly"):
        period = "weekly"
        page = int(data.split("_")[2]) if len(data.split("_")) > 2 else 0
    else:
        await callback.answer("❌ Неизвестный тип рейтинга")
        return
    
    # Получаем данные
    limit = Config.LEADERBOARD_PER_PAGE
    offset = page * limit
    
    leaderboard, total_count = await db.get_leaderboard(period, limit, offset)
    total_pages = (total_count + limit - 1) // limit
    
    # Получаем позицию пользователя
    user_stats = await db.get_user_stats(callback.from_user.id)
    user_rank = user_stats.get("rank") if user_stats else None
    
    if not leaderboard:
        await callback.message.edit_text(
            "📭 Пока нет данных для этого рейтинга",
            reply_markup=Keyboards.back_button("top_menu")
        )
        await callback.answer()
        return
    
    await callback.message.edit_text(
        format_leaderboard(leaderboard, page, total_pages, period, user_rank),
        reply_markup=Keyboards.leaderboard_pagination(page, total_pages, period),
        parse_mode=ParseMode.HTML
    )
    await callback.answer()

@dp.callback_query(F.data == "my_position")
async def callback_my_position(callback: CallbackQuery):
    """Кнопка МОЯ ПОЗИЦИЯ"""
    user_id = callback.from_user.id
    
    stats = await db.get_user_stats(user_id)
    
    if not stats or stats.get("rank", 0) == 0:
        await callback.answer("❌ Вы еще не в рейтинге", show_alert=True)
        return
    
    # Получаем окружение пользователя в рейтинге
    user_rank = stats["rank"]
    limit = 5  # Показываем 2 выше и 2 ниже
    
    # Вычисляем страницу
    page = (user_rank - 1) // Config.LEADERBOARD_PER_PAGE
    offset = page * Config.LEADERBOARD_PER_PAGE
    
    leaderboard, total_count = await db.get_leaderboard("global", Config.LEADERBOARD_PER_PAGE, offset)
    total_pages = (total_count + Config.LEADERBOARD_PER_PAGE - 1) // Config.LEADERBOARD_PER_PAGE
    
    # Ищем пользователя в текущей странице
    user_in_page = any(
        player.get("telegram_id") == str(user_id) 
        for player in leaderboard
    )
    
    if not user_in_page:
        # Если пользователь не на текущей странице, получаем его окружение
        start_rank = max(1, user_rank - 2)
        offset = start_rank - 1
        leaderboard, _ = await db.get_leaderboard("global", limit, offset)
        
        # Пересчитываем ранги
        for i, player in enumerate(leaderboard):
            player["rank"] = start_rank + i
        
        page = offset // Config.LEADERBOARD_PER_PAGE
    
    text = f"👤 <b>ВАША ПОЗИЦИЯ В РЕЙТИНГЕ</b>\n\n"
    text += f"🏆 <b>Место:</b> #{user_rank}\n"
    text += f"👑 <b>Игрок:</b> {stats['username']}\n"
    text += f"🌱 <b>Зёрен:</b> {format_number(stats['totalBeans'])}\n"
    text += f"🐉 <b>Уровень:</b> {stats['dragonLevel']}\n\n"
    
    text += "<b>Окружение в рейтинге:</b>\n"
    
    for player in leaderboard:
        rank = player.get("rank", 0)
        username = player.get("username", "Игрок")
        score = player.get("score", 0)
        
        if rank == user_rank:
            text += f"➡️ <b>#{rank} {username} - {format_number(score)}</b>\n"
        else:
            text += f"#{rank} {username} - {format_number(score)}\n"
    
    await callback.message.edit_text(
        text,
        reply_markup=Keyboards.back_button("top_menu"),
        parse_mode=ParseMode.HTML
    )
    await callback.answer()

@dp.callback_query(F.data == "search_user")
async def callback_search_user(callback: CallbackQuery):
    """Кнопка НАЙТИ ИГРОКА"""
    await callback.message.edit_text(
        "🔍 <b>Поиск игрока</b>\n\n"
        "Введите имя пользователя для поиска (можно часть имени):\n\n"
        "<i>Например: pro, coffee, dragon</i>",
        reply_markup=Keyboards.back_button("main"),
        parse_mode=ParseMode.HTML
    )
    await callback.answer()

@dp.message()
async def handle_search(message: Message):
    """Обработка поиска игрока"""
    if len(message.text) < 2:
        await message.answer("❌ Введите хотя бы 2 символа для поиска")
        return
    
    search_term = message.text
    results = await db.search_user(search_term, limit=10)
    
    if not results:
        await message.answer(
            f"❌ Игроки по запросу «{search_term}» не найдены",
            reply_markup=Keyboards.back_button("main")
        )
        return
    
    text = f"🔍 <b>Результаты поиска:</b> «{search_term}»\n\n"
    
    for i, player in enumerate(results[:10], 1):
        username = player.get("username", "Игрок")
        score = player.get("score", 0)
        level = player.get("dragonLevel", 1)
        
        text += f"{i}. <b>{username}</b>\n"
        text += f"   Ур. {level} | 🌱 {format_number(score)}\n"
    
    if len(results) > 10:
        text += f"\n... и еще {len(results) - 10} игроков"
    
    await message.answer(
        text,
        reply_markup=Keyboards.back_button("main"),
        parse_mode=ParseMode.HTML
    )

@dp.callback_query(F.data == "help")
async def callback_help(callback: CallbackQuery):
    """Кнопка ПОМОЩЬ"""
    help_text = (
        "🐉 <b>Помощь по боту</b>\n\n"
        
        "🎮 <b>Как играть:</b>\n"
        "1. Нажмите «ПЕРЕЙТИ К ИГРЕ»\n"
        "2. Кликайте на дракона\n"
        "3. Покупайте улучшения\n"
        "4. Открывайте кофейню\n\n"
        
        "📊 <b>Статистика обновляется</b> автоматически каждые 30 секунд\n\n"
        
        "🏆 <b>Рейтинги:</b>\n"
        "• <i>Глобальный</i> - все игроки\n"
        "• <i>За месяц</i> - активность за 30 дней\n"
        "• <i>За неделю</i> - активность за 7 дней\n\n"
        
        "🔄 <b>Кнопка ОБНОВИТЬ</b> загружает актуальные данные"
    )
    
    await callback.message.edit_text(
        help_text,
        reply_markup=Keyboards.back_button("main"),
        parse_mode=ParseMode.HTML
    )
    await callback.answer()

@dp.callback_query(F.data.startswith("back_to_"))
async def callback_back(callback: CallbackQuery):
    """Кнопка НАЗАД"""
    target = callback.data.replace("back_to_", "")
    
    if target == "main":
        await callback.message.edit_text(
            "🐉 <b>Главное меню</b>",
            reply_markup=Keyboards.main_menu(),
            parse_mode=ParseMode.HTML
        )
    elif target == "top_menu":
        await callback.message.edit_text(
            "🏆 <b>Выберите тип рейтинга:</b>",
            reply_markup=Keyboards.top_menu(),
            parse_mode=ParseMode.HTML
        )
    
    await callback.answer()

# ---------- WEBHOOK ДЛЯ ОБНОВЛЕНИЯ ИЗ ИГРЫ ----------
@dp.message(Command("update"))
async def cmd_update(message: Message):
    """Команда для обновления данных из игры (вызывается игрой)"""
    try:
        # Парсим данные из сообщения
        # Формат: /update tg_id=123456&totalBeans=1000&dragonLevel=5...
        
        text = message.text
        if "tg_id=" not in text:
            await message.answer("❌ Неверный формат данных")
            return
        
        # Парсим параметры
        params = {}
        parts = text.split()[1:]  # Пропускаем "/update"
        
        for part in parts:
            if "=" in part:
                key, value = part.split("=", 1)
                params[key] = value
        
        telegram_id = int(params.get("tg_id", 0))
        
        if telegram_id == 0:
            await message.answer("❌ Не указан tg_id")
            return
        
        # Подготавливаем игровые данные
        game_data = {
            "totalBeans": int(params.get("totalBeans", 0)),
            "dragonLevel": int(params.get("dragonLevel", 1)),
            "totalCoffeeMade": int(params.get("totalCoffeeMade", 0)),
            "dracoinsEarnedTotal": int(params.get("dracoinsEarnedTotal", 0)),
            "playTime": int(params.get("playTime", 0)),
            "beans": int(params.get("beans", 0)),
            "totalClicks": int(params.get("totalClicks", 0)),
            "upgradesBought": int(params.get("upgradesBought", 0)),
            "maxBeans": int(params.get("maxBeans", 0)),
            "newYearBonus": float(params.get("newYearBonus", 1.0))
        }
        
        # Обновляем данные в Firebase
        success = await db.update_user_game_data(telegram_id, game_data)
        
        if success:
            await message.answer("✅ Статистика обновлена!")
        else:
            await message.answer("❌ Ошибка обновления статистики")
            
    except Exception as e:
        logger.error(f"Ошибка обновления: {e}")
        await message.answer(f"❌ Ошибка: {str(e)}")

# ---------- АДМИН КОМАНДЫ ----------
@dp.message(Command("admin_stats"))
async def cmd_admin_stats(message: Message):
    """Статистика бота для админа"""
    if str(message.from_user.id) != Config.ADMIN_ID:
        return
    
    # Здесь можно добавить статистику бота
    await message.answer("📊 Статистика бота:\nВ разработке...")

# ---------- ЗАПУСК БОТА ----------
async def main():
    """Основная функция"""
    logger.info("🚀 Бот запускается...")
    
    # Удаляем вебхук (если использовали ранее)
    await bot.delete_webhook(drop_pending_updates=True)
    
    # Запускаем поллинг
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())