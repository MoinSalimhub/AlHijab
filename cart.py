from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from models import db, CartItem, Product

cart_bp = Blueprint('cart', __name__)

@cart_bp.route('/', methods=['GET'])
@login_required
def get_cart():
    try:
        cart_items = CartItem.query.filter_by(user_id=current_user.id).all()
        return jsonify([item.to_dict() for item in cart_items]), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@cart_bp.route('/add', methods=['POST'])
@login_required
def add_to_cart():
    try:
        data = request.get_json()
        
        if not data.get('product_id'):
            return jsonify({'error': 'Product ID is required'}), 400
        
        product = Product.query.get(data['product_id'])
        if not product:
            return jsonify({'error': 'Product not found'}), 404
        
        if product.stock < data.get('quantity', 1):
            return jsonify({'error': 'Insufficient stock'}), 400
        
        # Check if item already in cart
        cart_item = CartItem.query.filter_by(
            user_id=current_user.id,
            product_id=data['product_id']
        ).first()
        
        if cart_item:
            # Update quantity
            cart_item.quantity += data.get('quantity', 1)
        else:
            # Create new cart item
            cart_item = CartItem(
                user_id=current_user.id,
                product_id=data['product_id'],
                quantity=data.get('quantity', 1)
            )
            db.session.add(cart_item)
        
        db.session.commit()
        
        return jsonify({
            'message': 'Item added to cart',
            'cart_item': cart_item.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@cart_bp.route('/update/<int:item_id>', methods=['PUT'])
@login_required
def update_cart_item(item_id):
    try:
        cart_item = CartItem.query.filter_by(
            id=item_id,
            user_id=current_user.id
        ).first_or_404()
        
        data = request.get_json()
        
        if 'quantity' in data:
            if data['quantity'] <= 0:
                return jsonify({'error': 'Quantity must be positive'}), 400
            
            # Check stock
            if cart_item.product.stock < data['quantity']:
                return jsonify({'error': 'Insufficient stock'}), 400
            
            cart_item.quantity = data['quantity']
            db.session.commit()
        
        return jsonify({
            'message': 'Cart updated',
            'cart_item': cart_item.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@cart_bp.route('/remove/<int:item_id>', methods=['DELETE'])
@login_required
def remove_from_cart(item_id):
    try:
        cart_item = CartItem.query.filter_by(
            id=item_id,
            user_id=current_user.id
        ).first_or_404()
        
        db.session.delete(cart_item)
        db.session.commit()
        
        return jsonify({'message': 'Item removed from cart'}), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@cart_bp.route('/clear', methods=['POST'])
@login_required
def clear_cart():
    try:
        CartItem.query.filter_by(user_id=current_user.id).delete()
        db.session.commit()
        return jsonify({'message': 'Cart cleared'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@cart_bp.route('/count', methods=['GET'])
@login_required
def get_cart_count():
    try:
        count = CartItem.query.filter_by(user_id=current_user.id).count()
        return jsonify({'count': count}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@cart_bp.route('/total', methods=['GET'])
@login_required
def get_cart_total():
    try:
        cart_items = CartItem.query.filter_by(user_id=current_user.id).all()
        total = sum(item.product.price * item.quantity for item in cart_items if item.product)
        return jsonify({'total': total}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500