"""Offline XM530V200 kernel export and OpenIPC module dependency check.

Inputs are a stock kernel partition and the reviewed OpenIPC SquashFS.
No modules are loaded and no target code is executed.
"""
import argparse
import hashlib
import io
import lzma
from pathlib import Path
import re
import struct
import subprocess
import zlib

from elftools.elf.elffile import ELFFile

ROOTFS = "be5d48a04a4e6a0eadbe51e9c619b3d706bfa3a82fdb31a339801febd39d5e91"
PREFIX = "lib/modules/3.10.103+/"
VERMAGIC = b"3.10.103+ SMP mod_unload ARMv7 p2v8"
BASE = 0xC0008000  # ARM kernel virtual base for this image


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def unpack(blob):
    magic, crc, _, size, _, _, data_crc = struct.unpack_from(">7I", blob)
    require(magic == 0x27051956 and size <= len(blob) - 64, "invalid uImage")
    header = blob[:4] + bytes(4) + blob[8:64]
    require(zlib.crc32(header) == crc, "bad header CRC")
    payload = blob[64:64 + size]
    require(zlib.crc32(payload) == data_crc, "bad payload CRC")
    # The ARM decompressor also contains the XZ signature as a literal.
    for match in re.finditer(rb"\xfd7zXZ\x00", payload):
        decoder = lzma.LZMADecompressor(format=lzma.FORMAT_XZ, memlimit=64 << 20)
        try:
            raw = decoder.decompress(payload[match.start():], max_length=16 << 20)
        except lzma.LZMAError:
            continue
        if decoder.eof and b"Linux version 3.10.103+" in raw:
            return raw
    raise ValueError("no complete matching ARM kernel")


def kernel_exports(raw):
    # A Linux 3.10 ARM kernel_symbol is a pair of 32-bit pointers.
    # Require two sorted runs and exact agreement with the adjacent name pool.
    def symbol(i):
        if i < 0 or i + 8 > len(raw):
            return None
        value, name = struct.unpack_from("<II", raw, i)
        if not (BASE <= value < BASE + (16 << 20) and BASE <= name < BASE + len(raw)):
            return None
        match = re.match(rb"[A-Za-z_][A-Za-z_0-9.]*\0", raw[name-BASE:name-BASE+192])
        return match[0][:-1].decode() if match else None

    for marker in re.finditer(b"\x00memcpy\x00", raw):
        ptr = struct.pack("<I", BASE + marker.start() + 1)
        for ref in re.finditer(re.escape(ptr), raw):
            if ref.start() % 4:
                continue
            start = end = ref.start() - 4
            while symbol(start - 8):
                start -= 8
            while symbol(end):
                end += 8
            if end - start < 8000:
                continue
            names = [symbol(i) for i in range(start, end, 8)]
            breaks = [i for i in range(1, len(names)) if names[i] < names[i-1]]
            if len(breaks) != 1 or len(set(names)) != len(names):
                continue
            pool = raw[end:end + sum(len(n)+1 for n in names)]
            if set(pool.split(b"\0")) == {n.encode() for n in names} | {b""}:
                return set(names)
    raise ValueError("unrecognized export table")


def module(data):
    elf = ELFFile(io.BytesIO(data))
    require(elf.little_endian and elf.elfclass == 32 and
            elf["e_machine"] == "EM_ARM" and elf["e_type"] == "ET_REL" and
            elf["e_flags"] >> 24 == 5, "unexpected ARM format")
    meta = elf.get_section_by_name(".modinfo").data().split(b"\0")
    require(any(x.rstrip() == b"vermagic=" + VERMAGIC for x in meta), "vermagic mismatch")
    require(elf.get_section_by_name(".gnu.linkonce.this_module")["sh_size"] == 284,
            "module descriptor size mismatch")
    require(elf.get_section_by_name("__versions") is None, "symbol versions need review")
    require(any(x in (b"license=GPL", b"license=Dual BSD/GPL") for x in meta),
            "verify eligibility for GPL-only symbols")
    imports = {s.name for s in elf.get_section_by_name(".symtab").iter_symbols()
               if s["st_shndx"] == "SHN_UNDEF" and s["st_info"]["bind"] == "STB_GLOBAL"}
    strings = elf.get_section_by_name("__ksymtab_strings")
    exports = set(strings.data().rstrip(b"\0").decode().split("\0")) if strings else set()
    size = sum(s["sh_size"] for s in elf.iter_sections()
               if s.name in ("__ksymtab", "__ksymtab_gpl"))
    require(size == 8 * len(exports), "unexpected export count")
    return imports, exports


def audit(kernel, image):
    require(hashlib.sha256(image.read_bytes()).hexdigest() == ROOTFS, "unreviewed rootfs")

    def read(path):
        return subprocess.check_output(["unsquashfs", "-cat", str(image.resolve()), path])

    deps = {}
    paths = {}
    for line in read(PREFIX + "modules.dep").decode().splitlines():
        path, rest = line.split(":", 1)
        name = Path(path).stem
        require(name not in paths, "duplicate module basename")
        paths[name] = path
        deps[name] = [Path(p).stem for p in rest.split()]
    targets = set(re.findall(r"modprobe (open_\w+)", read("usr/bin/load_xiongmai").decode()))
    require(len(targets) == 24, "unexpected loader inventory")
    targets.update(["xm_v200_sd", "atbm603x_comb_wifi_usb"])
    done = {}
    visiting = set()
    owners = {name: "kernel" for name in kernel}

    def visit(name):
        if name in done:
            return
        require(name not in visiting, "circular module dependency")
        visiting.add(name)
        for dep in deps[name]:
            visit(dep)
        imports, exports = module(read(PREFIX + paths[name]))
        allowed = kernel.union(*(done[dep][1] for dep in deps[name]))
        require(not imports - allowed, f"{name} missing {sorted(imports - allowed)}")
        require(not exports.intersection(owners), f"{name} duplicate export")
        owners.update(dict.fromkeys(exports, name))
        done[name] = imports, exports
        visiting.remove(name)

    for name in sorted(targets):
        visit(name)
    require(owners.get("vpss_isp_online") == "open_isp", "missing online ISP provider")
    require(b"vpss_isp_online\0" in read(PREFIX + paths["open_vpss"]), "check VPSS lookup")
    used = set().union(*(item[0] for item in done.values()))
    print(f"{len(kernel)} kernel exports, {len(done)} modules, {len(used)} distinct strong imports")
    print(f"{len(used & kernel)} kernel imports, {len(used - kernel)} module imports")
    print("Dependency order:", " ".join(done))
    print("Static match only. No runtime, mixed-stack or recovery verification.")
    return done


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kernel_partition", type=Path)
    parser.add_argument("rootfs", type=Path)
    args = parser.parse_args()
    audit(kernel_exports(unpack(args.kernel_partition.read_bytes())), args.rootfs)
