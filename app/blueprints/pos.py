from flask import (
    Blueprint, flash, redirect, render_template, request, url_for, jsonify, g
)
from app.db import get_db
from app.blueprints.auth import login_required
import oracledb

bp = Blueprint('pos', __name__, url_prefix='/pos')

@bp.route('/')
@login_required
def index():
    return render_template('pos.html')

@bp.route('/api/products')
@login_required
def get_products():
    db = get_db()
    cursor = db.cursor()
    cursor.execute('SELECT id, name, price, stock, image_url FROM products')
    products = cursor.fetchall()
    return jsonify(products)

@bp.route('/api/checkout', methods=['POST'])
@login_required
def checkout():
    data = request.get_json()
    cart = data.get('cart')
    if not cart:
        return jsonify({'error': 'Cart is empty'}), 400

    db = get_db()
    cursor = db.cursor()
    total_amount = 0

    try:
        # First, validate stock for all items in the cart
        for item in cart:
            cursor.execute('SELECT name, stock FROM products WHERE id = :id', id=item['id'])
            product = cursor.fetchone()
            if not product:
                return jsonify({'error': f'Product with ID {item["id"]} not found.'}), 404
            if product[1] < item['quantity']:
                return jsonify({'error': f'Not enough stock for "{product[0]}". Only {product[1]} left.'}), 400
            
            total_amount += item['price'] * item['quantity']

        # Create a new sale record
        # Create a variable to hold the returned ID
        sale_id_var = cursor.var(oracledb.DB_TYPE_NUMBER)
        cursor.execute(
            "INSERT INTO sales (total_amount, user_id) VALUES (:total, :user_id) RETURNING id INTO :sale_id",
            total=total_amount,
            user_id=g.user['id'],
            sale_id=sale_id_var
        )
        # Get the value from the variable, not the cursor
        sale_id = sale_id_var.getvalue()[0]

        # Add items to sale_details and update product stock
        for item in cart:
            # Insert into sale_details
            cursor.execute(
                "INSERT INTO sale_details (sale_id, product_id, quantity, price_at_sale) VALUES (:sid, :pid, :qty, :price)",
                sid=sale_id,
                pid=item['id'],
                qty=item['quantity'],
                price=item['price']
            )
            # Update stock
            cursor.execute(
                "UPDATE products SET stock = stock - :qty WHERE id = :pid",
                qty=item['quantity'],
                pid=item['id']
            )
        
        db.commit()
        return jsonify({'success': 'Checkout successful', 'sale_id': sale_id})
    except Exception as e:
        db.rollback()
        return jsonify({'error': str(e)}), 500
