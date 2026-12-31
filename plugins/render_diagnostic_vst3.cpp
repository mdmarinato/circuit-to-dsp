// Raw diagnostic-only VST3 host using the pinned DPF Travesty C ABI.
// Caller verifies the owned build receipt before loading a module.
#include "diagnostic_host_io.hpp"
#include <dlfcn.h>
#include <array>
#include <travesty/audio_processor.h>
#include <travesty/component.h>
#include <travesty/factory.h>

// DPF reports the changing latency as an output parameter. Supply a real
// bounded host-side parameter queue instead of returning null from add_param_data.
struct OutputParameters {
    struct Point {int32_t offset;double value;};
    struct Queue {
        v3_param_value_queue_cpp object{};
        v3_param_value_queue* pointer=nullptr;
        v3_param_id id{};
        std::array<Point,16> points{};
        int32_t count=0;
    };
    v3_param_changes_cpp changes{};
    v3_param_changes* pointer=nullptr;
    std::array<Queue,16> queues{};
    int32_t count=0,frames=0;
    bool malformed=false;
    static OutputParameters* active;
    static Queue* find(void* self) {
        if(!active)return nullptr;
        for(int i=0;i<active->count;++i)
            if(static_cast<void*>(&active->queues[i].pointer)==self)return &active->queues[i];
        active->malformed=true;return nullptr;
    }
    OutputParameters() {
        require(active==nullptr,"nested VST3 output parameter sink");
        active=this;
        pointer=static_cast<v3_param_changes*>(static_cast<void*>(&changes));
        for(auto& q:queues) {
            q.pointer=static_cast<v3_param_value_queue*>(static_cast<void*>(&q.object));
            q.object.queue.get_param_id=[](void* self)->v3_param_id{auto* q=find(self);return q?q->id:0;};
            q.object.queue.get_point_count=[](void* self)->int32_t{auto* q=find(self);return q?q->count:0;};
            q.object.queue.get_point=[](void* self,int32_t i,int32_t* off,double* val)->v3_result{
                auto* q=find(self);if(!q||i<0||i>=q->count||!off||!val)return V3_INVALID_ARG;
                *off=q->points[i].offset;*val=q->points[i].value;return V3_OK;
            };
            q.object.queue.add_point=[](void* self,int32_t off,double val,int32_t* index)->v3_result{
                auto* q=find(self);
                if(!q||!index||off<0||off>=active->frames||!std::isfinite(val)||q->count>=16){
                    active->malformed=true;return V3_INVALID_ARG;
                }
                *index=q->count;q->points[q->count++]={off,val};return V3_OK;
            };
        }
        changes.changes.get_param_count=[](void*)->int32_t{return active->count;};
        changes.changes.get_param_data=[](void*,int32_t i)->v3_param_value_queue**{
            return i>=0&&i<active->count?&active->queues[i].pointer:nullptr;
        };
        changes.changes.add_param_data=[](void*,const v3_param_id* id,int32_t* idx)->v3_param_value_queue**{
            if(!id||!idx){active->malformed=true;return nullptr;}
            for(int i=0;i<active->count;++i)if(active->queues[i].id==*id){*idx=i;return &active->queues[i].pointer;}
            if(active->count>=16){active->malformed=true;return nullptr;}
            *idx=active->count++;
            auto& q=active->queues[*idx];q.id=*id;q.count=0;return &q.pointer;
        };
    }
    ~OutputParameters(){active=nullptr;}
    void begin(int32_t n){count=0;frames=n;malformed=false;}
};
OutputParameters* OutputParameters::active=nullptr;

template<class T> T symbol(void* module,const char* name) {
    void* address=dlsym(module,name);require(address,name);
    return reinterpret_cast<T>(address);
}
int main(int argc,char** argv) {
    try {
        const DiagnosticInput d(argc,argv);
        void* module=dlopen(argv[1],RTLD_NOW|RTLD_LOCAL);
        require(module,"dlopen");
        require(symbol<bool(*)(void*)>(module,"ModuleEntry")(module),"module entry");
        auto** factory=static_cast<v3_plugin_factory**>(symbol<void*(*)()>(module,"GetPluginFactory")());
        require(factory&&*factory,"factory");
        require(v3_cpp_obj(factory)->num_classes(factory)==1,"single component");
        v3_class_info info{};
        require(v3_cpp_obj(factory)->get_class_info(factory,0,&info)==V3_OK,"class info");
        require(std::strncmp(info.name,"C2Diag",6)==0,"diagnostic-only class");
        void* object=nullptr;
        require(v3_cpp_obj(factory)->create_instance(factory,info.class_id,v3_component_iid,&object)==V3_OK&&object,"instantiate");
        auto** component=static_cast<v3_component**>(object);
        require(v3_cpp_obj_initialize(component,nullptr)==V3_OK,"initialize");
        v3_audio_processor** processor=nullptr;
        require(v3_cpp_obj_query_interface(component,v3_audio_processor_iid,&processor)==V3_OK&&processor,"audio child");
        auto* comp=v3_cpp_obj(component);
        auto* proc=v3_cpp_obj(processor);
        for(const int direction:{V3_INPUT,V3_OUTPUT}) {
            require(comp->get_bus_count(component,V3_AUDIO,direction)==1,"audio bus count");
            v3_bus_info bus{};
            require(comp->get_bus_info(component,V3_AUDIO,direction,0,&bus)==V3_OK&&
                    bus.channel_count==static_cast<int32_t>(direction==V3_INPUT?d.channels:d.outputs),"channel count");
            require(comp->activate_bus(component,V3_AUDIO,direction,0,true)==V3_OK,"activate bus");
        }
        CallbackCost cost;
        auto activate=[&](unsigned rate,unsigned delay){
            v3_process_setup setup{V3_REALTIME,V3_SAMPLE_32,512,static_cast<double>(rate)};
            require(proc->setup_processing(processor,&setup)==V3_OK,"setup");
            require(comp->set_active(component,true)==V3_OK,"activate component");
            require(proc->get_latency_samples(processor)==delay,"latency mismatch");
            require(proc->set_processing(processor,true)==V3_OK,"start processing");
        };
        auto deactivate=[&](){
            require(proc->set_processing(processor,false)==V3_OK,"stop processing");
            require(comp->set_active(component,false)==V3_OK,"deactivate");
        };
        auto render=[&](unsigned delay){
            auto input=d.input;std::vector<float> output(d.frames*d.outputs,NAN);
            OutputParameters parameters;
            for(size_t pos=0,index=0;pos<d.frames;++index) {
                const size_t count=d.block(pos,index);
                float* in[2]{};float* out[3]{};
                for(unsigned c=0;c<d.channels;++c) in[c]=input.data()+c*d.frames+pos;
                for(unsigned c=0;c<d.outputs;++c) {
                    out[c]=(d.inplace&&c<d.channels)?in[c]:output.data()+c*d.frames+pos;
                }
                v3_audio_bus_buffers ib{},ob{};
                ib.num_channels=d.channels;ob.num_channels=d.outputs;
                ib.channel_buffers_32=in;ob.channel_buffers_32=out;
                v3_process_data block{};
                block.process_mode=V3_REALTIME;block.symbolic_sample_size=V3_SAMPLE_32;block.nframes=count;
                block.num_input_buses=block.num_output_buses=1;block.inputs=&ib;block.outputs=&ob;
                parameters.begin(static_cast<int32_t>(count));
                block.output_params=&parameters.pointer;
                require(cost.measure(count,[&]{return proc->process(processor,&block);})==V3_OK,"process");
                require(!parameters.malformed,"malformed VST3 output parameter queue");
                pos+=count;
            }
            require(proc->get_latency_samples(processor)==delay,"latency changed during processing");
            if(d.inplace)std::copy(input.begin(),input.end(),output.begin());
            return output;
        };
        activate(d.rate,d.delay);
        const auto first=render(d.delay);
        deactivate();
        if(d.operation=="cycle") {
            for(const unsigned rate:{44100u,96000u,192000u}) {
                activate(rate,0);
                require(byte_equal(d.bypass(),render(0)),"cycle bypass not bit exact");
                deactivate();
            }
        }
        if(d.operation!="fresh") {
            activate(d.rate,d.delay);
            require(byte_equal(first,render(d.delay)),"reactivation not bit exact");
            deactivate();
        }
        require(v3_cpp_obj_unref(processor)==0,"release audio child");
        require(v3_cpp_obj_terminate(component)==V3_OK,"terminate");
        require(v3_cpp_obj_unref(component)==0,"release component");
        require(v3_cpp_obj_unref(factory)==0,"release factory");
        require(symbol<bool(*)()>(module,"ModuleExit")(),"module exit");
        require(dlclose(module)==0,"dlclose");
        cost.report();
        write_trace(first);
        return 0;
    } catch(const std::exception& e){std::cerr<<e.what()<<"\n";return 2;}
}
