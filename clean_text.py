import re
import unicodedata
from pathlib import Path

project_dir = Path(__file__).parent
input_path = project_dir / "data" / "processed" / "cv-exemple-data-analyst.txt"
output_path = project_dir / "data" / "processed" / "cv-exemple-data-analyst-clean.txt"

text = input_path.read_text(encoding="utf-8")
text = unicodedata.normalize("NFC", text).replace("\u00a0", " ")

lines = [line.strip() for line in text.splitlines()]
clean_lines = []

for line in lines:
    if line or (clean_lines and clean_lines[-1]):
        clean_lines.append(line)

clean_text = re.sub(r"\n{3,}", "\n\n", "\n".join(clean_lines)).strip() + "\n"
output_path.write_text(clean_text, encoding="utf-8")

print(f"Texte nettoyé enregistré dans : {output_path}")