import pandas as pd
import os
from sqlalchemy import create_engine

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

print("--- Iniciando carga de datos a Supabase (Origen) ---")
cargar_env()

# Read source data
print("Leyendo archivos CSV locales...")
df_poblacion = pd.read_csv('Datos_para_SQL/pais_poblacion.csv')
df_envejecimiento = pd.read_csv('Datos_para_SQL/pais_envejecimiento.csv')

# Apply basic cleansing: standardize entity identifiers, remove null records, and trim whitespaces
df_poblacion.rename(columns={'pais': 'nombre_pais'}, inplace=True)

df_poblacion.dropna(subset=['nombre_pais'], inplace=True)
df_envejecimiento.dropna(subset=['nombre_pais'], inplace=True)

df_poblacion['nombre_pais'] = df_poblacion['nombre_pais'].str.strip()
df_envejecimiento['nombre_pais'] = df_envejecimiento['nombre_pais'].str.strip()

# Establish connection to destination database and write tables
db_url = os.getenv('SUPABASE_ORIGEN_URL')
if not db_url:
    raise ValueError("Falta SUPABASE_ORIGEN_URL en el .env")

engine = create_engine(db_url)

try:
    print("Subiendo tabla 'pais_poblacion'...")
    df_poblacion.to_sql('pais_poblacion', engine, if_exists='replace', index=False)
    
    print("Subiendo tabla 'pais_envejecimiento'...")
    df_envejecimiento.to_sql('pais_envejecimiento', engine, if_exists='replace', index=False)
    
    print("¡Éxito! Base de datos relacional de origen lista.")
except Exception as e:
    print(f"Error: {e}")