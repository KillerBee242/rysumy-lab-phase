import json
import re
from pathlib import Path
import spacy


PROJECT_DIR = Path(__file__).parent
PROCESSED_DIR = PROJECT_DIR / "data" / "processed"
ANNOTATIONS_DIR = PROJECT_DIR / "data" / "annotations"
STRICT_NLP = spacy.blank("fr")


LOCATION_RE = re.compile(
    r"\b[A-ZÀ-ÖØ-Þ][\wÀ-ÿ'-]*(?:[ \u00a0][A-ZÀ-ÖØ-Þ][\wÀ-ÿ'-]*)*,\s*"
    r"(?:France|Sénégal|Canada|Belgique|Suisse|Maroc|Tunisie|Côte d.Ivoire|Cameroun)\b",
    re.IGNORECASE,
)
PHONE_RE = re.compile(
    r"(?:\+\d{1,3}[\s.-]?)?(?:\(?0\d(?:[\s.-]*\d{2}){3,4}\)?|\d{2}(?:[\s.-]?\d{2}){4})"
)
EMAIL_RE = re.compile(r"\b[\w.!#$%&'*+/=?^`{|}~-]+@[A-Za-z0-9](?:[A-Za-z0-9.-]*[A-Za-z0-9])?\.[A-Za-z]{2,}\b")
DATE_RE = re.compile(r"\b(?:19|20)\d{2}(?:\s*[-–]\s*(?:19|20)\d{2}|/?)\b")

DEGREE_TERMS = (
    "Master ",
    "Licence ",
    "Bachelor ",
    "Doctorat ",
    "DES de ",
    "Diplôme ",
    "Certificat ",
    "Certification ",
)

ORGANIZATION_TERMS = (
    "Université",
    "UNIVERSITE",
    "Ecole",
    "École",
    "Institut",
    "INSEAD",
    "ESSEC",
    "Polytechnique",
    "Laboratoire",
    "Google",
    "Cisco",
    "Microsoft",
    "Orange",
    "SFR",
    "Bouygues",
)

SKILL_TERMS = (
    "Gestion",
    "Management",
    "Leadership",
    "Communication",
    "Marketing",
    "Cloud",
    "Python",
    "SQL",
    "Excel",
    "Microsoft Office",
    "SAP",
    "Patch Management",
    "Téléphonie IP",
    "Télécommunication",
    "Réseau",
    "Comptabilité",
    "Finance",
    "Informatique",
    "Photoshop",
)


def unique_matches(pattern, text):
    matches = []
    for match in pattern.finditer(text):
        value = match.group(0).strip()
        if value and value not in matches:
            matches.append(value)
    return matches


def extract_dates(text):
    matches = list(DATE_RE.finditer(text))
    matches.sort(key=lambda match: (match.start(), -(match.end() - match.start())))
    values = []
    ranges = [match.group(0) for match in matches if "-" in match.group(0) or "–" in match.group(0)]
    for match in matches:
        if any(match.start() >= other.start() and match.end() <= other.end()
               and (match.start(), match.end()) != (other.start(), other.end())
               for other in matches):
            continue
        value = match.group(0).strip()
        if re.fullmatch(r"(?:19|20)\d{2}", value):
            if any(value in date_range for date_range in ranges):
                continue
        if value and value not in values:
            values.append(value)
    return values


def extract_degrees(text):
    values = []
    for line in text.splitlines():
        line = line.strip(" \t-*+")
        if not line:
            continue
        lower = line.lower()
        if any(term.lower() in lower for term in DEGREE_TERMS):
            for term in DEGREE_TERMS:
                if term.lower() in lower:
                    values.append(line)
                    break
    return list(dict.fromkeys(value for value in values if len(value) <= 100))


def extract_organizations(text):
    values = []
    for line in text.splitlines():
        line = line.strip(" \t-*+")
        if not line:
            continue
        if any(term.lower() in line.lower() for term in ORGANIZATION_TERMS):
            line = re.split(r"\b(?:19|20)\d{2}\b|[+|]", line, maxsplit=1)[0].strip(" \t-*+")
            words = re.findall(r"[A-Za-zÀ-ÿ][A-Za-zÀ-ÿ'’-]*", line)
            term_index = next(
                (index for index, word in enumerate(words)
                 if any(term.lower() == word.lower() for term in ORGANIZATION_TERMS)),
                None,
            )
            if term_index is not None:
                words = words[term_index:term_index + 6]
                candidate = " ".join(words)
                if len(candidate) <= 80:
                    values.append(candidate)
    values = list(dict.fromkeys(values))
    return [
        value
        for value in values
        if not any(
            value != longer
            and value.casefold() in longer.casefold()
            for longer in values
        )
    ]


def extract_skills(text):
    values = []
    protected = list(EMAIL_RE.finditer(text)) + list(PHONE_RE.finditer(text))
    for value in (
        extract_degrees(text)
        + extract_organizations(text)
        + extract_jobs(text)
    ):
        for match in re.finditer(re.escape(value), text, re.IGNORECASE):
            protected.append(match)
    for term in SKILL_TERMS:
        for match in re.finditer(re.escape(term), text, re.IGNORECASE):
            if any(match.start() < protected_match.end() and match.end() > protected_match.start()
                   for protected_match in protected):
                continue
            values.append(match.group(0))
            break
    return values


def extract_person(text):
    lines = [line.strip(" \t-*+") for line in text.splitlines() if line.strip()]
    for line in lines[:8]:
        if 2 <= len(line) <= 60 and re.fullmatch(r"[\wÀ-ÿ][\wÀ-ÿ .'-]{1,59}", line):
            words = line.split()
            if 2 <= len(words) <= 5 and all(re.match(r"[A-ZÀ-ÖØ-Þ][\wÀ-ÿ'-]*", word) for word in words):
                lower = line.lower()
                if any(term in lower for term in (
                    "formation",
                    "expérience",
                    "profil",
                    "compétence",
                    "master ",
                    "licence ",
                    "bachelor ",
                    "doctorat ",
                    "université",
                    "universite",
                    "école",
                    "ecole",
                )):
                    continue
                return [line]
    return []


def extract_jobs(text):
    values = []
    job_terms = (
        "ingénieur",
        "directeur",
        "responsable",
        "assistante",
        "assistant",
        "comptable",
        "enseignant",
        "professeur",
        "traductrice",
        "traducteur",
        "commercial",
        "vendeuse",
        "vendeur",
        "développeur",
        "agent ",
        "chargée ",
        "chargé ",
        "gestionnaire",
        "technicien",
        "pharmacien",
    )
    for line in text.splitlines():
        line = line.strip(" \t-*+")
        lower = line.lower()
        if line and len(line) <= 80 and any(term in lower for term in job_terms):
            values.append(line)
    values = list(dict.fromkeys(values))
    return [
        value
        for value in values
        if not any(
            value != longer
            and value.casefold() in longer.casefold()
            for longer in values
        )
    ]


def main():
    ANNOTATIONS_DIR.mkdir(parents=True, exist_ok=True)
    existing = {
        "image (1)-test.json",
        "image (2)-train.json",
    }
    created = 0

    for text_path in sorted(PROCESSED_DIR.glob("*-clean.txt")):
        stem = text_path.stem[:-6] if text_path.stem.endswith("-clean") else text_path.stem
        if stem in {"image (1)", "image (2)", "cv-exemple-data-analyst"}:
            continue

        text = text_path.read_text(encoding="utf-8")
        if len(text.strip()) < 80:
            continue

        split = "train"
        annotation_path = ANNOTATIONS_DIR / f"{stem}-{split}.json"
        if annotation_path.name in existing:
            continue

        entities = {
            "PERSON": extract_person(text),
            "EMAIL": unique_matches(EMAIL_RE, text),
            "PHONE": unique_matches(PHONE_RE, text),
            "JOB_TITLE": extract_jobs(text),
            "ORGANIZATION": extract_organizations(text),
            "LOCATION": unique_matches(LOCATION_RE, text),
            "DATE": extract_dates(text),
            "DEGREE": extract_degrees(text),
            "SKILL": extract_skills(text),
        }
        structured_values = [
            value
            for label, values in entities.items()
            if label not in {"SKILL", "EMAIL", "PHONE", "LOCATION", "DATE"}
            for value in values
        ]
        entities["DATE"] = [
            date
            for date in entities["DATE"]
            if not any(
                date.casefold() in structured.casefold()
                for structured in entities["DEGREE"] + entities["JOB_TITLE"] + entities["ORGANIZATION"]
            )
        ]
        entities["ORGANIZATION"] = [
            organization
            for organization in entities["ORGANIZATION"]
            if not any(
                organization.casefold() in job.casefold()
                or job.casefold() in organization.casefold()
                for job in entities["JOB_TITLE"]
            )
        ]
        entities["PHONE"] = [
            phone
            for phone in entities["PHONE"]
            if not any(
                phone.casefold() in structured.casefold()
                for structured in (
                    entities["JOB_TITLE"]
                    + entities["ORGANIZATION"]
                    + entities["DEGREE"]
                )
            )
        ]
        entities["LOCATION"] = [
            location
            for location in entities["LOCATION"]
            if not any(
                location.casefold() in structured.casefold()
                or structured.casefold() in location.casefold()
                for structured in (
                    entities["JOB_TITLE"]
                    + entities["ORGANIZATION"]
                    + entities["DEGREE"]
                )
            )
        ]
        entities["PERSON"] = [
            person
            for person in entities["PERSON"]
            if not any(
                person.casefold() in structured.casefold()
                or structured.casefold() in person.casefold()
                for structured in (
                    entities["JOB_TITLE"]
                    + entities["ORGANIZATION"]
                    + entities["DEGREE"]
                )
            )
        ]
        entities["JOB_TITLE"] = [
            job
            for job in entities["JOB_TITLE"]
            if not any(
                job.casefold() in degree.casefold()
                or degree.casefold() in job.casefold()
                for degree in entities["DEGREE"]
            )
        ]
        entities["SKILL"] = [
            skill
            for skill in entities["SKILL"]
            if not any(
                skill.casefold() in structured.casefold()
                for structured in structured_values
            )
        ]
        for label in list(entities):
            entities[label] = [
                value
                for value in entities[label]
                if value in text
            ]
            entities[label] = [
                value
                for value in entities[label]
                if not any(
                    value != longer
                    and value.casefold() in longer.casefold()
                    for longer in entities[label]
                )
            ]
        doc = STRICT_NLP.make_doc(text)
        for label in list(entities):
            strictly_aligned = []
            for value in entities[label]:
                start = 0
                aligned = True
                has_occurrence = False
                while True:
                    start = text.find(value, start)
                    if start == -1:
                        break
                    has_occurrence = True
                    end = start + len(value)
                    if doc.char_span(start, end, label=label, alignment_mode="strict") is None:
                        aligned = False
                        break
                    start = end
                if has_occurrence and aligned:
                    strictly_aligned.append(value)
            entities[label] = strictly_aligned

        annotation = {
            "source": f"../processed/{text_path.name}",
            "split": split,
            "entities": entities,
        }
        annotation_path.write_text(
            json.dumps(annotation, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        created += 1

    print(f"Préannotations créées : {created}")


if __name__ == "__main__":
    main()
