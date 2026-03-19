#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Quick database query script."""

import sqlite3
import sys

if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

DB_PATH = "books.db"

def main():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    print("\n" + "="*60)
    print("DATABASE STATISTICS")
    print("="*60)
    
    # Get counts
    tables = ['books', 'units', 'lessons', 'sections', 'examples', 
              'exercises', 'images', 'equations', 'key_terms']
    
    for table in tables:
        cursor.execute(f"SELECT COUNT(*) FROM {table}")
        count = cursor.fetchone()[0]
        print(f"  {table}: {count}")
    
    print("\n" + "="*60)
    print("SAMPLE: First 5 Books")
    print("="*60)
    cursor.execute("SELECT book_id, title, grade, subject, language FROM books LIMIT 5")
    for row in cursor.fetchall():
        print(f"  [{row[0]}] {row[1]} | {row[2]} | {row[3]} | {row[4]}")
    
    print("\n" + "="*60)
    print("SAMPLE: First 10 Lessons")
    print("="*60)
    cursor.execute("""
        SELECT l.lesson_id, l.lesson_code, l.title, b.title 
        FROM lessons l 
        JOIN units u ON l.unit_id = u.unit_id 
        JOIN books b ON u.book_id = b.book_id 
        LIMIT 10
    """)
    for row in cursor.fetchall():
        print(f"  [{row[0]}] {row[1]} - {row[2][:40]}... ({row[3][:20]})")
    
    print("\n" + "="*60)
    print("SAMPLE: Lessons with code '1-1'")
    print("="*60)
    cursor.execute("""
        SELECT l.lesson_code, l.title, b.title, b.grade 
        FROM lessons l 
        JOIN units u ON l.unit_id = u.unit_id 
        JOIN books b ON u.book_id = b.book_id 
        WHERE l.lesson_code = '1-1'
        LIMIT 10
    """)
    for row in cursor.fetchall():
        print(f"  {row[0]} - {row[1][:30]}... | {row[2][:20]} | {row[3]}")
    
    conn.close()
    print("\nDone!")

if __name__ == "__main__":
    main()
