import subprocess
from typing import List, Dict

try:
    from PIL import ImageFont
except ImportError:
    ImageFont = None


class WordLayoutEngine:

    def __init__(
        self,
        screen_width: int = 1080,
        screen_height: int = 1920
    ):

        self.screen_width = (
            screen_width
        )

        self.screen_height = (
            screen_height
        )

    def layout(
        self,
        words: List[Dict],
        style: Dict
    ) -> List[Dict]:

        if not words:
            return []

        font_size = style.get(
            "font_size",
            80
        )

        font_name = style.get(
            "font_name",
            "sans-serif"
        )

        word_spacing = style.get(
            "word_spacing",
            25
        )

        position_y = style.get(
            "position_y",
            1500
        )

        word_widths = []

        for word in words:

            width = (
                self._estimate_word_width(
                    word["word"],
                    font_size,
                    font_name
                )
            )

            word_widths.append(
                width
            )

        total_width = (
            sum(word_widths)
            +
            word_spacing
            * max(
                0,
                len(words) - 1
            )
        )

        available_width = (
            self.screen_width
            - 120
        )

        scale = 1.0

        if total_width > available_width:

            scale = (
                available_width
                / total_width
            )

        final_widths = [

            int(width * scale)

            for width
            in word_widths
        ]

        final_spacing = int(
            word_spacing
            * scale
        )

        final_total_width = (
            sum(final_widths)
            +
            final_spacing
            * max(
                0,
                len(words) - 1
            )
        )

        start_x = (
            self.screen_width
            - final_total_width
        ) // 2

        positioned_words = []

        current_x = start_x

        for index, word in enumerate(
            words
        ):

            width = (
                final_widths[index]
            )

            positioned_words.append({

                **word,

                "x":
                    current_x,

                "y":
                    position_y,

                "width":
                    width,

                "height":
                    int(
                        font_size
                        * scale
                    )
            })

            current_x += (
                width
                + final_spacing
            )

        return positioned_words

    def _estimate_word_width(
        self,
        word: str,
        font_size: int,
        font_name: str = "sans-serif"
    ) -> int:

        if not word:
            return 0

        measured = self._measure_with_font(
            word,
            font_size,
            font_name
        )
        if measured is not None:
            return max(measured, int(font_size * 0.35))

        if any("ऀ" <= char <= "ॿ" for char in word):
            average_char_width = font_size * 0.62
        else:
            average_char_width = font_size * 0.50

        width = int(
            len(word)
            * average_char_width
        )

        return max(
            width,
            int(font_size * 0.35)
        )

    def _measure_with_font(
        self,
        word: str,
        font_size: int,
        font_name: str
    ):
        if ImageFont is None:
            return None

        try:
            result = subprocess.run(
                ["fc-match", "-f", "%{file}", font_name],
                capture_output=True,
                text=True,
                check=True
            )
            font_path = result.stdout.strip()
            if not font_path:
                return None
            font = ImageFont.truetype(font_path, font_size)
            left, _, right, _ = font.getbbox(word)
            return int(right - left)
        except (OSError, subprocess.SubprocessError, ValueError):
            return None
