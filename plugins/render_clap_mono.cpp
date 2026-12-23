// Linux qualification host for a trusted local mono CLAP build.
#include <dlfcn.h>
#include <distrho/src/clap/entry.h>
#include <distrho/src/clap/plugin-factory.h>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iostream>
#include <iterator>
#include <limits>
#include <stdexcept>
#include <string>
#include <vector>

static void require(bool ok, const char* message) {
    if (!ok) throw std::runtime_error(message);
}

int main(int argc, char** argv) {
    try {
        require(argc == 4, "Usage: render_clap_mono plugin.clap sample-rate output.f32 < input.f32");
        const std::string rate_text = argv[2];
        require(rate_text == "48000" || rate_text == "44100" || rate_text == "96000",
                "Use one of the qualified sample rate checks.");
        const int rate = std::stoi(rate_text);
        static_assert(sizeof(float) == 4 && std::numeric_limits<float>::is_iec559);
        const std::vector<unsigned char> raw((std::istreambuf_iterator<char>(std::cin)), {});
        require(!raw.empty() && raw.size() % 4 == 0, "Expected little-endian mono float32.");
        std::vector<float> input(raw.size()/4);
        for (size_t j=0; j<input.size(); ++j) {
            uint32_t bits=0;
            for (unsigned k=0; k<4; ++k) bits |= uint32_t(raw[4*j+k])<<(8*k);
            std::memcpy(&input[j], &bits, 4);
            require(std::isfinite(input[j]) && std::abs(input[j])<=1.f, "Input sample out of test bounds.");
        }
        void* module=dlopen(argv[1],RTLD_NOW|RTLD_LOCAL);
        if (!module) throw std::runtime_error(dlerror());
        auto* entry=static_cast<const clap_plugin_entry_t*>(dlsym(module,"clap_entry"));
        require(entry && entry->init(argv[1]),"Cannot initialize CLAP entry.");
        auto* factory=static_cast<const clap_plugin_factory_t*>(entry->get_factory(CLAP_PLUGIN_FACTORY_ID));
        require(factory && factory->get_plugin_count(factory)==1,"Expected a single CLAP effect.");
        const auto* desc=factory->get_plugin_descriptor(factory,0);
        require(desc != nullptr,"Missing CLAP descriptor.");
        const auto noop=[](const clap_host_t*){};
        clap_host_t host{CLAP_VERSION,nullptr,"Circuit2DSP oracle","local",
            "https://github.com/mdmarinato/circuit-to-dsp","1",
            [](const clap_host_t*,const char*)->const void*{return nullptr;},noop,noop,noop};
        auto instance=[&]() {
            const auto* p=factory->create_plugin(factory,&host,desc->id);
            require(p && p->init(p),"Cannot initialize CLAP instance.");
            return p;
        };
        auto render=[&](const clap_plugin_t* p,uint32_t partition) {
            require(p->activate(p,rate,1,512) && p->start_processing(p),"Cannot start CLAP processing.");
            clap_input_events_t events{};
            events.size=[](const clap_input_events_t*){return 0u;};
            events.get=[](const clap_input_events_t*,uint32_t)->const clap_event_header_t*{return nullptr;};
            clap_output_events_t sent{};
            sent.try_push=[](const clap_output_events_t*,const clap_event_header_t*){return true;};
            std::vector<float> output(input.size(),std::numeric_limits<float>::quiet_NaN());
            for (size_t pos=0; pos<input.size(); pos+=partition) {
                float* in=input.data()+pos;
                float* out=output.data()+pos;
                clap_audio_buffer_t ib{&in,nullptr,1,0,0}, ob{&out,nullptr,1,0,0};
                clap_process_t block{};
                block.steady_time=static_cast<int64_t>(pos);
                block.frames_count=static_cast<uint32_t>(std::min<size_t>(partition,input.size()-pos));
                block.audio_inputs_count=block.audio_outputs_count=1;
                block.audio_inputs=&ib;
                block.audio_outputs=&ob;
                block.in_events=&events;
                block.out_events=&sent;
                require(p->process(p,&block)!=CLAP_PROCESS_ERROR,"CLAP processing failed.");
            }
            require(std::all_of(output.begin(),output.end(),[](float x){
                return std::isfinite(x)&&std::abs(x)<=1.f;
            }),"CLAP left a buffer unwritten or produced invalid output.");
            p->stop_processing(p);
            p->deactivate(p);
            return output;
        };
        const auto* first=instance();
        const auto* second=instance();
        const auto output=render(first,64);
        require(render(first,257)==output,"Reactivated history must reset and preserve block continuity.");
        require(render(second,511)==output,"Independent instances must produce equal samples.");
        if(rate!=48000) require(output==input,"Expected bypass outside 48 kHz.");
        first->destroy(first);
        second->destroy(second);
        entry->deinit();
        dlclose(module);
        std::ofstream pcm(argv[3],std::ios::binary | std::ios::trunc);
        for (float value:output) {
            uint32_t bits;
            std::memcpy(&bits,&value,4);
            for (unsigned k=0; k<4; ++k) pcm.put(char((bits>>(8*k))&255));
        }
        pcm.close();
        require(bool(pcm),"Cannot write output PCM.");
        return 0;
    } catch (const std::exception& error) {
        std::cerr<<error.what()<<'\n';
        return 2;
    }
}
