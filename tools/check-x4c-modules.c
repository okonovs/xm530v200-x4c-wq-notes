#include "x4c-module-check.h"

/* Host only. Pass saved /proc/modules and /proc/interrupts, in that order. */
int main(int argc, char **argv) {
    if (argc != 3) return 2;
    FILE *modules = fopen(argv[1], "r");
    if (!modules) return 2;
    FILE *interrupts = fopen(argv[2], "r");
    if (!interrupts) {
        fclose(modules);
        return 2;
    }
    int match = x4c_module_check(modules, interrupts);
    fclose(interrupts);
    fclose(modules);
    puts(match ? "Open module and interrupt signature matched."
               : "Missing, conflicting or unrecognized media stack.");
    return match ? 0 : 1;
}
