"""Pure scoring from ordered observations, independent of the extraction service."""
from __future__ import annotations

import re
from collections import defaultdict
from pathlib import Path
from statistics import mean

from . import VERSION, rules as r, mastery
from .evidence import extract


class Grader:
    def __init__(self):
        from app.golden_config import _onto_concepts, golden_for_scorer
        self.root = Path(__file__).resolve().parents[1]
        self.concepts = _onto_concepts()
        self.parents = r.hierarchy(self.concepts)
        self.contracts = {n:golden_for_scorer(n) for n in range(1,76)}
        self.rubrics = {n:r.rubric(n,g) for n,g in self.contracts.items()}
        for n,(targets,desc,excluded,_) in self.rubrics.items():
            required = {i for _,ids in r.ARGUMENTS.get(n,[]) for i in ids}
            unknown = (set(targets+desc) | set(excluded) | required) - self.concepts.keys()
            if unknown or not targets:
                raise ValueError(f"Invalid rubric {n}: {unknown}")

    def label(self, cid):
        return self.concepts.get(cid,{}).get("concept_name",cid)

    def is_a(self, cid, parent):
        return parent in self.parents.get(cid,{})

    def credit(self, target, cid):
        if cid == target:
            return 1., "explicite"
        if target == r.NORMAL:
            return 0., ""
        if self.is_a(cid,target):
            return 1., "sous-type"
        if cid in r.SUFFICIENT.get(target,()):
            return 1., "équivalence du barème"
        if self.parents[target].get(cid, 99) <= 2:
            if self.concepts[cid]["categorie"].startswith("DIAGNOSTIC"):
                return .5, "diagnostic plus général"
            return .25, "description plus générale"
        common = set(self.parents[cid]) & self.parents[target].keys() & r.FAMILIES
        if any(max(self.parents[cid][a],self.parents[target][a]) <= 2 for a in common):
            return .3, "diagnostic voisin"
        return 0., ""

    def grade(self, case, text, evidence=None, *, phase="", pathway="", hints=None):
        """Pass explicit evidence for a frozen-extraction comparison, otherwise parse text.

        Only the optional extraction stage reads free text to recognize concepts.
        No grade, reference annotation or identifier of a submission is an input.
        """
        raw = extract(text,self.concepts) if evidence is None else evidence
        events, issues = [], []
        for claim in raw:
            cid, status = claim["id"], claim["status"]
            if cid not in self.concepts or status not in ("present","absent","hypothese"):
                issues.append("Concept ou statut non résolu.")
                continue
            if claim.get("quote") and (type(claim.get("start")) is not int or
                    type(claim.get("end")) is not int or not
                    0 <= claim["start"] < claim["end"] <= len(text) or
                    text[claim["start"]:claim["end"]] != claim["quote"]):
                raise ValueError("Invalid source offsets")
            suffix = " (mention rectifiée)" if claim.get("superseded") else ""
            events.append({**claim,"label":self.label(cid)+suffix})
        current = [e for e in events if not e.get("superseded")]
        by = defaultdict(set)
        for e in current:
            by[e["id"]].add(e["status"])
        conflict = {cid for cid,ss in by.items() if {"present","absent"} <= ss}
        positive = {c for c,s in by.items() if "present" in s and c not in conflict}
        possible = {c for c,s in by.items() if s=={"hypothese"}}
        denied = {c for c,s in by.items() if "absent" in s and c not in conflict}
        targets, desc, exclusions, missing = self.rubrics[case]
        issues += ["Critère obligatoire sans correspondance, à arbitrer. "+s for s in missing]
        issues += [self.label(k)+" est simultanément affirmé et nié." for k in sorted(conflict)]
        if case == 50:
            issues.append("Vérifier quels tracés ont été présentés. La fibrillation ventriculaire concerne la suite du cas.")
        if not current:
            issues.append("Aucun élément reconnu. Une relecture du texte est nécessaire.")
        def hit(parent):
            return sorted(c for c in positive if self.is_a(c,parent))

        decisions = []
        for target in targets:
            options = []
            for cid in sorted(positive | possible):
                value, how = self.credit(target,cid)
                if value:
                    if cid in possible:
                        value *= .7
                        how = "hypothèse, "+how
                    options.append((value,cid==target,cid,how))
            # Une composition révisée et locale ne doit pas créer de diagnostic ailleurs.
            if target==r.STEMI and case in {58,59,60,61,62,63,64,65,68,70} and r.ST_UP in positive:
                options.append((1.,False,r.ST_UP,"équivalence pédagogique du sus-ST, hors inférence clinique"))
            if target in {"BRADYCARDIE_SINUSALE","TACHYCARDIE_SINUSALE"}:
                rate=target.split("_")[0]
                if {rate,"RYTHME_SINUSAL"}<=positive and not {r.FA,r.FLUTTER,r.COMPLETE,r.TV} & positive:
                    options.append((1.,False,rate,"rythme sinusal et fréquence explicités"))
            if target == "DYSFONCTION_SINUSALE" and "PAUSE" in positive and any(
                    e["id"]=="PAUSE" and e["status"]=="present" and
                    re.search(r"pauses?\s+sinusales?",e.get("quote",""),re.I) for e in current):
                options.append((1.,False,"PAUSE","pause explicitement sinusale"))
            if target == "WOLF_MALIN" and {r.FA,"FAISCEAU_ACCESSOIRE_A_CONDUCTION_ANTEROGRADE"}<=positive:
                options.append((1.,False,r.FA,"FA et préexcitation associées"))
            if target in conflict or target in denied:
                options=[]
            value,_,cid,how=max(options,default=(0.,False,"","nié" if target in denied else "non retrouvé"))
            decisions.append(dict(target=target,credit=value,source=cid,how=how))
        groups = r.ARGUMENTS.get(case,[])
        args = [{"label":label,"ids":sorted({h for i in ids for h in hit(i)})} for label,ids in groups]
        observed = [c for c in desc if hit(c)]
        # Les descriptions d'un ECG normal restent distinctes de la conclusion.
        # Aucun de ces éléments ne convertit une négation en ECG normal.
        descriptive = []
        if case in (3,8) and not any(d["credit"] for d in decisions):
            descriptive = [{"label":label,"ids":sorted({h for i in ids for h in hit(i)})} for label,ids in r.NORMAL_AXES]
        if case == 39 and not any(d["credit"] for d in decisions):
            descriptive = [{"label":label,"ids":hit(cid)} for label,cid in
                           (("rythme sinusal","RYTHME_SINUSAL"),("irrégularité","IRREGULIER"))]
        if case == 38 and not any(d["credit"] for d in decisions):
            descriptive = [{"label":label,"ids":hit(cid)} for label,cid in
                           (("absence de P","ABSENCE_D_ONDE_P"),("irrégularité","IRREGULIER"))]
        errors = {}
        for excluded,rank in exclusions.items():
            if case==14 and hit("BLOC_DE_BRANCHE_ALTERNANT") and excluded==r.RIGHT:
                continue
            for cid in hit(excluded):
                errors[cid] = min(errors.get(cid,100),{"A":40,"B":70,"C":85}.get(rank,70))
        for a,b in r.CONFLICTS:
            if hit(a) and hit(b) and any(self.is_a(g,a) or self.is_a(g,b) for g in targets):
                issues.append(f"Conclusions à départager entre {self.label(a)} et {self.label(b)}.")
        if case in (24,25) and hit(r.FIXED if case==24 else r.PROG):
            issues.append("La dynamique du PR décrite s’oppose à celle attendue sur ce tracé.")
        if case==26 and hit(r.COMPLETE) and (hit("2_1") or hit(r.TWO)):
            issues.append("Le rapport 2/1 décrit et la conclusion de BAV complet sont à concilier.")
        for target in targets:
            for a,b in r.CONFLICTS:
                if target in (a,b) and hit(b if target==a else a) and not hit(target):
                    issues.append("Conclusion concurrente à vérifier pour "+self.label(target)+".")
        if hit(r.NORMAL):
            pathologies = [c for c in sorted(positive) if c not in r.NEUTRAL and c!=r.NORMAL and
                           (self.is_a(c,"ECG_PAS_NORMAL") or self.concepts[c]["categorie"]=="DIAGNOSTIC_URGENT"
                            or c in {r.FA,r.TV,r.COMPLETE,r.M1,r.M2,r.TWO,r.FLUTTER})]
            if pathologies:
                issues.append("Normalité globale et anomalie affirmée à vérifier ensemble ("+
                              self.label(pathologies[0])+").")
        relevant = set(targets) | set(exclusions) | {i for _,ids in groups for i in ids}
        contradiction = bool(conflict & relevant) or any(t.startswith(("Conclusions","La dynamique","Le rapport","Normalité")) for t in issues)
        diagnostic = mean(d["credit"] for d in decisions)
        argument = mean(bool(a["ids"]) for a in args) if args else None
        diag_max = 70 if args else 100
        extra_points = round(40*mean(bool(a["ids"]) for a in descriptive)) if descriptive else 0
        base = round(diag_max*diagnostic + (100-diag_max)*(argument or 0)) + extra_points
        cap = min([100,*errors.values(),40 if contradiction else 100])
        if not any(d["credit"] >= .5 for d in decisions):
            cap = min(cap,40)
        score = min(base,cap) if current else None
        mastery_result = mastery.evaluate(self.root, case, pathway, phase, hints, current, score,
                                          bool(errors or issues),text)
        if errors or contradiction:
            category = "Discordance ou exclusion"
        elif not current:
            category = "Extraction insuffisante"
        elif any("hypothèse" in d["how"] for d in decisions):
            category = "Hypothèse"
        elif not diagnostic:
            category = "Description seule" if extra_points else "Conclusion non retrouvée"
        elif diagnostic < 1:
            category = "Diagnostic partiel"
        elif args and argument < 1:
            category = "Argument incomplet"
        else:
            category = "Critères reconnus"
        details = []
        if len(current) != len(events):
            details.append("Une rectification explicite remplace une mention précédente du même concept.")
        if args:
            details.append(f"Avant pondération et plafonds, la conclusion seule vaudrait {100*diagnostic:.0f}/100.")
        for d in decisions:
            via = " via "+self.label(d["source"]) if d["source"] and d["source"]!=d["target"] else ""
            details.append(f'{self.label(d["target"])} • {d["how"]}{via} ({d["credit"]:.0%} du critère).')
        for a in args + descriptive:
            how = "retrouvé" if a["ids"] else "non retrouvé"
            details.append(f'Argument {how} • {a["label"]}.')
        if observed:
            details.append("Descripteurs repérés hors calcul direct • "+", ".join(map(self.label,observed))+".")
        for cid,limit in sorted(errors.items()):
            details.append(f"{self.label(cid)} est affirmé alors que le cas l’exclut. Plafond de {limit} points.")
        details.extend(dict.fromkeys(issues))
        points = f"Diagnostic {diag_max*diagnostic:.1f}/{diag_max}"
        if args:
            points+=f" et arguments {30*argument:.1f}/30"
        if descriptive:
            points += f" et crédit descriptif {extra_points}/40"
        if cap < base:
            cause = "discordance ou exclusion" if errors or contradiction else "crédit diagnostique insuffisant"
            points+=f", plafond à {cap} pour {cause}"
        reason = (points.replace(".",",")+"." if current else "Pas de note V2 faute de concept reconnu.")
        # Une seule décision, puis un commentaire déterministe aligné sur celle-ci.
        missing_items = [self.label(d["target"]) for d in decisions if d["credit"]<1]
        missing_items += [a["label"] for a in args if not a["ids"]]
        if issues or errors:
            feedback = (issues or ["À vérifier sur ce tracé • "+", ".join(map(self.label,sorted(errors)))+"."])[0]
            if case == 24 and hit(r.M1) and hit(r.FIXED):
                feedback = "Tu proposes un Mobitz I et tu décris un PR fixe. Compare les PR avant et après la pause. Gardes-tu ta conclusion ?"
        elif case == 24 and any(d["credit"] for d in decisions) and argument < 1:
            feedback = "Compare les PR des cycles conduits avant la pause et du premier qui suit. Quelle onde P ne conduit pas ?"
        elif any("équivalence pédagogique" in d["how"] for d in decisions):
            feedback = "Le sus-décalage est crédité dans cet exercice. Justifie séparément la conclusion clinique."
        elif missing_items:
            feedback = "À préciser dans ta réponse • "+", ".join(missing_items)+"."
        else:
            feedback = "Les critères notés de cet exercice sont retrouvés dans ta réponse."
        return dict(version=VERSION, case=case, label=self.contracts[case]["diagnostic_principal"],
                    v2=score, diagnostic=diagnostic, argument=argument, before_cap=base, cap=cap,
                    decisions=decisions, arguments=args, credit_descriptif=extra_points, errors=errors, issues=issues,
                    category=category, reason=reason, details=details, feedback=feedback,
                    review=bool(issues or errors or possible or mastery_result["state"]=="review"),
                    evidence=events, mastery_result=mastery_result, mastery=mastery_result["reason"])
