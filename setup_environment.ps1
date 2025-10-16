# Neural Data Visualization Platform - Environment Setup Script
# PowerShell script for Windows

Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 58) -ForegroundColor Cyan
Write-Host "Neural Data Visualization Platform - Setup" -ForegroundColor Cyan
Write-Host ("=" * 60) -ForegroundColor Cyan
Write-Host ""

# Check if conda is available
try {
    $condaVersion = conda --version 2>$null
    Write-Host "✓ Conda found: $condaVersion" -ForegroundColor Green
} catch {
    Write-Host "✗ Conda not found. Please install Miniconda or Anaconda first." -ForegroundColor Red
    Write-Host "Download from: https://docs.conda.io/en/latest/miniconda.html" -ForegroundColor Yellow
    exit 1
}

Write-Host ""

# Check if environment already exists
$envExists = conda env list | Select-String "neuro-viz"

if ($envExists) {
    Write-Host "⚠️  Environment 'neuro-viz' already exists." -ForegroundColor Yellow
    $response = Read-Host "Do you want to remove and recreate it? (y/N)"
    
    if ($response -eq 'y' -or $response -eq 'Y') {
        Write-Host "Removing existing environment..." -ForegroundColor Yellow
        conda deactivate 2>$null
        conda remove -n neuro-viz --all -y
        Write-Host "✓ Removed existing environment" -ForegroundColor Green
    } else {
        Write-Host "Keeping existing environment. You can update it with:" -ForegroundColor Yellow
        Write-Host "  conda env update -f environment.yml --prune" -ForegroundColor Cyan
        exit 0
    }
}

Write-Host ""
Write-Host "Creating conda environment (this may take a few minutes)..." -ForegroundColor Cyan
Write-Host ""

# Create the environment
conda env create -f environment.yml

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host ("=" * 60) -ForegroundColor Green
    Write-Host "✓ Environment created successfully!" -ForegroundColor Green
    Write-Host ("=" * 60) -ForegroundColor Green
    Write-Host ""
    Write-Host "To activate the environment, run:" -ForegroundColor Cyan
    Write-Host "  conda activate neuro-viz" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Then verify the installation with:" -ForegroundColor Cyan
    Write-Host "  python quickstart.py" -ForegroundColor Yellow
    Write-Host ""
} else {
    Write-Host ""
    Write-Host "✗ Environment creation failed!" -ForegroundColor Red
    Write-Host "Please check the error messages above." -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Common issues:" -ForegroundColor Cyan
    Write-Host "  1. Network connectivity problems" -ForegroundColor White
    Write-Host "  2. Disk space insufficient" -ForegroundColor White
    Write-Host "  3. Conflicting packages - try removing gdk-pixbuf from environment.yml" -ForegroundColor White
    Write-Host ""
    exit 1
}
