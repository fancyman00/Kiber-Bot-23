import os
from pydantic import BaseModel
from pydantic_settings import BaseSettings, SettingsConfigDict
from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

class ElevenlabsSettings(BaseSettings):
    KEY: str
    
    model_config = SettingsConfigDict(env_prefix="ELEVENLABS_")


class DatabaseSettings(BaseSettings):
    URL: str = f"sqlite+aiosqlite:///data/db.sqlite3"

    model_config = SettingsConfigDict(env_prefix="SQLITE_DATABASE_")

class RedisSettings(BaseSettings):
    HOST: str
    PORT: int
    PASS: str
    USER: str

    model_config = SettingsConfigDict(env_prefix="REDIS_")

class BotSettings(BaseSettings):
    TOKEN: str
    NAME: str
    CHANNEL_ID: int
    ADMIN_CHANNEL_ID: int
    model_config = SettingsConfigDict(env_prefix="BOT_")

class OtherSettings(BaseSettings):
    PROXY: str
    VIDEO_DIR: str
    AUDIO_DIR: str
    
    model_config = SettingsConfigDict(env_prefix="OTHER_")


    
class GoogleSheetsSettings(BaseSettings):
    SHEET_ID: str
    CONFIG_FILE: str
    
    model_config = SettingsConfigDict(env_prefix="GOOGLE_SHEETS_")
    
class Settings(BaseModel):
    BOT: BotSettings = BotSettings()
    DATABASE: DatabaseSettings = DatabaseSettings()
    VOICE: ElevenlabsSettings = ElevenlabsSettings()
    REDIS: RedisSettings = RedisSettings()
    OTHER: OtherSettings = OtherSettings()
    GOOGLE_SHEETS: GoogleSheetsSettings = GoogleSheetsSettings()

settings = Settings()
database_url = settings.DATABASE.URL
