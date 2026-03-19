#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Diagnose PDFs - Find lesson patterns in books without content
"""

import os
import sys
import sqlite3
import re
from pathlib import Path

# Fix Windows console encoding
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

try:
    import fitz
except ImportError:
    print("Error: PyMuPDF not installed. Run: pip install pymupdf")
    exit(1)

DB_PATH = "books.db"

def get_books_without_lessons():
    """Get books without lessons from database."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT b.book_id, b.title, b.pdf_path, b.grade, b.subject
        FROM books b
        LEFT JOIN units u ON b.book_id = u.book_id
        LEFT JOIN lessons l ON u.unit_id = l.unit_id
        GROUP BY b.book_id
        HAVING COUNT(l.lesson_id) = 0
    """)
    books = cursor.fetchall()
    conn.close()
    return books

def analyze_pdf(pdf_path, title):
    """Analyze PDF to find lesson patterns."""
    if not os.path.exists(pdf_path):
        return None, "PDF not found"
    
    try:
        doc = fitz.open(pdf_path)
        patterns_found = []
        sample_texts = []
        
        # Check first 20 pages for lesson patterns
        for page_num in range(min(20, len(doc))):
            page = doc[page_num]
            text = page.get_text()
            
            # Look for common lesson patterns
            lesson_patterns = [
                (r"(\d+)\s*[-–]\s*(\d+)", "X-Y format"),
                (r"الدرس\s*(\d+)", "Arabic Lesson N"),
                (r"Lesson\s*(\d+)", "English Lesson N"),
                (r"وحدة\s*(\d+)", "Arabic Unit N"),
                (r"Unit\s*(\d+)", "English Unit N"),
                (r"الفصل\s*(\d+)", "Arabic Chapter N"),
                (r"Chapter\s*(\d+)", "English Chapter N"),
                (r"مثال\s*(\d+)", "Arabic Example N"),
                (r"Example\s*(\d+)", "English Example N"),
                (r"تمرين\s*(\d+)", "Arabic Exercise N"),
                (r"Exercise\s*(\d+)", "English Exercise N"),
            ]
            
            for pattern, name in lesson_patterns:
                matches = re.findall(pattern, text, re.IGNORECASE)
                if matches:
                    patterns_found.append({
                        'page': page_num + 1,
                        'pattern': name,
                        'matches': matches[:3]  # First3 matches
                    })
            
            # Store sample text from first few pages
            if page_num < 3:
                # Clean and truncate text
                clean_text = ' '.join(text.split()[:100])
                sample_texts.append(f"Page {page_num + 1}: {clean_text}...")
        
        doc.close()
        return patterns_found, sample_texts
        
    except Exception as e:
        return None, str(e)

def main():
    print("="*70)
    print("PDF DIAGNOSTIC - Finding Lesson Patterns")
    print("="*70)
    
    books = get_books_without_lessons()
    print(f"\nFound {len(books)} books without lessons\n")
    
    # Analyze first10 books
    for book_id, title, pdf_path, grade, subject in books[:10]:
        print(f"\n{'='*70}")
        print(f"Book {book_id}: {title}")
        print(f"Grade: {grade}, Subject: {subject}")
        print(f"PDF: {pdf_path}")
        print("-"*70)
        
        patterns, samples = analyze_pdf(pdf_path, title)
        
        if patterns is None:
            print(f"ERROR: {samples}")
            continue
        
        print("\nSample Text:")
        for sample in samples:
            print(f"  {sample}")
        
        if patterns:
            print("\nPatterns Found:")
            for p in patterns[:10]:  # First10 pattern matches
                print(f"  Page {p['page']}: {p['pattern']} -> {p['matches']}")
        else:
            print("\nNo standard lesson patterns found!")
            print("This book may need custom extraction logic.")

if __name__ == "__main__":
    main()
