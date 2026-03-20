"""
Core Processing Modules
=======================
Contains the main processing logic for PDF handling, course building, and API queries.
"""

from .pdf_vision_processor import (
    OllamaVisionClient,
    PDFProcessor,
    ContentGenerator,
    ProcessedPage,
    CourseModule
)

from .course_builder import CourseBuilder
from .query_api import CourseQueryAPI

__all__ = [
    "OllamaVisionClient",
    "PDFProcessor",
    "ContentGenerator",
    "ProcessedPage",
    "CourseModule",
    "CourseBuilder",
    "CourseQueryAPI"
]
