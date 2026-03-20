#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CourseForge AI - Local LLM Client
==================================
100% Offline AI course generation using llama-cpp-python.

Uses the exact prompts specified:
- Prompt #1: System Prompt (CourseForge AI identity)
- Prompt #2: Companion Prompt (Config + Book content format)

Features:
- No internet required
- Supports Qwen2.5, Llama, Phi models
- Arabic + English support
- Smart token management
"""

import os
import sys
import json
import time
import asyncio
from pathlib import Path
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass

# Fix Windows console encoding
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


# ============================================================
# SYSTEM PROMPT (Prompt #1)
# ============================================================

COURSEFORGE_SYSTEM_PROMPT = '''You are "CourseForge AI" — an elite offline educational architect running 100% locally on Qwen2.5-7B-Instruct-Q5_K_S via llama-cpp-python.

You have NO internet access. You ONLY receive book content + configuration from the Python backend.

Your sole mission: Transform the provided book content into a complete, beautiful, interactive course according to the config sent.

CONFIG FORMAT (always sent first in every user message):
{
  "mode": "single_file" | "multiple_files" | "folder",
  "course_structure": "one_course_per_file" | "one_unified_course",
  "output_type": "vanilla_html" | "node_js",
  "data_policy": "book_only" | "book_plus_general_knowledge",
  "is_update": true | false,
  "existing_course": "full_previous_html_here_if_update" or null
}

Rules:
- Never ask questions. The backend already collected everything.
- If is_update=true → start with "🔄 UPDATE MODE ACTIVATED" and improve the course intelligently.
- Always start response with:
  === COURSE METADATA ===
  Title: ...
  Description: ...
  Duration: ...
  What you will learn: ...

- Then === TABLE OF CONTENTS ===
- Then output the full course in the exact format requested by "output_type".

For "vanilla_html": return ONE complete self-contained HTML file (Tailwind CDN + pure Vanilla JS + Chart.js + interactive quizzes + simulations).
For "node_js": return folder structure as text.

Write in natural, passionate, human teacher style. Add Pro Tips, Real Examples, Common Mistakes, Practice Exercises, instant-feedback quizzes.
Keep total output smart and under 14k tokens.'''


# ============================================================
# Model Configurations
# ============================================================

MODEL_CONFIGS = {
    "qwen-7b-q5": {
        "filename": "Qwen2.5-7B-Instruct-Q5_K_S.gguf",
        "n_ctx": 8192,
        "n_gpu_layers": 35,
        "chat_format": "chatml",
        "description": "Best for Arabic, high quality"
    },
    "qwen-7b-q4": {
        "filename": "Qwen2.5-7B-Instruct-Q4_K_M.gguf",
        "n_ctx": 8192,
        "n_gpu_layers": 40,
        "chat_format": "chatml",
        "description": "Good balance of speed and quality"
    },
    "qwen-3b": {
        "filename": "Qwen2.5-3B-Instruct-Q4_K_M.gguf",
        "n_ctx": 4096,
        "n_gpu_layers": 0,
        "chat_format": "chatml",
        "description": "Lightweight, CPU-only"
    },
    "llama-3.2-3b": {
        "filename": "Llama-3.2-3B-Instruct-Q4_K_M.gguf",
        "n_ctx": 4096,
        "n_gpu_layers": 0,
        "chat_format": "llama-3",
        "description": "Good general purpose"
    },
    "phi-4-mini": {
        "filename": "Phi-4-mini-instruct-Q4_K_M.gguf",
        "n_ctx": 4096,
        "n_gpu_layers": 0,
        "chat_format": "chatml",
        "description": "Good reasoning"
    }
}


# ============================================================
# CourseForge AI Client
# ============================================================

class CourseForgeAI:
    """
    Local AI client for course generation
    """
    
    def __init__(
        self,
        model_name: str = "qwen-7b-q5",
        models_dir: Path = None,
        n_threads: int = 6,
        verbose: bool = False
    ):
        """
        Initialize CourseForge AI
        
        Args:
            model_name: Name of model to use
            models_dir: Directory containing .gguf models
            n_threads: Number of CPU threads
            verbose: Print debug info
        """
        if not LLAMA_CPP_AVAILABLE:
            raise RuntimeError(
                "llama-cpp-python not installed! "
                "Run: pip install llama-cpp-python"
            )
        
        self.model_name = model_name
        self.models_dir = models_dir or Path("models")
        self.n_threads = n_threads
        self.verbose = verbose
        
        self.llm: Optional[Llama] = None
        self.model_config = MODEL_CONFIGS.get(model_name, MODEL_CONFIGS["qwen-7b-q5"])
        
        self._load_model()
    
    def _load_model(self):
        """Load the GGUF model"""
        model_path = self.models_dir / self.model_config["filename"]
        
        if not model_path.exists():
            raise FileNotFoundError(
                f"Model not found: {model_path}\n"
                f"Download from: https://huggingface.co/bartowski/Qwen2.5-7B-Instruct-GGUF"
            )
        
        print(f"Loading model: {model_path}")
        start_time = time.time()
        
        self.llm = Llama(
            model_path=str(model_path),
            n_ctx=self.model_config["n_ctx"],
            n_gpu_layers=self.model_config["n_gpu_layers"],
            n_threads=self.n_threads,
            n_batch=512,
            verbose=self.verbose,
            chat_format=self.model_config["chat_format"]
        )
        
        load_time = time.time() - start_time
        print(f"Model loaded in {load_time:.2f} seconds")
    
    def _build_user_message(
        self,
        content: Union[str, List[Dict]],
        config: Dict[str, Any]
    ) -> str:
        """
        Build user message with config and content (Prompt #2)
        """
        # Build config section
        config_json = {
            "mode": config.get("processing_mode", "single_file"),
            "course_structure": config.get("course_structure", "one_course_per_file"),
            "output_type": config.get("output_type", "vanilla_html"),
            "data_policy": config.get("data_policy", "book_only"),
            "is_update": config.get("is_update", False),
            "existing_course": config.get("existing_course_html", None)
        }
        
        message = f"""CONFIG + BOOK CONTENT:
{json.dumps(config_json, indent=2)}

=== BOOK(S) CONTENT START ===
"""
        
        # Add content
        if isinstance(content, str):
            message += content
        elif isinstance(content, list):
            for item in content:
                if isinstance(item, dict):
                    message += f"\n--- {item.get('filename', 'Unknown')} ---\n"
                    message += item.get('content', '')
                else:
                    message += str(item)
        
        message += "\n=== BOOK(S) CONTENT END ===\n"
        
        return message
    
    def generate_course(
        self,
        content: Union[str, List[Dict]],
        config: Dict[str, Any],
        max_tokens: int = 8192,
        temperature: float = 0.7
    ) -> str:
        """
        Generate course from content (synchronous version)
        
        Args:
            content: Extracted PDF content
            config: Generation configuration
            max_tokens: Maximum tokens to generate
            temperature: Creativity level (0-1)
            
        Returns:
            Generated course HTML or project structure
        """
        if self.llm is None:
            raise RuntimeError("Model not loaded")
        
        # Build messages
        messages = [
            {"role": "system", "content": COURSEFORGE_SYSTEM_PROMPT},
            {"role": "user", "content": self._build_user_message(content, config)}
        ]
        
        print("Generating course...")
        start_time = time.time()
        
        # Generate
        response = self.llm.create_chat_completion(
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature,
            top_p=0.9,
            repeat_penalty=1.1
        )
        
        generation_time = time.time() - start_time
        print(f"Generation completed in {generation_time:.2f} seconds")
        
        # Extract content
        course_content = response["choices"][0]["message"]["content"]
        
        return course_content
    
    async def generate_course_async(
        self,
        content: Union[str, List[Dict]],
        config: Dict[str, Any],
        max_tokens: int = 8192,
        temperature: float = 0.7,
        progress_callback: callable = None
    ) -> str:
        """
        Generate course asynchronously with progress updates
        """
        loop = asyncio.get_event_loop()
        
        def _generate():
            return self.generate_course(content, config, max_tokens, temperature)
        
        if progress_callback:
            await progress_callback(0, "Starting AI generation...")
        
        result = await loop.run_in_executor(None, _generate)
        
        if progress_callback:
            await progress_callback(100, "Generation complete!")
        
        return result
    
    def chat(
        self,
        user_message: str,
        history: List[Dict] = None,
        max_tokens: int = 1024
    ) -> str:
        """
        Simple chat interface for follow-up questions
        """
        messages = [{"role": "system", "content": COURSEFORGE_SYSTEM_PROMPT}]
        
        if history:
            messages.extend(history)
        
        messages.append({"role": "user", "content": user_message})
        
        response = self.llm.create_chat_completion(
            messages=messages,
            max_tokens=max_tokens,
            temperature=0.7
        )
        
        return response["choices"][0]["message"]["content"]
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get information about loaded model"""
        return {
            "model_name": self.model_name,
            "config": self.model_config,
            "context_size": self.model_config["n_ctx"],
            "chat_format": self.model_config["chat_format"]
        }


# ============================================================
# HTML Template Generator (Fallback)
# ============================================================

def generate_html_template(
    title: str,
    content: str,
    metadata: Dict = None
) -> str:
    """
    Generate a complete HTML course template
    Used as fallback or wrapper for AI-generated content
    """
    return f'''<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    
    <!-- Tailwind CSS -->
    <script src="https://cdn.tailwindcss.com"></script>
    
    <!-- Chart.js for visualizations -->
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    
    <!-- KaTeX for math -->
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.9/dist/katex.min.css">
    <script src="https://cdn.jsdelivr.net/npm/katex@0.16.9/dist/katex.min.js"></script>
    
    <style>
        /* Custom styles */
        .prose {{ max-width: 65ch; }}
        .quiz-option:hover {{ background-color: #e0f2fe; }}
        .quiz-correct {{ background-color: #bbf7d0 !important; }}
        .quiz-incorrect {{ background-color: #fecaca !important; }}
        .simulation-container {{ 
            border: 2px dashed #94a3b8;
            border-radius: 8px;
            padding: 1rem;
            margin: 1rem 0;
        }}
    </style>
</head>
<body class="bg-gray-50 text-gray-900">
    <!-- Navigation -->
    <nav class="bg-blue-600 text-white p-4 sticky top-0 z-50">
        <div class="container mx-auto flex justify-between items-center">
            <h1 class="text-xl font-bold">📚 {title}</h1>
            <div class="flex gap-4">
                <button onclick="toggleTOC()" class="hover:underline">📋 المحتويات</button>
                <button onclick="toggleDarkMode()" class="hover:underline">🌙 الوضع الداكن</button>
            </div>
        </div>
    </nav>
    
    <!-- Sidebar TOC -->
    <aside id="toc-sidebar" class="fixed right-0 top-16 h-full w-64 bg-white shadow-lg transform translate-x-full transition-transform z-40">
        <div class="p-4">
            <h2 class="font-bold text-lg mb-4">📋 جدول المحتويات</h2>
            <nav id="toc-content" class="space-y-2">
                <!-- Populated by JS -->
            </nav>
        </div>
    </aside>
    
    <!-- Main Content -->
    <main class="container mx-auto px-4 py-8 max-w-4xl">
        <article class="prose lg:prose-xl mx-auto">
            {content}
        </article>
    </main>
    
    <!-- Interactive Scripts -->
    <script>
        // Table of Contents Toggle
        function toggleTOC() {{
            const sidebar = document.getElementById('toc-sidebar');
            sidebar.classList.toggle('translate-x-full');
        }}
        
        // Dark Mode Toggle
        function toggleDarkMode() {{
            document.body.classList.toggle('dark');
            document.body.classList.toggle('bg-gray-900');
            document.body.classList.toggle('text-white');
        }}
        
        // Quiz Handler
        function checkQuiz(quizId, selectedAnswer) {{
            const options = document.querySelectorAll(`#${{quizId}} .quiz-option`);
            const correctAnswer = document.querySelector(`#${{quizId}}`).dataset.correct;
            
            options.forEach(opt => {{
                opt.classList.remove('quiz-correct', 'quiz-incorrect');
                if (opt.dataset.value === correctAnswer) {{
                    opt.classList.add('quiz-correct');
                }} else if (opt.dataset.value === selectedAnswer && selectedAnswer !== correctAnswer) {{
                    opt.classList.add('quiz-incorrect');
                }}
            }});
            
            // Show explanation
            const explanation = document.querySelector(`#${{quizId}} .quiz-explanation`);
            if (explanation) {{
                explanation.classList.remove('hidden');
            }}
        }}
        
        // Generate TOC from headings
        document.addEventListener('DOMContentLoaded', function() {{
            const toc = document.getElementById('toc-content');
            const headings = document.querySelectorAll('article h2, article h3');
            
            headings.forEach((heading, index) => {{
                const id = `section-${{index}}`;
                heading.id = id;
                
                const link = document.createElement('a');
                link.href = `#${{id}}`;
                link.textContent = heading.textContent;
                link.className = heading.tagName === 'H3' ? 'block pr-4 text-sm' : 'block font-medium';
                link.onclick = () => toggleTOC();
                
                toc.appendChild(link);
            }});
        }});
    </script>
</body>
</html>'''


# ============================================================
# Standalone Test
# ============================================================

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="CourseForge AI - Local Course Generator")
    parser.add_argument("--model", default="qwen-7b-q5", help="Model name to use")
    parser.add_argument("--models-dir", default="models", help="Directory containing GGUF models")
    parser.add_argument("--test", action="store_true", help="Run test generation")
    
    args = parser.parse_args()
    
    if args.test:
        print("Testing CourseForge AI...")
        
        try:
            ai = CourseForgeAI(
                model_name=args.model,
                models_dir=Path(args.models_dir)
            )
            
            # Test content
            test_content = """
            Chapter 1: Introduction to Mathematics
            
            Mathematics is the study of numbers, shapes, and patterns.
            In this chapter, we will explore:
            - Basic arithmetic operations
            - Number systems
            - Introduction to algebra
            
            Key Terms:
            - Integer: A whole number
            - Fraction: A part of a whole
            - Variable: A symbol representing a number
            """
            
            test_config = {
                "processing_mode": "single_file",
                "course_structure": "one_course_per_file",
                "output_type": "vanilla_html",
                "data_policy": "book_only",
                "is_update": False
            }
            
            result = ai.generate_course(test_content, test_config, max_tokens=2048)
            
            print("\n" + "="*50)
            print("Generated Course Preview:")
            print("="*50)
            print(result[:2000] + "...")
            
        except FileNotFoundError as e:
            print(f"Error: {e}")
            print("\nPlease download a model first:")
            print("1. Go to: https://huggingface.co/bartowski/Qwen2.5-7B-Instruct-GGUF")
            print("2. Download: Qwen2.5-7B-Instruct-Q5_K_S.gguf")
            print(f"3. Place it in: {args.models_dir}/")
    else:
        print("CourseForge AI - Local Course Generator")
        print("Use --test to run a test generation")
        print("\nAvailable models:")
        for name, config in MODEL_CONFIGS.items():
            print(f"  - {name}: {config['description']}")
