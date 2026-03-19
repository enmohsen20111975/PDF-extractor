"""
Database Schema Module
======================

Contains all SQL CREATE TABLE and CREATE INDEX statements
for the quizzes database.

Tables:
- quizzes: Main quiz metadata
- questions: Individual questions  
- options: Multiple choice options

Author: Smart Education Team
"""

# ============================================================================
# CREATE TABLE SQL STATEMENTS
# ============================================================================

CREATE_QUIZZES_TABLE = """
CREATE TABLE IF NOT EXISTS quizzes (
    quiz_id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    grade TEXT CHECK(grade IN ('grade-10', 'grade-11', 'grade-12')),
    subject TEXT,
    unit_number INTEGER,
    lesson_id INTEGER,          -- Foreign key to lessons table in books.db
    quiz_type TEXT CHECK(quiz_type IN ('daily', 'unit_test', 'final_model', 'previous_year')),
    difficulty TEXT CHECK(difficulty IN ('easy', 'medium', 'hard')),
    number_of_questions INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
"""

CREATE_QUESTIONS_TABLE = """
CREATE TABLE IF NOT EXISTS questions (
    question_id INTEGER PRIMARY KEY AUTOINCREMENT,
    quiz_id INTEGER,
    question_text TEXT NOT NULL,
    question_type TEXT CHECK(question_type IN ('multiple_choice', 'true_false', 'essay')),
    correct_answer TEXT,
    explanation TEXT,
    image_path TEXT,
    order_num INTEGER,
    FOREIGN KEY (quiz_id) REFERENCES quizzes(quiz_id) ON DELETE CASCADE
);
"""

CREATE_OPTIONS_TABLE = """
CREATE TABLE IF NOT EXISTS options (
    option_id INTEGER PRIMARY KEY AUTOINCREMENT,
    question_id INTEGER,
    option_text TEXT,
    is_correct BOOLEAN DEFAULT 0,
    FOREIGN KEY (question_id) REFERENCES questions(question_id) ON DELETE CASCADE
);
"""

# ============================================================================
# CREATE INDEX SQL STATEMENTS
# ============================================================================

CREATE_INDEXES = """
CREATE INDEX IF NOT EXISTS idx_quizzes_grade ON quizzes(grade);
CREATE INDEX IF NOT EXISTS idx_quizzes_subject ON quizzes(subject);
CREATE INDEX IF NOT EXISTS idx_quizzes_lesson_id ON quizzes(lesson_id);
CREATE INDEX IF NOT EXISTS idx_questions_quiz_id ON questions(quiz_id);
CREATE INDEX IF NOT EXISTS idx_options_question_id ON options(question_id);
"""

# ============================================================================
# ALL TABLES LIST
# ============================================================================

ALL_TABLES = [
    ('quizzes', CREATE_QUIZZES_TABLE),
    ('questions', CREATE_QUESTIONS_TABLE),
    ('options', CREATE_OPTIONS_TABLE),
]


def create_tables(cursor):
    """
    Create all database tables and indexes.
    
    Args:
        cursor: SQLite cursor object
    
    Returns:
        list: Names of created tables
    """
    created_tables = []
    
    for table_name, create_sql in ALL_TABLES:
        cursor.execute(create_sql)
        created_tables.append(table_name)
    
    # Create indexes
    cursor.executescript(CREATE_INDEXES)
    
    return created_tables


def get_schema_info():
    """
    Return information about the database schema.
    
    Returns:
        dict: Schema information
    """
    return {
        'tables': ['quizzes', 'questions', 'options'],
        'quizzes_columns': [
            ('quiz_id', 'INTEGER', 'PRIMARY KEY'),
            ('title', 'TEXT', 'NOT NULL'),
            ('grade', 'TEXT', 'grade-10, grade-11, grade-12'),
            ('subject', 'TEXT', 'math, physics, chemistry...'),
            ('unit_number', 'INTEGER', ''),
            ('lesson_id', 'INTEGER', 'FK to main db'),
            ('quiz_type', 'TEXT', 'daily, unit_test, final_model, previous_year'),
            ('difficulty', 'TEXT', 'easy, medium, hard'),
            ('number_of_questions', 'INTEGER', ''),
        ],
        'questions_columns': [
            ('question_id', 'INTEGER', 'PRIMARY KEY'),
            ('quiz_id', 'INTEGER', 'FK to quizzes'),
            ('question_text', 'TEXT', 'NOT NULL'),
            ('question_type', 'TEXT', 'multiple_choice, true_false, essay'),
            ('correct_answer', 'TEXT', ''),
            ('explanation', 'TEXT', ''),
            ('image_path', 'TEXT', ''),
            ('order_num', 'INTEGER', ''),
        ],
        'options_columns': [
            ('option_id', 'INTEGER', 'PRIMARY KEY'),
            ('question_id', 'INTEGER', 'FK to questions'),
            ('option_text', 'TEXT', ''),
            ('is_correct', 'BOOLEAN', '0 or 1'),
        ]
    }
