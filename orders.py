from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from models import db, Order, OrderItem, CartItem, Product
from datetime import datetime

orders_bp = Blueprint('orders', __name__)

@orders_bp.route('/', methods=['GET'])
@login_required
def get_orders():
    try:
        if current_user.is_admin:
            orders = Order.query.order_by(Order.created_at.desc()).all()
        else:
            orders = Order.query.filter_by(user_id=current_user.id)\
                .order_by(Order.created_at.desc()).all()
        
        return jsonify([order.to_dict() for order in orders]), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@orders_bp.route('/<int:order_id>', methods=['GET'])
@login_required
def get_order(order_id):
    try:
        order = Order.query.get_or_404(order_id)
        
        # Check if user has permission
        if not current_user.is_admin and order.user_id != current_user.id:
            return jsonify({'error': 'Access denied'}), 403
        
        return jsonify(order.to_dict()), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@orders_bp.route('/', methods=['POST'])
@login_required
def create_order():
    try:
        data = request.get_json()
        
        # Get cart items
        cart_items = CartItem.query.filter_by(user_id=current_user.id).all()
        
        if not cart_items:
            return jsonify({'error': 'Cart is empty'}), 400
        
        # Calculate totals
        subtotal = 0
        for item in cart_items:
            if not item.product:
                return jsonify({'error': f'Product not found: {item.product_id}'}), 400
            if item.product.stock < item.quantity:
                return jsonify({'error': f'Insufficient stock for {item.product.name}'}), 400
            subtotal += item.product.price * item.quantity
        
        shipping_cost = data.get('shipping_cost', 0)
        tax = subtotal * 0.1  # 10% tax
        total = subtotal + shipping_cost + tax
        
        # Create order
        order = Order(
            user_id=current_user.id,
            subtotal=subtotal,
            shipping_cost=shipping_cost,
            tax=tax,
            total_amount=total,
            shipping_method=data.get('shipping_method'),
            shipping_address=data.get('shipping_address'),
            notes=data.get('notes', '')
        )
        order.order_number = order.generate_order_number()
        
        db.session.add(order)
        db.session.flush()  # Get order ID
        
        # Create order items and update stock
        for cart_item in cart_items:
            order_item = OrderItem(
                order_id=order.id,
                product_id=cart_item.product_id,
                product_name=cart_item.product.name,
                product_price=cart_item.product.price,
                quantity=cart_item.quantity
            )
            db.session.add(order_item)
            
            # Update stock
            cart_item.product.stock -= cart_item.quantity
        
        # Clear cart
        CartItem.query.filter_by(user_id=current_user.id).delete()
        
        db.session.commit()
        
        return jsonify({
            'message': 'Order created successfully',
            'order': order.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@orders_bp.route('/<int:order_id>/status', methods=['PUT'])
@login_required
def update_order_status(order_id):
    try:
        if not current_user.is_admin:
            return jsonify({'error': 'Admin access required'}), 403
        
        order = Order.query.get_or_404(order_id)
        data = request.get_json()
        
        if 'status' in data:
            order.status = data['status']
        
        if 'payment_status' in data:
            order.payment_status = data['payment_status']
        
        order.updated_at = datetime.utcnow()
        db.session.commit()
        
        return jsonify({
            'message': 'Order updated successfully',
            'order': order.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@orders_bp.route('/<int:order_id>/cancel', methods=['POST'])
@login_required
def cancel_order(order_id):
    try:
        order = Order.query.get_or_404(order_id)
        
        # Check if user has permission
        if not current_user.is_admin and order.user_id != current_user.id:
            return jsonify({'error': 'Access denied'}), 403
        
        # Check if order can be cancelled
        if order.status not in ['pending', 'paid']:
            return jsonify({'error': 'Order cannot be cancelled'}), 400
        
        order.status = 'cancelled'
        order.updated_at = datetime.utcnow()
        
        # Restore stock
        for item in order.items:
            product = Product.query.get(item.product_id)
            if product:
                product.stock += item.quantity
        
        db.session.commit()
        
        return jsonify({'message': 'Order cancelled successfully'}), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500