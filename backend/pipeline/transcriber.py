import time
from pathlib import Path
from faster_whisper import WhisperModel

from pipeline.asr_cleanup import validate_word_timestamps
from pipeline.model_config import model_for_requested_language


QUALITY_PRESETS = {
    "fast": {"model": "tiny", "beam_size": 3, "best_of": 3},
    "balanced": {"model": "small", "beam_size": 5, "best_of": 5},
    "quality": {"model": "medium", "beam_size": 5, "best_of": 5}
}


class Transcriber:

    def __init__(
        self,
        model_size: str = None,
        device: str = "cpu",
        compute_type: str = "int8",
        language: str = None,
        beam_size: int = 5,
        best_of: int = 5,
        temperature=0,
        vad_filter: bool = True,
        vad_parameters: dict = None,
        condition_on_previous_text: bool = False,
        hindi_accuracy_mode: str = "balanced"
    ):
        self.language = language
        self.beam_size = beam_size
        self.best_of = best_of
        self.temperature = temperature
        self.vad_filter = vad_filter
        self.vad_parameters = vad_parameters or {
            "min_silence_duration_ms": 500
        }
        self.condition_on_previous_text = condition_on_previous_text
        self.device = device
        self.compute_type = compute_type
        self.hindi_accuracy_mode = hindi_accuracy_mode
        self.configured_model_size = model_size
        self.model = None
        self.loaded_model_size = None
        self.last_model_load_seconds = 0.0

        if model_size:
            self._load_model(model_size)

    def _load_model(self, model_size):
        if self.model is not None:
            if self.loaded_model_size == model_size:
                return
            raise RuntimeError(
                "A Transcriber cannot switch ASR models during one video. "
                f"Already loaded '{self.loaded_model_size}', requested '{model_size}'."
            )
        if model_size not in {"tiny", "small", "medium", "large-v3"}:
            raise ValueError(
                f"Unsupported Whisper model {model_size!r}; expected "
                "tiny, small, medium, or large-v3"
            )
        print(f"Loading Whisper model: {model_size}")
        started = time.perf_counter()
        try:
            self.model = WhisperModel(
                model_size,
                device=self.device,
                compute_type=self.compute_type
            )
        except Exception as error:
            raise RuntimeError(
                f"Whisper model '{model_size}' is unavailable. "
                "Download it or choose an available configured model."
            ) from error
        self.loaded_model_size = model_size
        self.last_model_load_seconds = time.perf_counter() - started

    def _transcribe_with_model(self, audio_path, language, model_size):
        self._load_model(model_size)
        return self.model.transcribe(
            str(audio_path),
            task="transcribe",
            language=language,
            word_timestamps=True,
            vad_filter=self.vad_filter,
            vad_parameters=self.vad_parameters,
            beam_size=self.beam_size,
            best_of=self.best_of,
            temperature=self.temperature,
            condition_on_previous_text=self.condition_on_previous_text,
            compression_ratio_threshold=2.4,
            log_prob_threshold=-1.0,
            no_speech_threshold=0.6
        )

    def transcribe(self, audio_path: str, language: str = None) -> dict:

        audio_path = Path(audio_path)

        if not audio_path.exists():
            raise FileNotFoundError(
                f"Audio not found: {audio_path}"
            )

        requested_language = self.language if language is None else language
        started = time.perf_counter()
        selected_model = (
            self.configured_model_size
            or model_for_requested_language(
                requested_language,
                self.hindi_accuracy_mode
            )
        )
        segments, info = self._transcribe_with_model(
            audio_path, requested_language, selected_model
        )
        detected_language = info.language
        transcription_seconds = time.perf_counter() - started

        words = []

        full_text_parts = []

        for segment in segments:

            segment_text = segment.text.strip()

            if segment_text:
                full_text_parts.append(
                    segment_text
                )

            if not segment.words:
                continue

            for word in segment.words:

                raw_word = word.word.strip()

                if not raw_word:
                    continue

                words.append({

                    "word": raw_word,

                    "start": round(
                        float(word.start),
                        3
                    ),

                    "end": round(
                        float(word.end),
                        3
                    ),

                    "probability": round(
                        float(word.probability),
                        3
                    )
                })

        raw_words = [dict(word) for word in words]
        for index, word in enumerate(raw_words):
            word["source_index"] = index

        validated_words, repaired_count = validate_word_timestamps(raw_words)

        print("Timestamp validation:")
        print(
            f"{len(raw_words)} words, "
            f"{sum(word['end'] == word['start'] for word in raw_words)} "
            f"zero-duration timestamps, {repaired_count} repaired"
        )
        print(
            "ASR cleanup: disabled; raw Whisper word sequence preserved"
        )

        print("First 20 original Whisper words:")
        for item in raw_words[:20]:
            print(
                f"{item['word']}"
                f" [{item['start']:.3f}-{item['end']:.3f}]"
            )

        return {

            "language": detected_language,

            "language_probability": round(
                float(info.language_probability),
                3
            ),

            "duration": round(
                float(info.duration),
                3
            ),

            "raw_text": " ".join(
                full_text_parts
            ).strip(),

            "text": " ".join(
                full_text_parts
            ).strip(),

            "raw_words": raw_words,

            "words": validated_words,

            "timestamp_repairs": repaired_count,
            "asr_model": selected_model,
            "model_load_seconds": round(self.last_model_load_seconds, 3),
            "transcription_seconds": round(transcription_seconds, 3)
        }
