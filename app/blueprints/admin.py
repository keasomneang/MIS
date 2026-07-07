from flask import Blueprint, render_template, request, redirect, url_for, flash
from app.db import get_db
from app.blueprints.auth import admin_required
import oracledb

bp = Blueprint('admin', __name__, url_prefix='/admin')

@bp.route('/roles', methods=['GET', 'POST'])
@admin_required
def roles():
    if request.method == 'POST':
        # Logic for creating a new user
        username = request.form['username']
        password = request.form['password']
        role = request.form.get('role', 'staff') # Defaults to 'staff' if not provided

        if not username or not password:
            flash('Username and password are required.', 'danger')
            return redirect(url_for('admin.roles'))

        db = get_db()
        cursor = db.cursor()
        
        try:
            cursor.execute(
                "INSERT INTO users (username, password, role) VALUES (:username, :password, :role)",
                username=username,
                password=password, # Storing plain text password
                role=role
            )
            db.commit()
            flash(f'User "{username}" created successfully as {role}.', 'success')
        except oracledb.IntegrityError:
            flash(f'Error: Username "{username}" already exists.', 'danger')
        
        return redirect(url_for('admin.roles'))

    # Original GET logic
    db = get_db()
    cursor = db.cursor()
    cursor.execute('SELECT id, username, role FROM users ORDER BY username')
    users = cursor.fetchall()
    
    user_list = [{'id': u[0], 'username': u[1], 'role': u[2]} for u in users]
        
    return render_template('roles.html', users=user_list)


@bp.route('/roles/update/<int:user_id>', methods=['POST'])
@admin_required
def update_role(user_id):
    """
    Updates the role for a specific user.
    """
    new_role = request.form.get('role')
    if new_role not in ['admin', 'staff']:
        flash('Invalid role specified.', 'danger')
        return redirect(url_for('admin.roles'))

    db = get_d()
    cursor = db.cursor()
    cursor.execute(
        'UPDATE users SET role = :role WHERE id = :id',
        role=new_role,
        id=user_id
    )
    db.commit()
    
    flash('User role updated successfully.', 'success')
    return redirect(url_for('admin.roles'))
