"""
Dynamic PDF Processor - Automatically handles new and deleted books
Scans source data folder and syncs with database
"""

import os
import sqlite3
import hashlib
from pathlib import Path
from typing import List, Dict, Set
from datetime import datetime

# Import from local modules
from pdf_vision_processor import OllamaVisionClient, PDFProcessor, ContentGenerator
from config import Config


class DynamicBookProcessor:
    """
    Dynamically manages PDF books - processes new ones and removes deleted ones
    """
    
    def __init__(self, db_path: str = None):
        self.db_path = db_path or Config.COURSES_DB
        self.books_path = Config.PDF_BOOKS_PATH
        self.ollama = OllamaVisionClient()
        self.pdf_processor = PDFProcessor(self.ollama)
        self.content_gen = ContentGenerator(self.ollama)
        self.init_database()
    
    def init_database(self):
        """Initialize database with required tables"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Books table with file hash tracking
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS vision_books (
                book_id TEXT PRIMARY KEY,
                title TEXT,
                file_path TEXT,
                file_hash TEXT,
                total_pages INTEGER,
                subject_category TEXT,
                grade TEXT,
                language TEXT,
                processed_date TIMESTAMP,
                last_updated TIMESTAMP
            )
        """)
        
        # Pages content table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS vision_pages (
                page_id INTEGER PRIMARY KEY AUTOINCREMENT,
                book_id TEXT,
                page_number INTEGER,
                text_content TEXT,
                summary_short TEXT,
                summary_deep TEXT,
                human_description TEXT,
                key_concepts TEXT,
                quiz_questions TEXT,
                chapter_context TEXT,
                FOREIGN KEY (book_id) REFERENCES vision_books(book_id)
            )
        """)
        
        # Visual assets table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS vision_images (
                image_id INTEGER PRIMARY KEY AUTOINCREMENT,
                page_id INTEGER,
                book_id TEXT,
                image_type TEXT,
                description TEXT,
                base64_data TEXT,
                technical_concepts TEXT,
                FOREIGN KEY (page_id) REFERENCES vision_pages(page_id),
                FOREIGN KEY (book_id) REFERENCES vision_books(book_id)
            )
        """)
        
        # Full-text search
        cursor.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS vision_search USING fts5(
                book_id UNINDEXED,
                page_number UNINDEXED,
                text_content,
                human_description,
                key_concepts
            )
        """)
        
        conn.commit()
        conn.close()
    
    def scan_pdf_files(self) -> List[Dict]:
        """Scan all PDF files in the source data directory"""
        pdf_files = []
        
        # Scan Grade folders (Grade 10, Grade 11, Grade 12)
        for grade in ["Grade 10", "Grade 11", "Grade 12"]:
            grade_path = Path(self.books_path) / grade
            if not grade_path.exists():
                continue
            
            # Scan each subject folder
            for subject_folder in grade_path.iterdir():
                if not subject_folder.is_dir():
                    continue
                
                # Look for PDFs in subdirectories (Arabic, English, etc.)
                for lang_folder in subject_folder.iterdir():
                    if not lang_folder.is_dir():
                        continue
                    
                    # Find PDF files
                    for pdf_file in lang_folder.glob("*.pdf"):
                        file_hash = self._get_file_hash(pdf_file)
                        
                        pdf_files.append({
                            "file_path": str(pdf_file),
                            "title": pdf_file.stem,
                            "grade": grade,
                            "subject": subject_folder.name,
                            "language": lang_folder.name,
                            "file_hash": file_hash
                        })
        
        return pdf_files
    
    def _get_file_hash(self, file_path: Path) -> str:
        """Get hash of first 8KB of file for quick comparison"""
        try:
            with open(file_path, 'rb') as f:
                return hashlib.md5(f.read(8192)).hexdigest()
        except Exception as e:
            print(f"Error hashing file {file_path}: {e}")
            return ""
    
    def get_processed_books(self) -> Dict[str, Dict]:
        """Get all books currently in database with their hashes"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT book_id, title, file_path, file_hash, subject_category, grade 
            FROM vision_books
        """)
        
        books = {}
        for row in cursor.fetchall():
            books[row[2]] = {  # file_path as key
                "book_id": row[0],
                "title": row[1],
                "file_path": row[2],
                "file_hash": row[3],
                "subject": row[4],
                "grade": row[5]
            }
        
        conn.close()
        return books
    
    def sync_books(self, pdf_files: List[Dict], processed_books: Dict) -> Dict:
        """
        Determine which books to add, keep, or remove
        Returns: {to_process: [], to_remove: [], to_keep: []}
        """
        result = {
            "to_process": [],
            "to_remove": [],
            "to_keep": []
        }
        
        # Track which processed books are still present
        found_paths = set()
        
        for pdf in pdf_files:
            file_path = pdf["file_path"]
            found_paths.add(file_path)
            
            if file_path in processed_books:
                # Check if file changed
                if processed_books[file_path]["file_hash"] != pdf["file_hash"]:
                    result["to_process"].append(pdf)  # Reprocess
                else:
                    result["to_keep"].append(pdf)  # Already processed
            else:
                result["to_process"].append(pdf)  # New book
        
        # Find books to remove (deleted from disk)
        for file_path in processed_books:
            if file_path not in found_paths:
                result["to_remove"].append(processed_books[file_path])
        
        return result
    
    def remove_book(self, book_id: str):
        """Remove a book and all its content from database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Get page IDs for this book
        cursor.execute("SELECT page_id FROM vision_pages WHERE book_id = ?", (book_id,))
        page_ids = [row[0] for row in cursor.fetchall()]
        
        # Delete images
        for page_id in page_ids:
            cursor.execute("DELETE FROM vision_images WHERE page_id = ?", (page_id,))
        
        # Delete pages
        cursor.execute("DELETE FROM vision_pages WHERE book_id = ?", (book_id,))
        
        # Delete from search
        cursor.execute("DELETE FROM vision_search WHERE book_id = ?", (book_id,))
        
        # Delete book
        cursor.execute("DELETE FROM vision_books WHERE book_id = ?", (book_id,))
        
        conn.commit()
        conn.close()
        print(f"  ✓ Removed book: {book_id}")
    
    def process_book(self, pdf_info: Dict, batch_size: int = None) -> str:
        """Process a single PDF book"""
        batch_size = batch_size or Config.BATCH_SIZE
        
        file_path = pdf_info["file_path"]
        book_id = f"{Path(file_path).stem}_{pdf_info['file_hash'][:8]}"
        
        # Get page count
        import fitz
        doc = fitz.open(file_path)
        total_pages = len(doc)
        doc.close()
        
        # Insert book record
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT OR REPLACE INTO vision_books 
            (book_id, title, file_path, file_hash, total_pages, subject_category, 
             grade, language, processed_date, last_updated)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            book_id, pdf_info["title"], file_path, pdf_info["file_hash"],
            total_pages, pdf_info["subject"], pdf_info["grade"], 
            pdf_info["language"], datetime.now().isoformat(), datetime.now().isoformat()
        ))
        
        print(f"\n📖 Processing: {pdf_info['title']} ({total_pages} pages)")
        
        # Process pages in batches
        current_batch = []
        module_counter = 0
        
        for page_data in self.pdf_processor.extract_pages(file_path):
            current_batch.append(page_data)
            
            if len(current_batch) >= batch_size or page_data["page_number"] == total_pages:
                module_counter += 1
                self._process_batch(current_batch, book_id, cursor)
                current_batch = []
                print(f"  ✓ Module {module_counter} (page {page_data['page_number']}/{total_pages})")
        
        conn.commit()
        conn.close()
        
        return book_id
    
    def _process_batch(self, batch: List[Dict], book_id: str, cursor: sqlite3.Cursor):
        """Process a batch of pages"""
        # Get chapter context
        chapter_context = self.content_gen.identify_chapter_context(batch) if len(batch) > 1 else "General"
        
        for page in batch:
            # Generate content
            short_notes = self.content_gen.generate_short_notes(page["text"], page["images"])
            deep_analysis = self.content_gen.generate_deep_analysis(page["text"], page["images"], chapter_context)
            human_desc = self.content_gen.generate_human_description(page["text"], page["images"], "")
            key_concepts = self.content_gen.extract_key_concepts(page["text"])
            quiz = self.content_gen.generate_quiz(page["text"], page["images"])
            
            import json
            
            # Insert page
            cursor.execute("""
                INSERT INTO vision_pages 
                (book_id, page_number, text_content, summary_short, summary_deep, 
                 human_description, key_concepts, quiz_questions, chapter_context)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                book_id, page["page_number"], page["text"], short_notes, deep_analysis,
                human_desc, json.dumps(key_concepts), json.dumps(quiz), chapter_context
            ))
            
            page_id = cursor.lastrowid
            
            # Insert images
            for img in page.get("images", []):
                cursor.execute("""
                    INSERT INTO vision_images 
                    (page_id, book_id, image_type, description, base64_data, technical_concepts)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    page_id, book_id, img.get("image_type", "unknown"),
                    img.get("description", ""), img.get("base64_data", ""),
                    json.dumps(img.get("technical_concepts", []))
                ))
            
            # Update search index
            cursor.execute("""
                INSERT INTO vision_search 
                (book_id, page_number, text_content, human_description, key_concepts)
                VALUES (?, ?, ?, ?, ?)
            """, (book_id, page["page_number"], page["text"][:1000], human_desc, " ".join(key_concepts)))
    
    def run_full_sync(self):
        """Run full synchronization - process new books, update changed, remove deleted"""
        print("=" * 60)
        print("🔄 Dynamic PDF Book Sync")
        print("=" * 60)
        
        # Step 1: Scan current PDF files
        print("\n📂 Scanning PDF files...")
        pdf_files = self.scan_pdf_files()
        print(f"   Found {len(pdf_files)} PDF files")
        
        # Step 2: Get processed books from database
        print("\n📊 Checking processed books...")
        processed_books = self.get_processed_books()
        print(f"   {len(processed_books)} books in database")
        
        # Step 3: Determine changes
        print("\n🔍 Determining changes...")
        sync_result = self.sync_books(pdf_files, processed_books)
        
        print(f"   New/Changed: {len(sync_result['to_process'])}")
        print(f"   Unchanged: {len(sync_result['to_keep'])}")
        print(f"   Deleted: {len(sync_result['to_remove'])}")
        
        # Step 4: Remove deleted books
        if sync_result["to_remove"]:
            print("\n🗑️  Removing deleted books...")
            for book in sync_result["to_remove"]:
                self.remove_book(book["book_id"])
        
        # Step 5: Process new/changed books
        if sync_result["to_process"]:
            print("\n📚 Processing new/changed books...")
            for i, pdf in enumerate(sync_result["to_process"], 1):
                print(f"\n[{i}/{len(sync_result['to_process'])}] Processing: {pdf['title']}")
                self.process_book(pdf)
        
        print("\n" + "=" * 60)
        print("✅ Sync complete!")
        print("=" * 60)


def main():
    """Main entry point for dynamic sync"""
    processor = DynamicBookProcessor()
    processor.run_full_sync()


if __name__ == "__main__":
    main()
