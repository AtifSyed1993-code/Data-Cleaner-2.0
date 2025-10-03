#Main to execute the files
#importing the necessary libraries
import os
from File_Handler import open_file, normalize_dataframe, save_file
from Cleaner import data_cleaner
import pandas as pd



def _snapshot_stats(df):
    return {
        "shape": getattr(df, "shape", None),
        "rows": len(df) if df is not None else 0,
        "cols": len(df.columns) if df is not None else 0,
        "missing": int(df.isnull().sum().sum()) if df is not None else 0,
        "duplicates": int(df.duplicated().sum()) if df is not None else 0,
    }

def _print_stats(label, s):
    print(f"{label}: rows={s['rows']}, cols={s['cols']}, missing={s['missing']}, duplicates={s['duplicates']}")

def main():
    try:
        print("Welcome to the Data Cleaning Program!")

        # Step 1: load file (interactive)
        df = open_file()
        if df is None:
            print("No data loaded. Exiting.")
            return

        # quick preview + stats before any changes
        print("\nPreview (first 5 rows):")
        try:
            print(df.head(5).to_string(index=False))
        except Exception:
            print(df.head(5))

        before = _snapshot_stats(df)
        _print_stats("Before cleaning", before)

        # Step 2: normalize
        df = normalize_dataframe(df)
        if df is None:
            print("Normalization failed. Exiting.")
            return

        # Step 3: clean
        cleaned = data_cleaner(df)
        if cleaned is None:
            print("Data cleaning failed. Exiting.")
            return

        # summary after cleaning
        after = _snapshot_stats(cleaned)
        _print_stats("After cleaning", after)

        # if the cleaner attached a report, show short summary
        report = getattr(cleaned, "_cleaning_report", None)
        if report:
            print("\nCleaning report summary:")
            print(f"  duplicates_removed: {report.get('duplicates_removed', 0)}")
            ni = report.get('missing_imputed', {})
            print(f"  missing_imputed (numeric cols): {len(ni.get('numeric', {}))}, categorical cols: {len(ni.get('categorical', {}))}")
            print(f"  outliers_capped: {len(report.get('outliers_capped', {}))}")
            null_cols = report.get('validations', {}).get('all_null_columns', [])
            if null_cols:
                print(f"  all-null columns: {len(null_cols)} -> {null_cols}")

        # Step 4: confirm & save result (only when successful)
        confirm = input("\nSave cleaned data? (Y/n): ").strip().lower()
        if confirm == 'n':
            print("Save cancelled. Exiting.")
            return
        save_file(cleaned)
        print(f"Data cleaned and saved. Final shape: {getattr(cleaned, 'shape', 'unknown')}")

    except KeyboardInterrupt:
        print("\nOperation cancelled by user.")
    except Exception as e:
        print(f"Unexpected error: {e}")

if __name__ == "__main__":
    main()