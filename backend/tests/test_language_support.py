import json
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from rendering.ass_generator import ASSGenerator
from pipeline.asr_cleanup import validate_word_timestamps
from pipeline.caption_chunker import CaptionChunker
from pipeline.hinglish_converter import HinglishConverter
from pipeline.sentence_segmenter import SentenceSegmenter
from pipeline.timeline_builder import TimelineBuilder
from pipeline.transcriber import Transcriber
from pipeline.model_config import model_for_requested_language
from rendering.word_layout_engine import WordLayoutEngine
from pipeline.worker import CaptionWorker


class LanguageSupportTests(unittest.TestCase):

    def test_model_selection_is_mutually_exclusive(self):
        self.assertEqual(model_for_requested_language("en"), "small")
        self.assertEqual(model_for_requested_language("hi"), "medium")
        self.assertEqual(
            model_for_requested_language("hi", "high"),
            "large-v3"
        )

    def test_transcriber_runs_one_model_and_one_pass(self):
        class FakeInfo:
            language = "hi"
            language_probability = 0.99
            duration = 1.0

        class FakeSegment:
            text = "एक"
            words = []

        transcriber = Transcriber(model_size="medium")
        with tempfile.NamedTemporaryFile() as audio:
            with patch.object(
                transcriber,
                "_load_model"
            ) as load_model:
                def one_pass(audio_path, language, model_name):
                    transcriber._load_model(model_name)
                    return [FakeSegment()], FakeInfo()

                with patch.object(
                transcriber,
                "_transcribe_with_model",
                side_effect=one_pass
                ) as transcribe:
                    transcriber.transcribe(audio.name, language="hi")

        load_model.assert_called_once_with("medium")
        transcribe.assert_called_once()
        self.assertEqual(transcribe.call_args.args[2], "medium")

    def test_hindi_to_natural_hinglish(self):
        converter = HinglishConverter()
        self.assertEqual(
            converter.to_hinglish("मैं अपनी जिंदगी बदलना चाहता हूँ"),
            "main apni zindagi badalna chahta hoon"
        )
        self.assertEqual(
            converter.to_hinglish(
                "Aaj main apni life change karna chahta hoon"
            ),
            "Aaj main apni life change karna chahta hoon"
        )

    def test_conversion_preserves_word_timestamps(self):
        words = [
            {
                "word": "मैं",
                "start": 0.2,
                "end": 0.48,
                "probability": 0.95
            }
        ]
        converted = HinglishConverter().convert_words(words)[0]
        self.assertEqual(converted["word"], "main")
        self.assertEqual(converted["display_word"], "main")
        self.assertEqual(converted["original_word"], "मैं")
        self.assertEqual(converted["start"], 0.2)
        self.assertEqual(converted["end"], 0.48)
        self.assertEqual(converted["probability"], 0.95)

    def test_zero_duration_timestamps(self):
        words = [
            {"word": "तो", "start": 1.0, "end": 1.0},
            {"word": "पानी", "start": 1.4, "end": 1.4},
            {"word": "से", "start": 2.0, "end": 2.2},
        ]
        validated, repaired = validate_word_timestamps(words)
        self.assertEqual(repaired, 2)
        self.assertTrue(all(item["end"] >= item["start"] for item in validated))
        self.assertTrue(all(
            validated[index]["end"] <= validated[index + 1]["start"]
            for index in range(len(validated) - 1)
        ))

    def test_repeated_words_are_preserved(self):
        repeated = [
            {"word": "तु", "start": 0.0, "end": 0.1},
            {"word": "तु", "start": 0.1, "end": 0.2},
            {"word": "तु", "start": 0.2, "end": 0.3},
        ]
        validated, _ = validate_word_timestamps(repeated)
        self.assertEqual(
            [word["word"] for word in validated],
            ["तु", "तु", "तु"]
        )

    def test_hindi_punctuation_segments_sentences(self):
        words = [
            {"source_index": 0, "word": "मैं", "start": 0.0, "end": 0.2},
            {"source_index": 1, "word": "ठीक", "start": 0.2, "end": 0.5},
            {"source_index": 2, "word": "हूँ।", "start": 0.5, "end": 0.8},
            {"source_index": 3, "word": "आप", "start": 0.9, "end": 1.1},
            {"source_index": 4, "word": "कैसे", "start": 1.1, "end": 1.4},
            {"source_index": 5, "word": "हैं?", "start": 1.4, "end": 1.7},
        ]
        sentences = SentenceSegmenter().segment(words)
        self.assertEqual(len(sentences), 2)
        self.assertTrue(sentences[0]["text"].endswith("।"))
        self.assertTrue(sentences[1]["text"].endswith("?"))
        self.assertEqual(
            [
                word["source_index"]
                for sentence in sentences
                for word in sentence["words"]
            ],
            list(range(len(words)))
        )

    def test_hindi_and_hinglish_chunking_keeps_words(self):
        words = [
            {"source_index": 0, "word": "मैं", "start": 0.0, "end": 0.3},
            {"source_index": 1, "word": "अपनी", "start": 0.3, "end": 0.6},
            {"source_index": 2, "word": "जिंदगी", "start": 0.6, "end": 1.0},
            {"source_index": 3, "word": "बदलना", "start": 1.0, "end": 1.4},
            {"source_index": 4, "word": "चाहता", "start": 1.4, "end": 1.8},
            {"source_index": 5, "word": "हूँ।", "start": 1.8, "end": 2.1},
        ]
        sentences = SentenceSegmenter().segment(words)
        captions = CaptionChunker().chunk(sentences)
        self.assertEqual(
            [item["word"] for caption in captions for item in caption["words"]],
            [item["word"] for item in words]
        )
        self.assertEqual(
            [
                item["source_index"]
                for caption in captions
                for item in caption["words"]
            ],
            list(range(len(words)))
        )

        roman = HinglishConverter().convert_words(words)
        self.assertEqual(
            [item["word"] for item in roman],
            ["main", "apni", "zindagi", "badalna", "chahta", "hoon."]
        )

    def test_english_regression_and_mixed_code_switching(self):
        converter = HinglishConverter()
        english = "I want to change my life"
        mixed = "Main kal office jaunga because mujhe important meeting attend karni hai."
        self.assertEqual(converter.to_hinglish_text(english), english)
        self.assertEqual(converter.to_hinglish_text(mixed), mixed)

    def test_one_to_one_hinglish_conversion(self):
        words = [
            {"word": "एक", "start": 2.290, "end": 2.830, "probability": 0.91},
            {"word": "बार", "start": 2.830, "end": 3.010, "probability": 0.91},
            {"word": "की", "start": 3.010, "end": 3.170, "probability": 0.91},
            {"word": "बात", "start": 3.170, "end": 3.450, "probability": 0.91},
            {"word": "है", "start": 3.450, "end": 3.700, "probability": 0.91},
        ]
        converted = HinglishConverter().convert_words(words)
        self.assertEqual(
            [word["word"] for word in converted],
            ["ek", "baar", "ki", "baat", "hai"]
        )
        self.assertEqual(
            [word["original_word"] for word in converted],
            [word["word"] for word in words]
        )
        self.assertEqual(
            [(word["start"], word["end"]) for word in converted],
            [(word["start"], word["end"]) for word in words]
        )

    def test_word_layout_uses_unicode_text_without_overflow(self):
        words = [{"word": "मैं"}, {"word": "जिंदगी"}, {"word": "बदलना"}]
        positioned = WordLayoutEngine().layout(words, {"font_size": 120})
        self.assertGreaterEqual(positioned[0]["x"], 0)
        self.assertLessEqual(
            positioned[-1]["x"] + positioned[-1]["width"],
            1080
        )

    def test_word_count_integrity(self):
        worker = CaptionWorker.__new__(CaptionWorker)
        source = [
            {"source_index": 0, "word": "main"},
            {"source_index": 1, "word": "zindagi"}
        ]
        captions = [{"words": [
            {"source_index": 0, "word": "main"},
            {"source_index": 1, "word": "zindagi"}
        ]}]
        result = worker._caption_integrity(source, captions)
        self.assertEqual(result["source_word_count"], 2)
        self.assertEqual(result["caption_word_count"], 2)
        self.assertEqual(result["missing_words"], [])
        self.assertEqual(result["extra_words"], [])
        self.assertTrue(result["ok"])

    def test_hinglish_keyword_filtering(self):
        words = [
            {"word": "main", "start": 0, "end": 0.2},
            {"word": "zindagi", "start": 0.2, "end": 0.6},
            {"word": "hai", "start": 0.6, "end": 0.8},
            {"word": "growth", "start": 0.8, "end": 1.2},
        ]
        marked = CaptionChunker()._mark_keywords(words)
        self.assertFalse(marked[0]["is_keyword"])
        self.assertTrue(marked[1]["is_keyword"])
        self.assertFalse(marked[2]["is_keyword"])
        self.assertTrue(marked[3]["is_keyword"])

    def test_timeline_and_ass_keep_unicode_text(self):
        words = [
            {
                "word": "मैं",
                "original_word": "मैं",
                "start": 0.0,
                "end": 0.5,
                "probability": 0.99,
                "is_keyword": False
            },
            {
                "word": "ठीक",
                "original_word": "ठीक",
                "start": 0.5,
                "end": 1.0,
                "probability": 0.99,
                "is_keyword": True
            }
        ]
        captions = [{
            "id": "cap_1",
            "text": "मैं ठीक",
            "start": 0.0,
            "end": 1.0,
            "words": words,
            "before_words": [words[0]],
            "focus_word": words[1],
            "after_words": [],
            "caption_language": "hindi"
        }]

        with tempfile.TemporaryDirectory() as directory:
            timeline_path = TimelineBuilder().build(
                video_path="storage/uploads/hindi.mp4",
                captions=captions,
                output_dir=directory,
                template_name="capcut",
                language="hi",
                caption_language="hindi"
            )
            timeline = json.loads(Path(timeline_path).read_text(encoding="utf-8"))
            ass = ASSGenerator()._build_ass(timeline)

        self.assertEqual(timeline["metadata"]["language"], "hi")
        self.assertEqual(
            timeline["metadata"]["caption_language"],
            "hindi"
        )
        self.assertEqual(timeline["captions"][0]["words"][0]["start"], 0.0)
        self.assertIn("मैं", ass)
        self.assertIn("ठीक", ass)
        self.assertIn("Tiro Devanagari Hindi", ass)


if __name__ == "__main__":
    unittest.main()
