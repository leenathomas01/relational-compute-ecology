/* H01 downstream event characterization — see evfeat.h. UNTESTED ON HARDWARE. */
#include "evfeat.h"

#define SMOOTH 8u   /* moving-average length on the post capture (~7.8 ms at 1024 Hz) */

static int32_t mean_i16(const int16_t *x, uint32_t n)
{
    if (!n) return 0;
    int64_t s = 0;
    for (uint32_t i = 0; i < n; i++) s += x[i];
    return (int32_t)(s / (int64_t)n);
}

static int32_t smoothed(const int16_t *x, uint32_t n, uint32_t i)
{
    uint32_t a = (i >= SMOOTH / 2) ? i - SMOOTH / 2 : 0;
    uint32_t b = a + SMOOTH;
    if (b > n) { b = n; a = (n > SMOOTH) ? n - SMOOTH : 0; }
    return mean_i16(x + a, b - a);
}

static int32_t ms(float samples, float fs) { return (int32_t)(1000.0f * samples / fs + 0.5f); }

void feat_compute(const feat_in_t *in, feat_out_t *o)
{
    o->flags = 0;
    o->precursor = 0;
    o->truncated = 0;
    /* ---- peak of the smoothed post capture ---- */
    uint32_t ipk = 0;
    int32_t pk = -32768;
    for (uint32_t i = 0; i < in->n_post; i++) {
        int32_t v = smoothed(in->post, in->n_post, i);
        if (v > pk) { pk = v; ipk = i; }
    }
    /* ---- baseline by history type ---- */
    int32_t b;
    uint32_t n_pre_used = 0;
    if (in->hist == HIST_RING && in->n_pre >= (uint32_t)(0.3f * in->fs_pre)) {
        /* mean over [-256 ms, -56 ms] before the trigger, clear of the persistence delay */
        uint32_t lo = (uint32_t)(0.256f * in->fs_pre), hi = (uint32_t)(0.056f * in->fs_pre);
        n_pre_used = lo - hi;
        b = mean_i16(in->pre + in->n_pre - lo, n_pre_used);
        o->flags |= FEAT_BASELINE_FROM_PRE;
    } else if (in->hist == HIST_TRACE) {
        b = in->trace_slow;
        o->flags |= FEAT_BASELINE_FROM_TRACE;
    } else if (in->hist == HIST_STATE) {
        b = in->state_baseline;
        o->flags |= FEAT_BASELINE_FROM_STATE;
    } else {
        /* no history: use the capture tail if the signal has returned below half amplitude */
        uint32_t tail = in->n_post / 8;
        int32_t t = mean_i16(in->post + in->n_post - tail, tail);
        int32_t head_min = pk;
        for (uint32_t i = 0; i < in->n_post / 16; i++)
            if (in->post[i] < head_min) head_min = in->post[i];
        if (pk - t > 2 * (pk - head_min) / 3) {
            b = t;
            o->flags |= FEAT_BASELINE_FROM_TAIL;
        } else {
            b = head_min - in->noise_sigma;   /* crude: below the first post samples */
            o->flags |= FEAT_BASELINE_UNKNOWN;
        }
    }
    o->baseline = b;
    o->amplitude = pk - b;
    int32_t a = o->amplitude > 1 ? o->amplitude : 1;
    int32_t l10 = b + a / 10, l50 = b + a / 2, l90 = b + (9 * a) / 10;
    /* ---- rise time and onset from the post capture ---- */
    int32_t i10 = -1, i90 = -1;
    for (int32_t i = (int32_t)ipk; i >= 0; i--) {
        int32_t v = smoothed(in->post, in->n_post, (uint32_t)i);
        if (i90 < 0 && v < l90) i90 = i;
        if (v < l10) { i10 = i; break; }
    }
    if (i10 >= 0 && i90 >= i10) {
        o->rise_ms = ms((float)(i90 - i10), in->fs_post);
        /* onset found after the trigger (slow events) — negative offset */
        o->onset_offset_ms = -ms((float)i10, in->fs_post);
        o->flags |= FEAT_ONSET_EXTRAPOLATED;
    } else {
        /* rise began before the trigger: search pre-trigger samples if available */
        int32_t found = -1;
        if (in->hist == HIST_RING) {
            for (int32_t j = (int32_t)in->n_pre - 1; j >= 0; j--)
                if (in->pre[j] < l10) { found = (int32_t)in->n_pre - 1 - j; break; }
        }
        if (found >= 0) {
            o->onset_offset_ms = ms((float)found + 1.0f, in->fs_pre);
            o->flags |= FEAT_ONSET_FROM_PRE;
        } else {
            /* extrapolate linearly from the first post samples to the 10 % level */
            int32_t v0 = smoothed(in->post, in->n_post, 0);
            int32_t v1 = smoothed(in->post, in->n_post, SMOOTH);
            int32_t slope = v1 - v0;   /* counts per SMOOTH samples */
            int32_t off = (slope > 0) ? (int32_t)(((int64_t)(v0 - l10) * SMOOTH) / slope) : 0;
            if (off < 0) off = 0;
            o->onset_offset_ms = ms((float)off, in->fs_post);
            o->flags |= FEAT_ONSET_EXTRAPOLATED;
        }
        int32_t j90 = -1;
        for (uint32_t i = 0; i <= ipk; i++)
            if (smoothed(in->post, in->n_post, i) >= l90) { j90 = (int32_t)i; break; }
        o->rise_ms = (j90 >= 0) ? ms((float)j90, in->fs_post) + o->onset_offset_ms : -1;
    }
    o->slow = (uint8_t)(o->rise_ms > 300);
    /* ---- duration above 50 % within the capture ---- */
    uint32_t above = 0;
    for (uint32_t i = 0; i < in->n_post; i++)
        if (in->post[i] > l50) above++;
    o->duration_ms = ms((float)above, in->fs_post);
    if (in->post[in->n_post - 1] > l50) o->truncated = 1;
    /* ---- precursor ---- */
    if (in->hist == HIST_RING && in->n_pre >= (uint32_t)(6.5f * in->fs_pre)) {
        uint32_t w = (uint32_t)(5.0f * in->fs_pre);
        int32_t m_pre = mean_i16(in->pre + in->n_pre - (uint32_t)(6.0f * in->fs_pre), w);
        int32_t m_long = mean_i16(in->pre, in->n_pre - (uint32_t)(6.0f * in->fs_pre));
        o->precursor = m_pre - m_long;
        o->flags |= FEAT_PRECURSOR_VALID;
    } else if (in->hist == HIST_TRACE) {
        o->precursor = in->trace_fast - in->trace_slow;
        o->flags |= FEAT_PRECURSOR_VALID;
    }
    (void)n_pre_used;
}
