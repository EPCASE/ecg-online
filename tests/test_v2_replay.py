"""Rejeu isolé et sélection, à partir de petits exemples construits."""
import unittest
from edu_v2.grader import Grader
from edu_v2.rules import check_required
from edu_v2.replay import selection, summary, run_v1


class ReplayTest(unittest.TestCase):
    def test_isolate_rules(self):
        g = Grader()
        text = "Tachycardie à QRS larges"
        e = g.grade(48, text)
        old = run_v1([(48, [[a["id"], a["status"]] for a in e["evidence"]])])
        self.assertEqual(old[0]["score"], 100)
        self.assertEqual(old[0]["items"][0]["how"], "requires")
        self.assertEqual(e["v2"], 0)

    def test_first_attempt_precedes_status_filter(self):
        def row(n, case=3, status="SUCCESS", version="neuro-v1.3"):
            return dict(line=n, horodatage="2026-01-01", cas=case, session="test", reponse="ECG normal",
                        pipeline_version=version, resolution_status=status)
        rows = [row(1, version=""), row(2, status="ERROR"), row(3), row(4, case=8)]
        selected = [r["line"] for r, why in selection(rows[::-1]) if not why]
        self.assertEqual(selected, [4])

    def test_abstention_excluded_from_comparison(self):
        s = summary([dict(v1=0, v2=None, paired=0), dict(v1=50, v2=70, paired=80, category="x")])
        self.assertEqual((s["pairs"], s["no_pair"], s["up"], s["means"]["v2"]), (1, 1, 1, 70))

    def test_release_gate(self):
        check_required({1: ([], [], {}, [])})
        with self.assertRaisesRegex(ValueError, "ECG 99"):
            check_required({99: ([], [], {}, ["Cible non résolue"])})
