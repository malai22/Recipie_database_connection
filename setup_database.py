#!/usr/bin/env python3
"""
Complete setup script for the recipe database system.
This script handles the entire pipeline from JSON parsing to database setup.
"""

import os
import sys
import json
from parse import parse_json_with_nan_conversion
from database_connector import DatabaseConnector
from query_recipes import RecipeQuery

def setup_complete_pipeline():
    """
    Complete setup pipeline:
    1. Parse JSON and convert NaN to NULL
    2. Create database and tables
    3. Insert data into database
    4. Verify setup with sample queries
    """
    
    print("Recipe Database Setup Pipeline")
    print("=" * 60)
    
    # Step 1: Parse JSON file
    print("\nStep 1: Parsing JSON file and converting NaN to NULL...")
    input_file = "US_recipes_null.json"
    output_file = "US_recipes_cleaned.json"
    
    if not os.path.exists(input_file):
        print(f"Error: Input file {input_file} not found!")
        return False
    
    # Parse and clean the JSON
    cleaned_data = parse_json_with_nan_conversion(input_file, output_file)
    if cleaned_data is None:
        print("Failed to parse JSON file!")
        return False
    
    print(f"✓ JSON parsing completed. Cleaned file: {output_file}")
    
    # Step 2: Setup database
    print("\nStep 2: Setting up database...")
    
    # Use SQLite for simplicity (no additional setup required)
    db_config = {
        "db_type": "sqlite",
        "database": "recipes.db"
    }
    
    db = DatabaseConnector(**db_config)
    
    try:
        # Connect and create tables
        db.connect()
        db.create_tables()
        print("✓ Database tables created successfully")
        
        # Insert data
        print("\nStep 3: Inserting data into database...")
        db.insert_recipe_data(output_file)
        print("✓ Data insertion completed")
        
        # Get statistics
        db.get_recipe_stats()
        
    except Exception as e:
        print(f"Database setup failed: {e}")
        return False
    
    finally:
        db.close()
    
    # Step 4: Test queries
    print("\nStep 4: Testing database queries...")
    
    query_interface = RecipeQuery("recipes.db")
    
    try:
        query_interface.connect()
        
        # Test basic queries
        print("\nTesting queries:")
        
        # Count total recipes
        recipes = query_interface.search_recipes(limit=1)
        if recipes:
            print(f"✓ Database contains recipes (sample: {recipes[0]['title']})")
        
        # Test cuisine search
        cuisine_stats = query_interface.get_cuisine_stats()
        if cuisine_stats:
            print(f"✓ Found {len(cuisine_stats)} different cuisines")
            print(f"  Top cuisine: {cuisine_stats[0]['cuisine']} ({cuisine_stats[0]['recipe_count']} recipes)")
        
        # Test rating search
        top_recipes = query_interface.get_top_rated_recipes(3)
        if top_recipes:
            print(f"✓ Top rated recipe: {top_recipes[0]['title']} (Rating: {top_recipes[0]['rating']})")
        
        print("\n✓ All tests passed! Database setup is complete.")
        
    except Exception as e:
        print(f"Query testing failed: {e}")
        return False
    
    finally:
        query_interface.close()
    
    return True

def show_usage_examples():
    """Show usage examples for the database system."""
    
    print("\n" + "=" * 60)
    print("USAGE EXAMPLES")
    print("=" * 60)
    
    print("""
1. Basic Database Operations:
   python database_connector.py

2. Query the Database:
   python query_recipes.py

3. Search for specific recipes:
   from query_recipes import RecipeQuery
   q = RecipeQuery()
   q.connect()
   
   # Search by cuisine
   italian_recipes = q.search_recipes(cuisine="Italian", limit=5)
   
   # Search by rating
   top_recipes = q.search_recipes(min_rating=4.5, limit=10)
   
   # Search by time
   quick_recipes = q.search_recipes(max_time=30, limit=10)
   
   # Search by keyword
   chicken_recipes = q.search_recipes(keyword="chicken", limit=5)

4. Get specific recipe:
   recipe = q.get_recipe_by_id("123")
   
5. Get statistics:
   stats = q.get_cuisine_stats()
   q.close()
""")

def main():
    """Main setup function."""
    
    print("Recipe Database System Setup")
    print("This script will:")
    print("1. Parse your JSON file and convert NaN to NULL")
    print("2. Create a SQLite database with proper schema")
    print("3. Insert all recipe data into the database")
    print("4. Test the database with sample queries")
    print("\nStarting setup...")
    
    # Run the complete pipeline
    success = setup_complete_pipeline()
    
    if success:
        print("\n" + "=" * 60)
        print("SETUP COMPLETED SUCCESSFULLY!")
        print("=" * 60)
        print("Your recipe database is ready to use!")
        print("\nFiles created:")
        print("- US_recipes_cleaned.json (cleaned JSON data)")
        print("- recipes.db (SQLite database)")
        print("\nScripts available:")
        print("- parse.py (JSON parsing)")
        print("- database_connector.py (Database operations)")
        print("- query_recipes.py (Query interface)")
        print("- setup_database.py (This setup script)")
        
        show_usage_examples()
        
    else:
        print("\n" + "=" * 60)
        print("SETUP FAILED!")
        print("=" * 60)
        print("Please check the error messages above and try again.")
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
