import io
import logging
import pandas as pd
import requests

logger = logging.getLogger(__name__)

def build_doc_table(url):
    """Scrape the intranet doc page and return it as a DataFrame."""
    session = requests.Session()
    session.trust_env = False   # ignore system/env proxy settings

    r = session.get(url, timeout=10)
    r.raise_for_status()
    data = r.json()
    
    return pd.DataFrame(data["files"])


def get_file_path_from_doc_name(doc_name, doc_df):
    """Get a matching file path based on the document name provided"""
    # "VDI-484 WRX3 Assembly.xlsx.vdilink" is the expected string format
    if '/' in doc_name:
        doc_name = doc_name.split('/')[-1]
    elif '\\' in doc_name:
        doc_name = doc_name.split('\\')[-1]
                                      
    if not isinstance(doc_name, str):
        return None

    parts = doc_name.split()
    if not parts:
        return None

    vdi_doc_number = parts[0]
    matches = doc_df[doc_df['number'] == vdi_doc_number]
    if matches.empty:
        return None
    return matches.iloc[0, 4]


# def main():
#     fp = get_file_path_from_doc_name("VDI-484", build_doc_table("http://vdi-doc001.vdi.local/"))
#     print(fp)

# if __name__ == "__main__":
#     main()

