// Minimal Linux host to exercise generated bundles without a DAW.
#include <dlfcn.h>
#include <distrho/src/ladspa/ladspa.h>
#include <distrho/src/clap/entry.h>
#include <distrho/src/clap/plugin-factory.h>
#include <cassert>
#include <cmath>
#include <cstdio>
#include <vector>

void* symbol(const char* path, const char* name) {
    void* module = dlopen(path, RTLD_NOW | RTLD_LOCAL);
    if (!module) std::fprintf(stderr, "%s\n", dlerror());
    assert(module);
    void* address = dlsym(module, name);
    assert(address);
    return address;
}

void checkClap(const char* path) {
    auto* entry = static_cast<const clap_plugin_entry_t*>(symbol(path, "clap_entry"));
    assert(entry->init(path));
    auto* f = static_cast<const clap_plugin_factory_t*>(entry->get_factory(CLAP_PLUGIN_FACTORY_ID));
    assert(f && f->get_plugin_count(f) == 1);
    auto noop = [](const clap_host_t*) {};
    clap_host_t host{CLAP_VERSION, nullptr, "Circuit2DSP", "mdmarinato",
                     "https://github.com/mdmarinato/circuit2dsp", "1",
                     [](const clap_host_t*, const char*) -> const void* { return nullptr; },
                     noop, noop, noop};
    const auto* plugin = f->create_plugin(f, &host, f->get_plugin_descriptor(f, 0)->id);
    assert(plugin && plugin->init(plugin));
    assert(plugin->activate(plugin, 48000, 1, 512));
    assert(plugin->start_processing(plugin));
    std::vector<float> x(512), y(512);
    for (unsigned i = 0; i < x.size(); ++i) x[i] = .2f * std::sin(i * .1f);
    float *in = x.data(), *out = y.data();
    clap_audio_buffer_t inputs{&in, nullptr, 1}, outputs{&out, nullptr, 1};
    clap_input_events_t events{};
    events.size = [](const clap_input_events_t*) {return 0u;};
    clap_output_events_t sent{};
    sent.try_push = [](const clap_output_events_t*, const clap_event_header_t*) {return true;};
    clap_process_t block{};
    block.frames_count = x.size();
    block.audio_inputs_count = block.audio_outputs_count = 1;
    block.audio_inputs = &inputs;
    block.audio_outputs = &outputs;
    block.in_events = &events;
    block.out_events = &sent;
    assert(plugin->process(plugin, &block) != CLAP_PROCESS_ERROR);
    float power = 0;
    for (float value : y) power += value * value;
    assert(std::isfinite(power) && power > .001f && y != x);
    plugin->stop_processing(plugin);
    plugin->deactivate(plugin);
    plugin->destroy(plugin);
    entry->deinit();
}

int main(int argc, char** argv) {
    assert(argc == 4);
    symbol(argv[1], "GetPluginFactory");
    checkClap(argv[2]);
    auto descriptor = reinterpret_cast<LADSPA_Descriptor_Function>(symbol(argv[3], "ladspa_descriptor"));
    const auto* d = descriptor(0);
    assert(d && d->PortCount == 5);
    for (unsigned rate : {48000u, 44100u}) {
        std::vector<float> input(4096), output(4096), first;
        for (size_t i = 0; i < input.size(); ++i) input[i] = 0.25f * std::sin(i * .083f);
        auto instance = d->instantiate(d, rate);
        assert(instance);
        float wet = 1.f;
        for (unsigned i = 0; i < d->PortCount; ++i) {
            auto flags = d->PortDescriptors[i];
            auto* ptr = LADSPA_IS_PORT_CONTROL(flags) ? &wet :
                LADSPA_IS_PORT_INPUT(flags) ? input.data() : output.data();
            d->connect_port(instance, i, ptr);
        }
        for (int pass = 0; pass < 2; ++pass) {
            if (d->activate) d->activate(instance);
            d->run(instance, input.size());
            if (d->deactivate) d->deactivate(instance);
            float power = 0;
            for (float sample : output) {
                assert(std::isfinite(sample) && std::abs(sample) <= 1.f);
                power += sample * sample;
            }
            assert(power > 0.001f && (output == input) == (rate != 48000));
            if (!pass) first = output;
            else assert(first == output);
        }
        d->cleanup(instance);
    }
    std::puts("VST3 entry, CLAP and LADSPA signal, reset and sample-rate bypass passed.");
}
