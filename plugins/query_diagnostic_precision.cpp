// Query actual owned diagnostic module precision support only; no audio process calls.
#include "diagnostic_host_io.hpp"
#include <dlfcn.h>
#if defined(C2_QUERY_CLAP)
#include <distrho/src/clap/entry.h>
#include <distrho/src/clap/plugin-factory.h>
#include <distrho/src/clap/ext/audio-ports.h>
#elif defined(C2_QUERY_VST3)
#include <travesty/audio_processor.h>
#include <travesty/component.h>
#include <travesty/factory.h>
#else
#error Explicit diagnostic ABI required
#endif

template<class T> T symbol(void* module,const char* name) {
    void* address=dlsym(module,name);require(address,name);
    return reinterpret_cast<T>(address);
}
int main(int argc,char** argv) {
    try {
        require(argc==2,"owned diagnostic module required");
        void* module=dlopen(argv[1],RTLD_NOW|RTLD_LOCAL);require(module,"dlopen");
#if defined(C2_QUERY_CLAP)
        auto* entry=static_cast<const clap_plugin_entry_t*>(dlsym(module,"clap_entry"));
        require(entry&&entry->init(argv[1]),"entry");
        auto* factory=static_cast<const clap_plugin_factory_t*>(entry->get_factory(CLAP_PLUGIN_FACTORY_ID));
        require(factory&&factory->get_plugin_count(factory)==1,"factory");
        auto* desc=factory->get_plugin_descriptor(factory,0);
        require(desc&&desc->name&&std::strncmp(desc->name,"C2Diag",6)==0,"owned diagnostic descriptor");
        const auto noop=[](const clap_host_t*){};
        clap_host_t host{CLAP_VERSION,nullptr,"precision query","local","https://github.com/mdmarinato/circuit-to-dsp","1",
            [](const clap_host_t*,const char*)->const void*{return nullptr;},noop,noop,noop};
        auto* plugin=factory->create_plugin(factory,&host,desc->id);require(plugin&&plugin->init(plugin),"plugin init");
        auto* ports=static_cast<const clap_plugin_audio_ports_t*>(plugin->get_extension(plugin,CLAP_EXT_AUDIO_PORTS));
        require(ports,"audio ports");
        for(bool is_input:{true,false}){
            clap_audio_port_info_t info{};
            require(ports->count(plugin,is_input)==1&&ports->get(plugin,0,is_input,&info),"port");
            std::cout<<(is_input?"input ":"output ")<<info.channel_count<<" "<<info.flags<<" "
                <<bool(info.flags&CLAP_AUDIO_PORT_SUPPORTS_64BITS)<<"\n";
        }
        plugin->destroy(plugin);entry->deinit();require(dlclose(module)==0,"dlclose");
#elif defined(C2_QUERY_VST3)
        require(symbol<bool(*)(void*)>(module,"ModuleEntry")(module),"module entry");
        auto** factory=static_cast<v3_plugin_factory**>(symbol<void*(*)()>(module,"GetPluginFactory")());
        require(factory&&*factory&&v3_cpp_obj(factory)->num_classes(factory)==1,"factory");
        v3_class_info info{};require(v3_cpp_obj(factory)->get_class_info(factory,0,&info)==V3_OK,"class info");
        require(std::strncmp(info.name,"C2Diag",6)==0,"owned diagnostic class");
        void* object=nullptr;
        require(v3_cpp_obj(factory)->create_instance(factory,info.class_id,v3_component_iid,&object)==V3_OK&&object,"instantiate");
        auto** component=static_cast<v3_component**>(object);
        require(v3_cpp_obj_initialize(component,nullptr)==V3_OK,"initialize");
        v3_audio_processor** processor=nullptr;
        require(v3_cpp_obj_query_interface(component,v3_audio_processor_iid,&processor)==V3_OK&&processor,"processor");
        for(const int direction:{V3_INPUT,V3_OUTPUT}){
            v3_bus_info bus{};
            require(v3_cpp_obj(component)->get_bus_count(component,V3_AUDIO,direction)==1&&
                    v3_cpp_obj(component)->get_bus_info(component,V3_AUDIO,direction,0,&bus)==V3_OK,"port");
            std::cout<<(direction==V3_INPUT?"input ":"output ")<<bus.channel_count<<"\n";
        }
        const auto r32=v3_cpp_obj(processor)->can_process_sample_size(processor,V3_SAMPLE_32);
        const auto r64=v3_cpp_obj(processor)->can_process_sample_size(processor,V3_SAMPLE_64);
        std::cout<<"sample32 "<<r32<<" "<<(r32==V3_OK)<<"\n";
        std::cout<<"sample64 "<<r64<<" "<<(r64==V3_OK)<<"\n";
        require(v3_cpp_obj_unref(processor)==0,"release processor");
        require(v3_cpp_obj_terminate(component)==V3_OK,"terminate");
        require(v3_cpp_obj_unref(component)==0,"release component");
        require(v3_cpp_obj_unref(factory)==0,"release factory");
        require(symbol<bool(*)()>(module,"ModuleExit")(),"module exit");
        require(dlclose(module)==0,"dlclose");
#endif
        return 0;
    } catch(const std::exception& e){std::cerr<<e.what()<<"\n";return 2;}
}
