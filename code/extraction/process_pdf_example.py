"""
Example usage of PDF Vision Processor
Run this script to process PDF books using Ollama Llama 3.2 Vision
"""

import os
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from config import Config, get_course_builder, get_query_api
import json


def process_sample_book():
    """Example: Process a sample PDF book"""
    
    # Initialize the course builder
    builder = get_course_builder()
    
    # Example PDF paths - add your actual PDF files here
    pdf_files = [
        # "path/to/your/book1.pdf",
        # "path/to/your/book2.pdf",
    ]
    
    for pdf_path in pdf_files:
        if os.path.exists(pdf_path):
            book_id = builder.process_book(
                pdf_path=pdf_path,
                book_title=Path(pdf_path).stem.replace("_", " ").title(),
                author="Unknown",  # Could extract from PDF metadata
                subject="Technical",
                batch_size=Config.BATCH_SIZE
            )
            print(f"✓ Processed: {book_id}")
        else:
            print(f"⚠ File not found: {pdf_path}")


def query_example():
    """Example: Query the processed content"""
    
    api = get_query_api()
    
    # Get all books
    books = api.get_all_books()
    print(f"\n📚 Total books processed: {len(books)}")
    
    for book in books:
        print(f"  📖 {book['title']} - {book['total_pages']} pages")
    
    # Search for specific topics
    if books:
        print("\n🔍 Sample search...")
        results = api.search_content("example topic", limit=5)
        print(f"  Found {len(results)} results")
    
    # Get course outline for first book
    if books:
        book_id = books[0]['book_id']
        outline = api.get_course_outline(book_id)
        print(f"\n📋 Course Outline for: {outline.get('title', 'N/A')}")
        print(f"   Modules: {outline.get('total_modules', 0)}")


def main():
    """Main entry point"""
    print("=" * 60)
    print("PDF Vision Processor - Ollama Llama 3.2 Vision")
    print("=" * 60)
    
    # Validate configuration
    if not Config.validate():
        print("⚠️  Configuration validation failed!")
        return
    
    print(f"\n✓ Configuration loaded:")
    print(f"  - Model: {Config.OLLAMA_MODEL}")
    print(f"  - Base URL: {Config.OLLAMA_BASE_URL}")
    print(f"  - Batch size: {Config.BATCH_SIZE}")
    print(f"  - Database: {Config.COURSES_DB}")
    
    # Check if Ollama is running
    try:
        from pdf_vision_processor import OllamaVisionClient
        client = OllamaVisionClient()
        print("\n✓ Ollama connection test...")
        # This would fail if Ollama is not running
    except Exception as e:
        print(f"\n⚠️  Ollama connection issue: {e}")
        print("   Make sure Ollama is running with llama3.2-vision model")
    
    print("\n" + "=" * 60)
    print("Usage examples:")
    print("  1. process_sample_book()  - Process PDF files")
    print("  2. query_example()       - Query processed content")
    print("=" * 60)


if __name__ == "__main__":
    main()
