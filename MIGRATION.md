# Quantum Ledger V1 → V2 Migration Guide

This document provides instructions for upgrading from Quantum Ledger v1 to v2.

## Overview

Quantum Ledger v2 adds **AI-driven decision intelligence** capabilities on top of the existing simulation architecture. The upgrade is non-breaking and preserves all v1 functionality.

---

## Breaking Changes

> [!IMPORTANT]
> The `HF_TOKEN` environment variable is now **optional** (previously required). If not set, the system will fall back to a local transformers pipeline.

### Terminology Updates

The following terminology has been updated throughout the codebase and outputs:

| Old Term (v1) | New Term (v2) |
|---------------|---------------|
| quantum | scenario |
| multiverse | outcome path |
| timeline | strategic option |
| simulation | analysis |
| path | outcome path |

---

## New Features

### 1. Decision Agent (`/agent/analyze` endpoint)

A new AI-driven decision agent that:
- Accepts strategic goals (capital_preservation, growth, stability, balanced, aggressive_growth)
- Enforces constraints (risk tolerance, volatility limits, drawdown limits)
- Runs iterative simulations (2-5 iterations)
- Produces primary recommendation + 2 alternatives
- Assigns confidence scores (0-100%)
- Generates natural-language explanations

### 2. Scenario Memory

Historical comparison layer that:
- Persists scenario embeddings
- Computes similarity between runs
- References past outcomes in explanations

### 3. Enhanced Metrics

New simulation metrics:
- `max_drawdown` - Maximum peak-to-trough decline
- `stability_score` - Portfolio stability rating (0-100)
- `sharpe_ratio` - Risk-adjusted return

---

## Migration Steps

### Step 1: Update Dependencies

No new dependencies are required. Existing `requirements.txt` works.

### Step 2: Database Migration (Automatic)

The scenario embeddings table is created automatically on first run:

```sql
CREATE TABLE IF NOT EXISTS scenario_embeddings (
    run_id TEXT PRIMARY KEY,
    simulation_name TEXT NOT NULL,
    created_at TEXT NOT NULL,
    embedding TEXT NOT NULL,
    goal TEXT,
    constraints TEXT,
    confidence_score REAL,
    recommendation_summary TEXT
);
```

### Step 3: Environment Variables

**Optional (Recommended):**
```bash
# For HF API (recommended, faster)
export HF_TOKEN="hf_your_token_here"

# OR let it fall back to local transformers
# (no token needed, slower first run due to model download)
```

### Step 4: Verify Installation

```bash
# Start backend
cd QuantumLedger
uvicorn backend.main:app --reload --port 8000

# Test health endpoint
curl http://localhost:8000/health
# Expected: {"status":"healthy","version":"2.1.0",...}

# Test new agent endpoint
curl -X POST http://localhost:8000/agent/analyze \
  -H "Content-Type: application/json" \
  -d '{"goal":"balanced","constraints":{"risk_tolerance":0.15,"time_horizon":252},"portfolio":{"initial_values":{"Stock":100},"drift_rates":{"Stock":0.07},"volatilities":{"Stock":0.15}}}'
```

---

## New API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/agent/analyze` | POST | Run decision agent analysis |
| `/scenarios/similar/{run_id}` | GET | Find similar historical scenarios |
| `/scenarios/history` | GET | List scenario analysis history |

---

## Testing

Run the new test suite:

```bash
pytest tests/test_decision_agent.py -v
```

---

## Rollback

To rollback to v1 behavior:

1. Set `HF_TOKEN` environment variable (required in v1)
2. Use only the v1 endpoints (`/simulations/*`, `/summaries/*`)
3. The new v2 endpoints will still work but are optional

---

## Questions?

See the updated `README.md` for full documentation or open an issue on GitHub.
