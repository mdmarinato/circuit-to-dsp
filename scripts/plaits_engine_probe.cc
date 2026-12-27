// Numeric-only fixture for one upstream firmware DSP engine, not a renderer.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <limits>
#include <stdexcept>

#include "plaits/dsp/engine/bass_drum_engine.h"
#include "stmlib/utils/random.h"

namespace {
constexpr std::size_t kBlock = 12;
constexpr std::size_t kWarmupBlocks = 8;
constexpr std::size_t kBlocks = 256;
constexpr std::size_t kFrames = kBlock * kBlocks;
constexpr std::uint32_t kSeed = 0x19c21u;
using Signal = std::array<float, kFrames>;
struct Probe { Signal out{}, aux{}; };
struct Stats { double rms = 0.; double peak = 0.; };

Probe Run(std::size_t slot, bool one_edge, std::uint32_t seed) {
    alignas(16) std::array<std::uint8_t, 4096> buffer{};
    stmlib::BufferAllocator allocator(buffer.data(), buffer.size());
    // The upstream firmware Voice has static storage duration. Keep each port
    // run in a fresh, separately zero-initialized instance as on boot.
    static plaits::BassDrumEngine engines[4];
    auto& engine = engines[slot];
    engine.Init(&allocator);
    stmlib::Random::Seed(seed);
    plaits::EngineParameters p{};
    // One constant probe setting; not a note sequence or performed audio.
    p.note = 36.f;
    p.timbre = .34f;
    p.morph = .46f;
    p.harmonics = .57f;
    p.accent = .7f;
    bool already_enveloped = true;
    std::array<float, kBlock> left{}, right{};
    for (std::size_t i = 0; i < kWarmupBlocks; ++i)
        engine.Render(p, left.data(), right.data(), kBlock, &already_enveloped);
    Probe value;
    for (std::size_t i = 0; i < kBlocks; ++i) {
        p.trigger = i == 0 && one_edge ? plaits::TRIGGER_RISING_EDGE : plaits::TRIGGER_LOW;
        const std::size_t offset = i * kBlock;
        engine.Render(p, value.out.data() + offset, value.aux.data() + offset,
                      kBlock, &already_enveloped);
    }
    return value;
}

Stats Measure(const Signal& s) {
    Stats m;
    for (const double x : s) {
        if (!std::isfinite(x)) throw std::runtime_error("nonfinite engine output");
        m.rms += x * x;
        m.peak = std::max(m.peak, std::abs(x));
    }
    m.rms = std::sqrt(m.rms / s.size());
    return m;
}

double RmsDifference(const Signal& a, const Signal& b) {
    double sum = 0.;
    for (std::size_t i = 0; i < a.size(); ++i) {
        const double d = static_cast<double>(a[i]) - b[i];
        sum += d * d;
    }
    return std::sqrt(sum / a.size());
}

bool SameChannels(const Probe& a, const Probe& b) {
    return a.out == b.out && a.aux == b.aux;
}

// Wide ranges around the reference run, not cross-platform sample goldens.
// Both RMS and peak distinguish output ordering for this exact fixture.
bool ExpectedPorts(const Stats& out, const Stats& aux) {
    return .30 < out.rms && out.rms < .32 && .58 < out.peak && out.peak < .61 &&
           .35 < aux.rms && aux.rms < .38 && .75 < aux.peak && aux.peak < .81;
}
}

int main() try {
    const Probe nominal = Run(0, true, kSeed);
    const Probe repeat = Run(1, true, kSeed);
    const Probe omitted = Run(2, false, kSeed);
    const Probe changed_seed = Run(3, true, kSeed + 1);
    const Stats out = Measure(nominal.out), aux = Measure(nominal.aux);
    const Stats omit_out = Measure(omitted.out), omit_aux = Measure(omitted.aux);
    const double separation = RmsDifference(nominal.out, nominal.aux);
    const double out_seed_change = RmsDifference(nominal.out, changed_seed.out);
    const double aux_seed_change = RmsDifference(nominal.aux, changed_seed.aux);
    const bool seed_repeat = SameChannels(nominal, repeat);
    const bool ports_verified = ExpectedPorts(out, aux);
    const bool swapped_rejected = !ExpectedPorts(aux, out) &&
                                  !SameChannels(nominal, {repeat.aux, repeat.out});
    const bool omitted_rejected = !SameChannels(nominal, omitted);
    const bool trigger_proven = out.rms > .01 && aux.rms > .01 &&
        omit_out.rms < out.rms * .01 && omit_aux.rms < aux.rms * .01;
    // This engine's main path is deterministic without the PRNG; AUX uses noise.
    const bool seed_control = out_seed_change == 0. && aux_seed_change > 1.e-7;
    const bool pass = seed_repeat && ports_verified && swapped_rejected && omitted_rejected &&
                      trigger_proven && seed_control && separation > .01;
    std::cout << std::setprecision(std::numeric_limits<double>::max_digits10)
        << std::boolalpha << "{\"passed\":" << pass
        << ",\"frames\":" << kFrames << ",\"block_frames\":" << kBlock
        << ",\"warmup_blocks\":" << kWarmupBlocks << ",\"seed\":" << kSeed
        << ",\"trigger_events\":1,\"out_rms\":" << out.rms
        << ",\"out_peak\":" << out.peak << ",\"aux_rms\":" << aux.rms
        << ",\"aux_peak\":" << aux.peak << ",\"no_trigger_out_rms\":" << omit_out.rms
        << ",\"no_trigger_aux_rms\":" << omit_aux.rms
        << ",\"out_aux_rms_difference\":" << separation
        << ",\"changed_seed_out_rms_difference\":" << out_seed_change
        << ",\"changed_seed_aux_rms_difference\":" << aux_seed_change
        << ",\"repeat_sample_equal\":" << seed_repeat
        << ",\"ports_verified\":" << ports_verified
        << ",\"swap_rejected\":" << swapped_rejected
        << ",\"omitted_trigger_rejected\":" << omitted_rejected
        << ",\"trigger_energy_verified\":" << trigger_proven
        << ",\"seed_control_verified\":" << seed_control << "}\n";
    return pass ? 0 : 1;
} catch (const std::exception& e) {
    std::cerr << e.what() << '\n';
    return 1;
}
