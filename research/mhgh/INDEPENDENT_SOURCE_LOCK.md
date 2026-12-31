# MHGH independent source lock

The five private Drive files were downloaded and verified using actual bytes. The XAPK was reassembled to 629239671 bytes with exact pinned SHA256. The Web ZIP was extracted and all 1951 original files were independently checked via Git tree hashing against upstream tree 973acf19ab796a0c191fb3de139d698c86452d35. Original sources remain available in private Drive; no external repository download is required to recreate the local workspace.

Private editable delivery: MHGH_Private_Editable_Playable.zip, including untouched game source under game/, a loopback-only Python 3 launcher on port 8766, Windows CMD and provenance receipt. Extract and run PLAY_MHGH.cmd. No runtime network dependency is intentionally introduced. The delivery archive is not published in this public repository. Its SHA256 is recorded in the adjacent JSON.

Previous CI52884015610 passed Chromium local HTTP login smoke on the exact verified source tree. The separate browser attempt for the new wrapper was blocked by administrator localhost policy; no new runtime acceptance is claimed. The launcher was syntax-checked and delivery ZIP CRC passed. Full gameplay and persistence have not been tested. Private Drive originals are preserved. Public GitHub retains metadata and the pinned upstream reference only. Production is unchanged.
