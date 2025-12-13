"""
Quantum Ledger v2 - Model Summary Generator
Generates executive summaries using Hugging Face Inference API or local pipeline.
Uses free-tier HF API for cloud-based summarization with local fallback.
"""

import os
import logging
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)


class SummaryGenerator:
    """
    Generates AI-powered summaries of simulation results.
    
    Mode selection:
    - If HF_TOKEN environment variable is set: Use HF Inference API (recommended)
    - Otherwise: Fall back to local transformers pipeline
    """
    
    def __init__(self):
        """Initialize the summary generator with HF API token from environment."""
        # Get token from environment variable (optional for v2)
        self.hf_token = os.environ.get("HF_TOKEN")
        self.model_name = "facebook/bart-large-cnn"  # Best summarization model
        self.use_api = bool(self.hf_token)
        self.local_pipeline = None
        
        if self.hf_token:
            logger.info(f"Summary generator initialized with HF API (model: {self.model_name})")
            logger.info(f"Using HF token from environment variable")
        else:
            logger.warning("HF_TOKEN not set. Will use local transformers pipeline as fallback.")
            logger.warning("For better performance, set HF_TOKEN environment variable.")
            self._initialize_local_pipeline()
    
    def _initialize_local_pipeline(self):
        """Initialize local transformers pipeline for summarization."""
        try:
            from transformers import pipeline
            logger.info("Initializing local summarization pipeline...")
            self.local_pipeline = pipeline(
                "summarization", 
                model=self.model_name,
                device=-1  # CPU
            )
            logger.info("Local pipeline initialized successfully")
        except ImportError:
            logger.error("transformers not installed. Install with: pip install transformers")
            self.local_pipeline = None
        except Exception as e:
            logger.error(f"Error initializing local pipeline: {str(e)}")
            self.local_pipeline = None
    
    def generate_summary(
        self,
        result: Dict[str, Any],
        max_length: int = 150
    ) -> str:
        """
        Generate a summary of simulation results.
        Uses HF API if available, otherwise local pipeline or fallback.
        
        Args:
            result: Simulation result dictionary from storage
            max_length: Maximum length of summary (tokens)
            
        Returns:
            Executive-grade summary text
        """
        # Build report text from results
        report_text = self._build_report_text(result)
        
        # Try HF API first if token is available
        if self.use_api:
            summary = self._summarize_with_api(report_text, max_length)
            if summary and not summary.startswith("Error"):
                return summary
            logger.warning("HF API failed, trying local pipeline")
        
        # Try local pipeline
        if self.local_pipeline:
            summary = self._summarize_with_local(report_text, max_length)
            if summary:
                return summary
        
        # Ultimate fallback
        logger.warning("Using fallback summary generation")
        return self._generate_fallback_summary(result)
    
    def _build_report_text(self, result: Dict[str, Any]) -> str:
        """
        Build a text report from simulation results.
        Uses professional terminology (no sci-fi language).
        
        Args:
            result: Simulation result dictionary
            
        Returns:
            Text report suitable for summarization
        """
        config = result.get('config', {})
        sim_name = result.get('simulation_name', 'Analysis')
        
        report = f"""
{sim_name} - Strategic Financial Analysis Results

Configuration:
- Number of Scenarios: {config.get('num_paths', 'N/A')}
- Analysis Period: {config.get('time_horizon', 'N/A')} days
- Asset Correlation: {config.get('correlation', 'N/A')}

Statistical Results:
- Expected Return: {result.get('mean_return', 0):.2f}%
- Volatility: {result.get('std_return', 0):.2f}%
- Minimum Return: {result.get('min_return', 0):.2f}%
- Maximum Return: {result.get('max_return', 0):.2f}%
- 5th Percentile: {result.get('percentile_5', 0):.2f}%
- 95th Percentile: {result.get('percentile_95', 0):.2f}%
- Value at Risk (95%): {result.get('var_95', 0):.2f}%
- Conditional Value at Risk: {result.get('cvar_95', 0):.2f}%

Analysis:
This scenario analysis evaluated {config.get('num_paths', 10000)} potential outcome paths over {config.get('time_horizon', 252)} trading days.
The results show the distribution of potential portfolio outcomes under various market conditions.
The expected return of {result.get('mean_return', 0):.2f}% represents the average anticipated outcome.
The volatility of {result.get('std_return', 0):.2f}% indicates the level of uncertainty in returns.
The 5th to 95th percentile range shows the middle 90% of projected outcomes.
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
    
    def _summarize_with_local(self, text: str, max_length: int) -> str:
        """
        Summarize using local transformers pipeline.
        
        Args:
            text: Text to summarize
            max_length: Maximum summary length
            
        Returns:
            Summary text or empty string on failure
        """
        try:
            if not self.local_pipeline:
                return ""
            
            # Truncate text if too long
            max_input_length = 1024
            if len(text) > max_input_length:
                text = text[:max_input_length]
            
            logger.info("Generating summary with local pipeline...")
            result = self.local_pipeline(
                text, 
                max_length=max_length, 
                min_length=30,
                do_sample=False
            )
            
            if result and len(result) > 0:
                summary = result[0].get('summary_text', '')
                if summary:
                    logger.info(f"Local summary generated: {summary[:100]}...")
                    return summary
            
            return ""
            
        except Exception as e:
            logger.error(f"Error with local pipeline: {str(e)}")
            return ""
    
    def _generate_fallback_summary(self, result: Dict[str, Any]) -> str:
        """
        Generate a fallback summary without API (rule-based summary).
        Uses professional terminology for executive audiences.
        
        Args:
            result: Simulation result dictionary
            
        Returns:
            Executive-grade summary text
        """
        try:
            config = result.get('config', {})
            sim_name = result.get('simulation_name', 'Analysis')
            mean_return = result.get('mean_return', 0)
            std_return = result.get('std_return', 0)
            percentile_5 = result.get('percentile_5', 0)
            percentile_95 = result.get('percentile_95', 0)
            var_95 = result.get('var_95', 0)
            
            # Determine risk profile
            if std_return < 10:
                risk_profile = "conservative"
            elif std_return < 20:
                risk_profile = "moderate"
            else:
                risk_profile = "aggressive"
            
            # Determine return outlook
            if mean_return > 10:
                outlook = "strong growth potential"
            elif mean_return > 5:
                outlook = "moderate growth outlook"
            elif mean_return > 0:
                outlook = "capital preservation focus"
            else:
                outlook = "defensive positioning"
            
            summary = f"""Executive Summary: {sim_name}

This strategic analysis evaluated {config.get('num_paths', 10000)} potential outcome paths over {config.get('time_horizon', 252)} trading days, providing a comprehensive view of portfolio performance across various market conditions.

Key Findings:
• Expected Return: {mean_return:.1f}% annual with {std_return:.1f}% volatility
• Confidence Range: 90% of outcomes fall between {percentile_5:.1f}% and {percentile_95:.1f}%
• Downside Risk (95% VaR): {abs(var_95):.1f}% maximum expected loss

Risk Assessment:
The analysis indicates a {risk_profile} risk profile with {outlook}. The expected return of {mean_return:.1f}% reflects anticipated performance under normal market conditions, while the volatility of {std_return:.1f}% indicates the degree of uncertainty.

The percentile analysis provides insight into the range of potential outcomes, enabling informed decision-making with clear understanding of both upside potential and downside risks."""
            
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
        if self.use_api:
            mode = "huggingface_api"
            description = "Using Hugging Face Inference API for cloud-based summarization"
        elif self.local_pipeline:
            mode = "local_pipeline"
            description = "Using local transformers pipeline for summarization"
        else:
            mode = "fallback"
            description = "Using rule-based fallback summary generation"
        
        return {
            "mode": mode,
            "model_name": self.model_name,
            "api_available": self.use_api,
            "local_available": self.local_pipeline is not None,
            "description": description
        }

