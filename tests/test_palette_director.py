from __future__ import annotations

import importlib.util
import sys
import types
import unittest
from pathlib import Path


MODULE_PATH = Path(__file__).resolve().parents[1] / "__init__.py"
sys.modules.setdefault(
    "torch",
    types.SimpleNamespace(
        from_numpy=lambda value: value,
    ),
)
SPEC = importlib.util.spec_from_file_location("palette_director_under_test", MODULE_PATH)
palette_director = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
sys.modules[SPEC.name] = palette_director
SPEC.loader.exec_module(palette_director)


class PaletteDirectorHelperTests(unittest.TestCase):
    def test_parse_palette_hex_rejects_embedded_or_overlong_values(self):
        good = "#111111 #222222 #333333 #444444"
        self.assertEqual(palette_director._parse_palette_hex(good), ["#111111", "#222222", "#333333", "#444444"])

        with self.assertRaises(ValueError):
            palette_director._parse_palette_hex("#1234567 #222222 #333333 #444444")

        with self.assertRaises(ValueError):
            palette_director._parse_palette_hex("deadbeefcafe #222222 #333333 #444444")


    def test_mixed_layout_works_with_five_colors_and_preserves_duplicates(self):
        colors = [
            (0, 0, 0),
            (0, 0, 0),
            (80, 80, 80),
            (160, 160, 160),
            (255, 255, 255),
        ]
        mixed = palette_director._arrange_colors(colors, "mixed", "seed")
        dark_to_light = palette_director._arrange_colors(colors, "dark_to_light", "seed")

        self.assertEqual(len(mixed), len(colors))
        self.assertEqual(mixed.count((0, 0, 0)), 2)
        self.assertNotEqual(mixed, dark_to_light)


    def test_light_and_dark_layouts_sort_by_luminance(self):
        colors = [(128, 128, 128), (0, 0, 0), (255, 255, 255), (64, 64, 64)]

        self.assertEqual(
            palette_director._arrange_colors(colors, "dark_to_light", "seed"),
            [(0, 0, 0), (64, 64, 64), (128, 128, 128), (255, 255, 255)],
        )
        self.assertEqual(
            palette_director._arrange_colors(colors, "light_to_dark", "seed"),
            [(255, 255, 255), (128, 128, 128), (64, 64, 64), (0, 0, 0)],
        )


    def test_shuffle_order_does_not_change_when_weights_change(self):
        palette = "#111111 #333333 #777777 #BBBBBB #FF3158"
        first = palette_director._resolve_palette(palette, "1 1 1 1 1", "shuffle").arranged_hex
        second = palette_director._resolve_palette(palette, "0.60 0.10 0.10 0.10 0.10", "shuffle").arranged_hex

        self.assertEqual(first, second)


    def test_parse_weights_all_zero_falls_back_to_even_weights(self):
        weights = palette_director._parse_weights("0 0 0 0", 4)

        self.assertEqual(weights, [0.25, 0.25, 0.25, 0.25])


    def test_parse_weights_rejects_invalid_tokens(self):
        with self.assertRaises(ValueError):
            palette_director._parse_weights("0.5 foo 0.5", 3)

        with self.assertRaises(ValueError):
            palette_director._parse_weights("nan", 3)


    def test_weight_report_integer_percentages_sum_to_100(self):
        report = palette_director._format_weight_report(
            ["#111111", "#222222", "#333333", "#444444"],
            [0.333, 0.333, 0.334, 0.0],
        )

        self.assertEqual(report, "#111111:33 #222222:33 #333333:34 #444444:00")


    def test_palette_card_draws_weighted_segments_and_role_column(self):
        resolved = palette_director.ResolvedPalette(
            arranged_rgb=[(255, 0, 0), (0, 255, 0), (0, 0, 255), (0, 0, 0)],
            arranged_hex=["#FF0000", "#00FF00", "#0000FF", "#000000"],
            weights=[0.5, 0.25, 0.25, 0.0],
            role_hex=["#010203", "#111213", "#212223", "#313233", "#414243"],
        )

        card = palette_director._make_palette_card_from_resolved(resolved, 100)

        self.assertEqual(card.getpixel((0, 10)), (255, 0, 0))
        self.assertEqual(card.getpixel((35, 10)), (0, 255, 0))
        self.assertEqual(card.getpixel((60, 10)), (0, 0, 255))
        self.assertEqual(card.getpixel((69, 10)), (0, 0, 255))
        self.assertEqual(card.getpixel((70, 10)), (1, 2, 3))
        self.assertEqual(card.getpixel((70, 99)), (65, 66, 67))


    def test_structured_suffix_uses_balanced_integer_percentages(self):
        resolved = palette_director.ResolvedPalette(
            arranged_rgb=[(17, 17, 17), (34, 34, 34), (51, 51, 51), (68, 68, 68)],
            arranged_hex=["#111111", "#222222", "#333333", "#444444"],
            weights=[0.333, 0.333, 0.334, 0.0],
            role_hex=["#111111", "#222222", "#333333", "#444444", "#444444"],
        )
        suffix = palette_director._make_structured_palette_suffix_from_resolved(resolved)

        self.assertIn("weights=#111111:33 #222222:33 #333333:34 #444444:00", suffix)


    def test_append_palette_suffix_handles_stripped_newline_like_plain_text(self):
        self.assertEqual(palette_director._append_palette_suffix("hello\n", "suffix"), "hello. suffix")
        self.assertEqual(palette_director._append_palette_suffix("hello!", "suffix"), "hello! suffix")


    def test_role_hex_is_strict_and_exactly_five_outputs(self):
        palette = "#111111 #222222 #333333 #444444 #555555"
        roles = palette_director._resolve_palette(
            palette,
            "1 1 1 1 1",
            "as_written",
            "#AAAAAA #BBBBBB #CCCCCC #DDDDDD #EEEEEE",
        ).role_hex

        self.assertEqual(roles, ["#AAAAAA", "#BBBBBB", "#CCCCCC", "#DDDDDD", "#EEEEEE"])

        with self.assertRaises(ValueError):
            palette_director._resolve_palette(palette, "1 1 1 1 1", "as_written", "#AAAAAA #BBBBBB")

        with self.assertRaises(ValueError):
            palette_director._resolve_palette(
                palette,
                "1 1 1 1 1",
                "as_written",
                "#AAAAAA #BBBBBB #CCCCCC #DDDDDD #EEEEEE #FFFFFF",
            )


    def test_palette_state_duplicate_roles_match_composer_deduping(self):
        state = (
            '{"colors":['
            '{"hex":"#111111","weight":1,"role":"bg"},'
            '{"hex":"#222222","weight":1,"role":"bg"},'
            '{"hex":"#333333","weight":1,"role":"human"},'
            '{"hex":"#444444","weight":1,"role":"accent"}'
            ']}'
        )
        _, role_hex, _, _ = palette_director._parse_palette_state(state)

        self.assertEqual(role_hex, "#111111 #222222 #333333 #444444 #444444")


    def test_palette_state_invalid_json_uses_default_items(self):
        palette_hex, role_hex, weights, report = palette_director._parse_palette_state("{not-json")

        self.assertEqual(palette_hex, "#111111 #2B2B2B #EDEDED #FF3158 #13D8C8")
        self.assertEqual(role_hex, "#111111 #2B2B2B #EDEDED #FF3158 #13D8C8")
        self.assertEqual(weights, "0.34 0.24 0.18 0.14 0.1")
        self.assertIn("roles=bg:#111111", report)


    def test_palette_state_non_object_or_null_colors_uses_default_items(self):
        for payload in ('{"colors":null}', "null", "[]", '{"colors":{"hex":"#111111"}}'):
            with self.subTest(payload=payload):
                palette_hex, role_hex, weights, report = palette_director._parse_palette_state(payload)

                self.assertEqual(palette_hex, "#111111 #2B2B2B #EDEDED #FF3158 #13D8C8")
                self.assertEqual(role_hex, "#111111 #2B2B2B #EDEDED #FF3158 #13D8C8")
                self.assertEqual(weights, "0.34 0.24 0.18 0.14 0.1")
                self.assertIn("palette=#111111", report)


    def test_palette_state_keeps_valid_partial_state_instead_of_resetting_all(self):
        state = (
            '{"colors":['
            '{"hex":"#111111","weight":1,"role":"bg"},'
            '{"hex":"#222222","weight":1,"role":"main"},'
            '{"hex":"#333333","weight":1,"role":"human"},'
            '{"hex":"bad","weight":1,"role":"accent"}'
            ']}'
        )
        palette_hex, role_hex, weights, _ = palette_director._parse_palette_state(state)

        self.assertEqual(palette_hex, "#111111 #222222 #333333 #FF3158")
        self.assertEqual(role_hex, "#111111 #222222 #333333 #FF3158 #FF3158")
        self.assertEqual(weights, "0.25 0.25 0.25 0.25")


    def test_palette_state_invalid_weight_uses_default_weight_for_that_slot(self):
        for raw_weight in ("null", '"foo"', "NaN"):
            with self.subTest(raw_weight=raw_weight):
                state = (
                    '{"colors":['
                    '{"hex":"#111111","weight":1,"role":"bg"},'
                    '{"hex":"#222222","weight":' + raw_weight + ',"role":"main"},'
                    '{"hex":"#333333","weight":1,"role":"human"},'
                    '{"hex":"#444444","weight":1,"role":"accent"}'
                    ']}'
                )
                _, _, weights, _ = palette_director._parse_palette_state(state)

                self.assertEqual(weights, "0.3086 0.0741 0.3086 0.3086")


    def test_palette_composer_compose_returns_director_strings(self):
        palette_hex, role_hex, weights, report = palette_director.PaletteComposer().compose(
            '{"colors":[{"hex":"#111111","weight":1,"role":"bg"},'
            '{"hex":"#222222","weight":1,"role":"main"},'
            '{"hex":"#333333","weight":1,"role":"human"},'
            '{"hex":"#444444","weight":1,"role":"material"}]}'
        )

        self.assertEqual(palette_hex, "#111111 #222222 #333333 #444444")
        self.assertEqual(role_hex, "#111111 #222222 #333333 #444444 #444444")
        self.assertEqual(weights, "0.25 0.25 0.25 0.25")
        self.assertIn("palette=#111111 #222222 #333333 #444444", report)


    def test_direct_encodes_empty_negative_prompt_instead_of_zeroing_positive(self):
        class FakeClip:
            def __init__(self):
                self.tokenized = []

            def tokenize(self, text):
                self.tokenized.append(text)
                return {"text": text}

            def encode_from_tokens_scheduled(self, tokens):
                return [["encoded", {"text": tokens["text"]}]]

        clip = FakeClip()
        output = palette_director.PaletteDirector().direct(
            clip=clip,
            prompt="studio product photo",
            negative_prompt="",
            palette_hex="#111111 #222222 #333333 #444444 #555555",
            role_hex="",
            weights="1 1 1 1 1",
            layout="as_written",
            card_size=256,
        )

        self.assertEqual(clip.tokenized[-1], "")
        self.assertEqual(output[2], [["encoded", {"text": ""}]])


if __name__ == "__main__":
    unittest.main()
