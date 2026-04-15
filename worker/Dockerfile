FROM python:3.9-slim
RUN apt-get update && apt-get install -y gcc libc6-dev  # Instalamos el compilador
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
# Compilamos el motor de búsqueda de Edgar Tobon modificado
RUN gcc -o motor_busqueda motor_busqueda.c -lpthread
CMD ["python", "worker.py"]