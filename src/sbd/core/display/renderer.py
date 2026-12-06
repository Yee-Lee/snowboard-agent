"""Renderer for the selected 128x128 RGB565 OLED profile (M3 baseline + M7 UX)."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from PIL import Image, ImageDraw, ImageFont

from sbd.core.display.hints import DisplayHint, DisplayHintError
from sbd.core.display.text import split_graphemes, wrap_clusters_kinsoku

try:
    import numpy as _np
except ImportError:  # pragma: no cover - optional speedup
    _np = None


@dataclass(frozen=True, slots=True)
class RenderModel:
    status_slots: tuple[tuple[str, DisplayHint], ...]
    main: DisplayHint | None
    fullscreen: DisplayHint | None


class DisplayRenderer(Protocol):
    def validate(self, hint: DisplayHint) -> None: ...
    def render(self, *, size: tuple[int, int], model: RenderModel) -> bytes: ...


_STATES = {
    "IDLE": "待命",
    "WAKE": "準備中",
    "PERCEPTION": "接收中",
    "THINK": "思考中",
    "ACTION": "回應中",
    "ERROR": "錯誤",
}
_ERROR_CATEGORIES = {"audio", "asr", "llm", "tts", "input", "internal"}

# M7 activity labels (SI-01 .. SI-10)
M7_ACTIVITY_LABELS: dict[str, str] = {
    "IDLE": "待命",
    "WAKE": "準備中",
    "LISTEN": "聆聽",
    "READ": "讀取",
    "LOOK": "觀看",
    "THINK": "思考中",
    "ANSWER": "回答",
    "TOOL": "工具",
    "INTERRUPT": "終止中",
    "ERROR": "錯誤",
}

M7_ANIMATED_ICON_COUNTS: dict[str, int] = {
    "LISTEN": 5,
    "LOOK": 5,
    "THINK": 8,
}

M7_ANIMATED_ICON_DIRS: dict[str, str] = {
    "LISTEN": "si_03_listen",
    "LOOK": "si_05_look",
    "THINK": "si_06_think",
}

M7_STATIC_ICON_FILES: dict[str, str] = {
    "IDLE": "icons/m7/status_idle.png",
    "WAKE": "icons/m7/status_wake.png",
    "LISTEN": "icons/m7/status_listen.png",
    "READ": "icons/m7/status_read.png",
    "LOOK": "icons/m7/status_look.png",
    "THINK": "animations/m7/status_icons/si_06_think/frame_00.png",
    "ANSWER": "icons/m7/status_answer.png",
    "TOOL": "icons/m7/status_tool.png",
    "INTERRUPT": "icons/m7/status_interrupt.png",
    "ERROR": "icons/m7/status_error.png",
}

M7_CAPABILITY_ICONS: tuple[tuple[str, int, str, str], ...] = (
    ("tool", 70, "icons/m7/tool_wrench_enabled.png", "icons/m7/capability_tool_disabled.png"),
    ("voice", 89, "icons/m7/capability_voice_enabled.png", "icons/m7/capability_voice_disabled.png"),
    ("vision", 108, "icons/m7/capability_vision_enabled.png", "icons/m7/capability_vision_disabled.png"),
)

M7_WAKE_FRAME_COUNT = 12
M7_FULLSCREEN_ANIMATION_COUNTS: dict[str, int] = {
    "boot": 78,
    "shutdown": 28,
}

M7_MQTT_LABELS: dict[str, str] = {
    "connected": "已連",
    "disconnected": "未連",
    "disabled": "未啟",
}

# Colors (display_spec.md §2.1 & §7.2)
COLOR_BG_BLACK = (0, 0, 0)
COLOR_FG_WHITE = (255, 255, 255)
COLOR_DIVIDER = (48, 52, 58)  # #30343A
COLOR_CAP_ENABLED_DARK = (46, 137, 255)  # #2E89FF
COLOR_CAP_DISABLED_DARK = (138, 45, 53)  # #8A2D35
COLOR_BG_GREEN = (20, 86, 62)  # #14563E
COLOR_FG_GREEN = (233, 255, 242)  # #E9FFF2
COLOR_BG_YELLOW = (139, 103, 31)  # #8B671F
COLOR_FG_YELLOW = (255, 245, 216)  # #FFF5D8
COLOR_INPUT_BLUE = (116, 190, 255)  # #74BEFF
COLOR_ERROR_AMBER = (255, 176, 0)  # #FFB000
CAP_DISABLED_COLORED_ALPHA_SCALE = 0.38


class Oled128Renderer:
    """Synchronous, HAL-independent implementation of DSP-PROFILE-OLED-128."""

    def __init__(
        self,
        *,
        assets_dir: Path | None = None,
        m7_assets_root: Path | None = None,
    ) -> None:
        default_root = Path(__file__).with_name("assets")
        if assets_dir is not None:
            if (assets_dir / "fonts").is_dir():
                fonts_root = assets_dir / "fonts"
                assets_root = assets_dir
            else:
                fonts_root = assets_dir
                assets_root = default_root
        else:
            fonts_root = default_root / "fonts"
            assets_root = default_root
        self._assets_root = m7_assets_root if m7_assets_root is not None else assets_root
        self._regular = ImageFont.truetype(str(fonts_root / "NotoSansTC-Regular.otf"), 14)
        self._regular_12 = ImageFont.truetype(str(fonts_root / "NotoSansTC-Regular.otf"), 12)
        self._medium = ImageFont.truetype(str(fonts_root / "NotoSansTC-Medium.otf"), 12)
        self._error_font = ImageFont.truetype(str(fonts_root / "NotoSansTC-Medium.otf"), 14)
        self._missing_keys = {
            id(self._regular): self._glyph_key(self._regular, "\U0010ffff"),
            id(self._regular_12): self._glyph_key(self._regular_12, "\U0010ffff"),
            id(self._error_font): self._glyph_key(self._error_font, "\U0010ffff"),
        }
        self._glyph_missing_cache: dict[tuple[int, str], bool] = {}
        self._alpha_cache: dict[str, Image.Image | None] = {}
        self._rgb_cache: dict[str, Image.Image | None] = {}
        self._fullscreen_rgb565_cache: dict[tuple[str, int], bytes] = {}

    def validate(self, hint: DisplayHint) -> None:
        template = hint.template
        data = hint.data

        # Legacy M3-M6 baseline templates
        legacy_schemas = {
            "status.text": {"text": str},
            "status.state": {"state": str},
            "status.error": {"category": str},
            "main.text": {"text": str},
            "fullscreen.blank": {},
        }
        if template in legacy_schemas:
            schema = legacy_schemas[template]
            if set(data) != set(schema):
                raise DisplayHintError(f"{template} has invalid fields")
            for field, expected in schema.items():
                if type(data[field]) is not expected:
                    raise DisplayHintError(f"{template}.{field} has invalid type")
            if template == "status.state" and data["state"] not in _STATES:
                raise DisplayHintError("status.state contains an unknown state")
            if template == "status.error" and data["category"] not in _ERROR_CATEGORIES:
                raise DisplayHintError("status.error contains an unknown category")
            return

        if template == "main.error":
            if set(data) != {"category", "summary"}:
                raise DisplayHintError("main.error has invalid fields")
            if type(data["category"]) is not str or type(data["summary"]) is not str:
                raise DisplayHintError("main.error has invalid field types")
            if data["category"] not in _ERROR_CATEGORIES:
                raise DisplayHintError("main.error contains an unknown category")
            return

        if template == "status.activity":
            if set(data) != {"activity", "capabilities", "icon_frame"}:
                raise DisplayHintError("status.activity has invalid fields")
            activity = data["activity"]
            if type(activity) is not str or activity not in M7_ACTIVITY_LABELS:
                raise DisplayHintError("status.activity contains an unknown activity")
            caps = data["capabilities"]
            if not isinstance(caps, Mapping) or set(caps) != {"tool", "voice", "vision"}:
                raise DisplayHintError("status.activity.capabilities has invalid fields")
            for cap_key in ("tool", "voice", "vision"):
                if type(caps[cap_key]) is not bool:
                    raise DisplayHintError(f"status.activity.capabilities.{cap_key} must be bool")
            icon_frame = data["icon_frame"]
            max_frames = M7_ANIMATED_ICON_COUNTS.get(activity)
            if max_frames is None:
                if icon_frame is not None:
                    raise DisplayHintError(f"status.activity {activity} does not support icon_frame")
            else:
                if icon_frame is not None:
                    if type(icon_frame) is not int or not (0 <= icon_frame < max_frames):
                        raise DisplayHintError(f"status.activity.icon_frame out of range for {activity}")
            return

        if template == "main.dashboard":
            if set(data) != {"volume_pct", "mqtt"}:
                raise DisplayHintError("main.dashboard has invalid fields")
            volume_pct = data["volume_pct"]
            if volume_pct is not None:
                if type(volume_pct) is not int or not (0 <= volume_pct <= 100):
                    raise DisplayHintError("main.dashboard.volume_pct out of range")
            mqtt = data["mqtt"]
            if type(mqtt) is not str or mqtt not in M7_MQTT_LABELS:
                raise DisplayHintError("main.dashboard.mqtt has invalid value")
            return

        if template == "main.transcript":
            if set(data) != {"entries"}:
                raise DisplayHintError("main.transcript has invalid fields")
            entries = data["entries"]
            if type(entries) is not tuple:
                raise DisplayHintError("main.transcript.entries must be a sequence")
            for entry in entries:
                if not isinstance(entry, Mapping) or set(entry) not in (
                    {"role", "text"}, {"role", "text", "revealing"},
                ):
                    raise DisplayHintError("main.transcript entry has invalid fields")
                if type(entry["role"]) is not str or entry["role"] not in {"input", "reply"}:
                    raise DisplayHintError("main.transcript entry has invalid role")
                if type(entry["text"]) is not str:
                    raise DisplayHintError("main.transcript entry text must be str")
                if "revealing" in entry and (
                    entry["role"] != "input" or type(entry["revealing"]) is not bool
                ):
                    raise DisplayHintError("main.transcript revealing must be an input boolean")
            return

        if template == "main.wake":
            if set(data) != {"frame_index"}:
                raise DisplayHintError("main.wake has invalid fields")
            frame_index = data["frame_index"]
            if type(frame_index) is not int or not (0 <= frame_index < M7_WAKE_FRAME_COUNT):
                raise DisplayHintError("main.wake.frame_index out of range")
            return

        if template == "fullscreen.animation":
            if set(data) != {"kind", "frame_index"}:
                raise DisplayHintError("fullscreen.animation has invalid fields")
            kind = data["kind"]
            if type(kind) is not str or kind not in M7_FULLSCREEN_ANIMATION_COUNTS:
                raise DisplayHintError("fullscreen.animation has unknown kind")
            frame_index = data["frame_index"]
            max_frames = M7_FULLSCREEN_ANIMATION_COUNTS[kind]
            if type(frame_index) is not int or not (0 <= frame_index < max_frames):
                raise DisplayHintError("fullscreen.animation.frame_index out of range")
            return

        raise DisplayHintError(f"unknown display template: {template}")

    def render(self, *, size: tuple[int, int], model: RenderModel) -> bytes:
        if size != (128, 128):
            raise DisplayHintError("DSP-PROFILE-OLED-128 requires size (128, 128)")
        hints = [hint for _, hint in model.status_slots]
        if model.main is not None:
            hints.append(model.main)
        if model.fullscreen is not None:
            hints.append(model.fullscreen)
        for hint in hints:
            self.validate(hint)

        if model.fullscreen is not None:
            return self._render_fullscreen(model.fullscreen)

        image = Image.new("RGB", size, COLOR_BG_BLACK)
        draw = ImageDraw.Draw(image)

        self._render_status_bar(image, draw, model.status_slots)
        draw.line((0, 20, 127, 20), fill=COLOR_DIVIDER, width=1)
        if model.main is not None:
            self._render_main(image, draw, model.main)

        return self._rgb565(image)

    def _render_fullscreen(self, hint: DisplayHint) -> bytes:
        if hint.template == "fullscreen.blank":
            return bytes(32768)
        if hint.template == "fullscreen.animation":
            kind = hint.data["kind"]
            frame_index = hint.data["frame_index"]
            cache_key = (kind, frame_index)
            cached = self._fullscreen_rgb565_cache.get(cache_key)
            if cached is not None:
                return cached
            rel = f"animations/m7/{kind}/frame_{frame_index:02d}.png"
            frame = self._load_rgb(rel)
            if frame is None or frame.size != (128, 128):
                return bytes(32768)
            encoded = self._rgb565(frame)
            self._fullscreen_rgb565_cache[cache_key] = encoded
            return encoded
        return bytes(32768)

    def _render_status_bar(
        self,
        image: Image.Image,
        draw: ImageDraw.ImageDraw,
        status_slots: tuple[tuple[str, DisplayHint], ...],
    ) -> None:
        slots = dict(status_slots)
        state = slots.get("state")
        if state is not None and state.template == "status.activity":
            self._render_m7_status_bar(image, draw, state)
            return

        # Legacy M3-M6 baseline status bar
        error = slots.get("error")
        if error is not None:
            text = error.data["category"]
            draw.text((4, 2), text, font=self._medium, fill=COLOR_FG_WHITE)
        elif state is not None:
            if state.template == "status.state":
                text = _STATES[state.data["state"]]
            else:
                text = state.data["text"]
            draw.text((4, 2), text, font=self._medium, fill=COLOR_FG_WHITE)

    def _render_m7_status_bar(
        self,
        image: Image.Image,
        draw: ImageDraw.ImageDraw,
        hint: DisplayHint,
    ) -> None:
        activity = hint.data["activity"]
        capabilities = hint.data["capabilities"]
        icon_frame = hint.data["icon_frame"]

        if activity in {"LOOK", "TOOL"}:
            bg, fg = COLOR_BG_GREEN, COLOR_FG_GREEN
            colored = True
        elif activity == "INTERRUPT":
            bg, fg = COLOR_BG_YELLOW, COLOR_FG_YELLOW
            colored = True
        else:
            bg, fg = COLOR_BG_BLACK, COLOR_FG_WHITE
            colored = False

        if bg != COLOR_BG_BLACK:
            draw.rectangle((0, 0, 127, 19), fill=bg)

        # Left 12x12 status icon at (4, 4)
        icon_alpha = self._load_status_icon_alpha(activity, icon_frame)
        if icon_alpha is not None:
            self._composite_tinted_icon(image, icon_alpha, (4, 4), fg, alpha_scale=1.0)

        # 12 px Medium activity label starting at (20, 2)
        draw.text((20, 2), M7_ACTIVITY_LABELS[activity], font=self._medium, fill=fg)

        # Right 16x16 static capability icons at (70, 2), (89, 2), (108, 2)
        for cap_key, x_pos, enabled_rel, disabled_rel in M7_CAPABILITY_ICONS:
            enabled = capabilities[cap_key]
            alpha = self._load_alpha(enabled_rel if enabled else disabled_rel)
            if alpha is None:
                continue
            if colored:
                if enabled:
                    self._composite_tinted_icon(image, alpha, (x_pos, 2), COLOR_FG_WHITE, alpha_scale=1.0)
                else:
                    self._composite_tinted_icon(
                        image, alpha, (x_pos, 2), COLOR_FG_WHITE,
                        alpha_scale=CAP_DISABLED_COLORED_ALPHA_SCALE,
                    )
            else:
                tint = COLOR_CAP_ENABLED_DARK if enabled else COLOR_CAP_DISABLED_DARK
                self._composite_tinted_icon(image, alpha, (x_pos, 2), tint, alpha_scale=1.0)

    def _render_main(
        self,
        image: Image.Image,
        draw: ImageDraw.ImageDraw,
        hint: DisplayHint,
    ) -> None:
        template = hint.template

        if template == "main.text":
            text = self._replace_missing(hint.data["text"].strip(), self._regular)
            if text:
                for index, line in enumerate(self._wrap(draw, text, 120, 5)):
                    draw.text((4, 24 + index * 20), line, font=self._regular, fill=COLOR_FG_WHITE)
            return

        if template == "main.dashboard":
            volume_pct = hint.data["volume_pct"]
            mqtt = hint.data["mqtt"]
            vol_text = f"音量 {volume_pct}%" if volume_pct is not None else "音量 --"
            mqtt_text = f"訊息 {M7_MQTT_LABELS[mqtt]}"
            draw.text((4, 105), vol_text, font=self._regular_12, fill=COLOR_FG_WHITE)
            mqtt_width = draw.textlength(mqtt_text, font=self._regular_12)
            right_x = max(4, int(round(124 - mqtt_width)))
            draw.text((right_x, 105), mqtt_text, font=self._regular_12, fill=COLOR_FG_WHITE)
            return

        if template == "main.wake":
            frame_index = hint.data["frame_index"]
            frame = self._load_rgb(f"animations/m7/wake/frame_{frame_index:02d}.png")
            if frame is None:
                frame = self._load_rgb("animations/m7/wake/frame_00.png")
            if frame is not None and frame.size == (128, 128):
                # Crop y=21..127 so legacy StatusBar pixels in source frames never overwrite StatusBar.
                main_crop = frame.crop((0, 21, 128, 128))
                image.paste(main_crop, (0, 21))
            return

        if template == "main.transcript":
            transcript_font = self._regular_12
            line_height = 16
            max_visible_lines = 6
            all_lines: list[tuple[str, str, bool]] = []
            for entry in hint.data["entries"]:
                role = entry["role"]
                raw_text = entry["text"]
                if not raw_text:
                    continue
                clusters = self._replace_missing_clusters(split_graphemes(raw_text), transcript_font)
                wrapped = wrap_clusters_kinsoku(
                    clusters,
                    lambda s: draw.textlength(s, font=transcript_font),
                    120,
                )
                for line in wrapped:
                    revealing = entry.get("revealing", False)
                    all_lines.append((role, line, revealing))
            visible = all_lines[-max_visible_lines:]
            for index, (role, line, revealing) in enumerate(visible):
                y_pos = 24 + index * line_height
                x_pos = 4
                if role == "input" and not revealing:
                    line_width = draw.textlength(line, font=transcript_font)
                    x_pos = max(4, int(round(4 + 120 - line_width)))
                color = COLOR_INPUT_BLUE if role == "input" else COLOR_FG_WHITE
                draw.text((x_pos, y_pos), line, font=transcript_font, fill=color)
            return

        if template == "main.error":
            summary = self._replace_missing(hint.data["summary"].strip(), self._error_font)
            if summary:
                clusters = split_graphemes(summary)
                lines = wrap_clusters_kinsoku(
                    clusters,
                    lambda s: draw.textlength(s, font=self._error_font),
                    120,
                )[:5]
                for index, line in enumerate(lines):
                    draw.text((4, 24 + index * 20), line, font=self._error_font, fill=COLOR_ERROR_AMBER)

    def _load_status_icon_alpha(self, activity: str, icon_frame: int | None) -> Image.Image | None:
        if icon_frame is not None and activity in M7_ANIMATED_ICON_DIRS:
            subdir = M7_ANIMATED_ICON_DIRS[activity]
            alpha = self._load_alpha(f"animations/m7/status_icons/{subdir}/frame_{icon_frame:02d}.png")
            if alpha is not None:
                return alpha
        return self._load_alpha(M7_STATIC_ICON_FILES[activity])

    def _load_alpha(self, relative: str) -> Image.Image | None:
        if relative in self._alpha_cache:
            return self._alpha_cache[relative]
        path = self._assets_root / relative
        try:
            with Image.open(path) as img:
                alpha = img.convert("RGBA").getchannel("A").copy()
        except (OSError, ValueError):
            alpha = None
        self._alpha_cache[relative] = alpha
        return alpha

    def _load_rgb(self, relative: str) -> Image.Image | None:
        if relative in self._rgb_cache:
            return self._rgb_cache[relative]
        path = self._assets_root / relative
        try:
            with Image.open(path) as img:
                rgb = img.convert("RGB").copy()
        except (OSError, ValueError):
            rgb = None
        self._rgb_cache[relative] = rgb
        return rgb

    @staticmethod
    def _composite_tinted_icon(
        target: Image.Image,
        alpha: Image.Image,
        position: tuple[int, int],
        color: tuple[int, int, int],
        *,
        alpha_scale: float,
    ) -> None:
        mask = alpha if alpha_scale >= 1.0 else alpha.point(lambda a: int(round(a * alpha_scale)))
        solid = Image.new("RGB", alpha.size, color)
        target.paste(solid, position, mask)

    def _is_missing_char(self, font: ImageFont.FreeTypeFont, char: str) -> bool:
        if char.isspace():
            return False
        font_id = id(font)
        key = (font_id, char)
        cached = self._glyph_missing_cache.get(key)
        if cached is not None:
            return cached
        missing_ref = self._missing_keys.get(font_id)
        if missing_ref is None:
            missing_ref = self._glyph_key(font, "\U0010ffff")
            self._missing_keys[font_id] = missing_ref
        missing = self._glyph_key(font, char) == missing_ref
        self._glyph_missing_cache[key] = missing
        return missing

    def _replace_missing(self, text: str, font: ImageFont.FreeTypeFont | None = None) -> str:
        active_font = font or self._regular
        return "".join(
            "□" if self._is_missing_char(active_font, char) else char
            for char in text
        )

    def _replace_missing_clusters(
        self, clusters: list[str], font: ImageFont.FreeTypeFont
    ) -> list[str]:
        replaced: list[str] = []
        for cluster in clusters:
            if cluster in {"\n", "\r\n"} or cluster.isspace():
                replaced.append(cluster)
            elif len(cluster) == 1:
                replaced.append("□" if self._is_missing_char(font, cluster) else cluster)
            else:
                base = cluster[0]
                if self._is_missing_char(font, base):
                    replaced.append("□")
                else:
                    replaced.append(cluster)
        return replaced

    def _wrap(self, draw: ImageDraw.ImageDraw, text: str, width: int, max_lines: int) -> list[str]:
        lines: list[str] = []
        current = ""
        consumed = 0
        for char in text:
            if char == "\n":
                lines.append(current)
                current = ""
                consumed += 1
            elif draw.textlength(current + char, font=self._regular) <= width:
                current += char
                consumed += 1
            else:
                lines.append(current)
                current = char
                consumed += 1
            if len(lines) == max_lines:
                break
        if len(lines) < max_lines and (current or not lines):
            lines.append(current)
        if consumed < len(text):
            ellipsis = "…"
            last = lines[-1]
            while last and draw.textlength(last + ellipsis, font=self._regular) > width:
                last = last[:-1]
            lines[-1] = last + ellipsis
        return lines[:max_lines]

    @staticmethod
    def _glyph_key(font, char: str) -> tuple[tuple[int, int], bytes]:
        mask = font.getmask(char)
        return mask.size, bytes(mask)

    @staticmethod
    def _rgb565(image: Image.Image) -> bytes:
        if _np is not None:
            arr = _np.frombuffer(image.tobytes(), dtype=_np.uint8).reshape(-1, 3)
            r = arr[:, 0].astype(_np.uint16)
            g = arr[:, 1].astype(_np.uint16)
            b = arr[:, 2].astype(_np.uint16)
            rgb565 = ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)
            return rgb565.astype(">u2").tobytes()
        result = bytearray()
        pixels = image.get_flattened_data() if hasattr(image, "get_flattened_data") else image.getdata()
        for red, green, blue in pixels:
            value = ((red & 0xF8) << 8) | ((green & 0xFC) << 3) | (blue >> 3)
            result.extend(value.to_bytes(2, "big"))
        return bytes(result)
