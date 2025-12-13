"""
Quantum Ledger v2 - Simulation Engine
Core Monte Carlo simulation logic for multivariate financial scenarios.
Uses NumPy, SciPy for efficient numerical computations.
"""

import numpy as np
from scipy.stats import norm
from typing import Dict, List, Tuple, Optional, Any
import logging

logger = logging.getLogger(__name__)


class SimulationEngine:
    """
    Monte Carlo simulation engine for multivariate financial paths.
    
    Supports:
    - Multiple correlated assets
    - Geometric Brownian Motion (GBM) dynamics
    - Configurable time horizons and path counts
    - Statistical analysis of results
    """
    
    def __init__(self):
        """Initialize the simulation engine."""
        self.last_run_id = 0
    
    def run_simulation(
        self,
        num_paths: int,
        time_horizon: int,
        initial_values: Dict[str, float],
        drift_rates: Dict[str, float],
        volatilities: Dict[str, float],
        correlation: float,
        random_seed: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Run a Monte Carlo simulation with correlated assets.
        
        Args:
            num_paths: Number of simulation paths
            time_horizon: Number of time steps
            initial_values: Initial asset prices {asset_name: price}
            drift_rates: Drift rates (mu) for each asset
            volatilities: Volatility (sigma) for each asset
            correlation: Correlation coefficient between assets
            random_seed: Random seed for reproducibility
            
        Returns:
            Dictionary containing:
            - paths: NumPy array of shape (num_paths, time_horizon, num_assets)
            - timestamps: Time steps
            - statistics: Summary statistics
            - asset_names: List of asset names
        """
        if random_seed is not None:
            np.random.seed(random_seed)
        
        # Validate inputs
        is_valid, errors = self.validate_config({
            "num_paths": num_paths,
            "time_horizon": time_horizon,
            "initial_values": initial_values,
            "drift_rates": drift_rates,
            "volatilities": volatilities,
            "correlation": correlation
        })
        
        if not is_valid:
            raise ValueError(f"Invalid configuration: {errors}")
        
        asset_names = list(initial_values.keys())
        num_assets = len(asset_names)
        dt = 1.0 / time_horizon  # Time step (assuming 1 year = 1 unit)
        
        # Initialize paths array
        paths = np.zeros((num_paths, time_horizon + 1, num_assets))
        
        # Set initial values
        for i, asset in enumerate(asset_names):
            paths[:, 0, i] = initial_values[asset]
        
        # Build correlation matrix
        corr_matrix = self._build_correlation_matrix(num_assets, correlation)
        chol_matrix = np.linalg.cholesky(corr_matrix)
        
        # Generate correlated random numbers
        logger.info(f"Generating {num_paths} paths with {time_horizon} steps")
        
        for t in range(1, time_horizon + 1):
            # Generate uncorrelated standard normal random variables
            z = np.random.standard_normal((num_paths, num_assets))
            
            # Apply Cholesky decomposition to correlate
            z_corr = z @ chol_matrix.T
            
            # Update paths using GBM formula
            for i, asset in enumerate(asset_names):
                mu = drift_rates[asset]
                sigma = volatilities[asset]
                
                # GBM: S(t+dt) = S(t) * exp((mu - 0.5*sigma^2)*dt + sigma*sqrt(dt)*z)
                paths[:, t, i] = paths[:, t - 1, i] * np.exp(
                    (mu - 0.5 * sigma ** 2) * dt + sigma * np.sqrt(dt) * z_corr[:, i]
                )
        
        # Calculate statistics
        final_values = paths[:, -1, :]  # Final values across all paths
        statistics = self._calculate_statistics(final_values, asset_names, paths)
        
        # Create timestamps
        timestamps = np.linspace(0, 1, time_horizon + 1).tolist()
        
        logger.info(f"Simulation completed. Mean return: {statistics['mean_return']:.4f}")
        
        return {
            "paths": paths,
            "timestamps": timestamps,
            "statistics": statistics,
            "asset_names": asset_names,
            "num_paths": num_paths,
            "time_horizon": time_horizon
        }
    
    def _build_correlation_matrix(self, num_assets: int, correlation: float) -> np.ndarray:
        """
        Build a correlation matrix for multiple assets.
        
        For simplicity, uses a uniform correlation structure:
        - Diagonal = 1.0
        - Off-diagonal = correlation coefficient
        
        Args:
            num_assets: Number of assets
            correlation: Correlation coefficient
            
        Returns:
            Correlation matrix
        """
        corr_matrix = np.eye(num_assets)
        
        if num_assets > 1:
            # Ensure correlation is valid
            correlation = np.clip(correlation, -0.99, 0.99)
            
            # Fill off-diagonal elements
            for i in range(num_assets):
                for j in range(i + 1, num_assets):
                    corr_matrix[i, j] = correlation
                    corr_matrix[j, i] = correlation
        
        return corr_matrix
    
    def _calculate_statistics(
        self, 
        final_values: np.ndarray, 
        asset_names: List[str],
        paths: Optional[np.ndarray] = None
    ) -> Dict[str, Any]:
        """
        Calculate summary statistics from final values.
        
        Args:
            final_values: Array of final asset values (num_paths, num_assets)
            asset_names: List of asset names
            paths: Full paths array for drawdown calculation (optional)
            
        Returns:
            Dictionary of statistics
        """
        # Portfolio value (sum across assets)
        portfolio_values = final_values.sum(axis=1)
        
        # Returns (percentage change from initial)
        initial_sum = sum(final_values[0])  # Approximate initial
        returns = (portfolio_values - initial_sum) / initial_sum * 100
        
        # Calculate max drawdown if paths provided
        max_drawdown = 0.0
        if paths is not None:
            max_drawdown = self.calculate_max_drawdown(paths)
        
        # Calculate volatility and stability score
        std_return = float(np.std(returns))
        stability_score = self.calculate_stability_score(std_return, max_drawdown)
        
        # Calculate Sharpe ratio (assuming 2% risk-free rate)
        risk_free_rate = 2.0
        mean_return = float(np.mean(returns))
        sharpe_ratio = (mean_return - risk_free_rate) / std_return if std_return > 0 else 0.0
        
        stats = {
            "mean_return": mean_return,
            "std_return": std_return,
            "min_return": float(np.min(returns)),
            "max_return": float(np.max(returns)),
            "percentile_5": float(np.percentile(returns, 5)),
            "percentile_25": float(np.percentile(returns, 25)),
            "percentile_50": float(np.percentile(returns, 50)),
            "percentile_75": float(np.percentile(returns, 75)),
            "percentile_95": float(np.percentile(returns, 95)),
            "var_95": float(np.percentile(returns, 5)),  # Value at Risk
            "cvar_95": float(np.mean(returns[returns <= np.percentile(returns, 5)])),  # Conditional VaR
            "max_drawdown": max_drawdown,
            "stability_score": stability_score,
            "sharpe_ratio": sharpe_ratio
        }
        
        # Per-asset statistics
        for i, asset in enumerate(asset_names):
            asset_returns = (final_values[:, i] - final_values[0, i]) / final_values[0, i] * 100
            stats[f"{asset}_mean"] = float(np.mean(asset_returns))
            stats[f"{asset}_std"] = float(np.std(asset_returns))
            stats[f"{asset}_percentile_5"] = float(np.percentile(asset_returns, 5))
            stats[f"{asset}_percentile_95"] = float(np.percentile(asset_returns, 95))
        
        return stats
    
    def calculate_max_drawdown(self, paths: np.ndarray) -> float:
        """
        Calculate maximum drawdown across all paths.
        
        Args:
            paths: Array of shape (num_paths, time_steps, num_assets)
            
        Returns:
            Average maximum drawdown as a fraction (0-1)
        """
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
    
    def calculate_stability_score(self, volatility: float, max_drawdown: float) -> float:
        """
        Calculate a stability score (0-100) based on volatility and drawdown.
        Higher score = more stable portfolio.
        
        Args:
            volatility: Standard deviation of returns (percentage)
            max_drawdown: Maximum drawdown as fraction (0-1)
            
        Returns:
            Stability score from 0-100
        """
        # Lower volatility and drawdown = higher stability
        vol_score = max(0, 100 - volatility * 2)  # Volatility penalty
        dd_score = max(0, 100 - max_drawdown * 200)  # Drawdown penalty
        
        # Weighted average
        stability = 0.6 * vol_score + 0.4 * dd_score
        return min(100, max(0, stability))
    
    def validate_config(self, config: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """
        Validate a simulation configuration.
        
        Args:
            config: Configuration dictionary
            
        Returns:
            Tuple of (is_valid, error_list)
        """
        errors = []
        
        # Validate num_paths
        if config.get("num_paths", 0) < 1:
            errors.append("num_paths must be at least 1")
        if config.get("num_paths", 0) > 1_000_000:
            errors.append("num_paths exceeds maximum (1,000,000)")
        
        # Validate time_horizon
        if config.get("time_horizon", 0) < 1:
            errors.append("time_horizon must be at least 1")
        if config.get("time_horizon", 0) > 10_000:
            errors.append("time_horizon exceeds maximum (10,000)")
        
        # Validate initial_values
        initial_values = config.get("initial_values", {})
        if not initial_values:
            errors.append("initial_values cannot be empty")
        for asset, value in initial_values.items():
            if value <= 0:
                errors.append(f"initial_values[{asset}] must be positive")
        
        # Validate drift_rates
        drift_rates = config.get("drift_rates", {})
        if set(drift_rates.keys()) != set(initial_values.keys()):
            errors.append("drift_rates keys must match initial_values keys")
        
        # Validate volatilities
        volatilities = config.get("volatilities", {})
        if set(volatilities.keys()) != set(initial_values.keys()):
            errors.append("volatilities keys must match initial_values keys")
        for asset, vol in volatilities.items():
            if vol < 0:
                errors.append(f"volatilities[{asset}] must be non-negative")
        
        # Validate correlation
        correlation = config.get("correlation", 0)
        if not (-1 <= correlation <= 1):
            errors.append("correlation must be between -1 and 1")
        
        return len(errors) == 0, errors
    
    def estimate_memory_usage(
        self,
        num_paths: int,
        time_horizon: int,
        num_assets: int
    ) -> Dict[str, float]:
        """
        Estimate memory usage for a simulation.
        
        Args:
            num_paths: Number of paths
            time_horizon: Time horizon
            num_assets: Number of assets
            
        Returns:
            Dictionary with memory estimates in MB
        """
        # Each float64 is 8 bytes
        paths_size = num_paths * (time_horizon + 1) * num_assets * 8 / (1024 ** 2)
        
        return {
            "paths_mb": paths_size,
            "total_mb": paths_size * 1.2  # Add 20% overhead
        }
