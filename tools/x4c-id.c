/* XM530V200 B1. Read-only subset of upstream xmv200-test probe and board.c. */
#include <stdio.h>
#include "xmv200.h"
int main(void) {
    for (int bus = 0; bus < 3; bus++) {
        for (int addr = 0x30; addr <= 0x32; addr += 2) {
            uint32_t hi, lo, ext;
            if (xmv200_i2c_read(bus, addr, 0x3107, 2, &hi, 1) ||
                xmv200_i2c_read(bus, addr, 0x3108, 2, &lo, 1))
                continue;
            unsigned id = ((hi & 255) << 8) | (lo & 255);
            if (!id || id == 0xffff) continue;
            printf("bus=%d addr=%02x id=%04x", bus, addr, id);
            if (id == 0xcb3e) {
                if (xmv200_i2c_read(bus, addr, 0x801b, 2, &ext, 1)) {
                    puts(" variant=unknown");
                    return 2;
                }
                printf(" ext=%02x variant=%s\n", ext & 255, (ext & 255) ? "SC223AP" : "SC223A");
                return 0;
            }
            puts(" variant=unknown");
        }
    }
    return 1;
}
