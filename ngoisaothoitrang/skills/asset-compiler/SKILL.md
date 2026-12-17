---
name: asset-compiler
description: Compile and reject improperly placed candidate asset layers.
---
Use asset_extractor.py for reviewed matte; compile with explicit placement and body identity. No auto center, warp, or arbitrary z. Confirm landmark registration; max 2 px residual is a provisional engineering threshold. Validate checksums and exact bounds. Pack only compiled PNGs; no ImageGen atlas. Keep candidate status until actual art acceptance. See production/README.md.
