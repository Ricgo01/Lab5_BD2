import pandas as pd
import os
from sqlalchemy import create_engine
from pymongo import MongoClient

# System and environment configuration
def cargar_env(ruta_archivo='.env'):
    try:
        with open(ruta_archivo, 'r') as archivo:
            for linea in archivo:
                linea = linea.strip()
                if not linea or linea.startswith('#'): continue
                if '=' in linea:
                    clave, valor = linea.split('=', 1)
                    os.environ[clave.strip()] = valor.strip()
    except FileNotFoundError:
        print("Advertencia: No se encontró el archivo .env")

cargar_env()
print("--- Iniciando Proceso ETL Cloud-to-Cloud ---")

# Phase 1: Data Extraction
print("\n1. Extrayendo datos relacionales de Supabase (Origen)...")
engine_origen = create_engine(os.getenv('SUPABASE_ORIGEN_URL'))

# Load relational data into DataFrames
df_poblacion = pd.read_sql_table('pais_poblacion', engine_origen)
df_envejecimiento = pd.read_sql_table('pais_envejecimiento', engine_origen)

print("2. Extrayendo datos no relacionales de MongoDB Atlas...")
client = MongoClient(os.getenv('MONGO_ATLAS_URL'))
db = client['lab5_nosql_origen']

# Extract full collection, excluding the MongoDB-specific '_id' field for SQL compatibility
datos_mongo = list(db['costos_turisticos'].find({}, {'_id': 0}))

# Phase 2: Data Transformation
print("\n3. Transformando e integrando datos en memoria...")

# Merge pre-cleaned relational data
df_sql = pd.merge(df_poblacion, df_envejecimiento, on='nombre_pais', how='inner')

# Flatten nested JSON structures from MongoDB
df_json = pd.json_normalize(datos_mongo)

# Standardize column names for nested payload data
df_json.rename(columns={
    'país': 'nombre_pais',
    'costos_diarios_estimados_en_dólares.hospedaje.precio_bajo_usd': 'hospedaje_bajo',
    'costos_diarios_estimados_en_dólares.hospedaje.precio_promedio_usd': 'hospedaje_promedio',
    'costos_diarios_estimados_en_dólares.hospedaje.precio_alto_usd': 'hospedaje_alto',
    'costos_diarios_estimados_en_dólares.comida.precio_bajo_usd': 'comida_bajo',
    'costos_diarios_estimados_en_dólares.comida.precio_promedio_usd': 'comida_promedio',
    'costos_diarios_estimados_en_dólares.comida.precio_alto_usd': 'comida_alto',
    'costos_diarios_estimados_en_dólares.transporte.precio_bajo_usd': 'transporte_bajo',
    'costos_diarios_estimados_en_dólares.transporte.precio_promedio_usd': 'transporte_promedio',
    'costos_diarios_estimados_en_dólares.transporte.precio_alto_usd': 'transporte_alto',
    'costos_diarios_estimados_en_dólares.entretenimiento.precio_bajo_usd': 'entretenimiento_bajo',
    'costos_diarios_estimados_en_dólares.entretenimiento.precio_promedio_usd': 'entretenimiento_promedio',
    'costos_diarios_estimados_en_dólares.entretenimiento.precio_alto_usd': 'entretenimiento_alto'
}, inplace=True)

df_json.drop_duplicates(subset=['nombre_pais'], inplace=True)

# Integrate SQL and NoSQL datasets
final_df = pd.merge(df_sql, df_json, on='nombre_pais', how='inner')
print(f"   -> Dataset integrado generado con {len(final_df)} filas.")

# Phase 3: Data Load to Target Data Warehouse
print("\n4. Cargando al Data Warehouse (Supabase Destino)...")
engine_destino = create_engine(os.getenv('DATABASE_URL'))

try:
    final_df.to_sql('dim_pais_consolidado_p', engine_destino, if_exists='replace', index=False)
    print("¡Éxito! Proceso ETL finalizado. Datos cargados en 'dim_pais_consolidado_p'.")
except Exception as e:
    print(f"Error al cargar a la base de datos destino: {e}")