#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SmartEducation.sbs - GLM-5 Course Structuring Script
====================================================
Uses GLM-5 AI to structure book content into organized courses with
chapters, lessons, and smart connections to quizzes and videos.
"""

import os
import sys
import re
import json
import sqlite3
import time
from pathlib import Path
from datetime import datetime
from typing import Optional, List, Dict, Any
import argparse

# Fix Windows console encoding for Arabic text
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

try:
    from openai import OpenAI
except ImportError:
    print("Error: openai not installed. Run: pip install openai")
    exit(1)

try:
    from dotenv import load_dotenv
except ImportError:
    print("Warning: python-dotenv not installed. Run: pip install python-dotenv")
    # Fallback: load .env manually
    def load_dotenv():
        env_path = Path(".env")
        if env_path.exists():
            with open(env_path, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#') and '=' in line:
                        key, value = line.split('=', 1)
                        os.environ[key.strip()] = value.strip()

# Configuration
book_db_path = "books.db"
quizzes_db_path = "quizzes.db"
videos_db_path = "videos.db"
structured_courses_db_path = "structured_courses.db"

# GLM-5 Configuration
load_dotenv()
GLM5_API_KEY = os.getenv("GLM5_API_KEY", "")
GLM5_BASE_URL = os.getenv("GLM5_BASE_URL", "https://open.bigmodel.cn/api/paas/v4/")
GLM5_MODEL = os.getenv("GLM5_MODEL", "glm-4.5")

# Chunk size for API (characters)
max_content_chunk = 15000
max_tokens = 12000
temperature = 0.2

# Rate limiting
api_delay_seconds = 2  # Delay between API calls


# ============================================================================
# Database Functions
# ============================================================================

def create_structured_courses_db():
    """Create the structured courses database with proper schema."""
    conn = sqlite3.connect(structured_courses_db_path)
    cursor = conn.cursor()
    
    # Create structured_courses table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS structured_courses (
            course_id INTEGER PRIMARY KEY AUTOINCREMENT,
            book_id INTEGER,
            subject_name TEXT NOT NULL,
            grade TEXT,
            language TEXT DEFAULT 'ar',
            title TEXT,
            description TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Create chapters table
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
    
    # Create structured_lessons table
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
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_courses_subject ON structured_courses(subject_name)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_courses_grade ON structured_courses(grade)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_chapters_course ON chapters(course_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_lessons_chapter ON structured_lessons(chapter_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_lesson_original ON structured_lessons(original_lesson_id)")
    
    conn.commit()
    conn.close()
    print(f"✅ Created/verified database: {structured_courses_db_path}")


def get_books_from_db() -> List[tuple]:
    """Get all books from the books database."""
    if not os.path.exists(book_db_path):
        print(f"❌ Books database not found: {book_db_path}")
        return []
    
    conn = sqlite3.connect(book_db_path)
    cursor = conn.cursor()
    
    try:
        # Check table structure first
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [t[0] for t in cursor.fetchall()]
        print(f"   Tables in books.db: {tables}")
        
        if 'books' in tables:
            cursor.execute("PRAGMA table_info(books)")
            columns = [col[1] for col in cursor.fetchall()]
            print(f"   Columns in books table: {columns}")
            
            # Get books with their unit/lesson counts
            cursor.execute("""
                SELECT b.book_id, b.title, b.grade, b.subject, b.language,
                       COUNT(DISTINCT u.unit_id) as unit_count,
                       COUNT(DISTINCT l.lesson_id) as lesson_count
                FROM books b
                LEFT JOIN units u ON b.book_id = u.book_id
                LEFT JOIN lessons l ON u.unit_id = l.unit_id
                GROUP BY b.book_id
                ORDER BY b.book_id
            """)
            books = cursor.fetchall()
        else:
            print("   No 'books' table found")
            books = []
    except Exception as e:
        print(f"   Error reading books: {e}")
        books = []
    finally:
        conn.close()
    
    return books


def get_book_content(book_id: int) -> Optional[str]:
    """Get content for a specific book by aggregating units, lessons, and sections."""
    conn = sqlite3.connect(book_db_path)
    cursor = conn.cursor()
    
    try:
        content_parts = []
        
        # Get units for this book
        cursor.execute("""
            SELECT unit_id, unit_number, title 
            FROM units 
            WHERE book_id = ?
            ORDER BY unit_number
        """, (book_id,))
        units = cursor.fetchall()
        
        for unit_id, unit_num, unit_title in units:
            content_parts.append(f"\n## الوحدة {unit_num}: {unit_title}\n")
            
            # Get lessons for this unit
            cursor.execute("""
                SELECT lesson_id, lesson_code, title 
                FROM lessons 
                WHERE unit_id = ?
                ORDER BY lesson_code
            """, (unit_id,))
            lessons = cursor.fetchall()
            
            for lesson_id, lesson_code, lesson_title in lessons:
                content_parts.append(f"\n### الدرس {lesson_code}: {lesson_title}\n")
                
                # Get sections for this lesson
                cursor.execute("""
                    SELECT section_type, title, content 
                    FROM sections 
                    WHERE lesson_id = ?
                    ORDER BY order_num
                """, (lesson_id,))
                sections = cursor.fetchall()
                
                for section_type, section_title, section_content in sections:
                    if section_title:
                        content_parts.append(f"\n**{section_title}**\n")
                    if section_content:
                        content_parts.append(section_content + "\n")
        
        return "\n".join(content_parts) if content_parts else None
    except Exception as e:
        print(f"   Error getting book content: {e}")
        return None
    finally:
        conn.close()


# ============================================================================
# GLM-5 API Functions
# ============================================================================

def get_glm5_client() -> OpenAI:
    """Get GLM-5 API client."""
    if not GLM5_API_KEY:
        raise ValueError("GLM5_API_KEY not set. Please set it in .env file or environment.")
    
    client = OpenAI(
        api_key=GLM5_API_KEY,
        base_url=GLM5_BASE_URL
    )
    return client


def structure_content_with_glm5(client: OpenAI, content: str, subject: str, grade: str) -> Optional[Dict]:
    """Use GLM-5 to structure book content into chapters and lessons."""
    
    prompt = f"""You are an expert educational content organizer. Your task is to structure the following {subject} textbook content for grade {grade} students.

Analyze the content and organize it into a structured course with:
1. A clear course title and description
2. Logical chapters (typically 5-10 per book)
3. Lessons within each chapter (typically 2-5 per chapter)

For each lesson, provide:
- Lesson name
- Main topics/articles (as JSON array)
- Keywords for quiz matching
- Keywords for video matching

Return ONLY valid JSON in this exact format:
{{
    "title": "Course Title",
    "description": "Course description",
    "chapters": [
        {{
            "chapter_number": 1,
            "chapter_name": "Chapter Name",
            "lessons": [
                {{
                    "lesson_number": 1,
                    "lesson_name": "Lesson Name",
                    "main_articles": [
                        {{"title": "Topic 1", "summary": "Brief summary"}},
                        {{"title": "Topic 2", "summary": "Brief summary"}}
                    ],
                    "quiz_keywords": "keyword1, keyword2, keyword3",
                    "video_keywords": "keyword1, keyword2, keyword3"
                }}
            ]
        }}
    ]
}}

Content to structure:
{content[:max_content_chunk]}
"""

    try:
        response = client.chat.completions.create(
            model=GLM5_MODEL,
            messages=[
                {"role": "system", "content": "You are an expert educational content organizer. Always respond with valid JSON only."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=max_tokens,
            temperature=temperature
        )
        
        result_text = response.choices[0].message.content.strip()
        
        # Try to extract JSON from the response
        json_match = re.search(r'\{[\s\S]*\}', result_text)
        if json_match:
            result = json.loads(json_match.group())
            return result
        else:
            print(f"   ⚠️ No valid JSON found in response")
            return None
            
    except json.JSONDecodeError as e:
        print(f"   ⚠️ JSON parsing error: {e}")
        return None
    except Exception as e:
        print(f"   ⚠️ API error: {e}")
        return None


def structure_large_book(client: OpenAI, book_id: int, subject: str, grade: str) -> Optional[Dict]:
    """Structure a large book by processing it in chunks if needed."""
    content = get_book_content(book_id)
    
    if not content:
        print(f"   ⚠️ No content found for book {book_id}")
        return None
    
    # For smaller books, process in one go
    if len(content) <= max_content_chunk:
        return structure_content_with_glm5(client, content, subject, grade)
    
    # For larger books, process in chunks and merge
    print(f"   📖 Large book ({len(content)} chars), processing in chunks...")
    
    chunks = []
    chunk_size = max_content_chunk - 2000  # Leave room for prompt
    
    for i in range(0, len(content), chunk_size):
        chunk = content[i:i + chunk_size]
        chunks.append(chunk)
    
    # Process first chunk to get overall structure
    print(f"   Processing chunk 1/{len(chunks)}...")
    result = structure_content_with_glm5(client, chunks[0], subject, grade)
    
    if result:
        # Add remaining content as additional lessons if needed
        for i, chunk in enumerate(chunks[1:], 2):
            time.sleep(api_delay_seconds)  # Rate limiting
            print(f"   Processing chunk {i}/{len(chunks)}...")
            chunk_result = structure_content_with_glm5(client, chunk, subject, grade)
            
            if chunk_result and 'chapters' in chunk_result:
                # Merge chapters
                result.setdefault('chapters', []).extend(chunk_result['chapters'])
    
    return result


# ============================================================================
# Save Functions
# ============================================================================

def save_structured_course(structured_data: Dict, book_id: int, grade: str, language: str) -> Optional[int]:
    """Save structured course data to the database."""
    conn = sqlite3.connect(structured_courses_db_path)
    cursor = conn.cursor()
    
    try:
        # Insert course
        cursor.execute("""
            INSERT INTO structured_courses (book_id, subject_name, grade, language, title, description)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            book_id,
            structured_data.get('subject', structured_data.get('title', 'Unknown Subject')),
            grade,
            language,
            structured_data.get('title', 'Untitled Course'),
            structured_data.get('description', '')
        ))
        
        course_id = cursor.lastrowid
        
        # Insert chapters and lessons
        for chapter in structured_data.get('chapters', []):
            cursor.execute("""
                INSERT INTO chapters (course_id, chapter_number, chapter_name)
                VALUES (?, ?, ?)
            """, (
                course_id,
                chapter.get('chapter_number', 0),
                chapter.get('chapter_name', 'Untitled Chapter')
            ))
            
            chapter_id = cursor.lastrowid
            
            # Insert lessons
            for lesson in chapter.get('lessons', []):
                main_articles = json.dumps(lesson.get('main_articles', []), ensure_ascii=False)
                
                cursor.execute("""
                    INSERT INTO structured_lessons 
                    (chapter_id, lesson_number, lesson_name, main_articles, quiz_keywords, video_keywords)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    chapter_id,
                    lesson.get('lesson_number', 0),
                    lesson.get('lesson_name', 'Untitled Lesson'),
                    main_articles,
                    lesson.get('quiz_keywords', ''),
                    lesson.get('video_keywords', '')
                ))
        
        conn.commit()
        return course_id
        
    except Exception as e:
        print(f"   ❌ Error saving course: {e}")
        conn.rollback()
        return None
    finally:
        conn.close()


# ============================================================================
# Connection Functions
# ============================================================================

def connect_quizzes_and_videos(course_id: int) -> Dict[str, int]:
    """Connect quizzes and videos to the structured course."""
    connections = {'quizzes': 0, 'videos': 0}
    
    # Get course info
    conn = sqlite3.connect(structured_courses_db_path)
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT subject_name, grade FROM structured_courses WHERE course_id = ?
    """, (course_id,))
    course_info = cursor.fetchone()
    conn.close()
    
    if not course_info:
        return connections
    
    subject, grade = course_info
    
    # Connect quizzes
    if os.path.exists(quizzes_db_path):
        try:
            conn_quiz = sqlite3.connect(quizzes_db_path)
            cursor_quiz = conn_quiz.cursor()
            
            # Find quizzes matching subject and grade
            cursor_quiz.execute("""
                SELECT COUNT(*) FROM quizzes 
                WHERE subject = ? OR grade = ?
            """, (subject, grade))
            
            quiz_count = cursor_quiz.fetchone()[0]
            connections['quizzes'] = quiz_count
            conn_quiz.close()
        except Exception as e:
            print(f"   ⚠️ Error connecting quizzes: {e}")
    
    # Connect videos
    if os.path.exists(videos_db_path):
        try:
            conn_video = sqlite3.connect(videos_db_path)
            cursor_video = conn_video.cursor()
            
            # Find videos matching subject and grade
            cursor_video.execute("""
                SELECT COUNT(*) FROM videos 
                WHERE subject = ? OR grade = ?
            """, (subject, grade))
            
            video_count = cursor_video.fetchone()[0]
            connections['videos'] = video_count
            conn_video.close()
        except Exception as e:
            print(f"   ⚠️ Error connecting videos: {e}")
    
    return connections


# ============================================================================
# Statistics Functions
# ============================================================================

def show_statistics():
    """Show database statistics."""
    print("\n" + "=" * 60)
    print("📊 DATABASE STATISTICS")
    print("=" * 60)
    
    # Books database
    if os.path.exists(book_db_path):
        conn = sqlite3.connect(book_db_path)
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT COUNT(*) FROM books")
            book_count = cursor.fetchone()[0]
            print(f"\n📚 Books Database ({book_db_path}):")
            print(f"   Total books: {book_count}")
            
            cursor.execute("SELECT grade, COUNT(*) FROM books GROUP BY grade")
            for grade, count in cursor.fetchall():
                print(f"   Grade {grade}: {count} books")
        except Exception as e:
            print(f"   Error: {e}")
        finally:
            conn.close()
    
    # Structured courses database
    if os.path.exists(structured_courses_db_path):
        conn = sqlite3.connect(structured_courses_db_path)
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT COUNT(*) FROM structured_courses")
            course_count = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM chapters")
            chapter_count = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM structured_lessons")
            lesson_count = cursor.fetchone()[0]
            
            print(f"\n🎓 Structured Courses ({structured_courses_db_path}):")
            print(f"   Total courses: {course_count}")
            print(f"   Total chapters: {chapter_count}")
            print(f"   Total lessons: {lesson_count}")
        except Exception as e:
            print(f"   Error: {e}")
        finally:
            conn.close()
    
    # Quizzes database
    if os.path.exists(quizzes_db_path):
        conn = sqlite3.connect(quizzes_db_path)
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT COUNT(*) FROM quizzes")
            quiz_count = cursor.fetchone()[0]
            print(f"\n❓ Quizzes Database ({quizzes_db_path}):")
            print(f"   Total quizzes: {quiz_count}")
        except Exception as e:
            print(f"   Error: {e}")
        finally:
            conn.close()
    
    # Videos database
    if os.path.exists(videos_db_path):
        conn = sqlite3.connect(videos_db_path)
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT COUNT(*) FROM videos")
            video_count = cursor.fetchone()[0]
            print(f"\n🎬 Videos Database ({videos_db_path}):")
            print(f"   Total videos: {video_count}")
        except Exception as e:
            print(f"   Error: {e}")
        finally:
            conn.close()
    
    print("\n" + "=" * 60)


# ============================================================================
# Mock Test Function
# ============================================================================

def run_mock_test():
    """Run a test with mock data (no API key needed)."""
    print("\n🧪 Running Mock Test (no API required)")
    print("=" * 60)
    
    # Create database
    create_structured_courses_db()
    
    # Mock structured data
    mock_data = {
        "title": "رياضيات الصف الأول الثانوي",
        "description": "منهج الرياضيات للصف الأول الثانوي",
        "chapters": [
            {
                "chapter_number": 1,
                "chapter_name": "الجبر والمعادلات",
                "lessons": [
                    {
                        "lesson_number": 1,
                        "lesson_name": "حل المعادلات الخطية",
                        "main_articles": [
                            {"title": "المعادلات الخطية", "summary": "مقدمة في حل المعادلات الخطية"}
                        ],
                        "quiz_keywords": "معادلات, خطية, حل",
                        "video_keywords": "معادلات, جبر"
                    }
                ]
            },
            {
                "chapter_number": 2,
                "chapter_name": "الهندسة",
                "lessons": [
                    {
                        "lesson_number": 1,
                        "lesson_name": "المثلثات",
                        "main_articles": [
                            {"title": "أنواع المثلثات", "summary": "شرح أنواع المثلثات المختلفة"}
                        ],
                        "quiz_keywords": "مثلث, هندسة, زوايا",
                        "video_keywords": "مثلثات, هندسة"
                    }
                ]
            }
        ]
    }
    
    # Save mock data
    course_id = save_structured_course(mock_data, book_id=1, grade="1", language="ar")
    
    if course_id:
        print(f"✅ Mock course saved with ID: {course_id}")
        print(f"   Chapters: {len(mock_data['chapters'])}")
        
        # Connect quizzes and videos
        connections = connect_quizzes_and_videos(course_id)
        print(f"   🔗 Connected: {connections['quizzes']} quizzes, {connections['videos']} videos")
    else:
        print("❌ Failed to save mock course")
    
    print("\n" + "=" * 60)
    print("Mock test completed!")


# ============================================================================
# Database-based Structuring (No AI needed)
# ============================================================================

def structure_book_from_db(book_id: int, title: str, subject: str, grade: str) -> Optional[Dict]:
    """Structure a book using existing database structure (no AI needed)."""
    conn = sqlite3.connect(book_db_path)
    cursor = conn.cursor()
    
    try:
        structured_data = {
            "title": title,
            "description": f"منهج {subject} للصف {grade}",
            "chapters": []
        }
        
        # Get units for this book
        cursor.execute("""
            SELECT unit_id, unit_number, title 
            FROM units 
            WHERE book_id = ?
            ORDER BY unit_number
        """, (book_id,))
        units = cursor.fetchall()
        
        for unit_id, unit_num, unit_title in units:
            chapter = {
                "chapter_number": unit_num,
                "chapter_name": unit_title,
                "lessons": []
            }
            
            # Get lessons for this unit
            cursor.execute("""
                SELECT lesson_id, lesson_code, title 
                FROM lessons 
                WHERE unit_id = ?
                ORDER BY lesson_code
            """, (unit_id,))
            lessons = cursor.fetchall()
            
            for lesson_id, lesson_code, lesson_title in lessons:
                # Get sections for this lesson to build keywords
                cursor.execute("""
                    SELECT section_type, title, content 
                    FROM sections 
                    WHERE lesson_id = ?
                    ORDER BY order_num
                """, (lesson_id,))
                sections = cursor.fetchall()
                
                # Build main articles from sections
                main_articles = []
                quiz_keywords = []
                video_keywords = []
                
                for section_type, section_title, section_content in sections:
                    if section_title:
                        summary = ""
                        if section_content:
                            summary = section_content[:200] + "..." if len(section_content) > 200 else section_content
                        main_articles.append({
                            "title": section_title,
                            "summary": summary
                        })
                    
                    # Extract keywords from content
                    if section_content:
                        # Simple keyword extraction - get important Arabic words
                        words = re.findall(r'[\u0600-\u06FF]+', section_content)
                        unique_words = list(set(words))[:5]
                        quiz_keywords.extend(unique_words[:3])
                        video_keywords.extend(unique_words[:2])
                
                # Try to parse lesson_code as int, otherwise use index
                try:
                    lesson_num = int(lesson_code) if lesson_code.isdigit() else len(chapter["lessons"]) + 1
                except:
                    lesson_num = len(chapter["lessons"]) + 1
                
                lesson_data = {
                    "lesson_number": lesson_num,
                    "lesson_name": lesson_title,
                    "main_articles": main_articles[:5],  # Limit to 5 articles
                    "quiz_keywords": ", ".join(list(set(quiz_keywords))[:10]),
                    "video_keywords": ", ".join(list(set(video_keywords))[:5])
                }
                
                chapter["lessons"].append(lesson_data)
            
            structured_data["chapters"].append(chapter)
        
        return structured_data
        
    except Exception as e:
        print(f"   Error structuring book: {e}")
        return None
    finally:
        conn.close()


# ============================================================================
# Main Processing Function
# ============================================================================

def process_all_books(limit: Optional[int] = None, specific_book_id: Optional[int] = None, use_ai: bool = True):
    """Process all books and create structured courses."""
    print("\n" + "=" * 60)
    print("📚 SMART EDUCATION - COURSE STRUCTURING")
    print("=" * 60)
    
    # Create database
    create_structured_courses_db()
    
    # Get GLM-5 client if using AI
    client = None
    if use_ai:
        try:
            client = get_glm5_client()
            print(f"✅ Connected to GLM-5 ({GLM5_MODEL})")
        except ValueError as e:
            print(f"⚠️ {e}")
            print("💡 Falling back to database-based structuring (no AI)")
            use_ai = False
    
    # Get books
    books = get_books_from_db()
    
    if not books:
        print("❌ No books found in database")
        return
    
    print(f"📚 Found {len(books)} books in database")
    
    # Apply limit
    if limit:
        books = books[:limit]
        print(f"   Processing first {limit} books")
    
    # Filter to specific book if requested
    if specific_book_id:
        books = [b for b in books if b[0] == specific_book_id]
        if not books:
            print(f"❌ Book ID {specific_book_id} not found")
            return
        print(f"   Processing specific book ID: {specific_book_id}")
    
    success_count = 0
    fail_count = 0
    
    for i, book in enumerate(books):
        book_id, title, grade, subject, language, unit_count, lesson_count = book
        
        print(f"\n[{i+1}/{len(books)}] Processing: {title} ({grade} - {subject})")
        print(f"   📊 {unit_count} units, {lesson_count} lessons")
        
        # Structure the book
        if use_ai and client:
            structured_data = structure_large_book(client, book_id, subject, grade)
        else:
            structured_data = structure_book_from_db(book_id, title, subject, grade)
        
        if not structured_data:
            print(f"   ⚠️ Failed to structure book {book_id}")
            fail_count += 1
            continue
        
        # Save to database
        course_id = save_structured_course(structured_data, book_id, grade, language)
        
        if course_id:
            print(f"   ✅ Saved course with {len(structured_data.get('chapters', []))} chapters")
            
            # Connect quizzes and videos
            connections = connect_quizzes_and_videos(course_id)
            print(f"   🔗 Connected: {connections['quizzes']} quizzes, {connections['videos']} videos")
            
            success_count += 1
        else:
            print(f"   ❌ Failed to save course")
            fail_count += 1
        
        # Rate limiting (only for AI calls)
        if use_ai and client and i < len(books) - 1:
            time.sleep(api_delay_seconds)
    
    print("\n" + "=" * 60)
    print(f"✅ Completed: {success_count} successful, {fail_count} failed")
    print("=" * 60)


# ============================================================================
# Main Entry Point
# ============================================================================

def main():
    """Main entry point with CLI arguments."""
    parser = argparse.ArgumentParser(
        description="Structure book content using GLM-5 AI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python structure_courses.py                    # Process all books
  python structure_courses.py --limit 5          # Process first 5 books
  python structure_courses.py --book-id 1        # Process specific book
  python structure_courses.py --test             # Test with one book
  python structure_courses.py --mock             # Test with mock API (no key needed)
  python structure_courses.py --stats            # Show database statistics
  python structure_courses.py --no-ai            # Process without AI (use DB structure)
        """
    )
    
    parser.add_argument('--limit', type=int, help='Limit number of books to process')
    parser.add_argument('--book-id', type=int, help='Process specific book by ID')
    parser.add_argument('--test', action='store_true', help='Test with first book only')
    parser.add_argument('--stats', action='store_true', help='Show database statistics')
    parser.add_argument('--mock', action='store_true', help='Test with mock API (no key needed)')
    parser.add_argument('--no-ai', action='store_true', help='Process without AI (use DB structure)')
    
    args = parser.parse_args()
    
    if args.stats:
        show_statistics()
    elif args.mock:
        run_mock_test()
    elif args.test:
        process_all_books(limit=1, use_ai=not args.no_ai)
    else:
        process_all_books(limit=args.limit, specific_book_id=args.book_id, use_ai=not args.no_ai)


if __name__ == "__main__":
    main()
