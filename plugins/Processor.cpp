// Each channel owns its circuit history. Gain controls are shared across the pair.
#include "DistrhoPlugin.hpp"
#include "circuit.h"
#include <algorithm>
#include <cmath>

START_NAMESPACE_DISTRHO

class CircuitPlugin final : public Plugin {
    float target[3] = {1.f, 1.f, 1.f};
    float smooth[3]{};
#if CIRCUIT_HAS_STATE
    Circuit_process_type state[DISTRHO_PLUGIN_NUM_INPUTS]{};
#endif
public:
    CircuitPlugin() : Plugin(3, 0, 0) {}
    const char* getLabel() const override { return DISTRHO_PLUGIN_NAME; }
    const char* getMaker() const override { return DISTRHO_PLUGIN_BRAND; }
    const char* getLicense() const override { return "MIT"; }
    uint32_t getVersion() const override { return d_version(1, 1, 0); }
    int64_t getUniqueId() const override { return CIRCUIT_ID; }

    void initParameter(uint32_t index, Parameter& p) override {
        const char* names[] = {"Wet", "Input gain", "Output gain"};
        const char* symbols[] = {"wet", "input_gain", "output_gain"};
        p.hints = kParameterIsAutomatable;
        p.name = names[index];
        p.symbol = symbols[index];
        p.ranges.min = 0;
        p.ranges.max = index == 0 ? 1.f : 2.f;
        p.ranges.def = 1;
    }
    float getParameterValue(uint32_t i) const override { return target[i]; }
    void setParameterValue(uint32_t i, float value) override {
        target[i] = std::max(0.f, std::min(i == 0 ? 1.f : 2.f, value));
    }
    void activate() override {
#if CIRCUIT_HAS_STATE
        for (auto& channel : state) Circuit_process_init(channel);
#endif
        std::copy_n(target, 3, smooth);
    }
    void run(const float** inputs, float** outputs, uint32_t frames) override {
        if (getSampleRate() != 48000.0) {
            for (int c = 0; c < DISTRHO_PLUGIN_NUM_INPUTS; ++c)
                if (inputs[c] != outputs[c]) std::copy_n(inputs[c], frames, outputs[c]);
            return;
        }
        for (uint32_t i = 0; i < frames; ++i) {
            for (int p = 0; p < 3; ++p) smooth[p] += (target[p] - smooth[p]) * .005f;
            for (int c = 0; c < DISTRHO_PLUGIN_NUM_INPUTS; ++c) {
                const float dry = inputs[c][i];
                const float x = dry * smooth[1];
#if CIRCUIT_HAS_STATE
                const float y = Circuit_process(state[c], x);
#else
                const float y = Circuit_process(x);
#endif
                const float sample = (dry + smooth[0] * (y - dry)) * smooth[2];
                outputs[c][i] = std::isfinite(sample) ? std::max(-1.f, std::min(1.f, sample)) : 0.f;
            }
        }
    }
};
Plugin* createPlugin() { return new CircuitPlugin(); }

END_NAMESPACE_DISTRHO
