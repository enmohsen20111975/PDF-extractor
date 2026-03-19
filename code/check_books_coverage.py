"""Check lessons and images coverage for all books in books.db"""
import sqlite3
import os
import sys

# Set UTF-8 encoding for output
sys.stdout.reconfigure(encoding='utf-8')

db_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'books.db')
conn = sqlite3.connect(db_path)
c = conn.cursor()

print("=== BOOKS AND THEIR CONTENT COVERAGE ===\n")

# Get all books
c.execute("SELECT book_id, title, grade, subject, language, total_pages FROM books ORDER BY book_id")
books = c.fetchall()

print(f"Total books: {len(books)}\n")

books_without_lessons = []
books_without_images = []
books_with_content = []

for book in books:
    book_id, title, grade, subject, language, total_pages = book
    
    # Get units for this book
    c.execute("SELECT unit_id FROM units WHERE book_id = ?", (book_id,))
    units = [u[0] for u in c.fetchall()]
    
    # Get lessons count for this book
    if units:
        placeholders = ','.join('?' * len(units))
        c.execute(f"SELECT COUNT(*) FROM lessons WHERE unit_id IN ({placeholders})", units)
        lessons_count = c.fetchone()[0]
        
        # Get images count for lessons in this book
        c.execute(f"""
            SELECT COUNT(*) FROM images 
            WHERE lesson_id IN (SELECT lesson_id FROM lessons WHERE unit_id IN ({placeholders}))
        """, units)
        images_count = c.fetchone()[0]
    else:
        lessons_count = 0
        images_count = 0
    
    status = "[OK]" if lessons_count > 0 else "[X]"
    img_status = "[OK]" if images_count > 0 else "[X]"
    
    # Truncate title if needed
    title_short = title[:30] if len(title) > 30 else title
    
    print(f"{status} Book {book_id}: {title_short} ({grade}/{subject}/{language})")
    print(f"   Pages: {total_pages}, Units: {len(units)}, Lessons: {lessons_count}, Images: {images_count} {img_status}")
    
    if lessons_count == 0:
        books_without_lessons.append(book_id)
    else:
        books_with_content.append(book_id)
    if images_count == 0:
        books_without_images.append(book_id)

print(f"\n=== SUMMARY ===")
print(f"Total books: {len(books)}")
print(f"Books WITH lessons: {len(books_with_content)} - IDs: {books_with_content}")
print(f"Books WITHOUT lessons: {len(books_without_lessons)} - IDs: {books_without_lessons}")
print(f"Books WITHOUT images: {len(books_without_images)} - IDs: {books_without_images}")

# Check total counts
c.execute("SELECT COUNT(*) FROM lessons")
total_lessons = c.fetchone()[0]

c.execute("SELECT COUNT(*) FROM images")
total_images = c.fetchone()[0]

c.execute("SELECT COUNT(*) FROM sections")
total_sections = c.fetchone()[0]

print(f"\n=== TOTAL RECORDS ===")
print(f"Total lessons: {total_lessons}")
print(f"Total sections: {total_sections}")
print(f"Total images: {total_images}")

# Check which grades/subjects have content
print(f"\n=== CONTENT BY GRADE ===")
c.execute("""
    SELECT b.grade, COUNT(DISTINCT b.book_id) as book_count, COUNT(l.lesson_id) as lesson_count
    FROM books b
    LEFT JOIN units u ON b.book_id = u.book_id
    LEFT JOIN lessons l ON u.unit_id = l.unit_id
    GROUP BY b.grade
    ORDER BY b.grade
""")
for row in c.fetchall():
    print(f"  {row[0]}: {row[1]} books, {row[2]} lessons")

conn.close()
