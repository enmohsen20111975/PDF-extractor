#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SmartEducation Course Builder - Frontend Application
=====================================================
Modern web interface for PDF processing and course building.
Uses local AI (llama-cpp-python) for content generation.

Features:
- PDF upload and processing
- Real-time processing status
- Course preview and export
- Simulation and infographic generation
- Modern, responsive UI

Usage:
    python -m code.frontend.app
    or
    cd code/frontend && python app.py
"""

import os
import sys
import json
import uuid
import threading
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict

# Fix path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from flask import Flask, render_template, request, jsonify, redirect, url_for, flash, send_file
from flask_cors import CORS
import sqlite3

# Configuration
app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'smarteducation-secret-key-2024')
CORS(app)

# Paths
BASE_DIR = Path(__file__).parent.parent.parent
DB_PATH = BASE_DIR / "structured_courses.db"
BOOKS_DB_PATH = BASE_DIR / "books.db"
SOURCE_DATA_PATH = os.environ.get("SOURCE_DATA_PATH", "D:/My WebStie Applications/studying/sourceData")
MODELS_PATH = os.environ.get("MODELS_PATH", "D:/Models")

# Processing status storage (in-memory for demo, use Redis in production)
processing_status: Dict[str, Dict] = {}


# ============================================================================
# Template Filters
# ============================================================================

@app.template_filter('datetime')
def format_datetime(value):
    """Format datetime string"""
    if not value:
        return ""
    try:
        dt = datetime.fromisoformat(str(value).replace('Z', '+00:00'))
        return dt.strftime('%Y-%m-%d %H:%M')
    except:
        return str(value)


# ============================================================================
# Routes - Main Pages
# ============================================================================

@app.route('/')
def index():
    """Main dashboard page"""
    stats = get_system_stats()
    return render_template('index.html', stats=stats)


@app.route('/books')
def books():
    """Books management page"""
    books_list = get_registered_books()
    return render_template('books.html', books=books_list)


@app.route('/courses')
def courses():
    """Courses page"""
    courses_list = get_structured_courses()
    return render_template('courses.html', courses=courses_list)


@app.route('/process')
def process():
    """Processing page"""
    return render_template('process.html', status=processing_status)


@app.route('/settings')
def settings():
    """Settings page"""
    models = get_available_models()
    config = get_current_config()
    return render_template('settings.html', models=models, config=config)


# ============================================================================
# Routes - API Endpoints
# ============================================================================

@app.route('/api/scan-books', methods=['POST'])
def api_scan_books():
    """Scan source directory for PDF books"""
    try:
        from code.builders.local_course_builder import LocalCourseBuilder
        
        builder = LocalCourseBuilder(
            source_path=SOURCE_DATA_PATH,
            db_path=str(DB_PATH)
        )
        
        books = builder.scan_source_directory()
        registered = 0
        
        for book in books:
            if builder.register_book(book):
                registered += 1
        
        return jsonify({
            "success": True,
            "found": len(books),
            "registered": registered,
            "message": f"Found {len(books)} books, registered {registered}"
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route('/api/books')
def api_get_books():
    """Get list of registered books"""
    books = get_registered_books()
    return jsonify(books)


@app.route('/api/books/<book_id>')
def api_get_book(book_id):
    """Get single book details"""
    book = get_book_details(book_id)
    if book:
        return jsonify(book)
    return jsonify({"error": "Book not found"}), 404


@app.route('/api/process-book/<book_id>', methods=['POST'])
def api_process_book(book_id):
    """Start processing a book"""
    try:
        process_id = str(uuid.uuid4())
        
        # Initialize status
        processing_status[process_id] = {
            "book_id": book_id,
            "status": "starting",
            "progress": 0,
            "message": "Initializing...",
            "started_at": datetime.now().isoformat(),
            "completed_at": None
        }
        
        # Start processing in background thread
        thread = threading.Thread(
            target=process_book_background,
            args=(process_id, book_id)
        )
        thread.daemon = True
        thread.start()
        
        return jsonify({
            "success": True,
            "process_id": process_id,
            "message": "Processing started"
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route('/api/process-status/<process_id>')
def api_process_status(process_id):
    """Get processing status"""
    status = processing_status.get(process_id)
    if status:
        return jsonify(status)
    return jsonify({"error": "Process not found"}), 404


@app.route('/api/process-all', methods=['POST'])
def api_process_all():
    """Start processing all pending books"""
    try:
        limit = request.json.get('limit', 0)
        
        process_id = str(uuid.uuid4())
        
        processing_status[process_id] = {
            "status": "starting",
            "progress": 0,
            "message": "Starting batch processing...",
            "started_at": datetime.now().isoformat(),
            "completed_at": None,
            "processed": 0,
            "failed": 0,
            "total": 0
        }
        
        # Start batch processing in background
        thread = threading.Thread(
            target=process_all_background,
            args=(process_id, limit)
        )
        thread.daemon = True
        thread.start()
        
        return jsonify({
            "success": True,
            "process_id": process_id,
            "message": "Batch processing started"
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route('/api/courses')
def api_get_courses():
    """Get list of structured courses"""
    courses = get_structured_courses()
    return jsonify(courses)


@app.route('/api/courses/<course_id>')
def api_get_course(course_id):
    """Get course details with chapters and lessons"""
    course = get_course_details(course_id)
    if course:
        return jsonify(course)
    return jsonify({"error": "Course not found"}), 404


@app.route('/api/export-course/<course_id>')
def api_export_course(course_id):
    """Export course as JSON"""
    course = get_course_details(course_id)
    if course:
        export_path = BASE_DIR / "exports" / f"course_{course_id}.json"
        export_path.parent.mkdir(exist_ok=True)
        
        with open(export_path, 'w', encoding='utf-8') as f:
            json.dump(course, f, ensure_ascii=False, indent=2)
        
        return send_file(export_path, as_attachment=True)
    return jsonify({"error": "Course not found"}), 404


@app.route('/api/generate-quiz/<lesson_id>', methods=['POST'])
def api_generate_quiz(lesson_id):
    """Generate quiz for lesson using local AI"""
    try:
        num_questions = request.json.get('num_questions', 5)
        difficulty = request.json.get('difficulty', 'medium')
        
        # Get lesson content
        lesson = get_lesson_content(lesson_id)
        if not lesson:
            return jsonify({"error": "Lesson not found"}), 404
        
        # Generate quiz using local AI
        from code.ai.local_ai_client import LocalAICourseBuilder
        
        builder = LocalAICourseBuilder()
        questions = builder.generate_quiz(
            content=lesson.get('content', ''),
            num_questions=num_questions,
            difficulty=difficulty
        )
        
        return jsonify({
            "success": True,
            "lesson_id": lesson_id,
            "questions": questions
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route('/api/generate-infographic/<lesson_id>', methods=['POST'])
def api_generate_infographic(lesson_id):
    """Generate infographic data for lesson"""
    try:
        lesson = get_lesson_content(lesson_id)
        if not lesson:
            return jsonify({"error": "Lesson not found"}), 404
        
        # Generate infographic structure
        infographic = generate_infographic_data(lesson)
        
        return jsonify({
            "success": True,
            "lesson_id": lesson_id,
            "infographic": infographic
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route('/api/stats')
def api_get_stats():
    """Get system statistics"""
    stats = get_system_stats()
    return jsonify(stats)


@app.route('/api/models')
def api_get_models():
    """Get available AI models"""
    models = get_available_models()
    return jsonify(models)


@app.route('/api/test-ai', methods=['POST'])
def api_test_ai():
    """Test AI connection"""
    try:
        from code.ai.local_ai_client import LocalAIClient
        
        client = LocalAIClient()
        response = client.generate(
            "مرحباً، اختبار الاتصال",
            max_tokens=50
        )
        
        return jsonify({
            "success": True,
            "response": response,
            "model_info": client.get_model_info()
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


# ============================================================================
# Background Processing Functions
# ============================================================================

def process_book_background(process_id: str, book_id: str):
    """Process a single book in background"""
    try:
        processing_status[process_id]["status"] = "processing"
        processing_status[process_id]["message"] = "Loading AI model..."
        processing_status[process_id]["progress"] = 10
        
        from code.builders.local_course_builder import LocalCourseBuilder
        
        builder = LocalCourseBuilder(
            source_path=SOURCE_DATA_PATH,
            db_path=str(DB_PATH)
        )
        
        processing_status[process_id]["message"] = "Extracting PDF content..."
        processing_status[process_id]["progress"] = 30
        
        processing_status[process_id]["message"] = "Structuring content with AI..."
        processing_status[process_id]["progress"] = 50
        
        success = builder.process_book(book_id)
        
        if success:
            processing_status[process_id]["status"] = "completed"
            processing_status[process_id]["message"] = "Processing completed successfully!"
            processing_status[process_id]["progress"] = 100
        else:
            processing_status[process_id]["status"] = "failed"
            processing_status[process_id]["message"] = "Processing failed"
            processing_status[process_id]["progress"] = 0
        
    except Exception as e:
        processing_status[process_id]["status"] = "failed"
        processing_status[process_id]["message"] = f"Error: {str(e)}"
        processing_status[process_id]["progress"] = 0
    
    finally:
        processing_status[process_id]["completed_at"] = datetime.now().isoformat()


def process_all_background(process_id: str, limit: int):
    """Process all pending books in background"""
    try:
        processing_status[process_id]["status"] = "processing"
        
        from code.builders.local_course_builder import LocalCourseBuilder
        
        builder = LocalCourseBuilder(
            source_path=SOURCE_DATA_PATH,
            db_path=str(DB_PATH)
        )
        
        # Get pending books
        books = builder.get_registered_books()
        pending = [b for b in books if not b.get('processed')]
        
        if limit > 0:
            pending = pending[:limit]
        
        processing_status[process_id]["total"] = len(pending)
        
        for i, book in enumerate(pending):
            processing_status[process_id]["message"] = f"Processing: {book['title']}"
            processing_status[process_id]["progress"] = int((i / len(pending)) * 100)
            
            try:
                success = builder.process_book(book['book_id'])
                if success:
                    processing_status[process_id]["processed"] += 1
                else:
                    processing_status[process_id]["failed"] += 1
            except:
                processing_status[process_id]["failed"] += 1
        
        processing_status[process_id]["status"] = "completed"
        processing_status[process_id]["message"] = "Batch processing completed!"
        processing_status[process_id]["progress"] = 100
        
    except Exception as e:
        processing_status[process_id]["status"] = "failed"
        processing_status[process_id]["message"] = f"Error: {str(e)}"
    
    finally:
        processing_status[process_id]["completed_at"] = datetime.now().isoformat()


# ============================================================================
# Database Helper Functions
# ============================================================================

def get_db_connection():
    """Get database connection"""
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def get_system_stats() -> Dict:
    """Get system statistics"""
    stats = {
        "total_books": 0,
        "processed_books": 0,
        "pending_books": 0,
        "total_courses": 0,
        "total_chapters": 0,
        "total_lessons": 0,
        "models_available": 0
    }
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Books stats
        cursor.execute("SELECT COUNT(*) FROM books_registry")
        stats["total_books"] = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM books_registry WHERE processed = 1")
        stats["processed_books"] = cursor.fetchone()[0]
        
        stats["pending_books"] = stats["total_books"] - stats["processed_books"]
        
        # Courses stats
        cursor.execute("SELECT COUNT(*) FROM structured_courses")
        stats["total_courses"] = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM chapters")
        stats["total_chapters"] = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM structured_lessons")
        stats["total_lessons"] = cursor.fetchone()[0]
        
        conn.close()
    except:
        pass
    
    # Count models
    try:
        if os.path.exists(MODELS_PATH):
            for root, dirs, files in os.walk(MODELS_PATH):
                stats["models_available"] += sum(1 for f in files if f.endswith('.gguf'))
    except:
        pass
    
    return stats


def get_registered_books() -> List[Dict]:
    """Get list of registered books"""
    books = []
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM books_registry ORDER BY created_at DESC")
        books = [dict(row) for row in cursor.fetchall()]
        conn.close()
    except:
        pass
    return books


def get_book_details(book_id: str) -> Optional[Dict]:
    """Get single book details"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM books_registry WHERE book_id = ?", (book_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None
    except:
        return None


def get_structured_courses() -> List[Dict]:
    """Get list of structured courses"""
    courses = []
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT c.*, 
                   COUNT(DISTINCT ch.chapter_id) as chapter_count,
                   COUNT(DISTINCT sl.lesson_id) as lesson_count
            FROM structured_courses c
            LEFT JOIN chapters ch ON c.course_id = ch.course_id
            LEFT JOIN structured_lessons sl ON ch.chapter_id = sl.chapter_id
            GROUP BY c.course_id
            ORDER BY c.created_at DESC
        """)
        courses = [dict(row) for row in cursor.fetchall()]
        conn.close()
    except:
        pass
    return courses


def get_course_details(course_id: int) -> Optional[Dict]:
    """Get course details with chapters and lessons"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get course
        cursor.execute("SELECT * FROM structured_courses WHERE course_id = ?", (course_id,))
        course = cursor.fetchone()
        if not course:
            return None
        
        course_dict = dict(course)
        
        # Get chapters
        cursor.execute("""
            SELECT * FROM chapters 
            WHERE course_id = ? 
            ORDER BY chapter_number
        """, (course_id,))
        chapters = []
        
        for chapter in cursor.fetchall():
            chapter_dict = dict(chapter)
            
            # Get lessons for chapter
            cursor.execute("""
                SELECT * FROM structured_lessons 
                WHERE chapter_id = ? 
                ORDER BY lesson_number
            """, (chapter_dict['chapter_id'],))
            chapter_dict['lessons'] = [dict(row) for row in cursor.fetchall()]
            chapters.append(chapter_dict)
        
        course_dict['chapters'] = chapters
        conn.close()
        return course_dict
    except:
        return None


def get_lesson_content(lesson_id: int) -> Optional[Dict]:
    """Get lesson content"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM structured_lessons WHERE lesson_id = ?", (lesson_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None
    except:
        return None


def get_available_models() -> List[Dict]:
    """Get available GGUF models"""
    models = []
    try:
        if os.path.exists(MODELS_PATH):
            for root, dirs, files in os.walk(MODELS_PATH):
                for file in files:
                    if file.endswith('.gguf'):
                        full_path = os.path.join(root, file)
                        size_mb = os.path.getsize(full_path) / (1024 * 1024)
                        models.append({
                            "filename": file,
                            "path": full_path,
                            "size_mb": round(size_mb, 2),
                            "estimated_ram_gb": round(size_mb * 1.5 / 1024, 2)
                        })
    except:
        pass
    return models


def get_current_config() -> Dict:
    """Get current configuration"""
    return {
        "models_path": MODELS_PATH,
        "source_path": SOURCE_DATA_PATH,
        "db_path": str(DB_PATH),
        "local_n_ctx": os.environ.get("LOCAL_N_CTX", "4096"),
        "local_n_threads": os.environ.get("LOCAL_N_THREADS", "6"),
        "local_temperature": os.environ.get("LOCAL_TEMPERATURE", "0.2"),
        "local_max_tokens": os.environ.get("LOCAL_MAX_TOKENS", "2048")
    }


def generate_infographic_data(lesson: Dict) -> Dict:
    """Generate infographic data structure for a lesson"""
    # Extract key concepts from lesson
    main_articles = json.loads(lesson.get('main_articles', '[]'))
    
    infographic = {
        "title": lesson.get('lesson_name', ''),
        "type": "educational",
        "layout": "vertical",
        "sections": [],
        "colors": {
            "primary": "#3498db",
            "secondary": "#2ecc71",
            "accent": "#e74c3c",
            "background": "#f8f9fa"
        }
    }
    
    # Create sections from main articles
    for i, article in enumerate(main_articles[:5]):
        section = {
            "id": f"section_{i}",
            "title": article.get('title', ''),
            "content": article.get('summary', ''),
            "icon": get_icon_for_topic(article.get('title', '')),
            "order": i + 1
        }
        infographic["sections"].append(section)
    
    # Add quiz keywords as tags
    if lesson.get('quiz_keywords'):
        infographic["tags"] = [k.strip() for k in lesson['quiz_keywords'].split(',')]
    
    return infographic


def get_icon_for_topic(topic: str) -> str:
    """Get appropriate icon for topic"""
    icons = {
        "معادلة": "calculator",
        "دالة": "chart-line",
        "مثلث": "shapes",
        "دائرة": "circle",
        "فيزياء": "atom",
        "كيمياء": "flask",
        "أحياء": "dna",
        "رياضيات": "square-root-alt",
        "تاريخ": "landmark",
        "جغرافيا": "globe",
        "لغة": "language"
    }
    
    for key, icon in icons.items():
        if key in topic:
            return icon
    
    return "book"


# ============================================================================
# Main Entry Point
# ============================================================================

if __name__ == '__main__':
    print("\n" + "="*60)
    print("SmartEducation Course Builder - Frontend")
    print("="*60)
    print(f"\nStarting server on http://localhost:5000")
    print("Press Ctrl+C to stop\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000)
