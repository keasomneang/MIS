from pathlib import Path
import re
from app import create_app
from app.db import get_db

SCRIPT_PATH = Path(__file__).with_name('create_tables.sql')

if not SCRIPT_PATH.exists():
    raise SystemExit(f'Missing SQL file: {SCRIPT_PATH}')

app = create_app()
with app.app_context():
    db = get_db()
    cursor = db.cursor()

    def table_exists(name):
        cursor.execute(
            "SELECT table_name FROM user_tables WHERE table_name = :name",
            name=name.upper()
        )
        return cursor.fetchone() is not None

    def column_exists(table, column):
        cursor.execute(
            "SELECT column_name FROM user_tab_columns WHERE table_name = :table AND column_name = :column",
            table=table.upper(),
            column=column.upper()
        )
        return cursor.fetchone() is not None

    script_text = SCRIPT_PATH.read_text(encoding='utf-8')
    # Remove SQL line comments so CREATE TABLE statements can be detected correctly.
    script_text = re.sub(r'--.*?(\r?\n|$)', '\n', script_text)
    statements = [stmt.strip() for stmt in script_text.split(';') if stmt.strip()]

    # Drop legacy store-related tables before creating the current schema
    for legacy_table in ('PRODUCT_STORES', 'STORES'):
        if table_exists(legacy_table):
            try:
                cursor.execute(f'DROP TABLE {legacy_table} CASCADE CONSTRAINTS')
                print(f'Dropped legacy table: {legacy_table}')
            except Exception as exc:
                print(f'Failed to drop legacy table {legacy_table}: {exc}')
                raise

    for stmt in statements:
        create_match = re.match(r'^CREATE\s+TABLE\s+([\w"]+)', stmt, re.IGNORECASE)
        if create_match:
            table_name = create_match.group(1).strip('"').upper()
            if table_exists(table_name):
                print(f'Skipping existing table: {table_name}')
                continue

        try:
            cursor.execute(stmt)
            print(f'Executed: {stmt.splitlines()[0][:120]}')
        except Exception as exc:
            print(f'Error executing statement: {stmt[:80]}...')
            raise

    if table_exists('PRODUCTS') and column_exists('PRODUCTS', 'STORE_ID'):
        try:
            cursor.execute('ALTER TABLE products DROP COLUMN store_id CASCADE CONSTRAINTS')
            print('Dropped legacy PRODUCTS.STORE_ID column')
        except Exception as exc:
            print(f'Failed to drop PRODUCTS.STORE_ID column: {exc}')
            raise

    if table_exists('PRODUCTS') and not column_exists('PRODUCTS', 'STORE_NAME'):
        cursor.execute("ALTER TABLE products ADD (store_name VARCHAR2(200 CHAR))")
        print('Added missing PRODUCTS.STORE_NAME column')
    if table_exists('PRODUCTS') and not column_exists('PRODUCTS', 'STORE_LOCATION'):
        cursor.execute("ALTER TABLE products ADD (store_location VARCHAR2(255 CHAR))")
        print('Added missing PRODUCTS.STORE_LOCATION column')
    if table_exists('PRODUCTS') and not column_exists('PRODUCTS', 'CATEGORY'):
        cursor.execute("ALTER TABLE products ADD (category VARCHAR2(100 CHAR))")
        print('Added missing PRODUCTS.CATEGORY column')

    db.commit()
    print('Oracle schema created successfully.')
