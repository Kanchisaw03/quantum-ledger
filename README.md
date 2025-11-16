# Quantum Ledger v2 – Desktop Application

A local-first Python desktop application for simulating multiverse financial futures using Monte Carlo methods. Quantum Ledger v2 combines a PySide6 (Qt6) GUI with a FastAPI backend, storing results locally in SQLite and HDF5.

## Features

- **Local-First Architecture**: All components run on your machine. No cloud, no external dependencies.
- **Monte Carlo Simulations**: NumPy/SciPy-powered simulation engine for multivariate financial scenarios.
- **Interactive Dashboard**: PySide6-based UI with real-time visualization using pyqtgraph and VisPy.
- **Persistent Storage**: SQLite for metadata, HDF5 for large time-series arrays.
- **AI Summaries**: Hugging Face integration (online API or offline local models) for executive summaries.
- **PDF Export**: Generate professional reports with charts, statistics, and LLM summaries.
- **Cross-Platform**: Runs on Windows, macOS, and Linux.

## Quick Start

### Prerequisites

- Python 3.10 or higher
- pip (Python package manager)
- Virtual environment (recommended)

### Installation

1. **Clone or download the repository**:
   ```bash
   git clone https://github.com/yourusername/QuantumLedger.git
   cd QuantumLedger
   ```

2. **Create and activate a virtual environment**:
   ```bash
   # Windows
   python -m venv env
   env\Scripts\activate

   # macOS/Linux
   python -m venv env
   source env/bin/activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

### Running the Application

#### Step 1: Set Hugging Face Token (Required)

The application requires a Hugging Face API token for AI-powered summaries.

**Get your token**: https://huggingface.co/settings/tokens

**Set the environment variable**:

```bash
# Windows (Command Prompt)
set HF_TOKEN=hf_your_token_here

# Windows (PowerShell)
$env:HF_TOKEN="hf_your_token_here"

# macOS/Linux
export HF_TOKEN="hf_your_token_here"
```

#### Terminal 1: Start the FastAPI Backend
```bash
# Windows (Command Prompt)
set HF_TOKEN=hf_your_token_here
uvicorn backend.main:app --reload --port 8000

# Windows (PowerShell)
$env:HF_TOKEN="hf_your_token_here"
uvicorn backend.main:app --reload --port 8000

# macOS/Linux
export HF_TOKEN="hf_your_token_here"
uvicorn backend.main:app --reload --port 8000
```

The backend will start at `http://localhost:8000`. API documentation is available at `http://localhost:8000/docs`.

#### Terminal 2: Launch the UI
```bash
python ui/main.py
```

This opens the Quantum Ledger desktop window. The UI automatically connects to the backend.

### Configuration

1. **Simulation Parameters**: Edit `examples/sample_config.json` to customize simulation settings.
2. **Hugging Face Integration** (required):
   - Set `HF_TOKEN` environment variable before running the backend
   - The token is used for AI-powered summaries via Hugging Face Inference API
   - See `ENV_SETUP.md` for detailed setup instructions

### Testing

Run unit tests with pytest:
```bash
pytest tests/ -v
```

### Building a Standalone Executable

#### Using PyInstaller (Windows/macOS)
```bash
pip install pyinstaller
pyinstaller --onefile --windowed --name "QuantumLedger" ui/main.py
```

The executable will be in the `dist/` folder.

#### Using Briefcase (Cross-Platform)
```bash
pip install briefcase
briefcase build
briefcase run
```

### Project Structure

```
QuantumLedger/
├── backend/
│   ├── main.py              # FastAPI app and endpoints
│   ├── simulator.py         # Core simulation engine
│   ├── storage.py           # SQLite/HDF5 handlers
│   └── model_summary.py     # Hugging Face integration
├── ui/
│   └── main.py              # PySide6 desktop GUI
├── tests/
│   └── test_simulator.py    # Unit tests
├── examples/
│   └── sample_config.json   # Example simulation config
├── scripts/
│   └── export_pdf.py        # PDF export utility
├── .github/
│   └── workflows/
│       └── ci.yml           # GitHub Actions CI
├── requirements.txt         # Python dependencies
├── README.md                # This file
├── LICENSE                  # MIT License
└── .gitignore               # Git ignore rules
```

## Usage Guide

### 1. Configure a Simulation

Edit `examples/sample_config.json` or create a new config file:

```json
{
  "simulation_name": "MarketShock",
  "num_paths": 10000,
  "time_horizon": 252,
  "initial_values": {"Stock": 100.0, "Bond": 95.0},
  "drift_rates": {"Stock": 0.07, "Bond": 0.03},
  "volatilities": {"Stock": 0.15, "Bond": 0.05},
  "correlation": 0.2,
  "random_seed": 42
}
```

### 2. Run a Simulation

1. Open the Quantum Ledger UI.
2. Load the config file or enter parameters manually.
3. Click "Run Simulation".
4. View results in real-time charts.

### 3. Generate Summary

After a simulation completes, click "Generate Summary" to create an AI-powered executive summary using Hugging Face.

### 4. Export Results

Click "Export to PDF" to generate a professional report including:
- Simulation configuration
- Charts and visualizations
- Statistical metrics
- Executive summary

## Hugging Face Integration

### API-Based Summaries (Recommended)

The app uses **Hugging Face free-tier Inference API** for AI-powered summaries:

- ✓ No local model download required
- ✓ Fast cloud-based inference
- ✓ Free-tier with generous usage limits
- ✓ Uses `facebook/bart-large-cnn` model

**Setup:**
```bash
# Option 1: Set environment variable
export HF_TOKEN="your_hf_token_here"

# Option 2: Use default token (included in code)
# The app has a default token configured
```

**Note**: The app includes a default HF token for immediate use. You can override it with your own token via the `HF_TOKEN` environment variable.

## Development

### Running Tests

```bash
pytest tests/ -v --cov=backend
```

### Code Style

Follow PEP 8. Use `black` for formatting:
```bash
pip install black
black backend/ ui/ tests/
```

### Adding New Features

1. Create a feature branch: `git checkout -b feature/my-feature`
2. Implement and test your changes.
3. Submit a pull request.

## Troubleshooting

### Backend won't start
- Ensure port 8000 is not in use: `lsof -i :8000` (macOS/Linux) or `netstat -ano | findstr :8000` (Windows)
- Try a different port: `uvicorn backend.main:app --port 8001`

### UI can't connect to backend
- Verify the backend is running at `http://localhost:8000`
- Check firewall settings (localhost should be allowed)

### Hugging Face summaries are slow
- Use a smaller model: edit `backend/model_summary.py` and change the model name
- Or set `HF_TOKEN` to use the faster API

### Out of memory during simulations
- Reduce `num_paths` in the config
- Use a smaller time horizon
- Ensure no other memory-intensive apps are running

## License

MIT License. See `LICENSE` file for details.

## Contributing

Contributions are welcome! Please see `CONTRIBUTING.md` for guidelines.

## References

- [PySide6 Documentation](https://doc.qt.io/qtforpython/)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [NumPy Documentation](https://numpy.org/doc/)
- [Hugging Face Hub](https://huggingface.co/)
- [PyInstaller Documentation](https://pyinstaller.org/)

## Support

For issues, questions, or suggestions, please open a GitHub issue or contact the maintainers.

---

**Quantum Ledger v2** – Simulating financial futures, locally.
