"""
Quizzes Database Modules
========================

This package contains modular components for the quizzes database system.

Modules:
- schema: SQL table definitions and indexes
- connection: Database connection and operations
- sample_data: Sample quiz data for testing
- pdf_import: PDF import functionality
"""

from .connection import QuizzesDatabase
from .schema import create_tables
from .sample_data import get_sample_quizzes
from .pdf_import import import_from_pdf

__all__ = [
    'QuizzesDatabase',
    'create_tables',
    'get_sample_quizzes',
    'import_from_pdf'
]
