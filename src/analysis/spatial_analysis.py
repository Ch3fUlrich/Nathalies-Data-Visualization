"""
Spatial Analysis Module
=======================

Place cell analysis, rate maps, spatial information metrics.
References:
- Skaggs et al. (1996): Theta sequences and experience-dependent modification
- O'Keefe & Dostrovsky (1971): The hippocampus as a spatial map
"""

import numpy as np
from scipy import ndimage
from typing import Tuple, Optional
import warnings


def compute_occupancy(
    position: np.ndarray,
    arena: Tuple[float, float],
    bins: int = 16,
    smooth_sigma: float = 1.5,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Compute smoothed occupancy map.

    Parameters
    ----------
    position : np.ndarray, shape (n_frames, 2)
        X, Y positions in meters
    arena : tuple
        (width, height) in meters
    bins : int
        Number of bins per dimension
    smooth_sigma : float
        Gaussian smoothing sigma in bins

    Returns
    -------
    occupancy : np.ndarray, shape (bins, bins)
        Time spent in each bin (frames)
    xedges : np.ndarray
    yedges : np.ndarray
    """
    H, xedges, yedges = np.histogram2d(
        position[:, 0], position[:, 1], bins=bins, range=[[0, arena[0]], [0, arena[1]]]
    )

    # Smooth occupancy
    if smooth_sigma > 0:
        H = ndimage.gaussian_filter(H, sigma=smooth_sigma, mode="constant")

    return H.T, xedges, yedges


def compute_rate_map(
    neural: np.ndarray,
    position: np.ndarray,
    cell_id: int,
    arena: Tuple[float, float],
    bins: int = 16,
    smooth_sigma: float = 1.5,
    min_occupancy: int = 5,
) -> np.ndarray:
    """
    Compute spatial firing rate map for a single cell.

    Parameters
    ----------
    neural : np.ndarray, shape (n_frames, n_cells)
        Neural activity (binary events or rates)
    position : np.ndarray, shape (n_frames, 2)
        Position data
    cell_id : int
        Cell index
    arena : tuple
        Arena dimensions
    bins : int
        Spatial bins per dimension
    smooth_sigma : float
        Smoothing sigma in bins
    min_occupancy : int
        Minimum frames to consider a bin visited

    Returns
    -------
    rate_map : np.ndarray, shape (bins, bins)
        Firing rate in Hz, NaN for unvisited bins
    """
    # Synchronize lengths (take minimum)
    min_len = min(neural.shape[0], position.shape[0])
    neural_sync = neural[:min_len, cell_id]
    position_sync = position[:min_len]

    # Spike map
    spike_map, xedges, yedges = np.histogram2d(
        position_sync[:, 0],
        position_sync[:, 1],
        bins=bins,
        range=[[0, arena[0]], [0, arena[1]]],
        weights=neural_sync,
    )
    spike_map = spike_map.T

    # Occupancy map (use synchronized position)
    occ_map, _, _ = compute_occupancy(position_sync, arena, bins, smooth_sigma=0)

    # Smooth both
    if smooth_sigma > 0:
        spike_map = ndimage.gaussian_filter(
            spike_map, sigma=smooth_sigma, mode="constant"
        )
        occ_map = ndimage.gaussian_filter(occ_map, sigma=smooth_sigma, mode="constant")

    # Rate = spikes / occupancy
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        rate_map = np.divide(spike_map, occ_map, where=occ_map >= min_occupancy)
        rate_map[occ_map < min_occupancy] = np.nan

    return rate_map


def compute_spatial_information(
    rate_map: np.ndarray, occupancy: np.ndarray, mean_rate: float
) -> float:
    """
    Skaggs spatial information metric (bits/spike).

    SI = Σ p_i * (r_i / r_mean) * log2(r_i / r_mean)

    Parameters
    ----------
    rate_map : np.ndarray
        Firing rate map
    occupancy : np.ndarray
        Occupancy map (frames)
    mean_rate : float
        Mean firing rate across all bins

    Returns
    -------
    si : float
        Spatial information in bits/spike
    """
    # Probability of occupancy
    total_occ = np.nansum(occupancy)
    if total_occ == 0:
        return 0.0

    prob = occupancy / total_occ

    # Only consider visited bins
    valid = ~np.isnan(rate_map) & (occupancy > 0) & (rate_map > 0)

    if not np.any(valid) or mean_rate == 0:
        return 0.0

    si = 0.0
    for i in range(rate_map.shape[0]):
        for j in range(rate_map.shape[1]):
            if valid[i, j]:
                r = rate_map[i, j]
                p = prob[i, j]
                si += p * (r / mean_rate) * np.log2(r / mean_rate)

    return si


def find_place_cells(
    neural: np.ndarray,
    position: np.ndarray,
    arena: Tuple[float, float],
    fps: float = 20.0,
    si_threshold: float = 0.5,
    bins: int = 16,
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Identify place cells based on spatial information criterion.

    Parameters
    ----------
    neural : np.ndarray, shape (n_frames, n_cells)
    position : np.ndarray, shape (n_frames, 2)
    arena : tuple
    fps : float
    si_threshold : float
        Minimum spatial information in bits/spike
    bins : int

    Returns
    -------
    place_cell_ids : np.ndarray
        Indices of place cells
    si_values : np.ndarray
        Spatial information for all cells
    """
    # Synchronize lengths
    min_len = min(neural.shape[0], position.shape[0])
    neural = neural[:min_len]
    position = position[:min_len]

    n_cells = neural.shape[1]
    si_values = np.zeros(n_cells)

    occ_map, _, _ = compute_occupancy(position, arena, bins)

    for cell_id in range(n_cells):
        rate_map = compute_rate_map(neural, position, cell_id, arena, bins)
        mean_rate = np.nanmean(neural[:, cell_id]) * fps
        si = compute_spatial_information(rate_map, occ_map, mean_rate)
        si_values[cell_id] = si

    place_cell_ids = np.where(si_values >= si_threshold)[0]

    return place_cell_ids, si_values


def compute_tuning_curve_1d(
    neural: np.ndarray, variable: np.ndarray, cell_id: int, bins: int = 20
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Compute 1D tuning curve (e.g., firing rate vs. speed).

    Parameters
    ----------
    neural : np.ndarray, shape (n_frames, n_cells)
    variable : np.ndarray, shape (n_frames,)
        Behavioral variable (e.g., speed, head direction)
    cell_id : int
    bins : int

    Returns
    -------
    bin_centers : np.ndarray
    rates : np.ndarray
    """
    valid = ~np.isnan(variable)
    if not np.any(valid):
        return np.array([]), np.array([])

    counts, edges = np.histogram(
        variable[valid], bins=bins, weights=neural[valid, cell_id]
    )
    occ, _ = np.histogram(variable[valid], bins=bins)

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        rates = np.divide(counts, occ, where=occ > 0)
        rates[occ == 0] = np.nan

    bin_centers = (edges[:-1] + edges[1:]) / 2
    return bin_centers, rates
