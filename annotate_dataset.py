import os
import sys
import json
import time
import argparse
import pandas as pd
from typing import Dict, Any, List
from backend.safety.gemini_pipeline import extract_sif_analysis

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")

def run_dataset_annotation(
    input_csv: str,
    output_csv: str,
    text_column: str = "Description",
    id_column: str = "Unnamed: 0",
    dataset_name: str = "brazil_proxy_v1",
    limit: int = None,
    dry_run: bool = False,
    resume: bool = True,
    sample_export: str = None
):
    """
    Annotates industrial safety datasets using the SentinelSIF production safety pipeline.
    Saves incremental checkpoints to guarantee fault tolerance.
    """
    if not os.path.exists(input_csv):
        print(f"Error: Input dataset {input_csv} not found.")
        sys.exit(1)

    df_raw = pd.read_csv(input_csv)
    print(f"Loaded {len(df_raw)} records from {input_csv}.")

    if text_column not in df_raw.columns:
        # Fallback detection
        for col in ["Description", "description", "incident_text", "narrative", "Text"]:
            if col in df_raw.columns:
                text_column = col
                break
        else:
            print(f"Error: Text column '{text_column}' not found in dataset. Columns: {list(df_raw.columns)}")
            sys.exit(1)

    print(f"Using narrative column: '{text_column}'")

    if id_column not in df_raw.columns:
        df_raw["incident_id"] = [f"{dataset_name}-{i:04d}" for i in range(len(df_raw))]
        id_column = "incident_id"

    # Handle limit
    if limit is not None and limit > 0:
        df_raw = df_raw.head(limit)
        print(f"Limit applied: processing {len(df_raw)} records.")

    # Check for existing checkpoint
    processed_records: List[Dict[str, Any]] = []
    processed_ids = set()

    if resume and os.path.exists(output_csv):
        try:
            df_existing = pd.read_csv(output_csv)
            processed_records = df_existing.to_dict("records")
            processed_ids = set(df_existing["incident_id"].astype(str))
            print(f"Resuming from existing checkpoint: {len(processed_records)} records already completed.")
        except Exception as e:
            print(f"Warning: Could not read existing checkpoint: {e}")

    if dry_run:
        print(f"[DRY RUN] Would process {len(df_raw) - len(processed_ids)} records. No changes made.")
        return

    # Processing loop
    total_to_process = len(df_raw)
    checkpoint_interval = 10

    for idx, row in df_raw.iterrows():
        inc_id = str(row[id_column])
        if inc_id in processed_ids:
            continue

        raw_text = str(row[text_column])
        if not raw_text or raw_text.strip() == "" or raw_text == "nan":
            continue

        try:
            # Run production extraction
            analysis = extract_sif_analysis(raw_report_text=raw_text)

            record = {
                "incident_id": inc_id,
                "source_dataset": dataset_name,
                "sif_potential": analysis.get("binary_bucket", "SIF-potential"),
                "internal_classification": analysis.get("internal_classification", "Review"),
                "life_saving_rule": analysis.get("primary_iogp_rule") or "None",
                "secondary_rules": "; ".join(analysis.get("secondary_iogp_rules", [])),
                "energy_source": analysis.get("energy_source", "unknown"),
                "control_failure": analysis.get("control_failure", "unclear"),
                "hazard_source": analysis.get("hazard_source", "Unspecified"),
                "failed_barrier": analysis.get("failed_barrier", "Unspecified"),
                "evidence_span": analysis.get("evidence_quote", ""),
                "annotation_confidence": analysis.get("confidence", 0.5),
                "extraction_failed": analysis.get("extraction_failed", False),
                "annotation_source": "gemini_conservative_pipeline",
                "reviewed": False
            }

            processed_records.append(record)
            processed_ids.add(inc_id)

            if len(processed_records) % checkpoint_interval == 0:
                pd.DataFrame(processed_records).to_csv(output_csv, index=False)
                print(f"Checkpoint saved: {len(processed_records)}/{total_to_process} records completed.")

        except Exception as err:
            print(f"Error processing record {inc_id}: {err}")
            # Fallback record
            processed_records.append({
                "incident_id": inc_id,
                "source_dataset": dataset_name,
                "sif_potential": "SIF-potential",
                "internal_classification": "Review",
                "life_saving_rule": "None",
                "secondary_rules": "",
                "energy_source": "unknown",
                "control_failure": "unclear",
                "hazard_source": "Extraction Error",
                "failed_barrier": "None",
                "evidence_span": raw_text[:60],
                "annotation_confidence": 0.0,
                "extraction_failed": True,
                "annotation_source": "error_fallback",
                "reviewed": False
            })

    # Save final CSV
    df_out = pd.DataFrame(processed_records)
    df_out.to_csv(output_csv, index=False)
    print(f"Annotation complete! Saved {len(df_out)} annotated records to {output_csv}")

    # Export spot-check sample (25 records)
    if sample_export:
        sample_size = min(25, len(df_out))
        sample_df = df_out.sample(n=sample_size, random_state=42) if len(df_out) >= sample_size else df_out
        sample_df.to_csv(sample_export, index=False)
        print(f"Spot-check sample ({len(sample_df)} records) exported to {sample_export}")

    # Calculate and display evaluation metrics
    print("\n" + "="*50)
    print("ANNOTATION PIPELINE EVALUATION METRICS")
    print("="*50)
    sif_count = sum(1 for r in processed_records if r["sif_potential"] == "SIF-potential")
    review_count = sum(1 for r in processed_records if r["internal_classification"] == "Review")
    non_sif_count = sum(1 for r in processed_records if r["sif_potential"] == "Non-SIF-potential")
    total_valid = len(processed_records)

    exact_matches = sum(1 for r in processed_records if r["evidence_span"] and r["evidence_span"] in df_raw[df_raw[id_column].astype(str) == r["incident_id"]][text_column].values[0]) if total_valid > 0 else 0

    print(f"Total Annotated Records: {total_valid}")
    print(f"SIF-Potential Count (incl. Review): {sif_count} ({sif_count/total_valid*100:.1f}%)" if total_valid > 0 else "")
    print(f"Non-SIF Potential Count: {non_sif_count} ({non_sif_count/total_valid*100:.1f}%)" if total_valid > 0 else "")
    print(f"Review Required Rate: {review_count}/{total_valid} ({review_count/total_valid*100:.1f}%)" if total_valid > 0 else "")
    print(f"Verbatim Evidence Exact Match Rate: {exact_matches}/{total_valid} ({exact_matches/total_valid*100:.1f}%)" if total_valid > 0 else "")
    print("="*50 + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="SentinelSIF Dataset Annotation Pipeline")
    parser.add_argument("--input", default="data/brazil/incidents.csv", help="Path to input incident CSV")
    parser.add_argument("--output", default="data/brazil/annotated_incidents.csv", help="Path to output annotated CSV")
    parser.add_argument("--text-col", default="Description", help="Incident narrative column name")
    parser.add_argument("--limit", type=int, default=None, help="Process only first N records")
    parser.add_argument("--dry-run", action="store_true", help="Inspect without modifying")
    parser.add_argument("--no-resume", action="store_true", help="Start from beginning without checkpoint")
    parser.add_argument("--export-sample", default="data/brazil/spot_check_sample_25.csv", help="Export spot check sample CSV")

    args = parser.parse_args()
    run_dataset_annotation(
        input_csv=args.input,
        output_csv=args.output,
        text_column=args.text_col,
        limit=args.limit,
        dry_run=args.dry_run,
        resume=not args.no_resume,
        sample_export=args.export_sample
    )
