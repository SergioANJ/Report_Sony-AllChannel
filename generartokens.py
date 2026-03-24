import os
import pickle
from google_auth_oauthlib.flow import InstalledAppFlow

nombre_canal="Buzz"

SCOPES = [
    "https://www.googleapis.com/auth/yt-analytics-monetary.readonly",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
    "https://www.googleapis.com/auth/youtube.readonly"   # v3
]

def authorize_and_save_token():
    flow = InstalledAppFlow.from_client_secrets_file(
        "client_secret_personal.json", SCOPES
    )
    creds = flow.run_local_server(access_type='offline', prompt='consent')

    # Obtener ID del canal autenticado
    from googleapiclient.discovery import build
    yt = build('youtubeAnalytics', 'v2', credentials=creds)
    response = yt.reports().query(
        ids="channel==MINE",
        startDate="2025-08-01",
        endDate="2025-08-02",
        metrics="views",
        dimensions="channel"
    ).execute()

    if "rows" in response:
        channel_id = response["rows"][0][0]
        print(f"✅ Canal autenticado: {nombre_canal},{channel_id}")
    
        # Definir la ruta base para la carpeta de tokens
        base_token_dir = r"C:\Users\USUARIO\Downloads\API-YOUTUBE\Sony\tokens"
        # Crear la carpeta si no existe
        os.makedirs(base_token_dir, exist_ok=True)  
        # Unir la ruta base con el nombre del archivo del token
        token_path = os.path.join(base_token_dir, f"token_{nombre_canal}_{channel_id}.pickle")

        # --- ¡AQUÍ ESTABA EL CAMBIO QUE FALTABA! ---
        with open(token_path, "wb") as token_file:
            pickle.dump(creds, token_file)
        # ----------------------------------------
        
        print(f"🔒 Token guardado en: {token_path}")
    else:
        print("❌ No se pudo obtener el ID del canal.")

if __name__ == "__main__":
    authorize_and_save_token()
