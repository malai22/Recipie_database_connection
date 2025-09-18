import sqlite3
import json
from typing import List, Dict, Any

class RecipeQuery:
    """
    Simple query interface for the recipes database.
    """
    
    def __init__(self, db_path: str = "recipes.db"):
        self.db_path = db_path
        self.connection = None
    
    def connect(self):
        """Connect to the SQLite database."""
        self.connection = sqlite3.connect(self.db_path)
        self.connection.row_factory = sqlite3.Row  # Enable column access by name
        print(f"Connected to database: {self.db_path}")
    
    def close(self):
        """Close database connection."""
        if self.connection:
            self.connection.close()
    
    def search_recipes(self, 
                      cuisine: str = None, 
                      min_rating: float = None, 
                      max_time: int = None,
                      keyword: str = None,
                      limit: int = 10) -> List[Dict]:
        """
        Search recipes with various filters.
        
        Args:
            cuisine: Filter by cuisine type
            min_rating: Minimum rating
            max_time: Maximum cooking time
            keyword: Search in title or description
            limit: Maximum number of results
        
        Returns:
            List of recipe dictionaries
        """
        query = """
        SELECT r.*, 
               GROUP_CONCAT(i.ingredient_text, '|') as ingredients,
               GROUP_CONCAT(ins.instruction_text, '|') as instructions
        FROM recipes r
        LEFT JOIN ingredients i ON r.recipe_id = i.recipe_id
        LEFT JOIN instructions ins ON r.recipe_id = ins.recipe_id
        WHERE 1=1
        """
        
        params = []
        
        if cuisine:
            query += " AND r.cuisine LIKE ?"
            params.append(f"%{cuisine}%")
        
        if min_rating:
            query += " AND r.rating >= ?"
            params.append(min_rating)
        
        if max_time:
            query += " AND r.total_time <= ?"
            params.append(max_time)
        
        if keyword:
            query += " AND (r.title LIKE ? OR r.description LIKE ?)"
            params.extend([f"%{keyword}%", f"%{keyword}%"])
        
        query += " GROUP BY r.recipe_id ORDER BY r.rating DESC LIMIT ?"
        params.append(limit)
        
        cursor = self.connection.cursor()
        cursor.execute(query, params)
        rows = cursor.fetchall()
        
        # Convert to list of dictionaries
        recipes = []
        for row in rows:
            recipe = dict(row)
            # Split ingredients and instructions
            recipe['ingredients'] = recipe['ingredients'].split('|') if recipe['ingredients'] else []
            recipe['instructions'] = recipe['instructions'].split('|') if recipe['instructions'] else []
            recipes.append(recipe)
        
        return recipes
    
    def get_recipe_by_id(self, recipe_id: str) -> Dict:
        """Get a specific recipe by ID."""
        query = """
        SELECT r.*, 
               GROUP_CONCAT(i.ingredient_text, '|') as ingredients,
               GROUP_CONCAT(ins.instruction_text, '|') as instructions
        FROM recipes r
        LEFT JOIN ingredients i ON r.recipe_id = i.recipe_id
        LEFT JOIN instructions ins ON r.recipe_id = ins.recipe_id
        WHERE r.recipe_id = ?
        GROUP BY r.recipe_id
        """
        
        cursor = self.connection.cursor()
        cursor.execute(query, (recipe_id,))
        row = cursor.fetchone()
        
        if row:
            recipe = dict(row)
            recipe['ingredients'] = recipe['ingredients'].split('|') if recipe['ingredients'] else []
            recipe['instructions'] = recipe['instructions'].split('|') if recipe['instructions'] else []
            return recipe
        return None
    
    def get_cuisine_stats(self) -> List[Dict]:
        """Get statistics by cuisine."""
        query = """
        SELECT cuisine, 
               COUNT(*) as recipe_count,
               AVG(rating) as avg_rating,
               AVG(total_time) as avg_time
        FROM recipes 
        WHERE cuisine IS NOT NULL
        GROUP BY cuisine 
        ORDER BY recipe_count DESC
        """
        
        cursor = self.connection.cursor()
        cursor.execute(query)
        return [dict(row) for row in cursor.fetchall()]
    
    def get_top_rated_recipes(self, limit: int = 10) -> List[Dict]:
        """Get top rated recipes."""
        return self.search_recipes(min_rating=4.5, limit=limit)
    
    def get_quick_recipes(self, max_time: int = 30) -> List[Dict]:
        """Get quick recipes (under specified minutes)."""
        return self.search_recipes(max_time=max_time, limit=20)

def main():
    """Demonstrate database queries."""
    
    print("Recipe Database Query Interface")
    print("=" * 50)
    
    # Initialize query interface
    query_interface = RecipeQuery()
    
    try:
        # Connect to database
        query_interface.connect()
        
        # Example queries
        print("\n1. Top 5 rated recipes:")
        top_recipes = query_interface.get_top_rated_recipes(7)
        for recipe in top_recipes:
            print(f"  - {recipe['title']} (Rating: {recipe['rating']}, Cuisine: {recipe['cuisine']})")
        
        print("\n2. Quick recipes (under 60 minutes):")
        quick_recipes = query_interface.get_quick_recipes(60)
        for recipe in quick_recipes[:10]:  # Show first 5
            print(f"  - {recipe['title']} ({recipe['total_time']} min)")
        
        print("\n3. Cuisine statistics:")
        cuisine_stats = query_interface.get_cuisine_stats()
        for stat in cuisine_stats[:20]:  # Show top 20 cuisines
            print(f"  - {stat['cuisine']}: {stat['recipe_count']} recipes, avg rating: {stat['avg_rating']:.2f}")
        
        print("\n4. Search for 'bread' recipes:")
        type_recipes = query_interface.search_recipes(keyword="chicken", limit=3)
        for recipe in type_recipes:
            print(f"  - {recipe['title']} (Rating: {recipe['rating']})")
    
    except Exception as e:
        print(f"Error: {e}")
    
    finally:
        query_interface.close()

if __name__ == "__main__":
    main()
