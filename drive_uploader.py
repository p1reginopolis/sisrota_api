import os.path
import json
import pandas as pd
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from googleapiclient.errors import HttpError

# If modifying these scopes, delete the file token.json.
# We need to add spreadsheets scope to allow updating sheet content
SCOPES = [
    'https://www.googleapis.com/auth/drive.file',
    'https://www.googleapis.com/auth/spreadsheets'
]

def authenticate_drive(credentials_path='credentials.json', token_path='token.json'):
    creds = None
    # The file token.json stores the user's access and refresh tokens, and is
    # created automatically when the authorization flow completes for the first
    # time.
    if os.path.exists(token_path):
        try:
            creds = Credentials.from_authorized_user_file(token_path, SCOPES)
        except Exception:
            # If token is invalid, ignore it and re-auth
            creds = None
    
    # If there are no (valid) credentials available, let the user log in.
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
            except Exception:
                # If refresh fails, full re-auth
                creds = None
        
        if not creds:
            if not os.path.exists(credentials_path):
                raise FileNotFoundError(f"Credentials file not found at {credentials_path}")
            
            # Validação prévia do arquivo de credenciais para dar erro amigável
            try:
                with open(credentials_path, 'r') as f:
                    client_config = json.load(f)
                    if 'installed' not in client_config and 'web' not in client_config:
                        raise ValueError("O arquivo credentials.json parece incorreto. Certifique-se de baixar o 'OAuth Client ID' do tipo 'App para Desktop' (Desktop App). O JSON deve conter a chave 'installed'.")
            except json.JSONDecodeError:
                 raise ValueError("O arquivo credentials.json não é um JSON válido.")

            try:
                flow = InstalledAppFlow.from_client_secrets_file(
                    credentials_path, SCOPES)
                creds = flow.run_local_server(port=0)
            except ValueError as e:
                # Captura o erro específico da lib se passar pela nossa validação
                raise ValueError(f"Erro na autenticação Google: {str(e)}. Verifique se baixou o arquivo correto (OAuth 2.0 Client ID para Desktop).")

        # Save the credentials for the next run
        with open(token_path, 'w') as token:
            token.write(creds.to_json())

    return creds

def update_sheet_with_values(creds, spreadsheet_id, file_path):
    """
    Updates a Google Sheet with values from an Excel file using Sheets API.
    Preserves the Spreadsheet ID.
    """
    try:
        service = build('sheets', 'v4', credentials=creds)
        
        # Read Data
        df = pd.read_excel(file_path)
        df = df.fillna("") # Replace NaN with empty string
        
        # Convert to list of lists (header + values)
        # Convert all types to string to ensure compatibility, or let JSON serialization handle it
        # Converting timestamps to string is usually safer for Sheets
        df = df.astype(object).where(pd.notnull(df), "")
        
        # Handle datetime objects if any
        for col in df.select_dtypes(include=['datetime', 'datetimetz']).columns:
            df[col] = df[col].astype(str)

        values = [df.columns.tolist()] + df.values.tolist()
        
        body = {
            'values': values
        }
        
        # 1. Clear existing values
        # We assume the first sheet is the target. We clear the whole sheet.
        service.spreadsheets().values().clear(
            spreadsheetId=spreadsheet_id, range='A:ZZ' 
        ).execute()
        
        # 2. Update with new values
        result = service.spreadsheets().values().update(
            spreadsheetId=spreadsheet_id, range='A1',
            valueInputOption='RAW', body=body
        ).execute()
        
        print(f"{result.get('updatedCells')} cells updated in Google Sheet {spreadsheet_id}.")
        return True
    except Exception as e:
        # Tratamento específico para API Sheets não habilitada
        # O erro pode vir como exceção genérica se for wrapped
        error_str = str(e)
        if "Google Sheets API has not been used in project" in error_str or "accessNotConfigured" in error_str:
             try:
                # Tenta extrair a URL de ativação
                import re
                url_match = re.search(r'(https://console\.developers\.google\.com/apis/api/sheets\.googleapis\.com/overview\?project=\d+)', error_str)
                if url_match:
                    activation_url = url_match.group(1)
                    raise Exception(f"Erro: A API do Google Sheets (Planilhas) não está habilitada no projeto. \n\nPor favor, ative-a clicando neste link:\n{activation_url}")
             except Exception:
                 pass # Se falhar o parse, lança o erro original abaixo

        print(f"Failed to update Sheet content: {e}")
        # If it fails (e.g. scope issue), we might want to re-raise so fallback logic can't run?
        # Or we let the caller decide. Here we raise.
        raise e

def upload_file_to_drive(file_path, folder_id=None, credentials_path='credentials.json', convert_to_sheet=True):
    """
    Uploads a file to Google Drive.
    If convert_to_sheet is True: Deletes existing file and recreates it as Google Sheet.
    If convert_to_sheet is False: Updates existing file content (preserving ID) or creates new one.
    """
    try:
        creds = authenticate_drive(credentials_path)
    except Exception as e:
        # Propaga o erro para ser mostrado na GUI
        raise Exception(f"Drive Auth Error: {str(e)}")

    if not creds:
        return False

    try:
        service = build('drive', 'v3', credentials=creds)
        file_name = os.path.basename(file_path)
        
        if convert_to_sheet:
            # Remove a extensão para o nome no Drive (Planilhas Google não usam extensão no nome visual)
            name_on_drive = os.path.splitext(file_name)[0]
        else:
            name_on_drive = file_name

        # Procura por arquivos existentes
        query = f"name = '{name_on_drive}' and trashed = false"
        if folder_id:
            query += f" and '{folder_id}' in parents"
        
        results = service.files().list(q=query, spaces='drive', fields='files(id, name, mimeType)').execute()
        items = results.get('files', [])

        if convert_to_sheet:
            # Lógica para Planilha Google: Tenta Atualizar (Fixed ID) ou Cria
            
            # Check for existing Google Sheet
            existing_sheet = None
            for item in items:
                if item.get('mimeType') == 'application/vnd.google-apps.spreadsheet':
                    existing_sheet = item
                    break
            
            if existing_sheet:
                # Update existing Sheet using Sheets API
                print(f"Updating existing Google Sheet: {existing_sheet['name']} ({existing_sheet['id']})")
                try:
                    return update_sheet_with_values(creds, existing_sheet['id'], file_path)
                except Exception as e:
                    # IMPORTANT: Do not fallback to delete/recreate as it breaks integrations (like n8n)
                    print(f"Failed to update existing sheet via Sheets API. Aborting to preserve File ID. Error: {e}")
                    raise Exception(f"Falha ao atualizar planilha existente. A operação foi abortada para evitar a perda do ID do arquivo (necessário para n8n). Erro técnico: {e}")
            
            # If no existing sheet:
            # Deleta arquivos antigos (mesmo nome) para evitar duplicatas
            for item in items:
                try:
                    service.files().delete(fileId=item['id']).execute()
                    print(f"Arquivo antigo deletado: {item['name']} ({item['id']})")
                except Exception as e:
                    print(f"Falha ao deletar arquivo antigo {item['name']}: {e}")

            # Cria o novo arquivo como Planilha Google
            file_metadata = {
                'name': name_on_drive,
                'mimeType': 'application/vnd.google-apps.spreadsheet'
            }
            if folder_id:
                file_metadata['parents'] = [folder_id]
            
            media = MediaFileUpload(file_path, mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', resumable=True)

            file = service.files().create(body=file_metadata, media_body=media, fields='id').execute()
            print(f'File ID: {file.get("id")} created as Google Sheet.')
            
        else:
            # Lógica para Arquivos Normais (JSON, etc): Atualiza ou Cria
            media = MediaFileUpload(file_path, resumable=True)
            
            if items:
                # Update existing file (Mantém o ID fixo)
                file_id = items[0]['id']
                file = service.files().update(fileId=file_id, media_body=media).execute()
                print(f'File ID: {file_id} updated (Content updated).')
            else:
                # Create new file
                file_metadata = {'name': name_on_drive}
                if folder_id:
                    file_metadata['parents'] = [folder_id]
                
                file = service.files().create(body=file_metadata, media_body=media, fields='id').execute()
                print(f'File ID: {file.get("id")} created.')
        
        return True
    except HttpError as e:
        # Tratamento específico para API não habilitada
        reason = ""
        try:
            error_details = json.loads(e.content.decode('utf-8'))
            errors = error_details.get('error', {}).get('errors', [])
            if errors:
                reason = errors[0].get('reason')
                message = errors[0].get('message')
                if reason == 'accessNotConfigured':
                    raise Exception(f"Erro: A API do Google Drive não está habilitada no projeto. \n\nPor favor, ative-a clicando neste link:\n{message.split('visiting ')[1].split(' then')[0]}")
        except Exception as parse_error:
            pass # Se falhar o parse, lança o erro original abaixo

        raise Exception(f"Drive API Error: {e}")
        
    except Exception as e:
        raise Exception(f"Drive Upload Error: {str(e)}")
