"""
Video Database Schema Module
============================

Contains all SQL CREATE TABLE and CREATE INDEX statements
for the videos database using YouTube API.

Tables:
- videos: Main video metadata from YouTube
- playlists: YouTube playlists information
- trainers: Video trainers/instructors
- video_stats: Video statistics tracking

Author: Smart Education Team
"""

# ============================================================================
# CONFIGURATION
# ============================================================================

# YouTube API Key
YOUTUBE_API_KEY = "AIzaSyAd-S2NjKR86Cb3mnd49a1JIM44apgNirQ"

# Supported grades
VALID_GRADES = ['grade-10', 'grade-11', 'grade-12']

# Supported subjects per grade
SUBJECTS_BY_GRADE = {
    'grade-10': [
        'mathematics', 'physics', 'chemistry', 'biology', 
        'integrated_science', 'arabic_language', 'english_language',
        'french_language', 'german_language', 'spanish_language',
        'italian_language', 'history', 'geography', 'philosophy',
        'religious_education', 'national_education', 'programming_ai'
    ],
    'grade-11': [
        'mathematics_general', 'mathematics_applied', 'mathematics_pure',
        'physics', 'chemistry', 'biology'
    ],
    'grade-12': [
        'mathematics_applied', 'mathematics_pure', 'physics', 
        'chemistry', 'biology', 'arabic_language', 'english_language',
        'history', 'geography', 'philosophy', 'religious_education',
        'national_education'
    ]
}

# Supported languages
VALID_LANGUAGES = ['ar', 'en', 'fr']

# Video purposes
VIDEO_PURPOSES = [
    'lesson_explanation',      # شرح الدرس
    'problem_solving',         # حل المسائل
    'exam_review',            # مراجعة امتحانية
    'concept_review',         # مراجعة مفاهيم
    'practical_example',      # مثال تطبيقي
    'homework_help',          # مساعدة في الواجب
    'unit_summary',           # ملخص الوحدة
    'exam_preparation',       # إعداد للامتحان
    'previous_exams',         # امتحانات سابقة
    'tips_tricks'             # نصائح وحيل
]

# ============================================================================
# CREATE TABLE SQL STATEMENTS
# ============================================================================

CREATE_TRAINERS_TABLE = """
CREATE TABLE IF NOT EXISTS trainers (
    trainer_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    youtube_channel_id TEXT UNIQUE,
    channel_title TEXT,
    channel_description TEXT,
    channel_thumbnail TEXT,
    specialization TEXT,          -- التخصص
    bio TEXT,
    rating REAL DEFAULT 0.0,
    total_videos INTEGER DEFAULT 0,
    total_subscribers INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
"""

CREATE_PLAYLISTS_TABLE = """
CREATE TABLE IF NOT EXISTS playlists (
    playlist_id INTEGER PRIMARY KEY AUTOINCREMENT,
    youtube_playlist_id TEXT UNIQUE NOT NULL,
    title TEXT NOT NULL,
    description TEXT,
    trainer_id INTEGER,
    grade TEXT CHECK(grade IN ('grade-10', 'grade-11', 'grade-12')),
    subject TEXT,
    language TEXT DEFAULT 'ar',
    playlist_purpose TEXT,        -- الغرض من القائمة
    total_videos INTEGER DEFAULT 0,
    total_duration_seconds INTEGER DEFAULT 0,
    thumbnail_url TEXT,
    playlist_order INTEGER DEFAULT 0,  -- ترتيب العرض
    is_complete BOOLEAN DEFAULT 0,     -- هل القائمة مكتملة
    published_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (trainer_id) REFERENCES trainers(trainer_id) ON DELETE SET NULL
);
"""

CREATE_VIDEOS_TABLE = """
CREATE TABLE IF NOT EXISTS videos (
    video_id INTEGER PRIMARY KEY AUTOINCREMENT,
    youtube_video_id TEXT UNIQUE NOT NULL,
    title TEXT NOT NULL,
    short_description TEXT,       -- وصف مختصر
    long_description TEXT,        -- وصف تفصيلي
    trainer_id INTEGER,
    playlist_id INTEGER,
    
    -- Educational Classification
    grade TEXT CHECK(grade IN ('grade-10', 'grade-11', 'grade-12')),
    subject TEXT,
    chapter TEXT,                 -- الفصل
    lesson_number INTEGER,        -- رقم الدرس
    lesson_title TEXT,            -- عنوان الدرس
    video_purpose TEXT,           -- الغرض من الفيديو
    
    -- Video Details
    language TEXT DEFAULT 'ar',
    duration_seconds INTEGER,
    duration_formatted TEXT,      -- HH:MM:SS
    thumbnail_url TEXT,
    video_url TEXT,
    
    -- YouTube Statistics
    view_count INTEGER DEFAULT 0,
    like_count INTEGER DEFAULT 0,
    comment_count INTEGER DEFAULT 0,
    favorite_count INTEGER DEFAULT 0,
    
    -- Engagement Metrics
    rating REAL DEFAULT 0.0,
    difficulty_level TEXT CHECK(difficulty_level IN ('beginner', 'intermediate', 'advanced')),
    
    -- Additional Metadata
    tags TEXT,                    -- JSON array of tags
    captions_available BOOLEAN DEFAULT 0,
    hd_available BOOLEAN DEFAULT 0,
    is_live BOOLEAN DEFAULT 0,
    
    -- Timestamps
    published_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Foreign Keys
    FOREIGN KEY (trainer_id) REFERENCES trainers(trainer_id) ON DELETE SET NULL,
    FOREIGN KEY (playlist_id) REFERENCES playlists(playlist_id) ON DELETE SET NULL
);
"""

CREATE_VIDEO_STATS_TABLE = """
CREATE TABLE IF NOT EXISTS video_stats (
    stat_id INTEGER PRIMARY KEY AUTOINCREMENT,
    video_id INTEGER NOT NULL,
    
    -- Daily Statistics Snapshot
    view_count INTEGER DEFAULT 0,
    like_count INTEGER DEFAULT 0,
    comment_count INTEGER DEFAULT 0,
    favorite_count INTEGER DEFAULT 0,
    
    -- Engagement Rate
    engagement_rate REAL DEFAULT 0.0,
    like_rate REAL DEFAULT 0.0,
    comment_rate REAL DEFAULT 0.0,
    
    -- Snapshot Date
    snapshot_date DATE DEFAULT CURRENT_DATE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (video_id) REFERENCES videos(video_id) ON DELETE CASCADE
);
"""

CREATE_VIDEO_PROGRESS_TABLE = """
CREATE TABLE IF NOT EXISTS video_progress (
    progress_id INTEGER PRIMARY KEY AUTOINCREMENT,
    video_id INTEGER NOT NULL,
    user_id TEXT,                 -- معرف المستخدم (للتطوير المستقبلي)
    
    -- Progress Tracking
    watched_seconds INTEGER DEFAULT 0,
    completed BOOLEAN DEFAULT 0,
    last_position INTEGER DEFAULT 0,
    
    -- User Interaction
    user_rating INTEGER CHECK(user_rating BETWEEN 1 AND 5),
    notes TEXT,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (video_id) REFERENCES videos(video_id) ON DELETE CASCADE
);
"""

CREATE_VIDEO_COMMENTS_TABLE = """
CREATE TABLE IF NOT EXISTS video_comments (
    comment_id INTEGER PRIMARY KEY AUTOINCREMENT,
    video_id INTEGER NOT NULL,
    youtube_comment_id TEXT UNIQUE,
    author_name TEXT,
    author_channel_id TEXT,
    comment_text TEXT,
    like_count INTEGER DEFAULT 0,
    published_at TIMESTAMP,
    is_reply BOOLEAN DEFAULT 0,
    parent_comment_id INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (video_id) REFERENCES videos(video_id) ON DELETE CASCADE,
    FOREIGN KEY (parent_comment_id) REFERENCES video_comments(comment_id) ON DELETE CASCADE
);
"""

# ============================================================================
# CREATE INDEX SQL STATEMENTS
# ============================================================================

CREATE_VIDEO_INDEXES = """
-- Videos indexes
CREATE INDEX IF NOT EXISTS idx_videos_youtube_id ON videos(youtube_video_id);
CREATE INDEX IF NOT EXISTS idx_videos_grade ON videos(grade);
CREATE INDEX IF NOT EXISTS idx_videos_subject ON videos(subject);
CREATE INDEX IF NOT EXISTS idx_videos_trainer ON videos(trainer_id);
CREATE INDEX IF NOT EXISTS idx_videos_playlist ON videos(playlist_id);
CREATE INDEX IF NOT EXISTS idx_videos_language ON videos(language);
CREATE INDEX IF NOT EXISTS idx_videos_purpose ON videos(video_purpose);
CREATE INDEX IF NOT EXISTS idx_videos_published ON videos(published_at);

-- Playlists indexes
CREATE INDEX IF NOT EXISTS idx_playlists_youtube_id ON playlists(youtube_playlist_id);
CREATE INDEX IF NOT EXISTS idx_playlists_grade ON playlists(grade);
CREATE INDEX IF NOT EXISTS idx_playlists_subject ON playlists(subject);
CREATE INDEX IF NOT EXISTS idx_playlists_trainer ON playlists(trainer_id);

-- Trainers indexes
CREATE INDEX IF NOT EXISTS idx_trainers_youtube_id ON trainers(youtube_channel_id);
CREATE INDEX IF NOT EXISTS idx_trainers_name ON trainers(name);

-- Video stats indexes
CREATE INDEX IF NOT EXISTS idx_stats_video ON video_stats(video_id);
CREATE INDEX IF NOT EXISTS idx_stats_date ON video_stats(snapshot_date);

-- Video progress indexes
CREATE INDEX IF NOT EXISTS idx_progress_video ON video_progress(video_id);
CREATE INDEX IF NOT EXISTS idx_progress_user ON video_progress(user_id);

-- Comments indexes
CREATE INDEX IF NOT EXISTS idx_comments_video ON video_comments(video_id);
CREATE INDEX IF NOT EXISTS idx_comments_parent ON video_comments(parent_comment_id);
"""

# ============================================================================
# ALL TABLES LIST
# ============================================================================

ALL_VIDEO_TABLES = [
    ('trainers', CREATE_TRAINERS_TABLE),
    ('playlists', CREATE_PLAYLISTS_TABLE),
    ('videos', CREATE_VIDEOS_TABLE),
    ('video_stats', CREATE_VIDEO_STATS_TABLE),
    ('video_progress', CREATE_VIDEO_PROGRESS_TABLE),
    ('video_comments', CREATE_VIDEO_COMMENTS_TABLE),
]


def create_video_tables(cursor):
    """
    Create all video database tables and indexes.
    
    Args:
        cursor: SQLite cursor object
    
    Returns:
        list: Names of created tables
    """
    created_tables = []
    
    for table_name, create_sql in ALL_VIDEO_TABLES:
        cursor.execute(create_sql)
        created_tables.append(table_name)
    
    # Create indexes
    cursor.executescript(CREATE_VIDEO_INDEXES)
    
    return created_tables


def get_video_schema_info():
    """
    Return information about the video database schema.
    
    Returns:
        dict: Schema information
    """
    return {
        'tables': ['trainers', 'playlists', 'videos', 'video_stats', 'video_progress', 'video_comments'],
        'trainers_columns': [
            ('trainer_id', 'INTEGER', 'PRIMARY KEY'),
            ('name', 'TEXT', 'NOT NULL'),
            ('youtube_channel_id', 'TEXT', 'UNIQUE'),
            ('channel_title', 'TEXT', ''),
            ('specialization', 'TEXT', ''),
            ('rating', 'REAL', '0.0-5.0'),
            ('total_videos', 'INTEGER', ''),
            ('total_subscribers', 'INTEGER', ''),
        ],
        'playlists_columns': [
            ('playlist_id', 'INTEGER', 'PRIMARY KEY'),
            ('youtube_playlist_id', 'TEXT', 'UNIQUE NOT NULL'),
            ('title', 'TEXT', 'NOT NULL'),
            ('trainer_id', 'INTEGER', 'FK to trainers'),
            ('grade', 'TEXT', 'grade-10, grade-11, grade-12'),
            ('subject', 'TEXT', ''),
            ('playlist_purpose', 'TEXT', ''),
            ('total_videos', 'INTEGER', ''),
        ],
        'videos_columns': [
            ('video_id', 'INTEGER', 'PRIMARY KEY'),
            ('youtube_video_id', 'TEXT', 'UNIQUE NOT NULL'),
            ('title', 'TEXT', 'NOT NULL'),
            ('short_description', 'TEXT', ''),
            ('long_description', 'TEXT', ''),
            ('trainer_id', 'INTEGER', 'FK to trainers'),
            ('playlist_id', 'INTEGER', 'FK to playlists'),
            ('grade', 'TEXT', 'grade-10, grade-11, grade-12'),
            ('subject', 'TEXT', ''),
            ('chapter', 'TEXT', ''),
            ('lesson_number', 'INTEGER', ''),
            ('lesson_title', 'TEXT', ''),
            ('video_purpose', 'TEXT', ''),
            ('language', 'TEXT', 'ar, en, fr'),
            ('duration_seconds', 'INTEGER', ''),
            ('view_count', 'INTEGER', ''),
            ('like_count', 'INTEGER', ''),
            ('difficulty_level', 'TEXT', 'beginner, intermediate, advanced'),
        ],
        'video_stats_columns': [
            ('stat_id', 'INTEGER', 'PRIMARY KEY'),
            ('video_id', 'INTEGER', 'FK to videos'),
            ('view_count', 'INTEGER', ''),
            ('like_count', 'INTEGER', ''),
            ('engagement_rate', 'REAL', ''),
            ('snapshot_date', 'DATE', ''),
        ],
        'video_progress_columns': [
            ('progress_id', 'INTEGER', 'PRIMARY KEY'),
            ('video_id', 'INTEGER', 'FK to videos'),
            ('user_id', 'TEXT', ''),
            ('watched_seconds', 'INTEGER', ''),
            ('completed', 'BOOLEAN', ''),
            ('user_rating', 'INTEGER', '1-5'),
        ],
        'video_comments_columns': [
            ('comment_id', 'INTEGER', 'PRIMARY KEY'),
            ('video_id', 'INTEGER', 'FK to videos'),
            ('youtube_comment_id', 'TEXT', 'UNIQUE'),
            ('author_name', 'TEXT', ''),
            ('comment_text', 'TEXT', ''),
            ('like_count', 'INTEGER', ''),
        ]
    }
