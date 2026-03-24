import os
import pickle
import pandas as pd
from googleapiclient.discovery import build

# Ruta segura a la carpeta de tokens
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TOKEN_DIR = os.path.join(BASE_DIR, "tokens")

def load_credentials(token_file):
    token_path = os.path.join(TOKEN_DIR, token_file)
    if not os.path.exists(token_path):
        print(f"❌ No se encontró token: {token_file}")
        return None
    with open(token_path, "rb") as token_file_obj:
        return pickle.load(token_file_obj)

def fetch_channel_metrics(token_file, start_date, end_date, start_date_2=None, end_date_2=None):
    # Extraer nombre e ID del archivo
    base_name = token_file.replace("token_", "").replace(".pickle", "").replace(".json", "")
    parts = base_name.split("_")

    # Buscar dónde empieza el ID (el fragmento que arranca con "UC")
    uc_index = next((i for i, p in enumerate(parts) if p.startswith("UC")), None)
    if uc_index is None:
        raise ValueError(f"No se encontró un channel_id en {token_file}")

    # Reconstruir el ID completo desde "UC" hasta el final
    channel_id = "_".join(parts[uc_index:])

    # El nombre del canal es todo lo que está antes del ID
    nombre_canal = "_".join(parts[:uc_index])


    creds = load_credentials(token_file)
    if not creds:
        return

    youtube_analytics = build("youtubeAnalytics", "v2", credentials=creds)
    youtube_data = build("youtube", "v3", credentials=creds)

    # ---------------------------------------------------------------------------------
    # Función auxiliar para ejecutar las consultas
    # ---------------------------------------------------------------------------------
    def run_queries(s_date, e_date, suffix=""):
        rows = []

        # 1 - Métricas generales
        request = youtube_analytics.reports().query(
            ids=f"channel=={channel_id}",
            startDate=s_date,
            endDate=e_date,
            metrics="views,estimatedMinutesWatched,estimatedRevenue,cpm"
        )
        response = request.execute()
        total_views, total_watchtime, total_revenue, total_cpm = response["rows"][0]

        rows.append({"metrica": "views", f"valor{suffix}": total_views})
        rows.append({"metrica": "watch_time_minutes", f"valor{suffix}": total_watchtime})
        rows.append({"metrica": "Revenue", f"valor{suffix}": total_revenue})
        rows.append({"metrica": "CPM", f"valor{suffix}": total_cpm})


        # 2 - Top videos
        request_videos = youtube_analytics.reports().query(
            ids=f"channel=={channel_id}",
            startDate=s_date,
            endDate=e_date,
            metrics="views,estimatedMinutesWatched",
            dimensions="video",
            sort="-views",
            maxResults=2
        )
        response_videos = request_videos.execute()

        for i, row in enumerate(response_videos.get("rows", []), start=1):
            video_id, views, watchtime = row

            # ---- NUEVO: pedir título y fecha al Data API v3 ----
            video_response = youtube_data.videos().list(
                part="snippet",
                id=video_id
            ).execute()

            if video_response["items"]:
                snippet = video_response["items"][0]["snippet"]
                title = snippet.get("title", "Título no encontrado")
                published_at = snippet.get("publishedAt", "Fecha no encontrada")[:10]
            else:
                title = "Título no encontrado"
                published_at = "Fecha no encontrada"

            rows.append({"metrica": f"video_{i}_id", f"valor{suffix}": video_id})
            rows.append({"metrica": f"video_{i}_title", f"valor{suffix}": title})
            rows.append({"metrica": f"video_{i}_publishedAt", f"valor{suffix}": published_at})  # nuevo campo
            rows.append({"metrica": f"video_{i}_views", f"valor{suffix}": views})
            rows.append({"metrica": f"video_{i}_watch_time", f"valor{suffix}": watchtime})

        #Diccionario para mapear los nombres internos a los que se necestian en el informe
        TRAFFIC_SOURCE_MAP = {
            "EXT_URL": "External",
            "RELATED_VIDEO": "Suggested videos",
            "SUBSCRIBER": "Browse features",
            "ADVERTISING": "YouTube advertising",
            "YT_SEARCH" : "YouTube search"
            
        }
        
        # 3 - Fuentes de tráfico
        request_sources = youtube_analytics.reports().query(
            ids=f"channel=={channel_id}",
            startDate=s_date,
            endDate=e_date,
            metrics="views",
            dimensions="insightTrafficSourceType",
            sort="-views",
            maxResults=3
        )
        response_sources = request_sources.execute()

        for i, row in enumerate(response_sources.get("rows", []), start=1):
            source, views = row
            source_mapped = TRAFFIC_SOURCE_MAP.get(source, source)  # Usa el mapeo si existe, si no deja igual
            rows.append({"metrica": f"traffic_source_{i}_{source_mapped}", f"valor{suffix}": views})
        
                # 4 - Video con más revenue (solo título)
        request_top_revenue = youtube_analytics.reports().query(
            ids=f"channel=={channel_id}",
            startDate=s_date,
            endDate=e_date,
            metrics="estimatedRevenue",
            dimensions="video",
            sort="-estimatedRevenue",
            maxResults=1   # solo el top 1
            )
        response_top_revenue = request_top_revenue.execute()

        if response_top_revenue.get("rows"):
            video_id, _ = response_top_revenue["rows"][0]

            # Traer título con Data API v3
            video_response = youtube_data.videos().list(
            part="snippet",
            id=video_id
            ).execute()

            if video_response["items"]:
                title = video_response["items"][0]["snippet"].get("title", "Título no encontrado")
            else:
              title = "Título no encontrado"

            # Guardar solo el título
            rows.append({"metrica": "top_revenue_video_title", f"valor{suffix}": title})

        # 5 - Dispositivos más utilizados
        request_devices = youtube_analytics.reports().query(
            ids=f"channel=={channel_id}",
            startDate=s_date,
            endDate=e_date,
            metrics="views",
            dimensions="deviceType",
            sort="-views",
            maxResults=3
        )

        response_devices = request_devices.execute()

        for i, row in enumerate(response_devices.get("rows", []), start=1):
            device, views = row
            rows.append({"metrica": f"device_{i}_{device}", f"valor{suffix}": views})

        # 6 - Distribución demográfica (hombres vs mujeres)
        request_gender = youtube_analytics.reports().query(
            ids=f"channel=={channel_id}",
            startDate=s_date,
            endDate=e_date,
            metrics="viewerPercentage",
            dimensions="gender"
        )
        response_gender = request_gender.execute()
        for row in response_gender.get("rows", []):
            gender, views = row
            rows.append({"metrica": f"gender_{gender}", f"valor{suffix}": views})

    
        # 7 - País con mayor contribución (top 1 país en views)
        request_country = youtube_analytics.reports().query(
            ids=f"channel=={channel_id}",
            startDate=s_date,
            endDate=e_date,
            metrics="views",
            dimensions="country",
            sort="-views",
            maxResults=1
        )
        response_country = request_country.execute()
        if response_country.get("rows"):
            country, views = response_country["rows"][0]
            rows.append({"metrica": "top_country", f"valor{suffix}": country})
            rows.append({"metrica": "top_country_views", f"valor{suffix}": views})


        # Top fuentes de tráfico 
        # traffic_sources = response_sources.get("rows", [])
        #  for i, row in enumerate(traffic_sources, start=1): source, views = row rows.append({"canal": nombre_canal, "channel_id": channel_id, "metrica": f"traffic_source_{i}_{source}", "valor": views})

        return pd.DataFrame(rows)

    # Ejecutar primer rango
    df1 = run_queries(start_date, end_date, suffix="")

    # Ejecutar segundo rango (si lo definieron)
    if start_date_2 and end_date_2:
        df2 = run_queries(start_date_2, end_date_2, suffix="_2")
        # Combinar por columna "metrica"
        df_final = pd.merge(df1, df2, on="metrica", how="outer")
        
    else:
        df_final = df1

    # --- Mantener el orden original de las métricas según rows ---
    orden_metricas = df1["metrica"].tolist()  # el orden de df1 refleja los rows.append
    df_final = df_final.set_index("metrica").loc[orden_metricas].reset_index()

    # Agregar info de canal
    df_final.insert(0, "canal", nombre_canal)
    df_final.insert(1, "channel_id", channel_id)


    return df_final


# --- Fechas personalizadas --- Dato actual
start_date = "2026-02-01"
end_date = "2026-02-28"

#---Fecha de Datos anteriores
start_date_2 = "2026-01-01"
end_date_2 = "2026-01-31"

# Lista de tokens en carpeta
token_files = [f for f in os.listdir(TOKEN_DIR) if f.startswith("token_")]
all_dfs = []

for token_file in token_files:
    df = fetch_channel_metrics(token_file, start_date, end_date, start_date_2, end_date_2)
    if df is not None:
        all_dfs.append(df)

# Unir todo en un solo DataFrame
if all_dfs:
    final_df = pd.concat(all_dfs, ignore_index=True)
    print(final_df)
    
    # Guardar dentro de la misma carpeta donde está main.py
    output_path = os.path.join(BASE_DIR, "metrics_output.xlsx")
    final_df.to_excel(output_path, index=False)

    print(f"✅ Archivo guardado en: {output_path}")



