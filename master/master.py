import os
import redis
from fastapi import FastAPI

app = FastAPI()
redis_host = os.getenv('REDIS_HOST', 'localhost')
r = redis.Redis(host=redis_host, port=6379, decode_responses=True)

BYTES_POR_LINEA = 13
TOTAL_CADENAS = 400000000
TOTAL_BYTES = BYTES_POR_LINEA * TOTAL_CADENAS

@app.post("/buscar/{cadena_objetivo}")
def iniciar_busqueda(cadena_objetivo: str):
    # 1. Reiniciar la bandera de búsqueda compartida
    r.set('search_status', 'searching')
    
    # 2. Calcular la mitad exacta de bytes (asegurando que sea múltiplo de 13)
    cadenas_por_worker = TOTAL_CADENAS // 2
    mitad_bytes = cadenas_por_worker * BYTES_POR_LINEA

    # 3. Enviar tarea al Worker 1 (Primera mitad)
    r.rpush('queue_worker_1', f"{cadena_objetivo},0,{mitad_bytes}")
    
    # 4. Enviar tarea al Worker 2 (Segunda mitad)
    r.rpush('queue_worker_2', f"{cadena_objetivo},{mitad_bytes},{TOTAL_BYTES}")

    return {"mensaje": f"Búsqueda de '{cadena_objetivo}' iniciada en 2 workers."}
