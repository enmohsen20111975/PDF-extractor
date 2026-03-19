#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SmartEducation.sbs - Full Educational Platform
Flask web app with subjects, chapters, lessons, videos, and quizzes
"""

from flask import Flask, render_template, jsonify, request, send_from_directory, g
import sqlite3
import os
import sys
from pathlib import Path

# Fix Windows console encoding
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

app = Flask(__name__, static_folder='../content', template_folder='../templates')

# Database paths
BASE_DIR = Path(__file__).parent.parent
BOOKS_DB = BASE_DIR / 'books.db'
QUIZZES_DB = BASE_DIR / 'quizzes.db'
VIDEOS_DB = BASE_DIR / 'videos.db'
IMAGES_PATH = BASE_DIR / 'content' / 'images'

# Subject icons mapping
SUBJECT_ICONS = {
    'mathematics': 'fa-square-root-variable',
    'physics': 'fa-atom',
    'chemistry': 'fa-flask',
    'biology': 'fa-dna',
    'arabic_language': 'fa-book-quran',
    'english_language': 'fa-language',
    'french_language': 'fa-language',
    'german_language': 'fa-language',
    'spanish_language': 'fa-language',
    'italian_language': 'fa-language',
    'history': 'fa-landmark',
    'geography': 'fa-earth-africa',
    'philosophy': 'fa-brain',
    'religion': 'fa-mosque',
    'national_education': 'fa-flag',
    'programming': 'fa-code',
    'integrated_science': 'fa-microscope',
    'applied_mathematics': 'fa-calculator',
    'pure_mathematics': 'fa-infinity',
    'grammar_morphology': 'fa-spell-check',
    'literature_taha_hussein': 'fa-book-open',
    'default': 'fa-book'
}

# Grade names in Arabic
GRADE_NAMES = {
    'grade-10': 'الصف الأول الثانوي',
    'grade-11': 'الصف الثاني الثانوي',
    'grade-12': 'الصف الثالث الثانوي'
}

# Subject names in Arabic
SUBJECT_NAMES = {
    'mathematics': 'الرياضيات',
    'physics': 'الفيزياء',
    'chemistry': 'الكيمياء',
    'biology': 'الأحياء',
    'arabic_language': 'اللغة العربية',
    'english_language': 'اللغة الإنجليزية',
    'french_language': 'اللغة الفرنسية',
    'german_language': 'اللغة الألمانية',
    'spanish_language': 'اللغة الإسبانية',
    'italian_language': 'اللغة الإيطالية',
    'history': 'التاريخ',
    'geography': 'الجغرافيا',
    'philosophy': 'الفلسفة والمنطق',
    'religion': 'التربية الدينية',
    'national_education': 'التربية الوطنية',
    'programming': 'البرمجة والذكاء الاصطناعي',
    'integrated_science': 'العلوم المتكاملة',
    'applied_mathematics': 'الرياضيات التطبيقية',
    'pure_mathematics': 'الرياضيات البحتة',
    'grammar_morphology': 'النحو والصرف',
    'literature_taha_hussein': 'الأيام - طه حسين'
}


def get_books_db():
    """Get books database connection."""
    if 'books_db' not in g:
        g.books_db = sqlite3.connect(BOOKS_DB)
        g.books_db.row_factory = sqlite3.Row
    return g.books_db


def get_quizzes_db():
    """Get quizzes database connection."""
    if 'quizzes_db' not in g:
        g.quizzes_db = sqlite3.connect(QUIZZES_DB)
        g.quizzes_db.row_factory = sqlite3.Row
    return g.quizzes_db


def get_videos_db():
    """Get videos database connection."""
    if 'videos_db' not in g:
        if VIDEOS_DB.exists():
            g.videos_db = sqlite3.connect(VIDEOS_DB)
            g.videos_db.row_factory = sqlite3.Row
        else:
            g.videos_db = None
    return g.videos_db


@app.teardown_appcontext
def close_db(error):
    """Close database connections."""
    db = g.pop('books_db', None)
    if db is not None:
        db.close()
    db = g.pop('quizzes_db', None)
    if db is not None:
        db.close()
    db = g.pop('videos_db', None)
    if db is not None:
        db.close()


# ==================== MAIN ROUTES ====================

@app.route('/')
def index():
    """Home page - educational platform dashboard."""
    conn = get_books_db()
    cursor = conn.cursor()
    
    # Get all books organized by grade
    cursor.execute("""
        SELECT b.*, 
               (SELECT COUNT(*) FROM units WHERE book_id = b.book_id) as unit_count,
               (SELECT COUNT(*) FROM lessons l JOIN units u ON l.unit_id = u.unit_id WHERE u.book_id = b.book_id) as lesson_count
        FROM books b
        ORDER BY b.grade, b.subject
    """)
    books = cursor.fetchall()
    
    # Organize by grade
    grades = {}
    for book in books:
        grade = book['grade']
        if grade not in grades:
            grades[grade] = {
                'name': GRADE_NAMES.get(grade, grade),
                'books': []
            }
        grades[grade]['books'].append(book)
    
    # Get overall statistics
    stats = {}
    for table in ['books', 'units', 'lessons', 'sections', 'images']:
        cursor.execute(f"SELECT COUNT(*) FROM {table}")
        stats[table] = cursor.fetchone()[0]
    
    # Get quiz statistics
    try:
        quiz_conn = get_quizzes_db()
        quiz_cursor = quiz_conn.cursor()
        quiz_cursor.execute("SELECT COUNT(*) FROM quizzes")
        stats['quizzes'] = quiz_cursor.fetchone()[0]
        quiz_cursor.execute("SELECT COUNT(*) FROM questions")
        stats['questions'] = quiz_cursor.fetchone()[0]
    except:
        stats['quizzes'] = 0
        stats['questions'] = 0
    
    # Get video statistics
    try:
        video_conn = get_videos_db()
        if video_conn:
            video_cursor = video_conn.cursor()
            video_cursor.execute("SELECT COUNT(*) FROM videos")
            stats['videos'] = video_cursor.fetchone()[0]
            video_cursor.execute("SELECT COUNT(*) FROM trainers")
            stats['trainers'] = video_cursor.fetchone()[0]
        else:
            stats['videos'] = 0
            stats['trainers'] = 0
    except:
        stats['videos'] = 0
        stats['trainers'] = 0
    
    return render_template('index.html', grades=grades, stats=stats, 
                         subject_icons=SUBJECT_ICONS, subject_names=SUBJECT_NAMES)


@app.route('/grade/<grade>')
def grade_page(grade):
    """Grade page - show all subjects for a grade."""
    conn = get_books_db()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT b.*, 
               (SELECT COUNT(*) FROM units WHERE book_id = b.book_id) as unit_count,
               (SELECT COUNT(*) FROM lessons l JOIN units u ON l.unit_id = u.unit_id WHERE u.book_id = b.book_id) as lesson_count
        FROM books b
        WHERE b.grade = ?
        ORDER BY b.subject
    """, (grade,))
    books = cursor.fetchall()
    
    grade_name = GRADE_NAMES.get(grade, grade)
    
    return render_template('grade.html', books=books, grade=grade, 
                         grade_name=grade_name, subject_icons=SUBJECT_ICONS,
                         subject_names=SUBJECT_NAMES)


@app.route('/subject/<subject>')
def subject_page(subject):
    """Subject page - show all books for a subject across grades."""
    conn = get_books_db()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT b.*, 
               (SELECT COUNT(*) FROM units WHERE book_id = b.book_id) as unit_count,
               (SELECT COUNT(*) FROM lessons l JOIN units u ON l.unit_id = u.unit_id WHERE u.book_id = b.book_id) as lesson_count
        FROM books b
        WHERE b.subject = ?
        ORDER BY b.grade
    """, (subject,))
    books = cursor.fetchall()
    
    subject_name = SUBJECT_NAMES.get(subject, subject)
    
    return render_template('subject.html', books=books, subject=subject,
                         subject_name=subject_name, grade_names=GRADE_NAMES,
                         subject_icons=SUBJECT_ICONS)


# ==================== BOOK ROUTES ====================

@app.route('/book/<int:book_id>')
def book_detail(book_id):
    """Book detail page - show units and chapters."""
    conn = get_books_db()
    cursor = conn.cursor()
    
    # Get book info
    cursor.execute("SELECT * FROM books WHERE book_id = ?", (book_id,))
    book = cursor.fetchone()
    
    if not book:
        return "Book not found", 404
    
    # Get units with lesson counts
    cursor.execute("""
        SELECT u.*, 
               (SELECT COUNT(*) FROM lessons WHERE unit_id = u.unit_id) as lesson_count
        FROM units u
        WHERE u.book_id = ?
        ORDER BY u.unit_number
    """, (book_id,))
    units = cursor.fetchall()
    
    # Get all lessons for this book
    cursor.execute("""
        SELECT l.*, u.unit_number, u.title as unit_title
        FROM lessons l
        JOIN units u ON l.unit_id = u.unit_id
        WHERE u.book_id = ?
        ORDER BY u.unit_number, l.lesson_code
    """, (book_id,))
    lessons = cursor.fetchall()
    
    # Get quizzes for this book
    quizzes = []
    try:
        quiz_conn = get_quizzes_db()
        quiz_cursor = quiz_conn.cursor()
        quiz_cursor.execute("""
            SELECT * FROM quizzes 
            WHERE grade = ? AND subject = ?
            ORDER BY unit_number, created_at DESC
        """, (book['grade'], book['subject']))
        quizzes = quiz_cursor.fetchall()
    except:
        pass
    
    # Get videos for this book
    videos = []
    try:
        video_conn = get_videos_db()
        if video_conn:
            video_cursor = video_conn.cursor()
            video_cursor.execute("""
                SELECT v.*, t.name as trainer_name
                FROM videos v
                LEFT JOIN trainers t ON v.trainer_id = t.trainer_id
                WHERE v.grade = ? AND v.subject = ?
                ORDER BY v.lesson_number, v.created_at DESC
                LIMIT 20
            """, (book['grade'], book['subject']))
            videos = video_cursor.fetchall()
    except:
        pass
    
    return render_template('book.html', book=book, units=units, lessons=lessons,
                         quizzes=quizzes, videos=videos, 
                         grade_names=GRADE_NAMES, subject_names=SUBJECT_NAMES)


@app.route('/unit/<int:unit_id>')
def unit_detail(unit_id):
    """Unit detail page - show all lessons in a unit."""
    conn = get_books_db()
    cursor = conn.cursor()
    
    # Get unit info with book
    cursor.execute("""
        SELECT u.*, b.title as book_title, b.book_id, b.grade, b.subject
        FROM units u
        JOIN books b ON u.book_id = b.book_id
        WHERE u.unit_id = ?
    """, (unit_id,))
    unit = cursor.fetchone()
    
    if not unit:
        return "Unit not found", 404
    
    # Get lessons
    cursor.execute("""
        SELECT * FROM lessons
        WHERE unit_id = ?
        ORDER BY lesson_code
    """, (unit_id,))
    lessons = cursor.fetchall()
    
    return render_template('unit.html', unit=unit, lessons=lessons,
                         grade_names=GRADE_NAMES, subject_names=SUBJECT_NAMES)


@app.route('/lesson/<int:lesson_id>')
def lesson_detail(lesson_id):
    """Lesson detail page - show sections and content."""
    conn = get_books_db()
    cursor = conn.cursor()
    
    # Get lesson info with book and unit
    cursor.execute("""
        SELECT l.*, u.title as unit_title, u.unit_number, u.unit_id,
               b.title as book_title, b.book_id, b.grade, b.subject, b.language
        FROM lessons l
        JOIN units u ON l.unit_id = u.unit_id
        JOIN books b ON u.book_id = b.book_id
        WHERE l.lesson_id = ?
    """, (lesson_id,))
    lesson = cursor.fetchone()
    
    if not lesson:
        return "Lesson not found", 404
    
    # Get sections
    cursor.execute("""
        SELECT * FROM sections
        WHERE lesson_id = ?
        ORDER BY order_num
    """, (lesson_id,))
    sections = cursor.fetchall()
    
    # Get images
    cursor.execute("""
        SELECT * FROM images
        WHERE lesson_id = ?
        ORDER BY page_number
    """, (lesson_id,))
    images = cursor.fetchall()
    
    # Get examples
    cursor.execute("""
        SELECT e.* FROM examples e
        JOIN sections s ON e.section_id = s.section_id
        WHERE s.lesson_id = ?
        ORDER BY e.example_number
    """, (lesson_id,))
    examples = cursor.fetchall()
    
    # Get related quizzes
    quizzes = []
    try:
        quiz_conn = get_quizzes_db()
        quiz_cursor = quiz_conn.cursor()
        quiz_cursor.execute("""
            SELECT * FROM quizzes 
            WHERE lesson_id = ?
            ORDER BY created_at DESC
        """, (lesson_id,))
        quizzes = quiz_cursor.fetchall()
    except:
        pass
    
    # Get related videos
    videos = []
    try:
        video_conn = get_videos_db()
        if video_conn:
            video_cursor = video_conn.cursor()
            video_cursor.execute("""
                SELECT v.*, t.name as trainer_name
                FROM videos v
                LEFT JOIN trainers t ON v.trainer_id = t.trainer_id
                WHERE v.grade = ? AND v.subject = ? AND v.lesson_number = ?
                ORDER BY v.created_at DESC
            """, (lesson['grade'], lesson['subject'], lesson_id))
            videos = video_cursor.fetchall()
    except:
        pass
    
    return render_template('lesson.html', lesson=lesson, sections=sections, 
                         images=images, examples=examples, quizzes=quizzes,
                         videos=videos, grade_names=GRADE_NAMES, 
                         subject_names=SUBJECT_NAMES)


# ==================== VIDEO ROUTES ====================

@app.route('/videos')
def videos_list():
    """Videos page - show all videos organized by grade and subject."""
    video_conn = get_videos_db()
    
    if not video_conn:
        return render_template('videos.html', videos=[], grades={}, 
                             trainers=[], grade_names=GRADE_NAMES,
                             subject_names=SUBJECT_NAMES, subject_icons=SUBJECT_ICONS,
                             error="قاعدة بيانات الفيديوهات غير متوفرة")
    
    cursor = video_conn.cursor()
    
    # Get all videos with trainer info
    cursor.execute("""
        SELECT v.*, t.name as trainer_name, t.channel_title
        FROM videos v
        LEFT JOIN trainers t ON v.trainer_id = t.trainer_id
        ORDER BY v.grade, v.subject, v.lesson_number
    """)
    videos = cursor.fetchall()
    
    # Organize by grade
    grades = {}
    for video in videos:
        grade = video['grade']
        subject = video['subject']
        if grade not in grades:
            grades[grade] = {'name': GRADE_NAMES.get(grade, grade), 'subjects': {}}
        if subject not in grades[grade]['subjects']:
            grades[grade]['subjects'][subject] = {
                'name': SUBJECT_NAMES.get(subject, subject),
                'videos': []
            }
        grades[grade]['subjects'][subject]['videos'].append(video)
    
    # Get trainers
    cursor.execute("""
        SELECT t.*, (SELECT COUNT(*) FROM videos WHERE trainer_id = t.trainer_id) as video_count
        FROM trainers t
        ORDER BY t.rating DESC
    """)
    trainers = cursor.fetchall()
    
    return render_template('videos.html', grades=grades, trainers=trainers,
                         grade_names=GRADE_NAMES, subject_names=SUBJECT_NAMES,
                         subject_icons=SUBJECT_ICONS)


@app.route('/videos/grade/<grade>')
def videos_by_grade(grade):
    """Videos filtered by grade."""
    video_conn = get_videos_db()
    
    if not video_conn:
        return render_template('videos_grade.html', videos=[], grade=grade,
                             grade_name=GRADE_NAMES.get(grade, grade),
                             subject_names=SUBJECT_NAMES, subject_icons=SUBJECT_ICONS,
                             error="قاعدة بيانات الفيديوهات غير متوفرة")
    
    cursor = video_conn.cursor()
    
    cursor.execute("""
        SELECT v.*, t.name as trainer_name, t.channel_title
        FROM videos v
        LEFT JOIN trainers t ON v.trainer_id = t.trainer_id
        WHERE v.grade = ?
        ORDER BY v.subject, v.lesson_number
    """, (grade,))
    videos = cursor.fetchall()
    
    # Organize by subject
    subjects = {}
    for video in videos:
        subject = video['subject']
        if subject not in subjects:
            subjects[subject] = {
                'name': SUBJECT_NAMES.get(subject, subject),
                'videos': []
            }
        subjects[subject]['videos'].append(video)
    
    return render_template('videos_grade.html', subjects=subjects, grade=grade,
                         grade_name=GRADE_NAMES.get(grade, grade),
                         subject_names=SUBJECT_NAMES, subject_icons=SUBJECT_ICONS)


@app.route('/videos/subject/<subject>')
def videos_by_subject(subject):
    """Videos filtered by subject."""
    video_conn = get_videos_db()
    
    if not video_conn:
        return render_template('videos_subject.html', videos=[], subject=subject,
                             subject_name=SUBJECT_NAMES.get(subject, subject),
                             grade_names=GRADE_NAMES, subject_icons=SUBJECT_ICONS,
                             error="قاعدة بيانات الفيديوهات غير متوفرة")
    
    cursor = video_conn.cursor()
    
    cursor.execute("""
        SELECT v.*, t.name as trainer_name, t.channel_title
        FROM videos v
        LEFT JOIN trainers t ON v.trainer_id = t.trainer_id
        WHERE v.subject = ?
        ORDER BY v.grade, v.lesson_number
    """, (subject,))
    videos = cursor.fetchall()
    
    # Organize by grade
    grades = {}
    for video in videos:
        grade = video['grade']
        if grade not in grades:
            grades[grade] = {
                'name': GRADE_NAMES.get(grade, grade),
                'videos': []
            }
        grades[grade]['videos'].append(video)
    
    return render_template('videos_subject.html', grades=grades, subject=subject,
                         subject_name=SUBJECT_NAMES.get(subject, subject),
                         grade_names=GRADE_NAMES, subject_icons=SUBJECT_ICONS)


@app.route('/video/<int:video_id>')
def video_detail(video_id):
    """Video detail page."""
    video_conn = get_videos_db()
    
    if not video_conn:
        return "Video database not available", 404
    
    cursor = video_conn.cursor()
    
    cursor.execute("""
        SELECT v.*, t.name as trainer_name, t.channel_title, t.youtube_channel_id
        FROM videos v
        LEFT JOIN trainers t ON v.trainer_id = t.trainer_id
        WHERE v.video_id = ?
    """, (video_id,))
    video = cursor.fetchone()
    
    if not video:
        return "Video not found", 404
    
    # Get related videos
    cursor.execute("""
        SELECT v.*, t.name as trainer_name
        FROM videos v
        LEFT JOIN trainers t ON v.trainer_id = t.trainer_id
        WHERE v.grade = ? AND v.subject = ? AND v.video_id != ?
        ORDER BY v.lesson_number
        LIMIT 10
    """, (video['grade'], video['subject'], video_id))
    related_videos = cursor.fetchall()
    
    return render_template('video_detail.html', video=video, 
                         related_videos=related_videos,
                         grade_names=GRADE_NAMES, subject_names=SUBJECT_NAMES)


@app.route('/trainer/<int:trainer_id>')
def trainer_detail(trainer_id):
    """Trainer detail page with all their videos."""
    video_conn = get_videos_db()
    
    if not video_conn:
        return "Video database not available", 404
    
    cursor = video_conn.cursor()
    
    cursor.execute("SELECT * FROM trainers WHERE trainer_id = ?", (trainer_id,))
    trainer = cursor.fetchone()
    
    if not trainer:
        return "Trainer not found", 404
    
    cursor.execute("""
        SELECT v.* FROM videos v
        WHERE v.trainer_id = ?
        ORDER BY v.grade, v.subject, v.lesson_number
    """, (trainer_id,))
    videos = cursor.fetchall()
    
    return render_template('trainer.html', trainer=trainer, videos=videos,
                         grade_names=GRADE_NAMES, subject_names=SUBJECT_NAMES)


# ==================== QUIZ ROUTES ====================

@app.route('/quizzes')
def quizzes_list():
    """Quizzes page - show all quizzes organized by grade and subject."""
    quiz_conn = get_quizzes_db()
    cursor = quiz_conn.cursor()
    
    # Get all quizzes
    cursor.execute("""
        SELECT q.*, 
               (SELECT COUNT(*) FROM questions WHERE quiz_id = q.quiz_id) as question_count
        FROM quizzes q
        ORDER BY q.grade, q.subject, q.unit_number
    """)
    quizzes = cursor.fetchall()
    
    # Organize by grade
    grades = {}
    for quiz in quizzes:
        grade = quiz['grade']
        subject = quiz['subject']
        if grade not in grades:
            grades[grade] = {'name': GRADE_NAMES.get(grade, grade), 'subjects': {}}
        if subject not in grades[grade]['subjects']:
            grades[grade]['subjects'][subject] = {
                'name': SUBJECT_NAMES.get(subject, subject),
                'quizzes': []
            }
        grades[grade]['subjects'][subject]['quizzes'].append(quiz)
    
    return render_template('quizzes.html', grades=grades,
                         grade_names=GRADE_NAMES, subject_names=SUBJECT_NAMES,
                         subject_icons=SUBJECT_ICONS)


@app.route('/quizzes/grade/<grade>')
def quizzes_by_grade(grade):
    """Quizzes filtered by grade."""
    quiz_conn = get_quizzes_db()
    cursor = quiz_conn.cursor()
    
    cursor.execute("""
        SELECT q.*, 
               (SELECT COUNT(*) FROM questions WHERE quiz_id = q.quiz_id) as question_count
        FROM quizzes q
        WHERE q.grade = ?
        ORDER BY q.subject, q.unit_number
    """, (grade,))
    quizzes = cursor.fetchall()
    
    # Organize by subject
    subjects = {}
    for quiz in quizzes:
        subject = quiz['subject']
        if subject not in subjects:
            subjects[subject] = {
                'name': SUBJECT_NAMES.get(subject, subject),
                'quizzes': []
            }
        subjects[subject]['quizzes'].append(quiz)
    
    return render_template('quizzes_grade.html', subjects=subjects, grade=grade,
                         grade_name=GRADE_NAMES.get(grade, grade),
                         subject_names=SUBJECT_NAMES, subject_icons=SUBJECT_ICONS)


@app.route('/quizzes/subject/<subject>')
def quizzes_by_subject(subject):
    """Quizzes filtered by subject."""
    quiz_conn = get_quizzes_db()
    cursor = quiz_conn.cursor()
    
    cursor.execute("""
        SELECT q.*, 
               (SELECT COUNT(*) FROM questions WHERE quiz_id = q.quiz_id) as question_count
        FROM quizzes q
        WHERE q.subject = ?
        ORDER BY q.grade, q.unit_number
    """, (subject,))
    quizzes = cursor.fetchall()
    
    # Organize by grade
    grades = {}
    for quiz in quizzes:
        grade = quiz['grade']
        if grade not in grades:
            grades[grade] = {
                'name': GRADE_NAMES.get(grade, grade),
                'quizzes': []
            }
        grades[grade]['quizzes'].append(quiz)
    
    return render_template('quizzes_subject.html', grades=grades, subject=subject,
                         subject_name=SUBJECT_NAMES.get(subject, subject),
                         grade_names=GRADE_NAMES, subject_icons=SUBJECT_ICONS)


@app.route('/quiz/<int:quiz_id>')
def quiz_detail(quiz_id):
    """Quiz detail page - show quiz info."""
    quiz_conn = get_quizzes_db()
    cursor = quiz_conn.cursor()
    
    cursor.execute("""
        SELECT q.*, 
               (SELECT COUNT(*) FROM questions WHERE quiz_id = q.quiz_id) as question_count
        FROM quizzes q
        WHERE q.quiz_id = ?
    """, (quiz_id,))
    quiz = cursor.fetchone()
    
    if not quiz:
        return "Quiz not found", 404
    
    return render_template('quiz_detail.html', quiz=quiz,
                         grade_names=GRADE_NAMES, subject_names=SUBJECT_NAMES)


@app.route('/quiz/<int:quiz_id>/take')
def take_quiz(quiz_id):
    """Take quiz page - interactive quiz."""
    quiz_conn = get_quizzes_db()
    cursor = quiz_conn.cursor()
    
    cursor.execute("SELECT * FROM quizzes WHERE quiz_id = ?", (quiz_id,))
    quiz = cursor.fetchone()
    
    if not quiz:
        return "Quiz not found", 404
    
    # Get questions with options
    cursor.execute("""
        SELECT q.* FROM questions q
        WHERE q.quiz_id = ?
        ORDER BY q.order_num
    """, (quiz_id,))
    questions = cursor.fetchall()
    
    # Get options for each question
    questions_with_options = []
    for question in questions:
        cursor.execute("""
            SELECT * FROM options
            WHERE question_id = ?
            ORDER BY option_id
        """, (question['question_id'],))
        options = cursor.fetchall()
        questions_with_options.append({
            'question': question,
            'options': options
        })
    
    return render_template('quiz_take.html', quiz=quiz, 
                         questions_with_options=questions_with_options,
                         grade_names=GRADE_NAMES, subject_names=SUBJECT_NAMES)


@app.route('/quiz/<int:quiz_id>/submit', methods=['POST'])
def submit_quiz(quiz_id):
    """Submit quiz answers and get results."""
    quiz_conn = get_quizzes_db()
    cursor = quiz_conn.cursor()
    
    cursor.execute("SELECT * FROM quizzes WHERE quiz_id = ?", (quiz_id,))
    quiz = cursor.fetchone()
    
    if not quiz:
        return jsonify({'error': 'Quiz not found'}), 404
    
    # Get questions
    cursor.execute("""
        SELECT q.* FROM questions q
        WHERE q.quiz_id = ?
        ORDER BY q.order_num
    """, (quiz_id,))
    questions = cursor.fetchall()
    
    # Calculate score
    correct_count = 0
    total_questions = len(questions)
    results = []
    
    for question in questions:
        cursor.execute("""
            SELECT * FROM options
            WHERE question_id = ? AND is_correct = 1
        """, (question['question_id'],))
        correct_option = cursor.fetchone()
        
        user_answer = request.form.get(f'question_{question["question_id"]}', '')
        is_correct = str(correct_option['option_id']) == user_answer if correct_option else False
        
        if is_correct:
            correct_count += 1
        
        results.append({
            'question_id': question['question_id'],
            'user_answer': user_answer,
            'correct_answer': correct_option['option_id'] if correct_option else None,
            'is_correct': is_correct,
            'explanation': question['explanation']
        })
    
    score_percent = (correct_count / total_questions * 100) if total_questions > 0 else 0
    
    return jsonify({
        'quiz_id': quiz_id,
        'total_questions': total_questions,
        'correct_count': correct_count,
        'score_percent': round(score_percent, 1),
        'results': results
    })


# ==================== API ROUTES ====================

@app.route('/api/books')
def api_books():
    """API endpoint to get all books."""
    conn = get_books_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM books ORDER BY grade, subject")
    books = [dict(row) for row in cursor.fetchall()]
    return jsonify(books)


@app.route('/api/books/<int:book_id>/units')
def api_book_units(book_id):
    """API endpoint to get units for a book."""
    conn = get_books_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM units WHERE book_id = ? ORDER BY unit_number", (book_id,))
    units = [dict(row) for row in cursor.fetchall()]
    return jsonify(units)


@app.route('/api/units/<int:unit_id>/lessons')
def api_unit_lessons(unit_id):
    """API endpoint to get lessons for a unit."""
    conn = get_books_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM lessons WHERE unit_id = ? ORDER BY lesson_code", (unit_id,))
    lessons = [dict(row) for row in cursor.fetchall()]
    return jsonify(lessons)


@app.route('/api/lessons/<int:lesson_id>/sections')
def api_lesson_sections(lesson_id):
    """API endpoint to get sections for a lesson."""
    conn = get_books_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM sections WHERE lesson_id = ? ORDER BY order_num", (lesson_id,))
    sections = [dict(row) for row in cursor.fetchall()]
    return jsonify(sections)


@app.route('/api/search')
def api_search():
    """API endpoint to search content."""
    query = request.args.get('q', '')
    if not query:
        return jsonify([])
    
    conn = get_books_db()
    cursor = conn.cursor()
    
    # Search in sections
    cursor.execute("""
        SELECT s.*, l.title as lesson_title, l.lesson_code, 
               u.title as unit_title, b.title as book_title, b.grade, b.subject
        FROM sections s
        JOIN lessons l ON s.lesson_id = l.lesson_id
        JOIN units u ON l.unit_id = u.unit_id
        JOIN books b ON u.book_id = b.book_id
        WHERE s.content LIKE ?
        LIMIT 50
    """, (f'%{query}%',))
    
    results = [dict(row) for row in cursor.fetchall()]
    return jsonify(results)


@app.route('/api/quizzes')
def api_quizzes():
    """API endpoint to get all quizzes."""
    quiz_conn = get_quizzes_db()
    cursor = quiz_conn.cursor()
    cursor.execute("""
        SELECT q.*, 
               (SELECT COUNT(*) FROM questions WHERE quiz_id = q.quiz_id) as question_count
        FROM quizzes q
        ORDER BY q.grade, q.subject
    """)
    quizzes = [dict(row) for row in cursor.fetchall()]
    return jsonify(quizzes)


@app.route('/api/videos')
def api_videos():
    """API endpoint to get all videos."""
    video_conn = get_videos_db()
    if not video_conn:
        return jsonify([])
    
    cursor = video_conn.cursor()
    cursor.execute("""
        SELECT v.*, t.name as trainer_name
        FROM videos v
        LEFT JOIN trainers t ON v.trainer_id = t.trainer_id
        ORDER BY v.grade, v.subject
    """)
    videos = [dict(row) for row in cursor.fetchall()]
    return jsonify(videos)


# ==================== STATIC FILES ====================

@app.route('/images/<path:filename>')
def serve_image(filename):
    """Serve images from the content/images folder."""
    return send_from_directory(IMAGES_PATH, filename)


# ==================== SEARCH PAGE ====================

@app.route('/search')
def search_page():
    """Search page."""
    query = request.args.get('q', '')
    results = []
    
    if query:
        conn = get_books_db()
        cursor = conn.cursor()
        
        # Search in sections
        cursor.execute("""
            SELECT s.*, l.title as lesson_title, l.lesson_code, 
                   u.title as unit_title, b.title as book_title, b.grade, b.subject
            FROM sections s
            JOIN lessons l ON s.lesson_id = l.lesson_id
            JOIN units u ON l.unit_id = u.unit_id
            JOIN books b ON u.book_id = b.book_id
            WHERE s.content LIKE ? OR s.title LIKE ?
            LIMIT 50
        """, (f'%{query}%', f'%{query}%'))
        
        results = cursor.fetchall()
    
    return render_template('search.html', query=query, results=results,
                         grade_names=GRADE_NAMES, subject_names=SUBJECT_NAMES,
                         subject_icons=SUBJECT_ICONS)


if __name__ == '__main__':
    # Create templates directory if it doesn't exist
    os.makedirs('../templates', exist_ok=True)
    print("\n" + "="*60)
    print("  SmartEducation.sbs - منصة التعليم الذكية")
    print("  Full Educational Platform")
    print("="*60)
    print(f"  Books DB: {BOOKS_DB}")
    print(f"  Quizzes DB: {QUIZZES_DB}")
    print(f"  Videos DB: {VIDEOS_DB}")
    print("="*60)
    print("  Starting server on http://localhost:5000")
    print("="*60 + "\n")
    app.run(debug=True, port=5000)
