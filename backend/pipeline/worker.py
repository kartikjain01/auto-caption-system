import os
import json
import traceback
import time
from datetime import datetime
from pathlib import Path

from pipeline.audio_extractor import AudioExtractor
from pipeline.transcriber import Transcriber, QUALITY_PRESETS
from pipeline.sentence_segmenter import SentenceSegmenter
from pipeline.caption_chunker import CaptionChunker
from pipeline.timeline_builder import TimelineBuilder
from rendering.ass_generator import ASSGenerator
from rendering.video_exporter import VideoExporter
from pipeline.hinglish_converter import HinglishConverter


class CaptionWorker:

    def __init__(
        self,
        whisper_model_size=None,
        device="cpu",
        compute_type="int8",
        caption_language="auto",
        quality=None,
        hindi_accuracy_mode="balanced"
    ):

        self.audio_extractor = AudioExtractor()

        if quality is not None:
            if quality not in QUALITY_PRESETS:
                raise ValueError(
                    "quality must be fast, balanced, or quality"
                )
            preset = QUALITY_PRESETS[quality]
            whisper_model_size = preset["model"]
            transcription_options = {
                key: value
                for key, value in preset.items()
                if key != "model"
            }
        else:
            transcription_options = {}

        self.transcriber = Transcriber(
            model_size=whisper_model_size,
            device=device,
            compute_type=compute_type,
            language=None,
            hindi_accuracy_mode=hindi_accuracy_mode,
            **transcription_options
        )

        self.hinglish_converter = HinglishConverter(
            enabled=True
        )

        self.segmenter = SentenceSegmenter()

        self.chunker = CaptionChunker()

        self.timeline_builder = TimelineBuilder()

        self.ass_generator = ASSGenerator()

        self.video_exporter = VideoExporter()

        self.selected_template = "capcut"
        self.caption_language = caption_language

    def process(self, video_path, caption_language=None, position="bottom", rotation=0, font_size=0):

        start_time = datetime.now()

        try:

            video_path = Path(video_path)

            if not video_path.exists():

                raise FileNotFoundError(
                    f"Video file not found: {video_path}"
                )

            print()
            print("==============================")
            print("AI CAPTION PIPELINE STARTED")
            print("==============================")
            print()

            # 1. AUDIO
            print("[1/7] Extracting audio...")

            audio_path = self.audio_extractor.extract(
                str(video_path)
            )

            print(f"Audio saved: {audio_path}")
            print()

            # 2. WHISPER
            print("[2/7] Running speech recognition...")

            output_language = (
                caption_language
                if caption_language is not None
                else self.caption_language
            )

            if output_language not in {
                "auto",
                "english",
                "hindi",
                "hinglish"
            }:
                raise ValueError(
                    "caption_language must be auto, english, hindi, "
                    "or hinglish"
                )

            whisper_language = {
                "english": "en",
                "hindi": "hi",
                "hinglish": "hi",
                "auto": None
            }[output_language]

            transcription = self.transcriber.transcribe(
                audio_path,
                language=whisper_language
            )

            detected_language = (
                transcription.get(
                    "language",
                    "unknown"
                )
            )

            language_probability = (
                transcription.get(
                    "language_probability",
                    0
                )
            )

            print(f"Detected language: {detected_language}")
            print(f"Language probability: {language_probability}")
            print(f"Selected ASR model: {transcription.get('asr_model')}")
            print(f"Model load time: {transcription.get('model_load_seconds')}s")
            print(f"Transcription time: {transcription.get('transcription_seconds')}s")
            print()

            # 2.5 LANGUAGE PROCESSING
            print("[2.5/7] Processing language...")
            language_processing_started = time.perf_counter()

            original_words = transcription.get("words", [])
            raw_words = transcription.get("raw_words", original_words)

            print("TRANSCRIPTION DEBUG")
            print(f"Raw Whisper text: {transcription.get('raw_text', transcription.get('text', ''))}")
            print(f"Raw words: {len(raw_words)}")
            print(f"Validated words: {len(original_words)}")
            print("Repeated-word cleanup: disabled")

            if not original_words:
                raise RuntimeError("Whisper returned 0 words.")

            if (
                detected_language == "hi"
                and output_language == "hinglish"
            ):
                print("Hindi detected.")
                print("Converting Hindi → Hinglish...")

                converted_words = (
                    self.hinglish_converter
                    .convert_words(
                        original_words
                    )
                )

            else:
                print(
                    f"Keeping detected language '{detected_language}' "
                    "without translation."
                )

                converted_words = []

                for word in original_words:
                    copy = dict(word)
                    copy["original_word"] = word["word"]
                    copy["display_word"] = word["word"]
                    converted_words.append(copy)

            for index, word in enumerate(converted_words):
                word.setdefault("source_index", index)

            print()
            print("FIRST 30 WORDS:")

            for index, word in enumerate(converted_words[:30]):
                print(
                    f"{index}: {word.get('word', '')} "
                    f"[{word.get('start', 0):.3f}-"
                    f"{word.get('end', 0):.3f}]"
                    + (
                        f" original={word.get('original_word', '')}"
                        if output_language == "hinglish"
                        else ""
                    )
                )

            print()

            if not converted_words:
                raise RuntimeError("Whisper returned 0 words.")

            transcription["words"] = converted_words
            transcription["caption_language"] = output_language

            print(f"Display mode: {output_language}")
            print(
                "Language processing time: "
                f"{time.perf_counter() - language_processing_started:.3f}s"
            )
            print()

            # 3. SENTENCE SEGMENTATION
            print("[3/7] Segmenting sentences...")
            sentence_started = time.perf_counter()

            sentences = self.segmenter.segment(
                transcription["words"]
            )

            sentence_integrity = self._index_integrity(
                transcription["words"],
                [
                    word
                    for sentence in sentences
                    for word in sentence["words"]
                ]
            )

            self._print_integrity(
                "SENTENCE INTEGRITY",
                sentence_integrity,
                "Sentences"
            )

            if not sentence_integrity["ok"]:
                raise RuntimeError(
                    "SENTENCE INTEGRITY ERROR: "
                    f"{sentence_integrity}"
                )

            print(f"Generated sentences: {len(sentences)}")
            print(f"Sentence segmentation time: {time.perf_counter() - sentence_started:.3f}s")
            print()

            # 4. CAPTION CHUNKS
            print("[4/7] Creating caption chunks...")
            chunk_started = time.perf_counter()

            captions = self.chunker.chunk(sentences)

            for caption in captions:
                caption["caption_language"] = output_language

            integrity = self._caption_integrity(
                transcription["words"],
                captions
            )

            self._print_integrity(
                "CAPTION INTEGRITY",
                integrity,
                "Captions"
            )

            if not integrity["ok"]:
                raise RuntimeError(
                    "Caption word integrity failed: "
                    f"{integrity}"
                )

            print(f"Generated captions: {len(captions)}")
            print(f"Caption chunking time: {time.perf_counter() - chunk_started:.3f}s")
            print()

            if not captions:
                raise RuntimeError(
                    "Caption chunker generated zero captions."
                )

            # 5. TIMELINE
            print("[5/7] Building timeline JSON...")

            timeline_path = (
                self.timeline_builder.build(
                    video_path=str(video_path),
                    captions=captions,
                    template_name=self.selected_template,
                    language=detected_language,
                    caption_language=output_language,
                    position=position,
                    font_size=font_size,
                    asr={
                        "model": transcription.get("asr_model"),
                        "detected_language": detected_language,
                        "language_probability": language_probability
                    }
                )
            )

            print(f"Timeline saved: {timeline_path}")
            print()

            # 6. ASS
            print("[6/7] Generating ASS subtitles...")

            ass_path = (
                self.ass_generator.generate(
                    timeline_path
                )
            )

            print(f"ASS subtitles saved: {ass_path}")

            sample_text = captions[0]["text"].replace("\\N", " ")
            with open(ass_path, "r", encoding="utf-8") as ass_file:
                ass_text = ass_file.read()

            print("ASS sample caption:")
            print(sample_text)
            rendered_words = [
                str(word["word"])
                .replace("{", "")
                .replace("}", "")
                .replace("\\N", " ")
                for word in captions[0]["words"]
            ]
            ass_text_lower = ass_text.lower()
            if any(
                word and word.lower() not in ass_text_lower
                for word in rendered_words
            ):
                raise RuntimeError(
                    "Generated ASS does not contain all rendered caption words."
                )

            print()

            # 7. EXPORT
            print("[7/7] Exporting final video...")
            rendering_started = time.perf_counter()

            final_video_path = (
                self.video_exporter.export(
                    video_path=str(video_path),
                    ass_path=ass_path,
                    rotation=rotation
                )
            )

            print(f"Final video saved: {final_video_path}")
            print(f"Rendering time: {time.perf_counter() - rendering_started:.3f}s")
            print()

            # RESULT
            processing_time = (
                datetime.now()
                - start_time
            ).total_seconds()

            result = {

                "success": True,

                "video_path": str(video_path),

                "audio_path": audio_path,

                "timeline_path": timeline_path,

                "ass_path": ass_path,

                "final_video_path": final_video_path,

                "language": detected_language,

                "language_probability": language_probability,

                "caption_language": output_language,

                "asr": {
                    "model": transcription.get("asr_model"),
                    "detected_language": detected_language,
                    "language_probability": language_probability
                },

                "raw_word_count": len(raw_words),

                "validated_word_count": len(original_words),

                "repeated_word_cleanup": "disabled",

                "duration": transcription.get("duration"),

                "total_words": len(transcription["words"]),

                "total_sentences": len(sentences),

                "total_captions": len(captions),

                "processing_time_seconds": round(processing_time, 2),

                "created_at": datetime.now().isoformat()
            }

            self._save_metadata(
                video_path.stem,
                result
            )

            print("==============================")
            print("PIPELINE COMPLETED SUCCESSFULLY")
            print("==============================")
            print()

            return result

        except Exception as error:

            traceback.print_exc()

            return {

                "success": False,

                "error": str(error),

                "traceback": traceback.format_exc()
            }

    def _caption_integrity(self, source_words, captions):
        caption_words = [
            word
            for caption in captions
            for word in caption.get("words", [])
        ]
        return self._index_integrity(source_words, caption_words)

    @staticmethod
    def _index_integrity(source_words, output_words):
        source_indexes = [
            word.get("source_index")
            for word in source_words
        ]
        output_indexes = [
            word.get("source_index")
            for word in output_words
        ]
        source_set = set(source_indexes)
        output_set = set(output_indexes)
        duplicates = sorted({
            index
            for index in output_indexes
            if output_indexes.count(index) > 1
        })

        return {
            "original_count": len(source_indexes),
            "output_count": len(output_indexes),
            "source_word_count": len(source_indexes),
            "caption_word_count": len(output_indexes),
            "missing_indexes": sorted(source_set - output_set),
            "duplicate_indexes": duplicates,
            "extra_indexes": sorted(output_set - source_set),
            "missing_words": sorted(source_set - output_set),
            "extra_words": sorted(output_set - source_set),
            "ok": (
                len(source_indexes) == len(output_indexes)
                and source_indexes == output_indexes
                and len(output_indexes) == len(set(output_indexes))
            )
        }

    @staticmethod
    def _print_integrity(label, integrity, output_label):
        print("==============================")
        print(label)
        print("==============================")
        print(f"Original words: {integrity['original_count']}")
        print(f"Words assigned to {output_label.lower()}: {integrity['output_count']}")
        print(f"Missing word indexes: {integrity['missing_indexes']}")
        print(f"Duplicate word indexes: {integrity['duplicate_indexes']}")
        print(f"Extra word indexes: {integrity['extra_indexes']}")
        print("==============================")

    def _save_metadata(
        self,
        video_name,
        metadata
    ):

        metadata_dir = Path(
            "storage/metadata"
        )

        metadata_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        metadata_path = (
            metadata_dir
            / f"{video_name}_metadata.json"
        )

        with open(
            metadata_path,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                metadata,
                file,
                indent=2,
                ensure_ascii=False
            )


if __name__ == "__main__":

    templates = {

        "1": "capcut",

        "2": "hormozi",

        "3": "minimal",

        "4": "podcast",

        "5": "cinematic_multilayer",

        "6": "glass"
    }

    print()
    print("==============================")
    print("AI CAPTION TEMPLATE SELECTOR")
    print("==============================")
    print()

    print("1. CapCut Style")
    print("2. Hormozi Style")
    print("3. Minimal Style")
    print("4. Podcast Style")
    print("5. Cinematic Multilayer Style")
    print("6. Glass Style")
    print()

    choice = input(
        "Enter template number: "
    ).strip()

    selected_template = templates.get(
        choice,
        "capcut"
    )

    print()
    print(
        f"Selected Template: "
        f"{selected_template}"
    )

    video_name = input(
        "Enter video name: "
    ).strip()

    video_path = (
        f"storage/uploads/{video_name}"
    )

    worker = CaptionWorker(
        whisper_model_size="small",
        device="cpu",
        compute_type="int8"
    )

    worker.selected_template = (
        selected_template
    )

    result = worker.process(
        video_path
    )

    print()
    print("FINAL RESULT:")
    print()

    print(
        json.dumps(
            result,
            indent=2,
            ensure_ascii=False
        )
    )
