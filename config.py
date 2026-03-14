import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    GOOGLE_CREDENTIALS_FILE = os.getenv("GOOGLE_CREDENTIALS_FILE", "credentials.json")
    GOOGLE_TOKEN_FILE = "token.json"
    GOOGLE_SCOPES = ["https://www.googleapis.com/auth/calendar"]

    NOTION_TOKEN = os.getenv("NOTION_TOKEN", "")
    NOTION_DATABASE_ID = os.getenv("NOTION_DATABASE_ID", "")

    FLASK_SECRET_KEY = os.getenv("FLASK_SECRET_KEY", "dev-secret-key")
    FLASK_PORT = int(os.getenv("FLASK_PORT", "5000"))

    SYNC_INTERVAL = int(os.getenv("SYNC_INTERVAL", "15"))
