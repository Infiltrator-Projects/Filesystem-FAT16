# Filesystem-FAT16 ABI and consumer contract

The x86-64 ELF shared object at `/System/Filesystems/FAT16.so` exposes
`infiltrator_filesystem_api_v2` for applications and BOOT. The Common
descriptor identifies `fat16` and exposes CORE file and directory operations
and VOLUME query, label, sync and format operations. The ELF identity marker
is `IFS-MODULE:fat16:common2`.

The canonical Common V2 DEFRAG group supplies extent mapping, planning,
execution, verification, recovery and plan release. Common V2 also supplies
allocation mapping, metadata, persistent file and directory handles, native
repair and media maintenance. No separate Defragmenter ABI is exported.

## Native metadata and volume operations

The declarations are in `native/filesystems/fat/portable/fatfs_module.h`.
The following describes internal engine semantics; clients use Common V2 callbacks.

`metadata(path, out)` returns size, attributes, UTF-8 long and short names, and
packed FAT local dates/times. Creation fractions count 10 ms units (0–199)
within the packed two-second creation interval. Access has date precision.
`set_times(path, times, mask)` requires `structure_bytes == sizeof(*times)`
and reserved fields zero. Mask bits 1/2/4 select creation/modification/access;
unselected fields are preserved. Invalid dates, including 2100-02-29, times
or fractions are rejected before writing. A zero creation date/time/fraction
or zero access date explicitly clears that optional field. Modification dates
must be valid and nonzero. Writes update modification and access dates from
the caller's clock; successful nonempty native reads update the access date if
the caller supplies a valid current date. BOOT's Common V2 read-only host
never performs this update. Modification-only updates preserve creation.

`get_label(buffer, bytes, serial)` returns the UTF-8 root volume label and,
if requested, the BPB volume serial. Use a 34-byte label buffer. `set_label`
accepts up to eleven OEM bytes, uppercases the label, trims trailing spaces,
and removes it for an empty string. Invalid characters or unrepresentable
names fail. The authoritative root label and an existing extended BPB label
are updated together; ordinary FAT writes are not failure-atomic.

`set_codepage(cp)` is allowed only while unmounted. CP437 is the default;
supported pages are 437, 720, 737, 771, 775, 850, 852, 855, 857, 860, 861,
862, 863, 864, 865, 866, 869, 932, 936, 949 and 950. The volume does not
record its OEM page; the caller selects it. Long-name API strings remain
UTF-8. Each separately loaded image owns its selection. `flush()` reports the
host's durable-flush result. Filesystem operations already close and sync
their temporary handles before returning success.

## Constraints

BOOT runs the freestanding Common V2 ELF through its generic loader.
One relocated image supports up to eight independently mounted volumes. It supplies bounded read-only block
I/O and never invokes the relocation or journal recovery interface.
Native builds use CPU tuning, LTO and trained PGO and avoid AVX/AMX state
requirements in firmware.

The portable API supports eight active volumes per loaded module, with serialized operations and independent media ownership. Formatting is destructive and not atomic on write failure. Clean capacity failures are preflighted and unused growth is rolled back; interrupted media I/O may still leave partial changes. Format-identity checks and independent readback are required. The module's own source and documented on-disk contracts are authoritative; a GUI geometry guess does not authorise mutation.

## Transitional platform adapters (not the end state)

`fat16.ko` is kernel-version dependent and relies on a compatible Linux FAT core. `FAT16.efi` requires EDK2 and firmware qualification. Neither is treated as the same ABI as this shared object and neither is installed by the independent initial Debian package.

## Native compatibility limits

Cluster links are valid from 2 through the BPB-derived maximum, including
0xFFF0–0xFFF5 when within the volume. Bad (0xFFF7), EOC (0xFFF8–0xFFFF), and
out-of-domain reserved values remain distinct. Older DOS implementations may
not support geometries near the FAT16/FAT32 threshold.

FAT has no stored timezone. Common V2 carries UTC epoch nanoseconds; the
provider defaults to a deterministic UTC civil-time mapping. The optional
provider configuration below selects the civil-time offset explicitly,
without changing the FAT on-media representation or field precision.

## Original DOS naming and explicit VFAT

New names default to lossless OEM 8.3 directory entries, with uppercase on-media names, zero NT lowercase flags and no LFN records. DOS device names are rejected. Existing foreign VFAT entries remain readable and writable by their existing names. To create native Windows 95+ LFNs explicitly, use the 16-byte provider options block with version 3 and word 3 (zero-based) set to 1; zero selects original DOS. The same version is accepted with the 28-byte format-only geometry suffix. No naming policy is recorded on disk; each mount selects it independently. Existing version 1 and 2 options retain their layout and use original DOS naming.

## Canonical Common V2 mount options

With the Common V2 provider-options suffix, set `options_format_id` to `fat16` and supply 16 native-endian bytes: four 32-bit words: version (1), signed civil-minus-UTC minutes (-1440 through 1440, default 0), repair FAT copy (0 automatic or 1-based copy number), reserved zero. The provider validates and copies these settings before mounting or formatting. On-media timestamps use the selected civil time; metadata remains UTC Unix epoch nanoseconds. The setting is fixed for the mount (no implicit host timezone or DST guess). Explicit repair selection is opt-in and the selected copy must pass independent allocation ownership checks. Without a selection, different consistent FAT copies remain an error. The provider never silently chooses one. No legacy ABI or runtime dependency is introduced.

## Explicit deleted-file recovery

The canonical `infiltratr/filesystem_deleted_v2.h` suffix exposes `next` and `restore` through the VOLUME group. Enumerate deleted regular-file candidates in a specified live directory. The returned cookie and fingerprint are valid only for the current mounted generation and unmodified directory. `restore` requires an explicit new 8.3 basename and the contiguous-hypothesis flag. It rejects existing names, stale records and occupied clusters. The original fragmented chain cannot be inferred from deleted FAT entries, and free data may already have been overwritten. The provider never promises historical payload authenticity. Recovery restores allocation before publishing the directory entry; interrupted publication may leave an orphan chain. The host must enforce exclusive durable ownership.

## Native allocation, caching and recovery improvements

Version 0.1.37 incorporates independently implemented techniques compared with Linux FAT and mtools (bounded read-ahead, contiguous cluster I/O, allocation preflight and rollback, directory lookup/free-slot hints and mutable handle extent maps), plus dosfstools-style orphan graph reconstruction. The on-media FAT representation and canonical Common V2 ABI are unchanged. The provider still serializes operations under the exclusive lease gate. Eight-sector FAT read-ahead is operation-local and falls back to the exact sector on speculative read failure. Positive directory cache entries are bounded, mount-local, and revalidated; namespace edits invalidate them. Free-slot hints are candidates only and are verified before use. Writable handle link maps are discarded before mutation. Allocation pagination reuses a validated integrity result only under an exclusive lease and invalidates it on writes or detach; explicit CHECK always reads the medium.

File growth is preflighted in clusters. Ordinary capacity failure leaves the original length and allocation unchanged. A clean shortfall rolls back an unused extension; a handle may report the actual partial payload already written. Hard media I/O errors fault the lease rather than promising atomic rollback of uncertain writes. Contiguous data transfers aggregate at most 64 KiB per operation. The graph recovery algorithm cuts only edges leaving orphan clusters, first visits chain heads, then cycles, and claims each orphan cluster exactly once. It refuses ambiguous mirrors or damage to the live namespace. Orphan reconstruction is not a journaled atomic transaction; interrupted publication may leave separately recoverable orphan chains.

The independent hosted and embedded-profile tests verify no-space no-mutation, rejection of live cycles, orphan recovery with payload preservation, cache invalidation after rename/delete/recreate and mutable handle resize, and transaction counts. Eight contiguous clusters are read and written in one payload transfer each in the tested geometry, rather than one per cluster; a repeated directory lookup uses 3 host reads compared with 7 for a cold lookup. These are callback-count measurements, not physical device throughput benchmarks. OVMF runtime, canonical media checking and packaging remain mandatory release gates.

### Explicit native formatting geometry

For VOLUME.format only, a 28-byte Common V2 options block uses seven native-endian 32-bit words: version 2, signed civil-minus-UTC minutes, repair FAT copy, reserved zero, allocation unit in bytes, root directory entry count, FAT copy count. Zero in any of the final three fields selects the native default. Units must be a power of two between one logical sector and 32768 bytes; root entries must occupy complete sectors, at most 32768; one through four FAT copies are supported. Explicit choices are verified against the non-mutating BPB preview. Version 1 mount options remain unchanged. Format profile bounds no longer imply a fixed required device size.

Ordered maintenance works with matching logical sectors even where physical sectors are larger. The redo protocol is restricted to its safe independent-header geometry; clean journals on mixed-sector media use conventional ordered relocation. Pending legacy transactions require the original safe replay geometry. Repair now combines chain, namespace and orphan recovery without freeing disconnected payloads. Every FAT copy participates in relocation validation and checkpointing.

### Native fixed-layout volume resize

Common V2 VOLUME.resize changes the managed BPB length within the authenticated host extent. It requires a clean exclusive mounted volume without open handles or relocation plans. The FAT width, allocation-unit size, root directory and FAT offsets remain unchanged. Shrinking refuses allocated or retired clusters above the requested boundary; growth initializes newly exposed entries only if the existing FAT capacity is sufficient. The host, not the provider, owns partition table changes. Fixed historical floppy layouts and resizing that would require shifting the data region or changing the FAT width are unsupported. Journal-bearing media require equal logical and physical sectors for the old/new identity transition; legacy FAT without a journal uses durable ordered BPB publication. No whole-device power-loss atomicity is claimed.

### Format-time media qualification

FORMAT_PROFILE.get_choice advertises IFS_FS_FORMAT_SCAN_BAD_UNITS. When explicitly requested, VOLUME.format reads every allocation unit of the previewed native geometry, retries failed reads once and records confirmed unreadable clusters. Cancellation during the scan leaves the original media untouched. The new boot sector is withheld while the freshly created FAT copies are marked and verified; only then is the BPB published. The operation does not assume physical power-loss atomicity. Unknown format flags are rejected.

The Common V2 handle append suffix resolves EOF and writes under the provider operation gate, using native capacity preflight, durable sync and actual partial-write accounting. It does not emulate append using separate consumer stat/write operations.
