// Synthetic positive/negative descriptor-consistency control for the validator.
// Not an audio effect, product plugin, or distributable artifact.
#include <distrho/src/clap/entry.h>
#include <distrho/src/clap/plugin-factory.h>
#include <distrho/src/clap/plugin-features.h>
#include <stdlib.h>
#include <string.h>

static const char* features[]={CLAP_PLUGIN_FEATURE_AUDIO_EFFECT,NULL};
static const clap_plugin_descriptor_t factory_descriptor={
    .clap_version=CLAP_VERSION_INIT,.id="org.mdmarinato.c2.validator-control",
    .name="C2 validator metadata control",.vendor="Circuit2DSP",
    .url="https://github.com/mdmarinato/circuit-to-dsp",.version="0.0.1",
    .features=features
};
#ifdef C2_INVALID_METADATA
static const clap_plugin_descriptor_t different_descriptor={
    .clap_version=CLAP_VERSION_INIT,.id="org.mdmarinato.c2.validator-control",
    .name="Deliberately mismatched instance name",.vendor="Circuit2DSP",
    .url="https://github.com/mdmarinato/circuit-to-dsp",.version="0.0.1",
    .features=features
};
#endif
static bool CLAP_ABI init(const clap_plugin_t* p){(void)p;return true;}
static void CLAP_ABI destroy(const clap_plugin_t* p){free((void*)p);}
static bool CLAP_ABI activate(const clap_plugin_t* p,double r,uint32_t min,uint32_t max){(void)p;(void)r;(void)min;(void)max;return true;}
static void CLAP_ABI noop(const clap_plugin_t* p){(void)p;}
static bool CLAP_ABI start(const clap_plugin_t* p){(void)p;return true;}
static clap_process_status CLAP_ABI process(const clap_plugin_t* p,const clap_process_t* data){(void)p;(void)data;return CLAP_PROCESS_CONTINUE;}
static const void* CLAP_ABI extension(const clap_plugin_t* p,const char* id){(void)p;(void)id;return NULL;}
static uint32_t CLAP_ABI count(const clap_plugin_factory_t* f){(void)f;return 1;}
static const clap_plugin_descriptor_t* CLAP_ABI descriptor(const clap_plugin_factory_t* f,uint32_t i){(void)f;return i==0?&factory_descriptor:NULL;}
static const clap_plugin_t* CLAP_ABI create(const clap_plugin_factory_t* f,const clap_host_t* h,const char* id){
    (void)f;(void)h;
    if(!id||strcmp(id,factory_descriptor.id)!=0)return NULL;
    clap_plugin_t* p=calloc(1,sizeof(*p));if(!p)return NULL;
#ifdef C2_INVALID_METADATA
    p->desc=&different_descriptor;
#else
    p->desc=&factory_descriptor;
#endif
    p->init=init;p->destroy=destroy;p->activate=activate;p->deactivate=noop;
    p->start_processing=start;p->stop_processing=noop;p->reset=noop;p->process=process;
    p->get_extension=extension;p->on_main_thread=noop;
    return p;
}
static const clap_plugin_factory_t factory={count,descriptor,create};
static bool CLAP_ABI entry_init(const char* path){(void)path;return true;}
static void CLAP_ABI entry_deinit(void){}
static const void* CLAP_ABI get_factory(const char* id){return id&&strcmp(id,CLAP_PLUGIN_FACTORY_ID)==0?&factory:NULL;}
CLAP_EXPORT const clap_plugin_entry_t clap_entry={CLAP_VERSION_INIT,entry_init,entry_deinit,get_factory};
