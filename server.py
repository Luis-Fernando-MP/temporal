from flask import Flask
from models.database import init_db
from routes.auth_routes import auth_bp
from routes.client_routes import client_bp
from routes.product_routes import product_bp
from routes.order_routes import order_bp

# Crear la aplicación Flask
app = Flask(__name__)

# Registrar todos los Blueprints (las rutas)
app.register_blueprint(auth_bp) # Rutas: /login, /register/cliente, /register/vendedor
app.register_blueprint(client_bp, url_prefix='/api') # Rutas: /api/clients, /api/client/1
app.register_blueprint(product_bp, url_prefix='/api') # Rutas: /api/product, /api/catalog
app.register_blueprint(order_bp, url_prefix='/api') # Rutas: /api/order, /api/sync

if __name__ == '__main__':
    # Inicializar la base de datos solo una vez al arrancar
    init_db()
    # Ejecutar la aplicación
    app.run(host='0.0.0.0', port=5000, debug=True)