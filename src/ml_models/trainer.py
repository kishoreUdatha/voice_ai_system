"""
Model Training Pipeline for Query Generation
"""

import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader
from transformers import AdamW, get_linear_schedule_with_warmup
from typing import List, Dict, Any, Optional
import json
from pathlib import Path
from tqdm import tqdm
import numpy as np


class QueryDataset(Dataset):
    """Dataset for query generation training"""

    def __init__(self, data: List[Dict[str, str]], tokenizer, max_length: int = 512):
        """
        Initialize dataset

        Args:
            data: List of {input, output} dictionaries
            tokenizer: Tokenizer instance
            max_length: Maximum sequence length
        """
        self.data = data
        self.tokenizer = tokenizer
        self.max_length = max_length

    def __len__(self) -> int:
        return len(self.data)

    def __getitem__(self, idx: int) -> Dict[str, torch.Tensor]:
        item = self.data[idx]

        # Get database type if available
        db_type = item.get('database_type', 'sql')

        # Format input with prefix
        input_text = f"translate to {db_type}: {item['input']}"
        target_text = item['output']

        # Tokenize input
        input_encoding = self.tokenizer(
            input_text,
            max_length=self.max_length,
            padding='max_length',
            truncation=True,
            return_tensors='pt'
        )

        # Tokenize target
        target_encoding = self.tokenizer(
            target_text,
            max_length=self.max_length,
            padding='max_length',
            truncation=True,
            return_tensors='pt'
        )

        # Prepare labels (replace padding token id with -100 for loss calculation)
        labels = target_encoding['input_ids'].clone()
        labels[labels == self.tokenizer.pad_token_id] = -100

        return {
            'input_ids': input_encoding['input_ids'].squeeze(),
            'attention_mask': input_encoding['attention_mask'].squeeze(),
            'labels': labels.squeeze()
        }


class QueryModelTrainer:
    """
    Trainer for query generation model
    """

    def __init__(self, model, tokenizer,
                 train_data: List[Dict[str, str]],
                 val_data: List[Dict[str, str]],
                 output_dir: str = "models/query_model",
                 batch_size: int = 8,
                 learning_rate: float = 5e-5,
                 num_epochs: int = 10,
                 max_length: int = 512,
                 gradient_accumulation_steps: int = 1,
                 warmup_steps: int = 500,
                 logging_steps: int = 100,
                 save_steps: int = 1000):
        """
        Initialize trainer

        Args:
            model: Model instance
            tokenizer: Tokenizer instance
            train_data: Training data
            val_data: Validation data
            output_dir: Directory to save models
            batch_size: Training batch size
            learning_rate: Learning rate
            num_epochs: Number of training epochs
            max_length: Maximum sequence length
            gradient_accumulation_steps: Gradient accumulation steps
            warmup_steps: Warmup steps for scheduler
            logging_steps: Steps between logging
            save_steps: Steps between model saves
        """
        self.model = model
        self.tokenizer = tokenizer
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.batch_size = batch_size
        self.learning_rate = learning_rate
        self.num_epochs = num_epochs
        self.max_length = max_length
        self.gradient_accumulation_steps = gradient_accumulation_steps
        self.warmup_steps = warmup_steps
        self.logging_steps = logging_steps
        self.save_steps = save_steps

        # Create datasets
        self.train_dataset = QueryDataset(train_data, tokenizer, max_length)
        self.val_dataset = QueryDataset(val_data, tokenizer, max_length)

        # Create dataloaders
        self.train_loader = DataLoader(
            self.train_dataset,
            batch_size=batch_size,
            shuffle=True,
            num_workers=0  # Set to 0 for Windows compatibility
        )

        self.val_loader = DataLoader(
            self.val_dataset,
            batch_size=batch_size,
            shuffle=False,
            num_workers=0
        )

        # Setup optimizer and scheduler
        self._setup_training()

        # Training history
        self.history = {
            'train_loss': [],
            'val_loss': [],
            'learning_rates': []
        }

        print(f"[Trainer] Initialized")
        print(f"  Training samples: {len(self.train_dataset)}")
        print(f"  Validation samples: {len(self.val_dataset)}")
        print(f"  Batch size: {batch_size}")
        print(f"  Learning rate: {learning_rate}")
        print(f"  Epochs: {num_epochs}")

    def _setup_training(self):
        """Setup optimizer and scheduler"""
        # Optimizer
        self.optimizer = AdamW(
            self.model.parameters(),
            lr=self.learning_rate,
            weight_decay=0.01
        )

        # Calculate total training steps
        total_steps = len(self.train_loader) * self.num_epochs // self.gradient_accumulation_steps

        # Scheduler
        self.scheduler = get_linear_schedule_with_warmup(
            self.optimizer,
            num_warmup_steps=self.warmup_steps,
            num_training_steps=total_steps
        )

        print(f"  Total training steps: {total_steps}")
        print(f"  Warmup steps: {self.warmup_steps}")

    def train(self):
        """Run training loop"""
        print("\n" + "="*80)
        print("  STARTING TRAINING")
        print("="*80 + "\n")

        global_step = 0
        best_val_loss = float('inf')

        for epoch in range(self.num_epochs):
            print(f"\nEpoch {epoch + 1}/{self.num_epochs}")
            print("-" * 80)

            # Training
            train_loss = self._train_epoch(epoch, global_step)
            self.history['train_loss'].append(train_loss)

            # Validation
            val_loss = self._validate_epoch(epoch)
            self.history['val_loss'].append(val_loss)

            print(f"\nEpoch {epoch + 1} Summary:")
            print(f"  Train Loss: {train_loss:.4f}")
            print(f"  Val Loss: {val_loss:.4f}")

            # Save best model
            if val_loss < best_val_loss:
                best_val_loss = val_loss
                self.save_model(f"best_model_epoch_{epoch+1}")
                print(f"  ✓ New best model saved! (val_loss: {val_loss:.4f})")

            # Save checkpoint
            if (epoch + 1) % 2 == 0:
                self.save_model(f"checkpoint_epoch_{epoch+1}")

            global_step += len(self.train_loader)

        print("\n" + "="*80)
        print("  TRAINING COMPLETE")
        print("="*80)
        print(f"\nBest validation loss: {best_val_loss:.4f}")

        # Save final model
        self.save_model("final_model")

        # Save training history
        self._save_history()

        return self.history

    def _train_epoch(self, epoch: int, global_step: int) -> float:
        """Train for one epoch"""
        self.model.train()
        total_loss = 0
        num_batches = 0

        progress_bar = tqdm(self.train_loader, desc=f"Training Epoch {epoch+1}")

        for step, batch in enumerate(progress_bar):
            # Move batch to device
            batch = {k: v.to(self.model.device) for k, v in batch.items()}

            # Forward pass
            outputs = self.model(
                input_ids=batch['input_ids'],
                attention_mask=batch['attention_mask'],
                labels=batch['labels']
            )

            loss = outputs.loss

            # Normalize loss for gradient accumulation
            loss = loss / self.gradient_accumulation_steps

            # Backward pass
            loss.backward()

            total_loss += loss.item() * self.gradient_accumulation_steps

            # Update weights
            if (step + 1) % self.gradient_accumulation_steps == 0:
                torch.nn.utils.clip_grad_norm_(self.model.parameters(), max_norm=1.0)
                self.optimizer.step()
                self.scheduler.step()
                self.optimizer.zero_grad()

                # Log learning rate
                current_lr = self.scheduler.get_last_lr()[0]
                self.history['learning_rates'].append(current_lr)

            num_batches += 1

            # Update progress bar
            progress_bar.set_postfix({
                'loss': f'{total_loss/num_batches:.4f}',
                'lr': f'{self.scheduler.get_last_lr()[0]:.2e}'
            })

            # Logging
            if (global_step + step) % self.logging_steps == 0:
                avg_loss = total_loss / num_batches
                print(f"\n  Step {global_step + step}: loss={avg_loss:.4f}")

        return total_loss / num_batches

    def _validate_epoch(self, epoch: int) -> float:
        """Validate for one epoch"""
        self.model.eval()
        total_loss = 0
        num_batches = 0

        progress_bar = tqdm(self.val_loader, desc=f"Validation Epoch {epoch+1}")

        with torch.no_grad():
            for batch in progress_bar:
                # Move batch to device
                batch = {k: v.to(self.model.device) for k, v in batch.items()}

                # Forward pass
                outputs = self.model(
                    input_ids=batch['input_ids'],
                    attention_mask=batch['attention_mask'],
                    labels=batch['labels']
                )

                loss = outputs.loss
                total_loss += loss.item()
                num_batches += 1

                # Update progress bar
                progress_bar.set_postfix({'loss': f'{total_loss/num_batches:.4f}'})

        return total_loss / num_batches

    def save_model(self, name: str):
        """Save model checkpoint"""
        save_path = self.output_dir / name
        save_path.mkdir(parents=True, exist_ok=True)

        # Save model and tokenizer
        self.model.save_pretrained(save_path)
        self.tokenizer.save_pretrained(save_path)

        # Save training config
        config = {
            'batch_size': self.batch_size,
            'learning_rate': self.learning_rate,
            'num_epochs': self.num_epochs,
            'max_length': self.max_length
        }

        with open(save_path / 'training_config.json', 'w') as f:
            json.dump(config, f, indent=2)

        print(f"  Model saved to {save_path}")

    def _save_history(self):
        """Save training history"""
        history_path = self.output_dir / 'training_history.json'

        with open(history_path, 'w') as f:
            json.dump(self.history, f, indent=2)

        print(f"  Training history saved to {history_path}")

    def evaluate_samples(self, num_samples: int = 5):
        """Evaluate model on sample inputs"""
        print("\n" + "="*80)
        print("  SAMPLE PREDICTIONS")
        print("="*80 + "\n")

        self.model.eval()

        # Get random samples from validation set
        indices = np.random.choice(len(self.val_dataset), min(num_samples, len(self.val_dataset)), replace=False)

        for i, idx in enumerate(indices):
            item = self.val_dataset.data[idx]

            print(f"\n[Sample {i+1}]")
            print(f"Input:  {item['input']}")
            print(f"Target: {item['output']}")

            # Generate prediction
            db_type = item.get('database_type', 'sql')
            input_text = f"translate to {db_type}: {item['input']}"

            inputs = self.tokenizer(
                input_text,
                return_tensors='pt',
                max_length=self.max_length,
                truncation=True
            ).to(self.model.device)

            with torch.no_grad():
                outputs = self.model.generate(
                    **inputs,
                    max_length=self.max_length,
                    num_beams=5,
                    early_stopping=True
                )

            prediction = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
            print(f"Prediction: {prediction}")

            # Check if exact match
            if prediction.strip() == item['output'].strip():
                print("✓ EXACT MATCH")
            else:
                print("✗ Different output")

        print("\n" + "="*80)
