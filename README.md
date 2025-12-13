# Quantum Ledger v2.1 – AI-Driven Decision Intelligence

A local-first Python desktop application for strategic financial analysis and decision intelligence. Quantum Ledger v2 combines Monte Carlo simulations with an AI-driven decision agent to help executives understand the downstream impact of decisions and receive structured recommendations.

## What's New in v2

- **Decision Agent Loop** - AI-driven analysis with iterative scenario refinement
- **Executive-Grade Outputs** - Primary recommendation + 2 alternatives with confidence scores
- **Scenario Memory** - Historical comparison layer for referencing past outcomes
- **Enhanced Metrics** - Max drawdown, stability score, Sharpe ratio
- **Local HF Fallback** - Works without HF_TOKEN using local transformers

## Features

- **Local-First Architecture**: All components run on your machine. No cloud required.
- **Monte Carlo Simulations**: NumPy/SciPy-powered simulation engine for financial scenarios.
- **Decision Agent**: AI-driven agent that generates strategic recommendations.
- **Interactive Dashboard**: PySide6-based UI with real-time visualization.
- **Persistent Storage**: SQLite for metadata, HDF5 for large time-series arrays.
- **AI Summaries**: Hugging Face integration (API or local pipeline).
- **PDF Export**: Generate professional reports with recommendations and metrics.

## Quick Start

### Prerequisites

- Python 3.10 or higher
- pip (Python package manager)

### Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/QuantumLedger.git
cd QuantumLedger

# Create virtual environment
python -m venv env
env\Scripts\activate  # Windows
# source env/bin/activate  # macOS/Linux

# Install dependencies
pip install -r requirements.txt
```

### Running the Application

#### Option 1: With HF Token (Recommended)

```bash
# Set HF token for faster API-based summaries
$env:HF_TOKEN="hf_your_token_here"  # PowerShell
# export HF_TOKEN="hf_your_token_here"  # Linux/macOS

# Start backend
uvicorn backend.main:app --reload --port 8000

# In another terminal, start UI
python ui/main.py
```

#### Option 2: Without HF Token (Local Fallback)

```bash
# Start backend (will use local transformers pipeline)
uvicorn backend.main:app --reload --port 8000

# In another terminal, start UI
python ui/main.py
```

---

## API Reference

### Decision Agent Endpoint

**POST /agent/analyze**

Run the AI decision agent to analyze scenarios and generate recommendations.

```bash
curl -X POST http://localhost:8000/agent/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "goal": "capital_preservation",
    "constraints": {
      "risk_tolerance": 0.10,
      "time_horizon": 252,
      "max_volatility": 0.15,
      "max_drawdown": 0.10
    },
    "portfolio": {
      "initial_values": {"Stock": 100, "Bond": 95},
      "drift_rates": {"Stock": 0.07, "Bond": 0.03},
      "volatilities": {"Stock": 0.15, "Bond": 0.05}
    },
    "num_paths": 10000
  }'
```

**Response:**
```json
{
  "success": true,
  "run_id": "agent_Analysis_20241213_220000",
  "primary_recommendation": {
    "description": "A conservative approach...",
    "confidence": 85,
    "key_risk": "Market volatility may exceed targets"
  },
  "alternatives": [...],
  "explanation": "Based on comprehensive analysis..."
}
```

### Strategic Goals

| Goal | Description |
|------|-------------|
| `capital_preservation` | Minimize risk, protect capital |
| `growth` | Moderate growth with balanced risk |
| `stability` | Minimize volatility |
| `balanced` | Balance between growth and stability |
| `aggressive_growth` | Maximum growth, higher risk tolerance |

---

## Project Structure

```
QuantumLedger/
├── backend/
│   ├── main.py              # FastAPI app and endpoints
│   ├── simulator.py         # Monte Carlo simulation engine
│   ├── storage.py           # SQLite/HDF5 handlers
│   ├── model_summary.py     # HF integration (API + local fallback)
│   ├── decision_agent.py    # V2: AI decision agent loop
│   ├── executive_output.py  # V2: Executive output formatter
│   ├── scenario_memory.py   # V2: Historical comparison
│   └── ui_contracts.py      # V2: UI integration helpers
├── ui/
│   └── main.py              # PySide6 desktop GUI
├── tests/
│   ├── test_simulator.py    # Simulation tests
│   └── test_decision_agent.py  # V2: Agent tests
├── scripts/
│   └── export_pdf.py        # PDF export utility
├── requirements.txt
├── README.md
└── MIGRATION.md             # V1 → V2 migration guide
```

---

## Testing

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ -v --cov=backend
```

---

## Configuration

### Constraints Reference

| Constraint | Range | Default | Description |
|------------|-------|---------|-------------|
| `risk_tolerance` | 0-1 | 0.15 | Maximum acceptable VaR |
| `time_horizon` | 1+ | 252 | Analysis period in days |
| `max_volatility` | 0-1 | 0.20 | Maximum portfolio volatility |
| `max_drawdown` | 0-1 | 0.15 | Maximum drawdown limit |
| `max_capital_exposure` | 0-1 | 1.0 | Capital at risk limit |

---

## Troubleshooting

### Backend won't start
- Check port 8000 is not in use
- Verify all dependencies are installed

### Summary generation slow
- Set `HF_TOKEN` environment variable for faster API-based summaries
- First run without token downloads the model (~500MB)

### Agent returns low confidence
- Loosen constraints or adjust portfolio parameters
- Try different strategic goals

---

## License

MIT License. See `LICENSE` file.

---

**Quantum Ledger v2** – AI-Driven Decision Intelligence for Strategic Financial Analysis.
