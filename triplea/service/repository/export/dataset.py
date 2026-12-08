
"""
Version: 0.0.1
Status: Flagship

- Move to TripleA 2025-07-20
- Update clean_publication_type


Usage:
read_dataset_for_analysis
    clean_language_dataset
    clean_publication_type
    clean_year
    normalized_issn
    scimago_data_enrichment
conver_df_to_csv
    detect_field_types
create_table
"""

# from src.config import DATASET_FILE, DATA_DIR, ROOT
import json
import os
import re
import pandas as pd
from pathlib import Path
from triplea.config.settings import ROOT
import csv
import ast


def clean_authors(d):
    """
    Ensure all author names in d['authors'] end with a period.
    Example:
        {"authors": ["Abidi, S", "Bray, B.E", "Alegre, E."]}
        => {"authors": ["Abidi, S.", "Bray, B.E.", "Alegre, E."]}
    """
    if "authors" not in d or not isinstance(d["authors"], list):
        return d  # در صورت نبودن کلید authors یا اشتباه بودن نوع داده، تغییری نده

    cleaned = []
    for a in d["authors"]:
        if not isinstance(a, str):
            cleaned.append(a)
            continue

        a = a.strip()
        if not a.endswith("."):
            a += "."
        cleaned.append(a)

    d["authors"] = cleaned
    return d

def clean_language_dataset(d):
    # ---- Clean Language------
    lg = d['language']
    if lg in ['eng','en']:
        d['language'] = 'English'
    elif lg in ['chi','Chinese']:
        d['language'] = 'Chinese'
    elif lg in ['fre','French']:
        d['language'] = 'French'
    elif lg in ['ger','German']:
        d['language'] = 'German'

    # ---- Clean Language------

def clean_publication_type(d):
   # ---- Clean publication_type
    if isinstance( d['publication_type'],list):
        # print(d['publication_type'])
        pts = d['publication_type']
    else:
        pt = d['publication_type']
        if pt is not None:
            pts = pt.split(",")
        else:
            pts = []
    
    clean_publication_type = []
    for p in pts:
        p = p.strip()
        if p in ['Review',
                 'Systematic Review',
                 "Scoping Review",
                 'Meta-Analysis',]:
            p = 'Review'
        elif p == '':
            p = None
        elif p in ['Journal Article','Historical Article','JOUR', 'Article']:
            p = 'Journal Article'
        elif p in ['Randomized Controlled Trial',
                   'Clinical Trial Protocol',
                   'Clinical Trial',
                   'Controlled Clinical Trial',
                   'English Abstract',
                   'Comparative Study',
                   'Multicenter Study',
                   'Observational Study',
                   'Validation Study',
                   'Research Support',
                    "Clinical Trial, Phase I",
                    "Clinical Trial, Phase I",
                    "Clinical Trial, Phase II",
                    "Clinical Trial, Veterinary",
                    "Research Support, U.S. Gov't, Non-P.H.S.",
                    "Research Support, N.I.H., Intramural",
                    "Research Support, Non-U.S. Gov't",
                    "Research Support, U.S. Gov't, P.H.S.",
                    "Research Support, N.I.H., Extramural",
                   "Non-U.S. Gov't",
                   "U.S. Gov't",
                   "Intramural",
                   'Extramural',
                   "Twin Study"
                   ]:
            p = 'Journal Article'

        elif p in ['N.I.H.','Non-P.H.S.', 'P.H.S.']:
            p = 'Journal Article'

        elif p in ['CONF',
                   
                   'Conference paper',
                   'Conference Paper',
                   'Conference Abstract',
                     ]:
            p = 'Conference Article'

        elif p in ['BOOK','CHAP', 'Book'
                   ]:
            p = 'Book'
        elif p in ['Book chapter', 'CHAP'
                   ,'label.ris.referenceType.BOOK_CHAPTER' # SCOPUS
                   ,'CPAPER', # WOS
                   ]:
            p = 'Book chapter'

        elif p in ['Published Erratum', 'Erratum']:
            p = 'Published Erratum'


        elif p in ['Preprint','GEN']:
            p = 'Preprint'
        elif p in ['Editorial']:
            p = 'Editorial'

        elif p in ['RPRT']:
            p = 'Report'
        elif p in ['ELEC']:
            p = 'Electronic'

        elif p in ['Comment']:
            p = 'Comment'
        elif p in ['Letter']:
            p = 'Letter'

        elif p in ['Conference review'
                   ,'Conference Review'
                   ,'label.ris.referenceType.CONFERENCE_REVIEW.p', # SCOPUS
                   ]:
            p = 'Conference review'
        elif p in ['PhD Thesis', 'THES']:
            p = 'PhD Thesis'


        elif p in ["Veterinary"]:
            p = "Veterinary"

        elif p in ["Video-Audio Media"]: # PubMed
            p = "Video-Audio Media"

        elif p in ["Clinical Study"]: # PubMed
            p = "Clinical Study"

        elif p in ["Case Reports"]: # PubMed
            p = "Case Reports"

        elif p in ["Evaluation Study"]: # PubMed
            p = "Evaluation Study"

        elif p in ["Dataset"]: # PubMed
            p = "Dataset"

        elif p in ["Retracted Publication",# PubMed
                    "Retracted" # Scoupus
                    ]: # Scoupus
            p = "Retracted Publication"

        else:
            p = f"{p} (Unknown)"
            # print(f"clean_publication_type -> {p}")

        if p is not None:
            clean_publication_type.append(p)

    my_set = set(clean_publication_type)
    list(my_set)
    d['publication_type'] = list(my_set)
    # ---- Clean publication_type

def clean_year(d):
    # ---- Clean Year------
    y = d['year']
    try:
        y_n = int(y)
    except: # invalid literal for int() with base 10: '2022 Nov-Dec 23'
        if len(y) !=4:
            d['year'] = y[:4]
        else:
            print(f"clean_year -> {y}")
    # ---- Clean Year------


def normalized_issn(issn):
    """
    Extract and normalize all ISSNs from a Scimago ISSN field.

    Returns a list of ISSNs in the standard XXXX-XXXX format.
    Handles multiple ISSNs, optional hyphens, lowercase/uppercase X,
    and missing values.
    """
    if pd.isna(issn):
        return []

    issn_pattern = re.compile(r'\b(\d{4})-?(\d{3}[0-9Xx])\b')

    matches = issn_pattern.findall(str(issn))

    return [
        f"{prefix}-{suffix.upper()}"
        for prefix, suffix in matches
    ]

def normalize_issn(journal_issn):
    """
    Extract and normalize the first ISSN found in a dataset field.

    Returns the ISSN in standard XXXX-XXXX format.
    Returns None when no valid ISSN pattern is found.
    """
    if pd.isna(journal_issn):
        return None

    issn_pattern = re.compile(
        r'\b(\d{4})-?(\d{3}[0-9Xx])\b(?:\s*\(ISSN\))?'
    )

    matches = issn_pattern.findall(str(journal_issn))

    if matches:
        prefix, suffix = matches[0]
        return f"{prefix}-{suffix.upper()}"

    return None

ISSN_CANONICAL_MAP = {
    "1879-8365": "0926-9630",
    "0926-9630": "0926-9630",
}


def canonicalize_issn(issn):
    if pd.isna(issn):
        return issn

    return ISSN_CANONICAL_MAP.get(issn, issn)



def scimago_data_enrichment(df, scimagojr_csv_file_path):
    # scimagojr_csv_file_path = DATA_DIR / 'scimagojr 2023.csv'
    scimago_df = pd.read_csv(scimagojr_csv_file_path,
                            delimiter=";",
                            # encoding='latin-1',
                            # encoding='utf-8'
                            )

    # Extract and normalize all ISSNs reported by Scimago.
    # A journal may have multiple ISSNs, such as print and electronic ISSNs.
    scimago_df['normal_issn'] = (
        scimago_df['Issn']
        .apply(normalized_issn)
    )

    # Create one row per ISSN so each identifier can be matched independently.
    final_scimago_df = scimago_df.explode('normal_issn')

    # Remove records for which no valid ISSN could be extracted.
    # Such rows cannot participate in the ISSN-based merge.
    final_scimago_df = final_scimago_df.dropna(
        subset=['normal_issn']
    )

    # Map equivalent print/electronic ISSNs to a single canonical identifier.
    final_scimago_df['normal_issn'] = (
        final_scimago_df['normal_issn']
        .apply(canonicalize_issn)
    )

    # Remove duplicate journal-ISSN records introduced by canonicalization.
    final_scimago_df = final_scimago_df.drop_duplicates(
        subset=['normal_issn', 'Title']
    )

    # This file use for qlickview
    DATA_DIR = Path(os.path.dirname(scimagojr_csv_file_path))
    final_scimago_df.to_csv(DATA_DIR / 'scimagojr 2023_normal_issn.csv',)

    final_scimago_df = final_scimago_df.drop(columns=["H index", "Sourceid" ,"Type", "Issn",
                                        "SJR",
                                        "Total Docs. (2023)",
                                        "Total Docs. (3years)",
                                        "Total Refs.",
                                        "Total Cites (3years)",
                                        "Citable Docs. (3years)",
                                        "Cites / Doc. (2years)",
                                        "Ref. / Doc.",
                                        "%Female",
                                        "Overton",
                                        "SDG",
                                        "Coverage",
                                        "Categories",
                                        "Areas"  
                                        ]
                                        )

    # Remove exact duplicate Scimago records without using groupby,
    # because groupby may silently exclude rows containing missing values.
    new_df = final_scimago_df.drop_duplicates().copy()    
    new_df = new_df.rename(columns={'Rank': 'journal_rank'})
    new_df = new_df.rename(columns={'Title': 'journal_title'})
    new_df = new_df.rename(columns={'SJR Best Quartile': 'journal_q'})
    new_df = new_df.rename(columns={'Country': 'journal_country'})
    new_df = new_df.rename(columns={'Region': 'journal_region'})
    new_df = new_df.rename(columns={'Publisher': 'journal_publisher'})
    # new_df = new_df.drop(columns=[ "Document_Count"])

    # A canonical ISSN must identify at most one Scimago record.
    # Multiple records for the same ISSN would cause article duplication
    # during the merge and must therefore be investigated explicitly.
    duplicate_issn_mask = new_df.duplicated(
        subset=['normal_issn'],
        keep=False
    )

    duplicate_issns = new_df.loc[duplicate_issn_mask]

    if not duplicate_issns.empty:
        raise ValueError(
            "Duplicate canonical ISSNs found in Scimago data:\n"
            + duplicate_issns[
                ['normal_issn', 'journal_title']
            ].sort_values('normal_issn').to_string(index=False)
        )
    
    rows_before_merge = len(df)

    df = pd.merge(
        df,
        new_df,
        left_on='journal_issn',
        right_on='normal_issn',
        how='left',
        validate='m:1'
    )

    # Enrichment must never change the number of articles in the corpus.
    assert len(df) == rows_before_merge, (
        f"Unexpected row count change after Scimago merge: "
        f"{rows_before_merge} -> {len(df)}"
    )

    return df

def _smart_title_case(text):
    # Only apply title-case rules if the text is fully uppercase
    if not isinstance(text, str):
        return text
    if text != text.upper():
        return text  # Return original text if it is not full uppercase
    
    # Words to keep lowercase unless they are the first word
    lower_words = {"of", "the", "and", "in", "on", "at", "for", "to"}

    words = text.strip().split()
    if not words:
        return text

    # First word capitalized
    result = [words[0].capitalize()]

    # Process remaining words
    for w in words[1:]:
        if w.lower() in lower_words:
            result.append(w.lower())
        else:
            result.append(w.capitalize())

    return " ".join(result)

def fill_unmapped_journall_with_publisher(df):
    """
    Fill missing journal titles using the publisher field when available.
    """
    df = df.copy()

    # Identify records with a missing or empty journal title.
    missing_title = (
        df['journal_title'].isna()
        | (df['journal_title'].astype(str).str.strip() == "")
    )

    # Use publisher only when it contains a valid non-empty value.
    valid_publisher = (
        df['publisher'].notna()
        & (df['publisher'].astype(str).str.strip() != "")
    )

    mask = missing_title & valid_publisher

    # Use publisher as a fallback title only for eligible records.
    df.loc[mask, 'journal_title'] = (
        df.loc[mask, 'publisher']
        .apply(_smart_title_case)
    )

    return df

def read_dataset_for_analysis(DATASET_FILE, scimagojr_csv_file_path):
    scimagojr_csv_file_path = Path(scimagojr_csv_file_path)
    with open(DATASET_FILE, "r", encoding="utf-8") as json_file:
        data = json.load(json_file)

    for d in data:
        clean_language_dataset(d)
        clean_publication_type(d)
        clean_year(d)
        clean_authors(d)

        # Normalize formatting first
        d['journal_issn'] = normalize_issn(d['journal_issn'])

        # Keep original normalized ISSN for traceability
        d['journal_issn_original'] = d['journal_issn']

        # Convert print/electronic ISSNs to one canonical ISSN
        d['journal_issn'] = canonicalize_issn(d['journal_issn'])

    # data = read_repository(DATASET_FILE)
    df = pd.DataFrame(data)

    df = scimago_data_enrichment(df, scimagojr_csv_file_path)

    # After map fill unmapped
    df = fill_unmapped_journall_with_publisher(df)
    return df


def detect_field_types_old(df):
    main_fields = []
    one_to_many_fields = []

    for column in df.columns:
        if df[column].apply(lambda x: isinstance(x, list)).all():
            one_to_many_fields.append(column)
        else:
            main_fields.append(column)

    return main_fields, one_to_many_fields

def conver_df_to_csv_old(df, output_dir = ROOT):
    # Make sure output_dir is a Path object
    output_dir = Path(output_dir)

    # Create the directory if it does not exist, including parents
    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"Output directory is : {output_dir}")

    main_fields, one_to_many_fields = detect_field_types(df)
    df = df.reset_index(drop=True)

    print("These are is main fields:")
    print(main_fields)

    print("These are one to many fields:")
    print(one_to_many_fields)

    # Create main CSV with explicit ID column
    main_df = df[main_fields].copy()
    main_df.insert(0, 'id', main_df.index)
    # main_df.to_csv(output_dir / 'main.csv', index=False)
    main_df.to_csv(output_dir / 'main.csv', index=False, quoting=csv.QUOTE_ALL, escapechar='\\')

    print("-- main.csv saved.")

    # Create separate CSV files for one-to-many fields
    for field in one_to_many_fields:
        rows = []
        for index, row in df.iterrows():
            for item in row[field]:
                rows.append({'id': index, field: item})
        output_file = output_dir / f'main_{field}.csv'
        pd.DataFrame(rows).to_csv(output_file, index=False)
        print(f"-- main_{field}.csv saved.")



###


def is_list_like_string(x):
    if not isinstance(x, str):
        return False

    s = x.strip()

    if not s:
        return False

    if not (
        (s.startswith('[') and s.endswith(']')) or
        (s.startswith('(') and s.endswith(')'))
    ):
        return False

    try:
        v = ast.literal_eval(s)
        return isinstance(v, (list, tuple, set))
    except Exception:
        return False


def detect_field_types(df):
    main_fields = []
    one_to_many_fields = []

    for col in df.columns:
        has_real_list = df[col].apply(
            lambda x: isinstance(x, (list, tuple, set))
        ).any()

        has_list_like_string = df[col].apply(is_list_like_string).any()

        if has_real_list or has_list_like_string:
            one_to_many_fields.append(col)
        else:
            main_fields.append(col)

    return main_fields, one_to_many_fields


def to_list_cell(x, sep=','):
    if x is None or (isinstance(x, float) and pd.isna(x)):
        return []

    if isinstance(x, list):
        return x

    if isinstance(x, (tuple, set)):
        return list(x)

    if isinstance(x, str):
        s = x.strip()
        if not s:
            return []

        # اگر شبیه لیست متنی بود: "['a','b']" یا '["a","b"]'
        if (s.startswith('[') and s.endswith(']')) or (s.startswith('(') and s.endswith(')')):
            try:
                v = ast.literal_eval(s)
                if isinstance(v, (list, tuple, set)):
                    return list(v)
            except Exception:
                pass # nosec

        # جداکردن با sep (کاما)
        return [p.strip() for p in s.split(sep) if p.strip()]

    return [x]


# def detect_field_types(df, sep=','):
#     main_fields = []
#     one_to_many_fields = []

#     for col in df.columns:
#         # اگر حداقل یکی از سلول‌ها list واقعی بود
#         has_real_list = df[col].apply(lambda x: isinstance(x, list)).any()

#         # یا اگر رشته‌ای داشت که شامل جداکننده است (مثل کاما)
#         has_sep_in_str = df[col].apply(lambda x: isinstance(x, str) and (sep in x)).any()

#         if has_real_list or has_sep_in_str:
#             one_to_many_fields.append(col)
#         else:
#             main_fields.append(col)

#     return main_fields, one_to_many_fields


def convert_df_to_csv(df, output_dir, sep=','):
    """
    Check it
    Convert a dataframe into:
    - main.csv (one row per record with ID)
    - Separate CSV files for one-to-many fields

    Parameters:
        df (pd.DataFrame): Input dataframe
        output_dir (str or Path): Output directory path
        sep (str): Separator for string-based multi values (default=',')
    """

    # Ensure output_dir is a Path object
    output_dir = Path(output_dir)

    # Create directory (including parents) if it does not exist
    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"Output directory is: {output_dir}")

    # Reset index to create stable IDs
    df = df.reset_index(drop=True)

    # Detect field types
    main_fields = []
    one_to_many_fields = []

    # for column in df.columns:
    #     has_list = df[column].apply(lambda x: isinstance(x, list)).any()
    #     has_sep_string = df[column].apply(
    #         lambda x: isinstance(x, str) and sep in x
    #     ).any()

    #     if has_list or has_sep_string:
    #         one_to_many_fields.append(column)
    #     else:
    #         main_fields.append(column)
    
    main_fields, one_to_many_fields = detect_field_types(df)

    print("These are main fields:")
    print(main_fields)

    print("These are one-to-many fields:")
    print(one_to_many_fields)

    # ---------------------------
    # Normalize one-to-many fields
    # ---------------------------

    def normalize_to_list(value):
        """Convert cell value into a list safely."""

        # Handle NaN / None
        if value is None or (isinstance(value, float) and pd.isna(value)):
            return []

        # Already a list
        if isinstance(value, list):
            return value

        # Tuple or set → convert to list
        if isinstance(value, (tuple, set)):
            return list(value)

        # String cases
        if isinstance(value, str):
            s = value.strip()

            if not s:
                return []

            # Try parsing list-like strings: "['a','b']"
            if (s.startswith('[') and s.endswith(']')) or \
               (s.startswith('(') and s.endswith(')')):
                try:
                    parsed = ast.literal_eval(s)
                    if isinstance(parsed, (list, tuple, set)):
                        return list(parsed)
                except Exception:
                    pass # nosec

            # Fallback: split by separator
            return [item.strip() for item in s.split(sep) if item.strip()]

        # Any other scalar → treat as single-item list
        return [value]

    # Apply normalization
    for field in one_to_many_fields:
        df[field] = df[field].apply(normalize_to_list)

    # ---------------------------
    # Create main.csv
    # ---------------------------

    main_df = df[main_fields].copy()

    # Insert explicit ID column
    main_df.insert(0, 'id', main_df.index)

    main_df.to_csv(
        output_dir / 'main.csv',
        index=False,
        quoting=csv.QUOTE_ALL,
        escapechar='\\'
    )

    print("-- main.csv saved.")

    # ---------------------------
    # Create one-to-many CSV files
    # ---------------------------

    for field in one_to_many_fields:
        rows = []

        for idx, items in df[field].items():
            for item in items:
                rows.append({
                    'id': idx,
                    field: item
                })

        output_file = output_dir / f'main_{field}.csv'

        pd.DataFrame(rows).to_csv(
            output_file,
            index=False,
            quoting=csv.QUOTE_ALL,
            escapechar='\\'
        )

        print(f"-- main_{field}.csv saved.")
