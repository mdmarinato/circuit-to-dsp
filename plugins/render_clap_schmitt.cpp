// Linux qualification host for a trusted, local mono Schmitt CLAP build.
#include <dlfcn.h>
#include <distrho/src/clap/entry.h>
#include <distrho/src/clap/ext/audio-ports.h>
#include <distrho/src/clap/ext/note-ports.h>
#include <distrho/src/clap/plugin-factory.h>
#include <distrho/src/clap/plugin-features.h>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iostream>
#include <limits>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

static void require(bool ok, const char* message) {
    if (!ok) throw std::runtime_error(message);
}

struct Midi {
    uint32_t frame;
    uint8_t status, data1, data2;
};

static void check_ports(const clap_plugin_t* p) {
    auto* audio = static_cast<const clap_plugin_audio_ports_t*>(p->get_extension(p, CLAP_EXT_AUDIO_PORTS));
    auto* notes = static_cast<const clap_plugin_note_ports_t*>(p->get_extension(p, CLAP_EXT_NOTE_PORTS));
    require(audio && audio->count(p, true) == 0 && audio->count(p, false) == 1,
            "Expected zero input audio ports and one output audio port.");
    clap_audio_port_info_t out{};
    require(audio->get(p, 0, false, &out) && out.channel_count == 1,
            "Expected mono audio output.");
    require(notes && notes->count(p, true) == 1 && notes->count(p, false) == 0,
            "Expected one note input and no note output.");
    clap_note_port_info_t in{};
    require(notes->get(p, 0, true, &in) && (in.supported_dialects & CLAP_NOTE_DIALECT_MIDI),
            "Expected MIDI dialect on note input port 0.");
}

int main(int argc, char** argv) {
    try {
        require(argc == 5, "Usage: render_clap_schmitt plugin.clap rate frames output.f32 < events.txt");
        const std::string rate_text = argv[2], frames_text = argv[3];
        require(rate_text == "32000" || rate_text == "44100" || rate_text == "48000" ||
                rate_text == "96000", "Use 32000, 44100, 48000, or 96000 Hz.");
        const int rate = std::stoi(rate_text);
        require(frames_text.find_first_not_of("0123456789") == std::string::npos,
                "Frame count must be a decimal integer.");
        const auto n = std::stoull(frames_text);
        require(n > 0 && n <= 2000000, "Frame count outside host test bounds.");
        const uint32_t frames = static_cast<uint32_t>(n);
        static_assert(sizeof(float) == 4 && std::numeric_limits<float>::is_iec559);
        std::vector<Midi> schedule;
        for (std::string line; std::getline(std::cin, line);) {
            if (line.find_first_not_of(" \t\r") == std::string::npos) continue;
            std::istringstream row(line);
            int64_t frame, status, data1, data2;
            std::string extra;
            require(bool(row >> frame >> status >> data1 >> data2) && !(row >> extra) &&
                    frame >= 0 && frame < frames && status >= 128 && status <= 239 &&
                    data1 >= 0 && data1 < 128 && data2 >= 0 && data2 < 128,
                    "Expected absolute frame and three decimal channel MIDI bytes on each line.");
            require(schedule.empty() || frame >= schedule.back().frame, "MIDI events must be sorted.");
            require(schedule.size() < 65536, "Too many MIDI events for the qualification host.");
            schedule.push_back({static_cast<uint32_t>(frame), static_cast<uint8_t>(status),
                                static_cast<uint8_t>(data1), static_cast<uint8_t>(data2)});
        }
        require(!std::cin.bad(), "Cannot read MIDI schedule.");
        void* module = dlopen(argv[1], RTLD_NOW | RTLD_LOCAL);
        if (!module) throw std::runtime_error(dlerror());
        const auto* entry = static_cast<const clap_plugin_entry_t*>(dlsym(module, "clap_entry"));
        require(entry && clap_version_is_compatible(entry->clap_version) && entry->init(argv[1]),
                "Cannot initialize CLAP entry.");
        const auto* factory = static_cast<const clap_plugin_factory_t*>(entry->get_factory(CLAP_PLUGIN_FACTORY_ID));
        require(factory && factory->get_plugin_count(factory) == 1, "Expected one CLAP instrument.");
        const auto* desc = factory->get_plugin_descriptor(factory, 0);
        require(desc && desc->id && desc->name && desc->features &&
                clap_version_is_compatible(desc->clap_version), "Invalid instrument descriptor.");
        bool is_instrument = false;
        for (const auto* f = desc->features; *f; ++f)
            if (std::strcmp(*f, CLAP_PLUGIN_FEATURE_INSTRUMENT) == 0) is_instrument = true;
        require(is_instrument, "Descriptor must advertise an instrument.");

        const auto noop = [](const clap_host_t*) {};
        clap_host_t host{CLAP_VERSION, nullptr, "Circuit2DSP MIDI oracle", "local",
            "https://github.com/mdmarinato/circuit-to-dsp", "1",
            [](const clap_host_t*, const char*) -> const void* { return nullptr; }, noop, noop, noop};
        auto instance = [&]() {
            const auto* p = factory->create_plugin(factory, &host, desc->id);
            require(p && p->init(p), "Cannot initialize CLAP instrument.");
            check_ports(p);
            return p;
        };
        auto render = [&](const clap_plugin_t* p, int sample_rate, uint32_t partition, uint32_t count,
                          const std::vector<Midi>& midi) {
            require(p->activate(p, sample_rate, 1, 512) && p->start_processing(p), "Cannot start CLAP processing.");
            std::vector<clap_event_midi_t> block_events;
            clap_input_events_t input{};
            input.ctx = &block_events;
            input.size = [](const clap_input_events_t* e) -> uint32_t {
                return static_cast<uint32_t>(static_cast<const std::vector<clap_event_midi_t>*>(e->ctx)->size());
            };
            input.get = [](const clap_input_events_t* e, uint32_t index) -> const clap_event_header_t* {
                const auto& items = *static_cast<const std::vector<clap_event_midi_t>*>(e->ctx);
                return index < items.size() ? &items[index].header : nullptr;
            };
            clap_output_events_t sent{};
            sent.try_push = [](const clap_output_events_t*, const clap_event_header_t*) { return false; };
            std::vector<float> audio(count, std::numeric_limits<float>::quiet_NaN());
            size_t cursor = 0;
            for (uint32_t pos = 0; pos < count;) {
                const uint32_t length = std::min(partition, count - pos);
                block_events.clear();
                while (cursor < midi.size() && midi[cursor].frame < pos + length) {
                    const auto& event = midi[cursor++];
                    clap_event_midi_t item{};
                    item.header = {sizeof(item), event.frame - pos, CLAP_CORE_EVENT_SPACE_ID, CLAP_EVENT_MIDI, 0};
                    item.port_index = 0;
                    item.data[0] = event.status;
                    item.data[1] = event.data1;
                    item.data[2] = event.data2;
                    block_events.push_back(item);
                }
                float* out = audio.data() + pos;
                clap_audio_buffer_t ob{&out, nullptr, 1, 0, 0};
                clap_process_t block{};
                block.steady_time = pos;
                block.frames_count = length;
                block.audio_outputs = &ob;
                block.audio_outputs_count = 1;
                block.in_events = &input;
                block.out_events = &sent;
                require(p->process(p, &block) != CLAP_PROCESS_ERROR, "CLAP processing failed.");
                pos += length;
            }
            require(cursor == midi.size(), "A scheduled MIDI event did not reach process().");
            require(std::all_of(audio.begin(), audio.end(), [](float x) { return std::isfinite(x); }),
                    "CLAP left a buffer unwritten or produced nonfinite output.");
            p->stop_processing(p);
            p->deactivate(p);
            return audio;
        };

        const auto* first = instance();
        const auto* second = instance();
        const auto output = render(first, rate, 64, frames, schedule);
        for (uint32_t part : {1u, 7u, 127u, 257u, 511u}) {
            if (render(first, rate, part, frames, schedule) != output)
                throw std::runtime_error("Audio differs at partition " + std::to_string(part) + ".");
        }
        require(render(second, rate, 511, frames, schedule) == output,
                "Independent instance does not match.");
        // Leave a held note through stop/deactivate even if the input schedule ended silent.
        const auto held = render(first, rate, 64, 1024, {{3, 0x90, 60, 100}});
        const auto silent = [](float x) { return x == 0.f; };
        if (rate != 32000)
            require(!std::all_of(held.begin(), held.end(), silent), "Held-note canary remained silent.");
        else
            require(std::all_of(held.begin(), held.end(), silent) &&
                    std::all_of(output.begin(), output.end(), silent),
                    "Unsupported sample rate must produce silence.");
        const auto after = render(first, rate, 127, 1024, {});
        require(std::all_of(after.begin(), after.end(), silent),
                "Held note leaked across deactivate/reactivate.");

        // Rebuild the table at a different rate on the same instance and
        // verify against an instance created at that rate. Then return.
        const int other_rate = rate == 96000 ? 44100 : 96000;
        const std::vector<Midi> canary{{3, 0x90, 69, 100}};
        const auto changed = render(first, other_rate, 127, 1024, canary);
        const auto* fresh = instance();
        require(render(fresh, other_rate, 257, 1024, canary) == changed &&
                !std::all_of(changed.begin(), changed.end(), silent),
                "Rate change did not rebuild tables correctly.");
        require(render(first, rate, 7, frames, schedule) == output,
                "Cannot return to the original sample rate.");
        fresh->destroy(fresh);

        first->destroy(first);
        second->destroy(second);
        entry->deinit();
        dlclose(module);
        std::ofstream pcm(argv[4], std::ios::binary | std::ios::trunc);
        for (float value : output) {
            uint32_t bits;
            std::memcpy(&bits, &value, 4);
            for (unsigned k = 0; k < 4; ++k) pcm.put(char((bits >> (8*k)) & 255));
        }
        pcm.close();
        require(bool(pcm), "Cannot write output PCM.");
        return 0;
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 2;
    }
}
