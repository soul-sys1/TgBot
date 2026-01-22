import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # Токен бота от @BotFather
    BOT_TOKEN = os.getenv("8278394657:AAH_OyGENr9B2nGmN1hZK1J282UhIhshkRg")
    
    # Firebase конфигурация
    FIREBASE_CREDENTIALS_PATH = "serviceAccountKey.json"
    
    # Ссылка на игру
    GAME_URL = "https://dragoffee.netlify.app/"  # Замените на ваш URL
    
    # Настройки пагинации
    LEADERBOARD_PER_PAGE = 10
    
    # Язык
    DEFAULT_LANGUAGE = "ru"
    
    # Админ для уведомлений об ошибках
    ADMIN_ID = os.getenv("@BEBEBE535")