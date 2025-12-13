"""
Quantum Ledger v2 - FastAPI Backend
Main application entry point for the backend API server.
Handles simulation requests, data retrieval, summary generation, and decision intelligence.
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Any
import json
import os
from datetime import datetime
import logging

from .simulator import SimulationEngine
from .storage import StorageManager
from .model_summary import SummaryGenerator
from .decision_agent import DecisionAgent, StrategicGoal, Constraints
from .executive_output import ExecutiveOutputFormatter, format_for_ui
from .scenario_memory import ScenarioMemory

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Quantum Ledger v2 API",
    description="AI-driven decision intelligence backend for strategic financial analysis",
    version="2.1.0"
)

# Add CORS middleware to allow frontend connections
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize components
storage = StorageManager()
simulator = SimulationEngine()
summary_generator = SummaryGenerator()
decision_agent = DecisionAgent(simulator=simulator)
executive_formatter = ExecutiveOutputFormatter()
scenario_memory = ScenarioMemory()

# ============================================================================
# Pydantic Models for Request/Response Validation
# ============================================================================

class SimulationConfig(BaseModel):
    """Configuration for a simulation run."""
    simulation_name: str
    num_paths: int
    time_horizon: int
    initial_values: Dict[str, float]
    drift_rates: Dict[str, float]
    volatilities: Dict[str, float]
    correlation: float
    random_seed: Optional[int] = None


class SimulationResult(BaseModel):
    """Result of a completed simulation."""
    run_id: str
    simulation_name: str
    status: str
    created_at: str
    num_paths: int
    time_horizon: int
    mean_return: float
    std_return: float
    min_return: Optional[float] = None
    max_return: Optional[float] = None
    percentile_5: float
    percentile_95: float
    var_95: Optional[float] = None
    cvar_95: Optional[float] = None


class SummaryRequest(BaseModel):
    """Request to generate a summary for a simulation."""
    run_id: str
    max_length: Optional[int] = 150


class SummaryResponse(BaseModel):
    """Response containing a generated summary."""
    run_id: str
    summary: str
    generated_at: str


# V2 Decision Agent Models
class ConstraintsModel(BaseModel):
    """Investment constraints for decision analysis."""
    risk_tolerance: float = Field(0.15, ge=0, le=1, description="Max acceptable risk (0-1)")
    time_horizon: int = Field(252, ge=1, description="Analysis period in days")
    max_volatility: float = Field(0.20, ge=0, le=1, description="Max acceptable volatility (0-1)")
    max_capital_exposure: float = Field(1.0, ge=0, le=1, description="Max capital at risk (0-1)")
    max_drawdown: float = Field(0.15, ge=0, le=1, description="Max acceptable drawdown (0-1)")


class PortfolioConfig(BaseModel):
    """Portfolio configuration for analysis."""
    initial_values: Dict[str, float]
    drift_rates: Dict[str, float]
    volatilities: Dict[str, float]


class AgentAnalysisRequest(BaseModel):
    """Request for decision agent analysis."""
    goal: str = Field(..., description="Strategic goal: capital_preservation, growth, stability, balanced, aggressive_growth")
    constraints: ConstraintsModel
    portfolio: PortfolioConfig
    correlation: float = Field(0.2, ge=-1, le=1)
    num_paths: int = Field(10000, ge=100, le=100000)
    random_seed: Optional[int] = None
    scenario_name: Optional[str] = "Strategic Analysis"


class AgentAnalysisResponse(BaseModel):
    """Response from decision agent analysis."""
    success: bool
    run_id: str
    primary_recommendation: Dict[str, Any]
    alternatives: List[Dict[str, Any]]
    metrics_summary: Dict[str, Any]
    explanation: str
    historical_reference: Optional[str] = None
    iterations_run: int
    constraints_satisfied: bool


# ============================================================================
# Health & Status Endpoints
# ============================================================================

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": "2.1.0"
    }


@app.get("/status")
async def get_status():
    """Get application status and statistics."""
    return {
        "status": "running",
        "timestamp": datetime.now().isoformat(),
        "storage_path": storage.db_path,
        "hf_token_set": bool(os.environ.get("HF_TOKEN")),
    }


# ============================================================================
# Simulation Endpoints
# ============================================================================

@app.post("/simulations/run", response_model=Dict[str, Any])
async def run_simulation(config: SimulationConfig, background_tasks: BackgroundTasks):
    """
    Start a new simulation run.
    
    Args:
        config: Simulation configuration
        background_tasks: FastAPI background tasks
        
    Returns:
        Dictionary with run_id and status
    """
    try:
        logger.info(f"Starting simulation: {config.simulation_name}")
        
        # Run simulation
        results = simulator.run_simulation(
            num_paths=config.num_paths,
            time_horizon=config.time_horizon,
            initial_values=config.initial_values,
            drift_rates=config.drift_rates,
            volatilities=config.volatilities,
            correlation=config.correlation,
            random_seed=config.random_seed
        )
        
        # Save results to storage
        run_id = storage.save_simulation(
            simulation_name=config.simulation_name,
            config=config.dict(),
            results=results
        )
        
        logger.info(f"Simulation completed: {run_id}")
        
        return {
            "run_id": run_id,
            "status": "completed",
            "message": f"Simulation '{config.simulation_name}' completed successfully"
        }
        
    except Exception as e:
        logger.error(f"Simulation error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/simulations/{run_id}", response_model=SimulationResult)
async def get_simulation_result(run_id: str):
    """
    Retrieve results for a specific simulation run.
    
    Args:
        run_id: Unique simulation run identifier
        
    Returns:
        Simulation results and statistics
    """
    try:
        result = storage.get_simulation(run_id)
        if not result:
            raise HTTPException(status_code=404, detail=f"Simulation {run_id} not found")
        
        # Extract num_paths and time_horizon from config
        config = result.get('config', {})
        result['num_paths'] = config.get('num_paths', 0)
        result['time_horizon'] = config.get('time_horizon', 0)
        
        return SimulationResult(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving simulation: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/simulations")
async def list_simulations(limit: int = 50):
    """
    List all completed simulations.
    
    Args:
        limit: Maximum number of results to return
        
    Returns:
        List of simulation metadata
    """
    try:
        simulations = storage.list_simulations(limit=limit)
        return {
            "count": len(simulations),
            "simulations": simulations
        }
    except Exception as e:
        logger.error(f"Error listing simulations: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/simulations/{run_id}/timeseries")
async def get_timeseries(run_id: str):
    """
    Retrieve full time-series data for a simulation (from HDF5).
    
    Args:
        run_id: Unique simulation run identifier
        
    Returns:
        Time-series paths and timestamps
    """
    try:
        timeseries = storage.get_timeseries(run_id)
        if timeseries is None:
            raise HTTPException(status_code=404, detail=f"Time-series for {run_id} not found")
        
        return {
            "run_id": run_id,
            "paths": timeseries.tolist(),
            "shape": timeseries.shape
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving time-series: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Summary Generation Endpoints
# ============================================================================

@app.post("/summaries/generate", response_model=SummaryResponse)
async def generate_summary(request: SummaryRequest):
    """
    Generate an AI-powered summary for a simulation.
    
    Args:
        request: Summary request with run_id and optional max_length
        
    Returns:
        Generated summary text
    """
    try:
        logger.info(f"Summary request received for run_id: {request.run_id}")
        
        # Retrieve simulation results
        result = storage.get_simulation(request.run_id)
        if not result:
            logger.error(f"Simulation not found: {request.run_id}")
            raise HTTPException(status_code=404, detail=f"Simulation {request.run_id} not found")
        
        logger.info(f"Simulation retrieved: {request.run_id}")
        
        # Generate summary
        logger.info("Calling summary_generator.generate_summary()...")
        summary_text = summary_generator.generate_summary(
            result=result,
            max_length=request.max_length or 150
        )
        
        logger.info(f"Summary generated (length: {len(summary_text)} chars): {summary_text[:100]}...")
        
        # Save summary to storage
        storage.save_summary(request.run_id, summary_text)
        logger.info(f"Summary saved to storage for {request.run_id}")
        
        logger.info(f"Returning SummaryResponse with summary text")
        
        return SummaryResponse(
            run_id=request.run_id,
            summary=summary_text,
            generated_at=datetime.now().isoformat()
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating summary: {type(e).__name__}: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/summaries/{run_id}")
async def get_summary(run_id: str):
    """
    Retrieve a previously generated summary.
    
    Args:
        run_id: Unique simulation run identifier
        
    Returns:
        Summary text if available
    """
    try:
        summary = storage.get_summary(run_id)
        if not summary:
            raise HTTPException(status_code=404, detail=f"Summary for {run_id} not found")
        
        return {
            "run_id": run_id,
            "summary": summary
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving summary: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Export Endpoints
# ============================================================================

@app.get("/export/{run_id}/csv")
async def export_csv(run_id: str):
    """
    Export simulation results as CSV.
    
    Args:
        run_id: Unique simulation run identifier
        
    Returns:
        CSV file content
    """
    try:
        csv_content = storage.export_csv(run_id)
        if not csv_content:
            raise HTTPException(status_code=404, detail=f"Simulation {run_id} not found")
        
        return {
            "run_id": run_id,
            "format": "csv",
            "content": csv_content
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error exporting CSV: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/export/{run_id}/json")
async def export_json(run_id: str):
    """
    Export simulation results as JSON.
    
    Args:
        run_id: Unique simulation run identifier
        
    Returns:
        JSON file content
    """
    try:
        result = storage.get_simulation(run_id)
        if not result:
            raise HTTPException(status_code=404, detail=f"Simulation {run_id} not found")
        
        return {
            "run_id": run_id,
            "format": "json",
            "data": result
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error exporting JSON: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Configuration Endpoints
# ============================================================================

@app.post("/config/validate")
async def validate_config(config: SimulationConfig):
    """
    Validate a simulation configuration without running it.
    
    Args:
        config: Simulation configuration to validate
        
    Returns:
        Validation result
    """
    try:
        is_valid, errors = simulator.validate_config(config.dict())
        
        return {
            "valid": is_valid,
            "errors": errors if errors else []
        }
    except Exception as e:
        logger.error(f"Error validating config: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Decision Agent Endpoints (V2)
# ============================================================================

@app.post("/agent/analyze", response_model=AgentAnalysisResponse)
async def analyze_decision(request: AgentAnalysisRequest):
    """
    Run the decision agent to analyze scenarios and generate recommendations.
    
    This endpoint implements the full agent loop:
    1. Generate scenarios based on strategic goal
    2. Run Monte Carlo simulations
    3. Evaluate outcomes (return, volatility, drawdown, VaR, stability)
    4. Check constraints and adjust if violated
    5. Iterate 2-3 times for refinement
    6. Rank outcomes and select recommendations
    7. Assign confidence scores and generate explanation
    
    Args:
        request: Analysis request with goal, constraints, and portfolio config
        
    Returns:
        Primary recommendation, alternatives, metrics, and explanation
    """
    try:
        logger.info(f"Decision agent analysis requested for goal: {request.goal}")
        
        # Parse strategic goal
        try:
            goal = StrategicGoal(request.goal.lower())
        except ValueError:
            raise HTTPException(
                status_code=400, 
                detail=f"Invalid goal: {request.goal}. Valid options: capital_preservation, growth, stability, balanced, aggressive_growth"
            )
        
        # Build constraints
        constraints = Constraints(
            risk_tolerance=request.constraints.risk_tolerance,
            time_horizon=request.constraints.time_horizon,
            max_volatility=request.constraints.max_volatility,
            max_capital_exposure=request.constraints.max_capital_exposure,
            max_drawdown=request.constraints.max_drawdown
        )
        
        # Run decision agent
        decision = decision_agent.analyze(
            goal=goal,
            constraints=constraints,
            initial_portfolio=request.portfolio.initial_values,
            base_drift_rates=request.portfolio.drift_rates,
            base_volatilities=request.portfolio.volatilities,
            correlation=request.correlation,
            num_paths=request.num_paths,
            random_seed=request.random_seed
        )
        
        # Generate run ID for this analysis
        run_id = f"agent_{request.scenario_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        # Save to scenario memory
        primary_metrics = decision.primary_recommendation.metrics.to_dict()
        scenario_memory.save_scenario_embedding(
            run_id=run_id,
            simulation_name=request.scenario_name,
            metrics=primary_metrics,
            goal=request.goal,
            constraints=request.constraints.dict(),
            confidence_score=decision.primary_recommendation.confidence,
            recommendation_summary=decision.primary_recommendation.description[:200]
        )
        
        # Check for similar historical scenarios
        similar = scenario_memory.find_similar_to_metrics(primary_metrics, top_k=3)
        historical_ref = None
        if similar:
            historical_ref = scenario_memory.generate_historical_reference(
                run_id=run_id,
                similar_scenarios=similar
            )
            # Update decision with historical reference
            decision.historical_reference = historical_ref
        
        # Format for executive output
        formatted = executive_formatter.format_decision(
            decision.to_dict(),
            scenario_name=request.scenario_name
        )
        
        return AgentAnalysisResponse(
            success=True,
            run_id=run_id,
            primary_recommendation=decision.primary_recommendation.to_dict(),
            alternatives=[alt.to_dict() for alt in decision.alternatives],
            metrics_summary=decision.metrics_summary,
            explanation=decision.explanation,
            historical_reference=historical_ref,
            iterations_run=decision.iterations_run,
            constraints_satisfied=decision.constraints_satisfied
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Decision agent error: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/scenarios/similar/{run_id}")
async def get_similar_scenarios(run_id: str, top_k: int = 5):
    """
    Find scenarios similar to a given run.
    
    Args:
        run_id: Run ID to compare against
        top_k: Maximum number of similar scenarios to return
        
    Returns:
        List of similar scenarios with similarity scores
    """
    try:
        similar = scenario_memory.get_similar_scenarios(run_id, top_k=top_k)
        
        if not similar:
            return {
                "run_id": run_id,
                "similar_scenarios": [],
                "message": "No similar scenarios found or run_id not in memory"
            }
        
        return {
            "run_id": run_id,
            "similar_scenarios": similar,
            "count": len(similar)
        }
        
    except Exception as e:
        logger.error(f"Error finding similar scenarios: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/scenarios/history")
async def get_scenario_history(limit: int = 20):
    """
    Get recent scenario analysis history.
    
    Args:
        limit: Maximum number of scenarios to return
        
    Returns:
        List of recent scenario analyses
    """
    try:
        history = scenario_memory.get_scenario_history(limit=limit)
        return {
            "count": len(history),
            "scenarios": history
        }
    except Exception as e:
        logger.error(f"Error getting scenario history: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Root Endpoint
# ============================================================================

@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "name": "Quantum Ledger v2 API",
        "version": "2.1.0",
        "description": "AI-driven decision intelligence for strategic financial analysis",
        "docs": "http://localhost:8000/docs",
        "endpoints": {
            "health": "/health",
            "status": "/status",
            "simulations": "/simulations",
            "run_simulation": "POST /simulations/run",
            "get_result": "GET /simulations/{run_id}",
            "generate_summary": "POST /summaries/generate",
            "export_csv": "GET /export/{run_id}/csv",
            "export_json": "GET /export/{run_id}/json",
            "agent_analyze": "POST /agent/analyze",
            "similar_scenarios": "GET /scenarios/similar/{run_id}",
            "scenario_history": "GET /scenarios/history"
        }
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
