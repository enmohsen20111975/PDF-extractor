#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
================================================================================
QUIZZES DATABASE CREATOR for Smart Education System
================================================================================

Database: quizzes.db

This script creates a standalone SQLite database for quizzes that can be
connected to the main books.db using lesson_id as a foreign key.

HOW TO CONNECT THIS DATABASE TO THE MAIN books.db:
------------------------------------------------------------
1. Both databases should be in the same directory
2. Use lesson_id in quizzes table to link to lessons table in books.db
3. Example connection script:

    # In your application code:
    import sqlite3
    
    # Connect to both databases
    quizzes_conn = sqlite3.connect('quizzes.db')
    main_conn = sqlite3.connect('books.db')
    
    # Get quiz with lesson info from main db
    query = '''
    SELECT q.*, l.title as lesson_title, u.title as unit_title
    FROM quizzes q
    LEFT JOIN (
        SELECT lesson_id, title, unit_id FROM main.lessons
    ) l ON q.lesson_id = l.lesson_id
    LEFT JOIN (
        SELECT unit_id, title FROM main.units
    ) u ON l.unit_id = u.unit_id
    '''
    
    # Or use ATTACH DATABASE:
    quizzes_conn.execute("ATTACH DATABASE 'books.db' AS main")
    result = quizzes_conn.execute('''
        SELECT q.title, l.title as lesson_name
        FROM quizzes q
        LEFT JOIN main.lessons l ON q.lesson_id = l.lesson_id
        WHERE q.grade = 'grade-10'
    ''').fetchall()

TABLES STRUCTURE:
-----------------
1. quizzes - Main quiz metadata
2. questions - Individual questions
3. options - Multiple choice options

OFFICIAL EGYPTIAN MINISTRY SOURCES:
----------------------------------
- https://ellibrary.moe.gov.eg/sec3guideforms/
- https://moe.gov.eg/ar/prep3/
- https://studentbooks.moe.gov.eg/

MODULES:
--------
- database/schema.py: SQL table definitions
- database/connection.py: Database operations
- database/sample_data.py: Sample quiz data
- database/pdf_import.py: PDF import functionality

Author: Smart Education Team
================================================================================
"""

import os
import sys

# Fix Windows console encoding for Arabic text
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

# Import from local modules
from database.connection import QuizzesDatabase
from database.sample_data import get_sample_quizzes, get_quiz_count, get_total_questions
from database.pdf_import import import_from_pdf
from database.schema import get_schema_info


def insert_sample_data(db: QuizzesDatabase):
    """
    Insert sample quizzes for Grade 10 Math Unit 1 (Complex Numbers).
    
    Inserts 5 quizzes with 10 questions each as requested.
    
    Args:
        db: QuizzesDatabase instance
    """
    print("\n" + "="*60)
    print("  Inserting Sample Data...")
    print("="*60)
    
    quizzes = get_sample_quizzes()
    
    for quiz_data in quizzes:
        # Insert quiz
        quiz_id = db.insert_quiz(
            title=quiz_data["title"],
            grade=quiz_data["grade"],
            subject=quiz_data["subject"],
            unit_number=quiz_data["unit_number"],
            lesson_id=quiz_data["lesson_id"],
            quiz_type=quiz_data["quiz_type"],
            difficulty=quiz_data["difficulty"],
            number_of_questions=len(quiz_data["questions"])
        )
        print(f"\n  ✓ Quiz: {quiz_data['title']}")
        print(f"    ID: {quiz_id}, Questions: {len(quiz_data['questions'])}")
        
        # Insert questions and options
        for i, q in enumerate(quiz_data["questions"], 1):
            question_id = db.insert_question(
                quiz_id=quiz_id,
                question_text=q["text"],
                question_type=q["type"],
                correct_answer=q["correct"],
                explanation=q.get("explanation", ""),
                order_num=i
            )
            
            # Insert options
            if q["type"] in ["multiple_choice", "true_false"] and "options" in q:
                for opt_text, is_correct in q["options"]:
                    db.insert_option(question_id, opt_text, is_correct)
    
    print("\n" + "="*60)
    print("  Sample data inserted successfully!")
    print("="*60)


def print_schema_info():
    """Print database schema information."""
    info = get_schema_info()
    
    print("\n" + "-"*60)
    print("  DATABASE SCHEMA")
    print("-"*60)
    
    for table_name in info['tables']:
        print(f"\n  Table: {table_name}")
        key = f"{table_name}_columns"
        if key in info:
            for col in info[key]:
                print(f"    - {col[0]}: {col[1]} ({col[2]})")


def print_usage():
    """Print usage instructions."""
    print("\n" + "-"*60)
    print("  USAGE EXAMPLES")
    print("-"*60)
    
    print("""
    # Run this script to create database:
    python create_quizzes_db.py
    
    # Import from PDF:
    from create_quizzes_db import import_from_pdf
    import_from_pdf('exam.pdf', 'grade-10', 'math', 1, 1)
    
    # Use the database:
    from database.connection import QuizzesDatabase
    
    with QuizzesDatabase('quizzes.db') as db:
        # Get quizzes for a grade
        quizzes = db.get_quizzes_by_grade('grade-10')
        
        # Get questions for a quiz
        questions = db.get_questions_by_quiz(quiz_id=1)
        
        # Get options for a question
        options = db.get_options_by_question(question_id=1)
    
    # Connect to main database:
    import sqlite3
    conn = sqlite3.connect('quizzes.db')
    conn.execute("ATTACH DATABASE 'books.db' AS main")
    
    # Query with join
    results = conn.execute('''
        SELECT q.*, l.title as lesson_name
        FROM quizzes q
        LEFT JOIN main.lessons l ON q.lesson_id = l.lesson_id
    ''').fetchall()
    """)


def main():
    """Main function to create and populate the quizzes database."""
    print("\n" + "="*60)
    print("  QUIZZES DATABASE CREATOR")
    print("  quizzes.db for Smart Education System")
    print("="*60)
    
    # Initialize database
    db = QuizzesDatabase()
    db.connect()
    
    # Create tables
    db.create_tables()
    
    # Clear existing data for fresh start
    db.clear_all_data()
    
    # Insert sample data
    insert_sample_data(db)
    
    # Get final statistics
    stats = db.get_stats()
    
    # Close connection
    db.close()
    
    # Print final message
    print("\n" + "="*60)
    print(f"  quizzes.db created successfully with {stats['quizzes']} quizzes")
    print(f"  and {stats['questions']} questions")
    print("="*60)
    
    # Print official sources
    print("\n" + "-"*60)
    print("  OFFICIAL EGYPTIAN MINISTRY SOURCES:")
    print("  - https://ellibrary.moe.gov.eg/sec3guideforms/")
    print("  - https://moe.gov.eg/ar/prep3/")
    print("  - https://studentbooks.moe.gov.eg/")
    print("-"*60)
    
    # Print schema info
    print_schema_info()
    
    # Print usage
    print_usage()


if __name__ == "__main__":
    main()
