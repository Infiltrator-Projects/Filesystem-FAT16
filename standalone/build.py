#!/usr/bin/env python3
"""Build precisely one freestanding Linux FAT shared object."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
WIDTH = int((ROOT / "standalone" / "WIDTH").read_text().strip())
NAME = f"FAT{WIDTH}.so"
BASE = ROOT / "native/filesystems/fat"
DEF = BASE / "defrag"
MOD = BASE / "module"
PORT = BASE / "portable"
SOURCES = [MOD / f"fat{WIDTH}_module.c"] + [
    PORT / n for n in ("fatfs_module.c", "ff.c", "ffunicode.c", "fatfs_libc.c")
]
INCLUDES = [MOD, PORT, ROOT / "src/infiltratr-common/include"]
EXPORTS = ("infiltrator_filesystem_api_v2",)

def run(args):
    subprocess.run([str(a) for a in args], check=True)

def inspect(module):
    if module.name != NAME or not module.is_file():
        raise RuntimeError("Missing correctly named filesystem module")
    elf = subprocess.check_output(["readelf", "-h", str(module)], text=True)
    if "DYN (Shared object file)" not in elf or "Advanced Micro Devices X86-64" not in elf:
        raise RuntimeError("Module is not an x86-64 ELF shared object")
    exports = subprocess.check_output(["readelf", "-Ws", str(module)], text=True)
    for symbol in EXPORTS:
        if symbol not in exports:
            raise RuntimeError("Missing ABI export: " + symbol)
    # Inspect the dynamic symbol table, not the full ELF symbol table:
    # the only public filesystem ABI entry must be Common V2.
    dynamic = subprocess.check_output(
        ["readelf", "--dyn-syms", "-W", str(module)], text=True)
    public = []
    for line in dynamic.splitlines():
        fields = line.split()
        if (len(fields) >= 8 and fields[0].endswith(":") and
                fields[6] != "UND" and fields[4] in ("GLOBAL", "WEAK")):
            public.append(fields[7])
    if sorted(public) != sorted(EXPORTS):
        raise RuntimeError("Non-V2 or unexpected public ABI exports: " + repr(public))
    meta = subprocess.check_output(["readelf", "-p", ".ifsmeta", str(module)], text=True)
    for api in (3, 4, 5):
        if f"IFS-MODULE:fat{WIDTH}:{api}" in meta:
            raise RuntimeError("Unexpected historical filesystem ABI identity")
    if f"IFS-MODULE:fat{WIDTH}:common2" not in meta:
        raise RuntimeError("Missing Common V2 identity")
    for deprecated in ("infiltrator_filesystem_defrag_v1", "infiltrator_filesystem_api_v1", "infiltrator_filesystem_module_v1",
                       "infiltrator_filesystem_boot_v1"):
        if deprecated in exports:
            raise RuntimeError("Retired filesystem export found: " + deprecated)
    if "(NEEDED)" in subprocess.check_output(["readelf", "-d", str(module)], text=True):
        raise RuntimeError("Unexpected runtime shared-library dependency")
    relocations = subprocess.check_output(["readelf", "-Wr", str(module)], text=True)
    for line in relocations.splitlines():
        if "R_X86_64_" in line and "R_X86_64_RELATIVE" not in line:
            raise RuntimeError("Unsupported boot-profile relocation: " + line)
    dynamic = subprocess.check_output(["readelf", "--dyn-syms", "-W", str(module)], text=True)
    for obsolete in ("infiltrator_filesystem_module_v3", "infiltrator_filesystem_module_v4",
                     "infiltrator_filesystem_module_v5"):
        if obsolete in dynamic: raise RuntimeError("Historical filesystem symbol is exported: "+obsolete)
    for line in dynamic.splitlines():
        fields = line.split()
        if "UND" in fields and fields[0] != "0:":
            raise RuntimeError("Undefined boot-profile import: " + line)

def compile_module(module, flags, training=False):
    """Use host profiling libraries only for the throwaway instrumented pass."""
    args = [os.environ.get("CC", "cc"), *flags]
    for directory in INCLUDES:
        args += ["-I", directory]
    if not training:
        args += ["-nostdlib"]
    args += ["-shared", "-Wl,-Bsymbolic", "-Wl,-z,defs", "-Wl,-z,relro", "-Wl,-z,noexecstack",
             "-Wl,-z,now", "-o", module, *SOURCES]
    args += ["-Wl,--version-script=" + str(ROOT / "standalone/v2-only.map")]
    run(args)
    if not training:
        inspect(module)



def train_profile(module, workspace):
    """Exercise the actual Common V2 module on disposable media."""
    test(module)

def build(profile, module):
    run(["bash", ROOT / "standalone/prepare-common.sh"])
    module.parent.mkdir(parents=True, exist_ok=True)
    flags = ["-std=c11", "-fPIC", "-mno-red-zone", "-fno-stack-protector", "-fno-builtin",
             "-fno-tree-loop-distribute-patterns", "-U_FORTIFY_SOURCE", "-D_FORTIFY_SOURCE=0",
             "-ffreestanding", "-fvisibility=hidden", "-D_GNU_SOURCE",
             "-D_FILE_OFFSET_BITS=64", f"-DIFS_FATFS_ONLY={WIDTH}"]
    if profile == "portable":
        flags += ["-O2", "-march=x86-64", "-mtune=generic"]
    else:
        flags += ["-O3", "-march=native", "-mtune=native", "-flto=auto"]
        # Firmware owns its extended register state before the kernel starts.
        # Keep native/PGO optimisation without requiring AVX/AMX XCR0 setup.
        flags += ["-mno-avx", "-mno-avx2", "-mno-avx512f", "-mno-amx-tile"]
    for directory in INCLUDES:
        if not directory.is_dir():
            raise RuntimeError("Required copied source missing: " + str(directory))
    if profile == "portable":
        compile_module(module, flags)
    else:
        # Identical module/source paths across generate/use passes are required.
        with tempfile.TemporaryDirectory(prefix=f"fat{WIDTH}-pgo-", dir=module.parent) as tmp:
            workspace = Path(tmp)
            profiles = workspace / "profiles"
            profiles.mkdir()
            compile_module(module, flags + ["-fprofile-generate=" + str(profiles)],
                           training=True)
            train_profile(module, workspace)
            if not any(p.is_file() and p.stat().st_size for p in profiles.rglob("*.gcda")):
                raise RuntimeError("FAT PGO training did not produce measured profile data")
            compile_module(module, flags + ["-fprofile-use=" + str(profiles),
                                          "-fprofile-correction", "-fprofile-partial-training"])
        inspect(module)  # final release must have zero runtime library dependencies
    return flags

def test(module):
    # Independent black-box oracle: no internal native parser linkage.
    independent = module.parent / f"fat{WIDTH}-independent-test"
    run([os.environ.get("CC", "cc"), "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
         "-I", ROOT / "src/infiltratr-common/include", ROOT / "tests/independent_v2.c",
         "-ldl", "-o", independent])
    run([independent, module, str(WIDTH)])
    exe = module.parent / f"fat{WIDTH}-module-test"
    # Exercise the internal parser directly; no public V1 symbol is needed.
    run([os.environ.get("CC", "cc"), "-std=c11", "-O2",
         "-Wall", "-Wextra", "-Werror", "-I", MOD,
         ROOT / "tests" / f"fat{WIDTH}_module_test.c",
         MOD / f"fat{WIDTH}_module.c", "-o", exe])
    run([exe])
    abi_test = module.parent / "fat16-common-v2-test"
    run([os.environ.get("CC", "cc"), "-std=c11", "-O2", "-Wall",
         "-Wextra", "-Werror", "-I", ROOT / "src/infiltratr-common/include",
         ROOT / "tests/common_v2_abi_test.c", "-ldl", "-o", abi_test])
    run([abi_test, module])
    media_test = module.parent / "fat16-v2-media-test"
    run([os.environ.get("CC", "cc"), "-std=c11", "-O2", "-Wall",
         "-Wextra", "-Werror", "-I", ROOT / "src/infiltratr-common/include",
         ROOT / "tests/fatfs_common_format_test.c", "-ldl", "-o", media_test])
    with tempfile.TemporaryDirectory(prefix="fat16-v2-media-") as workspace:
        image = Path(workspace) / "exclusive-disposable.img"
        with image.open("wb") as out:
            out.truncate(16 * 1024 * 1024)
        run([media_test, module, image, "512"])
        # Sparse disposable images; exercise native FAT16 selection where
        # automatic sizing would otherwise choose FAT12, and refusal of
        # a volume too small for the requested width without media writes.
        for size, sector, mode in ((3 * 1024 * 1024, 512, "--format-only"),
                                   (24 * 1024 * 1024, 4096, "--format-only"),
                                   (1024 * 1024, 512, "--reject-small")):
            with image.open("wb") as out:
                out.truncate(size)
            run([media_test, module, image, str(sector), mode])
    abi_test.unlink(missing_ok=True)
    media_test.unlink(missing_ok=True)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", choices=("portable", "aggressive"), default="portable")
    parser.add_argument("--output", type=Path, default=ROOT / "build" / NAME)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    module = args.output.resolve()
    flags = build(args.profile, module)
    if args.check:
        test(module)
    print("QUALIFIED", NAME, args.profile, " ".join(flags))

if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, OSError, subprocess.CalledProcessError) as exc:
        sys.exit(f"Build failed: {exc}")

# Shared standalone release.py adapter. Keep native compilation filesystem-specific,
# but use the identical verified Python source-embedded RUN/DEB packager everywhere.
REPO = "Filesystem-FAT16"
SLUG = REPO.lower()
PACKAGE = "infiltrator-" + SLUG

PDF = Path("docs/FAT16.pdf")

def install_deps():
    # Resolve only build-time tools; installed .so and PDF have no Python dependency.
    packages = ("build-essential", "binutils", "python3", "dpkg-dev", "cmake")
    missing = [p for p in packages if subprocess.run(
        ["dpkg-query", "-W", "-f=$" + "{Status}", p],
        capture_output=True, text=True).stdout.strip() != "install ok installed"]
    tools = ("cc", "readelf", "dpkg-deb", "dpkg-query", "cmake", "objcopy")
    if missing or any(__import__("shutil").which(cmd) is None for cmd in tools):
        prefix = [] if os.geteuid() == 0 else ["sudo"]
        apt = [*prefix, "apt-get", "-o", "DPkg::Lock::Timeout=-1"]
        run([*apt, "update"])
        run([*apt, "install", "-y", "--no-install-recommends", *packages])

def dependencies(module):
    inspect(module)
    return "libc6"

def prepare_release_source():
    run(["bash", ROOT / "standalone/prepare-common.sh"])

def embedded_source_files():
    return []

def cleanup_test_artifacts(module):
    (module.parent / f"fat{WIDTH}-independent-test").unlink(missing_ok=True)
    (module.parent / f"fat{WIDTH}-module-test").unlink(missing_ok=True)

def release_source_files():
    if (ROOT / ".git").exists():
        names = subprocess.check_output(["git", "-C", str(ROOT), "ls-files", "-z"])
        paths = [Path(os.fsdecode(p)) for p in names.split(b"\0") if p]
    else:
        paths = [p.relative_to(ROOT) for p in ROOT.rglob("*") if p.is_file()]
    chosen = []
    for p in paths:
        q = p.as_posix()
        selected = (
            (q.startswith("native/filesystems/fat/") and
             not q.startswith("native/filesystems/fat/defrag/")) or
            q.startswith("standalone/") or q.startswith("docs/") or
            q in ("README.md", "VERSION", "MIGRATION-PROVENANCE.md",
                  "tests/common_v2_abi_test.c", f"tests/fat{WIDTH}_module_test.c",
                  "tests/fatfs_common_format_test.c", "tests/independent_v2.c")
        )
        if selected and (ROOT / p).is_file() and not (ROOT / p).is_symlink():
            chosen.append(p)
    if len(chosen) < 35:
        raise RuntimeError("Insufficient source files for full independent build")
    return sorted(set(chosen))
