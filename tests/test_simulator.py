"""
Quantum Ledger v2 - Simulator Tests
Unit tests for the Monte Carlo simulation engine.
"""

import pytest
import numpy as np
from backend.simulator import SimulationEngine


class TestSimulationEngine:
    """Test suite for SimulationEngine."""
    
    @pytest.fixture
    def engine(self):
        """Create a SimulationEngine instance."""
        return SimulationEngine()
    
    @pytest.fixture
    def basic_config(self):
        """Basic simulation configuration."""
        return {
            "num_paths": 100,
            "time_horizon": 10,
            "initial_values": {"Stock": 100.0, "Bond": 95.0},
            "drift_rates": {"Stock": 0.07, "Bond": 0.03},
            "volatilities": {"Stock": 0.15, "Bond": 0.05},
            "correlation": 0.2,
            "random_seed": 42
        }
    
    def test_simulation_runs_successfully(self, engine, basic_config):
        """Test that a basic simulation runs without errors."""
        result = engine.run_simulation(**basic_config)
        
        assert result is not None
        assert "paths" in result
        assert "statistics" in result
        assert "asset_names" in result
    
    def test_simulation_output_shape(self, engine, basic_config):
        """Test that simulation output has correct shape."""
        result = engine.run_simulation(**basic_config)
        
        paths = result["paths"]
        assert paths.shape[0] == basic_config["num_paths"]
        assert paths.shape[1] == basic_config["time_horizon"] + 1
        assert paths.shape[2] == 2  # Stock and Bond
    
    def test_initial_values_preserved(self, engine, basic_config):
        """Test that initial values are correctly set."""
        result = engine.run_simulation(**basic_config)
        
        paths = result["paths"]
        initial_values = basic_config["initial_values"]
        
        # Check first time step
        assert np.allclose(paths[:, 0, 0], initial_values["Stock"], rtol=1e-5)
        assert np.allclose(paths[:, 0, 1], initial_values["Bond"], rtol=1e-5)
    
    def test_statistics_calculation(self, engine, basic_config):
        """Test that statistics are calculated correctly."""
        result = engine.run_simulation(**basic_config)
        
        stats = result["statistics"]
        
        # Check that all expected statistics are present
        expected_keys = [
            "mean_return", "std_return", "min_return", "max_return",
            "percentile_5", "percentile_25", "percentile_50",
            "percentile_75", "percentile_95", "var_95", "cvar_95"
        ]
        
        for key in expected_keys:
            assert key in stats
            assert isinstance(stats[key], (int, float))
    
    def test_reproducibility_with_seed(self, engine, basic_config):
        """Test that simulations are reproducible with the same seed."""
        result1 = engine.run_simulation(**basic_config)
        result2 = engine.run_simulation(**basic_config)
        
        paths1 = result1["paths"]
        paths2 = result2["paths"]
        
        assert np.allclose(paths1, paths2)
    
    def test_different_seeds_produce_different_results(self, engine, basic_config):
        """Test that different seeds produce different results."""
        config1 = basic_config.copy()
        config1["random_seed"] = 42
        
        config2 = basic_config.copy()
        config2["random_seed"] = 43
        
        result1 = engine.run_simulation(**config1)
        result2 = engine.run_simulation(**config2)
        
        paths1 = result1["paths"]
        paths2 = result2["paths"]
        
        assert not np.allclose(paths1, paths2)
    
    def test_correlation_matrix_building(self, engine):
        """Test correlation matrix construction."""
        corr_matrix = engine._build_correlation_matrix(2, 0.5)
        
        assert corr_matrix.shape == (2, 2)
        assert corr_matrix[0, 0] == 1.0
        assert corr_matrix[1, 1] == 1.0
        assert corr_matrix[0, 1] == 0.5
        assert corr_matrix[1, 0] == 0.5
    
    def test_correlation_matrix_symmetry(self, engine):
        """Test that correlation matrix is symmetric."""
        corr_matrix = engine._build_correlation_matrix(3, 0.3)
        
        assert np.allclose(corr_matrix, corr_matrix.T)
    
    def test_config_validation_valid(self, engine, basic_config):
        """Test validation of a valid configuration."""
        is_valid, errors = engine.validate_config(basic_config)
        
        assert is_valid
        assert len(errors) == 0
    
    def test_config_validation_invalid_num_paths(self, engine, basic_config):
        """Test validation rejects invalid num_paths."""
        basic_config["num_paths"] = 0
        is_valid, errors = engine.validate_config(basic_config)
        
        assert not is_valid
        assert len(errors) > 0
    
    def test_config_validation_invalid_time_horizon(self, engine, basic_config):
        """Test validation rejects invalid time_horizon."""
        basic_config["time_horizon"] = 0
        is_valid, errors = engine.validate_config(basic_config)
        
        assert not is_valid
        assert len(errors) > 0
    
    def test_config_validation_invalid_correlation(self, engine, basic_config):
        """Test validation rejects invalid correlation."""
        basic_config["correlation"] = 1.5
        is_valid, errors = engine.validate_config(basic_config)
        
        assert not is_valid
        assert len(errors) > 0
    
    def test_config_validation_missing_asset(self, engine, basic_config):
        """Test validation detects mismatched asset keys."""
        basic_config["drift_rates"] = {"Stock": 0.07}  # Missing Bond
        is_valid, errors = engine.validate_config(basic_config)
        
        assert not is_valid
        assert len(errors) > 0
    
    def test_memory_usage_estimation(self, engine):
        """Test memory usage estimation."""
        memory = engine.estimate_memory_usage(
            num_paths=10000,
            time_horizon=252,
            num_assets=2
        )
        
        assert "paths_mb" in memory
        assert "total_mb" in memory
        assert memory["total_mb"] > memory["paths_mb"]
    
    def test_large_simulation(self, engine):
        """Test simulation with larger parameters."""
        config = {
            "num_paths": 1000,
            "time_horizon": 100,
            "initial_values": {"Stock": 100.0, "Bond": 95.0},
            "drift_rates": {"Stock": 0.07, "Bond": 0.03},
            "volatilities": {"Stock": 0.15, "Bond": 0.05},
            "correlation": 0.2,
            "random_seed": 42
        }
        
        result = engine.run_simulation(**config)
        
        assert result["paths"].shape == (1000, 101, 2)
        assert "statistics" in result
    
    def test_single_asset_simulation(self, engine):
        """Test simulation with a single asset."""
        config = {
            "num_paths": 100,
            "time_horizon": 10,
            "initial_values": {"Stock": 100.0},
            "drift_rates": {"Stock": 0.07},
            "volatilities": {"Stock": 0.15},
            "correlation": 0.0,
            "random_seed": 42
        }
        
        result = engine.run_simulation(**config)
        
        assert result["paths"].shape[2] == 1
        assert result["asset_names"] == ["Stock"]
    
    def test_multiple_assets_simulation(self, engine):
        """Test simulation with multiple assets."""
        config = {
            "num_paths": 100,
            "time_horizon": 10,
            "initial_values": {
                "Stock": 100.0,
                "Bond": 95.0,
                "Commodity": 50.0
            },
            "drift_rates": {
                "Stock": 0.07,
                "Bond": 0.03,
                "Commodity": 0.02
            },
            "volatilities": {
                "Stock": 0.15,
                "Bond": 0.05,
                "Commodity": 0.20
            },
            "correlation": 0.2,
            "random_seed": 42
        }
        
        result = engine.run_simulation(**config)
        
        assert result["paths"].shape[2] == 3
        assert len(result["asset_names"]) == 3


class TestStatisticsCalculation:
    """Test suite for statistics calculation."""
    
    @pytest.fixture
    def engine(self):
        """Create a SimulationEngine instance."""
        return SimulationEngine()
    
    def test_statistics_are_numeric(self, engine):
        """Test that all statistics are numeric values."""
        config = {
            "num_paths": 100,
            "time_horizon": 10,
            "initial_values": {"Stock": 100.0, "Bond": 95.0},
            "drift_rates": {"Stock": 0.07, "Bond": 0.03},
            "volatilities": {"Stock": 0.15, "Bond": 0.05},
            "correlation": 0.2,
            "random_seed": 42
        }
        
        result = engine.run_simulation(**config)
        stats = result["statistics"]
        
        for key, value in stats.items():
            assert isinstance(value, (int, float)), f"{key} is not numeric"
    
    def test_percentiles_ordering(self, engine):
        """Test that percentiles are in correct order."""
        config = {
            "num_paths": 1000,
            "time_horizon": 10,
            "initial_values": {"Stock": 100.0, "Bond": 95.0},
            "drift_rates": {"Stock": 0.07, "Bond": 0.03},
            "volatilities": {"Stock": 0.15, "Bond": 0.05},
            "correlation": 0.2,
            "random_seed": 42
        }
        
        result = engine.run_simulation(**config)
        stats = result["statistics"]
        
        assert stats["percentile_5"] <= stats["percentile_25"]
        assert stats["percentile_25"] <= stats["percentile_50"]
        assert stats["percentile_50"] <= stats["percentile_75"]
        assert stats["percentile_75"] <= stats["percentile_95"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
