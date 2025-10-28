"""
Query Generation Model using Transformers
Based on T5 or CodeT5 for text-to-query generation
"""

import torch
import torch.nn as nn
from transformers import (
    T5Tokenizer, T5ForConditionalGeneration,
    AutoTokenizer, AutoModelForSeq2SeqLM
)
from typing import List, Dict, Any, Optional
import json
from pathlib import Path


class QueryGenerationModel:
    """
    Neural model for generating database queries from natural language
    Uses T5/CodeT5 transformer architecture
    """

    def __init__(self, model_name: str = "t5-base",
                 max_length: int = 512,
                 device: str = None):
        """
        Initialize the query generation model

        Args:
            model_name: Pretrained model name (t5-base, t5-small, codet5-base)
            max_length: Maximum sequence length
            device: Device to use (cuda/cpu)
        """
        self.model_name = model_name
        self.max_length = max_length

        # Determine device
        if device is None:
            self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        else:
            self.device = torch.device(device)

        print(f"[Query Model] Using device: {self.device}")
        print(f"[Query Model] Loading model: {model_name}")

        # Load tokenizer and model
        self._load_model()

        # Move model to device
        self.model.to(self.device)

        print(f"[Query Model] Model loaded successfully")

    def _load_model(self):
        """Load pretrained model and tokenizer"""
        try:
            if 'codet5' in self.model_name.lower():
                # Use CodeT5 for code generation
                self.tokenizer = AutoTokenizer.from_pretrained(self.model_name)
                self.model = AutoModelForSeq2SeqLM.from_pretrained(self.model_name)
            else:
                # Use T5
                self.tokenizer = T5Tokenizer.from_pretrained(self.model_name)
                self.model = T5ForConditionalGeneration.from_pretrained(self.model_name)

        except Exception as e:
            print(f"Error loading model: {e}")
            print("Falling back to t5-small...")
            self.model_name = "t5-small"
            self.tokenizer = T5Tokenizer.from_pretrained("t5-small")
            self.model = T5ForConditionalGeneration.from_pretrained("t5-small")

    def generate_query(self, natural_language: str,
                      database_type: str = "sql",
                      num_beams: int = 5,
                      temperature: float = 0.7,
                      top_k: int = 50,
                      top_p: float = 0.95) -> str:
        """
        Generate query from natural language

        Args:
            natural_language: Input natural language query
            database_type: Type of database (sql, mongodb)
            num_beams: Number of beams for beam search
            temperature: Sampling temperature
            top_k: Top-k sampling
            top_p: Top-p (nucleus) sampling

        Returns:
            Generated query string
        """
        # Format input with database type prefix
        input_text = f"translate to {database_type}: {natural_language}"

        # Tokenize input
        inputs = self.tokenizer(
            input_text,
            return_tensors="pt",
            max_length=self.max_length,
            truncation=True,
            padding=True
        ).to(self.device)

        # Generate
        with torch.no_grad():
            outputs = self.model.generate(
                **inputs,
                max_length=self.max_length,
                num_beams=num_beams,
                temperature=temperature,
                top_k=top_k,
                top_p=top_p,
                do_sample=True if temperature > 0 else False,
                early_stopping=True
            )

        # Decode output
        generated_query = self.tokenizer.decode(outputs[0], skip_special_tokens=True)

        return generated_query

    def generate_batch(self, queries: List[str],
                      database_type: str = "sql",
                      batch_size: int = 8) -> List[str]:
        """
        Generate queries for batch of inputs

        Args:
            queries: List of natural language queries
            database_type: Type of database
            batch_size: Batch size for processing

        Returns:
            List of generated queries
        """
        results = []

        for i in range(0, len(queries), batch_size):
            batch = queries[i:i + batch_size]

            # Format inputs
            input_texts = [f"translate to {database_type}: {q}" for q in batch]

            # Tokenize
            inputs = self.tokenizer(
                input_texts,
                return_tensors="pt",
                max_length=self.max_length,
                truncation=True,
                padding=True
            ).to(self.device)

            # Generate
            with torch.no_grad():
                outputs = self.model.generate(
                    **inputs,
                    max_length=self.max_length,
                    num_beams=5,
                    early_stopping=True
                )

            # Decode outputs
            for output in outputs:
                generated = self.tokenizer.decode(output, skip_special_tokens=True)
                results.append(generated)

        return results

    def save_model(self, save_dir: str):
        """Save model and tokenizer"""
        save_path = Path(save_dir)
        save_path.mkdir(parents=True, exist_ok=True)

        print(f"[Query Model] Saving model to {save_path}")

        # Save model and tokenizer
        self.model.save_pretrained(save_path)
        self.tokenizer.save_pretrained(save_path)

        # Save configuration
        config = {
            'model_name': self.model_name,
            'max_length': self.max_length,
            'device': str(self.device)
        }

        with open(save_path / 'config.json', 'w') as f:
            json.dump(config, f, indent=2)

        print(f"[Query Model] Model saved successfully")

    @classmethod
    def load_model(cls, model_dir: str) -> 'QueryGenerationModel':
        """Load saved model"""
        model_path = Path(model_dir)

        print(f"[Query Model] Loading model from {model_path}")

        # Load configuration
        with open(model_path / 'config.json', 'r') as f:
            config = json.load(f)

        # Create model instance
        model = cls(
            model_name=str(model_path),  # Load from directory
            max_length=config['max_length']
        )

        print(f"[Query Model] Model loaded successfully")

        return model

    def get_model_info(self) -> Dict[str, Any]:
        """Get model information"""
        return {
            'model_name': self.model_name,
            'max_length': self.max_length,
            'device': str(self.device),
            'num_parameters': sum(p.numel() for p in self.model.parameters()),
            'trainable_parameters': sum(p.numel() for p in self.model.parameters() if p.requires_grad)
        }

    def set_training_mode(self, mode: bool = True):
        """Set model to training or evaluation mode"""
        if mode:
            self.model.train()
        else:
            self.model.eval()

    def __repr__(self) -> str:
        """String representation"""
        return f"QueryGenerationModel(model={self.model_name}, device={self.device})"
