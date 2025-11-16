"""
Quantum Ledger v2 - Model Summary Generator
Generates executive summaries using Hugging Face Inference API.
Uses free-tier HF API for cloud-based summarization (no local LLM required).
"""

import os
import logging
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)


class SummaryGenerator:
    """
    Generates AI-powered summaries of simulation results using Hugging Face API.
    
    Uses Hugging Face Inference API for summarization:
    - No local model download required
    - Free-tier API with generous limits
    - Cloud-based inference (fast and reliable)
    """
    
    def __init__(self):
        """Initialize the summary generator with HF API token from environment."""
        # Get token from environment variable (required)
        self.hf_token = os.environ.get("HF_TOKEN")
        
        if not self.hf_token:
            logger.error("HF_TOKEN environment variable not set!")
            logger.error("Please set HF_TOKEN before running the application:")
            logger.error("  Windows: set HF_TOKEN=your_token_here")
            logger.error("  Linux/Mac: export HF_TOKEN=your_token_here")
            raise ValueError(
                "HF_TOKEN environment variable is required. "
                "Please set it before running the application."
            )
        
        self.model_name = "facebook/bart-large-cnn"  # Best summarization model
        self.api_available = True
        logger.info(f"Summary generator initialized with HF API (model: {self.model_name})")
        logger.info(f"Using HF token from environment variable (token: {self.hf_token[:20]}...)")
    
    def generate_summary(
        self,
        result: Dict[str, Any],
        max_length: int = 150
    ) -> str:
        """
        Generate a summary of simulation results using Hugging Face API.
        Falls back to extractive summary if API fails.
        
        Args:
            result: Simulation result dictionary from storage
            max_length: Maximum length of summary (tokens)
            
        Returns:
            Summary text
        """
        # Build report text from results
        report_text = self._build_report_text(result)
        
        # Try HF API first
        summary = self._summarize_with_api(report_text, max_length)
        
        # If API fails or returns error, use fallback
        if not summary or summary.startswith("Error"):
            logger.warning("HF API failed, using fallback summary")
            summary = self._generate_fallback_summary(result)
        
        return summary
    
    def _build_report_text(self, result: Dict[str, Any]) -> str:
        """
        Build a text report from simulation results.
        
        Args:
            result: Simulation result dictionary
            
        Returns:
            Text report suitable for summarization
        """
        config = result.get('config', {})
        sim_name = result.get('simulation_name', 'Simulation')
        
        report = f"""
{sim_name} - Financial Simulation Results

Configuration:
- Number of Paths: {config.get('num_paths', 'N/A')}
- Time Horizon: {config.get('time_horizon', 'N/A')} days
- Correlation: {config.get('correlation', 'N/A')}

Statistical Results:
- Mean Return: {result.get('mean_return', 0):.2f}%
- Standard Deviation: {result.get('std_return', 0):.2f}%
- Minimum Return: {result.get('min_return', 0):.2f}%
- Maximum Return: {result.get('max_return', 0):.2f}%
- 5th Percentile: {result.get('percentile_5', 0):.2f}%
- 95th Percentile: {result.get('percentile_95', 0):.2f}%
- Value at Risk (95%): {result.get('var_95', 0):.2f}%
- Conditional Value at Risk: {result.get('cvar_95', 0):.2f}%

Analysis:
This Monte Carlo simulation generated {config.get('num_paths', 10000)} random paths over {config.get('time_horizon', 252)} trading days.
The results show the distribution of potential portfolio outcomes under various market scenarios.
The mean return of {result.get('mean_return', 0):.2f}% represents the average expected outcome.
The standard deviation of {result.get('std_return', 0):.2f}% indicates the volatility of returns.
The 5th to 95th percentile range shows the middle 90% of outcomes.
Value at Risk indicates the maximum expected loss at the 95% confidence level.
"""
        return report.strip()
    
    def _summarize_with_api(self, text: str, max_length: int) -> str:
        """
        Summarize using Hugging Face Inference API (free-tier).
        
        Args:
            text: Text to summarize
            max_length: Maximum summary length
            
        Returns:
            Summary text
        """
        try:
            from huggingface_hub import InferenceClient
            
            logger.info(f"Calling Hugging Face Inference API for summarization (token: {self.hf_token[:20]}...)")
            
            # Initialize client with API token
            client = InferenceClient(
                api_key=self.hf_token,
                model=self.model_name
            )
            
            # Truncate text if too long (API has token limits)
            max_input_length = 1024
            if len(text) > max_input_length:
                text = text[:max_input_length]
                logger.info(f"Text truncated to {max_input_length} characters for API")
            
            logger.info(f"Input text length: {len(text)} characters")
            
            # Call the API with timeout
            logger.info("Sending request to HF API...")
            result = client.summarization(
                text, 
                max_length=max_length, 
                min_length=30
            )
            
            logger.info(f"API response type: {type(result)}")
            logger.info(f"API response content: {result}")
            
            # Extract summary from response
            summary = ""
            
            # Handle different response formats from HF API
            if isinstance(result, str):
                # Direct string response
                summary = result
                logger.info(f"Result is direct string: {summary[:100]}")
            elif isinstance(result, list) and len(result) > 0:
                # List of dicts
                logger.info(f"Result is list with {len(result)} items")
                item = result[0]
                if isinstance(item, dict):
                    summary = item.get('summary_text', '') or item.get('text', '') or str(item)
                else:
                    summary = str(item)
            elif isinstance(result, dict):
                # Dict response
                logger.info(f"Result is dict with keys: {result.keys()}")
                summary = result.get('summary_text', '') or result.get('text', '') or str(result)
            else:
                logger.info(f"Result is {type(result)}: {result}")
                summary = str(result)
            
            if not summary:
                logger.warning("Summary is empty after extraction")
                return "Summary generation returned empty result. Please try again."
            
            logger.info(f"Summary generated successfully: {summary[:100]}...")
            return summary
            
        except ImportError as e:
            logger.error(f"ImportError: {str(e)}")
            return "Error: huggingface_hub not installed. Please install with: pip install huggingface-hub"
        except Exception as e:
            logger.error(f"Error calling Hugging Face API: {type(e).__name__}: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
            return f"Error generating summary: {str(e)}"
    
    def _generate_fallback_summary(self, result: Dict[str, Any]) -> str:
        """
        Generate a fallback summary without API (extractive summary).
        
        Args:
            result: Simulation result dictionary
            
        Returns:
            Summary text
        """
        try:
            config = result.get('config', {})
            sim_name = result.get('simulation_name', 'Simulation')
            mean_return = result.get('mean_return', 0)
            std_return = result.get('std_return', 0)
            percentile_5 = result.get('percentile_5', 0)
            percentile_95 = result.get('percentile_95', 0)
            var_95 = result.get('var_95', 0)
            
            summary = f"""
Executive Summary: {sim_name}

This Monte Carlo simulation analyzed {config.get('num_paths', 10000)} potential market scenarios over {config.get('time_horizon', 252)} trading days.

Key Findings:
- Expected Return: {mean_return:.2f}% with volatility of {std_return:.2f}%
- 90% of outcomes fall between {percentile_5:.2f}% and {percentile_95:.2f}%
- Maximum potential loss (95% VaR): {var_95:.2f}%

The simulation reveals the range of possible portfolio outcomes under various market conditions. The mean return of {mean_return:.2f}% represents the expected average outcome, while the standard deviation of {std_return:.2f}% indicates the level of risk. The percentile analysis shows that 90% of simulated paths resulted in returns between {percentile_5:.2f}% and {percentile_95:.2f}%, providing insight into the distribution of potential outcomes.
"""
            logger.info("Fallback summary generated successfully")
            return summary.strip()
        except Exception as e:
            logger.error(f"Error generating fallback summary: {str(e)}")
            return f"Summary generation failed: {str(e)}"
    
    def get_model_info(self) -> Dict[str, Any]:
        """
        Get information about the summarization setup.
        
        Returns:
            Dictionary with model information
        """
        return {
            "mode": "huggingface_api",
            "model_name": self.model_name,
            "api_available": self.api_available,
            "description": "Using Hugging Face free-tier Inference API (no local LLM required)"
        }
