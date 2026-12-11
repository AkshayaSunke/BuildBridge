import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "buildbridge-dev-secret-key-change-in-production")
    DATABASE_PATH = os.environ.get("DATABASE_PATH", os.path.join(BASE_DIR, "buildbridge.db"))
    APP_NAME = "BuildBridge"
    APP_TAGLINE = "One Project. All Resources. One Platform."
