"""
Quantum Ledger v2 - Decision Agent
AI-driven decision intelligence agent with explicit agent loop.
Generates strategic recommendations based on simulation outcomes.
"""

import logging
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, asdict
from enum import Enum
import numpy as np

from .simulator import SimulationEngine

logger = logging.getLogger(__name__)


class StrategicGoal(str, Enum):
    """Strategic goals for portfolio optimization."""
    CAPITAL_PRESERVATION = "capital_preservation"
    GROWTH = "growth"
    STABILITY = "stability"
    BALANCED = "balanced"
    AGGRESSIVE_GROWTH = "aggressive_growth"


@dataclass
class Constraints:
    """Investment constraints for the decision agent."""
    risk_tolerance: float = 0.15  # Max acceptable volatility (0-1)
    time_horizon: int = 252  # Days
    max_volatility: float = 0.20  # Max acceptable standard deviation
    max_capital_exposure: float = 1.0  # Max portion of capital at risk (0-1)
    max_drawdown: float = 0.15  # Max acceptable drawdown (0-1)
    min_confidence: float = 0.6  # Minimum required confidence score


@dataclass
class OutcomeMetrics:
    """Metrics for evaluating a scenario outcome."""
    mean_return: float
    volatility: float
    max_drawdown: float
    var_95: float
    cvar_95: float
    stability_score: float
    sharpe_ratio: float
    
    def to_dict(self) -> Dict[str, float]:
        return asdict(self)


@dataclass
class Recommendation:
    """A strategic recommendation with confidence and risk assessment."""
    scenario_id: str
    description: str
    confidence: float  # 0-100%
    key_risk: str
    metrics: OutcomeMetrics
    parameters: Dict[str, Any]
    
    def to_dict(self) -> Dict[str, Any]:
        result = asdict(self)
        result['metrics'] = self.metrics.to_dict()
        return result


@dataclass
class AgentDecision:
    """Complete decision output from the agent loop."""
    primary_recommendation: Recommendation
    alternatives: List[Recommendation]
    metrics_summary: Dict[str, Any]
    explanation: str
    iterations_run: int
    constraints_satisfied: bool
    historical_reference: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "primary_recommendation": self.primary_recommendation.to_dict(),
            "alternatives": [alt.to_dict() for alt in self.alternatives],
            "metrics_summary": self.metrics_summary,
            "explanation": self.explanation,
            "iterations_run": self.iterations_run,
            "constraints_satisfied": self.constraints_satisfied,
            "historical_reference": self.historical_reference
        }


class DecisionAgent:
    """
    AI-driven decision agent for strategic financial recommendations.
    
    Implements an explicit agent loop:
    1. Generate initial scenarios based on strategic goal
    2. Run simulations using the existing SimulationEngine
    3. Evaluate outcomes using comprehensive metrics
    4. Check constraints and adjust parameters if violated
    5. Re-run simulations (2-3 iterations minimum)
    6. Rank outcome paths and select recommendations
    7. Assign confidence scores and produce reasoning
    """
    
    MIN_ITERATIONS = 2
    MAX_ITERATIONS = 5
    
    def __init__(self, simulator: Optional[SimulationEngine] = None):
        """Initialize the decision agent."""
        self.simulator = simulator or SimulationEngine()
        self.scenario_history: List[Dict[str, Any]] = []
        logger.info("Decision Agent initialized")
    
    def analyze(
        self,
        goal: StrategicGoal,
        constraints: Constraints,
        initial_portfolio: Dict[str, float],
        base_drift_rates: Dict[str, float],
        base_volatilities: Dict[str, float],
        correlation: float = 0.2,
        num_paths: int = 10000,
        random_seed: Optional[int] = None
    ) -> AgentDecision:
        """
        Run the complete decision agent loop.
        
        Args:
            goal: Strategic objective for the analysis
            constraints: Investment constraints to satisfy
            initial_portfolio: Initial asset values
            base_drift_rates: Base expected returns per asset
            base_volatilities: Base volatility per asset
            correlation: Cross-asset correlation
            num_paths: Number of Monte Carlo paths
            random_seed: Optional seed for reproducibility
            
        Returns:
            AgentDecision with primary recommendation and alternatives
        """
        logger.info(f"Starting decision analysis for goal: {goal.value}")
        
        # Step 1: Generate scenario variations based on goal
        scenarios = self._generate_scenarios(
            goal=goal,
            initial_portfolio=initial_portfolio,
            base_drift_rates=base_drift_rates,
            base_volatilities=base_volatilities,
            correlation=correlation
        )
        
        all_results: List[Tuple[Dict[str, Any], OutcomeMetrics, Dict[str, Any]]] = []
        iterations = 0
        constraints_satisfied = False
        
        # Step 2-5: Iterative simulation and refinement loop
        while iterations < self.MAX_ITERATIONS:
            iterations += 1
            logger.info(f"Iteration {iterations}: Running {len(scenarios)} scenarios")
            
            iteration_results = []
            for scenario in scenarios:
                # Run simulation
                sim_result = self.simulator.run_simulation(
                    num_paths=num_paths,
                    time_horizon=constraints.time_horizon,
                    initial_values=scenario['initial_values'],
                    drift_rates=scenario['drift_rates'],
                    volatilities=scenario['volatilities'],
                    correlation=scenario['correlation'],
                    random_seed=random_seed
                )
                
                # Evaluate outcome metrics
                metrics = self._evaluate_outcome(sim_result)
                iteration_results.append((scenario, metrics, sim_result))
            
            all_results.extend(iteration_results)
            
            # Check if constraints are satisfied
            satisfying_results = [
                r for r in iteration_results 
                if self._check_constraints(r[1], constraints)
            ]
            
            if satisfying_results and iterations >= self.MIN_ITERATIONS:
                constraints_satisfied = True
                logger.info(f"Constraints satisfied after {iterations} iterations")
                break
            
            # Step 4: Adjust parameters for next iteration
            if iterations < self.MAX_ITERATIONS:
                scenarios = self._adjust_scenarios(
                    scenarios=scenarios,
                    results=iteration_results,
                    constraints=constraints,
                    goal=goal
                )
        
        # Step 6: Rank outcome paths
        ranked_results = self._rank_outcomes(all_results, goal, constraints)
        
        # Step 7: Select primary and alternative recommendations
        primary, alternatives = self._select_recommendations(
            ranked_results=ranked_results,
            goal=goal,
            constraints=constraints
        )
        
        # Step 8: Generate metrics summary
        metrics_summary = self._create_metrics_summary(primary, alternatives)
        
        # Step 9: Generate explanation
        explanation = self._generate_explanation(
            primary=primary,
            alternatives=alternatives,
            goal=goal,
            constraints=constraints,
            iterations=iterations
        )
        
        decision = AgentDecision(
            primary_recommendation=primary,
            alternatives=alternatives,
            metrics_summary=metrics_summary,
            explanation=explanation,
            iterations_run=iterations,
            constraints_satisfied=constraints_satisfied
        )
        
        logger.info(f"Decision analysis complete. Primary confidence: {primary.confidence:.1f}%")
        return decision
    
    def _generate_scenarios(
        self,
        goal: StrategicGoal,
        initial_portfolio: Dict[str, float],
        base_drift_rates: Dict[str, float],
        base_volatilities: Dict[str, float],
        correlation: float
    ) -> List[Dict[str, Any]]:
        """Generate scenario variations based on strategic goal."""
        scenarios = []
        
        # Base scenario
        scenarios.append({
            'name': 'baseline',
            'initial_values': initial_portfolio.copy(),
            'drift_rates': base_drift_rates.copy(),
            'volatilities': base_volatilities.copy(),
            'correlation': correlation
        })
        
        # Goal-specific variations
        if goal == StrategicGoal.CAPITAL_PRESERVATION:
            # Conservative variations - lower volatility, lower drift
            for factor in [0.7, 0.5]:
                scenarios.append({
                    'name': f'conservative_{factor}',
                    'initial_values': initial_portfolio.copy(),
                    'drift_rates': {k: v * factor for k, v in base_drift_rates.items()},
                    'volatilities': {k: v * factor for k, v in base_volatilities.items()},
                    'correlation': correlation * 0.8
                })
        
        elif goal == StrategicGoal.GROWTH:
            # Growth variations - higher drift, accept higher volatility
            for factor in [1.2, 1.5]:
                scenarios.append({
                    'name': f'growth_{factor}',
                    'initial_values': initial_portfolio.copy(),
                    'drift_rates': {k: v * factor for k, v in base_drift_rates.items()},
                    'volatilities': {k: v * factor for k, v in base_volatilities.items()},
                    'correlation': correlation
                })
        
        elif goal == StrategicGoal.STABILITY:
            # Stability variations - minimize volatility
            for vol_factor in [0.6, 0.4]:
                scenarios.append({
                    'name': f'stable_{vol_factor}',
                    'initial_values': initial_portfolio.copy(),
                    'drift_rates': base_drift_rates.copy(),
                    'volatilities': {k: v * vol_factor for k, v in base_volatilities.items()},
                    'correlation': correlation * 0.5
                })
        
        elif goal == StrategicGoal.AGGRESSIVE_GROWTH:
            # Aggressive growth - maximize drift
            for factor in [1.5, 2.0]:
                scenarios.append({
                    'name': f'aggressive_{factor}',
                    'initial_values': initial_portfolio.copy(),
                    'drift_rates': {k: v * factor for k, v in base_drift_rates.items()},
                    'volatilities': {k: v * factor for k, v in base_volatilities.items()},
                    'correlation': correlation * 1.2
                })
        
        else:  # BALANCED
            # Balanced variations
            scenarios.append({
                'name': 'balanced_conservative',
                'initial_values': initial_portfolio.copy(),
                'drift_rates': {k: v * 0.9 for k, v in base_drift_rates.items()},
                'volatilities': {k: v * 0.8 for k, v in base_volatilities.items()},
                'correlation': correlation
            })
            scenarios.append({
                'name': 'balanced_moderate_growth',
                'initial_values': initial_portfolio.copy(),
                'drift_rates': {k: v * 1.1 for k, v in base_drift_rates.items()},
                'volatilities': base_volatilities.copy(),
                'correlation': correlation
            })
        
        return scenarios
    
    def _evaluate_outcome(self, sim_result: Dict[str, Any]) -> OutcomeMetrics:
        """Evaluate comprehensive metrics for a simulation outcome."""
        stats = sim_result.get('statistics', {})
        paths = sim_result.get('paths')
        
        mean_return = stats.get('mean_return', 0)
        volatility = stats.get('std_return', 0)
        var_95 = abs(stats.get('var_95', 0))
        cvar_95 = abs(stats.get('cvar_95', 0))
        
        # Calculate max drawdown from paths
        max_drawdown = self._calculate_max_drawdown(paths) if paths is not None else 0.0
        
        # Calculate stability score (inverse of volatility, normalized)
        stability_score = self._calculate_stability_score(volatility, max_drawdown)
        
        # Calculate Sharpe ratio (assuming risk-free rate of 2%)
        risk_free_rate = 2.0
        sharpe_ratio = (mean_return - risk_free_rate) / volatility if volatility > 0 else 0
        
        return OutcomeMetrics(
            mean_return=mean_return,
            volatility=volatility,
            max_drawdown=max_drawdown,
            var_95=var_95,
            cvar_95=cvar_95,
            stability_score=stability_score,
            sharpe_ratio=sharpe_ratio
        )
    
    def _calculate_max_drawdown(self, paths: np.ndarray) -> float:
        """Calculate maximum drawdown across all paths."""
        if paths is None or paths.size == 0:
            return 0.0
        
        # Sum across assets to get portfolio value per path
        portfolio_values = paths.sum(axis=2)  # Shape: (num_paths, time_steps)
        
        # Calculate running maximum
        running_max = np.maximum.accumulate(portfolio_values, axis=1)
        
        # Calculate drawdown at each point
        drawdowns = (running_max - portfolio_values) / running_max
        
        # Get max drawdown for each path, then average
        max_drawdowns = np.max(drawdowns, axis=1)
        avg_max_drawdown = float(np.mean(max_drawdowns))
        
        return avg_max_drawdown
    
    def _calculate_stability_score(self, volatility: float, max_drawdown: float) -> float:
        """Calculate a stability score (0-100) based on volatility and drawdown."""
        # Lower volatility and drawdown = higher stability
        vol_score = max(0, 100 - volatility * 2)  # Volatility penalty
        dd_score = max(0, 100 - max_drawdown * 200)  # Drawdown penalty
        
        # Weighted average
        stability = 0.6 * vol_score + 0.4 * dd_score
        return min(100, max(0, stability))
    
    def _check_constraints(self, metrics: OutcomeMetrics, constraints: Constraints) -> bool:
        """Check if outcome metrics satisfy all constraints."""
        if metrics.volatility > constraints.max_volatility * 100:
            return False
        if metrics.max_drawdown > constraints.max_drawdown:
            return False
        if metrics.var_95 > constraints.risk_tolerance * 100:
            return False
        return True
    
    def _adjust_scenarios(
        self,
        scenarios: List[Dict[str, Any]],
        results: List[Tuple[Dict, OutcomeMetrics, Dict]],
        constraints: Constraints,
        goal: StrategicGoal
    ) -> List[Dict[str, Any]]:
        """Adjust scenario parameters based on constraint violations."""
        adjusted = []
        
        for scenario, metrics, _ in results:
            new_scenario = scenario.copy()
            new_scenario['drift_rates'] = scenario['drift_rates'].copy()
            new_scenario['volatilities'] = scenario['volatilities'].copy()
            
            # If volatility too high, reduce it
            if metrics.volatility > constraints.max_volatility * 100:
                vol_reduction = 0.8
                new_scenario['volatilities'] = {
                    k: v * vol_reduction 
                    for k, v in scenario['volatilities'].items()
                }
                new_scenario['name'] = f"{scenario['name']}_vol_adj"
            
            # If drawdown too high, reduce exposure
            if metrics.max_drawdown > constraints.max_drawdown:
                drift_reduction = 0.85
                new_scenario['drift_rates'] = {
                    k: v * drift_reduction 
                    for k, v in scenario['drift_rates'].items()
                }
                new_scenario['name'] = f"{scenario['name']}_dd_adj"
            
            adjusted.append(new_scenario)
        
        return adjusted
    
    def _rank_outcomes(
        self,
        results: List[Tuple[Dict, OutcomeMetrics, Dict]],
        goal: StrategicGoal,
        constraints: Constraints
    ) -> List[Tuple[Dict, OutcomeMetrics, Dict, float]]:
        """Rank outcomes based on goal and metrics."""
        scored_results = []
        
        for scenario, metrics, sim_result in results:
            score = self._calculate_score(metrics, goal, constraints)
            scored_results.append((scenario, metrics, sim_result, score))
        
        # Sort by score descending
        scored_results.sort(key=lambda x: x[3], reverse=True)
        
        return scored_results
    
    def _calculate_score(
        self,
        metrics: OutcomeMetrics,
        goal: StrategicGoal,
        constraints: Constraints
    ) -> float:
        """Calculate a composite score for ranking."""
        score = 0.0
        
        # Base score from Sharpe ratio
        score += metrics.sharpe_ratio * 20
        
        # Goal-specific weighting
        if goal == StrategicGoal.CAPITAL_PRESERVATION:
            score += metrics.stability_score * 0.5
            score -= metrics.max_drawdown * 100
            score -= metrics.volatility * 2
        
        elif goal == StrategicGoal.GROWTH:
            score += metrics.mean_return * 2
            score += metrics.sharpe_ratio * 10
        
        elif goal == StrategicGoal.STABILITY:
            score += metrics.stability_score
            score -= metrics.volatility * 3
        
        elif goal == StrategicGoal.AGGRESSIVE_GROWTH:
            score += metrics.mean_return * 3
        
        else:  # BALANCED
            score += metrics.mean_return
            score += metrics.stability_score * 0.3
            score -= metrics.max_drawdown * 50
        
        # Constraint satisfaction bonus
        if self._check_constraints(metrics, constraints):
            score += 20
        
        return score
    
    def _select_recommendations(
        self,
        ranked_results: List[Tuple[Dict, OutcomeMetrics, Dict, float]],
        goal: StrategicGoal,
        constraints: Constraints
    ) -> Tuple[Recommendation, List[Recommendation]]:
        """Select primary recommendation and alternatives."""
        recommendations = []
        
        for i, (scenario, metrics, _, score) in enumerate(ranked_results[:5]):
            # Calculate confidence based on score and constraint satisfaction
            base_confidence = min(95, max(30, 50 + score))
            if self._check_constraints(metrics, constraints):
                confidence = base_confidence
            else:
                confidence = base_confidence * 0.7
            
            # Generate description
            description = self._generate_scenario_description(scenario, metrics, goal)
            
            # Identify key risk
            key_risk = self._identify_key_risk(metrics, constraints)
            
            rec = Recommendation(
                scenario_id=f"scenario_{i+1}_{scenario['name']}",
                description=description,
                confidence=round(confidence, 1),
                key_risk=key_risk,
                metrics=metrics,
                parameters={
                    'drift_rates': scenario['drift_rates'],
                    'volatilities': scenario['volatilities'],
                    'correlation': scenario['correlation']
                }
            )
            recommendations.append(rec)
        
        primary = recommendations[0]
        alternatives = recommendations[1:3] if len(recommendations) > 1 else []
        
        return primary, alternatives
    
    def _generate_scenario_description(
        self,
        scenario: Dict[str, Any],
        metrics: OutcomeMetrics,
        goal: StrategicGoal
    ) -> str:
        """Generate a professional description for a scenario."""
        name = scenario['name']
        
        if 'conservative' in name or 'stable' in name:
            approach = "conservative approach emphasizing capital preservation"
        elif 'growth' in name:
            approach = "growth-oriented strategy seeking higher returns"
        elif 'aggressive' in name:
            approach = "aggressive growth strategy maximizing return potential"
        elif 'balanced' in name:
            approach = "balanced approach between growth and stability"
        else:
            approach = "baseline configuration maintaining current allocations"
        
        return (
            f"A {approach} with expected return of {metrics.mean_return:.1f}% "
            f"and volatility of {metrics.volatility:.1f}%. "
            f"Stability score: {metrics.stability_score:.0f}/100."
        )
    
    def _identify_key_risk(self, metrics: OutcomeMetrics, constraints: Constraints) -> str:
        """Identify the primary risk factor for a scenario."""
        risks = []
        
        if metrics.volatility > constraints.max_volatility * 100:
            risks.append(f"Volatility ({metrics.volatility:.1f}%) exceeds target ({constraints.max_volatility*100:.0f}%)")
        
        if metrics.max_drawdown > constraints.max_drawdown:
            risks.append(f"Maximum drawdown ({metrics.max_drawdown*100:.1f}%) exceeds limit ({constraints.max_drawdown*100:.0f}%)")
        
        if metrics.var_95 > constraints.risk_tolerance * 100:
            risks.append(f"Value at Risk ({metrics.var_95:.1f}%) exceeds tolerance")
        
        if not risks:
            if metrics.mean_return < 5:
                return "Low expected return may underperform inflation"
            return "Market conditions may deviate from historical patterns"
        
        return risks[0]
    
    def _create_metrics_summary(
        self,
        primary: Recommendation,
        alternatives: List[Recommendation]
    ) -> Dict[str, Any]:
        """Create a structured metrics summary."""
        return {
            "primary": {
                "expected_return": f"{primary.metrics.mean_return:.2f}%",
                "volatility": f"{primary.metrics.volatility:.2f}%",
                "max_drawdown": f"{primary.metrics.max_drawdown*100:.1f}%",
                "value_at_risk_95": f"{primary.metrics.var_95:.2f}%",
                "stability_score": f"{primary.metrics.stability_score:.0f}/100",
                "sharpe_ratio": f"{primary.metrics.sharpe_ratio:.2f}"
            },
            "alternatives": [
                {
                    "expected_return": f"{alt.metrics.mean_return:.2f}%",
                    "volatility": f"{alt.metrics.volatility:.2f}%",
                    "stability_score": f"{alt.metrics.stability_score:.0f}/100"
                }
                for alt in alternatives
            ]
        }
    
    def _generate_explanation(
        self,
        primary: Recommendation,
        alternatives: List[Recommendation],
        goal: StrategicGoal,
        constraints: Constraints,
        iterations: int
    ) -> str:
        """Generate a professional natural-language explanation."""
        goal_text = goal.value.replace('_', ' ')
        
        explanation = f"""Based on comprehensive analysis of {iterations} iterative scenario evaluations, we recommend the following strategic option for your {goal_text} objective.

**Primary Recommendation**
{primary.description}

This option was selected because it offers the optimal balance between your stated objective and risk constraints. With a confidence score of {primary.confidence:.0f}%, this recommendation reflects strong alignment with your parameters.

**Key Consideration**: {primary.key_risk}

"""
        
        if alternatives:
            explanation += "**Alternative Options**\n\n"
            for i, alt in enumerate(alternatives, 1):
                explanation += f"{i}. {alt.description}\n   Risk: {alt.key_risk}\n\n"
        
        explanation += f"""**Methodology**
The analysis utilized Monte Carlo simulation across multiple outcome paths to evaluate potential portfolio trajectories. Each scenario was assessed against your specified constraints:
- Risk tolerance: {constraints.risk_tolerance*100:.0f}%
- Maximum volatility: {constraints.max_volatility*100:.0f}%
- Maximum drawdown: {constraints.max_drawdown*100:.0f}%
- Time horizon: {constraints.time_horizon} days

Recommendations are ranked by a composite score incorporating expected returns, risk metrics, and stability factors appropriate for your {goal_text} goal."""
        
        return explanation
