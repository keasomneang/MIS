import functools
from flask import (
    Blueprint, flash, g, redirect, render_template, request, session, url_for
)
from app.db import get_db

bp = Blueprint('auth', __name__, url_prefix='/auth')

@bp.route('/login', methods=('GET', 'POST'))
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        db = get_db()
        error = None
        
        cursor = db.cursor()
        cursor.execute(
            'SELECT id, username, password, role FROM users WHERE username = :username',
            username=username
        )
        user_tuple = cursor.fetchone()

        if user_tuple is None:
            error = 'Incorrect username or password.'
        # Plain text password comparison (insecure)
        elif user_tuple[2] != password:
            error = 'Incorrect username or password.'

        if error is None:
            session.clear()
            session['user_id'] = user_tuple[0] # id is the 1st column
            return redirect(url_for('dashboard.index'))

        flash(error, 'danger')

    return render_template('login.html')

@bp.before_app_request
def load_logged_in_user():
    user_id = session.get('user_id')

    if user_id is None:
        g.user = None
    else:
        db = get_db()
        cursor = db.cursor()
        cursor.execute(
            'SELECT id, username, role FROM users WHERE id = :id',
            id=user_id
        )
        user_tuple = cursor.fetchone()
        if user_tuple:
            g.user = {'id': user_tuple[0], 'username': user_tuple[1], 'role': user_tuple[2]}
        else:
            g.user = None


@bp.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('auth.login'))

def login_required(view):
    @functools.wraps(view)
    def wrapped_view(**kwargs):
        if g.user is None:
            return redirect(url_for('auth.login'))
        return view(**kwargs)
    return wrapped_view

def admin_required(view):
    @functools.wraps(view)
    def wrapped_view(**kwargs):
        if g.user is None:
            return redirect(url_for('auth.login'))
        if g.user.get('role') != 'admin':
            flash('You do not have permission to access this page.', 'danger')
            return redirect(url_for('dashboard.index'))
        return view(**kwargs)
    return wrapped_view
