import math


def validate_word_timestamps(words, minimum_duration=0.02):
    """Repair local timing defects without changing word order."""
    validated = []
    repaired = 0
    previous_end = 0.0

    for index, source_word in enumerate(words):
        word = dict(source_word)
        start = _finite_float(word.get("start"))
        end = _finite_float(word.get("end"))

        if start is None:
            start = previous_end
            repaired += 1

        if end is None:
            end = _next_valid_start(words, index, start)
            if end is None or end < start:
                end = start + minimum_duration
            repaired += 1

        if start < 0:
            start = 0.0
            repaired += 1

        if start < previous_end:
            start = previous_end
            repaired += 1

        next_start = None
        if index + 1 < len(words):
            next_start = _finite_float(words[index + 1].get("start"))
            if next_start is not None:
                next_start = max(start, next_start)

        if end < start:
            end = start
            repaired += 1

        if end == start:
            duration = _estimate_duration(
                start=start,
                next_start=next_start,
                previous_word=validated[-1] if validated else None,
                minimum_duration=minimum_duration
            )
            end = start + duration
            if next_start is not None:
                end = min(end, next_start)
            if end <= start:
                end = start + minimum_duration
            repaired += 1

        if next_start is not None and end > next_start:
            end = next_start
            if end < start:
                end = start + minimum_duration
            repaired += 1

        word["start"] = round(start, 3)
        word["end"] = round(end, 3)
        validated.append(word)
        previous_end = end

    return validated, repaired


def _next_valid_start(words, index, fallback):
    for candidate in words[index + 1:]:
        value = _finite_float(candidate.get("start"))
        if value is not None:
            return max(fallback, value)
    return None


def _finite_float(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _estimate_duration(start, next_start, previous_word, minimum_duration):
    if next_start is not None and next_start > start:
        return max(minimum_duration, min(0.12, (next_start - start) * 0.35))
    if previous_word is not None:
        previous_duration = previous_word["end"] - previous_word["start"]
        return max(minimum_duration, min(0.12, previous_duration))
    return minimum_duration
