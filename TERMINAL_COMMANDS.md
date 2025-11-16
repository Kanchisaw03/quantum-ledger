# Quantum Ledger v2 – Terminal Commands Reference

Complete reference of all terminal commands for setup, running, testing, and deployment.

## Initial Setup

### Clone Repository

```bash
git clone https://github.com/yourusername/QuantumLedger.git
cd QuantumLedger
```

### Create Virtual Environment

**Windows (PowerShell)**:
```powershell
python -m venv env
env\Scripts\Activate.ps1
```

**Windows (Command Prompt)**:
```cmd
python -m venv env
env\Scripts\activate
```

**macOS/Linux**:
```bash
python -m venv env
source env/bin/activate
```

### Install Dependencies

```bash
# Upgrade pip first
pip install --upgrade pip

# Install all dependencies
pip install -r requirements.txt

# Verify installation
python -c "import PySide6, fastapi, numpy; print('✓ OK')"
```

### Install Development Tools

```bash
pip install pytest pytest-cov black flake8 pyinstaller
```

## Running the Application

### Start Backend Server

**Development mode (with auto-reload)**:
```bash
uvicorn backend.main:app --reload
```

**Production mode**:
```bash
uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

**Using FastAPI CLI**:
```bash
fastapi run backend/main.py
```

**Custom port**:
```bash
uvicorn backend.main:app --port 8001
```

### Launch UI

```bash
python ui/main.py
```

**With verbose output**:
```bash
python -u ui/main.py
```

## Testing

### Run All Tests

```bash
pytest tests/ -v
```

### Run Specific Test File

```bash
pytest tests/test_simulator.py -v
```

### Run Specific Test

```bash
pytest tests/test_simulator.py::TestSimulationEngine::test_simulation_runs_successfully -v
```

### Run Tests with Coverage

```bash
pytest tests/ -v --cov=backend --cov-report=html
```

View coverage report:
```bash
# Windows
start htmlcov/index.html

# macOS
open htmlcov/index.html

# Linux
xdg-open htmlcov/index.html
```

### Run Tests with Output

```bash
pytest tests/ -v -s
```

### Run Tests Matching Pattern

```bash
pytest tests/ -k "simulation" -v
```

## Code Quality

### Format Code with Black

```bash
# Format all code
black backend/ ui/ tests/

# Format specific file
black backend/simulator.py

# Check without modifying
black --check backend/ ui/ tests/
```

### Check Style with Flake8

```bash
# Check all code
flake8 backend/ ui/ tests/

# Check specific file
flake8 backend/simulator.py

# Show statistics
flake8 backend/ ui/ tests/ --statistics
```

### Check for Syntax Errors

```bash
python -m py_compile backend/*.py ui/*.py tests/*.py
```

## API Testing

### Health Check

```bash
curl http://localhost:8000/health
```

### View API Documentation

```bash
# Interactive docs (Swagger UI)
# Open in browser: http://localhost:8000/docs

# Alternative docs (ReDoc)
# Open in browser: http://localhost:8000/redoc
```

### Run Simulation via API

```bash
curl -X POST http://localhost:8000/simulations/run \
  -H "Content-Type: application/json" \
  -d @examples/sample_config.json
```

### Get Simulation Results

```bash
curl http://localhost:8000/simulations/{run_id}
```

### List All Simulations

```bash
curl http://localhost:8000/simulations?limit=20
```

### Generate Summary

```bash
curl -X POST http://localhost:8000/summaries/generate \
  -H "Content-Type: application/json" \
  -d '{"run_id": "{run_id}", "max_length": 150}'
```

### Export to CSV

```bash
curl http://localhost:8000/export/{run_id}/csv > results.csv
```

### Export to JSON

```bash
curl http://localhost:8000/export/{run_id}/json > results.json
```

## Data Export

### Export to PDF

```bash
python scripts/export_pdf.py {run_id} report.pdf
```

Example:
```bash
python scripts/export_pdf.py MarketShock_20240101_120000 report.pdf
```

### Export All Simulations

```bash
# Create export directory
mkdir exports

# Export each simulation
for run_id in $(curl -s http://localhost:8000/simulations | jq -r '.simulations[].run_id'); do
  python scripts/export_pdf.py "$run_id" "exports/$run_id.pdf"
done
```

## Building Executables

### Build with PyInstaller

**Single executable**:
```bash
pyinstaller --onefile --windowed --name "QuantumLedger" ui/main.py
```

**With custom icon (Windows)**:
```bash
pyinstaller --onefile --windowed --name "QuantumLedger" --icon=icon.ico ui/main.py
```

**With custom icon (macOS)**:
```bash
pyinstaller --onefile --windowed --name "QuantumLedger" --icon=icon.icns ui/main.py
```

**Verbose output**:
```bash
pyinstaller --onefile --windowed --name "QuantumLedger" -v ui/main.py
```

### Build with Briefcase

```bash
# Build
briefcase build

# Run
briefcase run

# Create installer/package
briefcase package
```

## Environment Variables

### Set Hugging Face Token

**Windows (PowerShell)**:
```powershell
$env:HF_TOKEN = "hf_xxxxxxxxxxxxx"
```

**Windows (Command Prompt)**:
```cmd
set HF_TOKEN=hf_xxxxxxxxxxxxx
```

**macOS/Linux**:
```bash
export HF_TOKEN="hf_xxxxxxxxxxxxx"
```

**Permanent (macOS/Linux)**:
```bash
echo 'export HF_TOKEN="hf_xxxxxxxxxxxxx"' >> ~/.bashrc
source ~/.bashrc
```

### Verify Environment Variable

```bash
# Windows
echo %HF_TOKEN%

# macOS/Linux
echo $HF_TOKEN
```

## Database Management

### Check Database Size

```bash
# Windows
dir quantum_ledger.db quantum_ledger.h5

# macOS/Linux
ls -lh quantum_ledger.db quantum_ledger.h5
```

### Backup Database

```bash
# Windows
copy quantum_ledger.db quantum_ledger.db.backup
copy quantum_ledger.h5 quantum_ledger.h5.backup

# macOS/Linux
cp quantum_ledger.db quantum_ledger.db.backup
cp quantum_ledger.h5 quantum_ledger.h5.backup
```

### Reset Database

```bash
# Windows
del quantum_ledger.db quantum_ledger.h5

# macOS/Linux
rm quantum_ledger.db quantum_ledger.h5
```

## Debugging

### Enable Debug Logging

```bash
# Backend
LOGLEVEL=DEBUG uvicorn backend.main:app --reload

# UI
python -u ui/main.py
```

### Check Port Usage

**Windows**:
```powershell
netstat -ano | findstr :8000
```

**macOS/Linux**:
```bash
lsof -i :8000
```

### Kill Process on Port

**Windows**:
```powershell
taskkill /PID {PID} /F
```

**macOS/Linux**:
```bash
kill -9 {PID}
```

## Git Commands

### Create Feature Branch

```bash
git checkout -b feature/my-feature
```

### Commit Changes

```bash
git add .
git commit -m "Add feature: description"
```

### Push to Remote

```bash
git push origin feature/my-feature
```

### Create Pull Request

```bash
# On GitHub, create PR from feature branch to main
```

### Update from Remote

```bash
git fetch origin
git pull origin main
```

## Cleanup

### Remove Virtual Environment

**Windows**:
```powershell
rmdir /s env
```

**macOS/Linux**:
```bash
rm -rf env
```

### Remove Build Artifacts

```bash
# Windows
rmdir /s build dist *.egg-info

# macOS/Linux
rm -rf build dist *.egg-info
```

### Remove Cache Files

```bash
# Windows
for /d /r . %d in (__pycache__) do @if exist "%d" rmdir /s /q "%d"

# macOS/Linux
find . -type d -name __pycache__ -exec rm -rf {} +
find . -type f -name "*.pyc" -delete
```

## Useful Aliases (macOS/Linux)

Add to `~/.bashrc` or `~/.zshrc`:

```bash
# Activate virtual environment
alias activate='source env/bin/activate'

# Run backend
alias backend='uvicorn backend.main:app --reload'

# Run UI
alias ui='python ui/main.py'

# Run tests
alias test='pytest tests/ -v'

# Format code
alias fmt='black backend/ ui/ tests/'

# Check style
alias lint='flake8 backend/ ui/ tests/'
```

Then use:
```bash
activate
backend
ui
test
fmt
lint
```

## Complete Workflow Example

```bash
# 1. Setup
git clone https://github.com/yourusername/QuantumLedger.git
cd QuantumLedger
python -m venv env
source env/bin/activate  # or env\Scripts\activate on Windows
pip install -r requirements.txt

# 2. Development
git checkout -b feature/my-feature
# ... make changes ...
black backend/ ui/ tests/
flake8 backend/ ui/ tests/
pytest tests/ -v

# 3. Running
# Terminal 1
uvicorn backend.main:app --reload

# Terminal 2
python ui/main.py

# 4. Testing
pytest tests/ -v --cov=backend

# 5. Export
python scripts/export_pdf.py MarketShock_20240101_120000 report.pdf

# 6. Build
pyinstaller --onefile --windowed --name "QuantumLedger" ui/main.py

# 7. Commit
git add .
git commit -m "Add feature: description"
git push origin feature/my-feature
```

---

