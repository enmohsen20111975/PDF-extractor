#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PDF Extractor - Multi-method PDF text extraction
=================================================
Supports multiple extraction methods for best results:
1. PyMuPDF (fitz) - Fast and accurate
2. pdfplumber - Good for tables
3. unstructured - Advanced layout detection
4. pypdf - Fallback option

Features:
- Text extraction with layout preservation
- Table detection and extraction
- Image description placeholders
- Arabic text support
- Chunked processing for large files
"""

import os
import sys
import re
import json
from pathlib import Path
from typing import List, Dict, Optional, Tuple, Any
from dataclasses import dataclass

# Fix Windows console encoding
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

# Import extraction libraries with fallbacks
try:
    import fitz  # PyMuPDF
    PYMUPDF_AVAILABLE = True
except ImportError:
    PYMUPDF_AVAILABLE = False
    print("Warning: PyMuPDF not installed. Run: pip install pymupdf")

try:
    import pdfplumber
    PDFPLUMBER_AVAILABLE = True
except ImportError:
    PDFPLUMBER_AVAILABLE = False
    print("Warning: pdfplumber not installed. Run: pip install pdfplumber")

try:
    from pypdf import PdfReader
    PYPDF_AVAILABLE = True
except ImportError:
    PYPDF_AVAILABLE = False
    print("Warning: pypdf not installed. Run: pip install pypdf")

try:
    from unstructured.partition.pdf import partition_pdf
    UNSTRUCTURED_AVAILABLE = True
except ImportError:
    UNSTRUCTURED_AVAILABLE = False
    print("Note: unstructured not installed. For advanced extraction: pip install unstructured[pdf]")


@dataclass
class ExtractedContent:
    """Container for extracted PDF content"""
    text: str
    tables: List[List[List[str]]]
    images: List[Dict[str, Any]]
    metadata: Dict[str, Any]
    pages: int
    extraction_method: str


class PDFExtractor:
    """
    Multi-method PDF extractor with automatic fallback
    """
    
    def __init__(self, preferred_method: str = "auto"):
        """
        Initialize PDF extractor
        
        Args:
            preferred_method: "auto", "pymupdf", "pdfplumber", "unstructured", "pypdf"
        """
        self.preferred_method = preferred_method
        self._check_available_methods()
    
    def _check_available_methods(self):
        """Check which extraction methods are available"""
        self.available_methods = []
        
        if PYMUPDF_AVAILABLE:
            self.available_methods.append("pymupdf")
        if PDFPLUMBER_AVAILABLE:
            self.available_methods.append("pdfplumber")
        if UNSTRUCTURED_AVAILABLE:
            self.available_methods.append("unstructured")
        if PYPDF_AVAILABLE:
            self.available_methods.append("pypdf")
        
        if not self.available_methods:
            raise RuntimeError(
                "No PDF extraction library available! "
                "Install at least one: pip install pymupdf"
            )
    
    def extract(
        self,
        pdf_path: str,
        method: str = None,
        extract_tables: bool = True,
        extract_images: bool = False,
        chunk_size: int = 0  # 0 = no chunking
    ) -> str:
        """
        Extract text content from PDF file
        
        Args:
            pdf_path: Path to PDF file
            method: Extraction method (uses preferred if None)
            extract_tables: Whether to extract tables
            extract_images: Whether to include image placeholders
            chunk_size: If > 0, split into chunks of this many pages
            
        Returns:
            Extracted text content as string
        """
        path = Path(pdf_path)
        
        if not path.exists():
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")
        
        # Determine method
        if method is None:
            method = self.preferred_method
        
        if method == "auto":
            method = self._select_best_method()
        
        # Extract using selected method
        if method == "pymupdf":
            content = self._extract_pymupdf(path, extract_tables, extract_images)
        elif method == "pdfplumber":
            content = self._extract_pdfplumber(path, extract_tables, extract_images)
        elif method == "unstructured":
            content = self._extract_unstructured(path)
        elif method == "pypdf":
            content = self._extract_pypdf(path)
        else:
            raise ValueError(f"Unknown extraction method: {method}")
        
        # Format output
        output = self._format_content(content)
        
        return output
    
    def _select_best_method(self) -> str:
        """Select the best available extraction method"""
        # Priority order
        priority = ["pymupdf", "pdfplumber", "unstructured", "pypdf"]
        
        for method in priority:
            if method in self.available_methods:
                return method
        
        return self.available_methods[0]
    
    def _extract_pymupdf(
        self,
        path: Path,
        extract_tables: bool,
        extract_images: bool
    ) -> ExtractedContent:
        """Extract using PyMuPDF (fitz)"""
        doc = fitz.open(path)
        
        all_text = []
        all_tables = []
        all_images = []
        metadata = {
            "title": doc.metadata.get("title", ""),
            "author": doc.metadata.get("author", ""),
            "subject": doc.metadata.get("subject", ""),
        }
        
        for page_num, page in enumerate(doc):
            # Extract text with layout
            text = page.get_text("text")
            
            # Add page marker
            all_text.append(f"\n--- Page {page_num + 1} ---\n")
            all_text.append(text)
            
            # Extract tables if requested
            if extract_tables:
                tables = page.find_tables()
                for table in tables:
                    table_data = table.extract()
                    all_tables.append(table_data)
                    # Add table to text
                    all_text.append("\n[Table]:")
                    for row in table_data:
                        all_text.append(" | ".join(str(cell) for cell in row))
            
            # Extract images if requested
            if extract_images:
                images = page.get_images()
                for img_idx, img in enumerate(images):
                    all_images.append({
                        "page": page_num + 1,
                        "index": img_idx,
                        "xref": img[0]
                    })
                    all_text.append(f"\n[Image {img_idx + 1} on page {page_num + 1}]")
        
        doc.close()
        
        return ExtractedContent(
            text="\n".join(all_text),
            tables=all_tables,
            images=all_images,
            metadata=metadata,
            pages=len(doc) if hasattr(doc, '__len__') else 0,
            extraction_method="pymupdf"
        )
    
    def _extract_pdfplumber(
        self,
        path: Path,
        extract_tables: bool,
        extract_images: bool
    ) -> ExtractedContent:
        """Extract using pdfplumber"""
        all_text = []
        all_tables = []
        all_images = []
        metadata = {}
        
        with pdfplumber.open(path) as pdf:
            metadata = {
                "title": pdf.metadata.get("Title", ""),
                "author": pdf.metadata.get("Author", ""),
            }
            
            for page_num, page in enumerate(pdf.pages):
                # Extract text
                text = page.extract_text() or ""
                
                all_text.append(f"\n--- Page {page_num + 1} ---\n")
                all_text.append(text)
                
                # Extract tables
                if extract_tables:
                    tables = page.extract_tables()
                    for table in tables:
                        all_tables.append(table)
                        all_text.append("\n[Table]:")
                        for row in table:
                            all_text.append(" | ".join(str(cell or "") for cell in row))
        
        return ExtractedContent(
            text="\n".join(all_text),
            tables=all_tables,
            images=all_images,
            metadata=metadata,
            pages=len(all_text),
            extraction_method="pdfplumber"
        )
    
    def _extract_unstructured(self, path: Path) -> ExtractedContent:
        """Extract using unstructured library"""
        elements = partition_pdf(str(path))
        
        all_text = []
        for element in elements:
            all_text.append(str(element))
        
        return ExtractedContent(
            text="\n".join(all_text),
            tables=[],
            images=[],
            metadata={},
            pages=0,
            extraction_method="unstructured"
        )
    
    def _extract_pypdf(self, path: Path) -> ExtractedContent:
        """Extract using pypdf (fallback)"""
        reader = PdfReader(str(path))
        
        all_text = []
        for page_num, page in enumerate(reader.pages):
            text = page.extract_text() or ""
            all_text.append(f"\n--- Page {page_num + 1} ---\n")
            all_text.append(text)
        
        metadata = {}
        if reader.metadata:
            metadata = {
                "title": reader.metadata.get("/Title", ""),
                "author": reader.metadata.get("/Author", ""),
            }
        
        return ExtractedContent(
            text="\n".join(all_text),
            tables=[],
            images=[],
            metadata=metadata,
            pages=len(reader.pages),
            extraction_method="pypdf"
        )
    
    def _format_content(self, content: ExtractedContent) -> str:
        """Format extracted content into clean text"""
        # Clean up text
        text = content.text
        
        # Remove excessive whitespace
        text = re.sub(r'\n{3,}', '\n\n', text)
        text = re.sub(r' {2,}', ' ', text)
        
        # Add metadata header
        header = f"""=== PDF Content ===
Extraction Method: {content.extraction_method}
Pages: {content.pages}
"""
        if content.metadata.get("title"):
            header += f"Title: {content.metadata['title']}\n"
        if content.metadata.get("author"):
            header += f"Author: {content.metadata['author']}\n"
        
        header += "\n=== Content ===\n"
        
        return header + text
    
    def extract_folder(
        self,
        folder_path: str,
        recursive: bool = True,
        **kwargs
    ) -> Dict[str, str]:
        """
        Extract all PDFs from a folder
        
        Args:
            folder_path: Path to folder containing PDFs
            recursive: Whether to scan subfolders
            **kwargs: Additional arguments for extract()
            
        Returns:
            Dictionary mapping filename to extracted content
        """
        folder = Path(folder_path)
        
        if not folder.exists():
            raise FileNotFoundError(f"Folder not found: {folder_path}")
        
        # Find all PDF files
        if recursive:
            pdf_files = list(folder.rglob("*.pdf"))
        else:
            pdf_files = list(folder.glob("*.pdf"))
        
        results = {}
        
        for pdf_file in pdf_files:
            try:
                content = self.extract(str(pdf_file), **kwargs)
                results[pdf_file.name] = content
            except Exception as e:
                results[pdf_file.name] = f"Error extracting: {str(e)}"
        
        return results
    
    def get_page_count(self, pdf_path: str) -> int:
        """Get the number of pages in a PDF"""
        if PYMUPDF_AVAILABLE:
            doc = fitz.open(pdf_path)
            count = len(doc)
            doc.close()
            return count
        elif PYPDF_AVAILABLE:
            reader = PdfReader(pdf_path)
            return len(reader.pages)
        else:
            return 0


# ============================================================
# Standalone CLI
# ============================================================

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Extract text from PDF files")
    parser.add_argument("input", help="PDF file or folder path")
    parser.add_argument("-o", "--output", help="Output text file")
    parser.add_argument("-m", "--method", default="auto", 
                       choices=["auto", "pymupdf", "pdfplumber", "pypdf"],
                       help="Extraction method")
    parser.add_argument("-r", "--recursive", action="store_true",
                       help="Recursively scan folders")
    
    args = parser.parse_args()
    
    extractor = PDFExtractor()
    
    input_path = Path(args.input)
    
    if input_path.is_file():
        content = extractor.extract(str(input_path), method=args.method)
        
        if args.output:
            with open(args.output, 'w', encoding='utf-8') as f:
                f.write(content)
            print(f"Extracted content saved to: {args.output}")
        else:
            print(content)
    
    elif input_path.is_dir():
        results = extractor.extract_folder(
            str(input_path),
            recursive=args.recursive,
            method=args.method
        )
        
        for filename, content in results.items():
            print(f"\n{'='*50}")
            print(f"File: {filename}")
            print(f"{'='*50}")
            print(content[:500] + "..." if len(content) > 500 else content)
    
    else:
        print(f"Error: {args.input} is not a valid file or folder")
