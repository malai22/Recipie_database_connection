import json
import sqlite3
from typing import Dict, List, Any, Optional
import os
from datetime import datetime

# Optional imports for MySQL and PostgreSQL
try:
    import mysql.connector
    MYSQL_AVAILABLE = True
except ImportError:
    MYSQL_AVAILABLE = False

try:
    import psycopg2
    POSTGRESQL_AVAILABLE = True
except ImportError:
    POSTGRESQL_AVAILABLE = False

class DatabaseConnector:
    """
    A flexible database connector that supports SQLite, MySQL, and PostgreSQL.
    Automatically creates tables and inserts recipe data.
    """
    
    def __init__(self, db_type: str = "sqlite", **kwargs):
        """
        Initialize database connector.
        
        Args:
            db_type: Database type ("sqlite", "mysql", "postgresql")
            **kwargs: Database connection parameters
        """
        self.db_type = db_type.lower()
        self.connection = None
        self.cursor = None
        self.connection_params = kwargs
        
    def connect(self):
        """Establish database connection based on type."""
        try:
            if self.db_type == "sqlite":
                db_path = self.connection_params.get('database', 'recipes.db')
                self.connection = sqlite3.connect(db_path)
                self.cursor = self.connection.cursor()
                print(f"Connected to SQLite database: {db_path}")
                
            elif self.db_type == "mysql":
                if not MYSQL_AVAILABLE:
                    raise ImportError("MySQL connector not available. Install with: pip install mysql-connector-python")
                self.connection = mysql.connector.connect(
                    host=self.connection_params.get('host', 'localhost'),
                    user=self.connection_params.get('user', 'root'),
                    password=self.connection_params.get('password', ''),
                    database=self.connection_params.get('database', 'recipes_db'),
                    port=self.connection_params.get('port', 3306)
                )
                self.cursor = self.connection.cursor()
                print(f"Connected to MySQL database: {self.connection_params.get('database')}")
                
            elif self.db_type == "postgresql":
                if not POSTGRESQL_AVAILABLE:
                    raise ImportError("PostgreSQL connector not available. Install with: pip install psycopg2-binary")
                self.connection = psycopg2.connect(
                    host=self.connection_params.get('host', 'localhost'),
                    user=self.connection_params.get('user', 'postgres'),
                    password=self.connection_params.get('password', ''),
                    database=self.connection_params.get('database', 'recipes_db'),
                    port=self.connection_params.get('port', 5432)
                )
                self.cursor = self.connection.cursor()
                print(f"Connected to PostgreSQL database: {self.connection_params.get('database')}")
                
            else:
                raise ValueError(f"Unsupported database type: {self.db_type}")
                
        except Exception as e:
            print(f"Database connection failed: {e}")
            raise
    
    def create_tables(self):
        """Create database tables for recipes data."""
        
        # Main recipes table
        recipes_table = """
        CREATE TABLE IF NOT EXISTS recipes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            recipe_id VARCHAR(50) UNIQUE,
            continent VARCHAR(100),
            country_state VARCHAR(50),
            cuisine VARCHAR(100),
            title VARCHAR(500),
            url TEXT,
            rating DECIMAL(3,1),
            total_time INTEGER,
            prep_time INTEGER,
            cook_time INTEGER,
            description TEXT,
            serves TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
        
        # Ingredients table
        ingredients_table = """
        CREATE TABLE IF NOT EXISTS ingredients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            recipe_id VARCHAR(50),
            ingredient_text TEXT,
            FOREIGN KEY (recipe_id) REFERENCES recipes(recipe_id)
        )
        """
        
        # Instructions table
        instructions_table = """
        CREATE TABLE IF NOT EXISTS instructions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            recipe_id VARCHAR(50),
            step_number INTEGER,
            instruction_text TEXT,
            FOREIGN KEY (recipe_id) REFERENCES recipes(recipe_id)
        )
        """

        # Nutrition table (nullable values since dataset may not include these)
        nutrition_table = """
        CREATE TABLE IF NOT EXISTS nutrition (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            recipe_id VARCHAR(50) UNIQUE,
            calories REAL,
            protein_g REAL,
            fat_g REAL,
            carbs_g REAL,
            fiber_g REAL,
            sugar_g REAL,
            sodium_mg REAL,
            FOREIGN KEY (recipe_id) REFERENCES recipes(recipe_id)
        )
        """
        
        try:
            # Execute table creation
            if self.db_type == "sqlite":
                self.cursor.execute(recipes_table)
                self.cursor.execute(ingredients_table)
                self.cursor.execute(instructions_table)
                self.cursor.execute(nutrition_table)
            else:
                # For MySQL and PostgreSQL, adjust the syntax
                recipes_table = recipes_table.replace("AUTOINCREMENT", "AUTO_INCREMENT" if self.db_type == "mysql" else "SERIAL")
                ingredients_table = ingredients_table.replace("AUTOINCREMENT", "AUTO_INCREMENT" if self.db_type == "mysql" else "SERIAL")
                instructions_table = instructions_table.replace("AUTOINCREMENT", "AUTO_INCREMENT" if self.db_type == "mysql" else "SERIAL")
                nutrition_table = nutrition_table.replace("AUTOINCREMENT", "AUTO_INCREMENT" if self.db_type == "mysql" else "SERIAL")
                
                self.cursor.execute(recipes_table)
                self.cursor.execute(ingredients_table)
                self.cursor.execute(instructions_table)
                self.cursor.execute(nutrition_table)
            
            # Ensure a nutrition row exists for each recipe (NULL values by default)
            self.cursor.execute(
                """
                INSERT OR IGNORE INTO nutrition (recipe_id)
                SELECT recipe_id FROM recipes
                """
            )

            # Try to add 'serves' if the table already existed without it
            try:
                self.cursor.execute("ALTER TABLE recipes ADD COLUMN serves TEXT")
            except Exception:
                pass

            self.connection.commit()
            print("Database tables created successfully")
            
        except Exception as e:
            print(f"Error creating tables: {e}")
            raise
    
    def insert_recipe_data(self, json_file_path: str):
        """Insert recipe data from JSON file into database."""
        
        try:
            # Load JSON data
            with open(json_file_path, 'r', encoding='utf-8') as file:
                data = json.load(file)
            
            print(f"Loaded {len(data)} recipes from JSON file")
            
            # Prepare insert statements
            recipe_insert = """
            INSERT OR REPLACE INTO recipes 
            (recipe_id, continent, country_state, cuisine, title, url, rating, 
             total_time, prep_time, cook_time, description, serves)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            
            ingredient_insert = """
            INSERT INTO ingredients (recipe_id, ingredient_text)
            VALUES (?, ?)
            """
            
            instruction_insert = """
            INSERT INTO instructions (recipe_id, step_number, instruction_text)
            VALUES (?, ?, ?)
            """
            
            # Process each recipe
            for recipe_id, recipe_data in data.items():
                try:
                    # Insert main recipe data
                    nutrients = recipe_data.get('nutrients') or {}
                    serves = recipe_data.get('serves')

                    self.cursor.execute(recipe_insert, (
                        recipe_id,
                        recipe_data.get('Contient'),
                        recipe_data.get('Country_State'),
                        recipe_data.get('cuisine'),
                        recipe_data.get('title'),
                        recipe_data.get('URL'),
                        recipe_data.get('rating'),
                        recipe_data.get('total_time'),
                        recipe_data.get('prep_time'),
                        recipe_data.get('cook_time'),
                        recipe_data.get('description'),
                        serves
                    ))
                    
                    # Insert ingredients
                    ingredients = recipe_data.get('ingredients', [])
                    for ingredient in ingredients:
                        if ingredient:  # Skip empty ingredients
                            self.cursor.execute(ingredient_insert, (recipe_id, ingredient))
                    
                    # Insert instructions
                    instructions = recipe_data.get('instructions', [])
                    for step_num, instruction in enumerate(instructions, 1):
                        if instruction:  # Skip empty instructions
                            self.cursor.execute(instruction_insert, (recipe_id, step_num, instruction))

                    # Upsert nutrition from nested nutrients block if present
                    # Expecting keys similar to: calories, carbohydrateContent, proteinContent, fatContent, fiberContent, sugarContent, sodiumContent
                    def parse_amount(value, unit_suffix):
                        if not value:
                            return None
                        try:
                            s = str(value).strip()
                            if unit_suffix and s.endswith(unit_suffix):
                                s = s[:-len(unit_suffix)].strip()
                            return float(s.split()[0]) if ' ' in s else float(s)
                        except Exception:
                            return None

                    cal = parse_amount(nutrients.get('calories'), 'kcal')
                    carbs = parse_amount(nutrients.get('carbohydrateContent'), 'g')
                    protein = parse_amount(nutrients.get('proteinContent'), 'g')
                    fat = parse_amount(nutrients.get('fatContent'), 'g')
                    fiber = parse_amount(nutrients.get('fiberContent'), 'g')
                    sugar = parse_amount(nutrients.get('sugarContent'), 'g')
                    sodium = parse_amount(nutrients.get('sodiumContent'), 'mg')

                    # Ensure row exists
                    self.cursor.execute("INSERT OR IGNORE INTO nutrition (recipe_id) VALUES (?)", (recipe_id,))
                    # Update values
                    self.cursor.execute(
                        """
                        UPDATE nutrition SET 
                            calories = COALESCE(?, calories),
                            protein_g = COALESCE(?, protein_g),
                            fat_g = COALESCE(?, fat_g),
                            carbs_g = COALESCE(?, carbs_g),
                            fiber_g = COALESCE(?, fiber_g),
                            sugar_g = COALESCE(?, sugar_g),
                            sodium_mg = COALESCE(?, sodium_mg)
                        WHERE recipe_id = ?
                        """,
                        (cal, protein, fat, carbs, fiber, sugar, sodium, recipe_id)
                    )
                    
                except Exception as e:
                    print(f"Error inserting recipe {recipe_id}: {e}")
                    continue
            
            self.connection.commit()
            print("Recipe data inserted successfully")
            
        except Exception as e:
            print(f"Error processing JSON file: {e}")
            raise
    
    def get_recipe_stats(self):
        """Get statistics about the inserted data."""
        try:
            # Count recipes
            self.cursor.execute("SELECT COUNT(*) FROM recipes")
            recipe_count = self.cursor.fetchone()[0]
            
            # Count ingredients
            self.cursor.execute("SELECT COUNT(*) FROM ingredients")
            ingredient_count = self.cursor.fetchone()[0]
            
            # Count instructions
            self.cursor.execute("SELECT COUNT(*) FROM instructions")
            instruction_count = self.cursor.fetchone()[0]
            
            # Average rating
            self.cursor.execute("SELECT AVG(rating) FROM recipes WHERE rating IS NOT NULL")
            avg_rating = self.cursor.fetchone()[0]
            
            print(f"\nDatabase Statistics:")
            print(f"Total Recipes: {recipe_count}")
            print(f"Total Ingredients: {ingredient_count}")
            print(f"Total Instructions: {instruction_count}")
            print(f"Average Rating: {avg_rating:.2f}" if avg_rating else "Average Rating: N/A")
            
        except Exception as e:
            print(f"Error getting statistics: {e}")
    
    def close(self):
        """Close database connection."""
        if self.cursor:
            self.cursor.close()
        if self.connection:
            self.connection.close()
        print("Database connection closed")

def main():
    """Main function to demonstrate database operations."""
    
    print("Recipe Database Connector")
    print("=" * 50)
    
    # Configuration - Choose your database type
    db_configs = {
        "sqlite": {
            "db_type": "sqlite",
            "database": "recipes.db"
        },
        "mysql": {
            "db_type": "mysql",
            "host": "localhost",
            "user": "root",
            "password": "your_password",
            "database": "recipes_db"
        },
        "postgresql": {
            "db_type": "postgresql",
            "host": "localhost",
            "user": "postgres",
            "password": "your_password",
            "database": "recipes_db"
        }
    }
    
    # Use SQLite by default (no additional setup required)
    config = db_configs["sqlite"]
    
    # Initialize database connector
    db = DatabaseConnector(**config)
    
    try:
        # Connect to database
        db.connect()
        
        # Create tables
        db.create_tables()
        
        # Insert data from JSON file
        json_file = "US_recipes_cleaned.json"
        if os.path.exists(json_file):
            db.insert_recipe_data(json_file)
            db.get_recipe_stats()
        else:
            print(f"JSON file not found: {json_file}")
            print("Please run parse.py first to create the cleaned JSON file")
    
    except Exception as e:
        print(f"Error: {e}")
    
    finally:
        # Close connection
        db.close()

if __name__ == "__main__":
    main()
