#include <stdio.h>
#include "mathx.h"

int main(void) {
    printf("Привет из C!\n");
    for (int n = 1; n <= 6; n++) {
        printf("%d! = %d\n", n, factorial(n));
    }
    return 0;
}
