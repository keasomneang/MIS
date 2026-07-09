import os
import uuid
from flask import (
    Blueprint, flash, redirect, render_template, request, url_for, current_app
)
import oracledb
from werkzeug.utils import secure_filename
from app.db import get_db
from app.blueprints.auth import admin_required

bp = Blueprint('inventory', __name__, url_prefix='/inventory')

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

# Preset category choices for products
CATEGORY_CHOICES = ['Drink', 'Food', 'Electronics', 'Other']

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def save_image(image_file):
    if not image_file or not allowed_file(image_file.filename):
        return None
    
    filename = secure_filename(image_file.filename)
    unique_filename = str(uuid.uuid4()) + '_' + filename
    upload_path = os.path.join(current_app.root_path, '..', current_app.config['UPLOAD_FOLDER'])
    image_path = os.path.join(upload_path, unique_filename)
    os.makedirs(upload_path, exist_ok=True)
    image_file.save(image_path)
    return unique_filename

def ensure_products_store_fields(cursor):
    cursor.execute(
        "SELECT column_name FROM user_tab_columns WHERE table_name = 'PRODUCTS' AND column_name IN ('STORE_ID', 'STORE_NAME', 'STORE_LOCATION', 'CATEGORY')"
    )
    existing = {row[0] for row in cursor.fetchall()}
    if 'STORE_ID' in existing:
        current_app.logger.info('Dropping legacy PRODUCTS.STORE_ID column')
        cursor.execute('ALTER TABLE products DROP COLUMN store_id CASCADE CONSTRAINTS')
    if 'STORE_NAME' not in existing:
        current_app.logger.info('Adding missing PRODUCTS.STORE_NAME column')
        cursor.execute("ALTER TABLE products ADD (store_name VARCHAR2(200 CHAR))")
    if 'STORE_LOCATION' not in existing:
        current_app.logger.info('Adding missing PRODUCTS.STORE_LOCATION column')
        cursor.execute("ALTER TABLE products ADD (store_location VARCHAR2(255 CHAR))")
    if 'CATEGORY' not in existing:
        current_app.logger.info('Adding missing PRODUCTS.CATEGORY column')
        cursor.execute("ALTER TABLE products ADD (category VARCHAR2(100 CHAR))")

@bp.route('/')
@admin_required
def index():
    db = get_db()
    cursor = db.cursor()
    ensure_products_store_fields(cursor)
    cursor.execute('SELECT id, name, price, stock, image_url, category FROM products ORDER BY name')
    products_tuples = cursor.fetchall()
    products = [{'id': p[0], 'name': p[1], 'price': p[2], 'stock': p[3], 'image_url': p[4], 'category': p[5]} for p in products_tuples]
    return render_template('inventory.html', products=products)

@bp.route('/create')
@admin_required
def create():
    return render_template('create_product.html')

@bp.route('/<int:id>')
@admin_required
def detail(id):
    db = get_db()
    cursor = db.cursor()
    ensure_products_store_fields(cursor)
    try:
        cursor.execute('SELECT id, name, price, stock, image_url, category, store_name, store_location FROM products WHERE id = :id', id=id)
        product_tuple = cursor.fetchone()
    except oracledb.DatabaseError as exc:
        if 'ORA-00904' in str(exc):
            current_app.logger.warning('CATEGORY column missing; selecting without category for product detail')
            cursor.execute('SELECT id, name, price, stock, image_url, store_name, store_location FROM products WHERE id = :id', id=id)
            product_tuple = cursor.fetchone()
            # shift indices for missing category
            if product_tuple:
                product_tuple = (product_tuple[0], product_tuple[1], product_tuple[2], product_tuple[3], product_tuple[4], None, product_tuple[5], product_tuple[6])
        else:
            raise
    if not product_tuple:
        flash('Product not found.', 'danger')
        return redirect(url_for('inventory.index'))
    
    product = {
        'id': product_tuple[0],
        'name': product_tuple[1],
        'price': product_tuple[2],
        'stock': product_tuple[3],
        'image_url': product_tuple[4],
        'category': product_tuple[5],
        'store_name': product_tuple[6],
        'store_location': product_tuple[7]
    }
    return render_template('product_detail.html', product=product)

@bp.route('/<int:id>/assign-store', methods=['GET', 'POST'])
@admin_required
def assign_store(id):
    db = get_db()
    cursor = db.cursor()
    ensure_products_store_fields(cursor)
    try:
        cursor.execute('SELECT id, name, price, stock, image_url, category, store_name, store_location FROM products WHERE id = :id', id=id)
        product_tuple = cursor.fetchone()
    except oracledb.DatabaseError as exc:
        if 'ORA-00904' in str(exc):
            current_app.logger.warning('CATEGORY column missing; selecting without category for assign_store')
            cursor.execute('SELECT id, name, price, stock, image_url, store_name, store_location FROM products WHERE id = :id', id=id)
            product_tuple = cursor.fetchone()
            if product_tuple:
                product_tuple = (product_tuple[0], product_tuple[1], product_tuple[2], product_tuple[3], product_tuple[4], None, product_tuple[5], product_tuple[6])
        else:
            raise
    if not product_tuple:
        flash('Product not found.', 'danger')
        return redirect(url_for('inventory.index'))

    product = {
        'id': product_tuple[0],
        'name': product_tuple[1],
        'price': product_tuple[2],
        'stock': product_tuple[3],
        'image_url': product_tuple[4],
        'category': product_tuple[5],
        'store_name': product_tuple[6],
        'store_location': product_tuple[7]
    }
    assigned_store_name = product['store_name']
    assigned_store_location = product['store_location']

    if request.method == 'POST':
        new_store_name = request.form.get('new_store_name', '').strip()
        new_store_location = request.form.get('new_store_location', '').strip()
        if not new_store_name:
            flash('Please enter a store name.', 'danger')
            return render_template('assign_store.html', product=product, assigned_store_name=assigned_store_name, assigned_store_location=assigned_store_location)

        cursor.execute(
            'UPDATE products SET store_name = :store_name, store_location = :store_location WHERE id = :pid',
            store_name=new_store_name,
            store_location=new_store_location or None,
            pid=id
        )

        db.commit()
        flash('Product assigned to store successfully.', 'success')
        return redirect(url_for('inventory.detail', id=id))

    return render_template(
        'assign_store.html',
        product=product,
        assigned_store_name=assigned_store_name,
        assigned_store_location=assigned_store_location
    )

@bp.route('/<int:id>/add_stock', methods=['POST'])
@admin_required
def add_stock(id):
    try:
        quantity = int(request.form['quantity'])
        if quantity <= 0:
            flash('Quantity must be a positive number.', 'danger')
            return redirect(url_for('inventory.detail', id=id))
    except ValueError:
        flash('Invalid quantity specified.', 'danger')
        return redirect(url_for('inventory.detail', id=id))

    db = get_db()
    cursor = db.cursor()
    cursor.execute('UPDATE products SET stock = stock + :qty WHERE id = :id', qty=quantity, id=id)
    db.commit()
    
    flash(f'{quantity} units added to stock successfully.', 'success')
    return redirect(url_for('inventory.detail', id=id))

@bp.route('/add', methods=['POST'])
@admin_required
def add():
    name = request.form['name']
    category = request.form.get('category', '').strip() or None
    if category not in CATEGORY_CHOICES:
        category = None
    price = float(request.form['price'])
    stock = int(request.form['stock'])
    image_file = request.files.get('image')

    db = get_db()
    cursor = db.cursor()
    ensure_products_store_fields(cursor)
    cursor.execute('SELECT id, stock, image_url FROM products WHERE name = :name', name=name)
    existing_product = cursor.fetchone()

    if existing_product:
        product_id, current_stock, current_image = existing_product
        image_db_value = current_image
        if image_file:
            new_filename = save_image(image_file)
            if new_filename:
                image_db_value = new_filename
        cursor.execute(
            'UPDATE products SET price = :price, stock = stock + :stock, image_url = :image_url, category = :category WHERE id = :id',
            price=price,
            stock=stock,
            image_url=image_db_value,
            category=category,
            id=product_id
        )
        db.commit()
        flash(f'Existing product updated. Added {stock} units to "{name}".', 'success')
        return redirect(url_for('inventory.index'))

    filename = save_image(image_file)
    image_db_value = filename if filename else 'default.png'

    product_id_var = cursor.var(int)
    cursor.execute(
        'INSERT INTO products (name, price, stock, image_url, category) VALUES (:name, :price, :stock, :image_url, :category) RETURNING id INTO :product_id',
        name=name,
        price=price,
        stock=stock,
        image_url=image_db_value,
        category=category,
        product_id=product_id_var
    )
    product_id = product_id_var.getvalue()[0]
    try:
        cursor.execute(
            'INSERT INTO product_detail (product_id, description) VALUES (:product_id, :description)',
            product_id=product_id,
            description=f'Linked detail record for {name}'
        )
    except Exception as exc:
        if hasattr(exc, 'code') and exc.code == 942:
            current_app.logger.warning('product_detail table missing, skipping detail insert')
        else:
            raise
    db.commit()
    flash('Product added successfully.', 'success')
    return redirect(url_for('inventory.index'))

@bp.route('/<int:id>/edit', methods=['POST'])
@admin_required
def edit(id):
    name = request.form['name']
    category = request.form.get('category', '').strip() or None
    if category not in CATEGORY_CHOICES:
        category = None
    price = float(request.form['price'])
    stock = int(request.form['stock'])
    image_file = request.files.get('image')
    
    db = get_db()
    cursor = db.cursor()
    ensure_products_store_fields(cursor)
    cursor.execute('SELECT image_url FROM products WHERE id = :id', id=id)
    current_image = cursor.fetchone()[0]
    
    image_db_value = current_image
    if image_file:
        new_filename = save_image(image_file)
        if new_filename:
            image_db_value = new_filename

    cursor.execute(
        'UPDATE products SET name = :name, price = :price, stock = :stock, image_url = :image_url, category = :category WHERE id = :id',
        name=name, price=price, stock=stock, image_url=image_db_value, category=category, id=id
    )
    db.commit()
    flash('Product updated successfully.', 'success')
    return redirect(url_for('inventory.index'))

@bp.route('/<int:id>/delete', methods=('POST',))
@admin_required
def delete(id):
    db = get_db()
    cursor = db.cursor()
    cursor.execute('DELETE FROM products WHERE id = :id', id=id)
    db.commit()
    flash('Product deleted successfully.', 'success')
    return redirect(url_for('inventory.index'))
