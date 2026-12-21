import json
from datetime import date
from pathlib import Path

import pandas as pd

DATA_DIR = Path("data")
APPROVED_CSV = DATA_DIR / "traceability_approved.csv"
CUSTOMER_CSV = DATA_DIR / "customer_requirements.csv"
OUTPUT_JSON = DATA_DIR / "metrics_summary.json"
OUTPUT_MD = DATA_DIR / "metrics_summary.md"

# Casos intencionalmente ambiguos en tu dataset sintético
EXPECTED_AMBIGUOUS_IDS = {
    "CUST_REQ_004",
    "CUST_REQ_008",
    "CUST_REQ_011",
    "CUST_REQ_014",
}


def load_csv_safe(path: Path) -> pd.DataFrame:
    for enc in ("utf-8-sig", "cp1252", "utf-8"):
        try:
            return pd.read_csv(path, encoding=enc)
        except UnicodeDecodeError:
            continue
    return pd.read_csv(path, encoding="utf-8", errors="replace")


def compute_metrics() -> None:
    if not APPROVED_CSV.exists():
        raise FileNotFoundError(
            f"No se encontró {APPROVED_CSV}. Guarda primero el baseline en Streamlit."
        )

    df = load_csv_safe(APPROVED_CSV)

    # Normalizar columnas clave
    df["is_ambiguous"] = df["is_ambiguous"].astype(str).str.lower().isin(["true", "1", "yes"])
    df["human_review_status"] = df["human_review_status"].fillna("PENDING").str.strip().str.upper()
    df["sys_id"] = df["sys_id"].fillna("").astype(str).str.strip()
    df["verification_method"] = df["verification_method"].fillna("").astype(str).str.strip()

    total_rows = len(df)
    unique_cust = df["customer_id"].nunique()
    total_cust_input = len(load_csv_safe(CUSTOMER_CSV)) if CUSTOMER_CSV.exists() else unique_cust

    # Trazabilidad
    rows_with_sys_id = int((df["sys_id"] != "").sum())
    trace_coverage_pct = (rows_with_sys_id / total_rows * 100) if total_rows else 0.0
    rows_with_verif = int((df["verification_method"] != "").sum())
    verif_coverage_pct = (rows_with_verif / rows_with_sys_id * 100) if rows_with_sys_id else 0.0

    # Ambigüedad a nivel de customer_id único
    flagged_ids = set(df.loc[df["is_ambiguous"], "customer_id"].astype(str).str.strip())
    tp = len(flagged_ids & EXPECTED_AMBIGUOUS_IDS)
    fp = len(flagged_ids - EXPECTED_AMBIGUOUS_IDS)
    fn = len(EXPECTED_AMBIGUOUS_IDS - flagged_ids)

    recall = (tp / len(EXPECTED_AMBIGUOUS_IDS) * 100) if EXPECTED_AMBIGUOUS_IDS else 0.0
    precision = (tp / (tp + fp) * 100) if (tp + fp) else 0.0

    # Desglose HITL
    status_counts = df["human_review_status"].value_counts().to_dict()
    verif_counts = df.loc[df["verification_method"] != "", "verification_method"].value_counts().to_dict()

    reviewed_rows = sum(status_counts.get(s, 0) for s in ("APPROVED", "EDITED", "REJECTED"))
    clean_approval_pct = (status_counts.get("APPROVED", 0) / total_rows * 100) if total_rows else 0.0
    hitl_completion_pct = (reviewed_rows / total_rows * 100) if total_rows else 0.0

    summary = {
        "baseline_date": str(date.today()),
        "source_file": str(APPROVED_CSV),
        "customer_requirements_input": total_cust_input,
        "customer_requirements_covered": unique_cust,
        "system_requirement_rows": total_rows,
        "traceability_coverage_pct": round(trace_coverage_pct, 1),
        "verification_method_coverage_pct": round(verif_coverage_pct, 1),
        "ambiguity": {
            "expected_ids": sorted(EXPECTED_AMBIGUOUS_IDS),
            "flagged_ids": sorted(flagged_ids),
            "true_positives": tp,
            "false_positives": fp,
            "false_negatives": fn,
            "recall_pct": round(recall, 1),
            "precision_pct": round(precision, 1),
        },
        "hitl_status_counts": status_counts,
        "clean_approval_rate_pct": round(clean_approval_pct, 1),
        "hitl_completion_pct": round(hitl_completion_pct, 1),
        "verification_method_counts": verif_counts,
    }

    OUTPUT_JSON.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    md = f"""## Evaluation & Metrics (Baseline: {summary['baseline_date']})

| Metric | Target / Expected | Actual (Post-HITL) | Notes |
| :--- | :--- | :--- | :--- |
| Customer requirements processed (`CUST_REQ`) | {total_cust_input} | {unique_cust} | Synthetic HVAC dataset |
| Generated system rows (`SYS_REQ`) | 1–3 per `CUST_REQ` | {total_rows} | Traceable via `customer_id` → `sys_id` |
| Traceability coverage (`sys_id` assigned) | 100% | {trace_coverage_pct:.1f}% | {rows_with_sys_id}/{total_rows} rows linked |
| Verification method coverage | 100% of `SYS_REQ` | {verif_coverage_pct:.1f}% | {rows_with_verif}/{rows_with_sys_id} rows assigned |
| Ambiguity detection recall | {len(EXPECTED_AMBIGUOUS_IDS)}/{len(EXPECTED_AMBIGUOUS_IDS)} (100%) | {tp}/{len(EXPECTED_AMBIGUOUS_IDS)} ({recall:.1f}%) | Flagged: {', '.join(sorted(flagged_ids)) or 'None'} |
| Ambiguity detection precision | 100% | {precision:.1f}% | FP: {fp}, FN: {fn} |
| Clean approval rate (`APPROVED`) | Non-ambiguous baseline | {clean_approval_pct:.1f}% | {status_counts.get('APPROVED', 0)}/{total_rows} rows |
| Human review completion (`APPROVED`/`EDITED`/`REJECTED`) | 100% non-blocked | {hitl_completion_pct:.1f}% | PENDING: {status_counts.get('PENDING', 0)}, EDITED: {status_counts.get('EDITED', 0)}, REJECTED: {status_counts.get('REJECTED', 0)} |

**Verification method breakdown:** {verif_counts}
"""
    OUTPUT_MD.write_text(md, encoding="utf-8")

    print(md)
    print(f"Saved JSON: {OUTPUT_JSON}")
    print(f"Saved Markdown: {OUTPUT_MD}")


if __name__ == "__main__":
    compute_metrics()
