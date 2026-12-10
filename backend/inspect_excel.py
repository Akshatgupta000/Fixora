"""Quick inspection script to discover column names in AISHE Excel files."""
import pandas as pd
import glob
import os

BASE = r"d:\Capstone\Fix\Fixora\Fixora\data\aishe"

def inspect_file(path, nrows=3):
    print(f"\n{'='*70}")
    print(f"FILE: {os.path.basename(path)}")
    print(f"{'='*70}")
    try:
        xl = pd.ExcelFile(path)
        print(f"  Sheets: {xl.sheet_names}")
        for sheet in xl.sheet_names:
            df = pd.read_excel(path, sheet_name=sheet, nrows=nrows)
            print(f"\n  -- Sheet: '{sheet}' --")
            print(f"  Columns ({len(df.columns)}): {list(df.columns)}")
            if len(df) > 0:
                print(f"  Sample row[0]: {df.iloc[0].to_dict()}")
    except Exception as e:
        print(f"  ERROR: {e}")

# Universities
univ_dir = os.path.join(BASE, "universities")
for f in sorted(glob.glob(os.path.join(univ_dir, "*.xlsx"))):
    inspect_file(f)

# Colleges
coll_dir = os.path.join(BASE, "colleges")
for f in sorted(glob.glob(os.path.join(coll_dir, "*.xlsx"))):
    inspect_file(f)

print("\n\nDONE")
