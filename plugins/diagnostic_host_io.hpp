// Shared planar float32 input/output and bounded callback test partitioning.
#pragma once
#include <algorithm>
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
    unsigned rate,channels,partition,delay;
    bool inplace;
    std::string operation;
    std::vector<float> input;
    size_t frames;
    DiagnosticInput(int argc,char** argv) {
        require(argc==7||argc==8,"module rate channels partition latency in-place [fresh|cycle|reset]; planar float32 stdin/stdout");
        rate=decimal(argv[2]); channels=decimal(argv[3]); partition=decimal(argv[4]); delay=decimal(argv[5]);
        const unsigned ip=decimal(argv[6]); require(ip<=1,"invalid in-place");
        inplace=ip!=0; operation=argc==8?argv[7]:"fresh";
        require((channels==1||channels==2)&&partition<=512,"invalid channel/block count");
        require(rate==44100||rate==48000||rate==96000||rate==192000,"unsupported test rate");
        require(operation=="fresh"||((operation=="cycle"||operation=="reset")&&rate==48000),"invalid operation");
        std::vector<char> bytes((std::istreambuf_iterator<char>(std::cin)),{});
        require(!bytes.empty()&&bytes.size()%(sizeof(float)*channels)==0&&bytes.size()<=sizeof(float)*channels*65536,
                "invalid or oversized planar float input");
        input.resize(bytes.size()/sizeof(float)); std::memcpy(input.data(),bytes.data(),bytes.size());
        frames=input.size()/channels;
        for(float x:input) require(std::isfinite(x)&&std::abs(x)<=1.f,"nonfinite or out-of-domain sample");
    }
    size_t block(size_t pos,size_t index) const {
        constexpr unsigned irregular[]={1,7,31,257,512,19};
        return std::min<size_t>(partition?partition:irregular[index%6],frames-pos);
    }
};
struct CallbackCost {
    uint64_t calls=0, nanoseconds=0, frames=0;
    template<class F> auto measure(size_t count,F call) {
        const auto start=std::chrono::steady_clock::now();
        auto result=call();
        nanoseconds+=std::chrono::duration_cast<std::chrono::nanoseconds>(
            std::chrono::steady_clock::now()-start).count();
        ++calls;frames+=count;
        return result;
    }
    void report() const {
        std::cerr<<"cost "<<calls<<" "<<frames<<" "<<nanoseconds<<"\n";
    }
};
inline void write_trace(const std::vector<float>& trace) {
    for(float v:trace) require(std::isfinite(v),"unwritten/nonfinite output");
    std::cout.write(reinterpret_cast<const char*>(trace.data()),trace.size()*sizeof(float));
    require(bool(std::cout),"write");
}
