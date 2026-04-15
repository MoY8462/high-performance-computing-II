import os
import time
import redis
import requests
import socket
import threading
import gzip
import io
import subprocess

REDIS_HOST = os.getenv('REDIS_HOST', 'redis')
BASE_URL = os.getenv('BASE_URL', 'http://fileserver/data/chunks/') 
r = redis.Redis(host=REDIS_HOST, port=6379, decode_responses=True, socket_connect_timeout=5)
worker_id = socket.gethostname()

def mandar_latido():
    while True:
        try: r.set(f"worker_live:{worker_id}", "active", ex=10)
        except: pass
        time.sleep(5)

def procesar_chunk_comprimido(target, filename):
    url = f"{BASE_URL}{filename}"
    print(f"📥 [WORKER {worker_id}] Descargando e inyectando en RAM: {filename}")
    try:
        # 1. Descarga y descompresión
        response = requests.get(url)
        response.raise_for_status()
        with gzip.GzipFile(fileobj=io.BytesIO(response.content)) as f:
            datos_descomprimidos = f.read()
        
        # 2. Guardamos temporalmente en RAM pura (/dev/shm)
        temp_path = f"/dev/shm/{filename}.tmp"
        with open(temp_path, "wb") as tmp:
            tmp.write(datos_descomprimidos)
        
        # 3. EJECUCIÓN DEL MOTOR EN C
        resultado = subprocess.check_output(["./motor_busqueda", temp_path, target])
        matches = int(resultado.decode().strip())
        
        if matches > 0:
            r.incrby('total_matches', matches)
            print(f"🎯 ¡Encontrado! {matches} matches por el motor C.")
            
        os.remove(temp_path) # Limpieza
            
    except Exception as e:
        print(f"❌ Error en {filename}: {e}")
    
    r.incr('tasks_completed')

# --- INICIO DEL CICLO DE VIDA DEL WORKER ---

print(f"🔍 Buscando a Redis en {REDIS_HOST}...")
while True:
    try:
        r.ping()
        break
    except redis.exceptions.ConnectionError:
        time.sleep(2)

print(f"✅ [MOTOR C ACTIVO] Worker {worker_id} listo para la batalla.")
threading.Thread(target=mandar_latido, daemon=True).start()

# Este es el bucle que faltaba y que los mantiene vivos por siempre
while True:
    tarea = r.blpop('search_tasks', timeout=0)
    if tarea:
        cadena, archivo = tarea[1].split(',')
        procesar_chunk_comprimido(cadena, archivo)