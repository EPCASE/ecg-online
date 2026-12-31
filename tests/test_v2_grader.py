"""Contrats du barème expérimental, uniquement sur des entrées synthétiques."""
import unittest

from edu_v2 import rules as r
from edu_v2.grader import Grader


class TestGrader(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.grader = Grader()

    def frozen(self, case, *assertions):
        """Injection de concepts afin d'isoler le score de l'extraction lexicale."""
        claims = [{"id": a, "status": "present"} if isinstance(a, str)
                  else {"id": a[0], "status": a[1]} for a in assertions]
        return self.grader.grade(case, "", evidence=claims)

    def test_denial_does_not_assert_normality(self):
        for case in (3, 8):
            for text in ("Pas de FA.", "Pas de BAV complet.", "Pas d’ECG normal."):
                with self.subTest(case=case, text=text):
                    result = self.grader.grade(case, text)
                    self.assertEqual(result["v2"], 0)
                    self.assertEqual(result["diagnostic"], 0)
            self.assertEqual(self.grader.grade(case, "ECG normal et absence d’ischémie.")["v2"], 100)
            discordance = self.grader.grade(case, "ECG normal. FA.")
            self.assertEqual(discordance["v2"], 40)
            self.assertTrue(discordance["review"])

    def test_descriptive_credit_without_normality_conclusion(self):
        text = "Rythme sinusal. PR normal. QRS fins. Repolarisation normale."
        result = self.grader.grade(3, text)
        self.assertEqual(result["diagnostic"], 0)
        self.assertEqual(result["credit_descriptif"], 40)
        self.assertEqual(result["v2"], 40)
        complete = self.grader.grade(3, text + " ECG normal.")
        self.assertEqual(complete["credit_descriptif"], 0)
        self.assertEqual(complete["before_cap"], 100)

    def test_no_extraction_is_abstention_not_zero(self):
        for result in (self.grader.grade(28, "?"), self.frozen(28, "UNKNOWN"),
                       self.frozen(28, (r.COMPLETE, "unknown")),
                       self.grader.grade(28, "BAV complet", evidence=[])):
            self.assertIsNone(result["v2"])
            self.assertTrue(result["review"])
        self.assertEqual(self.frozen(28, "BRADYCARDIE")["v2"], 0)
        self.assertEqual(self.frozen(37, "QRS_FINS")["v2"], 0)

    def test_no_credit_for_misaligned_quote(self):
        claim = {"id": r.TV, "status": "present", "quote": "TV", "start": 0, "end": 2}
        with self.assertRaises(ValueError):
            self.grader.grade(48, "FA", evidence=[claim])

    def test_alternating_bundle_branch_block_does_not_exclude_its_components(self):
        text = "Bloc de branche alternant. BBD complet et BBG complet."
        result = self.grader.grade(14, text, phase="mastery", pathway="wide-qrs-sinus", hints=0)
        self.assertEqual(result["v2"], 100)
        self.assertFalse(result["errors"])
        self.assertEqual(result["mastery_result"]["state"], "passed")
        right_only = self.frozen(14, r.RIGHT + "_COMPLET")
        self.assertIn(r.RIGHT + "_COMPLET", right_only["errors"])
        self.assertLessEqual(right_only["v2"], 40)

    def test_mobitz_grade_separates_diagnosis_and_arguments(self):
        for n, diagnosis, supports, opposes in ((24, r.M1, r.PROG, r.FIXED),
                                                 (25, r.M2, r.FIXED, r.PROG)):
            with self.subTest(case=n):
                self.assertEqual(self.frozen(n, diagnosis)["v2"], 70)
                self.assertEqual(self.frozen(n, diagnosis, supports)["v2"], 85)
                self.assertEqual(self.frozen(n, diagnosis, supports, r.BLOCK)["v2"], 100)
                conflict = self.frozen(n, diagnosis, opposes, r.BLOCK)
                self.assertEqual(conflict["before_cap"], 85)
                self.assertEqual(conflict["v2"], 40)
                self.assertTrue(conflict["review"])
        self.assertEqual(self.grader.grade(25, "BAV2 M2. PR fixe. Onde P bloquée.")["v2"], 100)

    def test_two_to_one_is_not_automatically_high_grade(self):
        self.assertFalse(self.grader.is_a(r.TWO, r.HIGH))
        self.assertEqual(self.frozen(26, r.TWO)["v2"], 70)
        self.assertEqual(self.frozen(26, r.TWO, "2_1")["v2"], 100)
        self.assertLessEqual(self.frozen(27, r.TWO)["v2"], 40)
        self.assertEqual(self.frozen(27, r.HIGH)["v2"], 100)
        result = self.grader.grade(26, "BAV complet. Un QRS pour deux ondes P.")
        self.assertEqual(result["argument"], 1)
        self.assertLessEqual(result["v2"], 40)
        self.assertTrue(result["review"])

    def test_bav_complete_generic_escape_suffices_for_mastery(self):
        options = dict(phase="mastery", pathway="bav-foundations", hints=0)
        for text, points, state in (
            ("BAV complet.", 70, "failed"),
            ("BAV complet et dissociation AV.", 85, "failed"),
            ("BAV complet avec rythme d’échappement.", 85, "passed"),
            ("BAV III. Dissociation AV. Échappement jonctionnel.", 100, "passed"),
        ):
            with self.subTest(text=text):
                result = self.grader.grade(28, text, **options)
                self.assertEqual(result["v2"], points)
                self.assertEqual(result["mastery_result"]["state"], state)

    def test_no_vt_from_nonspecific_signs(self):
        self.assertEqual(self.grader.grade(48, "Tachycardie à QRS larges.")["v2"], 0)
        self.assertEqual(self.frozen(48, r.DISSOC)["v2"], 30)
        self.assertEqual(self.grader.grade(48, "TV avec probable capture.")["v2"], 70)
        for sign in ("CAPTURE_SUPRAVENTRICULAIRE", r.DISSOC):
            self.assertEqual(self.frozen(48, r.TV, sign)["v2"], 100)

    def test_one_credit_per_argument_preserves_occurrences(self):
        duplicates = self.frozen(48, r.TV, r.TV, r.DISSOC, r.DISSOC, "CAPTURE_SUPRAVENTRICULAIRE")
        self.assertEqual(len(duplicates["evidence"]), 5)
        self.assertEqual(len(duplicates["arguments"]), 1)
        self.assertEqual(duplicates["before_cap"], 100)
        self.assertEqual(self.frozen(24, r.M1, r.BLOCK, r.BLOCK)["v2"], 85)

    def test_conflicting_polarities_do_not_depend_on_order(self):
        items = [r.COMPLETE, (r.COMPLETE, "absent")]
        for claims in (items, items[::-1]):
            result = self.frozen(28, *claims)
            self.assertEqual(result["diagnostic"], 0)
            self.assertTrue(result["review"])
            self.assertTrue(result["issues"])

    def test_strongest_exclusion_caps_once_and_feedback_agrees(self):
        for extra, cap in ((["MIROIR"], 40), ([r.STEMI], 70),
                           (["MIROIR", "MIROIR", r.STEMI], 40)):
            result = self.frozen(57, "MYOCARDITE", r.ST_UP, *extra)
            self.assertEqual(result["before_cap"], 100)
            self.assertEqual(result["cap"], cap)
            self.assertEqual(result["v2"], cap)
            self.assertTrue(result["review"])
            self.assertNotIn("sont retrouvés", result["feedback"])
        denied = self.frozen(57, "MYOCARDITE", r.ST_UP, ("MIROIR", "absent"))
        self.assertFalse(denied["errors"])
        self.assertEqual(denied["v2"], 100)

    def test_st_elevation_exception_is_local_and_never_overrides_denial(self):
        local = self.frozen(58, r.ST_UP)
        self.assertEqual(local["v2"], 100)
        self.assertEqual(local["decisions"][0]["source"], r.ST_UP)
        self.assertNotIn(r.STEMI, [e["id"] for e in local["evidence"]])
        self.assertEqual(self.frozen(58, r.ST_UP, (r.STEMI, "absent"))["v2"], 0)
        self.assertEqual(self.frozen(58, (r.ST_UP, "hypothese"))["v2"], 0)
        self.assertEqual(self.frozen(62, r.ST_UP)["v2"], 50)
        self.assertEqual(self.frozen(57, r.ST_UP)["v2"], 50)
        self.assertNotIn(r.STEMI, self.frozen(53, r.ST_UP)["errors"])

    def test_all_contracts_keep_one_decision_per_target(self):
        self.assertEqual(set(self.grader.rubrics), set(range(1, 76)))
        for case, (targets, _, _, _) in self.grader.rubrics.items():
            with self.subTest(case=case):
                result = self.frozen(case, *targets, *targets)
                self.assertEqual(len(result["decisions"]), len(set(targets)))
                self.assertLessEqual(result["before_cap"], 100)
                self.assertLessEqual(result["v2"], result["cap"])


if __name__ == "__main__":
    unittest.main()
