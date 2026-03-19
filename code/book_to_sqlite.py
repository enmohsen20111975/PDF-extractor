#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SmartEducation.sbs - PDF to SQLite Converter
Processes all Egyptian secondary school PDF books and stores them in a clean SQLite database.
Author: SmartEducation Team
"""

import os
import sys
import re
import json
import sqlite3
import hashlib
from pathlib import Path
from datetime import datetime
from typing import Optional, List, Dict, Tuple, Any

# Fix Windows console encoding for Arabic text
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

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

SOURCE_DATA_PATH = r"D:\My WebStie Applications\studying\sourceData"
OUTPUT_DB_PATH = "books.db"
IMAGES_OUTPUT_PATH = "content/images"

# Subject mapping (Arabic -> English)
SUBJECT_MAPPING = {
    "رياضيات": "mathematics",
    "الرياضيات": "mathematics", 
    "Mathematics": "mathematics",
    "فيزياء": "physics",
    "Physics": "physics",
    "كيمياء": "chemistry",
    "Chemistry": "chemistry",
    "أحياء": "biology",
    "Biology": "biology",
    "لغة عربية": "arabic_language",
    "لغة انجليزية": "english_language",
    "التاريخ": "history",
    "التربية الدينية": "religious_education",
    "العلوم المتكاملة": "integrated_science",
    "Integrated Science": "integrated_science",
    "فلسفة ومنطق": "philosophy_logic",
    "تربية وطنية": "national_education",
    "جغرافيا": "geography",
    "جيولوجيا": "geology",
    "النحو والصرف": "grammar_morphology",
    "برمجة وذكاء اصطناعي": "programming_ai",
    "لغة فرنسية": "french_language",
    "لغة ألمانية": "german_language",
    "لغة أسبانية": "spanish_language",
    "لغة إيطاليه": "italian_language",
    "إحصاء": "statistics",
    "أبو الفوارس عنتره": "literature_antara",
    "اوليفر تويست": "literature_oliver_twist",
    "الأيام طه حسين": "literature_taha_hussein",
}

# Section type patterns (Arabic)
SECTION_PATTERNS = {
    "objectives": [r"الأهداف", r"سوف تتعلم", r"ستتعلم", r"You will learn", r"Learning Objectives"],
    "key_terms": [r"المصطلحات", r"المفاهيم الأساسية", r"Key Terms", r"المصطلحات الأساسية"],
    "materials": [r"الأدوات", r"المواد", r"Materials Needed", r"الأدوات المطلوبة"],
    "think_and_discuss": [r"فكر وناقش", r"فكر", r"Think and Discuss", r"Think", r"ناقش"],
    "learn": [r"تعلّم", r"تعلم", r"Learn", r"الدرس"],
    "example": [r"مثال", r"Example", r"Ex\d*"],
    "try_to_solve": [r"حاول أن", r"حاول حل", r"Try to Solve", r"Try", r"تدريب"],
    "critical_thinking": [r"التفكير الناقد", r"التفكير", r"Critical Thinking", r"فكر"],
    "check_understanding": [r"تحقق من فهمك", r"اختبر فهمك", r"Check Your Understanding"],
    "exercises": [r"تمارين", r"التمارين", r"Exercises", r"أسئلة", r"تدريبات"],
    "summary": [r"الملخص", r"Summary", r"خلاصة"],
    "important_points": [r"نقاط هامة", r"Important Points", r"ملاحظات هامة"],
}

# Lesson code patterns
LESSON_PATTERNS = [
    r"(\d+)\s*[-–]\s*(\d+)",  # 1-1, 1–2
    r"Lesson\s*(\d+)\s*[-–]\s*(\d+)",  # Lesson 1-1
    r"الدرس\s*(\d+)\s*[-–]\s*(\d+)",  # الدرس 1-1
    r"(\d+)\s*/\s*(\d+)",  # 1/1
]


# ============================================================================
# DATABASE SCHEMA
# ============================================================================

CREATE_TABLES_SQL = """
-- Books table
CREATE TABLE IF NOT EXISTS books (
    book_id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    grade TEXT,
    subject TEXT,
    language TEXT DEFAULT 'ar',
    pdf_path TEXT,
    total_pages INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Units table
CREATE TABLE IF NOT EXISTS units (
    unit_id INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id INTEGER,
    unit_number INTEGER,
    title TEXT,
    page_start INTEGER,
    page_end INTEGER,
    FOREIGN KEY (book_id) REFERENCES books(book_id)
);

-- Lessons table
CREATE TABLE IF NOT EXISTS lessons (
    lesson_id INTEGER PRIMARY KEY AUTOINCREMENT,
    unit_id INTEGER,
    lesson_code TEXT,
    title TEXT,
    page_start INTEGER,
    page_end INTEGER,
    FOREIGN KEY (unit_id) REFERENCES units(unit_id)
);

-- Sections table
CREATE TABLE IF NOT EXISTS sections (
    section_id INTEGER PRIMARY KEY AUTOINCREMENT,
    lesson_id INTEGER,
    section_type TEXT,
    title TEXT,
    content TEXT,
    order_num INTEGER,
    FOREIGN KEY (lesson_id) REFERENCES lessons(lesson_id)
);

-- Examples table
CREATE TABLE IF NOT EXISTS examples (
    example_id INTEGER PRIMARY KEY AUTOINCREMENT,
    section_id INTEGER,
    example_number INTEGER,
    question TEXT,
    solution TEXT,
    FOREIGN KEY (section_id) REFERENCES sections(section_id)
);

-- Exercises table
CREATE TABLE IF NOT EXISTS exercises (
    exercise_id INTEGER PRIMARY KEY AUTOINCREMENT,
    lesson_id INTEGER,
    exercise_type TEXT,
    question TEXT,
    options TEXT,
    answer TEXT,
    FOREIGN KEY (lesson_id) REFERENCES lessons(lesson_id)
);

-- Images table
CREATE TABLE IF NOT EXISTS images (
    image_id INTEGER PRIMARY KEY AUTOINCREMENT,
    lesson_id INTEGER,
    image_path TEXT,
    caption TEXT,
    page_number INTEGER,
    FOREIGN KEY (lesson_id) REFERENCES lessons(lesson_id)
);

-- Equations table
CREATE TABLE IF NOT EXISTS equations (
    eq_id INTEGER PRIMARY KEY AUTOINCREMENT,
    section_id INTEGER,
    latex TEXT,
    description TEXT,
    FOREIGN KEY (section_id) REFERENCES sections(section_id)
);

-- Key terms table (for definitions and important concepts)
CREATE TABLE IF NOT EXISTS key_terms (
    term_id INTEGER PRIMARY KEY AUTOINCREMENT,
    lesson_id INTEGER,
    term TEXT,
    definition TEXT,
    FOREIGN KEY (lesson_id) REFERENCES lessons(lesson_id)
);

-- Table of contents cache
CREATE TABLE IF NOT EXISTS toc_cache (
    toc_id INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id INTEGER,
    raw_text TEXT,
    parsed_json TEXT,
    FOREIGN KEY (book_id) REFERENCES books(book_id)
);
"""

CREATE_INDEXES_SQL = """
CREATE INDEX IF NOT EXISTS idx_lessons_code ON lessons(lesson_code);
CREATE INDEX IF NOT EXISTS idx_sections_type ON sections(section_type);
CREATE INDEX IF NOT EXISTS idx_books_grade_subject ON books(grade, subject);
"""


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
            
    def create_tables(self):
        """Create all tables."""
        self.cursor.executescript(CREATE_TABLES_SQL)
        self.cursor.executescript(CREATE_INDEXES_SQL)
        self.conn.commit()
        
    def insert_book(self, title: str, grade: str, subject: str, language: str, 
                    pdf_path: str, total_pages: int) -> int:
        """Insert a book and return its ID."""
        self.cursor.execute("""
            INSERT INTO books (title, grade, subject, language, pdf_path, total_pages)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (title, grade, subject, language, pdf_path, total_pages))
        self.conn.commit()
        return self.cursor.lastrowid
        
    def insert_unit(self, book_id: int, unit_number: int, title: str, 
                    page_start: int, page_end: int) -> int:
        """Insert a unit and return its ID."""
        self.cursor.execute("""
            INSERT INTO units (book_id, unit_number, title, page_start, page_end)
            VALUES (?, ?, ?, ?, ?)
        """, (book_id, unit_number, title, page_start, page_end))
        self.conn.commit()
        return self.cursor.lastrowid
        
    def insert_lesson(self, unit_id: int, lesson_code: str, title: str,
                      page_start: int, page_end: int) -> int:
        """Insert a lesson and return its ID."""
        self.cursor.execute("""
            INSERT INTO lessons (unit_id, lesson_code, title, page_start, page_end)
            VALUES (?, ?, ?, ?, ?)
        """, (unit_id, lesson_code, title, page_start, page_end))
        self.conn.commit()
        return self.cursor.lastrowid
        
    def insert_section(self, lesson_id: int, section_type: str, title: str,
                       content: str, order_num: int) -> int:
        """Insert a section and return its ID."""
        self.cursor.execute("""
            INSERT INTO sections (lesson_id, section_type, title, content, order_num)
            VALUES (?, ?, ?, ?, ?)
        """, (lesson_id, section_type, title, content, order_num))
        self.conn.commit()
        return self.cursor.lastrowid
        
    def insert_example(self, section_id: int, example_number: int, 
                       question: str, solution: str) -> int:
        """Insert an example and return its ID."""
        self.cursor.execute("""
            INSERT INTO examples (section_id, example_number, question, solution)
            VALUES (?, ?, ?, ?)
        """, (section_id, example_number, question, solution))
        self.conn.commit()
        return self.cursor.lastrowid
        
    def insert_exercise(self, lesson_id: int, exercise_type: str, question: str,
                        options: str, answer: str) -> int:
        """Insert an exercise and return its ID."""
        self.cursor.execute("""
            INSERT INTO exercises (lesson_id, exercise_type, question, options, answer)
            VALUES (?, ?, ?, ?, ?)
        """, (lesson_id, exercise_type, question, options, answer))
        self.conn.commit()
        return self.cursor.lastrowid
        
    def insert_image(self, lesson_id: int, image_path: str, caption: str, 
                     page_number: int) -> int:
        """Insert an image reference and return its ID."""
        self.cursor.execute("""
            INSERT INTO images (lesson_id, image_path, caption, page_number)
            VALUES (?, ?, ?, ?)
        """, (lesson_id, image_path, caption, page_number))
        self.conn.commit()
        return self.cursor.lastrowid
        
    def insert_equation(self, section_id: int, latex: str, description: str) -> int:
        """Insert an equation and return its ID."""
        self.cursor.execute("""
            INSERT INTO equations (section_id, latex, description)
            VALUES (?, ?, ?)
        """, (section_id, latex, description))
        self.conn.commit()
        return self.cursor.lastrowid
        
    def insert_key_term(self, lesson_id: int, term: str, definition: str) -> int:
        """Insert a key term and return its ID."""
        self.cursor.execute("""
            INSERT INTO key_terms (lesson_id, term, definition)
            VALUES (?, ?, ?)
        """, (lesson_id, term, definition))
        self.conn.commit()
        return self.cursor.lastrowid
        
    def get_stats(self) -> Dict[str, int]:
        """Get database statistics."""
        stats = {}
        tables = ['books', 'units', 'lessons', 'sections', 'examples', 
                  'exercises', 'images', 'equations', 'key_terms']
        for table in tables:
            self.cursor.execute(f"SELECT COUNT(*) FROM {table}")
            stats[table] = self.cursor.fetchone()[0]
        return stats


# ============================================================================
# PDF PROCESSOR
# ============================================================================

class PDFProcessor:
    """Processes PDF files and extracts content."""
    
    def __init__(self, pdf_path: str, db: DatabaseManager, images_path: str):
        self.pdf_path = pdf_path
        self.db = db
        self.images_path = images_path
        self.doc = None
        self.book_id = None
        self.total_pages = 0
        self.images_extracted = 0
        
    def open(self):
        """Open the PDF document."""
        self.doc = fitz.open(self.pdf_path)
        self.total_pages = len(self.doc)
        
    def close(self):
        """Close the PDF document."""
        if self.doc:
            self.doc.close()
            
    def extract_metadata(self) -> Dict[str, str]:
        """Extract book metadata from path and filename."""
        path = Path(self.pdf_path)
        parts = path.parts
        
        # Extract grade from path
        grade = "unknown"
        for part in parts:
            if "Grade 10" in part or "grade-10" in part.lower():
                grade = "grade-10"
                break
            elif "Grade 11" in part or "grade-11" in part.lower():
                grade = "grade-11"
                break
            elif "Grade 12" in part or "grade-12" in part.lower():
                grade = "grade-12"
                break
                
        # Extract language from path
        language = "ar"
        for part in parts:
            if "Arabic" in part:
                language = "ar"
                break
            elif "English" in part:
                language = "en"
                break
            elif "French" in part:
                language = "fr"
                break
                
        # Extract subject from filename and path
        filename = path.stem
        subject = "unknown"
        
        # Try to match from mapping
        for arabic_name, english_name in SUBJECT_MAPPING.items():
            if arabic_name in filename or arabic_name in str(path):
                subject = english_name
                break
                
        # Clean up title
        title = filename.replace("_Arabic", "").replace("_English", "").replace("_French", "")
        title = title.replace("_arabic", "").replace("_english", "").replace("_french", "")
        
        return {
            "title": title,
            "grade": grade,
            "subject": subject,
            "language": language,
            "pdf_path": str(self.pdf_path),
            "total_pages": self.total_pages
        }
        
    def extract_text_from_page(self, page_num: int) -> str:
        """Extract text from a specific page."""
        page = self.doc[page_num]
        return page.get_text()
        
    def extract_all_text(self) -> List[Tuple[int, str]]:
        """Extract text from all pages."""
        pages_text = []
        for page_num in range(self.total_pages):
            text = self.extract_text_from_page(page_num)
            pages_text.append((page_num, text))
        return pages_text
        
    def find_table_of_contents(self) -> Optional[List[Tuple[int, str]]]:
        """Find and extract table of contents pages."""
        toc_pages = []
        
        # Look for TOC in first 15 pages
        for page_num in range(min(15, self.total_pages)):
            text = self.extract_text_from_page(page_num)
            
            # Check for TOC indicators
            toc_indicators = ["المحتويات", "الفهرس", "Contents", "جدول المحتويات"]
            if any(indicator in text for indicator in toc_indicators):
                toc_pages.append((page_num, text))
                
        return toc_pages if toc_pages else None
        
    def parse_toc(self, toc_pages: List[Tuple[int, str]]) -> List[Dict]:
        """Parse table of contents to extract units and lessons."""
        toc_entries = []
        
        for page_num, text in toc_pages:
            lines = text.split('\n')
            
            for line in lines:
                line = line.strip()
                if not line:
                    continue
                    
                # Try to detect unit patterns
                unit_match = re.search(r"(?:الوحدة|Unit)\s*(\d+)", line, re.IGNORECASE)
                if unit_match:
                    toc_entries.append({
                        "type": "unit",
                        "number": int(unit_match.group(1)),
                        "title": line,
                        "page": None
                    })
                    continue
                    
                # Try to detect lesson patterns
                for pattern in LESSON_PATTERNS:
                    lesson_match = re.search(pattern, line)
                    if lesson_match:
                        groups = lesson_match.groups()
                        if len(groups) >= 2:
                            toc_entries.append({
                                "type": "lesson",
                                "unit": int(groups[0]),
                                "lesson": int(groups[1]),
                                "code": f"{groups[0]}-{groups[1]}",
                                "title": line,
                                "page": None
                            })
                            break
                            
        return toc_entries
        
    def extract_images_from_page(self, page_num: int, book_title: str) -> List[Dict]:
        """Extract images from a specific page."""
        page = self.doc[page_num]
        images = []
        
        image_list = page.get_images(full=True)
        
        for img_index, img in enumerate(image_list):
            try:
                xref = img[0]
                base_image = self.doc.extract_image(xref)
                
                if base_image:
                    image_bytes = base_image["image"]
                    image_ext = base_image["ext"]
                    
                    # Skip small images (likely icons or decorations)
                    if len(image_bytes) < 1000:
                        continue
                        
                    # Create unique filename
                    safe_title = re.sub(r'[^\w\s-]', '', book_title)[:30]
                    safe_title = re.sub(r'[-\s]+', '_', safe_title)
                    image_filename = f"{safe_title}_page{page_num+1}_img{img_index+1}.{image_ext}"
                    
                    # Create grade/subject folder
                    metadata = self.extract_metadata()
                    folder_path = Path(self.images_path) / metadata['grade'] / metadata['subject']
                    folder_path.mkdir(parents=True, exist_ok=True)
                    
                    image_path = folder_path / image_filename
                    
                    # Save image
                    with open(image_path, 'wb') as f:
                        f.write(image_bytes)
                        
                    # Get image dimensions
                    try:
                        pil_image = Image.open(image_path)
                        width, height = pil_image.size
                        pil_image.close()
                    except:
                        width, height = 0, 0
                        
                    images.append({
                        "path": str(image_path),
                        "relative_path": str(image_path.relative_to(self.images_path)),
                        "page": page_num + 1,
                        "width": width,
                        "height": height
                    })
                    
                    self.images_extracted += 1
                    
            except Exception as e:
                print(f"  Warning: Could not extract image {img_index} from page {page_num+1}: {e}")
                
        return images
        
    def extract_all_images(self, book_title: str) -> Dict[int, List[Dict]]:
        """Extract all images from the PDF."""
        all_images = {}
        
        for page_num in range(self.total_pages):
            images = self.extract_images_from_page(page_num, book_title)
            if images:
                all_images[page_num + 1] = images
                
            # Progress indicator
            if (page_num + 1) % 50 == 0:
                print(f"    Processed {page_num + 1}/{self.total_pages} pages for images...")
                
        return all_images
        
    def detect_section_type(self, text: str) -> Optional[str]:
        """Detect the type of section from text."""
        for section_type, patterns in SECTION_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, text, re.IGNORECASE):
                    return section_type
        return None
        
    def extract_lesson_code(self, text: str) -> Optional[str]:
        """Extract lesson code from text."""
        for pattern in LESSON_PATTERNS:
            match = re.search(pattern, text)
            if match:
                groups = match.groups()
                if len(groups) >= 2:
                    return f"{groups[0]}-{groups[1]}"
        return None
        
    def process_book(self) -> Dict[str, Any]:
        """Process the entire book and store in database."""
        print(f"\n{'='*60}")
        print(f"Processing: {self.pdf_path}")
        print(f"{'='*60}")
        
        # Open PDF
        self.open()
        
        # Extract metadata
        metadata = self.extract_metadata()
        print(f"  Title: {metadata['title']}")
        print(f"  Grade: {metadata['grade']}")
        print(f"  Subject: {metadata['subject']}")
        print(f"  Language: {metadata['language']}")
        print(f"  Pages: {metadata['total_pages']}")
        
        # Insert book into database
        self.book_id = self.db.insert_book(
            metadata['title'],
            metadata['grade'],
            metadata['subject'],
            metadata['language'],
            metadata['pdf_path'],
            metadata['total_pages']
        )
        print(f"  Book ID: {self.book_id}")
        
        # Find table of contents
        print("  Searching for table of contents...")
        toc_pages = self.find_table_of_contents()
        
        if toc_pages:
            print(f"  Found TOC on {len(toc_pages)} page(s)")
            toc_entries = self.parse_toc(toc_pages)
            print(f"  Parsed {len(toc_entries)} TOC entries")
        else:
            print("  No TOC found, will auto-detect structure")
            toc_entries = []
            
        # Extract all text
        print("  Extracting text from all pages...")
        all_text = self.extract_all_text()
        
        # Extract images
        print("  Extracting images...")
        all_images = self.extract_all_images(metadata['title'])
        print(f"  Extracted {self.images_extracted} images")
        
        # Process content structure
        print("  Processing content structure...")
        stats = self.process_content_structure(all_text, all_images, toc_entries)
        
        # Close PDF
        self.close()
        
        return {
            "book_id": self.book_id,
            "title": metadata['title'],
            "images_extracted": self.images_extracted,
            **stats
        }
        
    def process_content_structure(self, pages_text: List[Tuple[int, str]], 
                                   all_images: Dict[int, List[Dict]],
                                   toc_entries: List[Dict]) -> Dict[str, int]:
        """Process and store content structure."""
        units_count = 0
        lessons_count = 0
        sections_count = 0
        examples_count = 0
        exercises_count = 0
        
        current_unit_id = None
        current_lesson_id = None
        current_section_id = None
        
        unit_number = 0
        lesson_counter = {}
        section_order = 0
        
        # Simple structure detection based on content analysis
        accumulated_text = ""
        page_ranges = {}
        
        for page_num, text in pages_text:
            accumulated_text += text + "\n"
            
            # Detect unit headers
            unit_match = re.search(r"(?:الوحدة|Unit)\s*(\d+)", text, re.IGNORECASE)
            if unit_match:
                unit_number = int(unit_match.group(1))
                unit_title = text[:100].replace('\n', ' ').strip()
                
                # Insert unit
                current_unit_id = self.db.insert_unit(
                    self.book_id, unit_number, unit_title, page_num + 1, page_num + 1
                )
                units_count += 1
                lesson_counter[unit_number] = 0
                print(f"    Unit {unit_number} found on page {page_num + 1}")
                
            # Detect lesson headers
            lesson_code = self.extract_lesson_code(text)
            if lesson_code and current_unit_id:
                try:
                    unit_part, lesson_part = map(int, lesson_code.split('-'))
                    
                    # Create new lesson
                    lesson_title = text[:100].replace('\n', ' ').strip()
                    current_lesson_id = self.db.insert_lesson(
                        current_unit_id, lesson_code, lesson_title, page_num + 1, page_num + 1
                    )
                    lessons_count += 1
                    section_order = 0
                    print(f"      Lesson {lesson_code} found on page {page_num + 1}")
                    
                    # Store images for this lesson
                    if page_num + 1 in all_images:
                        for img in all_images[page_num + 1]:
                            self.db.insert_image(
                                current_lesson_id,
                                img['relative_path'],
                                "",
                                img['page']
                            )
                            
                except Exception as e:
                    pass
                    
            # Detect sections
            section_type = self.detect_section_type(text)
            if section_type and current_lesson_id:
                section_order += 1
                
                # Extract section content (simplified - just use the text)
                section_content = text[:2000]  # Limit content size
                
                current_section_id = self.db.insert_section(
                    current_lesson_id,
                    section_type,
                    section_type.replace('_', ' ').title(),
                    section_content,
                    section_order
                )
                sections_count += 1
                
                # Detect examples within sections
                if section_type == "example":
                    example_matches = re.findall(r'(?:مثال|Example)\s*(\d+)', text, re.IGNORECASE)
                    for ex_num in example_matches:
                        self.db.insert_example(
                            current_section_id,
                            int(ex_num),
                            section_content[:500],
                            ""
                        )
                        examples_count += 1
                        
                # Detect exercises
                if section_type in ["exercises", "check_understanding"]:
                    # Split by question markers
                    questions = re.split(r'(?:سؤال|Question|\d+\s*\.)', text)
                    for q in questions[1:4]:  # Limit to first 3 questions
                        if q.strip():
                            self.db.insert_exercise(
                                current_lesson_id,
                                section_type,
                                q.strip()[:500],
                                "",
                                ""
                            )
                            exercises_count += 1
                            
        return {
            "units": units_count,
            "lessons": lessons_count,
            "sections": sections_count,
            "examples": examples_count,
            "exercises": exercises_count
        }


# ============================================================================
# MAIN PROCESSOR
# ============================================================================

class BookProcessor:
    """Main processor that handles all PDFs in a folder."""
    
    def __init__(self, source_path: str, db_path: str, images_path: str):
        self.source_path = Path(source_path)
        self.db_path = db_path
        self.images_path = images_path
        self.db = None
        self.failed_books = []  # Track failed books
        self.failed_log_path = "failed_books.log"
        
    def find_all_pdfs(self) -> List[Path]:
        """Find all PDF files in the source directory."""
        pdfs = list(self.source_path.rglob("*.pdf"))
        # Filter out meta files and duplicates
        pdfs = [p for p in pdfs if not p.name.endswith('.meta.pdf')]
        return sorted(pdfs)
        
    def process_all(self):
        """Process all PDFs and create the database."""
        print("\n" + "="*70)
        print("  SmartEducation.sbs - PDF to SQLite Converter")
        print("  Processing Egyptian Secondary School Books")
        print("="*70)
        
        # Create images directory
        Path(self.images_path).mkdir(parents=True, exist_ok=True)
        
        # Initialize database
        self.db = DatabaseManager(self.db_path)
        self.db.connect()
        self.db.create_tables()
        print(f"\nDatabase created: {self.db_path}")
        
        # Find all PDFs
        pdfs = self.find_all_pdfs()
        print(f"\nFound {len(pdfs)} PDF files to process")
        
        # Process each PDF
        results = []
        for i, pdf_path in enumerate(pdfs, 1):
            print(f"\n[{i}/{len(pdfs)}] ", end="")
            
            try:
                processor = PDFProcessor(str(pdf_path), self.db, self.images_path)
                result = processor.process_book()
                results.append(result)
            except Exception as e:
                error_msg = str(e).replace('\n', ' ')
                print(f"  ERROR processing {pdf_path.name}: {error_msg}")
                self.failed_books.append({
                    "path": str(pdf_path),
                    "error": error_msg
                })
                continue
                
        # Save failed books to log file
        self.save_failed_log()
        
        # Print final statistics
        self.print_final_stats(results)
        
        # Close database
        self.db.close()
        
    def save_failed_log(self):
        """Save failed books to a log file."""
        if self.failed_books:
            with open(self.failed_log_path, 'w', encoding='utf-8') as f:
                f.write("="*70 + "\n")
                f.write("FAILED BOOKS LOG\n")
                f.write(f"Generated: {datetime.now().isoformat()}\n")
                f.write("="*70 + "\n\n")
                for i, book in enumerate(self.failed_books, 1):
                    f.write(f"[{i}] {book['path']}\n")
                    f.write(f"    Error: {book['error']}\n\n")
            print(f"\n  Failed books saved to: {self.failed_log_path}")
        
    def print_final_stats(self, results: List[Dict]):
        """Print final statistics."""
        print("\n" + "="*70)
        print("  PROCESSING COMPLETE!")
        print("="*70)
        
        total_images = sum(r.get('images_extracted', 0) for r in results)
        total_lessons = sum(r.get('lessons', 0) for r in results)
        total_sections = sum(r.get('sections', 0) for r in results)
        total_examples = sum(r.get('examples', 0) for r in results)
        total_exercises = sum(r.get('exercises', 0) for r in results)
        
        print(f"\n  Database created successfully!")
        print(f"  Location: {os.path.abspath(self.db_path)}")
        print(f"\n  Statistics:")
        print(f"    - Books processed: {len(results)}")
        print(f"    - Lessons extracted: {total_lessons}")
        print(f"    - Sections extracted: {total_sections}")
        print(f"    - Examples extracted: {total_examples}")
        print(f"    - Exercises extracted: {total_exercises}")
        print(f"    - Images extracted: {total_images}")
        
        # Print sample query
        print(f"\n  Sample Query:")
        print(f"    sqlite3 {self.db_path}")
        print(f"    SELECT * FROM lessons WHERE lesson_code = '1-1';")
        print(f"    SELECT * FROM books WHERE grade = 'grade-10';")
        
        print("\n" + "="*70)


# ============================================================================
# ENTRY POINT
# ============================================================================

def main():
    """Main entry point."""
    processor = BookProcessor(
        source_path=SOURCE_DATA_PATH,
        db_path=OUTPUT_DB_PATH,
        images_path=IMAGES_OUTPUT_PATH
    )
    
    try:
        processor.process_all()
    except KeyboardInterrupt:
        print("\n\nProcessing interrupted by user.")
    except Exception as e:
        print(f"\n\nError: {e}")
        raise


if __name__ == "__main__":
    main()
