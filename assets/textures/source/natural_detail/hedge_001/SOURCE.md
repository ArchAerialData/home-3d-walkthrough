# hedge_001 source textures

Provider: 3DTextures.me. Creator credit: Katsukagi.
Asset: [hedge_001](https://3dtextures.me/2022/02/24/hedge-001/). Retrieved 2026-11-24.

License: **CC0 1.0 Universal**. [Publisher license](https://3dtextures.me/about/); [CC0 legal code](https://creativecommons.org/publicdomain/zero/1.0/legalcode). Redistribution and derivatives are permitted. Original downloaded bytes are retained except the expressly labeled normal conversion below.

Native resolution: 1024 × 1024. Publisher supplies no physical scale. Root must select an explicit project mapping; this source is never claimed as native 2K.

## Channel use

Color is sRGB. Normal and roughness are non-color data. Roughness is roughness, not gloss. Use the explicitly OpenGL normal for Blender/glTF. These are texture sources only; no displacement, opacity cutouts, new geometry, or model files are applied by this download. Preserve the existing scene palette with separately documented authoring normalization.

## Files and SHA-256

- `Hedge_001_BaseColor.jpg` — color_srgb; 371,286 bytes; 1024 × 1024; SHA-256 `ebe407c24df251c09cdb87a2a0f8f33927d2c8e44a88e69ab5e26705dbc58338`.
  Download: https://drive.usercontent.google.com/download?id=1yXiDuLM9o0GDMZBRwrQKyrmR5VbZ9qRj&export=download
- `Hedge_001_Normal.jpg` — normal_directx_noncolor; 320,802 bytes; 1024 × 1024; SHA-256 `1b4892ae54d168a1345ff29c20cb578f1a72521e457288bbb285f2bdae226916`.
  Download: https://drive.usercontent.google.com/download?id=1LAsdOCRB8mynrfcA0sohDNaE34bwLbI7&export=download
- `Hedge_001_Roughness.jpg` — roughness_noncolor; 331,643 bytes; 1024 × 1024; SHA-256 `d9f6694a9f857d6922e7d5b0efe387a1f856b5e5d3b2cc3bb7906aed6f6befff`.
  Download: https://drive.usercontent.google.com/download?id=1sw3T6g9m733NtGPxC9OGRHET2WU-Oxu4&export=download
- `Hedge_001_Height.png` — height_noncolor_orientation_reference_only; 822,324 bytes; 1024 × 1024; SHA-256 `595362c8601fd2db4d3de1e6f9a9a22b69876327746da0477befe95d7fc34389`.
  Download: https://drive.usercontent.google.com/download?id=1JX9XOCFtdWI4SsSQaGqOQhADFyLIq8QN&export=download
- `Hedge_001_NormalGL.png` — normal_opengl_noncolor; 1,891,581 bytes; 1024 × 1024; SHA-256 `74f93e68423c269c3a28b7cecb4250f6ab45c6d68fea3cdd757d61e265a843b5`.
  Derived from `Hedge_001_Normal.jpg`: Decode source JPEG RGB8; invert green G=255-G; preserve red and blue; encode lossless PNG. No spatial resize or channel recoloring.

## Normal orientation evidence

The publisher calls the input simply Normal; it does not label GL or DX. Its supplied height map independently identifies the downloaded normal as DirectX: on top-down image pixels, red correlates +0.83946 with negative horizontal height gradient; green correlates −0.86664 with positive vertical gradient. The OpenGL version therefore inverts green only. Repeating the gradient check at offsets 2 and 4 retains the same sign. `provenance.json` records the measured values. The height image is retained for this verification, not applied as displacement.

The asset is natively 1024², not 2K. No upscaling or new-detail claim has been made. The linked public folder was reached from the publisher page: https://drive.google.com/drive/folders/1GRJVKvDlaPbsExFdWptKT5Wx3cy_yiWd?usp=sharing.

## Visual inspection

Inspected downloaded color maps before selection. Dense layered leaves with small natural stems and dark inter-leaf gaps; RGB/opaque, no alpha holes. This is a canopy surface texture, not added branches or landscaping.

Full URLs, dimensions, byte counts, derived-file instructions, and checksums are also in `provenance.json`.

