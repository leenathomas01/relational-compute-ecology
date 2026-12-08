/* H01: copy samples out of a circular buffer into linear scratch. UNTESTED ON HARDWARE. */
#ifndef H01_RINGUTIL_H
#define H01_RINGUTIL_H
#include <stdint.h>

/* Copy the n samples that precede absolute sample index `end` (exclusive) from ring[ring_n]
 * into dst (oldest first). Absolute indices count samples since the stream started. */
static inline void ring_copy_before(const int16_t *ring, uint32_t ring_n, uint32_t end,
                                    uint32_t n, int16_t *dst)
{
    if (n > end) n = end;
    uint32_t start = end - n;
    for (uint32_t k = 0; k < n; k++)
        dst[k] = ring[(start + k) % ring_n];
}

#endif
