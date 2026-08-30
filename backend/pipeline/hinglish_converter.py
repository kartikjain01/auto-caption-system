import logging
import re

from indic_transliteration import sanscript
from indic_transliteration.sanscript import transliterate


LOGGER = logging.getLogger(__name__)


class HinglishConverter:
    """Convert Devanagari display text to normalized Roman Hindi.

    This is transliteration, not translation. Roman tokens are preserved so
    code-switched English words such as `office` and `meeting` remain intact.
    """

    COMMON_NORMALIZATIONS = {
        "maim": "main",
        "mai": "main",
        "mujhe": "mujhe",
        "tumhe": "tumhe",
        "tumhem": "tumhe",
        "apa": "aap",
        "apane": "apne",
        "apani": "apni",
        "ham": "hum",
        "eka": "ek",
        "bara": "baar",
        "bar": "baar",
        "bata": "baat",
        "bat": "baat",
        "jivana": "jeevan",
        "jivan": "jeevan",
        "mem": "mein",
        "men": "mein",
        "nahim": "nahi",
        "nahin": "nahi",
        "kyom": "kyu",
        "kyum": "kyu",
        "jimgadagi": "zindagi",
        "jimdagi": "zindagi",
        "jindagi": "zindagi",
        "samaya": "samay",
        "taima": "time",
        "khatama": "khatam",
        "kh tama": "khatam",
        "arama": "aram",
        "u.da": "uda",
        "ud.a": "uda",
        "karana": "karna",
        "badalana": "badalna",
        "chahata": "chahta",
        "chahati": "chahti",
        "chahate": "chahte",
        "hu.m": "hoon",
        "hu.n": "hoon",
        "hun": "hoon",
        "haim": "hain",
        "gaye": "gaye",
        "gaya": "gaya",
        "gayi": "gayi",
        "bahuta": "bahut",
        "aja": "aaj",
        "khusha": "khush",
        "lekina": "lekin",
    }

    KEEP_FINAL_A = {
        "aaya", "gaya", "gayi", "gaye", "kya", "pata",
        "kaisa", "kaise", "mera", "tera", "hamara", "tumhara",
        "karna", "karta", "karti", "karte", "badalna", "chahta",
        "chahti", "chahte", "hoon", "hai", "hain", "tha", "the", "thi"
    }

    COMMON_HINDI_WORDS = {
        "ज़रूरी": "zaroori",
        "कामों": "kaamon",
        "हमेशा": "hamesha",
        "तालता": "taalata",
        "रहता": "rehta",
        "ज़िंदगी": "zindagi",
        "चाहिये": "chahiye",
        "क्योंकि": "kyunki",
        "सिर्फ": "sirf",
        "समय": "samay",
        "कीमती": "keemti",
        "संपत्ति": "sampatti",
        "बेकार": "bekaar",
        "पछतावा": "pachtawa",
        "उपयोग": "upyog",
    }

    def __init__(self, enabled=True):
        self.enabled = enabled

    def convert_words(self, words):
        converted_words = []
        for source in words:
            item = dict(source)
            original = str(item.get("original_word", item.get("word", "")))
            display = self.to_hinglish_word(item.get("word", ""))
            item["original_word"] = original
            item["original_text"] = original
            item["display_word"] = display
            item["word"] = display
            converted_words.append(item)

        print("Hindi -> Hinglish conversion:")
        for item in converted_words[:20]:
            print(f"{item['original_word']} -> {item['display_word']}")
        return converted_words

    def to_hinglish_word(self, text):
        if not text or not self.enabled:
            return text
        if not self._contains_devanagari(text):
            return self._normalize_roman(text)

        direct_match = re.match(r"^(\W*)(.*?)(\W*)$", text, re.UNICODE)
        if direct_match:
            prefix, core, suffix = direct_match.groups()
            normalized = self.COMMON_HINDI_WORDS.get(core)
            if normalized:
                return prefix + normalized + suffix

        try:
            phonetic = transliterate(
                text,
                sanscript.DEVANAGARI,
                sanscript.ITRANS
            )
            phonetic = phonetic.replace("|", ".")
            return self._normalize_phonetic(phonetic)
        except (TypeError, ValueError) as error:
            LOGGER.warning("Hindi transliteration failed for %r: %s", text, error)
            raise

    def to_hinglish_text(self, text):
        if not text or not self.enabled:
            return text
        return re.sub(
            r"[^\s]+",
            lambda match: self.to_hinglish_word(match.group(0)),
            text
        )

    def to_hinglish(self, text):
        return self.to_hinglish_text(text)

    def _normalize_phonetic(self, text):
        normalized_tokens = []
        for token in text.split():
            match = re.match(r"^(\W*)(.*?)(\W*)$", token, re.UNICODE)
            if not match:
                normalized_tokens.append(token)
                continue
            prefix, core, suffix = match.groups()
            core = core.lower()
            core = core.replace(".", "")
            core = re.sub(r"m$", "n", core) if core.endswith("m") else core
            normalized = self.COMMON_NORMALIZATIONS.get(core, core)
            core = self._normalize_phonetic_endings(normalized)
            normalized_tokens.append(prefix + core + suffix)
        return self._normalize_roman(" ".join(normalized_tokens))

    def _normalize_phonetic_endings(self, word):
        if word in self.KEEP_FINAL_A:
            return word
        if len(word) > 3 and word.endswith("a"):
            return word[:-1]
        return word

    @staticmethod
    def _contains_devanagari(text):
        return bool(re.search(r"[ऀ-ॿ]", text))

    @staticmethod
    def _normalize_roman(text):
        return re.sub(r"\s+", " ", str(text).strip())
