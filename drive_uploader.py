import os.path
import json
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from googleapiclient.errors import HttpError

# If modifying these scopes, delete the file token.json.
SCOPES = ['https://www.googleapis.com/auth/drive.file']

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

def upload_file_to_drive(file_path, folder_id=None, credentials_path='credentials.json'):
    """
    Uploads a file to Google Drive. If a file with the same name exists, it updates it.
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

        # Search for existing file
        query = f"name = '{file_name}' and trashed = false"
        if folder_id:
            query += f" and '{folder_id}' in parents"
        
        results = service.files().list(q=query, spaces='drive', fields='files(id, name)').execute()
        items = results.get('files', [])

        media = MediaFileUpload(file_path, resumable=True)

        if not items:
            # Create new file
            file_metadata = {'name': file_name}
            if folder_id:
                file_metadata['parents'] = [folder_id]
            
            file = service.files().create(body=file_metadata, media_body=media, fields='id').execute()
            print(f'File ID: {file.get("id")} created.')
        else:
            # Update existing file
            file_id = items[0]['id']
            file = service.files().update(fileId=file_id, media_body=media).execute()
            print(f'File ID: {file_id} updated.')
        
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
