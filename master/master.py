import os
import time
import redis
from fastapi import FastAPI

app = FastAPI()
redis_host = os.getenv('REDIS_HOST', 'localhost')
r = redis.Redis(host=redis_host, port=6379, decode_responses=True)

BYTES_POR_LINEA = 13
TOTAL_CADENAS = 400000000
TOTAL_BYTES = BYTES_POR_LINEA * TOTAL_CADENAS
# Por defecto divide en 2, pero lo podremos cambiar en Docker
NUM_CHUNKS = int(os.getenv('NUM_CHUNKS', '2')) 

@app.post("/buscar/{cadena_objetivo}")
def iniciar_busqueda(cadena_objetivo: str):
    r.set('search_status', 'searching')
    # 1. INICIAMOS EL CRONÓMETRO GLOBAL
    r.set('search_start_time', time.time()) 
    
    # Limpiamos la cola por si había trabajos viejos
    r.delete('search_tasks') 

    bytes_por_chunk = TOTAL_BYTES // NUM_CHUNKS
    
    # 2. Dividimos matemáticamente en N fragmentos
    for i in range(NUM_CHUNKS):
        start_byte = i * bytes_por_chunk
        end_byte = (i + 1) * bytes_por_chunk if i < (NUM_CHUNKS - 1) else TOTAL_BYTES
        
        # Mandamos a una sola cola general
        r.rpush('search_tasks', f"{cadena_objetivo},{start_byte},{end_byte}")

    return {"mensaje": f"Búsqueda dividida en {NUM_CHUNKS} fragmentos y enviada a la red."}