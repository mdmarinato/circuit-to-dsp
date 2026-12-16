// One instance per track. The generated circuit owns all of its history.
#include "DistrhoPlugin.hpp"
#include "circuit.h"
#include <algorithm>
#include <cmath>

START_NAMESPACE_DISTRHO

class CircuitPlugin final : public Plugin {
    float wet = 1.0f;
    float mix = 1.0f;
#if CIRCUIT_HAS_STATE
    Circuit_process_type state{};
#endif
public:
    CircuitPlugin() : Plugin(1, 0, 0) {}
    const char* getLabel() const override { return DISTRHO_PLUGIN_NAME; }
    const char* getMaker() const override { return DISTRHO_PLUGIN_BRAND; }
    const char* getLicense() const override { return "MIT"; }
    uint32_t getVersion() const override { return d_version(1, 0, 0); }
    int64_t getUniqueId() const override { return CIRCUIT_ID; }

    void initParameter(uint32_t, Parameter& p) override {
        p.hints = kParameterIsAutomatable;
        p.name = "Wet";
        p.symbol = "wet";
        p.ranges.min = 0;
        p.ranges.max = p.ranges.def = 1;
    }
    float getParameterValue(uint32_t) const override { return wet; }
    void setParameterValue(uint32_t, float value) override {
        wet = std::max(0.f, std::min(1.f, value));
    }
    void activate() override {
#if CIRCUIT_HAS_STATE
        Circuit_process_init(state);
#endif
        mix = wet;
    }
    void run(const float** inputs, float** outputs, uint32_t frames) override {
        if (getSampleRate() != 48000.0) {
            if (inputs[0] != outputs[0])
                std::copy_n(inputs[0], frames, outputs[0]);
            return;
        }
        for (uint32_t i = 0; i < frames; ++i) {
            const float x = inputs[0][i];
#if CIRCUIT_HAS_STATE
            const float y = Circuit_process(state, x);
#else
            const float y = Circuit_process(x);
#endif
            mix += (wet - mix) * 0.005f;
            const float sample = x + mix * (y - x);
            outputs[0][i] = std::isfinite(sample) ? std::max(-1.f, std::min(1.f, sample)) : 0.f;
        }
    }
};
Plugin* createPlugin() { return new CircuitPlugin(); }

END_NAMESPACE_DISTRHO
