// Shared planar float32 input/output and bounded callback test partitioning.
#pragma once
#include "diagnostic_resource_guard.h"
#include <algorithm>
#include <array>
#include <cstdlib>
#include <dlfcn.h>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <iostream>
#include <iterator>
#include <stdexcept>
#include <string>
#include <vector>

inline void require(bool condition, const char* message) {
    if (!condition) throw std::runtime_error(message);
}
inline bool byte_equal(const std::vector<float>& a, const std::vector<float>& b) {
    return a.size()==b.size() && std::memcmp(a.data(),b.data(),a.size()*sizeof(float))==0;
}
inline unsigned decimal(const char* text) {
    const std::string s(text);
    size_t end=0;
    const unsigned long value=std::stoul(s,&end);
    require(end==s.size() && value<=192000,"invalid numeric argument");
    return static_cast<unsigned>(value);
}
struct DiagnosticInput {
    unsigned rate,channels,outputs,partition,delay;
    bool inplace;
    std::string operation;
    std::vector<float> input;
    size_t frames;
    DiagnosticInput(int argc,char** argv) {
        require(argc==7||argc==8||argc==9,"module rate inputs partition latency in-place [fresh|cycle|reset [outputs]]; planar float32 stdin/stdout");
        rate=decimal(argv[2]); channels=decimal(argv[3]); partition=decimal(argv[4]); delay=decimal(argv[5]);
        const unsigned ip=decimal(argv[6]); require(ip<=1,"invalid in-place");
        inplace=ip!=0; operation=argc>=8?argv[7]:"fresh";
        outputs=argc==9?decimal(argv[8]):channels;
        require((channels==1||channels==2)&&partition<=512&&
                (outputs==channels||(channels==1&&(outputs==2||outputs==3))),"invalid channel/block count");
        require(rate==44100||rate==48000||rate==96000||rate==192000,"unsupported test rate");
        require(operation=="fresh"||((operation=="cycle"||operation=="reset")&&rate==48000),"invalid operation");
        std::vector<char> bytes((std::istreambuf_iterator<char>(std::cin)),{});
        require(!bytes.empty()&&bytes.size()%(sizeof(float)*channels)==0&&bytes.size()<=sizeof(float)*channels*65536,
                "invalid or oversized planar float input");
        input.resize(bytes.size()/sizeof(float)); std::memcpy(input.data(),bytes.data(),bytes.size());
        frames=input.size()/channels;
        for(float x:input) require(std::isfinite(x)&&std::abs(x)<=1.f,"nonfinite or out-of-domain sample");
    }
    std::vector<float> bypass() const {
        std::vector<float> result(frames*outputs,0.f);
        std::copy(input.begin(),input.end(),result.begin());
        return result;
    }
    size_t block(size_t pos,size_t index) const {
        constexpr unsigned irregular[]={1,7,31,257,512,19};
        return std::min<size_t>(partition?partition:irregular[index%6],frames-pos);
    }
};
// Optional process-local guard. It is resolved before audio callbacks and
// is required explicitly by the resource experiment, never by normal ABI tests.
struct GuardCounts {
    uint64_t callbacks=0,mode_changes=0,first_alloc=0,first_mode=0;
    uint32_t before=0,after=0;
    std::array<uint64_t,C2_ALLOC_API_COUNT> counts{};
    void append(const c2_guard_report& row) {
        ++callbacks;bool alloc=false;
        for(unsigned i=0;i<C2_ALLOC_API_COUNT;++i){counts[i]+=row.calls[i];alloc|=row.calls[i]!=0;}
        if(alloc&&!first_alloc)first_alloc=callbacks;
        if(row.control_before!=row.control_after){
            ++mode_changes;
            if(!first_mode){first_mode=callbacks;before=row.control_before;after=row.control_after;}
        }
    }
    void report(const char* label) const {
        std::cerr<<"guard "<<label<<" "<<callbacks<<" "<<mode_changes<<" "<<first_alloc<<" "<<first_mode<<" "<<before<<" "<<after;
        for(auto n:counts)std::cerr<<" "<<n;
        std::cerr<<"\n";
    }
};
struct ResourceGuard {
    int(*enter)()=nullptr;
    int(*leave)(c2_guard_report*)=nullptr;
    bool enabled=false;
    GuardCounts process,reset;
    ResourceGuard() {
        auto abi=reinterpret_cast<uint32_t(*)()>(dlsym(RTLD_DEFAULT,"c2_guard_abi"));
        enter=reinterpret_cast<int(*)()>(dlsym(RTLD_DEFAULT,"c2_guard_enter"));
        leave=reinterpret_cast<int(*)(c2_guard_report*)>(dlsym(RTLD_DEFAULT,"c2_guard_leave"));
        enabled=abi&&enter&&leave&&abi()==C2_GUARD_MAGIC;
        require(enabled||std::getenv("C2_DIAG_GUARD_REQUIRED")==nullptr,"required resource guard missing");
    }
    void begin() {if(enabled)require(enter(),"nested resource guard");}
    void end(GuardCounts& counts) {
        if(enabled){c2_guard_report row{};require(leave(&row),"unbalanced resource guard");counts.append(row);}
    }
    void report() const {if(enabled){process.report("process");reset.report("reset");}}
};
struct CallbackCost {
    uint64_t calls=0, nanoseconds=0, frames=0;
    ResourceGuard resource;
    template<class F> auto measure(size_t count,F call) {
        const auto start=std::chrono::steady_clock::now();
        resource.begin();
        auto result=call();
        resource.end(resource.process);
        nanoseconds+=std::chrono::duration_cast<std::chrono::nanoseconds>(
            std::chrono::steady_clock::now()-start).count();
        ++calls;frames+=count;
        return result;
    }
    template<class F> void measure_reset(F call) {
        resource.begin();call();resource.end(resource.reset);
    }
    void report() const {
        std::cerr<<"cost "<<calls<<" "<<frames<<" "<<nanoseconds<<"\n";
        resource.report();
    }
};
inline void write_trace(const std::vector<float>& trace) {
    for(float v:trace) require(std::isfinite(v),"unwritten/nonfinite output");
    std::cout.write(reinterpret_cast<const char*>(trace.data()),trace.size()*sizeof(float));
    require(bool(std::cout),"write");
}
