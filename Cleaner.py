# data_cleaner.py

import pandas as pd

def data_cleaner(df, num_impute='median', cat_impute='MISSING', outlier_method='iqr', report_changes=True):
    """
    Fully automated data cleaning pipeline.

    Args:
        df: Input DataFrame (already normalized)
        num_impute: 'median' | 'mean' | dict(column->value) | None
        cat_impute: scalar value to fill categorical missing values, or dict(column->value), or None
        outlier_method: 'iqr' (default) | 'none' (disable capping)
        report_changes: if True attach a report dict to df._cleaning_report and print a summary

    Returns:
        Cleaned DataFrame (same object type). A report is attached as df._cleaning_report if report_changes True.
    """
    if df is None:
        print("DataFrame is None")
        return None

    if df.empty:
        print("DataFrame is empty")
        return df

    report = {
        'duplicates_removed': 0,
        'missing_imputed': {'numeric': {}, 'categorical': {}},
        'outliers_capped': {},
        'validations': {}
    }

    # Work on the passed DataFrame in-place (caller keeps reference) but preserve dtypes as much as possible.
    try:
        # --- 1. Remove Duplicates ---
        initial_rows = len(df)
        df.drop_duplicates(keep='first', inplace=True)
        report['duplicates_removed'] = initial_rows - len(df)
        if report_changes:
            print(f"Duplicates removed: {report['duplicates_removed']} rows dropped.")
    except Exception as e:
        print(f"Error handling duplicates: {e}")
        return None

    # --- 2. Handle Missing Values ---
    try:
        num_cols = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
        cat_cols = [c for c in df.columns if pd.api.types.is_object_dtype(df[c]) or pd.api.types.is_categorical_dtype(df[c]) or pd.api.types.is_string_dtype(df[c])]

        # Numeric imputation
        if isinstance(num_impute, dict):
            num_map = num_impute
        else:
            num_map = {}
            for col in num_cols:
                if num_impute == 'median':
                    num_map[col] = df[col].median()
                elif num_impute == 'mean':
                    num_map[col] = df[col].mean()
                else:
                    num_map[col] = None  # no imputation

        for col in num_cols:
            if df[col].isnull().any() and num_map.get(col) is not None:
                before_nulls = df[col].isnull().sum()
                df[col].fillna(num_map[col], inplace=True)
                after_nulls = df[col].isnull().sum()
                report['missing_imputed']['numeric'][col] = int(before_nulls - after_nulls)

        # Categorical imputation
        if isinstance(cat_impute, dict):
            cat_map = cat_impute
        else:
            cat_map = {col: cat_impute for col in cat_cols}

        for col in cat_cols:
            if df[col].isnull().any() and cat_map.get(col) is not None:
                before_nulls = df[col].isnull().sum()
                df[col].fillna(cat_map[col], inplace=True)
                after_nulls = df[col].isnull().sum()
                report['missing_imputed']['categorical'][col] = int(before_nulls - after_nulls)

        if report_changes:
            print(f"Missing values imputed: Numeric ({num_impute if not isinstance(num_impute, dict) else 'custom'}), Categorical ({'custom' if isinstance(cat_impute, dict) else str(cat_impute)}).")
    except Exception as e:
        print(f"Error handling missing values: {e}")
        return None

    # --- 3. Handle Outliers (IQR capping by default) ---
    try:
        if outlier_method == 'iqr':
            num_cols = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
            for col in num_cols:
                # Skip low-cardinality or constant columns
                if df[col].nunique() < 15:
                    continue
                if df[col].std() == 0 or df[col].dropna().empty:
                    continue
                uniqueness_ratio = df[col].nunique() / len(df)
                if uniqueness_ratio > 0.95:
                    continue

                before_vals = df[col].copy()
                Q1 = df[col].quantile(0.25)
                Q3 = df[col].quantile(0.75)
                IQR = Q3 - Q1
                if IQR == 0 or pd.isna(IQR):
                    continue
                lower_bound = Q1 - 1.5 * IQR
                upper_bound = Q3 + 1.5 * IQR

                df[col] = df[col].clip(lower=lower_bound, upper=upper_bound)

                # Count how many values changed (excluding NaNs)
                changed = ((before_vals != df[col]) & before_vals.notna()).sum()
                if changed:
                    report['outliers_capped'][col] = int(changed)

            if report_changes:
                print(f"Outliers managed: Values capped using IQR where applicable. Columns affected: {len(report['outliers_capped'])}")
        else:
            if report_changes:
                print("Outlier capping skipped (outlier_method='none' or unsupported).")
    except Exception as e:
        print(f"Error handling outliers: {e}")
        return None

    # --- 4. Basic validation checks ---
    try:
        # Example validations: no columns lost, types remain consistent for numeric cols, and no unexpected all-null columns
        report['validations']['row_count'] = len(df)
        report['validations']['col_count'] = len(df.columns)
        null_cols = [c for c in df.columns if df[c].isnull().all()]
        report['validations']['all_null_columns'] = null_cols
        if report_changes:
            print(f"Validation: rows={report['validations']['row_count']}, cols={report['validations']['col_count']}, all-null cols={len(null_cols)}")
    except Exception as e:
        print(f"Error during validation: {e}")

    # Attach report to DataFrame for caller inspection
    if report_changes:
        try:
            setattr(df, '_cleaning_report', report)
        except Exception:
            # if attaching attribute fails, just ignore
            pass

    return df