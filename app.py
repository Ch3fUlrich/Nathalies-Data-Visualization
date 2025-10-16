"""
Enhanced Dash Web App for Neural & Behavioral Visualization
===========================================================

Professional styling with comprehensive neuroscience visualizations:
- Neural raster, population activity, correlation matrix
- PCA & UMAP embeddings
- Trajectory, occupancy (16x16), speed profile
- Place cell rate maps, tuning curves, spatial information

Run:
  conda activate neuro-viz
  python app.py

Then open http://127.0.0.1:8050
"""

from __future__ import annotations
import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from dash import Dash, dcc, html, Input, Output, State
from flask_caching import Cache

import config
from src.data_discovery import DataDiscovery, DataSession
from src.data_loader import DataLoader
from src.analysis.spatial_analysis import (
    compute_occupancy,
    compute_rate_map,
    compute_spatial_information,
    find_place_cells,
    compute_tuning_curve_1d,
)
from src.analysis.neural_analysis import (
    compute_pca,
    compute_umap,
    compute_correlation_matrix,
    compute_speed,
)

# =============================================================================
# App Setup & Styling
# =============================================================================
app = Dash(
    __name__,
    title="Neural Data Visualization Platform",
    suppress_callback_exceptions=True,
)
server = app.server

cache = Cache(
    app.server,
    config={
        "CACHE_TYPE": "SimpleCache",
        "CACHE_DEFAULT_TIMEOUT": config.CACHE_TIMEOUT,
    },
)

# Professional CSS styling
STYLE_SHEET = """
body {
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    margin: 0;
    padding: 20px;
}

#react-entry-point > div {
    max-width: 1800px;
    margin: 0 auto;
}

.header {
    background: white;
    padding: 30px;
    border-radius: 15px;
    box-shadow: 0 10px 40px rgba(0,0,0,0.1);
    margin-bottom: 20px;
}

.header h1 {
    margin: 0 0 10px 0;
    color: #2d3748;
    font-size: 2.5em;
    font-weight: 700;
}

.header p {
    margin: 0;
    color: #718096;
    font-size: 1.1em;
}

.control-panel {
    background: white;
    padding: 25px;
    border-radius: 15px;
    box-shadow: 0 10px 40px rgba(0,0,0,0.1);
    margin-bottom: 20px;
}

.dropdown-row {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
    gap: 15px;
    margin-bottom: 20px;
}

.dropdown-container {
    display: flex;
    flex-direction: column;
}

.dropdown-container label {
    font-weight: 600;
    color: #2d3748;
    margin-bottom: 8px;
    font-size: 0.95em;
}

.Select-control {
    border-radius: 8px !important;
    border-color: #e2e8f0 !important;
}

.time-slider-container {
    background: #f7fafc;
    padding: 20px;
    border-radius: 10px;
    margin-top: 15px;
}

.time-slider-container label {
    font-weight: 600;
    color: #2d3748;
    display: block;
    margin-bottom: 10px;
}

.btn-refresh {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    color: white;
    border: none;
    padding: 12px 24px;
    border-radius: 8px;
    font-weight: 600;
    cursor: pointer;
    transition: transform 0.2s, box-shadow 0.2s;
    font-size: 1em;
}

.btn-refresh:hover {
    transform: translateY(-2px);
    box-shadow: 0 5px 20px rgba(102, 126, 234, 0.4);
}

.meta-panel {
    background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
    color: white;
    padding: 20px;
    border-radius: 10px;
    margin-bottom: 20px;
    box-shadow: 0 5px 20px rgba(0,0,0,0.1);
}

.meta-item {
    display: inline-block;
    margin-right: 25px;
    font-weight: 500;
}

.section-title {
    background: white;
    padding: 15px 25px;
    border-radius: 10px;
    margin: 25px 0 15px 0;
    box-shadow: 0 5px 20px rgba(0,0,0,0.1);
}

.section-title h2 {
    margin: 0;
    color: #2d3748;
    font-size: 1.5em;
    font-weight: 600;
}

.viz-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(500px, 1fr));
    gap: 20px;
    margin-bottom: 20px;
}

.viz-card {
    background: white;
    border-radius: 15px;
    padding: 0;
    box-shadow: 0 10px 40px rgba(0,0,0,0.1);
    overflow: hidden;
    transition: transform 0.2s, box-shadow 0.2s;
}

.viz-card:hover {
    transform: translateY(-5px);
    box-shadow: 0 15px 50px rgba(0,0,0,0.15);
}

.viz-full {
    grid-column: 1 / -1;
}

.rc-slider-track {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%) !important;
}

.rc-slider-handle {
    border-color: #667eea !important;
}

.loading-spinner {
    text-align: center;
    padding: 50px;
    color: white;
    font-size: 1.2em;
}
"""

app.index_string = f"""
<!DOCTYPE html>
<html>
    <head>
        {{%metas%}}
        <title>{{%title%}}</title>
        {{%favicon%}}
        {{%css%}}
        <style>{STYLE_SHEET}</style>
    </head>
    <body>
        {{%app_entry%}}
        <footer>
            {{%config%}}
            {{%scripts%}}
            {{%renderer%}}
        </footer>
    </body>
</html>
"""

# =============================================================================
# Visualization Functions
# =============================================================================


def make_raster(
    neural: np.ndarray,
    fps: float,
    t_range: Optional[Tuple[float, float]] = None,
    max_cells: int = 200,
) -> go.Figure:
    """Neural raster plot."""
    frames, cells = neural.shape
    if t_range is None:
        t0, t1 = 0.0, min(frames / fps, 60.0)
    else:
        t0, t1 = max(0.0, t_range[0]), min(frames / fps, t_range[1])
    f0, f1 = int(t0 * fps), int(t1 * fps)
    f1 = max(f0 + 1, f1)

    sub = neural[f0:f1]
    if cells > max_cells:
        idx = np.linspace(0, cells - 1, max_cells).astype(int)
        sub = sub[:, idx]
        cells_shown = max_cells
    else:
        cells_shown = cells

    fig = go.Figure(data=go.Heatmap(z=sub.T, colorscale="Greys", showscale=False))
    fig.update_layout(
        height=400,
        margin=dict(l=50, r=20, t=40, b=50),
        title=dict(
            text=f"Neural Raster Plot ({cells_shown} cells)",
            font=dict(size=16, color="#2d3748"),
        ),
        xaxis_title="Time (s)",
        yaxis_title="Cell ID",
        plot_bgcolor="white",
        paper_bgcolor="white",
    )
    fig.update_xaxes(tickformat=".0f")
    return fig


def make_population_trace(
    neural: np.ndarray, fps: float, t_range: Optional[Tuple[float, float]] = None
) -> go.Figure:
    """Population activity over time."""
    frames, _ = neural.shape
    if t_range is None:
        t0, t1 = 0.0, min(frames / fps, 60.0)
    else:
        t0, t1 = max(0.0, t_range[0]), min(frames / fps, t_range[1])
    f0, f1 = int(t0 * fps), int(t1 * fps)
    f1 = max(f0 + 1, f1)

    sub = neural[f0:f1]
    pop = sub.sum(axis=1)
    t = np.arange(len(pop)) / fps

    fig = go.Figure(
        data=go.Scatter(
            x=t,
            y=pop,
            mode="lines",
            line=dict(color="#667eea", width=2),
            fill="tozeroy",
        )
    )
    fig.update_layout(
        height=300,
        margin=dict(l=50, r=20, t=40, b=50),
        title=dict(text="Population Activity", font=dict(size=16, color="#2d3748")),
        xaxis_title="Time (s)",
        yaxis_title="Events / frame",
        plot_bgcolor="white",
        paper_bgcolor="white",
    )
    return fig


def make_trajectory(
    position: np.ndarray,
    arena: Tuple[float, float],
    t_range: Optional[Tuple[float, float]] = None,
    fps: float = 20.0,
) -> go.Figure:
    """Behavioral trajectory."""
    frames = position.shape[0]
    if t_range is None:
        t0, t1 = 0.0, min(frames / fps, 60.0)
    else:
        t0, t1 = max(0.0, t_range[0]), min(frames / fps, t_range[1])
    f0, f1 = int(t0 * fps), int(t1 * fps)
    f1 = max(f0 + 1, f1)

    sub = position[f0:f1]
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=sub[:, 0],
            y=sub[:, 1],
            mode="lines",
            line=dict(width=1.5, color="#667eea"),
            name="Path",
        )
    )
    fig.update_layout(
        height=400,
        margin=dict(l=50, r=20, t=40, b=50),
        title=dict(text="Behavioral Trajectory", font=dict(size=16, color="#2d3748")),
        xaxis_title="X (m)",
        yaxis_title="Y (m)",
        xaxis=dict(range=[0, arena[0]], constrain="domain"),
        yaxis=dict(range=[0, arena[1]], scaleanchor="x", scaleratio=1),
        plot_bgcolor="white",
        paper_bgcolor="white",
    )
    return fig


def make_occupancy_heatmap(
    position: np.ndarray, arena: Tuple[float, float], bins: int = 16
) -> go.Figure:
    """High-resolution occupancy map (16x16 = 256 bins)."""
    occ, xedges, yedges = compute_occupancy(
        position, arena, bins=bins, smooth_sigma=1.5
    )

    fig = go.Figure(
        data=go.Heatmap(
            z=occ, colorscale="Viridis", colorbar=dict(title="Time (frames)")
        )
    )
    fig.update_layout(
        height=400,
        margin=dict(l=50, r=60, t=40, b=50),
        title=dict(
            text=f"Occupancy Map ({bins}×{bins} bins)",
            font=dict(size=16, color="#2d3748"),
        ),
        xaxis_title="X (m)",
        yaxis_title="Y (m)",
        xaxis=dict(range=[0, arena[0]], constrain="domain"),
        yaxis=dict(range=[0, arena[1]], scaleanchor="x", scaleratio=1),
        plot_bgcolor="white",
        paper_bgcolor="white",
    )
    return fig


def make_pca_plot(
    neural: np.ndarray, position: np.ndarray, arena: Tuple[float, float]
) -> go.Figure:
    """PCA embedding colored by position."""
    embedding, pca, var_exp = compute_pca(neural, n_components=3)

    # Color by X position
    colors = position[:, 0]

    fig = go.Figure(
        data=go.Scatter3d(
            x=embedding[:, 0],
            y=embedding[:, 1],
            z=embedding[:, 2],
            mode="markers",
            marker=dict(
                size=2,
                color=colors,
                colorscale="Jet",
                showscale=True,
                colorbar=dict(title="X pos (m)"),
            ),
        )
    )
    fig.update_layout(
        height=450,
        margin=dict(l=0, r=0, t=40, b=0),
        title=dict(
            text=f"PCA Embedding (Var: {var_exp[0]:.1%}, {var_exp[1]:.1%}, {var_exp[2]:.1%})",
            font=dict(size=16, color="#2d3748"),
        ),
        scene=dict(xaxis_title="PC1", yaxis_title="PC2", zaxis_title="PC3"),
        paper_bgcolor="white",
    )
    return fig


def make_umap_plot(neural: np.ndarray, position: np.ndarray) -> go.Figure:
    """UMAP embedding colored by position."""
    try:
        embedding = compute_umap(neural, n_components=2, n_neighbors=15, min_dist=0.1)

        if embedding is None:
            fig = go.Figure()
            fig.add_annotation(
                text="UMAP computation failed<br>See console for details",
                showarrow=False,
                font=dict(size=14, color="#718096"),
                xref="paper",
                yref="paper",
                x=0.5,
                y=0.5,
            )
            fig.update_layout(
                height=450, paper_bgcolor="white", margin=dict(l=50, r=60, t=40, b=50)
            )
            return fig

        # Subsample position to match
        if embedding.shape[0] < position.shape[0]:
            idx = np.linspace(0, position.shape[0] - 1, embedding.shape[0]).astype(int)
            pos_sub = position[idx]
        else:
            pos_sub = position

        colors = pos_sub[:, 0]

        fig = go.Figure(
            data=go.Scatter(
                x=embedding[:, 0],
                y=embedding[:, 1],
                mode="markers",
                marker=dict(
                    size=3,
                    color=colors,
                    colorscale="Jet",
                    showscale=True,
                    colorbar=dict(title="X pos (m)"),
                ),
            )
        )
        fig.update_layout(
            height=450,
            margin=dict(l=50, r=60, t=40, b=50),
            title=dict(text="UMAP Embedding", font=dict(size=16, color="#2d3748")),
            xaxis_title="UMAP 1",
            yaxis_title="UMAP 2",
            plot_bgcolor="white",
            paper_bgcolor="white",
        )
        return fig
    except Exception as e:
        print(f"UMAP visualization error: {e}")
        fig = go.Figure()
        fig.add_annotation(
            text=f"UMAP error:<br>{str(e)[:100]}",
            showarrow=False,
            font=dict(size=12, color="#e53e3e"),
            xref="paper",
            yref="paper",
            x=0.5,
            y=0.5,
        )
        fig.update_layout(
            height=450, paper_bgcolor="white", margin=dict(l=50, r=60, t=40, b=50)
        )
        return fig


def make_correlation_matrix(neural: np.ndarray, max_cells: int = 100) -> go.Figure:
    """Cell-cell correlation matrix."""
    cells = neural.shape[1]
    if cells > max_cells:
        idx = np.linspace(0, cells - 1, max_cells).astype(int)
        sub = neural[:, idx]
    else:
        sub = neural

    corr = compute_correlation_matrix(sub, method="pearson")

    fig = go.Figure(
        data=go.Heatmap(
            z=corr,
            colorscale="RdBu_r",
            zmid=0,
            zmin=-1,
            zmax=1,
            colorbar=dict(title="Correlation"),
        )
    )
    fig.update_layout(
        height=450,
        margin=dict(l=50, r=60, t=40, b=50),
        title=dict(
            text=f"Cell-Cell Correlation ({corr.shape[0]} cells)",
            font=dict(size=16, color="#2d3748"),
        ),
        xaxis_title="Cell ID",
        yaxis_title="Cell ID",
        plot_bgcolor="white",
        paper_bgcolor="white",
    )
    return fig


def make_place_cell_panel(
    neural: np.ndarray, position: np.ndarray, arena: Tuple[float, float], fps: float
) -> go.Figure:
    """Place cell rate maps (top 6 by spatial info)."""
    place_ids, si_vals = find_place_cells(
        neural, position, arena, fps, si_threshold=0.3, bins=16
    )

    if len(place_ids) == 0:
        fig = go.Figure()
        fig.add_annotation(
            text="No place cells found (SI > 0.3)", showarrow=False, font=dict(size=14)
        )
        fig.update_layout(height=450, paper_bgcolor="white")
        return fig

    # Top 6 by SI
    sorted_idx = np.argsort(si_vals[place_ids])[::-1]
    top_ids = place_ids[sorted_idx[:6]]

    fig = make_subplots(
        rows=2,
        cols=3,
        subplot_titles=[f"Cell {i} (SI={si_vals[i]:.2f})" for i in top_ids],
    )

    for idx, cell_id in enumerate(top_ids):
        rate_map = compute_rate_map(
            neural, position, cell_id, arena, bins=16, smooth_sigma=1.5
        )
        row, col = divmod(idx, 3)
        fig.add_trace(
            go.Heatmap(
                z=rate_map,
                colorscale="Jet",
                showscale=(idx == 0),
                colorbar=dict(title="Rate (Hz)"),
            ),
            row=row + 1,
            col=col + 1,
        )

    fig.update_layout(
        height=500,
        margin=dict(l=50, r=60, t=60, b=50),
        title=dict(
            text=f"Place Cell Rate Maps ({len(place_ids)} cells)",
            font=dict(size=16, color="#2d3748"),
        ),
        paper_bgcolor="white",
    )
    fig.update_xaxes(showticklabels=False)
    fig.update_yaxes(showticklabels=False)
    return fig


def make_speed_profile(
    position: np.ndarray, fps: float, t_range: Optional[Tuple[float, float]] = None
) -> go.Figure:
    """Speed over time."""
    speed = compute_speed(position, fps, smooth_window=10)
    frames = len(speed)

    if t_range is None:
        t0, t1 = 0.0, min(frames / fps, 60.0)
    else:
        t0, t1 = max(0.0, t_range[0]), min(frames / fps, t_range[1])
    f0, f1 = int(t0 * fps), int(t1 * fps)
    f1 = max(f0 + 1, f1)

    sub_speed = speed[f0:f1]
    t = np.arange(len(sub_speed)) / fps

    fig = go.Figure(
        data=go.Scatter(
            x=t, y=sub_speed, mode="lines", line=dict(color="#f5576c", width=2)
        )
    )
    fig.update_layout(
        height=300,
        margin=dict(l=50, r=20, t=40, b=50),
        title=dict(text="Speed Profile", font=dict(size=16, color="#2d3748")),
        xaxis_title="Time (s)",
        yaxis_title="Speed (m/s)",
        plot_bgcolor="white",
        paper_bgcolor="white",
    )
    return fig


# =============================================================================
# Data Access
# =============================================================================
@cache.memoize()
def discover_sessions() -> List[Dict]:
    dd = DataDiscovery()
    sessions = dd.scan_data_directory()
    return [
        {
            "animal": s.animal_id,
            "date": s.date,
            "task": s.task,
            "neural": str(s.neural_data_path) if s.neural_data_path else None,
            "position": str(s.position_data_path) if s.position_data_path else None,
            "fps": s.get_fps(),
            "task_metadata": s.task_metadata,
        }
        for s in sessions
    ]


@cache.memoize()
def load_session(animal: str, date: str, task: str) -> Dict:
    dd = DataDiscovery()
    sessions = dd.scan_data_directory()
    target = None
    for s in sessions:
        if s.animal_id == animal and s.date == date and s.task == task:
            target = s
            break
    if not target:
        raise ValueError("Session not found")

    loader = DataLoader()
    neural, position, meta = loader.load_session(target)

    arena = tuple(
        meta.get("behavior_metadata", {}).get(
            "environment_dimensions", config.DEFAULT_ENV_DIMENSIONS
        )
    )
    fps = float(meta.get("fps", config.NEURAL_SAMPLING_RATE))

    return {
        "neural": neural,
        "position": position,
        "meta": meta,
        "arena": arena,
        "fps": fps,
    }


# =============================================================================
# Layout
# =============================================================================
app.layout = html.Div(
    [
        html.Div(
            className="header",
            children=[
                html.H1("🧠 Neural Data Visualization Platform"),
                html.P("Advanced analysis of calcium imaging and behavioral data"),
            ],
        ),
        html.Div(
            className="control-panel",
            children=[
                html.Div(
                    className="dropdown-row",
                    children=[
                        html.Div(
                            className="dropdown-container",
                            children=[
                                html.Label("Animal"),
                                dcc.Dropdown(
                                    id="animal-dd",
                                    options=[],
                                    value=None,
                                    clearable=False,
                                ),
                            ],
                        ),
                        html.Div(
                            className="dropdown-container",
                            children=[
                                html.Label("Date"),
                                dcc.Dropdown(
                                    id="date-dd",
                                    options=[],
                                    value=None,
                                    clearable=False,
                                ),
                            ],
                        ),
                        html.Div(
                            className="dropdown-container",
                            children=[
                                html.Label("Task"),
                                dcc.Dropdown(
                                    id="task-dd",
                                    options=[],
                                    value=None,
                                    clearable=False,
                                ),
                            ],
                        ),
                        html.Div(
                            children=[
                                html.Button(
                                    "🔄 Refresh Sessions",
                                    id="refresh-btn",
                                    n_clicks=0,
                                    className="btn-refresh",
                                ),
                            ],
                            style={"display": "flex", "alignItems": "flex-end"},
                        ),
                    ],
                ),
                html.Div(
                    className="time-slider-container",
                    children=[
                        html.Label("Time Window (seconds)"),
                        dcc.RangeSlider(
                            id="time-range",
                            min=0,
                            max=3600,
                            step=1,
                            value=[0, 60],
                            allowCross=False,
                            tooltip={"placement": "bottom", "always_visible": True},
                            marks={
                                0: "0s",
                                300: "5m",
                                600: "10m",
                                900: "15m",
                                1200: "20m",
                                1500: "25m",
                                1800: "30m",
                            },
                        ),
                    ],
                ),
            ],
        ),
        html.Div(id="meta-panel", className="meta-panel"),
        dcc.Store(id="session-store"),
        dcc.Store(id="session-duration"),  # Store for session duration
        # Neural Activity Section
        html.Div(className="section-title", children=[html.H2("📊 Neural Activity")]),
        html.Div(
            className="viz-grid",
            children=[
                html.Div(
                    className="viz-card viz-full",
                    children=[dcc.Graph(id="raster-graph")],
                ),
                html.Div(className="viz-card", children=[dcc.Graph(id="pop-graph")]),
                html.Div(className="viz-card", children=[dcc.Graph(id="corr-graph")]),
            ],
        ),
        # Population Dynamics Section
        html.Div(
            className="section-title", children=[html.H2("🔬 Population Dynamics")]
        ),
        html.Div(
            className="viz-grid",
            children=[
                html.Div(className="viz-card", children=[dcc.Graph(id="pca-graph")]),
                html.Div(className="viz-card", children=[dcc.Graph(id="umap-graph")]),
            ],
        ),
        # Behavioral Data Section
        html.Div(className="section-title", children=[html.H2("🐭 Behavioral Data")]),
        html.Div(
            className="viz-grid",
            children=[
                html.Div(className="viz-card", children=[dcc.Graph(id="traj-graph")]),
                html.Div(className="viz-card", children=[dcc.Graph(id="occ-graph")]),
                html.Div(
                    className="viz-card viz-full",
                    children=[dcc.Graph(id="speed-graph")],
                ),
            ],
        ),
        # Place Cells Section
        html.Div(
            className="section-title", children=[html.H2("📍 Place Cell Analysis")]
        ),
        html.Div(
            className="viz-grid",
            children=[
                html.Div(
                    className="viz-card viz-full",
                    children=[dcc.Graph(id="place-graph")],
                ),
            ],
        ),
    ]
)


# =============================================================================
# Callbacks
# =============================================================================
@app.callback(
    Output("time-range", "max"),
    Output("time-range", "value"),
    Output("session-duration", "data"),
    Input("animal-dd", "value"),
    Input("date-dd", "value"),
    Input("task-dd", "value"),
    State("time-range", "value"),
    prevent_initial_call=False,
)
def update_time_range(animal, date, task, current_value):
    """Update time range slider based on session duration."""
    if not (animal and date and task):
        return 3600, [0, 60], None

    try:
        bundle = load_session(animal, date, task)
        neural = bundle["neural"]
        fps = bundle["fps"]

        # Calculate total duration in seconds
        duration = int(neural.shape[0] / fps)

        # Update marks dynamically based on duration
        # If current selection extends beyond new duration, reset to full duration
        if current_value is None or current_value[1] > duration:
            new_value = [0, min(60, duration)]
        else:
            new_value = current_value

        return duration, new_value, duration
    except Exception as e:
        print(f"Error updating time range: {e}")
        return 3600, [0, 60], None


@app.callback(
    Output("session-store", "data"),
    Output("animal-dd", "options"),
    Output("animal-dd", "value"),
    Input("refresh-btn", "n_clicks"),
    prevent_initial_call=False,
)
def refresh_sessions(_):
    sessions = discover_sessions()
    animals = sorted(list({s["animal"] for s in sessions}))
    value = animals[0] if animals else None
    return sessions, [{"label": a, "value": a} for a in animals], value


@app.callback(
    Output("date-dd", "options"),
    Output("date-dd", "value"),
    Input("animal-dd", "value"),
    State("session-store", "data"),
)
def populate_dates(animal, sessions):
    if not animal or not sessions:
        return [], None
    dates = sorted(list({s["date"] for s in sessions if s["animal"] == animal}))
    return [{"label": d, "value": d} for d in dates], (dates[0] if dates else None)


@app.callback(
    Output("task-dd", "options"),
    Output("task-dd", "value"),
    Input("animal-dd", "value"),
    Input("date-dd", "value"),
    State("session-store", "data"),
)
def populate_tasks(animal, date, sessions):
    if not animal or not date or not sessions:
        return [], None
    tasks = sorted(
        list(
            {s["task"] for s in sessions if s["animal"] == animal and s["date"] == date}
        )
    )
    return [{"label": t, "value": t} for t in tasks], (tasks[0] if tasks else None)


@app.callback(
    Output("meta-panel", "children"),
    Output("raster-graph", "figure"),
    Output("pop-graph", "figure"),
    Output("corr-graph", "figure"),
    Output("pca-graph", "figure"),
    Output("umap-graph", "figure"),
    Output("traj-graph", "figure"),
    Output("occ-graph", "figure"),
    Output("speed-graph", "figure"),
    Output("place-graph", "figure"),
    Input("animal-dd", "value"),
    Input("date-dd", "value"),
    Input("task-dd", "value"),
    Input("time-range", "value"),
)
def render(animal, date, task, time_range):
    if not (animal and date and task):
        empty = go.Figure()
        empty.update_layout(paper_bgcolor="white")
        return "Select a session to begin.", *[empty] * 9

    try:
        bundle = load_session(animal, date, task)
    except Exception as e:
        empty = go.Figure()
        empty.update_layout(paper_bgcolor="white")
        return f"Error: {e}", *[empty] * 9

    neural = bundle["neural"]
    position = bundle["position"]
    arena = bundle["arena"]
    fps = bundle["fps"]

    # Synchronize neural and position data to same length
    min_len = min(neural.shape[0], position.shape[0])
    neural = neural[:min_len]
    position = position[:min_len]

    t_range = (float(time_range[0]), float(time_range[1])) if time_range else None

    # Meta panel with duration
    duration_sec = neural.shape[0] / fps
    duration_min = int(duration_sec // 60)
    duration_sec_rem = int(duration_sec % 60)

    meta_items = [
        html.Span(f"🐭 Animal: {animal}", className="meta-item"),
        html.Span(f"📅 Date: {date}", className="meta-item"),
        html.Span(f"🎯 Task: {task}", className="meta-item"),
        html.Span(f"⚡ FPS: {fps}", className="meta-item"),
        html.Span(f"🧬 Cells: {neural.shape[1]}", className="meta-item"),
        html.Span(
            f"⏱ Duration: {duration_min}m {duration_sec_rem}s", className="meta-item"
        ),
        html.Span(f"📐 Arena: {arena[0]}×{arena[1]} m", className="meta-item"),
    ]

    # Generate all figures
    raster_fig = make_raster(neural, fps=fps, t_range=t_range)
    pop_fig = make_population_trace(neural, fps=fps, t_range=t_range)
    corr_fig = make_correlation_matrix(neural, max_cells=100)
    pca_fig = make_pca_plot(neural, position, arena)
    umap_fig = make_umap_plot(neural, position)
    traj_fig = make_trajectory(position, arena=arena, t_range=t_range, fps=fps)
    occ_fig = make_occupancy_heatmap(position, arena=arena, bins=16)  # 16x16 = 256 bins
    speed_fig = make_speed_profile(position, fps=fps, t_range=t_range)
    place_fig = make_place_cell_panel(neural, position, arena, fps)

    return (
        meta_items,
        raster_fig,
        pop_fig,
        corr_fig,
        pca_fig,
        umap_fig,
        traj_fig,
        occ_fig,
        speed_fig,
        place_fig,
    )


# =============================================================================
# Main
# =============================================================================
if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("🧠 Neural Data Visualization Platform")
    print("=" * 60)
    print(f"🌐 Server: http://{config.DASH_HOST}:{config.DASH_PORT}")
    print("📊 Features: Raster, PCA, UMAP, Place Cells, Rate Maps")
    print("=" * 60 + "\n")
    app.run(host=config.DASH_HOST, port=config.DASH_PORT, debug=config.DASH_DEBUG)
