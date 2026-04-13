import os
import time
import redis
import requests

# Conexión a Redis y configuración del Worker
redis_host = os.getenv('REDIS_HOST', 'localhost')
worker_id = os.getenv('WORKER_ID', '0')
file_url = os.getenv('FILE_URL') # La URL en red del archivo (Nginx)

r = redis.Redis(host=redis_host, port=6379, decode_responses=True)

def buscar_en_red(target, start_byte, end_byte):
    # Cabecera HTTP: Pide solo el fragmento específico de bytes que le toca a este worker
    headers = {'Range': f'bytes={start_byte}-{end_byte - 1}'}
    
    print(f"[Worker {worker_id}] Solicitando a la red: bytes {start_byte} a {end_byte}...")
    
    try:
        # stream=True evita que la memoria RAM se sature, leyendo el archivo "al vuelo"
        with requests.get(file_url, headers=headers, stream=True) as response:
            # Validamos que Nginx responda correctamente (debe ser un 206 Partial Content)
            response.raise_for_status()
            
            lineas_procesadas = 0
            
            # iter_lines() lee el stream de red línea por línea de manera constante
            for line in response.iter_lines():
                if line:
                    # Checamos la bandera en Redis cada 10,000 líneas para no alentar el proceso
                    if lineas_procesadas % 10000 == 0:
                        if r.get('search_status') == 'found':
                            print(f"[Worker {worker_id}] Búsqueda cancelada. Red cerrada.")
                            return
                    
                    lineas_procesadas += 1
                    
                    # Decodificamos los bytes recibidos por red a texto (UTF-8)
                    linea_decodificada = line.decode('utf-8')
                    
                    if linea_decodificada == target:
                        print(f"[Worker {worker_id}] ¡ÉXITO! Cadena '{target}' encontrada a través de la red.")
                        r.set('search_status', 'found')
                        return
                        
        print(f"[Worker {worker_id}] Fin de la transmisión. No encontrado en mi fragmento.")
        
    except Exception as e:
        print(f"[Worker {worker_id}] Error de red: {e}")

print(f"[Worker {worker_id}] Esperando trabajos por red...")

# Bucle infinito: el worker se queda escuchando su cola en Redis
while True:
    tarea = r.blpop(f'queue_worker_{worker_id}', timeout=0)
    
    if tarea:
        # Los datos llegan con el formato: "cadena_objetivo,byte_inicio,byte_fin"
        datos = tarea[1].split(',')
        target = datos[0]
        start_byte = int(datos[1])
        end_byte = int(datos[2])
        
        buscar_en_red(target, start_byte, end_byte)