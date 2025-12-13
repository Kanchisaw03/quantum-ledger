"""
Quantum Ledger v2 - Decision Agent Tests
Unit tests for the AI-driven decision agent.
"""

import pytest
import numpy as np
from unittest.mock import Mock, patch
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.decision_agent import (
    DecisionAgent, 
    StrategicGoal, 
    Constraints,
    OutcomeMetrics,
    Recommendation,
    AgentDecision
)
from backend.simulator import SimulationEngine


class TestDecisionAgent:
    """Test suite for DecisionAgent."""
    
    @pytest.fixture
    def agent(self):
        """Create a DecisionAgent instance."""
        return DecisionAgent()
    
    @pytest.fixture
    def basic_portfolio(self):
        """Basic portfolio configuration."""
        return {
            "initial_values": {"Stock": 100.0, "Bond": 95.0},
            "drift_rates": {"Stock": 0.07, "Bond": 0.03},
            "volatilities": {"Stock": 0.15, "Bond": 0.05}
        }
    
    @pytest.fixture
    def basic_constraints(self):
        """Basic investment constraints."""
        return Constraints(
            risk_tolerance=0.15,
            time_horizon=50,  # Short for testing
            max_volatility=0.20,
            max_capital_exposure=1.0,
            max_drawdown=0.15
        )
    
    def test_agent_initialization(self, agent):
        """Test that agent initializes correctly."""
        assert agent is not None
        assert agent.simulator is not None
        assert agent.MIN_ITERATIONS == 2
        assert agent.MAX_ITERATIONS == 5
    
    def test_analyze_returns_decision(self, agent, basic_portfolio, basic_constraints):
        """Test that analyze returns an AgentDecision."""
        # Use small num_paths for speed
        decision = agent.analyze(
            goal=StrategicGoal.BALANCED,
            constraints=basic_constraints,
            initial_portfolio=basic_portfolio["initial_values"],
            base_drift_rates=basic_portfolio["drift_rates"],
            base_volatilities=basic_portfolio["volatilities"],
            correlation=0.2,
            num_paths=100,
            random_seed=42
        )
        
        assert isinstance(decision, AgentDecision)
        assert decision.primary_recommendation is not None
        assert decision.iterations_run >= agent.MIN_ITERATIONS
    
    def test_decision_has_primary_recommendation(self, agent, basic_portfolio, basic_constraints):
        """Test that decision includes a primary recommendation."""
        decision = agent.analyze(
            goal=StrategicGoal.CAPITAL_PRESERVATION,
            constraints=basic_constraints,
            initial_portfolio=basic_portfolio["initial_values"],
            base_drift_rates=basic_portfolio["drift_rates"],
            base_volatilities=basic_portfolio["volatilities"],
            num_paths=100,
            random_seed=42
        )
        
        primary = decision.primary_recommendation
        assert isinstance(primary, Recommendation)
        assert primary.description
        assert 0 <= primary.confidence <= 100
        assert primary.key_risk
        assert primary.metrics is not None
    
    def test_decision_has_alternatives(self, agent, basic_portfolio, basic_constraints):
        """Test that decision includes alternative recommendations."""
        decision = agent.analyze(
            goal=StrategicGoal.GROWTH,
            constraints=basic_constraints,
            initial_portfolio=basic_portfolio["initial_values"],
            base_drift_rates=basic_portfolio["drift_rates"],
            base_volatilities=basic_portfolio["volatilities"],
            num_paths=100,
            random_seed=42
        )
        
        assert isinstance(decision.alternatives, list)
        # Should have at least one alternative
        assert len(decision.alternatives) >= 1
        
        for alt in decision.alternatives:
            assert isinstance(alt, Recommendation)
            assert alt.description
            assert 0 <= alt.confidence <= 100
    
    def test_decision_has_explanation(self, agent, basic_portfolio, basic_constraints):
        """Test that decision includes natural-language explanation."""
        decision = agent.analyze(
            goal=StrategicGoal.STABILITY,
            constraints=basic_constraints,
            initial_portfolio=basic_portfolio["initial_values"],
            base_drift_rates=basic_portfolio["drift_rates"],
            base_volatilities=basic_portfolio["volatilities"],
            num_paths=100,
            random_seed=42
        )
        
        assert decision.explanation
        assert len(decision.explanation) > 100
        # Should not contain sci-fi terminology
        assert "quantum" not in decision.explanation.lower()
        assert "multiverse" not in decision.explanation.lower()
        assert "timeline" not in decision.explanation.lower()
    
    def test_decision_has_metrics_summary(self, agent, basic_portfolio, basic_constraints):
        """Test that decision includes structured metrics summary."""
        decision = agent.analyze(
            goal=StrategicGoal.BALANCED,
            constraints=basic_constraints,
            initial_portfolio=basic_portfolio["initial_values"],
            base_drift_rates=basic_portfolio["drift_rates"],
            base_volatilities=basic_portfolio["volatilities"],
            num_paths=100,
            random_seed=42
        )
        
        assert decision.metrics_summary
        assert "primary" in decision.metrics_summary
        primary_metrics = decision.metrics_summary["primary"]
        assert "expected_return" in primary_metrics
        assert "volatility" in primary_metrics
        assert "stability_score" in primary_metrics
    
    def test_reproducibility_with_seed(self, agent, basic_portfolio, basic_constraints):
        """Test that results are reproducible with same seed."""
        decision1 = agent.analyze(
            goal=StrategicGoal.BALANCED,
            constraints=basic_constraints,
            initial_portfolio=basic_portfolio["initial_values"],
            base_drift_rates=basic_portfolio["drift_rates"],
            base_volatilities=basic_portfolio["volatilities"],
            num_paths=100,
            random_seed=42
        )
        
        decision2 = agent.analyze(
            goal=StrategicGoal.BALANCED,
            constraints=basic_constraints,
            initial_portfolio=basic_portfolio["initial_values"],
            base_drift_rates=basic_portfolio["drift_rates"],
            base_volatilities=basic_portfolio["volatilities"],
            num_paths=100,
            random_seed=42
        )
        
        # Same seed should produce same primary recommendation metrics
        assert decision1.primary_recommendation.metrics.mean_return == \
               decision2.primary_recommendation.metrics.mean_return


class TestConstraintEnforcement:
    """Test constraint checking and enforcement."""
    
    @pytest.fixture
    def agent(self):
        return DecisionAgent()
    
    @pytest.fixture
    def basic_portfolio(self):
        return {
            "initial_values": {"Stock": 100.0, "Bond": 95.0},
            "drift_rates": {"Stock": 0.07, "Bond": 0.03},
            "volatilities": {"Stock": 0.15, "Bond": 0.05}
        }
    
    def test_constraint_satisfaction_reported(self, agent, basic_portfolio):
        """Test that constraint satisfaction is reported in decision."""
        # Loose constraints should be satisfied
        loose_constraints = Constraints(
            risk_tolerance=0.50,
            time_horizon=50,
            max_volatility=0.50,
            max_drawdown=0.50
        )
        
        decision = agent.analyze(
            goal=StrategicGoal.BALANCED,
            constraints=loose_constraints,
            initial_portfolio=basic_portfolio["initial_values"],
            base_drift_rates=basic_portfolio["drift_rates"],
            base_volatilities=basic_portfolio["volatilities"],
            num_paths=100,
            random_seed=42
        )
        
        # With very loose constraints, should be satisfied
        assert decision.constraints_satisfied == True
    
    def test_iterations_reported(self, agent, basic_portfolio):
        """Test that number of iterations is reported."""
        constraints = Constraints(time_horizon=50)
        
        decision = agent.analyze(
            goal=StrategicGoal.BALANCED,
            constraints=constraints,
            initial_portfolio=basic_portfolio["initial_values"],
            base_drift_rates=basic_portfolio["drift_rates"],
            base_volatilities=basic_portfolio["volatilities"],
            num_paths=100,
            random_seed=42
        )
        
        assert decision.iterations_run >= 2
        assert decision.iterations_run <= 5


class TestOutcomeMetrics:
    """Test outcome metrics calculation."""
    
    @pytest.fixture
    def agent(self):
        return DecisionAgent()
    
    def test_max_drawdown_calculation(self, agent):
        """Test max drawdown calculation."""
        # Create simple paths with known drawdown
        paths = np.array([
            [[100, 50], [110, 55], [90, 45], [95, 47.5]],  # 18% drawdown
            [[100, 50], [105, 52.5], [100, 50], [102, 51]],  # 4.8% drawdown
        ])
        
        drawdown = agent._calculate_max_drawdown(paths)
        assert 0 <= drawdown <= 1
    
    def test_stability_score_calculation(self, agent):
        """Test stability score calculation."""
        # Low volatility and drawdown = high stability
        high_stability = agent._calculate_stability_score(volatility=5.0, max_drawdown=0.05)
        assert high_stability > 70
        
        # High volatility and drawdown = low stability
        low_stability = agent._calculate_stability_score(volatility=40.0, max_drawdown=0.30)
        assert low_stability < 50


class TestStrategicGoals:
    """Test different strategic goals produce appropriate recommendations."""
    
    @pytest.fixture
    def agent(self):
        return DecisionAgent()
    
    @pytest.fixture
    def basic_portfolio(self):
        return {
            "initial_values": {"Stock": 100.0, "Bond": 95.0},
            "drift_rates": {"Stock": 0.07, "Bond": 0.03},
            "volatilities": {"Stock": 0.15, "Bond": 0.05}
        }
    
    def test_capital_preservation_goal(self, agent, basic_portfolio):
        """Test capital preservation produces conservative recommendations."""
        constraints = Constraints(time_horizon=50)
        
        decision = agent.analyze(
            goal=StrategicGoal.CAPITAL_PRESERVATION,
            constraints=constraints,
            initial_portfolio=basic_portfolio["initial_values"],
            base_drift_rates=basic_portfolio["drift_rates"],
            base_volatilities=basic_portfolio["volatilities"],
            num_paths=100,
            random_seed=42
        )
        
        # Capital preservation should emphasize stability
        primary = decision.primary_recommendation
        assert primary.metrics.stability_score > 0
    
    def test_growth_goal(self, agent, basic_portfolio):
        """Test growth goal produces growth-oriented recommendations."""
        constraints = Constraints(time_horizon=50)
        
        decision = agent.analyze(
            goal=StrategicGoal.GROWTH,
            constraints=constraints,
            initial_portfolio=basic_portfolio["initial_values"],
            base_drift_rates=basic_portfolio["drift_rates"],
            base_volatilities=basic_portfolio["volatilities"],
            num_paths=100,
            random_seed=42
        )
        
        assert decision.primary_recommendation is not None


class TestDecisionToDict:
    """Test serialization of decision objects."""
    
    @pytest.fixture
    def agent(self):
        return DecisionAgent()
    
    @pytest.fixture
    def basic_portfolio(self):
        return {
            "initial_values": {"Stock": 100.0},
            "drift_rates": {"Stock": 0.07},
            "volatilities": {"Stock": 0.15}
        }
    
    def test_decision_to_dict(self, agent, basic_portfolio):
        """Test that decision can be serialized to dict."""
        constraints = Constraints(time_horizon=50)
        
        decision = agent.analyze(
            goal=StrategicGoal.BALANCED,
            constraints=constraints,
            initial_portfolio=basic_portfolio["initial_values"],
            base_drift_rates=basic_portfolio["drift_rates"],
            base_volatilities=basic_portfolio["volatilities"],
            num_paths=100,
            random_seed=42
        )
        
        decision_dict = decision.to_dict()
        
        assert isinstance(decision_dict, dict)
        assert "primary_recommendation" in decision_dict
        assert "alternatives" in decision_dict
        assert "explanation" in decision_dict
        assert "metrics_summary" in decision_dict
    
    def test_recommendation_to_dict(self, agent, basic_portfolio):
        """Test that recommendation can be serialized."""
        constraints = Constraints(time_horizon=50)
        
        decision = agent.analyze(
            goal=StrategicGoal.BALANCED,
            constraints=constraints,
            initial_portfolio=basic_portfolio["initial_values"],
            base_drift_rates=basic_portfolio["drift_rates"],
            base_volatilities=basic_portfolio["volatilities"],
            num_paths=100,
            random_seed=42
        )
        
        rec_dict = decision.primary_recommendation.to_dict()
        
        assert isinstance(rec_dict, dict)
        assert "description" in rec_dict
        assert "confidence" in rec_dict
        assert "key_risk" in rec_dict
        assert "metrics" in rec_dict


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
