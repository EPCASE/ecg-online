"""Cas rédactionnels synthétiques indépendants du barème."""
import json
import os
from pathlib import Path
import unittest

from edu_v2.evidence import extract

ROOT = Path(os.environ.get("EDU_V2_ROOT", Path(__file__).resolve().parents[1]))
ONTOLOGY = ROOT / "rag_pipeline" / "data" / "ontology_v2.json"
FA = "FIBRILLATION_ATRIALE"
TV = "TACHYCARDIE_VENTRICULAIRE"
BAV = "BLOC_AURICULO_VENTRICULAIRE"


class EvidenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.onto = json.loads(ONTOLOGY.read_text(encoding="utf-8-sig"))["concepts"]

    def claims(self, text):
        hits = extract(text, self.onto)
        end = 0
        for hit in hits:
            self.assertGreaterEqual(hit["start"], end)
            self.assertLess(hit["start"], hit["end"])
            self.assertEqual(hit["quote"], text[hit["start"]:hit["end"]])
            self.assertIn(hit["method"], ("variant", "label", "synonym", "grammar"))
            self.assertIn(hit["id"], self.onto)
            end = hit["end"]
        return [(hit["id"], hit["status"]) for hit in hits]

    def test_short_forms_and_roman_numerals(self):
        for value, concept in [
            ("BAV2 M2", "BAV_2_MOBITZ_2"),
            ("BAV 2 M2", "BAV_2_MOBITZ_2"),
            ("BAV du deuxième degré de type II", "BAV_2_MOBITZ_2"),
            ("BAV II Mobitz I", "BAV_2_MOBITZ_1"),
            ("Mobtiz 1", "BAV_2_MOBITZ_1"),
            ("Moblitz I", "BAV_2_MOBITZ_1"),
            ("bav III", "BAV_COMPLET"),
            ("BAV 2 2/1", "BAV_2_POUR_1"),
            ("BAV 2:1", "BAV_2_POUR_1"),
            ("BAV2/1", "BAV_2_POUR_1"),
            ("BAV haut grade", "BAV_DE_HAUT_GRADE"),
            ("BAV", BAV),
            ("2/1", "2_1"),
            ("échaPpemeNt", "ECHAPPEMENT"),
            ("rythme d’e\u0301chappement jonctionnel", "RYTHME_D_ECHAPPEMENT_JONCTIONNEL"),
            ("Flutter atrial typique", "FLUTTER_DROIT_TYPIQUE"),
            ("flutter atrial", "FLUTTER_ATRIAL"),
            ("TJ", "TACHYCARDIE_JONCTIONELLE"),
            ("P >120ms", "ONDE_P_PROLONGEE"),
            ("P mitrale", "ONDE_P_ANORMALE"),
            ("T négatives", "ONDE_T_NEGATIVE"),
            ("onde delta", "ONDE_DELTA"),
        ]:
            with self.subTest(value):
                self.assertEqual(self.claims(value), [(concept, "present")])

    def test_observations_do_not_imply_a_diagnosis(self):
        self.assertEqual(self.claims("Tachycardie à QRS larges"), [
            ("TACHYCARDIE", "present"), ("QRS_LARGE", "present")])
        self.assertEqual(self.claims("Pas de FA."), [(FA, "absent")])
        self.assertEqual(self.claims("pas d’onde P, QRS fins"),
                         [("ABSENCE_D_ONDE_P", "present"), ("QRS_FINS", "present")])
        self.assertNotIn(("ECG_NORMAL", "present"), self.claims("ECG normal sauf une ESV"))
        self.assertNotIn(("ECG_NORMAL", "present"), self.claims("ECG sans anomalie de conduction"))
        self.assertNotIn(("HYPERTROPHIE_VENTRICULAIRE_GAUCHE", "present"),
                         self.claims("Indice de Sokolow < 35 mm"))
        self.assertEqual(self.claims("PR fixe, onde P non conduite"), [
            ("ABSENCE_D_ALLONGEMENT_DE_L_INTERVALLE_PR", "present"), ("UNE_ONDE_P_BLOQUEE", "present")])

    def test_lists_and_boundaries(self):
        expected = [(FA, "absent"), (TV, "absent"), (BAV, "absent")]
        self.assertEqual(self.claims("Pas de FA, de TV ou de BAV"), expected)
        self.assertEqual(self.claims("Ni FA ni TV ni BAV, QRS fins"), expected + [("QRS_FINS", "present")])
        self.assertEqual(self.claims("Pas de FA mais TV"), [(FA, "absent"), (TV, "present")])
        self.assertEqual(self.claims("FA. TV exclue."), [(FA, "present"), (TV, "absent")])
        self.assertEqual(self.claims("Pas de FA. TV"), [(FA, "absent"), (TV, "present")])
        self.assertEqual(self.claims("FA, puis pas de FA. FA ?"),
                         [(FA, "present"), (FA, "absent"), (FA, "hypothese")])

    def test_revisions_and_negation_scope(self):
        for text, revised in [("FA. Je corrige, pas de FA.", True), ("FA. Pas de FA.", False)]:
            claims = extract(text, self.onto)
            self.assertEqual(len(claims), 2)
            self.assertEqual(bool(claims[0].get("superseded")), revised)
            self.assertEqual(claims[1]["status"], "absent")
        self.assertIn((FA, "present"), self.claims("Rythme non sinusal, FA rapide"))
        self.assertIn(("ABSENCE_D_ALLONGEMENT_DE_L_INTERVALLE_PR", "present"),
                      self.claims("PR à 185 ms constant"))

    def test_uncertainty(self):
        self.assertEqual(self.claims("FA ou TV ?"), [(FA, "hypothese"), (TV, "hypothese")])
        for wording in ("FA probable", "Suspicion de FA", "Je n’exclus pas une FA",
                        "FA non exclue", "FA ?", "Compatible avec une FA"):
            with self.subTest(wording):
                self.assertEqual(self.claims(wording), [(FA, "hypothese")])
        self.assertEqual(self.claims("Compatible avec un BAV 2 Moblitz 1"),
                         [("BAV_2_MOBITZ_1", "hypothese")])

    def test_no_implicit_normality_and_no_ambiguous_label(self):
        self.assertEqual(self.claims("Pas de FA. ECG normal."), [(FA, "absent"), ("ECG_NORMAL", "present")])
        self.assertEqual(self.claims("FAIBLE, TVX, bluffant"), [])
        self.assertEqual(extract("Terme", {"X": {"concept_name": "terme"},
                                           "Y": {"concept_name": "Terme"}}), [])
        self.assertEqual(extract("FA", {}), [])

    def test_preserve_st_polarity(self):
        self.assertEqual(self.claims("ST+, ST−"), [
            ("COURANT_DE_LESION_SOUS_EPICARDIQUE", "present"),
            ("COURANT_DE_LESION_SOUS_ENDOCARDIQUE", "present")])
        self.assertFalse(any(cid.startswith("COURANT_DE_LESION") for cid, _ in self.claims("ST-T")))
        self.assertNotEqual(self.claims("SCA ST+"), self.claims("SCA ST-"))


if __name__ == "__main__":
    unittest.main()
