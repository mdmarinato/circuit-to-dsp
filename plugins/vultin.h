#pragma once
// Only the operations used by Circuit2DSP's generated float kernels.
#define static_inline static inline
static_inline int float_to_int(float value) { return static_cast<int>(value); }
static_inline float int_to_float(int value) { return static_cast<float>(value); }
