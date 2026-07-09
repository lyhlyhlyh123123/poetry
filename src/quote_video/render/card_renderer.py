from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

from quote_video.composition.models import CompositionSpec, ImageLayer, SceneSpec, TextLayer
from quote_video.models import QuoteDraft

CANVAS = (1080, 1920)
MARGIN_X = 72
TEXT_COLOR = "#111111"
PREVIEW_BOX = (72, 1036, 1008, 1816)
PREVIEW_CENTERING = (0.5, 0.5)
PREVIEW_CROP_FRACTION = 0.20
QUOTE_TOP_Y = 220
FONT_START_SIZES = {"quote": 86, "source": 34, "annotation": 36, "label": 38}
FONT_MIN_SIZES = {"quote": 54, "source": 24, "annotation": 26, "label": 32}
FONT_MAX_LINES = {"quote": 6, "source": 2, "annotation": 4, "label": 1}
LINE_GAPS = {"quote": 20, "source": 14, "annotation": 14, "label": 18}


def _load_font(path: Path, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(path), size=size)


def _wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    lines: list[str] = []
    current = ""
    for char in text:
        candidate = f"{current}{char}"
        bbox = draw.textbbox((0, 0), candidate, font=font)
        if bbox[2] - bbox[0] <= max_width or not current:
            current = candidate
        else:
            lines.append(current)
            current = char
    if current:
        lines.append(current)
    return lines


def _fit_text_block(draw: ImageDraw.ImageDraw, text: str, font_path: Path, max_width: int, max_lines: int, start_size: int, min_size: int) -> tuple[ImageFont.FreeTypeFont, list[str]]:
    for size in range(start_size, min_size - 1, -2):
        font = _load_font(font_path, size)
        lines = _wrap_text(draw, text, font, max_width)
        if len(lines) <= max_lines:
            return font, lines
    font = _load_font(font_path, min_size)
    return font, _wrap_text(draw, text, font, max_width)[:max_lines]


def _quote_lines(text: str) -> list[str]:
    compact = text.strip()
    if not compact:
        return []

    normalized = compact
    for mark in ["；", "。", "？", "！", "?", "!"]:
        normalized = normalized.replace(mark, "\n")
    sentence_parts = [part.strip(" ，、,\n") for part in normalized.splitlines() if part.strip(" ，、,\n")]

    if len(sentence_parts) > 1:
        return sentence_parts

    single = sentence_parts[0] if sentence_parts else compact.strip("。")
    for mark in ["，", "、", ","]:
        if mark in single:
            parts = [part.strip() for part in single.split(mark) if part.strip()]
            if parts:
                return parts
    return [single]


def _fit_explicit_lines(
    draw: ImageDraw.ImageDraw,
    lines: list[str],
    font_path: Path,
    max_width: int,
    max_height: int,
    start_size: int,
    min_size: int,
    line_gap: int,
) -> tuple[ImageFont.FreeTypeFont, list[str]]:
    safe_lines = [line for line in lines if line.strip()] or [""]
    for size in range(start_size, min_size - 1, -2):
        font = _load_font(font_path, size)
        widths = [draw.textbbox((0, 0), line, font=font)[2] - draw.textbbox((0, 0), line, font=font)[0] for line in safe_lines]
        total_height = len(safe_lines) * font.size + max(0, len(safe_lines) - 1) * line_gap
        if max(widths, default=0) <= max_width and total_height <= max_height:
            return font, safe_lines
    return _load_font(font_path, min_size), safe_lines


def _paste_wallpaper_preview(
    image: Image.Image,
    preview_path: Path,
    region: tuple[int, int, int, int] = PREVIEW_BOX,
    centering: tuple[float, float] = PREVIEW_CENTERING,
) -> None:
    if not preview_path.exists():
        return
    preview = Image.open(preview_path).convert("RGB")
    box_w = region[2] - region[0]
    box_h = region[3] - region[1]

    crop_top = int(preview.height * PREVIEW_CROP_FRACTION)
    crop_bottom = int(preview.height * (1.0 - PREVIEW_CROP_FRACTION))
    if crop_bottom <= crop_top:
        cropped = preview
    else:
        cropped = preview.crop((0, crop_top, preview.width, crop_bottom))

    fitted = ImageOps.fit(cropped, (box_w, box_h), method=Image.Resampling.LANCZOS, centering=centering)
    image.paste(fitted, (region[0], region[1]))


def render_card(
    draft: QuoteDraft,
    output_path: Path,
    regular_font_path: Path,
    bold_font_path: Path,
    mono_font_path: Path,
    background: str,
    wallpaper_preview_path: Path | None = None,
    text_color: str = TEXT_COLOR,
) -> Path:
    image = Image.new("RGB", CANVAS, background)
    draw = ImageDraw.Draw(image)
    max_width = CANVAS[0] - MARGIN_X * 2

    quote_font_path = Path("C:/Windows/Fonts/STKAITI.TTF") if Path("C:/Windows/Fonts/STKAITI.TTF").exists() else bold_font_path
    quote_lines = _quote_lines(draft.quote)[: FONT_MAX_LINES["quote"]]
    quote_font, quote_lines = _fit_explicit_lines(
        draw,
        quote_lines,
        quote_font_path,
        max_width,
        400,
        FONT_START_SIZES["quote"],
        FONT_MIN_SIZES["quote"],
        LINE_GAPS["quote"],
    )
    source_font, source_lines = _fit_text_block(draw, draft.source, regular_font_path, max_width, FONT_MAX_LINES["source"], FONT_START_SIZES["source"], FONT_MIN_SIZES["source"])
    note_title_font = _load_font(bold_font_path, FONT_START_SIZES["label"])
    note_font, note_lines = _fit_text_block(draw, draft.annotation, regular_font_path, max_width, FONT_MAX_LINES["annotation"], FONT_START_SIZES["annotation"], FONT_MIN_SIZES["annotation"])

    y = QUOTE_TOP_Y
    for line in quote_lines:
        bbox = draw.textbbox((0, 0), line, font=quote_font)
        line_width = bbox[2] - bbox[0]
        x = MARGIN_X + max(0, (max_width - line_width) // 2)
        draw.text((x, y), line, fill=text_color, font=quote_font)
        y += quote_font.size + LINE_GAPS["quote"]

    y += 34
    for line in source_lines:
        bbox = draw.textbbox((0, 0), line, font=source_font)
        line_width = bbox[2] - bbox[0]
        x = MARGIN_X + max(0, (max_width - line_width) // 2)
        draw.text((x, y), line, fill="#555555", font=source_font)
        y += source_font.size + LINE_GAPS["source"]

    y += 30
    draw.text((MARGIN_X, y), "【释义】", fill=text_color, font=note_title_font)
    y += note_title_font.size + 20
    for line in note_lines:
        draw.text((MARGIN_X, y), line, fill=text_color, font=note_font)
        y += note_font.size + LINE_GAPS["annotation"]

    _paste_wallpaper_preview(image, wallpaper_preview_path) if wallpaper_preview_path else None

    output_path.parent.mkdir(parents=True, exist_ok=True)
    image.save(output_path)
    return output_path


def render_scene_preview(
    scene: SceneSpec,
    output_path: Path,
    regular_font_path: Path,
    bold_font_path: Path,
    mono_font_path: Path,
) -> Path:
    image = Image.new("RGB", CANVAS, scene.background)
    draw = ImageDraw.Draw(image)
    for layer in scene.layers:
        if isinstance(layer, TextLayer):
            x1, y1, x2, y2 = layer.region
            if layer.font_role == "quote" and Path("C:/Windows/Fonts/STKAITI.TTF").exists():
                font_path = Path("C:/Windows/Fonts/STKAITI.TTF")
            else:
                font_path = bold_font_path if layer.font_role in {"quote", "label"} else regular_font_path
            start_size = FONT_START_SIZES[layer.font_role]
            min_size = FONT_MIN_SIZES[layer.font_role]
            max_lines = FONT_MAX_LINES[layer.font_role]
            line_gap = LINE_GAPS[layer.font_role]
            if layer.font_role == "quote":
                quote_lines = _quote_lines(layer.text)[:max_lines]
                font, lines = _fit_explicit_lines(
                    draw,
                    quote_lines,
                    font_path,
                    x2 - x1,
                    y2 - y1,
                    start_size,
                    min_size,
                    line_gap,
                )
            else:
                font, lines = _fit_text_block(draw, layer.text, font_path, x2 - x1, max_lines, start_size, min_size)
            total_height = len(lines) * font.size + max(0, len(lines) - 1) * line_gap
            y = y1 + max(0, ((y2 - y1) - total_height) // 2) if layer.font_role == "quote" else y1
            for line in lines:
                bbox = draw.textbbox((0, 0), line, font=font)
                line_width = bbox[2] - bbox[0]
                x = x1 if layer.align == "left" else x1 + max(0, ((x2 - x1) - line_width) // 2)
                draw.text((x, y), line, fill=TEXT_COLOR if layer.font_role != "source" else "#555555", font=font)
                y += font.size + line_gap
        elif isinstance(layer, ImageLayer):
            if layer.source_path.exists():
                x1, y1, x2, y2 = layer.region
                if layer.fit_mode == "cover_center":
                    _paste_wallpaper_preview(image, layer.source_path, layer.region)
                elif layer.fit_mode == "full":
                    preview = Image.open(layer.source_path).convert("RGB")
                    contained = ImageOps.contain(preview, (x2 - x1, y2 - y1), method=Image.Resampling.LANCZOS)
                    canvas = Image.new("RGB", (x2 - x1, y2 - y1), scene.background)
                    px = ((x2 - x1) - contained.width) // 2
                    py = ((y2 - y1) - contained.height) // 2
                    canvas.paste(contained, (px, py))
                    image.paste(canvas, (x1, y1))
                else:
                    preview = Image.open(layer.source_path).convert("RGB")
                    contained = ImageOps.contain(preview, (x2 - x1, y2 - y1), method=Image.Resampling.LANCZOS)
                    canvas = Image.new("RGB", (x2 - x1, y2 - y1), scene.background)
                    px = ((x2 - x1) - contained.width) // 2
                    py = ((y2 - y1) - contained.height) // 2
                    canvas.paste(contained, (px, py))
                    image.paste(canvas, (x1, y1))
    output_path.parent.mkdir(parents=True, exist_ok=True)
    image.save(output_path)
    return output_path
