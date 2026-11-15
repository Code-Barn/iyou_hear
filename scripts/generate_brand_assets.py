"""
Process and generate canonical brand assets, favicons, and PWA icons for iyou_hear.
Conforms to BRAND_ASSET_STANDARDIZATION_SPEC.md and STANDARD_UI_SPECIFICATION.md.
Archives Gemini-generated Aries ram source images to docs/assets/ and renders:
- static/img/logo_square_light.png (512x512)
- static/img/logo_square_dark.png (512x512)
- static/img/logo_square.png (512x512 master fallback)
- static/img/logo_square_sm.png (128x128 compact badge)
- static/img/icon-192.png (192x192)
- static/img/icon-512.png (512x512)
- static/img/favicon.ico (16x16, 32x32, 48x48)
"""

from __future__ import annotations

import shutil
from pathlib import Path

from PIL import Image

BASE_DIR = Path(__file__).resolve().parent.parent
DOCS_ASSETS = BASE_DIR / "docs" / "assets"
STATIC_IMG = BASE_DIR / "static" / "img"

DOCS_ASSETS.mkdir(parents=True, exist_ok=True)
STATIC_IMG.mkdir(parents=True, exist_ok=True)


def archive_source_files() -> tuple[Path, Path]:
    """Identify and archive light/dark source files into docs/assets/."""
    target_light = DOCS_ASSETS / "hear_logo_light_source.jpeg"
    target_dark = DOCS_ASSETS / "hear_logo_dark_source.jpeg"

    # Search for candidate files in repo root
    cand_light = None
    cand_dark = None

    for f in BASE_DIR.glob("Gemini_Generated_Image_*.jpeg"):
        im = Image.open(f)
        corner = im.getpixel((10, 10))
        # Light mode Aries ram has white background (sum > 600)
        if sum(corner[:3]) > 600:
            cand_light = f
        else:
            cand_dark = f

    if cand_light and cand_light.exists():
        shutil.copy2(cand_light, target_light)
        cand_light.unlink()
        print(f"Archived light source {cand_light.name} to {target_light} and cleaned root.")

    if cand_dark and cand_dark.exists():
        shutil.copy2(cand_dark, target_dark)
        cand_dark.unlink()
        print(f"Archived dark source {cand_dark.name} to {target_dark} and cleaned root.")

    if not target_light.exists() or not target_dark.exists():
        raise FileNotFoundError(
            f"Source images missing. Expected {target_light} and {target_dark}"
        )

    return target_light, target_dark


def main():
    light_source, dark_source = archive_source_files()

    im_light = Image.open(light_source).convert("RGBA")
    im_dark = Image.open(dark_source).convert("RGBA")

    # 1. static/img/logo_square_light.png (512x512 PNG — light-mode Aries ram on pure white)
    logo_light_512 = im_light.resize((512, 512), Image.Resampling.LANCZOS)
    logo_light_512.save(STATIC_IMG / "logo_square_light.png", format="PNG", optimize=True)
    logo_light_512.save(STATIC_IMG / "logo_light.png", format="PNG", optimize=True)

    # 2. static/img/logo_square_dark.png (512x512 PNG — full-bleed cosmic golden-amber Aries ram)
    logo_dark_512 = im_dark.resize((512, 512), Image.Resampling.LANCZOS)
    logo_dark_512.save(STATIC_IMG / "logo_square_dark.png", format="PNG", optimize=True)
    logo_dark_512.save(STATIC_IMG / "logo_dark.png", format="PNG", optimize=True)

    # 3. static/img/logo_square.png (512x512 PNG — crisp light-mode emblem matching iyou_clar)
    logo_light_512.save(STATIC_IMG / "logo_square.png", format="PNG", optimize=True)

    # 4. static/img/logo_square_sm.png (128x128 PNG — compact header badge)
    logo_sm_128 = im_light.resize((128, 128), Image.Resampling.LANCZOS)
    logo_sm_128.save(STATIC_IMG / "logo_square_sm.png", format="PNG", optimize=True)

    # 5. static/img/icon-192.png and static/img/icon-512.png (PWA icons from light source)
    icon_192 = im_light.resize((192, 192), Image.Resampling.LANCZOS)
    icon_192.save(STATIC_IMG / "icon-192.png", format="PNG", optimize=True)

    icon_512 = im_light.resize((512, 512), Image.Resampling.LANCZOS)
    icon_512.save(STATIC_IMG / "icon-512.png", format="PNG", optimize=True)

    # 6. static/img/favicon.ico (multi-resolution 16x16, 32x32, 48x48 from light source)
    fav_sizes = [(16, 16), (32, 32), (48, 48)]
    im_light.save(STATIC_IMG / "favicon.ico", format="ICO", sizes=fav_sizes)

    print(f"Successfully generated all brand assets in {STATIC_IMG}")


if __name__ == "__main__":
    main()
