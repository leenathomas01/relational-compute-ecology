/* H01 deterministic stimulus synthesizer — see stim_synth.h. UNTESTED ON HARDWARE. */
#include "stim_synth.h"

uint32_t stim_rng_next(uint32_t *st)
{
    uint32_t x = *st;
    x ^= x << 13;
    x ^= x >> 17;
    x ^= x << 5;
    *st = x;
    return x;
}

/* Sum of four 16-bit uniforms, centred: mean 0, sd = 65536/sqrt(3) = 37837.23.
 * Returned in Q16 units of one standard deviation: v * 65536 / 37837 (integer, truncating). */
int32_t stim_gauss_unit_q16(uint32_t *st)
{
    uint32_t a = stim_rng_next(st), b = stim_rng_next(st);
    int32_t sum = (int32_t)(a & 0xFFFFu) + (int32_t)(a >> 16) + (int32_t)(b & 0xFFFFu)
                + (int32_t)(b >> 16) - 131070;
    return (int32_t)(((int64_t)sum * 65536) / 37837);
}

void stim_init(stim_t *s)
{
    s->tick = 0;
    s->i_ev = 0;
    s->i_ns = 0;
    s->i_bp = 0;
    s->rng = s->seed ? s->seed : 0x9E3779B9u;
}

static int32_t lerp(int32_t a, int32_t b, uint32_t num, uint32_t den)
{
    return a + (int32_t)(((int64_t)(b - a) * (int64_t)num) / (int64_t)den);
}

static int32_t event_value(const stim_event_t *e, uint32_t t)
{
    if (e->pre_amp_uv && t + e->pre_ticks >= e->onset && t < e->onset)
        return e->pre_amp_uv;
    if (t < e->onset)
        return 0;
    uint32_t k = t - e->onset;
    if (k < e->rise)
        return lerp(0, e->amp_uv, k, e->rise);
    k -= e->rise;
    if (k < e->hold)
        return e->amp_uv;
    k -= e->hold;
    if (k < e->fall)
        return lerp(e->amp_uv, 0, k, e->fall);
    return 0;
}

int32_t stim_next(stim_t *s)
{
    uint32_t t = s->tick;
    /* baseline */
    int32_t base = 0;
    if (s->n_bp) {
        while (s->i_bp + 1 < s->n_bp && s->bp[s->i_bp + 1].t <= t)
            s->i_bp++;
        const stim_base_pt_t *p = &s->bp[s->i_bp];
        if (t < p->t || s->i_bp + 1 >= s->n_bp)
            base = p->uv;
        else
            base = lerp(p->uv, s->bp[s->i_bp + 1].uv, t - p->t, s->bp[s->i_bp + 1].t - p->t);
    }
    /* events: advance past finished events */
    while (s->i_ev < s->n_ev) {
        const stim_event_t *e = &s->ev[s->i_ev];
        if (t >= e->onset + e->rise + e->hold + e->fall)
            s->i_ev++;
        else
            break;
    }
    int32_t ev = 0;
    if (s->i_ev < s->n_ev)
        ev = event_value(&s->ev[s->i_ev], t);
    /* noise */
    while (s->i_ns + 1 < s->n_ns && s->ns[s->i_ns + 1].start <= t)
        s->i_ns++;
    int32_t sigma = (s->n_ns && t >= s->ns[s->i_ns].start) ? s->ns[s->i_ns].sigma_uv : 0;
    int32_t g = stim_gauss_unit_q16(&s->rng);   /* always drawn: keeps the stream aligned */
    int32_t noise = (int32_t)(((int64_t)g * sigma) / 65536);
    s->tick = t + 1;
    return base + ev + noise;
}
