/* H01 digital detector rule — see detector.h. UNTESTED ON HARDWARE. */
#include "detector.h"
#include <math.h>

static uint32_t q16(float v)
{
    if (v <= 0.0f) return 0;
    if (v >= 1.0f) return 65536u;
    return (uint32_t)(v * 65536.0f + 0.5f);
}

void det_config(det_cfg_t *c, float fs, float tau_b, float tau_p, int32_t delta, int32_t hyst,
                float p_trip, float p_hyst, float refract_s, int protect)
{
    c->delta = delta;
    c->hyst = hyst;
    c->a_b_q16 = q16(expf(-1.0f / (fs * tau_b)));
    c->a_p_q16 = q16(expf(-1.0f / (fs * tau_p)));
    c->p_trip_q16 = q16(p_trip);
    c->p_hyst_q16 = q16(p_hyst);
    c->refract = (uint32_t)(refract_s * fs + 0.5f);
    c->protect_baseline = (uint8_t)(protect != 0);
}

void det_reset(det_state_t *s, int32_t x0)
{
    s->base_q8 = (int64_t)x0 * 256;
    s->prev_x = x0;
    s->p_q16 = 0;
    s->since_fire = 0xFFFFFFFFu;
    s->c1 = s->c2 = 0;
    s->primed = 1;
    s->n_samples = s->n_c1_rises = s->n_fires = 0;
}

static void base_update(int64_t *b, int32_t x, uint32_t a)
{
    /* b = a*b + (1-a)*x  in Q8, computed as b += (x*256 - b) * (1 - a) */
    int64_t err = (int64_t)x * 256 - *b;
    *b += (err * (int64_t)(65536u - a)) / 65536;
}

int det_step(const det_cfg_t *c, det_state_t *s, int32_t x)
{
    int fired = 0;
    int frozen = c->protect_baseline && (s->c1 || s->since_fire < c->refract);
    if (!frozen)
        base_update(&s->base_q8, s->prev_x, c->a_b_q16);
    s->prev_x = x;
    int64_t d_q8 = (int64_t)x * 256 - s->base_q8;
    int64_t on_q8 = (int64_t)(c->delta + c->hyst) * 256;
    int64_t off_q8 = (int64_t)(c->delta - c->hyst) * 256;
    if (!s->c1 && d_q8 > on_q8) {
        s->c1 = 1;
        s->n_c1_rises++;
    } else if (s->c1 && d_q8 < off_q8) {
        s->c1 = 0;
    }
    /* p = c1 + (p - c1) * a_p */
    int64_t target = s->c1 ? 65536 : 0;
    int64_t p = target + (((int64_t)s->p_q16 - target) * (int64_t)c->a_p_q16) / 65536;
    s->p_q16 = (uint32_t)(p < 0 ? 0 : p);
    if (s->since_fire != 0xFFFFFFFFu)
        s->since_fire++;
    if (!s->c2 && s->p_q16 > c->p_trip_q16 + c->p_hyst_q16) {
        s->c2 = 1;
        if (s->since_fire >= c->refract) {
            fired = 1;
            s->since_fire = 0;
            s->n_fires++;
        }
    } else if (s->c2 && s->p_q16 + c->p_hyst_q16 < c->p_trip_q16) {
        s->c2 = 0;
    }
    s->n_samples++;
    return fired;
}

void det_sparse_baseline(det_state_t *s, int32_t x, uint32_t a_sparse_q16)
{
    base_update(&s->base_q8, x, a_sparse_q16);
    s->prev_x = x;
}

int32_t det_baseline(const det_state_t *s)
{
    int64_t b = s->base_q8;
    return (int32_t)((b >= 0 ? b + 128 : b - 128) / 256);
}
