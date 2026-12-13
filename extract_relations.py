import argparse
import json
import re
from pathlib import Path

import spacy


PROJECT_DIR = Path(__file__).parent
DEFAULT_MODEL = "fr_core_news_sm"
MAX_DEPENDENCY_DISTANCE = 3
SOFT_LINEBREAK_RE = re.compile(r"(?<![\r\n])(?:\r\n|\n)(?![\r\n])")


def normalize_soft_linebreaks(text):
    return SOFT_LINEBREAK_RE.sub(lambda match: " " * len(match.group(0)), text)


def load_parser_model(model_name=DEFAULT_MODEL):
    nlp = spacy.load(model_name)
    if "parser" not in nlp.pipe_names:
        raise ValueError(f"Le modèle {model_name!r} ne contient pas de parseur.")
    return nlp


def _entity_span(doc, entity):
    try:
        start = entity["start"]
        end = entity["end"]
        label = entity["label"]
    except (KeyError, TypeError) as error:
        raise ValueError("Chaque entité doit contenir start, end et label.") from error

    if (
        not isinstance(start, int)
        or not isinstance(end, int)
        or start < 0
        or end > len(doc.text)
        or start >= end
    ):
        raise ValueError(f"Offsets d'entité invalides : {start!r}, {end!r}.")
    if not isinstance(label, str) or not label:
        raise ValueError(f"Catégorie d'entité invalide : {label!r}.")

    span = doc.char_span(start, end, alignment_mode="strict")
    if span is None:
        raise ValueError(
            f"L'entité [{start}, {end}) ne correspond pas à des frontières de tokens."
        )
    return span, label


def _dependency_distance(left, right):
    if left.sent.start != right.sent.start:
        return None

    left_ancestors = {}
    token = left
    depth = 0
    while True:
        left_ancestors[token.i] = depth
        if token.head == token:
            break
        token = token.head
        depth += 1

    token = right
    depth = 0
    while True:
        if token.i in left_ancestors:
            return left_ancestors[token.i] + depth
        if token.head == token:
            return None
        token = token.head
        depth += 1


def _organization_anchor(span):
    for token in span:
        if any(child.dep_ == "case" for child in token.children):
            return token
    return span.root


def extract_relations(nlp, text, entities):
    if "parser" not in nlp.pipe_names:
        raise ValueError("Le pipeline spaCy fourni doit contenir un parseur.")

    doc = nlp(normalize_soft_linebreaks(text))
    spans = [_entity_span(doc, entity) for entity in entities]
    organizations = [
        (span, _organization_anchor(span))
        for span, label in spans
        if label == "ORGANIZATION"
    ]
    subjects = [
        (span, label)
        for span, label in spans
        if label in {"JOB_TITLE", "DEGREE"}
    ]
    relations = []

    for subject, subject_label in subjects:
        for organization, organization_anchor in organizations:
            distance = _dependency_distance(subject.root, organization_anchor)
            if distance is None or distance > MAX_DEPENDENCY_DISTANCE:
                continue

            prepositions = {
                child.lower_
                for child in organization_anchor.children
                if child.dep_ == "case"
            }
            if subject_label == "JOB_TITLE" and prepositions.intersection(
                {"chez", "pour"}
            ):
                predicate = "WORKED_AT"
                preposition = sorted(prepositions.intersection({"chez", "pour"}))[0]
            elif subject_label == "DEGREE" and "à" in prepositions:
                predicate = "STUDIED_AT"
                preposition = "à"
            else:
                continue

            relations.append(
                {
                    "subject": subject.text,
                    "subject_label": subject_label,
                    "predicate": predicate,
                    "object": organization.text,
                    "object_label": "ORGANIZATION",
                    "preposition": preposition,
                    "dependency_distance": distance,
                }
            )

    return sorted(
        relations,
        key=lambda relation: (
            relation["subject"],
            relation["predicate"],
            relation["object"],
        ),
    )


def parse_args():
    parser = argparse.ArgumentParser(
        description="Extrait des relations CV à partir d'entités annotées."
    )
    parser.add_argument("input", type=Path, help="Texte du CV")
    parser.add_argument(
        "--entities",
        required=True,
        type=Path,
        help="JSON contenant une liste d'entités avec start, end et label",
    )
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("-o", "--output", type=Path)
    return parser.parse_args()


def _project_path(path):
    return path if path.is_absolute() else PROJECT_DIR / path


def main():
    args = parse_args()
    text = _project_path(args.input).read_text(encoding="utf-8")
    entities = json.loads(_project_path(args.entities).read_text(encoding="utf-8"))
    if not isinstance(entities, list):
        raise ValueError("Le fichier d'entités doit contenir une liste JSON.")

    nlp = load_parser_model(args.model)
    result = extract_relations(nlp, text, entities)
    rendered = json.dumps(result, ensure_ascii=False, indent=2) + "\n"

    if args.output:
        output_path = _project_path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(rendered, encoding="utf-8")
        print(f"Relations enregistrées : {output_path}")
    else:
        print(rendered, end="")


if __name__ == "__main__":
    main()
