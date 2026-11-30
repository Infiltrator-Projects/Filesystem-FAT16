# Filesystem-FAT16 validation and release criteria

Current qualification is governed by the [release workflow](../.github/workflows/release.yml). The native installer downloads its exact Git revision; historical BUILD-INFO and separate-driver evidence do not define the present package.

**Completion standard:** [one FAT16.so shared across consumers](ONE_MODULE_END_STATE.md). Boot's actual SO loading/Linux handoff and Defragmenter's unchanged write/recovery host are now exercised against identical module bytes. Kernel SO mount/root behavior and physical firmware remain separate acceptance gates.

## Historical shared-module integration evidence

Boot's `tests/run-so-tests.sh` validates the matching generic ABI header,
malformed ELF rejection and the production UEFI file adapter against independent
FAT media. `tests/test_so_boot.py` boots the production Boot EFI and a real Linux
EFI-stub kernel/initramfs through this same object in OVMF, including a rejected
module case that cannot silently boot through firmware FAT.

This repository's `tests/check-fat16-lifecycle.sh` retains V3 read/write and
V4 format/metadata/free-space behavior with independent dosfstools checks at
512-byte and 4-KiB sector sizes. `tests/boot_defrag_compat.py` builds the unchanged
Defragmenter host/core and its authoritative Common target from the pinned
consumer checkout. It checks identical module hashes, the unchanged ABI header,
Defragment/Growth Defrag, wrong-format rejection, recovery at four journal
stages, wrong-inode refusal and interruptions after real device-write calls.
These process-interruption tests do not simulate physical power loss.

## Evidence separation

1. Source copied: import hash, local source files and preserved notices, but NO functional qualification.
2. Build: native compiler produces an ELF DYN `FAT16.so` with no unexpected dynamic dependencies.
3. ABI: correct width metadata, the sole Common V2 interface, no substitution by another format.
4. Fixture: the current `tests/qualify_fat.c` model and independent exchange/corruption oracle exercise the exact standalone shared object. Earlier fixture names below are historical evidence.
5. Integration: Defragmenter uses the Common V2 provider to map, relocate and recover disposable independently formatted FAT images, including interrupted-journal stages and independent post-verification.
6. Packaging: inspect exact owned paths in the Debian archive; install the native `.run`, verify native package version, source revision, build profile and module/PDF SHA-256, and ensure the other format remains unchanged.
7. Hardware: physical removable media, supported distributions/kernels and actual UEFI firmware testing. CI and QEMU are not substitutes for hardware evidence.

## Native PGO qualification

The aggressive native installer compiles a temporary instrumented shared object and trains it with the fragmented-file read fixture and the formatting, writing and metadata fixture on a disposable regular-file image. A nonempty measured GCC profile is mandatory before rebuilding with PGO; only the temporary training object may link the host profiling runtime. The final -O3, CPU-native, LTO and trained-PGO module must retain freestanding -nostdlib linkage, zero dynamic dependencies and its exact FAT ABI identity.

The training data does not cover every defragmentation or crash-recovery path, and successful optimisation flags do not establish a measured performance improvement.

## CI contract

The following legacy test descriptions preserve earlier evidence, not the current test regime. See the v1.0.0 scope below and [current tests](../tests/README.md).

`tests/fat16_complete_test.py` checks V5 against independent raw directory/BPB
oracles, dosfstools and mtools, plus exact cluster boundaries, 32 geometry
combinations, OEM short names, root exhaustion and a sparse maximum-size file.
The lifecycle script also independently checks formatting for sector sizes
512, 1024, 2048 and 4096. Defragmenter's unchanged host tests include a maximal
FAT16 volume with links through clusters FFF0 and FFF5 and preservation of
creation fractions, dates and attributes during relocation.

The release's Boot consumer job builds the pinned released Boot source and
tests both portable and native module bytes with the production ELF loader,
UEFI protocol adapter and a real Linux kernel/initramfs under OVMF. The
negative case requires failure even when firmware has native FAT support.

Run `make check`, `make release`, inspect the resulting package, invoke `.run --profile aggressive --system-package-mode` in a disposable Ubuntu runner, and independently verify installed ABI and package ownership. Publishing is permitted only after the successful release-job gate on the exact main commit. GitHub release source ZIP is automatic with the version tag and is not a third uploaded asset.

## Outstanding confidence limits

The first standalone package covers only the shared object, not independent `.ko` or `.efi` install/boot. Broad fuzzing of malformed BPBs, interrupted media writes, durability under physical power loss, alignment/geometry variations, cross-architecture support and exact Defragmenter release pairing remain separate gates. Do not label these fully qualified merely from a green compilation workflow.

## Upper allocation-domain regression (0.1.31)

The production shared-object test independently constructs a 65,524-data-cluster
volume with directory and regular-file links in 0xFFF0–0xFFF5. It checks
mount, integrity, file and directory extent maps, allocation state, native
relocation planning and persistent-handle payload reads at the boundary.
Qualification is established by the exact-commit workflow, not this text.

## Version 1.0.0 — qualified native scope

The replacement model in tests/qualify_fat.c and rewritten independent canonical exchange and corruption oracle replace the retired monolithic test program. Firmware-loader and package integration gates remain separately mandatory. The namespace checker now uses a one-bit visitation map, demand-sized directory queue and bounded batched reads. On the same 71-directory fixture, peak additional host allocation fell from 94,291 to 50,450 bytes (46.5%); host reads fell from 204 to 198. Run 46252602057 established 200,000 model operations, eight independent concurrent mounts and 16,000 operations, 512/4096-byte host sectors, native media exchange and OVMF execution. The [v1.0.0 release](https://github.com/Infiltrator-Projects/Filesystem-FAT16/releases/tag/v1.0.0) is published; subsequent revisions require their own release gates. Supported FAT16 native semantics are unchanged; actual physical power-loss endurance, unusual OEM media beyond qualified fixtures and deployed BOOT/consumer integration remain separate. Release artifacts are the generic amd64 DEB and source-first native RUN, not a kernel driver or FUSE implementation.
