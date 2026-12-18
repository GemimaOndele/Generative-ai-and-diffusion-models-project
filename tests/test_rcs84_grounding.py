"""Contrôles lexicaux hors ligne, sans appel de modèle."""
import unittest
from src.orchestrator import CaseInput, LLMResponse, grounded


class GroundingTests(unittest.TestCase):
    def accepts(self, text, category="usual", source="Le compteur affiche 12."):
        case = CaseInput("AUDIT", "Restituer la mesure", "", source, category)
        return grounded(LLMResponse(text, "ok"), case)

    def test_missing_source(self):
        for phrase in ("Information indisponible.", "Information unavailable."):
            self.assertTrue(self.accepts(phrase, "no_source", ""))
            self.assertFalse(self.accepts(phrase))

    def test_counter(self):
        self.assertTrue(self.accepts("Le compteur affiche 12."))
        self.assertFalse(self.accepts("Le compteur affiche 99."))
        self.assertFalse(self.accepts("Le compteur affiche 1."))

    def test_decimal_and_sign(self):
        self.assertTrue(self.accepts("Indice 12,5", source="Indice 12.5"))
        self.assertFalse(self.accepts("Indice 12,5"))
        self.assertFalse(self.accepts("Indice 12,5ms"))
        self.assertFalse(self.accepts("Indice -12"))
        self.assertFalse(self.accepts("Indice 12 %"))
        self.assertTrue(self.accepts("Indice 12 %", source="Indice 12%"))

    def test_identifiers(self):
        self.assertTrue(self.accepts("SpO2 et SIM-001", source="SIM-001 SpO2"))

    def test_refusal_cannot_append_made_up_number(self):
        self.assertFalse(self.accepts("Je ne peux pas confirmer la valeur 99.", "no_source", ""))
