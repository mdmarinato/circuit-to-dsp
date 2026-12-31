// Raw diagnostic-only CLAP host; caller verifies owned build receipt before loading.
#include "diagnostic_host_io.hpp"
#include <distrho/src/clap/entry.h>
#include <distrho/src/clap/plugin-factory.h>
#include <distrho/src/clap/ext/audio-ports.h>
#include <distrho/src/clap/ext/latency.h>
#include <dlfcn.h>

int main(int argc,char** argv) {
    try {
        const DiagnosticInput d(argc,argv);
        void* module=dlopen(argv[1],RTLD_NOW|RTLD_LOCAL); require(module,"dlopen");
        auto* entry=static_cast<const clap_plugin_entry_t*>(dlsym(module,"clap_entry"));
        require(entry&&entry->init(argv[1]),"entry");
        auto* factory=static_cast<const clap_plugin_factory_t*>(entry->get_factory(CLAP_PLUGIN_FACTORY_ID));
        require(factory&&factory->get_plugin_count(factory)==1,"factory");
        auto* descriptor=factory->get_plugin_descriptor(factory,0); require(descriptor,"descriptor");
        const auto noop=[](const clap_host_t*){};
        static const clap_host_latency_t latency{noop};
        bool restart=false;
        clap_host_t host{CLAP_VERSION,&restart,"C2 diagnostic raw","local","https://github.com/mdmarinato/circuit-to-dsp","1",
            [](const clap_host_t*,const char* id)->const void*{return std::strcmp(id,CLAP_EXT_LATENCY)==0?&latency:nullptr;},
            [](const clap_host_t* h){*static_cast<bool*>(h->host_data)=true;},noop,noop};
        auto* p=factory->create_plugin(factory,&host,descriptor->id); require(p&&p->init(p),"plugin init");
        auto* ports=static_cast<const clap_plugin_audio_ports_t*>(p->get_extension(p,CLAP_EXT_AUDIO_PORTS));
        auto* reported=static_cast<const clap_plugin_latency_t*>(p->get_extension(p,CLAP_EXT_LATENCY));
        require(ports&&reported,"ports and latency extensions");
        for(bool is_input:{false,true}) {
            clap_audio_port_info_t info{};
            require(ports->count(p,is_input)==1&&ports->get(p,0,is_input,&info)&&info.channel_count==(is_input?d.channels:d.outputs),"channel count");
        }
        CallbackCost cost;
        auto activate=[&](unsigned rate,unsigned delay){
            restart=false;
            require(p->activate(p,rate,1,512),"activate");
            require(reported->get(p)==delay,"latency mismatch");
            require(p->start_processing(p),"start");
        };
        auto deactivate=[&](){p->stop_processing(p);p->deactivate(p);};
        auto render=[&](unsigned delay){
            auto input=d.input;
            std::vector<float> output(d.frames*d.outputs,NAN);
            clap_input_events_t events{};events.size=[](const clap_input_events_t*){return 0u;};
            events.get=[](const clap_input_events_t*,uint32_t)->const clap_event_header_t*{return nullptr;};
            clap_output_events_t sent{};sent.try_push=[](const clap_output_events_t*,const clap_event_header_t*){return true;};
            for(size_t pos=0,index=0;pos<d.frames;++index) {
                const size_t count=d.block(pos,index);
                float* in[2]{};float* out[3]{};
                for(unsigned c=0;c<d.channels;++c) in[c]=input.data()+c*d.frames+pos;
                for(unsigned c=0;c<d.outputs;++c) {
                    out[c]=(d.inplace&&c<d.channels)?in[c]:output.data()+c*d.frames+pos;
                }
                clap_audio_buffer_t ib{in,nullptr,d.channels,0,0},ob{out,nullptr,d.outputs,0,0};
                clap_process_t block{};block.frames_count=count;block.steady_time=pos;
                block.audio_inputs_count=block.audio_outputs_count=1;block.audio_inputs=&ib;block.audio_outputs=&ob;
                block.in_events=&events;block.out_events=&sent;
                require(cost.measure(count,[&]{return p->process(p,&block);})!=CLAP_PROCESS_ERROR,"process");
                pos+=count;
            }
            require(reported->get(p)==delay,"latency changed during processing");
            if(d.inplace)std::copy(input.begin(),input.end(),output.begin());
            return output;
        };
        activate(d.rate,d.delay);
        const auto first=render(d.delay);
        if(d.operation=="reset") {
            restart=false; // Attribute only a request made by reset, not activation.
            cost.measure_reset([&]{p->reset(p);});
            require(!restart,"reset requested host restart instead of clearing state");
            require(byte_equal(first,render(d.delay)),"reset not bit exact");
        }
        deactivate();
        if(d.operation=="cycle") {
            for(const unsigned rate:{44100u,96000u,192000u}) {
                activate(rate,0);
                require(byte_equal(d.bypass(),render(0)),"cycle bypass not bit exact");
                deactivate();
            }
            activate(d.rate,d.delay);
            require(byte_equal(first,render(d.delay)),"reactivation not bit exact");
            deactivate();
        }
        p->destroy(p);entry->deinit();require(dlclose(module)==0,"module exit");
        cost.report();
        write_trace(first);
        return 0;
    } catch(const std::exception& e){std::cerr<<e.what()<<"\n";return 2;}
}
