# SmartEducation.sbs - Project Plan
## منصة التعليم الذكية للمرحلة الثانوية المصرية


---

## 📋 نظرة عامة على المشروع

**SmartEducation.sbs** هي منصة تعليمية ذكية توفر جميع الكتب المدرسية المصرية للمرحلة الثانوية بشكل رقمي منظم وسهل التصفح والبحث.

### الأهداف:
- توفير جميع الكتب المدرسية المصرية في مكان واحد
- تنظيم المحتوى تعليمي (وحدات، دروس، أقسام)
- دعم البحث في المحتوى
- توفير اختبارات تفاعلية للطلاب
- دعم اللغات المتعددة (عربي، إنجليزي، فرنسي)

---

## 📊 قواعد البيانات

### 1. قاعدة بيانات المحتوى (books.db)

#### الجداول:
| الجدول | الوصف | العدد |
|--------|-------|-------|
| `books` | الكتب | 72 |
| `units` | الوحدات | 319 |
| `lessons` | الدروس | 256 |
| `sections` | الأقسام | 503 |
| `examples` | الأمثلة | 26 |
| `exercises` | التمارين | 0 |
| `images` | الصور | 479 |
| `equations` | المعادلات | 0 |
| `key_terms` | المصطلحات | 0 |

#### هيكل الجداول:

```sql
-- جدول الكتب
CREATE TABLE books (
    book_id INTEGER PRIMARY KEY,
    title TEXT,
    grade TEXT,          -- grade-10, grade-11, grade-12
    subject TEXT,        -- mathematics, physics, chemistry...
    language TEXT DEFAULT 'ar',
    pdf_path TEXT,
    total_pages INTEGER,
    created_at TIMESTAMP
);

-- جدول الوحدات
CREATE TABLE units (
    unit_id INTEGER PRIMARY KEY,
    book_id INTEGER,
    unit_number INTEGER,
    title TEXT,
    page_start INTEGER,
    page_end INTEGER
);

-- جدول الدروس
CREATE TABLE lessons (
    lesson_id INTEGER PRIMARY KEY,
    unit_id INTEGER,
    lesson_code TEXT,    -- e.g. "1-1", "1-2"
    title TEXT,
    page_start INTEGER,
    page_end INTEGER
);

-- جدول الأقسام
CREATE TABLE sections (
    section_id INTEGER PRIMARY KEY,
    lesson_id INTEGER,
    section_type TEXT,   -- think_and_discuss, learn, example, exercises...
    title TEXT,
    content TEXT,
    order_num INTEGER
);

-- جدول الصور
CREATE TABLE images (
    image_id INTEGER PRIMARY KEY,
    lesson_id INTEGER,
    image_path TEXT,
    caption TEXT,
    page_number INTEGER
);
```

### 2. قاعدة بيانات الاختبارات (quizzes.db)

#### الجداول:
| الجدول | الوصف | العدد الحالي |
|--------|-------|--------------|
| `quizzes` | الاختبارات | **5** (عينات للأعداد المركبة) |
| `questions` | الأسئلة | **50** (10 أسئلة لكل اختبار) |
| `options` | الخيارات | **180** (خيارات الاختيار من متعدد) |

#### هيكل الجداول:

```sql
-- جدول الاختبارات
CREATE TABLE quizzes (
    quiz_id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    grade TEXT CHECK(grade IN ('grade-10', 'grade-11', 'grade-12')),
    subject TEXT,
    unit_number INTEGER,
    lesson_id INTEGER,          -- Foreign key to lessons table in smart_education.db
    quiz_type TEXT CHECK(quiz_type IN ('daily', 'unit_test', 'final_model', 'previous_year')),
    difficulty TEXT CHECK(difficulty IN ('easy', 'medium', 'hard')),
    number_of_questions INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- جدول الأسئلة
CREATE TABLE questions (
    question_id INTEGER PRIMARY KEY AUTOINCREMENT,
    quiz_id INTEGER,
    question_text TEXT NOT NULL,
    question_type TEXT CHECK(question_type IN ('multiple_choice', 'true_false', 'essay')),
    correct_answer TEXT,
    explanation TEXT,
    image_path TEXT,
    order_num INTEGER,
    FOREIGN KEY (quiz_id) REFERENCES quizzes(quiz_id) ON DELETE CASCADE
);

-- جدول الخيارات
CREATE TABLE options (
    option_id INTEGER PRIMARY KEY AUTOINCREMENT,
    question_id INTEGER,
    option_text TEXT,
    is_correct BOOLEAN DEFAULT 0,
    FOREIGN KEY (question_id) REFERENCES questions(question_id) ON DELETE CASCADE
);
```

### 3. قاعدة بيانات الفيديوهات (videos.db)

---

## 🤖 GLM-5 AI Course Structuring (structured_courses.db)

### نظرة عامة:
استخدام GLM-5 من Zhipu AI لتنظيم محتوى الكتب تلقائياً إلى كورسات تعليمية ذكية مع ربط الاختبارات والفيديوهات.

### الجداول:

| الجدول | الوصف |
|--------|-------|
| `structured_courses` | الكورسات المنتظمة |
| `chapters` | الفصول |
| `structured_lessons` | الدروس مع الكلمات المفتاحية |

#### هيكل الجداول:

```sql
-- جدول الكورسات المنتظمة
CREATE TABLE structured_courses (
    course_id INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id INTEGER,
    subject_name TEXT NOT NULL,
    grade TEXT,
    language TEXT DEFAULT 'ar',
    title TEXT,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- جدول الفصول
CREATE TABLE chapters (
    chapter_id INTEGER PRIMARY KEY AUTOINCREMENT,
    course_id INTEGER,
    chapter_number INTEGER,
    chapter_name TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (course_id) REFERENCES structured_courses(course_id) ON DELETE CASCADE
);

-- جدول الدروس المنتظمة
CREATE TABLE structured_lessons (
    lesson_id INTEGER PRIMARY KEY AUTOINCREMENT,
    chapter_id INTEGER,
    lesson_number INTEGER,
    lesson_name TEXT NOT NULL,
    main_articles TEXT,           -- JSON array of {title, summary}
    quiz_keywords TEXT,           -- Comma-separated keywords
    video_keywords TEXT,          -- Comma-separated keywords
    original_lesson_id INTEGER,   -- Link to original lessons table
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (chapter_id) REFERENCES chapters(chapter_id) ON DELETE CASCADE
);
```

### إعدادات GLM-5 API:

```bash
# في ملف .env
GLM5_API_KEY=sk-xxxxxxxxxxxxxxxx
GLM5_BASE_URL=https://open.bigmodel.cn/api/paas/v4/
GLM5_MODEL=glm-5
```

### طريقة الاستخدام:

```bash
# تشغيل على جميع الكتب
python code/structure_courses.py

# تشغيل على أول 5 كتب فقط
python code/structure_courses.py --limit 5

# تشغيل على كتاب محدد
python code/structure_courses.py --book-id 1

# اختبار سريع
python code/structure_courses.py --test

# عرض الإحصائيات
python code/structure_courses.py --stats
```

### مميزات الـ AI Structuring:
- ✅ تنظيم المحتوى تلقائياً (Chapters → Lessons → Main Articles)
- ✅ استخراج الكلمات المفتاحية للربط مع quizzes
- ✅ استخراج الكلمات المفتاحية للربط مع videos
- ✅ لا يضيف امتحانات نهائية أو index
- ✅ يدعم الكتب الكبيرة (chunking تلقائي)

---

### 4. قاعدة بيانات الفيديوهات (videos.db)

#### الجداول:
| الجدول | الوصف |
|--------|-------|
| `trainers` | المدربين/القنوات التعليمية |
| `playlists` | قوائم التشغيل |
| `videos` | الفيديوهات التعليمية |
| `video_stats` | إحصائيات الفيديوهات |
| `video_progress` | تقدم المشاهدة |
| `video_comments` | التعليقات |

#### هيكل الجداول:

```sql
-- جدول المدربين
CREATE TABLE trainers (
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

-- جدول قوائم التشغيل
CREATE TABLE playlists (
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
    playlist_order INTEGER DEFAULT 0,
    is_complete BOOLEAN DEFAULT 0,
    published_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (trainer_id) REFERENCES trainers(trainer_id) ON DELETE SET NULL
);

-- جدول الفيديوهات
CREATE TABLE videos (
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
    
    FOREIGN KEY (trainer_id) REFERENCES trainers(trainer_id) ON DELETE SET NULL,
    FOREIGN KEY (playlist_id) REFERENCES playlists(playlist_id) ON DELETE SET NULL
);

-- جدول إحصائيات الفيديوهات
CREATE TABLE video_stats (
    stat_id INTEGER PRIMARY KEY AUTOINCREMENT,
    video_id INTEGER NOT NULL,
    view_count INTEGER DEFAULT 0,
    like_count INTEGER DEFAULT 0,
    comment_count INTEGER DEFAULT 0,
    engagement_rate REAL DEFAULT 0.0,
    snapshot_date DATE DEFAULT CURRENT_DATE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (video_id) REFERENCES videos(video_id) ON DELETE CASCADE
);

-- جدول تقدم المشاهدة
CREATE TABLE video_progress (
    progress_id INTEGER PRIMARY KEY AUTOINCREMENT,
    video_id INTEGER NOT NULL,
    user_id TEXT,
    watched_seconds INTEGER DEFAULT 0,
    completed BOOLEAN DEFAULT 0,
    last_position INTEGER DEFAULT 0,
    user_rating INTEGER CHECK(user_rating BETWEEN 1 AND 5),
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (video_id) REFERENCES videos(video_id) ON DELETE CASCADE
);

-- جدول التعليقات
CREATE TABLE video_comments (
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
```

#### أغراض الفيديوهات (Video Purposes):
| الغرض | الوصف |
|-------|-------|
| `lesson_explanation` | شرح الدرس |
| `problem_solving` | حل المسائل |
| `exam_review` | مراجعة امتحانية |
| `concept_review` | مراجعة مفاهيم |
| `practical_example` | مثال تطبيقي |
| `homework_help` | مساعدة في الواجب |
| `unit_summary` | ملخص الوحدة |
| `exam_preparation` | إعداد للامتحان |
| `previous_exams` | امتحانات سابقة |
| `tips_tricks` | نصائح وحيل |

#### وحدات الكود (Modular Structure):
```
code/database/
├── __init__.py         # تهيئة الحزمة
├── schema.py           # تعريف جداول الاختبارات
├── video_schema.py     # تعريف جداول الفيديوهات
├── youtube_api.py      # تكامل YouTube API
├── connection.py       # الاتصال والعمليات الأساسية
├── sample_data.py      # بيانات العينة
└── pdf_import.py       # استيراد من PDF
```

---

## 📁 هيكل الملفات

```
PDF extractor/
│
├── smart_education.db          # قاعدة بيانات المحتوى الرئيسية
├── quizzes.db                  # قاعدة بيانات الاختبارات
├── videos.db                   # قاعدة بيانات الفيديوهات
├── PROJECT_PLAN.md             # ملف خطة المشروع
│
├── code/
│   ├── book_to_sqlite.py       # استخراج الكتب من PDF
│   ├── create_quizzes_db.py    # إنشاء قاعدة بيانات الاختبارات
│   ├── create_videos_db.py     # إنشاء قاعدة بيانات الفيديوهات
│   ├── app.py                  # تطبيق Flask الرئيسي
│   └── query_db.py             # أداة استعلام قاعدة البيانات
│   └── database/
│       ├── __init__.py         # تهيئة الحزمة
│       ├── schema.py           # تعريف جداول الاختبارات
│       ├── video_schema.py     # تعريف جداول الفيديوهات
│       ├── youtube_api.py      # تكامل YouTube API
│       ├── connection.py       # الاتصال والعمليات الأساسية
│       └── sample_data.py      # بيانات العينة
│
├── templates/
│   ├── base.html               # القالب الأساسي
│   ├── index.html              # الصفحة الرئيسية
│   ├── book.html               # صفحة الكتاب
│   └── lesson.html             # صفحة الدرس
│
└── content/
    └── images/                 # الصور المستخرجة
        ├── grade-10/           # صور الصف الأول الثانوي
        │   ├── mathematics/
        │   ├── physics/
        │   └── ...
        ├── grade-11/           # صور الصف الثاني الثانوي
        └── grade-12/           # صور الصف الثالث الثانوي
```

---

## 📚 الكتب المعالجة

### الصف الأول الثانوي (Grade 10):
| المادة | اللغات المتاحة |
|--------|----------------|
| الرياضيات | عربي، إنجليزي، فرنسي |
| الفيزياء | عربي، إنجليزي، فرنسي |
| الكيمياء | عربي، إنجليزي، فرنسي |
| الأحياء | عربي، إنجليزي، فرنسي |
| العلوم المتكاملة | عربي، إنجليزي، فرنسي |
| اللغة العربية | عربي |
| اللغة الإنجليزية | عربي |
| اللغة الفرنسية | فرنسي |
| اللغة الألمانية | عربي |
| اللغة الإسبانية | عربي |
| اللغة الإيطالية | عربي |
| التاريخ | عربي |
| الجغرافيا | عربي |
| الفلسفة والمنطق | عربي |
| التربية الدينية | عربي |
| التربية الوطنية | عربي |
| البرمجة والذكاء الاصطناعي | عربي، إنجليزي |

### الصف الثاني الثانوي (Grade 11):
| المادة | اللغات المتاحة |
|--------|----------------|
| الرياضيات (عامة، تطبيقية، بحتة) | عربي، إنجليزي، فرنسي |
| الفيزياء | عربي، إنجليزي، فرنسي |
| الكيمياء | عربي، إنجليزي، فرنسي |
| الأحياء | عربي، إنجليزي، فرنسي |

### الصف الثالث الثانوي (Grade 12):
| المادة | اللغات المتاحة |
|--------|----------------|
| الرياضيات (تطبيقية، بحتة) | عربي، إنجليزي، فرنسي |
| الفيزياء | عربي، إنجليزي، فرنسي |
| الكيمياء | عربي، فرنسي |
| الأحياء | عربي، فرنسي |
| اللغة العربية | عربي |
| اللغة الإنجليزية | عربي |
| التاريخ | عربي |
| الجغرافيا | عربي |
| الفلسفة والمنطق | عربي |
| التربية الدينية | عربي |
| التربية الوطنية | عربي |

---

## 🔗 العلاقات بين قواعد البيانات

```
smart_education.db          quizzes.db              videos.db
================          ================          ================
books                      quizzes                  trainers
  │                          │                          │
  └── units ────────────────┘ (unit_id)                │
        │                          │                    │
        └── lessons ─────────┘ (lesson_id)              │
              │                                          │
              └── sections                    ┌──────────┘
                                               │
                                    playlists ─┴─ videos
                                               │
                                    video_stats, video_progress, video_comments
```

---

## 🌐 واجهة الويب (Flask)

### المسارات المتاحة:

| المسار | الوصف |
|--------|-------|
| `/` | الصفحة الرئيسية - قائمة الكتب |
| `/book/<id>` | صفحة الكتاب - الوحدات والدروس |
| `/lesson/<id>` | صفحة الدرس - المحتوى والأقسام |
| `/grade/<grade>` | تصفية حسب الصف |
| `/subject/<subject>` | تصفية حسب المادة |
| `/api/books` | API - قائمة الكتب |
| `/api/search?q=` | API - البحث في المحتوى |

### الخادم:
- **العنوان**: http://localhost:5000
- **الإطار**: Flask 3.1.3
- **اللغة**: Python 3.14

---

## 📝 خطوات التشغيل

### 1. تثبيت المتطلبات:
```bash
pip install pymupdf pillow flask
```

### 2. استخراج الكتب من PDF:
```bash
cd code
python book_to_sqlite.py
```

### 3. إنشاء قاعدة بيانات الاختبارات:
```bash
python create_quizzes_db.py
```

### 4. تشغيل الخادم:
```bash
python app.py
```

### 5. فتح المتصفح:
```
http://localhost:5000
```

---

## ⚠️ المهام المعلقة

### 1. استخراج الاختبارات من الكتب:
- [ ] استخراج أسئلة "تحقق من فهمك"
- [ ] استخراج تمارين نهاية الدرس
- [ ] استخراج أسئلة نهاية الوحدة
- [ ] تحويل الأسئلة إلى صيغة الاختيار من متعدد

### 2. تحسين استخراج المحتوى:
- [ ] تحسين استخراج المعادلات الرياضية (LaTeX)
- [ ] استخراج المصطلحات الأساسية
- [ ] تحسين ربط الصور بالمحتوى

### 3. تطوير واجهة الويب:
- [ ] إضافة صفحة الاختبارات
- [ ] إضافة نظام تسجيل دخول للطلاب
- [ ] إضافة لوحة تحكم للمدرسين
- [ ] إضافة نظام تتبع التقدم

### 4. GLM-5 AI Course Structuring:
- [x] إنشاء structure_courses.py script
- [x] إضافة structured_courses.db قاعدة البيانات
- [x] ربط الكورسات مع quizzes و videos
- [ ] تشغيل على جميع الكتب
- [ ] مراجعة جودة المحتوى المنتج

### 5. تحسينات الأداء:
- [ ] فهرسة قاعدة البيانات للبحث السريع
- [ ] ضغط الصور
- [ ] التخزين المؤقت (Caching)

---

## 📊 إحصائيات المشروع

| المؤشر | القيمة |
|--------|--------|
| إجمالي الكتب | 72 |
| إجمالي الوحدات | 319 |
| إجمالي الدروس | 256 |
| إجمالي الأقسام | 503 |
| إجمالي الصور | 479 |
| حجم قاعدة بيانات المحتوى | 1.1 MB |
| حجم قاعدة بيانات الاختبارات | 52 KB |
| قاعدة بيانات الفيديوهات | videos.db |

---

## 🔧 التقنيات المستخدمة

| التقنية | الإصدار | الاستخدام |
|---------|---------|-----------|
| Python | 3.14 | لغة البرمجة |
| PyMuPDF (fitz) | 1.27.2 | استخراج PDF |
| Pillow | 12.1.1 | معالجة الصور |
| Flask | 3.1.3 | إطار الويب |
| SQLite | 3 | قاعدة البيانات |
| Bootstrap | 5.3.2 | واجهة المستخدم |
| Jinja2 | 3.1.6 | القوالب |
| YouTube Data API | v3 | استخراج الفيديوهات التعليمية |
| GLM-5 (Zhipu AI) | Latest | AI Course Structuring |
| OpenAI Python | Latest | GLM-5 API Client |

---

## 📞 معلومات الاتصال

**المشروع**: SmartEducation.sbs
**الوصف**: منصة التعليم الذكية للمرحلة الثانوية المصرية
**تاريخ الإنشاء**: مارس 2026

---

*تم إنشاء هذا الملف تلقائياً بواسطة نظام SmartEducation*
