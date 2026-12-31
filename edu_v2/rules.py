"""Règles expérimentales. Les fichiers du référentiel partagé restent inchangés."""
from collections import deque

M1, M2, TWO = "BAV_2_MOBITZ_1", "BAV_2_MOBITZ_2", "BAV_2_POUR_1"
PROG, FIXED = "ALLONGEMENT_PROGRESSIF_DE_L_INTERVALLE_PR", "ABSENCE_D_ALLONGEMENT_DE_L_INTERVALLE_PR"
BLOCK, COMPLETE = "UNE_ONDE_P_BLOQUEE", "BAV_COMPLET"
TV, FA, FLUTTER = "TACHYCARDIE_VENTRICULAIRE", "FIBRILLATION_ATRIALE", "FLUTTER_ATRIAL"
ESCAPE, DISSOC = "ECHAPPEMENT", "DISSOCIATION_ATRIO_VENTRICULAIRE"
HIGH, NORMAL = "BAV_DE_HAUT_GRADE", "ECG_NORMAL"
RIGHT, LEFT = "BLOC_DE_BRANCHE_DROIT", "BLOC_DE_BRANCHE_GAUCHE"
STEMI = "SYNDROME_CORONARIEN_A_LA_PHASE_AIGUE_AVEC_SUS_DECALAGE_DU_SEGMENT_ST"
ST_UP = "COURANT_DE_LESION_SOUS_EPICARDIQUE"
# Un groupe = une observation à rechercher, l'un des IDs du groupe suffit.
# Grille expérimentale, sans modifier la correction des autres exercices.
NORMAL_AXES = [("rythme sinusal",("RYTHME_SINUSAL",)),("conduction décrite comme normale",("PR_NORMAL","PAS_DE_TROUBLES_DE_LA_CONDUCTION")),
               ("QRS fins ou normaux",("QRS_FINS","QRS_NORMAL")),("repolarisation normale",("PAS_D_ANOMALIE_DE_LE_REPOLARISATION",))]
ARGUMENTS = {
    24: [("allongement progressif du PR", (PROG,)), ("P non conduite", (BLOCK,))],
    25: [("PR stable autour du bloc", (FIXED,)), ("P non conduite", (BLOCK,))],
    26: [("rapport de conduction 2/1 décrit séparément", ("2_1",))],
    28: [("dissociation atrioventriculaire", (DISSOC,)), ("échappement", (ESCAPE,))],
    37: [("irrégularité", ("IRREGULIER",)),
         ("absence de P ou trémulation de la ligne de base", ("ABSENCE_D_ONDE_P","TREMULATION_DE_LA_LIGNE_DE_BASE"))],
    48: [("dissociation AV ou capture", (DISSOC, "CAPTURE_SUPRAVENTRICULAIRE"))],
}
# Exceptions au calcul hiérarchique. Un signe associé n'est pas une inclusion.
PARENTS = {TWO: ("BLOC_AURICULO_VENTRICULAIRE",)}
CONFLICTS = ((M1, M2), (M1, TWO), (M2, TWO), ("BAV_DE_TYPE_1", TWO),
             (FA, FLUTTER), (TV, "TACHYCARDIE_JONCTIONELLE"))
NEUTRAL = {"RYTHME_SINUSAL", "VOLTAGE_DU_QRS_NORMAL"}
FAMILIES = {"BLOC_AURICULO_VENTRICULAIRE", "BAV", "BLOC_DE_BRANCHE",
            "FLUTTER_ATRIAL", "TACHYCARDIE_JONCTIONELLE", "TACHYCARDIE_VENTRICULAIRE"}
# Arbitrages documentés du 28/10, appliqués par surcouche en mémoire.
EXTRA = {24:(RIGHT+"_COMPLET","BLOC_FASCICULAIRE_ANTERIEUR_GAUCHE"),
         25:(RIGHT+"_COMPLET","BLOC_FASCICULAIRE_ANTERIEUR_GAUCHE"),
         28:(ESCAPE,),39:("HYPERTROPHIE_VENTRICULAIRE_GAUCHE",),52:(FA,)}
# Les exceptions sont fermées. Ne jamais inverser automatiquement un "requires".
SUFFICIENT = {"DYSFONCTION_SINUSALE":{"BLOC_SINO_ATRIAL"},
              "BAV_DE_TYPE_1":{"PR_ALLONGE"}, "ASPECT_DE_BRUGADA":{"SYNDROME_DE_BRUGADA"}}

def hierarchy(concepts):
    result = {}
    for cid in concepts:
        queue, seen = deque([(cid, 0)]), {}
        while queue:
            node, n = queue.popleft()
            if node in seen:
                continue
            seen[node] = n
            for parent in PARENTS.get(node, concepts[node].get("parents", [])):
                if parent not in concepts:
                    raise ValueError(f"Unknown parent {parent}")
                queue.append((parent, n + 1))
        result[cid] = seen
    return result


def rubric(case, source):
    def positives(kind):
        return list(dict.fromkeys(x["concept_id"] for x in source[kind] if x["statut"]=="present"))
    targets, descriptors = positives("validants"), positives("descripteurs")
    if set(targets)-NEUTRAL:
        descriptors.extend(c for c in targets if c in NEUTRAL)
        targets = [c for c in targets if c not in NEUTRAL]
    if case == 74:
        targets = ["ASPECT_DE_BRUGADA" if c=="SYNDROME_DE_BRUGADA" else c for c in targets]
    descriptors.extend(EXTRA.get(case, ()))
    if case == 53 and any("S1Q3" in p["label"] and p["role"]=="validant" for p in source["unresolved"]):
        targets.append("S1Q3")
    missing = [p["label"] for p in source["unresolved"] if p["role"]=="validant"
               and not (case==53 and "S1Q3" in p["label"])]
    exclusions = {p["concept_id"]:p["rang"] for p in source["exclusions"]}
    return list(dict.fromkeys(targets)), sorted(set(descriptors)), exclusions, missing


def check_required(rubrics):
    """Must pass before any promotion beyond offline review."""
    unresolved = [f"ECG {n} – {label}" for n, (_, _, _, labels) in rubrics.items() for label in labels]
    if unresolved:
        raise ValueError("Critères obligatoires à arbitrer\n" + "\n".join(unresolved))
