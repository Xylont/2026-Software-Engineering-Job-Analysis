#!/usr/bin/env python3
"""
Stage 2 of the pipeline: classify job postings and write the dataset the dashboard reads.

    raw data (jobs.csv, companies.csv) + config.json
        -> analyze_jobs.py
        -> output/dashboard_data.json   (meta + summary + one record per posting)
        -> dashboard.html               (loads that JSON at run time)

Every rule (cohort, signal patterns, requirements, skills, salary handling) lives in config.json.
This script holds no rules of its own, so a different configuration needs no code change:

    python analyze_jobs.py                      # uses config.json beside this script
    python analyze_jobs.py --config other.json  # any other configuration

Outputs (all in the configured output directory):
    dashboard_data.json   the single file the dashboard loads; carries the rules and file hashes used
    swe_jobs_scored.csv   the same per-posting records as a table
    target_jobs.csv       postings that meet every requirement
"""
import argparse, hashlib, json, re
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parent
SENT_SPLIT = re.compile(r"(?<=[.!?;])\s+|\n+")
EVIDENCE_SEP = " ‖ "


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def sentences(text):
    return [s.strip(" -•*\t") for s in SENT_SPLIT.split(text or "") if len(s.strip()) > 3]


def first_match(title, rules, default):
    t = str(title).lower()
    return next((label for label, rx in rules if rx.search(t)), default)


def clip(s, n):
    s = re.sub(r"\s+", " ", s)
    return s if len(s) <= n else s[: n - 1].rsplit(" ", 1)[0] + "…"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=str(HERE / "config.json"))
    cfg_path = Path(ap.parse_args().config).resolve()
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    base = cfg_path.parent
    C = cfg["columns"]
    out_dir = base / cfg["outputDir"]
    out_dir.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------ compile the rules
    groups = cfg["signalGroups"]
    rx = {g["id"]: [(s["name"], re.compile(s["pattern"], re.I)) for s in g["signals"]] for g in groups}
    noise = re.compile(cfg["noisePattern"], re.I) if cfg.get("noisePattern") else None
    noisy = {g["id"] for g in groups if g.get("noiseFiltered")}
    reqs = cfg["requirements"]
    if len(reqs) != 2:
        raise SystemExit("config.json must define exactly two requirements (the dashboard compares A, B, both, neither).")
    explicit = set(cfg.get("explicitSignals", []))
    skills = [(s["name"], re.compile(s["pattern"], re.I)) for s in cfg["skills"]]
    roles = [(l, re.compile(p, re.I)) for l, p in cfg["roleFamilies"]]
    levels = [(l, re.compile(p, re.I)) for l, p in cfg["seniority"]]
    mult = cfg["salary"]["periodMultipliers"]
    cap = cfg["salary"]["maxPlausibleAnnual"]
    n_ev, ev_chars, max_len = cfg["evidence"]["sentencesPerRequirement"], cfg["evidence"]["maxChars"], cfg["maxSentenceLength"]

    # ------------------------------------------------------------------ load and select the cohort
    jobs_path = (base / cfg["inputs"]["jobs"]).resolve()
    jobs = pd.read_csv(jobs_path)
    inputs = [{"role": "jobs", "file": jobs_path.name, "rows": int(len(jobs)), "sha256": sha256(jobs_path)}]
    if cfg["inputs"].get("companies"):
        comp_path = (base / cfg["inputs"]["companies"]).resolve()
        comp = pd.read_csv(comp_path)
        inputs.append({"role": "companies", "file": comp_path.name, "rows": int(len(comp)), "sha256": sha256(comp_path)})
        jobs = jobs.merge(comp[[C["companyKey"], C["companySize"]]], on=C["companyKey"], how="left")
    co = cfg["cohort"]
    title = jobs[C["title"]].fillna("")
    keep = title.str.contains(co["titleInclude"], case=False, regex=True)
    if co.get("occupationContains"):
        keep |= jobs[C["occupations"]].fillna("").str.contains(co["occupationContains"], regex=False)
    if co.get("titleExclude"):
        keep &= ~title.str.contains(co["titleExclude"], case=False, regex=True)
    cohort = jobs[keep]

    # ------------------------------------------------------------------ score every posting
    def annual(v, period):
        m = mult.get(period) if isinstance(period, str) else None
        return float(v) * m if m and pd.notna(v) else None

    rows = []
    for _, r in cohort.iterrows():
        desc = r[C["description"]] if isinstance(r[C["description"]], str) else ""
        found_all = {g["id"]: set() for g in groups}
        mentions = 0
        evidence = {q["id"]: [] for q in reqs}
        for s in sentences(desc):
            if len(s) > max_len:
                continue
            is_noise = bool(noise and noise.search(s))
            found = {gid: [n for n, p in pats if p.search(s)] if not (is_noise and gid in noisy) else [] for gid, pats in rx.items()}
            for gid, names in found.items():
                found_all[gid].update(names)
                mentions += len(names)
            for q in reqs:
                hit = [n for gid in q["allGroups"] for n in found[gid]]
                if hit:
                    complete = all(found[gid] for gid in q["allGroups"])
                    evidence[q["id"]].append((len(hit) + 2 * complete + 2 * bool(explicit & set(hit)), s))
        mn, mx = annual(r[C["salaryMin"]], r[C["salaryPeriod"]]), annual(r[C["salaryMax"]], r[C["salaryPeriod"]])
        mid = (mn + mx) / 2 if mn and mx else (mn or mx)
        if mid and mid > cap:  # mis-parsed pay period in the source
            mn = mx = mid = None
        rec = {
            "jobKey": r[C["id"]], "title": r[C["title"]], "company": r[C["company"]], "city": r[C["city"]], "state": r[C["state"]],
            "workMode": "Hybrid" if r[C["remote"]] == "hybrid" else "On-site / unspecified",
            "datePosted": r[C["datePosted"]], "jobType": r[C["jobType"]],
            "roleFamily": first_match(r[C["title"]], roles, cfg["roleFamilyDefault"]),
            "seniority": first_match(r[C["title"]], levels, cfg["seniorityDefault"]),
            "salaryMinAnnual": mn, "salaryMaxAnnual": mx, "salaryMidAnnual": mid,
            "companySize": r.get(C["companySize"]),
        }
        for g in groups:  # keep the configured signal order
            rec[g["id"] + "Signals"] = " | ".join(n for n, _ in rx[g["id"]] if n in found_all[g["id"]])
        for q in reqs:
            rec[q["id"]] = all(found_all[gid] for gid in q["allGroups"])
            best = [s for _, s in sorted(evidence[q["id"]], key=lambda x: -x[0])[:n_ev]]
            rec[q["id"] + "Evidence"] = EVIDENCE_SEP.join(clip(s, ev_chars) for s in best)
        a, b = rec[reqs[0]["id"]], rec[reqs[1]["id"]]
        rec["target"] = a and b
        rec["segment"] = "Both" if a and b else f"{reqs[0]['label']} only" if a else f"{reqs[1]['label']} only" if b else "Neither"
        every = set().union(*found_all.values())
        rec["strongMatch"] = rec["target"] and bool(explicit & every)
        rec["matchScore"] = len(every)
        rec["signalMentions"] = mentions
        rec["skills"] = " | ".join(n for n, p in skills if p.search(desc))
        rec["url"] = r[C["url"]]
        rows.append(rec)
    df = pd.DataFrame(rows)
    tgt = df[df.target].sort_values(["matchScore", "salaryMidAnnual"], ascending=False)

    # ------------------------------------------------------------------ summary (the dashboard re-derives and checks these)
    def pay(sub):
        s = sub.salaryMidAnnual.dropna()
        q = lambda p: float(s.quantile(p)) if len(s) else None
        return {"withPay": int(len(s)), "p25": q(.25), "median": q(.5), "p75": q(.75)}
    segments = ["Both", f"{reqs[0]['label']} only", f"{reqs[1]['label']} only", "Neither"]
    summary = {
        "funnel": {"rawPostings": int(len(jobs)), "cohort": int(len(df)), reqs[0]["id"]: int(df[reqs[0]["id"]].sum()),
                   reqs[1]["id"]: int(df[reqs[1]["id"]].sum()), "target": int(len(tgt)), "strongMatch": int(df.strongMatch.sum())},
        "segments": {s: int((df.segment == s).sum()) for s in segments},
        "pay": {"target": pay(tgt), "rest": pay(df[~df.target]), "bySegment": {s: pay(df[df.segment == s]) for s in segments}},
        "signals": [{"group": g["label"], "signal": n, "postings": int(df[g["id"] + "Signals"].str.split(" | ", regex=False).apply(lambda x: n in x).sum())}
                    for g in groups for n, _ in rx[g["id"]]],
    }
    meta = {
        "schemaVersion": 1,
        "generated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "pipeline": {"script": Path(__file__).name, "scriptSha256": sha256(__file__), "config": cfg_path.name, "configSha256": sha256(cfg_path)},
        "inputs": inputs,
        "cohort": co, "signalGroups": groups, "noisePattern": cfg.get("noisePattern"), "requirements": reqs,
        "explicitSignals": sorted(explicit), "segments": segments, "salary": cfg["salary"],
        "evidenceSeparator": EVIDENCE_SEP,
    }

    # ------------------------------------------------------------------ write
    df.to_csv(out_dir / "swe_jobs_scored.csv", index=False)
    tgt.to_csv(out_dir / "target_jobs.csv", index=False)
    records = json.loads(df.to_json(orient="records"))  # NaN -> null
    (out_dir / "dashboard_data.json").write_text(
        json.dumps({"meta": meta, "summary": summary, "jobs": records}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(summary["funnel"], indent=1))
    print(f"Wrote {out_dir / 'dashboard_data.json'}")


if __name__ == "__main__":
    main()
