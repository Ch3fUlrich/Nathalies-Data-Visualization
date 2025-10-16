"""
Quick Start Guide for Neural Data Visualization Platform
=========================================================

This script helps you get started with the application.
"""

import subprocess
import sys
import os


def check_environment():
    """Check if we're in the correct conda environment."""
    env_name = os.environ.get("CONDA_DEFAULT_ENV", "")
    if env_name != "neuro-viz":
        print("⚠️  Warning: You're not in the 'neuro-viz' conda environment!")
        print("Please activate it first:")
        print("    conda activate neuro-viz")
        return False
    return True


def verify_packages():
    """Verify that all required packages are installed."""
    required = [
        "numpy",
        "scipy",
        "pandas",
        "matplotlib",
        "plotly",
        "dash",
        "yaml",
        "sklearn",
        "umap",
    ]

    missing = []
    for package in required:
        try:
            __import__(package.replace("yaml", "pyyaml"))
        except ImportError:
            missing.append(package)

    if missing:
        print(f"❌ Missing packages: {', '.join(missing)}")
        print("Please run: conda env update -f environment.yml")
        return False

    print("✓ All required packages are installed!")
    return True


def check_data_structure():
    """Check if data directory exists and has expected structure."""
    data_dir = "./Data"
    if not os.path.exists(data_dir):
        print(f"❌ Data directory not found: {data_dir}")
        return False

    # Look for at least one animal directory
    animals = [
        d
        for d in os.listdir(data_dir)
        if os.path.isdir(os.path.join(data_dir, d)) and not d.startswith(".")
    ]

    if not animals:
        print(f"❌ No animal data found in {data_dir}")
        return False

    print(
        f"✓ Found {len(animals)} animal(s): {', '.join(animals[:3])}{'...' if len(animals) > 3 else ''}"
    )
    return True


def main():
    print("=" * 60)
    print("Neural Data Visualization Platform - Quick Start")
    print("=" * 60)
    print()

    # Check environment
    if not check_environment():
        sys.exit(1)

    # Verify packages
    if not verify_packages():
        sys.exit(1)

    # Check data
    if not check_data_structure():
        sys.exit(1)

    print()
    print("=" * 60)
    print("✓ Setup Complete!")
    print("=" * 60)
    print()
    print("Next steps:")
    print("  1. Run the web application:")
    print("     python app.py")
    print()
    print("  2. Or explore data in Jupyter:")
    print("     jupyter lab")
    print()
    print("  3. For development:")
    print("     python app.py --debug")
    print()


if __name__ == "__main__":
    main()
