from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from models import db, Product
from sqlalchemy import or_

products_bp = Blueprint('products', __name__)

# Define routes both with and without trailing slash
@products_bp.route('', methods=['GET'])
@products_bp.route('/', methods=['GET'])
def get_products():
    try:
        # Query parameters for filtering
        category = request.args.get('category')
        search = request.args.get('search', '')
        min_price = request.args.get('min_price', type=float)
        max_price = request.args.get('max_price', type=float)
        featured = request.args.get('featured', type=bool)
        sort = request.args.get('sort', 'created_at')
        page = request.args.get('page', 1, type=int)
        limit = request.args.get('limit', 12, type=int)
        
        # Build query
        query = Product.query
        
        if category:
            query = query.filter(Product.category == category)
        
        if search:
            query = query.filter(
                or_(
                    Product.name.ilike(f'%{search}%'),
                    Product.description.ilike(f'%{search}%')
                )
            )
        
        if min_price is not None:
            query = query.filter(Product.price >= min_price)
        
        if max_price is not None:
            query = query.filter(Product.price <= max_price)
        
        if featured is not None:
            query = query.filter(Product.featured == featured)
        
        # Sorting
        if sort == 'price_low':
            query = query.order_by(Product.price.asc())
        elif sort == 'price_high':
            query = query.order_by(Product.price.desc())
        elif sort == 'name':
            query = query.order_by(Product.name.asc())
        else:  # default: newest first
            query = query.order_by(Product.created_at.desc())
        
        # Pagination
        total = query.count()
        products = query.offset((page - 1) * limit).limit(limit).all()
        
        return jsonify({
            'products': [p.to_dict() for p in products],
            'total': total,
            'page': page,
            'pages': (total + limit - 1) // limit,
            'limit': limit
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@products_bp.route('/<int:product_id>', methods=['GET'])
def get_product(product_id):
    try:
        product = Product.query.get_or_404(product_id)
        return jsonify(product.to_dict()), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@products_bp.route('', methods=['POST'])
@products_bp.route('/', methods=['POST'])
@login_required
def create_product():
    try:
        if not current_user.is_admin:
            return jsonify({'error': 'Admin access required'}), 403
        
        data = request.get_json()
        
        # Validate required fields
        required_fields = ['name', 'price']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'{field} is required'}), 400
        
        product = Product(
            name=data['name'],
            description=data.get('description', ''),
            price=data['price'],
            category=data.get('category', ''),
            stock=data.get('stock', 0),
            image_url=data.get('image_url', ''),
            featured=data.get('featured', False),
            discount=data.get('discount', 0)
        )
        
        db.session.add(product)
        db.session.commit()
        
        return jsonify({
            'message': 'Product created successfully',
            'product': product.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@products_bp.route('/<int:product_id>', methods=['PUT'])
@login_required
def update_product(product_id):
    try:
        if not current_user.is_admin:
            return jsonify({'error': 'Admin access required'}), 403
        
        product = Product.query.get_or_404(product_id)
        data = request.get_json()
        
        # Update allowed fields
        allowed_fields = ['name', 'description', 'price', 'category', 'stock', 
                         'image_url', 'featured', 'discount']
        for field in allowed_fields:
            if field in data:
                setattr(product, field, data[field])
        
        db.session.commit()
        
        return jsonify({
            'message': 'Product updated successfully',
            'product': product.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@products_bp.route('/<int:product_id>', methods=['DELETE'])
@login_required
def delete_product(product_id):
    try:
        if not current_user.is_admin:
            return jsonify({'error': 'Admin access required'}), 403
        
        product = Product.query.get_or_404(product_id)
        db.session.delete(product)
        db.session.commit()
        
        return jsonify({'message': 'Product deleted successfully'}), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@products_bp.route('/categories', methods=['GET'])
def get_categories():
    try:
        categories = db.session.query(Product.category).distinct().all()
        categories = [c[0] for c in categories if c[0]]
        return jsonify(categories), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500