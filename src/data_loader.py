"""
Data Loader Module
=================

Load and validate neural activity and positional tracking data.

This module provides robust data loading with validation, error handling,
and time alignment checks.
"""

import sys
import numpy as np
from pathlib import Path
from typing import Dict, Tuple, Optional
import logging

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))
import config
from src.data_discovery import DataSession

# Set up logging
logging.basicConfig(level=getattr(logging, config.LOG_LEVEL), format=config.LOG_FORMAT)
logger = logging.getLogger(__name__)


class DataLoadError(Exception):
    """Custom exception for data loading errors."""

    pass


class DataLoader:
    """
    Load and validate experimental data.

    Handles loading of neural activity data and positional tracking data,
    performs validation checks, and ensures temporal alignment.
    """

    def __init__(self):
        """Initialize DataLoader."""
        logger.info("Initialized DataLoader")

    def load_session(
        self, session: DataSession, load_neural: bool = True, load_position: bool = True
    ) -> Tuple[Optional[np.ndarray], Optional[np.ndarray], Dict]:
        """
        Load data for a complete session.

        Parameters
        ----------
        session : DataSession
            Session object from data discovery
        load_neural : bool, optional
            Whether to load neural data (default True)
        load_position : bool, optional
            Whether to load position data (default True)

        Returns
        -------
        neural_data : np.ndarray or None
            Neural activity data [frames, cells]
        position_data : np.ndarray or None
            Position tracking data [frames, 2] for (x, y)
        metadata : Dict
            Combined metadata dictionary
        """
        logger.info(f"Loading session: {session}")

        neural_data = None
        position_data = None

        if load_neural and session.has_neural_data():
            neural_data = self.load_neural_data(session.neural_data_path)
            logger.info(f"Loaded neural data: shape {neural_data.shape}")

        if load_position and session.has_position_data():
            position_data = self.load_position_data(session.position_data_path)
            logger.info(f"Loaded position data: shape {position_data.shape}")

        # Combine metadata
        metadata = {
            "animal_id": session.animal_id,
            "date": session.date,
            "task": session.task,
            "fps": session.get_fps(),
            **session.animal_metadata,
            **session.task_metadata,
        }

        # Validate time alignment if both datasets loaded
        if neural_data is not None and position_data is not None:
            self._validate_time_alignment(neural_data, position_data, metadata)

        return neural_data, position_data, metadata

    def load_neural_data(self, file_path: Path) -> np.ndarray:
        """
        Load neural activity data from file.

        Parameters
        ----------
        file_path : Path
            Path to neural data file (.npy)

        Returns
        -------
        np.ndarray
            Neural activity data [frames, cells] or [cells, frames]

        Raises
        ------
        DataLoadError
            If file cannot be loaded or data is invalid
        """
        logger.debug(f"Loading neural data from: {file_path}")

        if not file_path.exists():
            raise DataLoadError(f"Neural data file not found: {file_path}")

        try:
            data = np.load(str(file_path))
        except Exception as e:
            raise DataLoadError(f"Error loading neural data: {e}")

        # Validate shape
        if not config.validate_neural_data_shape(data.shape):
            raise DataLoadError(
                f"Invalid neural data shape: {data.shape}. " f"Expected 2D array."
            )

        # Determine if data needs transposing
        # Assume longer dimension is time (frames)
        if data.shape[0] < data.shape[1]:
            logger.info(
                f"Transposing neural data from {data.shape} to {data.shape[::-1]}"
            )
            data = data.T

        # Basic sanity checks
        if np.any(np.isnan(data)):
            logger.warning(f"Neural data contains NaN values")

        if np.any(np.isinf(data)):
            logger.warning(f"Neural data contains infinite values")

        logger.debug(
            f"Neural data loaded: {data.shape[0]} frames, {data.shape[1]} cells"
        )

        return data

    def load_position_data(self, file_path: Path) -> np.ndarray:
        """
        Load positional tracking data from file.

        Parameters
        ----------
        file_path : Path
            Path to position data file (.npy)

        Returns
        -------
        np.ndarray
            Position data [frames, 2] for (x, y) coordinates

        Raises
        ------
        DataLoadError
            If file cannot be loaded or data is invalid
        """
        logger.debug(f"Loading position data from: {file_path}")

        if not file_path.exists():
            raise DataLoadError(f"Position data file not found: {file_path}")

        try:
            data = np.load(str(file_path))
        except Exception as e:
            raise DataLoadError(f"Error loading position data: {e}")

        # Validate shape
        if not config.validate_position_data_shape(data.shape):
            raise DataLoadError(
                f"Invalid position data shape: {data.shape}. "
                f"Expected [frames, 2] for (x, y) coordinates."
            )

        # Basic sanity checks
        if np.any(np.isnan(data)):
            logger.warning(
                f"Position data contains {np.sum(np.isnan(data))} NaN values"
            )

        if np.any(np.isinf(data)):
            logger.warning(f"Position data contains infinite values")

        # Check position bounds
        x_range = (np.nanmin(data[:, 0]), np.nanmax(data[:, 0]))
        y_range = (np.nanmin(data[:, 1]), np.nanmax(data[:, 1]))

        logger.debug(f"Position data loaded: {data.shape[0]} frames")
        logger.debug(f"  X range: {x_range[0]:.3f} to {x_range[1]:.3f}")
        logger.debug(f"  Y range: {y_range[0]:.3f} to {y_range[1]:.3f}")

        return data

    def _validate_time_alignment(
        self, neural_data: np.ndarray, position_data: np.ndarray, metadata: Dict
    ):
        """
        Validate that neural and position data are temporally aligned.

        Parameters
        ----------
        neural_data : np.ndarray
            Neural activity data [frames, cells]
        position_data : np.ndarray
            Position data [frames, 2]
        metadata : Dict
            Session metadata
        """
        n_neural_frames = neural_data.shape[0]
        n_position_frames = position_data.shape[0]

        frame_diff = abs(n_neural_frames - n_position_frames)

        if frame_diff == 0:
            logger.info("✓ Neural and position data are perfectly aligned")
        elif frame_diff <= config.MAX_TIME_MISMATCH:
            logger.warning(
                f"Neural and position data have {frame_diff} frame difference "
                f"(within acceptable tolerance of {config.MAX_TIME_MISMATCH})"
            )
        else:
            logger.error(
                f"Neural and position data have {frame_diff} frame difference "
                f"(exceeds tolerance of {config.MAX_TIME_MISMATCH})"
            )
            raise DataLoadError(f"Time alignment mismatch: {frame_diff} frames")

        # Calculate duration
        fps = metadata.get("fps", config.NEURAL_SAMPLING_RATE)
        duration_neural = n_neural_frames / fps
        duration_position = n_position_frames / fps

        logger.info(
            f"Session duration: Neural={duration_neural:.1f}s, "
            f"Position={duration_position:.1f}s"
        )

        if duration_neural < config.MIN_SESSION_DURATION:
            logger.warning(
                f"Session duration ({duration_neural:.1f}s) is below "
                f"minimum recommended duration ({config.MIN_SESSION_DURATION}s)"
            )

    def get_time_vectors(self, n_frames: int, fps: float) -> np.ndarray:
        """
        Generate time vector for data.

        Parameters
        ----------
        n_frames : int
            Number of frames
        fps : float
            Frames per second (sampling rate)

        Returns
        -------
        np.ndarray
            Time vector in seconds
        """
        return np.arange(n_frames) / fps

    def synchronize_data(
        self,
        neural_data: np.ndarray,
        position_data: np.ndarray,
        method: str = "truncate",
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Synchronize neural and position data to same length.

        Parameters
        ----------
        neural_data : np.ndarray
            Neural activity data [frames, cells]
        position_data : np.ndarray
            Position data [frames, 2]
        method : str, optional
            Synchronization method: 'truncate' or 'interpolate'

        Returns
        -------
        neural_synced : np.ndarray
            Synchronized neural data
        position_synced : np.ndarray
            Synchronized position data
        """
        n_neural = neural_data.shape[0]
        n_position = position_data.shape[0]

        if n_neural == n_position:
            return neural_data, position_data

        if method == "truncate":
            # Truncate to shorter length
            min_frames = min(n_neural, n_position)
            logger.info(f"Truncating data to {min_frames} frames")
            return neural_data[:min_frames], position_data[:min_frames]

        elif method == "interpolate":
            # Interpolate to match neural data length
            from scipy.interpolate import interp1d

            target_length = n_neural
            logger.info(
                f"Interpolating position data from {n_position} to {target_length} frames"
            )

            x_old = np.linspace(0, 1, n_position)
            x_new = np.linspace(0, 1, target_length)

            position_synced = np.zeros((target_length, 2))
            for dim in range(2):
                f = interp1d(x_old, position_data[:, dim], kind="linear")
                position_synced[:, dim] = f(x_new)

            return neural_data, position_synced

        else:
            raise ValueError(f"Unknown synchronization method: {method}")


def main():
    """Run data loader as standalone script."""
    from src.data_discovery import DataDiscovery

    # Discover data
    discovery = DataDiscovery()
    discovery.scan_data_directory()

    # Get first complete session
    sessions = discovery.get_complete_sessions()

    if not sessions:
        print("No complete sessions found!")
        return

    session = sessions[0]
    print(f"\nLoading session: {session}\n")

    # Load data
    loader = DataLoader()
    try:
        neural_data, position_data, metadata = loader.load_session(session)

        print("=" * 60)
        print("Data Loading Summary")
        print("=" * 60)
        print(f"Animal: {metadata['animal_id']}")
        print(f"Date: {metadata['date']}")
        print(f"Task: {metadata['task']}")
        print(f"\nNeural Data:")
        print(f"  Shape: {neural_data.shape}")
        print(f"  Cells: {neural_data.shape[1]}")
        print(f"  Frames: {neural_data.shape[0]}")
        print(f"  Duration: {neural_data.shape[0] / metadata['fps']:.1f} seconds")
        print(f"  Data range: [{neural_data.min():.3f}, {neural_data.max():.3f}]")
        print(f"\nPosition Data:")
        print(f"  Shape: {position_data.shape}")
        print(f"  Frames: {position_data.shape[0]}")
        print(
            f"  X range: [{position_data[:, 0].min():.3f}, {position_data[:, 0].max():.3f}]"
        )
        print(
            f"  Y range: [{position_data[:, 1].min():.3f}, {position_data[:, 1].max():.3f}]"
        )
        print(f"\nSampling Rate: {metadata['fps']} Hz")
        print("=" * 60)

    except DataLoadError as e:
        print(f"Error loading data: {e}")


if __name__ == "__main__":
    main()
