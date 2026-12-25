/* Optional accelerator for herotex.py (built on first use with cc; numpy fallback exists). Value-noise fBm in 3D. */
#include <math.h>
static inline float lat(const float *L, int n, int x, int y, int z) { return L[((x % n + n) % n * n + (y % n + n) % n) * n + (z % n + n) % n]; }
/* P: n*3, lats: oct lattices of size m^3, R: 3x3 applied between octaves when rot != 0 */
void fbm(const float *P, long n, const float *lats, int m, int oct, float gain, const float *sf, const float *R, int rot, int ridged, float *out)
{
#pragma omp parallel for schedule(static) num_threads(2)
    for (long i = 0; i < n; i++) {
        float q0 = P[3 * i] * sf[0], q1 = P[3 * i + 1] * sf[1], q2 = P[3 * i + 2] * sf[2], t = 0, a = 1, tot = 0;
        for (int o = 0; o < oct; o++) {
            const float *L = lats + (long)o * m * m * m;
            float f0 = floorf(q0), f1 = floorf(q1), f2 = floorf(q2), u = q0 - f0, v = q1 - f1, w = q2 - f2;
            int x = (int)f0 + 3 * o, y = (int)f1 + 3 * o, z = (int)f2 + 3 * o;
            u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v); w = w * w * (3 - 2 * w);
            float c = 0;
            for (int k = 0; k < 8; k++) {
                int dx = k & 1, dy = k >> 1 & 1, dz = k >> 2;
                c += lat(L, m, x + dx, y + dy, z + dz) * (dx ? u : 1 - u) * (dy ? v : 1 - v) * (dz ? w : 1 - w);
            }
            if (ridged) c = 1 - fabsf(c * 2 - 1);
            t += c * a; tot += a; a *= gain;
            if (rot) {
                float r0 = q0 * R[0] + q1 * R[3] + q2 * R[6], r1 = q0 * R[1] + q1 * R[4] + q2 * R[7], r2 = q0 * R[2] + q1 * R[5] + q2 * R[8];
                q0 = r0; q1 = r1; q2 = r2;
            }
            q0 *= 2.03f; q1 *= 2.03f; q2 *= 2.03f;
        }
        t = (t / tot - .5f) * (1 + .28f * oct) + .5f;
        out[i] = t < 0 ? 0 : t > 1 ? 1 : t;
    }
}
