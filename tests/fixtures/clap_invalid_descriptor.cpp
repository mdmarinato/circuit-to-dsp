// Negative metadata specimen for a local protocol validator; no DSP or instance.
#include <distrho/src/clap/entry.h>
#include <distrho/src/clap/plugin-factory.h>
#include <cstring>

namespace {
const char* features[] = {nullptr};
const clap_plugin_descriptor_t descriptor = {
    CLAP_VERSION, "", "Local invalid descriptor", "", "", "", "", "1", "", features
};
const clap_plugin_factory_t factory = {
    [](const clap_plugin_factory_t*) -> uint32_t { return 1; },
    [](const clap_plugin_factory_t*, uint32_t index) -> const clap_plugin_descriptor_t* {
        return index == 0 ? &descriptor : nullptr;
    },
    [](const clap_plugin_factory_t*, const clap_host_t*, const char*) -> const clap_plugin_t* {
        return nullptr;
    }
};
}
extern "C" CLAP_EXPORT const clap_plugin_entry_t clap_entry = {
    CLAP_VERSION,
    [](const char*) { return true; },
    []() {},
    [](const char* id) -> const void* { return std::strcmp(id, CLAP_PLUGIN_FACTORY_ID) ? nullptr : &factory; }
};
