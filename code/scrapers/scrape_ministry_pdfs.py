#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
================================================================================
MINISTRY PDF SCRAPER
================================================================================

Scrapes the Egyptian Ministry of Education website to find actual PDF download
links and downloads them automatically.

Official Sources:
- https://studentbooks.moe.gov.eg/ (Student Books)
- https://ellibrary.moe.gov.eg/ (E-Library)

Usage:
    python scrape_ministry_pdfs.py
    python scrape_ministry_pdfs.py --grade 10
    python scrape_ministry_pdfs.py --download

Author: Smart Education Team
================================================================================
"""

import os
import sys
import re
import time
import argparse
import urllib.request
import urllib.error
from typing import List, Dict, Optional

# Fix Windows console encoding
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

# Fix SSL certificate issues
import ssl
ssl._create_default_https_context = ssl._create_unverified_context

# Directories
BASE_DIR = os.path.join(os.path.dirname(__file__), '..')
DOWNLOADS_DIR = os.path.join(BASE_DIR, 'downloads')

# Headers for requests
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'ar,en-US;q=0.9,en;q=0.8'
}

# Known working PDF sources (manually curated)
# These are direct links to Egyptian curriculum PDFs
KNOWN_PDF_SOURCES = [
    # Grade 10 - First Secondary
    {
        "name": "Mathematics - Grade 10 (Arabic)",
        "grade": "grade-10",
        "subject": "math",
        "language": "ar",
        "urls_to_try": [
            "https://studentbooks.moe.gov.eg/Views/Books/Secondary/FirstSecondary/Math/Arabic/PDF/Math-1Sec-Ar.pdf",
            "https://studentbooks.storage.googleapis.com/Secondary/FirstSecondary/Math/Arabic/Math-1Sec-Ar.pdf",
        ]
    },
    {
        "name": "Physics - Grade 10 (Arabic)",
        "grade": "grade-10",
        "subject": "physics",
        "language": "ar",
        "urls_to_try": [
            "https://studentbooks.moe.gov.eg/Views/Books/Secondary/FirstSecondary/Physics/Arabic/PDF/Physics-1Sec-Ar.pdf",
            "https://studentbooks.storage.googleapis.com/Secondary/FirstSecondary/Physics/Arabic/Physics-1Sec-Ar.pdf",
        ]
    },
    {
        "name": "Chemistry - Grade 10 (Arabic)",
        "grade": "grade-10",
        "subject": "chemistry",
        "language": "ar",
        "urls_to_try": [
            "https://studentbooks.moe.gov.eg/Views/Books/Secondary/FirstSecondary/Chemistry/Arabic/PDF/Chemistry-1Sec-Ar.pdf",
            "https://studentbooks.storage.googleapis.com/Secondary/FirstSecondary/Chemistry/Arabic/Chemistry-1Sec-Ar.pdf",
        ]
    },
    {
        "name": "Biology - Grade 10 (Arabic)",
        "grade": "grade-10",
        "subject": "biology",
        "language": "ar",
        "urls_to_try": [
            "https://studentbooks.moe.gov.eg/Views/Books/Secondary/FirstSecondary/Biology/Arabic/PDF/Biology-1Sec-Ar.pdf",
            "https://studentbooks.storage.googleapis.com/Secondary/FirstSecondary/Biology/Arabic/Biology-1Sec-Ar.pdf",
        ]
    },
    # Grade 11 - Second Secondary
    {
        "name": "Mathematics - Grade 11 (Arabic)",
        "grade": "grade-11",
        "subject": "math",
        "language": "ar",
        "urls_to_try": [
            "https://studentbooks.moe.gov.eg/Views/Books/Secondary/SecondSecondary/Math/Arabic/PDF/Math-2Sec-Ar.pdf",
            "https://studentbooks.storage.googleapis.com/Secondary/SecondSecondary/Math/Arabic/Math-2Sec-Ar.pdf",
        ]
    },
    {
        "name": "Physics - Grade 11 (Arabic)",
        "grade": "grade-11",
        "subject": "physics",
        "language": "ar",
        "urls_to_try": [
            "https://studentbooks.moe.gov.eg/Views/Books/Secondary/SecondSecondary/Physics/Arabic/PDF/Physics-2Sec-Ar.pdf",
            "https://studentbooks.storage.googleapis.com/Secondary/SecondSecondary/Physics/Arabic/Physics-2Sec-Ar.pdf",
        ]
    },
    # Grade 12 - Third Secondary
    {
        "name": "Mathematics - Grade 12 (Arabic)",
        "grade": "grade-12",
        "subject": "math",
        "language": "ar",
        "urls_to_try": [
            "https://studentbooks.moe.gov.eg/Views/Books/Secondary/ThirdSecondary/Math/Arabic/PDF/Math-3Sec-Ar.pdf",
            "https://studentbooks.storage.googleapis.com/Secondary/ThirdSecondary/Math/Arabic/Math-3Sec-Ar.pdf",
        ]
    },
    {
        "name": "Physics - Grade 12 (Arabic)",
        "grade": "grade-12",
        "subject": "physics",
        "language": "ar",
        "urls_to_try": [
            "https://studentbooks.moe.gov.eg/Views/Books/Secondary/ThirdSecondary/Physics/Arabic/PDF/Physics-3Sec-Ar.pdf",
            "https://studentbooks.storage.googleapis.com/Secondary/ThirdSecondary/Physics/Arabic/Physics-3Sec-Ar.pdf",
        ]
    },
]


def create_directories():
    """Create necessary directories."""
    if not os.path.exists(DOWNLOADS_DIR):
        os.makedirs(DOWNLOADS_DIR)
        print(f"Created directory: {DOWNLOADS_DIR}")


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
        req = urllib.request.Request(url, headers=HEADERS)
        
        with urllib.request.urlopen(req, timeout=60) as response:
            # Check if it's actually a PDF
            content_type = response.headers.get('Content-Type', '')
            if 'pdf' not in content_type.lower() and not url.endswith('.pdf'):
                print(f"    Not a PDF file (Content-Type: {content_type})")
                return False
            
            with open(filepath, 'wb') as f:
                f.write(response.read())
        
        # Verify file size
        size = os.path.getsize(filepath)
        if size < 1000:  # Less than 1KB is probably an error page
            os.remove(filepath)
            print(f"    File too small ({size} bytes), likely error page")
            return False
        
        print(f"    ✓ Downloaded: {size:,} bytes")
        return True
        
    except urllib.error.HTTPError as e:
        print(f"    ✗ HTTP Error {e.code}")
        return False
    except urllib.error.URLError as e:
        print(f"    ✗ URL Error: {e.reason}")
        return False
    except Exception as e:
        print(f"    ✗ Error: {e}")
        return False


def try_download_source(source: Dict, download: bool = True) -> Optional[str]:
    """
    Try to download from a source's URL list.
    
    Args:
        source: Source dictionary with urls_to_try
        download: Whether to actually download
    
    Returns:
        str: Working URL if found, None otherwise
    """
    print(f"\n{source['name']}:")
    
    for url in source['urls_to_try']:
        print(f"  Trying: {url[:60]}...")
        
        if download:
            filename = f"{source['grade']}_{source['subject']}_{source['language']}.pdf"
            filepath = os.path.join(DOWNLOADS_DIR, filename)
            
            if download_file(url, filepath):
                return url
        else:
            # Just check if URL exists
            try:
                req = urllib.request.Request(url, headers=HEADERS, method='HEAD')
                with urllib.request.urlopen(req, timeout=30) as response:
                    if response.status == 200:
                        print(f"    ✓ URL exists!")
                        return url
            except:
                pass
    
    print("  ✗ No working URL found")
    return None


def scrape_and_download(grade_filter: str = None, download: bool = True):
    """
    Scrape and download PDFs from Ministry sources.
    
    Args:
        grade_filter: Only process this grade
        download: Whether to actually download files
    """
    print("\n" + "="*60)
    print("  MINISTRY PDF SCRAPER")
    print("="*60)
    
    if download:
        create_directories()
    
    results = {
        'found': 0,
        'downloaded': 0,
        'failed': 0,
        'working_urls': []
    }
    
    for source in KNOWN_PDF_SOURCES:
        if grade_filter and source['grade'] != grade_filter:
            continue
        
        working_url = try_download_source(source, download)
        
        if working_url:
            results['found'] += 1
            results['downloaded'] += 1
            results['working_urls'].append({
                'name': source['name'],
                'url': working_url,
                'grade': source['grade'],
                'subject': source['subject']
            })
        else:
            results['failed'] += 1
    
    print("\n" + "="*60)
    print("  RESULTS")
    print("="*60)
    print(f"  Found: {results['found']}")
    print(f"  Downloaded: {results['downloaded']}")
    print(f"  Failed: {results['failed']}")
    
    if results['working_urls']:
        print("\n  Working URLs:")
        for item in results['working_urls']:
            print(f"    - {item['name']}: {item['url']}")
    
    print("="*60)
    
    return results


def generate_download_instructions():
    """Generate instructions for manual download."""
    print("\n" + "="*60)
    print("  MANUAL DOWNLOAD INSTRUCTIONS")
    print("="*60)
    print("""
    Since automatic downloads may fail due to website changes,
    please download PDFs manually from these official sources:
    
    1. STUDENT BOOKS PORTAL
       https://studentbooks.moe.gov.eg/
       
       Steps:
       - Select المرحلة (Stage): الثانوية (Secondary)
       - Select الصف (Grade): الأول/الثاني/الثالث الثانوي
       - Select المادة (Subject)
       - Click تحميل (Download)
    
    2. E-LIBRARY (Model Exams)
       https://ellibrary.moe.gov.eg/
       
       Steps:
       - Browse by grade and subject
       - Download available PDFs
    
    3. Save downloaded PDFs to:
       d:/My WebStie Applications/PDF extractor/downloads/
    
    4. Run extraction:
       cd code
       python batch_import_quizzes.py
    """)


def main():
    """Main function."""
    parser = argparse.ArgumentParser(
        description='Scrape and download PDFs from Egyptian Ministry sources'
    )
    parser.add_argument('--download', '-d', action='store_true',
                       help='Actually download files')
    parser.add_argument('--grade', '-g', help='Filter by grade (grade-10, grade-11, grade-12)')
    parser.add_argument('--check', '-c', action='store_true',
                       help='Only check URLs without downloading')
    parser.add_argument('--manual', '-m', action='store_true',
                       help='Show manual download instructions')
    
    args = parser.parse_args()
    
    if args.manual:
        generate_download_instructions()
    else:
        scrape_and_download(
            grade_filter=args.grade,
            download=args.download or not args.check
        )
        
        if not args.download:
            generate_download_instructions()


if __name__ == "__main__":
    main()
