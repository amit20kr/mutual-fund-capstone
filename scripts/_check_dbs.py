import sqlite3

for db_path in ['bluestock_mf.db', 'data/db/bluestock_mf.db']:
    print(f"\n=== {db_path} ===")
    conn = sqlite3.connect(db_path)
    tables = conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    for (name,) in tables:
        count = conn.execute(f"SELECT COUNT(*) FROM {name}").fetchone()[0]
        print(f"  {name}: {count} rows")
    conn.close()
