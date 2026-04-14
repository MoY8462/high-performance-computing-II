import os
import time
import redis
import requests
import socket
import threading

REDIS_HOST = os.getenv('REDIS_HOST', 'localhost')
FILE_URL = os.getenv('FILE_URL')
r = redis.Redis(host=REDIS_HOST, port=6379, decode_responses=True, socket_connect_timeout=5)
worker_id = socket.gethostname()

def mandar_latido():
    while True:
        try: r.set(f"worker_live:{worker_id}", "active", ex=10)
        except: pass
        time.sleep(5)

def procesar_micro_tarea(target, start, end):
    # ESTO ES LO QUE QUERÍAS VER EN CONSOLA:
    print(f"📥 [WORKER {worker_id}] Procesando Rango: {start} -> {end} bytes")
    
    headers = {'Range': f'bytes={start}-{end - 1}'}
    try:
        with requests.get(FILE_URL, headers=headers, stream=True) as response:
            response.raise_for_status()
            local_count = 0
            for line in response.iter_lines():
                if line and line.decode('utf-8') == target:
                    local_count += 1
            if local_count > 0:
                r.incrby('total_matches', local_count)
    except Exception as e:
        print(f"❌ Error en rango {start}-{end}: {e}")
    
    r.incr('tasks_completed')

# Bucle de conexión con espera
print(f"🔍 Buscando a Redis en {REDIS_HOST}...")
while True:
    try:
        r.ping()
        break
    except redis.exceptions.ConnectionError:
        time.sleep(2)

print(f"✅ [CONECTADO] Worker {worker_id} esperando tareas...")
threading.Thread(target=mandar_latido, daemon=True).start()

while True:
    tarea = r.blpop('search_tasks', timeout=0)
    if tarea:
        cadena, inicio, fin = tarea[1].split(',')
        procesar_micro_tarea(cadena, int(inicio), int(fin))