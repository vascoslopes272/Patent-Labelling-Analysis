"""
audit_utils.py — data integrity auditing for the patent classification pipeline.

Operates on the flat row schema used by ml_predict_labels_Batch_NN.xlsx:
    Patent_ID | Section | Sub_Dimension | Field | Definition | Options |
    Value | Confidence | Source | Image_Path | Needs_Review

Section values include the verification phases T1, T2, G1, M1, M2, M3.
T2 rows are the ones that reference figures on physical storage (Image_Path),
typically rooted under the 11TB mount:
    /mnt/storage_11tb/Drive_files_to_syncronize/...

Public API
----------
build_dataset_audit(df, storage_base_path)      -> pd.DataFrame
cross_reference_master(current_df, master_list_path) -> pd.DataFrame
"""

from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)
if not logger.handlers:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")

REQUIRED_AUDIT_COLUMNS = ["Patent_ID", "Section", "Value", "Image_Path", "Needs_Review"]
T2_SECTION = "T2"
HUMAN_REQUIRED_SENTINEL = "human_required"


def _row_needs_review(value) -> bool:
    """Needs_Review is stored as 1.0/0.0/NaN in the real workbooks; tolerate bool/str too."""
    if pd.isna(value):
        return False
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", HUMAN_REQUIRED_SENTINEL}
    try:
        return bool(value)
    except (TypeError, ValueError):
        return False


def _resolve_image_path(image_path: str, storage_base_path: Path) -> Path:
    """Image_Path in the source data may already be absolute (matched dir layout)
    or relative to storage_base_path; resolve either case."""
    p = Path(image_path)
    if p.is_absolute():
        return p
    return storage_base_path / p


def build_dataset_audit(df: pd.DataFrame, storage_base_path: str | Path) -> pd.DataFrame:
    """Audit a batch DataFrame for T2 image-path integrity and review flags.

    For T2-section rows, verifies the Image_Path exists on disk under
    storage_base_path. Also isolates any row (any section) where Needs_Review
    is truthy or Value == 'human_required'. Anomalies are grouped by
    Patent_ID with a descriptive reason string.

    Parameters
    ----------
    df : pd.DataFrame
        Batch rows, expected to follow the Patent_ID/Section/.../Needs_Review schema.
    storage_base_path : str | Path
        Root of the physical storage mount (e.g. the 11TB drive) used to resolve
        relative Image_Path values.

    Returns
    -------
    pd.DataFrame
        Columns: Patent_ID, Section, Field, Reason, Image_Path. One row per
        anomaly found; empty (but correctly columned) if none.
    """
    try:
        if df is None or df.empty:
            logger.warning("build_dataset_audit: received empty or None DataFrame; returning empty audit.")
            return pd.DataFrame(columns=["Patent_ID", "Section", "Field", "Reason", "Image_Path"])

        missing_cols = [c for c in REQUIRED_AUDIT_COLUMNS if c not in df.columns]
        if missing_cols:
            raise ValueError(f"build_dataset_audit: input DataFrame is missing required columns: {missing_cols}")

        storage_base_path = Path(storage_base_path)
        if not storage_base_path.exists():
            logger.warning(
                "build_dataset_audit: storage_base_path %s does not exist on this machine; "
                "all T2 path checks will be reported as missing.", storage_base_path,
            )

        anomalies: list[dict] = []

        for idx, row in df.iterrows():
            patent_id = row.get("Patent_ID")
            section = row.get("Section")
            field = row.get("Field")
            image_path = row.get("Image_Path")
            needs_review = row.get("Needs_Review")
            value = row.get("Value")

            try:
                if section == T2_SECTION:
                    if pd.isna(image_path) or not str(image_path).strip():
                        anomalies.append({
                            "Patent_ID": patent_id, "Section": section, "Field": field,
                            "Reason": "T2 row has no Image_Path recorded",
                            "Image_Path": image_path,
                        })
                    else:
                        resolved = _resolve_image_path(str(image_path), storage_base_path)
                        if not resolved.exists():
                            anomalies.append({
                                "Patent_ID": patent_id, "Section": section, "Field": field,
                                "Reason": f"T2 image path does not exist on disk: {resolved}",
                                "Image_Path": str(image_path),
                            })

                if _row_needs_review(needs_review):
                    anomalies.append({
                        "Patent_ID": patent_id, "Section": section, "Field": field,
                        "Reason": "Needs_Review flag is set for this row",
                        "Image_Path": image_path,
                    })

                if isinstance(value, str) and value.strip().lower() == HUMAN_REQUIRED_SENTINEL:
                    anomalies.append({
                        "Patent_ID": patent_id, "Section": section, "Field": field,
                        "Reason": "Value marked as 'human_required'",
                        "Image_Path": image_path,
                    })
            except Exception:
                logger.exception("build_dataset_audit: failed processing row %s (Patent_ID=%s)", idx, patent_id)
                anomalies.append({
                    "Patent_ID": patent_id, "Section": section, "Field": field,
                    "Reason": "Row raised an unexpected error during audit; see logs",
                    "Image_Path": image_path,
                })

        audit_df = pd.DataFrame(anomalies, columns=["Patent_ID", "Section", "Field", "Reason", "Image_Path"])

        if not audit_df.empty:
            audit_df = (
                audit_df.sort_values(["Patent_ID", "Section", "Field"])
                .reset_index(drop=True)
            )

        logger.info(
            "build_dataset_audit: scanned %d rows, found %d anomalies across %d patents.",
            len(df), len(audit_df), audit_df["Patent_ID"].nunique() if not audit_df.empty else 0,
        )
        return audit_df

    except Exception:
        logger.exception("build_dataset_audit: fatal error while building audit; returning empty result.")
        return pd.DataFrame(columns=["Patent_ID", "Section", "Field", "Reason", "Image_Path"])


def cross_reference_master(current_df: pd.DataFrame, master_list_path: str | Path) -> pd.DataFrame:
    """Compare Patent_IDs present in the current batch against a master checklist CSV.

    Parameters
    ----------
    current_df : pd.DataFrame
        Current batch rows; must contain a Patent_ID column.
    master_list_path : str | Path
        Path to a CSV file with (at minimum) a Patent_ID column representing
        the full collection target.

    Returns
    -------
    pd.DataFrame
        Columns: Patent_ID, Status. One row per Patent_ID present in the
        master list but absent from current_df (Status='missing_from_batch').
        Empty (but correctly columned) if the batch is complete or on error.
    """
    try:
        if current_df is None or "Patent_ID" not in current_df.columns:
            raise ValueError("cross_reference_master: current_df is missing a 'Patent_ID' column.")

        master_list_path = Path(master_list_path)
        if not master_list_path.exists():
            raise FileNotFoundError(f"cross_reference_master: master list not found at {master_list_path}")

        master_df = pd.read_csv(master_list_path)
        if "Patent_ID" not in master_df.columns:
            raise ValueError(
                f"cross_reference_master: master list at {master_list_path} has no 'Patent_ID' column "
                f"(found columns: {list(master_df.columns)})"
            )

        current_ids = set(current_df["Patent_ID"].dropna().unique())
        master_ids = set(master_df["Patent_ID"].dropna().unique())

        missing_ids = sorted(master_ids - current_ids)

        missing_df = pd.DataFrame(
            {"Patent_ID": missing_ids, "Status": ["missing_from_batch"] * len(missing_ids)}
        )

        logger.info(
            "cross_reference_master: master=%d, current_batch=%d, missing=%d.",
            len(master_ids), len(current_ids), len(missing_df),
        )
        return missing_df

    except Exception:
        logger.exception("cross_reference_master: fatal error while cross-referencing master list; returning empty result.")
        return pd.DataFrame(columns=["Patent_ID", "Status"])
