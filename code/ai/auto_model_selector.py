"""
Auto Model Selector - Tries multiple Ollama models to find the best one
"""

import requests
import json
from typing import List, Dict, Optional


class AutoModelSelector:
    """Automatically selects the best available Ollama model"""
    
    # Priority order for vision tasks (best first)
    VISION_MODELS = [
        "llama3.2-vision",    # Best for Arabic
        "minicpm-v",          # Good Arabic support
        "llava",              # Fallback vision
    ]
    
    # Priority for text tasks
    TEXT_MODELS = [
        "llama3.1:8b",
        "glm-4.7-flash",
        "qwen2.5-coder:7b",
    ]
    
    def __init__(self, base_url: str = "http://localhost:11434"):
        self.base_url = base_url
        self.available_models = self._get_available_models()
        
    def _get_available_models(self) -> List[str]:
        """Get list of available Ollama models"""
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=10)
            if response.status_code == 200:
                models = response.json().get("models", [])
                return [m["name"] for m in models]
        except Exception as e:
            print(f"Error getting models: {e}")
        return []
    
    def get_best_vision_model(self) -> Optional[str]:
        """Get the best available vision model"""
        for model in self.VISION_MODELS:
            if model in self.available_models:
                print(f"[OK] Using vision model: {model}")
                return model
        
        # Check if any model contains "vision" or "llava"
        for model in self.available_models:
            if "vision" in model.lower() or "llava" in model.lower():
                print(f"[OK] Using vision model: {model}")
                return model
        
        print(f"[WARN] No vision model found!")
        print(f"  Available: {self.available_models}")
        return None
    
    def get_best_text_model(self) -> Optional[str]:
        """Get the best available text model"""
        for model in self.TEXT_MODELS:
            if model in self.available_models:
                return model
        return self.available_models[0] if self.available_models else None
    
    def test_model(self, model: str, test_prompt: str = "Hello") -> bool:
        """Test if a model works"""
        try:
            response = requests.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": model,
                    "prompt": test_prompt,
                    "stream": False,
                    "options": {"num_predict": 10}
                },
                timeout=30
            )
            return response.status_code == 200
        except Exception as e:
            print(f"Model {model} failed: {e}")
            return False
    
    def print_status(self):
        """Print available models and recommendations"""
        print("\n" + "="*50)
        print("Available Ollama Models")
        print("="*50)
        
        vision_available = []
        text_available = []
        
        for model in self.available_models:
            if "vision" in model.lower() or "llava" in model.lower() or "minicpm" in model.lower():
                vision_available.append(model)
            else:
                text_available.append(model)
        
        print("\nVision Models:")
        if vision_available:
            for m in vision_available:
                print(f"   [OK] {m}")
        else:
            print("   [NONE]")
        
        print("\nText Models:")
        for m in text_available:
            print(f"   [OK] {m}")
        
        print("\n" + "="*50)
        
        best_vision = self.get_best_vision_model()
        if best_vision:
            print(f"Recommended: {best_vision}")
        else:
            print("No vision model! Pull one with:")
            print("   ollama pull llama3.2-vision")
        
        print("="*50 + "\n")


def main():
    """Test available models"""
    selector = AutoModelSelector()
    selector.print_status()
    
    # Test vision model
    vision_model = selector.get_best_vision_model()
    if vision_model:
        print(f"Testing {vision_model}...")
        if selector.test_model(vision_model, "ما اسمك؟"):
            print(f"[OK] {vision_model} works!")
        else:
            print(f"[FAIL] {vision_model} failed")
    else:
        print("[FAIL] No vision model available")


if __name__ == "__main__":
    main()
