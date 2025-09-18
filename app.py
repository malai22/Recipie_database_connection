from flask import Flask, request, jsonify, redirect, url_for
import sqlite3
from typing import Any, Dict, List, Optional, Tuple

DB_PATH = "recipes.db"

app = Flask(__name__)


def get_db_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _parse_numeric_filter(raw: Optional[str]) -> Optional[Tuple[str, float]]:
    if raw is None:
        return None
    s = str(raw).strip()
    for op in (">=", "<=", ">", "<", "="):
        if s.startswith(op):
            try:
                return op, float(s[len(op):].strip())
            except ValueError:
                return None
    try:
        return ">=", float(s)
    except ValueError:
        return None


def build_filters(params: Dict[str, Any]) -> Tuple[str, list]:
    where = ["1=1"]
    values: List[Any] = []

    cuisine = params.get("cuisine")
    if cuisine:
        where.append("r.cuisine LIKE ?")
        values.append(f"%{cuisine}%")

    min_rating = params.get("min_rating")
    if min_rating is not None:
        where.append("r.rating >= ?")
        values.append(float(min_rating))

    max_time = params.get("max_time")
    cooking_time = params.get("cooking_time")
    # Support both max_time and cooking_time (alias)
    if max_time is None and cooking_time is not None:
        max_time = cooking_time
    if max_time is not None:
        where.append("r.total_time <= ?")
        values.append(int(max_time))

    keyword = params.get("keyword")
    if keyword:
        where.append("(r.title LIKE ? OR r.description LIKE ?)")
        values.extend([f"%{keyword}%", f"%{keyword}%"])

    title = params.get("title")
    if title:
        where.append("r.title LIKE ?")
        values.append(f"%{title}%")

    # Global free-text search across multiple columns, including ingredients/instructions
    q = params.get("q")
    if q:
        where.append(
            "(r.title LIKE ? OR r.description LIKE ? OR r.cuisine LIKE ? OR r.country_state LIKE ? OR \n"
            " EXISTS (SELECT 1 FROM ingredients gi WHERE gi.recipe_id = r.recipe_id AND gi.ingredient_text LIKE ?) OR \n"
            " EXISTS (SELECT 1 FROM instructions gs WHERE gs.recipe_id = r.recipe_id AND gs.instruction_text LIKE ?))"
        )
        values.extend([f"%{q}%", f"%{q}%", f"%{q}%", f"%{q}%", f"%{q}%", f"%{q}%"])

    # Ingredient / instruction contains
    ing_contains = params.get("ingredients_contains")
    if ing_contains:
        where.append("EXISTS (SELECT 1 FROM ingredients gi2 WHERE gi2.recipe_id = r.recipe_id AND gi2.ingredient_text LIKE ?)")
        values.append(f"%{ing_contains}%")

    instr_contains = params.get("instructions_contains")
    if instr_contains:
        where.append("EXISTS (SELECT 1 FROM instructions gs2 WHERE gs2.recipe_id = r.recipe_id AND gs2.instruction_text LIKE ?)")
        values.append(f"%{instr_contains}%")

    country = params.get("country")
    if country:
        where.append("r.country_state = ?")
        values.append(country)

    # Numeric fields with operators
    num_filters = {
        "rating": "r.rating",
        "total_time": "r.total_time",
        "prep_time": "r.prep_time",
        "cook_time": "r.cook_time",
        # nutrition fields (will work even if NULLs)
        "calories": "n.calories",
        "protein_g": "n.protein_g",
        "fat_g": "n.fat_g",
        "carbs_g": "n.carbs_g",
        "fiber_g": "n.fiber_g",
        "sugar_g": "n.sugar_g",
        "sodium_mg": "n.sodium_mg",
    }
    for param_key, col in num_filters.items():
        parsed = _parse_numeric_filter(params.get(param_key))
        if parsed is not None:
            op, num = parsed
            where.append(f"{col} {op} ?")
            values.append(num)

    return " AND ".join(where), values


VALID_SORT_FIELDS = {
    "rating": "r.rating",
    "total_time": "r.total_time",
    "title": "r.title",
    "cuisine": "r.cuisine",
    "created_at": "r.created_at",
    "calories": "n.calories"
}


@app.get("/")
def index():
    # Redirect to a data view with sensible defaults
    return redirect(url_for(
        "list_recipes",
        page=1,
        page_size=10,
        sort_by="rating",
        sort_dir="desc"
    ))


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/recipes")
def list_recipes():
    # Query params
    page = int(request.args.get("page", 1))
    page_size = int(request.args.get("page_size", 10))
    if page_size > 10:
        page_size = 10
    offset = (page - 1) * page_size

    sort_by = request.args.get("sort_by", "rating")
    sort_dir = request.args.get("sort_dir", "desc").lower()
    sort_dir = "DESC" if sort_dir == "desc" else "ASC"
    sort_field = VALID_SORT_FIELDS.get(sort_by, "r.rating")

    where_sql, values = build_filters(request.args)

    # Count total
    count_sql = f"SELECT COUNT(DISTINCT r.recipe_id) as cnt FROM recipes r WHERE {where_sql}"

    # Data query with DISTINCT aggregation via pre-aggregated subqueries to avoid duplicates
    data_sql = f"""
    WITH ing AS (
        SELECT recipe_id, GROUP_CONCAT(ingredient_text, '|') AS ingredients
        FROM (
            SELECT DISTINCT recipe_id, ingredient_text FROM ingredients
        )
        GROUP BY recipe_id
    ), instr AS (
        SELECT recipe_id, GROUP_CONCAT(instruction_text, '|') AS instructions
        FROM (
            SELECT DISTINCT recipe_id, instruction_text FROM instructions
        )
        GROUP BY recipe_id
    )
    SELECT r.recipe_id, r.title, r.cuisine, r.rating, r.total_time, r.prep_time, r.cook_time, r.url, r.description,
           r.continent, r.country_state,
           ing.ingredients,
           instr.instructions,
           n.calories, n.protein_g, n.fat_g, n.carbs_g, n.fiber_g, n.sugar_g, n.sodium_mg
    FROM recipes r
    LEFT JOIN nutrition n ON n.recipe_id = r.recipe_id
    LEFT JOIN ing ON ing.recipe_id = r.recipe_id
    LEFT JOIN instr ON instr.recipe_id = r.recipe_id
    WHERE {where_sql}
    ORDER BY {sort_field} {sort_dir}
    LIMIT ? OFFSET ?
    """

    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute(count_sql, values)
        total = cur.fetchone()[0]

        cur.execute(data_sql, values + [page_size, offset])
        rows = cur.fetchall()

        items = []
        for row in rows:
            # Map to original JSON field names and include nutrients/serves shape
            ingredients = row["ingredients"].split("|") if row["ingredients"] else []
            instructions = row["instructions"].split("|") if row["instructions"] else []

            def fmt(val, suffix=None):
                if val is None:
                    return None
                return f"{val}{suffix}" if suffix else val

            nutrients = {
                "calories": fmt(row["calories"], " kcal"),
                "carbohydrateContent": fmt(row["carbs_g"], " g"),
                "cholesterolContent": None,
                "fiberContent": fmt(row["fiber_g"], " g"),
                "proteinContent": fmt(row["protein_g"], " g"),
                "saturatedFatContent": None,
                "sodiumContent": fmt(row["sodium_mg"], " mg"),
                "sugarContent": fmt(row["sugar_g"], " g"),
                "fatContent": fmt(row["fat_g"], " g"),
                "unsaturatedFatContent": None,
            }

            mapped = {
                "Contient": row["continent"],
                "Country_State": row["country_state"],
                "cuisine": row["cuisine"],
                "title": row["title"],
                "URL": row["url"],
                "rating": row["rating"],
                "total_time": row["total_time"],
                "prep_time": row["prep_time"],
                "cook_time": row["cook_time"],
                "description": row["description"],
                "ingredients": ingredients,
                "instructions": instructions,
                "nutrients": nutrients,
                "serves": None,
            }
            # Include id for reference
            items.append({"recipe_id": row["recipe_id"], **mapped})

        # Optional output shape to match US_recipes_cleaned.json
        out_format = request.args.get("format")
        if out_format == "file":
            # Return an object with numeric string keys: {"0": {...}, "1": {...}}
            return jsonify({str(i): item for i, item in enumerate(items)})

        return jsonify({
            "page": page,
            "page_size": page_size,
            "total": total,
            "pages": (total + page_size - 1) // page_size,
            "items": items
        })
    finally:
        conn.close()


@app.get("/recipes/<recipe_id>")
def get_recipe(recipe_id: str):
    sql = """
    WITH ing AS (
        SELECT recipe_id, GROUP_CONCAT(ingredient_text, '|') AS ingredients
        FROM (
            SELECT DISTINCT recipe_id, ingredient_text FROM ingredients
        )
        GROUP BY recipe_id
    ), instr AS (
        SELECT recipe_id, GROUP_CONCAT(instruction_text, '|') AS instructions
        FROM (
            SELECT DISTINCT recipe_id, instruction_text FROM instructions
        )
        GROUP BY recipe_id
    )
    SELECT r.recipe_id, r.title, r.cuisine, r.rating, r.total_time, r.prep_time, r.cook_time, r.url, r.description,
           r.continent, r.country_state,
           ing.ingredients,
           instr.instructions,
           n.calories, n.protein_g, n.fat_g, n.carbs_g, n.fiber_g, n.sugar_g, n.sodium_mg
    FROM recipes r
    LEFT JOIN nutrition n ON n.recipe_id = r.recipe_id
    LEFT JOIN ing ON ing.recipe_id = r.recipe_id
    LEFT JOIN instr ON instr.recipe_id = r.recipe_id
    WHERE r.recipe_id = ?
    """
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute(sql, (recipe_id,))
        row = cur.fetchone()
        if not row:
            return jsonify({"error": "not_found"}), 404
        ingredients = row["ingredients"].split("|") if row["ingredients"] else []
        instructions = row["instructions"].split("|") if row["instructions"] else []

        def fmt(val, suffix=None):
            if val is None:
                return None
            return f"{val}{suffix}" if suffix else val

        nutrients = {
            "calories": fmt(row["calories"], " kcal"),
            "carbohydrateContent": fmt(row["carbs_g"], " g"),
            "cholesterolContent": None,
            "fiberContent": fmt(row["fiber_g"], " g"),
            "proteinContent": fmt(row["protein_g"], " g"),
            "saturatedFatContent": None,
            "sodiumContent": fmt(row["sodium_mg"], " mg"),
            "sugarContent": fmt(row["sugar_g"], " g"),
            "fatContent": fmt(row["fat_g"], " g"),
            "unsaturatedFatContent": None,
        }

        mapped = {
            "recipe_id": row["recipe_id"],
            "Contient": row["continent"],
            "Country_State": row["country_state"],
            "cuisine": row["cuisine"],
            "title": row["title"],
            "URL": row["url"],
            "rating": row["rating"],
            "total_time": row["total_time"],
            "prep_time": row["prep_time"],
            "cook_time": row["cook_time"],
            "description": row["description"],
            "ingredients": ingredients,
            "instructions": instructions,
            "nutrients": nutrients,
            "serves": None,
        }
        return jsonify(mapped)
    finally:
        conn.close()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)


