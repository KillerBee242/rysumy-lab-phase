import argparse
from pathlib import Path

from PIL import Image
import pytesseract
import os
import shutil

tesseract_cmd = os.getenv("TESSERACT_CMD") or shutil.which("tesseract")

if not tesseract_cmd:
    raise RuntimeError(
        "Tesseract introuvable : ajoutez-le au PATH ou définissez TESSERACT_CMD."
    )

pytesseract.pytesseract.tesseract_cmd = tesseract_cmd

project_dir = Path(__file__).parent
parser = argparse.ArgumentParser()
parser.add_argument("image", nargs="?", type=Path)
args = parser.parse_args()

image_path = args.image or (
    project_dir / "data" / "samples" / "cv-exemple-data-analyst.jpg"
)
if not image_path.is_absolute():
    image_path = project_dir / image_path

image = Image.open(image_path).convert("L")
image = image.resize((image.width * 2, image.height * 2))
text = pytesseract.image_to_string(image, lang="fra")
if args.image is None:
    education_crop = image.crop(
        (
            int(image.width * 0.25),
            int(image.height * 0.72),
            image.width,
            int(image.height * 0.90),
        )
    )
    education_text = pytesseract.image_to_string(
        education_crop,
        lang="fra",
        config="--psm 6",
    )
    text = education_text + "\n" + text
    print("\n--- OCR ciblé formation ---\n", education_text)

output_dir = project_dir / "data" / "processed"
output_dir.mkdir(parents=True, exist_ok=True)

output_file = output_dir / f"{image_path.stem}.txt"
output_file.write_text(text, encoding="utf-8")
print(f"Texte OCR eregistré dans : {output_file}")