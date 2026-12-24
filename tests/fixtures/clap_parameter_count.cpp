// Verify the actual ABI count before interpreting an external validator crash.
#include <distrho/src/clap/entry.h>
#include <distrho/src/clap/plugin-factory.h>
#include <distrho/src/clap/ext/params.h>
#include <dlfcn.h>
#include <iostream>
#include <string>

int main(int argc, char** argv) {
    if (argc != 3) return 1;
    void* module = dlopen(argv[1], RTLD_NOW | RTLD_LOCAL);
    if (!module) return 2;
    const auto* entry = static_cast<const clap_plugin_entry_t*>(dlsym(module, "clap_entry"));
    if (!entry || !entry->init(argv[1])) return 3;
    const auto* factory = static_cast<const clap_plugin_factory_t*>(entry->get_factory(CLAP_PLUGIN_FACTORY_ID));
    if (!factory || factory->get_plugin_count(factory) != 1) return 4;
    const auto* descriptor = factory->get_plugin_descriptor(factory, 0);
    if (!descriptor) return 5;
    const auto nop = [](const clap_host_t*) {};
    clap_host_t host{CLAP_VERSION, nullptr, "Local parameter-count probe", "Circuit2DSP",
        "https://github.com/mdmarinato/circuit-to-dsp", "1",
        [](const clap_host_t*, const char*) -> const void* { return nullptr; }, nop, nop, nop};
    const auto* plugin = factory->create_plugin(factory, &host, descriptor->id);
    if (!plugin || !plugin->init(plugin)) return 6;
    const auto* params = static_cast<const clap_plugin_params_t*>(plugin->get_extension(plugin, CLAP_EXT_PARAMS));
    if (!params) return 7;
    const auto count = params->count(plugin);
    plugin->destroy(plugin);
    entry->deinit();
    dlclose(module);
    std::cout << count << '\n';
    return count == std::stoul(argv[2]) ? 0 : 8;
}
