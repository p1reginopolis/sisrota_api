import requests
import pandas as pd

def fetch_data(api_url, api_key=None):
    """
    Fetches data from the given API URL.
    Expects the API to return a JSON list of objects or a dict that can be normalized.
    If api_key is provided, it is sent in the X-API-KEY header.
    """
    try:
        headers = {}
        if api_key:
            headers['X-API-KEY'] = api_key
            
        # Adicionando timeout para evitar travamento
        response = requests.get(api_url, headers=headers, timeout=30)
        response.raise_for_status()
        data = response.json()
        return data
    except requests.exceptions.HTTPError as e:
        raise Exception(f"HTTP Error: {e.response.status_code} - {e.response.reason}")
    except requests.exceptions.ConnectionError:
        raise Exception("Connection Error: Failed to connect to API (Check URL/VPN)")
    except requests.exceptions.Timeout:
        raise Exception("Timeout: API took too long to respond")
    except requests.exceptions.RequestException as e:
        raise Exception(f"API Error: {str(e)}")
    except ValueError as e: # JSONDecodeError
        raise Exception(f"Invalid JSON response: {str(e)}")
