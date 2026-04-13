import os
import time
import redis
import asyncio
from fastapi import FastAPI

app = FastAPI()
redis_host = os.getenv('REDIS_HOST', 'localhost')
r = redis.Redis(host=redis_host, port=6379, decode_responses=True)

BYTES_POR_LINEA = 13
TOTAL_CADENAS = 400000000
TOTAL_BYTES = BYTES_POR_LINEA * TOTAL_CADENAS
NUM_CHUNKS = int(os.getenv('NUM_CHUNKS', '4')) 

@app.post("/contar/{cadena_objetivo}")
async def contar_busqueda(cadena_objetivo: str):
    # Reiniciamos variables globales en Redis
    r.set('total_matches', 0)
    r.set('tasks_completed', 0)
    r.delete('search_tasks')
    
    start_time = time.time()
    bytes_por_chunk = TOTAL_BYTES // NUM_CHUNKS
    
    # Encolamos los fragmentos
    for i in range(NUM_CHUNKS):
        start_byte = i * bytes_por_chunk
        end_byte = (i + 1) * bytes_por_chunk if i < (NUM_CHUNKS - 1) else TOTAL_BYTES
        r.rpush('search_tasks', f"{cadena_objetivo},{start_byte},{end_byte}")

    # EL MAESTRO ESPERA: Monitorea si los workers ya terminaron los 4 chunks
    while int(r.get('tasks_completed') or 0) < NUM_CHUNKS:
        await asyncio.sleep(0.5) # Espera medio segundo y vuelve a checar

    # Recolecta el resultado final
    total = int(r.get('total_matches') or 0)
    elapsed = time.time() - start_time
    
    return {
        "mensaje": f"Búsqueda masiva finalizada en {elapsed:.2f} segundos.", 
        "coincidencias_totales": total
    }