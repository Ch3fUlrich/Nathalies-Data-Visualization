# 🧠 Neural Data Visualization Platform

A comprehensive web application for visualizing and analyzing calcium imaging and behavioral data from neuroscience experiments.

![Python Version](https://img.shields.io/badge/python-3.11-blue.svg)
![Dash](https://img.shields.io/badge/dash-2.14+-green.svg)
![License](https://img.shields.io/badge/license-MIT-lightgrey.svg)

## ✨ Features

### Neural Activity Analysis
- **Raster Plots**: Visualize neural activity with automatic cell grouping
- **Population Dynamics**: PCA and UMAP embeddings colored by spatial position
- **Correlation Matrix**: Cell-cell correlation analysis
- **Place Cell Detection**: Automatic identification with spatial information metrics

### Behavioral Analysis
- **Trajectory Visualization**: Time-colored path plots
- **Occupancy Maps**: High-resolution spatial binning (16×16)
- **Speed Profiles**: Instantaneous velocity analysis
- **Place Field Mapping**: Rate maps and tuning curves

### Interactive Features
- **Real-time Updates**: Dynamic time window selection
- **Plot Maximization**: Fullscreen view for detailed inspection
- **Cell Selection**: Choose individual cells or groups
- **2D Colormap**: Position-based color encoding for embeddings

## 📁 Project Structure

```
.
├── app.py                      # Main Dash application
├── config.py                   # Configuration settings
├── requirements.txt            # Python dependencies
├── environment.yml             # Conda environment specification
├── setup.py                    # Package installation
├── README.md                   # This file
├── .gitignore                  # Git ignore rules
├── setup_environment.ps1       # Windows setup script
│
├── assets/                     # Web app static assets (currently empty)
│
├── src/                        # Source code modules
│   ├── __init__.py
│   ├── data_discovery.py       # Automatic data discovery
│   ├── data_loader.py          # Data loading utilities
│   └── analysis/               # Analysis modules
│       └── ...
│
├── scripts/                    # Utility scripts
│   └── quickstart.py           # Environment verification
│
├── docs/                       # Documentation
│   ├── SETUP_INSTRUCTIONS.md   # Detailed setup guide
│   ├── ENVIRONMENT_STATUS.md   # Environment info
│   └── PROGRESS.md             # Development progress
│
├── Data/                       # Data directory (gitignored)
│   └── ...
├── tests/                      # Unit and integration tests
│   └── ...
├── output/                     # Output files (currently empty)
├── notebooks/                  # Jupyter notebooks (currently empty)
└── __pycache__/
```

## 🚀 Quick Start

### 1. Clone the Repository

```bash
git clone <repository-url>
cd neural-data-viz
```

### 2. Set Up Environment

**Option A: Using Conda (Recommended)**

```bash
# Create environment from specification
conda env create -f environment.yml

# Activate environment
conda activate neuro-viz
```

**Option B: Using pip**

```bash
# Create virtual environment
python -m venv venv

# Activate (Windows)
venv\Scripts\activate

# Activate (Linux/Mac)
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Run the Application

```bash
# Start the Dash server
python app.py
```

Then open your browser to **http://127.0.0.1:8050**

## 📊 Data Format

The application expects data organized in the following structure:

```
Data/
├── DON-XXXXX/                 # Animal ID
│   ├── DON-XXXXX.yaml        # Metadata file
│   └── YYYYMMDD/             # Session date
│       ├── neural.npy        # Neural activity (frames × cells)
│       └── position.npy      # Position data (frames × 2)
```

**Neural Data Format**: NumPy array of shape `(n_frames, n_cells)` containing calcium imaging events or fluorescence traces.

**Position Data Format**: NumPy array of shape `(n_frames, 2)` containing (X, Y) coordinates in meters.

**Metadata Format** (YAML):
```yaml
animal_id: "DON-XXXXX"
behavior_metadata:
  environment_dimensions: [1.0, 1.0]  # Arena size in meters
  fps: 20.0                            # Sampling rate
```

## 🔧 Configuration

Edit `config.py` to customize:

```python
# Server settings
DASH_HOST = "127.0.0.1"
DASH_PORT = 8050
DASH_DEBUG = True

# Data paths
DATA_ROOT = Path("./Data")

# Visualization defaults
DEFAULT_ENV_DIMENSIONS = (1.0, 1.0)  # meters
NEURAL_SAMPLING_RATE = 20.0          # Hz
```

## 🧪 Verification

Verify your setup with the quickstart script:

```bash
python scripts/quickstart.py
conda activate neuro-viz

# Run the Dash web application
python app.py
```

Then open your browser to **http://127.0.0.1:8050**

The web interface provides:
- **Session selector**: Choose animal, date, and task from dropdowns
- **Time window slider**: Focus on specific time ranges (0-60s default)
- **Four interactive visualizations**:
  - Neural raster plot (cells × time)
  - Population activity trace (events per frame)
  - Behavioral trajectory (animal path in arena)
  - Occupancy heatmap (spatial distribution)
- **Metadata panel**: Session details, FPS, neuron count, arena dimensions

### Running Data Discovery & Loading (CLI)

```bash
# Discover all sessions in your data directory
python src/data_discovery.py

# Load and validate a specific session
python src/data_loader.py
```

## Data Structure

Expected data directory structure:

```
data/
├── {animal_id}/
│   ├── {animal_id}.yaml          # Animal metadata
│   └── {date}/
│       ├── {date}.yaml            # Session metadata
│       └── {task}/
│           ├── 001P-I/            # Neural activity data
│           │   └── {animal}_{date}_{task}_photon.npy
│           └── TR-BSL/            # Positional tracking data
│               └── {animal}_{date}_{task}_position.npy
```

### YAML Metadata Format

**Animal-level (`{animal_id}.yaml`):**
```yaml
animal_id: DON-007021
dob: 19990101
expt_pipeline: OpenFieldDynamics
condition: cFC
comment: "Additional notes"
```

**Session-level (`{date}.yaml`):**
```yaml
date: '20211022'
tasks_metadata:
  FS1:
    neural_metadata:
      method: 1P
      area: CA3
      setup: inscopix
      preprocessing: opexebo
      processing: cabincorr
      fps: 20
    behavior_metadata:
      setup: openfield
      preprocessing: cam
      binning_size: 0.05
      stimulus_type: familiar
      environment_dimensions: [0.8, 0.8]
```

## Project Structure

```
.
├── environment.yml              # Conda environment specification
├── README.md                   # This file
├── app.py                      # Main web application entry point
├── config.py                   # Configuration settings
├── requirements.txt            # Alternative pip requirements (generated from environment.yml)
│
├── src/                        # Core application modules
│   ├── __init__.py
│   ├── data_discovery.py       # Dataset discovery and cataloging
│   ├── data_loader.py          # Data loading and validation
│   ├── metadata_parser.py      # YAML metadata parsing
│   ├── validators.py           # Data integrity checks
│   ├── visualizations/         # Visualization modules
│   │   ├── __init__.py
│   │   ├── neural_viz.py       # Neural activity visualizations
│   │   ├── behavior_viz.py     # Behavioral data visualizations
│   │   └── combined_viz.py     # Combined analyses
│   └── analysis/               # Analysis modules
│       ├── __init__.py
│       ├── spatial_analysis.py # Place cells, grid cells, spatial info
│       ├── neural_analysis.py  # Population dynamics, correlations
│       └── statistics.py       # Statistical tests and summaries
│
├── webapp/                     # Web application components
│   ├── __init__.py
│   ├── layouts.py              # Dash layout components
│   ├── callbacks.py            # Dash callbacks
│   └── components/             # Reusable UI components
│       ├── __init__.py
│       ├── data_selector.py
│       ├── plot_controls.py
│       └── export_tools.py
│
├── tests/                      # Unit and integration tests
│   ├── __init__.py
│   ├── test_data_loader.py
│   ├── test_validators.py
│   └── test_visualizations.py
│
├── notebooks/                  # Jupyter notebooks for exploration
│   └── exploratory_analysis.ipynb
│
├── docs/                       # Documentation
│   ├── api_reference.md
│   ├── visualization_methods.md
│   └── literature_review.md    # Review of visualization techniques
│
└── data/                       # Your experimental data (not in git)
    └── ...
```

## Usage Examples

### Loading and Validating Data

```python
from src.data_discovery import DataDiscovery
from src.data_loader import DataLoader

# Discover all available datasets
discovery = DataDiscovery(data_root='./data')
sessions = discovery.get_all_sessions()

# Load specific session
loader = DataLoader()
neural_data, position_data, metadata = loader.load_session(
    animal='DON-007021',
    date='20211022',
    task='FS1'
)

# Validate time alignment
from src.validators import validate_time_alignment
is_valid, report = validate_time_alignment(neural_data, position_data, metadata)
print(report)
```

### Creating Visualizations

```python
from src.visualizations.neural_viz import plot_raster, plot_population_activity
from src.visualizations.behavior_viz import plot_trajectory, plot_occupancy

# Neural raster plot
fig_raster = plot_raster(neural_data, time_window=(0, 60))

# Trajectory with neural overlay
fig_combined = plot_trajectory_with_activity(
    position_data, 
    neural_data,
    cell_ids=[0, 5, 10]
)
```

## Development

### Running Tests

```bash
pytest tests/ -v --cov=src
```

### Code Formatting

```bash
black src/ webapp/ tests/
flake8 src/ webapp/ tests/
```

### Adding New Visualizations

1. Add your visualization function to the appropriate module in `src/visualizations/`
2. Document with docstring including references to methods/papers
3. Register in the web interface via `webapp/layouts.py`
4. Add tests in `tests/test_visualizations.py`

## Scientific Methods & References

This application implements state-of-the-art methods for neural and behavioral data analysis. See `docs/literature_review.md` for detailed references and methodological notes.

### Key Methods Implemented

- **Place Cell Analysis**: Skaggs et al. (1996) spatial information metric
- **Population Dynamics**: PCA and UMAP for dimensionality reduction
- **Event-Triggered Averages**: Aligned to behavioral events
- **Spatial Binning**: Occupancy-normalized rate maps
- **Grid Cell Analysis**: Autocorrelation-based detection (Hafting et al., 2005)

## Performance Optimization

- Lazy loading for large datasets
- Dask for parallel processing
- Numba JIT compilation for intensive computations
- Flask caching for repeated queries
- WebGL rendering for large scatter plots (via Plotly)

## Export & Reporting

- **Static Images**: PNG, SVG, PDF export via Plotly/Matplotlib
- **Interactive HTML**: Standalone HTML reports with embedded Plotly figures
- **Data Export**: CSV export of processed analysis results
- **Batch Processing**: Generate reports for multiple sessions

## Troubleshooting

### Common Issues

**Issue**: `ModuleNotFoundError` for specific packages
```bash
# Ensure environment is activated
conda activate neuro-viz

# Update environment
conda env update -f environment.yml --prune
```

**Issue**: Large dataset loading is slow
```bash
# Enable Dask for parallel loading (automatic for large datasets)
# Or pre-process data to HDF5 format for faster I/O
```

**Issue**: Web app doesn't start
```bash
# Check port availability
netstat -ano | findstr 8050

# Try different port
python app.py --port 8051
```

## Contributing

This is a scientific research tool. To extend functionality:

1. Document all methods with peer-reviewed references
2. Include validation tests
3. Maintain backward compatibility with existing data structures
4. Update this README and relevant documentation

## License

[Specify your license]

## Contact

[Your contact information]

## Acknowledgments

- Opexebo library for spatial analysis tools
- Plotly/Dash for interactive visualization framework
- The neuroscience open-source community

---

**Version**: 1.0.0  
**Last Updated**: October 2025
