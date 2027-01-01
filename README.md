# Filesystem-FAT16

## Offline engineering handbook

The [FAT16 handbook](docs/FAT16.pdf) explores **Fixed roots and 16-bit chains**. Its 43 pages include a worked image, annotated source, field tables, I/O traces, recovery exercises and a linked index.

The lab pins the provider source at [ee72e340f8bf](https://github.com/Infiltrator-Projects/Filesystem-FAT16/tree/ee72e340f8bf7391b806060e84440fb967d4d506). It exercises the stated geometry. The project’s qualification limits still apply.

Save the original PDF and extract the attached `workshop.zip`. With the Linux development tools listed in the lab, run these commands from the checkout root using a fresh study directory.

```sh
mkdir study
pdfdetach -save 1 -o study/workshop.zip docs/FAT16.pdf
cd study
unzip -q workshop.zip
sh run.sh
python3 construct.py empty
python3 construct.py example
cmp example.img specimen.img
```

The Python constructors use the recorded sector placements for this example. The separate compiled exercise calculates the layout through the formatter. Both work on new regular files without network access. See `START.txt` and `ORIGIN` in the attachment for prerequisites and source revisions.

## Mandatory original operating-system compatibility

**Modern implementation; original filesystem behaviour; complete native compatibility.** This is a binding engineering requirement for this provider, not a claim that qualification is already complete.

- The authoritative target is the original on-disk format and the original operating system(s) for each supported historical version and variant. Use original specifications, manuals, reference implementations and observed original-system behaviour; a modern driver or utility is an independent oracle, not a substitute for the original system.
- Media created or modified by the Common V2 provider must be recognised and usable by the original system, and original-system media must be usable by the provider. Verify bidirectional creation, reading, writing, modification, remounting and native checking/repair wherever applicable. For non-file formats, apply the equivalent native lifecycle and semantics.
- Preserve native signatures, structures, allocation rules, metadata, names, limits, feature flags, ordering, recovery semantics and variant boundaries. Implement every applicable original feature; do not invent unsupported features or silently substitute another format. Default to the original-compatible profile; later legitimate native variants must be explicitly selected where necessary.
- Better algorithms, caching, memory management, indexing, allocation and defragmentation are encouraged only when their externally observable behaviour and resulting media remain fully compatible. No private on-disk journals, reserved-field markers, proprietary extensions or modernised format semantics. Do not consume reserved space contrary to original rules.
- The production implementation remains the canonical Common V2 shared object; no kernel VFS/FUSE, external formatter or alternate production engine may substitute for it. External implementations may be used as independent test oracles only.
- Qualification must include original-system interoperability on genuine hardware or an authentic original OS running in emulation/virtualisation, including both media origins, native limits and variants, and applicable native recovery/maintenance. Record OS/version, geometry, exact source revision, operations, evidence and limitations. Modern-tool exchange, internal tests, packaging, and publication are separate evidence; none alone establishes original-system parity. Never weaken tests or report unsupported operations as successful.
- Treat any discovered incompatibility as a defect, even after a stable release. Keep implementation completion, original-system interoperability and release status distinct; explicitly record unverified scope and do not claim full compatibility before it is demonstrated.


## 1. Purpose and format scope

Microsoft FAT16, with 16-bit allocation entries and fixed root directory. This repository owns the format-specific implementation of `FAT16.so` for InfiltratorOS.

## 2. On-disk architecture and invariants

The FAT16 classification covers 4,085–65,524 data clusters. Validate BPB geometry, FAT capacity, root-entry bounds, data-cluster links and short/long-name directory records. The native engine supports DOS attributes, creation/access/modification dates, volume labels and serial reads; timestamp and code-page conversion must retain format semantics.

## 3. Common V2 implementation and capabilities

Common V2 supplies probe, mount, file and directory operations, volume labels, sync and formatting through the selected FatFs engine. Native namespace and capacity errors are preserved. BOOT uses a bounded read-only host. Relocation and recovery are exposed through the canonical Common V2 DEFRAG group; mutations require the applicable host contract. The canonical entry point is `infiltrator_filesystem_api_v2`. Consumers must negotiate the actual profile and operation masks and use bounded, partition-relative host I/O. A source-level callback does not by itself establish that every format variant or host profile is qualified.

The native allocation domain is derived from the BPB cluster count. At maximum FAT16 geometry, cluster numbers through `0xFFF5` are valid links; out-of-domain reserved markers, bad clusters and end-of-chain markers remain distinct.

## 4. Integrity, mutation, allocation and recovery

FAT16 has no general journal. Exclusive durable host ownership is necessary for writes; verify allocation and references before relocation. Native format and namespace qualification do not establish generic kernel-side SO mounting or physical power-loss recovery. For destructive operations, require the applicable exclusive writable host, durability contract and format-specific validation. Never silently substitute a kernel or FUSE driver or treat a rejected or unavailable operation as success. Preserve original disk-format semantics; relocation and recovery are separate from ordinary file I/O.

## 5. Build, installation and release

The target installation is `/System/Libraries/Filesystems/FAT16.so` and `/System/Resources/Manuals/Filesystems/FAT16.pdf`. The project release policy is a portable amd64 DEB and a CPU-native source-first RUN, with GitHub's automatic source archive; do not treat this policy statement as verification of the current installer payload. The release workflow is the authoritative executable build and package specification. Historical adapters and test artifacts are not additional production filesystem authorities.

## 6. Qualification and limitations

[Recorded qualification workflow](https://github.com/Infiltrator-Projects/Filesystem-FAT16/actions/runs/45519924680) · [Current workflows](https://github.com/Infiltrator-Projects/Filesystem-FAT16/actions?query=branch%3Amain). A successful workflow establishes the tested scope only, not complete original-format parity, physical-media crash safety, or production BOOT/kernel integration. Use disposable images for destructive qualification.

## 7. Technical references and provenance

- [Provider implementation](native/filesystems/fat16/portable/fat16_portable_module.c)
- [Native design or source provenance](native/filesystems/fat16/DESIGN.md)
- [Migration and source history](MIGRATION-PROVENANCE.md)
- [Earlier compact edition drawing source](docs/FAT16.pdfstreams) and [PDF](docs/FAT16.pdf)
- [Project philosophy](docs/PHILOSOPHY.md)
- [Common ABI](https://github.com/Infiltrator-Projects/Libraries)
- [API](docs/API.md)
- [Validation](docs/VALIDATION.md)
- [One-module architecture](docs/ONE_MODULE_END_STATE.md)

The original-format reference and historical migration notes describe different evidence from the current production provider. When descriptions disagree, the current exported descriptor, implementation, executable tests and exact-revision release evidence take precedence.

The [engineering reference](docs/FAT16-TECHNICAL-REFERENCE.md) is the unified technical manual; worked examples are integrated into the appropriate chapters.

The hosted module, firmware carrier and native installer compile from the same pinned Libraries gitlink. The normal build initialises it. GitHub source archives fetch the identical commit recorded in `standalone/COMMON_REVISION`.

## Version 1.0.0 — qualified native scope

The replacement model in tests/qualify_fat.c and rewritten independent canonical exchange and corruption oracle replace the retired monolithic test program. Firmware-loader and package integration gates remain separately mandatory. The namespace checker now uses a one-bit visitation map, demand-sized directory queue and bounded batched reads. On the same 71-directory fixture, peak additional host allocation fell from 94,291 to 50,450 bytes (46.5%); host reads fell from 204 to 198. Run 46252602057 established 200,000 model operations, eight independent concurrent mounts and 16,000 operations, 512/4096-byte host sectors, native media exchange and OVMF execution. The final replacement suite and exact merged revision must pass their own release gates. Supported FAT16 native semantics are unchanged; actual physical power-loss endurance, unusual OEM media beyond qualified fixtures and deployed BOOT/consumer integration remain separate. Release artifacts are the generic amd64 DEB and source-first native RUN, not a kernel driver or FUSE implementation.

## Implementation completion

**Implementation complete — [v1.0.0 published](https://github.com/Infiltrator-Projects/Filesystem-FAT16/releases/tag/v1.0.0).** The release contains the amd64 DEB and source-first native RUN; subsequent changes and additional test scope require separate qualification. Native FAT16 and applicable Common V2 operations define the scope. The rename wrapper preserves native FatFs errors, host read failures, invalid ancestry and corrupt directory chains; an existing destination is not replaced. The padded-table maintenance changes retain the BPB-defined physical mirror stride while bounding working storage to live allocation entries. Existing 4,085- and 4,086-cluster FAT16 media remain recognized; formatting and resizing retain the documented conservative lower limit of 4,087 clusters for Windows interoperability. No POSIX links, sparse files, journalling, snapshots or Unix permissions are required. Physical qualification and further optimisation do not extend the implementation scope.
