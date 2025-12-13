"""
Quantum Ledger v2 - Scenario Memory
Historical comparison layer for detecting similar past scenarios.
"""

import sqlite3
import json
import numpy as np
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class ScenarioMemory:
    """
    Memory layer for persisting and comparing scenario outcomes.
    
    Features:
    - Persist past run embeddings (numeric summaries)
    - Compare new runs to historical ones via similarity
    - Reference past outcomes in explanations
    """
    
    # Key metrics used for similarity comparison
    EMBEDDING_KEYS = [
        'mean_return', 'std_return', 'var_95', 'cvar_95',
        'percentile_5', 'percentile_95', 'max_drawdown', 'stability_score'
    ]
    
    def __init__(self, db_path: str = "quantum_ledger.db"):
        """
        Initialize scenario memory.
        
        Args:
            db_path: Path to SQLite database
        """
        self.db_path = db_path
        self._initialize_tables()
    
    def _initialize_tables(self):
        """Initialize database tables for scenario memory."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Scenario embeddings table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS scenario_embeddings (
                run_id TEXT PRIMARY KEY,
                simulation_name TEXT NOT NULL,
                created_at TEXT NOT NULL,
                embedding TEXT NOT NULL,
                goal TEXT,
                constraints TEXT,
                confidence_score REAL,
                recommendation_summary TEXT,
                FOREIGN KEY (run_id) REFERENCES simulations(run_id)
            )
        """)
        
        conn.commit()
        conn.close()
        logger.info("Scenario memory tables initialized")
    
    def save_scenario_embedding(
        self,
        run_id: str,
        simulation_name: str,
        metrics: Dict[str, float],
        goal: Optional[str] = None,
        constraints: Optional[Dict[str, Any]] = None,
        confidence_score: Optional[float] = None,
        recommendation_summary: Optional[str] = None
    ) -> bool:
        """
        Save a scenario embedding to the memory.
        
        Args:
            run_id: Unique simulation run identifier
            simulation_name: Name of the simulation
            metrics: Dictionary of metric values
            goal: Strategic goal used
            constraints: Constraints applied
            confidence_score: Confidence of the recommendation
            recommendation_summary: Brief summary of the recommendation
            
        Returns:
            True if saved successfully
        """
        try:
            # Create embedding vector from metrics
            embedding = self._create_embedding(metrics)
            
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT OR REPLACE INTO scenario_embeddings (
                    run_id, simulation_name, created_at, embedding,
                    goal, constraints, confidence_score, recommendation_summary
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                run_id,
                simulation_name,
                datetime.now().isoformat(),
                json.dumps(embedding),
                goal,
                json.dumps(constraints) if constraints else None,
                confidence_score,
                recommendation_summary
            ))
            
            conn.commit()
            conn.close()
            
            logger.info(f"Saved scenario embedding for {run_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error saving scenario embedding: {str(e)}")
            return False
    
    def _create_embedding(self, metrics: Dict[str, float]) -> List[float]:
        """
        Create a numeric embedding vector from metrics.
        
        Args:
            metrics: Dictionary of metric values
            
        Returns:
            List of normalized metric values
        """
        embedding = []
        
        for key in self.EMBEDDING_KEYS:
            value = metrics.get(key, 0.0)
            if value is None:
                value = 0.0
            embedding.append(float(value))
        
        # Normalize the embedding
        embedding = self._normalize_embedding(embedding)
        
        return embedding
    
    def _normalize_embedding(self, embedding: List[float]) -> List[float]:
        """Normalize embedding vector to unit length."""
        arr = np.array(embedding, dtype=float)
        norm = np.linalg.norm(arr)
        if norm > 0:
            arr = arr / norm
        return arr.tolist()
    
    def get_similar_scenarios(
        self,
        run_id: str,
        top_k: int = 5,
        min_similarity: float = 0.7
    ) -> List[Dict[str, Any]]:
        """
        Find scenarios similar to a given run.
        
        Args:
            run_id: Run ID to compare against
            top_k: Maximum number of similar scenarios to return
            min_similarity: Minimum cosine similarity threshold
            
        Returns:
            List of similar scenarios with similarity scores
        """
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            # Get the target embedding
            cursor.execute(
                "SELECT embedding FROM scenario_embeddings WHERE run_id = ?",
                (run_id,)
            )
            row = cursor.fetchone()
            
            if not row:
                conn.close()
                return []
            
            target_embedding = np.array(json.loads(row['embedding']))
            
            # Get all other embeddings
            cursor.execute("""
                SELECT run_id, simulation_name, created_at, embedding,
                       goal, confidence_score, recommendation_summary
                FROM scenario_embeddings
                WHERE run_id != ?
                ORDER BY created_at DESC
            """, (run_id,))
            
            similar = []
            for row in cursor.fetchall():
                other_embedding = np.array(json.loads(row['embedding']))
                similarity = self._cosine_similarity(target_embedding, other_embedding)
                
                if similarity >= min_similarity:
                    similar.append({
                        'run_id': row['run_id'],
                        'simulation_name': row['simulation_name'],
                        'created_at': row['created_at'],
                        'similarity': round(similarity, 3),
                        'goal': row['goal'],
                        'confidence_score': row['confidence_score'],
                        'recommendation_summary': row['recommendation_summary']
                    })
            
            conn.close()
            
            # Sort by similarity and return top_k
            similar.sort(key=lambda x: x['similarity'], reverse=True)
            return similar[:top_k]
            
        except Exception as e:
            logger.error(f"Error finding similar scenarios: {str(e)}")
            return []
    
    def find_similar_to_metrics(
        self,
        metrics: Dict[str, float],
        top_k: int = 5,
        min_similarity: float = 0.7
    ) -> List[Dict[str, Any]]:
        """
        Find scenarios similar to a given set of metrics.
        
        Args:
            metrics: Dictionary of metric values
            top_k: Maximum number of similar scenarios
            min_similarity: Minimum similarity threshold
            
        Returns:
            List of similar scenarios
        """
        try:
            target_embedding = np.array(self._create_embedding(metrics))
            
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT run_id, simulation_name, created_at, embedding,
                       goal, confidence_score, recommendation_summary
                FROM scenario_embeddings
                ORDER BY created_at DESC
            """)
            
            similar = []
            for row in cursor.fetchall():
                other_embedding = np.array(json.loads(row['embedding']))
                similarity = self._cosine_similarity(target_embedding, other_embedding)
                
                if similarity >= min_similarity:
                    similar.append({
                        'run_id': row['run_id'],
                        'simulation_name': row['simulation_name'],
                        'created_at': row['created_at'],
                        'similarity': round(similarity, 3),
                        'goal': row['goal'],
                        'confidence_score': row['confidence_score'],
                        'recommendation_summary': row['recommendation_summary']
                    })
            
            conn.close()
            
            similar.sort(key=lambda x: x['similarity'], reverse=True)
            return similar[:top_k]
            
        except Exception as e:
            logger.error(f"Error finding similar scenarios: {str(e)}")
            return []
    
    def _cosine_similarity(self, a: np.ndarray, b: np.ndarray) -> float:
        """Calculate cosine similarity between two vectors."""
        if a.shape != b.shape:
            return 0.0
        
        dot_product = np.dot(a, b)
        norm_a = np.linalg.norm(a)
        norm_b = np.linalg.norm(b)
        
        if norm_a == 0 or norm_b == 0:
            return 0.0
        
        return float(dot_product / (norm_a * norm_b))
    
    def generate_historical_reference(
        self,
        run_id: str,
        similar_scenarios: Optional[List[Dict[str, Any]]] = None
    ) -> Optional[str]:
        """
        Generate a historical reference statement for similar scenarios.
        
        Args:
            run_id: Current run ID
            similar_scenarios: Pre-computed similar scenarios (optional)
            
        Returns:
            Historical reference statement or None
        """
        if similar_scenarios is None:
            similar_scenarios = self.get_similar_scenarios(run_id, top_k=3)
        
        if not similar_scenarios:
            return None
        
        most_similar = similar_scenarios[0]
        similarity_pct = most_similar['similarity'] * 100
        
        reference = (
            f"This scenario closely resembles a previous analysis "
            f"('{most_similar['simulation_name']}', {most_similar['created_at'][:10]}) "
            f"with {similarity_pct:.0f}% similarity. "
        )
        
        if most_similar.get('recommendation_summary'):
            reference += f"That analysis resulted in: {most_similar['recommendation_summary']}"
        
        if most_similar.get('confidence_score'):
            reference += f" (confidence: {most_similar['confidence_score']:.0f}%)"
        
        return reference
    
    def get_scenario_history(self, limit: int = 20) -> List[Dict[str, Any]]:
        """
        Get recent scenario history.
        
        Args:
            limit: Maximum number of scenarios to return
            
        Returns:
            List of recent scenarios
        """
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT run_id, simulation_name, created_at, goal,
                       confidence_score, recommendation_summary
                FROM scenario_embeddings
                ORDER BY created_at DESC
                LIMIT ?
            """, (limit,))
            
            history = [dict(row) for row in cursor.fetchall()]
            conn.close()
            
            return history
            
        except Exception as e:
            logger.error(f"Error getting scenario history: {str(e)}")
            return []
    
    def delete_scenario_embedding(self, run_id: str) -> bool:
        """
        Delete a scenario embedding.
        
        Args:
            run_id: Run ID to delete
            
        Returns:
            True if deleted successfully
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute(
                "DELETE FROM scenario_embeddings WHERE run_id = ?",
                (run_id,)
            )
            
            conn.commit()
            conn.close()
            
            logger.info(f"Deleted scenario embedding for {run_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error deleting scenario embedding: {str(e)}")
            return False
