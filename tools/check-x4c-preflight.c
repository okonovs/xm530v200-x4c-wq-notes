/* X4C only. No driver device opens, application signals or media startup. */
#include "xmv200.h"
#include "x4c-module-check.h"

int main(void) {
    const char *layout =
        "chip xm530v200\nfps 12\n"
        "sensor SC223A bus=0 addr=0x30 x0=0 y0=0 width=1920 height=1080\n"
        "stream 1920x1080 sensors=0\n";
    struct xmv200_layout l = {0};
    if (xmv200_layout_parse(layout, &l)) return 2;
    int valid = l.n_sensors == 1 && l.n_streams == 1 && l.fps == 12 &&
                l.stream[0].width == 1920 && l.stream[0].height == 1080;
    xmv200_layout_free(&l);

    FILE *mods = fopen("/proc/modules", "r");
    if (!mods) return 3;
    FILE *irq = fopen("/proc/interrupts", "r");
    if (!irq) {
        fclose(mods);
        return 3;
    }
    int matched = x4c_module_check(mods, irq);
    fclose(irq);
    fclose(mods);
    unsigned ram = xmv200_ram_mb();
    printf("layout=%d ram=%u open_stack=%d\n", valid, ram, matched);
    return valid && matched && ram == 64 ? 0 : 1;
}
