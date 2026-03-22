import os
from flask import Flask, jsonify, send_from_directory
from flask_cors import CORS
from flask_login import LoginManager
from flask_migrate import Migrate
from config import Config
from models import db, User

# Initialize extensions
login_manager = LoginManager()
migrate = Migrate()

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    
    # Initialize extensions with app
    db.init_app(app)
    login_manager.init_app(app)
    migrate.init_app(app, db)
    
    
    # Configure CORS with more permissive settings
    CORS(app, 
     origins=['http://localhost:5173', 'http://127.0.0.1:5173'],
     supports_credentials=True,
     allow_headers=['Content-Type', 'Authorization', 'X-Requested-With'],
     methods=['GET', 'POST', 'PUT', 'DELETE', 'OPTIONS'],
     expose_headers=['Content-Type', 'Authorization']
)   
        # Configure login manager
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please log in to access this page.'
    login_manager.login_message_category = 'info'
    
    # Create upload folder if it doesn't exist
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    print(f"✓ Upload folder created at: {app.config['UPLOAD_FOLDER']}")
    
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))
    
    # Error handlers
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({'error': 'Resource not found'}), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return jsonify({'error': 'Internal server error'}), 500
    
    # Serve uploaded files
    @app.route('/uploads/<filename>')
    def uploaded_file(filename):
        return send_from_directory(app.config['UPLOAD_FOLDER'], filename)
    
    # Import and register blueprints
    try:
        from auth import auth_bp
        app.register_blueprint(auth_bp, url_prefix='/api/auth')
        print("✓ Auth blueprint registered")
    except ImportError as e:
        print(f"✗ Failed to import auth: {e}")
    
    try:
        from products import products_bp
        app.register_blueprint(products_bp, url_prefix='/api/products')
        print("✓ Products blueprint registered")
    except ImportError as e:
        print(f"✗ Failed to import products: {e}")
    
    try:
        from cart import cart_bp
        app.register_blueprint(cart_bp, url_prefix='/api/cart')
        print("✓ Cart blueprint registered")
    except ImportError as e:
        print(f"✗ Failed to import cart: {e}")
    
    try:
        from orders import orders_bp
        app.register_blueprint(orders_bp, url_prefix='/api/orders')
        print("✓ Orders blueprint registered")
    except ImportError as e:
        print(f"✗ Failed to import orders: {e}")
    
    try:
        from admin import admin_bp
        app.register_blueprint(admin_bp, url_prefix='/api/admin')
        print("✓ Admin blueprint registered")
    except ImportError as e:
        print(f"✗ Failed to import admin: {e}")
    
    try:
        from payments import payments_bp
        app.register_blueprint(payments_bp, url_prefix='/api/payments')
        print("✓ Payments blueprint registered")
    except ImportError as e:
        print(f"✗ Failed to import payments: {e}")
    
    # Register upload blueprint
    try:
        from upload import upload_bp
        app.register_blueprint(upload_bp, url_prefix='/api/upload')
        print("✓ Upload blueprint registered")
    except ImportError as e:
        print(f"✗ Failed to import upload: {e}")
    
    # Root endpoint
    @app.route('/')
    def index():
        return jsonify({
            'message': 'Welcome to alHijab.com API',
            'version': '1.0',
            'endpoints': [
                '/api/auth',
                '/api/products',
                '/api/cart',
                '/api/orders',
                '/api/admin',
                '/api/payments',
                '/api/upload'
            ]
        })
    
    # Test endpoint for upload
    @app.route('/api/test-upload', methods=['GET'])
    def test_upload():
        return jsonify({
            'message': 'Upload endpoint is available at /api/upload',
            'upload_folder': app.config['UPLOAD_FOLDER'],
            'exists': os.path.exists(app.config['UPLOAD_FOLDER'])
        })
    
    # Create tables
    with app.app_context():
        db.create_all()
        print("✓ Database tables created")
        
        # Create admin user if not exists
        admin_email = 'admin@alhijab.com'
        admin = User.query.filter_by(email=admin_email).first()
        if not admin:
            admin = User(
                email=admin_email,
                full_name='Admin User',
                is_admin=True
            )
            admin.set_password('admin123')  # Change in production
            db.session.add(admin)
            db.session.commit()
            print('✓ Admin user created')
        else:
            print('✓ Admin user already exists')
    
    return app

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True, host='0.0.0.0', port=5000)