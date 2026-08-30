import re
from typing import List, Dict


class SentenceSegmenter:

    def __init__(
        self,
        max_words_per_sentence: int = 14,
        pause_threshold: float = 0.65,
        max_sentence_duration: float = 8.0
    ):

        self.max_words_per_sentence = (
            max_words_per_sentence
        )

        self.pause_threshold = (
            pause_threshold
        )

        self.max_sentence_duration = max_sentence_duration

        self.sentence_pattern = re.compile(
            r"[.!?।॥]+$"
        )

    def segment(
        self,
        words: List[Dict]
    ) -> List[Dict]:

        if not words:
            return []

        sentences = []

        current_words = []

        for index, word in enumerate(
            words
        ):

            current_words.append(
                word
            )

            current_text = (
                word["word"]
            )

            next_word = (

                words[index + 1]

                if index + 1 < len(words)

                else None
            )

            has_punctuation = bool(
                self.sentence_pattern.search(
                    current_text
                )
            )

            has_clause_punctuation = current_text.rstrip().endswith(
                (",", ";", ":")
            )

            too_long = (
                word["end"]
                - current_words[0]["start"]
                >= self.max_sentence_duration
            )

            too_many_words = (
                len(current_words) >= self.max_words_per_sentence
                and (has_punctuation or long_pause or not next_word)
            )

            long_pause = False

            if next_word:

                pause = (
                    next_word["start"]
                    - word["end"]
                )

                long_pause = (
                    pause
                    >= self.pause_threshold
                )

            is_last = (
                index
                == len(words) - 1
            )

            if (
                has_punctuation
                or too_long
                or too_many_words
                or long_pause
                or (
                    has_clause_punctuation
                    and len(current_words) >= 5
                    and long_pause
                )
                or is_last
            ):

                sentence_text = (
                    " ".join(
                        w["word"]
                        for w
                        in current_words
                    )
                )

                sentences.append({

                    "text":
                        sentence_text.strip(),

                    "start":
                        current_words[0][
                            "start"
                        ],

                    "end":
                        current_words[-1][
                            "end"
                        ],

                    "words":
                        current_words
                })

                current_words = []

        return sentences
