# MHGH final acquisition receipt

Scope: public Android XAPK 2.5.5 only; older versions are out of scope.

Actual CI receipt: https://github.com/vuanhtuan161094-byte/Heoofgaia/actions/runs/52884415170/job/163720813527

Verified 629239671 bytes, SHA-256 8c4f7974a301fed31694fe891866686aa05dee7b9873472ac6d15961856f068d, APK versionCode 83 / versionName 2.5.5, package mobi.mgh.mong.daihiep, signature verification PASS. See final-acquisition-receipt.json for observed values. The OBB contains 528805401 bytes; its internal resource formats have not been inspected.

The previous job deleted temporary binaries as designed. The current chat container has no network DNS access to GitHub or APKPure; no persistent editable checkout or private Drive archive has been created. The public GitHub research branch stores only the source reference and metadata. The workflow has been narrowed to 2.5.5 and manual invocation to prevent further automatic downloads. No production changes.

For an authorized persistent local workspace, clone the pinned upstream on a network-connected computer and run the existing acquire_client.py 2.5.5 against a private local directory with Android SDK tools. Do not publish third-party binaries or art into public GitHub.
