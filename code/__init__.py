"""
PDF Vision Processor Package
Processes PDF books using Ollama Llama 3.2 Vision

Package Structure:
==================
- core/         : Core processing modules (PDF processing, course building, API)
- database/     : Database operations and utilities
- extraction/   : PDF extraction scripts
- scrapers/     : Web scraping tools
- quizzes/      : Quiz management and building
- videos/       : Video database management
- ai/           : AI client modules
- builders/     : Course builders
- utils/        : Utility functions
- frontend/     : Frontend templates and static files
"""

# Import from core module
from .core.pdf_vision_processor import (
    OllamaVisionClient,
    PDFProcessor,
    ContentGenerator,
    ProcessedPage,
    CourseModule
)

from .core.course_builder import CourseBuilder
from .core.query_api import CourseQueryAPI
from .config import Config, get_ollama_client, get_course_builder, get_query_api

__version__ = "1.0.0"
__all__ = [
    "OllamaVisionClient",
    "PDFProcessor", 
    "ContentGenerator",
    "ProcessedPage",
    "CourseModule",
    "CourseBuilder",
    "CourseQueryAPI",
    "Config",
    "get_ollama_client",
    "get_course_builder",
    "get_query_api"
]
