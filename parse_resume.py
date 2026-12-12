import json
import re
from pathlib import Path

project_dir = Path(__file__).parent
text_path = project_dir / "data" / "processed" / "cv-exemple-data-analyst-clean.txt"
text = text_path.read_text(encoding="utf-8")

email_match = re.search(r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b", text)
phone_match = re.search(r"\+\d[\d\s().-]*\d", text)
telephone = None
if phone_match:
    raw_phone = re.sub(r"\s+", "", phone_match.group(0))
    french_phone = re.fullmatch(
        r"\+33([1-9])(\d{2})(\d{2})(\d{2})(\d{2})",
        raw_phone,
    )
    telephone = (
        "+33 " + " ".join(french_phone.groups())
        if french_phone
        else raw_phone
    )
name_match = re.search(
    r"\n([A-ZÀ-ÖØ-Þ]+(?:\s+[A-ZÀ-ÖØ-Þ]+)+)\n\nAnalyste de données orienté",
    text,
)

skill_keywords = [
    "Analyse de données",
    "Visualisation de données",
    "Analyse statistique",
    "Programmation",
    "SQL",
    "Python",
    "Pandas",
    "Scikit-learn",
    "R",
    "Tableau",
    "Matplotlib",
    "Seaborn",
    "MySQL",
    "PostgreSQL",
    "Excel",
    "Git",
]

competences = [
    skill
    for skill in skill_keywords
    if re.search(rf"\b{re.escape(skill)}\b", text, re.IGNORECASE)
]

periods = re.findall(
    r"\b(?:19|20)\d{2}\s*[-–]\s*(?:en\s*cours|(?:19|20)\d{2})\b",
    text,
    re.IGNORECASE,
)

def normalize_period(period):
    period = re.sub(r"(?i)en\s*cours", "en cours", period)
    return re.sub(r"\s*[-–]\s*", " - ", period)

experience_matches = re.findall(
    r"(Analyste de Données (?:Senior|Junior))\s+"
    r"([A-ZÀ-ÖØ-Þ][\wÀ-ÿ ]+?),\s*(Paris|Lyon)",
    text,
    re.IGNORECASE,
)

experiences = [
    {
        "poste": poste,
        "entreprise": entreprise.strip(),
        "lieu": lieu,
        "periode": normalize_period(periods[index])
        if index < len(periods)
        else None,
    }
    for index, (poste, entreprise, lieu) in enumerate(experience_matches)
]

formation_match = re.search(
    r"(?:(?P<annee>20\d{2})\s+)?"
    r"(?P<diplome>Master en Science des Données)\s+"
    r"(?P<etablissement>Université Paris-Saclay)",
    text,
    re.IGNORECASE,
)

formations = []
if formation_match:
    formations.append(
        {
            "diplome": formation_match.group("diplome").strip(),
            "etablissement": formation_match.group("etablissement").strip(),
            "annee": formation_match.group("annee"),
        }
    )

resume = {
    "nom": name_match.group(1).title() if name_match else None,
    "email": email_match.group(0) if email_match else None,
    "telephone": telephone,
    "competences": competences,
    "experiences": experiences,
    "formations": formations,
}

output_path = project_dir / "data" / "processed" / "cv-exemple-data-analyst.json"
output_path.write_text(
    json.dumps(resume, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
print(f"JSON enregistré dans : {output_path}")