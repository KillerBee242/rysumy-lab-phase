import argparse
import json
import re
from pathlib import Path

import spacy


PROJECT_DIR = Path(__file__).parent
DEFAULT_MODEL = PROJECT_DIR / "data" / "processed" / "ner-model"

EMAIL_RE = re.compile(
    r"(?<![\w.-])[\w.!#$%&'*+/=?^`{|}~-]+"
    r"@[A-Za-z0-9](?:[A-Za-z0-9.-]*[A-Za-z0-9])?"
    r"\.[A-Za-z]{2,}(?![\w.-])",
)

PHONE_RE = re.compile(
    r"(?<!\d)(?:"
    r"\+\d{1,3}(?:[\s().-]*\d){6,14}"
    r"|(?:0\d(?:[\s.-]*\d{2}){3,4})"
    r")(?!\d)"
)

DATE_RE = re.compile(
    r"\b(?:19|20)\d{2}(?:\s*[-–]\s*(?:19|20)\d{2}|en\s+cours)?\b",
    re.IGNORECASE,
)


def unique_values(values):
    result = []
    seen = set()
    for value in values:
        cleaned = value.strip()
        if cleaned and cleaned not in seen:
            seen.add(cleaned)
            result.append(cleaned)
    return result


def normalize_phone(value):
    compact = re.sub(r"[^\d+]", "", value)
    if compact.startswith("+33") and len(compact) == 12:
        digits = compact[3:]
        if len(digits) == 9:
            return "+33 " + " ".join([digits[:1]] + [
                digits[index:index + 2]
                for index in range(1, 9, 2)
            ])
    if compact.startswith("0") and len(compact) == 10:
        return " ".join(compact[index:index + 2] for index in range(0, 10, 2))
    return compact


def extract_rules(text):
    emails = unique_values(match.group(0) for match in EMAIL_RE.finditer(text))
    phones = unique_values(normalize_phone(match.group(0)) for match in PHONE_RE.finditer(text))

    dates = []
    for match in DATE_RE.finditer(text):
        date = re.sub(r"\s*[-–]\s*", " - ", match.group(0).strip())
        date = re.sub(r"\ben\s+cours\b", "en cours", date, flags=re.IGNORECASE)
        if date not in dates:
            dates.append(date)

    return {
        "email": emails,
        "phone": phones,
        "dates": dates,
    }


def extract_ner(text, model_path):
    if not model_path.exists():
        return None, f"Modèle expérimental introuvable : {model_path}"

    nlp = spacy.load(model_path)
    doc = nlp(text)
    categories = {
        "person": [],
        "job_titles": [],
        "organizations": [],
        "locations": [],
        "degrees": [],
        "skills": [],
    }
    label_to_category = {
        "PERSON": "person",
        "JOB_TITLE": "job_titles",
        "ORGANIZATION": "organizations",
        "LOCATION": "locations",
        "DEGREE": "degrees",
        "SKILL": "skills",
    }

    for ent in doc.ents:
        category = label_to_category.get(ent.label_)
        if category:
            categories[category].append(ent.text)

    return {
        key: unique_values(values)
        for key, values in categories.items()
    }, None


def infer(text_path, model_path):
    text = text_path.read_text(encoding="utf-8")
    rules = extract_rules(text)
    ner, model_warning = extract_ner(text, model_path)

    result = {
        "source": str(text_path),
        "model_status": "experimental",
        "emails": rules["email"],
        "phones": rules["phone"],
        "dates": rules["dates"],
        "ner": ner,
        "warnings": [],
    }
    if model_warning:
        result["warnings"].append(model_warning)
    return result


def parse_args():
    parser = argparse.ArgumentParser(
        description="Extraction minimale depuis un texte OCR nettoyé."
    )
    parser.add_argument("input", type=Path)
    parser.add_argument("-o", "--output", type=Path)
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL)
    return parser.parse_args()


def main():
    args = parse_args()
    input_path = args.input
    if not input_path.is_absolute():
        input_path = PROJECT_DIR / input_path
    model_path = args.model
    if not model_path.is_absolute():
        model_path = PROJECT_DIR / model_path

    result = infer(input_path, model_path)
    rendered = json.dumps(result, ensure_ascii=False, indent=2)

    if args.output:
        output_path = args.output
        if not output_path.is_absolute():
            output_path = PROJECT_DIR / output_path
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(rendered + "\n", encoding="utf-8")
        print(f"Résultat enregistré : {output_path}")
    else:
        print(rendered)


if __name__ == "__main__":
    main()
