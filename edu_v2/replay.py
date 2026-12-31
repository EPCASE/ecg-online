"""Private offline comparison. Read the local README before using an export."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

from . import VERSION
from .grader import Grader
from .view import render

ROOT=Path(__file__).resolve().parents[1]
PRIMARY="neuro-v1.3"


def run_v1(requests):
    # This subprocess never sees the student's text, only identifiers and polarities.
    raw="".join(json.dumps(x)+"\n" for x in requests)
    worker=subprocess.run([sys.executable,"-m","edu_v2._v1"],cwd=ROOT,input=raw,
                          capture_output=True,encoding="utf-8",check=True,timeout=600)
    result=[json.loads(line) for line in worker.stdout.splitlines()]
    if len(result)!=len(requests):
        raise RuntimeError("Résultats V1 incomplets")
    return result


def selection(rows):
    seen=set()
    for row in sorted(rows,key=lambda a:(a["horodatage"],int(a["line"]))):
        text = row["reponse"].strip()
        if not text:
            continue
        key=(row["session"] or "line-"+str(row["line"]),int(row["cas"]))
        if row.get("pipeline_version")!=PRIMARY:
            why="Autre version ou version non enregistrée"
        elif key in seen:
            why="Nouvelle tentative"
        else:
            seen.add(key)
            if row["resolution_status"]!="SUCCESS":
                why="Statut technique ou confiance insuffisante"
            elif text.upper().startswith("[AUDIT]") or len(text)<=1:
                why="Sonde ou saisie d’un caractère"
            else:
                why=""
        yield row,why


def attach_old(entry, original, result, why=""):
    entry["v1"]=original
    entry["paired"]=result["score"]
    entry["replay_v1"]=result
    entry["review"] |= bool(why) or (entry["v2"] is not None and
        (abs(result["score"]-entry["v2"])>=30 or (original is not None and abs(original-entry["v2"])>=30)))
    words={"missed":"non reconnu","requires":"crédit sur prérequis","qualifier":"signe associé",
           "support":"signe d’appui","excluded":"incompatibilité","exact":"correspondance directe",
           "child":"sous-type","parent":"parent","generic":"notion générique","sibling":"notion voisine"}
    items=[x["target"]+" ("+words.get(x["how"],x["how"])+", "+str(round(x["pct"]))+" %)" for x in result["items"]]
    entry["details"].append("V1 rejouée • "+", ".join(items)+".")
    if result["safety"]<100:
        entry["details"].append(f"V1 rejouée • adéquation {result['adequacy']}/100 et sécurité {result['safety']}/100. "
                                +" / ".join(result["errors"]))
    if why:
        entry["details"].insert(0,why+".")


def frozen_claims(item):
    text=item["reponse_texte"]
    for raw in item["pipeline_extraction"]:
        cid=raw.get("ontology_id") or "NONE"
        e=dict(id=cid,status=raw.get("statut","present"),method="archive")
        literal=raw.get("terme_brut","")
        found = re.search(r"(?<!\w)"+re.escape(literal)+r"(?!\w)",text,re.I) if literal else None
        if found:
            e.update(start=found.start(),end=found.end(),quote=found.group())
        yield e


def summary(rows):
    pairs=[e for e in rows if e["v1"] is not None and e["v2"] is not None]
    deltas=[e["v2"]-e["v1"] for e in pairs]
    return {"rows":len(rows),"pairs":len(pairs),"no_pair":len(rows)-len(pairs),
            "up":sum(d>0 for d in deltas),"down":sum(d<0 for d in deltas),"equal":deltas.count(0),
            "large":sum(abs(d)>=30 for d in deltas),
            "means":{key:round(sum(e[key] for e in pairs)/len(pairs),2) if pairs else None
                     for key in ("v1","paired","v2")},
            "change":dict(Counter(e["category"] for e in pairs if e["v1"]!=e["v2"]))}


def build(rows):
    g=Grader()
    main,other,archive=[],[],[]
    jobs=[]
    for row,why in selection(rows):
        case=int(row["cas"])
        text=row["reponse"]
        hints=row.get("indices_utilises","")
        hints=int(hints) if str(hints).isdigit() else None
        e=g.grade(case,text,phase=row.get("phase",""),pathway=row.get("parcours",""),hints=hints)
        version=row.get("pipeline_version") or "version non tracée"
        mode={"libre":"Libre","parcours":"Parcours"}.get(row.get("mode"),"Mode inconnu")
        if mode=="Parcours" and hints is not None:
            mode+=" avec indice" if hints else " sans indice"
        e.update(key="L"+str(int(row["line"])), text=text, mode=mode, historical_version=version, source=why)
        original=int(row["score"]) if row.get("resolution_status","") in ("SUCCESS","") and row.get("score") not in ("",None) else None
        if original is not None and not 0 <= original <= 100:
            raise ValueError("Invalid recorded grade")
        if why:
            e["details"].append(f"Historique • {version}, {row.get('resolution_status') or 'statut non tracé'}.")
        jobs.append((e,original,why,[[x["id"],x["status"]] for x in e["evidence"]]))
        (other if why else main).append(e)
    items=json.loads((ROOT/"data/extraction_golden.json").read_text(encoding="utf-8"))["items"]
    for key,item in items.items():
        events=list(frozen_claims(item))
        e=g.grade(int(item["cas"]),item["reponse_texte"],events)
        e.update(key="A"+key,text=item["reponse_texte"],mode="Archive")
        if any(not x.get("quote") for x in events):
            e["details"].append("Au moins un terme de l’archive n’a pas été retrouvé mot pour mot.")
        archive.append(e)
        jobs.append((e,None,"",[[x["id"],x["status"]] for x in events]))
    old=run_v1([(e["case"],entries) for e,_,_,entries in jobs])
    for (e,original,why,_),result in zip(jobs,old,strict=True):
        attach_old(e,result["score"] if e["key"].startswith("A") else original,result,why)
    controlled=[{**e,"key":"B"+e["key"][1:],"v1":e["paired"],
                 "details":["Même copie que "+e["key"]+" • note historique "+str(e["v1"])+"/100."]+e["details"]}
                for e in main]
    sets=[
        dict(name="Série principale",history=True,rows=main,
             description="Premières soumissions réussies sous neuro-v1.3, hors sondes marquées et saisies d’un caractère. V2 relit le texte sans LLM."),
        dict(name="Barème seul",history=False,rows=controlled,
             description="Mêmes copies que la série principale. Les deux correcteurs reçoivent exactement les mêmes concepts et polarités détectés hors ligne."),
        dict(name="Archives",history=False,rows=archive,
             description="Les deux correcteurs utilisent les extractions historiques des 100 items d’évaluation. Aucune annotation experte n’entre dans la note."),
        dict(name="Autres saisies",history=True,rows=other,
             description="Autres versions, répétitions, sondes et incidents. Une erreur ou une confiance insuffisante ne vaut pas zéro. Comparaisons exploratoires."),
    ]
    files = [ROOT / f for f in ("rag_pipeline/data/ontology_v2.json","data/scoring_config.json",
                                "data/cases_golden.json","data/cases_reference.json","data/extraction_golden.json",
                                "rag_pipeline/scoring_v3.py","app/neuro_grader.py","app/golden_config.py")]
    files += sorted((ROOT/"edu_v2").glob("*.py"))+sorted((ROOT/"frontend").glob("*.json"))
    manifest={str(f.relative_to(ROOT)):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}
    return dict(title="Edu-ECG · Relecture des copies",version=VERSION,files=manifest,sets=sets)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, help="Fichier privé JSONL pseudonymisé (optionnel)")
    parser.add_argument("--out",type=Path,help="Nouveau dossier privé hors dépôt")
    parser.add_argument("--check-required",action="store_true",help="Refuser les critères obligatoires non résolus")
    args=parser.parse_args()
    if args.check_required:
        from .rules import check_required
        try:
            check_required(Grader().rubrics)
        except ValueError as exc:
            parser.error(str(exc))
        if args.out is None:
            return
    if args.out is None:
        parser.error("--out est requis pour le rejeu.")
    if args.out.resolve().is_relative_to(ROOT):
        parser.error("Le dossier de sortie doit rester hors du dépôt.")
    os.umask(0o077)
    rows=[]
    if args.input:
        with args.input.open(encoding="utf-8-sig") as src:
            rows=[json.loads(line) for line in src if line.strip()]
        if len({int(row["line"]) for row in rows})!=len(rows):
            parser.error("Identifiants de lignes dupliqués")
    report=build(rows)
    report["sets"]=[s for s in report["sets"] if s["rows"]]
    args.out.mkdir(parents=True,exist_ok=False)
    (args.out/"decisions.json").write_text(json.dumps(report,ensure_ascii=False),encoding="utf-8")
    render(report,args.out/"copies.html")
    for group in report["sets"]:
        print(group["name"],summary(group["rows"]))


if __name__=="__main__":
    main()
