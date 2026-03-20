#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Extract Remaining Books - Comprehensive Solution
Processes all books that don't have lessons extracted yet.
Uses page-based extraction with content detection for books without standard patterns.

Author: SmartEducation Team
Date: March 2026
"""

import os
import sys
import sqlite3
import re
import json
import io
from pathlib import Path
from datetime import datetime
from typing import Optional, List, Dict, Tuple, Any

# Fix Windows console encoding for Arabic text
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

try:
    import fitz  # PyMuPDF
except ImportError:
    print("Error: PyMuPDF not installed. Run: pip install pymupdf")
    exit(1)

try:
    from PIL import Image
except ImportError:
    print("Error: Pillow not installed. Run: pip install pillow")
    exit(1)


# ============================================================================
# CONFIGURATION
# ============================================================================

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "books.db")
IMAGES_OUTPUT_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "content/images")
PAGES_PER_LESSON = 8  # Create a new lesson every N pages for books without patterns

# Section type patterns (multilingual)
SECTION_PATTERNS = {
    "objectives": [
        r"الأهداف", r"سوف تتعلم", r"ستتعلم", r"الأهداف التعليمية",
        r"You will learn", r"Learning Objectives", r"Objectives",
        r"Objectifs", r"Ce que vous allez apprendre", r"Apprendre à"
    ],
    "key_terms": [
        r"المصطلحات", r"المفاهيم الأساسية", r"المصطلحات الأساسية",
        r"المفردات", r"الكلمات المفتاحية",
        r"Key Terms", r"Vocabulary", r"Key Words",
        r"Termes clés", r"Vocabulaire", r"Mots clés"
    ],
    "materials": [
        r"الأدوات", r"المواد", r"الأدوات المطلوبة", r"المواد المطلوبة",
        r"Materials Needed", r"Materials", r"Tools",
        r"Matériel", r"Outils nécessaires"
    ],
    "think_and_discuss": [
        r"فكر وناقش", r"فكر", r"ناقش", r"فكّر", r"تأمل",
        r"Think and Discuss", r"Think", r"Discuss", r"Reflect",
        r"Réfléchissez et discutez", r"Réfléchir", r"Discutez"
    ],
    "learn": [
        r"تعلّم", r"تعلم", r"الدرس", r"التعلم",
        r"Learn", r"Learning", r"The Lesson",
        r"Apprendre", r"Apprentissage", r"Leçon"
    ],
    "example": [
        r"مثال", r"مثال\s*\d+", r"تطبيق",
        r"Example", r"Ex\d*", r"Sample",
        r"Exemple", r"Exemple\s*\d+"
    ],
    "try_to_solve": [
        r"حاول أن", r"حاول حل", r"تدريب", r"تمرين", r"اختبر نفسك",
        r"Try to Solve", r"Try", r"Practice", r"Test Yourself",
        r"Essayez", r"Exercice", r"Testez"
    ],
    "critical_thinking": [
        r"التفكير الناقد", r"التفكير", r"فكر بعمق",
        r"Critical Thinking", r"Think Deeper",
        r"Pensée critique", r"Réflexion"
    ],
    "check_understanding": [
        r"تحقق من فهمك", r"اختبر فهمك", r"اختبر معلوماتك",
        r"Check Your Understanding", r"Check Understanding", r"Test Your Knowledge",
        r"Vérifiez votre compréhension", r"Testez vos connaissances"
    ],
    "exercises": [
        r"تمارين", r"التمارين", r"أسئلة", r"تدريبات", r"أسئلة الدرس",
        r"Exercises", r"Questions", r"Practice Questions",
        r"Exercices", r"Questions", r"Entraînement"
    ],
    "summary": [
        r"الملخص", r"خلاصة", r"ملخص الدرس",
        r"Summary", r"Lesson Summary", r"Key Points",
        r"Résumé", r"Synthèse"
    ],
    "important_points": [
        r"نقاط هامة", r"ملاحظات هامة", r"تذكر", r"مهم",
        r"Important Points", r"Remember", r"Note", r"Important",
        r"Points importants", r"À retenir"
    ],
    "activity": [
        r"نشاط", r"نشاط\s*\d+", r"تمرين عملي",
        r"Activity", r"Hands-on",
        r"Activité", r"Activité\s*\d+"
    ],
    "reading": [
        r"اقرأ", r"قراءة", r"نص القراءة",
        r"Read", r"Reading", r"Reading Passage",
        r"Lisez", r"Lecture"
    ],
    "writing": [
        r"اكتب", r"كتابة", r"تعبير",
        r"Write", r"Writing", r"Composition",
        r"Écrivez", r"Écriture", r"Rédaction"
    ],
}

# Lesson boundary patterns
LESSON_BOUNDARY_PATTERNS = [
    # Arabic patterns
    r"الدرس\s*(\d+)\s*[-–]\s*(\d+)",
    r"درس\s*(\d+)\s*[-–]\s*(\d+)",
    r"الوحدة\s*(\d+)\s*[-–]\s*الدرس\s*(\d+)",
    r"درس\s*:\s*(\d+)",
    
    # English patterns
    r"Lesson\s*(\d+)\s*[-–]\s*(\d+)",
    r"Unit\s*(\d+)\s*[-–]\s*Lesson\s*(\d+)",
    r"Lesson\s*(\d+)",
    
    # French patterns
    r"Le[cç]on\s*(\d+)\s*[-–]\s*(\d+)",
    r"Unit[eé]\s*(\d+)\s*[-–]\s*Le[cç]on\s*(\d+)",
    r"Chapitre\s*(\d+)\s*[-–]\s*(\d+)",
    
    # Generic patterns
    r"(\d+)\s*[-–]\s*(\d+)",
]

# Unit/Chapter patterns
UNIT_PATTERNS = [
    r"الوحدة\s*(\d+)",
    r"وحدة\s*(\d+)",
    r"Unit\s*(\d+)",
    r"Unit[eé]\s*(\d+)",
    r"Chapter\s*(\d+)",
    r"Chapitre\s*(\d+)",
    r"الباب\s*(\d+)",
    r"الفصل\s*(\d+)",
    r"Module\s*(\d+)",
]


# ============================================================================
# DATABASE MANAGER
# ============================================================================

class DatabaseManager:
    """Manages SQLite database operations."""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.conn = None
        self.cursor = None
        
    def connect(self):
        """Connect to the database."""
        self.conn = sqlite3.connect(self.db_path)
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.cursor = self.conn.cursor()
        
    def close(self):
        """Close the database connection."""
        if self.conn:
            self.conn.close()
            
    def get_book_by_id(self, book_id: int) -> Optional[Dict]:
        """Get book details by ID."""
        self.cursor.execute(
            "SELECT book_id, title, grade, subject, language, pdf_path, total_pages FROM books WHERE book_id = ?",
            (book_id,)
        )
        row = self.cursor.fetchone()
        if row:
            return {
                'book_id': row[0],
                'title': row[1],
                'grade': row[2],
                'subject': row[3],
                'language': row[4],
                'pdf_path': row[5],
                'total_pages': row[6]
            }
        return None
    
    def get_books_without_lessons(self) -> List[int]:
        """Get list of book IDs that don't have lessons."""
        self.cursor.execute("""
            SELECT b.book_id 
            FROM books b
            LEFT JOIN units u ON b.book_id = u.book_id
            LEFT JOIN lessons l ON u.unit_id = l.unit_id
            GROUP BY b.book_id
            HAVING COUNT(l.lesson_id) = 0
            ORDER BY b.book_id
        """)
        return [row[0] for row in self.cursor.fetchall()]
    
    def get_books_with_pdfs(self) -> List[int]:
        """Get list of book IDs that have PDF paths."""
        self.cursor.execute("""
            SELECT book_id FROM books 
            WHERE pdf_path IS NOT NULL AND pdf_path != ''
            ORDER BY book_id
        """)
        return [row[0] for row in self.cursor.fetchall()]
    
    def count_lessons_for_book(self, book_id: int) -> int:
        """Count lessons for a book."""
        self.cursor.execute("""
            SELECT COUNT(l.lesson_id)
            FROM books b
            JOIN units u ON b.book_id = u.book_id
            JOIN lessons l ON u.unit_id = l.unit_id
            WHERE b.book_id = ?
        """, (book_id,))
        return self.cursor.fetchone()[0]
    
    def insert_unit(self, book_id: int, unit_number: int, title: str, 
                   page_start: int = None, page_end: int = None) -> int:
        """Insert a unit and return its ID."""
        self.cursor.execute(
            """INSERT OR IGNORE INTO units 
               (book_id, unit_number, title, page_start, page_end) 
               VALUES (?, ?, ?, ?, ?)""",
            (book_id, unit_number, title, page_start, page_end)
        )
        self.conn.commit()
        
        self.cursor.execute(
            "SELECT unit_id FROM units WHERE book_id = ? AND unit_number = ?",
            (book_id, unit_number)
        )
        result = self.cursor.fetchone()
        return result[0] if result else None
        
    def insert_lesson(self, unit_id: int, lesson_code: str, title: str, 
                     page_start: int, page_end: int) -> int:
        """Insert a lesson and return its ID."""
        self.cursor.execute(
            """INSERT OR IGNORE INTO lessons 
               (unit_id, lesson_code, title, page_start, page_end) 
               VALUES (?, ?, ?, ?, ?)""",
            (unit_id, lesson_code, title, page_start, page_end)
        )
        self.conn.commit()
        
        self.cursor.execute(
            "SELECT lesson_id FROM lessons WHERE unit_id = ? AND lesson_code = ?",
            (unit_id, lesson_code)
        )
        result = self.cursor.fetchone()
        return result[0] if result else None
        
    def insert_section(self, lesson_id: int, section_type: str, title: str,
                      content: str, order_num: int) -> int:
        """Insert a section and return its ID."""
        self.cursor.execute(
            """INSERT INTO sections 
               (lesson_id, section_type, title, content, order_num) 
               VALUES (?, ?, ?, ?, ?)""",
            (lesson_id, section_type, title, content, order_num)
        )
        self.conn.commit()
        return self.cursor.lastrowid
        
    def insert_image(self, lesson_id: int, image_path: str, caption: str,
                    page_number: int) -> int:
        """Insert an image record and return its ID."""
        self.cursor.execute(
            """INSERT INTO images 
               (lesson_id, image_path, caption, page_number) 
               VALUES (?, ?, ?, ?)""",
            (lesson_id, image_path, caption, page_number)
        )
        self.conn.commit()
        return self.cursor.lastrowid
    
    def clear_book_content(self, book_id: int):
        """Clear all content for a book (for re-extraction)."""
        # Delete in correct order due to foreign keys
        self.cursor.execute("""
            DELETE FROM sections WHERE lesson_id IN (
                SELECT l.lesson_id FROM lessons l
                JOIN units u ON l.unit_id = u.unit_id
                WHERE u.book_id = ?
            )
        """, (book_id,))
        
        self.cursor.execute("""
            DELETE FROM images WHERE lesson_id IN (
                SELECT l.lesson_id FROM lessons l
                JOIN units u ON l.unit_id = u.unit_id
                WHERE u.book_id = ?
            )
        """, (book_id,))
        
        self.cursor.execute("""
            DELETE FROM lessons WHERE unit_id IN (
                SELECT unit_id FROM units WHERE book_id = ?
            )
        """, (book_id,))
        
        self.cursor.execute("DELETE FROM units WHERE book_id = ?", (book_id,))
        self.conn.commit()


# ============================================================================
# PDF EXTRACTOR
# ============================================================================

class PDFExtractor:
    """Extracts content from PDF files."""
    
    def __init__(self, pdf_path: str, book_info: Dict):
        self.pdf_path = pdf_path
        self.book_info = book_info
        self.doc = None
        
    def open(self):
        """Open the PDF document."""
        if not os.path.exists(self.pdf_path):
            raise FileNotFoundError(f"PDF not found: {self.pdf_path}")
        self.doc = fitz.open(self.pdf_path)
        
    def close(self):
        """Close the PDF document."""
        if self.doc:
            self.doc.close()
            
    def get_page_count(self) -> int:
        """Get total page count."""
        return len(self.doc) if self.doc else 0
    
    def extract_page_text(self, page_num: int) -> str:
        """Extract text from a specific page."""
        if page_num < 0 or page_num >= len(self.doc):
            return ""
        page = self.doc[page_num]
        return page.get_text()
    
    def extract_images_from_page(self, page_num: int, output_dir: str) -> List[Dict]:
        """Extract images from a page and save them."""
        images = []
        page = self.doc[page_num]
        image_list = page.get_images(full=True)
        
        for img_index, img_info in enumerate(image_list):
            try:
                xref = img_info[0]
                base_image = self.doc.extract_image(xref)
                
                if not base_image:
                    continue
                    
                image_bytes = base_image["image"]
                image_ext = base_image["ext"]
                
                # Skip small images (likely icons or decorations)
                if len(image_bytes) < 1000:
                    continue
                
                # Generate filename
                book_title = self._sanitize_filename(self.book_info['title'])
                filename = f"{book_title}_page{page_num + 1}_img{img_index + 1}.{image_ext}"
                
                # Create grade/subject directory
                grade = self.book_info.get('grade', 'unknown')
                subject = self.book_info.get('subject', 'unknown')
                img_dir = os.path.join(output_dir, grade, subject)
                os.makedirs(img_dir, exist_ok=True)
                
                filepath = os.path.join(img_dir, filename)
                
                # Save image
                with open(filepath, 'wb') as f:
                    f.write(image_bytes)
                
                images.append({
                    'path': filepath,
                    'page': page_num + 1,
                    'index': img_index + 1
                })
                
            except Exception as e:
                continue
                
        return images
    
    def _sanitize_filename(self, name: str) -> str:
        """Sanitize a string for use in filename."""
        # Replace invalid characters
        name = re.sub(r'[<>:"/\\|?*]', '_', name)
        # Replace spaces with underscores
        name = name.replace(' ', '_')
        # Limit length
        return name[:50]
    
    def detect_lesson_boundaries(self) -> List[Dict]:
        """
        Detect lesson boundaries by scanning all pages.
        Returns list of detected lessons with page ranges.
        """
        lessons = []
        current_lesson = None
        
        for page_num in range(len(self.doc)):
            text = self.extract_page_text(page_num)
            
            # Try to detect lesson boundary
            lesson_match = self._detect_lesson_pattern(text)
            
            if lesson_match:
                # Save previous lesson
                if current_lesson:
                    current_lesson['page_end'] = page_num
                    lessons.append(current_lesson)
                
                # Start new lesson
                current_lesson = {
                    'unit': lesson_match.get('unit', 1),
                    'lesson': lesson_match.get('lesson', 1),
                    'title': lesson_match.get('title', f"Lesson {lesson_match.get('lesson', 1)}"),
                    'page_start': page_num,
                    'page_end': None
                }
        
        # Save last lesson
        if current_lesson:
            current_lesson['page_end'] = len(self.doc) - 1
            lessons.append(current_lesson)
            
        return lessons
    
    def _detect_lesson_pattern(self, text: str) -> Optional[Dict]:
        """Detect lesson pattern in text."""
        # Try lesson patterns
        for pattern in LESSON_BOUNDARY_PATTERNS:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                groups = match.groups()
                if len(groups) >= 2:
                    return {
                        'unit': int(groups[0]),
                        'lesson': int(groups[1]),
                        'title': match.group(0)
                    }
                elif len(groups) == 1:
                    return {
                        'unit': 1,
                        'lesson': int(groups[0]),
                        'title': match.group(0)
                    }
        return None
    
    def detect_unit_boundaries(self) -> List[Dict]:
        """Detect unit/chapter boundaries."""
        units = []
        current_unit = None
        
        for page_num in range(len(self.doc)):
            text = self.extract_page_text(page_num)
            
            for pattern in UNIT_PATTERNS:
                match = re.search(pattern, text, re.IGNORECASE)
                if match:
                    unit_num = int(match.group(1))
                    
                    if current_unit and current_unit['number'] != unit_num:
                        current_unit['page_end'] = page_num - 1
                        units.append(current_unit)
                    
                    if not current_unit or current_unit['number'] != unit_num:
                        current_unit = {
                            'number': unit_num,
                            'title': match.group(0),
                            'page_start': page_num,
                            'page_end': None
                        }
                    break
        
        if current_unit:
            current_unit['page_end'] = len(self.doc) - 1
            units.append(current_unit)
            
        return units


# ============================================================================
# BOOK PROCESSOR
# ============================================================================

class BookProcessor:
    """Processes a single book and extracts content."""
    
    def __init__(self, db: DatabaseManager, extractor: PDFExtractor):
        self.db = db
        self.extractor = extractor
        
    def process_with_patterns(self) -> Dict:
        """
        Process book using pattern detection.
        Returns extraction statistics.
        """
        stats = {
            'units': 0,
            'lessons': 0,
            'sections': 0,
            'images': 0,
            'method': 'pattern'
        }
        
        # Detect lesson boundaries
        lessons = self.extractor.detect_lesson_boundaries()
        
        if not lessons:
            return None  # Pattern detection failed
        
        # Group lessons by unit
        units_dict = {}
        for lesson in lessons:
            unit_num = lesson['unit']
            if unit_num not in units_dict:
                units_dict[unit_num] = {
                    'number': unit_num,
                    'title': f"Unit {unit_num}",
                    'lessons': []
                }
            units_dict[unit_num]['lessons'].append(lesson)
        
        # Create units and lessons in database
        book_id = self.extractor.book_info['book_id']
        
        for unit_num, unit_data in sorted(units_dict.items()):
            # Insert unit
            unit_id = self.db.insert_unit(
                book_id=book_id,
                unit_number=unit_num,
                title=unit_data['title']
            )
            
            if not unit_id:
                continue
                
            stats['units'] += 1
            
            # Insert lessons
            for lesson in unit_data['lessons']:
                lesson_id = self.db.insert_lesson(
                    unit_id=unit_id,
                    lesson_code=f"{unit_num}-{lesson['lesson']}",
                    title=lesson['title'],
                    page_start=lesson['page_start'],
                    page_end=lesson['page_end']
                )
                
                if not lesson_id:
                    continue
                    
                stats['lessons'] += 1
                
                # Extract content for this lesson
                self._extract_lesson_content(lesson_id, lesson['page_start'], lesson['page_end'])
        
        return stats
    
    def process_by_pages(self, pages_per_lesson: int = PAGES_PER_LESSON) -> Dict:
        """
        Process book by dividing into page-based lessons.
        Used when pattern detection fails.
        """
        stats = {
            'units': 0,
            'lessons': 0,
            'sections': 0,
            'images': 0,
            'method': 'page-based'
        }
        
        total_pages = self.extractor.get_page_count()
        book_id = self.extractor.book_info['book_id']
        
        # Create a single unit for page-based lessons
        unit_id = self.db.insert_unit(
            book_id=book_id,
            unit_number=1,
            title="Content"
        )
        
        if not unit_id:
            return stats
            
        stats['units'] = 1
        
        # Calculate number of lessons
        num_lessons = (total_pages + pages_per_lesson - 1) // pages_per_lesson
        
        for lesson_num in range(num_lessons):
            page_start = lesson_num * pages_per_lesson
            page_end = min((lesson_num + 1) * pages_per_lesson - 1, total_pages - 1)
            
            lesson_id = self.db.insert_lesson(
                unit_id=unit_id,
                lesson_code=f"1-{lesson_num + 1}",
                title=f"Pages {page_start + 1}-{page_end + 1}",
                page_start=page_start,
                page_end=page_end
            )
            
            if not lesson_id:
                continue
                
            stats['lessons'] += 1
            
            # Extract content
            sections, images = self._extract_lesson_content(lesson_id, page_start, page_end)
            stats['sections'] += sections
            stats['images'] += images
        
        return stats
    
    def _extract_lesson_content(self, lesson_id: int, page_start: int, page_end: int) -> Tuple[int, int]:
        """Extract content (sections and images) for a lesson."""
        sections_count = 0
        images_count = 0
        
        all_text = ""
        all_images = []
        
        # Extract text and images from all pages
        for page_num in range(page_start, page_end + 1):
            text = self.extractor.extract_page_text(page_num)
            all_text += text + "\n\n"
            
            # Extract images
            images = self.extractor.extract_images_from_page(
                page_num, 
                IMAGES_OUTPUT_PATH
            )
            all_images.extend(images)
        
        # Try to detect sections
        sections = self._detect_sections(all_text)
        
        if sections:
            for order, section in enumerate(sections):
                self.db.insert_section(
                    lesson_id=lesson_id,
                    section_type=section['type'],
                    title=section['title'],
                    content=section['content'],
                    order_num=order
                )
                sections_count += 1
        else:
            # Create a single content section
            self.db.insert_section(
                lesson_id=lesson_id,
                section_type="content",
                title="Content",
                content=all_text[:5000],  # Limit content size
                order_num=0
            )
            sections_count = 1
        
        # Insert images
        for img in all_images:
            self.db.insert_image(
                lesson_id=lesson_id,
                image_path=img['path'],
                caption=f"Image from page {img['page']}",
                page_number=img['page']
            )
            images_count += 1
        
        return sections_count, images_count
    
    def _detect_sections(self, text: str) -> List[Dict]:
        """Detect sections in text based on patterns."""
        sections = []
        
        # Split text into paragraphs
        paragraphs = re.split(r'\n\s*\n', text)
        
        current_section = None
        
        for para in paragraphs:
            para = para.strip()
            if not para:
                continue
            
            # Check if this paragraph starts a new section
            detected_type = self._detect_section_type(para)
            
            if detected_type:
                # Save previous section
                if current_section:
                    sections.append(current_section)
                
                # Start new section
                current_section = {
                    'type': detected_type,
                    'title': para[:100],  # First line as title
                    'content': para
                }
            elif current_section:
                # Add to current section
                current_section['content'] += "\n\n" + para
        
        # Save last section
        if current_section:
            sections.append(current_section)
        
        return sections
    
    def _detect_section_type(self, text: str) -> Optional[str]:
        """Detect section type from text."""
        first_line = text.split('\n')[0][:100]
        
        for section_type, patterns in SECTION_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, first_line, re.IGNORECASE):
                    return section_type
        
        return None


# ============================================================================
# MAIN FUNCTIONS
# ============================================================================

def process_book(db: DatabaseManager, book_id: int, force: bool = False) -> Optional[Dict]:
    """Process a single book."""
    # Get book info
    book = db.get_book_by_id(book_id)
    if not book:
        print(f"  [ERROR] Book {book_id} not found in database")
        return None
    
    # Check if already has lessons
    if not force:
        lesson_count = db.count_lessons_for_book(book_id)
        if lesson_count > 0:
            print(f"  [SKIP] Book {book_id} already has {lesson_count} lessons")
            return None
    
    # Check PDF path
    pdf_path = book.get('pdf_path')
    if not pdf_path:
        print(f"  [ERROR] Book {book_id} has no PDF path")
        return None
    
    # Try to find PDF
    possible_paths = [
        pdf_path,
        os.path.join("PDFs", os.path.basename(pdf_path)),
        os.path.join("pdfs", os.path.basename(pdf_path)),
    ]
    
    actual_path = None
    for path in possible_paths:
        if os.path.exists(path):
            actual_path = path
            break
    
    if not actual_path:
        print(f"  [ERROR] PDF not found: {pdf_path}")
        return None
    
    # Clear existing content if forcing re-extraction
    if force:
        db.clear_book_content(book_id)
    
    # Create extractor
    extractor = PDFExtractor(actual_path, book)
    extractor.open()
    
    try:
        # Create processor
        processor = BookProcessor(db, extractor)
        
        # Try pattern-based extraction first
        stats = processor.process_with_patterns()
        
        if not stats or stats['lessons'] == 0:
            # Fall back to page-based extraction
            stats = processor.process_by_pages()
        
        return stats
        
    finally:
        extractor.close()


def main():
    """Main entry point."""
    print("=" * 70)
    print("SmartEducation - Extract Remaining Books")
    print("=" * 70)
    
    # Connect to database
    db = DatabaseManager(DB_PATH)
    db.connect()
    
    try:
        # Get books without lessons
        books_without_lessons = db.get_books_without_lessons()
        
        print(f"\nFound {len(books_without_lessons)} books without lessons")
        print(f"Book IDs: {books_without_lessons}")
        print()
        
        # Process each book
        success_count = 0
        failed_count = 0
        total_stats = {
            'units': 0,
            'lessons': 0,
            'sections': 0,
            'images': 0
        }
        
        for book_id in books_without_lessons:
            book = db.get_book_by_id(book_id)
            title = book['title'] if book else f"Book {book_id}"
            
            print(f"\n[Processing] Book {book_id}: {title}")
            
            stats = process_book(db, book_id, force=False)
            
            if stats:
                success_count += 1
                total_stats['units'] += stats.get('units', 0)
                total_stats['lessons'] += stats.get('lessons', 0)
                total_stats['sections'] += stats.get('sections', 0)
                total_stats['images'] += stats.get('images', 0)
                
                print(f"  [OK] Method: {stats.get('method', 'unknown')}")
                print(f"       Units: {stats.get('units', 0)}, Lessons: {stats.get('lessons', 0)}")
                print(f"       Sections: {stats.get('sections', 0)}, Images: {stats.get('images', 0)}")
            else:
                failed_count += 1
        
        # Print summary
        print("\n" + "=" * 70)
        print("EXTRACTION SUMMARY")
        print("=" * 70)
        print(f"Books processed successfully: {success_count}")
        print(f"Books failed: {failed_count}")
        print(f"\nTotal extracted:")
        print(f"  Units: {total_stats['units']}")
        print(f"  Lessons: {total_stats['lessons']}")
        print(f"  Sections: {total_stats['sections']}")
        print(f"  Images: {total_stats['images']}")
        
    finally:
        db.close()


if __name__ == "__main__":
    main()
