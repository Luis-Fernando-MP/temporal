import sqlite3
from flask import Blueprint, request, jsonify
from models.database import get_db

order_bp = Blueprint('order_routes', __name__)

@order_bp.route('/order', methods=['POST'])
def create_order():
    data = request.get_json()
    if not data or 'cliente_dni' not in data or 'detalles' not in data or 'total' not in data or 'vendedor_id' not in data:
        return jsonify({"error": "Faltan datos (cliente_dni, detalles, total, vendedor_id)"}), 400
        
    db = get_db()
    cursor = db.cursor()
    try:
        cliente = cursor.execute("SELECT id FROM Cliente WHERE dni = ?", (data['cliente_dni'],)).fetchone()
        if not cliente:
            db.close()
            return jsonify({"error": f"Cliente con DNI {data['cliente_dni']} no encontrado"}), 404
        id_cliente_encontrado = cliente['id']

        cursor.execute(
            'INSERT INTO Pedido (id_cliente, id_vendedor, fecha, total, status) VALUES (?, ?, ?, ?, ?)',
            (id_cliente_encontrado, data['vendedor_id'], data['fecha'], data['total'], 'COMPLETADO')
            # O usa 'NUEVO' / 'PENDIENTE' si tu proceso es más largo. 'COMPLETADO' es típico para ventas directas.
        )
        id_pedido_generado = cursor.lastrowid

        for detalle in data['detalles']:
            stock_actual = cursor.execute('SELECT stock, precio FROM Articulo WHERE id = ?', (detalle['id_articulo'],)).fetchone()
            if not stock_actual or stock_actual['stock'] < detalle['cantidad']:
                db.rollback(); db.close()
                return jsonify({"error": f"Stock insuficiente para artículo ID {detalle['id_articulo']}"}), 400
            
            nuevo_stock = stock_actual['stock'] - detalle['cantidad']
            cursor.execute('UPDATE Articulo SET stock = ? WHERE id = ?', (nuevo_stock, detalle['id_articulo']))
            
            cursor.execute(
                'INSERT INTO Dped_Servidor (id_pedido, id_articulo, cantidad, precio_unitario) VALUES (?, ?, ?, ?)',
                (id_pedido_generado, detalle['id_articulo'], detalle['cantidad'], stock_actual['precio'])
            )
            
        db.commit()
        db.close()
        return jsonify({"message": "Pedido creado", "id_pedido": id_pedido_generado}), 201
    except Exception as e:
        db.rollback(); db.close()
        return jsonify({"error": str(e)}), 500

@order_bp.route('/order/<int:order_id>', methods=['DELETE'])
def cancel_order(order_id):
    db = get_db()
    cursor = db.cursor()
    
    # --- CAMBIO CRÍTICO: Permitir anular si NO es 'ANULADO' ---
    pedido = cursor.execute("SELECT * FROM Pedido WHERE id = ? AND status != 'ANULADO'", (order_id,)).fetchone()
    
    if not pedido: 
        db.close()
        # Mensaje más claro para el cliente Java:
        return jsonify({"error": "Pedido no encontrado o ya está ANULADO."}), 404
    
    detalles = cursor.execute("SELECT id_articulo, cantidad FROM Dped_Servidor WHERE id_pedido = ?", (order_id,)).fetchall()
    
    # 1. Devolver el stock
    for detalle in detalles:
        cursor.execute("UPDATE Articulo SET stock = stock + ? WHERE id = ?", (detalle['cantidad'], detalle['id_articulo']))
    
    # 2. Marcar el pedido como ANULADO
    cursor.execute("UPDATE Pedido SET status = 'ANULADO' WHERE id = ?", (order_id,))
    
    db.commit()
    db.close()
    return jsonify({"message": f"Pedido {order_id} anulado y stock devuelto."}), 200

# --- NUEVA RUTA: /mis_pedidos (Para Clientes) ---
@order_bp.route('/mis_pedidos', methods=['GET'])
def get_mis_pedidos():
    cliente_id = request.args.get('cliente_id')
    if not cliente_id:
        return jsonify({"error": "Falta el ID del cliente"}), 400
    
    db = get_db()
    pedidos = db.execute("SELECT id, fecha, total, status FROM Pedido WHERE id_cliente = ?", (cliente_id,)).fetchall()
    db.close()
    return jsonify([dict(row) for row in pedidos]), 200

# --- NUEVA RUTA: /mis_ventas (Para Vendedores) ---
@order_bp.route('/mis_ventas', methods=['GET'])
def get_mis_ventas():
    vendedor_id = request.args.get('vendedor_id')
    if not vendedor_id:
        return jsonify({"error": "Falta el ID del vendedor"}), 400
        
    db = get_db()
    query = """
    SELECT p.id, p.fecha, c.nombre as cliente_nombre, p.total 
    FROM Pedido p JOIN Cliente c ON p.id_cliente = c.id
    WHERE p.id_vendedor = ? AND p.status = 'COMPLETADO'
    """
    ventas = db.execute(query, (vendedor_id,)).fetchall()
    db.close()
    return jsonify([dict(row) for row in ventas]), 200

@order_bp.route('/order/details/<int:order_id>', methods=['GET'])
def get_order_details(order_id):
    db = get_db()
    query = "SELECT p.id as pedido_id, p.fecha, p.total, c.nombre as cliente_nombre, c.email as cliente_email, c.dni as cliente_dni, a.nombre as articulo_nombre, d.cantidad, d.precio_unitario FROM Pedido p JOIN Cliente c ON p.id_cliente = c.id JOIN Dped_Servidor d ON p.id = d.id_pedido JOIN Articulo a ON d.id_articulo = a.id WHERE p.id = ?"
    detalles = db.execute(query, (order_id,)).fetchall()
    db.close()
    if not detalles: return jsonify({"error": "Detalles no encontrados"}), 404
    return jsonify([dict(row) for row in detalles]), 200

@order_bp.route('/orders/completed', methods=['GET'])
def get_completed_orders():
    db = get_db()
    orders = db.execute("SELECT p.id, p.fecha, c.nombre as cliente_nombre, p.total FROM Pedido p JOIN Cliente c ON p.id_cliente = c.id WHERE p.status = 'COMPLETADO' ORDER BY p.id DESC").fetchall()
    db.close()
    return jsonify([dict(row) for row in orders]), 200

@order_bp.route('/sales_report', methods=['GET'])
def get_sales_report():
    # Esta es la vista del SUPERVISOR (ve todo)
    db = get_db()
    report_data = db.execute("SELECT p.id, p.fecha, c.nombre as cliente_nombre, p.total, p.status FROM Pedido p JOIN Cliente c ON p.id_cliente = c.id").fetchall()
    db.close()
    return jsonify([dict(row) for row in report_data]), 200

@order_bp.route('/sync', methods=['POST'])
def sync_orders():
    pedidos_locales = request.get_json()
    pedidos_procesados_ids = []
    errores = []
    db = get_db()
    cursor = db.cursor()
    for pedido in pedidos_locales:
        try:
            id_cliente_sync = pedido['id_cliente']
            id_articulo = pedido['id_articulo']
            cantidad = pedido['cantidad']
            total_sync = pedido.get('total', 0.0)
            id_vendedor_sync = 0 # Pedido offline no tiene vendedor asignado

            stock_actual = cursor.execute('SELECT stock, precio FROM Articulo WHERE id = ?', (id_articulo,)).fetchone()
            if not stock_actual or stock_actual['stock'] < cantidad:
                errores.append({"id_local": pedido['id_local'], "error": "Stock insuficiente"})
                continue
                
            nuevo_stock = stock_actual['stock'] - cantidad
            cursor.execute('UPDATE Articulo SET stock = ? WHERE id = ?', (nuevo_stock, id_articulo))
            
            cursor.execute('INSERT INTO Pedido (id_cliente, id_vendedor, fecha, total) VALUES (?, ?, ?, ?)',(id_cliente_sync, id_vendedor_sync, pedido['fecha'], total_sync))
            id_pedido_generado = cursor.lastrowid
            
            precio_unit = stock_actual['precio']
            cursor.execute('INSERT INTO Dped_Servidor (id_pedido, id_articulo, cantidad, precio_unitario) VALUES (?, ?, ?, ?)', (id_pedido_generado, id_articulo, cantidad, precio_unit))
            
            pedidos_procesados_ids.append(pedido['id_local'])
        except Exception as e:
            errores.append({"id_local": pedido['id_local'], "error": str(e)})
    db.commit()
    db.close()
    return jsonify({"sincronizados_ids": pedidos_procesados_ids, "errores": errores}), 200

@order_bp.route('/status', methods=['GET'])
def get_status(): 
    return jsonify({"status": "online"}), 200