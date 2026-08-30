import json
import os
from pathlib import Path

from rendering.frame_renderer import (
    FrameRenderer
)


class ASSGenerator:

    def __init__(self):

        self.frame_renderer = (
            FrameRenderer()
        )

    def generate(
        self,
        timeline_path: str,
        output_dir: str = "storage/subtitles"
    ) -> str:

        os.makedirs(
            output_dir,
            exist_ok=True
        )

        with open(
            timeline_path,
            "r",
            encoding="utf-8"
        ) as file:

            timeline = json.load(
                file
            )

        video_name = Path(
            timeline["video"]["filename"]
        ).stem

        template_name = (
            timeline["metadata"][
                "template_name"
            ]
        )

        output_path = (

            Path(output_dir)

            / f"{video_name}_{template_name}.ass"
        )

        ass_content = self._build_ass(
            timeline
        )

        with open(
            output_path,
            "w",
            encoding="utf-8"
        ) as file:

            file.write(
                ass_content
            )

        return str(output_path)

    def _build_ass(
        self,
        timeline: dict
    ) -> str:

        style = timeline[
            "style"
        ]

        captions = timeline[
            "captions"
        ]

        template_name = style[
            "template_name"
        ]

        header = f"""[Script Info]
Title: AI Motion Captions
ScriptType: v4.00+
WrapStyle: 0
ScaledBorderAndShadow: yes
PlayResX: 1080
PlayResY: 1920

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding

Style: Default,{style.get("font_name", "Montserrat ExtraBold")},{style.get("font_size", 120)},{style.get("primary_color", "&H00FFFFFF&")},{style.get("keyword_color", "&H0000FFFF&")},{style.get("outline_color", "&H00000000&")},{style.get("back_color", "&H00000000&")},{-1 if style.get("bold", True) else 0},{-1 if style.get("italic", False) else 0},0,0,100,100,0,0,1,{style.get("outline", 0)},{style.get("shadow", 0)},{style.get("alignment", 5)},{style.get("margin_l", 60)},{style.get("margin_r", 60)},{style.get("margin_v", 220)},1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

        events = ""

        for caption in captions:

            start = self._format_time(
                caption["start"]
            )

            end = self._format_time(
                caption["end"]
            )

            if template_name == "glass":

                glass_events = (
                    self._build_glass_events(
                        caption,
                        start,
                        end,
                        style
                    )
                )

                events += glass_events

            elif template_name == "cinematic_multilayer":

                multilayer_events = (

                    self._build_multilayer_events(
                        caption,
                        start,
                        end,
                        style
                    )
                )

                events += (
                    multilayer_events
                )

            elif template_name == "hormozi":

                composition = {

                    "line1": caption.get(
                        "line1",
                        ""
                    ),

                    "line2": caption.get(
                        "line2",
                        ""
                    ),

                    "script_word": caption.get(
                        "script_word",
                        ""
                    )
                }

                cinematic_events = (

                    self.frame_renderer.render_cinematic(
                        composition,
                        start,
                        end,
                        style
                    )
                )

                events += (
                    cinematic_events
                )

            else:

                text = self._build_karaoke_text(
                    caption,
                    style
                )

                events += (

                    f"Dialogue: 0,"
                    f"{start},"
                    f"{end},"
                    f"Default,,0,0,0,,"
                    f"{{\\an5\\pos({style['position_x']},{style['position_y']})}}"
                    f"{text}\n"
                )

        return header + events

    def _build_karaoke_text(
        self,
        caption: dict,
        style: dict
    ) -> str:

        parts = []

        template_name = style[
            "template_name"
        ]

        for word in caption["words"]:

            word_text = self._clean_text(
                word["word"]
            )

            if style["word_case"] == "upper":
                word_text = word_text.upper()

            elif style["word_case"] == "lower":
                word_text = word_text.lower()

            duration_cs = max(
                8,
                int(
                    (
                        word["end"]
                        - word["start"]
                    ) * 100
                )
            )

            if template_name == "capcut":
                scale_up = style.get("scale_up", 106)
                scale_down = style.get("scale_down", 100)

                fade_in = style.get("fade_in", 120)
                fade_out = style.get("fade_out", 120)

                blur_strength = style.get("blur_strength", 1.2)
                border_strength = style.get("border_strength", 0.8)
                shadow_strength = style.get("shadow_strength", 0.5)

                spacing = style.get("letter_spacing", 1)
                styled_word = (

    f"{{\\kf{duration_cs}"

    f"\\1c&H00F8F8F8&"

    f"\\blur{blur_strength}"

    f"\\bord{border_strength}"

    f"\\shad{shadow_strength}"

    f"\\fsp{spacing}"

    f"\\t(0,140,"
    f"\\fscx{scale_up}"
    f"\\fscy{scale_up}"
    f")"

    f"\\t(140,260,"
    f"\\fscx{scale_down}"
    f"\\fscy{scale_down}"
    f")"

    f"\\fad({fade_in},{fade_out})"

    f"\\t(0,260,\\fsp2)"

    f"}}"

    f"{word_text}"

    f"{{\\r}}"

    )

            elif template_name == "minimal":

                styled_word = (

                    f"{{\\kf{duration_cs}"

                    f"\\1c{style['primary_color']}"

                    f"\\fad(60,60)"

                    f"\\t(0,80,\\fscx108\\fscy108)"
                    f"\\t(80,160,\\fscx100\\fscy100)"

                    f"}}"

                    f"{word_text}"
                )

            elif template_name == "podcast":

                styled_word = (

                    f"{{\\kf{duration_cs}"

                    f"\\1c{style['primary_color']}"

                    f"\\blur1"

                    f"\\t(0,120,\\fscx115\\fscy115)"
                    f"\\t(120,220,\\fscx100\\fscy100)"

                    f"\\fad(120,120)"

                    f"}}"

                    f"{word_text}"
                )

            else:

                styled_word = (

                    f"{{\\kf{duration_cs}"

                    f"\\1c{style['primary_color']}"

                    f"}}"

                    f"{word_text}"
                )

            parts.append(
                styled_word
            )

        return " ".join(parts)

    def _build_glass_panel_drawing(self, style: dict) -> str:
        hw = style.get("panel_half_width", 440)
        hh = style.get("panel_half_height", 68)
        r = style.get("panel_radius", 28)
        c = 0.55
        cr = int(r * c)

        w = hw * 2
        h = hh * 2

        drawing = (
            f"m {r} 0 "
            f"l {w - r} 0 "
            f"b {w - r + cr} 0 {w} {r - cr} {w} {r} "
            f"l {w} {h - r} "
            f"b {w} {h - r + cr} {w - r + cr} {h} {w - r} {h} "
            f"l {r} {h} "
            f"b {r - cr} {h} 0 {h - r + cr} 0 {h - r} "
            f"l 0 {r} "
            f"b 0 {r - cr} {r - cr} 0 {r} 0"
        )

        return drawing

    def _build_glass_events(
        self,
        caption: dict,
        start: str,
        end: str,
        style: dict
    ) -> str:

        events = ""
        pos_x = style.get("position_x", 540)
        pos_y = style.get("position_y", 1650)
        font_name = style.get("font_name", "Montserrat SemiBold")
        font_size = style.get("font_size", 72)
        primary_color = style.get("primary_color", "&H00FFFFFF&")

        words = caption.get("words", [])
        if not words:
            return events

        text_chars = sum(len(self._clean_text(w["word"])) for w in words)
        spaces = len(words) - 1
        char_width = font_size * 0.52
        space_width = font_size * 0.25
        text_width = text_chars * char_width + spaces * space_width
        padding_x = font_size * 0.8

        panel_half_width = int(text_width / 2 + padding_x)
        panel_half_width = max(panel_half_width, 160)
        panel_half_width = min(panel_half_width, 500)
        panel_half_height = int(font_size * 0.85)
        panel_radius = style.get("panel_radius", 22)

        dynamic_style = dict(style)
        dynamic_style["panel_half_width"] = panel_half_width
        dynamic_style["panel_half_height"] = panel_half_height

        panel_drawing = self._build_glass_panel_drawing(dynamic_style)
        panel_color = style.get("panel_color", "&HFFFFFF&")
        panel_alpha = style.get("panel_alpha", "&HA0&")
        panel_border_color = style.get("panel_border_color", "&HFFFFFF&")
        panel_border_alpha = style.get("panel_border_alpha", "&H88&")
        panel_blur = style.get("panel_blur", 4)
        panel_border = style.get("panel_border", 1.5)

        events += (
            f"Dialogue: 0,{start},{end},Default,,0,0,0,,"
            "{"
            f"\\an5\\pos({pos_x},{pos_y})"
            f"\\1c{panel_color}"
            f"\\1a{panel_alpha}"
            f"\\3c{panel_border_color}"
            f"\\3a{panel_border_alpha}"
            f"\\bord{panel_border}"
            f"\\blur{panel_blur}"
            "\\shad0"
            "\\p1"
            "}"
            f"{panel_drawing}"
            "{\\p0}\n"
        )

        for i, active_word in enumerate(words):
            w_start = self._format_time(active_word["start"])
            w_end = self._format_time(active_word["end"])

            text_parts = []
            for j, word in enumerate(words):
                word_text = self._clean_text(word["word"])

                if j == i:
                    text_parts.append(
                        f"{{\\b1\\fscx110\\fscy110}}"
                        f"{word_text.upper()}"
                        f"{{\\r}}"
                    )
                else:
                    text_parts.append(word_text)

            full_text = " ".join(text_parts)

            events += (
                f"Dialogue: 1,{w_start},{w_end},Default,,0,0,0,,"
                "{"
                f"\\an5\\pos({pos_x},{pos_y})"
                f"\\fn{font_name}"
                f"\\fs{font_size}"
                f"\\1c{primary_color}"
                "\\bord0\\shad0\\blur0"
                "}"
                f"{full_text}\n"
            )

        return events

    def _build_multilayer_events(
        self,
        caption: dict,
        start: str,
        end: str,
        style: dict
    ) -> str:

        before_words = caption.get("before_words", [])
        focus_word = caption.get("focus_word", {})
        after_words = caption.get("after_words", [])

        before_text = " ".join([w["word"] for w in before_words])
        focus_text = focus_word.get("word", "")
        after_text = " ".join([w["word"] for w in after_words])

        font_name = style.get(
            "font_name",
            "Montserrat SemiBold"
        )

        events = ""

        # TOP TEXT
        top_text = (
            "{"
            f"\\fs{style.get('top_font_size', 58)}"
            f"\\fn{font_name}"
            f"\\1c{style.get('top_text_color', '&H00FFFFFF&')}"
            f"\\3c{style.get('top_glow_color', '&H00000000&')}"
            f"\\bord{style.get('top_glow_border', 0)}"
            f"\\blur{style.get('top_blur', 2)}"
            f"\\shad{style.get('top_shadow', 0)}"
            f"\\alpha{style.get('top_alpha_start', '&H66&')}"
            f"\\an{style.get('top_alignment', 4)}"
            f"\\pos({style.get('top_position_x', 450)},{style.get('top_position_y', 860)})"
            f"\\t({style.get('top_reveal_start', 0)},{style.get('top_reveal_end', 180)},\\blur{style.get('top_blur_end', 0.4)})"
            f"\\t({style.get('top_reveal_start', 0)},{style.get('top_reveal_end', 180)},\\alpha{style.get('top_alpha_end', '&H00&')})"
            "}"
            f"{before_text}"
        )

        events += f"Dialogue: 0,{start},{end},Default,,0,0,0,,{top_text}\n"

        # FOCUS WORD
        focus = (
            "{"
            f"\\fs{style.get('focus_font_size', 180)}"
            f"\\fn{font_name}"
            f"\\b{1 if style.get('focus_bold', True) else 0}"
            f"\\1c{style.get('focus_text_color', '&H0000FFFF&')}"
            f"\\3c{style.get('focus_glow_color', '&H00000000&')}"
            f"\\bord{style.get('focus_glow_border', 4)}"
            f"\\blur{style.get('focus_glow_blur', 4)}"
            f"\\shad{style.get('focus_shadow', 2)}"
            f"\\alpha{style.get('focus_alpha_start', '&H88&')}"
            f"\\an{style.get('focus_alignment', 5)}"
            f"\\pos({style.get('focus_position_x', 540)},{style.get('focus_position_y', 980)})"
            f"\\fscx{style.get('focus_scale_start', 96)}"
            f"\\fscy{style.get('focus_scale_start', 96)}"
            f"\\t({style.get('focus_reveal_start', 120)},{style.get('focus_reveal_end', 320)},\\blur{style.get('focus_glow_blur_end', 2)})"
            f"\\t({style.get('focus_reveal_start', 120)},{style.get('focus_reveal_end', 320)},\\alpha{style.get('focus_alpha_end', '&H00&')})"
            f"\\t({style.get('focus_reveal_start', 120)},{style.get('focus_reveal_end', 320)},\\fscx{style.get('focus_scale_end', 100)}\\fscy{style.get('focus_scale_end', 100)})"
            "}"
            f"{focus_text}"
        )

        events += f"Dialogue: 1,{start},{end},Default,,0,0,0,,{focus}\n"

        # BOTTOM TEXT
        bottom = (
            "{"
            f"\\fs{style.get('bottom_font_size', 58)}"
            f"\\fn{font_name}"
            f"\\1c{style.get('bottom_text_color', '&H00FFFFFF&')}"
            f"\\3c{style.get('bottom_glow_color', '&H00000000&')}"
            f"\\bord{style.get('bottom_glow_border', 0)}"
            f"\\blur{style.get('bottom_blur', 2)}"
            f"\\shad{style.get('bottom_shadow', 0)}"
            f"\\alpha{style.get('bottom_alpha_start', '&H88&')}"
            f"\\an{style.get('bottom_alignment', 6)}"
            f"\\pos({style.get('bottom_position_x', 600)},{style.get('bottom_position_y', 1120)})"
            f"\\t({style.get('bottom_reveal_start', 220)},{style.get('bottom_reveal_end', 420)},\\blur{style.get('bottom_blur_end', 0.4)})"
            f"\\t({style.get('bottom_reveal_start', 220)},{style.get('bottom_reveal_end', 420)},\\alpha{style.get('bottom_alpha_end', '&H00&')})"
            "}"
            f"{after_text}"
        )

        events += f"Dialogue: 2,{start},{end},Default,,0,0,0,,{bottom}\n"

        return events

    def _format_time(
        self,
        seconds: float
    ) -> str:

        hours = int(seconds // 3600)

        minutes = int(
            (seconds % 3600) // 60
        )

        secs = int(seconds % 60)

        centiseconds = int(
            (seconds - int(seconds)) * 100
        )

        return (
            f"{hours}:"
            f"{minutes:02d}:"
            f"{secs:02d}."
            f"{centiseconds:02d}"
        )

    def _clean_text(
        self,
        text: str
    ) -> str:

        return (
            str(text)
            .replace("{", "")
            .replace("}", "")
            .replace("\\N", " ")
            .replace("\n", " ")
            .strip()
        )
