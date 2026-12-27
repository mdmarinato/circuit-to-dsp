/* Standalone numerical fixture, not a Studio or plugin entry point. */
#include <math.h>
#include <stddef.h>

struct ecl_state {
    double tank;
    double current;
    unsigned rate;
};

static int allowed_rate(unsigned rate)
{
    return rate == 44100 || rate == 48000 || rate == 96000;
}

int ecl_reset(struct ecl_state *state, unsigned rate, int stored)
{
    if (!state || !allowed_rate(rate) || (stored != 0 && stored != 1))
        return 0;
    state->tank = stored ? .5491422454991525 : 0.;
    state->current = stored ? .004198949591694825 : 0.;
    state->rate = rate;
    return 1;
}

static double diode(double voltage)
{
    return 1e-13 * expm1(voltage / .025865) + 1e-12 * voltage;
}

static int emitter_voltage(double tank, double *output)
{
    double a = -1.5, b = .5;
    double emitter = fmax(tank, 0.) - .58;
    const double reverse = diode(tank) + diode(-tank);
    /* exp((tank - emitter)/VT) + exp(-emitter/VT): tank is fixed
       across Newton iterations. Reuse the sum for value and slope. */
    const double forward_scale = 1e-13 * (exp(tank / .025865) + 1);
    for (unsigned i = 0; i < 24; ++i) {
        const double junction = forward_scale * exp(-emitter / .025865);
        const double forward = junction - 2e-13 + 1e-12 * (tank - 2 * emitter);
        const double residual = (emitter + 5.2) / 4700 + reverse - 1.01 * forward;
        if (fabs(residual) < 1e-13) {
            *output = emitter;
            return 1;
        }
        if (residual > 0) b = emitter;
        else a = emitter;
        const double derivative = 1. / 4700 + 1.01 *
            (junction / .025865 + 2e-12);
        const double next = emitter - residual / derivative;
        emitter = a < next && next < b ? next : (a + b) / 2;
    }
    return 0;
}

static int bounded(double tank, double current)
{
    return isfinite(tank) && fabs(tank) <= 1.5 && isfinite(current) && fabs(current) <= .1;
}

static int slope(double tank, double current, double *dv, double *di)
{
    double emitter;
    if (!bounded(tank, current) || !emitter_voltage(tank, &emitter)) return 0;
    const double base = diode(tank - emitter) / 100 + diode(tank);
    const double collector = diode(-emitter) - 2 * diode(-tank);
    *dv = -(current + 2 * tank / 4474 + base + collector) / 50e-6;
    *di = tank / .1;
    return 1;
}

int ecl_process(struct ecl_state *state, double *out, size_t frames)
{
    /* Caller supplies three doubles per frame. No heap, I/O or clock. */
    if (!state || !out || !allowed_rate(state->rate) || frames > 60000 ||
        !bounded(state->tank, state->current)) return 0;
    const double dt = 1. / state->rate;
    double v = state->tank, i = state->current;
    for (size_t n = 0; n < frames; ++n) {
        double v1, v2, v3, v4, i1, i2, i3, i4, emitter;
        if (!slope(v, i, &v1, &i1) ||
            !slope(v + dt*v1/2, i + dt*i1/2, &v2, &i2) ||
            !slope(v + dt*v2/2, i + dt*i2/2, &v3, &i3) ||
            !slope(v + dt*v3, i + dt*i3, &v4, &i4)) return 0;
        v += dt * (v1 + 2*v2 + 2*v3 + v4) / 6;
        i += dt * (i1 + 2*i2 + 2*i3 + i4) / 6;
        if (!bounded(v, i) || !emitter_voltage(v, &emitter)) return 0;
        out[n*3] = v;
        out[n*3 + 1] = emitter;
        out[n*3 + 2] = i;
    }
    state->tank = v;
    state->current = i;
    return 1;
}
