#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <string.h>
#define MAXIMOCADENAS 400000000
FILE *fptr;

void cadena_aleatoria(int longitud, char *destino) {
    char muestra[] = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ1234567890";
    // Obtenemos la longitud de la muestra una sola vez para optimizar
    int limite = strlen(muestra); 
    
    for (int x = 0; x < longitud; x++) {
        // arc4random_uniform genera una distribución perfecta sin agotar la entropía
        destino[x] = muestra[arc4random_uniform(limite)];
    }
}

int main(void) {
#define LONGITUD_DESEADA 12 
    fptr=fopen("cadenas.txt", "w"); 
    
    for (int i=0; i< MAXIMOCADENAS; i++){
       char destino[LONGITUD_DESEADA + 1] = "";// El +1 es por el carácter nulo que marca el fin de la cadena
       cadena_aleatoria(LONGITUD_DESEADA, destino);
       fprintf(fptr, "%s\n", destino);
//    printf("%s\n", destino);
    }
    fclose(fptr);
}
