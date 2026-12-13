import json
from pathlib import Path

import spacy

project_dir = Path(__file__).parent
annotations_dir = project_dir / "data" / "annotations"
nlp = spacy.blank("fr")

for path in sorted(annotations_dir.glob("*-spans.json")):
    data = json.loads(path.read_text(encoding="utf-8"))
    doc = nlp.make_doc(data["text"])

    for start, end, label in data["entities"]:
        span = doc.char_span(start, end, label=label, alignment_mode="strict")
        if span is None:
            value = data["text"][start:end]
            print(f"\n{path.name}: {label} {value!r} [{start}:{end}]")
            left = max(0, start - 15)
            right = min(len(data["text"]), end + 15)
            print("Contexte :", repr(data["text"][left:right]))
            print("Tokens :", [
                (token.text, token.idx, token.idx + len(token.text))
                for token in doc
                if token.idx < right and token.idx + len(token.text) > left
            ])