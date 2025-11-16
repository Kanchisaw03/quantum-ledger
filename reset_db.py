#!/usr/bin/env python3
"""
Reset the Quantum Ledger database to start fresh with new schema.
Run this after updating the code to apply schema changes.
"""

import os
import sys

def reset_database():
    """Delete old database files to force fresh initialization."""
    db_file = "quantum_ledger.db"
    hdf5_file = "quantum_ledger.h5"
    
    if os.path.exists(db_file):
        os.remove(db_file)
        print(f"✓ Deleted {db_file}")
    
    if os.path.exists(hdf5_file):
        os.remove(hdf5_file)
        print(f"✓ Deleted {hdf5_file}")
    
    print("\n✓ Database reset complete!")
    print("The database will be recreated with the new schema on next run.")

if __name__ == "__main__":
    reset_database()
