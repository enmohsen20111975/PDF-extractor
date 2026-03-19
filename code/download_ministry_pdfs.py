#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
================================================================================
EGYPTIAN MINISTRY PDF DOWNLOADER
================================================================================

Downloads PDF files from official Egyptian Ministry of Education sources:
- https://ellibrary.moe.gov.eg/sec3guideforms/
- https://moe.gov.eg/ar/prep3/
- https://studentbooks.moe.gov.eg/

Usage:
    python download_ministry_pdfs.py --grade 10 --subject math
    python download_ministry_pdfs.py --all
    python download_ministry_pdfs.py --list

Author: Smart Education Team
================================================================================
"""

import os
import sys
import argparse
import urllib.request
import urllib.error
from typing import List, Dict

# Fix Windows console encoding
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

# Download directory
DOWNLOAD_DIR = os.path.join(os.path.dirname(__file__), '..', 'downloads')

# Official Ministry Sources
MINISTRY_SOURCES = {
    "grade-10": {
        "math": {
            "ar": {
                "name": "الرياضيات - الصف الأول الثانوي",
                "urls": [
                    "https://studentbooks.moe.gov.eg/books/secondary/first-secondary/math-arabic.pdf",
                ]
            },
            "en": {
                "name": "Mathematics - Grade 10 (English)",
                "urls": []
            }
        },
        "physics": {
            "ar": {
                "name": "الفيزياء - الصف الأول الثانوي",
                "urls": []
            }
        },
        "chemistry": {
            "ar": {
                "name": "الكيمياء - الصف الأول الثانوي",
                "urls": []
            }
        },
        "biology": {
            "ar": {
                "name": "الأحياء - الصف الأول الثانوي",
                "urls": []
            }
        },
        "arabic": {
            "ar": {
                "name": "اللغة العربية - الصف الأول الثانوي",
                "urls": []
            }
        },
        "english": {
            "ar": {
                "name": "اللغة الإنجليزية - الصف الأول الثانوي",
                "urls": []
            }
        }
    },
    "grade-11": {
        "math": {
            "ar": {
                "name": "الرياضيات - الصف الثاني الثانوي",
                "urls": []
            }
        },
        "physics": {
            "ar": {
                "name": "الفيزياء - الصف الثاني الثانوي",
                "urls": []
            }
        },
        "chemistry": {
            "ar": {
                "name": "الكيمياء - الصف الثاني الثانوي",
                "urls": []
            }
        },
        "biology": {
            "ar": {
                "name": "الأحياء - الصف الثاني الثانوي",
                "urls": []
            }
        }
    },
    "grade-12": {
        "math": {
            "ar": {
                "name": "الرياضيات - الصف الثالث الثانوي",
                "urls": []
            }
        },
        "physics": {
            "ar": {
                "name": "الفيزياء - الصف الثالث الثانوي",
                "urls": []
            }
        },
        "chemistry": {
            "ar": {
                "name": "الكيمياء - الصف الثالث الثانوي",
                "urls": []
            }
        },
        "biology": {
            "ar": {
                "name": "الأحياء - الصف الثالث الثانوي",
                "urls": []
            }
        }
    }
}

# Model Exam Sources
MODEL_EXAMS = {
    "grade-12": {
        "name": "نماذج امتحانات الثانوية العامة",
        "sources": [
            {
                "name": "مكتبة الوزارة الإلكترونية",
                "url": "https://ellibrary.moe.gov.eg/sec3guideforms/",
                "type": "web_page"
            },
            {
                "name": "بوابة التعليم",
                "url": "https://moe.gov.eg/ar/prep3/",
                "type": "web_page"
            }
        ]
    }
}


def create_download_dir():
    """Create download directory if it doesn't exist."""
    if not os.path.exists(DOWNLOAD_DIR):
        os.makedirs(DOWNLOAD_DIR)
        print(f"Created download directory: {DOWNLOAD_DIR}")


def download_file(url: str, filepath: str) -> bool:
    """
    Download a file from URL.
    
    Args:
        url: File URL
        filepath: Local path to save file
    
    Returns:
        bool: True if successful
    """
    try:
        print(f"Downloading: {url}")
        
        # Add user agent to avoid blocking
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        req = urllib.request.Request(url, headers=headers)
        
        with urllib.request.urlopen(req, timeout=60) as response:
            with open(filepath, 'wb') as f:
                f.write(response.read())
        
        print(f"Saved: {filepath}")
        return True
        
    except urllib.error.HTTPError as e:
        print(f"HTTP Error {e.code}: {url}")
        return False
    except urllib.error.URLError as e:
        print(f"URL Error: {e.reason}")
        return False
    except Exception as e:
        print(f"Error: {e}")
        return False


def list_available_books():
    """List all available books."""
    print("\n" + "="*60)
    print("  AVAILABLE BOOKS")
    print("="*60)
    
    for grade, subjects in MINISTRY_SOURCES.items():
        print(f"\n{grade.upper()}:")
        for subject, languages in subjects.items():
            for lang, info in languages.items():
                status = "✓ URLs available" if info['urls'] else "○ Manual download needed"
                print(f"  - {subject} ({lang}): {info['name']} [{status}]")


def download_grade_subject(grade: str, subject: str):
    """
    Download PDFs for a specific grade and subject.
    
    Args:
        grade: Grade level (grade-10, grade-11, grade-12)
        subject: Subject name (math, physics, etc.)
    """
    create_download_dir()
    
    if grade not in MINISTRY_SOURCES:
        print(f"Grade '{grade}' not found. Available: {list(MINISTRY_SOURCES.keys())}")
        return
    
    if subject not in MINISTRY_SOURCES[grade]:
        print(f"Subject '{subject}' not found for {grade}")
        return
    
    info = MINISTRY_SOURCES[grade][subject]
    print(f"\nDownloading: {info}")
    
    for lang, data in info.items():
        if data['urls']:
            for i, url in enumerate(data['urls'], 1):
                filename = f"{grade}_{subject}_{lang}_{i}.pdf"
                filepath = os.path.join(DOWNLOAD_DIR, filename)
                download_file(url, filepath)
        else:
            print(f"\nNo direct URLs for {data['name']}")
            print("Please download manually from:")
            print("  - https://studentbooks.moe.gov.eg/")
            print("  - https://ellibrary.moe.gov.eg/")


def download_all():
    """Download all available PDFs."""
    create_download_dir()
    
    print("\n" + "="*60)
    print("  DOWNLOADING ALL AVAILABLE PDFs")
    print("="*60)
    
    downloaded = 0
    failed = 0
    
    for grade, subjects in MINISTRY_SOURCES.items():
        for subject, languages in subjects.items():
            for lang, data in languages.items():
                if data['urls']:
                    for i, url in enumerate(data['urls'], 1):
                        filename = f"{grade}_{subject}_{lang}_{i}.pdf"
                        filepath = os.path.join(DOWNLOAD_DIR, filename)
                        if download_file(url, filepath):
                            downloaded += 1
                        else:
                            failed += 1
    
    print("\n" + "="*60)
    print(f"  Downloaded: {downloaded} files")
    print(f"  Failed: {failed} files")
    print("="*60)


def show_manual_download_instructions():
    """Show instructions for manual download."""
    print("\n" + "="*60)
    print("  MANUAL DOWNLOAD INSTRUCTIONS")
    print("="*60)
    
    print("""
    Since many Ministry PDFs require web browsing, follow these steps:
    
    1. STUDENT BOOKS (https://studentbooks.moe.gov.eg/)
       - Visit the website
       - Select your grade level
       - Click on the subject
       - Download the PDF
       - Save to: downloads/
    
    2. E-LIBRARY (https://ellibrary.moe.gov.eg/sec3guideforms/)
       - Contains model exams and guides
       - Browse by subject
       - Download PDF files
    
    3. MINISTRY PORTAL (https://moe.gov.eg/ar/prep3/)
       - Official announcements
       - Exam schedules
       - Model answers
    
    After downloading, run:
        python batch_import_pdfs.py
    """)


def main():
    """Main function."""
    parser = argparse.ArgumentParser(
        description='Download PDFs from Egyptian Ministry of Education'
    )
    parser.add_argument('--grade', '-g', help='Grade level (grade-10, grade-11, grade-12)')
    parser.add_argument('--subject', '-s', help='Subject (math, physics, chemistry, etc.)')
    parser.add_argument('--all', '-a', action='store_true', help='Download all available')
    parser.add_argument('--list', '-l', action='store_true', help='List available books')
    parser.add_argument('--manual', '-m', action='store_true', help='Show manual download instructions')
    
    args = parser.parse_args()
    
    print("\n" + "="*60)
    print("  EGYPTIAN MINISTRY PDF DOWNLOADER")
    print("="*60)
    
    if args.list:
        list_available_books()
    elif args.manual:
        show_manual_download_instructions()
    elif args.all:
        download_all()
    elif args.grade and args.subject:
        download_grade_subject(args.grade, args.subject)
    else:
        # Default: show list and instructions
        list_available_books()
        show_manual_download_instructions()


if __name__ == "__main__":
    main()
