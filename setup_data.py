import os
import json
import shutil
import pandas as pd
from datetime import datetime

# Base paths
base_dir = os.path.dirname(os.path.abspath(__file__)) if '__file__' in locals() else os.getcwd()
data_dir = os.path.join(base_dir, "data")
brazil_dir = os.path.join(data_dir, "brazil")
india_dir = os.path.join(data_dir, "india", "oil_india")
synthetic_dir = os.path.join(data_dir, "synthetic")
models_dir = os.path.join(base_dir, "models")

for d in [brazil_dir, india_dir, synthetic_dir,
          os.path.join(models_dir, "brazil_baseline_v1"),
          os.path.join(models_dir, "india_adapted_v1"),
          os.path.join(models_dir, "brazil_india_combined_v1")]:
    os.makedirs(d, exist_ok=True)

# 1. Copy brazil data
src_incidents = os.path.join(base_dir, "incidents.csv")
dst_brazil_incidents = os.path.join(brazil_dir, "incidents.csv")
if os.path.exists(src_incidents) and not os.path.exists(dst_brazil_incidents):
    shutil.copy2(src_incidents, dst_brazil_incidents)
    print("Copied incidents.csv to data/brazil/incidents.csv")

# Inspect brazil dataset
df_brazil = pd.read_csv(dst_brazil_incidents) if os.path.exists(dst_brazil_incidents) else pd.read_csv(src_incidents)
row_count = len(df_brazil)
original_cols = list(df_brazil.columns)

# 2. Create Brazil metadata.json
brazil_metadata = {
    "dataset_id": "brazil_proxy_v1",
    "dataset_name": "Industrial Safety & Health Analytics Proxy Database",
    "company": "General industrial / source-reported",
    "country": "Brazil",
    "sector": "General industrial",
    "source_url": "https://www.kaggle.com/datasets/ihmstefanini/industrial-safety-and-health-analytics-database",
    "source_type": "real_public_proxy",
    "source_license": "Public / Open Dataset",
    "label_origin": "Source-reported Potential Accident Level (I-V)",
    "version": "1.0.0",
    "created_at": datetime.utcnow().isoformat() + "Z",
    "row_count": row_count,
    "original_columns": original_cols,
    "notes": "Public Brazilian industrial safety proxy dataset. Not Oil India Limited data. Used strictly as an unadapted industrial baseline."
}
with open(os.path.join(brazil_dir, "metadata.json"), "w", encoding="utf-8") as f:
    json.dump(brazil_metadata, f, indent=2)

# 3. Create India metadata.json (not_supplied)
india_metadata = {
    "dataset_id": "oil_india_real_v1",
    "dataset_name": "Oil India Limited Official HSE Incident Dataset",
    "company": "Oil India Limited",
    "country": "India",
    "sector": "Oil and Gas (Upstream & Midstream)",
    "source_url": "Internal OIL HSE Repository",
    "source_type": "authorised_enterprise",
    "source_license": "Confidential / Proprietary",
    "label_origin": "OIL HSE Officer Audited",
    "version": "0.0.0",
    "status": "not_supplied",
    "created_at": datetime.utcnow().isoformat() + "Z",
    "row_count": 0,
    "original_columns": [],
    "notes": "No proprietary Oil India Limited incident dataset has been supplied locally. In accordance with SIH Problem Statement 165 safety and data honesty rules, no real records are fabricated under this directory."
}
with open(os.path.join(india_dir, "metadata.json"), "w", encoding="utf-8") as f:
    json.dump(india_metadata, f, indent=2)

# 4. Create Synthetic Oil & Gas Scenarios
synthetic_scenarios = [
    {
        "incident_id": "SYN-OIL-001",
        "incident_text": "During night shift maintenance at Digboi Well #42, the contract roustabout attempted a high-pressure flange opening on the separator manifold line without executing LOTO or verifying bleed-off. Residual line pressure of 450 PSI blew out the gasket, causing high-velocity hydrocarbon fluid spray directly into the worker's line of fire.",
        "source_type": "synthetic",
        "country": "India",
        "company_context": "Oil India Limited context",
        "sector": "Oil and Gas",
        "incident_type": "Unsafe Act & Near Miss",
        "expected_sif_potential": "SIF-potential",
        "expected_iogp_rules": "Energy Isolation, Line of Fire",
        "rationale": "High pressure energy release (450 PSI) during intervention on manifold with absent LOTO/bleed-off verification. Serious fatality/injury potential."
    },
    {
        "incident_id": "SYN-OIL-002",
        "incident_text": "While inspecting the mud pump suction valve on Rig-07 in Duliajan, the mechanic entered the confined pump pit without obtaining a Confined Space PTW, conducting multi-gas atmospheric testing (H2S/LEL), or stationing a standby attendant.",
        "source_type": "synthetic",
        "country": "India",
        "company_context": "Oil India Limited context",
        "sector": "Oil and Gas",
        "incident_type": "Unsafe Act",
        "expected_sif_potential": "SIF-potential",
        "expected_iogp_rules": "Confined Space",
        "rationale": "Entry into poorly ventilated pit with potential toxic/asphyxiating atmosphere (H2S) without gas test, permit, or rescue standby."
    },
    {
        "incident_id": "SYN-OIL-003",
        "incident_text": "During casing running operations on the drill rig floor, a 25-ton casing collar was hoisted by the hydraulic crane while a roughneck remained standing directly beneath the suspended load on the rotary table.",
        "source_type": "synthetic",
        "country": "India",
        "company_context": "Oil India Limited context",
        "sector": "Oil and Gas",
        "incident_type": "Unsafe Act & Unsafe Condition",
        "expected_sif_potential": "SIF-potential",
        "expected_iogp_rules": "Safe Mechanical Lifting, Line of Fire",
        "rationale": "Personnel positioned directly under heavy suspended load (25 tons) without barricading or exclusion zone."
    },
    {
        "incident_id": "SYN-OIL-004",
        "incident_text": "Welder initiated hot work torch cutting on a bracket adjacent to the crude oil delivery manifold at Moran GGS without conducting a hot work gas test (LEL) or verifying zero energy isolation of the bypass line.",
        "source_type": "synthetic",
        "country": "India",
        "company_context": "Oil India Limited context",
        "sector": "Oil and Gas",
        "incident_type": "Unsafe Act",
        "expected_sif_potential": "SIF-potential",
        "expected_iogp_rules": "Hot Work, Energy Isolation",
        "rationale": "Ignition source introduced in explosive/hydrocarbon zone without gas testing or verified line isolation."
    },
    {
        "incident_id": "SYN-OIL-005",
        "incident_text": "Roustabout was observed climbing the derrick ladder at 18 meters height without clipping the twin lanyard safety harness to the static fall arrest line.",
        "source_type": "synthetic",
        "country": "India",
        "company_context": "Oil India Limited context",
        "sector": "Oil and Gas",
        "incident_type": "Unsafe Act",
        "expected_sif_potential": "SIF-potential",
        "expected_iogp_rules": "Work at Height",
        "rationale": "Elevation > 1.8m (18m derrick ladder) with completely bypassed 100% tie-off fall protection."
    },
    {
        "incident_id": "SYN-OIL-006",
        "incident_text": "During hydraulic fracturing pressure line testing at 5000 PSI, a temporary pipe clamp (jugaad) was used instead of a certified hammer union lock. When pressure reached 3800 PSI, the makeshift clamp sheared off, causing the whip check cable to snap.",
        "source_type": "synthetic",
        "country": "India",
        "company_context": "Oil India Limited context",
        "sector": "Oil and Gas",
        "incident_type": "Unsafe Condition & Near Miss",
        "expected_sif_potential": "SIF-potential",
        "expected_iogp_rules": "Energy Isolation, Line of Fire",
        "rationale": "Extreme pressure line (3800 PSI) with substandard makeshift fitting ('jugaad') failing catastrophically."
    },
    {
        "incident_id": "SYN-OIL-007",
        "incident_text": "During blowout preventer (BOP) stack testing on Rig-12, the technician loosened the hydraulic control choke line fitting before verifying accumulator depressurization and bleed-off.",
        "source_type": "synthetic",
        "country": "India",
        "company_context": "Oil India Limited context",
        "sector": "Oil and Gas",
        "incident_type": "Unsafe Act",
        "expected_sif_potential": "SIF-potential",
        "expected_iogp_rules": "Energy Isolation, Line of Fire",
        "rationale": "High-pressure hydraulic system maintenance without verified depressurization on critical well control barrier."
    },
    {
        "incident_id": "SYN-OIL-008",
        "incident_text": "In the administrative base camp canteen in Duliajan, a tea boy spilled water on the tiled floor near the tea counter. A store clerk slipped and caught his balance without falling or injury.",
        "source_type": "synthetic",
        "country": "India",
        "company_context": "Oil India Limited context",
        "sector": "Oil and Gas",
        "incident_type": "Unsafe Condition",
        "expected_sif_potential": "Non-SIF-potential",
        "expected_iogp_rules": "None",
        "rationale": "Low-energy domestic slip hazard at same level with no critical energy source or high consequence potential."
    },
    {
        "incident_id": "SYN-OIL-009",
        "incident_text": "Office clerk dropped a standard box of printer paper (weight approx 4 kg) from a desk height of 0.8 meters onto the carpeted office floor. No persons were struck.",
        "source_type": "synthetic",
        "country": "India",
        "company_context": "Oil India Limited context",
        "sector": "Oil and Gas",
        "incident_type": "Near Miss",
        "expected_sif_potential": "Non-SIF-potential",
        "expected_iogp_rules": "None",
        "rationale": "Trivial low-mass drop from low height in office environment. No SIF energy precursor."
    },
    {
        "incident_id": "SYN-OIL-010",
        "incident_text": "Operator performing routine daily log sheet entry at the water disposal pump house noticed minor lubricating oil seepage around the electric motor bearing casing. No fire, electrical, or structural hazard.",
        "source_type": "synthetic",
        "country": "India",
        "company_context": "Oil India Limited context",
        "sector": "Oil and Gas",
        "incident_type": "Unsafe Condition",
        "expected_sif_potential": "Non-SIF-potential",
        "expected_iogp_rules": "None",
        "rationale": "Minor housekeeping / preventive maintenance condition with zero life-threatening energy exposure."
    },
    {
        "incident_id": "SYN-OIL-011",
        "incident_text": "Scaffolders erected a 6-meter working platform near the high-voltage overhead transmission line at Wellhead 18 without fitting toe-boards or diagonal cross-braces, while a 15-ton mobile crane swung drill pipes within 1 meter of the unstable scaffold.",
        "source_type": "synthetic",
        "country": "India",
        "company_context": "Oil India Limited context",
        "sector": "Oil and Gas",
        "incident_type": "Unsafe Condition & Unsafe Act",
        "expected_sif_potential": "SIF-potential",
        "expected_iogp_rules": "Work at Height, Safe Mechanical Lifting, Line of Fire",
        "rationale": "Multiple high-risk precursors: unstable elevated scaffold (6m), crane swing collision risk, and electrical proximity."
    },
    {
        "incident_id": "SYN-OIL-012",
        "incident_text": "During chemical batch mixing at the mud plant, an operator attempted to clear a jammed paddle by inserting a metal bar into the hopper without isolating the electric motor breaker or applying a lockout padlock.",
        "source_type": "synthetic",
        "country": "India",
        "company_context": "Oil India Limited context",
        "sector": "Oil and Gas",
        "incident_type": "Unsafe Act",
        "expected_sif_potential": "SIF-potential",
        "expected_iogp_rules": "Energy Isolation",
        "rationale": "Direct limb exposure inside energized rotating machinery without electrical/mechanical LOTO."
    }
]

df_synthetic = pd.DataFrame(synthetic_scenarios)
synthetic_csv_path = os.path.join(synthetic_dir, "oil_gas_scenarios.csv")
df_synthetic.to_csv(synthetic_csv_path, index=False)
print(f"Created {len(df_synthetic)} synthetic scenarios at {synthetic_csv_path}")

# 5. Create Synthetic metadata.json
synthetic_metadata = {
    "dataset_id": "synthetic_oil_gas_v1",
    "dataset_name": "Synthetic Indian Upstream Oil & Gas SIF Scenarios",
    "company": "Oil India Limited context",
    "country": "India",
    "sector": "Oil and Gas",
    "source_url": "Hand-crafted for Smart India Hackathon PS 165",
    "source_type": "synthetic",
    "source_license": "CC-BY-4.0",
    "label_origin": "HSE Domain Expert & EEI SIF Rubric Aligned",
    "version": "1.0.0",
    "created_at": datetime.utcnow().isoformat() + "Z",
    "row_count": len(df_synthetic),
    "original_columns": list(df_synthetic.columns),
    "notes": "SYNTHETIC DEMONSTRATION DATA ONLY. Realistic upstream oilfield operational scenarios created with authentic Indian oil & gas terminology (PTW, LOTO, BOP, jugaad, bleed-off, manifold, derrick, etc.) to evaluate domain adaptation and jargon normalization. NOT ACTUAL OIL INDIA INCIDENT DATA."
}
with open(os.path.join(synthetic_dir, "metadata.json"), "w", encoding="utf-8") as f:
    json.dump(synthetic_metadata, f, indent=2)

print("Data pipeline setup complete!")
