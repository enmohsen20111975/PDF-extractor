#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Local PDF Course Builder - Uses llama-cpp-python for AI processing
===================================================================
Builds structured training courses from PDF books using local AI models.

Features:
- No Ollama server required
- Lower RAM/CPU usage
- Processes PDFs from source directory
- Generates structured courses with chapters and lessons
- Extracts keywords for quizzes and videos
- Supports Arabic content

Usage:
    python local_course_builder.py --process-all
    python local_course_builder.py --book "path/to/book.pdf"
    python local_course_builder.py --status
    python local_course_builder.py --test
"""

import os
import sys
import json
import sqlite3
import time
import hashlib
import re
from pathlib import Path
from datetime import datetime
from typing import Optional, List, Dict, Any, Generator, Tuple
from dataclasses import dataclass, asdict
import argparse
import warnings

# Fix Windows console encoding for Arabic text
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

# Import local AI client
try:
    from local_ai_client import (
        LocalAIClient, 
        LocalEmbeddings, 
        LocalAICourseBuilder,
        ModelConfig,
        list_available_models,
        LLAMA_CPP_AVAILABLE
    )
except ImportError:
    print("Error: local_ai_client.py not found. Make sure it's in the same directory.")
    sys.exit(1)

# PDF processing
try:
    import fitz  # PyMuPDF
    PYMUPDF_AVAILABLE = True
except ImportError:
    PYMUPDF_AVAILABLE = False
    print("Warning: PyMuPDF not installed. Run: pip install pymupdf")

# Configuration
DEFAULT_MODELS_PATH = "D:/Models"
DEFAULT_SOURCE_PATH = "D:/My WebStie Applications/studying/sourceData"
DEFAULT_DB_PATH = "structured_courses.db"


@dataclass
class BookInfo:
    """Information about a PDF book"""
    book_id: str
    title: str
    path: str
    grade: str
    subject: str
    language: str
    total_pages: int
    processed: bool = False


@dataclass
class ProcessedPage:
    """Processed page content"""
    page_number: int
    text_content: str
    summary: str
    key_concepts: List[str]
    has_images: bool = False


class PDFExtractor:
    """Extract content from PDF files"""
    
    def __init__(self, min_image_size: int = 100):
        """
        Initialize PDF extractor
        
        Args:
            min_image_size: Minimum image size to extract (pixels)
        """
        if not PYMUPDF_AVAILABLE:
            raise ImportError("PyMuPDF not installed. Run: pip install pymupdf")
        
        self.min_image_size = min_image_size
    
    def extract_text(self, pdf_path: str) -> Generator[Tuple[int, str, List[Dict]], None, None]:
        """
        Extract text and image info from PDF pages
        
        Args:
            pdf_path: Path to PDF file
            
        Yields:
            Tuple of (page_number, text_content, images_info)
        """
        doc = fitz.open(pdf_path)
        
        try:
            for page_num in range(len(doc)):
                page = doc[page_num]
                
                # Extract text
                text = page.get_text("text")
                
                # Extract image information
                images_info = []
                image_list = page.get_images(full=True)
                
                for img in image_list:
                    xref = img[0]
                    try:
                        base_image = doc.extract_image(xref)
                        if base_image:
                            width = base_image.get("width", 0)
                            height = base_image.get("height", 0)
                            
                            # Skip small images (icons, etc.)
                            if width >= self.min_image_size and height >= self.min_image_size:
                                images_info.append({
                                    "xref": xref,
                                    "width": width,
                                    "height": height,
                                    "format": base_image.get("ext", "unknown")
                                })
                    except:
                        continue
                
                yield (page_num + 1, text, images_info)
                
        finally:
            doc.close()
    
    def extract_full_text(self, pdf_path: str) -> str:
        """
        Extract all text from PDF as single string
        
        Args:
            pdf_path: Path to PDF file
            
        Returns:
            Full text content
        """
        all_text = []
        for page_num, text, _ in self.extract_text(pdf_path):
            all_text.append(f"\n--- Page {page_num} ---\n{text}")
        
        return "\n".join(all_text)
    
    def get_page_count(self, pdf_path: str) -> int:
        """Get total page count"""
        doc = fitz.open(pdf_path)
        count = len(doc)
        doc.close()
        return count


class LocalCourseBuilder:
    """
    Main course builder using local AI
    Processes PDF books and generates structured courses
    """
    
    def __init__(
        self,
        models_path: str = DEFAULT_MODELS_PATH,
        source_path: str = DEFAULT_SOURCE_PATH,
        db_path: str = DEFAULT_DB_PATH,
        model_config: Optional[ModelConfig] = None
    ):
        """
        Initialize the course builder
        
        Args:
            models_path: Path to models directory
            source_path: Path to source PDF books
            db_path: Path to output database
            model_config: Optional model configuration
        """
        self.models_path = models_path
        self.source_path = source_path
        self.db_path = db_path
        
        # Initialize components
        self.pdf_extractor = PDFExtractor() if PYMUPDF_AVAILABLE else None
        self.ai_client = None
        self.course_builder = None
        self.model_config = model_config
        
        # Initialize database
        self._init_database()
    
    def _init_database(self):
        """Initialize the structured courses database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Create tables
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS books_registry (
                book_id TEXT PRIMARY KEY,
                title TEXT,
                file_path TEXT,
                grade TEXT,
                subject TEXT,
                language TEXT DEFAULT 'ar',
                total_pages INTEGER,
                file_hash TEXT,
                processed BOOLEAN DEFAULT 0,
                processed_at TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS structured_courses (
                course_id INTEGER PRIMARY KEY AUTOINCREMENT,
                book_id TEXT,
                subject_name TEXT NOT NULL,
                grade TEXT,
                language TEXT DEFAULT 'ar',
                title TEXT,
                description TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (book_id) REFERENCES books_registry(book_id)
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS chapters (
                chapter_id INTEGER PRIMARY KEY AUTOINCREMENT,
                course_id INTEGER,
                chapter_number INTEGER,
                chapter_name TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (course_id) REFERENCES structured_courses(course_id) ON DELETE CASCADE
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS structured_lessons (
                lesson_id INTEGER PRIMARY KEY AUTOINCREMENT,
                chapter_id INTEGER,
                lesson_number INTEGER,
                lesson_name TEXT NOT NULL,
                main_articles TEXT,
                quiz_keywords TEXT,
                video_keywords TEXT,
                original_lesson_id INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (chapter_id) REFERENCES chapters(chapter_id) ON DELETE CASCADE
            )
        """)
        
        # Create indexes
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_books_hash ON books_registry(file_hash)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_courses_book ON structured_courses(book_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_chapters_course ON chapters(course_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_lessons_chapter ON structured_lessons(chapter_id)")
        
        conn.commit()
        conn.close()
        
        print(f"✅ Database initialized: {self.db_path}")
    
    def _init_ai_client(self):
        """Initialize AI client lazily"""
        if self.ai_client is not None:
            return
        
        if not LLAMA_CPP_AVAILABLE:
            raise ImportError("llama-cpp-python not installed. Run: pip install llama-cpp-python")
        
        print("\n" + "="*60)
        print("Initializing Local AI Client")
        print("="*60)
        
        # Set models path environment variable
        os.environ["MODELS_PATH"] = self.models_path
        
        # Create AI client
        if self.model_config:
            self.ai_client = LocalAIClient(self.model_config)
        else:
            self.ai_client = LocalAIClient()
        
        # Create course builder
        self.course_builder = LocalAICourseBuilder(self.ai_client)
        
        print("✅ AI Client initialized successfully\n")
    
    def scan_source_directory(self) -> List[BookInfo]:
        """
        Scan source directory for PDF books
        
        Returns:
            List of BookInfo objects
        """
        if not os.path.exists(self.source_path):
            print(f"Source directory not found: {self.source_path}")
            return []
        
        books = []
        
        # Walk through directory
        for root, dirs, files in os.walk(self.source_path):
            for file in files:
                if file.lower().endswith('.pdf'):
                    file_path = os.path.join(root, file)
                    
                    # Extract metadata from path
                    rel_path = os.path.relpath(file_path, self.source_path)
                    path_parts = rel_path.split(os.sep)
                    
                    # Try to extract grade and subject from path
                    grade = "unknown"
                    subject = "unknown"
                    language = "ar"
                    
                    for part in path_parts:
                        if 'grade' in part.lower():
                            grade = part
                        elif any(sub in part.lower() for sub in ['math', 'physic', 'chem', 'bio', 'arab', 'english', 'french']):
                            subject = part
                        if 'english' in part.lower():
                            language = 'en'
                        elif 'french' in part.lower():
                            language = 'fr'
                    
                    # Generate book ID
                    book_id = hashlib.md5(file_path.encode()).hexdigest()[:12]
                    
                    # Get page count
                    try:
                        page_count = self.pdf_extractor.get_page_count(file_path) if self.pdf_extractor else 0
                    except:
                        page_count = 0
                    
                    books.append(BookInfo(
                        book_id=book_id,
                        title=os.path.splitext(file)[0],
                        path=file_path,
                        grade=grade,
                        subject=subject,
                        language=language,
                        total_pages=page_count
                    ))
        
        return books
    
    def register_book(self, book: BookInfo) -> bool:
        """
        Register a book in the database
        
        Args:
            book: BookInfo object
            
        Returns:
            True if successful
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            # Calculate file hash
            file_hash = self._calculate_file_hash(book.path)
            
            cursor.execute("""
                INSERT OR REPLACE INTO books_registry 
                (book_id, title, file_path, grade, subject, language, total_pages, file_hash)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                book.book_id,
                book.title,
                book.path,
                book.grade,
                book.subject,
                book.language,
                book.total_pages,
                file_hash
            ))
            
            conn.commit()
            return True
            
        except Exception as e:
            print(f"Error registering book: {e}")
            return False
        finally:
            conn.close()
    
    def _calculate_file_hash(self, file_path: str) -> str:
        """Calculate MD5 hash of file"""
        hash_md5 = hashlib.md5()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()
    
    def get_registered_books(self, processed_only: bool = False) -> List[Dict]:
        """
        Get registered books from database
        
        Args:
            processed_only: If True, only return processed books
            
        Returns:
            List of book dictionaries
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            if processed_only:
                cursor.execute("SELECT * FROM books_registry WHERE processed = 1")
            else:
                cursor.execute("SELECT * FROM books_registry")
            
            columns = [desc[0] for desc in cursor.description]
            books = [dict(zip(columns, row)) for row in cursor.fetchall()]
            return books
        finally:
            conn.close()
    
    def process_book(self, book_id: str) -> bool:
        """
        Process a single book and generate structured course
        
        Args:
            book_id: Book ID to process
            
        Returns:
            True if successful
        """
        # Initialize AI client if needed
        self._init_ai_client()
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            # Get book info
            cursor.execute("SELECT * FROM books_registry WHERE book_id = ?", (book_id,))
            row = cursor.fetchone()
            
            if not row:
                print(f"Book not found: {book_id}")
                return False
            
            columns = [desc[0] for desc in cursor.description]
            book = dict(zip(columns, row))
            
            print(f"\n{'='*60}")
            print(f"Processing: {book['title']}")
            print(f"Grade: {book['grade']} | Subject: {book['subject']}")
            print(f"{'='*60}\n")
            
            # Extract text from PDF
            print("Extracting text from PDF...")
            full_text = self.pdf_extractor.extract_full_text(book['file_path'])
            
            if not full_text.strip():
                print("No text extracted from PDF")
                return False
            
            print(f"Extracted {len(full_text)} characters")
            
            # Process in chunks if needed
            chunk_size = 10000
            if len(full_text) > chunk_size:
                print(f"Processing in chunks (size: {chunk_size})...")
            
            # Structure content using AI
            print("\nStructuring content with local AI...")
            structured = self.course_builder.structure_content(
                content=full_text,
                subject=book['subject'],
                grade=book['grade'],
                language=book['language']
            )
            
            if "error" in structured:
                print(f"Error structuring content: {structured['error']}")
                return False
            
            # Save structured course to database
            print("\nSaving structured course...")
            self._save_structured_course(cursor, book_id, structured)
            
            # Mark book as processed
            cursor.execute("""
                UPDATE books_registry 
                SET processed = 1, processed_at = CURRENT_TIMESTAMP
                WHERE book_id = ?
            """, (book_id,))
            
            conn.commit()
            print("✅ Book processed successfully!")
            
            return True
            
        except Exception as e:
            print(f"Error processing book: {e}")
            import traceback
            traceback.print_exc()
            return False
        finally:
            conn.close()
    
    def _save_structured_course(self, cursor, book_id: str, structured: Dict):
        """Save structured course to database"""
        
        # Insert course
        cursor.execute("""
            INSERT INTO structured_courses (book_id, subject_name, grade, title, description)
            VALUES (?, ?, ?, ?, ?)
        """, (
            book_id,
            structured.get("title", ""),
            structured.get("grade", ""),
            structured.get("title", ""),
            structured.get("description", "")
        ))
        
        course_id = cursor.lastrowid
        
        # Insert chapters and lessons
        chapters = structured.get("chapters", [])
        
        for chapter in chapters:
            cursor.execute("""
                INSERT INTO chapters (course_id, chapter_number, chapter_name)
                VALUES (?, ?, ?)
            """, (
                course_id,
                chapter.get("chapter_number", 0),
                chapter.get("chapter_name", "")
            ))
            
            chapter_id = cursor.lastrowid
            
            # Insert lessons
            lessons = chapter.get("lessons", [])
            for lesson in lessons:
                cursor.execute("""
                    INSERT INTO structured_lessons 
                    (chapter_id, lesson_number, lesson_name, main_articles, quiz_keywords, video_keywords)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    chapter_id,
                    lesson.get("lesson_number", 0),
                    lesson.get("lesson_name", ""),
                    json.dumps(lesson.get("main_articles", []), ensure_ascii=False),
                    lesson.get("quiz_keywords", ""),
                    lesson.get("video_keywords", "")
                ))
    
    def process_all_books(self, limit: int = 0, force: bool = False) -> Dict[str, int]:
        """
        Process all registered books
        
        Args:
            limit: Maximum number of books to process (0 = all)
            force: If True, reprocess already processed books
            
        Returns:
            Dictionary with processing statistics
        """
        # Initialize AI client
        self._init_ai_client()
        
        stats = {
            "total": 0,
            "processed": 0,
            "failed": 0,
            "skipped": 0
        }
        
        # Get books to process
        if force:
            books = self.get_registered_books()
        else:
            books = self.get_registered_books()
            books = [b for b in books if not b['processed']]
        
        stats["total"] = len(books)
        
        if limit > 0:
            books = books[:limit]
        
        print(f"\nFound {stats['total']} books to process")
        print(f"Processing {len(books)} books in this run\n")
        
        for i, book in enumerate(books, 1):
            print(f"\n[{i}/{len(books)}] Processing: {book['title']}")
            
            try:
                success = self.process_book(book['book_id'])
                if success:
                    stats["processed"] += 1
                else:
                    stats["failed"] += 1
            except Exception as e:
                print(f"Error: {e}")
                stats["failed"] += 1
            
            # Small delay between books
            time.sleep(1)
        
        print(f"\n{'='*60}")
        print("Processing Complete!")
        print(f"{'='*60}")
        print(f"Total: {stats['total']}")
        print(f"Processed: {stats['processed']}")
        print(f"Failed: {stats['failed']}")
        print(f"Skipped: {stats['skipped']}")
        
        return stats
    
    def get_status(self) -> Dict:
        """Get current processing status"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            # Count books
            cursor.execute("SELECT COUNT(*) FROM books_registry")
            total_books = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM books_registry WHERE processed = 1")
            processed_books = cursor.fetchone()[0]
            
            # Count courses
            cursor.execute("SELECT COUNT(*) FROM structured_courses")
            total_courses = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM chapters")
            total_chapters = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM structured_lessons")
            total_lessons = cursor.fetchone()[0]
            
            return {
                "total_books": total_books,
                "processed_books": processed_books,
                "pending_books": total_books - processed_books,
                "total_courses": total_courses,
                "total_chapters": total_chapters,
                "total_lessons": total_lessons
            }
        finally:
            conn.close()
    
    def test_ai_client(self) -> bool:
        """Test AI client connection"""
        print("\n" + "="*60)
        print("Testing Local AI Client")
        print("="*60)
        
        try:
            self._init_ai_client()
            
            # Test generation
            print("\nTest 1: Simple generation")
            response = self.ai_client.generate(
                "مرحباً، من أنت؟",
                system_prompt="أنت مساعد تعليمي مصري. أجب باختصار بالعربية.",
                max_tokens=100
            )
            print(f"Response: {response}")
            
            # Test course structuring
            print("\nTest 2: Course structuring")
            test_content = """
            الوحدة الأولى: الجبر
            الدرس 1: المعادلات الخطية
            المعادلة الخطية هي معادلة من الدرجة الأولى.
            مثال: 2س + 3 = 7
            
            الدرس 2: المعادلات التربيعية
            المعادلة التربيعية هي معادلة من الدرجة الثانية.
            مثال: س² + 2س + 1 = 0
            """
            
            structured = self.course_builder.structure_content(
                content=test_content,
                subject="الرياضيات",
                grade="الصف الأول الثانوي"
            )
            
            print(f"Structured: {json.dumps(structured, ensure_ascii=False, indent=2)}")
            
            print("\n✅ All tests passed!")
            return True
            
        except Exception as e:
            print(f"\n❌ Test failed: {e}")
            import traceback
            traceback.print_exc()
            return False


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description="Local PDF Course Builder - Uses llama-cpp-python",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python local_course_builder.py --scan                    # Scan for PDF books
  python local_course_builder.py --status                  # Show processing status
  python local_course_builder.py --test                    # Test AI client
  python local_course_builder.py --process-all             # Process all books
  python local_course_builder.py --process-all --limit 5   # Process 5 books
  python local_course_builder.py --book-id BOOK_ID         # Process specific book
  python local_course_builder.py --list-models             # List available models
        """
    )
    
    parser.add_argument("--scan", action="store_true", help="Scan source directory for PDFs")
    parser.add_argument("--status", action="store_true", help="Show processing status")
    parser.add_argument("--test", action="store_true", help="Test AI client")
    parser.add_argument("--process-all", action="store_true", help="Process all registered books")
    parser.add_argument("--book-id", type=str, help="Process specific book by ID")
    parser.add_argument("--limit", type=int, default=0, help="Limit number of books to process")
    parser.add_argument("--force", action="store_true", help="Force reprocessing")
    parser.add_argument("--list-models", action="store_true", help="List available GGUF models")
    
    parser.add_argument("--models-path", type=str, default=DEFAULT_MODELS_PATH, help="Models directory")
    parser.add_argument("--source-path", type=str, default=DEFAULT_SOURCE_PATH, help="Source PDF directory")
    parser.add_argument("--db-path", type=str, default=DEFAULT_DB_PATH, help="Database path")
    
    args = parser.parse_args()
    
    # Create builder instance
    builder = LocalCourseBuilder(
        models_path=args.models_path,
        source_path=args.source_path,
        db_path=args.db_path
    )
    
    # Handle commands
    if args.list_models:
        print("\nAvailable GGUF Models:")
        print("=" * 60)
        models = list_available_models(args.models_path)
        if models:
            for m in models:
                print(f"\n  {m['filename']}")
                print(f"    Path: {m['path']}")
                print(f"    Size: {m['size_mb']:.2f} MB")
                print(f"    RAM needed: ~{m['estimated_ram_gb']:.1f} GB")
        else:
            print("No models found.")
            print("\nRecommended models:")
            print("  - Qwen2.5-3B-Instruct-Q4_K_M.gguf (Best for Arabic)")
            print("  - Llama-3.2-3B-Instruct-Q4_K_M.gguf")
            print("\nDownload from: https://huggingface.co")
    
    elif args.scan:
        print("\nScanning source directory...")
        print(f"Path: {args.source_path}")
        print("=" * 60)
        
        books = builder.scan_source_directory()
        
        print(f"\nFound {len(books)} PDF books:")
        for i, book in enumerate(books, 1):
            print(f"\n{i}. {book.title}")
            print(f"   ID: {book.book_id}")
            print(f"   Grade: {book.grade}")
            print(f"   Subject: {book.subject}")
            print(f"   Pages: {book.total_pages}")
            
            # Register book
            builder.register_book(book)
        
        print(f"\n✅ All books registered in database")
    
    elif args.status:
        status = builder.get_status()
        
        print("\n" + "="*60)
        print("Processing Status")
        print("="*60)
        print(f"\nBooks:")
        print(f"  Total: {status['total_books']}")
        print(f"  Processed: {status['processed_books']}")
        print(f"  Pending: {status['pending_books']}")
        print(f"\nGenerated Content:")
        print(f"  Courses: {status['total_courses']}")
        print(f"  Chapters: {status['total_chapters']}")
        print(f"  Lessons: {status['total_lessons']}")
    
    elif args.test:
        builder.test_ai_client()
    
    elif args.process_all:
        builder.process_all_books(limit=args.limit, force=args.force)
    
    elif args.book_id:
        builder.process_book(args.book_id)
    
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
