#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Extract Books by Page Ranges
For books without standard lesson patterns, create lessons based on page ranges and content detection.
Author: SmartEducation Team
"""

import os
import sys
import sqlite3
import re
import json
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

DB_PATH = "books.db"
IMAGES_OUTPUT_PATH = "content/images"

# Content detection patterns for lesson boundaries
LESSON_BOUNDARY_PATTERNS = [
    # Arabic patterns
    r"الدرس\s*(\d+)",
    r"درس\s*(\d+)",
    r"وحدة\s*(\d+)",
    r"فصل\s*(\d+)",
    r"باب\s*(\d+)",
    r"موضوع\s*(\d+)",
    
    # English patterns
    r"Lesson\s*(\d+)",
    r"Unit\s*(\d+)",
    r"Chapter\s*(\d+)",
    r"Topic\s*(\d+)",
    r"Section\s*(\d+)",
    
    # French patterns
    r"Le[cç]on\s*(\d+)",
    r"Unit[eé]\s*(\d+)",
    r"Chapitre\s*(\d+)",
    r"Th[eè]me\s*(\d+)",
    
    # Numbered sections
    r"^\s*(\d+)\s*[\.\-]",
    r"^\s*(\d+)\s*$",
]

# Section type patterns
SECTION_PATTERNS = {
    "objectives": [r"الأهداف", r"سوف تتعلم", r"ستتعلم", r"You will learn", r"Learning Objectives", r"Objectifs"],
    "key_terms": [r"المصطلحات", r"المفاهيم", r"Key Terms", r"Termes clés", r"Vocabulaire"],
    "think_and_discuss": [r"فكر وناقش", r"Think and Discuss", r"Réfléchissez"],
    "learn": [r"تعلّم", r"تعلم", r"Learn", r"Apprendre"],
    "example": [r"مثال", r"Example", r"Exemple"],
    "exercises": [r"تمارين", r"التمارين", r"Exercises", r"أسئلة", r"Exercices"],
    "summary": [r"الملخص", r"Summary", r"Résumé", r"خلاصة"],
}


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
        self.conn = sqlite3.connect(self.db_path)
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.cursor = self.conn.cursor()
        
    def close(self):
        if self.conn:
            self.conn.close()
            
    def get_book_by_id(self, book_id: int) -> Optional[Dict]:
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
        self.cursor.execute("""
            SELECT b.book_id 
            FROM books b
            LEFT JOIN units u ON b.book_id = u.book_id
            LEFT JOIN lessons l ON u.unit_id = l.unit_id
            GROUP BY b.book_id
            HAVING COUNT(l.lesson_id) = 0
        """)
        return [row[0] for row in self.cursor.fetchall()]
    
    def insert_unit(self, book_id: int, unit_number: int, title: str) -> int:
        self.cursor.execute(
            "INSERT OR IGNORE INTO units (book_id, unit_number, title) VALUES (?, ?, ?)",
            (book_id, unit_number, title)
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
        self.cursor.execute(
            """INSERT INTO images 
               (lesson_id, image_path, caption, page_number) 
               VALUES (?, ?, ?, ?)""",
            (lesson_id, image_path, caption, page_number)
        )
        self.conn.commit()
        return self.cursor.lastrowid


# ============================================================================
# PDF PROCESSOR
# ============================================================================

class PDFProcessor:
    """Processes a single PDF book using page-based lesson detection."""
    
    def __init__(self, book_info: Dict, db: DatabaseManager, images_path: str):
        self.book_info = book_info
        self.db = db
        self.images_path = images_path
        self.doc = None
        
    def detect_section_type(self, text: str) -> Optional[str]:
        for section_type, patterns in SECTION_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, text, re.IGNORECASE):
                    return section_type
        return None
        
    def extract_images_from_page(self, page, page_num: int) -> List[Dict]:
        images = []
        try:
            image_list = page.get_images(full=True)
            
            for img_index, img in enumerate(image_list):
                try:
                    xref = img[0]
                    base_image = self.doc.extract_image(xref)
                    
                    if base_image:
                        image_bytes = base_image["image"]
                        image_ext = base_image["ext"]
                        
                        # Skip small images
                        if len(image_bytes) < 500:
                            continue
                        
                        # Create folder
                        grade_folder = self.book_info['grade']
                        subject_folder = self.book_info['subject']
                        folder_path = Path(self.images_path) / grade_folder / subject_folder
                        folder_path.mkdir(parents=True, exist_ok=True)
                        
                        # Generate filename
                        safe_title = re.sub(r'[^\w\s-]', '', self.book_info['title'][:30])
                        safe_title = re.sub(r'[-\s]+', '_', safe_title)
                        filename = f"{safe_title}_page{page_num + 1}_img{img_index + 1}.{image_ext}"
                        filepath = folder_path / filename
                        
                        # Save image
                        with open(filepath, 'wb') as f:
                            f.write(image_bytes)
                        
                        relative_path = str(filepath.relative_to(Path(self.images_path).parent))
                        
                        images.append({
                            'relative_path': relative_path,
                            'page': page_num + 1
                        })
                        
                except Exception:
                    continue
        except Exception:
            pass
        return images
        
    def find_lesson_boundaries(self) -> List[Dict]:
        """Find lesson boundaries based on content patterns."""
        total_pages = len(self.doc)
        lessons = []
        
        for page_num in range(total_pages):
            page = self.doc[page_num]
            text = page.get_text()
            
            # Check for lesson boundary patterns
            for pattern in LESSON_BOUNDARY_PATTERNS:
                matches = re.finditer(pattern, text, re.IGNORECASE | re.MULTILINE)
                for match in matches:
                    try:
                        lesson_num = int(match.group(1))
                        lessons.append({
                            'page': page_num,
                            'lesson_num': lesson_num,
                            'text': text[:200]
                        })
                        break
                    except:
                        continue
        
        return lessons
        
    def process_book(self) -> Dict:
        """Process the PDF and extract content using page-based approach."""
        pdf_path = self.book_info['pdf_path']
        
        if not os.path.exists(pdf_path):
            raise FileNotFoundError(f"PDF not found: {pdf_path}")
        
        self.doc = fitz.open(pdf_path)
        total_pages = len(self.doc)
        
        print(f"\nProcessing: {self.book_info['title']}")
        print(f"  Book ID: {self.book_info['book_id']}")
        print(f"  Pages: {total_pages}")
        
        # Extract all images
        print(f"  Extracting images...")
        all_images = {}
        for page_num in range(total_pages):
            try:
                page = self.doc[page_num]
                page_images = self.extract_images_from_page(page, page_num)
                if page_images:
                    all_images[page_num + 1] = page_images
            except Exception:
                continue
        
        total_images = sum(len(imgs) for imgs in all_images.values())
        print(f"  Found {total_images} images")
        
        # Find lesson boundaries
        lesson_boundaries = self.find_lesson_boundaries()
        
        units_count = 0
        lessons_count = 0
        sections_count = 0
        
        # Create a default unit
        unit_id = self.db.insert_unit(
            self.book_info['book_id'],
            1,
            f"Unit 1"
        )
        if unit_id:
            units_count = 1
        
        if lesson_boundaries:
            # Sort by page
            lesson_boundaries.sort(key=lambda x: x['page'])
            
            # Create lessons from boundaries
            for i, boundary in enumerate(lesson_boundaries):
                lesson_num = boundary['lesson_num']
                page_num = boundary['page']
                
                # Determine page range
                if i + 1 < len(lesson_boundaries):
                    page_end = lesson_boundaries[i + 1]['page']
                else:
                    page_end = total_pages - 1
                
                lesson_code = f"1-{lesson_num}"
                lesson_title = f"Lesson {lesson_code}"
                
                lesson_id = self.db.insert_lesson(
                    unit_id,
                    lesson_code,
                    lesson_title,
                    page_num + 1,
                    page_end + 1
                )
                
                if lesson_id:
                    lessons_count += 1
                    print(f"    Lesson {lesson_code} on pages {page_num + 1}-{page_end + 1}")
                    
                    # Store images for this lesson
                    for p in range(page_num + 1, page_end + 2):
                        if p in all_images:
                            for img in all_images[p]:
                                self.db.insert_image(
                                    lesson_id,
                                    img['relative_path'],
                                    "",
                                    img['page']
                                )
                    
                    # Extract sections from lesson pages
                    section_order = 0
                    for p in range(page_num, min(page_end + 1, total_pages)):
                        try:
                            page = self.doc[p]
                            text = page.get_text()
                            
                            section_type = self.detect_section_type(text)
                            if section_type:
                                section_order += 1
                                section_content = text[:2000]
                                
                                self.db.insert_section(
                                    lesson_id,
                                    section_type,
                                    section_type.replace('_', ' ').title(),
                                    section_content,
                                    section_order
                                )
                                sections_count += 1
                        except Exception:
                            continue
        else:
            # No lesson boundaries found - create lessons based on page ranges
            print(f"  No lesson patterns found - creating page-based lessons")
            
            # Create lessons for every10-15 pages
            pages_per_lesson = 15
            lesson_num = 1
            
            for start_page in range(0, total_pages, pages_per_lesson):
                end_page = min(start_page + pages_per_lesson, total_pages)
                
                lesson_code = f"1-{lesson_num}"
                lesson_title = f"Lesson {lesson_code}"
                
                lesson_id = self.db.insert_lesson(
                    unit_id,
                    lesson_code,
                    lesson_title,
                    start_page + 1,
                    end_page
                )
                
                if lesson_id:
                    lessons_count += 1
                    print(f"    Lesson {lesson_code} on pages {start_page + 1}-{end_page}")
                    
                    # Store images for this lesson
                    for p in range(start_page + 1, end_page + 1):
                        if p in all_images:
                            for img in all_images[p]:
                                self.db.insert_image(
                                    lesson_id,
                                    img['relative_path'],
                                    "",
                                    img['page']
                                )
                    
                    # Extract sections
                    section_order = 0
                    for p in range(start_page, end_page):
                        try:
                            page = self.doc[p]
                            text = page.get_text()
                            
                            section_type = self.detect_section_type(text)
                            if section_type:
                                section_order += 1
                                section_content = text[:2000]
                                
                                self.db.insert_section(
                                    lesson_id,
                                    section_type,
                                    section_type.replace('_', ' ').title(),
                                    section_content,
                                    section_order
                                )
                                sections_count += 1
                        except Exception:
                            continue
                
                lesson_num += 1
        
        self.doc.close()
        
        result = {
            "book_id": self.book_info['book_id'],
            "title": self.book_info['title'],
            "units": units_count,
            "lessons": lessons_count,
            "sections": sections_count,
            "images_extracted": total_images
        }
        
        print(f"  Results: {units_count} units, {lessons_count} lessons, {sections_count} sections, {total_images} images")
        
        return result


# ============================================================================
# MAIN PROCESSOR
# ============================================================================

class BatchProcessor:
    """Main processor that handles all remaining books."""
    
    def __init__(self, db_path: str, images_path: str):
        self.db_path = db_path
        self.images_path = images_path
        self.db = None
        self.failed_books = []
        self.success_log = []
        
    def process_remaining(self):
        """Process all books that don't have lessons."""
        print("\n" + "="*70)
        print("  Extract Books by Page Ranges")
        print("  Processing books without content")
        print("="*70)
        
        # Create images directory
        Path(self.images_path).mkdir(parents=True, exist_ok=True)
        
        # Connect to database
        self.db = DatabaseManager(self.db_path)
        self.db.connect()
        
        # Get books without lessons
        books_without_lessons = self.db.get_books_without_lessons()
        print(f"\nFound {len(books_without_lessons)} books without lessons")
        
        if not books_without_lessons:
            print("\nAll books already have content extracted!")
            self.db.close()
            return
        
        # Process each book
        results = []
        for i, book_id in enumerate(books_without_lessons, 1):
            print(f"\n[{i}/{len(books_without_lessons)}] Processing Book ID {book_id}")
            
            try:
                book_info = self.db.get_book_by_id(book_id)
                if not book_info:
                    print(f"  ERROR: Book ID {book_id} not found in database")
                    self.failed_books.append({
                        "book_id": book_id,
                        "error": "Book not found in database"
                    })
                    continue
                
                if not book_info['pdf_path']:
                    error_msg = "No PDF path in database"
                    print(f"  ERROR: {error_msg}")
                    self.failed_books.append({
                        "book_id": book_id,
                        "title": book_info['title'],
                        "error": error_msg
                    })
                    continue
                    
                if not os.path.exists(book_info['pdf_path']):
                    error_msg = f"PDF not found: {book_info['pdf_path']}"
                    print(f"  ERROR: {error_msg}")
                    self.failed_books.append({
                        "book_id": book_id,
                        "title": book_info['title'],
                        "error": error_msg
                    })
                    continue
                
                processor = PDFProcessor(book_info, self.db, self.images_path)
                result = processor.process_book()
                results.append(result)
                self.success_log.append({
                    "book_id": book_id,
                    "title": book_info['title'],
                    "lessons": result['lessons'],
                    "images": result['images_extracted']
                })
                
            except Exception as e:
                error_msg = str(e).replace('\n', ' ')
                print(f"  ERROR: {error_msg}")
                self.failed_books.append({
                    "book_id": book_id,
                    "error": error_msg
                })
                continue
        
        # Save logs
        self.save_logs()
        
        # Print final statistics
        self.print_final_stats(results)
        
        # Close database
        self.db.close()
        
    def save_logs(self):
        """Save success and failure logs."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        if self.failed_books:
            failed_log_path = f"failed_page_extraction_{timestamp}.log"
            with open(failed_log_path, 'w', encoding='utf-8') as f:
                f.write("="*70 + "\n")
                f.write("FAILED EXTRACTION LOG\n")
                f.write(f"Generated: {datetime.now().isoformat()}\n")
                f.write("="*70 + "\n\n")
                for i, book in enumerate(self.failed_books, 1):
                    f.write(f"[{i}] Book ID {book.get('book_id', 'Unknown')}\n")
                    if 'title' in book:
                        f.write(f"    Title: {book['title']}\n")
                    f.write(f"    Error: {book['error']}\n\n")
            print(f"\n  Failed books saved to: {failed_log_path}")
        
        if self.success_log:
            success_log_path = f"success_page_extraction_{timestamp}.log"
            with open(success_log_path, 'w', encoding='utf-8') as f:
                f.write("="*70 + "\n")
                f.write("SUCCESSFUL EXTRACTION LOG\n")
                f.write(f"Generated: {datetime.now().isoformat()}\n")
                f.write("="*70 + "\n\n")
                for i, book in enumerate(self.success_log, 1):
                 f.write(f"[{i}] Book ID {book['book_id']}: {book['title']}\n")
                 f.write(f"    Lessons: {book['lessons']}, Images: {book['images']}\n")
            print(f"  Success log saved to: {success_log_path}")
        
    def print_final_stats(self, results: List[Dict]):
        """Print final statistics."""
        print("\n" + "="*70)
        print("  EXTRACTION COMPLETE!")
        print("="*70)
        
        total_images = sum(r.get('images_extracted', 0) for r in results)
        total_lessons = sum(r.get('lessons', 0) for r in results)
        total_sections = sum(r.get('sections', 0) for r in results)
        
        print(f"\n  Statistics:")
        print(f"    - Books processed successfully: {len(results)}")
        print(f"    - Books failed: {len(self.failed_books)}")
        print(f"    - Lessons extracted: {total_lessons}")
        print(f"    - Sections extracted: {total_sections}")
        print(f"    - Images extracted: {total_images}")
        
        print("\n" + "="*70)


# ============================================================================
# ENTRY POINT
# ============================================================================

def main():
    """Main entry point."""
    processor = BatchProcessor(
        db_path=DB_PATH,
        images_path=IMAGES_OUTPUT_PATH
    )
    
    try:
        processor.process_remaining()
    except KeyboardInterrupt:
        print("\n\nProcessing interrupted by user.")
    except Exception as e:
        print(f"\n\nError: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
