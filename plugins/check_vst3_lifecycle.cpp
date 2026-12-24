// Opt-in lifetime probe for the trusted, pinned mono leveler VST3.
#include <dlfcn.h>
#include <array>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <travesty/audio_processor.h>
#include <travesty/component.h>
#include <travesty/edit_controller.h>
#include <travesty/factory.h>

static void require(bool value, const char* step)
{
    if (!value) {
        std::fprintf(stderr, "lifecycle check failed: %s\n", step);
        std::exit(1);
    }
}

template<class T>
static T symbol(void* module, const char* name)
{
    void* address = dlsym(module, name);
    require(address != nullptr, name);
    return reinterpret_cast<T>(address);
}

static bool unexpectedParamOutput = false;

static void lifecycle(void* module, bool retainProcessor, bool retainController)
{
    using GetFactory = void* (*)();
    auto** factory = static_cast<v3_plugin_factory**>(symbol<GetFactory>(module, "GetPluginFactory")());
    require(factory && *factory, "factory");
    require(v3_cpp_obj(factory)->num_classes(factory) == 1, "single component");
    v3_class_info info{};
    require(v3_cpp_obj(factory)->get_class_info(factory, 0, &info) == V3_OK, "class info");
    require(std::strcmp(info.name, "C2tworeservoirleveler5160d68d") == 0, "owned leveler class");
    void* object = nullptr;
    require(v3_cpp_obj(factory)->create_instance(factory, info.class_id, v3_component_iid,
                                                &object) == V3_OK && object, "instantiate");
    auto** component = static_cast<v3_component**>(object);
    require(v3_cpp_obj_initialize(component, nullptr) == V3_OK, "initialize");

    v3_audio_processor** processor = nullptr;
    v3_edit_controller** controller = nullptr;
    require(v3_cpp_obj_query_interface(component, v3_audio_processor_iid, &processor) == V3_OK &&
            processor, "audio child");
    require(v3_cpp_obj_query_interface(component, v3_edit_controller_iid, &controller) == V3_OK &&
            controller, "controller child");
    auto* comp = v3_cpp_obj(component);
    auto* proc = v3_cpp_obj(processor);
    v3_process_setup setup{V3_REALTIME, V3_SAMPLE_32, 64, 48000.};
    require(proc->setup_processing(processor, &setup) == V3_OK, "setup");
    require(comp->activate_bus(component, V3_AUDIO, V3_INPUT, 0, true) == V3_OK, "activate input");
    require(comp->activate_bus(component, V3_AUDIO, V3_OUTPUT, 0, true) == V3_OK, "activate output");
    require(comp->set_active(component, true) == V3_OK, "activate component");
    require(proc->set_processing(processor, true) == V3_OK, "start processing");

    std::array<float, 64> input{}, output{};
    output.fill(1.f);
    float* in = input.data();
    float* out = output.data();
    v3_audio_bus_buffers inBus{}, outBus{};
    inBus.num_channels = outBus.num_channels = 1;
    inBus.channel_buffers_32 = &in;
    outBus.channel_buffers_32 = &out;
    v3_process_data block{};
    block.process_mode = V3_REALTIME;
    block.symbolic_sample_size = V3_SAMPLE_32;
    block.nframes = 64;
    block.num_input_buses = block.num_output_buses = 1;
    block.inputs = &inBus;
    block.outputs = &outBus;
    v3_param_changes_cpp changes{};
    changes.changes.get_param_count = [](void*) -> int32_t { return 0; };
    changes.changes.get_param_data = [](void*, int32_t) -> v3_param_value_queue** { return nullptr; };
    changes.changes.add_param_data = [](void*, const v3_param_id*, int32_t*) -> v3_param_value_queue** {
        unexpectedParamOutput = true;
        return nullptr;
    };
    auto* outputParameters = static_cast<v3_param_changes*>(static_cast<void*>(&changes));
    block.output_params = &outputParameters;
    unexpectedParamOutput = false;
    require(proc->process(processor, &block) == V3_OK, "process silence");
    require(!unexpectedParamOutput, "unexpected output parameter on empty block");
    for (float sample : output)
        require(sample == 0.f, "zero output");

    require(proc->set_processing(processor, false) == V3_OK, "stop processing");
    require(comp->set_active(component, false) == V3_OK, "deactivate component");
    if (!retainProcessor)
        require(v3_cpp_obj_unref(processor) == 0, "release audio child");
    if (!retainController)
        require(v3_cpp_obj_unref(controller) == 0, "release controller child");
    require(v3_cpp_obj_terminate(component) == V3_OK, "terminate");
    require(v3_cpp_obj_unref(component) == 0, "release component");
    // Controlled negatives leave one reference for DPF's documented
    // deferred cleanup. Never dereference a child after releasing its parent.
    require(v3_cpp_obj_unref(factory) == 0, "release factory");
}

int main(int argc, char** argv)
{
    require(argc == 3, "usage: probe MODULE clean|retain-processor|retain-controller");
    const bool retainProcessor = std::strcmp(argv[2], "retain-processor") == 0;
    const bool retainController = std::strcmp(argv[2], "retain-controller") == 0;
    const bool clean = std::strcmp(argv[2], "clean") == 0;
    require(clean || retainProcessor || retainController, "invalid mode");
    void* module = dlopen(argv[1], RTLD_NOW | RTLD_LOCAL);
    if (!module)
        std::fprintf(stderr, "%s\n", dlerror());
    require(module, "dlopen");
    require(symbol<bool (*)(void*)>(module, "ModuleEntry")(module), "module entry");
    const int count = clean ? 32 : 1;
    for (int i = 0; i < count; ++i)
        lifecycle(module, retainProcessor, retainController);
    require(symbol<bool (*)()>(module, "ModuleExit")(), "module exit");
    require(dlclose(module) == 0, "dlclose");
    std::printf("%s: %d lifecycle(s) completed\n", argv[2], count);
}
