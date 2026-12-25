# Aurelia Prism — Three.js 3D Showcase & RTX 4080 Blender OptiX Preview

A static interactive Three.js 3D geometric sculpture showcase paired with an offline path-traced 1280×720 preview (`preview-4080.png`) rendered on an NVIDIA GeForce RTX 4080 using Blender Cycles OptiX.

## Structure

- `index.html`, `styles.css`, `main.js` — Interactive WebGL Three.js showcase with `OrbitControls`, three-point studio lighting, metallic/transmissive materials, and an embedded RTX 4080 Blender OptiX preview card with lightbox zoom.
- `blender/render_preview.py` — Matching Blender Python scene & Cycles OptiX (GPU-only) 1280×720 render script.
- `preview-4080.png` — 1280×720 path-traced preview rendered on RTX 4080 via Blender Cycles OptiX.

## Local Preview

```bash
python3 -m http.server 8765 --bind 127.0.0.1
```

Then open `http://127.0.0.1:8765/`.
