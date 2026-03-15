import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-me")

    # MySQL connection settings
    DB_HOST = os.environ.get("DB_HOST", "localhost")
    DB_USER = os.environ.get("DB_USER", "root")
    DB_PASSWORD = os.environ.get("DB_PASSWORD", "")
    DB_NAME = os.environ.get("DB_NAME", "studysphere")

    # Upload settings
    BASE_DIR = os.path.abspath(os.path.dirname(__file__))
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
    NOTES_UPLOAD_FOLDER = os.path.join(UPLOAD_FOLDER, "notes")
    DISCUSSIONS_UPLOAD_FOLDER = os.path.join(UPLOAD_FOLDER, "discussions")
    GROUPS_UPLOAD_FOLDER = os.path.join(UPLOAD_FOLDER, "groups")

    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB

    ALLOWED_NOTE_EXTENSIONS = {"pdf", "doc", "docx", "ppt", "pptx", "zip"}
    ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "gif"}

    # OpenAI API key
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

    
# Create config object
config = Config()