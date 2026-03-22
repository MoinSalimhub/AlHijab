from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from models import db, User, Order, Product
from datetime import datetime, timedelta
from sqlalchemy import func

admin_bp = Blueprint('admin', __name__)

def admin_required(f):
    def decorated_function(*args, **kwargs):
        if not current_user.is_admin:
            return jsonify({'error': 'Admin access required'}), 403
        return f(*args, **kwargs)
    decorated_function.__name__ = f.__name__
    return decorated_function

@admin_bp.route('/dashboard', methods=['GET'])
@login_required
@admin_required
def get_dashboard():
    try:
        # Get statistics
        total_users = User.query.count()
        total_products = Product.query.count()
        total_orders = Order.query.count()
        
        # Revenue
        paid_orders = Order.query.filter_by(payment_status='paid').all()
        total_revenue = sum(order.total_amount for order in paid_orders)
        
        # Recent orders
        recent_orders = Order.query.order_by(Order.created_at.desc()).limit(5).all()
        
        # Low stock products
        low_stock = Product.query.filter(Product.stock < 10).count()
        
        # Orders by status
        orders_by_status = db.session.query(
            Order.status, func.count(Order.id)
        ).group_by(Order.status).all()
        
        # Sales by day (last 7 days)
        seven_days_ago = datetime.utcnow() - timedelta(days=7)
        sales_by_day = db.session.query(
            func.date(Order.created_at), func.sum(Order.total_amount)
        ).filter(
            Order.created_at >= seven_days_ago,
            Order.payment_status == 'paid'
        ).group_by(func.date(Order.created_at)).all()
        
        return jsonify({
            'statistics': {
                'total_users': total_users,
                'total_products': total_products,
                'total_orders': total_orders,
                'total_revenue': total_revenue,
                'low_stock': low_stock
            },
            'recent_orders': [order.to_dict() for order in recent_orders],
            'orders_by_status': dict(orders_by_status),
            'sales_by_day': [{'date': str(day), 'total': total} for day, total in sales_by_day]
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/users', methods=['GET'])
@login_required
@admin_required
def get_users():
    try:
        page = request.args.get('page', 1, type=int)
        limit = request.args.get('limit', 20, type=int)
        
        users = User.query.order_by(User.created_at.desc())\
            .offset((page - 1) * limit).limit(limit).all()
        total = User.query.count()
        
        return jsonify({
            'users': [user.to_dict() for user in users],
            'total': total,
            'page': page,
            'pages': (total + limit - 1) // limit
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/users/<int:user_id>', methods=['PUT'])
@login_required
@admin_required
def update_user(user_id):
    try:
        user = User.query.get_or_404(user_id)
        data = request.get_json()
        
        # Update allowed fields
        allowed_fields = ['full_name', 'email', 'phone', 'address', 'city', 
                         'state', 'zip_code', 'country', 'is_admin']
        for field in allowed_fields:
            if field in data:
                setattr(user, field, data[field])
        
        db.session.commit()
        
        return jsonify({
            'message': 'User updated successfully',
            'user': user.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/users/<int:user_id>', methods=['DELETE'])
@login_required
@admin_required
def delete_user(user_id):
    try:
        if user_id == current_user.id:
            return jsonify({'error': 'Cannot delete your own account'}), 400
        
        user = User.query.get_or_404(user_id)
        db.session.delete(user)
        db.session.commit()
        
        return jsonify({'message': 'User deleted successfully'}), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/orders', methods=['GET'])
@login_required
@admin_required
def get_all_orders():
    try:
        status = request.args.get('status')
        page = request.args.get('page', 1, type=int)
        limit = request.args.get('limit', 20, type=int)
        
        query = Order.query
        if status:
            query = query.filter_by(status=status)
        
        orders = query.order_by(Order.created_at.desc())\
            .offset((page - 1) * limit).limit(limit).all()
        total = query.count()
        
        return jsonify({
            'orders': [order.to_dict() for order in orders],
            'total': total,
            'page': page,
            'pages': (total + limit - 1) // limit
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500