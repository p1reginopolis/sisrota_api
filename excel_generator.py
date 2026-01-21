import pandas as pd
import os
import re
from datetime import datetime
from openpyxl.utils.exceptions import IllegalCharacterError

def sanitize_for_excel(value):
    """
    Removes characters that are illegal in Excel (XML invalid characters).
    """
    if isinstance(value, str):
        # Remove control characters (ASCII 0-31) except tab (9), newline (10), and carriage return (13)
        return re.sub(r'[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]', '', value)
    return value

def generate_excel(data, filename="output.xlsx"):
    """
    Converts the data (list of dicts) into an Excel file.
    """
    try:
        if not data:
            raise ValueError("No data to save (Empty dataset).")
        
        # Normalize data if it's a nested json, though simple list of dicts is best
        if isinstance(data, list):
            df = pd.DataFrame(data)
        elif isinstance(data, dict):
            # Caso a API retorne um dict com uma chave contendo a lista (comum)
            # Tenta encontrar a primeira chave que seja uma lista
            list_found = False
            for key, value in data.items():
                if isinstance(value, list):
                    df = pd.DataFrame(value)
                    list_found = True
                    break
            
            if not list_found:
                df = pd.DataFrame([data])
        else:
            raise ValueError(f"Unsupported data format: {type(data)}")
            
        # Apply sanitization to all string columns
        # Apply map only to object columns (strings) to be efficient
        for col in df.select_dtypes(include=['object']).columns:
            df[col] = df[col].apply(sanitize_for_excel)
        
        # Specific formatting for VISITA_CPF
        if 'VISITA_CPF' in df.columns:
            # Remove non-numeric characters (keep only digits)
            df['VISITA_CPF'] = df['VISITA_CPF'].astype(str).str.replace(r'[^\d]', '', regex=True)
            # Convert to numeric to ensure "numeric format" in Excel (as requested)
            # Note: This removes leading zeros (e.g., 0123 -> 123). 
            # If preserving leading zeros is preferred, comment out the next line.
            df['VISITA_CPF'] = pd.to_numeric(df['VISITA_CPF'], errors='coerce')

        try:
            df.to_excel(filename, index=False)
        except PermissionError:
            raise PermissionError(f"Permission denied: Close the file '{filename}' if it is open in Excel.")
        except IllegalCharacterError as e:
             # Fallback: aggressive cleaning if regex missed something
             print(f"Illegal character detected, trying aggressive clean. Error: {e}")
             df = df.applymap(lambda x: str(x).encode('ascii', 'ignore').decode('ascii') if isinstance(x, str) else x)
             df.to_excel(filename, index=False)
        except Exception as e:
            raise Exception(f"Failed to write Excel file: {str(e)}")
            
        print(f"Excel generated: {filename}")
        return filename
    except Exception as e:
        raise Exception(f"Excel Error: {str(e)}")
