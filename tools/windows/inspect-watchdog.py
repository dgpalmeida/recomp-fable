"""List possible x86 return addresses from the Windows watchdog's GS dump."""
import argparse
import hashlib
from pathlib import Path
import re
import struct

from capstone import Cs, CS_ARCH_X86, CS_MODE_32


ROOT = Path(__file__).resolve().parents[2]
XBE = ROOT / "work/xemu/jogo4/Fable-Europe-data/default.xbe"
SHA256 = "631de20a7a2a52556a9e25bafc460c6583380ce87bde65f00082edb4c8010358"


def executable_sections(data):
    base, = struct.unpack_from("<I", data, 0x104)
    count, table = struct.unpack_from("<II", data, 0x11C)
    for index in range(count):
        flags, va, size, offset, length = struct.unpack_from(
            "<5I", data, table - base + index * 56)
        if flags & 4:
            yield va, data[offset:offset + min(size, length)]


def candidates(cs, sections, ret):
    # Direct E8 and indirect FF /2. A byte match alone cannot prove a frame.
    for va, code in sections:
        end = ret - va
        if not 0 < end <= len(code):
            continue
        for start in range(max(0, end - 7), end - 1):
            if code[start] not in (0xE8, 0xFF):
                continue
            for addr, size, op, args in cs.disasm_lite(code[start:end], va + start, 1):
                if op == "call" and addr + size == ret:
                    yield f"{addr:08X} call {args}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    args = parser.parse_args()
    data = XBE.read_bytes()
    if hashlib.sha256(data).hexdigest() != SHA256:
        parser.error("Expected default.xbe MS20902E")
    sections = list(executable_sections(data))
    cs = Cs(CS_ARCH_X86, CS_MODE_32)
    found = False
    metrics = re.compile(r"(\d+) flips\)|reports (\d+)|ordinal (277|294) x(\d+)")
    counters = {}
    at_east = None
    last_path = ""
    with args.log.open(errors="replace", encoding="utf-8") as log:
        for line in log:
            if "[PATH]" in line:
                last_path = line.strip()
                if "startoakvaleeast.tng" in line.lower():
                    at_east = counters.copy()
            sample = metrics.search(line)
            if sample:
                flips, reports, ordinal, count = sample.groups()
                if flips:
                    counters["flips"] = int(flips)
                elif reports:
                    counters["reports"] = int(reports)
                else:
                    counters[ordinal] = int(count)
            if "[WATCHDOG]" in line:
                print(last_path)
                if at_east is not None:
                    print("Last samples before StartOakValeEast.tng:", at_east)
                print("Last samples before watchdog:", counters)
            if line.lstrip().startswith(("[STACK]", "[WATCHDOG]", "regs:", "peek:",
                                         "NV2A USER", "NV2A PFIFO")):
                print(line.strip())
            match = re.search(r"\bGS ([0-9A-F]{8}) ([0-9A-F]{8})", line)
            if match:
                found = True
                slot, ret = match.groups()
                for call in candidates(cs, sections, int(ret, 16)):
                    print(f"GS {slot} {ret}  {call}")
    if not found:
        parser.error("No GS stack dump in log")


if __name__ == "__main__":
    main()
