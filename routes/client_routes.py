import sqlite3
from flask import Blueprint, request, jsonify
from models.database import get_db

client_bp = Blueprint('client_routes', __name__)

@client_bp.route('/clients', methods=['GET'])
def get_all_clients():
    db = get_db()
    # Busca solo clientes reales (no entidades de Vendedor/Supervisor)
    clientes = db.execute("SELECT c.id, c.nombre, c.email, c.dni FROM Cliente c JOIN Usuarios u ON c.id = u.id_entidad WHERE u.perfil = 'Cliente'").fetchall()
    db.close()
    return jsonify([dict(row) for row in clientes]), 200
    
# --- NUEVA RUTA: Para la gestión de Vendedores del Supervisor ---
@client_bp.route('/vendedores', methods=['GET'])
def get_all_vendedores():
    db = get_db()
    # Busca solo entidades de Vendedor
    vendedores = db.execute("SELECT c.id, c.nombre, c.email, c.dni, u.usuario FROM Cliente c JOIN Usuarios u ON c.id = u.id_entidad WHERE u.perfil = 'Vendedor'").fetchall()
    db.close()
    return jsonify([dict(row) for row in vendedores]), 200

@client_bp.route('/client/<int:client_id>', methods=['GET'])
def get_client(client_id):
    db = get_db()
    cliente = db.execute('SELECT id, nombre, email, dni FROM Cliente WHERE id = ?', (client_id,)).fetchone()
    db.close()
    if cliente: return jsonify(dict(cliente)), 200
    return jsonify({"error": "Cliente no encontrado"}), 404
    
@client_bp.route('/client', methods=['POST'])
def create_client():
    # Esta ruta es usada por Vendedor/Supervisor para crear un cliente SIN login
    data = request.get_json()
    if not data or 'nombre' not in data or 'email' not in data or 'dni' not in data:
        return jsonify({"error": "Faltan datos (nombre, email, dni)"}), 400
    db = get_db(); cursor = db.cursor()
    try:
        cursor.execute('INSERT INTO Cliente (nombre, email, dni) VALUES (?, ?, ?)', (data['nombre'], data['email'], data['dni']))
        db.commit()
        new_client_id = cursor.lastrowid
        db.close()
        return jsonify({"message": "Cliente creado", "id": new_client_id}), 201
    except sqlite3.IntegrityError:
        db.close()
        return jsonify({"error": "El DNI ingresado ya existe"}), 409

@client_bp.route('/client/<int:client_id>', methods=['PUT'])
def update_client(client_id):
    data = request.get_json()
    if not data or 'nombre' not in data or 'email' not in data or 'dni' not in data:
        return jsonify({"error": "Faltan datos (nombre, email, dni)"}), 400
    db = get_db(); cursor = db.cursor()
    try:
        cursor.execute('UPDATE Cliente SET nombre = ?, email = ?, dni = ? WHERE id = ?', (data['nombre'], data['email'], data['dni'], client_id))
        db.commit(); db.close()
        return jsonify({"message": "Cliente actualizado"}), 200
    except sqlite3.IntegrityError:
        db.close()
        return jsonify({"error": "El DNI ingresado ya existe para otro cliente"}), 409
        
# --- NUEVA RUTA: Para eliminar Vendedor (y su entidad Cliente) ---
@client_bp.route('/vendedor/<int:id_entidad>', methods=['DELETE'])
def delete_vendedor(id_entidad):
    db = get_db(); cursor = db.cursor()
    try:
        # 1. Eliminar de Usuarios
        cursor.execute("DELETE FROM Usuarios WHERE id_entidad = ? AND perfil = 'Vendedor'", (id_entidad,))
        # 2. Eliminar de Cliente (la entidad)
        cursor.execute("DELETE FROM Cliente WHERE id = ?", (id_entidad,))
        db.commit(); db.close()
        return jsonify({"message": "Vendedor eliminado con éxito"}), 200
    except Exception as e:
        db.rollback(); db.close()
        return jsonify({"error": str(e)}), 500