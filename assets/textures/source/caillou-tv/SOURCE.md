# GTA VI television artwork

Official Rockstar Games promotional artwork, **Jason and Lucia 01 (With Logos)**, selected for the user-requested GTA VI image on the oversized television. The full 16:9 composition, characters, GTA VI logo, and Rockstar logo are preserved.

- Publisher and artwork source: Rockstar Games.
- Official gallery: https://www.rockstargames.com/VI/media/artwork-wallpapers
- Original image URL: https://www.rockstargames.com/VI/_next/static/media/Jason_and_Lucia_01_With_Logos_landscape.04a3h9o2l4tmn.jpg
- Retrieved: 2026-11-24 (America/Chicago).
- Rights: copyrighted Rockstar Games promotional artwork; all rights reserved. This is **not CC0 or public-domain material**, and no open redistribution license is asserted. The original artwork and trademarks remain the property of their respective rights holders. This project does not claim ownership or Rockstar endorsement.

## Files

| File | Dimensions | Bytes | SHA-256 |
|---|---:|---:|---|
| `gta-vi-jason-lucia-original.jpg` | 3840 × 2160 | 1,772,873 | `2dff304ba88ba87d5b770fe4c59caa728fdadeae37c79a3a4ac702477782e455` |
| `gta-vi-tv-1024.jpg` | 1024 × 576 | 197,563 | `3e744811be7e96e74b543335f9b918907da219f6d8f13bbf018d00fb823cccd4` |

The original is retained byte for byte. Its embedded profile is sRGB IEC61966-2.1. The delivery texture retains those sRGB color values and should be loaded as an sRGB color/emissive map, not as linear data. It has no alpha channel. It was resized with Pillow 11.2.1 using Lanczos, then saved as RGB JPEG with quality 88, 4:4:4 chroma, optimization, and progressive encoding. No crop, compositing, or artwork alteration was applied.

Reproduce from the repository root:

```python
from pathlib import Path
from PIL import Image

folder = Path("assets/textures/source/caillou-tv")
with Image.open(folder / "gta-vi-jason-lucia-original.jpg") as source:
    image = source.convert("RGB")
    image.thumbnail((1024, 1024), Image.Resampling.LANCZOS)
    image.save(
        folder / "gta-vi-tv-1024.jpg", "JPEG",
        quality=88, optimize=True, progressive=True, subsampling=0,
    )
```
