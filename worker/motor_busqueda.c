// motor_busqueda.c basado en el código de Edgar Tobon Sosa
#include <stdio.h>
#include <stdlib.h>
#include <pthread.h>
#include <fcntl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <string.h>
#include <unistd.h>

#define NUM_HILOS 20 // Definido en lectura_file_2.c

typedef struct {
    int id_hilo;
    char *inicio_bloque;
    size_t tamano_bloque;
    const char *cadena_buscar;
} ThreadArgs;

long total_matches = 0;
pthread_mutex_t mutex_conteo;

void* buscar_cadena(void* arg) {
    ThreadArgs *datos = (ThreadArgs*) arg;
    size_t len_cadena = strlen(datos->cadena_buscar);
    long local_count = 0;
    
    for (size_t i = 0; i < datos->tamano_bloque; i++) {
        if (i + len_cadena <= datos->tamano_bloque) {
            // Lógica de búsqueda original usando memcmp
            if (memcmp(datos->inicio_bloque + i, datos->cadena_buscar, len_cadena) == 0) {
                local_count++;
            }
        }
    }
    
    pthread_mutex_lock(&mutex_conteo);
    total_matches += local_count;
    pthread_mutex_unlock(&mutex_conteo);
    
    pthread_exit(NULL);
}

int main(int argc, char *argv[]) {
    if (argc < 3) return 1;

    const char *archivo_ruta = argv[1];
    const char *cadena = argv[2];
    
    int fd = open(archivo_ruta, O_RDONLY);
    if (fd == -1) return 1;

    struct stat sb;
    fstat(fd, &sb);
    
    // Mapeo en memoria RAM como en lectura_file_2.c
    char *mapa = mmap(NULL, sb.st_size, PROT_READ, MAP_PRIVATE, fd, 0);
    
    pthread_t hilos[NUM_HILOS];
    ThreadArgs args[NUM_HILOS];
    pthread_mutex_init(&mutex_conteo, NULL);
    
    size_t chunk_size = sb.st_size / NUM_HILOS;
    for (int i = 0; i < NUM_HILOS; i++) {
        args[i].cadena_buscar = cadena;
        args[i].inicio_bloque = mapa + (i * chunk_size);
        args[i].tamano_bloque = (i == NUM_HILOS - 1) ? (sb.st_size - (i * chunk_size)) : chunk_size;
        pthread_create(&hilos[i], NULL, buscar_cadena, (void*)&args[i]);
    }

    for (int i = 0; i < NUM_HILOS; i++) pthread_join(hilos[i], NULL);

    // Solo imprimimos el número final para que Python lo capture
    printf("%ld", total_matches);

    munmap(mapa, sb.st_size);
    close(fd);
    return 0;
}