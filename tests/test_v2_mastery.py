"""Contrôles du rejeu autonome sur les configurations de l'application."""
import os
from pathlib import Path
import unittest

from edu_v2.mastery import evaluate

ROOT = Path(os.environ.get("EDU_V2_ROOT", Path(__file__).resolve().parents[1]))
BAV = ("BAV_COMPLET", "BAV complet")
ESCAPE = ("RYTHME_D_ECHAPPEMENT_JONCTIONNEL", "échappement jonctionnel")
TV = ("TACHYCARDIE_VENTRICULAIRE", "TV")
CAPTURE = ("CAPTURE_SUPRAVENTRICULAIRE", "capture")
AV = ("DISSOCIATION_ATRIO_VENTRICULAIRE", "dissociation AV")
RIGHT = ("BLOC_DE_BRANCHE_DROIT_COMPLET", "BBD complet")
LEFT = ("BLOC_DE_BRANCHE_GAUCHE_COMPLET", "BBG complet")


def run_trial(*claims, case=28, path="bav-foundations", phase="mastery",
              hints=0, score=100, blocked=False, prefix="", offset=0):
    text, evidence = prefix, []
    for cid, quote, *status in claims:
        start = len(text)
        text += quote + ". "
        evidence.append({"id": cid, "status": status[0] if status else "present",
                         "start": start + offset, "end": start + len(quote),
                         "quote": quote, "method": "test"})
    return evaluate(ROOT, case, path, phase, hints, evidence, score, blocked, text)


class TestMastery(unittest.TestCase):
    def test_requires_both_diagnosis_and_escape(self):
        self.assertEqual(run_trial(BAV)["missing"], ["ECHAPPEMENT"])
        self.assertEqual(run_trial(BAV, ESCAPE, score=75)["state"], "passed")
        self.assertEqual(run_trial(BAV, ESCAPE, score=74)["state"], "failed")
        for polarity in "hypothese", "absent":
            self.assertEqual(run_trial(BAV, (*ESCAPE, polarity))["state"], "failed")

    def test_p5_accepts_escape_family_but_not_its_qualifiers(self):
        generic = ("ECHAPPEMENT", "échappement")
        ventricular = ("ECHAPPEMENT_VENTRICULAIRE", "échappement ventriculaire")
        for claim in (generic, ESCAPE, ventricular):
            trial = run_trial(BAV, claim)
            self.assertEqual(trial["state"], "passed")
            self.assertEqual(trial["escape_evidence"], [claim[0]])
            self.assertEqual(trial["policy"], "P5-2026-10-28")
        self.assertEqual(run_trial(BAV, ("BRADYCARDIE", "bradycardie"))["state"], "failed")
        self.assertEqual(run_trial(BAV, (*generic, "hypothese"))["state"], "failed")
        self.assertEqual(run_trial(BAV, (*generic, "absent"), ESCAPE)["state"], "review")

    def test_unknown_conflict_or_invalid_anchor(self):
        for kwargs in ({"blocked": True}, {"offset": 1}, {"score": None}, {"hints": None}):
            self.assertEqual(run_trial(BAV, ESCAPE, **kwargs)["state"], "review")
        self.assertEqual(run_trial(BAV, ESCAPE, (*BAV, "absent"))["state"], "review")

    def test_excludes_assisted_formative_or_wrong_path(self):
        for kwargs in ({"hints": 1}, {"phase": "guided"}, {"path": ""},
                       {"path": "fa-flutter"}, {"path": "fa-flutter", "case": 42}):
            self.assertEqual(run_trial(BAV, ESCAPE, **kwargs)["state"], "na")

    def test_requires_affirmative_alternation_as_well_as_morphologies(self):
        spec = dict(case=14, path="wide-qrs-sinus")
        for phrase in ("Bloc de branche alternant. ", "Alternance entre BBD et BBG. "):
            self.assertEqual(run_trial(RIGHT, LEFT, prefix=phrase, **spec)["state"], "passed")
        for phrase in ("", "Pas de bloc alternant. ", "Absence de bloc de branche alternant. ",
                       "Bloc alternant ? ", "Probable bloc alternant. "):
            self.assertEqual(run_trial(RIGHT, LEFT, prefix=phrase, **spec)["state"], "failed")
        self.assertEqual(run_trial(RIGHT, prefix="Bloc alternant. ", **spec)["state"], "failed")

    def test_requires_structured_sign_and_explicit_tv(self):
        spec = dict(case=48, path="wide-complex-tachycardias")
        for sign in CAPTURE, AV:
            self.assertEqual(run_trial(TV, sign, **spec)["state"], "passed")
        for sign in ((*CAPTURE, "hypothese"), (*CAPTURE, "absent"),
                     ("PERTE_DE_CAPTURE", "perte de capture")):
            self.assertEqual(run_trial(TV, sign, **spec)["state"], "failed")
        self.assertEqual(run_trial(TV, prefix="capture. ", **spec)["state"], "failed")
        self.assertEqual(run_trial(CAPTURE, **spec)["state"], "failed")

    def test_visible_answer_requires_review(self):
        hvd = ("HYPERTROPHIE_VENTRICULAIRE_DROITE", "HVD")
        result = run_trial(hvd, case=7, path="normal-and-hypertrophy")
        self.assertEqual(result["state"], "review")
        self.assertEqual(result["exposed"], [hvd[0]])

    def test_hint_metadata_is_distinct_from_actual_use(self):
        spec = dict(case=57, path="embolism-and-pericardium")
        claim = ("MYOCARDITE", "myocardite")
        self.assertTrue(run_trial(claim, **spec)["hints_config_conflict"])
        self.assertEqual(run_trial(claim, hints=1, **spec)["state"], "na")

    def test_sinus_diagnosis_with_no_step_requirements(self):
        spec = dict(case=40, path="regular-narrow-tachycardias")
        self.assertEqual(run_trial(("TACHYCARDIE", "tachycardie"), **spec)["state"], "failed")
        self.assertEqual(run_trial(("TACHYCARDIE_SINUSALE", "tachycardie sinusale"),
                                   **spec)["state"], "passed")


if __name__ == "__main__":
    unittest.main()
