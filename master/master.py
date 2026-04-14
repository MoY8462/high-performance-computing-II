import os
import time
import redis
import asyncio
from fastapi import FastAPI

app = FastAPI()
redis_host = os.getenv('REDIS_HOST', 'localhost')
r = redis.Redis(host=redis_host, port=6379, decode_responses=True)

# El maestro leerá la carpeta de chunks directamente
CHUNKS_DIR = "/app/data/chunks"

@app.post("/contar/{cadena_objetivo}")
async def contar_busqueda(cadena_objetivo: str):
    try:
        # Detectamos cuántos archivos .gz hay
        archivos_gz = [f for f in os.listdir(CHUNKS_DIR) if f.endswith('.gz')]
    except Exception as e:
        return {"error": f"No se encontraron los chunks en {CHUNKS_DIR}"}

    num_tareas = len(archivos_gz)
    print(f"\n--- INICIANDO BÚSQUEDA ---")
    print(f"📦 Distruibuyendo {num_tareas} paquetes comprimidos.")
    
    r.set('total_matches', 0)
    r.set('tasks_completed', 0)
    r.delete('search_tasks')
    
    start_time = time.time()
    
    # Repartimos el nombre de los archivos, ya no los bytes
    for archivo in archivos_gz:
        r.rpush('search_tasks', f"{cadena_objetivo},{archivo}")
    
    r.set('total_tasks_count', num_tareas)

    while int(r.get('tasks_completed') or 0) < num_tareas:
        await asyncio.sleep(0.5)

    total = int(r.get('total_matches') or 0)
    elapsed = time.time() - start_time
    
    print(f"✅ Búsqueda completada en {elapsed:.2f}s.")
    return {"coincidencias": total, "tiempo": elapsed, "chunks_procesados": num_tareas}

@app.get("/estado")
def obtener_estado():
    workers_activos = r.keys("worker_live:*")
    return {
        "workers_online": len(workers_activos),
        "tareas_pendientes": r.llen("search_tasks"),
        "tareas_completadas": r.get("tasks_completed") or 0
    }