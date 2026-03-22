from app import create_app
from models import db, User, Product
import random

app = create_app()

with app.app_context():
    # Create sample products
    sample_products = [
        {
            'name': 'Premium Chiffon Hijab - Navy Blue',
            'description': 'Elegant navy blue chiffon hijab, perfect for formal occasions. Lightweight and breathable.',
            'price': 24.99,
            'category': 'hijab',
            'stock': 50,
            'image_url': '/images/hijab-navy.jpg',
            'featured': True,
            'discount': 10
        },
        {
            'name': 'Everyday Cotton Hijab - Black',
            'description': 'Comfortable cotton hijab for daily wear. Soft, breathable, and easy to style.',
            'price': 19.99,
            'category': 'hijab',
            'stock': 100,
            'image_url': '/images/hijab-black.jpg',
            'featured': True,
            'discount': 0
        },
        {
            'name': 'Magnetic Hijab Pins - Set of 6',
            'description': 'Strong magnetic pins that hold your hijab securely without damaging the fabric.',
            'price': 12.99,
            'category': 'accessory',
            'stock': 200,
            'image_url': '/images/magnetic-pins.jpg',
            'featured': False,
            'discount': 15
        },
        {
            'name': 'Silk Under Scarf - Beige',
            'description': 'Soft silk under scarf for extra coverage and comfort. Prevents slipping.',
            'price': 15.99,
            'category': 'accessory',
            'stock': 75,
            'image_url': '/images/under-scarf.jpg',
            'featured': True,
            'discount': 0
        },
        {
            'name': 'Embroidered Jersey Hijab - Burgundy',
            'description': 'Stretchy jersey hijab with beautiful embroidery. Perfect for everyday wear.',
            'price': 29.99,
            'category': 'hijab',
            'stock': 30,
            'image_url': '/images/jersey-burgundy.jpg',
            'featured': True,
            'discount': 20
        },
        {
            'name': 'Crystal Brooch - Silver',
            'description': 'Elegant silver brooch with crystal accents. Adds sparkle to any hijab.',
            'price': 18.99,
            'category': 'accessory',
            'stock': 150,
            'image_url': '/images/brooch.jpg',
            'featured': False,
            'discount': 0
        },
        {
            'name': 'Nida Abaya - Black',
            'description': 'Classic black abaya made from premium Nida fabric. Comfortable and elegant.',
            'price': 89.99,
            'category': 'abaya',
            'stock': 20,
            'image_url': '/images/abaya-black.jpg',
            'featured': True,
            'discount': 5
        },
        {
            'name': 'Sports Hijab - Gray',
            'description': 'Moisture-wicking sports hijab for active women. Stay comfortable during workouts.',
            'price': 22.99,
            'category': 'hijab',
            'stock': 45,
            'image_url': '/images/sports-gray.jpg',
            'featured': False,
            'discount': 0
        }
    ]
    
    for product_data in sample_products:
        product = Product(**product_data)
        db.session.add(product)
    
    db.session.commit()
    print("Sample products added successfully!")