# Software jobs 2026: code understanding and fast deployment

An analysis of software-engineering job postings whose descriptions ask the employee both to understand existing code and to deploy quickly. The work is one linear pipeline. Each stage reads only what the previous stage wrote, and the final data file records what went into it, so any figure on the dashboard can be traced back to the raw rows and the rules that produced it.

## 1. Files

```
Job Analysis Report/
├── README.md                      this file
├── indeed-Jobs-2026/              STAGE 0  raw data (never modified)
│   ├── jobs.csv                     1,000 postings, one row each
│   ├── companies.csv                536 employers, joined on companyKey
│   └── (jobs/companies .json and .jsonl, dataset-metadata.json, provenance.json, README.md)
│                                    the publisher's other formats and notes; not read by the pipeline
├── analysis/
│   ├── config.json                STAGE 1  every rule: inputs, cohort, signal patterns, requirements, skills, pay
│   ├── analyze_jobs.py            STAGE 2  applies config.json to the raw data; contains no rules of its own
│   ├── output/                    STAGE 3  generated; never edit by hand
│   │   ├── dashboard_data.json      the one file the dashboard reads (meta + summary + jobs)
│   │   ├── swe_jobs_scored.csv      the same per-posting records as a table
│   │   └── target_jobs.csv          the postings that meet both requirements
│   └── _superseded/                 no longer part of the pipeline; safe to delete
│       ├── build_dashboard.py         earlier script that inlined the data into the page
│       ├── dashboard_template.html    earlier page template
│       └── __pycache__/               Python cache
├── dashboard.html                 STAGE 4  presentation; holds no data, loads analysis/output/dashboard_data.json
├── serve_dashboard.py               serves this folder on localhost so the browser may read the JSON
├── serve_dashboard.sh               the same in Bash (Git Bash, WSL, macOS, Linux)
├── serve_dashboard.ps1              the same in PowerShell
└── open_dashboard.bat               Windows shortcut for serve_dashboard.py
```

## 2. How the files are linked

```
jobs.csv ─────────┐
companies.csv ────┤
                  ├─► analyze_jobs.py ─► output/dashboard_data.json ─► dashboard.html
config.json ──────┘         │                    (fetched at run time)
                            └─► swe_jobs_scored.csv, target_jobs.csv   (same records, for spreadsheets)
```

| Stage | File | Reads | Writes | Role |
|---|---|---|---|---|
| 0 | `indeed-Jobs-2026/*.csv` | | | Raw observations |
| 1 | `config.json` | | | The method: what counts as a software posting, a signal, a requirement |
| 2 | `analyze_jobs.py` | stage 0 + stage 1 | stage 3 | Processing |
| 3 | `output/dashboard_data.json` | | | Results, plus a record of how they were made |
| 4 | `dashboard.html` | stage 3 only | | Presentation and interactive filtering |

### Processing steps inside `analyze_jobs.py`

1. **Load** `jobs.csv` and left-join `companies.csv` on `companyKey`.
2. **Select the cohort**: a posting is kept if its Indeed occupation contains `cohort.occupationContains` or its title matches `cohort.titleInclude`, unless the title matches `cohort.titleExclude`.
3. **Split** each description into sentences and test every sentence against every pattern in `signalGroups`. Sentences matching `noisePattern` are ignored for groups marked `noiseFiltered`.
4. **Decide requirements**: a requirement is met when every group in its `allGroups` has at least one signal somewhere in the description. With the supplied config, *code understanding* needs a `code` signal, and *fast deployment* needs a `delivery` signal and a `speed` signal.
5. **Derive** `target` (both requirements met), `segment` (Both / A only / B only / Neither), `strongMatch` (target and one of `explicitSignals`), `matchScore` (number of distinct signals), role family and seniority (from the title), annualised pay, skills, and the best evidence sentences for each requirement.
6. **Write** the records, a summary of counts, and the metadata described below.

### What `dashboard_data.json` contains

| Key | Content |
|---|---|
| `meta.generated` | UTC time of the run |
| `meta.pipeline` | Script and config file names with their SHA-256 hashes |
| `meta.inputs` | Each raw file with its row count and SHA-256 hash |
| `meta.cohort`, `meta.signalGroups`, `meta.requirements`, `meta.noisePattern`, `meta.salary` | The rules exactly as applied, copied from `config.json` |
| `summary.funnel` | Raw postings, cohort size, postings meeting each requirement, both, and strong matches |
| `summary.segments`, `summary.pay`, `summary.signals` | Counts and pay quartiles computed in Python |
| `jobs` | One record per cohort posting: flags, signals, evidence sentences, pay, skills, link |

### How continuity is checked

- **Raw data to results.** The hashes in `meta.inputs` identify the exact raw files. If a raw file changes, the hash changes.
- **Method to results.** `meta.pipeline` hashes the script and the config, and the rules themselves are embedded, so the data file states its own method.
- **Results to presentation.** `dashboard.html` contains no data. It fetches the JSON when it opens, takes its signal names, requirement labels and segment names from `meta`, and computes every chart from `jobs`.
- **Cross-check.** The dashboard recounts the cohort, each requirement, the target and the strong matches from `jobs` and compares them with `summary.funnel`, which Python computed independently. The "Data lineage" panel at the foot of the page reports pass or fail, alongside the hashes and the rules.

## 3. Running it

```
python analysis/analyze_jobs.py # stages 0+1 -> 3 (run from this folder)
python serve_dashboard.py       # opens http://localhost:8765/dashboard.html
./serve_dashboard.sh            # Bash equivalent; optional port: ./serve_dashboard.sh 9000
.\serve_dashboard.ps1           # PowerShell equivalent; optional port: .\serve_dashboard.ps1 -Port 9000
```

Requires Python 3 with pandas (developed on Python 3.10.12, pandas 2.3.3). The run is deterministic: the same raw files and config give the same records; only `meta.generated` differs.

Browsers do not let a page opened straight from disk read another local file. That is why the dashboard is served from localhost; nothing leaves the computer. If you double-click `dashboard.html` instead, it says so and offers a file picker for `dashboard_data.json`.

## 4. Adapting it

All of these are edits to `analysis/config.json` followed by a rerun of `analysis/analyze_jobs.py`. Patterns are Python regular expressions, matched case-insensitively against one sentence. In JSON a backslash is written twice (`\\b`).

| To change | Edit in `analysis/config.json` |
|---|---|
| The data files | `inputs.jobs`, `inputs.companies` (paths relative to the config file; set `companies` to `null` if there is none) |
| Column names of a different dataset | `columns` maps each field the script needs to the column that holds it |
| Which postings are in scope | `cohort.occupationContains`, `cohort.titleInclude`, `cohort.titleExclude` |
| What counts as a signal | Add, remove or reword entries in `signalGroups[].signals`; add a whole group with a new `id` |
| What a requirement needs | `requirements[].allGroups` lists the groups that must all be present; `label` and `definition` are shown on the dashboard |
| Which signals make a "strong" match | `explicitSignals` |
| Skills tracked | `skills` |
| Role families and seniority | `roleFamilies`, `seniority` (first matching rule wins), with their defaults |
| Pay handling | `salary.periodMultipliers`, `salary.maxPlausibleAnnual` |
| Evidence shown per posting | `evidence.sentencesPerRequirement`, `evidence.maxChars` |

To keep several configurations side by side, copy `analysis/config.json`, change `outputDir` in the copy, and run `python analysis/analyze_jobs.py --config analysis/my_config.json`. Point the dashboard at another output by changing `DATA_URL` near the top of the script in `dashboard.html`, or use its file picker.

### What follows automatically and what does not

- **Automatic:** signal names and groups, requirement labels in the evidence and lineage panels, segment names, filter options, every count and chart, and the rules list.
- **Needs an edit in `dashboard.html`:** the page title, the lead sentence and the tile and chart headings are written for "code understanding" and "fast deployment". Reword them if the requirements change meaning.
- **Fixed by design:** exactly two requirements (the analysis compares A, B, both, neither); the script stops with a message otherwise. The record fields the dashboard relies on are `target`, `segment`, `strongMatch`, `matchScore`, `roleFamily`, `seniority`, `workMode`, `salaryMinAnnual`, `salaryMaxAnnual`, `salaryMidAnnual`, `skills`, `datePosted`, `url`, `<groupId>Signals`, `<requirementId>` and `<requirementId>Evidence`. If you change these in the script, raise `meta.schemaVersion` and update the dashboard to match.

## 5. Limits of the method

- Classification is by keyword pattern, so it can miss unusual phrasing and can count a passing mention. Shares are indicative.
- The sample is 1,000 postings from four role-and-city searches; the software postings are almost all from San Francisco and New York.
- Pay is the midpoint of the listed range. Postings without listed pay are excluded from pay figures, and midpoints above `salary.maxPlausibleAnnual` are treated as parsing errors.
