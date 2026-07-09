from flask import (
    Blueprint, render_template, jsonify, request
)
from app.db import get_db
from app.blueprints.auth import login_required

bp = Blueprint('dashboard', __name__, url_prefix='/dashboard')

@bp.route('/')
@login_required
def index():
    """Renders the initial dashboard page."""
    return render_template('dashboard.html')

@bp.route('/api/summary')
@login_required
def summary_data():
    """Provides summary data for the cards."""
    db = get_db()
    cursor = db.cursor()
    
    cursor.execute("SELECT COUNT(*) FROM products")
    total_products = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM users WHERE role = 'staff'")
    total_staff = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM users WHERE role = 'admin'")
    total_admins = cursor.fetchone()[0]
    
    return jsonify({
        'total_products': total_products,
        'total_staff': total_staff,
        'total_admins': total_admins
    })

@bp.route('/api/recent-sales')
@login_required
def recent_sales_data():
    """Provides the list of recent sales with an optional search filter."""
    search_query = request.args.get('search', '').strip()
    
    db = get_db()
    cursor = db.cursor()
    
    # Base query string
    query = """
        SELECT s.id, s.sale_timestamp, s.total_amount, u.username
        FROM sales s
        JOIN users u ON s.user_id = u.id
    """
    
    # Apply filters if search string is provided
    if search_query:
        if search_query.isdigit():
            # If search input is a number, match by Sale ID or Username
            query += " WHERE s.id = :sale_id OR LOWER(u.username) LIKE :search_param"
            query += " ORDER BY s.sale_timestamp DESC FETCH FIRST 10 ROWS ONLY"
            cursor.execute(query, sale_id=int(search_query), search_param=f"%{search_query.lower()}%")
        else:
            # Match by Username only
            query += " WHERE LOWER(u.username) LIKE :search_param"
            query += " ORDER BY s.sale_timestamp DESC FETCH FIRST 10 ROWS ONLY"
            cursor.execute(query, search_param=f"%{search_query.lower()}%")
    else:
        # Default behavior: fetch the latest 10 sales
        query += " ORDER BY s.sale_timestamp DESC FETCH FIRST 10 ROWS ONLY"
        cursor.execute(query)
        
    sales_tuples = cursor.fetchall()
    
    recent_sales = [
        {
            'id': s[0],
            'timestamp': s[1].strftime('%Y-%m-%d %H:%M'),
            'total': f"{s[2]:.2f}",
            'username': s[3]
        }
        for s in sales_tuples
    ]
    return jsonify(recent_sales)

@bp.route('/api/sales/<int:sale_id>')
@login_required
def sale_detail_data(sale_id):
    """Provides detail lines for a specific sale."""
    db = get_db()
    cursor = db.cursor()

    cursor.execute(
        """
        SELECT s.id, s.sale_timestamp, s.total_amount, u.username
        FROM sales s
        JOIN users u ON s.user_id = u.id
        WHERE s.id = :sale_id
        """,
        sale_id=sale_id
    )
    sale = cursor.fetchone()

    if not sale:
        return jsonify({'error': 'Sale not found'}), 404

    cursor.execute(
        """
        SELECT p.name, sd.quantity, sd.price_at_sale, (sd.quantity * sd.price_at_sale) AS subtotal
        FROM sale_details sd
        JOIN products p ON sd.product_id = p.id
        WHERE sd.sale_id = :sale_id
        ORDER BY p.name
        """,
        sale_id=sale_id
    )
    detail_rows = cursor.fetchall()

    return jsonify({
        'id': sale[0],
        'timestamp': sale[1].strftime('%Y-%m-%d %H:%M'),
        'total': f"{sale[2]:.2f}",
        'username': sale[3],
        'items': [
            {
                'name': row[0],
                'quantity': row[1],
                'price': f"{row[2]:.2f}",
                'subtotal': f"{row[3]:.2f}"
            }
            for row in detail_rows
        ]
    })

@bp.route('/api/top-products')
@login_required
def top_products_data():
    """Provides data for the top 5 best-selling products."""
    db = get_db()
    cursor = db.cursor()
    cursor.execute("""
        SELECT p.name, SUM(sd.quantity) as total_sold
        FROM sale_details sd
        JOIN products p ON sd.product_id = p.id
        GROUP BY p.name
        ORDER BY total_sold DESC
        FETCH FIRST 5 ROWS ONLY
    """)
    products = cursor.fetchall()
    
    if not products:
        return jsonify({'labels': [], 'datasets': []})

    labels = [p[0] for p in products]
    data = [p[1] for p in products]
    
    chart_data = {
        'labels': labels,
        'datasets': [{
            'label': 'Quantity Sold',
            'data': data,
            'backgroundColor': 'rgba(54, 162, 235, 0.2)',
            'borderColor': 'rgba(54, 162, 235, 1)',
            'borderWidth': 1
        }]
    }
    return jsonify(chart_data)


@bp.route('/api/inventory-data')
@login_required
def inventory_data():
    db = get_db()
    cursor = db.cursor()
    cursor.execute('SELECT name, stock FROM products ORDER BY stock ASC')
    products = cursor.fetchall()
    
    if not products:
        return jsonify({'labels': [], 'datasets': []})

    labels = [p[0] for p in products]
    data = [p[1] for p in products]
    
    chart_data = {
        'labels': labels,
        'datasets': [{
            'label': 'Stock',
            'data': data,
            'backgroundColor': [
                'rgba(255, 99, 132, 0.2)', 'rgba(54, 162, 235, 0.2)',
                'rgba(255, 206, 86, 0.2)', 'rgba(75, 192, 192, 0.2)',
                'rgba(153, 102, 255, 0.2)', 'rgba(255, 159, 64, 0.2)'
            ],
            'borderColor': [
                'rgba(255, 99, 132, 1)', 'rgba(54, 162, 235, 1)',
                'rgba(255, 206, 86, 1)', 'rgba(75, 192, 192, 1)',
                'rgba(153, 102, 255, 1)', 'rgba(255, 159, 64, 1)'
            ],
            'borderWidth': 1
        }]
    }
    return jsonify(chart_data)

