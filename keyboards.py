from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo
from aiogram.utils.keyboard import InlineKeyboardBuilder
from config import Config

def format_number(num: int) -> str:
    """Форматирование чисел с разделителями"""
    return f"{num:,}".replace(",", " ")

class Keyboards:
    @staticmethod
    def main_menu() -> InlineKeyboardMarkup:
        """Главное меню"""
        keyboard = InlineKeyboardBuilder()
        
        keyboard.row(
            InlineKeyboardButton(
                text="🎮 ПЕРЕЙТИ К ИГРЕ",
                web_app=WebAppInfo(url=Config.GAME_URL)
            )
        )
        
        keyboard.row(
            InlineKeyboardButton(text="📊 МОЯ СТАТИСТИКА", callback_data="stats"),
            InlineKeyboardButton(text="🏆 ТОП ИГРОКОВ", callback_data="top_menu")
        )
        
        keyboard.row(
            InlineKeyboardButton(text="🔍 НАЙТИ ИГРОКА", callback_data="search_user"),
            InlineKeyboardButton(text="❓ ПОМОЩЬ", callback_data="help")
        )
        
        return keyboard.as_markup()
    
    @staticmethod
    def top_menu() -> InlineKeyboardMarkup:
        """Меню выбора типа топа"""
        keyboard = InlineKeyboardBuilder()
        
        keyboard.row(
            InlineKeyboardButton(text="🌍 ГЛОБАЛЬНЫЙ", callback_data="top_global"),
            InlineKeyboardButton(text="📅 ЗА МЕСЯЦ", callback_data="top_monthly")
        )
        
        keyboard.row(
            InlineKeyboardButton(text="📆 ЗА НЕДЕЛЮ", callback_data="top_weekly"),
            InlineKeyboardButton(text="👤 МОЯ ПОЗИЦИЯ", callback_data="my_position")
        )
        
        keyboard.row(
            InlineKeyboardButton(text="⬅️ НАЗАД", callback_data="back_to_main")
        )
        
        return keyboard.as_markup()
    
    @staticmethod
    def leaderboard_pagination(page: int, total_pages: int, period: str) -> InlineKeyboardMarkup:
        """Пагинация для лидерборда"""
        keyboard = InlineKeyboardBuilder()
        
        # Кнопки навигации
        if page > 0:
            keyboard.add(InlineKeyboardButton(
                text="⬅️ Предыдущая", 
                callback_data=f"top_{period}_{page-1}"
            ))
        
        keyboard.add(InlineKeyboardButton(
            text=f"{page+1}/{total_pages}",
            callback_data="current_page"
        ))
        
        if page < total_pages - 1:
            keyboard.add(InlineKeyboardButton(
                text="Следующая ➡️", 
                callback_data=f"top_{period}_{page+1}"
            ))
        
        keyboard.row(
            InlineKeyboardButton(text="🔄 ОБНОВИТЬ", callback_data=f"top_{period}_{page}"),
            InlineKeyboardButton(text="⬅️ НАЗАД", callback_data="top_menu")
        )
        
        return keyboard.as_markup()
    
    @staticmethod
    def back_button(target: str = "main") -> InlineKeyboardMarkup:
        """Кнопка назад"""
        keyboard = InlineKeyboardBuilder()
        keyboard.add(InlineKeyboardButton(
            text="⬅️ НАЗАД", 
            callback_data=f"back_to_{target}"
        ))
        return keyboard.as_markup()
    
    @staticmethod
    def refresh_button(callback_data: str) -> InlineKeyboardMarkup:
        """Кнопка обновления"""
        keyboard = InlineKeyboardBuilder()
        keyboard.add(InlineKeyboardButton(
            text="🔄 ОБНОВИТЬ", 
            callback_data=callback_data
        ))
        return keyboard.as_markup()