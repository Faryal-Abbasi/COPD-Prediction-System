"""
Application configuration - loads from .env file
"""
import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    # MongoDB
    MONGODB_URL: str = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
    DATABASE_NAME: str = os.getenv("DATABASE_NAME", "copd_assessment")

    # JWT Auth
    JWT_SECRET_KEY: str = os.getenv("JWT_SECRET_KEY", "change-me-in-production")
    JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(
        os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440")
    )

    # Google Maps
    GOOGLE_MAPS_API_KEY: str = os.getenv("GOOGLE_MAPS_API_KEY", "")

    # Server
    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", "8000"))

    # Model paths
    SYMPTOMS_MODEL_PATH: str = os.getenv(
        "SYMPTOMS_MODEL_PATH", "../models/dbn_best_model.pt"
    )
    SYMPTOMS_SCALER_PATH: str = os.getenv(
        "SYMPTOMS_SCALER_PATH", "../models/symptoms_scaler.save"
    )
    SYMPTOMS_ENCODER_PATH: str = os.getenv(
        "SYMPTOMS_ENCODER_PATH", "../saved_models/symptoms_label_encoder.pkl"
    )
    
    SOUND_MODEL_PATH: str = os.getenv(
        "SOUND_MODEL_PATH", "../COPD-DBN/models/dbn_best.h5"
    )
    SOUND_SCALER_PATH: str = os.getenv(
        "SOUND_SCALER_PATH", "../COPD-DBN/models/scaler.save"
    )

    # Upload directory
    UPLOAD_DIR: str = os.getenv("UPLOAD_DIR", "uploads")
    REPORTS_DIR: str = os.getenv("REPORTS_DIR", "reports")


settings = Settings()
