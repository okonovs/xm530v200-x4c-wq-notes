/* Host-only SC223A tuning check. Link without the device backend. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "xmv200_priv.h"

/* Only upstream's in-memory register recorder may consume writes. */
void (*xmv200_i2c_divert)(uint32_t, uint32_t);
int xmv200_i2c_write(int bus, uint8_t dev, uint32_t reg, int rb,
                     uint32_t val, int vb) {
    if (!xmv200_i2c_divert) abort();
    xmv200_i2c_divert(reg, val);
    return 0;
}
int xmv200_i2c_read(int bus, uint8_t dev, uint32_t reg, int rb,
                    uint32_t *val, int vb) {
    abort();
}

int main(int argc, char **argv) {
    char text[8192] = {0};
    struct xmv200_layout l = {0};
    size_t n = fread(text, 1, sizeof text, stdin);
    if (argc != 2 || !n || n == sizeof text || ferror(stdin) ||
        memchr(text, 0, n) || xmv200_layout_parse(text, &l)) return 2;
    const struct xmv200_layout_sensor *s = &l.sensor[0];
    if (!l.chip || strcmp(l.chip, "xm530v200") || l.n_sensors != 1 ||
        !s->model || strcmp(s->model, "SC223A") || s->hdr > 0 || s->dvp)
        return 2;
    xmv200_tunings_dir(argv[1]);
    if (xmv200_tunings_load(l.chip)) return 3;
    const struct xmv200_sns_tuning *online = NULL;
    for (int i = 0; i < xmv200_sns_n; ++i) {
        const struct xmv200_sns *p = &xmv200_sns_tab[i];
        if (strcmp(p->name, s->model) || !p->tuning->chip ||
            strcmp(p->tuning->chip, l.chip) || xmv200_tuning_bpu(p->tuning))
            continue;
        if (online) return 4;
        online = p->tuning;
    }
    if (!online) return 4;
    const struct xmv200_sns_drv *driver = NULL;
    const struct xmv200_sns_mode *mode = xmv200_sns_find(s->model, online, &driver);
    if (!driver || !mode || mode->attr.hdr || mode->attr.dvp) return 5;
    struct xmv200_sns_dev dev = {s->bus, s->addr, 0};
    /* Zero fallback prevents the requested rate from passing by default. */
    unsigned fps = xmv200_sns_capture_fps(driver, mode, online, &dev, 0);
    printf("%s %ux%u matched=%u requested=%u\n", mode->name,
           online->width, online->height, fps, l.fps);
    /* Final SC223A output dimensions in the selected mode table. */
    unsigned dim[4] = {0}, seen = 0;
    for (int i = 0; i < mode->n; ++i) {
        unsigned k = mode->regs[i].reg - 0x3208u;
        if (k >= 4) continue;
        dim[k] = mode->regs[i].val;
        seen |= 1u << k;
    }
    if (seen == 15)
        printf("sensor table %ux%u\n", dim[0] * 256 + dim[1],
               dim[2] * 256 + dim[3]);
    else
        puts("sensor table dimensions unknown");
    int result = fps && fps == l.fps ? 0 : 6;
    xmv200_layout_free(&l);
    return result;
}
