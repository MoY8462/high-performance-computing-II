import os
import gzip
import time

# Configuración
ARCHIVO_ORIGINAL = "data/cadenas.txt"
CARPETA_CHUNKS = "data/chunks"
# 100 MB de tamaño objetivo por pedazo
TAMANO_OBJETIVO_BYTES = 100 * 1024 * 1024 

os.makedirs(CARPETA_CHUNKS, exist_ok=True)

print("⏳ Iniciando particionado y compresión. Esto puede tomar unos minutos...")
start = time.time()

with open(ARCHIVO_ORIGINAL, 'rb') as f:
    chunk_idx = 0
    while True:
        # readlines(X) lee hasta completar X bytes, pero JAMÁS corta una línea a la mitad.
        # Esto nos salva de perder cadenas cortadas.
        lineas = f.readlines(TAMANO_OBJETIVO_BYTES)
        if not lineas:
            break
            
        nombre_chunk = f"{CARPETA_CHUNKS}/chunk_{chunk_idx}.gz"
        # Nivel de compresión 6 (balance perfecto entre velocidad y peso)
        with gzip.open(nombre_chunk, 'wb', compresslevel=6) as gz:
            gz.writelines(lineas)
            
        print(f"✅ Creado: {nombre_chunk}")
        chunk_idx += 1

elapsed = time.time() - start
print(f"🚀 ¡Listo! Archivo dividido en {chunk_idx} pedazos comprimidos en {elapsed:.2f}s.")