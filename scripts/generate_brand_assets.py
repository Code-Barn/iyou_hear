"""
Generate canonical brand assets, favicons, and PWA icons for iyou_hear.
Conforms to STANDARD_UI_SPECIFICATION.md and amber (#F59E0B) satellite palette.
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_IMG = BASE_DIR / "static" / "img"
STATIC_IMG.mkdir(parents=True, exist_ok=True)


def draw_hear_logo(is_dark: bool = True, size: int = 512) -> Image.Image:
    """Renders a sleek sovereign audio headphone + soundwave brandmark."""
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(im)

    # Background squircle
    bg_color = (11, 15, 25, 255) if is_dark else (255, 255, 255, 255)
    border_color = (245, 158, 11, 200) if is_dark else (217, 119, 6, 255)
    accent_amber = (245, 158, 11, 255)
    secondary_amber = (251, 191, 36, 255) if is_dark else (180, 83, 9, 255)

    radius = int(size * 0.22)
    margin = int(size * 0.04)

    # Draw rounded rectangle background
    draw.rounded_rectangle(
        [margin, margin, size - margin, size - margin],
        radius=radius,
        fill=bg_color,
        outline=border_color,
        width=int(size * 0.02),
    )

    # Central geometry: Headphone arch
    center_x = size // 2
    center_y = int(size * 0.44)
    arch_radius = int(size * 0.22)
    arch_width = int(size * 0.05)

    arch_box = [
        center_x - arch_radius,
        center_y - arch_radius,
        center_x + arch_radius,
        center_y + arch_radius,
    ]
    # Draw top half arc
    draw.arc(arch_box, start=180, end=0, fill=accent_amber, width=arch_width)

    # Left & right ear cups
    cup_w = int(size * 0.07)
    cup_h = int(size * 0.16)
    cup_r = int(size * 0.03)

    left_cup = [
        center_x - arch_radius - (cup_w // 2),
        center_y,
        center_x - arch_radius + (cup_w // 2),
        center_y + cup_h,
    ]
    right_cup = [
        center_x + arch_radius - (cup_w // 2),
        center_y,
        center_x + arch_radius + (cup_w // 2),
        center_y + cup_h,
    ]
    draw.rounded_rectangle(left_cup, radius=cup_r, fill=secondary_amber)
    draw.rounded_rectangle(right_cup, radius=cup_r, fill=secondary_amber)

    # Soundwave bars inside the headphone
    wave_y_base = int(size * 0.52)
    wave_bars = [
        (0.25, 0.45),
        (0.50, 0.70),
        (0.85, 1.00),
        (0.55, 0.75),
        (0.30, 0.50),
    ]
    total_bars = len(wave_bars)
    bar_width = int(size * 0.035)
    bar_spacing = int(size * 0.065)
    start_x = center_x - ((total_bars - 1) * bar_spacing // 2)

    for i, (scale_up, scale_down) in enumerate(wave_bars):
        bx = start_x + (i * bar_spacing)
        bh = int(size * 0.18 * scale_down)
        draw.rounded_rectangle(
            [
                bx - bar_width // 2,
                wave_y_base - bh // 2,
                bx + bar_width // 2,
                wave_y_base + bh // 2,
            ],
            radius=bar_width // 2,
            fill=accent_amber if i % 2 == 0 else secondary_amber,
        )

    # Lightning bolt badge in the lower area (V4V emblem ⚡)
    bolt_center_y = int(size * 0.78)
    draw.polygon(
        [
            (center_x + int(size * 0.02), bolt_center_y - int(size * 0.08)),
            (center_x - int(size * 0.06), bolt_center_y + int(size * 0.01)),
            (center_x, bolt_center_y + int(size * 0.01)),
            (center_x - int(size * 0.02), bolt_center_y + int(size * 0.09)),
            (center_x + int(size * 0.06), bolt_center_y - int(size * 0.00)),
            (center_x, bolt_center_y - int(size * 0.00)),
        ],
        fill=accent_amber,
    )

    return im


def main():
    im_light = draw_hear_logo(is_dark=False, size=512)
    im_dark = draw_hear_logo(is_dark=True, size=512)

    # 1. static/img/logo_square_light.png
    im_light.save(STATIC_IMG / "logo_square_light.png", format="PNG", optimize=True)
    im_light.save(STATIC_IMG / "logo_light.png", format="PNG", optimize=True)

    # 2. static/img/logo_square_dark.png
    im_dark.save(STATIC_IMG / "logo_square_dark.png", format="PNG", optimize=True)
    im_dark.save(STATIC_IMG / "logo_dark.png", format="PNG", optimize=True)
    im_dark.save(STATIC_IMG / "logo_square.png", format="PNG", optimize=True)

    # 3. static/img/logo_square_sm.png (128x128)
    logo_sm = im_dark.resize((128, 128), Image.Resampling.LANCZOS)
    logo_sm.save(STATIC_IMG / "logo_square_sm.png", format="PNG", optimize=True)

    # 4. static/img/icon-192.png and static/img/icon-512.png
    icon_192 = im_dark.resize((192, 192), Image.Resampling.LANCZOS)
    icon_192.save(STATIC_IMG / "icon-192.png", format="PNG", optimize=True)

    icon_512 = im_dark.resize((512, 512), Image.Resampling.LANCZOS)
    icon_512.save(STATIC_IMG / "icon-512.png", format="PNG", optimize=True)

    # 5. static/img/favicon.ico
    fav_sizes = [(16, 16), (32, 32), (48, 48)]
    im_dark.save(STATIC_IMG / "favicon.ico", format="ICO", sizes=fav_sizes)

    print(f"Successfully generated all brand assets in {STATIC_IMG}")


if __name__ == "__main__":
    main()
