"""Only the separately deployed legacy new_leads adapter uses these variables."""
import os


class Settings:
    CHAT_ID = os.getenv("LEADS_CHAT_ID")
    BOT_TOKEN = os.getenv("LEADS_BOT_TOKEN")


settings = Settings()
