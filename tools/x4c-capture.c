#include <stdio.h>
#include <stdint.h>
#include "xmv200.h"

int x4c_capture(struct xmv200_venc *v, FILE *out, unsigned frames, size_t budget, uint64_t (*now_ms)(void), uint64_t deadline_ms)
{
    if (!v || !out || frames == 0 || budget == 0 || !now_ms) {
        return -1;
    }

    static uint8_t encode_buf[2 * 1024 * 1024];
    size_t total_written = 0;

    for (unsigned i = 0; i < frames; i++) {
        if (now_ms() >= deadline_ms) {
            return -1;
        }

        struct xmv200_frame f;
        if (xmv200_frame_get(&f) != 0) {
            return -1;
        }

        if (now_ms() >= deadline_ms) {
            xmv200_frame_release(&f);
            return -1;
        }

        if (f.chn != 0 || f.width != 1920 || f.height != 1080) {
            xmv200_frame_release(&f);
            return -1;
        }

        xmv200_ae_frame(&f);

        int len = xmv200_venc_encode(v, &f, encode_buf, sizeof(encode_buf));
        xmv200_frame_release(&f);

        if (len <= 0) {
            return -1;
        }

        if ((size_t)len > sizeof(encode_buf)) {
            return -1;
        }

        if ((size_t)len > budget - total_written) {
            return -1;
        }

        if (now_ms() >= deadline_ms) {
            return -1;
        }

        size_t written = fwrite(encode_buf, 1, (size_t)len, out);
        if (written != (size_t)len) {
            return -1;
        }

        total_written += written;

        if (fflush(out) != 0) {
            return -1;
        }

        if (ferror(out)) {
            return -1;
        }

        if (now_ms() >= deadline_ms) {
            return -1;
        }
    }

    return 0;
}
