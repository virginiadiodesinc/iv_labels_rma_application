from pathlib import Path

from sqlalchemy import create_engine, inspect, text
from app.db.database import Base
from app.db.database import db_session
from app.db.config import COMPONENT_DB_FILE
import app.db.models as models
import app.db.queries as queries

engine = create_engine(f"sqlite:///{COMPONENT_DB_FILE}")  # adjust path

def add_missing_columns(engine, base):
    insp = inspect(engine)
    with engine.begin() as conn:
        for table in base.metadata.sorted_tables:
            if not insp.has_table(table.name):
                print(f"Creating new table: {table.name}")
                table.create(conn)
                continue

            existing = {c["name"] for c in insp.get_columns(table.name)}
            for col in table.columns:
                if col.name in existing:
                    continue

                col_type = col.type.compile(dialect=engine.dialect)
                ddl = f'ALTER TABLE "{table.name}" ADD COLUMN "{col.name}" {col_type}'
                print(ddl)
                conn.execute(text(ddl))

def add_build_name_to_ivs():
    ivs_without_build_names = queries.get_table_entries(db_session, models.IV_Info, limit = None, build_name = None)
    for iv in ivs_without_build_names:
        file_path = Path(iv.iv_file_path).name
        build_name = file_path.split('_')[0]
        update = {"build_name": build_name}
        queries.update_table_entry(db_session, models.IV_Info, iv.iv_id, **update)

    db_session.commit()

add_build_name_to_ivs()
