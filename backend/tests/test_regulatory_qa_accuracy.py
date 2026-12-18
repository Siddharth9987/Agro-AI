import unittest
from app.services.qwen_client import (
    NOT_FOUND_TEXT,
    REGULATORY_GLOSSARY,
    _heuristic_extract,
    answer_regulatory_question,
)


class RegulatoryExtractionAndQATests(unittest.TestCase):
    def test_glossary_contains_required_terms(self) -> None:
        self.assertEqual(REGULATORY_GLOSSARY["PHI"], "Pre-Harvest Interval")
        self.assertEqual(REGULATORY_GLOSSARY["MRL"], "Maximum Residue Limit")
        self.assertEqual(REGULATORY_GLOSSARY["SC"], "Suspension Concentrate")

    def test_extracts_exact_phi_mrl_formulation_and_active_ingredient_units(self) -> None:
        pages = [
            (
                1,
                "Product Name: Azoxystrobin 250 SC\n"
                "Formulation: SC\n"
                "Active Ingredient: Azoxystrobin 250 g/L (22.9% w/w)\n"
                "MRL: 0.5 mg/kg (Wheat grain)\n"
                "PHI: 14 days (Cereals)\n",
            )
        ]
        extracted = _heuristic_extract("Azoxystrobin Label", "EU / EFSA", pages)
        self.assertEqual(extracted["product_name"], "Azoxystrobin 250 SC")
        self.assertEqual(extracted["formulation"], "SC (Suspension Concentrate)")
        self.assertIn("0.5 mg/kg", extracted["mrl"])
        self.assertIn("14 days", extracted["phi"])
        self.assertTrue(
            any(
                ai["name"] == "Azoxystrobin" and "250 g/L" in ai["concentration"]
                for ai in extracted["active_ingredients"]
            )
        )

    def test_missing_fields_are_never_invented(self) -> None:
        pages = [(1, "General storage instructions: Keep container tightly closed.")]
        extracted = _heuristic_extract("Storage Note", "Global", pages)
        self.assertEqual(extracted["product_name"], NOT_FOUND_TEXT)
        self.assertEqual(extracted["formulation"], NOT_FOUND_TEXT)
        self.assertEqual(extracted["mrl"], NOT_FOUND_TEXT)
        self.assertEqual(extracted["phi"], NOT_FOUND_TEXT)
        self.assertEqual(extracted["active_ingredients"], [])

    def test_insufficient_evidence_returns_not_found_structure(self) -> None:
        answer, _ = answer_regulatory_question("What is the MRL for rice?", [])
        self.assertIn("Explicitly Found Information:", answer)
        self.assertIn("Missing Information:", answer)
        self.assertIn("AI Interpretation:", answer)
        self.assertIn(NOT_FOUND_TEXT, answer)


if __name__ == "__main__":
    unittest.main()
