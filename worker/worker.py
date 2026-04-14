import os
import time
import redis
import requests
import socket
import threading
import gzip
import io

REDIS_HOST = os.getenv('REDIS_HOST', 'localhost')
# Nueva ruta base de Nginx para buscar los chunks
BASE_URL = os.getenv('BASE_URL', 'http://fileserver/data/chunks/') 
r = redis.Redis(host=REDIS_HOST, port=6379, decode_responses=True, socket_connect_timeout=5)
worker_id = socket.gethostname()

def mandar_latido():
    while True:
        try: r.set(f"worker_live:{worker_id}", "active", ex=10)
        except: pass
        time.sleep(5)

def procesar_chunk_comprimido(target, filename):
    target_bytes = target.encode('utf-8')
    file_url = f"{BASE_URL}{filename}"
    print(f"📥 [WORKER {worker_id}] Extrayendo: {filename}")
    
    try:
        # 1. Descarga el paquete .gz (Tardará milisegundos porque pesa muy poco)
        response = requests.get(file_url)
        response.raise_for_status()
        
        # 2. Lo cargamos a la RAM y lo descomprimimos al vuelo
        datos_comprimidos = io.BytesIO(response.content)
        with gzip.GzipFile(fileobj=datos_comprimidos) as gz:
            bloque_descomprimido = gz.read()
        
        # 3. Conteo binario de ultra alta velocidad
        local_count = bloque_descomprimido.count(target_bytes)
        
        if local_count > 0:
            r.incrby('total_matches', local_count)
            print(f"🎯 ¡Encontrado! {local_count} matches en {filename}.")
            
    except Exception as e:
        print(f"❌ Error en {filename}: {e}")
    
    r.incr('tasks_completed')

print(f"🔍 Conectando a Redis...")
while True:
    try:
        r.ping()
        break
    except redis.exceptions.ConnectionError:
        time.sleep(2)

print(f"✅ [COMPRESIÓN ACTIVA] Worker {worker_id} listo.")
threading.Thread(target=mandar_latido, daemon=True).start()

while True:
    tarea = r.blpop('search_tasks', timeout=0)
    if tarea:
        cadena, archivo = tarea[1].split(',')
        procesar_chunk_comprimido(cadena, archivo)