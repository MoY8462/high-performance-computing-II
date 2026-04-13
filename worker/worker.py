import os
import redis
import requests
import socket

redis_host = os.getenv('REDIS_HOST', 'localhost')
file_url = os.getenv('FILE_URL')
r = redis.Redis(host=redis_host, port=6379, decode_responses=True)
worker_id = socket.gethostname() 

def contar_en_red(target, start_byte, end_byte):
    headers = {'Range': f'bytes={start_byte}-{end_byte - 1}'}
    print(f"[Worker {worker_id}] Iniciando escaneo de {start_byte} a {end_byte}...")
    local_count = 0
    
    try:
        with requests.get(file_url, headers=headers, stream=True) as response:
            response.raise_for_status()
            
            for line in response.iter_lines():
                if line and line.decode('utf-8') == target:
                    local_count += 1
                    # Incremento atómico en la RAM compartida
                    r.incr('total_matches') 
                    
    except Exception as e:
        print(f"[Worker {worker_id}] Error: {e}")

    # Avisamos al maestro que este chunk ya se procesó
    r.incr('tasks_completed')
    print(f"[Worker {worker_id}] Fragmento terminado. Aporté {local_count} coincidencias.")

print(f"[Worker {worker_id}] Listo para contar...")
while True:
    tarea = r.blpop('search_tasks', timeout=0)
    if tarea:
        datos = tarea[1].split(',')
        contar_en_red(datos[0], int(datos[1]), int(datos[2]))