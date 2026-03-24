import os
from dotenv import load_dotenv
from openai import OpenAI
import pandas as pd 
load_dotenv()
#-------------------------------------------------------------------------------------------------
file_path = r"C:\Users\USUARIO\Downloads\API-YOUTUBE\Sony\metrics_output.xlsx"
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
#-------------------------------------------------------------------------------------------------
from google.oauth2 import service_account
from googleapiclient.discovery import build

# Scopes necesarios
SCOPES = ["https://www.googleapis.com/auth/documents"]

# Cargar credenciales de service account
creds = service_account.Credentials.from_service_account_file(
    "service_account.json", scopes=SCOPES
)

# Inicializar Docs API
docs_service = build("docs", "v1", credentials=creds)

DOCUMENT_ID = "1y6fw6P4ARqypxeusFBd96oIRObqc6M3THO0N7jKEOVo"

#----------------------------------------------------------------------------------------------------


df = pd.read_excel(file_path)

def ajustar_dataframe(df):
    df = df.copy()

    #1. Convertir watch time minutes a horas (para valor y valor_2)
    mask_watch = df["metrica"] == "watch_time_minutes"
    df.loc[mask_watch,"valor"] = df.loc[mask_watch,"valor"]/60
    df.loc[mask_watch,"valor_2"] = df.loc[mask_watch,"valor_2"]/60
    #Cambiar el nombre de la métrica
    df.loc[mask_watch,"metrica"] = "watch_time_hours"

    mask_watch_video1 = df["metrica"] == "video_1_watch_time"
    df.loc[mask_watch_video1,"valor"] =  df.loc[mask_watch_video1,"valor"]/60
    df.loc[mask_watch_video1,"valor_2"] =  df.loc[mask_watch_video1,"valor_2"]/60

    mask_watch_video2 = df["metrica"] == "video_2_watch_time"
    df.loc[mask_watch_video2, "valor"] = df.loc[mask_watch_video2,"valor"]/60
    df.loc[mask_watch_video2, "valor_2"] = df.loc[mask_watch_video2,"valor_2"]/60

    #2. Crear columna porcenetaje solo para métrica especificas
    metricas_con_porcentaje = ["views","watch_time_hours","Revenue","CPM"]
    mask = df["metrica"].isin(metricas_con_porcentaje)

    df["porcentaje"] = None #inicializar
    df.loc[mask, "porcentaje"] = (
        ((df.loc[mask, "valor"]- df.loc[mask, "valor_2"]) / df.loc[mask, "valor_2"]) * 100
    )

    #Calcular rendimiento de video_1_views / views por canal
    for canal, grupo in df.groupby("canal"):
        try:
            views_canal = grupo.loc[grupo["metrica"] == "views", "valor"].values[0]
            watch_time_canal = grupo.loc[grupo["metrica"] == "watch_time_hours", "valor"].values[0]
        except IndexError:
            continue  # si no hay fila "views" o "watch_time_hours", saltar canal   

        # Video 1 views %
        mask_video_view = (df["canal"] == canal) & (df["metrica"] == "video_1_views")
        df.loc[mask_video_view, "porcentaje"] = ( df.loc[mask_video_view, "valor"] / views_canal ) * 100

        # Video 1 watch_time %
        mask_video_watch = (df["canal"] == canal) & (df["metrica"] == "video_1_watch_time")
        df.loc[mask_video_watch, "porcentaje"] = ( df.loc[mask_video_watch, "valor"] / watch_time_canal) * 100

        #Video 2 views %
        mask_video_2_view = (df["canal"] == canal) & (df["metrica"] == "video_2_views")
        df.loc[mask_video_2_view, "porcentaje"] = ( df.loc[mask_video_2_view, "valor"] / views_canal ) * 100

        # Video 2 watch_time %
        mask_video_2_watch = (df["canal"] == canal) & (df["metrica"] == "video_2_watch_time")
        df.loc[mask_video_2_watch, "porcentaje"] = ( df.loc[mask_video_2_watch, "valor"] / watch_time_canal) * 100

        for i in range (1,4):
            mask_traffic = (df["canal"] == canal) & (df["metrica"].str.startswith(f"traffic_source_{i}"))
            df.loc[mask_traffic,"porcentaje"] = (df.loc[mask_traffic, "valor"] / views_canal)*100
        
        # Devices %
        for i in range(1, 5):  # suponiendo máximo 4 dispositivos
            mask_device = (df["canal"] == canal) & (df["metrica"].str.startswith(f"device_{i}_"))
            df.loc[mask_device, "porcentaje"] = (df.loc[mask_device, "valor"] / views_canal) * 100

        # Top country %
        mask_country = (df["canal"] == canal) & (df["metrica"] == "top_country_views")
        df.loc[mask_country, "porcentaje"] = (df.loc[mask_country, "valor"] / views_canal) * 100

 
    
    #  Convertir a numérico seguro
    df["porcentaje"] = pd.to_numeric(df["porcentaje"], errors="coerce")
    # Redondear + formatear con "%"
    df["porcentaje"] = df["porcentaje"].apply( lambda x: f"{x:.2f}%" if pd.notnull(x) else "-" )

    return df

def preparar_datos_para_prompt(df, canal):
    """
    Extrae los datos clave de un DataFrame ya ajustado para un canal específico.
    Devuelve un diccionario con los valores que usaremos en el prompt.
    """
    df_canal = df[df["canal"] == canal]

    # ---- Métricas generales ----
    views_valor = df_canal.loc[df_canal["metrica"] == "views", "valor"].values[0]
    views_valor_formateado = f"{views_valor:,.1f}"
    porcentaje_views = df_canal.loc[df_canal["metrica"] == "views", "porcentaje"].values[0]
    porcentaje_views_num = float(str(porcentaje_views).replace("%", ""))  # limpiamos el símbolo %
    #porcentaje_views_formateado = f"{abs(porcentaje_views_num):.2f}%"
    trend_views = "aumentaron" if porcentaje_views_num >= 0 else "disminuyeron"


    watch_time_valor = df_canal.loc[df_canal["metrica"] == "watch_time_hours", "valor"].values[0]
    watch_time_valor_formateado = f"{watch_time_valor:,.1f}"
    porcentaje_watch_time = df_canal.loc[df_canal["metrica"] == "watch_time_hours", "porcentaje"].values[0]
    porcentaje_watch_time_num = float(str(porcentaje_watch_time).replace("%", "")) # limpiamos el símbolo %
    #porcentaje_watch_time_formateado = f"{abs(porcentaje_watch_time_num):.2f}%"
    trend_watch_time = "aumentaron" if porcentaje_watch_time_num >= 0 else "disminuyeron"

    revenue_valor = df_canal.loc[df_canal["metrica"] == "Revenue", "valor"].values[0]
    revenue_valor_formateado = f"{revenue_valor:,.1f}"
    porcentaje_revenue = df_canal.loc[df_canal["metrica"] == "Revenue", "porcentaje"].values[0]
    porcentaje_revenue_num = float(str(porcentaje_revenue).replace("%", "")) # limpiamos el símbolo %
    #porcentaje_revenue_formateado = f"{abs(porcentaje_revenue_num):.2f}%"
    trend_revenue = "aumentaron" if porcentaje_revenue_num >= 0 else "disminuyeron"

    cpm_valor = df_canal.loc[df_canal["metrica"] == "CPM", "valor"].values[0]
    porcentaje_cpm = df_canal.loc[df_canal["metrica"] == "CPM", "porcentaje"].values[0]
    porcentaje_cpm_num = float(str(porcentaje_cpm).replace("%", "")) # limpiamos el símbolo %
    #porcentaje_cpm_formateado = f"{abs(porcentaje_cpm_num):.2f}%"
    trend_cpm = "aumentaron" if porcentaje_cpm_num >= 0 else "disminuyeron"

    top_revenue_video_title = df_canal.loc[df_canal["metrica"] == "top_revenue_video_title", "valor"].values[0]

    # ---- Video top 1 ----
    video_1_id = df_canal.loc[df_canal["metrica"] == "video_1_id", "valor"].values[0]
    video_1_publishedAt = df_canal.loc[df_canal["metrica"] == "video_1_publishedAt", "valor"].values[0]
    video_1_title = df_canal.loc[df_canal["metrica"] == "video_1_title", "valor"].values[0]
    video_1_views = df_canal.loc[df_canal["metrica"] == "video_1_views", "valor"].values[0]
    video_1_views_formateado = f"{video_1_views:,.1f}"
    porcentaje_video_views = df_canal.loc[df_canal["metrica"] == "video_1_views", "porcentaje"].values[0]
    video_1_watch_time = df_canal.loc[df_canal["metrica"] == "video_1_watch_time", "valor"].values[0]
    video_1_watch_time_formateado = f"{video_1_watch_time:,.1f}"
    porcentaje_video_watch_time = df_canal.loc[df_canal["metrica"] == "video_1_watch_time", "porcentaje"].values[0]

    #---- Video top 2 -----
    video_2_id = df_canal.loc[df_canal["metrica"] == "video_2_id","valor"].values[0]
    video_2_publishedAt = df_canal.loc[df_canal["metrica"] == "video_2_publishedAt", "valor"].values[0]
    video_2_title = df_canal.loc[df_canal["metrica"] == "video_2_title", "valor"].values[0]
    video_2_views = df_canal.loc[df_canal["metrica"] == "video_2_views", "valor"].values[0]
    video_2_views_formateado = f"{video_2_views:,.1f}"
    porcentaje_video_2_views = df_canal.loc[df_canal["metrica"] == "video_2_views", "porcentaje"].values[0]
    video_2_watch_time = df_canal.loc[df_canal["metrica"] == "video_2_watch_time", "valor"].values[0]
    video_2_watch_time_formateado = f"{video_2_watch_time:,.1f}"
    porcentaje_video_2_watch_time = df_canal.loc[df_canal["metrica"] == "video_2_watch_time", "porcentaje"].values[0]


    # ---- Fuentes de tráfico (top 3) ----
    traffic_sources = df_canal[df_canal["metrica"].str.startswith("traffic_source_")].head(3)
    fuentes = []
    for _, row in traffic_sources.iterrows():
        # Extraer nombre de la fuente (lo que viene después del último "_")
        nombre_fuente = row["metrica"].split("_", 3)[-1]
        fuentes.append((nombre_fuente, row["porcentaje"]))

    #-----Device type (top 3) ----
    device_type = df_canal[df_canal["metrica"].str.startswith("device_")].head(3)
    device = []
    for _, row in device_type.iterrows():
        # Extraer el nombre del dispositivo (después del último "_")
        nombre_device = row["metrica"].split("_", 2)[-1]  
        device.append((nombre_device, row["porcentaje"]))

    
    #-----Gender female---------
    gender_female = df_canal.loc[df_canal["metrica"] == "gender_female", "valor"].values[0]
    gender_female = f"{gender_female:.1f}%"
    gender_male   = df_canal.loc[df_canal["metrica"] == "gender_male", "valor"].values[0]
    gender_male   = f"{gender_male:.1f}%"

    #-------COUNTRY--------
    top_country = df_canal.loc[df_canal["metrica"] == "top_country","valor"].values[0]
    top_country_views = df_canal.loc[df_canal["metrica"] == "top_country_views","porcentaje"].values[0]

    return {
        "canal": canal,
        "views_valor": views_valor_formateado,
        "trend_views": trend_views,
        "porcentaje_views": porcentaje_views,
        "watch_time_valor": watch_time_valor_formateado,
        "trend_watch_time" :trend_watch_time,
        "porcentaje_watch_time": porcentaje_watch_time,
        "revenue_valor": revenue_valor_formateado,
        "trend_revenue": trend_revenue,
        "porcentaje_revenue": porcentaje_revenue,
        "cpm_valor": cpm_valor,
        "trend_cpm": trend_cpm,
        "porcentaje_cpm": porcentaje_cpm,
        "video_1_id": video_1_id,
        "video_1_publisdate": video_1_publishedAt,
        "video_1_title": video_1_title,
        "video_1_views": video_1_views_formateado,
        "porcentaje_video_views": porcentaje_video_views,
        "video_1_watch_time": video_1_watch_time_formateado,
        "porcentaje_video_watch_time": porcentaje_video_watch_time,
        "video_2_id": video_2_id,
        "video_2_publisdate": video_2_publishedAt,
        "video_2_title": video_2_title,
        "video_2_views":video_2_views_formateado,
        "porcentaje_video_2_views": porcentaje_video_2_views,
        "video_2_watch_time": video_2_watch_time_formateado,
        "porcentaje_video_2_watch_time": porcentaje_video_2_watch_time,
        "top_revenue_video_title": top_revenue_video_title,
        "fuentes": fuentes,
        "device": device,
        "gender_female": gender_female,
        "gender_male": gender_male,
        "top_country": top_country,
        "top_country_views": top_country_views



    }

def contruir_prompt(datos):
    fuente_1, fuente_2, fuente_3 = datos["fuentes"]
    device_1, device_2, device_3 = datos["device"]
    prompt = f"""

    Eres un analista de datos de YouTube. 
    Tu tarea es generar un insight en español, con tono profesional y analítico. 
    Sigue esta estructura, pero agrega interpretación y observaciones como lo haría un analista humano, sin inventar datos:

    1. Título: escribe el nombre del canal en MAYÚSCULAS ({datos['canal']}).
    2. Contexto general: 
       Resume el comportamiento del canal este mes, comparando las principales métricas. 
       Usa los datos:
       - Visualizaciones {datos['trend_views']} {datos['porcentaje_views']}
       - Tiempo de visualización {datos['trend_watch_time']} {datos['porcentaje_watch_time']}
       Agrega una interpretación de 3 líneas que sea  breve sobre lo que significa este cambio.
    3. Contenido destacado:
       - El video con mejor rendimiento fue **{datos['video_1_title']}**, publicado el {datos["video_1_publisdate"]}, 
         con {datos['video_1_views']} visualizaciones y {datos['video_1_watch_time']} horas de visualización 
         ({datos['porcentaje_video_views']} de las views del mes y {datos['porcentaje_video_watch_time']} del tiempo total).
       - El segundo fue **{datos["video_2_title"]}** (publicado el {datos["video_2_publisdate"]}), 
         con {datos["video_2_views"]} views y {datos["video_2_watch_time"]} horas ({datos["porcentaje_video_2_views"]} views y 
         {datos["porcentaje_video_2_watch_time"]} watch time del mes).
       Incluye un análisis breve solamente para el primer video: ¿qué explica este rendimiento? (ej: temática, formato, duración). No mayor a 3 líneas
    4. Fuentes de tráfico:
       Las principales fueron: {fuente_1[0]} ({fuente_1[1]}), {fuente_2[0]} ({fuente_2[1]}) y {fuente_3[0]} ({fuente_3[1]}). 
       Agrega una reflexión sobre el rol de estas fuentes, que no sea mayor a 3 líneas 
    5. Los dispositivos más utilizados para consumir el contenido fueron {device_1[0]} ({device_1[1]}), {device_2[0]} ({device_2[1]}),
        y {device_3[0]} ({device_3[1]}). Para la distribución demográfica, el {datos["gender_male"]} de las visualizaciones provienen de hombres y
        {datos["gender_female"]} de mujeres. El país con mayor participación es {datos["top_country"]}, con el {datos["top_country_views"]} de las visualizaciones del canal.
    6. Monetización:
       Los ingresos {datos['trend_revenue']} {datos['porcentaje_revenue']} (${datos['revenue_valor']}). 
       El CPM promedio {datos['trend_cpm']} {datos['porcentaje_cpm']} (${datos['cpm_valor']}).
       El video más rentable fue **{datos['top_revenue_video_title']}**. 
       Agrega una reflexión del rendimiento de los ingresos y cpm, que sea breve y no mayor a 2 líneas 

    Estilo:
    - Escribe en prosa fluida, como un reporte ejecutivo. 
    - Usa conectores y comentarios que agreguen valor.
    - Sé conciso pero interpretativo, no solo descriptivo.
    """
    return prompt


#gpt-4.1-mini
def generar_insight(prompt, modelo="gpt-4o"):
    """
    Envía el prompt a la API de OpenAI y devuelve el insight generado.
    """
    respuesta = client.chat.completions.create(
        model=modelo,
        messages=[
            {"role": "system", "content": "Eres un analista experto en métricas de YouTube."},
            {"role": "user", "content": prompt}
        ],
        temperature=0.4  # baja temperatura para que siga la estructura exacta
    )
    
    # Extraer texto
    return respuesta.choices[0].message.content.strip()


"""
##llamada a las funciones
final_df = ajustar_dataframe(df)
print(final_df)
canal = "SharkTankLatam"
datos = preparar_datos_para_prompt(final_df, canal)
print(datos)
prompt = contruir_prompt(datos)

insight = generar_insight(prompt)
print(insight)
"""

final_df = ajustar_dataframe(df)
print(final_df)
canales = final_df["canal"].unique()

for canal in canales:
    try:
        datos = preparar_datos_para_prompt(final_df, canal)
        prompt = contruir_prompt(datos)
        insight = generar_insight(prompt)

        # Obtener tamaño actual del documento (para insertar al final)
        doc = docs_service.documents().get(documentId=DOCUMENT_ID).execute()
        end_index = doc.get("body")["content"][-1]["endIndex"]

        # Texto del título y del insight
        titulo_texto = f"\n\n{canal.upper()}\n"
        insight_texto = f"{insight}\n\n"

        requests = [
            # Insertar título
            {
                "insertText": {
                    "location": {"index": end_index - 1},
                    "text": titulo_texto
                }
            },
            # Dar estilo al título (rojo, sin negrilla, tamaño 12)
            {
                "updateTextStyle": {
                    "range": {
                        "startIndex": end_index - 1,
                        "endIndex": end_index - 1 + len(titulo_texto)
                    },
                    "textStyle": {
                        "foregroundColor": {"color": {"rgbColor": {"red": 1.0, "green": 0.0, "blue": 0.0}}},
                        "bold": False,
                        "fontSize": {"magnitude": 12, "unit": "PT"}
                    },
                    "fields": "foregroundColor,bold,fontSize"
                }
            },
            # Insertar insight
            {
                "insertText": {
                    "location": {"index": end_index - 1 + len(titulo_texto)},
                    "text": insight_texto
                }
            },
            # Dar estilo al insight (tamaño 12, justificado, sin negrilla)
            {
                "updateTextStyle": {
                    "range": {
                        "startIndex": end_index - 1 + len(titulo_texto),
                        "endIndex": end_index - 1 + len(titulo_texto) + len(insight_texto)
                    },
                    "textStyle": {
                        "bold": False,
                        "fontSize": {"magnitude": 12, "unit": "PT"}
                    },
                    "fields": "bold,fontSize"
                }
            },
            # Justificar párrafo del insight
            {
                "updateParagraphStyle": {
                    "range": {
                        "startIndex": end_index - 1 + len(titulo_texto),
                        "endIndex": end_index - 1 + len(titulo_texto) + len(insight_texto)
                    },
                    "paragraphStyle": {
                        "alignment": "JUSTIFIED"
                    },
                    "fields": "alignment"
                }
            }
        ]

        docs_service.documents().batchUpdate(
            documentId=DOCUMENT_ID, body={"requests": requests}
        ).execute()

        print("=" * 60)
        print(f"INSIGHT PARA {canal.upper()}")
        print(insight)

    except Exception as e:
        print(f"⚠️ Error procesando el canal {canal}: {e}")

        
