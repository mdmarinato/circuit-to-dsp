// Linux CLAP host. Verify the X11 editor and a round trip across instances.
#include <dlfcn.h>
#include <distrho/src/clap/entry.h>
#include <distrho/src/clap/plugin-factory.h>
#include <cassert>
#include <cmath>
#include <cstdio>
#include <vector>

#include <distrho/src/clap/ext/gui.h>
#include <distrho/src/clap/ext/params.h>
#include <distrho/src/clap/ext/state.h>
#include <cstring>
#include <distrho/src/clap/ext/timer-support.h>
#include <X11/Xlib.h>
void* symbol(const char* path, const char* name) {
    void* module = dlopen(path, RTLD_NOW | RTLD_LOCAL);
    if (!module)
        std::fprintf(stderr, "%s\n", dlerror());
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
    clap_host_t host{CLAP_VERSION,
                     nullptr,
                     "Circuit2DSP",
                     "mdmarinato",
                     "https://github.com/mdmarinato/circuit2dsp",
                     "1",
                     [](const clap_host_t*, const char* id) -> const void* {
                         static const clap_host_gui_t g{
                             [](const clap_host_t*) {},
                             [](const clap_host_t*, uint32_t, uint32_t) { return true; },
                             [](const clap_host_t*) { return true; },
                             [](const clap_host_t*) { return true; },
                             [](const clap_host_t*, bool) {}};
                         static const clap_host_timer_support_t timer{
                             [](const clap_host_t*, uint32_t, clap_id* pid) {
                                 *pid = 2;
                                 return true;
                             },
                             [](const clap_host_t*, clap_id) { return true; }};
                         if (!strcmp(id, CLAP_EXT_GUI))
                             return &g;
                         if (!strcmp(id, CLAP_EXT_TIMER_SUPPORT))
                             return &timer;
                         return nullptr;
                     },
                     noop,
                     noop,
                     noop};
    const auto* plugin = f->create_plugin(f, &host, f->get_plugin_descriptor(f, 0)->id);
    assert(plugin && plugin->init(plugin));

    auto* gui = static_cast<const clap_plugin_gui_t*>(plugin->get_extension(plugin, CLAP_EXT_GUI));
    auto* params =
        static_cast<const clap_plugin_params_t*>(plugin->get_extension(plugin, CLAP_EXT_PARAMS));
    auto* state =
        static_cast<const clap_plugin_state_t*>(plugin->get_extension(plugin, CLAP_EXT_STATE));
    assert(gui && state && params && params->count(plugin) == 3);
    auto* display = XOpenDisplay(nullptr);
    assert(display && gui->is_api_supported(plugin, "x11", false));
    clap_window_t win{};
    win.api = "x11";
    win.x11 = XCreateSimpleWindow(display, DefaultRootWindow(display), 0, 0, 830, 650, 0, 0, 0);
    XMapWindow(display, win.x11);
    XSync(display, False);
    for (int i = 0; i < 2; i++) {
        assert(gui->create(plugin, "x11", false));
        uint32_t w = 0, h = 0;
        assert(gui->get_size(plugin, &w, &h) && w && h);
        assert(gui->set_parent(plugin, &win));
        assert(gui->show(plugin));
        XSync(display, False);
        Window root, parent, *children = nullptr;
        unsigned count = 0;
        assert(XQueryTree(display, win.x11, &root, &parent, &children, &count) && count);
        XFree(children);
        printf("Editor %d, %u x %u, %u children\n", i + 1, w, h, count);
        gui->hide(plugin);
        gui->destroy(plugin);
    }
    clap_param_info_t info{};
    assert(params->get_info(plugin, 2, &info));
    assert(strcmp(info.name, "Output gain") == 0);
    clap_event_param_value_t gain{};
    gain.header.size = sizeof(gain);
    gain.header.type = CLAP_EVENT_PARAM_VALUE;
    gain.param_id = info.id;
    gain.value = 0.25;
    gain.cookie = info.cookie;
    gain.port_index = gain.key = gain.channel = gain.note_id = -1;
    clap_input_events_t events{};
    events.ctx = &gain;
    events.size = [](const clap_input_events_t*) { return 1u; };
    events.get = [](const clap_input_events_t* e, uint32_t) {
        return static_cast<const clap_event_header_t*>(e->ctx);
    };
    clap_output_events_t sent{};
    sent.try_push = [](const clap_output_events_t*, const clap_event_header_t*) { return true; };
    params->flush(plugin, &events, &sent);
    double value = 0;
    assert(params->get_value(plugin, info.id, &value) && std::abs(value - 0.25) < 1e-5);
    std::vector<char> saved;
    clap_ostream_t out{&saved,
                       [](const clap_ostream_t* out, const void* data, uint64_t size) -> int64_t {
                           auto& b = *static_cast<std::vector<char>*>(out->ctx);
                           auto p = static_cast<const char*>(data);
                           b.insert(b.end(), p, p + size);
                           return size;
                       }};
    assert(state->save(plugin, &out) && !saved.empty());
    plugin->destroy(plugin);
    plugin = f->create_plugin(f, &host, f->get_plugin_descriptor(f, 0)->id);
    assert(plugin && plugin->init(plugin));
    params =
        static_cast<const clap_plugin_params_t*>(plugin->get_extension(plugin, CLAP_EXT_PARAMS));
    state = static_cast<const clap_plugin_state_t*>(plugin->get_extension(plugin, CLAP_EXT_STATE));
    clap_istream_t input{&saved,
                         [](const clap_istream_t* in, void* data, uint64_t size) -> int64_t {
                             auto& b = *static_cast<std::vector<char>*>(in->ctx);
                             size = std::min(size, b.size());
                             if (size)
                                 memcpy(data, b.data(), size);
                             b.erase(b.begin(), b.begin() + size);
                             return size;
                         }};
    assert(state->load(plugin, &input));
    assert(params->get_value(plugin, info.id, &value) && std::abs(value - .25) < 1e-5);
    printf("New instance restored %s at %.2f\n", info.name, value);
    plugin->destroy(plugin);
    entry->deinit();
    XDestroyWindow(display, win.x11);
    XCloseDisplay(display);
}
int main(int argc, char** argv) {
    assert(argc == 2);
    checkClap(argv[1]);
}
