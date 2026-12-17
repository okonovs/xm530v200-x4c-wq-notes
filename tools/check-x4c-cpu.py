"""Flag locally built ARM binaries that repeat the X4C Cortex-A7 failure."""
from pathlib import Path
import sys
from elftools.elf.elffile import ELFFile


def check(stream):
    elf = ELFFile(stream)
    if elf["e_machine"] != "EM_ARM" or not elf.little_endian:
        return "unexpected target", False
    section = elf.get_section_by_name(".ARM.attributes")
    if section is None:
        return "no ARM attributes", False
    entries = [a for vendor in section.iter_subsections()
               for block in vendor.iter_subsubsections()
               for a in block.iter_attributes()]
    names = {a.value for a in entries if a.tag == "TAG_CPU_NAME"}
    division = {a.value for a in entries if a.tag == "TAG_DIV_USE"}
    if 2 in division or "cortex-a7" in names:
        return "reject Cortex-A7 or explicit hardware division", False
    if names != {"cortex-a5"}:
        return "unverified CPU profile", False
    return "Cortex-A5 tag, instruction compatibility still unproven", True


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("Pass one or more local ARM executables")
    result = 0
    for name in sys.argv[1:]:
        with Path(name).open("rb") as stream:
            message, ok = check(stream)
        print(Path(name).name, message)
        if not ok:
            result = 1
    sys.exit(result)
