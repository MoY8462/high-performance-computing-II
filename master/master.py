import os
import time
import redis
import asyncio
import requests
from fastapi import FastAPI

app = FastAPI()
redis_host = os.getenv('REDIS_HOST', 'localhost')
file_url = os.getenv('FILE_URL')
r = redis.Redis(host=redis_host, port=6379, decode_responses=True)

CHUNK_SIZE_MB = 100 
CHUNK_SIZE_BYTES = CHUNK_SIZE_MB * 1024 * 1024

def obtener_tamano_archivo():
    response = requests.head(file_url)
    response.raise_for_status()
    return int(response.headers.get('Content-Length', 0))

@app.post("/contar/{cadena_objetivo}")
async def contar_busqueda(cadena_objetivo: str):
    try:
        total_bytes = obtener_tamano_archivo()
    except Exception as e:
        return {"error": f"Nginx no responde: {e}"}

    print(f"\n--- INICIANDO BÚSQUEDA ---")
    print(f"📦 Tamaño total del archivo: {total_bytes / (1024**3):.2f} GB")
    
    r.set('total_matches', 0)
    r.set('tasks_completed', 0)
    r.delete('search_tasks')
    
    start_time = time.time()
    inicio = 0
    num_tareas = 0
    while inicio < total_bytes:
        fin = min(inicio + CHUNK_SIZE_BYTES, total_bytes)
        r.rpush('search_tasks', f"{cadena_objetivo},{inicio},{fin}")
        inicio = fin
        num_tareas += 1
    
    print(f"🧩 Archivo dividido en {num_tareas} micro-tareas de {CHUNK_SIZE_MB}MB")
    r.set('total_tasks_count', num_tareas)

    while int(r.get('tasks_completed') or 0) < num_tareas:
        await asyncio.sleep(0.5)

    total = int(r.get('total_matches') or 0)
    elapsed = time.time() - start_time
    
    print(f"✅ Búsqueda finalizada en {elapsed:.2f}s. Total: {total}")
    return {"coincidencias": total, "tiempo": elapsed}