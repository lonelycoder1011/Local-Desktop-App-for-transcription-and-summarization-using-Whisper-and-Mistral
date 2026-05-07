#!/usr/bin/env python3
"""Simple test to check sentence-transformers import."""

print("Testing sentence-transformers import...")

try:
    import sentence_transformers
    print(f"✓ sentence_transformers module imported: {sentence_transformers.__version__}")
except ImportError as e:
    print(f"✗ Failed to import sentence_transformers: {e}")

try:
    from sentence_transformers import SentenceTransformer
    print("✓ SentenceTransformer class imported")
except ImportError as e:
    print(f"✗ Failed to import SentenceTransformer: {e}")

try:
    from sentence_transformers.util import cos_sim
    print("✓ sentence_transformers.util imported")
except ImportError as e:
    print(f"✗ Failed to import sentence_transformers.util: {e}")

print("\nTesting model creation...")
try:
    model = SentenceTransformer('all-MiniLM-L6-v2')
    print("✓ Model created successfully")
except Exception as e:
    print(f"✗ Failed to create model: {e}")
