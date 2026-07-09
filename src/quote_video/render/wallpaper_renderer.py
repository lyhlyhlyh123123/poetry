from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

CANVAS = (1080, 1920)


def _load_font(path: Path, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(path), size=size)


def _fit_quote_font(draw: ImageDraw.ImageDraw, text: str, font_path: Path, max_width: int, max_height: int) -> tuple[ImageFont.FreeTypeFont, list[str]]:
    candidates = []
    text = text.replace("，", "\n").replace("。", "")
    for segment in text.splitlines():
        cleaned = segment.strip()
        if cleaned:
            candidates.append(cleaned)
    if not candidates:
        candidates = [text.strip()]

    for size in range(220, 95, -4):
        font = _load_font(font_path, size)
        widths = []
        heights = []
        for line in candidates:
            bbox = draw.textbbox((0, 0), line, font=font)
            widths.append(bbox[2] - bbox[0])
            heights.append(bbox[3] - bbox[1])
        total_height = sum(heights) + max(0, len(heights) - 1) * int(size * 0.3)
        if max(widths) <= max_width and total_height <= max_height:
            return font, candidates
    return _load_font(font_path, 96), candidates


def create_local_background(color: str) -> Image.Image:
    image = Image.new("RGB", CANVAS, color)
    noise = Image.effect_noise(CANVAS, 12).convert("L")
    noise = noise.filter(ImageFilter.GaussianBlur(0.6))
    tint = Image.new("RGB", CANVAS, (120, 20, 20))
    textured = ImageChops.overlay(image, tint)
    textured = ImageChops.soft_light(textured, Image.merge("RGB", (noise, noise, noise)))
    return textured.filter(ImageFilter.GaussianBlur(0.2))


def render_wallpaper(
    quote: str,
    output_path: Path,
    font_path: Path,
    background_path: Path | None = None,
    fallback_color: str = "#7b1e1e",
    text_color: str = "#f3eee7",
) -> Path:
    if background_path and background_path.exists():
        image = Image.open(background_path).convert("RGB").resize(CANVAS)
    else:
        image = create_local_background(fallback_color)

    draw = ImageDraw.Draw(image)
    font, lines = _fit_quote_font(draw, quote, font_path, 820, 720)
    widths: list[int] = []
    heights: list[int] = []
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=font)
        widths.append(bbox[2] - bbox[0])
        heights.append(bbox[3] - bbox[1])

    total_height = sum(heights) + max(0, len(lines) - 1) * int(font.size * 0.3)
    y = (CANVAS[1] - total_height) // 2 + 140
    for idx, line in enumerate(lines):
        x = (CANVAS[0] - widths[idx]) // 2
        shadow_pos = (x + 3, y + 3)
        draw.text(shadow_pos, line, font=font, fill="#411111")
        draw.text((x, y), line, font=font, fill=text_color)
        y += heights[idx] + int(font.size * 0.3)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    image.save(output_path)
    return output_path
