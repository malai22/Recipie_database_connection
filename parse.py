import json
import re
import sys
from typing import Any, Dict, List, Union

def convert_nan_to_null(obj: Any) -> Any:
    """
    Recursively convert NaN values to NULL in a JSON object.
    Handles various NaN representations:
    - NaN (JavaScript NaN)
    - "NaN" (string representation)
    - nan (lowercase)
    - None (Python None)
    - empty strings that should be null
    """
    if isinstance(obj, dict):
        return {key: convert_nan_to_null(value) for key, value in obj.items()}
    elif isinstance(obj, list):
        return [convert_nan_to_null(item) for item in obj]
    elif isinstance(obj, str):
        # Handle string representations of NaN
        if obj.lower() in ['nan', 'null', 'none', '']:
            return None
        return obj
    elif isinstance(obj, float):
        # Handle Python float NaN
        if str(obj).lower() == 'nan':
            return None
        return obj
    else:
        return obj

def parse_json_with_nan_conversion(file_path: str, output_path: str = None) -> Dict:
    """
    Parse JSON file and convert all NaN values to NULL.
    
    Args:
        file_path: Path to the input JSON file
        output_path: Optional path to save the cleaned JSON file
    
    Returns:
        Parsed and cleaned JSON data
    """
    try:
        print(f"Reading JSON file: {file_path}")
        
        # Read the file content
        with open(file_path, 'r', encoding='utf-8') as file:
            content = file.read()
        
        print("File loaded successfully")
        
        # Handle potential NaN values in the raw content before JSON parsing
        # Replace common NaN representations in the raw string
        content = re.sub(r'\bNaN\b', 'null', content, flags=re.IGNORECASE)
        content = re.sub(r'"NaN"', 'null', content, flags=re.IGNORECASE)
        content = re.sub(r'\bnan\b', 'null', content)
        
        print("Preprocessing completed - NaN values replaced")
        
        # Parse JSON
        data = json.loads(content)
        print("JSON parsed successfully")
        
        # Convert any remaining NaN values to NULL
        cleaned_data = convert_nan_to_null(data)
        print("NaN to NULL conversion completed")
        
        # Save to output file if specified
        if output_path:
            with open(output_path, 'w', encoding='utf-8') as output_file:
                json.dump(cleaned_data, output_file, indent=2, ensure_ascii=False)
            print(f"Cleaned data saved to: {output_path}")
        
        return cleaned_data
        
    except json.JSONDecodeError as e:
        print(f"JSON parsing error: {e}")
        return None
    except FileNotFoundError:
        print(f"File not found: {file_path}")
        return None
    except Exception as e:
        print(f"Error processing file: {e}")
        return None

def analyze_nan_values(data: Dict) -> None:
    """
    Analyze the data to find and report NaN values.
    """
    nan_count = 0
    null_count = 0
    
    def count_values(obj, path=""):
        nonlocal nan_count, null_count
        
        if isinstance(obj, dict):
            for key, value in obj.items():
                current_path = f"{path}.{key}" if path else key
                count_values(value, current_path)
        elif isinstance(obj, list):
            for i, item in enumerate(obj):
                current_path = f"{path}[{i}]" if path else f"[{i}]"
                count_values(item, current_path)
        else:
            if obj is None:
                null_count += 1
            elif isinstance(obj, str) and obj.lower() in ['nan', 'null', 'none', '']:
                nan_count += 1
                print(f"Found potential NaN at: {path} = '{obj}'")
            elif isinstance(obj, float) and str(obj).lower() == 'nan':
                nan_count += 1
                print(f"Found float NaN at: {path} = {obj}")
    
    count_values(data)
    print(f"\nAnalysis complete:")
    print(f"Potential NaN values found: {nan_count}")
    print(f"NULL values found: {null_count}")

if __name__ == "__main__":
    input_file = "US_recipes_null.json"
    output_file = "US_recipes_cleaned.json"
    
    print("Starting JSON parsing and NaN conversion...")
    print("=" * 50)
    
    # Parse and clean the JSON file
    cleaned_data = parse_json_with_nan_conversion(input_file, output_file)
    
    if cleaned_data is not None:
        print("\nAnalyzing the cleaned data...")
        analyze_nan_values(cleaned_data)
        
        print(f"\nProcessing complete!")
        print(f"Original file: {input_file}")
        print(f"Cleaned file: {output_file}")
        
        # Show sample of the data
        if isinstance(cleaned_data, dict):
            print(f"\nSample data (first 3 keys):")
            for i, (key, value) in enumerate(cleaned_data.items()):
                if i >= 3:
                    break
                print(f"  {key}: {type(value).__name__}")
                if isinstance(value, dict):
                    print(f"    Keys: {list(value.keys())[:5]}...")
    else:
        print("Failed to process the JSON file.")
