#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
================================================================================
AUTOMATIC PDF DOWNLOADER AND QUIZ EXTRACTOR
================================================================================

Automatically downloads PDF files from Egyptian Ministry of Education sources
and extracts quiz questions into the database.

Official Sources:
- https://studentbooks.moe.gov.eg/ (Student Books)
- https://ellibrary.moe.gov.eg/ (E-Library - Model Exams)
- https://moe.gov.eg/ (Ministry Portal)

Usage:
    python auto_build_quizzes.py --download-all
    python auto_build_quizzes.py --grade 10 --subject math
    python auto_build_quizzes.py --extract-from-dir downloads/

Author: Smart Education Team
================================================================================
"""

import os
import sys
import re
import json
import time
import argparse
import urllib.request
import urllib.error
from typing import List, Dict, Optional, Tuple
from datetime import datetime

# Fix Windows console encoding
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

# Fix SSL certificate issues
import ssl
ssl._create_default_https_context = ssl._create_unverified_context

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from database.connection import QuizzesDatabase

# Directories
BASE_DIR = os.path.join(os.path.dirname(__file__), '..')
DOWNLOADS_DIR = os.path.join(BASE_DIR, 'downloads')
LOGS_DIR = os.path.join(BASE_DIR, 'logs')

# User agent for requests
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'application/pdf,*/*',
    'Accept-Language': 'ar,en-US;q=0.9,en;q=0.8'
}

# Fix SSL certificate issues
import ssl
ssl._create_default_https_context = ssl._create_unverified_context

# ============================================================================
# PDF URL SOURCES - Direct links to Ministry PDFs
# ============================================================================

MINISTRY_PDFS = {
    "grade-10": {
        "math": {
            "ar": [
                {
                    "name": "رياضيات - الصف الأول الثانوي - 2024",
                    "url": "https://studentbooks.moe.gov.eg/Assets/Books/Secondary/FirstSecondary/Math/Arabic/Math-1Sec-Ar.pdf",
                    "type": "textbook"
                }
            ]
        },
        "physics": {
            "ar": [
                {
                    "name": "فيزياء - الصف الأول الثانوي - 2024",
                    "url": "https://studentbooks.moe.gov.eg/Assets/Books/Secondary/FirstSecondary/Physics/Arabic/Physics-1Sec-Ar.pdf",
                    "type": "textbook"
                }
            ]
        },
        "chemistry": {
            "ar": [
                {
                    "name": "كيمياء - الصف الأول الثانوي - 2024",
                    "url": "https://studentbooks.moe.gov.eg/Assets/Books/Secondary/FirstSecondary/Chemistry/Arabic/Chemistry-1Sec-Ar.pdf",
                    "type": "textbook"
                }
            ]
        },
        "biology": {
            "ar": [
                {
                    "name": "أحياء - الصف الأول الثانوي - 2024",
                    "url": "https://studentbooks.moe.gov.eg/Assets/Books/Secondary/FirstSecondary/Biology/Arabic/Biology-1Sec-Ar.pdf",
                    "type": "textbook"
                }
            ]
        }
    },
    "grade-11": {
        "math": {
            "ar": [
                {
                    "name": "رياضيات - الصف الثاني الثانوي - 2024",
                    "url": "https://studentbooks.moe.gov.eg/Assets/Books/Secondary/SecondSecondary/Math/Arabic/Math-2Sec-Ar.pdf",
                    "type": "textbook"
                }
            ]
        },
        "physics": {
            "ar": [
                {
                    "name": "فيزياء - الصف الثاني الثانوي - 2024",
                    "url": "https://studentbooks.moe.gov.eg/Assets/Books/Secondary/SecondSecondary/Physics/Arabic/Physics-2Sec-Ar.pdf",
                    "type": "textbook"
                }
            ]
        }
    },
    "grade-12": {
        "math": {
            "ar": [
                {
                    "name": "رياضيات - الصف الثالث الثانوي - 2024",
                    "url": "https://studentbooks.moe.gov.eg/Assets/Books/Secondary/ThirdSecondary/Math/Arabic/Math-3Sec-Ar.pdf",
                    "type": "textbook"
                }
            ]
        },
        "physics": {
            "ar": [
                {
                    "name": "فيزياء - الصف الثالث الثانوي - 2024",
                    "url": "https://studentbooks.moe.gov.eg/Assets/Books/Secondary/ThirdSecondary/Physics/Arabic/Physics-3Sec-Ar.pdf",
                    "type": "textbook"
                }
            ]
        }
    }
}


def create_directories():
    """Create necessary directories."""
    for directory in [DOWNLOADS_DIR, LOGS_DIR]:
        if not os.path.exists(directory):
            os.makedirs(directory)
            print(f"Created directory: {directory}")


def download_pdf(url: str, filepath: str, retries: int = 3) -> bool:
    """
    Download a PDF file from URL.
    
    Args:
        url: PDF URL
        filepath: Local path to save
        retries: Number of retry attempts
    
    Returns:
        bool: True if successful
    """
    for attempt in range(retries):
        try:
            print(f"  Attempt {attempt + 1}/{retries}: {url[:60]}...")
            
            req = urllib.request.Request(url, headers=HEADERS)
            
            with urllib.request.urlopen(req, timeout=120) as response:
                # Check if it's a PDF
                content_type = response.headers.get('Content-Type', '')
                if 'pdf' not in content_type.lower() and not url.endswith('.pdf'):
                    print(f"  ! Not a PDF file: {content_type}")
                    return False
                
                # Download the file
                with open(filepath, 'wb') as f:
                    f.write(response.read())
            
            # Verify file size
            size = os.path.getsize(filepath)
            if size < 1000:  # Less than 1KB is probably an error
                print(f"  ! File too small: {size} bytes")
                os.remove(filepath)
                return False
            
            print(f"  ✓ Downloaded: {filepath} ({size:,} bytes)")
            return True
            
        except urllib.error.HTTPError as e:
            print(f"  ✗ HTTP Error {e.code}: {e.reason}")
            if attempt < retries - 1:
                time.sleep(2)
        except urllib.error.URLError as e:
            print(f"  ✗ URL Error: {e.reason}")
            if attempt < retries - 1:
                time.sleep(2)
        except Exception as e:
            print(f"  ✗ Error: {e}")
            if attempt < retries - 1:
                time.sleep(2)
    
    return False


def download_all_pdfs(grade_filter: str = None, subject_filter: str = None):
    """
    Download all available PDFs from Ministry sources.
    
    Args:
        grade_filter: Only download for this grade
        subject_filter: Only download for this subject
    """
    create_directories()
    
    print("\n" + "="*60)
    print("  DOWNLOADING PDFs FROM MINISTRY SOURCES")
    print("="*60)
    
    stats = {'downloaded': 0, 'failed': 0, 'skipped': 0}
    
    for grade, subjects in MINISTRY_PDFS.items():
        if grade_filter and grade != grade_filter:
            continue
        
        for subject, languages in subjects.items():
            if subject_filter and subject != subject_filter:
                continue
            
            for lang, pdfs in languages.items():
                for pdf_info in pdfs:
                    name = pdf_info['name']
                    url = pdf_info['url']
                    
                    # Create filename
                    safe_name = re.sub(r'[^\w\s-]', '', name)
                    safe_name = re.sub(r'\s+', '_', safe_name)
                    filename = f"{grade}_{subject}_{lang}_{safe_name}.pdf"
                    filepath = os.path.join(DOWNLOADS_DIR, filename)
                    
                    print(f"\n{name}:")
                    
                    # Check if already downloaded
                    if os.path.exists(filepath):
                        size = os.path.getsize(filepath)
                        print(f"  ○ Already exists ({size:,} bytes)")
                        stats['skipped'] += 1
                        continue
                    
                    # Download
                    if download_pdf(url, filepath):
                        stats['downloaded'] += 1
                    else:
                        stats['failed'] += 1
                    
                    # Be nice to the server
                    time.sleep(1)
    
    print("\n" + "="*60)
    print("  DOWNLOAD SUMMARY")
    print("="*60)
    print(f"  Downloaded: {stats['downloaded']}")
    print(f"  Skipped (existing): {stats['skipped']}")
    print(f"  Failed: {stats['failed']}")
    print("="*60)
    
    return stats


def extract_questions_from_pdf(pdf_path: str) -> List[Dict]:
    """
    Extract quiz questions from a PDF file.
    
    Args:
        pdf_path: Path to PDF file
    
    Returns:
        list: List of question dictionaries
    """
    try:
        import fitz  # PyMuPDF
    except ImportError:
        print("Error: PyMuPDF not installed. Run: pip install PyMuPDF")
        return []
    
    questions = []
    
    try:
        doc = fitz.open(pdf_path)
        
        for page_num, page in enumerate(doc, 1):
            text = page.get_text()
            
            # Look for question patterns
            # Pattern 1: Numbered questions
            q_pattern = r'(?:^|\n)\s*(\d+)[\.。\)\)]\s*(.+?)(?=(?:\n\s*\d+[\.。\)\)])|$)'
            matches = re.findall(q_pattern, text, re.DOTALL)
            
            for num, q_text in matches:
                q_text = q_text.strip()
                
                # Skip very short or very long
                if len(q_text) < 10 or len(q_text) > 1000:
                    continue
                
                # Check for options
                options = []
                opt_patterns = [
                    r'[أابجد][\.\)]\s*(.+?)(?=\s*[أابجد][\.\)]|$)',
                    r'[a-dA-D][\.\)]\s*(.+?)(?=\s*[a-dA-D][\.\)]|$)',
                ]
                
                for opt_pattern in opt_patterns:
                    opt_matches = re.findall(opt_pattern, q_text, re.DOTALL)
                    if opt_matches and len(opt_matches) >= 2:
                        for opt in opt_matches[:4]:
                            opt = opt.strip()[:200]
                            if opt:
                                options.append((opt, False))
                        break
                
                # Determine type
                if options:
                    q_type = 'multiple_choice'
                elif any(kw in q_text for kw in ['صح', 'خطأ', '√', '×']):
                    q_type = 'true_false'
                    options = [("صح", False), ("خطأ", False)]
                else:
                    q_type = 'essay'
                
                questions.append({
                    'text': q_text[:500],
                    'type': q_type,
                    'options': options if options else None,
                    'page': page_num
                })
        
        doc.close()
        
    except Exception as e:
        print(f"Error extracting from {pdf_path}: {e}")
    
    return questions


def extract_quizzes_from_downloads():
    """
    Extract quizzes from all downloaded PDFs.
    """
    create_directories()
    
    print("\n" + "="*60)
    print("  EXTRACTING QUIZZES FROM DOWNLOADED PDFs")
    print("="*60)
    
    # Find all PDFs
    pdf_files = []
    for root, dirs, files in os.walk(DOWNLOADS_DIR):
        for f in files:
            if f.endswith('.pdf'):
                pdf_files.append(os.path.join(root, f))
    
    if not pdf_files:
        print(f"\nNo PDF files found in {DOWNLOADS_DIR}")
        print("Run with --download-first to download PDFs")
        return
    
    print(f"\nFound {len(pdf_files)} PDF files")
    
    # Connect to database
    db = QuizzesDatabase()
    db.connect()
    
    stats = {'files_processed': 0, 'questions_added': 0}
    
    for pdf_path in pdf_files:
        filename = os.path.basename(pdf_path)
        print(f"\nProcessing: {filename}")
        
        # Parse filename for metadata
        metadata = parse_filename(filename)
        
        # Extract questions
        questions = extract_questions_from_pdf(pdf_path)
        
        if not questions:
            print(f"  No questions found")
            continue
        
        # Create quiz
        quiz_id = db.insert_quiz(
            title=f"Quiz from {filename[:50]}",
            grade=metadata['grade'],
            subject=metadata['subject'],
            unit_number=metadata.get('unit_number', 1),
            lesson_id=metadata.get('lesson_id', 1),
            quiz_type='unit_test',
            difficulty='medium',
            number_of_questions=len(questions)
        )
        
        # Insert questions
        for i, q in enumerate(questions, 1):
            question_id = db.insert_question(
                quiz_id=quiz_id,
                question_text=q['text'],
                question_type=q['type'],
                correct_answer='',
                explanation='',
                order_num=i
            )
            
            # Insert options
            if q['options']:
                for opt_text, is_correct in q['options']:
                    db.insert_option(question_id, opt_text, is_correct)
        
        print(f"  ✓ Added {len(questions)} questions")
        stats['files_processed'] += 1
        stats['questions_added'] += len(questions)
    
    db.close()
    
    print("\n" + "="*60)
    print("  EXTRACTION SUMMARY")
    print("="*60)
    print(f"  Files processed: {stats['files_processed']}")
    print(f"  Questions added: {stats['questions_added']}")
    print("="*60)


def parse_filename(filename: str) -> Dict:
    """
    Parse filename to extract metadata.
    """
    name = filename.lower()
    
    result = {
        'grade': 'grade-10',
        'subject': 'math',
        'unit_number': 1,
        'lesson_id': 1
    }
    
    # Grade
    if 'first' in name or 'الأول' in name or 'grade-10' in name or '1sec' in name:
        result['grade'] = 'grade-10'
    elif 'second' in name or 'الثاني' in name or 'grade-11' in name or '2sec' in name:
        result['grade'] = 'grade-11'
    elif 'third' in name or 'الثالث' in name or 'grade-12' in name or '3sec' in name:
        result['grade'] = 'grade-12'
    
    # Subject
    subjects = {
        'math': ['math', 'رياضيات', 'الرياضيات'],
        'physics': ['physics', 'فيزياء', 'الفيزياء'],
        'chemistry': ['chemistry', 'كيمياء', 'الكيمياء'],
        'biology': ['biology', 'أحياء', 'الأحياء'],
        'arabic': ['arabic', 'عربي', 'العربية'],
        'english': ['english', 'إنجليزي', 'الإنجليزية']
    }
    
    for subject, keywords in subjects.items():
        if any(kw in name for kw in keywords):
            result['subject'] = subject
            break
    
    return result


def main():
    """Main function."""
    parser = argparse.ArgumentParser(
        description='Download PDFs and extract quizzes automatically'
    )
    parser.add_argument('--download-all', '-d', action='store_true',
                       help='Download all available PDFs')
    parser.add_argument('--grade', '-g', help='Filter by grade')
    parser.add_argument('--subject', '-s', help='Filter by subject')
    parser.add_argument('--extract', '-e', action='store_true',
                       help='Extract quizzes from downloaded PDFs')
    parser.add_argument('--all', '-a', action='store_true',
                       help='Download and extract')
    
    args = parser.parse_args()
    
    print("\n" + "="*60)
    print("  AUTOMATIC PDF DOWNLOADER AND QUIZ EXTRACTOR")
    print("  Egyptian Ministry of Education Sources")
    print("="*60)
    
    if args.all:
        download_all_pdfs(args.grade, args.subject)
        extract_quizzes_from_downloads()
    elif args.download_all:
        download_all_pdfs(args.grade, args.subject)
    elif args.extract:
        extract_quizzes_from_downloads()
    else:
        # Default: show available actions
        print("\nAvailable actions:")
        print("  --download-all, -d    Download all PDFs from Ministry sources")
        print("  --extract, -e         Extract quizzes from downloaded PDFs")
        print("  --all, -a             Download and extract")
        print("  --grade GRADE         Filter by grade (grade-10, grade-11, grade-12)")
        print("  --subject SUBJECT     Filter by subject (math, physics, etc.)")
        
        print("\nExample:")
        print("  python auto_build_quizzes.py --all --grade grade-10 --subject math")


if __name__ == "__main__":
    main()
