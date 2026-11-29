#!/usr/bin/env python3
"""Berechnet den Funnel-Block (SNAPSHOT.funnel) aus HubSpot-Rohzeilen.
Aufruf: funnel_build.py raw.json out.json
Eingabe: {"quartal":{"rm":{Stufe:[anzahl,summe]},"sales":{...}},"monat":{...},"rmPipeline":..,"salesPipeline":..}
"""
import json, sys
STAGES = ["Open", "Proposing", "Decision Making", "Contracting", "Funding", "Funded", "Closed Won"]
LOST = "Closed Lost"
KOHORTE = {"quartal": "2026-10-01", "monat": "2026-11-01"}

def merge(a, b):
    r = {}
    for k in STAGES + [LOST]:
        x, y = a.get(k, [0, 0]), b.get(k, [0, 0])
        r[k] = [x[0] + y[0], x[1] + y[1]]
    return r

def build(rows):
    cur = {k: rows.get(k, [0, 0]) for k in STAGES + [LOST]}
    stages = []
    for i, s in enumerate(STAGES):
        cnt = sum(cur[t][0] for t in STAGES[i:])
        amt = sum(cur[t][1] for t in STAGES[i:])
        stages.append({"stage": s, "aktuell": cur[s][0], "aktuellVolumen": round(cur[s][1], 2),
                       "erreicht": cnt, "erreichtVolumen": round(amt, 2), "konvVorige": None})
    for i in range(1, len(stages)):
        p = stages[i - 1]["erreicht"]
        stages[i]["konvVorige"] = round(100 * stages[i]["erreicht"] / p, 1) if p else None
    total = sum(v[0] for v in cur.values())
    lost = cur[LOST]
    op = stages[0]["erreicht"]
    fu = next(x for x in stages if x["stage"] == "Funded")["erreicht"]
    return {"stages": stages,
            "lost": {"anzahl": lost[0], "volumen": round(lost[1], 2),
                     "anteil": round(100 * lost[0] / total, 1) if total else None},
            "gesamt": total,
            "konvOpenZuWonOderFunded": round(100 * fu / op, 1) if op else None}

def main(inp, outp):
    raw = json.load(open(inp))
    out = {"hinweis": "„Erreicht“ ist eine Näherung über die aktuelle Stufe (Summe aus dieser und allen späteren Stufen, ohne Closed Lost); verlorene Deals zählen nicht als Durchlauf. Dealvolumen (amount), kein NNM.",
           "pipelines": {"rm": raw["rmPipeline"], "sales": raw["salesPipeline"]},
           "kohorte": {"quartal": "Deals mit Erstelldatum ab 01.10.2026 (laufendes Quartal)",
                       "monat": "Deals mit Erstelldatum ab 01.11.2026 (laufender Monat)"},
           "kohorteAb": KOHORTE}
    for per in ("quartal", "monat"):
        rm, sa = raw[per]["rm"], raw[per]["sales"]
        out[per] = {"rm": build(rm), "sales": build(sa), "gesamt": build(merge(rm, sa))}
    json.dump(out, open(outp, "w"), ensure_ascii=False, indent=1)

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
