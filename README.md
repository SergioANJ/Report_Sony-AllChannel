# 📊 YouTube Analytics Auto-Reporter

Herramienta para extraer métricas de múltiples canales de YouTube vía la API de YouTube Analytics, procesarlas con pandas y generar reportes ejecutivos automáticos usando GPT-4o, que se insertan directamente en un documento de Google Docs.

---

## 🗂️ Estructura del proyecto

```
proyecto/
│
├── tokens/                        # Carpeta con los tokens de autenticación por canal (NO subir a GitHub)
│   └── token_NombreCanal_UCxxxx.pickle
│
├── generartokens.py               # Autenticación OAuth y generación de tokens por canal
├── main.py                        # Extracción de métricas desde la YouTube Analytics API
├── dataframe.py                   # Procesamiento de datos + generación de insights con GPT-4o
│
├── metrics_output.xlsx            # Archivo generado automáticamente con los datos extraídos (NO subir)
├── client_secret_personal.json    # Credenciales OAuth (NO subir a GitHub)
├── service_account.json           # Credenciales de Service Account para Google Docs (NO subir a GitHub)
│
├── .env                           # Variables de entorno con claves privadas (NO subir a GitHub)
├── .gitignore                     # Archivos excluidos del repositorio
└── README.md
```

---

## ⚙️ ¿Cómo funciona?

### 1. `generartokens.py` — Agregar un nuevo canal
Ejecutar **una sola vez por canal**. Abre un flujo OAuth en el navegador, autentica la cuenta de YouTube del canal y guarda el token en la carpeta `tokens/`.

```bash
python generartokens.py
```

> Antes de correrlo, cambiar `nombre_canal` al nombre del canal que se va a agregar.

---

### 2. `main.py` — Extraer métricas
Lee todos los tokens de la carpeta `tokens/` y consulta la YouTube Analytics API para cada canal. Al final guarda los datos en `metrics_output.xlsx`.

```bash
python main.py
```

**Configurar las fechas de análisis al inicio del archivo:**

```python
# Periodo actual
start_date = "2026-02-01"
end_date   = "2026-02-28"

# Periodo de comparación
start_date_2 = "2026-01-01"
end_date_2   = "2026-01-31"
```

**Métricas que se extraen por canal:**
- Visualizaciones, tiempo de visualización, ingresos estimados, CPM
- Top 2 videos por vistas (título, ID, fecha de publicación)
- Top 3 fuentes de tráfico
- Top 3 dispositivos
- Distribución de género (viewerPercentage)
- País con mayor participación
- Video con mayor revenue

---

### 3. `dataframe.py` — Generar reportes con IA
Lee el archivo `metrics_output.xlsx`, calcula porcentajes de variación y tendencias, construye un prompt estructurado para cada canal y envía a GPT-4o. El insight generado se inserta automáticamente al final del Google Doc configurado.

```bash
python dataframe.py
```

**El reporte por canal incluye:**
1. Contexto general del mes con comparación vs periodo anterior
2. Análisis de los 2 videos de mayor rendimiento
3. Fuentes de tráfico principales
4. Dispositivos y demografía (género y país top)
5. Monetización: ingresos, CPM y video más rentable

---

## 🔐 Variables de entorno

Crear un archivo `.env` en la raíz del proyecto con:

```env
OPENAI_API_KEY=sk-proj-xxxxxxxxxxxxxxxxxx
```

Y en `dataframe.py` reemplazar la línea de inicialización del cliente:

```python
# Antes (NO hacer esto):
client = OpenAI(api_key="sk-proj-...")

# Después (forma correcta):
import os
from dotenv import load_dotenv
load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
```

Instalar `python-dotenv`:

```bash
pip install python-dotenv
```

---

## 📦 Instalación de dependencias

```bash
pip install google-auth google-auth-oauthlib google-api-python-client openai pandas openpyxl python-dotenv
```

---

## 🚀 Flujo de uso completo

```
1. (Primera vez por canal) python generartokens.py
            ↓
2. Configurar fechas en main.py
            ↓
3. python main.py  →  genera metrics_output.xlsx
            ↓
4. python dataframe.py  →  inserta reportes en Google Docs
```

---

## 📋 Requisitos previos

- Python 3.9+
- Proyecto en [Google Cloud Console](https://console.cloud.google.com/) con las siguientes APIs habilitadas:
  - YouTube Analytics API
  - YouTube Data API v3
  - Google Docs API
- Archivo `client_secret_personal.json` (credenciales OAuth 2.0 para YouTube)
- Archivo `service_account.json` (Service Account con acceso al Google Doc destino)
- API Key de OpenAI

---

## ⚠️ Archivos que NUNCA deben subirse a GitHub

```
client_secret_personal.json
service_account.json
tokens/
metrics_output.xlsx
.env
```

Estos están incluidos en el `.gitignore`.
