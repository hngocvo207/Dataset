// gcc -O3 -march=native -fopenmp -shared -fPIC
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
// y = a * A^T x + b  (ptr/idx: cạnh VÀO của từng node)
static void spmv(int64_t n, const int64_t *p, const int32_t *ix, const double *x, double *y, double a, const double *add, double b) {
  #pragma omp parallel for schedule(dynamic, 4096)
  for (int64_t v = 0; v < n; v++) { double t = 0; for (int64_t k = p[v]; k < p[v+1]; k++) t += x[ix[k]];
    y[v] = a * t + (add ? add[v] : 0) + b; }
}
// Lặp lũy thừa trên A^T + I như networkx. Trả số vòng (<0 nếu không hội tụ); lam = bán kính phổ của A.
int eigvec(int64_t n, const int64_t *p, const int32_t *ix, double *x, double *lam, int maxit, double tol) {
  double *y = malloc(n * sizeof(double)); for (int64_t i = 0; i < n; i++) x[i] = 1.0 / sqrt((double)n);
  int it, ok = 0;
  for (it = 1; it <= maxit; it++) { spmv(n, p, ix, x, y, 1.0, x, 0.0);
    double s = 0, d = 0;
    #pragma omp parallel for reduction(+:s)
    for (int64_t i = 0; i < n; i++) s += y[i] * y[i];
    s = sqrt(s);
    #pragma omp parallel for reduction(+:d)
    for (int64_t i = 0; i < n; i++) { double z = y[i] / s; d += (z - x[i]) * (z - x[i]); x[i] = z; }
    *lam = s - 1.0; if (sqrt(d) < tol) { ok = 1; break; } }
  free(y); return ok ? it : -maxit;
}
int katz(int64_t n, const int64_t *p, const int32_t *ix, double *x, double alpha, int maxit, double tol) {
  double *y = malloc(n * sizeof(double)); for (int64_t i = 0; i < n; i++) x[i] = 1.0;
  int it, ok = 0;
  for (it = 1; it <= maxit; it++) { spmv(n, p, ix, x, y, alpha, NULL, 1.0); double m = 0;
    #pragma omp parallel for reduction(max:m)
    for (int64_t i = 0; i < n; i++) { double r = fabs(y[i] - x[i]) / y[i]; if (r > m) m = r; x[i] = y[i]; }
    if (m < tol) { ok = 1; break; } if (!isfinite(m)) break; }
  free(y); return ok ? it : -maxit;
}
// Số tam giác qua mỗi node. p/ix: CSR vô hướng, đơn, không self-loop.
void triangles(int64_t n, const int64_t *p, const int32_t *ix, int64_t *tri) {
  int64_t *q = malloc((n + 1) * sizeof(int64_t)); q[0] = 0;
  #define DEG(v) (p[(v)+1] - p[v])
  #define LESS(a, b) (DEG(a) < DEG(b) || (DEG(a) == DEG(b) && (a) < (b)))
  for (int64_t u = 0; u < n; u++) { int64_t c = 0; for (int64_t k = p[u]; k < p[u+1]; k++) c += LESS(u, ix[k]); q[u+1] = q[u] + c; }
  int32_t *o = malloc(q[n] * sizeof(int32_t));
  #pragma omp parallel for schedule(dynamic, 1024)
  for (int64_t u = 0; u < n; u++) { int64_t c = q[u]; for (int64_t k = p[u]; k < p[u+1]; k++) if (LESS(u, ix[k])) o[c++] = ix[k]; }
  memset(tri, 0, n * sizeof(int64_t));
  #pragma omp parallel
  { uint8_t *mk = calloc(n, 1); int64_t *t = calloc(n, sizeof(int64_t));
    #pragma omp for schedule(dynamic, 256)
    for (int64_t u = 0; u < n; u++) { for (int64_t k = q[u]; k < q[u+1]; k++) mk[o[k]] = 1;
      for (int64_t k = q[u]; k < q[u+1]; k++) { int32_t v = o[k];
        for (int64_t j = q[v]; j < q[v+1]; j++) if (mk[o[j]]) { t[u]++; t[v]++; t[o[j]]++; } }
      for (int64_t k = q[u]; k < q[u+1]; k++) mk[o[k]] = 0; }
    #pragma omp critical
    for (int64_t i = 0; i < n; i++) tri[i] += t[i];
    free(mk); free(t); }
  free(q); free(o);
}
