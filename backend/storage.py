"""
Quantum Ledger v2 - Storage Manager
Handles persistence of simulation data using SQLite and HDF5.
SQLite for metadata, HDF5 for large time-series arrays.
"""

import sqlite3
import h5py
import json
import os
from datetime import datetime
from typing import Dict, List, Optional, Any
import numpy as np
import logging

logger = logging.getLogger(__name__)


class StorageManager:
    """
    Manages persistent storage of simulations using SQLite and HDF5.
    
    - SQLite: Stores metadata, configuration, statistics, summaries
    - HDF5: Stores large time-series path data
    """
    
    def __init__(self, db_path: str = "quantum_ledger.db", hdf5_path: str = "quantum_ledger.h5"):
        """
        Initialize storage manager.
        
        Args:
            db_path: Path to SQLite database file
            hdf5_path: Path to HDF5 data file
        """
        self.db_path = db_path
        self.hdf5_path = hdf5_path
        self._initialize_db()
        self._initialize_hdf5()
    
    def _initialize_db(self):
        """Initialize SQLite database with required tables."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Simulations table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS simulations (
                run_id TEXT PRIMARY KEY,
                simulation_name TEXT NOT NULL,
                created_at TEXT NOT NULL,
                config TEXT NOT NULL,
                status TEXT DEFAULT 'completed',
                mean_return REAL,
                std_return REAL,
                min_return REAL,
                max_return REAL,
                percentile_5 REAL,
                percentile_95 REAL,
                var_95 REAL,
                cvar_95 REAL
            )
        """)
        
        # Add missing columns to existing table (migration)
        try:
            cursor.execute("ALTER TABLE simulations ADD COLUMN min_return REAL")
            logger.info("Added min_return column to simulations table")
        except sqlite3.OperationalError:
            pass  # Column already exists
        
        try:
            cursor.execute("ALTER TABLE simulations ADD COLUMN max_return REAL")
            logger.info("Added max_return column to simulations table")
        except sqlite3.OperationalError:
            pass  # Column already exists
        
        conn.commit()
        
        # Summaries table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS summaries (
                run_id TEXT PRIMARY KEY,
                summary_text TEXT NOT NULL,
                generated_at TEXT NOT NULL,
                model_name TEXT,
                FOREIGN KEY (run_id) REFERENCES simulations(run_id)
            )
        """)
        
        # Statistics table (per-asset)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS asset_statistics (
                run_id TEXT,
                asset_name TEXT,
                mean_return REAL,
                std_return REAL,
                percentile_5 REAL,
                percentile_95 REAL,
                PRIMARY KEY (run_id, asset_name),
                FOREIGN KEY (run_id) REFERENCES simulations(run_id)
            )
        """)
        
        conn.commit()
        conn.close()
        logger.info(f"SQLite database initialized: {self.db_path}")
    
    def _initialize_hdf5(self):
        """Initialize HDF5 file for time-series storage."""
        if not os.path.exists(self.hdf5_path):
            with h5py.File(self.hdf5_path, 'w') as f:
                f.create_group('simulations')
            logger.info(f"HDF5 file initialized: {self.hdf5_path}")
    
    def save_simulation(
        self,
        simulation_name: str,
        config: Dict[str, Any],
        results: Dict[str, Any]
    ) -> str:
        """
        Save a completed simulation to storage.
        
        Args:
            simulation_name: Name of the simulation
            config: Simulation configuration
            results: Simulation results (from SimulationEngine)
            
        Returns:
            run_id of the saved simulation
        """
        # Generate run_id
        run_id = f"{simulation_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        # Extract statistics
        stats = results.get("statistics", {})
        
        # Save to SQLite
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO simulations (
                run_id, simulation_name, created_at, config,
                mean_return, std_return, min_return, max_return,
                percentile_5, percentile_95, var_95, cvar_95
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            run_id,
            simulation_name,
            datetime.now().isoformat(),
            json.dumps(config),
            stats.get("mean_return"),
            stats.get("std_return"),
            stats.get("min_return"),
            stats.get("max_return"),
            stats.get("percentile_5"),
            stats.get("percentile_95"),
            stats.get("var_95"),
            stats.get("cvar_95")
        ))
        
        # Save per-asset statistics
        asset_names = results.get("asset_names", [])
        for asset in asset_names:
            cursor.execute("""
                INSERT INTO asset_statistics (
                    run_id, asset_name, mean_return, std_return,
                    percentile_5, percentile_95
                ) VALUES (?, ?, ?, ?, ?, ?)
            """, (
                run_id,
                asset,
                stats.get(f"{asset}_mean"),
                stats.get(f"{asset}_std"),
                stats.get(f"{asset}_percentile_5"),
                stats.get(f"{asset}_percentile_95")
            ))
        
        conn.commit()
        conn.close()
        
        # Save paths to HDF5
        paths = results.get("paths")
        if paths is not None:
            with h5py.File(self.hdf5_path, 'a') as f:
                group = f['simulations'].create_group(run_id)
                group.create_dataset('paths', data=paths, compression='gzip')
                group.attrs['num_paths'] = results.get("num_paths")
                group.attrs['time_horizon'] = results.get("time_horizon")
                group.attrs['asset_names'] = json.dumps(asset_names)
                group.attrs['timestamps'] = json.dumps(results.get("timestamps", []))
        
        logger.info(f"Simulation saved: {run_id}")
        return run_id
    
    def get_simulation(self, run_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve a simulation's metadata and statistics.
        
        Args:
            run_id: Unique simulation run identifier
            
        Returns:
            Dictionary with simulation data or None if not found
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM simulations WHERE run_id = ?", (run_id,))
        row = cursor.fetchone()
        
        if not row:
            conn.close()
            return None
        
        result = dict(row)
        result['config'] = json.loads(result['config'])
        
        # Get asset statistics
        cursor.execute("""
            SELECT asset_name, mean_return, std_return, percentile_5, percentile_95
            FROM asset_statistics WHERE run_id = ?
        """, (run_id,))
        
        result['asset_statistics'] = {
            row['asset_name']: {
                'mean_return': row['mean_return'],
                'std_return': row['std_return'],
                'percentile_5': row['percentile_5'],
                'percentile_95': row['percentile_95']
            }
            for row in cursor.fetchall()
        }
        
        conn.close()
        return result
    
    def list_simulations(self, limit: int = 50) -> List[Dict[str, Any]]:
        """
        List all simulations (most recent first).
        
        Args:
            limit: Maximum number of results
            
        Returns:
            List of simulation metadata
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT run_id, simulation_name, created_at, mean_return, std_return
            FROM simulations
            ORDER BY created_at DESC
            LIMIT ?
        """, (limit,))
        
        simulations = [dict(row) for row in cursor.fetchall()]
        conn.close()
        
        return simulations
    
    def get_timeseries(self, run_id: str) -> Optional[np.ndarray]:
        """
        Retrieve full time-series paths from HDF5.
        
        Args:
            run_id: Unique simulation run identifier
            
        Returns:
            NumPy array of paths or None if not found
        """
        try:
            with h5py.File(self.hdf5_path, 'r') as f:
                if f'simulations/{run_id}/paths' not in f:
                    return None
                return f[f'simulations/{run_id}/paths'][:]
        except Exception as e:
            logger.error(f"Error retrieving time-series: {str(e)}")
            return None
    
    def save_summary(self, run_id: str, summary_text: str, model_name: str = "huggingface"):
        """
        Save a generated summary to the database.
        
        Args:
            run_id: Unique simulation run identifier
            summary_text: Summary text
            model_name: Name of the model used
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT OR REPLACE INTO summaries (run_id, summary_text, generated_at, model_name)
            VALUES (?, ?, ?, ?)
        """, (run_id, summary_text, datetime.now().isoformat(), model_name))
        
        conn.commit()
        conn.close()
        logger.info(f"Summary saved for {run_id}")
    
    def get_summary(self, run_id: str) -> Optional[str]:
        """
        Retrieve a previously generated summary.
        
        Args:
            run_id: Unique simulation run identifier
            
        Returns:
            Summary text or None if not found
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT summary_text FROM summaries WHERE run_id = ?", (run_id,))
        row = cursor.fetchone()
        conn.close()
        
        return row[0] if row else None
    
    def export_csv(self, run_id: str) -> Optional[str]:
        """
        Export simulation results as CSV.
        
        Args:
            run_id: Unique simulation run identifier
            
        Returns:
            CSV string or None if not found
        """
        result = self.get_simulation(run_id)
        if not result:
            return None
        
        # Build CSV header and data
        lines = []
        lines.append("Metric,Value")
        
        for key, value in result.items():
            if key not in ['config', 'asset_statistics'] and value is not None:
                lines.append(f"{key},{value}")
        
        # Add asset statistics
        for asset, stats in result.get('asset_statistics', {}).items():
            for stat_name, stat_value in stats.items():
                lines.append(f"{asset}_{stat_name},{stat_value}")
        
        return "\n".join(lines)
    
    def delete_simulation(self, run_id: str) -> bool:
        """
        Delete a simulation from storage.
        
        Args:
            run_id: Unique simulation run identifier
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Delete from SQLite
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("DELETE FROM simulations WHERE run_id = ?", (run_id,))
            cursor.execute("DELETE FROM asset_statistics WHERE run_id = ?", (run_id,))
            cursor.execute("DELETE FROM summaries WHERE run_id = ?", (run_id,))
            conn.commit()
            conn.close()
            
            # Delete from HDF5
            with h5py.File(self.hdf5_path, 'a') as f:
                if f'simulations/{run_id}' in f:
                    del f[f'simulations/{run_id}']
            
            logger.info(f"Simulation deleted: {run_id}")
            return True
        except Exception as e:
            logger.error(f"Error deleting simulation: {str(e)}")
            return False
    
    def get_storage_stats(self) -> Dict[str, Any]:
        """
        Get storage statistics.
        
        Returns:
            Dictionary with storage info
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM simulations")
        num_simulations = cursor.fetchone()[0]
        
        conn.close()
        
        db_size = os.path.getsize(self.db_path) / (1024 ** 2) if os.path.exists(self.db_path) else 0
        hdf5_size = os.path.getsize(self.hdf5_path) / (1024 ** 2) if os.path.exists(self.hdf5_path) else 0
        
        return {
            "num_simulations": num_simulations,
            "db_size_mb": db_size,
            "hdf5_size_mb": hdf5_size,
            "total_size_mb": db_size + hdf5_size
        }
