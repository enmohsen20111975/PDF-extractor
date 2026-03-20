#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI Module - Local AI clients and utilities
==========================================
Provides local AI capabilities using llama-cpp-python
No external server required - runs entirely in-process
"""

from .local_ai_client import (
    LocalAIClient,
    LocalEmbeddings,
    LocalAICourseBuilder,
    ModelConfig,
    list_available_models,
    download_model,
    LLAMA_CPP_AVAILABLE,
    SENTENCE_TRANSFORMERS_AVAILABLE
)

__all__ = [
    "LocalAIClient",
    "LocalEmbeddings", 
    "LocalAICourseBuilder",
    "ModelConfig",
    "list_available_models",
    "download_model",
    "LLAMA_CPP_AVAILABLE",
    "SENTENCE_TRANSFORMERS_AVAILABLE"
]
