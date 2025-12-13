"""
Quantum Ledger v2 - UI Contracts
API contracts and helper functions for UI integration.
"""

from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
from enum import Enum


# ============================================================================
# Request/Response Models for UI
# ============================================================================

@dataclass
class AgentAnalysisRequest:
    """
    Request payload for /agent/analyze endpoint.
    
    Example:
    {
        "goal": "capital_preservation",
        "constraints": {
            "risk_tolerance": 0.10,
            "time_horizon": 252,
            "max_volatility": 0.15,
            "max_drawdown": 0.10,
            "max_capital_exposure": 1.0
        },
        "portfolio": {
            "initial_values": {"Stock": 100.0, "Bond": 95.0},
            "drift_rates": {"Stock": 0.07, "Bond": 0.03},
            "volatilities": {"Stock": 0.15, "Bond": 0.05}
        },
        "correlation": 0.2,
        "num_paths": 10000
    }
    """
    goal: str
    constraints: Dict[str, float]
    portfolio: Dict[str, Dict[str, float]]
    correlation: float = 0.2
    num_paths: int = 10000
    random_seed: Optional[int] = None


@dataclass
class RecommendationDisplay:
    """
    Recommendation formatted for UI display.
    
    Example:
    {
        "headline": "Primary Recommendation",
        "description": "A conservative approach...",
        "confidence": 85,
        "confidence_label": "High",
        "key_risk": "Market volatility may exceed targets",
        "metrics": {
            "Expected Return": "7.2%",
            "Volatility": "12.5%",
            "Stability": "75/100"
        }
    }
    """
    headline: str
    description: str
    confidence: int
    confidence_label: str
    key_risk: str
    metrics: Dict[str, str]


@dataclass
class AgentAnalysisResponse:
    """
    Response payload from /agent/analyze endpoint.
    
    Contains structured data for UI display including:
    - Primary recommendation
    - Alternative options
    - Metrics summary
    - Executive explanation
    """
    success: bool
    primary: RecommendationDisplay
    alternatives: List[RecommendationDisplay]
    metrics_summary: List[Dict[str, str]]
    explanation: str
    historical_reference: Optional[str]
    iterations_run: int
    constraints_satisfied: bool


# ============================================================================
# Example Payloads for Documentation
# ============================================================================

EXAMPLE_ANALYSIS_REQUEST = {
    "goal": "capital_preservation",
    "constraints": {
        "risk_tolerance": 0.10,
        "time_horizon": 252,
        "max_volatility": 0.15,
        "max_drawdown": 0.10,
        "max_capital_exposure": 1.0
    },
    "portfolio": {
        "initial_values": {"Stock": 100.0, "Bond": 95.0},
        "drift_rates": {"Stock": 0.07, "Bond": 0.03},
        "volatilities": {"Stock": 0.15, "Bond": 0.05}
    },
    "correlation": 0.2,
    "num_paths": 10000
}

EXAMPLE_ANALYSIS_RESPONSE = {
    "success": True,
    "primary": {
        "headline": "Primary Recommendation",
        "description": "A conservative approach emphasizing capital preservation with expected return of 5.2% and volatility of 10.8%. Stability score: 78/100.",
        "confidence": 85,
        "confidence_label": "High",
        "key_risk": "Market conditions may deviate from historical patterns",
        "metrics": {
            "Expected Return": "5.2%",
            "Volatility": "10.8%",
            "Stability": "78/100",
            "Sharpe Ratio": "0.42"
        }
    },
    "alternatives": [
        {
            "headline": "Alternative Option 1",
            "description": "A balanced approach between growth and stability...",
            "confidence": 72,
            "confidence_label": "Moderate",
            "key_risk": "Higher volatility than primary recommendation",
            "metrics": {
                "Expected Return": "7.1%",
                "Volatility": "14.2%",
                "Stability": "65/100"
            }
        }
    ],
    "metrics_summary": [
        {"name": "Expected Return", "value": "5.2%", "interpretation": "Conservative growth"},
        {"name": "Volatility", "value": "10.8%", "interpretation": "Moderate stability"},
        {"name": "Max Drawdown", "value": "8.5%", "interpretation": "Within risk tolerance"},
        {"name": "Value at Risk", "value": "6.2%", "interpretation": "Acceptable downside"}
    ],
    "explanation": "Based on comprehensive analysis of 3 iterative scenario evaluations...",
    "historical_reference": "This scenario resembles a previous analysis from 2024-11-15...",
    "iterations_run": 3,
    "constraints_satisfied": True
}


# ============================================================================
# Helper Functions for UI
# ============================================================================

def parse_recommendation_for_display(recommendation: Dict[str, Any]) -> Dict[str, Any]:
    """
    Parse a raw recommendation into UI display format.
    
    Args:
        recommendation: Raw recommendation from decision agent
        
    Returns:
        Formatted recommendation for UI display
    """
    metrics = recommendation.get('metrics', {})
    confidence = recommendation.get('confidence', 0)
    
    return {
        "headline": "Recommendation",
        "description": recommendation.get('description', ''),
        "confidence": int(confidence),
        "confidence_label": get_confidence_label(confidence),
        "confidence_color": get_confidence_color(confidence),
        "key_risk": recommendation.get('key_risk', 'No significant risks'),
        "metrics": {
            "Expected Return": f"{metrics.get('mean_return', 0):.1f}%",
            "Volatility": f"{metrics.get('volatility', 0):.1f}%",
            "Stability": f"{metrics.get('stability_score', 0):.0f}/100",
            "Sharpe Ratio": f"{metrics.get('sharpe_ratio', 0):.2f}",
            "Max Drawdown": f"{metrics.get('max_drawdown', 0)*100:.1f}%",
            "VaR (95%)": f"{metrics.get('var_95', 0):.1f}%"
        }
    }


def get_confidence_label(confidence: float) -> str:
    """Get human-readable confidence label."""
    if confidence >= 85:
        return "Very High"
    elif confidence >= 70:
        return "High"
    elif confidence >= 55:
        return "Moderate"
    elif confidence >= 40:
        return "Low"
    else:
        return "Very Low"


def get_confidence_color(confidence: float) -> str:
    """Get color code for confidence display."""
    if confidence >= 85:
        return "#28a745"  # Green
    elif confidence >= 70:
        return "#5cb85c"  # Light green
    elif confidence >= 55:
        return "#f0ad4e"  # Orange
    elif confidence >= 40:
        return "#d9534f"  # Light red
    else:
        return "#c9302c"  # Red


def format_metrics_for_table(metrics_summary: Dict[str, Any]) -> List[Dict[str, str]]:
    """
    Format metrics summary for table display.
    
    Args:
        metrics_summary: Raw metrics summary from agent
        
    Returns:
        List of metric rows for table display
    """
    primary = metrics_summary.get('primary', {})
    
    rows = []
    metric_labels = {
        'expected_return': ('Expected Return', 'Portfolio growth outlook'),
        'volatility': ('Volatility', 'Price fluctuation risk'),
        'max_drawdown': ('Max Drawdown', 'Worst-case decline'),
        'value_at_risk_95': ('Value at Risk', '95% confidence loss limit'),
        'stability_score': ('Stability Score', 'Overall stability rating'),
        'sharpe_ratio': ('Risk-Adjusted Return', 'Return per unit of risk')
    }
    
    for key, (label, description) in metric_labels.items():
        value = primary.get(key, 'N/A')
        rows.append({
            'name': label,
            'value': value,
            'description': description
        })
    
    return rows


def validate_analysis_request(request: Dict[str, Any]) -> tuple[bool, List[str]]:
    """
    Validate an analysis request from the UI.
    
    Args:
        request: Request payload
        
    Returns:
        Tuple of (is_valid, error_messages)
    """
    errors = []
    
    # Check required fields
    if 'goal' not in request:
        errors.append("Missing required field: goal")
    
    if 'constraints' not in request:
        errors.append("Missing required field: constraints")
    else:
        constraints = request['constraints']
        if 'risk_tolerance' not in constraints:
            errors.append("Missing constraint: risk_tolerance")
        if 'time_horizon' not in constraints:
            errors.append("Missing constraint: time_horizon")
    
    if 'portfolio' not in request:
        errors.append("Missing required field: portfolio")
    else:
        portfolio = request['portfolio']
        if 'initial_values' not in portfolio:
            errors.append("Missing portfolio field: initial_values")
        if 'drift_rates' not in portfolio:
            errors.append("Missing portfolio field: drift_rates")
        if 'volatilities' not in portfolio:
            errors.append("Missing portfolio field: volatilities")
    
    # Validate goal value
    valid_goals = ['capital_preservation', 'growth', 'stability', 'balanced', 'aggressive_growth']
    if request.get('goal') not in valid_goals:
        errors.append(f"Invalid goal. Must be one of: {', '.join(valid_goals)}")
    
    # Validate constraint ranges
    constraints = request.get('constraints', {})
    if constraints.get('risk_tolerance', 0) < 0 or constraints.get('risk_tolerance', 0) > 1:
        errors.append("risk_tolerance must be between 0 and 1")
    if constraints.get('max_volatility', 0) < 0 or constraints.get('max_volatility', 0) > 1:
        errors.append("max_volatility must be between 0 and 1")
    if constraints.get('time_horizon', 0) < 1:
        errors.append("time_horizon must be at least 1")
    
    return len(errors) == 0, errors


# ============================================================================
# Display Format Specifications
# ============================================================================

DISPLAY_FORMATS = {
    "confidence_badge": {
        "description": "Circular badge showing confidence percentage",
        "colors": {
            "very_high": "#28a745",
            "high": "#5cb85c",
            "moderate": "#f0ad4e",
            "low": "#d9534f",
            "very_low": "#c9302c"
        },
        "size": "64px diameter"
    },
    "recommendation_card": {
        "description": "Card layout for recommendation display",
        "sections": [
            "headline (bold, 18px)",
            "confidence badge (right-aligned)",
            "description (14px, gray)",
            "key risk (14px, warning color)",
            "metrics grid (2 columns)"
        ]
    },
    "metrics_table": {
        "description": "Table layout for metrics summary",
        "columns": ["Metric", "Value", "Interpretation"],
        "row_height": "40px",
        "alternating_colors": True
    },
    "risk_indicator": {
        "description": "Visual risk level indicator",
        "levels": ["Low", "Moderate", "Elevated", "High"],
        "colors": ["#28a745", "#f0ad4e", "#d9534f", "#c9302c"]
    }
}
