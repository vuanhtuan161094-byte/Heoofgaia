# MHGH R2 — isolated acquisition workspace

Status: PARTIAL / BLOCKED on network binary transfer. Upstream V4.0 pinned at 572f5938ee99b45c1d239b077daf757cf1fbe3b4. The container git request failed DNS resolution; codeload archive was inaccessible. No APK/XAPK/ZIP has been acquired, no binary hash independently computed, no archive copied to Drive. Drive search for both original filenames returned no results.

## Local setup (run from the Heoofgaia research branch on a networked machine)

```sh
git submodule update --init -- research/mhgh/upstream
git clone --no-hardlinks research/mhgh/upstream ../mhgh-v4-local
git -C ../mhgh-v4-local switch -c local-research 572f5938ee99b45c1d239b077daf757cf1fbe3b4
```

The local working copy is not a public redistribution. Review permissions before sharing or reusing third-party code/assets. Keep downloaded archives and derived private material outside this public repository. No changes to original Heoofgaia gameplay.

## Verified read-only database inspection
game_data.json: 146 heroes, 17 enemies, 4 pet skins, 268 bonds, 7 chapters, 24 equipment, 32 trumps, 20 lingshou, 12 gems, 9 shop entries.
roles_meta.json: 161 keys. particles.json: 223 keys.
state.js: 449 lines, localStorage/IndexedDB. sprite-engine.js: 469 lines. eazy-particles.js: 714 lines, WebGL1 with Canvas fallback. These are reconstructed web implementations, not verified original native mechanics.

## Independent development boundary
Use a separate local working tree; keep original source immutable. Maintain independent runtime modules for combat, progression, persistence, UI and asset adapters; only integrate resources with appropriate rights. Keep original client archives and checksums outside public git. No changes to existing game or deployment workflows.

## Archive inventory
Use `python3 research/mhgh/inspect_archive.py /path/to/file.xapk` to calculate hashes and enumerate archive metadata without extraction or execution. client-lock.json holds publisher-reported checksums, not independent validation. XAPK manifest is a declaration, not verified APK signature. Use Android SDK apkanalyzer/apksigner on actual APK for package/signature confirmation. Native comparison remains blocked until bytes are available.
