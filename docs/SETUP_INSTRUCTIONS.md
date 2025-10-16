# Setup Instructions

## Quick Setup (Recommended)

Run the automated setup script:

```powershell
.\setup_environment.ps1
```

Then activate and verify:

```powershell
conda activate neuro-viz
python quickstart.py
```

## Manual Setup

If the automated script fails, follow these steps:

### Step 1: Remove existing environment (if any)

```powershell
conda deactivate
conda remove -n neuro-viz --all -y
```

### Step 2: Create environment

```powershell
conda env create -f environment.yml
```

### Step 3: Activate and verify

```powershell
conda activate neuro-viz
python quickstart.py
```

## Troubleshooting

### Issue: NumPy 2.x compatibility errors

**Symptoms:**
```
A module that was compiled using NumPy 1.x cannot be run in NumPy 2.3.3
AttributeError: _ARRAY_API not found
```

**Solution:**
```powershell
conda activate neuro-viz
pip install "numpy==1.26.4" --force-reinstall
pip install matplotlib --force-reinstall
```

### Issue: Missing matplotlib

**Solution:**
```powershell
conda activate neuro-viz
conda install matplotlib=3.8 -y
```

### Issue: Missing PyYAML

**Solution:**
```powershell
conda activate neuro-viz
conda install pyyaml=6.0 -y
```

### Issue: gdk-pixbuf post-link script failure

This is a known conda issue on Windows and can be safely ignored if other packages install correctly.

**Workaround:**
```powershell
conda activate neuro-viz
conda install --no-deps numpy=1.26 matplotlib=3.8 scipy pandas plotly dash -y
```

### Issue: Environment activation doesn't work

**Solution:**
1. Restart your terminal/PowerShell
2. Make sure conda is initialized:
   ```powershell
   conda init powershell
   ```
3. Restart terminal again
4. Try activating:
   ```powershell
   conda activate neuro-viz
   ```

## Verification

After setup, verify your installation:

```powershell
conda activate neuro-viz
python -c "import numpy as np; import matplotlib; import yaml; import dash; print('NumPy:', np.__version__); print('Matplotlib:', matplotlib.__version__); print('All packages OK!')"
```

Expected output:
```
NumPy: 1.26.x
Matplotlib: 3.8.x
All packages OK!
```

## Alternative: Minimal Environment

If you continue to have issues, you can create a minimal working environment:

```powershell
conda create -n neuro-viz-minimal python=3.11 numpy=1.26 scipy pandas matplotlib pyyaml plotly dash flask jupyter -y
conda activate neuro-viz-minimal
pip install dash-bootstrap-components scikit-learn umap-learn opexebo pingouin
```

## Next Steps

Once your environment is set up:

1. **Explore the data structure:**
   ```powershell
   python -c "from src.data_discovery import DataDiscovery; d = DataDiscovery(); d.scan_data_directory()"
   ```

2. **Run the web application:**
   ```powershell
   python app.py
   ```

3. **Open Jupyter for exploration:**
   ```powershell
   jupyter lab
   ```

## Getting Help

If you encounter other issues:

1. Check conda environment packages:
   ```powershell
   conda list
   ```

2. Check Python path:
   ```powershell
   python -c "import sys; print(sys.executable)"
   ```

3. Export your environment for debugging:
   ```powershell
   conda env export > my_environment.yml
   ```
