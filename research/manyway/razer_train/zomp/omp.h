#include <time.h>
static inline double omp_get_wtime(void) { return (double)clock() / CLOCKS_PER_SEC; }
