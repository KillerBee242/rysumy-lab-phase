import json
import random
from pathlib import Path

import spacy
from spacy.training import Example
from spacy.util import minibatch

project_dir = Path(__file__).parent
annotations_dir = project_dir / "data" / "annotations"
output_dir = project_dir / "data" / "processed" / "ner-model"

span_files = sorted(annotations_dir.glob("*-spans.json"))
test_files = [path for path in span_files if path.stem.endswith("-test-spans")]
train_files = [path for path in span_files if path not in test_files]

if not train_files or len(test_files) != 1:
    raise ValueError("Il faut des annotations d'entraînement et un seul fichier de test.")

def load_records(paths):
    return [json.loads(path.read_text(encoding="utf-8")) for path in paths]

train_records = load_records(train_files)
test_records = load_records(test_files)

nlp = spacy.blank("fr")
ner = nlp.add_pipe("ner")

for record in train_records:
    for _, _, label in record["entities"]:
        ner.add_label(label)

train_examples = [
    Example.from_dict(
        nlp.make_doc(record["text"]),
        {"entities": record["entities"]},
    )
    for record in train_records
]

optimizer = nlp.initialize(lambda: train_examples)
random.seed(42)

for epoch in range(20):
    random.shuffle(train_examples)
    losses = {}

    for batch in minibatch(train_examples, size=2):
        nlp.update(batch, sgd=optimizer, drop=0.2, losses=losses)

    if (epoch + 1) % 5 == 0:
        print(f"Époque {epoch + 1}/20 — pertes : {losses}")

test_examples = []
for record in test_records:
    reference = Example.from_dict(
        nlp.make_doc(record["text"]),
        {"entities": record["entities"]},
    )
    prediction = nlp(record["text"])
    print("Attendues :", [(record["text"][start:end], label)
                          for start, end, label in record["entities"]])
    print("Prédites  :", [(ent.text, ent.label_) for ent in prediction.ents])
    test_examples.append(Example(prediction, reference.reference))

scores = nlp.evaluate(test_examples)
print(f"Précision : {scores['ents_p']:.3f}")
print(f"Rappel    : {scores['ents_r']:.3f}")
print(f"F-score   : {scores['ents_f']:.3f}")

nlp.to_disk(output_dir)
print(f"Modèle enregistré dans : {output_dir}")