# Source review — 2026-12-17
No third-party code vendored or model installed. Original implementation below is deliberately narrower than upstream.
- Paper Doll Studio tree ed94d5fe4b1750b34ce73d2ffde1abbd1ef766cc: compiler/reference_pack.py, compiler/compiler.py, compiler/fit_validation.py, compiler/normalize_canvas.py, compiler/align_asset.py. Condition with silhouette/outline; separate compile and fit; confirmed landmarks needed. Reject auto-center resize for this project. https://github.com/KhurrumAli1997/paper-doll-studio
- PixelDoll tree bc30d1d52463b6b97826035367c5e48deff2c1c8: app/src/lib/export/body-fitting.ts, generic.ts, app/src/studio/exportLayering.ts. Validate before export; exclude unresolved fitting scopes; item identity and z order. https://github.com/Shilo/PixelDoll
- See-through tree fc4440db7c076518e313f378e28b1504e9886a95: inference/scripts/inference_psd.py calls LayerDiff, Marigold and further extraction. Optional future semantic source, not an exact registration system. https://github.com/shitagaki-lab/see-through
- psd-tools tree cb874d9320c3043c3c2a68457a31434a6c24bae2: src/psd_tools/api/layers.py, mask.py. Preserve layer and mask bounding rectangles; never center trimmed layers. https://github.com/psd-tools/psd-tools
- Picrew: shared canvas and part/item/layer distinction. https://support.picrew.me/en/create_imagemaker/create_first_image and https://support.picrew.me/en/create_imagemaker/create_first_process
- Live2D: hidden material completion and eye clipping. https://docs.live2d.com/4.2/en/cubism-editor-tutorials/psd/
No GPU inference, PSD import or automatic semantic extraction is proven here. No license assumption for weights. All source art is the owner-selected Master Body; fixtures are synthetic shapes, not commercial art.
