"""
Main Training Script for Query Generation Model
Run this script to train the model on your generated dataset
"""

import sys
from pathlib import Path
import json
import argparse

# Add src to path
sys.path.append(str(Path(__file__).parent / 'src'))

from ml_models.dataset_generator import QueryDatasetGenerator
from ml_models.query_model import QueryGenerationModel
from ml_models.trainer import QueryModelTrainer


def load_dataset(data_dir: str = "data/training_data"):
    """Load training dataset"""
    data_path = Path(data_dir)

    print("[Training] Loading dataset...")

    # Load train and validation data
    with open(data_path / 'train.json', 'r') as f:
        train_data = json.load(f)

    with open(data_path / 'val.json', 'r') as f:
        val_data = json.load(f)

    print(f"  Loaded {len(train_data)} training examples")
    print(f"  Loaded {len(val_data)} validation examples")

    return train_data, val_data


def main(args):
    """Main training function"""
    print("\n" + "="*80)
    print("  QUERY GENERATION MODEL - TRAINING PIPELINE")
    print("="*80 + "\n")

    # Step 1: Generate dataset if needed
    if args.generate_dataset:
        print("[Step 1] Generating training dataset...")
        generator = QueryDatasetGenerator(output_dir=args.data_dir)
        generator.generate_full_dataset(
            sql_examples=args.sql_examples,
            mongodb_examples=args.mongodb_examples
        )
        print("[Step 1] ✓ Dataset generation complete\n")
    else:
        print("[Step 1] Using existing dataset\n")

    # Step 2: Load dataset
    print("[Step 2] Loading dataset...")
    train_data, val_data = load_dataset(args.data_dir)
    print("[Step 2] ✓ Dataset loaded\n")

    # Step 3: Initialize model
    print("[Step 3] Initializing model...")
    model_instance = QueryGenerationModel(
        model_name=args.model_name,
        max_length=args.max_length
    )
    print("[Step 3] ✓ Model initialized\n")

    # Step 4: Initialize trainer
    print("[Step 4] Initializing trainer...")
    trainer = QueryModelTrainer(
        model=model_instance.model,
        tokenizer=model_instance.tokenizer,
        train_data=train_data,
        val_data=val_data,
        output_dir=args.output_dir,
        batch_size=args.batch_size,
        learning_rate=args.learning_rate,
        num_epochs=args.num_epochs,
        max_length=args.max_length,
        gradient_accumulation_steps=args.gradient_accumulation,
        warmup_steps=args.warmup_steps,
        logging_steps=args.logging_steps,
        save_steps=args.save_steps
    )
    print("[Step 4] ✓ Trainer initialized\n")

    # Step 5: Train model
    print("[Step 5] Training model...")
    history = trainer.train()
    print("[Step 5] ✓ Training complete\n")

    # Step 6: Evaluate samples
    print("[Step 6] Evaluating samples...")
    trainer.evaluate_samples(num_samples=10)
    print("[Step 6] ✓ Evaluation complete\n")

    print("\n" + "="*80)
    print("  TRAINING PIPELINE COMPLETE")
    print("="*80)
    print(f"\nModel saved to: {args.output_dir}")
    print(f"Final train loss: {history['train_loss'][-1]:.4f}")
    print(f"Final val loss: {history['val_loss'][-1]:.4f}")
    print("\nYou can now use the trained model for query generation!")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train Query Generation Model")

    # Dataset arguments
    parser.add_argument('--generate-dataset', action='store_true',
                       help='Generate new training dataset')
    parser.add_argument('--data-dir', type=str, default='data/training_data',
                       help='Directory for training data')
    parser.add_argument('--sql-examples', type=int, default=5000,
                       help='Number of SQL examples to generate')
    parser.add_argument('--mongodb-examples', type=int, default=2000,
                       help='Number of MongoDB examples to generate')

    # Model arguments
    parser.add_argument('--model-name', type=str, default='t5-small',
                       help='Pretrained model name (t5-small, t5-base, codet5-base)')
    parser.add_argument('--max-length', type=int, default=512,
                       help='Maximum sequence length')

    # Training arguments
    parser.add_argument('--output-dir', type=str, default='models/query_model',
                       help='Output directory for saved models')
    parser.add_argument('--batch-size', type=int, default=8,
                       help='Training batch size')
    parser.add_argument('--learning-rate', type=float, default=5e-5,
                       help='Learning rate')
    parser.add_argument('--num-epochs', type=int, default=10,
                       help='Number of training epochs')
    parser.add_argument('--gradient-accumulation', type=int, default=1,
                       help='Gradient accumulation steps')
    parser.add_argument('--warmup-steps', type=int, default=500,
                       help='Warmup steps for learning rate scheduler')
    parser.add_argument('--logging-steps', type=int, default=100,
                       help='Steps between logging')
    parser.add_argument('--save-steps', type=int, default=1000,
                       help='Steps between model saves')

    args = parser.parse_args()

    # Run training
    main(args)
