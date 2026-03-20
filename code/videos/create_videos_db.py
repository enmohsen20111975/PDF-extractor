"""
Create Videos Database Script
=============================

Creates and populates the videos database with educational
YouTube videos for grades 10-11.

Usage:
    python create_videos_db.py [--fetch] [--search "query"]

Author: Smart Education Team
"""

import os
import sys
import sqlite3
import json
import argparse
from datetime import datetime
from typing import List, Dict, Optional

# Fix Windows console encoding for Unicode
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.video_schema import (
    create_video_tables,
    get_video_schema_info,
    YOUTUBE_API_KEY,
    SUBJECTS_BY_GRADE,
    VIDEO_PURPOSES
)
from database.youtube_api import YouTubeAPI, YouTubeAPIError


# Database path
VIDEOS_DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'videos.db')


def get_db_connection() -> sqlite3.Connection:
    """
    Get database connection with foreign keys enabled.
    
    Returns:
        sqlite3.Connection: Database connection
    """
    conn = sqlite3.connect(VIDEOS_DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.row_factory = sqlite3.Row
    return conn


def init_database(conn: sqlite3.Connection) -> List[str]:
    """
    Initialize the videos database with all tables.
    
    Args:
        conn: Database connection
    
    Returns:
        list: Names of created tables
    """
    cursor = conn.cursor()
    created_tables = create_video_tables(cursor)
    conn.commit()
    return created_tables


def insert_trainer(conn: sqlite3.Connection, trainer_data: Dict) -> int:
    """
    Insert or update a trainer/channel.
    
    Args:
        conn: Database connection
        trainer_data: Trainer information
    
    Returns:
        int: Trainer ID
    """
    cursor = conn.cursor()
    
    # Check if trainer exists
    cursor.execute(
        "SELECT trainer_id FROM trainers WHERE youtube_channel_id = ?",
        (trainer_data.get('youtube_channel_id'),)
    )
    row = cursor.fetchone()
    
    if row:
        # Update existing trainer
        cursor.execute("""
            UPDATE trainers SET
                name = ?,
                channel_title = ?,
                channel_description = ?,
                channel_thumbnail = ?,
                total_subscribers = ?,
                updated_at = CURRENT_TIMESTAMP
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
        # Insert new trainer
        cursor.execute("""
            INSERT INTO trainers (
                name, youtube_channel_id, channel_title, channel_description,
                channel_thumbnail, total_subscribers
            ) VALUES (?, ?, ?, ?, ?, ?)
        """, (
            trainer_data.get('name'),
            trainer_data.get('youtube_channel_id'),
            trainer_data.get('channel_title'),
            trainer_data.get('channel_description', '')[:1000],
            trainer_data.get('channel_thumbnail'),
            trainer_data.get('total_subscribers', 0)
        ))
        return cursor.lastrowid


def insert_playlist(conn: sqlite3.Connection, playlist_data: Dict) -> int:
    """
    Insert or update a playlist.
    
    Args:
        conn: Database connection
        playlist_data: Playlist information
    
    Returns:
        int: Playlist ID
    """
    cursor = conn.cursor()
    
    # Check if playlist exists
    cursor.execute(
        "SELECT playlist_id FROM playlists WHERE youtube_playlist_id = ?",
        (playlist_data.get('youtube_playlist_id'),)
    )
    row = cursor.fetchone()
    
    if row:
        # Update existing playlist
        cursor.execute("""
            UPDATE playlists SET
                title = ?,
                description = ?,
                trainer_id = ?,
                grade = ?,
                subject = ?,
                total_videos = ?,
                thumbnail_url = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE playlist_id = ?
        """, (
            playlist_data.get('title'),
            playlist_data.get('description', '')[:500],
            playlist_data.get('trainer_id'),
            playlist_data.get('grade'),
            playlist_data.get('subject'),
            playlist_data.get('total_videos', 0),
            playlist_data.get('thumbnail_url'),
            row['playlist_id']
        ))
        return row['playlist_id']
    else:
        # Insert new playlist
        cursor.execute("""
            INSERT INTO playlists (
                youtube_playlist_id, title, description, trainer_id,
                grade, subject, language, total_videos, thumbnail_url
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            playlist_data.get('youtube_playlist_id'),
            playlist_data.get('title'),
            playlist_data.get('description', '')[:500],
            playlist_data.get('trainer_id'),
            playlist_data.get('grade'),
            playlist_data.get('subject'),
            playlist_data.get('language', 'ar'),
            playlist_data.get('total_videos', 0),
            playlist_data.get('thumbnail_url')
        ))
        return cursor.lastrowid


def insert_video(conn: sqlite3.Connection, video_data: Dict) -> int:
    """
    Insert or update a video.
    
    Args:
        conn: Database connection
        video_data: Video information
    
    Returns:
        int: Video ID
    """
    cursor = conn.cursor()
    
    # Check if video exists
    cursor.execute(
        "SELECT video_id FROM videos WHERE youtube_video_id = ?",
        (video_data.get('youtube_video_id'),)
    )
    row = cursor.fetchone()
    
    if row:
        # Update existing video
        cursor.execute("""
            UPDATE videos SET
                title = ?,
                short_description = ?,
                long_description = ?,
                trainer_id = ?,
                playlist_id = ?,
                grade = ?,
                subject = ?,
                chapter = ?,
                lesson_number = ?,
                lesson_title = ?,
                video_purpose = ?,
                language = ?,
                duration_seconds = ?,
                duration_formatted = ?,
                thumbnail_url = ?,
                view_count = ?,
                like_count = ?,
                comment_count = ?,
                favorite_count = ?,
                tags = ?,
                captions_available = ?,
                hd_available = ?,
                difficulty_level = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE video_id = ?
        """, (
            video_data.get('title'),
            video_data.get('short_description', '')[:500],
            video_data.get('long_description', ''),
            video_data.get('trainer_id'),
            video_data.get('playlist_id'),
            video_data.get('grade'),
            video_data.get('subject'),
            video_data.get('chapter'),
            video_data.get('lesson_number'),
            video_data.get('lesson_title'),
            video_data.get('video_purpose'),
            video_data.get('language', 'ar'),
            video_data.get('duration_seconds', 0),
            video_data.get('duration_formatted'),
            video_data.get('thumbnail_url'),
            video_data.get('view_count', 0),
            video_data.get('like_count', 0),
            video_data.get('comment_count', 0),
            video_data.get('favorite_count', 0),
            video_data.get('tags'),
            video_data.get('captions_available', 0),
            video_data.get('hd_available', 0),
            video_data.get('difficulty_level'),
            row['video_id']
        ))
        return row['video_id']
    else:
        # Insert new video
        cursor.execute("""
            INSERT INTO videos (
                youtube_video_id, title, short_description, long_description,
                trainer_id, playlist_id, grade, subject, chapter,
                lesson_number, lesson_title, video_purpose, language,
                duration_seconds, duration_formatted, thumbnail_url, video_url,
                view_count, like_count, comment_count, favorite_count,
                tags, captions_available, hd_available, difficulty_level, published_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            video_data.get('youtube_video_id'),
            video_data.get('title'),
            video_data.get('short_description', '')[:500],
            video_data.get('long_description', ''),
            video_data.get('trainer_id'),
            video_data.get('playlist_id'),
            video_data.get('grade'),
            video_data.get('subject'),
            video_data.get('chapter'),
            video_data.get('lesson_number'),
            video_data.get('lesson_title'),
            video_data.get('video_purpose'),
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
        return cursor.lastrowid


def fetch_and_store_videos(
    conn: sqlite3.Connection,
    grade: str,
    subjects: List[str] = None,
    max_per_subject: int = 20
) -> Dict:
    """
    Fetch videos from YouTube API and store in database.
    
    Args:
        conn: Database connection
        grade: Grade level (grade-10, grade-11)
        subjects: List of subjects (uses all if None)
        max_per_subject: Maximum videos per subject
    
    Returns:
        dict: Statistics about fetched videos
    """
    api = YouTubeAPI()
    stats = {
        'grade': grade,
        'subjects_processed': 0,
        'videos_added': 0,
        'videos_updated': 0,
        'trainers_added': 0,
        'errors': []
    }
    
    # Get subjects to process
    if subjects is None:
        subjects = SUBJECTS_BY_GRADE.get(grade, [])
    
    print(f"\n{'='*60}")
    print(f"Fetching videos for {grade}")
    print(f"Subjects: {len(subjects)}")
    print(f"Max per subject: {max_per_subject}")
    print(f"{'='*60}\n")
    
    for subject in subjects:
        print(f"\n📚 Processing: {subject}")
        
        try:
            # Search for videos
            videos = api.search_educational_videos(
                grade=grade,
                subject=subject,
                max_results=max_per_subject
            )
            
            print(f"   Found {len(videos)} videos")
            
            # Store each video
            for video in videos:
                try:
                    # First, store the trainer/channel
                    trainer_id = None
                    if video.get('channel_id'):
                        trainer_data = {
                            'name': video.get('channel_title', 'Unknown'),
                            'youtube_channel_id': video.get('channel_id'),
                            'channel_title': video.get('channel_title'),
                            'channel_description': '',
                            'channel_thumbnail': ''
                        }
                        trainer_id = insert_trainer(conn, trainer_data)
                        stats['trainers_added'] += 1
                    
                    # Add trainer_id to video data
                    video['trainer_id'] = trainer_id
                    video['grade'] = grade
                    video['subject'] = subject
                    
                    # Store the video
                    video_id = insert_video(conn, video)
                    stats['videos_added'] += 1
                    
                except Exception as e:
                    stats['errors'].append(f"Video {video.get('youtube_video_id')}: {str(e)}")
            
            conn.commit()
            stats['subjects_processed'] += 1
            
        except YouTubeAPIError as e:
            error_msg = f"YouTube API error for {subject}: {str(e)}"
            print(f"   ❌ {error_msg}")
            stats['errors'].append(error_msg)
        except Exception as e:
            error_msg = f"Error processing {subject}: {str(e)}"
            print(f"   ❌ {error_msg}")
            stats['errors'].append(error_msg)
    
    return stats


def search_and_store(conn: sqlite3.Connection, query: str, max_results: int = 50) -> Dict:
    """
    Search YouTube with a custom query and store results.
    
    Args:
        conn: Database connection
        query: Search query
        max_results: Maximum results
    
    Returns:
        dict: Statistics
    """
    api = YouTubeAPI()
    stats = {
        'query': query,
        'videos_added': 0,
        'errors': []
    }
    
    print(f"\n🔍 Searching for: {query}")
    
    try:
        results = api.search_videos(query, max_results=max_results)
        
        if 'items' in results:
            video_ids = [item['id']['videoId'] for item in results['items'] 
                        if 'videoId' in item.get('id', {})]
            
            if video_ids:
                details = api.get_video_details(video_ids)
                
                for item in details.get('items', []):
                    video_data = api._format_video_data(item)
                    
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
                    insert_video(conn, video_data)
                    stats['videos_added'] += 1
                
                conn.commit()
        
        print(f"   ✅ Added {stats['videos_added']} videos")
        
    except YouTubeAPIError as e:
        stats['errors'].append(str(e))
        print(f"   ❌ Error: {str(e)}")
    
    return stats


def display_database_stats(conn: sqlite3.Connection):
    """
    Display statistics about the videos database.
    
    Args:
        conn: Database connection
    """
    cursor = conn.cursor()
    
    print("\n" + "="*60)
    print("📊 VIDEOS DATABASE STATISTICS")
    print("="*60)
    
    # Count records in each table
    tables = ['trainers', 'playlists', 'videos', 'video_stats', 'video_progress', 'video_comments']
    
    for table in tables:
        cursor.execute(f"SELECT COUNT(*) FROM {table}")
        count = cursor.fetchone()[0]
        print(f"   {table}: {count:,}")
    
    # Videos by grade
    print("\n📹 Videos by Grade:")
    cursor.execute("""
        SELECT grade, COUNT(*) as count 
        FROM videos 
        WHERE grade IS NOT NULL 
        GROUP BY grade 
        ORDER BY grade
    """)
    for row in cursor.fetchall():
        print(f"   {row['grade']}: {row['count']:,}")
    
    # Videos by subject
    print("\n📚 Videos by Subject (Top 10):")
    cursor.execute("""
        SELECT subject, COUNT(*) as count 
        FROM videos 
        WHERE subject IS NOT NULL 
        GROUP BY subject 
        ORDER BY count DESC 
        LIMIT 10
    """)
    for row in cursor.fetchall():
        print(f"   {row['subject']}: {row['count']:,}")
    
    # Top trainers
    print("\n👨‍🏫 Top Trainers (by video count):")
    cursor.execute("""
        SELECT t.name, COUNT(v.video_id) as video_count
        FROM trainers t
        JOIN videos v ON t.trainer_id = v.trainer_id
        GROUP BY t.trainer_id
        ORDER BY video_count DESC
        LIMIT 5
    """)
    for row in cursor.fetchall():
        print(f"   {row['name']}: {row['video_count']} videos")
    
    # Total views
    cursor.execute("SELECT SUM(view_count) FROM videos")
    total_views = cursor.fetchone()[0] or 0
    print(f"\n👀 Total Views: {total_views:,}")
    
    print("="*60 + "\n")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description='Create and populate videos database for SmartEducation'
    )
    parser.add_argument(
        '--fetch',
        action='store_true',
        help='Fetch videos from YouTube API'
    )
    parser.add_argument(
        '--grade',
        choices=['grade-10', 'grade-11', 'grade-12'],
        help='Grade level to fetch videos for'
    )
    parser.add_argument(
        '--subject',
        type=str,
        help='Specific subject to fetch'
    )
    parser.add_argument(
        '--search',
        type=str,
        help='Custom search query'
    )
    parser.add_argument(
        '--max',
        type=int,
        default=20,
        help='Maximum videos per subject (default: 20)'
    )
    parser.add_argument(
        '--stats',
        action='store_true',
        help='Display database statistics'
    )
    
    args = parser.parse_args()
    
    print("\n" + "="*60)
    print("🎬 SmartEducation - Videos Database Creator")
    print("="*60)
    
    # Initialize database
    print(f"\n📁 Database: {VIDEOS_DB_PATH}")
    conn = get_db_connection()
    
    created_tables = init_database(conn)
    if created_tables:
        print(f"✅ Created tables: {', '.join(created_tables)}")
    
    # Handle different modes
    if args.stats:
        display_database_stats(conn)
    
    elif args.search:
        search_and_store(conn, args.search, args.max)
        display_database_stats(conn)
    
    elif args.fetch:
        if args.grade:
            subjects = [args.subject] if args.subject else None
            stats = fetch_and_store_videos(conn, args.grade, subjects, args.max)
            print(f"\n✅ Completed: {stats['subjects_processed']} subjects, {stats['videos_added']} videos")
            if stats['errors']:
                print(f"⚠️ Errors: {len(stats['errors'])}")
        else:
            # Fetch for both grade-10 and grade-11
            for grade in ['grade-10', 'grade-11']:
                subjects = [args.subject] if args.subject else None
                fetch_and_store_videos(conn, grade, subjects, args.max)
        
        display_database_stats(conn)
    
    else:
        # Default: show stats
        display_database_stats(conn)
        print("\n💡 Tips:")
        print("   --fetch          Fetch videos from YouTube")
        print("   --grade GRADE    Fetch for specific grade")
        print("   --subject SUBJ   Fetch for specific subject")
        print("   --search QUERY   Custom search query")
        print("   --stats          Show database statistics")
    
    conn.close()
    print("\n✅ Done!\n")


if __name__ == '__main__':
    main()
