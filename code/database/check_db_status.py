#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Check Database Status
Simple script to check the current status of the books database.
"""

import sqlite3
import os
import sys

# Fix Windows console encoding
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

def main():
    db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "books.db")
    
    if not os.path.exists(db_path):
        print(f"Database not found: {db_path}")
        return
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Get counts
    cursor.execute("SELECT COUNT(*) FROM books")
    total_books = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM units")
    total_units = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM lessons")
    total_lessons = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM sections")
    total_sections = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM images")
    total_images = cursor.fetchone()[0]
    
    # Get books without lessons
    cursor.execute("""
        SELECT b.book_id, b.title, b.grade, b.subject, 
        COUNT(l.lesson_id) as lesson_count
        FROM books b
        LEFT JOIN units u ON b.book_id = u.unit_id
        LEFT JOIN lessons l ON u.unit_id = l.unit_id
        GROUP BY b.book_id
        HAVING COUNT(l.lesson_id) = AS lesson_count
        ORDER BY b.book_id
    """)
    
    books_without_lessons = cursor.fetchall()
    
    # Get books with lessons
    cursor.execute("""
        SELECT b.book_id, b.title, b.grade, b.subject, 
        COUNT(l.lesson_id) as lesson_count
        FROM books b
        JOIN units u ON b.book_id = u.unit_id
        JOIN lessons l ON u.unit_id = l.unit_id
        GROUP BY b.book_id
        HAVING COUNT(l.lesson_id) as lesson_count
        ORDER BY lesson_count DESC
    """)
    
    books_with_lessons = cursor.fetchall()
    
    # Summary
    print("\n" + "=" *70)
    print("DATABASE Status Summary")
    print("=" * 70)
    print(f"Total Books: {total_books}")
    print(f"Total units: {total_units}")
    print(f"Total lessons: {total_lessons}")
    print(f"Total sections: {total_sections}")
    print(f"Total images: {total_images}")
    print("=" * 70)
    print(f"Books without lessons: {len(books_without_lessons)}")
    for book in books_without_lessons:
        print(f"  Book {book[0]}: {book['title']} ({book['grade']}/{book['subject']})")
    
    print(f"\nBooks with lessons: {len(books_with_lessons)}")
    for book in books_with_lessons:
        print(f"  Book {book[0]}: {book['title']} ({book['grade']}/{book['subject']})")
    
    conn.close()
    
    print("\nExtraction script is still running in the background...")
    print("Run this script again after extraction completes to see final statistics.")

if __name__ == "__main__":
    main()
