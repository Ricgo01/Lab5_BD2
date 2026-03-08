import json
import glob
import os
from pymongo import MongoClient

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
        pass

print("--- Iniciando carga de datos a MongoDB Atlas (Origen) ---")
cargar_env()

mongo_url = os.getenv('MONGO_ATLAS_URL')
if not mongo_url:
    raise ValueError("Falta MONGO_ATLAS_URL en el .env")

# Initialize database connection
client = MongoClient(mongo_url)
db = client['lab5_nosql_origen']

# Load tourism costs data files
archivos_costos = glob.glob("Datos_para_MongoDB/costos_turisticos_*.json")
datos_costos = []

for archivo in archivos_costos:
    with open(archivo, 'r', encoding='utf-8') as f:
        datos_costos.extend(json.load(f))

col_costos = db['costos_turisticos']

# Clear existing documents to enforce idempotency
col_costos.delete_many({}) 
if datos_costos:
    col_costos.insert_many(datos_costos)
    print(f"Se insertaron {len(datos_costos)} documentos en 'costos_turisticos'.")

# Load Big Mac index data file
archivo_big_mac = "Datos_para_MongoDB/paises_mundo_big_mac.json"
try:
    with open(archivo_big_mac, 'r', encoding='utf-8') as f:
        datos_big_mac = json.load(f)
        
    col_mac = db['indice_big_mac']
    col_mac.delete_many({})
    if datos_big_mac:
        col_mac.insert_many(datos_big_mac)
        print(f"Se insertaron {len(datos_big_mac)} documentos en 'indice_big_mac'.")
except FileNotFoundError:
    print(f"No se encontró el archivo {archivo_big_mac}")

print("¡Éxito! Base de datos NoSQL de origen lista.")