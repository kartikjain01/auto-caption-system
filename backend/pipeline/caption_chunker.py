from typing import List, Dict


class CaptionChunker:

    def __init__(
        self,
        max_words_per_caption: int = 6,
        min_words_per_caption: int = 2,
        max_caption_duration: float = 3.0,
        min_caption_duration: float = 0.7,
        pause_split_threshold: float = 0.45,
        keyword_stop_words=None
    ):

        self.max_words_per_caption = (
            max_words_per_caption
        )

        self.min_words_per_caption = (
            min_words_per_caption
        )

        self.max_caption_duration = (
            max_caption_duration
        )

        self.min_caption_duration = min_caption_duration
        self.pause_split_threshold = pause_split_threshold
        self.keyword_stop_words = set(keyword_stop_words or [])

        self.english_stop_words = {
            "i", "you", "we", "they", "he", "she", "it", "is", "am",
            "are", "was", "were", "be", "been", "a", "an", "the", "to",
            "of", "in", "on", "for", "and", "or", "but", "so", "this",
            "that", "with", "my", "your", "our", "their", "me", "him", "her"
        }
        self.hindi_stop_words = {
            "मैं", "तुम", "आप", "हम", "वह", "यह", "है", "हूँ", "हो",
            "था", "थे", "थी", "की", "के", "को", "से", "में", "पर", "और",
            "या", "लेकिन", "नहीं", "क्या"
        }
        self.hinglish_stop_words = {
            "main", "mai", "tum", "aap", "hum", "woh", "yeh", "hai", "hain",
            "hoon", "ho", "tha", "the", "thi", "ki", "ke", "ko", "se",
            "mein", "par", "aur", "ya", "lekin", "nahi", "kya"
        }
        self.stop_words = (
            self.english_stop_words
            | self.hindi_stop_words
            | self.hinglish_stop_words
            | self.keyword_stop_words
        )

        self.natural_break_words = {
            "and", "but", "so", "because", "then", "when",
            "while", "after", "before",
            "aur", "lekin", "kyunki", "isliye", "phir",
            "jab", "tab", "agar", "toh", "magar"
        }

    def chunk(
        self,
        sentences: List[Dict]
    ) -> List[Dict]:

        captions = []

        caption_id = 1

        for sentence in sentences:

            words = sentence["words"]

            current = []

            for index, word in enumerate(
                words
            ):

                current.append(
                    word
                )

                next_word = (

                    words[index + 1]

                    if index + 1 < len(words)

                    else None
                )

                should_split = (
                    self._should_split(

                        current=current,

                        current_word=word,

                        next_word=next_word,

                        is_last=(
                            index
                            == len(words) - 1
                        )
                    )
                )

                if should_split:

                    caption = (
                        self._create_caption(

                            caption_id=caption_id,

                            words=current
                        )
                    )

                    captions.append(
                        caption
                    )

                    caption_id += 1

                    current = []

        return captions

    def _should_split(
        self,
        current: List[Dict],
        current_word: Dict,
        next_word: Dict,
        is_last: bool
    ) -> bool:

        if is_last:
            return True

        if next_word:
            pause = (
                next_word["start"]
                - current_word["end"]
            )
            if (
                pause
                >= self.pause_split_threshold
            ):
                return True

        if len(current) < self.min_words_per_caption:
            return False

        duration = current[-1]["end"] - current[0]["start"]

        if duration >= self.max_caption_duration:
            return True

        if len(current) >= self.max_words_per_caption:
            return True

        current_text = (
            current_word["word"]
            .lower()
            .strip(".,!?।॥")
        )

        next_text = ""

        if next_word:

            next_text = (
                next_word["word"]
                .lower()
                .strip(".,!?।॥")
            )

        if (
            next_text
            in self.natural_break_words
            and len(current) >= 3
        ):
            return True

        if current_text.endswith(
            (
                ".",
                "!",
                "?",
                "।",
                "॥"
            )
        ):
            return True

        return False

    def _create_caption(
        self,
        caption_id: int,
        words: List[Dict]
    ) -> Dict:

        start = words[0]["start"]

        end = words[-1]["end"]

        marked_words = (
            self._mark_keywords(
                words
            )
        )

        focus_word = None

        for word in marked_words:

            if word["is_keyword"]:

                focus_word = word

                break

        if focus_word is None:

            focus_word = (
                marked_words[
                    len(marked_words) // 2
                ]
            )

        focus_index = (
            marked_words.index(
                focus_word
            )
        )

        before_words = (
            marked_words[
                :focus_index
            ]
        )

        after_words = (
            marked_words[
                focus_index + 1:
            ]
        )

        return {

            "id":
                f"cap_{caption_id}",

            "text":
                self._format_caption_text(
                    words
                ),

            "start":
                round(start, 3),

            "end":
                round(end, 3),

            "words":
                marked_words,

            "before_words":
                before_words,

            "focus_word":
                focus_word,

            "after_words":
                after_words,

            "layout_type":
                "single_focus",

            "focus_style":
                "big_keyword",

            "small_style":
                "small_context"
        }

    def _format_caption_text(
        self,
        words: List[Dict]
    ) -> str:

        raw_words = [
            w["word"]
            for w in words
        ]

        if len(raw_words) <= 3:

            return " ".join(
                raw_words
            )

        best_split = (
            self._find_best_line_break(
                raw_words
            )
        )

        line_1 = " ".join(
            raw_words[
                :best_split
            ]
        )

        line_2 = " ".join(
            raw_words[
                best_split:
            ]
        )

        return (
            f"{line_1}\\N{line_2}"
        )

    def _find_best_line_break(
        self,
        words: List[str]
    ) -> int:

        ideal = (
            len(words) // 2
        )

        avoid_start_words = {
            "and", "or", "but", "so", "because", "to",
            "of", "in", "on", "for", "with",
            "aur", "lekin", "kyunki", "isliye", "toh",
            "phir", "jab", "agar"
        }

        candidates = [

            ideal,
            ideal + 1,
            ideal - 1
        ]

        for index in candidates:

            if (
                1
                <= index
                < len(words)
            ):

                next_word = (
                    words[index]
                    .lower()
                    .strip(
                        ".,!?।॥"
                    )
                )

                if (
                    next_word
                    not in avoid_start_words
                ):

                    return index

        return ideal

    def _mark_keywords(
        self,
        words: List[Dict]
    ) -> List[Dict]:

        marked_words = []

        for word in words:

            word_copy = dict(
                word
            )

            clean = (
                word_copy["word"]
                .lower()
                .strip(
                    ".,!?।॥"
                )
            )

            is_keyword = (

                len(clean) >= 4

                and clean
                not in self.stop_words
            )

            word_copy[
                "is_keyword"
            ] = is_keyword

            marked_words.append(
                word_copy
            )

        return marked_words
