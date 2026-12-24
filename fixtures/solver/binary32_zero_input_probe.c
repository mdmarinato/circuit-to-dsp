/* Authored illustrative numerical probe; not an application DSP kernel. */
#include <fenv.h>
#include <float.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

static float frombits(uint32_t bits) {
    float x;
    memcpy(&x, &bits, sizeof(bits));
    return x;
}

static uint32_t bits(float x) {
    uint32_t out;
    memcpy(&out, &x, sizeof(out));
    return out;
}

static float step(float v, float coefficient) {
    volatile float stored = v * coefficient;
    return stored;
}

int main(void) {
    if (sizeof(float) != sizeof(uint32_t) || FLT_RADIX != 2 ||
        FLT_MANT_DIG != 24 || FLT_MIN_EXP != -125 || FLT_MAX_EXP != 128 ||
        bits(1.0f) != 0x3f800000u || fegetround() != FE_TONEAREST ||
        bits(step(frombits(0x00800000u), 0.5f)) != 0x00400000u ||
        bits(step(frombits(1), 2.0f)) != 2u ||
        bits(step(frombits(1), 0.5f)) != 0u ||
        bits(step(frombits(3), 0.5f)) != 2u) {
        fputs("Unsupported execution mode: need binary32 round-to-nearest-even and gradual underflow.\n",
              stderr);
        return 77;
    }
    for (unsigned sign = 0; sign <= 1; ++sign) {
        for (uint32_t n = 0; n <= 32; ++n) {
            uint32_t seed = n | (sign ? 0x80000000u : 0);
            for (unsigned k = 2; k <= 3; ++k) {
                const float coefficient = k == 2 ? 0.5f : 0.75f;
                float x = frombits(seed);
                for (unsigned i = 0; i <= 32; ++i) {
                    printf("%08" PRIx32 " %u %u %08" PRIx32 "\n", seed, k, i, bits(x));
                    x = step(x, coefficient);
                }
            }
        }
    }
    return 0;
}
