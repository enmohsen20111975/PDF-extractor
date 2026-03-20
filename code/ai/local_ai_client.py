#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Local AI Client - llama-cpp-python based AI module
====================================================
Replaces Ollama with direct llama.cpp inference for lower resource usage.

Features:
- No external server required (runs entirely in-process)
- Lower RAM and CPU usage than Ollama
- Supports GGUF quantized models (Q4_K_M, Q5_K_M, etc.)
- Optimized for CPU-only inference
- Arabic-friendly model recommendations

Recommended Models (download from Hugging Face):
1. Qwen2.5-3B-Instruct-Q4_K_M.gguf - Best for Arabic, ~2GB RAM
2. Qwen2.5-7B-Instruct-Q4_K_M.gguf - Better quality, ~5GB RAM
3. Llama-3.2-3B-Instruct-Q4_K_M.gguf - Good general purpose, ~2GB RAM
4. Phi-4-mini (3.8B) Q4_K_M - Good reasoning, ~2.5GB RAM

Download Links:
- Qwen2.5: https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF
- Llama-3.2: https://huggingface.co/bartowski/Llama-3.2-3B-Instruct-GGUF
- Phi-4-mini: https://huggingface.co/microsoft/Phi-4-mini-instruct-GGUF

Installation:
pip install llama-cpp-python

For GPU support (optional):
CMAKE_ARGS="-DGGPU_CUDA=on" pip install llama-cpp-python
"""

import os
import sys
import json
import time
import threading
from pathlib import Path
from typing import List, Dict, Optional, Generator, Any, Callable
from dataclasses import dataclass, asdict
import warnings

# Fix Windows console encoding for Arabic text
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

# Try to import llama-cpp-python
try:
    from llama_cpp import Llama
    LLAMA_CPP_AVAILABLE = True
except ImportError:
    LLAMA_CPP_AVAILABLE = False
    print("Warning: llama-cpp-python not installed. Run: pip install llama-cpp-python")

# Try to import sentence-transformers for embeddings
try:
    from sentence_transformers import SentenceTransformer
    SENTENCE_TRANSFORMERS_AVAILABLE = True
except ImportError:
    SENTENCE_TRANSFORMERS_AVAILABLE = False
    print("Warning: sentence-transformers not installed. Run: pip install sentence-transformers")


@dataclass
class ModelConfig:
    """Configuration for local LLM model"""
    model_path: str
    n_ctx: int = 4096           # Context window size (reduce to save RAM)
    n_gpu_layers: int = 0       # 0 for CPU-only, -1 for all GPU
    n_threads: int = 6          # Number of CPU threads
    n_batch: int = 512          # Batch size for prompt processing
    temperature: float = 0.2    # Lower = more focused, higher = more creative
    max_tokens: int = 2048      # Maximum tokens to generate
    top_p: float = 0.9          # Nucleus sampling
    top_k: int = 40             # Top-k sampling
    repeat_penalty: float = 1.1 # Penalty for repetition
    chat_format: str = "chatml" # Chat format: chatml, llama-3, alpaca, etc.
    verbose: bool = False       # Print debug info


class LocalAIClient:
    """
    Local AI Client using llama-cpp-python
    Replaces Ollama with in-process inference for lower resource usage
    """
    
    # Default model configurations
    DEFAULT_MODELS = {
        "qwen-7b-q5": {
            "url": "https://huggingface.co/bartowski/Qwen2.5-7B-Instruct-GGUF/resolve/main/Qwen2.5-7B-Instruct-Q5_K_S.gguf",
            "filename": "Qwen2.5-7B-Instruct-Q5_K_S.gguf",
            "ram_required": "5.5 GB",
            "vram_required": "8 GB",
            "best_for": "Arabic, high quality (Q5_K_S quantization)",
            "chat_format": "chatml",
            "n_gpu_layers": 35,  # Start with 35-40 for 8GB VRAM
            "n_ctx": 8192
        },
        "qwen-3b": {
            "url": "https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF/resolve/main/qwen2.5-3b-instruct-q4_k_m.gguf",
            "filename": "qwen2.5-3b-instruct-q4_k_m.gguf",
            "ram_required": "2.5 GB",
            "best_for": "Arabic, general purpose",
            "chat_format": "chatml",
            "n_gpu_layers": -1,
            "n_ctx": 4096
        },
        "qwen-7b": {
            "url": "https://huggingface.co/Qwen/Qwen2.5-7B-Instruct-GGUF/resolve/main/qwen2.5-7b-instruct-q4_k_m.gguf",
            "filename": "qwen2.5-7b-instruct-q4_k_m.gguf",
            "ram_required": "5 GB",
            "best_for": "Arabic, high quality",
            "chat_format": "chatml",
            "n_gpu_layers": 35,
            "n_ctx": 8192
        },
        "llama-3.2-3b": {
            "url": "https://huggingface.co/bartowski/Llama-3.2-3B-Instruct-GGUF/resolve/main/Llama-3.2-3B-Instruct-Q4_K_M.gguf",
            "filename": "Llama-3.2-3B-Instruct-Q4_K_M.gguf",
            "ram_required": "2.5 GB",
            "best_for": "General purpose, English",
            "chat_format": "llama-3",
            "n_gpu_layers": -1,
            "n_ctx": 4096
        },
        "phi-4-mini": {
            "url": "https://huggingface.co/microsoft/Phi-4-mini-instruct-GGUF/resolve/main/Phi-4-mini-instruct-Q4_K_M.gguf",
            "filename": "Phi-4-mini-instruct-Q4_K_M.gguf",
            "ram_required": "3 GB",
            "best_for": "Reasoning, math",
            "chat_format": "chatml",
            "n_gpu_layers": -1,
            "n_ctx": 4096
        }
    }
    
    def __init__(self, config: Optional[ModelConfig] = None, auto_detect: bool = True):
        """
        Initialize the Local AI Client
        
        Args:
            config: ModelConfig object with model settings
            auto_detect: If True, automatically find model in D:\Models
        """
        if not LLAMA_CPP_AVAILABLE:
            raise ImportError("llama-cpp-python not installed. Run: pip install llama-cpp-python")
        
        self.config = config or self._get_default_config()
        self.llm = None
        self._lock = threading.Lock()
        
        # Auto-detect model if path not specified
        if auto_detect and (not self.config.model_path or not os.path.exists(self.config.model_path)):
            self.config.model_path = self._find_model()
        
        # Load the model
        self._load_model()
    
    def _get_default_config(self) -> ModelConfig:
        """Get default configuration based on system resources
        
        Optimized for Qwen2.5-7B-Instruct-Q5_K_S with 32GB RAM + 8GB VRAM
        """
        import multiprocessing
        
        # Get number of CPU cores
        cpu_count = multiprocessing.cpu_count()
        n_threads = max(6, min(cpu_count, 12))  # Use 6-12 threads for good performance
        
        # Find the model automatically
        model_path = self._find_model()
        
        # Check if we found the Qwen2.5-7B Q5_K_S model
        is_qwen_7b_q5 = model_path and 'qwen' in model_path.lower() and '7b' in model_path.lower() and 'q5' in model_path.lower()
        
        return ModelConfig(
            model_path=model_path or "",
            n_ctx=8192,  # 8K context for RAG applications (can use 16384 if VRAM allows)
            n_gpu_layers=35 if is_qwen_7b_q5 else 0,  # 35 layers for 8GB VRAM, -1 for all GPU, 0 for CPU only
            n_threads=n_threads,
            n_batch=1024,  # Larger batch for faster prompt processing
            temperature=0.7,  # Good balance for creative but focused responses
            max_tokens=2048,
            top_p=0.95,
            top_k=40,
            repeat_penalty=1.1,
            chat_format="chatml",  # Qwen uses chatml format
            verbose=True  # Enable verbose to see GPU offload info on first run
        )
    
    def _find_model(self) -> str:
        """Find available GGUF model in common directories"""
        # List of directories to search in order of priority
        search_dirs = [
            "D:/huggingface_moduels",  # Primary location for downloaded models
            os.environ.get("MODELS_PATH", "D:/Models"),
            "D:/Models",
            os.path.join(os.environ.get("USERPROFILE", ""), ".cache", "llama.cpp", "models"),
            os.path.join(os.environ.get("LOCALAPPDATA", ""), "llama.cpp", "models"),
            "models",
            "./models"
        ]
        
        for models_dir in search_dirs:
            if not models_dir:
                continue
                
            if os.path.exists(models_dir):
                print(f"Searching for models in: {models_dir}")
                gguf_files = []
                for root, dirs, files in os.walk(models_dir):
                    for file in files:
                        if file.endswith('.gguf'):
                            full_path = os.path.join(root, file)
                            gguf_files.append(full_path)
                            print(f"  Found: {file}")
                
                if gguf_files:
                    # Prefer Qwen2.5-7B Q5_K_S model for best Arabic support
                    qwen_7b_q5 = [f for f in gguf_files if 'qwen' in f.lower() and '7b' in f.lower() and 'q5' in f.lower()]
                    if qwen_7b_q5:
                        print(f"Using Qwen2.5-7B Q5 model: {qwen_7b_q5[0]}")
                        return qwen_7b_q5[0]
                    
                    # Then prefer any Qwen models
                    qwen_models = [f for f in gguf_files if 'qwen' in f.lower()]
                    if qwen_models:
                        print(f"Using Qwen model: {qwen_models[0]}")
                        return qwen_models[0]
                    
                    # Return first available model
                    print(f"Using model: {gguf_files[0]}")
                    return gguf_files[0]
        
        print(f"No GGUF models found in any searched directory")
        print("Please download a model. Recommended models:")
        for name, info in self.DEFAULT_MODELS.items():
            print(f"  - {name}: {info['filename']} ({info['ram_required']})")
        print("\nDownload Qwen2.5-7B-Instruct-Q5_K_S.gguf from:")
        print("https://huggingface.co/bartowski/Qwen2.5-7B-Instruct-GGUF")
        return ""
    
    def _load_model(self):
        """Load the LLM model"""
        if not self.config.model_path or not os.path.exists(self.config.model_path):
            raise FileNotFoundError(f"Model not found: {self.config.model_path}")
        
        print(f"Loading model from: {self.config.model_path}")
        print(f"  Context size: {self.config.n_ctx}")
        print(f"  Threads: {self.config.n_threads}")
        print(f"  GPU layers: {self.config.n_gpu_layers}")
        
        start_time = time.time()
        
        try:
            self.llm = Llama(
                model_path=self.config.model_path,
                n_ctx=self.config.n_ctx,
                n_gpu_layers=self.config.n_gpu_layers,
                n_threads=self.config.n_threads,
                n_batch=self.config.n_batch,
                verbose=self.config.verbose
            )
            
            load_time = time.time() - start_time
            print(f"Model loaded successfully in {load_time:.2f} seconds")
            
        except Exception as e:
            raise RuntimeError(f"Failed to load model: {e}")
    
    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        stream: bool = False,
        **kwargs
    ) -> str:
        """
        Generate text completion
        
        Args:
            prompt: The input prompt
            system_prompt: Optional system prompt for instruction
            max_tokens: Maximum tokens to generate (overrides config)
            temperature: Sampling temperature (overrides config)
            stream: Whether to stream output
            **kwargs: Additional generation parameters
            
        Returns:
            Generated text string
        """
        if not self.llm:
            raise RuntimeError("Model not loaded")
        
        with self._lock:
            # Build messages for chat format
            messages = []
            
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            
            messages.append({"role": "user", "content": prompt})
            
            # Get generation parameters
            gen_max_tokens = max_tokens or self.config.max_tokens
            gen_temperature = temperature if temperature is not None else self.config.temperature
            
            try:
                # Use chat completion for better instruction following
                response = self.llm.create_chat_completion(
                    messages=messages,
                    max_tokens=gen_max_tokens,
                    temperature=gen_temperature,
                    top_p=kwargs.get('top_p', self.config.top_p),
                    top_k=kwargs.get('top_k', self.config.top_k),
                    repeat_penalty=kwargs.get('repeat_penalty', self.config.repeat_penalty),
                    stream=stream
                )
                
                if stream:
                    # Collect streamed response
                    full_text = ""
                    for chunk in response:
                        if "choices" in chunk and len(chunk["choices"]) > 0:
                            delta = chunk["choices"][0].get("delta", {})
                            if "content" in delta:
                                full_text += delta["content"]
                    return full_text
                else:
                    # Extract text from response
                    if "choices" in response and len(response["choices"]) > 0:
                        return response["choices"][0].get("message", {}).get("content", "")
                    return ""
                    
            except Exception as e:
                print(f"Generation error: {e}")
                return ""
    
    def generate_with_callback(
        self,
        prompt: str,
        callback: Callable[[str], None],
        system_prompt: Optional[str] = None,
        **kwargs
    ):
        """
        Generate text with streaming callback
        
        Args:
            prompt: The input prompt
            callback: Function to call with each text chunk
            system_prompt: Optional system prompt
            **kwargs: Additional generation parameters
        """
        if not self.llm:
            raise RuntimeError("Model not loaded")
        
        with self._lock:
            messages = []
            
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            
            messages.append({"role": "user", "content": prompt})
            
            try:
                response = self.llm.create_chat_completion(
                    messages=messages,
                    max_tokens=kwargs.get('max_tokens', self.config.max_tokens),
                    temperature=kwargs.get('temperature', self.config.temperature),
                    stream=True
                )
                
                for chunk in response:
                    if "choices" in chunk and len(chunk["choices"]) > 0:
                        delta = chunk["choices"][0].get("delta", {})
                        if "content" in delta:
                            callback(delta["content"])
                            
            except Exception as e:
                print(f"Generation error: {e}")
                callback(f"Error: {e}")
    
    def count_tokens(self, text: str) -> int:
        """Count tokens in text"""
        if not self.llm:
            return len(text) // 4  # Rough estimate
        
        try:
            tokens = self.llm.tokenize(text.encode('utf-8'))
            return len(tokens)
        except:
            return len(text) // 4
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get information about the loaded model"""
        return {
            "model_path": self.config.model_path,
            "n_ctx": self.config.n_ctx,
            "n_threads": self.config.n_threads,
            "n_gpu_layers": self.config.n_gpu_layers,
            "temperature": self.config.temperature,
            "max_tokens": self.config.max_tokens
        }


class LocalEmbeddings:
    """
    Local embeddings using sentence-transformers
    Replaces Ollama embeddings with local model
    """
    
    # Recommended embedding models
    EMBEDDING_MODELS = {
        "multilingual-small": {
            "name": "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
            "dimension": 384,
            "languages": "50+ languages including Arabic",
            "ram_required": "500 MB"
        },
        "multilingual-large": {
            "name": "sentence-transformers/paraphrase-multilingual-mpnet-base-v2",
            "dimension": 768,
            "languages": "50+ languages including Arabic",
            "ram_required": "1 GB"
        },
        "arabic-specific": {
            "name": "sentence-transformers/LaBSE",
            "dimension": 768,
            "languages": "Optimized for Arabic",
            "ram_required": "1.5 GB"
        },
        "english-small": {
            "name": "sentence-transformers/all-MiniLM-L6-v2",
            "dimension": 384,
            "languages": "English only",
            "ram_required": "250 MB"
        }
    }
    
    def __init__(self, model_name: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"):
        """
        Initialize local embeddings
        
        Args:
            model_name: Name of the sentence-transformers model
        """
        if not SENTENCE_TRANSFORMERS_AVAILABLE:
            raise ImportError("sentence-transformers not installed. Run: pip install sentence-transformers")
        
        self.model_name = model_name
        self.model = None
        self._load_model()
    
    def _load_model(self):
        """Load the embedding model"""
        print(f"Loading embedding model: {self.model_name}")
        
        try:
            self.model = SentenceTransformer(self.model_name)
            print(f"Embedding model loaded successfully")
            print(f"  Dimension: {self.model.get_sentence_embedding_dimension()}")
        except Exception as e:
            raise RuntimeError(f"Failed to load embedding model: {e}")
    
    def embed(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for texts
        
        Args:
            texts: List of texts to embed
            
        Returns:
            List of embedding vectors
        """
        if not self.model:
            raise RuntimeError("Embedding model not loaded")
        
        try:
            embeddings = self.model.encode(texts, convert_to_numpy=True)
            return embeddings.tolist()
        except Exception as e:
            print(f"Embedding error: {e}")
            return []
    
    def embed_single(self, text: str) -> List[float]:
        """Generate embedding for a single text"""
        return self.embed([text])[0] if text else []
    
    def similarity(self, text1: str, text2: str) -> float:
        """Calculate cosine similarity between two texts"""
        import numpy as np
        
        emb1 = np.array(self.embed_single(text1))
        emb2 = np.array(self.embed_single(text2))
        
        # Cosine similarity
        similarity = np.dot(emb1, emb2) / (np.linalg.norm(emb1) * np.linalg.norm(emb2))
        return float(similarity)


class LocalAICourseBuilder:
    """
    Course builder using local AI
    Processes PDF content and generates structured courses
    """
    
    def __init__(
        self,
        llm_client: Optional[LocalAIClient] = None,
        embeddings: Optional[LocalEmbeddings] = None,
        model_path: Optional[str] = None
    ):
        """
        Initialize the course builder
        
        Args:
            llm_client: Pre-configured LocalAIClient
            embeddings: Pre-configured LocalEmbeddings
            model_path: Path to GGUF model (if llm_client not provided)
        """
        # Initialize LLM client
        if llm_client:
            self.llm = llm_client
        elif model_path:
            config = ModelConfig(model_path=model_path)
            self.llm = LocalAIClient(config)
        else:
            self.llm = LocalAIClient()
        
        # Initialize embeddings (optional)
        self.embeddings = embeddings
        if not embeddings and SENTENCE_TRANSFORMERS_AVAILABLE:
            try:
                self.embeddings = LocalEmbeddings()
            except Exception as e:
                print(f"Warning: Could not load embeddings: {e}")
    
    def structure_content(
        self,
        content: str,
        subject: str = "",
        grade: str = "",
        language: str = "ar"
    ) -> Dict:
        """
        Structure book content into chapters and lessons
        
        Args:
            content: The book content text
            subject: Subject name (e.g., "Mathematics")
            grade: Grade level (e.g., "grade-10")
            language: Content language
            
        Returns:
            Structured course dictionary
        """
        system_prompt = """أنت خبير في تنظيم المحتوى التعليمي. مهمتك هي تنظيم محتوى الكتاب المدرسي إلى كورس منظم.

يجب أن ترد بـ JSON فقط بالتنسيق التالي:
{
    "title": "عنوان الكورس",
    "description": "وصف مختصر للكورس",
    "chapters": [
        {
            "chapter_number": 1,
            "chapter_name": "اسم الفصل",
            "lessons": [
                {
                    "lesson_number": 1,
                    "lesson_name": "اسم الدرس",
                    "main_articles": [
                        {"title": "الموضوع 1", "summary": "ملخص مختصر"}
                    ],
                    "quiz_keywords": "كلمة1، كلمة2، كلمة3",
                    "video_keywords": "كلمة1، كلمة2، كلمة3"
                }
            ]
        }
    ]
}

قواعد مهمة:
1. لا تضف امتحانات نهائية أو فهرس
2. ركز على الدروس التعليمية فقط
3. استخرج الكلمات المفتاحية للربط مع الاختبارات والفيديوهات
4. احتفظ بأسماء الدروس الأصلية قدر الإمكان"""

        prompt = f"""نظم المحتوى التعليمي التالي لكتاب {subject} للصف {grade}:

{content[:12000]}

أرجع النتيجة بتنسيق JSON فقط."""

        response = self.llm.generate(
            prompt=prompt,
            system_prompt=system_prompt,
            max_tokens=4000,
            temperature=0.2
        )
        
        # Parse JSON response
        try:
            # Find JSON in response
            start = response.find('{')
            end = response.rfind('}') + 1
            if start != -1 and end != 0:
                return json.loads(response[start:end])
            return {"error": "Could not parse JSON", "raw_response": response}
        except json.JSONDecodeError as e:
            return {"error": str(e), "raw_response": response}
    
    def generate_summary(self, content: str, deep: bool = False) -> str:
        """
        Generate a summary of content
        
        Args:
            content: Text to summarize
            deep: If True, generate detailed summary
            
        Returns:
            Summary text
        """
        if deep:
            system_prompt = """أنت خبير في تلخيص المحتوى التعليمي.
قم بإنشاء ملخص تفصيلي يشمل:
1. الأفكار الرئيسية
2. المفاهيم الأساسية
3. الأمثلة المهمة
4. النقاط التي تحتاج مراجعة"""
            
            prompt = f"لخص المحتوى التالي بشكل تفصيلي:\n\n{content[:8000]}"
        else:
            system_prompt = "أنت خبير في تلخيص المحتوى التعليمي. قم بإنشاء ملخص مختصر بالنقاط الرئيسية."
            prompt = f"لخص المحتوى التالي بشكل مختصر:\n\n{content[:8000]}"
        
        return self.llm.generate(
            prompt=prompt,
            system_prompt=system_prompt,
            max_tokens=1000,
            temperature=0.3
        )
    
    def generate_quiz(
        self,
        content: str,
        num_questions: int = 5,
        difficulty: str = "medium"
    ) -> List[Dict]:
        """
        Generate quiz questions from content
        
        Args:
            content: Source content
            num_questions: Number of questions to generate
            difficulty: Difficulty level (easy, medium, hard)
            
        Returns:
            List of question dictionaries
        """
        system_prompt = f"""أنت خبير في إنشاء الأسئلة التعليمية.
أنشئ {num_questions} أسئلة اختيار من متعدد بمستوى صعوبة: {difficulty}

أرجع النتيجة بتنسيق JSON فقط:
{{
    "questions": [
        {{
            "question": "نص السؤال",
            "options": ["أ", "ب", "ج", "د"],
            "correct_answer": "أ",
            "explanation": "شرح الإجابة الصحيحة"
        }}
    ]
}}"""

        prompt = f"أنشئ أسئلة من المحتوى التالي:\n\n{content[:6000]}"
        
        response = self.llm.generate(
            prompt=prompt,
            system_prompt=system_prompt,
            max_tokens=2000,
            temperature=0.4
        )
        
        try:
            start = response.find('{')
            end = response.rfind('}') + 1
            if start != -1 and end != 0:
                data = json.loads(response[start:end])
                return data.get("questions", [])
            return []
        except:
            return []
    
    def extract_keywords(self, content: str, num_keywords: int = 10) -> List[str]:
        """
        Extract keywords from content
        
        Args:
            content: Source content
            num_keywords: Number of keywords to extract
            
        Returns:
            List of keywords
        """
        system_prompt = "أنت خبير في استخراج الكلمات المفتاحية من المحتوى التعليمي."
        
        prompt = f"""استخرج {num_keywords} كلمات مفتاحية مهمة من النص التالي.
أرجع النتيجة كقائمة مفصولة بفواصل فقط.

المحتوى:
{content[:4000]}"""

        response = self.llm.generate(
            prompt=prompt,
            system_prompt=system_prompt,
            max_tokens=200,
            temperature=0.2
        )
        
        # Parse keywords
        keywords = [k.strip() for k in response.split(',') if k.strip()]
        return keywords[:num_keywords]


# ============================================================================
# Convenience Functions
# ============================================================================

def create_client(model_path: Optional[str] = None, **kwargs) -> LocalAIClient:
    """
    Create a LocalAIClient with optional configuration
    
    Args:
        model_path: Path to GGUF model file
        **kwargs: Additional configuration options
        
    Returns:
        Configured LocalAIClient instance
    """
    config = ModelConfig(
        model_path=model_path or os.environ.get("MODEL_PATH", ""),
        **kwargs
    )
    return LocalAIClient(config)


def list_available_models(models_dir: str = "D:/Models") -> List[Dict]:
    """
    List available GGUF models in directory
    
    Args:
        models_dir: Directory to search for models
        
    Returns:
        List of model information dictionaries
    """
    if not os.path.exists(models_dir):
        print(f"Directory not found: {models_dir}")
        return []
    
    models = []
    for root, dirs, files in os.walk(models_dir):
        for file in files:
            if file.endswith('.gguf'):
                full_path = os.path.join(root, file)
                size_mb = os.path.getsize(full_path) / (1024 * 1024)
                
                # Estimate RAM requirement (roughly 1.5x model size for Q4)
                ram_gb = size_mb * 1.5 / 1024
                
                models.append({
                    "filename": file,
                    "path": full_path,
                    "size_mb": round(size_mb, 2),
                    "estimated_ram_gb": round(ram_gb, 2)
                })
    
    return models


def download_model(model_name: str = "qwen-3b", output_dir: str = "D:/Models") -> str:
    """
    Download a recommended model (prints instructions)
    
    Args:
        model_name: Name of the model to download
        output_dir: Directory to save model
        
    Returns:
        Download URL
    """
    if model_name not in LocalAIClient.DEFAULT_MODELS:
        print(f"Unknown model: {model_name}")
        print("Available models:", list(LocalAIClient.DEFAULT_MODELS.keys()))
        return ""
    
    model_info = LocalAIClient.DEFAULT_MODELS[model_name]
    
    print(f"\n{'='*60}")
    print(f"Download: {model_name}")
    print(f"{'='*60}")
    print(f"URL: {model_info['url']}")
    print(f"Save to: {output_dir}/{model_info['filename']}")
    print(f"RAM required: {model_info['ram_required']}")
    print(f"Best for: {model_info['best_for']}")
    print(f"\nUsing curl:")
    print(f'curl -L "{model_info["url"]}" -o "{output_dir}/{model_info["filename"]}"')
    print(f"{'='*60}\n")
    
    return model_info['url']


# ============================================================================
# Main Entry Point
# ============================================================================

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Local AI Client - llama-cpp-python")
    parser.add_argument("--list-models", action="store_true", help="List available models")
    parser.add_argument("--download", type=str, help="Show download instructions for model")
    parser.add_argument("--models-dir", type=str, default="D:/Models", help="Models directory")
    parser.add_argument("--test", action="store_true", help="Test the client")
    parser.add_argument("--info", action="store_true", help="Show model info")
    
    args = parser.parse_args()
    
    if args.list_models:
        print("\nAvailable GGUF Models:")
        print("=" * 60)
        models = list_available_models(args.models_dir)
        if models:
            for m in models:
                print(f"\n  {m['filename']}")
                print(f"    Path: {m['path']}")
                print(f"    Size: {m['size_mb']:.2f} MB")
                print(f"    RAM needed: ~{m['estimated_ram_gb']:.1f} GB")
        else:
            print("No models found. Use --download to get download instructions.")
    
    elif args.download:
        download_model(args.download, args.models_dir)
    
    elif args.test:
        print("\nTesting Local AI Client...")
        print("=" * 60)
        
        try:
            client = LocalAIClient()
            
            if args.info:
                info = client.get_model_info()
                print("\nModel Info:")
                for key, value in info.items():
                    print(f"  {key}: {value}")
            
            print("\nGenerating test response...")
            response = client.generate(
                "مرحباً، كيف حالك؟",
                system_prompt="أنت مساعد ودود. أجب باختصار.",
                max_tokens=100
            )
            print(f"\nResponse: {response}")
            
        except Exception as e:
            print(f"Error: {e}")
    
    else:
        parser.print_help()
