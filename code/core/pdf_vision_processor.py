"""
PDF Book to Course Converter using Ollama Llama 3.2 Vision
Processes PDFs with mixed text and images, generates structured educational content
"""

import os
import json
import base64
import io
import sqlite3
import hashlib
from pathlib import Path
from typing import List, Dict, Optional, Generator
from dataclasses import dataclass, asdict
from datetime import datetime
import fitz  # PyMuPDF
from PIL import Image
import requests


@dataclass
class ProcessedPage:
    """Represents a processed PDF page with all extracted content"""
    page_number: int
    text_content: str
    images: List[Dict]  # List of {base64_image, description, type}
    summary_short: str  # Bullet points, key concepts
    summary_deep: str   # Detailed analysis
    human_description: str  # Conversational, engaging explanation
    key_concepts: List[str]
    quiz_questions: List[Dict]
    chapter_context: str


@dataclass
class CourseModule:
    """Final structured course output"""
    book_id: str
    module_id: str
    title: str
    pages: List[ProcessedPage]
    module_summary: str
    learning_objectives: List[str]
    estimated_duration: int  # minutes
    difficulty_level: str


class OllamaVisionClient:
    """Client for Ollama Llama 3.2 Vision with optimized prompting"""
    
    def __init__(self, base_url: str = "http://localhost:11434", model: str = "llama3.2-vision"):
        self.base_url = base_url
        self.model = model
        self.generate_url = f"{base_url}/api/generate"
        
    def _encode_image(self, image: Image.Image, max_size: int = 800) -> str:
        """Resize and encode image for model efficiency with 8GB VRAM"""
        # Resize to manage VRAM usage
        ratio = max_size / max(image.size)
        if ratio < 1:
            new_size = tuple(int(dim * ratio) for dim in image.size)
            image = image.resize(new_size, Image.Resampling.LANCZOS)
        
        buffer = io.BytesIO()
        image.save(buffer, format="JPEG", quality=85)
        return base64.b64encode(buffer.getvalue()).decode()
    
    def generate(self, prompt: str, images: Optional[List[Image.Image]] = None, 
                 system_prompt: Optional[str] = None, stream: bool = False) -> str:
        """Generate text with optional vision input"""
        
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": stream,
            "options": {
                "temperature": 0.1,     # Lower temperature for more focused output
                "num_ctx": 1024,        # Minimal context for 8GB VRAM
                "num_predict": 512,     # Short responses
                "num_gpu": 20,          # Layers on GPU
                "main_gpu": 0,
                "low_vram": True,       # Low VRAM mode
                "f16_kv": True,         # Half precision KV cache
                "num_batch": 1          # Process one at a time
            }
        }
        
        if system_prompt:
            payload["system"] = system_prompt
            
        if images:
            payload["images"] = [self._encode_image(img) for img in images]
        
        try:
            response = requests.post(self.generate_url, json=payload, timeout=120)
            response.raise_for_status()
            
            if stream:
                full_response = ""
                for line in response.iter_lines():
                    if line:
                        data = json.loads(line)
                        full_response += data.get("response", "")
                return full_response
            else:
                return response.json().get("response", "")
                
        except Exception as e:
            print(f"Ollama API error: {e}")
            return ""
    
    def analyze_image(self, image: Image.Image, context_text: str = "") -> Dict:
        """Analyze a single image/diagram from the book"""
        
        system_prompt = """You are an expert educational content analyzer. Analyze this image from a technical book.
        Provide output in this exact JSON structure:
        {
            "image_type": "diagram|chart|screenshot|photo|illustration|formula",
            "description": "Detailed visual description",
            "key_elements": ["element1", "element2"],
            "educational_value": "How this helps learning",
            "technical_concepts": ["concept1", "concept2"],
            "extracted_text": "Any text visible in image",
            "relationship_to_text": "How it relates to surrounding content"
        }"""
        
        prompt = f"Analyze this educational image. Context from page: {context_text[:500]}"
        
        response = self.generate(prompt, [image], system_prompt)
        
        # Extract JSON from response
        try:
            # Find JSON block
            start = response.find('{')
            end = response.rfind('}') + 1
            if start != -1 and end != 0:
                return json.loads(response[start:end])
            return {"description": response, "image_type": "unknown"}
        except:
            return {"description": response, "image_type": "unknown"}


class PDFProcessor:
    """Extracts content from PDFs with vision-capable image handling"""
    
    def __init__(self, ollama_client: OllamaVisionClient):
        self.ollama = ollama_client
        self.min_image_size = 100  # Skip tiny icons
        
    def extract_pages(self, pdf_path: str) -> Generator[Dict, None, None]:
        """Stream process PDF pages to manage memory with large books"""
        doc = fitz.open(pdf_path)
        
        for page_num in range(len(doc)):
            page = doc[page_num]
            
            # Extract text
            text = page.get_text()
            
            # Extract images
            images = []
            image_list = page.get_images(full=True)
            
            for img_idx, img in enumerate(image_list):
                xref = img[0]
                base_image = doc.extract_image(xref)
                image_bytes = base_image["image"]
                
                # Convert to PIL
                try:
                    pil_image = Image.open(io.BytesIO(image_bytes))
                    
                    # Skip small images (icons, decorations)
                    if pil_image.size[0] < self.min_image_size or pil_image.size[1] < self.min_image_size:
                        continue
                    
                    # Analyze with vision model
                    img_analysis = self.ollama.analyze_image(pil_image, text)
                    img_analysis["page_num"] = page_num + 1
                    img_analysis["size"] = pil_image.size
                    
                    # Store compressed version for DB
                    buffered = io.BytesIO()
                    pil_image.save(buffered, format="JPEG", quality=70)
                    img_analysis["base64_data"] = base64.b64encode(buffered.getvalue()).decode()
                    
                    images.append(img_analysis)
                    
                except Exception as e:
                    print(f"Error processing image {img_idx} on page {page_num}: {e}")
            
            yield {
                "page_number": page_num + 1,
                "text": text,
                "images": images,
                "raw_page": page
            }
            
            # Explicit cleanup
            page.clean_contents()
            
        doc.close()


class ContentGenerator:
    """Generates educational content using local LLM with human-like styling"""
    
    def __init__(self, ollama_client: OllamaVisionClient):
        self.ollama = ollama_client
        
    def generate_short_notes(self, text: str, images: List[Dict]) -> str:
        """Generate concise bullet-point notes for quick review"""
        
        system_prompt = """Create ultra-concise study notes. Use:
        - Bullet points only
        - Bold for key terms
        - Maximum 5 bullets per concept
        - One-line explanations
        - Include page references"""
        
        image_context = "\n".join([f"[Image: {img.get('description', 'diagram')}]" for img in images[:3]])
        
        prompt = f"""Text content:
{text[:3000]}

Visual elements:
{image_context}

Create SHORT NOTES (bullet points only, max 1 page):"""
        
        return self.ollama.generate(prompt, system_prompt=system_prompt)
    
    def generate_deep_analysis(self, text: str, images: List[Dict], chapter_context: str) -> str:
        """Generate comprehensive technical analysis"""
        
        system_prompt = """You are a senior professor. Provide deep technical analysis including:
        1. Core theoretical foundations
        2. Practical implementations
        3. Common pitfalls and solutions
        4. Industry applications
        5. Related concepts and prerequisites
        Use academic tone but explain clearly."""
        
        prompt = f"""Chapter context: {chapter_context}
        
Content:
{text[:4000]}

Visual references: {len(images)} diagrams/images

Provide COMPREHENSIVE ANALYSIS (2-3 pages equivalent):"""
        
        return self.ollama.generate(prompt, system_prompt=system_prompt)
    
    def generate_human_description(self, text: str, images: List[Dict], book_title: str) -> str:
        """Generate engaging, conversational explanation as if teaching a student"""
        
        system_prompt = """You are an engaging instructor speaking directly to a student. Use:
        - Conversational "you" and "we"
        - Real-world analogies
        - "Here's the thing..." "Picture this..." "Think of it like..."
        - Rhetorical questions to engage
        - Enthusiasm markers (!) sparingly
        - Personal anecdotes style ("When I first learned this...")
        - Connect to practical outcomes"""
        
        prompt = f"""From the book "{book_title}", explain this content as if we're having coffee and I'm curious to learn:

{text[:3500]}

Make it HUMAN, engaging, and memorable. Use storytelling techniques:"""
        
        return self.ollama.generate(prompt, system_prompt=system_prompt)
    
    def extract_key_concepts(self, text: str) -> List[str]:
        """Extract key terms and concepts for indexing"""
        
        prompt = f"""Extract exactly 10 key concepts/terms from this text as a JSON array:
{text[:2000]}

Format: ["term1", "term2", ...]"""
        
        response = self.ollama.generate(prompt)
        try:
            start = response.find('[')
            end = response.rfind(']') + 1
            return json.loads(response[start:end])
        except:
            return response.split('\n')[:10]
    
    def generate_quiz(self, text: str, images: List[Dict]) -> List[Dict]:
        """Generate assessment questions"""
        
        system_prompt = """Create 5 quiz questions in JSON format:
        [{"question": "...", "type": "conceptual|technical|application", 
          "options": ["a", "b", "c", "d"], "correct": 0, "explanation": "..."}]"""
        
        prompt = f"""Based on this content, create quiz questions:
{text[:2500]}

Include visual analysis questions if images present. Return valid JSON only."""
        
        response = self.ollama.generate(prompt, system_prompt=system_prompt)
        try:
            start = response.find('[')
            end = response.rfind(']') + 1
            return json.loads(response[start:end])
        except:
            return []
    
    def identify_chapter_context(self, pages_batch: List[Dict]) -> str:
        """Determine chapter/topic context from page batch"""
        
        combined_text = " ".join([p["text"][:500] for p in pages_batch])
        
        prompt = f"""Identify the chapter title, topic, and learning objectives from these pages:
{combined_text[:1500]}

Return: Chapter: [name] | Topic: [main subject] | Objectives: [bullet list]"""
        
        return self.ollama.generate(prompt)
