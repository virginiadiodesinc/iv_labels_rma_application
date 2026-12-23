import re
import requests
import pandas as pd
import pyodbc

VDI_RE = re.compile(r"VDI-[\w-]+(?:\.\d+[A-Z]?\b)*", re.IGNORECASE)

def build_doc_table(url):
    """Scrape the intranet doc page and return it as a DataFrame."""
    session = requests.Session()
    session.trust_env = False   # ignore system/env proxy settings

    r = session.get(url, timeout=10)
    r.raise_for_status()
    data = r.json()
    
    return pd.DataFrame(data["files"])

conn = pyodbc.connect(
        'DRIVER={ODBC Driver 18 for SQL Server};'
        'SERVER=10.1.10.31,1433;'
        'DATABASE=VDI-JB2;'
        'UID=python;'
        r'PWD=3s0brK09%iPS$6o9^h%W;'
        'Encrypt=yes;TrustServerCertificate=yes;'
    )


def get_component_files(conn, prod_code="Component"):
    """Every file attached to every part with the given product code."""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT DISTINCT pf.PartNo, pf.FileName, pf.DocNumber
        FROM PartFiles pf
        INNER JOIN Estim e ON e.PartNo = pf.PartNo
        WHERE e.ProdCode = ?
          AND pf.FileName IS NOT NULL;
    """, (prod_code,))
    columns = [c[0] for c in cursor.description]
    return pd.DataFrame.from_records(cursor.fetchall(), columns=columns)


def parse_doc_code(doc_name):
    """Same rule as get_file_path_from_doc_name: first word of the file name."""
    if not isinstance(doc_name, str):
        return None
    parts = re.split(r"[\\/]", doc_name)[-1].split()
    return parts[0] if parts else None


def find_missing_docs(conn, doc_df, prod_code="Component"):
    files = get_component_files(conn, prod_code)
    exact = set(doc_df["number"].dropna().astype(str))
    normalized = {n.strip().upper() for n in exact}

    failures = []
    for row in files.itertuples(index=False):
        code = parse_doc_code(row.FileName)
        if code is None or code in exact:
            continue  # nothing to parse, or it already links

        # Look for a VDI code in the file name, then in JB2's DocNumber
        found = VDI_RE.search(row.FileName) or VDI_RE.search(row.DocNumber or "")
        if not found:
            status, code = "Not a VDI doc", code
        else:
            code = found.group(0).upper()
            status = ("On DOC-001, but name didn't match"
                      if code in normalized else "Missing from DOC-001")

        failures.append((status, code, row.PartNo, row.FileName))

    df = pd.DataFrame(failures, columns=["Status", "Code", "PartNo", "FileName"])
    return (df.groupby(["Status", "Code"])
              .agg(PartCount=("PartNo", "nunique"),
                   ExamplePart=("PartNo", "first"),
                   ExampleFile=("FileName", "first"))
              .reset_index()
              .sort_values(["Status", "PartCount"], ascending=[True, False]))


missing = find_missing_docs(conn, build_doc_table("http://vdi-doc001.vdi.local/api/files"))
print(missing["Status"].value_counts())
missing.to_csv("missing_from_doc001.csv", index=False)