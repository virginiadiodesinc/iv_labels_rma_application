import pyodbc
import re
import pandas as pd

def get_Build_Name_List(user_input):
    conn = pyodbc.connect(
        'DRIVER={ODBC Driver 18 for SQL Server};'
        'SERVER=10.1.10.31,1433;'
        'DATABASE=VDI-JB2;'
        'UID=python;'
        r'PWD=3s0brK09%iPS$6o9^h%W;'
        'Encrypt=yes;TrustServerCertificate=yes;'
    )

    cursor = conn.cursor()

    sql_build_name_query =  "SELECT DISTINCT " \
                            "   Estim.PartNo " \
                            "FROM " \
                            "   Estim " \
                            "WHERE " \
                            "   (Estim.Descrip LIKE '%COMPONENT:%' OR Estim.Descrip LIKE '%ATTENUATOR:%') AND" \
                            "   Estim.PartNo LIKE '%"+user_input+"%';"
                            

    cursor.execute(sql_build_name_query)
    

    parts_found = []

    for row in cursor.fetchall():
        parts_found.append(row)

    # print(parts_found)

    return parts_found


def get_part_list(part_name, part_type):
    conn = pyodbc.connect(
        'DRIVER={ODBC Driver 18 for SQL Server};'
        'SERVER=10.1.10.31,1433;'
        'DATABASE=VDI-JB2;'
        'UID=python;'
        r'PWD=3s0brK09%iPS$6o9^h%W;'
        'Encrypt=yes;TrustServerCertificate=yes;'
    )

    cursor = conn.cursor()

    type_condition = ""
    if part_type != "ANY":
        type_condition = "AND Estim.ProdCode LIKE '%" + part_type + "%'"
    else:
        type_condition = "AND Estim.ProdCode != 'Component'"

    sql_part_query =  "SELECT DISTINCT " \
                            "   Estim.PartNo " \
                            "FROM " \
                            "   Estim " \
                            "WHERE " \
                            "   Estim.PartNo LIKE '%"+part_name+"%'" \
                            "   AND Estim.ProdCode IS NOT NULL AND Estim.ProdCode != ''" \
                            "" + type_condition + "" \
                            ";"

    cursor.execute(sql_part_query)

    parts_found = []

    for row in cursor.fetchall():
        parts_found.append(row)

    # print(parts_found)

    return parts_found


def get_part_where_used(part_name):
    conn = pyodbc.connect(
        'DRIVER={ODBC Driver 18 for SQL Server};'
        'SERVER=10.1.10.31,1433;'
        'DATABASE=VDI-JB2;'
        'UID=python;'
        r'PWD=3s0brK09%iPS$6o9^h%W;'
        'Encrypt=yes;TrustServerCertificate=yes;'
    )

    cursor = conn.cursor()

    sql_part_query = """
                    SELECT 
                        PartNo
                    FROM
                        Materials
                    WHERE
                        Materials.SubPartNo = ?;
                    """
    
    cursor.execute(sql_part_query, (part_name,))

    related_builds = []
    for row in cursor.fetchall():
            related_builds.append(row[0])

    return related_builds


def get_block_used_for_build(build_name):
    part_bom = get_BOM(build_name)
    subpart_bom = None
    block_used = None

    for part in part_bom:
        product_code = part["part_type"]
        if product_code.upper() == "COMPONENT":
            subpart_bom = get_BOM(part["part_name"])
            break
        elif product_code.upper() == "BLOCK":
            block_used = part["part_name"]

    if subpart_bom:
        for subpart in subpart_bom:
            subproduct_code = subpart["part_type"]
            if subproduct_code.upper() == "BLOCK":
                block_used = subpart["part_name"]
                break

    return block_used


def get_part_with_type(part_name):
    conn = pyodbc.connect(
        'DRIVER={ODBC Driver 18 for SQL Server};'
        'SERVER=10.1.10.31,1433;'
        'DATABASE=VDI-JB2;'
        'UID=python;'
        r'PWD=3s0brK09%iPS$6o9^h%W;'
        'Encrypt=yes;TrustServerCertificate=yes;'
    )

    cursor = conn.cursor()

    sql_part_query = """
                    SELECT 
                        Estim.PartNo, 
                        Estim.ProdCode 
                    FROM
                        Estim
                    WHERE
                        Estim.PartNo = ?;
                    """
    
    cursor.execute(sql_part_query, (part_name,))


    sql_associated_blocks_builds_query = """
                                        SELECT
                                            
                                        """

    parts_found = []

    for row in cursor.fetchall():
        parts_found.append(row)

    return parts_found[0] if parts_found else None


def get_part_info(part_name):
    part_with_type = get_part_with_type(part_name)

    if not part_with_type:
        return
    
    builds_using_part = list(dict.fromkeys(get_part_where_used(part_name)))
    blocks_using_part = []

    for build in builds_using_part:
        block = get_block_used_for_build(build)
        if block:
            blocks_using_part.append(block)
    blocks_using_part = list(dict.fromkeys(blocks_using_part))

    possible_lots = get_Lots(part_name)

    part = {"part_name": part_with_type[0], "part_type": part_with_type[1]}
    part["possible_lots"] = possible_lots
    part["associated_blocks"] = blocks_using_part
    part["associated_builds"] = builds_using_part

    return part


def get_BOM(build_name):
    category_pattern = re.compile(r'^([\w, ]*):')

    conn = pyodbc.connect(
        'DRIVER={ODBC Driver 18 for SQL Server};'
        'SERVER=10.1.10.31,1433;'
        'DATABASE=VDI-JB2;'
        'UID=python;'
        r'PWD=3s0brK09%iPS$6o9^h%W;'
        'Encrypt=yes;TrustServerCertificate=yes;'
    )

    cursor = conn.cursor()

    sql_BOM_query =     "SELECT " \
                        "   Materials.SubPartNo, " \
                        "   Estim.ProdCode, " \
                        "   Materials.ItemNo, " \
                        "   Materials.Qty, " \
                        "   Materials.Materials_ID " \
                        "FROM " \
                        "   Materials " \
                        "INNER JOIN Estim " \
                        "   ON Materials.SubPartNo = Estim.PartNo " \
                        "WHERE " \
                        "   Materials.PartNo LIKE '"+build_name+"';"

    cursor.execute(sql_BOM_query)

    BOM = []

    Passive_Multiplier_Doubler_Patterns = [ #VDI-712 Table 1, 1st division
        r'^VDI\d\d\d?(X2|X4|X6)(?!.*HM)', #Varactor doubler build names, all frequencies
        r'^VDI\d\d?\.\d\d?(X2|X4|X6)(?!\d{1,})(?!.*HM)' #Varistor doubler build names, all frequencies
    ]
    Passive_Multiplier_Tripler_Patterns = [ #VDI-712 Table 1, 2nd division
        r'^VDI\d\d\d?\d?(X3|X5|X9)(?!.*HM)', #Varactor tripler build names, all frequencies
        r'^VDI\d\d?\.\d\d?(X3|X5|X9)(?!\d{1,})(?!.*HM)' #Varistor tripler build names, all frequencies
    ]
    Discrete_Mixer_and_Detector_Patterns = [ #VDI-712 Table 2
        r'^VDI\d\d?.\d\d?.*(HM|BAM|ZBD|FM|DD|HPM|FSF-MIX|NS)', #Discrete mixers, detectors, noise sources, all frequencies
        r'^VDIQOD' #QOD parts
    ]
    ITX_and_IAMC_Patterns = [ #VDI-712 Table 3, 1st division
        r'^VDI\d\d\dIAMC', #VDI IAMC build names, non WR format
        r'^VDI\d\d?\.\d\d?IAMC', #VDI IAMC build names, WR format
        r'^VDI\d\d\dITX' #ITX build names, all frequencies
    ]
    XnSHM_and_MixAMC_I_and_RAD_Patterns = [ #VDI-712 Table 3, 2nd division
        r'^VDI\d\d?\.\d\d?X\d\d?(Q|S)H(B|M)', #Integrated varistor components, all frequencies
        r'^VDI\d\d?\.\d\d?RAD', #RAD build names, WR format
        r'^VDI\d\d\dRAD', #RAD build names, non WR format
        r'^VDI\d\d\dPOLMTR' #POLMTR builds, all frequencies
    ]
    VDI_AMP_Patterns = [ #VDI-712 Table 3, 3rd division AMPs and LNAs
        r'^VDI\d\d?\.\d\d?AMP', 
        r'^VDI\d\d\d?AMP',
        r'^VDIPOLSIR-LNA',
        r'^VDIWR\d\d?\.\d\d?AMP'
    ]
    VDIC_Patterns = [ #VDI-712 Table 4, 1st division
        r'^VDIC' #VDIC builds, all frequencies
    ]
    Miscellaneous_Patterns = [ #VDI-712 Table 4, 2nd division
        r'^VDI\d\d?\.\d\d?SWG-PL', #Load waveguides, all frequencies
        r'^VDIRW3600SWG-PL', #One off load
        r'^VDI\d\d?\.\d\dBPFE', #Bandpass filters, all frequencies
        r'^VDI-LPF', #Coaxial filters, all frequencies
        r'^VDI\d\d?\.\d\d?X1$', #HRF builds, all frequencies
        r'^VDI\d\d?\.\d\d?BC3', #3 port couplers, all frequencies
        r'^VDI\d\d?\.\d\d?DC', #DC couplers, all frequencies
        r'^VDI\d\d?\.\d\d?E?BC4P', #4 port couplers, all frequencies
        r'^VDI\d\d?\.\d\d?SWG\d-\d\d?', #waveguide attenuators, all frequencies
        r'^VDI\d\d?\.\d\d?SWG-LD', #waveguide loads, all frequencies
        r'VDI\d\d?\.\d\d?MVA' #variable attenuators, all frequencies
    ]

    for row in cursor.fetchall():
        if 'CDMCOST' not in row[0]:
            bom_entry = {"part_name": row[0], "part_quantity": row[3], "part_type": row[1], "part_lot": ""}
            BOM.append(bom_entry)
            #BOM.append([row[0], row[3], category]) #List of parts on BOM, their quantity, and their category
        else:
            continue

    return BOM
    
def get_Lots_from_list(BOM_input):
    Lots = {}
    Lots_list = []

    conn = pyodbc.connect(
        'DRIVER={ODBC Driver 18 for SQL Server};'
        'SERVER=10.1.10.31,1433;'
        'DATABASE=VDI-JB2;'
        'UID=python;'
        r'PWD=3s0brK09%iPS$6o9^h%W;'
        'Encrypt=yes;TrustServerCertificate=yes;'
    )

    cursor = conn.cursor()

    for subpart in BOM_input:

        sql_lots_query =     "SELECT DISTINCT " \
                            "   ReceiverDet.LotNo " \
                            "FROM " \
                            "   ReceiverDet " \
                            "INNER JOIN Materials " \
                            "   ON ReceiverDet.PartNo = Materials.SubPartNo " \
                            "WHERE " \
                            "   Materials.SubPartNo LIKE '"+subpart[0]+"' AND " \
                            "   ReceiverDet.LotNo NOT LIKE '' AND " \
                            "   ReceiverDet.LotNo NOT LIKE '<Multiple>' AND " \
                            "   ReceiverDet.LotNo IS NOT NULL;"
         
        cursor.execute(sql_lots_query)

        for row in cursor.fetchall():
            Lots_list.append(row)
        
        Lots[subpart[0]] = Lots_list
        Lots_list = []

    #print(Lots)

    return Lots

def get_Lots(BOM_input):

    Lots = []

    conn = pyodbc.connect(
        'DRIVER={ODBC Driver 18 for SQL Server};'
        'SERVER=10.1.10.31,1433;'
        'DATABASE=VDI-JB2;'
        'UID=python;'
        r'PWD=3s0brK09%iPS$6o9^h%W;'
        'Encrypt=yes;TrustServerCertificate=yes;'
    )

    cursor = conn.cursor()

    # sql_lots_query =    "SELECT DISTINCT " \
    #                     "   ReceiverDet.LotNo " \
    #                     "FROM " \
    #                     "   ReceiverDet " \
    #                     "INNER JOIN Materials " \
    #                     "   ON ReceiverDet.PartNo = Materials.SubPartNo " \
    #                     "WHERE " \
    #                     "   Materials.SubPartNo LIKE '"+BOM_input+"' AND " \
    #                     "   ReceiverDet.LotNo NOT LIKE '' AND " \
    #                     "   ReceiverDet.LotNo NOT LIKE '<Multiple>' AND " \
    #                     "   ReceiverDet.LotNo IS NOT NULL;"

    sql_lots_query =    "SELECT DISTINCT " \
                            "   BinLocations.LotNumber " \
                            "FROM " \
                            "   BinLocations " \
                            "INNER JOIN Estim " \
                            "   ON BinLocations.PartNo = Estim.PartNo " \
                            "WHERE " \
                            "   Estim.PartNo LIKE '"+BOM_input+"' AND " \
                            "   BinLocations.LotNumber NOT LIKE '' AND " \
                            "   BinLocations.LotNumber NOT LIKE '<Multiple>' AND " \
                            "   BinLocations.LotNumber IS NOT NULL;"
         
    cursor.execute(sql_lots_query)

    for row in cursor.fetchall():
        Lots.append(row[0])

    #print(Lots)

    return Lots


def get_associated_files(part_name):
    conn = pyodbc.connect(
            'DRIVER={ODBC Driver 18 for SQL Server};'
            'SERVER=10.1.10.31,1433;'
            'DATABASE=VDI-JB2;'
            'UID=python;'
            r'PWD=3s0brK09%iPS$6o9^h%W;'
            'Encrypt=yes;TrustServerCertificate=yes;'
        )
    
    cursor = conn.cursor()
    
    associated_files_query = """
                        SELECT 
                            *
                        FROM
                            PartFiles
                        WHERE
                            PartFiles.PartNo = ?;
                        """

    cursor.execute(associated_files_query, (part_name,))

    associated_files = []
    for row in cursor.fetchall():
        associated_files.append(row[1])

    return(associated_files)


def inspect_part_files(conn, part_name):
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM PartFiles WHERE PartNo = ?;", (part_name,))
    columns = [(c[0], c[1].__name__) for c in cursor.description]

    for row in cursor.fetchall():
        print("-" * 60)
        for (name, type_name), value in zip(columns, row):
            size = len(value) if isinstance(value, (bytes, str)) else ""
            print(f"{name} ({type_name}) {size}: {repr(value)[:300]}")

    # Contents may live in a separate table, so look for likely columns
    cursor.execute("""
        SELECT TABLE_NAME, COLUMN_NAME, DATA_TYPE
        FROM INFORMATION_SCHEMA.COLUMNS
        WHERE DATA_TYPE IN ('varbinary', 'image')
           OR COLUMN_NAME LIKE '%file%'
           OR COLUMN_NAME LIKE '%path%'
        ORDER BY TABLE_NAME, COLUMN_NAME;
    """)
    print("\nCandidate columns elsewhere:")
    for r in cursor.fetchall():
        print(f"{r.TABLE_NAME}.{r.COLUMN_NAME} ({r.DATA_TYPE})")


def inspect_links(conn, part_name):
    cur = conn.cursor()

    def columns(table):
        cur.execute("""SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS
                       WHERE TABLE_NAME = ?;""", (table,))
        return [r[0] for r in cur.fetchall()]

    def show(table, key, value):
        cur.execute(f"SELECT * FROM [{table}] WHERE [{key}] = ?;", (value,))
        names = [c[0] for c in cur.description]
        rows = cur.fetchall()
        print(f"\n  {table}.{key} = {value!r}: {len(rows)} row(s)")
        for row in rows:
            for name, val in zip(names, row):
                if "secret" in name.lower() and val:
                    val = f"<hidden, {len(val)} chars>"
                print(f"    {name}: {val!r}")

    repo_cols, doc_cols = columns("Repository"), columns("DocumentControl")
    print("Repository columns:", repo_cols)
    print("DocumentControl columns:", doc_cols)

    repo_key = next((c for c in repo_cols if c.lower().replace("_", "")
                     in ("repositoryid", "id")), None)
    doc_key = next((c for c in doc_cols if c.lower().replace("_", "")
                    in ("docnumber", "documentnumber", "docno", "documentno")), None)

    cur.execute("""SELECT FileName, DocNumber, RepositoryID
                   FROM PartFiles WHERE PartNo = ?;""", (part_name,))
    for f in cur.fetchall():
        print("\n" + "=" * 60)
        print(f.FileName, "|", f.DocNumber)
        if repo_key and f.RepositoryID is not None:
            show("Repository", repo_key, f.RepositoryID)
        if doc_key and f.DocNumber:
            show("DocumentControl", doc_key, f.DocNumber)



inspect_links(pyodbc.connect(
            'DRIVER={ODBC Driver 18 for SQL Server};'
            'SERVER=10.1.10.31,1433;'
            'DATABASE=VDI-JB2;'
            'UID=python;'
            r'PWD=3s0brK09%iPS$6o9^h%W;'
            'Encrypt=yes;TrustServerCertificate=yes;'
        ), "VDI12.0IAMC-HP-M3")
