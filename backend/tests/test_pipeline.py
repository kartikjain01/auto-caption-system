import json

from pipeline.worker import CaptionWorker


templates = {
    "1": "capcut",
    "2": "hormozi",
    "3": "minimal",
    "4": "podcast",
    "5": "cinematic_multilayer"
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
print()

choice = input(
    "Enter template number: "
).strip()

selected_template = templates.get(
    choice,
    "capcut"
)

print(
    f"\nSelected Template: "
    f"{selected_template}\n"
)

caption_language = input(
    "Caption language (auto/english/hindi/hinglish): "
).strip().lower() or "auto"

hindi_accuracy_mode = "balanced"
if caption_language in {"auto", "hindi", "hinglish"}:
    print()
    print("Hindi ASR model:")
    print("1. Medium (balanced)")
    print("2. Large-v3 (high accuracy)")
    accuracy_choice = input("Enter model number (default 1): ").strip()
    hindi_accuracy_mode = "high" if accuracy_choice == "2" else "balanced"


video_name = input(
    "Enter video name (Example: input.mp4): "
).strip()

video_path = (
    f"storage/uploads/{video_name}"
)


worker = CaptionWorker(

    device="cpu",

    compute_type="int8",

    caption_language=caption_language,
    hindi_accuracy_mode=hindi_accuracy_mode
)

worker.selected_template = (
    selected_template
)


result = worker.process(
    video_path,
    caption_language=caption_language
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
