#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Config Manager - Configuration management for CourseForge
==========================================================
Handles:
- User preferences
- Model settings
- Processing configurations
- Saved presets
"""

import os
import json
from pathlib import Path
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, asdict, field
from datetime import datetime


# ============================================================
# Configuration Data Classes
# ============================================================

@dataclass
class ProcessingConfig:
    """Configuration for PDF processing"""
    output_type: str = "vanilla_html"  # vanilla_html | node_js
    processing_mode: str = "single_file"  # single_file | multiple_files | folder
    course_structure: str = "one_course_per_file"  # one_course_per_file | one_unified_course
    data_policy: str = "book_only"  # book_only | book_plus_general_knowledge
    is_update: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ProcessingConfig':
        return cls(
            output_type=data.get("output_type", "vanilla_html"),
            processing_mode=data.get("processing_mode", "single_file"),
            course_structure=data.get("course_structure", "one_course_per_file"),
            data_policy=data.get("data_policy", "book_only"),
            is_update=data.get("is_update", False)
        )


@dataclass
class ModelConfig:
    """Configuration for AI model"""
    model_name: str = "qwen-7b-q5"
    max_tokens: int = 8192
    temperature: float = 0.7
    top_p: float = 0.9
    repeat_penalty: float = 1.1
    n_ctx: int = 8192
    n_gpu_layers: int = 35
    n_threads: int = 6
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ModelConfig':
        return cls(
            model_name=data.get("model_name", "qwen-7b-q5"),
            max_tokens=data.get("max_tokens", 8192),
            temperature=data.get("temperature", 0.7),
            top_p=data.get("top_p", 0.9),
            repeat_penalty=data.get("repeat_penalty", 1.1),
            n_ctx=data.get("n_ctx", 8192),
            n_gpu_layers=data.get("n_gpu_layers", 35),
            n_threads=data.get("n_threads", 6)
        )


@dataclass
class AppConfig:
    """Main application configuration"""
    processing: ProcessingConfig = field(default_factory=ProcessingConfig)
    model: ModelConfig = field(default_factory=ModelConfig)
    language: str = "auto"  # auto | ar | en
    theme: str = "light"  # light | dark
    output_directory: str = "courses_output"
    models_directory: str = "models"
    last_used_model: str = ""
    recent_files: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "processing": self.processing.to_dict(),
            "model": self.model.to_dict(),
            "language": self.language,
            "theme": self.theme,
            "output_directory": self.output_directory,
            "models_directory": self.models_directory,
            "last_used_model": self.last_used_model,
            "recent_files": self.recent_files
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'AppConfig':
        return cls(
            processing=ProcessingConfig.from_dict(data.get("processing", {})),
            model=ModelConfig.from_dict(data.get("model", {})),
            language=data.get("language", "auto"),
            theme=data.get("theme", "light"),
            output_directory=data.get("output_directory", "courses_output"),
            models_directory=data.get("models_directory", "models"),
            last_used_model=data.get("last_used_model", ""),
            recent_files=data.get("recent_files", [])
        )


# ============================================================
# Config Manager Class
# ============================================================

class ConfigManager:
    """
    Manages application configuration with file persistence
    """
    
    DEFAULT_CONFIG_FILENAME = "courseforge_config.json"
    
    # Available presets
    PRESETS = {
        "quick_course": {
            "name": "Quick Course (Fast)",
            "description": "Generate a quick course with minimal AI enhancement",
            "config": ProcessingConfig(
                output_type="vanilla_html",
                processing_mode="single_file",
                course_structure="one_course_per_file",
                data_policy="book_only"
            )
        },
        "detailed_course": {
            "name": "Detailed Course (Quality)",
            "description": "Generate a comprehensive course with AI enhancements",
            "config": ProcessingConfig(
                output_type="vanilla_html",
                processing_mode="single_file",
                course_structure="one_course_per_file",
                data_policy="book_plus_general_knowledge"
            )
        },
        "batch_processing": {
            "name": "Batch Processing",
            "description": "Process multiple files, one course per file",
            "config": ProcessingConfig(
                output_type="vanilla_html",
                processing_mode="multiple_files",
                course_structure="one_course_per_file",
                data_policy="book_only"
            )
        },
        "unified_course": {
            "name": "Unified Course",
            "description": "Combine multiple files into one comprehensive course",
            "config": ProcessingConfig(
                output_type="vanilla_html",
                processing_mode="folder",
                course_structure="one_unified_course",
                data_policy="book_plus_general_knowledge"
            )
        },
        "nodejs_project": {
            "name": "Node.js Project",
            "description": "Generate a Node.js project structure",
            "config": ProcessingConfig(
                output_type="node_js",
                processing_mode="folder",
                course_structure="one_unified_course",
                data_policy="book_only"
            )
        }
    }
    
    def __init__(self, config_path: str = None):
        """
        Initialize config manager
        
        Args:
            config_path: Path to config file (uses default if None)
        """
        if config_path is None:
            # Use default path in user's home directory
            config_dir = Path.home() / ".courseforge"
            config_dir.mkdir(exist_ok=True)
            config_path = config_dir / self.DEFAULT_CONFIG_FILENAME
        
        self.config_path = Path(config_path)
        self.config: AppConfig = self._load_config()
    
    def _load_config(self) -> AppConfig:
        """Load configuration from file"""
        if self.config_path.exists():
            try:
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                return AppConfig.from_dict(data)
            except Exception as e:
                print(f"Warning: Could not load config: {e}")
                print("Using default configuration")
        
        return AppConfig()
    
    def save_config(self) -> bool:
        """Save configuration to file"""
        try:
            self.config_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(self.config.to_dict(), f, indent=2, ensure_ascii=False)
            
            return True
        except Exception as e:
            print(f"Error saving config: {e}")
            return False
    
    def get_processing_config(self) -> ProcessingConfig:
        """Get current processing configuration"""
        return self.config.processing
    
    def set_processing_config(self, config: ProcessingConfig):
        """Set processing configuration"""
        self.config.processing = config
        self.save_config()
    
    def get_model_config(self) -> ModelConfig:
        """Get current model configuration"""
        return self.config.model
    
    def set_model_config(self, config: ModelConfig):
        """Set model configuration"""
        self.config.model = config
        self.save_config()
    
    def apply_preset(self, preset_name: str) -> bool:
        """Apply a preset configuration"""
        if preset_name in self.PRESETS:
            preset = self.PRESETS[preset_name]
            self.config.processing = preset["config"]
            self.save_config()
            return True
        return False
    
    def get_preset(self, preset_name: str) -> Optional[ProcessingConfig]:
        """Get a preset configuration without applying it"""
        if preset_name in self.PRESETS:
            return self.PRESETS[preset_name]["config"]
        return None
    
    def list_presets(self) -> List[Dict[str, str]]:
        """List all available presets"""
        return [
            {
                "id": key,
                "name": value["name"],
                "description": value["description"]
            }
            for key, value in self.PRESETS.items()
        ]
    
    def add_recent_file(self, file_path: str):
        """Add a file to recent files list"""
        if file_path in self.config.recent_files:
            self.config.recent_files.remove(file_path)
        
        self.config.recent_files.insert(0, file_path)
        
        # Keep only last 10 files
        self.config.recent_files = self.config.recent_files[:10]
        
        self.save_config()
    
    def get_recent_files(self) -> List[str]:
        """Get list of recent files"""
        return self.config.recent_files
    
    def clear_recent_files(self):
        """Clear recent files list"""
        self.config.recent_files = []
        self.save_config()
    
    def set_theme(self, theme: str):
        """Set UI theme"""
        self.config.theme = theme
        self.save_config()
    
    def set_language(self, language: str):
        """Set UI language"""
        self.config.language = language
        self.save_config()
    
    def set_output_directory(self, directory: str):
        """Set default output directory"""
        self.config.output_directory = directory
        self.save_config()
    
    def set_models_directory(self, directory: str):
        """Set models directory"""
        self.config.models_directory = directory
        self.save_config()
    
    def reset_to_defaults(self):
        """Reset all configuration to defaults"""
        self.config = AppConfig()
        self.save_config()
    
    def export_config(self, export_path: str) -> bool:
        """Export configuration to a file"""
        try:
            with open(export_path, 'w', encoding='utf-8') as f:
                json.dump(self.config.to_dict(), f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            print(f"Error exporting config: {e}")
            return False
    
    def import_config(self, import_path: str) -> bool:
        """Import configuration from a file"""
        try:
            with open(import_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            self.config = AppConfig.from_dict(data)
            self.save_config()
            return True
        except Exception as e:
            print(f"Error importing config: {e}")
            return False


# ============================================================
# Validation Helpers
# ============================================================

def validate_processing_config(config: Dict[str, Any]) -> List[str]:
    """
    Validate processing configuration
    
    Returns:
        List of validation errors (empty if valid)
    """
    errors = []
    
    # Validate output_type
    valid_output_types = ["vanilla_html", "node_js"]
    if config.get("output_type") not in valid_output_types:
        errors.append(f"Invalid output_type. Must be one of: {valid_output_types}")
    
    # Validate processing_mode
    valid_modes = ["single_file", "multiple_files", "folder"]
    if config.get("processing_mode") not in valid_modes:
        errors.append(f"Invalid processing_mode. Must be one of: {valid_modes}")
    
    # Validate course_structure
    valid_structures = ["one_course_per_file", "one_unified_course"]
    if config.get("course_structure") not in valid_structures:
        errors.append(f"Invalid course_structure. Must be one of: {valid_structures}")
    
    # Validate data_policy
    valid_policies = ["book_only", "book_plus_general_knowledge"]
    if config.get("data_policy") not in valid_policies:
        errors.append(f"Invalid data_policy. Must be one of: {valid_policies}")
    
    return errors


def validate_model_config(config: Dict[str, Any]) -> List[str]:
    """
    Validate model configuration
    
    Returns:
        List of validation errors (empty if valid)
    """
    errors = []
    
    # Validate temperature
    temp = config.get("temperature", 0.7)
    if not 0 <= temp <= 2:
        errors.append("Temperature must be between 0 and 2")
    
    # Validate max_tokens
    max_tokens = config.get("max_tokens", 8192)
    if not 1 <= max_tokens <= 32768:
        errors.append("max_tokens must be between 1 and 32768")
    
    # Validate top_p
    top_p = config.get("top_p", 0.9)
    if not 0 <= top_p <= 1:
        errors.append("top_p must be between 0 and 1")
    
    # Validate repeat_penalty
    repeat_penalty = config.get("repeat_penalty", 1.1)
    if not 1 <= repeat_penalty <= 2:
        errors.append("repeat_penalty must be between 1 and 2")
    
    return errors


# ============================================================
# CLI Interface
# ============================================================

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="CourseForge Config Manager")
    parser.add_argument("--show", action="store_true", help="Show current config")
    parser.add_argument("--reset", action="store_true", help="Reset to defaults")
    parser.add_argument("--presets", action="store_true", help="List available presets")
    parser.add_argument("--apply-preset", type=str, help="Apply a preset")
    parser.add_argument("--export", type=str, help="Export config to file")
    parser.add_argument("--import", type=str, dest="import_config", help="Import config from file")
    
    args = parser.parse_args()
    
    manager = ConfigManager()
    
    if args.show:
        print("Current Configuration:")
        print(json.dumps(manager.config.to_dict(), indent=2))
    
    elif args.reset:
        manager.reset_to_defaults()
        print("Configuration reset to defaults")
    
    elif args.presets:
        print("Available Presets:")
        for preset in manager.list_presets():
            print(f"  - {preset['id']}: {preset['name']}")
            print(f"    {preset['description']}")
    
    elif args.apply_preset:
        if manager.apply_preset(args.apply_preset):
            print(f"Applied preset: {args.apply_preset}")
        else:
            print(f"Unknown preset: {args.apply_preset}")
    
    elif args.export:
        if manager.export_config(args.export):
            print(f"Config exported to: {args.export}")
        else:
            print("Export failed")
    
    elif args.import_config:
        if manager.import_config(args.import_config):
            print(f"Config imported from: {args.import_config}")
        else:
            print("Import failed")
    
    else:
        parser.print_help()
