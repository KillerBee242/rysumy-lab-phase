import json
import unittest
from pathlib import Path

import spacy

from extract_relations import (
    extract_relations,
    load_parser_model,
    normalize_soft_linebreaks,
)


PROJECT_DIR = Path(__file__).parent
REFERENCE_PATH = PROJECT_DIR / "data" / "expected" / "relationship-extraction.json"
CV_PILOT_PATH = PROJECT_DIR / "data" / "expected" / "relationship-cv-pilot.json"


def relation_key(relation):
    return (
        relation["subject"],
        relation["predicate"],
        relation["object"],
    )


class RelationshipExtractionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.nlp = load_parser_model()
        cls.reference = json.loads(REFERENCE_PATH.read_text(encoding="utf-8"))

    def test_reference_set(self):
        expected = set()
        predicted = set()

        for example in self.reference["examples"]:
            entities = []
            for entity in example["entities"]:
                start = example["text"].index(entity["text"])
                entities.append(
                    {
                        "start": start,
                        "end": start + len(entity["text"]),
                        "label": entity["label"],
                    }
                )

            expected.update(
                relation_key(relation) for relation in example["relations"]
            )
            predicted.update(
                relation_key(relation)
                for relation in extract_relations(
                    self.nlp,
                    example["text"],
                    entities,
                )
            )

        true_positives = len(expected & predicted)
        false_positives = len(predicted - expected)
        false_negatives = len(expected - predicted)
        self.assertEqual(
            (true_positives, false_positives, false_negatives),
            (3, 0, 0),
        )

    def test_existing_cv_pilot(self):
        pilot = json.loads(CV_PILOT_PATH.read_text(encoding="utf-8"))
        totals = [0, 0, 0]

        for example in pilot["examples"]:
            source = (PROJECT_DIR / "data" / "processed" / example["source"]).read_text(
                encoding="utf-8"
            )
            self.assertIn(example["text"], normalize_soft_linebreaks(source))

            entities = []
            for entity in example["entities"]:
                self.assertEqual(example["text"].count(entity["text"]), 1)
                start = example["text"].index(entity["text"])
                entities.append(
                    {
                        "start": start,
                        "end": start + len(entity["text"]),
                        "label": entity["label"],
                    }
                )

            expected = {
                relation_key(relation) for relation in example["relations"]
            }
            predicted = {
                relation_key(relation)
                for relation in extract_relations(
                    self.nlp,
                    example["text"],
                    entities,
                )
            }
            self.assertEqual(predicted, expected, example["id"])
            totals[0] += len(predicted & expected)
            totals[1] += len(predicted - expected)
            totals[2] += len(expected - predicted)

        self.assertEqual(tuple(totals), (3, 0, 0))

    def test_requires_dependency_parser(self):
        with self.assertRaisesRegex(ValueError, "parseur"):
            extract_relations(spacy.blank("fr"), "", [])

    def test_rejects_unaligned_entity_offsets(self):
        with self.assertRaisesRegex(ValueError, "frontières de tokens"):
            extract_relations(
                self.nlp,
                "Analyste de données chez DataTech France.",
                [{"start": 1, "end": 8, "label": "JOB_TITLE"}],
            )


if __name__ == "__main__":
    unittest.main()
