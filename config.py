"""
Configuration Module for Neural Data Visualization Platform
==========================================================

Central configuration for paths, settings, and constants.
"""

import os
from pathlib import Path

# Base paths
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "Data"
OUTPUT_DIR = BASE_DIR / "output"
CACHE_DIR = BASE_DIR / ".cache"

# Ensure output directories exist
OUTPUT_DIR.mkdir(exist_ok=True)
CACHE_DIR.mkdir(exist_ok=True)

# Data structure constants
NEURAL_DATA_SUBDIR = "001P-I"  # Neural activity data directory name
POSITION_DATA_SUBDIR = "TR-BSL"  # Position/tracking data directory name
ANIMAL_METADATA_FILENAME = "{animal_id}.yaml"  # Animal-level metadata
SESSION_METADATA_FILENAME = "{date}.yaml"  # Session-level metadata

# File naming patterns
NEURAL_DATA_PATTERN = "*_photon.npy"
POSITION_DATA_PATTERN = "*_position.npy"

# Neural data settings
NEURAL_SAMPLING_RATE = 20  # Hz, default from metadata
NEURAL_DATA_TYPE = "1P"  # 1-photon calcium imaging

# Behavioral data settings
DEFAULT_BINNING_SIZE = 0.05  # meters, for spatial binning
DEFAULT_ENV_DIMENSIONS = [0.8, 0.8]  # meters, [width, height]

# Visualization settings
FIGURE_DPI = 300
FIGURE_FORMAT = "png"
COLORMAP_NEURAL = "viridis"
COLORMAP_SPATIAL = "jet"
COLORMAP_HEATMAP = "RdYlBu_r"

# Plot dimensions
DEFAULT_FIGURE_SIZE = (10, 6)
RASTER_FIGURE_SIZE = (12, 8)
SPATIAL_FIGURE_SIZE = (8, 8)

# Analysis parameters
PCA_N_COMPONENTS = 10
UMAP_N_COMPONENTS = 2
UMAP_N_NEIGHBORS = 15
UMAP_MIN_DIST = 0.1

# Place cell analysis
PLACE_CELL_THRESHOLD = 0.5  # bits, spatial information threshold
GRID_CELL_AUTOCORR_THRESHOLD = 0.3
SPATIAL_BIN_SIZE = 0.025  # meters

# Web application settings
DASH_HOST = "127.0.0.1"
DASH_PORT = 8050
DASH_DEBUG = True
CACHE_TIMEOUT = 300  # seconds

# Performance settings
USE_MULTIPROCESSING = True
N_JOBS = -1  # Use all available cores
CHUNK_SIZE = 1000  # For processing large datasets

# Logging
LOG_LEVEL = "INFO"
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

# Data validation
MAX_TIME_MISMATCH = (
    100  # frames, maximum acceptable mismatch between neural and position data
)
MIN_SESSION_DURATION = 60  # seconds
MAX_NEURAL_FIRING_RATE = 10  # Hz, sanity check

# Export settings
EXPORT_FORMATS = ["png", "svg", "pdf", "html"]
DEFAULT_EXPORT_FORMAT = "png"

# Color schemes for visualization
COLOR_SCHEMES = {
    "neural": ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd"],
    "spatial": ["#e41a1c", "#377eb8", "#4daf4a", "#984ea3", "#ff7f00"],
    "heatmap": [
        "#313695",
        "#4575b4",
        "#74add1",
        "#abd9e9",
        "#e0f3f8",
        "#ffffbf",
        "#fee090",
        "#fdae61",
        "#f46d43",
        "#d73027",
    ],
}

# Scientific references (for documentation)
REFERENCES = {
    "spatial_information": "Skaggs et al. (1996) - Theta sequences and experience-dependent modification",
    "place_cells": "O'Keefe & Dostrovsky (1971) - The hippocampus as a spatial map",
    "grid_cells": "Hafting et al. (2005) - Microstructure of a spatial map in the entorhinal cortex",
    "umap": "McInnes et al. (2018) - UMAP: Uniform Manifold Approximation and Projection",
    "pca": "Jolliffe & Cadima (2016) - Principal component analysis: a review",
}

# File type associations
FILE_TYPES = {
    "neural": [".npy", ".mat", ".h5"],
    "position": [".npy", ".csv", ".mat"],
    "metadata": [".yaml", ".yml", ".json"],
}

# Metadata schema (expected fields)
ANIMAL_METADATA_SCHEMA = ["animal_id", "dob", "expt_pipeline", "condition", "comment"]

SESSION_METADATA_SCHEMA = ["date", "tasks_metadata"]

TASK_METADATA_SCHEMA = {
    "neural_metadata": [
        "method",
        "area",
        "setup",
        "preprocessing",
        "processing",
        "fps",
    ],
    "behavior_metadata": [
        "setup",
        "preprocessing",
        "binning_size",
        "stimulus_type",
        "environment_dimensions",
        "cue_card_location",
    ],
}


def get_data_path(
    animal_id: str, date: str = None, task: str = None, data_type: str = None
) -> Path:
    """
    Construct path to data based on hierarchy.

    Parameters
    ----------
    animal_id : str
        Animal identifier
    date : str, optional
        Session date (YYYYMMDD format)
    task : str, optional
        Task identifier
    data_type : str, optional
        Either 'neural' or 'position'

    Returns
    -------
    Path
        Constructed path
    """
    path = DATA_DIR / animal_id

    if date:
        path = path / date

    if task:
        path = path / task

    if data_type:
        if data_type == "neural":
            path = path / NEURAL_DATA_SUBDIR
        elif data_type == "position":
            path = path / POSITION_DATA_SUBDIR

    return path


def get_output_path(filename: str, subdir: str = None) -> Path:
    """
    Construct path for output files.

    Parameters
    ----------
    filename : str
        Output filename
    subdir : str, optional
        Subdirectory within output folder

    Returns
    -------
    Path
        Output file path
    """
    if subdir:
        output_path = OUTPUT_DIR / subdir
        output_path.mkdir(parents=True, exist_ok=True)
        return output_path / filename
    return OUTPUT_DIR / filename


# Validation functions
def validate_animal_id(animal_id: str) -> bool:
    """Check if animal_id follows expected format."""
    return animal_id.startswith("DON-") and len(animal_id) > 4


def validate_date_format(date_str: str) -> bool:
    """Check if date string is in YYYYMMDD format."""
    return len(date_str) == 8 and date_str.isdigit()


def validate_neural_data_shape(data_shape: tuple) -> bool:
    """Validate neural data has expected 2D shape [frames, cells]."""
    return len(data_shape) == 2 and all(dim > 0 for dim in data_shape)


def validate_position_data_shape(data_shape: tuple) -> bool:
    """Validate position data has expected shape [frames, 2] for (x, y)."""
    return len(data_shape) == 2 and data_shape[1] == 2 and data_shape[0] > 0
