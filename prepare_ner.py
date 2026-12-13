import json
from pathlib import Path

project_dir = Path(__file__).parent
annotations_dir = project_dir / "data" / "annotations"

annotation_paths = sorted(
    path
    for path in annotations_dir.glob("*.json")
    if not path.stem.endswith("-spans")
)

if not annotation_paths:
    raise FileNotFoundError(f"Aucune annotation JSON dans : {annotations_dir}")

for annotation_path in annotation_paths:
    annotation = json.loads(annotation_path.read_text(encoding="utf-8"))
    text_path = annotation_path.parent / annotation["source"]
    text = text_path.read_text(encoding="utf-8")

    spans = []
    missing = []

    for label, values in annotation["entities"].items():
        for value in values:
            start = 0
            found = False

            while True:
                start = text.find(value, start)
                if start == -1:
                    break

                end = start + len(value)
                spans.append([start, end, label])
                start = end
                found = True

            if not found:
                missing.append(f"{label}: {value}")

    if missing:
        raise ValueError(
            f"{annotation_path.name} — entités introuvables :\n"
            + "\n".join(missing)
        )

    spans.sort()

    for previous, current in zip(spans, spans[1:]):
        if current[0] < previous[1]:
            raise ValueError(
                f"{annotation_path.name} — chevauchement : "
                f"{previous} et {current}"
            )

    output_path = annotation_path.with_name(f"{annotation_path.stem}-spans.json")
    output_path.write_text(
        json.dumps({"text": text, "entities": spans}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Positions enregistrées : {output_path.name}")