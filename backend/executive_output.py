"""
Quantum Ledger v2 - Executive Output Formatter
Produces professional, executive-grade recommendation outputs.
"""

from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


@dataclass
class ExecutiveRecommendation:
    """Executive-grade recommendation format."""
    title: str
    description: str
    confidence_score: int  # 0-100%
    key_risk: str
    expected_return: str
    volatility: str
    rationale: str


class ExecutiveOutputFormatter:
    """
    Formats decision agent outputs for executive consumption.
    
    Produces:
    - Primary recommendation with confidence and key risk
    - Two alternative options with risk summaries
    - Structured metrics summary (readable, not raw numbers)
    - Natural-language explanation (professional tone, no equations)
    """
    
    def __init__(self):
        """Initialize the formatter."""
        self.report_date = datetime.now()
    
    def format_decision(
        self,
        decision: Dict[str, Any],
        scenario_name: str = "Strategic Analysis"
    ) -> Dict[str, Any]:
        """
        Format a decision agent output for executive presentation.
        
        Args:
            decision: Raw decision output from DecisionAgent
            scenario_name: Name for the analysis scenario
            
        Returns:
            Executive-formatted output dictionary
        """
        primary = decision.get('primary_recommendation', {})
        alternatives = decision.get('alternatives', [])
        
        output = {
            "report_metadata": {
                "title": f"{scenario_name} - Strategic Recommendation",
                "generated_at": self.report_date.strftime("%Y-%m-%d %H:%M"),
                "analysis_type": "Decision Intelligence Report",
                "version": "2.0"
            },
            "primary_recommendation": self._format_primary(primary),
            "alternative_options": [
                self._format_alternative(alt, i+1) 
                for i, alt in enumerate(alternatives[:2])
            ],
            "metrics_summary": self._format_metrics_summary(decision.get('metrics_summary', {})),
            "executive_summary": self._generate_executive_summary(decision),
            "risk_assessment": self._format_risk_assessment(primary, alternatives),
            "next_steps": self._generate_next_steps(decision)
        }
        
        return output
    
    def _format_primary(self, recommendation: Dict[str, Any]) -> Dict[str, Any]:
        """Format the primary recommendation."""
        metrics = recommendation.get('metrics', {})
        
        return {
            "headline": "Primary Recommendation",
            "description": recommendation.get('description', ''),
            "confidence": {
                "score": recommendation.get('confidence', 0),
                "label": self._get_confidence_label(recommendation.get('confidence', 0)),
                "display": f"{recommendation.get('confidence', 0):.0f}%"
            },
            "key_risk": recommendation.get('key_risk', 'No significant risks identified'),
            "key_metrics": {
                "Expected Return": f"{metrics.get('mean_return', 0):.1f}%",
                "Volatility": f"{metrics.get('volatility', 0):.1f}%",
                "Stability Score": f"{metrics.get('stability_score', 0):.0f}/100",
                "Risk-Adjusted Return": f"{metrics.get('sharpe_ratio', 0):.2f}"
            }
        }
    
    def _format_alternative(self, recommendation: Dict[str, Any], index: int) -> Dict[str, Any]:
        """Format an alternative recommendation."""
        metrics = recommendation.get('metrics', {})
        
        return {
            "option_number": index,
            "headline": f"Alternative Option {index}",
            "summary": recommendation.get('description', ''),
            "confidence": f"{recommendation.get('confidence', 0):.0f}%",
            "risk_summary": recommendation.get('key_risk', ''),
            "key_difference": self._identify_key_difference(metrics, index)
        }
    
    def _format_metrics_summary(self, metrics_summary: Dict[str, Any]) -> Dict[str, Any]:
        """Format metrics in a readable, non-technical format."""
        primary_metrics = metrics_summary.get('primary', {})
        
        return {
            "overview": "Key Performance Indicators",
            "metrics": [
                {
                    "name": "Expected Portfolio Growth",
                    "value": primary_metrics.get('expected_return', 'N/A'),
                    "interpretation": self._interpret_return(primary_metrics.get('expected_return', '0%'))
                },
                {
                    "name": "Portfolio Stability",
                    "value": primary_metrics.get('stability_score', 'N/A'),
                    "interpretation": self._interpret_stability(primary_metrics.get('stability_score', '0/100'))
                },
                {
                    "name": "Downside Risk",
                    "value": primary_metrics.get('value_at_risk_95', 'N/A'),
                    "interpretation": "Maximum expected loss in adverse conditions (95% confidence)"
                },
                {
                    "name": "Maximum Drawdown",
                    "value": primary_metrics.get('max_drawdown', 'N/A'),
                    "interpretation": "Largest peak-to-trough decline in portfolio value"
                }
            ]
        }
    
    def _generate_executive_summary(self, decision: Dict[str, Any]) -> str:
        """Generate a professional executive summary."""
        primary = decision.get('primary_recommendation', {})
        confidence = primary.get('confidence', 0)
        iterations = decision.get('iterations_run', 1)
        constraints_met = decision.get('constraints_satisfied', False)
        
        summary = f"""Our analysis evaluated multiple strategic options through {iterations} rounds of scenario modeling to identify the optimal path forward.

The recommended approach achieves a confidence score of {confidence:.0f}%, """
        
        if constraints_met:
            summary += "meeting all specified risk constraints and investment parameters."
        else:
            summary += "though some adjustments may be needed to fully align with all constraints."
        
        summary += f"""

{decision.get('explanation', '')}"""
        
        return summary
    
    def _format_risk_assessment(
        self, 
        primary: Dict[str, Any], 
        alternatives: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Format risk assessment section."""
        return {
            "headline": "Risk Assessment",
            "primary_risks": [
                {
                    "risk": primary.get('key_risk', ''),
                    "severity": self._assess_risk_severity(primary),
                    "mitigation": self._suggest_mitigation(primary)
                }
            ],
            "risk_comparison": "Alternative options offer varying risk profiles. "
                             "Option 1 emphasizes stability while Option 2 may offer higher returns with increased volatility."
        }
    
    def _generate_next_steps(self, decision: Dict[str, Any]) -> List[str]:
        """Generate recommended next steps."""
        return [
            "Review the primary recommendation with stakeholders",
            "Validate assumptions against current market conditions",
            "Consider stress-testing under adverse scenarios",
            "Establish monitoring thresholds for risk metrics",
            "Schedule periodic review of portfolio alignment"
        ]
    
    def _get_confidence_label(self, confidence: float) -> str:
        """Get a human-readable confidence label."""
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
    
    def _identify_key_difference(self, metrics: Dict[str, Any], index: int) -> str:
        """Identify the key differentiator for an alternative."""
        if index == 1:
            return "Offers enhanced stability with a more conservative risk profile"
        else:
            return "Provides higher return potential with correspondingly elevated risk"
    
    def _interpret_return(self, return_str: str) -> str:
        """Provide interpretation for expected return."""
        try:
            value = float(return_str.replace('%', ''))
            if value > 10:
                return "Strong growth potential exceeding market averages"
            elif value > 5:
                return "Moderate growth aligned with typical market performance"
            elif value > 0:
                return "Conservative growth prioritizing capital preservation"
            else:
                return "Defensive positioning anticipating market volatility"
        except:
            return "Expected portfolio performance over the analysis period"
    
    def _interpret_stability(self, stability_str: str) -> str:
        """Provide interpretation for stability score."""
        try:
            value = float(stability_str.split('/')[0])
            if value >= 80:
                return "Very stable - low probability of significant value fluctuations"
            elif value >= 60:
                return "Moderately stable - normal market volatility expected"
            elif value >= 40:
                return "Moderate volatility - prepare for some value fluctuations"
            else:
                return "Higher volatility - suitable for longer investment horizons"
        except:
            return "Measure of expected portfolio value consistency"
    
    def _assess_risk_severity(self, recommendation: Dict[str, Any]) -> str:
        """Assess the severity of identified risks."""
        confidence = recommendation.get('confidence', 0)
        if confidence >= 80:
            return "Low"
        elif confidence >= 60:
            return "Moderate"
        else:
            return "Elevated"
    
    def _suggest_mitigation(self, recommendation: Dict[str, Any]) -> str:
        """Suggest risk mitigation strategies."""
        key_risk = recommendation.get('key_risk', '').lower()
        
        if 'volatility' in key_risk:
            return "Consider reducing allocation to higher-volatility assets or implementing hedging strategies"
        elif 'drawdown' in key_risk:
            return "Establish stop-loss thresholds and consider defensive rebalancing triggers"
        elif 'return' in key_risk:
            return "Evaluate opportunities to increase exposure within risk tolerance"
        else:
            return "Maintain diversification and regular portfolio monitoring"


def format_for_pdf(decision: Dict[str, Any], scenario_name: str = "Analysis") -> Dict[str, Any]:
    """Helper function to format decision for PDF export."""
    formatter = ExecutiveOutputFormatter()
    return formatter.format_decision(decision, scenario_name)


def format_for_ui(decision: Dict[str, Any]) -> Dict[str, Any]:
    """Helper function to format decision for UI display."""
    formatter = ExecutiveOutputFormatter()
    formatted = formatter.format_decision(decision)
    
    # Simplify for UI consumption
    return {
        "primary": formatted["primary_recommendation"],
        "alternatives": formatted["alternative_options"],
        "metrics": formatted["metrics_summary"]["metrics"],
        "summary": formatted["executive_summary"][:500] + "..." if len(formatted["executive_summary"]) > 500 else formatted["executive_summary"]
    }
