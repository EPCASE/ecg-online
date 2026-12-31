"""French, case-blind extraction for offline comparisons.

No labels, thresholds, or expected answers are passed to this module. Offsets
index the original Python string, end exclusive. The quote is the matching
mention. Its polarity can depend on the surrounding words. Repeated mentions,
including disagreements, are intentionally retained. This is a baseline,
not a clinical parser or a substitute for the production model.
"""
from functools import lru_cache
import re
import unicodedata


def _fold(s):
    return "".join(ch for ch in unicodedata.normalize("NFKD", s.lower())
                   if not unicodedata.combining(ch)).replace("œ", "oe")


# Tokenise before removing accents to preserve offsets. Keep numerical ratios,
# comparators and ST polarity distinct. Letters and digits split in BAV2M1.
_WORD = re.compile(r"(?:[^\W\d_][\u0300-\u036f]*)+|\d+|[+<>≤≥=:;/?,.!\n−-]")
_DASH = re.compile("[‐‑‒–—−]")


def _tokens(text):
    prev = ""
    for word in _WORD.finditer(_DASH.sub("-", text)):
        token = _fold(word.group())
        if token == "-" and (prev != "st" or text[word.end():word.end()+1].lower() == "t"):
            continue
        if token == ":" and prev in ("1", "2", "3", "4"):
            token = "/"
        yield token, word.start(), word.end()
        prev = token


# Explicit variants, never a diagnosis derived from isolated findings.
_ALIASES = {
    "ARYTHMIE_SINUSALE": "arythmie sinusal|arythmie respiratoire|arythmie sinusale respiratoire",
    "STIMULATION_ATRIALE": "stimulation atrial|stimulation auriculaire",
    "TRIGEMINISME_VENTRICULAIRE": "extrasystole trigéminée ventriculaire|extrasystole trigéminé ventriculaire|extrasystoles ventriculaires trigéminées|trigéminisme d ESV",
    "BLOC_AURICULO_VENTRICULAIRE": "bloc AV|bav|bloc atrio ventriculaire|bloc auriculo ventriculaire",
    "BAV": "BAV II|BAV de type II|BAV du 2ème degré",
    "BAV_DE_TYPE_1": "BAV de type I|BAV 1er degré|BAV du 1e degré|BAV premier degré|BAV 1°",
    "BAV_COMPLET": "BAV complets|BAV de type 3|BAV type 3|BAV 3ème degré|BAV 3e degré|BAV du 3ème degré|BAV du 3e degré|BAV total|bloc AV complet|bloc AV de degré 3|BAV de type III",
    "BAV_DE_HAUT_GRADE": "BAV haut grade|BAV de haut degré|BAV avancé|bloc AV de haut degré|bloc AV de haut grade",
    "BAV_2_POUR_1": "BAV 2 de type 2/1|BAV de type 2/1|BAV II 2/1|BAV 2 2/1|BAV deux pour un|BAV du 2e degré 2/1|bloc AV 2 pour 1|bloc auriculo ventriculaire 2/1",
    "2_1": "une onde P sur deux conduite|une onde P sur 2 conduite|une onde P sur deux est conduite|un QRS pour deux ondes P|un QRS pour 2 ondes P|1 QRS pour 2 P|2 P pour 1 QRS",
    "BAV_2_MOBITZ_1": "Wenckebach|Wenckebach périodique|Wenckebach de Luciani|Wenkebach|Weckenbach|Wenckeback",
    "BLOC_DE_BRANCHE_ALTERNANT": "bloc de branche alterné|alternance BBD et BBG|alternance BBG et BBD|alternance BBG/BBD|alternance de BBD et de BBG",
    "BLOC_FASCICULAIRE_ANTERIEUR_GAUCHE": "hémi bloc antérieur gauche|HBA gauche|HB antérieur gauche",
    "INVERSION_D_ELECTRODES": "inversion des électrodes|inversion d électrode|inversion électrodes|électrodes inversées",
    "ARTEFACTE": "artéfact|tracé artéfacté|artefacté|arte fact|arte facts|artefact de tremblement",
    "TREMULATION_DE_LA_LIGNE_DE_BASE": "trémulation de la ligne de base|trémulations de la ligne de base",
    "SEQUELLE_DE_NECROSE": "séquelles de nécrose|séquelles d infarctus",
    "PAUSE": "pauses",
    "ONDE_P_NORMALE": "ondes P normales",
    "ONDE_P_AMPLE": "P ample|P pointue|ondes P amples",
    "ANTERO_SEPTAL": "antéroseptal|antéroseptale|antéro septale",
    "ALLONGEMENT_PROGRESSIF_DE_L_INTERVALLE_PR": (
        "allongement progressif du PR|augmentation progressive du PR|PR progressivement allongé|PR progressivement croissant|"
        "PR est progressivement allongé|PR s allonge progressivement|PR qui s allonge progressivement|PR qui augmente progressivement|"
        "PR augmente progressivement|PR de plus en plus long|PR croissant|allongement progressif de l espace PR"),
    "ABSENCE_D_ALLONGEMENT_DE_L_INTERVALLE_PR": (
        "PR stable|PR fixe et constant|PR qui reste fixe|PR qui reste constant|PR qui est constant|PR fixes|PR fixe|PR constant|PR identiques|PR constants|PR stables|PR inchangé|PR reste fixe|PR est fixe|"
        "PR est constant|PR non croissant|pas d allongement du PR|absence d allongement du PR|sans allongement du PR|"
        "sans allongement progressif du PR|absence d allongement progressif du PR|pas d allongement progressif du PR"),
    "PR_ALLONGE": "PR long|allongement du PR|PR est allongé|PR est prolongé",
    "ABSENCE_D_ONDE_P": (
        "absence d ondes P|sans P|pas d onde P|pas d ondes P|pas de P|absence de P|sans onde P|sans ondes P|"
        "aucune onde P|ondes P absentes|ondes P non visibles|pas d activité atriale visible|onde P non visible"),
    "ONDE_P_PRESENTE": "ondes P présentes|présence d ondes P|présence d une onde P",
    "UNE_ONDE_P_BLOQUEE": (
        "onde P non conduite|ondes P non conduites|onde P bloquée non suivie de QRS|P bloquée|P bloquées|P non conduite|P non conduites|"
        "onde P sans QRS|onde P non suivie de QRS|onde P non suivie d un QRS|onde P qui ne conduit pas|"
        "ondes P non suivies de QRS|onde P bloquée|blocage d une onde P"),
    "ONDE_T_NEGATIVE": "ondes T négatives|T négatives|T négative|T inversées",
    "DISSOCIATION_ATRIO_VENTRICULAIRE": (
        "dissociation des ondes P et QRS|dissociation des ondes P et des QRS|dissociation AV|dissociation A V|DAV|dissociation entre les ondes P et les QRS|dissociation entre P et QRS|dissociation entre les P et les QRS|dissociation auriculoventriculaire|"
        "dissociation complète AV|dissociation atrio ventriculaire complète|dissociation P QRS"),
    "RYTHME_D_ECHAPPEMENT_JONCTIONNEL": "échappement d origine jonctionnelle|échappement de type jonctionnel|échappement à l étage jonctionnel|rythme d origine jonctionnelle",
    "QRS_LARGE": "QRS larges|QRS sont larges|QRS élargis|QRS large|QRS élargies|QRS très larges",
    "QRS_FINS": "QRS étroits|QRS étroit|QRS fins|QRS minces",
    "ONDE_P_PROLONGEE": "P >120 ms|ondes P élargies|P élargie|P prolongée|P allongée|onde P allongée",
    "ONDE_P_ANORMALE": "P mitrale|onde P mitrale|ondes P mitrales|P bifide|onde P bifide|ondes P bifides",
    "ECHAPPEMENT": "échappements|échappement|échappement régulier",
    "FLUTTER_DROIT_TYPIQUE": "flutter atrial typique|flutter auriculaire typique|flutter atrial droit typique|flutter isthmo dépendant",
    "TACHYCARDIE_JONCTIONELLE": "TJ|tachy jonctionnelle",
    "QRS_NORMAL": "QRS normaux|QRS normaux en durée",
    "QT_LONG": "QTc allongé|QTc long|QTc prolongé|QT prolongé|allongement du QTc",
    "ECG_NORMAL": "ECG est normal|ECG dans les limites de la normale|ECG sans particularité|électrocardiogramme normal|ECG RAS|tracé sans anomalie",
    "RYTHME_SINUSAL": "rythme sinusale|activité sinusale|rythme sinusal|rythme est sinusal|rythme régulier sinusal",
    "RYTHME_REGULIER": "régulière|réguliers|régulières",
    "BRADYCARDIE": "brady|bradycarde",
    "TACHYCARDIE": "tachy|tachycarde",
    "BRADYCARDIE_SINUSALE": "brady sinusale",
    "TACHYCARDIE_SINUSALE": "tachy sinusale",
    "TACHYCARDIE_VENTRICULAIRE": "tachy ventriculaire",
    "TACHYCARDIE_VENTRICULAIRE_NON_SOUTENUE": "TV NS|TV non soutenu",
    "EXTRASYSTOLE_ATRIALE": "extrasystole auriculaire|extrasytole atriale|extrasystoles auriculaires|extrasystoles supra ventriculaires",
    "EXTRASYSTOLE_VENTRICULAIRE": "extrasystoles ventriculaires|extra systoles ventriculaires|ESVs",
    "EXTRASYSTOLE_A_COUPLAGE_COURT": "ESV couplage court|ESV précoces à couplage court",
    "FIBRILLATION_ATRIALE": "fib atriale|fibrillation auriculaire|arythmie complète par FA|FA rapide|FA lente",
    "FLUTTER_ATRIAL": "flutter auriculaire",
    "FLUTTER_ATRIAL_HORAIRE": "flutter horaire",
    "COURANT_DE_LESION_SOUS_EPICARDIQUE": "sus ST|sus décalge du segment ST|sus décialge du segment ST|sus décalage de ST|sus décalage ST|élévation du ST|ST surélevé|ST sus décalé",
    "COURANT_DE_LESION_SOUS_ENDOCARDIQUE": "sous ST|ST abaissé|dépression du ST|sous décalage ST",
    "SYNDROME_CORONARIEN_A_LA_PHASE_AIGUE_AVEC_SUS_DECALAGE_DU_SEGMENT_ST": (
        "SCA avec ST+|IDM ST+|SCA avec sus décalage|SCA avec sus décalage ST|SCA avec sus décalage du ST|SCA avec élévation du ST"),
    "EMBOLIE_PULMONAIRE": "EP",
    "TORSADE_DE_POINTES": "TDP|torsade de pointe",
    "SYNDROME_DE_BRUGADA": "Brugada",
    "TAKOTSUBO": "tako tsubo",
    "DEVIATION_AXIALE_GAUCHE": "axe dévié à gauche|axe hypergauche",
    "DEVIATION_AXIALE_DROITE": "axe dévié à droite",
    "AXE_NORMAL_DU_QRS": "normo axé|normoaxé|QRS normo axés|axe normé",
    "PAS_DE_TROUBLES_DE_LA_CONDUCTION": "pas de trouble de la conduction|pas de troubles de conduction|pas de trouble de conduction|sans trouble de conduction|sans trouble de la conduction|absence de trouble de la conduction",
    "PAS_D_ANOMALIE_DE_LE_REPOLARISATION": "sans anomalie de la repolarisation|sans trouble de la repolarisation|pas d anomalie de repolarisation|pas de troubles de repolarisation|repolarisation normale",
}
for _n, _roman in (("1", "I"), ("2", "II")):
    _aliases = [f"{block} {mob} {num}" for block in ("BAV II", "BAV 2", "BAV", "")
                for mob in ("Mobitz", "Mobitz type", "Moblitz", "Mobiz", "Mobits", "Mobitz de type", "Mobtiz", "Morbitz", "Monitz")
                for num in (_n, _roman)]
    _aliases.extend(f"{b} {m} {v}" for b in ("BAV 2", "BAV II", "BAV du deuxième degré", "BAV du second degré", "BAV du 2e degré", "BAV du 2ème degré", "BAV 2ème degré")
                    for m in ("M", "Mb", "type", "de type") for v in (_n, _roman))
    _key = f"BAV_2_MOBITZ_{_n}"
    _ALIASES[_key] = "|".join([_ALIASES.get(_key, "")] + _aliases)

# The ontology includes clues and descriptions in its search synonyms. Such
# phrases cannot automatically serve as direct evidence for a diagnosis.
_REJECT = {
    "ABSENCE_DE_QRS": r"onde p",
    "MORPHOLOGIE_DE_L_ONDE_P_NON_SINUSALE": r"^onde p[’']$",
    "ANOMALIE_DES_ONDES_T": r"inversion|ondes t negatives",
    "ISCHEMIE_SOUS_EPICARDIQUE": r"inversion",
    "CARDIOPATHIE_ISCHEMIQUE_CHRONIQUE": r"^sequelle",
    "QRS__120_MS": r"^qrs tres larges",
    "TACHYCARDIE_JONCTIONELLE": r"vagale",
    "ECG_NORMAL": r"reste|aspect|dans les limites de la normale$",
    "HYPERTROPHIE_VENTRICULAIRE_GAUCHE": r"sokolow",
    "ESA_MONOMORPHE_ISOLEE": r"esv",
    "BLOC_BIFASCICULAIRE": r"branche|bbd|droit",
    "FLUTTER_DROIT_TYPIQUE": r"^aspect de flutter atrial$|dents de scie",
    "FIBRILLATION_ATRIALE": r"activite",
    "FIBRILLATION_VENTRICULAIRE": r"tachycardie|activite|rythme",
    "DISSOCIATION_ATRIO_VENTRICULAIRE": r"pas de conduction|absence de conduction",
    "QRS_FINS": r"larges",
    "QRS_LARGE": r"tachycardie",
    "TACHYCARDIE_VENTRICULAIRE_NON_SOUTENUE": r"reduction",
    "TACHYCARDIE_SINUSALE": r"activite",
    "BRADYCARDIE_SINUSALE": r"onde|rythme",
    "TACHYCARDIE": r"frequence",
    "TACHYCARDIE_ATRIALE": r"^(?:ta|at)$",
    "VOLTAGE_DU_QRS_NORMAL": r"hypertrophie|microvoltage",
    "PRESENCE_D_ONDE_Q_PATHOLOGIQUE": r"^ondes? q$",
    "BLOC_INTRAVENTRICULAIRE_ASPECIFIQUE": r"qrs",
    "SYNDROME_CORONARIEN_A_LA_PHASE_AIGUE_AVEC_SUS_DECALAGE_DU_SEGMENT_ST": r"^(?:sca inferieur|syndrome coronaire aigu (?:territoire anterieur|inferieur)|infarctus inferieur avec extension.*)$",
    "FAISCEAU_ACCESSOIRE_A_CONDUCTION_ANTEROGRADE": r"delta",
    "SOUTENU": r"^prolonge$",
    "BAV": r"^bav$",
    "POSTERIEUR": r"^inferieur$",
    "SEPTAL": r"^antero",
    "MIROIR": r"sous.decalage",
    "COURANT_DE_LESION_SOUS_EPICARDIQUE": r"^sus.decalage (?:du segment ST )?inferieur$",
    "BRADYCARDIE": r"^40 bpm$",
    "COMPLEXE_DE_FUSION": r"^probable",
}


@lru_cache(maxsize=3)
def _trie(entries):
    """Cache by ontology content rather than dictionary identity."""
    trie = {}
    for cid, name, synonyms in entries:
        groups = [("label", [name]), ("synonym", synonyms),
                  ("variant", _ALIASES.get(cid, "").split("|"))]
        for method, forms in groups:
            for form in forms:
                if not form or (method != "variant" and cid in _REJECT and
                                re.search(_REJECT[cid], _fold(form))):
                    continue
                words = [w for w, _, _ in _tokens(form)]
                if not words or (len(words) == 1 and len(words[0]) < 2):
                    continue
                branch = trie
                for word in words:
                    branch = branch.setdefault(word, {})
                branch.setdefault(None, {}).setdefault(cid, method)
    return trie


def _matches(tokens, trie):
    i = 0
    while i < len(tokens):
        node = trie
        match = None
        for j in range(i, len(tokens)):
            node = node.get(tokens[j][0])
            if not node:
                break
            if None in node:
                match = (j, node[None])
        if match is None:
            i += 1
            continue
        j, hits = match
        if len(hits) == 1:  # an ambiguous label is not a basis for awarding credit
            cid, method = next(iter(hits.items()))
            yield cid, method, tokens[i][1], tokens[j][2]
        i = j + 1


_BOUND = re.compile(r"[.?!,;\n]|\b(?:mais|cependant|or|toutefois|finalement|plutot|en revanche|pourtant|avec|sauf|hormis|donc)\b")
_NEG = re.compile(r"\b(?:sans|pas|ni|non|aucune?|absence|absent[e]?s?|exclu[et]?|exclus|elimine|ecarte|infirme|incompatible|jamais|plus de)\b")
_MAYBE = re.compile(
    r"\b(?:possible|peut etre|possibilite|suspicion|suspecte?|hypothese|probable(?:ment)?|"
    r"evoque|evoquant|evocateur|evocatrice|compatible|a discuter|a rechercher|a eliminer|a exclure|"
    r"semble|parait|doute|pourrait|peut correspondre|en faveur|envisage|pense|serait|risque|"
    r"antecedents?|histoire|atcd|recherche|eventuelle?|vraisemblable(?:ment)?|"
    r"n exclu[ts] pas|ne peut pas exclure|ne peux pas exclure|ne permet pas d exclure)\b")
_RIGHT_MAYBE = re.compile(r"^\s*(?:\?|ou\b|vs\b|versus\b|/\s*[a-z]|"
                          r"(?:est |reste )?(?:probable|possible|suspectee?|incertain[e]?|non exclue?|"
                          r"a exclure|a eliminer|a confirmer|envisageable|peu probable|non confirmee?)\b)")
_RIGHT_NEG = re.compile(r"^\s*(?:(?:est|sont) )?(?:(?:absent|exclu|elimine|ecarte|infirme|non retenu|non retrouve|non objective)e?s?|impossible)\b")


def _polarity(left, mention, right, previous):
    """Local scope between successive hits, with explicit list inheritance."""
    before = _fold(left[-105:]).replace("’", " ").replace("'", " ")
    post = _fold(right[:60]).replace("’", " ").replace("'", " ")
    before = re.sub(r"compatible\s+avec\b", "compatible", before)
    cue = _BOUND.split(before)[-1].strip()
    if re.search(r"\b(?:n exclu[ts] pas|ne (?:peut|peux|permet)(?: pas)? (?:d )?(?:exclure|eliminer|ecarter)|sans pouvoir exclure)\b", cue):
        return "hypothese"
    if _RIGHT_NEG.match(post) or _NEG.search(cue):
        return "absent"
    if _RIGHT_MAYBE.match(post) and not re.match(r"^\s*ou\b", post):
        return "hypothese"
    if previous == "absent" and re.fullmatch(r"\s*,?\s*(?:et|ou|ainsi que|ni|/|,)(?:\s+(?:d|de|du|des|une?|la|le|l))*\s*", before):
        return "absent"
    if _RIGHT_MAYBE.match(post) or re.search(r"\b(?:ou|versus|vs)(?: une?| des?| d)?$|/$", cue):
        return "hypothese"
    if _MAYBE.search(cue) or re.search(r"\b(?:apparemment|paraissant|probable|possible|en faveur)\b", _fold(mention)):
        return "hypothese"
    if previous == "hypothese" and re.fullmatch(r"\s*(?:et|ou|/|,)\s*", before):
        return previous
    return "present"


def _inherit(out, left, concepts, cid):
    if not out:
        return None
    prior = out[-1]
    # A bare comma often starts another observation. Only propagate across
    # compact lists or parallel diagnoses, never across a sentence boundary.
    if left.strip() == ",":
        if prior["id"] in {"RYTHME_SINUSAL","QRS","ONDE_P","RYTHME_REGULIER","IRREGULIER"}:
            return None
        if prior["status"]=="absent" and len(prior["quote"])>4:
            return None
        same_family = all(concepts[x].get("categorie", "").startswith("DIAGNOSTIC")
                          for x in (prior["id"], cid))
        if not same_family and len(prior["quote"]) > 5:
            return None
        if (not concepts[cid].get("categorie", "").startswith("DIAGNOSTIC") and
                cid not in {"BAV", "BLOC_AURICULO_VENTRICULAIRE"}):
            return None
    if (re.match(r"^(?:absence |sans |pas |aucune? )", _fold(prior["quote"]))
            and re.search(r"\b(?:ni|de|d|du|des)\b", _fold(left))):
        return "absent"
    return prior["status"]


# Evidence spanning intervening measurements or adjectives, independently of the case.
_PATTERNS = [
    ("ALLONGEMENT_PROGRESSIF_DE_L_INTERVALLE_PR",r"\bPR\s*(?:(?:[≥>]?=?)\s*\d{2,3}\s*ms\s+)?(?:qui\s+)?s[ ’']allonge(?:ant)?\s+progressivement\b"),
    ("UNE_ONDE_P_BLOQUEE",r"\bjusqu[ ’']à\s+ne\s+(?:pas|plus)\s+conduire\s+(?:de\s+)?QRS\b"),
    ("ABSENCE_D_ALLONGEMENT_DE_L_INTERVALLE_PR",
     r"\bPR\b(?:\s+(?:long|prolong[ée]|allong[ée]|court|normal|[aà]|de|est)){0,4}\s*(?:\(?\s*(?:environ|[aà])?\s*\d+(?:[.,]\d+)?\s*(?:m?s|millisecondes?)\s*\)?)?\s+(?:et\s+)?(?:fixe|constant|stable)\b"),
    ("UNE_ONDE_P_BLOQUEE",
     r"\b(?:une\s+)?(?:onde\s+)?P\b(?:\s+(?:[a-zà-ÿ’']+|\d+)){0,5}?\s+(?:non\s+conduite|bloqu[ée]e|ne\s+conduit\s+pas|sans\s+(?:complexe\s+)?QRS)\b"),
    ("UNE_ONDE_P_BLOQUEE",r"\b(?:toutes\s+les\s+)?(?:ondes?\s+)?P\s+ne\s+conduisent\s+pas\s+(?:toutes\s+)?(?:de\s+)?QRS\b"),
    ("2_1",r"\b(?:1|un)\s+(?:complexe\s+)?QRS\s+(?:(?:conduit|observ[ée])\s+)?pour\s+(?:2|deux)\s+(?:ondes?\s+)?P\b"),
    ("2_1",r"\b(?:1|une)\s+(?:onde\s+)?P\s+sur\s+(?:2|deux)\s+(?:est\s+)?(?:conduite|bloqu[ée]e|suivie\s+d.un\s+QRS)\b"),
    ("DISSOCIATION_ATRIO_VENTRICULAIRE",r"\b(?:ondes?\s+)?P\s+(?:dissoci[ée]es?|ind[ée]pendantes?|sans\s+(?:lien|rapport|relation))\s+(?:des|avec\s+les)\s+QRS\b"),
]
def _spans(text, mentions, concepts):
    for cid, pattern in _PATTERNS:
        if cid not in concepts:
            continue
        for match in re.finditer(pattern,text,re.I):
            start,end=match.span()
            common=[v for v in mentions if v[2]<end and v[3]>start]
            if any(v[0]==cid or v[0] not in {"ONDE_P","QRS","PR_ALLONGE","INTERVALLE_PR","PR_NORMAL"} for v in common):
                continue
            # A duration and a stable interval can coexist. Keep the stability span for the rubric.
            mentions=[v for v in mentions if v not in common]
            mentions.append((cid,"grammar",start,end))
    return sorted(mentions,key=lambda x:x[2])


def extract(text: str, concepts: dict) -> list[dict]:
    """Extract ordered explicit mentions. The caller handles clinical relations."""
    entries = tuple((cid, data["concept_name"], tuple(data.get("synonymes") or ()))
                    for cid, data in concepts.items()
                    if not data.get("hide") or cid in {
                        "PERICARDITE", "INTERFERENCE_EXTRA_CARDIAQUE", "VOLTAGE_DU_QRS_NORMAL",
                        "TROUBLE_DE_REPOLARISATION", "ECG_PAS_NORMAL", "ONDE_P", "QRS",
                    })
    mentions = _spans(text, list(_matches(list(_tokens(text)), _trie(entries))), concepts)
    out = []
    for i, (cid, method, start, end) in enumerate(mentions):
        prev_end = mentions[i - 1][3] if i else 0
        next_start = mentions[i + 1][2] if i + 1 < len(mentions) else len(text)
        left, quote, right = text[prev_end:start], text[start:end], text[end:next_start]
        if cid == "ECG_NORMAL" and (re.search(r"\b(?:reste|partie) de l.\s*$", _fold(left))
                                    or re.match(r"^\s*(?:sauf|hormis|en dehors|mis a part|excepte|a part|significative|de\b|du\b)", _fold(right))):
            continue
        status = _polarity(left, quote, right, _inherit(out, left, concepts, cid))
        if cid.startswith(("PAS_D_","ABSENCE_D_")) and _fold(quote).startswith(("pas ","absence ","sans ")):
            # An intrinsically negative observation is affirmed as a whole.
            status = _polarity(left.split(",")[-1],quote,right,None)
        # Une correction explicite du même concept remplace sa lecture précédente.
        # La version initiale reste dans la trace et dans le rejeu de la V1.
        if re.search(r"\b(?:je corrige|rectification|finalement|apres relecture)\b[^.?!;\n]*$", _fold(left)):
            for event in out:
                if event["id"] == cid:
                    event["superseded"] = True
        out.append(dict(id=cid, status=status, quote=quote, start=start, end=end, method=method))
    return out
