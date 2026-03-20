"""
Course Builder - Orchestrates full book processing and course generation
"""

import os
import json
import sqlite3
import hashlib
from pathlib import Path
from typing import List, Dict, Optional
from datetime import datetime

from .pdf_vision_processor import (
    OllamaVisionClient, 
    PDFProcessor, 
    ContentGenerator, 
    ProcessedPage,
    CourseModule
)


class CourseBuilder:
    """Orchestrates full book processing and course generation"""
    
    def __init__(self, db_path: str = "courses_vision.db"):
        self.ollama = OllamaVisionClient()
        self.pdf_processor = PDFProcessor(self.ollama)
        self.content_gen = ContentGenerator(self.ollama)
        self.db_path = db_path
        self.init_database()
        
    def init_database(self):
        """Initialize SQLite database for universal course storage"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS books (
                book_id TEXT PRIMARY KEY,
                title TEXT,
                author TEXT,
                total_pages INTEGER,
                subject_category TEXT,
                processed_date TIMESTAMP,
                file_hash TEXT
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS course_modules (
                module_id TEXT PRIMARY KEY,
                book_id TEXT,
                title TEXT,
                module_summary TEXT,
                learning_objectives TEXT,  -- JSON
                estimated_duration INTEGER,
                difficulty_level TEXT,
                created_date TIMESTAMP,
                FOREIGN KEY (book_id) REFERENCES books(book_id)
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS page_content (
                content_id INTEGER PRIMARY KEY AUTOINCREMENT,
                module_id TEXT,
                book_id TEXT,
                page_number INTEGER,
                text_content TEXT,
                summary_short TEXT,
                summary_deep TEXT,
                human_description TEXT,
                key_concepts TEXT,  -- JSON array
                quiz_questions TEXT,  -- JSON
                chapter_context TEXT,
                FOREIGN KEY (module_id) REFERENCES course_modules(module_id)
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS visual_assets (
                asset_id INTEGER PRIMARY KEY AUTOINCREMENT,
                content_id INTEGER,
                base64_data TEXT,
                description TEXT,
                image_type TEXT,
                educational_value TEXT,
                extracted_concepts TEXT,  -- JSON
                FOREIGN KEY (content_id) REFERENCES page_content(content_id)
            )
        """)
        
        # Full-text search for content retrieval
        cursor.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS content_search USING fts5(
                content_id UNINDEXED,
                text_content,
                human_description,
                key_concepts
            )
        """)
        
        conn.commit()
        conn.close()
    
    def process_book(self, pdf_path: str, book_title: str, author: str = "Unknown",
                    subject: str = "General", batch_size: int = 5) -> str:
        """
        Process entire PDF book into structured course modules
        batch_size: Pages to process together for context awareness (VRAM optimization)
        """
        
        # Generate book ID
        file_hash = hashlib.md5(open(pdf_path, 'rb').read(8192)).hexdigest()
        book_id = f"{Path(pdf_path).stem}_{file_hash[:8]}"
        
        # Register book
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        doc = fitz.open(pdf_path)
        total_pages = len(doc)
        doc.close()
        
        cursor.execute("""
            INSERT OR REPLACE INTO books 
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (book_id, book_title, author, total_pages, subject, 
              datetime.now().isoformat(), file_hash))
        conn.commit()
        
        print(f"Processing: {book_title} ({total_pages} pages)")
        
        # Process in batches for context and VRAM management
        current_batch = []
        module_counter = 0
        
        for page_data in self.pdf_processor.extract_pages(pdf_path):
            current_batch.append(page_data)
            
            if len(current_batch) >= batch_size or page_data["page_number"] == total_pages:
                # Process batch
                module_counter += 1
                module_id = f"{book_id}_M{module_counter:03d}"
                
                self._process_batch(current_batch, book_id, module_id, book_title, cursor)
                
                # Clear batch for memory
                current_batch = []
                
                # Progress update
                print(f"  Processed module {module_counter} (page {page_data['page_number']}/{total_pages})")
        
        conn.commit()
        conn.close()
        
        print(f"Complete! Book ID: {book_id}")
        return book_id
    
    def _process_batch(self, batch: List[Dict], book_id: str, module_id: str, 
                       book_title: str, cursor: sqlite3.Cursor):
        """Process a batch of pages into a course module"""
        
        # Identify chapter context from batch
        chapter_context = self.content_gen.identify_chapter_context(batch)
        
        processed_pages = []
        for page in batch:
            # Generate all content types
            short_notes = self.content_gen.generate_short_notes(
                page["text"], page["images"]
            )
            
            deep_analysis = self.content_gen.generate_deep_analysis(
                page["text"], page["images"], chapter_context
            )
            
            human_desc = self.content_gen.generate_human_description(
                page["text"], page["images"], book_title
            )
            
            key_concepts = self.content_gen.extract_key_concepts(page["text"])
            quiz = self.content_gen.generate_quiz(page["text"], page["images"])
            
            proc_page = ProcessedPage(
                page_number=page["page_number"],
                text_content=page["text"],
                images=page["images"],
                summary_short=short_notes,
                summary_deep=deep_analysis,
                human_description=human_desc,
                key_concepts=key_concepts,
                quiz_questions=quiz,
                chapter_context=chapter_context
            )
            processed_pages.append(proc_page)
            
            # Insert page content
            cursor.execute("""
                INSERT INTO page_content 
                (module_id, book_id, page_number, text_content, summary_short, 
                 summary_deep, human_description, key_concepts, quiz_questions, chapter_context)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                module_id, book_id, page["page_number"], page["text"],
                short_notes, deep_analysis, human_desc,
                json.dumps(key_concepts), json.dumps(quiz), chapter_context
            ))
            
            content_id = cursor.lastrowid
            
            # Insert visual assets
            for img in page["images"]:
                cursor.execute("""
                    INSERT INTO visual_assets 
                    (content_id, base64_data, description, image_type, 
                     educational_value, extracted_concepts)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    content_id, img.get("base64_data"), 
                    img.get("description"), img.get("image_type"),
                    img.get("educational_value"),
                    json.dumps(img.get("technical_concepts", []))
                ))
            
            # Update search index
            cursor.execute("""
                INSERT INTO content_search 
                (content_id, text_content, human_description, key_concepts)
                VALUES (?, ?, ?, ?)
            """, (content_id, page["text"][:1000], human_desc, " ".join(key_concepts)))
        
        # Create module summary
        module_title = f"Module {module_id.split('_M')[-1]}: {chapter_context.split('|')[0].replace('Chapter:', '').strip()}"
        all_objectives = []
        for pp in processed_pages:
            all_objectives.extend(pp.key_concepts[:3])
        
        # Insert module
        cursor.execute("""
            INSERT INTO course_modules 
            (module_id, book_id, title, module_summary, learning_objectives, 
             estimated_duration, difficulty_level, created_date)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            module_id, book_id, module_title,
            f"Covers {len(processed_pages)} pages: {chapter_context}",
            json.dumps(list(set(all_objectives))[:5]),
            len(processed_pages) * 15,  # 15 min per page estimate
            "intermediate",
            datetime.now().isoformat()
        ))


class CourseQueryAPI:
    """Query interface for the universal course database"""
    
    def __init__(self, db_path: str = "courses_vision.db"):
        self.db_path = db_path
    
    def search_content(self, query: str, limit: int = 10) -> List[Dict]:
        """Full-text search across all processed content"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT c.*, cs.rank 
            FROM content_search cs
            JOIN page_content c ON cs.content_id = c.content_id
            WHERE content_search MATCH ?
            ORDER BY rank
            LIMIT ?
        """, (query, limit))
        
        results = []
        for row in cursor.fetchall():
            results.append({
                "content_id": row[0],
                "module_id": row[1],
                "page_number": row[3],
                "short_summary": row[5],
                "human_description": row[7],
                "key_concepts": json.loads(row[8])
            })
        
        conn.close()
        return results
    
    def get_course_outline(self, book_id: str) -> Dict:
        """Get complete course structure for a book"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT * FROM course_modules WHERE book_id = ? ORDER BY module_id
        """, (book_id,))
        
        modules = []
        for row in cursor.fetchall():
            modules.append({
                "module_id": row[0],
                "title": row[2],
                "summary": row[3],
                "objectives": json.loads(row[4]),
                "duration_minutes": row[5],
                "difficulty": row[6]
            })
        
        cursor.execute("SELECT title, author FROM books WHERE book_id = ?", (book_id,))
        book_info = cursor.fetchone()
        
        conn.close()
        
        return {
            "book_id": book_id,
            "title": book_info[0],
            "author": book_info[1],
            "modules": modules,
            "total_modules": len(modules)
        }
    
    def get_study_materials(self, module_id: str, style: str = "mixed") -> Dict:
        """
        Retrieve materials in specific style:
        - 'quick': Short notes only
        - 'deep': Detailed analysis
        - 'human': Conversational explanation
        - 'mixed': All formats with visual assets
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT * FROM page_content WHERE module_id = ? ORDER BY page_number
        """, (module_id,))
        
        pages = []
        for row in cursor.fetchall():
            content_id = row[0]
            
            # Get images for this page
            cursor.execute("""
                SELECT description, image_type, educational_value 
                FROM visual_assets WHERE content_id = ?
            """, (content_id,))
            visuals = [{"desc": r[0], "type": r[1], "value": r[2]} for r in cursor.fetchall()]
            
            page_data = {
                "page_number": row[3],
                "short_notes": row[5] if style in ['quick', 'mixed'] else None,
                "deep_analysis": row[6] if style in ['deep', 'mixed'] else None,
                "human_description": row[7] if style in ['human', 'mixed'] else None,
                "key_concepts": json.loads(row[8]),
                "quiz": json.loads(row[9]),
                "visuals": visuals if style == 'mixed' else []
            }
            pages.append(page_data)
        
        conn.close()
        return {"module_id": module_id, "pages": pages}


# Usage Example
if __name__ == "__main__":
    # Initialize the system
    builder = CourseBuilder(db_path="my_courses.db")
    
    # Process a book (add your PDF paths here)
    pdf_files = [
        # "/path/to/your/book1.pdf",
        # "/path/to/your/book2.pdf",
    ]
    
    for pdf_path in pdf_files:
        if os.path.exists(pdf_path):
            book_id = builder.process_book(
                pdf_path=pdf_path,
                book_title=Path(pdf_path).stem.replace("_", " ").title(),
                author="Unknown",  # Update with actual metadata
                subject="Technical",
                batch_size=3  # Adjust based on your 8GB VRAM (3-5 recommended)
            )
            print(f"✓ Processed: {book_id}")
    
    # Query API usage
    api = CourseQueryAPI("my_courses.db")
    
    # Example: Search for specific topics
    results = api.search_content("neural network architecture", limit=5)
    print(f"\nSearch results: {len(results)} matches")
    
    # Example: Get course outline
    # outline = api.get_course_outline("your_book_id_here")
    # print(json.dumps(outline, indent=2))
