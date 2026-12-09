"""Export web-sized WebP copies of the finished digital cards.

Reads the full-size digital card PNGs produced by GenerateCards.py and writes
two WebP sizes for the web client:

    finished_cards/{Champions,Spells,air,earth,fire,water}/<Name>_card.png
        -> finished_cards/web/{board,zoom}/<same folder>/<Name>_card.webp

    card_frames/digital/card-back.png (825x1125)
        -> finished_cards/web/{board,zoom}/card-back.webp
           (cropped to its 755x1055 opaque area at (35, 35) first, so it lines
           up with the card faces)

Sizes:
    board  378x528   the board, the Hands and the Graves
    zoom   755x1055  the card zoom view, where card text must be readable

The output folder is rebuilt from scratch on every run, so retired cards do not
leave stale images behind. Run from the repository root:

    python export_web_images.py
"""

import os
import shutil
import sys

from PIL import Image

CARD_FOLDERS = ["Champions", "Spells", "air", "earth", "fire", "water"]
SOURCE_ROOT = "finished_cards"
OUTPUT_ROOT = os.path.join("finished_cards", "web")
CARD_BACK = os.path.join("card_frames", "digital", "card-back.png")

FACE_SIZE = (755, 1055)
CARD_BACK_SIZE = (825, 1125)
CARD_BACK_CROP = (35, 35, 35 + FACE_SIZE[0], 35 + FACE_SIZE[1])

# Quality is tuned by eye so card text stays sharp in the zoom view.
# Targets: about 50 KB per board image and about 150 KB per zoom image.
SIZES = {
    "board": {"size": (378, 528), "quality": 72},
    "zoom": {"size": FACE_SIZE, "quality": 72},
}


def save_webp(image, path, quality):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    image.save(path, "WEBP", quality=quality, alpha_quality=90, method=6)


def export_image(image, relative_name):
    """Write every web size of one full-size (755x1055) card image."""
    for size_name, spec in SIZES.items():
        if image.size == spec["size"]:
            resized = image
        else:
            resized = image.resize(spec["size"], Image.Resampling.LANCZOS)
        save_webp(
            resized,
            os.path.join(OUTPUT_ROOT, size_name, relative_name),
            spec["quality"],
        )


def load_card_back():
    back = Image.open(CARD_BACK).convert("RGBA")
    if back.size != CARD_BACK_SIZE:
        raise ValueError(
            f"{CARD_BACK} is {back.size[0]}x{back.size[1]}, "
            f"expected {CARD_BACK_SIZE[0]}x{CARD_BACK_SIZE[1]}"
        )
    return back.crop(CARD_BACK_CROP)


def main():
    if not os.path.isdir(SOURCE_ROOT):
        sys.exit("Run this script from the CardCreator repository root.")

    if os.path.isdir(OUTPUT_ROOT):
        shutil.rmtree(OUTPUT_ROOT)

    count = 0
    skipped = []
    for folder in CARD_FOLDERS:
        source_dir = os.path.join(SOURCE_ROOT, folder)
        for file_name in sorted(os.listdir(source_dir)):
            if not file_name.endswith("_card.png"):
                continue
            image = Image.open(os.path.join(source_dir, file_name)).convert("RGBA")
            if image.size != FACE_SIZE:
                skipped.append(
                    f"{folder}/{file_name} ({image.size[0]}x{image.size[1]})"
                )
                continue
            webp_name = file_name[: -len(".png")] + ".webp"
            export_image(image, os.path.join(folder, webp_name))
            count += 1

    export_image(load_card_back(), "card-back.webp")

    print(f"Exported {count} cards and the card back to {OUTPUT_ROOT}")
    for size_name in SIZES:
        total = 0
        files = 0
        for dir_path, _, file_names in os.walk(os.path.join(OUTPUT_ROOT, size_name)):
            for file_name in file_names:
                total += os.path.getsize(os.path.join(dir_path, file_name))
                files += 1
        print(
            f"  {size_name}: {files} files, {total / 1024 / 1024:.1f} MB, "
            f"{total / files / 1024:.0f} KB average"
        )
    if skipped:
        print(
            f"Skipped {len(skipped)} card(s) not {FACE_SIZE[0]}x{FACE_SIZE[1]}:"
        )
        for entry in skipped:
            print(f"  {entry}")


if __name__ == "__main__":
    main()
