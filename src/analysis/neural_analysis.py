"""
Neural Analysis Module
======================

Population dynamics, PCA, UMAP, correlation analysis.
References:
- Jolliffe & Cadima (2016): Principal component analysis
- McInnes et al. (2018): UMAP
"""

import numpy as np
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
from typing import Tuple, Optional
import warnings

try:
    from umap import UMAP

    UMAP_AVAILABLE = True
except ImportError:
    UMAP_AVAILABLE = False


def compute_pca(
    neural: np.ndarray, n_components: int = 3, standardize: bool = True
) -> Tuple[np.ndarray, PCA, np.ndarray]:
    """
    Compute PCA of neural population activity.

    Parameters
    ----------
    neural : np.ndarray, shape (n_frames, n_cells)
        Neural activity matrix
    n_components : int
        Number of principal components
    standardize : bool
        Z-score each cell before PCA

    Returns
    -------
    embedding : np.ndarray, shape (n_frames, n_components)
        PCA projection
    pca : PCA
        Fitted PCA model
    explained_variance : np.ndarray
        Explained variance ratio for each PC
    """
    if standardize:
        scaler = StandardScaler()
        data = scaler.fit_transform(neural)
    else:
        data = neural.copy()

    # Remove NaN/Inf
    data = np.nan_to_num(data, nan=0.0, posinf=0.0, neginf=0.0)

    pca = PCA(n_components=n_components)
    embedding = pca.fit_transform(data)

    return embedding, pca, pca.explained_variance_ratio_


def compute_umap(
    neural: np.ndarray,
    n_components: int = 2,
    n_neighbors: int = 15,
    min_dist: float = 0.1,
    random_state: int = 42,
) -> Optional[np.ndarray]:
    """
    Compute UMAP embedding of neural population.

    Parameters
    ----------
    neural : np.ndarray, shape (n_frames, n_cells)
    n_components : int
    n_neighbors : int
    min_dist : float
    random_state : int

    Returns
    -------
    embedding : np.ndarray or None, shape (n_frames, n_components)
    """
    if not UMAP_AVAILABLE:
        warnings.warn("UMAP not available; install umap-learn")
        return None

    try:
        # Prepare data
        data = np.nan_to_num(neural, nan=0.0, posinf=0.0, neginf=0.0)

        # Subsample if too large
        max_samples = 5000
        if data.shape[0] > max_samples:
            idx = np.random.choice(data.shape[0], max_samples, replace=False)
            idx.sort()
            data = data[idx]

        # Remove constant columns (can cause issues)
        std = data.std(axis=0)
        valid_cols = std > 1e-8
        if not np.any(valid_cols):
            warnings.warn("All columns are constant; cannot compute UMAP")
            return None
        data = data[:, valid_cols]

        reducer = UMAP(
            n_components=n_components,
            n_neighbors=n_neighbors,
            min_dist=min_dist,
            random_state=random_state,
        )
        embedding = reducer.fit_transform(data)

        return embedding
    except Exception as e:
        warnings.warn(f"UMAP computation failed: {e}")
        return None


def compute_correlation_matrix(
    neural: np.ndarray, method: str = "pearson"
) -> np.ndarray:
    """
    Compute pairwise correlations between cells.

    Parameters
    ----------
    neural : np.ndarray, shape (n_frames, n_cells)
    method : str
        'pearson' or 'spearman'

    Returns
    -------
    corr_matrix : np.ndarray, shape (n_cells, n_cells)
    """
    if method == "pearson":
        corr = np.corrcoef(neural.T)
    elif method == "spearman":
        from scipy.stats import spearmanr

        corr, _ = spearmanr(neural, axis=0)
    else:
        raise ValueError(f"Unknown method: {method}")

    # Handle NaN
    corr = np.nan_to_num(corr, nan=0.0)

    return corr


def compute_population_vector(neural: np.ndarray, t: int) -> np.ndarray:
    """
    Get population vector at time t.

    Parameters
    ----------
    neural : np.ndarray, shape (n_frames, n_cells)
    t : int
        Time index

    Returns
    -------
    pop_vec : np.ndarray, shape (n_cells,)
    """
    return neural[t, :]


def compute_speed(
    position: np.ndarray, fps: float = 20.0, smooth_window: int = 5
) -> np.ndarray:
    """
    Compute instantaneous speed from position.

    Parameters
    ----------
    position : np.ndarray, shape (n_frames, 2)
    fps : float
    smooth_window : int
        Smoothing window in frames

    Returns
    -------
    speed : np.ndarray, shape (n_frames,)
        Speed in m/s
    """
    dx = np.diff(position[:, 0], prepend=position[0, 0])
    dy = np.diff(position[:, 1], prepend=position[0, 1])
    dist = np.sqrt(dx**2 + dy**2)
    speed = dist * fps

    # Smooth
    if smooth_window > 1:
        kernel = np.ones(smooth_window) / smooth_window
        speed = np.convolve(speed, kernel, mode="same")

    return speed
