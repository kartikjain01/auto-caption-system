import json
import os
from pathlib import Path
from typing import List, Dict

from styles import get_style


POSITION_PRESETS = {
    "top": {
        "position_y": 350,
        "alignment": 8,
        "margin_v": 80,
        "top_position_y": 250,
        "focus_position_y": 370,
        "bottom_position_y": 510,
    },
    "center": {
        "position_y": 960,
        "alignment": 5,
        "margin_v": 0,
        "top_position_y": 860,
        "focus_position_y": 980,
        "bottom_position_y": 1120,
    },
    "bottom": {
        "position_y": 1600,
        "alignment": 2,
        "margin_v": 120,
        "top_position_y": 1400,
        "focus_position_y": 1540,
        "bottom_position_y": 1680,
    },
}


class TimelineBuilder:

    def __init__(self):
        pass

    def _build_cinematic_composition(
        self,
        caption: Dict
    ) -> Dict:

        words = caption.get(
            "words",
            []
        )

        cleaned_words = [

            self._clean_word(
                w["word"]
            )

            for w in words
        ]

        cleaned_words = [

            w for w in cleaned_words
            if w.strip()
        ]

        if len(cleaned_words) == 0:

            return {

                "line1": "",

                "line2": "",

                "script_word": ""
            }

        if len(cleaned_words) == 1:

            return {

                "line1": "",

                "line2": self._style_text(
                    cleaned_words[0],
                    caption
                ),

                "script_word": ""
            }

        if len(cleaned_words) == 2:

            return {

                "line1": self._style_text(
                    cleaned_words[0],
                    caption
                ),

                "line2": "",

                "script_word": self._style_text(
                    cleaned_words[1],
                    caption
                )
            }

        script_word = cleaned_words[
            -1
        ]

        script_word = self._style_text(
            script_word,
            caption
        )

        remaining = cleaned_words[:-1]

        middle = len(remaining) // 2

        line1 = " ".join(
            remaining[:middle]
        )

        line2 = " ".join(
            remaining[middle:]
        )

        line1 = self._style_text(line1, caption)
        line2 = self._style_text(line2, caption)

        return {

            "line1": line1,

            "line2": line2,

            "script_word": script_word
        }

    def build(
        self,
        video_path: str,
        captions: List[Dict],
        output_dir: str = "storage/timeline",
        style: Dict = None,
        template_name: str = "capcut",
        language: str = "unknown",
        caption_language: str = "auto",
        position: str = "bottom",
        font_size: int = 0,
        asr: Dict = None
    ) -> str:

        os.makedirs(
            output_dir,
            exist_ok=True
        )

        video_path = Path(video_path)

        if style is None:

            style = dict(get_style(template_name))

        if font_size > 0:
            style["font_size"] = font_size * 4

        if position in POSITION_PRESETS:
            preset = POSITION_PRESETS[position]
            style["position_y"] = preset["position_y"]
            style["alignment"] = preset["alignment"]
            style["margin_v"] = preset["margin_v"]
            if template_name == "cinematic_multilayer":
                style["top_position_y"] = preset["top_position_y"]
                style["focus_position_y"] = preset["focus_position_y"]
                style["bottom_position_y"] = preset["bottom_position_y"]

        if (
            caption_language == "hindi"
            or (
                caption_language == "auto"
                and language == "hi"
            )
        ):
            style["font_name"] = "Tiro Devanagari Hindi"
            if template_name == "hormozi":
                style["script_font"] = "Tiro Devanagari Hindi"

        processed_captions = []

        for caption in captions:

            if template_name == "hormozi":

                composition = (

                    self._build_cinematic_composition(
                        caption
                    )
                )

                caption[
                    "line1"
                ] = composition[
                    "line1"
                ]

                caption[
                    "line2"
                ] = composition[
                    "line2"
                ]

                caption[
                    "script_word"
                ] = composition[
                    "script_word"
                ]

            processed_captions.append(
                caption
            )

        timeline = {

            "metadata": {

                "version": "1.0",

                "engine": "AI Motion Caption Engine",

                "template_name": template_name,

                "language": language,

                "caption_language": caption_language,

                "asr": asr or {}
            },

            "video": {

                "path": str(video_path),

                "filename": video_path.name,

                "resolution": {

                    "width": 1080,
                    "height": 1920
                },

                "fps": 30
            },

            "style": style,

            "captions": processed_captions
        }

        output_path = (

            Path(output_dir)

            / f"{video_path.stem}_timeline.json"
        )

        with open(
            output_path,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                timeline,
                file,
                indent=2,
                ensure_ascii=False
            )

        return str(output_path)

    def _style_text(self, text: str, caption: Dict) -> str:
        if caption.get("caption_language") in {
            "hindi",
            "hinglish"
        }:
            return text
        return text.title()

    def load(
        self,
        timeline_path: str
    ) -> Dict:

        with open(
            timeline_path,
            "r",
            encoding="utf-8"
        ) as file:

            return json.load(file)

    def _clean_word(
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
