"""Isolated subprocess adapter. Replay the unchanged V1 at the concept boundary.

This module is a CLI worker. Never import it from the web server. The worker
substitutes model, search and logging hooks only in its own short-lived process.
"""
from pathlib import Path
import sys
import json
from types import SimpleNamespace
from unittest.mock import patch
def unavailable(*args, **kwargs):
    raise RuntimeError("Les appels externes sont désactivés pour cet audit.")


def initialise(root):
    # Aucune requête, aucun chargement de clé et aucune écriture du journal.
    sys.path[:0] = [str(root), str(root / "rag_pipeline")]
    sys.modules["openai"] = SimpleNamespace(OpenAI=unavailable)
    sys.modules["dotenv"] = SimpleNamespace(load_dotenv=unavailable)
    sys.modules["rank_bm25"] = SimpleNamespace(BM25Okapi=unavailable)
    sys.modules["hybrid_search"] = SimpleNamespace(
        HybridSearchEngine=lambda: SimpleNamespace(search_top_k=lambda term: [])
    )
    sys.modules["coherence_log"] = SimpleNamespace(log_candidate_pairs=lambda *a, **k: None)
    from app import neuro_grader, golden_config, abstention
    import candidate_report
    import coherence
    import ner_extractor
    import scoring_v3
    import semantic_layer
    import scoring_thresholds
    from pedagogical_feedback import _build_student_summary

    for module in (neuro_grader, golden_config, candidate_report, scoring_v3, coherence):
        if not Path(module.__file__).resolve().is_relative_to(root):
            raise RuntimeError(f"Module chargé en dehors du dépôt demandé : {module.__file__}")
    return SimpleNamespace(
        grader=neuro_grader, gold=golden_config, resolution=abstention,
        report=candidate_report, scoring=scoring_v3, ner=ner_extractor,
        semantic=semantic_layer, summary=_build_student_summary,
        threshold=scoring_thresholds.VALIDANT_FOUND_THRESHOLD_PCT,
    )


def evaluate(engine, number, entries):
    """Réinjecte les sorties ordonnées immédiatement avant le score V3."""
    ner, cr, grader = engine.ner, engine.report, engine.grader
    # Une clé par occurrence conserve les répétitions et leur ordre.
    claims = [ner.ClinicalEntity(terme_brut=str(i), statut=status, contexte_phrase="")
              for i, (_, status) in enumerate(entries)]
    extract = ner.NERExtraction(entites=claims)

    def match(term, *unused):
        cid = entries[int(term)][0] or "NONE"
        concept = engine.semantic.get_concept(cid) or {}
        return {"ontology_id": cid, "concept_name": concept.get("concept_name", ""),
                "method": "injection_controlee"}

    reports = []

    def capture(report):
        # Le contexte est capturé avant la prise en compte des exclusions.
        reports.append((report, engine.summary(report)))
        return None  # active le commentaire déterministe de repli

    with (patch.object(grader, "available", return_value=True),
          patch.object(grader, "_generate", cr.generate_candidate_report),
          patch.object(cr, "extract_clinical_terms", return_value=extract),
          patch.object(cr, "_fix_negation", side_effect=lambda entity: entity),
          patch.object(cr, "resolve_term_to_ontology", side_effect=match),
          patch.object(cr, "_lexical_backstop_ids", return_value=[]),
          patch.object(cr, "_get_inferencer", return_value=SimpleNamespace(infer=lambda *args: [])),
          patch.object(cr, "generate_pedagogical_feedback", side_effect=capture)):
        correction = grader.grade_neuro(number, "Assertions pré-extraites")
    if correction is None or correction.error or len(reports) != 1:
        raise RuntimeError(f"Échec du rejeu du cas {number} : {grader.last_skip_reason()}")
    report, context = reports[0]
    result = correction.to_dict()
    result["resolution"] = engine.resolution.classify(
        backend_used="neuro", primary_backend="neuro", corr=correction, skip_reason=None
    )
    return result, report, context



def run():
    engine=initialise(Path(__file__).resolve().parents[1])
    cache={}
    for line in sys.stdin:
        case, entries=json.loads(line)
        key=case,tuple(map(tuple,entries))
        if key not in cache:
            result,report,_ = evaluate(engine,case,entries)
            cache[key]=dict(score=result["score"],adequacy=result["score_adequation"],
                            safety=result["score_securite"],errors=[x["label"] for x in result["elements_errones"]],
                            items=[{"target":item.golden_name,"pct":item.score_pct,"how":item.match_type}
                                   for item in report.validant_details])
        print(json.dumps(cache[key]),flush=True)


if __name__=="__main__":
    run()
