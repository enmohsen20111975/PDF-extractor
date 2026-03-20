#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SmartEducation.sbs - Extract Quizzes from PDF Content
Extracts real quiz questions from the processed PDF content
"""

import os
import sys
import sqlite3
import re
import json
from typing import List, Dict, Optional, Tuple

# Fix Windows console encoding
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

# Database paths
MAIN_DB_PATH = "../books.db"
QUIZZES_DB_PATH = "../quizzes.db"


class QuizExtractor:
    """Extracts quiz questions from PDF content."""
    
    def __init__(self, main_db_path: str, quizzes_db_path: str):
        self.main_db_path = main_db_path
        self.quizzes_db_path = quizzes_db_path
        self.main_conn = None
        self.quizzes_conn = None
        
    def connect(self):
        """Connect to databases."""
        self.main_conn = sqlite3.connect(self.main_db_path)
        self.main_conn.row_factory = sqlite3.Row
        
        self.quizzes_conn = sqlite3.connect(self.quizzes_db_path)
        self.quizzes_conn.row_factory = sqlite3.Row
        
    def close(self):
        """Close database connections."""
        if self.main_conn:
            self.main_conn.close()
        if self.quizzes_conn:
            self.quizzes_conn.close()
            
    def get_exercises_sections(self) -> List[Dict]:
        """Get all exercise-related sections from main database."""
        cursor = self.main_conn.cursor()
        
        # Get sections that contain exercises or questions
        cursor.execute("""
            SELECT s.*, l.lesson_code, l.title as lesson_title, 
                   u.unit_number, u.title as unit_title,
                   b.title as book_title, b.grade, b.subject, b.book_id,
                   u.unit_id, l.lesson_id
            FROM sections s
            JOIN lessons l ON s.lesson_id = l.lesson_id
            JOIN units u ON l.unit_id = u.unit_id
            JOIN books b ON u.book_id = b.book_id
            WHERE s.section_type IN ('exercises', 'check_understanding', 'try_to_solve')
               OR s.content LIKE '%?%'
               OR s.content LIKE '%٪%'
            ORDER BY b.grade, b.subject, u.unit_number, l.lesson_code
        """)
        
        return [dict(row) for row in cursor.fetchall()]
    
    def parse_multiple_choice(self, content: str) -> List[Dict]:
        """Parse multiple choice questions from content."""
        questions = []
        
        # Pattern for multiple choice: question followed by options (أ، ب، ج، د) or (a, b, c, d)
        mc_pattern = r'([^.?!]*[?؟])\s*[\n\r]+\s*(?:([أابجدهـ])\s*[\.\-ـ)]:\s*([^\n]+)\s*)+'
        
        # Simpler approach: split by question marks and look for options
        lines = content.split('\n')
        current_question = None
        current_options = []
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
                
            # Check if line is a question
            if '?' in line or '؟' in line:
                if current_question and current_options:
                    questions.append({
                        'question': current_question,
                        'options': current_options,
                        'type': 'multiple_choice'
                    })
                current_question = line
                current_options = []
                
            # Check if line is an option (starts with أ، ب، ج، د or a, b, c, d or 1, 2, 3, 4)
            elif re.match(r'^[أابجدهـabc\d][\.\-ـ)]:', line):
                option_match = re.match(r'^[أابجدهـabc\d][\.\-ـ)]:\s*(.+)', line)
                if option_match:
                    current_options.append(option_match.group(1).strip())
                    
        # Don't forget the last question
        if current_question and current_options:
            questions.append({
                'question': current_question,
                'options': current_options,
                'type': 'multiple_choice'
            })
            
        return questions
    
    def parse_true_false(self, content: str) -> List[Dict]:
        """Parse true/false questions from content."""
        questions = []
        
        # Pattern for true/false questions
        tf_patterns = [
            r'([^.]+)\s*[\(（]\s*(صح|صواب|خطأ|خاطئ|True|False)\s*[\)）]',
            r'([^.]+)\s*:\s*(صح|صواب|خطأ|خاطئ|True|False)',
        ]
        
        for pattern in tf_patterns:
            matches = re.finditer(pattern, content, re.IGNORECASE)
            for match in matches:
                statement = match.group(1).strip()
                answer = match.group(2).strip().lower()
                
                is_true = answer in ['صح', 'صواب', 'true']
                
                questions.append({
                    'question': f"{statement}",
                    'answer': is_true,
                    'type': 'true_false'
                })
                
        return questions
    
    def parse_fill_blank(self, content: str) -> List[Dict]:
        """Parse fill in the blank questions."""
        questions = []
        
        # Pattern for fill in blank: ......... or _____
        fb_pattern = r'([^.]*[^\w])([\.]{3,}|[_]{2,})([^\w][^.]*[.?؟])'
        
        matches = re.finditer(fb_pattern, content)
        for match in matches:
            question = match.group(1) + '_____' + match.group(3)
            questions.append({
                'question': question,
                'type': 'fill_blank'
            })
            
        return questions
    
    def extract_questions_from_section(self, section: Dict) -> List[Dict]:
        """Extract all questions from a section."""
        content = section['content']
        questions = []
        
        # Try multiple choice
        mc_questions = self.parse_multiple_choice(content)
        questions.extend(mc_questions)
        
        # Try true/false
        tf_questions = self.parse_true_false(content)
        questions.extend(tf_questions)
        
        # Try fill in blank
        fb_questions = self.parse_fill_blank(content)
        questions.extend(fb_questions)
        
        # Add metadata to each question
        for q in questions:
            q['section_id'] = section['section_id']
            q['lesson_id'] = section['lesson_id']
            q['unit_id'] = section['unit_id']
            q['book_id'] = section['book_id']
            q['grade'] = section['grade']
            q['subject'] = section['subject']
            
        return questions
    
    def create_quiz_for_lesson(self, lesson_id: int, questions: List[Dict]) -> int:
        """Create a quiz for a lesson and return quiz_id."""
        cursor = self.quizzes_conn.cursor()
        
        if not questions:
            return None
            
        first_q = questions[0]
        
        # Create quiz
        cursor.execute("""
            INSERT INTO quizzes (title, description, grade, subject, unit_id, lesson_id, 
                                quiz_type, difficulty, time_limit)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            f"اختبار الدرس {first_q.get('lesson_code', '')}",
            f"أسئلة مستخرجة من محتوى الدرس",
            first_q.get('grade'),
            first_q.get('subject'),
            first_q.get('unit_id'),
            lesson_id,
            'lesson_quiz',
            'medium',
            15
        ))
        
        quiz_id = cursor.lastrowid
        
        # Add questions
        for i, q in enumerate(questions, 1):
            cursor.execute("""
                INSERT INTO questions (quiz_id, question_text, question_type, points, order_num)
                VALUES (?, ?, ?, ?, ?)
            """, (quiz_id, q['question'], q['type'], 1, i))
            
            question_id = cursor.lastrowid
            
            # Add answers for multiple choice
            if q['type'] == 'multiple_choice' and 'options' in q:
                for j, option in enumerate(q['options']):
                    cursor.execute("""
                        INSERT INTO answers (question_id, answer_text, is_correct, order_num)
                        VALUES (?, ?, ?, ?)
                    """, (question_id, option, 0, j + 1))
                    
            # Add answers for true/false
            elif q['type'] == 'true_false':
                cursor.execute("""
                    INSERT INTO answers (question_id, answer_text, is_correct, order_num)
                    VALUES (?, ?, ?, ?)
                """, (question_id, 'صح', 1 if q.get('answer') else 0, 1))
                cursor.execute("""
                    INSERT INTO answers (question_id, answer_text, is_correct, order_num)
                    VALUES (?, ?, ?, ?)
                """, (question_id, 'خطأ', 0 if q.get('answer') else 1, 2))
        
        self.quizzes_conn.commit()
        return quiz_id
    
    def extract_all_quizzes(self):
        """Extract all quizzes from content."""
        print("\n" + "="*60)
        print("  Extracting Quizzes from PDF Content")
        print("="*60)
        
        # Get all exercise sections
        sections = self.get_exercises_sections()
        print(f"\n  Found {len(sections)} exercise-related sections")
        
        # Group by lesson
        lessons_questions = {}
        for section in sections:
            questions = self.extract_questions_from_section(section)
            lesson_id = section['lesson_id']
            
            if lesson_id not in lessons_questions:
                lessons_questions[lesson_id] = []
            lessons_questions[lesson_id].extend(questions)
        
        print(f"  Found {len(lessons_questions)} lessons with questions")
        
        # Create quizzes
        created_quizzes = 0
        total_questions = 0
        
        for lesson_id, questions in lessons_questions.items():
            if len(questions) >= 1:  # Only create quiz if there's at least 1 question
                quiz_id = self.create_quiz_for_lesson(lesson_id, questions)
                if quiz_id:
                    created_quizzes += 1
                    total_questions += len(questions)
                    print(f"    ✓ Quiz {quiz_id}: {len(questions)} questions")
        
        print(f"\n  Created {created_quizzes} quizzes with {total_questions} questions")
        
        return created_quizzes, total_questions
    
    def get_stats(self) -> Dict:
        """Get database statistics."""
        cursor = self.quizzes_conn.cursor()
        stats = {}
        
        tables = ['quizzes', 'questions', 'answers']
        for table in tables:
            cursor.execute(f"SELECT COUNT(*) FROM {table}")
            stats[table] = cursor.fetchone()[0]
            
        return stats


def main():
    """Main function."""
    print("\n" + "="*60)
    print("  SmartEducation.sbs - Quiz Extractor")
    print("="*60)
    
    extractor = QuizExtractor(MAIN_DB_PATH, QUIZZES_DB_PATH)
    extractor.connect()
    
    # Extract quizzes
    extractor.extract_all_quizzes()
    
    # Print stats
    stats = extractor.get_stats()
    print("\n" + "="*60)
    print("  DATABASE STATISTICS")
    print("="*60)
    for table, count in stats.items():
        print(f"    {table}: {count}")
    
    extractor.close()
    
    print("\n" + "="*60)
    print("  Extraction Complete!")
    print("="*60 + "\n")


if __name__ == "__main__":
    main()
