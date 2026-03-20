#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CourseForge Local - Main Backend Server
========================================
FastAPI-based backend for local course generation from PDF files.
100% Offline - Uses local LLM via llama-cpp-python.

Features:
- PDF extraction (text, tables, images)
- Local AI course generation
- Multiple processing modes (single file, multiple files, folder)
- Vanilla HTML or Node.js output
- Arabic + English support
"""

import os
import sys
import json
import asyncio
import uuid
import shutil
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional, Any
from dataclasses import dataclass, asdict

# Fix Windows console encoding
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

from fastapi import FastAPI, UploadFile, File, Form, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

# Import local modules
from pdf_extractor import PDFExtractor
from local_llm_client import CourseForgeAI
from config_manager import ConfigManager

# ============================================================
# Configuration
# ============================================================

BASE_DIR = Path(__file__).parent.parent
BACKEND_DIR = Path(__file__).parent
FRONTEND_DIR = BASE_DIR / "frontend"
MODELS_DIR = BASE_DIR / "models"
OUTPUT_DIR = BASE_DIR / "courses_output"
TEMP_DIR = BASE_DIR / "temp_uploads"

# Ensure directories exist
OUTPUT_DIR.mkdir(exist_ok=True)
TEMP_DIR.mkdir(exist_ok=True)
MODELS_DIR.mkdir(exist_ok=True)

# ============================================================
# FastAPI App Setup
# ============================================================

app = FastAPI(
    title="CourseForge Local",
    description="100% Offline Course Generation from PDF Files",
    version="1.0.0"
)

# CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")

# ============================================================
# Global State
# ============================================================

# Store processing status
processing_status: Dict[str, Dict] = {}

# Initialize components
pdf_extractor = PDFExtractor()
config_manager = ConfigManager()
courseforge_ai: Optional[CourseForgeAI] = None

# ============================================================
# Pydantic Models
# ============================================================

class GenerateRequest(BaseModel):
    """Request model for course generation"""
    output_type: str = "vanilla_html"  # vanilla_html | node_js
    processing_mode: str = "single_file"  # single_file | multiple_files | folder
    course_structure: str = "one_course_per_file"  # one_course_per_file | one_unified_course
    data_policy: str = "book_only"  # book_only | book_plus_general_knowledge
    is_update: bool = False
    existing_course_html: Optional[str] = None
    file_paths: List[str] = []
    model_name: str = "qwen-7b-q5"

class StatusResponse(BaseModel):
    """Response model for status checks"""
    task_id: str
    status: str  # pending | processing | completed | error
    progress: float  # 0-100
    message: str
    output_path: Optional[str] = None
    error: Optional[str] = None

# ============================================================
# Helper Functions
# ============================================================

def get_task_id() -> str:
    """Generate unique task ID"""
    return f"task_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}"

async def process_pdfs_task(
    task_id: str,
    file_paths: List[str],
    config: Dict[str, Any]
):
    """
    Background task to process PDFs and generate course
    """
    global processing_status, courseforge_ai
    
    try:
        processing_status[task_id] = {
            "status": "processing",
            "progress": 0,
            "message": "Starting PDF extraction..."
        }
        
        # Step 1: Extract text from all PDFs
        all_extracted_text = []
        total_files = len(file_paths)
        
        for i, file_path in enumerate(file_paths):
            processing_status[task_id] = {
                "status": "processing",
                "progress": (i / total_files) * 30,
                "message": f"Extracting text from: {Path(file_path).name}"
            }
            
            extracted = pdf_extractor.extract(file_path)
            all_extracted_text.append({
                "filename": Path(file_path).name,
                "content": extracted
            })
        
        processing_status[task_id] = {
            "status": "processing",
            "progress": 35,
            "message": "PDF extraction complete. Preparing content for AI..."
        }
        
        # Step 2: Combine content based on course structure
        if config["course_structure"] == "one_unified_course":
            combined_content = "\n\n".join([
                f"=== {item['filename']} ===\n{item['content']}"
                for item in all_extracted_text
            ])
        else:
            combined_content = all_extracted_text  # Keep as list
        
        processing_status[task_id] = {
            "status": "processing",
            "progress": 40,
            "message": "Initializing local AI model..."
        }
        
        # Step 3: Initialize AI if not already loaded
        if courseforge_ai is None:
            courseforge_ai = CourseForgeAI(
                model_name=config.get("model_name", "qwen-7b-q5"),
                models_dir=MODELS_DIR
            )
        
        processing_status[task_id] = {
            "status": "processing",
            "progress": 50,
            "message": "Generating course with local AI..."
        }
        
        # Step 4: Generate course
        course_result = await courseforge_ai.generate_course(
            content=combined_content,
            config=config
        )
        
        processing_status[task_id] = {
            "status": "processing",
            "progress": 80,
            "message": "Saving output files..."
        }
        
        # Step 5: Save output
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        if config["output_type"] == "vanilla_html":
            output_filename = f"course_{timestamp}.html"
            output_path = OUTPUT_DIR / output_filename
            
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(course_result)
        else:
            # Node.js project structure
            output_folder = OUTPUT_DIR / f"course_project_{timestamp}"
            output_folder.mkdir(exist_ok=True)
            
            # Parse and save Node.js structure
            # (AI returns folder structure as text)
            parse_and_save_nodejs(course_result, output_folder)
            output_path = output_folder
        
        processing_status[task_id] = {
            "status": "completed",
            "progress": 100,
            "message": "Course generation complete!",
            "output_path": str(output_path)
        }
        
    except Exception as e:
        processing_status[task_id] = {
            "status": "error",
            "progress": 0,
            "message": "Error during processing",
            "error": str(e)
        }

def parse_and_save_nodejs(structure_text: str, output_dir: Path):
    """
    Parse Node.js project structure from AI output and save files
    """
    # Simple parser for file markers like:
    # === filename.ext ===
    # content...
    current_file = None
    current_content = []
    
    for line in structure_text.split('\n'):
        if line.startswith('=== ') and line.endswith(' ==='):
            # Save previous file
            if current_file and current_content:
                file_path = output_dir / current_file
                file_path.parent.mkdir(parents=True, exist_ok=True)
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write('\n'.join(current_content))
            
            # Start new file
            current_file = line[4:-4].strip()
            current_content = []
        else:
            current_content.append(line)
    
    # Save last file
    if current_file and current_content:
        file_path = output_dir / current_file
        file_path.parent.mkdir(parents=True, exist_ok=True)
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(current_content))

# ============================================================
# API Endpoints
# ============================================================

@app.get("/", response_class=HTMLResponse)
async def root():
    """Serve the main frontend page"""
    index_path = FRONTEND_DIR / "index.html"
    if index_path.exists():
        return FileResponse(index_path)
    return HTMLResponse("<h1>CourseForge Local</h1><p>Frontend not found. Please create frontend/index.html</p>")

@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "version": "1.0.0",
        "models_dir": str(MODELS_DIR),
        "output_dir": str(OUTPUT_DIR)
    }

@app.get("/api/models")
async def list_models():
    """List available models"""
    models = []
    for model_file in MODELS_DIR.glob("*.gguf"):
        models.append({
            "name": model_file.stem,
            "filename": model_file.name,
            "size_mb": model_file.stat().st_size / (1024 * 1024)
        })
    return {"models": models}

@app.post("/api/upload")
async def upload_files(files: List[UploadFile] = File(...)):
    """Upload PDF files for processing"""
    uploaded_paths = []
    
    for file in files:
        if not file.filename.lower().endswith('.pdf'):
            continue
            
        # Save to temp directory
        temp_path = TEMP_DIR / f"{uuid.uuid4().hex[:8]}_{file.filename}"
        
        with open(temp_path, 'wb') as f:
            content = await file.read()
            f.write(content)
        
        uploaded_paths.append(str(temp_path))
    
    return {
        "uploaded": len(uploaded_paths),
        "paths": uploaded_paths
    }

@app.post("/api/generate")
async def generate_course(
    background_tasks: BackgroundTasks,
    output_type: str = Form("vanilla_html"),
    processing_mode: str = Form("single_file"),
    course_structure: str = Form("one_course_per_file"),
    data_policy: str = Form("book_only"),
    is_update: bool = Form(False),
    model_name: str = Form("qwen-7b-q5"),
    file_paths: str = Form("[]"),  # JSON string of file paths
    existing_course_html: str = Form("")
):
    """
    Start course generation process
    """
    task_id = get_task_id()
    
    # Parse file paths
    try:
        paths = json.loads(file_paths)
    except:
        paths = []
    
    # Validate
    if not paths:
        raise HTTPException(status_code=400, detail="No files provided")
    
    # Create config
    config = {
        "output_type": output_type,
        "processing_mode": processing_mode,
        "course_structure": course_structure,
        "data_policy": data_policy,
        "is_update": is_update,
        "existing_course_html": existing_course_html if is_update else None,
        "model_name": model_name
    }
    
    # Initialize status
    processing_status[task_id] = {
        "status": "pending",
        "progress": 0,
        "message": "Task queued"
    }
    
    # Start background task
    background_tasks.add_task(
        process_pdfs_task,
        task_id,
        paths,
        config
    )
    
    return {"task_id": task_id, "config": config}

@app.get("/api/status/{task_id}")
async def get_status(task_id: str):
    """Get processing status"""
    if task_id not in processing_status:
        raise HTTPException(status_code=404, detail="Task not found")
    
    return processing_status[task_id]

@app.get("/api/output/{filename}")
async def download_output(filename: str):
    """Download generated course file"""
    file_path = OUTPUT_DIR / filename
    
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found")
    
    return FileResponse(
        file_path,
        media_type="text/html",
        filename=filename
    )

@app.get("/api/outputs")
async def list_outputs():
    """List all generated courses"""
    outputs = []
    
    for item in OUTPUT_DIR.iterdir():
        if item.is_file() and item.suffix == '.html':
            outputs.append({
                "name": item.name,
                "path": str(item),
                "size_kb": item.stat().st_size / 1024,
                "created": datetime.fromtimestamp(item.stat().st_mtime).isoformat()
            })
        elif item.is_dir():
            outputs.append({
                "name": item.name,
                "path": str(item),
                "type": "folder",
                "created": datetime.fromtimestamp(item.stat().st_mtime).isoformat()
            })
    
    return {"outputs": sorted(outputs, key=lambda x: x['created'], reverse=True)}

@app.delete("/api/cleanup")
async def cleanup_temp():
    """Clean up temporary files"""
    cleaned = 0
    for item in TEMP_DIR.iterdir():
        try:
            if item.is_file():
                item.unlink()
                cleaned += 1
            elif item.is_dir():
                shutil.rmtree(item)
                cleaned += 1
        except:
            pass
    
    return {"cleaned": cleaned}

# ============================================================
# Main Entry Point
# ============================================================

if __name__ == "__main__":
    import uvicorn
    
    print("=" * 60)
    print("CourseForge Local - 100% Offline Course Generator")
    print("=" * 60)
    print(f"Models Directory: {MODELS_DIR}")
    print(f"Output Directory: {OUTPUT_DIR}")
    print(f"Frontend Directory: {FRONTEND_DIR}")
    print("=" * 60)
    
    uvicorn.run(
        "main:app",
        host="127.0.0.1",
        port=8000,
        reload=True,
        log_level="info"
    )
