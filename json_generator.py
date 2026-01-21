import json

def generate_json(data, filename="data.json"):
    """
    Saves the data as a JSON file.
    """
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=4)
        print(f"JSON generated: {filename}")
        return filename
    except Exception as e:
        raise Exception(f"Failed to generate JSON: {str(e)}")
