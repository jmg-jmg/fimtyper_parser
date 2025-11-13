#!/usr/bin/env python

from pathlib import Path
from datetime import datetime
import pandas as pd
import re


def parse_results_file(results_path, verbose=False):
    """
    Parse a single results_tab.txt from fimtyper.

    Cases:
      1) 'No FimH type found.' → single summary row
      2) Table after 'FimH type - ...' (e.g. 'FimH type - E.coli')
    """
    if verbose:
        print(f"    Reading: {results_path}")

    with results_path.open("r", encoding="utf-8", errors="ignore") as f:
        lines = [line.strip() for line in f if line.strip()]

    if not lines:
        if verbose:
            print("    - File is empty after stripping lines.")
        return []

    # ---- Case 1: No FimH type found ----
    for line in lines:
        if "No FimH type found" in line:
            if verbose:
                print("    - Detected 'No FimH type found' message.")
            return [{
                "Fimtype": "No FimH type found.",
                "Identity": "",
                "Query/HSP": "",
                "Contig": "",
                "Position in contig": "",
                "Accession no.": ""
            }]

    # ---- Case 2: Table after 'FimH type - ...' ----
    table_anchor_idx = None
    for i, line in enumerate(lines):
        if "FimH type -" in line:  # e.g. "FimH type - E.coli"
            table_anchor_idx = i
            break

    if table_anchor_idx is None:
        if verbose:
            print("    - WARNING: Could not find 'FimH type -' anchor line.")
            for ln in lines:
                print(f"        {ln}")
        return []

    # Header should be the next non-empty line after the anchor
    header_idx = None
    for j in range(table_anchor_idx + 1, len(lines)):
        candidate = lines[j]
        if candidate:
            header_idx = j
            break

    if header_idx is None:
        if verbose:
            print("    - WARNING: Could not find header line after 'FimH type - ...'.")
        return []

    header_line = lines[header_idx]

    # Prefer tabs; fall back to any whitespace
    if "\t" in header_line:
        header_cols = header_line.split("\t")
    else:
        header_cols = re.split(r"\s+", header_line)

    if verbose:
        print(f"    - Anchor at line {table_anchor_idx}: {lines[table_anchor_idx]}")
        print(f"    - Header at line {header_idx}: {header_cols}")

    records = []

    # Data rows follow header until another section or EOF
    for row_line in lines[header_idx + 1:]:
        if "FimH type" in row_line or "Please contact curator" in row_line:
            if verbose:
                print(f"    - Stopping table parse at line: {row_line}")
            break

        if not row_line:
            continue

        if "\t" in row_line:
            row_parts = row_line.split("\t")
        else:
            row_parts = re.split(r"\s+", row_line)

        if len(row_parts) < 1:
            continue

        # Normalize length to header length
        if len(row_parts) < len(header_cols):
            row_parts = row_parts + [""] * (len(header_cols) - len(row_parts))
        elif len(row_parts) > len(header_cols):
            row_parts = row_parts[:len(header_cols)]

        record = dict(zip(header_cols, row_parts))
        records.append(record)

    if verbose:
        print(f"    - Parsed {len(records)} data row(s) from this file.")

    return records


def build_summary(input_dir):
    """
    Traverse input_dir, find subfolders containing results_tab.txt,
    and build a summary table.
    """
    input_path = Path(input_dir)
    if not input_path.is_dir():
        raise ValueError(f"Input path is not a directory: {input_dir}")

    all_rows = []
    processed_ids = []
    missing_results = []
    no_data_rows = []

    subdirs = sorted([p for p in input_path.iterdir() if p.is_dir()])
    print(f"\nFound {len(subdirs)} subfolder(s) in: {input_path}\n")

    for sub in subdirs:
        print(f"▶ Processing folder: {sub.name}")
        results_path = sub / "results_tab.txt"

        if not results_path.is_file():
            print("  - Skipped: results_tab.txt not found.")
            missing_results.append(sub.name)
            continue

        parsed_rows = parse_results_file(results_path, verbose=True)

        if not parsed_rows:
            print("  - WARNING: results_tab.txt found but no usable data rows.")
            no_data_rows.append(sub.name)
            continue

        for row in parsed_rows:
            row_with_id = {"id": sub.name}
            row_with_id.update(row)
            all_rows.append(row_with_id)

        processed_ids.append(sub.name)
        print(f"  - OK: {len(parsed_rows)} row(s) added.\n")

    info = {
        "processed_ids": processed_ids,
        "missing_results": missing_results,
        "no_data_rows": no_data_rows,
        "total_subdirs": len(subdirs),
        "total_rows": len(all_rows),
    }

    return all_rows, info


def prompt_for_input_dir():
    """Ask user for input directory until valid or blank to quit."""
    while True:
        input_dir = input("Enter path to fimtyper folder (or leave blank to exit): ").strip()
        if not input_dir:
            print("No path provided. Exiting.")
            return None
        path = Path(input_dir)
        if path.is_dir():
            return str(path)
        else:
            print(f"Path does not exist or is not a directory: {input_dir}\nPlease try again.\n")


def main():
    input_dir = prompt_for_input_dir()
    if input_dir is None:
        return

    print(f"\nUsing input directory: {input_dir}")

    rows, info = build_summary(input_dir)

    print("\n──────────────── SUMMARY ────────────────")
    print(f"Total subfolders scanned: {info['total_subdirs']}")
    print(f"Folders successfully processed: {len(info['processed_ids'])}")
    print(f"Folders with missing results_tab.txt: {len(info['missing_results'])}")
    print(f"Folders with results_tab.txt but no usable data rows: {len(info['no_data_rows'])}")
    print(f"Total data rows collected: {info['total_rows']}")
    print("────────────────────────────────────────\n")

    if info["processed_ids"]:
        print("Processed folders:")
        for name in info["processed_ids"]:
            print(f"  - {name}")
        print()

    if info["missing_results"]:
        print("Folders missing results_tab.txt:")
        for name in info["missing_results"]:
            print(f"  - {name}")
        print()

    if info["no_data_rows"]:
        print("Folders with results_tab.txt but empty/unusable data:")
        for name in info["no_data_rows"]:
            print(f"  - {name}")
        print()

    if not rows:
        print("No data collected. No Excel file will be written.")
        return

    # Column order for output
    desired_cols = [
        "id",
        "Fimtype",
        "Identity",
        "Query/HSP",
        "Contig",
        "Position in contig",
        "Accession no.",
    ]

    df = pd.DataFrame(rows)
    for col in desired_cols:
        if col not in df.columns:
            df[col] = ""
    df = df[desired_cols]

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_path = Path(input_dir) / f"fimtyper_summary_{timestamp}.xlsx"

    print(f"Writing Excel file with {len(df)} row(s)...")
    df.to_excel(out_path, index=False)
    print(f"\n✅ Summary written to:\n{out_path}\n")


if __name__ == "__main__":
    main()
