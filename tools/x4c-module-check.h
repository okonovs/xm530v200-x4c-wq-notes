#ifndef X4C_MODULE_CHECK_H
#define X4C_MODULE_CHECK_H

/* Passive prerequisite for the X4C open-driver build. Never loads a module.
 * A match does not establish exclusive use or authorize hardware startup. */
#include <stdio.h>
#include <string.h>

static int x4c_module_check(FILE *modules, FILE *interrupts) {
    static const char *const required[] = {
        "open_rgn", "open_mmz", "open_vb", "open_sys", "open_isp",
        "open_vpss", "open_venc", "open_hevc"
    };
    static const char *const conflicts[] = {
        "rgn", "mmz", "vb", "sys", "isp", "vi", "open_vi", "vpss", "venc", "hevc"
    };
    char line[1024], name[64], state[32];
    unsigned seen = 0, stores = 0;
    if (!modules || !interrupts) return 0;
    while (fgets(line, sizeof line, modules)) {
        if (!strchr(line, '\n') ||
            sscanf(line, "%63s %*s %*s %*s %31s", name, state) != 2)
            return 0;
        for (size_t i = 0; i < sizeof conflicts / sizeof *conflicts; i++)
            if (!strcmp(name, conflicts[i])) return 0;
        for (size_t i = 0; i < sizeof required / sizeof *required; i++) {
            if (strcmp(name, required[i])) continue;
            if (strcmp(state, "Live") || (seen & (1u << i))) return 0;
            seen |= 1u << i;
        }
    }
    if (ferror(modules) || seen != (1u << (sizeof required / sizeof *required)) - 1)
        return 0;
    while (fgets(line, sizeof line, interrupts)) {
        if (!strchr(line, '\n') || strstr(line, "vi_yuv_store") ||
            strstr(line, "viex_yuv_store")) return 0;
        char irq[32], owner[64], extra;
        if (sscanf(line, "%31s", irq) != 1 || strcmp(irq, "68:")) continue;
        /* The sampled board has two CPU columns and one GIC owner. */
        if (sscanf(line, " 68: %*[0-9] %*[0-9] GIC %63s %c", owner, &extra) != 1 ||
            strcmp(owner, "vpss_store")) return 0;
        stores++;
    }
    return !ferror(interrupts) && stores == 1;
}
#endif
