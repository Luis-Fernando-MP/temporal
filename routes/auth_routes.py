from flask import Blueprint, request, jsonify
from models.database import get_db
import sqlite3

auth_bp = Blueprint('auth_routes', __name__)

@auth_bp.route('/login', methods=['POST'])
def login():
    """
    MODIFICADO: Autentica y devuelve el nombre de la persona para el saludo.
    """
    data = request.get_json()
    if not data or 'usuario' not in data or 'password' not in data or 'perfil' not in data:
        return jsonify({"error": "Faltan datos de login"}), 400
    
    db = get_db()
    
    # 1. Buscar el usuario
    user = db.execute(
        'SELECT id, perfil, id_entidad FROM Usuarios WHERE usuario = ? AND password = ? AND perfil = ?',
        (data['usuario'], data['password'], data['perfil'])
    ).fetchone()
    
    if user:
        nombre = "Usuario" # Nombre por defecto
        id_entidad = user['id_entidad'] if user['id_entidad'] is not None else 0
        
        # 2. Si tiene id_entidad, buscar el nombre real en la tabla Cliente
        if user['id_entidad'] is not None:
            cliente_data = db.execute('SELECT nombre FROM Cliente WHERE id = ?', (user['id_entidad'],)).fetchone()
            if cliente_data:
                nombre = cliente_data['nombre']
                
        db.close()
        # --- NUEVA RESPUESTA: Devuelve el nombre real y los IDs---
        return jsonify({
            "message": "Login exitoso", 
            "perfil": user['perfil'], 
            "nombre_completo": nombre, 
            "user_id": user['id'], # ID del Usuario (para Vendedor/Supervisor)
            "cliente_id": id_entidad # ID del Cliente (para Cliente)
        }), 200
    else:
        db.close()
        return jsonify({"error": "Credenciales incorrectas para el perfil seleccionado"}), 401

# --- NUEVA RUTA: Auto-registro de Clientes ---
@auth_bp.route('/register/cliente', methods=['POST'])
def register_client():
    data = request.get_json()
    if not data or 'nombre' not in data or 'email' not in data or 'dni' not in data or 'password' not in data:
        return jsonify({"error": "Faltan datos para el registro"}), 400

    db = get_db()
    cursor = db.cursor()
    try:
        # 1. Crear el cliente en la tabla Cliente
        cursor.execute("INSERT INTO Cliente (nombre, email, dni) VALUES (?, ?, ?)", (data['nombre'], data['email'], data['dni']))
        id_cliente_generado = cursor.lastrowid
        
        # 2. Crear el usuario en la tabla Usuarios (DNI como usuario de login)
        cursor.execute("INSERT INTO Usuarios (usuario, password, perfil, id_entidad) VALUES (?, ?, ?, ?)", 
                       (data['dni'], data['password'], 'Cliente', id_cliente_generado))
        
        db.commit()
        db.close()
        return jsonify({"message": "Cliente registrado. Use su DNI para iniciar sesión."}), 201
    except sqlite3.IntegrityError:
        db.close()
        return jsonify({"error": "El DNI o Email ingresado ya existe."}), 409
    except Exception as e:
        db.rollback(); db.close()
        return jsonify({"error": str(e)}), 500

# --- NUEVA RUTA: Creación de Vendedores por Supervisor ---
@auth_bp.route('/register/vendedor', methods=['POST'])
def register_vendedor():
    data = request.get_json()
    # AHORA EL USUARIO DEL VENDEDOR ES SU DNI
    if not data or 'nombre' not in data or 'email' not in data or 'dni' not in data or 'password' not in data:
        return jsonify({"error": "Faltan datos del vendedor (nombre, email, dni, password)"}), 400

    db = get_db()
    cursor = db.cursor()
    try:
        # 1. Crear la Entidad (para guardar su nombre y dni)
        cursor.execute("INSERT INTO Cliente (nombre, email, dni) VALUES (?, ?, ?)", (data['nombre'], data['email'], data['dni']))
        id_vendedor_entidad = cursor.lastrowid
        
        # 2. Crear el usuario de login (USA DNI COMO USUARIO)
        cursor.execute("INSERT INTO Usuarios (usuario, password, perfil, id_entidad) VALUES (?, ?, ?, ?)", 
                       (data['dni'], data['password'], 'Vendedor', id_vendedor_entidad))
        
        db.commit()
        db.close()
        return jsonify({"message": "Vendedor creado con éxito. Puede iniciar sesión con su DNI."}), 201
    except sqlite3.IntegrityError:
        db.close()
        return jsonify({"error": "El DNI o Email ingresado ya existe."}), 409
    except Exception as e:
        db.rollback(); db.close()
        return jsonify({"error": str(e)}), 500