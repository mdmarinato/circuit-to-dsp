#include "CircuitWdf.h"
#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdio>

namespace filter = WDF_NAMESPACE;
template<typename Filter>
void measure(const char* name) {
    using Clock = std::chrono::steady_clock;
    Filter left, right;
    constexpr int blocks = 2000, frames = 128;
    std::array<double, blocks> times;
    std::array<double, frames> input;
    double sum = 0;
    for (int n = -32; n < blocks; ++n) {
        for (int i = 0; i < frames; ++i)
            input[i] = std::sin(2.0 * 3.141592653589793 * 997 * (n * frames + i) / 48000);
        auto start = Clock::now();
        for (double sample : input)
            sum += left.processSample(sample) + right.processSample(sample * 0.5);
        auto end = Clock::now();
        if (n >= 0) times[n] = std::chrono::duration<double, std::micro>(end-start).count();
    }
    std::sort(times.begin(), times.end());
    std::printf("%s   median %.2f us   p99 %.2f us   max %.2f us   checksum %.6f\n",
                name, times[blocks/2], times[blocks*99/100], times.back(), sum);
}
int main() {
    measure<filter::Circuit<48000>>("Native");
    measure<filter::Oversampled48>("8x");
}
