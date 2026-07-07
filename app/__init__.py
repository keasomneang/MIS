from flask import Flask, redirect, url_for
from config import config
from . import db

def create_app(config_name='default'):
    app = Flask(__name__)
    app.config.from_object(config[config_name])

    db.init_app(app)

    from .blueprints import auth, pos, inventory, dashboard, admin
    app.register_blueprint(auth.bp)
    app.register_blueprint(pos.bp)
    app.register_blueprint(inventory.bp)
    app.register_blueprint(dashboard.bp)
    app.register_blueprint(admin.bp)

    @app.route('/')
    def index():
        return redirect(url_for('dashboard.index'))

    return app
