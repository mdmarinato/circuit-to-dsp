// Fixed-OUT port of the SHA-pinned, nominal BMC011 Vult model.
// Host conversion follows Studio: 3 V/full-scale in, 11 V/full-scale out.
#include "DistrhoPlugin.hpp"
#include <algorithm>
#include <cmath>

START_NAMESPACE_DISTRHO

namespace {
constexpr double rate = 48000.0;
constexpr double inputVoltsPerScale = 3.0, outputVoltsPerScale = 11.0;
double clampVolts(double v) { return std::max(-11.0, std::min(v, 11.0)); }
inline double increment(double pot) {
    constexpr double drive = 10000.0, ground = 220.0, feedback = 330000.0;
    constexpr double sense = 100000.0, cap = 100e-9;
    return (ground * feedback /
            (4.0 * sense * cap * ((drive + ground) * (47000.0 + pot) + drive * ground))) / rate;
}
double triangle(double phase) {
    if (phase >= 1.0) phase -= 1.0;
    return (11.0 * 100000.0 / 330000.0) * (1.0 - 4.0 * std::abs(phase - 0.5));
}
double cell(double in, double inverted, double lfo) {
    const double current = in > lfo ? (11.0 - 0.47) / 120000.0 : 0.0;
    return clampVolts(-100000.0 * (current - 12.0 / 330000.0 + (lfo + inverted) / 100000.0));
}
double advance(double phase, double delta) {
    phase += delta;
    return phase >= 1.0 ? phase - 1.0 : phase;
}
}

class Bmc011Nominal final : public Plugin {
    double a = 0.0, b = 0.0, c = 0.0;
public:
    Bmc011Nominal() : Plugin(0, 0, 0) {}
    const char* getLabel() const override { return DISTRHO_PLUGIN_NAME; }
    const char* getMaker() const override { return DISTRHO_PLUGIN_BRAND; }
    const char* getLicense() const override { return "MIT"; }
    uint32_t getVersion() const override { return d_version(1, 0, 0); }
    int64_t getUniqueId() const override { return CIRCUIT_ID; }

    void activate() override { a = b = c = 0.0; }

    void run(const float** inputs, float** outputs, uint32_t frames) override {
        if (getSampleRate() != rate) {
            if (inputs[0] != outputs[0]) std::copy_n(inputs[0], frames, outputs[0]);
            return;
        }
        for (uint32_t i = 0; i < frames; ++i) {
            const double x = std::isfinite(inputs[0][i]) ? inputs[0][i] * inputVoltsPerScale : 0.0;
            const double inverted = clampVolts(-0.47 * x);
            const double summed = cell(x, inverted, triangle(a)) +
                                  cell(x, inverted, triangle(b + 0.23)) +
                                  cell(x, inverted, triangle(c + 0.51));
            outputs[0][i] = static_cast<float>(clampVolts(-(220000.0 / 330000.0) * summed) /
                                                outputVoltsPerScale);
            a = advance(a, increment(50000.0));
            b = advance(b, increment(200000.0));
            c = advance(c, increment(600000.0));
        }
    }
};
Plugin* createPlugin() { return new Bmc011Nominal(); }

END_NAMESPACE_DISTRHO
