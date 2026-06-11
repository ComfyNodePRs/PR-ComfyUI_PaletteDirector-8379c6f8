from __future__ import annotations

from dataclasses import dataclass
import json
import math
import random
import re

import numpy as np
import torch
from PIL import Image


HEX_RE = re.compile(r"^#?[0-9a-fA-F]{6}$")
HEX_SPLIT_RE = re.compile(r"[\s,;]+")
SHUFFLE_SEED_NAMESPACE = "palette_director_training_card_v1"
DEFAULT_PALETTE_ITEMS = [
    {"hex": "#111111", "weight": 0.34, "role": "bg"},
    {"hex": "#2B2B2B", "weight": 0.24, "role": "main"},
    {"hex": "#EDEDED", "weight": 0.18, "role": "human"},
    {"hex": "#FF3158", "weight": 0.14, "role": "material"},
    {"hex": "#13D8C8", "weight": 0.10, "role": "accent"},
]
DEFAULT_PALETTE_STATE = json.dumps({"colors": DEFAULT_PALETTE_ITEMS}, separators=(",", ":"))
ROLE_IDS = ("bg", "main", "human", "material", "accent")


@dataclass(frozen=True)
class ResolvedPalette:
    arranged_rgb: list[tuple[int, int, int]]
    arranged_hex: list[str]
    weights: list[float]
    role_hex: list[str]


def _normalize_hex(color: str) -> str:
    color = str(color).strip()
    if not color:
        raise ValueError("empty color")
    if not color.startswith("#"):
        color = f"#{color}"
    if not HEX_RE.fullmatch(color):
        raise ValueError(f"invalid hex color: {color}")
    return color.upper()


def _parse_hex_list(value: str, field_name: str, min_count: int) -> list[str]:
    text = str(value or "").strip()
    tokens = [token for token in HEX_SPLIT_RE.split(text) if token]
    if len(tokens) < min_count:
        raise ValueError(f"{field_name} must contain at least {min_count} hex colors")
    colors = []
    for token in tokens:
        try:
            colors.append(_normalize_hex(token))
        except ValueError as exc:
            raise ValueError(f"{field_name} contains invalid hex color: {token}") from exc
    return colors


def _parse_palette_hex(palette_hex: str) -> list[str]:
    return _parse_hex_list(palette_hex, "palette_hex", 4)


def _parse_role_hex(role_hex: str) -> list[str]:
    text = str(role_hex or "").strip()
    if not text:
        return []
    colors = _parse_hex_list(text, "role_hex", len(ROLE_IDS))
    if len(colors) != len(ROLE_IDS):
        raise ValueError(
            f"role_hex must contain exactly {len(ROLE_IDS)} hex colors in role order: {' '.join(ROLE_IDS)}"
        )
    return colors


def _hex_to_rgb(color: str) -> tuple[int, int, int]:
    color = _normalize_hex(color).lstrip("#")
    return tuple(int(color[idx : idx + 2], 16) for idx in (0, 2, 4))


def _rgb_to_hex(color: tuple[int, int, int]) -> str:
    r, g, b = color
    return f"#{r:02X}{g:02X}{b:02X}"


def _luminance(color: tuple[int, int, int]) -> float:
    return 0.2126 * color[0] + 0.7152 * color[1] + 0.0722 * color[2]


def _arrange_colors(colors: list[tuple[int, int, int]], layout: str, seed_text: str) -> list[tuple[int, int, int]]:
    if layout == "as_written":
        return list(colors)
    if layout == "dark_to_light":
        return sorted(colors, key=_luminance)
    if layout == "light_to_dark":
        return sorted(colors, key=_luminance, reverse=True)
    if layout == "mixed":
        ordered = sorted(colors, key=_luminance)
        bucket_size = max(1, (len(ordered) + 2) // 3)
        dark = ordered[:bucket_size]
        mid = ordered[bucket_size : bucket_size * 2]
        light = ordered[bucket_size * 2 :]
        mixed = []
        for index in range(max(len(dark), len(mid), len(light))):
            for bucket in (light, dark, mid):
                if index < len(bucket):
                    mixed.append(bucket[index])
        return mixed[: len(colors)]
    if layout == "shuffle":
        out = list(colors)
        random.Random(seed_text).shuffle(out)
        return out
    raise ValueError(f"unknown palette layout: {layout}")


def _parse_weights(weights: str, count: int) -> list[float]:
    text = str(weights or "").strip()
    values = []
    if text:
        for item in re.split(r"[\s,;]+", text):
            if not item:
                continue
            try:
                value = float(item)
            except ValueError as exc:
                raise ValueError(f"weights contains invalid number: {item}") from exc
            if not math.isfinite(value):
                raise ValueError(f"weights contains non-finite number: {item}")
            values.append(max(0.0, value))

    if not values:
        values = [1.0] * count
    if len(values) < count:
        values.extend([values[-1]] * (count - len(values)))

    values = values[:count]
    total = sum(values)
    if total <= 0:
        values = [1.0] * count
        total = float(count)
    return [value / total for value in values]


def _fallback_role_hex_colors(hex_colors: list[str]) -> list[str]:
    return [
        hex_colors[index] if index < len(hex_colors) else hex_colors[-1]
        for index in range(len(ROLE_IDS))
    ]


def _resolve_palette(palette_hex: str, weights: str, layout: str, role_hex: str = "") -> ResolvedPalette:
    colors = [_hex_to_rgb(color) for color in _parse_palette_hex(palette_hex)]
    arranged = _arrange_colors(colors, layout, f"{palette_hex}:{SHUFFLE_SEED_NAMESPACE}")
    arranged_hex = [_rgb_to_hex(color) for color in arranged]
    role_colors = _parse_role_hex(role_hex) or _fallback_role_hex_colors(arranged_hex)
    return ResolvedPalette(
        arranged_rgb=arranged,
        arranged_hex=arranged_hex,
        weights=_parse_weights(weights, len(arranged)),
        role_hex=role_colors,
    )


def _weighted_segment_widths(weights: list[float], total_width: int) -> list[int]:
    positive = [index for index, weight in enumerate(weights) if weight > 0]
    if not positive:
        positive = list(range(len(weights)))
        weights = [1.0 / len(weights)] * len(weights)
    if len(positive) > total_width:
        raise ValueError("card_size is too small to represent all positive-weight colors")

    widths = [0] * len(weights)
    remaining = total_width - len(positive)
    raw_extra = [weights[index] * remaining if index in positive else 0.0 for index in range(len(weights))]
    extra = [int(value) for value in raw_extra]
    used = sum(extra)
    for index in positive:
        widths[index] = 1 + extra[index]

    leftovers = remaining - used
    fractions = sorted(
        ((raw_extra[index] - extra[index], index) for index in positive),
        reverse=True,
    )
    for _, index in fractions[:leftovers]:
        widths[index] += 1
    return widths


def _make_palette_card_from_resolved(resolved: ResolvedPalette, size: int) -> Image.Image:
    size = int(size)
    right_w = int(size * 0.30)
    left_w = size - right_w
    image = Image.new("RGB", (size, size), resolved.arranged_rgb[0])

    cursor = 0
    for color, width in zip(resolved.arranged_rgb, _weighted_segment_widths(resolved.weights, left_w)):
        if width <= 0:
            continue
        x1 = min(left_w, cursor + width)
        if cursor < x1:
            image.paste(color, (cursor, 0, x1, size))
        cursor += width
        if cursor >= left_w:
            cursor = left_w

    roles = [_hex_to_rgb(color) for color in resolved.role_hex]
    role_heights = [
        int(size * 0.25),
        int(size * 0.23),
        int(size * 0.18),
        int(size * 0.22),
    ]
    role_heights.append(size - sum(role_heights))

    y = 0
    for color, height in zip(roles, role_heights):
        image.paste(color, (left_w, y, size, y + height))
        y += height
    return image


def _integer_percentages(weights: list[float]) -> list[int]:
    total = sum(max(0.0, weight) for weight in weights)
    if total <= 0:
        return [0] * len(weights)

    raw = [(max(0.0, weight) / total) * 100 for weight in weights]
    percentages = [math.floor(value) for value in raw]
    remainder = 100 - sum(percentages)
    fractions = sorted(
        ((raw[index] - percentages[index], index) for index in range(len(raw))),
        key=lambda item: (-item[0], item[1]),
    )
    for _, index in fractions[:remainder]:
        percentages[index] += 1
    return percentages


def _format_weight_report(hex_colors: list[str], weights: list[float]) -> str:
    percentages = _integer_percentages(weights)
    return " ".join(f"{color}:{percent:02d}" for color, percent in zip(hex_colors, percentages))


def _make_structured_palette_suffix_from_resolved(resolved: ResolvedPalette) -> str:
    roles = resolved.role_hex
    weights_text = _format_weight_report(resolved.arranged_hex, resolved.weights)
    return (
        "palette_control "
        f"bg={roles[0]} main={roles[1]} human={roles[2]} material={roles[3]} accent={roles[4]} "
        f"weights={weights_text} use_palette_roles keep_background_main_material_accent_close"
    )


def _append_palette_suffix(prompt: str, suffix: str) -> str:
    prompt = str(prompt or "").strip()
    suffix = str(suffix or "").strip()
    if not prompt:
        return suffix
    if not suffix:
        return prompt
    separator = " " if prompt.endswith((".", "!", "?")) else ". "
    return f"{prompt}{separator}{suffix}"


def _make_palette_director_text_from_resolved(prompt: str, resolved: ResolvedPalette) -> tuple[str, str]:
    suffix = _make_structured_palette_suffix_from_resolved(resolved)
    roles = resolved.role_hex
    weight_report = _format_weight_report(resolved.arranged_hex, resolved.weights)
    full_prompt = _append_palette_suffix(prompt, suffix)
    report = (
        f"roles=bg:{roles[0]} main:{roles[1]} human:{roles[2]} material:{roles[3]} accent:{roles[4]}\n"
        f"weights={weight_report}\n"
        f"positive_suffix={suffix}"
    )
    return full_prompt, report


def _parse_palette_state(palette_state: str) -> tuple[str, str, str, str]:
    try:
        payload = json.loads(str(palette_state or "").strip() or DEFAULT_PALETTE_STATE)
    except json.JSONDecodeError:
        payload = {"colors": DEFAULT_PALETTE_ITEMS}
    if not isinstance(payload, dict):
        payload = {"colors": DEFAULT_PALETTE_ITEMS}

    raw_items = payload.get("colors") or []
    if not isinstance(raw_items, list):
        raw_items = []
    items = []
    used_roles = set()
    for item in raw_items:
        if not isinstance(item, dict):
            continue
        default_item = DEFAULT_PALETTE_ITEMS[min(len(items), len(DEFAULT_PALETTE_ITEMS) - 1)]
        try:
            color = _normalize_hex(item.get("hex", ""))
        except ValueError:
            color = default_item["hex"]
        try:
            weight = float(item.get("weight", default_item["weight"]))
        except (TypeError, ValueError):
            weight = default_item["weight"]
        if not math.isfinite(weight):
            weight = default_item["weight"]
        weight = max(0.0, weight)
        role = str(item.get("role", "")).strip().lower()
        if role not in ROLE_IDS or role in used_roles:
            role = ""
        elif role:
            used_roles.add(role)
        items.append({"hex": color, "weight": weight, "role": role})

    if not items:
        items = [dict(item) for item in DEFAULT_PALETTE_ITEMS]
    while len(items) < 4:
        default_item = dict(DEFAULT_PALETTE_ITEMS[min(len(items), len(DEFAULT_PALETTE_ITEMS) - 1)])
        if default_item["role"] in used_roles:
            default_item["role"] = ""
        elif default_item["role"]:
            used_roles.add(default_item["role"])
        items.append(default_item)

    total = sum(item["weight"] for item in items) or 1.0
    normalized = [item["weight"] / total for item in items]
    palette_text = " ".join(item["hex"] for item in items)
    weight_text = " ".join(f"{weight:.4f}".rstrip("0").rstrip(".") for weight in normalized)

    role_colors = []
    for index, role_id in enumerate(ROLE_IDS):
        match = next((item["hex"] for item in items if item["role"] == role_id), None)
        role_colors.append(match or items[min(index, len(items) - 1)]["hex"])
    role_text = " ".join(role_colors)

    report = (
        f"palette={palette_text}\n"
        f"roles=bg:{role_colors[0]} main:{role_colors[1]} human:{role_colors[2]} "
        f"material:{role_colors[3]} accent:{role_colors[4]}\n"
        f"weights={weight_text}"
    )
    return palette_text, role_text, weight_text, report


class PaletteDirector:
    DESCRIPTION = (
        "Creates a clean palette-card image and CLIP conditioning with a structured "
        "palette_control suffix for compatible Palette Director LoRAs."
    )

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "clip": ("CLIP",),
                "prompt": (
                    "STRING",
                    {
                        "multiline": True,
                        "dynamicPrompts": True,
                        "default": "cinematic product photo of a futuristic sneaker on a clean studio plinth",
                    },
                ),
                "negative_prompt": (
                    "STRING",
                    {
                        "multiline": True,
                        "dynamicPrompts": True,
                        "default": "",
                    },
                ),
                "palette_hex": (
                    "STRING",
                    {
                        "multiline": True,
                        "default": "#111111 #2B2B2B #EDEDED #FF3158 #13D8C8",
                    },
                ),
                "role_hex": (
                    "STRING",
                    {
                        "multiline": True,
                        "default": "",
                        "tooltip": "Optional 5 colors in role order: bg main human material accent. If empty, the first 5 palette colors are used.",
                    },
                ),
                "weights": (
                    "STRING",
                    {
                        "multiline": False,
                        "default": "0.34 0.24 0.18 0.14 0.10",
                    },
                ),
                "layout": (["as_written", "dark_to_light", "light_to_dark", "mixed", "shuffle"], {"default": "as_written"}),
                "card_size": ("INT", {"default": 1024, "min": 256, "max": 2048, "step": 64}),
            },
            "optional": {
                "palette_hex_input": ("STRING", {"forceInput": True}),
                "role_hex_input": ("STRING", {"forceInput": True}),
                "weights_input": ("STRING", {"forceInput": True}),
            },
        }

    RETURN_TYPES = ("IMAGE", "CONDITIONING", "CONDITIONING", "STRING", "STRING")
    RETURN_NAMES = ("palette_image", "positive", "negative", "full_prompt_debug", "palette_report")
    FUNCTION = "direct"
    CATEGORY = "Palette Director"

    def direct(
        self,
        clip,
        prompt,
        negative_prompt,
        palette_hex,
        role_hex,
        weights,
        layout,
        card_size,
        palette_hex_input=None,
        role_hex_input=None,
        weights_input=None,
    ):
        if clip is None:
            raise RuntimeError("clip input is invalid")

        palette_hex = str(palette_hex_input if palette_hex_input is not None else palette_hex or "").strip()
        role_hex = str(role_hex_input if role_hex_input is not None else role_hex or "").strip()
        weights = str(weights_input if weights_input is not None else weights or "").strip()

        resolved = _resolve_palette(palette_hex, weights, layout, role_hex)
        card = _make_palette_card_from_resolved(resolved, int(card_size))
        arr = np.asarray(card).astype(np.float32) / 255.0
        image = torch.from_numpy(arr)[None,]

        full_prompt, report = _make_palette_director_text_from_resolved(prompt, resolved)

        positive = clip.encode_from_tokens_scheduled(clip.tokenize(full_prompt))
        negative_prompt = str(negative_prompt or "").strip()
        negative = clip.encode_from_tokens_scheduled(clip.tokenize(negative_prompt))
        return (image, positive, negative, full_prompt, report)


class PaletteComposer:
    DESCRIPTION = (
        "Inline visual palette editor that serializes colors, role assignments, and "
        "relative weights for Palette Director."
    )

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "palette_state": (
                    "STRING",
                    {
                        "multiline": True,
                        "default": DEFAULT_PALETTE_STATE,
                    },
                ),
            }
        }

    RETURN_TYPES = ("STRING", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("palette_hex", "role_hex", "weights", "palette_report")
    FUNCTION = "compose"
    CATEGORY = "Palette Director"

    def compose(self, palette_state):
        return _parse_palette_state(palette_state)


NODE_CLASS_MAPPINGS = {
    "PaletteComposer": PaletteComposer,
    "PaletteDirector": PaletteDirector,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "PaletteComposer": "Palette Composer",
    "PaletteDirector": "Palette Director",
}

WEB_DIRECTORY = "./web"
