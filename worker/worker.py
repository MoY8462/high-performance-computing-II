import os
import time
import redis
import requests
import socket

redis_host = os.getenv('REDIS_HOST', 'localhost')
file_url = os.getenv('FILE_URL')
r = redis.Redis(host=redis_host, port=6379, decode_responses=True)

# Obtenemos el ID único del contenedor de Docker
worker_id = socket.gethostname() 

def buscar_en_red(target, start_byte, end_byte):
    headers = {'Range': f'bytes={start_byte}-{end_byte - 1}'}
    print(f"[Worker {worker_id}] Buscando de {start_byte} a {end_byte}...")
    
    try:
        with requests.get(file_url, headers=headers, stream=True) as response:
            response.raise_for_status()
            lineas_procesadas = 0
            
            for line in response.iter_lines():
                if line:
                    if lineas_procesadas % 10000 == 0:
                        if r.get('search_status') == 'found':
                            print(f"[Worker {worker_id}] Búsqueda cancelada.")
                            return
                    
                    lineas_procesadas += 1
                    
                    if line.decode('utf-8') == target:
                        # CALCULAMOS EL TIEMPO TOTAL
                        start_time = float(r.get('search_start_time'))
                        elapsed = time.time() - start_time
                        
                        print(f"🚀 [Worker {worker_id}] ¡ÉXITO! Cadena encontrada en {elapsed:.2f} segundos.")
                        r.set('search_status', 'found')
                        return
                        
        print(f"[Worker {worker_id}] Fin. No encontrado en mi rango.")
    except Exception as e:
        print(f"[Worker {worker_id}] Error: {e}")

print(f"[Worker {worker_id}] Listo y esperando tareas...")

while True:
    # Todos los workers escuchan a la MISMA cola
    tarea = r.blpop('search_tasks', timeout=0)
    
    if tarea:
        datos = tarea[1].split(',')
        buscar_en_red(datos[0], int(datos[1]), int(datos[2]))