
import os

from dotenv import load_dotenv

# Load environment variables from project root
load_dotenv()


class Config:
    # Flask configuration
    SECRET_KEY = os.getenv(
        "SECRET_KEY",
        "recallops-development-key"
    )

    DEBUG = os.getenv("FLASK_DEBUG", "True").lower() == "true"

    TESTING = False

    JSON_SORT_KEYS = False
