#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
================================================================================
BATCH PDF IMPORTER FOR QUIZZES
================================================================================

Batch imports quiz questions from multiple PDF files into the quizzes database.

Usage:
    python batch_import_quizzes.py                    # Import all PDFs from downloads/
    python batch_import_quizzes.py --dir my_pdfs/     # Use custom directory
    python batch_import_quizzes.py --file exam.pdf    # Import single file

Features:
- Automatically detects grade, subject from filename
- Extracts questions using PyMuPDF
- Falls back to OCR for scanned PDFs
- Logs all imports for review

Author: Smart Education Team
================================================================================
"""

import os
import sys
import re
import glob
import argparse
from typing import List, Dict, Tuple

# Fix Windows console encoding
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

# Add parent directory to path
# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from database.connection import QuizzesDatabase
from database.pdf_import import import_from_pdf


# Default directories
DOWNLOADS_DIR = os.path.join(os.path.dirname(__file__), '..', 'downloads')
LOGS_DIR = os.path.join(os.path.dirname(__file__), '..', 'logs')


def parse_filename(filename: str) -> Dict:
    """
    Parse filename to extract metadata.
    
    Expected formats:
    - grade-10_math_ar_1.pdf
    - G10_Physics_Final.pdf
    - math_grade10_unit1.pdf
    
    Args:
        filename: PDF filename
    
    Returns:
        dict: Extracted metadata
    """
    basename = os.path.basename(filename)
    name = os.path.splitext(basename)[0].lower()
    
    result = {
        'grade': None,
        'subject': None,
        'unit_number': 1,
        'lesson_id': 1,
        'quiz_type': 'unit_test',
        'difficulty': 'medium'
    }
    
    # Extract grade
    grade_patterns = [
        (r'grade[-_]?10|g10|الصف[-_]?الأول', 'grade-10'),
        (r'grade[-_]?11|g11|الصف[-_]?الثاني', 'grade-11'),
        (r'grade[-_]?12|g12|الصف[-_]?الثالث|ثانوية[-_]?عامة', 'grade-12'),
    ]
    
    for pattern, grade in grade_patterns:
        if re.search(pattern, name, re.IGNORECASE):
            result['grade'] = grade
            break
    
    # Extract subject
    subject_patterns = [
        (r'math|رياضيات|الرياضيات', 'math'),
        (r'physics|فيزياء|الفيزياء', 'physics'),
        (r'chemistry|كيمياء|الكيمياء', 'chemistry'),
        (r'biology|أحياء|الأحياء', 'biology'),
        (r'arabic|عربي|العربية|لغة[-_]?عربية', 'arabic'),
        (r'english|إنجليزي|الإنجليزية|لغة[-_]?إنجليزية', 'english'),
        (r'french|فرنسي|الفرنسية|لغة[-_]?فرنسية', 'french'),
        (r'history|تاريخ|التاريخ', 'history'),
        (r'geography|جغرافيا|الجغرافيا', 'geography'),
        (r'philosophy|فلسفة|الفلسفة', 'philosophy'),
    ]
    
    for pattern, subject in subject_patterns:
        if re.search(pattern, name, re.IGNORECASE):
            result['subject'] = subject
            break
    
    # Extract quiz type
    if re.search(r'final|نهائي|نموذج', name, re.IGNORECASE):
        result['quiz_type'] = 'final_model'
        result['difficulty'] = 'hard'
    elif re.search(r'daily|يومي', name, re.IGNORECASE):
        result['quiz_type'] = 'daily'
        result['difficulty'] = 'easy'
    elif re.search(r'previous|سابق|سنوات[-_]?سابقة', name, re.IGNORECASE):
        result['quiz_type'] = 'previous_year'
        result['difficulty'] = 'hard'
    
    # Extract unit number
    unit_match = re.search(r'unit[-_]?(\d+)|وحدة[-_]?(\d+)', name, re.IGNORECASE)
    if unit_match:
        result['unit_number'] = int(unit_match.group(1) or unit_match.group(2))
    
    return result


def find_pdfs(directory: str) -> List[str]:
    """
    Find all PDF files in a directory.
    
    Args:
        directory: Directory path
    
    Returns:
        list: List of PDF file paths
    """
    pdf_pattern = os.path.join(directory, '**', '*.pdf')
    pdfs = glob.glob(pdf_pattern, recursive=True)
    return pdfs


def import_single_pdf(pdf_path: str, db: QuizzesDatabase, 
                      metadata: Dict = None) -> Tuple[int, str]:
    """
    Import a single PDF file.
    
    Args:
        pdf_path: Path to PDF file
        db: Database connection
        metadata: Optional metadata override
    
    Returns:
        tuple: (questions_imported, status_message)
    """
    # Parse filename for metadata
    if metadata is None:
        metadata = parse_filename(pdf_path)
    
    # Check required fields
    if not metadata['grade']:
        return 0, f"Could not determine grade for {pdf_path}"
    if not metadata['subject']:
        return 0, f"Could not determine subject for {pdf_path}"
    
    # Import from PDF
    try:
        count = import_from_pdf(
            pdf_path=pdf_path,
            grade=metadata['grade'],
            subject=metadata['subject'],
            unit_number=metadata['unit_number'],
            lesson_id=metadata['lesson_id'],
            db=db,
            quiz_type=metadata['quiz_type'],
            difficulty=metadata['difficulty']
        )
        
        if count > 0:
            return count, f"Successfully imported {count} questions"
        else:
            return 0, "No questions extracted from PDF"
            
    except Exception as e:
        return 0, f"Error: {str(e)}"


def batch_import(directory: str = None, verbose: bool = True):
    """
    Batch import all PDFs from a directory.
    
    Args:
        directory: Directory containing PDFs (default: downloads/)
        verbose: Print detailed output
    
    Returns:
        dict: Import statistics
    """
    if directory is None:
        directory = DOWNLOADS_DIR
    
    # Create logs directory
    if not os.path.exists(LOGS_DIR):
        os.makedirs(LOGS_DIR)
    
    # Find all PDFs
    pdfs = find_pdfs(directory)
    
    if not pdfs:
        print(f"No PDF files found in {directory}")
        print("\nPlease download PDFs first:")
        print("  python download_ministry_pdfs.py --manual")
        return {'total': 0, 'imported': 0, 'failed': 0}
    
    print(f"\nFound {len(pdfs)} PDF files")
    print("="*60)
    
    # Connect to database
    db = QuizzesDatabase()
    db.connect()
    
    # Import each PDF
    stats = {
        'total': len(pdfs),
        'imported': 0,
        'failed': 0,
        'total_questions': 0,
        'results': []
    }
    
    for i, pdf_path in enumerate(pdfs, 1):
        filename = os.path.basename(pdf_path)
        print(f"\n[{i}/{len(pdfs)}] Processing: {filename}")
        
        count, message = import_single_pdf(pdf_path, db)
        
        result = {
            'file': filename,
            'questions': count,
            'message': message
        }
        stats['results'].append(result)
        
        if count > 0:
            stats['imported'] += 1
            stats['total_questions'] += count
            print(f"  ✓ {message}")
        else:
            stats['failed'] += 1
            print(f"  ✗ {message}")
    
    db.close()
    
    # Print summary
    print("\n" + "="*60)
    print("  IMPORT SUMMARY")
    print("="*60)
    print(f"  Total PDFs: {stats['total']}")
    print(f"  Successfully imported: {stats['imported']}")
    print(f"  Failed: {stats['failed']}")
    print(f"  Total questions: {stats['total_questions']}")
    print("="*60)
    
    return stats


def interactive_import():
    """
    Interactive mode for importing PDFs.
    Allows user to specify metadata manually.
    """
    print("\n" + "="*60)
    print("  INTERACTIVE PDF IMPORT")
    print("="*60)
    
    # Get PDF path
    pdf_path = input("\nEnter PDF file path: ").strip()
    if not os.path.exists(pdf_path):
        print("File not found!")
        return
    
    # Get metadata
    print("\nSelect Grade:")
    print("  1. Grade 10")
    print("  2. Grade 11")
    print("  3. Grade 12")
    grade_choice = input("Choice (1-3): ").strip()
    grades = {'1': 'grade-10', '2': 'grade-11', '3': 'grade-12'}
    grade = grades.get(grade_choice, 'grade-10')
    
    print("\nSelect Subject:")
    print("  1. Math  2. Physics  3. Chemistry  4. Biology")
    print("  5. Arabic  6. English  7. French")
    subject_choice = input("Choice (1-7): ").strip()
    subjects = {
        '1': 'math', '2': 'physics', '3': 'chemistry', '4': 'biology',
        '5': 'arabic', '6': 'english', '7': 'french'
    }
    subject = subjects.get(subject_choice, 'math')
    
    unit_number = int(input("\nUnit number (default 1): ").strip() or "1")
    lesson_id = int(input("Lesson ID (default 1): ").strip() or "1")
    
    print("\nQuiz Type:")
    print("  1. Daily  2. Unit Test  3. Final Model  4. Previous Year")
    type_choice = input("Choice (1-4, default 2): ").strip() or "2"
    types = {'1': 'daily', '2': 'unit_test', '3': 'final_model', '4': 'previous_year'}
    quiz_type = types.get(type_choice, 'unit_test')
    
    print("\nDifficulty:")
    print("  1. Easy  2. Medium  3. Hard")
    diff_choice = input("Choice (1-3, default 2): ").strip() or "2"
    diffs = {'1': 'easy', '2': 'medium', '3': 'hard'}
    difficulty = diffs.get(diff_choice, 'medium')
    
    # Import
    metadata = {
        'grade': grade,
        'subject': subject,
        'unit_number': unit_number,
        'lesson_id': lesson_id,
        'quiz_type': quiz_type,
        'difficulty': difficulty
    }
    
    db = QuizzesDatabase()
    db.connect()
    count, message = import_single_pdf(pdf_path, db, metadata)
    db.close()
    
    print(f"\nResult: {message}")


def main():
    """Main function."""
    parser = argparse.ArgumentParser(
        description='Batch import quiz questions from PDF files'
    )
    parser.add_argument('--dir', '-d', help='Directory containing PDFs')
    parser.add_argument('--file', '-f', help='Import single PDF file')
    parser.add_argument('--interactive', '-i', action='store_true', 
                       help='Interactive mode')
    parser.add_argument('--verbose', '-v', action='store_true',
                       help='Verbose output')
    
    args = parser.parse_args()
    
    print("\n" + "="*60)
    print("  BATCH PDF IMPORTER FOR QUIZZES")
    print("="*60)
    
    if args.interactive:
        interactive_import()
    elif args.file:
        # Single file import
        db = QuizzesDatabase()
        db.connect()
        count, message = import_single_pdf(args.file, db)
        db.close()
        print(f"\n{message}")
    else:
        # Batch import
        batch_import(args.dir or DOWNLOADS_DIR, args.verbose)


if __name__ == "__main__":
    main()
