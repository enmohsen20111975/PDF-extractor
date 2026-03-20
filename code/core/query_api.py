"""
Query API - Interface for querying processed course content
"""

import json
import sqlite3
from typing import List, Dict, Optional


class CourseQueryAPI:
    """Query interface for the universal course database"""
    
    def __init__(self, db_path: str = "courses_vision.db"):
        self.db_path = db_path
    
    def search_content(self, query: str, limit: int = 10) -> List[Dict]:
        """Full-text search across all processed content"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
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
                    "book_id": row[2],
                    "page_number": row[3],
                    "text_content": row[4],
                    "short_summary": row[5],
                    "deep_analysis": row[6],
                    "human_description": row[7],
                    "key_concepts": json.loads(row[8]) if row[8] else [],
                    "quiz_questions": json.loads(row[9]) if row[9] else [],
                    "chapter_context": row[10]
                })
            
            conn.close()
            return results
        except Exception as e:
            conn.close()
            print(f"Search error: {e}")
            return []
    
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
                "objectives": json.loads(row[4]) if row[4] else [],
                "duration_minutes": row[5],
                "difficulty": row[6]
            })
        
        cursor.execute("SELECT title, author FROM books WHERE book_id = ?", (book_id,))
        book_info = cursor.fetchone()
        
        conn.close()
        
        if book_info:
            return {
                "book_id": book_id,
                "title": book_info[0],
                "author": book_info[1],
                "modules": modules,
                "total_modules": len(modules)
            }
        return {}
    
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
                SELECT description, image_type, educational_value, extracted_concepts
                FROM visual_assets WHERE content_id = ?
            """, (content_id,))
            visuals = []
            for r in cursor.fetchall():
                visuals.append({
                    "description": r[0],
                    "type": r[1],
                    "value": r[2],
                    "concepts": json.loads(r[3]) if r[3] else []
                })
            
            page_data = {
                "page_number": row[3],
                "text_content": row[4],
                "short_notes": row[5] if style in ['quick', 'mixed'] else None,
                "deep_analysis": row[6] if style in ['deep', 'mixed'] else None,
                "human_description": row[7] if style in ['human', 'mixed'] else None,
                "key_concepts": json.loads(row[8]) if row[8] else [],
                "quiz": json.loads(row[9]) if row[9] else [],
                "visuals": visuals if style == 'mixed' else []
            }
            pages.append(page_data)
        
        # Get module info
        cursor.execute("SELECT title, module_summary, learning_objectives FROM course_modules WHERE module_id = ?", (module_id,))
        module_info = cursor.fetchone()
        
        conn.close()
        
        return {
            "module_id": module_id,
            "title": module_info[0] if module_info else "",
            "summary": module_info[1] if module_info else "",
            "objectives": json.loads(module_info[2]) if module_info and module_info[2] else [],
            "pages": pages
        }
    
    def get_all_books(self) -> List[Dict]:
        """Get all processed books"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT book_id, title, author, total_pages, subject_category, processed_date 
            FROM books ORDER BY processed_date DESC
        """)
        
        books = []
        for row in cursor.fetchall():
            books.append({
                "book_id": row[0],
                "title": row[1],
                "author": row[2],
                "total_pages": row[3],
                "subject": row[4],
                "processed_date": row[5]
            })
        
        conn.close()
        return books
    
    def get_page_content(self, content_id: int) -> Dict:
        """Get detailed content for a specific page"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM page_content WHERE content_id = ?", (content_id,))
        row = cursor.fetchone()
        
        if row:
            # Get visual assets
            cursor.execute("SELECT * FROM visual_assets WHERE content_id = ?", (content_id,))
            visuals = []
            for v in cursor.fetchall():
                visuals.append({
                    "asset_id": v[0],
                    "description": v[3],
                    "type": v[4],
                    "value": v[5],
                    "concepts": json.loads(v[6]) if v[6] else []
                })
            
            result = {
                "content_id": row[0],
                "module_id": row[1],
                "book_id": row[2],
                "page_number": row[3],
                "text_content": row[4],
                "short_notes": row[5],
                "deep_analysis": row[6],
                "human_description": row[7],
                "key_concepts": json.loads(row[8]) if row[8] else [],
                "quiz_questions": json.loads(row[9]) if row[9] else [],
                "chapter_context": row[10],
                "visuals": visuals
            }
        else:
            result = {}
        
        conn.close()
        return result


# Example usage
if __name__ == "__main__":
    api = CourseQueryAPI("courses_vision.db")
    
    # Get all books
    books = api.get_all_books()
    print(f"Total books: {len(books)}")
    for book in books:
        print(f"  - {book['title']} ({book['total_pages']} pages)")
