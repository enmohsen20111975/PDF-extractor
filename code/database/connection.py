"""
Database Connection Module
==========================

Handles database connection and basic CRUD operations.

Classes:
    QuizzesDatabase: Main database manager class

Author: Smart Education Team
"""

import os
import sqlite3
from typing import Dict, List, Optional

from .schema import create_tables


class QuizzesDatabase:
    """
    Manages the quizzes SQLite database connection and operations.
    
    Attributes:
        db_path (str): Path to the database file
        conn: SQLite connection object
        cursor: SQLite cursor object
    
    Example:
        db = QuizzesDatabase('quizzes.db')
        db.connect()
        db.create_tables()
        quiz_id = db.insert_quiz(...)
        db.close()
    """
    
    def __init__(self, db_path: str = None):
        """
        Initialize the database manager.
        
        Args:
            db_path: Path to database file. Defaults to ../quizzes.db
        """
        if db_path is None:
            # Default path relative to this module
            db_path = os.path.join(os.path.dirname(__file__), '..', '..', 'quizzes.db')
        self.db_path = db_path
        self.conn = None
        self.cursor = None
    
    def connect(self):
        """
        Connect to the database.
        
        Creates the database file if it doesn't exist.
        Enables foreign key constraints.
        """
        self.conn = sqlite3.connect(self.db_path)
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.cursor = self.conn.cursor()
        print(f"Connected to database: {self.db_path}")
    
    def close(self):
        """Close the database connection."""
        if self.conn:
            self.conn.close()
            print("Database connection closed.")
    
    def create_tables(self):
        """
        Create all tables if they don't exist.
        
        Returns:
            list: Names of created tables
        """
        print("\nCreating tables...")
        created = create_tables(self.cursor)
        self.conn.commit()
        
        for table in created:
            print(f"  ✓ Created '{table}' table")
        print("  ✓ Created indexes")
        
        return created
    
    # ========================================================================
    # QUIZ OPERATIONS
    # ========================================================================
    
    def insert_quiz(self, title: str, grade: str, subject: str, unit_number: int,
                    lesson_id: int, quiz_type: str, difficulty: str,
                    number_of_questions: int) -> int:
        """
        Insert a new quiz.
        
        Args:
            title: Quiz title
            grade: Grade level (grade-10, grade-11, grade-12)
            subject: Subject name
            unit_number: Unit number
            lesson_id: Lesson ID for linking to main database
            quiz_type: Type (daily, unit_test, final_model, previous_year)
            difficulty: Difficulty level (easy, medium, hard)
            number_of_questions: Total number of questions
        
        Returns:
            int: The quiz_id of the inserted quiz
        """
        self.cursor.execute("""
            INSERT INTO quizzes (title, grade, subject, unit_number, lesson_id, 
                                quiz_type, difficulty, number_of_questions)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (title, grade, subject, unit_number, lesson_id, quiz_type, 
              difficulty, number_of_questions))
        self.conn.commit()
        return self.cursor.lastrowid
    
    def get_quiz(self, quiz_id: int) -> Optional[Dict]:
        """
        Get a quiz by ID.
        
        Args:
            quiz_id: The quiz ID
        
        Returns:
            dict: Quiz data or None if not found
        """
        self.cursor.execute("SELECT * FROM quizzes WHERE quiz_id = ?", (quiz_id,))
        row = self.cursor.fetchone()
        if row:
            columns = [desc[0] for desc in self.cursor.description]
            return dict(zip(columns, row))
        return None
    
    def get_quizzes_by_grade(self, grade: str) -> List[Dict]:
        """
        Get all quizzes for a specific grade.
        
        Args:
            grade: Grade level
        
        Returns:
            list: List of quiz dictionaries
        """
        self.cursor.execute("SELECT * FROM quizzes WHERE grade = ?", (grade,))
        rows = self.cursor.fetchall()
        columns = [desc[0] for desc in self.cursor.description]
        return [dict(zip(columns, row)) for row in rows]
    
    def get_quizzes_by_lesson(self, lesson_id: int) -> List[Dict]:
        """
        Get all quizzes for a specific lesson.
        
        Args:
            lesson_id: Lesson ID
        
        Returns:
            list: List of quiz dictionaries
        """
        self.cursor.execute("SELECT * FROM quizzes WHERE lesson_id = ?", (lesson_id,))
        rows = self.cursor.fetchall()
        columns = [desc[0] for desc in self.cursor.description]
        return [dict(zip(columns, row)) for row in rows]
    
    # ========================================================================
    # QUESTION OPERATIONS
    # ========================================================================
    
    def insert_question(self, quiz_id: int, question_text: str, question_type: str,
                        correct_answer: str, explanation: str = None,
                        image_path: str = None, order_num: int = None) -> int:
        """
        Insert a new question.
        
        Args:
            quiz_id: Parent quiz ID
            question_text: The question text
            question_type: Type (multiple_choice, true_false, essay)
            correct_answer: The correct answer
            explanation: Optional explanation
            image_path: Optional path to question image
            order_num: Question order number
        
        Returns:
            int: The question_id of the inserted question
        """
        self.cursor.execute("""
            INSERT INTO questions (quiz_id, question_text, question_type, 
                                  correct_answer, explanation, image_path, order_num)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (quiz_id, question_text, question_type, correct_answer, 
              explanation, image_path, order_num))
        self.conn.commit()
        return self.cursor.lastrowid
    
    def get_questions_by_quiz(self, quiz_id: int) -> List[Dict]:
        """
        Get all questions for a quiz.
        
        Args:
            quiz_id: Quiz ID
        
        Returns:
            list: List of question dictionaries
        """
        self.cursor.execute(
            "SELECT * FROM questions WHERE quiz_id = ? ORDER BY order_num",
            (quiz_id,)
        )
        rows = self.cursor.fetchall()
        columns = [desc[0] for desc in self.cursor.description]
        return [dict(zip(columns, row)) for row in rows]
    
    # ========================================================================
    # OPTION OPERATIONS
    # ========================================================================
    
    def insert_option(self, question_id: int, option_text: str, is_correct: bool) -> int:
        """
        Insert a new option for a question.
        
        Args:
            question_id: Parent question ID
            option_text: The option text
            is_correct: Whether this is the correct answer
        
        Returns:
            int: The option_id of the inserted option
        """
        self.cursor.execute("""
            INSERT INTO options (question_id, option_text, is_correct)
            VALUES (?, ?, ?)
        """, (question_id, option_text, 1 if is_correct else 0))
        self.conn.commit()
        return self.cursor.lastrowid
    
    def get_options_by_question(self, question_id: int) -> List[Dict]:
        """
        Get all options for a question.
        
        Args:
            question_id: Question ID
        
        Returns:
            list: List of option dictionaries
        """
        self.cursor.execute(
            "SELECT * FROM options WHERE question_id = ?",
            (question_id,)
        )
        rows = self.cursor.fetchall()
        columns = [desc[0] for desc in self.cursor.description]
        return [dict(zip(columns, row)) for row in rows]
    
    # ========================================================================
    # UTILITY METHODS
    # ========================================================================
    
    def get_stats(self) -> Dict[str, int]:
        """
        Get database statistics.
        
        Returns:
            dict: Count of records in each table
        """
        stats = {}
        
        self.cursor.execute("SELECT COUNT(*) FROM quizzes")
        stats['quizzes'] = self.cursor.fetchone()[0]
        
        self.cursor.execute("SELECT COUNT(*) FROM questions")
        stats['questions'] = self.cursor.fetchone()[0]
        
        self.cursor.execute("SELECT COUNT(*) FROM options")
        stats['options'] = self.cursor.fetchone()[0]
        
        return stats
    
    def clear_all_data(self):
        """Clear all data from tables (for fresh start)."""
        # Temporarily disable foreign key constraints
        self.cursor.execute("PRAGMA foreign_keys = OFF")
        
        # Delete all data
        self.cursor.execute("DELETE FROM options")
        self.cursor.execute("DELETE FROM questions")
        self.cursor.execute("DELETE FROM quizzes")
        
        # Re-enable foreign key constraints
        self.cursor.execute("PRAGMA foreign_keys = ON")
        
        self.conn.commit()
        print("All data cleared from database.")
    
    def execute_query(self, query: str, params: tuple = ()) -> List[Dict]:
        """
        Execute a custom query and return results as dictionaries.
        
        Args:
            query: SQL query string
            params: Query parameters
        
        Returns:
            list: List of result dictionaries
        """
        self.cursor.execute(query, params)
        rows = self.cursor.fetchall()
        columns = [desc[0] for desc in self.cursor.description]
        return [dict(zip(columns, row)) for row in rows]
    
    def __enter__(self):
        """Context manager entry."""
        self.connect()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
        return False
