#File created to 
# 1. copen a file
# 2, normalize the file for pandas
# 3. create a data frame
# #save the data frame after cleaning

#import libraries
import pandas as pd
import os
import sqlite3 as sql
from contextlib import contextmanager

#dictionary of files types that can be opened with pandas
file_types = {
     # Text / Delimited
    ".csv": pd.read_csv,
    ".txt": pd.read_csv,       # generic delimited text
    ".tsv": lambda f, **kw: pd.read_csv(f, sep="\t", **kw),  

    # Excel
    ".xlsx": pd.read_excel,
    ".xls": pd.read_excel,
    ".xlsm": pd.read_excel,
    ".xlsb": pd.read_excel,
    ".odf": pd.read_excel,
    ".ods": pd.read_excel,

    # JSON
    ".json": pd.read_json,

    # HTML
    ".html": pd.read_html,     # returns a list of DataFrames
    ".htm": pd.read_html,

    # XML
    ".xml": pd.read_xml,

    # Parquet
    ".parquet": pd.read_parquet,

    # ORC
    ".orc": pd.read_orc,

    # Feather
    ".feather": pd.read_feather,

    # HDF5
    ".h5": pd.read_hdf,
    ".hdf5": pd.read_hdf,

    # Pickle
    ".pkl": pd.read_pickle,
    ".pickle": pd.read_pickle,

    # SAS
    ".sas7bdat": pd.read_sas,
    ".xpt": pd.read_sas,

    # SPSS (via read_spss)
    ".sav": pd.read_spss,
    ".zsav": pd.read_spss,

    # Stata
    ".dta": pd.read_stata,

    # SQL
    ".sql": pd.read_sql,        # requires query/connection
    ".sqlite": pd.read_sql,
    ".db": pd.read_sql,   # add .db so open_file accepts .db files

    # Clipboard (no file extension, but still a reader)
    "clipboard": pd.read_clipboard,

    # GBQ (Google BigQuery, requires connection)
    "gbq": pd.read_gbq,
}
def validate_file_path(prompt="Enter the file path (or 'q' to quit): "):
    """Prompt until a valid file path is provided or user quits (returns None)."""
    while True:
        file_path = input(prompt).strip()
        if file_path.lower() == 'q':
            return None
        if not os.path.exists(file_path):
            print("Path does not exist. Please try again or enter 'q' to quit.")
            continue
        if os.path.isdir(file_path):
            print("Path is a directory. Please provide a file path or enter 'q' to quit.")
            continue
        # it's an existing file
        return file_path

#open the file
def open_file():
    """Prompt for a file, read it with the appropriate pandas reader and return a DataFrame or None."""
    while True:
        file_path = validate_file_path()
        if file_path is None:
            print("No file selected. Aborting.")
            return None

        _, file_extension = os.path.splitext(file_path)
        file_extension = file_extension.lower()

        if file_extension not in file_types:
            print(f"Unsupported file type: {file_extension}. Allowed types: {sorted(file_types.keys())}")
            # let user try again
            continue

        try:
            # Special handling for SQL / sqlite files: ask for connection + query
            if file_extension in [".sqlite", ".db"]:
                # Open DB, list tables, load selected table into df, then close connection.
                try:
                    with sql_connect(file_path) as conn:
                        if conn is None:
                            print("Failed to open database.")
                            return None
                        cur = conn.cursor()
                        cur.execute("SELECT name FROM sqlite_master WHERE type='table';")
                        tables = [r[0] for r in cur.fetchall()]
                        if not tables:
                            print("No tables found in the database.")
                            return None
                        print("Tables found:")
                        for i, t in enumerate(tables, 1):
                            print(f"  {i}: {t}")
                        sel = input("Enter table number or name to load (or 'q' to cancel): ").strip()
                        if sel.lower() == 'q' or sel == '':
                            print("Cancelled.")
                            return None
                        # determine table name
                        if sel.isdigit():
                            idx = int(sel) - 1
                            if not (0 <= idx < len(tables)):
                                print("Invalid selection.")
                                return None
                            table = tables[idx]
                        else:
                            if sel not in tables:
                                print("Invalid selection.")
                                return None
                            table = sel
                        # read while connection is open; contextmanager closes it afterwards
                        df = pd.read_sql_query(f'SELECT * FROM "{table}"', conn)
                        return df
                except Exception as e:
                    print(f"Error reading sqlite DB: {e}")
                    retry = input("DB read failed. Retry with a different file? (y/N): ").strip().lower()
                    if retry == 'y':
                        continue
                    return None

            # treat .sql files as NOT auto-executed
            if file_extension == ".sql":
                print(".sql files are not auto-executed. Provide a database file (.sqlite/.db) and load tables,")
                print("or open the SQL file externally and run its queries explicitly against a DB.")
                return None

            # HTML returns a list of DataFrames — use first table if present
            if file_extension in [".html", ".htm"]:
                dfs = file_types[file_extension](file_path)
                if dfs:
                    print(f"File contains {len(dfs)} tables. Using the first one.")
                    return dfs[0]
                else:
                    print("No tables found in the HTML file.")
                    retry = input("Try a different file? (y/N): ").strip().lower()
                    if retry == 'y':
                        continue
                    return None

            # Regular readers (with safe encoding fallback for text-like formats)
            reader = file_types[file_extension]
            text_like = {'.csv', '.txt', '.tsv', '.json', '.html', '.htm', '.xml'}
            if file_extension in text_like:
                try:
                    df = reader(file_path)
                except UnicodeDecodeError:
                    # fallback to a permissive encoding if utf-8 fails
                    try:
                        df = reader(file_path, encoding='latin1')
                    except Exception:
                        # re-raise to be handled by outer except
                        raise
            else:
                df = reader(file_path)
            return df

        except Exception as e:
            print(f"Error reading file: {e}")
            retry = input("Read failed. Retry with a different file? (y/N): ").strip().lower()
            if retry == 'y':
                continue
            return None

def normalize_dataframe(df):
    """Normalize and clean the DataFrame."""
    if df is None:
        print("DataFrame is None")
        return df

    # Work on a copy to avoid modifying the original DataFrame
    df = df.copy()
    
    try:
        # ------- Normalization Steps -------
        # 1. Standardize column names
        print("Normalizing column names...")
        
        # Convert to string first in case columns aren't strings
        df.columns = df.columns.astype(str)
        
        # Strip whitespace from headers
        df.columns = df.columns.str.strip()

        # Convert all column names to lowercase
        df.columns = df.columns.str.lower()

        # Remove special characters from column names
        df.columns = df.columns.str.replace(r'[^\w\s]', '', regex=True)
        df.columns = df.columns.str.replace(r'\s+', '_', regex=True)
        
        # Remove leading/trailing underscores
        df.columns = df.columns.str.strip('_')

        print(f"Columns: {list(df.columns)}")

    except Exception as e:
        print(f"Error normalizing DataFrame: {e}")

    try:
        # ------ Cleaning Data Frame -------
        print("Cleaning string columns...")
        # include pandas nullable string dtype as well
        string_cols = df.select_dtypes(include=['object', 'string']).columns

        for col in string_cols:
            try:
                # Store original null positions to restore them later
                original_nulls = df[col].isnull()

                # Use pandas nullable string to preserve NA
                df[col] = df[col].astype("string")

                # Normalize whitespace but do NOT remove punctuation — preserves emails, URLs, decimals, etc.
                df[col] = df[col].str.replace(r'\s+', ' ', regex=True).str.strip()

                # Optional: lowercase strings if you explicitly want that (disabled by default)
                # df[col] = df[col].str.lower()

                # Convert empty strings to NA (preserve original NaNs)
                df[col] = df[col].replace('', pd.NA)
                df.loc[original_nulls, col] = pd.NA

            except Exception as e:
                print(f"Error cleaning string column '{col}': {e}")

        print(f"Cleaned {len(string_cols)} string columns")

    except Exception as e:
        print(f"Error cleaning string columns: {e}")

    try:
        # ----- Handling the missing values -----
        print("Handling missing values...")
        for col in df.columns:
            try:
                if df[col].dtype == 'object':
                    # String columns already handled above
                    pass
                elif pd.api.types.is_numeric_dtype(df[col]):
                    # Keep numeric NaN as is
                    pass
                elif pd.api.types.is_datetime64_any_dtype(df[col]):
                    df[col] = df[col].fillna(pd.NaT)
                else:
                    df[col] = df[col].fillna(pd.NA)
            except Exception as e:
                print(f"Error handling missing values in column '{col}': {e}")

    except Exception as e:
        print(f"Error handling missing values: {e}")
    
    # Reset index
    df.reset_index(drop=True, inplace=True)
    print(f"Normalization complete. Final shape: {df.shape}")
    
    return df

@contextmanager
def sql_connect(db_path):
    """Context-managed sqlite3.Connection for db_path. Yields a connection and always closes it."""
    conn = None
    try:
        conn = sql.connect(db_path)
        yield conn
    finally:
        if conn:
            conn.close()
            # optional: print("Database connection closed.")

def save_file(df):
    """Prompt for a file path to save the DataFrame."""
    if df is None or df.empty:
        print("DataFrame is empty or None. Nothing to save.")
        return

    while True:
        save_path = input("Enter the path to save the cleaned data (or 'q' to quit): ").strip()
        if save_path.lower() == 'q':
            print("Save operation cancelled.")
            return

        _, ext = os.path.splitext(save_path)
        ext = ext.lower()

        if ext not in file_types:
            print(f"Unsupported file type for saving: {ext}. Allowed types: {sorted(file_types.keys())}")
            continue

        try:
            if ext in [".csv", ".txt", ".tsv"]:
                sep = ',' if ext == '.csv' else '\t'
                df.to_csv(save_path, index=False, sep=sep)
            elif ext in [".xlsx", ".xls", ".xlsm", ".xlsb", ".odf", ".ods"]:
                df.to_excel(save_path, index=False)
            elif ext == ".json":
                df.to_json(save_path, orient='records', lines=True)
            elif ext in [".html", ".htm"]:
                df.to_html(save_path, index=False)
            elif ext == ".parquet":
                df.to_parquet(save_path, index=False)
            elif ext == ".orc":
                df.to_orc(save_path, index=False)
            elif ext == ".feather":
                df.to_feather(save_path)
            elif ext in [".h5", ".hdf5"]:
                df.to_hdf(save_path, key='df', mode='w')
            elif ext in [".pkl", ".pickle"]:
                df.to_pickle(save_path)
            elif ext in [".sas7bdat", ".xpt"]:
                df.to_sas(save_path, format='sas7bdat' if ext == '.sas7bdat' else 'xport', index=False)
            elif ext in [".sav", ".zsav"]:
                df.to_spss(save_path, index=False)
            elif ext == ".dta":
                df.to_stata(save_path, write_index=False)
            else:
                print(f"Saving to {ext} is not implemented.")
                continue

            print(f"Data saved successfully to {save_path}")
            return

        except Exception as e:
            print(f"Error saving file: {e}")
            retry = input("Save failed. Try a different path? (y/N): ").strip().lower()
            if retry == 'y':
                continue
            return