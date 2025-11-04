from flask import Blueprint, request, jsonify
from models.database import get_db

product_bp = Blueprint('product_routes', __name__)

@product_bp.route('/product', methods=['POST'])
def create_product():
    data = request.get_json()
    if not data or 'nombre' not in data or 'stock' not in data or 'precio' not in data:
        return jsonify({"error": "Faltan datos del producto"}), 400
    db = get_db()
    cursor = db.cursor()
    cursor.execute("INSERT INTO Articulo (nombre, stock, precio) VALUES (?, ?, ?)", (data['nombre'], data['stock'], data['precio']))
    db.commit()
    db.close()
    return jsonify({"message": "Producto creado con éxito"}), 201

@product_bp.route('/product/<int:product_id>', methods=['PUT'])
def update_product(product_id):
    data = request.get_json()
    if not data or 'nombre' not in data or 'stock' not in data or 'precio' not in data:
        return jsonify({"error": "Faltan datos del producto"}), 400
    db = get_db()
    cursor = db.cursor()
    cursor.execute("UPDATE Articulo SET nombre = ?, stock = ?, precio = ? WHERE id = ?", (data['nombre'], data['stock'], data['precio'], product_id))
    db.commit()
    db.close()
    return jsonify({"message": "Producto actualizado con éxito"}), 200

@product_bp.route('/product/<int:product_id>', methods=['DELETE'])
def delete_product(product_id):
    db = get_db()
    cursor = db.cursor()
    cursor.execute("DELETE FROM Articulo WHERE id = ?", (product_id,))
    db.commit()
    db.close()
    return jsonify({"message": "Producto eliminado con éxito"}), 200

@product_bp.route('/catalog', methods=['GET'])
def get_catalog():
    db = get_db()
    articulos = db.execute("SELECT id, nombre, stock, precio FROM Articulo").fetchall()
    db.close()
    return jsonify([dict(row) for row in articulos]), 200

@product_bp.route('/stock/<int:articulo_id>', methods=['GET'])
def get_stock(articulo_id):
    db = get_db()
    articulo = db.execute('SELECT stock FROM Articulo WHERE id = ?', (articulo_id,)).fetchone()
    db.close()
    if articulo: return jsonify(dict(articulo)), 200
    return jsonify({"error": "Artículo no encontrado"}), 404