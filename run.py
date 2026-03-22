import sys
import os

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

print("Current directory:", os.getcwd())
print("Files in directory:", os.listdir('.'))

# Try to import modules
try:
    import app
    print("✓ app.py imported")
except ImportError as e:
    print(f"✗ Failed to import app: {e}")

try:
    import products
    print("✓ products.py imported")
except ImportError as e:
    print(f"✗ Failed to import products: {e}")

# Now run the app
from app import create_app

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True, port=5000)