"""Rejeu local d'une épreuve autonome. La décision ne modifie jamais la note.

Les clés historiques required_answer_concepts et required_result_concepts sont
cumulatives avec les critères de l'étape. Le résultat porte sur un seul essai.
"""
import json
from pathlib import Path
import re
import unicodedata


# Les étapes 40 et 48 omettent required_concepts. Exiger la conclusion de rang A
# déjà définie dans le barème afin qu'un signe isolé ne suffise pas.
_DIAGNOSIS = {40: "TACHYCARDIE_SINUSALE", 48: "TACHYCARDIE_VENTRICULAIRE"}


def _escape_family(concepts):
    """Descendants d'ECHAPPEMENT uniquement. Les qualificatifs ne suffisent pas."""
    family = {"ECHAPPEMENT"}
    queue = list(family)
    while queue:
        for cid in concepts[queue.pop()].get("children", []):
            if cid not in family:
                family.add(cid)
                queue.append(cid)
    return family


def _norm(s):
    folded = unicodedata.normalize("NFD", s.lower())
    return " ".join(re.findall(r"[a-z0-9*]+", "".join(c for c in folded if not unicodedata.combining(c))))


def _affirmed(clause, term):
    """Garde lexicale pour l'alternance explicitement demandée au cas 14."""
    words = clause.split()
    parts = _norm(term).split()
    if not parts:
        return False
    for i in range(len(words) - len(parts) + 1):
        if not all(word.startswith(p[:-1]) if p.endswith("*") else word == p
                   for word, p in zip(words[i:], parts)):
            continue
        before = words[max(0, i - 5):i]
        after = words[i + len(parts):i + len(parts) + 3]
        if set(before) & {"pas", "ni", "sans", "non", "aucun", "aucune", "absence",
                          "exclure", "doute", "hypothese", "possible", "suspecte",
                          "probable", "probablement", "envisager", "risque"}:
            continue
        if any(re.match("absen|dout|ecart|elimin|exclu|improbabl|rejet|possibl|probabl|non$", w) for w in after):
            continue
        return True
    return False


def _matches(groups, values, *, verbatim):
    """ET de groupes de variantes, composées éventuellement de plusieurs mots."""
    def match(value, variant):
        if isinstance(variant, list):
            return bool(variant) and all(match(value, term) for term in variant)
        if not isinstance(variant, str) or not variant.strip():
            return False
        # Un identifiant exact empêche « perte de capture » de valider « capture ».
        return _affirmed(value, variant) if verbatim else value == _norm(variant)

    return isinstance(groups, list) and all(
        isinstance(group, list) and any(match(v, variant) for v in values for variant in group)
        for group in groups
    )


def _proof(item, text):
    quote = item.get("quote")
    start, end = item.get("start"), item.get("end")
    return (isinstance(quote, str) and bool(quote.strip()) and
            type(start) is int and type(end) is int and
            0 <= start < end <= len(text) and text[start:end] == quote)


def _forms(concept):
    return {_norm(t) for t in (concept["concept_name"], *concept.get("synonymes", []))}


def evaluate(root: Path, case: int, step_path: str, phase: str, hints: int | None,
             evidence: list[dict], score: int | None, blocked: bool, text: str) -> dict:
    """'na' hors épreuve, 'review' si indécidable, sinon 'passed' ou 'failed'.

    Le nombre d'indices doit être renseigné explicitement. Dans pathway.js une
    étape mastery soumet directement le texte sans passer par renderGuidedStage.
    Le drapeau allow_hints contradictoire est tracé séparément du recours réel.
    """
    details = {}

    def result(state, reason):
        return {"state": state, "reason": reason, **details}

    if phase != "mastery" or not step_path:
        return result("na", "Hors test autonome identifié.")
    if type(hints) is not int or hints < 0:
        return result("review", "Nombre d’indices inconnu ou incohérent.")
    if hints:
        return result("na", "Réponse aidée, exclue de la validation autonome.")
    frontend = Path(root) / "frontend"
    try:
        index = json.loads((frontend / "pathways.json").read_text(encoding="utf-8"))
        entries = [p for p in index["pathways"] if p["id"] == step_path]
        if len(entries) != 1:
            return result("na", "Parcours absent ou ambigu.")
        # Ne jamais construire un chemin à partir d'une valeur du fichier des copies.
        path = frontend / Path(entries[0]["config_url"]).name
        config = json.loads(path.read_text(encoding="utf-8"))
        steps = [s for s in config["cases"] if s["num"] == case and s["phase"] == phase]
        if config["id"] != step_path or len(steps) != 1:
            return result("na", "Étape autonome absente ou ambiguë dans ce parcours.")
        step, rules = steps[0], config["mastery"]
        if case in (42, 43, 44) or step.get("formative_only") or step.get("qcm"):
            return result("na", "Exercice de raisonnement différentiel ou formatif.")
        concepts = json.loads((Path(root) / "rag_pipeline/data/ontology_v2.json")
                              .read_text(encoding="utf-8"))["concepts"]
        threshold = rules["diagnostic_threshold"]
        required = list(step.get("required_concepts", []))
        # Arbitrage pédagogique P5 du 28/10. Le test porte sur la reconnaissance
        # de l'échappement, sans exiger d'en préciser le niveau. Conserver intact
        # le fichier historique et tracer cette dérogation au contrat initial.
        if case == 28 and step_path == "bav-foundations":
            required = [cid for cid in required if cid != "RYTHME_D_ECHAPPEMENT_JONCTIONNEL"]
            required = list(dict.fromkeys([*required, "BAV_COMPLET", "ECHAPPEMENT"]))
            details["policy"] = "P5-2026-10-28"
        if case in _DIAGNOSIS and _DIAGNOSIS[case] not in required:
            required.append(_DIAGNOSIS[case])
        if ((case == 14 and not rules.get("required_answer_concepts"))
                or (case == 48 and not rules.get("required_result_concepts"))):
            return result("review", "Critère discriminant manquant dans la configuration.")
        unsafe = set(step.get("unsafe_errors", []))
        if (not required or not set(required).union(unsafe) <= concepts.keys()
                or unsafe.intersection(required) or type(threshold) not in (int, float)
                or not 0 < threshold <= 100):
            return result("review", "Critères obligatoires, exclusions ou seuil incohérents.")
        visible = " " + _norm(step.get("step_title", "") + " " + step.get("objective", "")) + " "
        visible = visible.replace("aspect ecg ", "aspect ")
        exposed = [cid for cid in required if any(
            len(term) >= 3 and f" {term} " in visible for term in _forms(concepts[cid]))]
    except (OSError, KeyError, TypeError, ValueError, AttributeError):
        return result("review", "Configuration ou ontologie illisible.")
    details.update(threshold=threshold, required=required, exposed=exposed,
                   hints_config_conflict=step.get("allow_hints") is not False)
    statuses = {}
    for item in evidence:
        if item.get("id") in concepts and _proof(item, text):
            statuses.setdefault(item["id"], set()).add(item.get("status"))
    positive = {cid for cid, values in statuses.items() if "present" in values}
    conflicts = sorted(cid for cid in positive if "absent" in statuses[cid])
    satisfied = positive.copy()
    if details.get("policy") == "P5-2026-10-28":
        matches = positive & _escape_family(concepts)
        details["escape_evidence"] = sorted(matches)
        if matches:
            satisfied.add("ECHAPPEMENT")
            if "absent" in statuses.get("ECHAPPEMENT", ()) and "ECHAPPEMENT" not in conflicts:
                conflicts.append("ECHAPPEMENT")
    missing = [cid for cid in required if cid not in satisfied]
    errors = sorted(unsafe & positive)
    clauses = [_norm(s) for s in re.split(r"[.;!\n]|\bmais\b", text, flags=re.I) if "?" not in s]
    values = {_norm(cid) for cid in positive}
    for cid in positive:
        values.update(_forms(concepts[cid]))
    answer_ok = _matches(rules.get("required_answer_concepts", []), clauses, verbatim=True)
    structured_ok = _matches(rules.get("required_result_concepts", []), values, verbatim=False)
    details.update(missing=missing, unsafe=errors, conflicts=conflicts,
                   answer_matched=answer_ok, result_matched=structured_ok)
    if blocked or conflicts or type(score) not in (int, float) or not 0 <= score <= 100:
        return result("review", "Décision de correction incertaine, contradictoire ou bloquée.")
    if exposed:
        return result("review", "Le titre ou l’objectif affiché contient un élément attendu.")
    if not statuses and score >= threshold:
        return result("review", "Aucune preuve vérifiable dans le texte de la réponse.")
    reasons = []
    if errors:
        reasons.append("Élément incompatible affirmé (" +
                       ", ".join(concepts[c]["concept_name"] for c in errors) + ").")
    if missing:
        reasons.append("Éléments non affirmés ou non retrouvés (" +
                       ", ".join(concepts[c]["concept_name"] for c in missing) + ").")
    if not answer_ok:
        reasons.append("Formulation affirmative attendue non retrouvée dans la réponse.")
    if not structured_ok:
        reasons.append("Signe discriminant exigé non retrouvé parmi les affirmations.")
    if score < threshold:
        reasons.append(f"Note inférieure au seuil de {threshold}/100.")
    if reasons:
        return result("failed", " ".join(reasons))
    return result("passed", "Seuil atteint et critères retrouvés sans indice déclaré.")
