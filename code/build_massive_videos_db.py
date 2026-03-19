"""
Build Massive Videos Database
==============================

Fetches and stores thousands of educational YouTube videos
for all grades (10-11) and all subjects.

Usage:
    python build_massive_videos_db.py

Author: Smart Education Team
"""

import os
import sys
import sqlite3
import time
from datetime import datetime
from typing import List, Dict

# Fix Windows console encoding for Unicode
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.video_schema import create_video_tables, SUBJECTS_BY_GRADE
from database.youtube_api import YouTubeAPI, YouTubeAPIError


# Database path
VIDEOS_DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'videos.db')

# Maximum videos per subject
MAX_VIDEOS_PER_SUBJECT = 50

# Known Egyptian educational channels/playlists to search
EDUCATIONAL_CHANNELS = [
    # Grade 10 Channels
    "الخطة التعليمية الأول ثانوي",
    "أولى ثانوي لغات",
    "Mr. Math أولى ثانوي",
    "مهندس ماث أولى ثانوي",
    "فيزياء أولى ثانوي",
    "كيمياء أولى ثانوي",
    "أحياء أولى ثانوي",
    "عربي أولى ثانوي",
    "إنجليزي أولى ثانوي",
    
    # Grade 11 Channels
    "الخطة التعليمية ثاني ثانوي",
    "ثانية ثانوي لغات",
    "رياضة ثاني ثانوي",
    "فيزياء ثاني ثانوي",
    "كيمياء ثاني ثانوي",
    "أحياء ثاني ثانوي",
    
    # General Educational Channels
    "أوليمباد مصر",
    "خالد الشيمي",
    "أحمد عزت رياضيات",
    "كريم تمام",
    "مستر محمد سعيد",
    "مستر هاني فيزياء",
    "دكتور هشام هيكل",
    "أستاذ إيهاب الأتربي",
    "مستر أحمد السيد",
    "محمود طلبة",
    "مستر هشام السيد",
    "أكرم حسن",
    "مستر علاء",
]

# Search queries for each subject by grade
SEARCH_QUERIES = {
    'grade-10': {
        'mathematics': [
            "الصف الأول الثانوي رياضيات",
            "أولى ثانوي رياضيات لغات",
            "grade 10 mathematics egypt",
            "رياضيات أول ثانوي الترم الأول",
            "رياضيات أول ثانوي الترم الثاني",
            "الأعداد المركبة أولى ثانوي",
            "التفاضل أولى ثانوي",
            "التكامل أولى ثانوي",
            "الهندسة الفراغية أولى ثانوي",
            "التحليل المركب أولى ثانوي",
        ],
        'physics': [
            "الصف الأول الثانوي فيزياء",
            "أولى ثانوي فيزياء لغات",
            "grade 10 physics egypt",
            "فيزياء أول ثانوي الترم الأول",
            "فيزياء أول ثانوي الترم الثاني",
            "الكهرباء أولى ثانوي",
            "الموجات أولى ثانوي",
            "الضوء أولى ثانوي",
        ],
        'chemistry': [
            "الصف الأول الثانوي كيمياء",
            "أولى ثانوي كيمياء لغات",
            "grade 10 chemistry egypt",
            "كيمياء أول ثانوي الترم الأول",
            "كيمياء أول ثانوي الترم الثاني",
            "الجدول الدوري أولى ثانوي",
            "الروابط الكيميائية أولى ثانوي",
        ],
        'biology': [
            "الصف الأول الثانوي أحياء",
            "أولى ثانوي أحياء لغات",
            "grade 10 biology egypt",
            "أحياء أول ثانوي الترم الأول",
            "أحياء أول ثانوي الترم الثاني",
            "الخلية أولى ثانوي",
            "الوراثة أولى ثانوي",
        ],
        'integrated_science': [
            "الصف الأول الثانوي علوم متكاملة",
            "أولى ثانوي علوم متكاملة",
            "grade 10 integrated science egypt",
        ],
        'arabic_language': [
            "الصف الأول الثانوي لغة عربية",
            "أولى ثانوي عربي",
            "نحو أولى ثانوي",
            "صرف أولى ثانوي",
            "بلاغة أولى ثانوي",
            "أدب أولى ثانوي",
            "قراءة أولى ثانوي",
        ],
        'english_language': [
            "الصف الأول الثانوي لغة إنجليزية",
            "أولى ثانوي إنجليزي",
            "grade 10 english egypt",
            "grammar أولى ثانوي",
            "vocabulary أولى ثانوي",
            "reading أولى ثانوي",
        ],
        'french_language': [
            "الصف الأول الثانوي لغة فرنسية",
            "أولى ثانوي فرنسي",
            "grade 10 french egypt",
        ],
        'german_language': [
            "الصف الأول الثانوي لغة ألمانية",
            "أولى ثانوي ألماني",
        ],
        'spanish_language': [
            "الصف الأول الثانوي لغة إسبانية",
            "أولى ثانوي إسباني",
        ],
        'italian_language': [
            "الصف الأول الثانوي لغة إيطالية",
            "أولى ثانوي إيطالي",
        ],
        'history': [
            "الصف الأول الثانوي تاريخ",
            "أولى ثانوي تاريخ",
            "تاريخ مصر أولى ثانوي",
            "الحضارة المصرية أولى ثانوي",
        ],
        'geography': [
            "الصف الأول الثانوي جغرافيا",
            "أولى ثانوي جغرافيا",
            "جغرافيا مصر أولى ثانوي",
        ],
        'philosophy': [
            "الصف الأول الثانوي فلسفة",
            "أولى ثانوي فلسفة ومنطق",
            "منطق أولى ثانوي",
        ],
        'religious_education': [
            "الصف الأول الثانوي تربية دينية",
            "أولى ثانوي دين",
        ],
        'national_education': [
            "الصف الأول الثانوي تربية وطنية",
            "أولى ثانوي وطنية",
        ],
        'programming_ai': [
            "الصف الأول الثانوي برمجة",
            "أولى ثانوي برمجة وذكاء اصطناعي",
            "grade 10 programming egypt",
            "بايثون أولى ثانوي",
        ],
    },
    'grade-11': {
        'mathematics_general': [
            "الصف الثاني الثانوي رياضيات عامة",
            "ثانية ثانوي رياضيات عامة",
            "grade 11 mathematics egypt",
            "رياضيات ثاني ثانوي الترم الأول",
            "رياضيات ثاني ثانوي الترم الثاني",
        ],
        'mathematics_applied': [
            "الصف الثاني الثانوي رياضيات تطبيقية",
            "ثانية ثانوي رياضيات تطبيقية",
            "applied mathematics grade 11 egypt",
        ],
        'mathematics_pure': [
            "الصف الثاني الثانوي رياضيات بحتة",
            "ثانية ثانوي رياضيات بحتة",
            "pure mathematics grade 11 egypt",
        ],
        'physics': [
            "الصف الثاني الثانوي فيزياء",
            "ثانية ثانوي فيزياء",
            "grade 11 physics egypt",
            "فيزياء ثاني ثانوي الترم الأول",
            "فيزياء ثاني ثانوي الترم الثاني",
            "الكهرومغناطيسية ثاني ثانوي",
            "الديناميكا ثاني ثانوي",
        ],
        'chemistry': [
            "الصف الثاني الثانوي كيمياء",
            "ثانية ثانوي كيمياء",
            "grade 11 chemistry egypt",
            "كيمياء ثاني ثانوي الترم الأول",
            "كيمياء ثاني ثانوي الترم الثاني",
            "الكيمياء العضوية ثاني ثانوي",
        ],
        'biology': [
            "الصف الثاني الثانوي أحياء",
            "ثانية ثانوي أحياء",
            "grade 11 biology egypt",
            "أحياء ثاني ثانوي الترم الأول",
            "أحياء ثاني ثانوي الترم الثاني",
            "الفسلجة ثاني ثانوي",
        ],
    },
}


def get_db_connection() -> sqlite3.Connection:
    """Get database connection."""
    conn = sqlite3.connect(VIDEOS_DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.row_factory = sqlite3.Row
    return conn


def insert_trainer(conn: sqlite3.Connection, trainer_data: Dict) -> int:
    """Insert or update a trainer."""
    cursor = conn.cursor()
    
    cursor.execute(
        "SELECT trainer_id FROM trainers WHERE youtube_channel_id = ?",
        (trainer_data.get('youtube_channel_id'),)
    )
    row = cursor.fetchone()
    
    if row:
        cursor.execute("""
            UPDATE trainers SET
                name = ?, channel_title = ?, channel_description = ?,
                channel_thumbnail = ?, total_subscribers = ?, updated_at = CURRENT_TIMESTAMP
            WHERE trainer_id = ?
        """, (
            trainer_data.get('name'),
            trainer_data.get('channel_title'),
            trainer_data.get('channel_description', '')[:1000],
            trainer_data.get('channel_thumbnail'),
            trainer_data.get('total_subscribers', 0),
            row['trainer_id']
        ))
        return row['trainer_id']
    else:
        cursor.execute("""
            INSERT INTO trainers (name, youtube_channel_id, channel_title, 
                channel_description, channel_thumbnail, total_subscribers)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            trainer_data.get('name'),
            trainer_data.get('youtube_channel_id'),
            trainer_data.get('channel_title'),
            trainer_data.get('channel_description', '')[:1000],
            trainer_data.get('channel_thumbnail'),
            trainer_data.get('total_subscribers', 0)
        ))
        return cursor.lastrowid


def insert_video(conn: sqlite3.Connection, video_data: Dict) -> bool:
    """Insert or update a video. Returns True if new, False if updated."""
    cursor = conn.cursor()
    
    cursor.execute(
        "SELECT video_id FROM videos WHERE youtube_video_id = ?",
        (video_data.get('youtube_video_id'),)
    )
    row = cursor.fetchone()
    
    if row:
        cursor.execute("""
            UPDATE videos SET
                title = ?, short_description = ?, long_description = ?,
                trainer_id = ?, grade = ?, subject = ?,
                duration_seconds = ?, duration_formatted = ?,
                thumbnail_url = ?, view_count = ?, like_count = ?,
                comment_count = ?, tags = ?, difficulty_level = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE video_id = ?
        """, (
            video_data.get('title'),
            video_data.get('short_description', '')[:500],
            video_data.get('long_description', ''),
            video_data.get('trainer_id'),
            video_data.get('grade'),
            video_data.get('subject'),
            video_data.get('duration_seconds', 0),
            video_data.get('duration_formatted'),
            video_data.get('thumbnail_url'),
            video_data.get('view_count', 0),
            video_data.get('like_count', 0),
            video_data.get('comment_count', 0),
            video_data.get('tags'),
            video_data.get('difficulty_level'),
            row['video_id']
        ))
        return False
    else:
        cursor.execute("""
            INSERT INTO videos (
                youtube_video_id, title, short_description, long_description,
                trainer_id, grade, subject, language,
                duration_seconds, duration_formatted, thumbnail_url, video_url,
                view_count, like_count, comment_count, favorite_count,
                tags, captions_available, hd_available, difficulty_level, published_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            video_data.get('youtube_video_id'),
            video_data.get('title'),
            video_data.get('short_description', '')[:500],
            video_data.get('long_description', ''),
            video_data.get('trainer_id'),
            video_data.get('grade'),
            video_data.get('subject'),
            video_data.get('language', 'ar'),
            video_data.get('duration_seconds', 0),
            video_data.get('duration_formatted'),
            video_data.get('thumbnail_url'),
            video_data.get('video_url'),
            video_data.get('view_count', 0),
            video_data.get('like_count', 0),
            video_data.get('comment_count', 0),
            video_data.get('favorite_count', 0),
            video_data.get('tags'),
            video_data.get('captions_available', 0),
            video_data.get('hd_available', 0),
            video_data.get('difficulty_level'),
            video_data.get('published_at')
        ))
        return True


def fetch_videos_for_query(
    api: YouTubeAPI,
    query: str,
    grade: str,
    subject: str,
    max_results: int = 20
) -> List[Dict]:
    """Fetch videos for a specific search query."""
    try:
        results = api.search_videos(query, max_results=max_results)
        videos = []
        
        if 'items' in results:
            video_ids = [item['id']['videoId'] for item in results['items'] 
                        if 'videoId' in item.get('id', {})]
            
            if video_ids:
                details = api.get_video_details(video_ids)
                
                for item in details.get('items', []):
                    video_data = api._format_video_data(item, grade, subject, 'ar')
                    videos.append(video_data)
        
        return videos
    
    except YouTubeAPIError as e:
        print(f"      ⚠️ API Error: {str(e)}")
        return []
    except Exception as e:
        print(f"      ⚠️ Error: {str(e)}")
        return []


def build_massive_database():
    """Build a massive videos database for all grades and subjects."""
    
    print("\n" + "="*70)
    print("🚀 SmartEducation - Massive Videos Database Builder")
    print("="*70)
    
    # Initialize database
    print(f"\n📁 Database: {VIDEOS_DB_PATH}")
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Create tables
    create_video_tables(cursor)
    conn.commit()
    
    # Initialize YouTube API
    api = YouTubeAPI()
    
    # Statistics
    stats = {
        'total_videos_added': 0,
        'total_videos_updated': 0,
        'total_trainers': 0,
        'subjects_completed': 0,
        'errors': []
    }
    
    # Process each grade
    for grade in ['grade-10', 'grade-11']:
        print(f"\n{'='*70}")
        print(f"📚 Processing Grade: {grade}")
        print(f"{'='*70}")
        
        subjects = SEARCH_QUERIES.get(grade, {})
        
        for subject, queries in subjects.items():
            print(f"\n  📖 Subject: {subject}")
            print(f"     Queries: {len(queries)}")
            
            subject_videos = set()  # Track unique video IDs
            
            for query in queries:
                print(f"     🔍 Searching: {query[:50]}...")
                
                videos = fetch_videos_for_query(
                    api, query, grade, subject, max_results=30
                )
                
                for video in videos:
                    video_id = video.get('youtube_video_id')
                    
                    if video_id and video_id not in subject_videos:
                        subject_videos.add(video_id)
                        
                        # Store trainer
                        trainer_id = None
                        if video.get('channel_id'):
                            trainer_data = {
                                'name': video.get('channel_title', 'Unknown'),
                                'youtube_channel_id': video.get('channel_id'),
                                'channel_title': video.get('channel_title'),
                            }
                            trainer_id = insert_trainer(conn, trainer_data)
                            stats['total_trainers'] += 1
                        
                        video['trainer_id'] = trainer_id
                        
                        # Store video
                        is_new = insert_video(conn, video)
                        if is_new:
                            stats['total_videos_added'] += 1
                        else:
                            stats['total_videos_updated'] += 1
                
                # Commit after each query
                conn.commit()
                
                # Small delay to avoid rate limiting
                time.sleep(0.2)
            
            print(f"     ✅ Found {len(subject_videos)} unique videos")
            stats['subjects_completed'] += 1
    
    # Also search for educational channels
    print(f"\n{'='*70}")
    print("📺 Searching Educational Channels")
    print(f"{'='*70}")
    
    for channel_query in EDUCATIONAL_CHANNELS[:20]:  # Limit to first 20
        print(f"  🔍 {channel_query}")
        
        try:
            results = api.search_videos(channel_query, max_results=20)
            
            if 'items' in results:
                video_ids = [item['id']['videoId'] for item in results['items'] 
                            if 'videoId' in item.get('id', {})]
                
                if video_ids:
                    details = api.get_video_details(video_ids)
                    
                    for item in details.get('items', []):
                        video_data = api._format_video_data(item)
                        
                        # Try to determine grade and subject from title
                        title = video_data.get('title', '').lower()
                        
                        if 'أول' in title or 'أولى' in title or 'grade 10' in title.lower():
                            video_data['grade'] = 'grade-10'
                        elif 'ثاني' in title or 'ثانية' in title or 'grade 11' in title.lower():
                            video_data['grade'] = 'grade-11'
                        
                        # Store trainer
                        trainer_id = None
                        if video_data.get('channel_id'):
                            trainer_data = {
                                'name': video_data.get('channel_title', 'Unknown'),
                                'youtube_channel_id': video_data.get('channel_id'),
                                'channel_title': video_data.get('channel_title'),
                            }
                            trainer_id = insert_trainer(conn, trainer_data)
                        
                        video_data['trainer_id'] = trainer_id
                        is_new = insert_video(conn, video_data)
                        
                        if is_new:
                            stats['total_videos_added'] += 1
                        else:
                            stats['total_videos_updated'] += 1
            
            conn.commit()
            time.sleep(0.2)
            
        except Exception as e:
            print(f"     ⚠️ Error: {str(e)}")
    
    # Display final statistics
    print(f"\n{'='*70}")
    print("📊 FINAL DATABASE STATISTICS")
    print(f"{'='*70}")
    
    # Count records
    cursor.execute("SELECT COUNT(*) FROM trainers")
    trainers_count = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM videos")
    videos_count = cursor.fetchone()[0]
    
    print(f"\n  👨‍🏫 Total Trainers: {trainers_count:,}")
    print(f"  🎬 Total Videos: {videos_count:,}")
    
    # Videos by grade
    print(f"\n  📹 Videos by Grade:")
    cursor.execute("""
        SELECT grade, COUNT(*) as count 
        FROM videos 
        WHERE grade IS NOT NULL 
        GROUP BY grade 
        ORDER BY grade
    """)
    for row in cursor.fetchall():
        print(f"     {row['grade']}: {row['count']:,}")
    
    # Videos by subject
    print(f"\n  📚 Videos by Subject:")
    cursor.execute("""
        SELECT subject, COUNT(*) as count 
        FROM videos 
        WHERE subject IS NOT NULL 
        GROUP BY subject 
        ORDER BY count DESC
    """)
    for row in cursor.fetchall():
        print(f"     {row['subject']}: {row['count']:,}")
    
    # Total views
    cursor.execute("SELECT SUM(view_count) FROM videos")
    total_views = cursor.fetchone()[0] or 0
    print(f"\n  👀 Total Views: {total_views:,}")
    
    print(f"\n{'='*70}")
    print(f"✅ Build Complete!")
    print(f"   Videos Added: {stats['total_videos_added']:,}")
    print(f"   Videos Updated: {stats['total_videos_updated']:,}")
    print(f"{'='*70}\n")
    
    conn.close()


if __name__ == '__main__':
    build_massive_database()
