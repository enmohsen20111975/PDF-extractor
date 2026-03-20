"""
Ultra-Low VRAM PDF Processor
Optimized for 8GB VRAM with aggressive memory settings
"""

import os
import json
import base64
import io
import sqlite3
import hashlib
import time
from pathlib import Path
from typing import List, Dict, Optional, Generator
from dataclasses import dataclass
from datetime import datetime
import fitz
from PIL import Image
import requests


@dataclass
class ProcessedPage:
    page_number: int
    text_content: str
    images: List[Dict]
    summary_short: str
    summary_deep: str
    human_description: str
    key_concepts: List[str]
    quiz_questions: List[Dict]
    chapter_context: str


class UltraLowVRAMClient:
    """Ollama client with ultra-low VRAM settings"""
    
    def __init__(self, model: str = "llama3.2-vision:latest", base_url: str = "http://localhost:11434"):
        self.base_url = base_url
        self.model = model
        self.generate_url = f"{base_url}/api/generate"
        
    def _encode_image(self, image: Image.Image, max_size: int = 512) -> str:
        """Resize and encode image - very small for low VRAM"""
        ratio = max_size / max(image.size)
        if ratio < 1:
            new_size = tuple(int(dim * ratio) for dim in image.size)
            image = image.resize(new_size, Image.Resampling.LANCZOS)
        
        buffer = io.BytesIO()
        image.save(buffer, format="JPEG", quality=60)  # Lower quality
        return base64.b64encode(buffer.getvalue()).decode()
    
    def generate(self, prompt: str, images: Optional[List[Image.Image]] = None, 
                 system_prompt: Optional[str] = None, timeout: int = 180) -> str:
        """Generate with ultra-low VRAM settings"""
        
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.1,
                "num_ctx": 512,       # Very small context
                "num_predict": 256,   # Very short responses
                "num_gpu": 0,         # CPU only if needed
            }
        }
        
        if system_prompt:
            payload["system"] = system_prompt
            
        if images:
            payload["images"] = [self._encode_image(img, max_size=512) for img in images[:1]]  # Only 1 image
        
        try:
            print(f"  [INFO] Sending request to {self.model}...")
            response = requests.post(self.generate_url, json=payload, timeout=timeout)
            response.raise_for_status()
            result = response.json().get("response", "")
            print(f"  [OK] Response received ({len(result)} chars)")
            return result
                
        except requests.exceptions.Timeout:
            print(f"  [WARN] Request timed out after {timeout}s")
            return ""
        except Exception as e:
            print(f"  [ERROR] Ollama API error: {e}")
            return ""
    
    def analyze_image(self, image: Image.Image, context_text: str = "") -> Dict:
        """Analyze a single image with minimal settings"""
        
        system_prompt = """Analyze this image. Return JSON:
{"image_type": "diagram|chart|screenshot|photo|illustration",
 "description": "brief description",
 "key_elements": ["element1"],
 "extracted_text": "any text in image"}"""
        
        prompt = f"Describe: {context_text[:100]}"
        
        response = self.generate(prompt, [image], system_prompt, timeout=120)
        
        try:
            start = response.find('{')
            end = response.rfind('}') + 1
            if start != -1 and end != 0:
                return json.loads(response[start:end])
            return {"description": response, "image_type": "unknown"}
        except:
            return {"description": response, "image_type": "unknown"}


class SimplePDFProcessor:
    """Simple PDF processor with minimal AI calls"""
    
    def __init__(self, ollama_client: UltraLowVRAMClient):
        self.ollama = ollama_client
        self.min_image_size = 80
        
    def extract_pages(self, pdf_path: str) -> Generator[Dict, None, None]:
        """Extract pages from PDF"""
        doc = fitz.open(pdf_path)
        
        for page_num in range(len(doc)):
            page = doc[page_num]
            text = page.get_text()
            
            # Extract images
            images = []
            image_list = page.get_images(full=True)
            
            for img_idx, img in enumerate(image_list):
                try:
                    xref = img[0]
                    base_image = doc.extract_image(xref)
                    image_bytes = base_image["image"]
                    pil_image = Image.open(io.BytesIO(image_bytes))
                    
                    if pil_image.size[0] < self.min_image_size or pil_image.size[1] < self.min_image_size:
                        continue
                    
                    # Analyze with vision - skip for now to save time
                    img_analysis = {
                        "page_num": page_num + 1,
                        "size": pil_image.size,
                        "image_type": "image"
                    }
                    
                    # Store small thumbnail
                    buffered = io.BytesIO()
                    pil_image.thumbnail((400, 400))
                    pil_image.save(buffered, format="JPEG", quality=50)
                    img_analysis["base64_data"] = base64.b64encode(buffered.getvalue()).decode()
                    
                    images.append(img_analysis)
                    
                except Exception as e:
                    pass  # Skip problematic images
            
            yield {
                "page_number": page_num + 1,
                "text": text,
                "images": images
            }
            
        doc.close()


class SimpleContentGenerator:
    """Content generator with minimal AI calls"""
    
    def __init__(self, ollama_client: UltraLowVRAMClient):
        self.ollama = ollama_client
        
    def generate_short_notes(self, text: str) -> str:
        """Generate brief notes"""
        system_prompt = "Create 3-5 bullet points. Keep very short."
        prompt = f"Text: {text[:500]}\n\nCreate brief notes:"
        
        result = self.ollama.generate(prompt, system_prompt=system_prompt, timeout=60)
        return result if result else "Notes generation skipped"
    
    def generate_human_description(self, text: str) -> str:
        """Generate human-style description"""
        system_prompt = "Explain simply, like teaching a student."
        prompt = f"Explain: {text[:300]}"
        
        result = self.ollama.generate(prompt, system_prompt=system_prompt, timeout=60)
        return result if result else "Description skipped"
    
    def extract_key_concepts(self, text: str) -> List[str]:
        """Extract key terms"""
        prompt = f"Extract 5 key terms from: {text[:200]}\nReturn as: term1, term2, term3, term4, term5"
        
        result = self.ollama.generate(prompt, timeout=30)
        if result:
            return [t.strip() for t in result.split(',')[:5]]
        return []


class UltraLowVRAMProcessor:
    """Main processor with VRAM optimization"""
    
    def __init__(self):
        # Try available models
        self.ollama = UltraLowVRAMClient()
        self.pdf_processor = SimplePDFProcessor(self.ollama)
        self.content_gen = SimpleContentGenerator(self.ollama)
        self.db_path = "D:/My WebStie Applications/studying/sourceData/Databases/courses_vision.db"
        self.init_database()
        
    def init_database(self):
        """Initialize database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS vision_books (
                book_id TEXT PRIMARY KEY,
                title TEXT,
                file_path TEXT,
                total_pages INTEGER,
                processed_date TIMESTAMP
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS vision_pages (
                page_id INTEGER PRIMARY KEY AUTOINCREMENT,
                book_id TEXT,
                page_number INTEGER,
                text_content TEXT,
                summary_short TEXT,
                human_description TEXT,
                key_concepts TEXT
            )
        """)
        
        conn.commit()
        conn.close()
    
    def process_book(self, pdf_path: str, title: str = None) -> str:
        """Process a PDF book"""
        title = title or Path(pdf_path).stem
        book_id = f"{title}_{hashlib.md5(str(time.time()).encode()).hexdigest()[:8]}"
        
        doc = fitz.open(pdf_path)
        total_pages = len(doc)
        doc.close()
        
        print(f"\n[PROCESSING] {title} ({total_pages} pages)")
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT OR REPLACE INTO vision_books VALUES (?, ?, ?, ?, ?)
        """, (book_id, title, pdf_path, total_pages, datetime.now().isoformat()))
        
        # Process pages one by one
        for page_data in self.pdf_processor.extract_pages(pdf_path):
            print(f"  Page {page_data['page_number']}/{total_pages}...", end=" ")
            
            # Generate content
            notes = self.content_gen.generate_short_notes(page_data["text"])
            description = self.content_gen.generate_human_description(page_data["text"])
            concepts = self.content_gen.extract_key_concepts(page_data["text"])
            
            cursor.execute("""
                INSERT INTO vision_pages 
                (book_id, page_number, text_content, summary_short, human_description, key_concepts)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                book_id, page_data["page_number"], page_data["text"][:2000],
                notes, description, json.dumps(concepts)
            ))
            
            conn.commit()
            print("OK")
        
        conn.close()
        print(f"[DONE] Book processed: {book_id}")
        return book_id


def main():
    """Test with a sample PDF"""
    processor = UltraLowVRAMProcessor()
    
    # Test with one PDF
    test_pdf = "D:/My WebStie Applications/studying/sourceData/Grade 12/جيولوجيا/Arabic/جيولوجيا_Arabic.pdf"
    
    if os.path.exists(test_pdf):
        processor.process_book(test_pdf)
    else:
        print(f"PDF not found: {test_pdf}")


if __name__ == "__main__":
    main()
