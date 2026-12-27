// Independent headless CLAP host; no processor or audio calls.
#include <distrho/src/clap/entry.h>
#include <distrho/src/clap/plugin-factory.h>
#include <distrho/src/clap/ext/params.h>
#include <distrho/src/clap/ext/state.h>
#include <algorithm>
#include <cassert>
#include <clocale>
#include <cstring>
#include <dlfcn.h>
#include <iostream>
#include <vector>

struct Instance {
    void* module;
    const clap_plugin_entry_t* entry;
    const clap_plugin_t* plugin;
    const clap_plugin_params_t* params;
    const clap_plugin_state_t* state;
    explicit Instance(const char* path) {
        module = dlopen(path, RTLD_NOW | RTLD_LOCAL);
        assert(module);
        entry = static_cast<const clap_plugin_entry_t*>(dlsym(module, "clap_entry"));
        assert(entry && entry->init(path));
        const auto* factory = static_cast<const clap_plugin_factory_t*>(entry->get_factory(CLAP_PLUGIN_FACTORY_ID));
        assert(factory && factory->get_plugin_count(factory) == 1);
        const auto* desc = factory->get_plugin_descriptor(factory, 0);
        assert(desc);
        static const auto nop = [](const clap_host_t*) {};
        static const clap_host_t host{CLAP_VERSION, nullptr, "Legacy-state host", "Circuit2DSP",
            "https://github.com/mdmarinato/circuit-to-dsp", "1",
            [](const clap_host_t*, const char*) -> const void* { return nullptr; }, nop, nop, nop};
        plugin = factory->create_plugin(factory, &host, desc->id);
        assert(plugin && plugin->init(plugin));
        params = static_cast<const clap_plugin_params_t*>(plugin->get_extension(plugin, CLAP_EXT_PARAMS));
        state = static_cast<const clap_plugin_state_t*>(plugin->get_extension(plugin, CLAP_EXT_STATE));
        assert(params && state);
    }
    ~Instance() {
        plugin->destroy(plugin);
        entry->deinit();
        dlclose(module);
    }

    std::vector<char> save() const {
        std::vector<char> bytes;
        const clap_ostream_t output{&bytes,
            [](const clap_ostream_t* output, const void* data, uint64_t size) -> int64_t {
                auto& bytes = *static_cast<std::vector<char>*>(output->ctx);
                const auto* first = static_cast<const char*>(data);
                bytes.insert(bytes.end(), first, first + size);
                return static_cast<int64_t>(size);
            }};
        assert(state->save(plugin, &output));
        return bytes;
    }

    bool load(const std::vector<char>& bytes, size_t limit, size_t chunk, bool failedRead = false) const {
        struct Reader {
            const std::vector<char>& bytes;
            size_t limit, chunk, offset;
            bool failedRead;
        } reader{bytes, limit, chunk, 0, failedRead};
        const clap_istream_t input{&reader,
            [](const clap_istream_t* input, void* data, uint64_t size) -> int64_t {
                auto& r = *static_cast<Reader*>(input->ctx);
                if (r.offset == r.limit) return r.failedRead ? -1 : 0;
                const size_t n = std::min({static_cast<size_t>(size), r.chunk, r.limit - r.offset});
                std::memcpy(data, r.bytes.data() + r.offset, n);
                r.offset += n;
                return static_cast<int64_t>(n);
            }};
        return state->load(plugin, &input);
    }

    void set(uint32_t index, double value) const {
        clap_param_info_t info{};
        assert(params->get_info(plugin, index, &info));
        clap_event_param_value_t event{};
        event.header = {sizeof(event), 0, CLAP_CORE_EVENT_SPACE_ID, CLAP_EVENT_PARAM_VALUE, 0};
        event.param_id = info.id;
        event.note_id = event.port_index = event.channel = event.key = -1;
        event.value = value;
        const clap_input_events_t in{&event,
            [](const clap_input_events_t*) -> uint32_t { return 1; },
            [](const clap_input_events_t* in, uint32_t i) -> const clap_event_header_t* {
                return i == 0 ? &static_cast<clap_event_param_value_t*>(in->ctx)->header : nullptr;
            }};
        const clap_output_events_t out{nullptr,
            [](const clap_output_events_t*, const clap_event_header_t*) { return true; }};
        params->flush(plugin, &in, &out);
        double observed = -1;
        assert(params->get_value(plugin, info.id, &observed) && observed == static_cast<float>(value));
    }
};

int main(int argc, char** argv) {
    assert(argc == 3);
    Instance legacy(argv[1]), guarded(argv[2]);
    assert(std::strcmp(legacy.plugin->desc->id, guarded.plugin->desc->id) == 0);
    const uint32_t count = legacy.params->count(legacy.plugin);
    assert(count == guarded.params->count(guarded.plugin) && (count == 0 || count == 3));
    const auto initial = guarded.save();
    assert(initial == legacy.save());
    if (count != 0) {
        legacy.set(0, 1e-7);
        legacy.set(1, 0.72);
        legacy.set(2, 2.0);
    }
    const auto old = legacy.save();
    assert(count == 0 || old != initial);
    for (size_t n = 0; n < old.size(); ++n) {
        assert(!guarded.load(old, n, 3));
        assert(guarded.save() == initial);
    }
    assert(!guarded.load(old, old.size(), 4, true));
    assert(guarded.save() == initial);
    for (const size_t chunk : {1u, 7u, 512u}) {
        assert(guarded.load(initial, initial.size(), chunk));
        assert(guarded.load(old, old.size(), chunk));
        assert(guarded.save() == old);
    }
    assert(legacy.load(old, old.size(), 16));
    assert(legacy.save() == old);
    std::cout << count << " parameters: " << old.size()
              << " incomplete reads rejected; full legacy restore preserves bytes\n";
}
