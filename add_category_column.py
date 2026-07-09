from app import create_app
from app.db import get_db

app = create_app()
with app.app_context():
    db = get_db()
    cursor = db.cursor()

    def column_exists(table, column):
        cursor.execute(
            "SELECT column_name FROM user_tab_columns WHERE table_name = :table AND column_name = :column",
            table=table.upper(),
            column=column.upper()
        )
        return cursor.fetchone() is not None

    try:
        if not column_exists('PRODUCTS', 'CATEGORY'):
            cursor.execute("ALTER TABLE products ADD (category VARCHAR2(100 CHAR))")
            db.commit()
            print('Added PRODUCTS.CATEGORY column')
        else:
            print('PRODUCTS.CATEGORY already exists')
    except Exception as e:
        print('Error while adding column:', e)
        raise
