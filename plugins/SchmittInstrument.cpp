#include "DistrhoPlugin.hpp"
#include <algorithm>

extern "C" {
struct SchmittMidi;
SchmittMidi* schmitt_midi_create();
void schmitt_midi_destroy(SchmittMidi*);
int schmitt_midi_activate(SchmittMidi*, double);
void schmitt_midi_event(SchmittMidi*, unsigned, unsigned, unsigned);
float schmitt_midi_next(SchmittMidi*);
}

START_NAMESPACE_DISTRHO

class SchmittInstrument final : public Plugin {
    SchmittMidi* const voice = schmitt_midi_create();
    bool ready = false;
public:
    SchmittInstrument() : Plugin(0, 0, 0) {}
    ~SchmittInstrument() override { schmitt_midi_destroy(voice); }
    const char* getLabel() const override { return DISTRHO_PLUGIN_NAME; }
    const char* getMaker() const override { return DISTRHO_PLUGIN_BRAND; }
    const char* getLicense() const override { return "MIT"; }
    uint32_t getVersion() const override { return d_version(1, 0, 0); }
    int64_t getUniqueId() const override { return CIRCUIT_ID; }
    void activate() override { ready = schmitt_midi_activate(voice, getSampleRate()); }
    void run(const float**, float** outputs, uint32_t frames,
             const MidiEvent* events, uint32_t count) override {
        if (!ready) {
            std::fill_n(outputs[0], frames, 0.f);
            return;
        }
        uint32_t pos = 0;
        for (uint32_t i = 0; i < count; ++i) {
            const auto& e = events[i];
            if (e.frame >= frames || e.frame < pos || e.size != 3) continue;
            for (; pos < e.frame; ++pos) outputs[0][pos] = schmitt_midi_next(voice);
            schmitt_midi_event(voice, e.data[0], e.data[1], e.data[2]);
        }
        for (; pos < frames; ++pos) outputs[0][pos] = schmitt_midi_next(voice);
    }
};
Plugin* createPlugin() { return new SchmittInstrument(); }

END_NAMESPACE_DISTRHO
