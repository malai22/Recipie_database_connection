#!/usr/bin/env python3
"""
Clear all generated files and database.
This script will remove all processed files and reset the system.
"""

import os
import sys
import sqlite3
from pathlib import Path

def clear_database():
    """Remove the SQLite database file."""
    db_files = ["recipes.db", "recipes.db-journal", "recipes.db-wal", "recipes.db-shm"]
    
    for db_file in db_files:
        if os.path.exists(db_file):
            try:
                os.remove(db_file)
                print(f"✓ Removed database file: {db_file}")
            except Exception as e:
                print(f"✗ Error removing {db_file}: {e}")
        else:
            print(f"- Database file {db_file} not found")

def clear_json_files():
    """Remove generated JSON files."""
    json_files = [
        "US_recipes_cleaned.json",
        "US_recipes_processed.json",
        "recipes_cleaned.json"
    ]
    
    for json_file in json_files:
        if os.path.exists(json_file):
            try:
                os.remove(json_file)
                print(f"✓ Removed JSON file: {json_file}")
            except Exception as e:
                print(f"✗ Error removing {json_file}: {e}")
        else:
            print(f"- JSON file {json_file} not found")

def clear_log_files():
    """Remove log files."""
    log_files = [
        "parse.log",
        "database.log",
        "setup.log"
    ]
    
    for log_file in log_files:
        if os.path.exists(log_file):
            try:
                os.remove(log_file)
                print(f"✓ Removed log file: {log_file}")
            except Exception as e:
                print(f"✗ Error removing {log_file}: {e}")
        else:
            print(f"- Log file {log_file} not found")

def clear_temp_files():
    """Remove temporary files."""
    temp_patterns = [
        "*.tmp",
        "*.temp",
        "__pycache__",
        "*.pyc",
        "*.pyo"
    ]
    
    for pattern in temp_patterns:
        if pattern == "__pycache__":
            # Remove __pycache__ directories
            for root, dirs, files in os.walk("."):
                if "__pycache__" in dirs:
                    import shutil
                    cache_dir = os.path.join(root, "__pycache__")
                    try:
                        shutil.rmtree(cache_dir)
                        print(f"✓ Removed cache directory: {cache_dir}")
                    except Exception as e:
                        print(f"✗ Error removing {cache_dir}: {e}")
        else:
            # Remove files matching pattern
            import glob
            for file_path in glob.glob(pattern):
                try:
                    os.remove(file_path)
                    print(f"✓ Removed temp file: {file_path}")
                except Exception as e:
                    print(f"✗ Error removing {file_path}: {e}")

def show_remaining_files():
    """Show what files remain after cleanup."""
    print("\n" + "=" * 50)
    print("REMAINING FILES:")
    print("=" * 50)
    
    # List all files in current directory
    current_dir = Path(".")
    files = list(current_dir.iterdir())
    
    if not files:
        print("No files found in directory")
        return
    
    for file_path in sorted(files):
        if file_path.is_file():
            size = file_path.stat().st_size
            print(f"  {file_path.name} ({size:,} bytes)")
        elif file_path.is_dir():
            print(f"  {file_path.name}/ (directory)")

def main():
    """Main cleanup function."""
    
    print("CLEARING ALL GENERATED FILES AND DATABASE")
    print("=" * 60)
    print("This will remove:")
    print("- SQLite database files")
    print("- Generated JSON files")
    print("- Log files")
    print("- Temporary files")
    print("- Python cache files")
    print("\nStarting cleanup...")
    
    # Clear different types of files
    print("\n1. Clearing database files...")
    clear_database()
    
    print("\n2. Clearing generated JSON files...")
    clear_json_files()
    
    print("\n3. Clearing log files...")
    clear_log_files()
    
    print("\n4. Clearing temporary files...")
    clear_temp_files()
    
    # Show what remains
    show_remaining_files()
    
    print("\n" + "=" * 60)
    print("CLEANUP COMPLETED!")
    print("=" * 60)
    print("All generated files have been removed.")
    print("Your original files remain:")
    print("- US_recipes_null.json (original data)")
    print("- parse.py (JSON parser)")
    print("- database_connector.py (database connector)")
    print("- query_recipes.py (query interface)")
    print("- setup_database.py (setup script)")
    print("- requirements.txt (dependencies)")
    print("- clear_all.py (this cleanup script)")
    
    print("\nTo start fresh, run:")
    print("  python setup_database.py")

if __name__ == "__main__":
    main()
