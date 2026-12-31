# MHGH R5 private development baseline

A local independent Git repository was created on branch development, commit 47724b8169f4ed8f4bf57128bc68955889d9bc86, with no remotes and a clean working tree. The game/ subtree exactly equals the upstream pinned tree 973acf19ab796a0c191fb3de139d698c86452d35 (1951 files). The original deployment workflow is nested under game/ rather than enabled at the repository root. A complete history Git bundle was verified and delivered privately. No upstream submodule is required to clone it.

Private Drive folder MHGH_PRIVATE_DEVELOPMENT contains a server-side independent editable source ZIP copy verified by SHA256. Original native archive parts stay private. The local Git bundle could not be uploaded from sandbox because the connector rejected the local file reference. The new private GitHub repository could not be created using the available connector actions. No third-party code/assets were added to this public research repo; only metadata. No changes to production.

The exact original source tree previously passed CI52884015610 local browser login smoke. Loopback HTTP returned 200 in R5, but Chromium navigation was blocked by administrator policy. No full gameplay or persistence acceptance is claimed.

To continue: clone the private delivered bundle locally. If an authorized private GitHub repository is created and connected, push the development branch there, subject to source/resource permissions. Do not enable public deployment. R5 is a development starting point, not a project freeze.
