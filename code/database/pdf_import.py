"""
PDF Import Module
=================

Handles importing quiz questions from PDF files.
Uses PyMuPDF for text extraction and EasyOCR as fallback.

Functions:
    import_from_pdf: Main import function
    parse_questions_from_text: Parse text to extract questions
    ocr_fallback: Use OCR when text extraction fails

Author: Smart Education Team
"""

import os
import re
from typing import List, Dict

from .connection import QuizzesDatabase


def import_from_pdf(pdf_path: str, grade: str, subject: str, 
                    unit_number: int, lesson_id: int,
                    db: QuizzesDatabase = None,
                    quiz_title: str = None,
                    quiz_type: str = "unit_test",
                    difficulty: str = "medium") -> int:
    """
    Import quiz questions from a PDF file.
    
    Uses PyMuPDF (fitz) to extract text and attempts to parse
    questions, options, and answers automatically.
    
    Args:
        pdf_path: Path to the PDF file
        grade: Grade level (grade-10, grade-11, grade-12)
        subject: Subject (math, physics, chemistry...)
        unit_number: Unit number
        lesson_id: Lesson ID to link to main database
        db: Database instance (creates new one if None)
        quiz_title: Custom quiz title (auto-generated if None)
        quiz_type: Type of quiz (default: unit_test)
        difficulty: Difficulty level (default: medium)
    
    Returns:
        int: Number of questions imported (0 if failed)
    
    Example:
        count = import_from_pdf(
            'exam.pdf', 
            'grade-10', 
            'math', 
            1, 
            1
        )
        print(f"Imported {count} questions")
    """
    # Check if PyMuPDF is available
    try:
        import fitz  # PyMuPDF
    except ImportError:
        print("Error: PyMuPDF not installed.")
        print("Run: pip install PyMuPDF")
        return 0
    
    # Create database connection if not provided
    close_after = False
    if db is None:
        db = QuizzesDatabase()
        db.connect()
        close_after = True
    
    # Extract text from PDF
    try:
        print(f"Reading PDF: {pdf_path}")
        doc = fitz.open(pdf_path)
        full_text = ""
        
        for page_num, page in enumerate(doc, 1):
            text = page.get_text()
            full_text += f"\n--- Page {page_num} ---\n{text}"
        
        doc.close()
        print(f"Extracted text from {page_num} pages")
        
    except Exception as e:
        print(f"Error reading PDF: {e}")
        if close_after:
            db.close()
        return 0
    
    # Parse questions using regex patterns
    questions = parse_questions_from_text(full_text)
    
    # If no questions found, try OCR
    if not questions:
        print("No questions found with text extraction. Trying OCR...")
        questions = ocr_fallback(pdf_path, full_text)
    
    # If still no questions, return
    if not questions:
        print("No questions could be extracted from the PDF.")
        print("Please check the PDF format or enter questions manually.")
        if close_after:
            db.close()
        return 0
    
    # Create quiz title if not provided
    if quiz_title is None:
        quiz_title = f"Quiz - {subject.title()} Unit {unit_number}"
    
    # Create quiz
    quiz_id = db.insert_quiz(
        title=quiz_title,
        grade=grade,
        subject=subject,
        unit_number=unit_number,
        lesson_id=lesson_id,
        quiz_type=quiz_type,
        difficulty=difficulty,
        number_of_questions=len(questions)
    )
    print(f"Created quiz: {quiz_title} (ID: {quiz_id})")
    
    # Insert questions and options
    for i, q in enumerate(questions, 1):
        question_id = db.insert_question(
            quiz_id=quiz_id,
            question_text=q['text'],
            question_type=q['type'],
            correct_answer=q.get('correct', ''),
            explanation=q.get('explanation', ''),
            order_num=i
        )
        
        # Insert options for multiple choice
        if q['type'] == 'multiple_choice' and 'options' in q:
            for opt_text, is_correct in q['options']:
                db.insert_option(question_id, opt_text, is_correct)
    
    print(f"Successfully imported {len(questions)} questions")
    
    if close_after:
        db.close()
    
    return len(questions)


def parse_questions_from_text(text: str) -> List[Dict]:
    """
    Parse questions from extracted text.
    
    Looks for common patterns like:
    - Numbered questions (1., 2., etc.)
    - Multiple choice options (a., b., c., d. or (أ), (ب), etc.)
    
    Args:
        text: Full text extracted from PDF
    
    Returns:
        list: List of question dictionaries
    """
    questions = []
    
    # Pattern for numbered questions (supports Arabic and English)
    # Matches: 1. Question text, 2) Question text, etc.
    question_patterns = [
        r'(?:^|\n)\s*(\d+)[\.。\)\)]\s*(.+?)(?=(?:\n\s*\d+[\.。\)\)])|$)',  # English
        r'(?:^|\n)\s*(\d+)\s*[-–]\s*(.+?)(?=(?:\n\s*\d+\s*[-–])|$)',        # With dash
    ]
    
    # Pattern for options
    # Matches: a. Option, b. Option, etc.
    option_patterns = [
        # English options: a), b), c), d) or a., b., c., d.
        r'([a-dA-D])[\.\)]\s*(.+?)(?=\s*[a-dA-D][\.\)]|$)',
        # Arabic options: أ)، ب)، ج)، د) or أ., ب., etc.
        r'([أبجد])[\.\)]\s*(.+?)(?=\s*[أبجد][\.\)]|$)',
        # Numbered options: 1), 2), 3), 4)
        r'(\d)[\.\)]\s*(.+?)(?=\s*\d[\.\)]|$)',
    ]
    
    # Try each question pattern
    for q_pattern in question_patterns:
        matches = re.findall(q_pattern, text, re.DOTALL | re.MULTILINE)
        
        if matches:
            for num, q_text in matches:
                q_text = q_text.strip()
                
                # Skip very short matches (likely false positives)
                if len(q_text) < 10:
                    continue
                
                # Look for options in the question text
                options = []
                for opt_pattern in option_patterns:
                    opt_matches = re.findall(opt_pattern, q_text, re.DOTALL)
                    if opt_matches and len(opt_matches) >= 2:
                        # Found options
                        for opt_label, opt_text in opt_matches[:4]:  # Max 4 options
                            opt_text = opt_text.strip()
                            if opt_text and len(opt_text) > 0:
                                options.append((opt_text[:200], False))  # Limit text length
                        break
                
                # Determine question type
                if options:
                    q_type = 'multiple_choice'
                    # Clean question text - remove options
                    for opt_pattern in option_patterns:
                        q_text = re.sub(opt_pattern, '', q_text, flags=re.DOTALL)
                    q_text = q_text.strip()
                elif any(kw in q_text.lower() for kw in ['صح أو خطأ', 'true or false', 'صح/خطأ']):
                    q_type = 'true_false'
                    options = [("صح", False), ("خطأ", False)]
                else:
                    q_type = 'essay'
                
                # Limit question text length
                q_text = q_text[:1000]
                
                # Only add if we have meaningful text
                if q_text:
                    questions.append({
                        'text': q_text,
                        'type': q_type,
                        'options': options if options else None,
                        'correct': '',
                        'explanation': ''
                    })
            
            # If we found questions, stop trying other patterns
            if questions:
                break
    
    return questions


def ocr_fallback(pdf_path: str, original_text: str) -> List[Dict]:
    """
    Fallback to OCR if text extraction fails.
    
    Uses EasyOCR for Arabic and English text recognition.
    
    Args:
        pdf_path: Path to the PDF file
        original_text: Text extracted by PyMuPDF (for comparison)
    
    Returns:
        list: List of question dictionaries
    """
    try:
        import easyocr
        import fitz
        
        print("Initializing OCR (this may take a moment)...")
        print("Downloading language models if needed...")
        
        # Initialize reader for Arabic and English
        reader = easyocr.Reader(['ar', 'en'], gpu=False)
        
        # Open PDF
        doc = fitz.open(pdf_path)
        ocr_text = ""
        
        print(f"Processing {len(doc)} pages with OCR...")
        
        for page_num, page in enumerate(doc, 1):
            print(f"  Processing page {page_num}...")
            
            # Convert page to image with higher resolution for better OCR
            zoom = 2  # 2x zoom
            mat = fitz.Matrix(zoom, zoom)
            pix = page.get_pixmap(matrix=mat)
            
            # Save as temporary image
            img_path = f"_temp_ocr_page_{page_num}.png"
            pix.save(img_path)
            
            # Run OCR
            results = reader.readtext(img_path)
            
            for detection in results:
                ocr_text += detection[1] + "\n"
            
            # Clean up temp file
            try:
                os.remove(img_path)
            except:
                pass
        
        doc.close()
        print("OCR processing complete")
        
        # Parse OCR results
        return parse_questions_from_text(ocr_text)
        
    except ImportError:
        print("EasyOCR not installed.")
        print("For OCR support, run: pip install easyocr")
        print("Note: EasyOCR requires PyTorch and may be large to download.")
        return []
        
    except Exception as e:
        print(f"OCR failed: {e}")
        return []


def extract_questions_simple(pdf_path: str) -> List[str]:
    """
    Simple function to just extract text blocks that look like questions.
    
    Useful for quick testing or manual review.
    
    Args:
        pdf_path: Path to PDF file
    
    Returns:
        list: List of text blocks that might be questions
    """
    try:
        import fitz
    except ImportError:
        print("PyMuPDF required: pip install PyMuPDF")
        return []
    
    doc = fitz.open(pdf_path)
    potential_questions = []
    
    for page in doc:
        text = page.get_text()
        lines = text.split('\n')
        
        for line in lines:
            line = line.strip()
            # Look for lines starting with numbers
            if re.match(r'^\d+[\.\)]\s', line):
                potential_questions.append(line)
    
    doc.close()
    return potential_questions
