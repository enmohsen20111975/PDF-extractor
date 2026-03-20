"""
Configuration module for PDF Vision Processor
Loads environment variables and provides configuration to other modules
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class Config:
    """Configuration class for PDF Vision Processor"""
    
    # Ollama Configuration (optimized for 8GB VRAM)
    OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2-vision")
    OLLAMA_TEMPERATURE = float(os.getenv("OLLAMA_TEMPERATURE", "0.7"))
    OLLAMA_NUM_CTX = int(os.getenv("OLLAMA_NUM_CTX", "2048"))  # Reduced for 8GB VRAM
    OLLAMA_NUM_PREDICT = int(os.getenv("OLLAMA_NUM_PREDICT", "1024"))  # Reduced for 8GB VRAM
    OLLAMA_LOW_VRAM = os.getenv("OLLAMA_LOW_VRAM", "true").lower() == "true"
    OLLAMA_NUM_GPU = int(os.getenv("OLLAMA_NUM_GPU", "20"))  # Layers on GPU
    
    # Database Configuration
    COURSES_DB = os.getenv("COURSES_DB", "courses_vision.db")
    
    # Processing Configuration
    BATCH_SIZE = int(os.getenv("BATCH_SIZE", "3"))
    VISION_IMAGE_MAX_SIZE = int(os.getenv("VISION_IMAGE_MAX_SIZE", "800"))
    MIN_IMAGE_SIZE = int(os.getenv("MIN_IMAGE_SIZE", "100"))
    
    # GLM Configuration (fallback)
    GLM5_API_KEY = os.getenv("GLM5_API_KEY", "")
    GLM5_BASE_URL = os.getenv("GLM5_BASE_URL", "https://open.bigmodel.cn/api/paas/v4/")
    GLM5_MODEL = os.getenv("GLM5_MODEL", "glm-5")
    
    # Paths
    SOURCE_DATA_PATH = os.getenv("SOURCE_DATA_PATH", "D:/My WebStie Applications/studying/sourceData")
    PDF_BOOKS_PATH = os.getenv("PDF_BOOKS_PATH", "D:/My WebStie Applications/studying/sourceData")
    CONTENT_DIR = Path("content")
    CONTENT_IMAGES_DIR = CONTENT_DIR / "images"
    
    @classmethod
    def get_db_path(cls, db_name: str = None) -> str:
        """Get database path"""
        if db_name:
            return db_name
        return cls.COURSES_DB
    
    @classmethod
    def validate(cls) -> bool:
        """Validate required configuration"""
        if not cls.OLLAMA_MODEL:
            print("Warning: OLLAMA_MODEL not set")
            return False
        return True


# Convenience function for creating configured instances
def get_ollama_client():
    """Get configured Ollama client"""
    from pdf_vision_processor import OllamaVisionClient
    return OllamaVisionClient(
        base_url=Config.OLLAMA_BASE_URL,
        model=Config.OLLAMA_MODEL
    )


def get_course_builder(db_path: str = None):
    """Get configured CourseBuilder"""
    from course_builder import CourseBuilder
    return CourseBuilder(db_path=db_path or Config.COURSES_DB)


def get_query_api(db_path: str = None):
    """Get configured CourseQueryAPI"""
    from query_api import CourseQueryAPI
    return CourseQueryAPI(db_path=db_path or Config.COURSES_DB)
