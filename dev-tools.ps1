# PowerShell script for development tasks
# Usage: .\dev-tools.ps1 <command>

param(
    [Parameter(Mandatory=$true)]
    [string]$Command
)

function Show-Help {
    Write-Host "Available commands:" -ForegroundColor Green
    Write-Host "  install      - Install production dependencies"
    Write-Host "  install-dev  - Install development dependencies"
    Write-Host "  clean        - Clean build artifacts and cache"
    Write-Host "  lint         - Run all linting tools"
    Write-Host "  format       - Format code with black and isort"
    Write-Host "  type-check   - Run mypy type checking"
    Write-Host "  test         - Run all tests"
    Write-Host "  test-cov     - Run tests with coverage"
    Write-Host "  test-quick   - Run tests without coverage"
    Write-Host "  build        - Build package"
}

function Install-Prod {
    Write-Host "Installing production dependencies..." -ForegroundColor Yellow
    pip install -r requirements.txt
}

function Install-Dev {
    Write-Host "Installing development dependencies..." -ForegroundColor Yellow
    pip install -r requirements/dev.txt
    pip install -e .
}

function Clean-Artifacts {
    Write-Host "Cleaning build artifacts..." -ForegroundColor Yellow
    Remove-Item -Recurse -Force build -ErrorAction SilentlyContinue
    Remove-Item -Recurse -Force dist -ErrorAction SilentlyContinue
    Remove-Item -Recurse -Force *.egg-info -ErrorAction SilentlyContinue
    Remove-Item -Recurse -Force .pytest_cache -ErrorAction SilentlyContinue
    Remove-Item -Recurse -Force .mypy_cache -ErrorAction SilentlyContinue
    Remove-Item -Force .coverage -ErrorAction SilentlyContinue
    Get-ChildItem -Recurse -Name __pycache__ | Remove-Item -Recurse -Force
    Get-ChildItem -Recurse -Filter "*.pyc" | Remove-Item -Force
}

function Run-Lint {
    Write-Host "Running linting tools..." -ForegroundColor Yellow
    flake8 src tests
    mypy src tests
    black --check src tests
    isort --check-only src tests
}

function Format-Code {
    Write-Host "Formatting code..." -ForegroundColor Yellow
    black src tests
    isort src tests
}

function Type-Check {
    Write-Host "Running type checking..." -ForegroundColor Yellow
    mypy src tests
}

function Run-Tests {
    Write-Host "Running all tests..." -ForegroundColor Yellow
    pytest tests/ -v --cov=src --cov-report=html --cov-report=term
}

function Run-TestsCov {
    Write-Host "Running tests with coverage..." -ForegroundColor Yellow
    pytest tests/ -v --cov=src --cov-report=html --cov-report=term --cov-fail-under=80
}

function Run-TestsQuick {
    Write-Host "Running quick tests..." -ForegroundColor Yellow
    pytest tests/ -v
}

function Build-Package {
    Write-Host "Building package..." -ForegroundColor Yellow
    python -m build
}

# Execute command
switch ($Command.ToLower()) {
    "help" { Show-Help }
    "install" { Install-Prod }
    "install-dev" { Install-Dev }
    "clean" { Clean-Artifacts }
    "lint" { Run-Lint }
    "format" { Format-Code }
    "type-check" { Type-Check }
    "test" { Run-Tests }
    "test-cov" { Run-TestsCov }
    "test-quick" { Run-TestsQuick }
    "build" { Build-Package }
    default { 
        Write-Host "Unknown command: $Command" -ForegroundColor Red
        Show-Help
    }
}