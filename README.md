# Football Odds Analyzer

Local Streamlit analytics tool for historical football odds pattern research across EPL (E0), La Liga (SP1), Bundesliga (D1), Serie A (I1), and Ligue 1 (F1).

## Disclaimer
**This tool is for statistical research only. It does not provide betting advice.**

## Features
- Downloads and caches Football-Data CSV files by selected season/league.
- Cleans finished matches and normalizes opening/closing odds fields.
- Builds:
  - Home odds umbrella analysis
  - Full odds umbrella analysis
  - Exact odds pattern analysis
  - Opening vs Closing comparison
- Computes implied probabilities using normalized inverse-odds.
- Computes StabilityScore (0-100), weighted by sample size, league/season coverage, implied-probability deviation, and league/season consistency.
- Pattern drill-down with match-level exports.

## Install
```bash
pip install -r requirements.txt
```

## Run
```bash
streamlit run app.py
```

## Refresh data
Use **Refresh Data** in sidebar to force re-download (otherwise cached files are reused).

## Odds columns
- `AvgH`, `AvgD`, `AvgA`: opening/pre-close market averages.
- `AvgCH`, `AvgCD`, `AvgCA`: closing market averages.

## Opening vs Closing logic
The app computes umbrella buckets and exact patterns for opening and closing odds separately, then compares matching opening/closing umbrella buckets to identify distribution and stability differences.

## StabilityScore
Weighted score out of 100:
- Sample size: 30%
- League coverage: 20%
- Season coverage: 20%
- Low deviation from implied probabilities: 20%
- Low variance across league-season splits: 10%

Weights and formulas are centralized in `src/scoring.py`.
