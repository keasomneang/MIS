import oracledb
from flask import current_app, g

def get_db():
    """
    Connects to the database for the current request.
    If a connection already exists, it reuses it.
    """
    if 'db' not in g:
        g.db = oracledb.connect(
            user=current_app.config['ORACLE_USER'],
            password=current_app.config['ORACLE_PASSWORD'],
            dsn=current_app.config['ORACLE_DSN']
        )
    return g.db

def close_db(e=None):
    """
    Closes the database connection at the end of the request.
    """
    db = g.pop('db', None)
    if db is not None:
        db.close()

def init_app(app):
    """
    Registers the close_db function to be called when the app context ends.
    """
    app.teardown_appcontext(close_db)
