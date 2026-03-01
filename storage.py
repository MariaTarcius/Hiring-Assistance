import csv
import hashlib
import os
import time
from datetime import datetime
from typing import Dict, Any

import pandas as pd


STORAGE_FILE = "candidate_sessions.csv"
EXCEL_FILE = "candidate_sessions.xlsx"
FIELDNAMES = [
    "session_id",
    "timestamp_utc",
    "full_name",
    "email",
    "email_hash",
    "phone_hash",
    "years_experience",
    "desired_positions",
    "location",
    "tech_stack",
]


def _hash_value(value: str) -> str:
    """
    Hash sensitive values (like email or phone) so we never store them in plain text.
    """
    if not value:
        return ""
    return hashlib.sha256(value.strip().encode("utf-8")).hexdigest()


def _build_row(session_id: str, snapshot: Dict[str, Any]) -> Dict[str, Any]:
    """Build a single row dict for CSV/Excel from session_id and candidate snapshot."""
    email_raw = (snapshot.get("email_address") or "").strip()
    if email_raw == "NA":
        email_display = "NA"
        email_hash_val = ""
    elif email_raw:
        email_display = "Provided"
        email_hash_val = _hash_value(email_raw)
    else:
        email_display = ""
        email_hash_val = ""

    return {
        "session_id": session_id,
        "timestamp_utc": datetime.utcnow().isoformat(),
        "full_name": (snapshot.get("full_name") or "").strip(),
        "email": email_display,
        "email_hash": email_hash_val,
        "phone_hash": _hash_value(snapshot.get("phone_number", "")) if (snapshot.get("phone_number") or "").strip() != "NA" else "",
        "years_experience": (snapshot.get("years_experience") or "").strip(),
        "desired_positions": (snapshot.get("desired_positions") or "").strip(),
        "location": (snapshot.get("location") or "").strip(),
        "tech_stack": (snapshot.get("tech_stack") or "").strip(),
    }


def _write_csv_row(path: str, row: Dict[str, Any], write_header: bool) -> None:
    """Write one row to a CSV file; used for primary and fallback paths."""
    with open(path, mode="a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        if write_header:
            writer.writeheader()
        writer.writerow(row)


def save_session_snapshot(session_id: str, snapshot: Dict[str, Any]) -> None:
    """
    Persist a snapshot of candidate details to a local CSV file.
    If the file is locked (e.g. open in Excel), retries once then writes to a fallback file.
    """
    os.makedirs(os.path.dirname(STORAGE_FILE) or ".", exist_ok=True)
    row = _build_row(session_id, snapshot)
    file_exists = os.path.isfile(STORAGE_FILE)

    try:
        _write_csv_row(STORAGE_FILE, row, not file_exists)
        return
    except PermissionError:
        time.sleep(0.5)
        try:
            _write_csv_row(STORAGE_FILE, row, not file_exists)
            return
        except PermissionError:
            pass
        # Fallback: write to a new timestamped file so we don't lose data
        fallback_path = f"candidate_sessions_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.csv"
        _write_csv_row(fallback_path, row, True)


def save_session_snapshot_to_excel(session_id: str, snapshot: Dict[str, Any]) -> None:
    """
    Append a snapshot of candidate details to candidate_sessions.xlsx.
    If the file is locked (e.g. open in Excel), writes to a timestamped fallback file.
    """
    os.makedirs(os.path.dirname(EXCEL_FILE) or ".", exist_ok=True)
    row = _build_row(session_id, snapshot)
    new_df = pd.DataFrame([row])

    for attempt in range(2):
        path = EXCEL_FILE if attempt == 0 else f"candidate_sessions_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.xlsx"
        try:
            if os.path.isfile(path) and path == EXCEL_FILE:
                try:
                    existing = pd.read_excel(path, engine="openpyxl")
                    combined = pd.concat([existing, new_df], ignore_index=True)
                except Exception:
                    combined = new_df
            else:
                combined = new_df
            combined.to_excel(path, index=False, engine="openpyxl")
            return
        except PermissionError:
            if attempt == 0:
                time.sleep(0.5)
            else:
                raise

