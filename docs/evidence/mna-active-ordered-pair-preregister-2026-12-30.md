# Preregistered explicit operation boundaries

Base: 9e2c37d6555c76afb650225af702c61e480f6ecc.

The preceding internal two-word candidate failed its preregistered
individual-waveform success criterion. Inspecting Vult 0.4.15 C++
showed the intended error-free transformation's multi-term additions
were flattened/reordered. Test a separate explicit operation-boundary
candidate: each subtraction, addition and product is assigned to a
distinct value before the next one, including the state split, the
two-sum error, product residual, and pair low-word accumulation.
Inspect generated C++ for retained intermediate variables and their
binary operations. No changes to the previous candidate or Sallen
pair source. Test the same fixed six cases and unchanged gates,
native host and scalar output. A success recovers at least one of the
three representable refusals with no previous individual/JS or
conservation regression against the single-word baseline. Five
unrepresentable outputs must remain refused; do not change units.
