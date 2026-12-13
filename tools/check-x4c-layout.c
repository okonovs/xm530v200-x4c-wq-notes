/* Host only. Link with upstream libraries/libxmv200/layout.c and read stdin. */
#include <stdio.h>
#include <string.h>
#include "xmv200.h"

int main(void) {
    char input[4096], output[4096];
    struct xmv200_layout l = {0};
    size_t n = fread(input, 1, sizeof input, stdin);
    if (!n || n == sizeof input || ferror(stdin)) return 1;
    input[n] = 0;
    if (xmv200_layout_parse(input, &l)) return 1;
    int ok = l.chip && !strcmp(l.chip, "xm530v200") && l.fps == 20 &&
        l.n_sensors == 1 && (!l.sensor[0].model || !strcmp(l.sensor[0].model, "SC223A")) &&
        l.sensor[0].bus == 0 && l.sensor[0].addr == 0x30 &&
        l.sensor[0].width == 1920 && l.sensor[0].height == 1080 &&
        l.n_streams == 1 && l.stream[0].sensors == 1 &&
        l.stream[0].width == 1920 && l.stream[0].height == 1080 &&
        xmv200_layout_format(&l, output, sizeof output) == (int)n &&
        !memcmp(input, output, n);
    xmv200_layout_free(&l);
    return ok ? 0 : 1;
}
