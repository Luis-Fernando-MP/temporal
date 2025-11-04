import sqlite3

DATABASE = 'tienda_vps.db'

def get_db():
    """Función para conectar a la base de datos SQLite."""
    conn = sqlite3.connect(DATABASE, check_same_thread=False)
    conn.row_factory = sqlite3.Row 
    return conn

def init_db():
    """Inicializa la base de datos con todas las tablas y datos de ejemplo."""
    print("Inicializando la base de datos del servidor...")
    db = get_db()
    cursor = db.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS Articulo (
            id INTEGER PRIMARY KEY,
            nombre TEXT NOT NULL,
            stock INTEGER NOT NULL,
            precio REAL NOT NULL 
        );
    ''')
    
    # --- MODIFICACIÓN: Añadida columna id_vendedor ---
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS Pedido (
            id INTEGER PRIMARY KEY,
            id_cliente INTEGER NOT NULL,
            id_vendedor INTEGER NOT NULL, 
            fecha TEXT NOT NULL,
            total REAL NOT NULL,
            status TEXT NOT NULL DEFAULT 'COMPLETADO',
            FOREIGN KEY(id_cliente) REFERENCES Cliente(id),
            FOREIGN KEY(id_vendedor) REFERENCES Usuarios(id)
        );
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS Dped_Servidor (
            id INTEGER PRIMARY KEY,
            id_pedido INTEGER NOT NULL,
            id_articulo INTEGER NOT NULL,
            cantidad INTEGER NOT NULL,
            precio_unitario REAL NOT NULL,
            FOREIGN KEY(id_pedido) REFERENCES Pedido(id),
            FOREIGN KEY(id_articulo) REFERENCES Articulo(id)
        );
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS Cliente (
            id INTEGER PRIMARY KEY,
            nombre TEXT NOT NULL,
            email TEXT NOT NULL,
            dni TEXT UNIQUE NOT NULL
        );
    ''')
    
    # --- MODIFICACIÓN: id_entidad enlaza a Cliente (para el nombre) ---
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS Usuarios (
            id INTEGER PRIMARY KEY,
            usuario TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            perfil TEXT NOT NULL,
            id_entidad INTEGER
        );
    ''')

    try:
        # --- Datos de Ejemplo Actualizados ---
        if cursor.execute("SELECT COUNT(id) FROM Articulo").fetchone()[0] == 0:
            print("Insertando inventario de ejemplo con precios...")
            cursor.execute("INSERT INTO Articulo (nombre, stock, precio) VALUES (?, ?, ?)", ('iPhone 15 Pro', 20, 1200.50))
            cursor.execute("INSERT INTO Articulo (nombre, stock, precio) VALUES (?, ?, ?)", ('Samsung Galaxy S24', 30, 950.00))
            cursor.execute("INSERT INTO Articulo (nombre, stock, precio) VALUES (?, ?, ?)", ('Xiaomi 14', 15, 500.75))
        
        if cursor.execute("SELECT COUNT(id) FROM Cliente").fetchone()[0] == 0:
            print("Insertando clientes/entidades de ejemplo...")
            cursor.execute("INSERT INTO Cliente (nombre, email, dni) VALUES (?, ?, ?)", ('Luciano Cliente', 'luciano@email.com', '12345678')) # id 1
            cursor.execute("INSERT INTO Cliente (nombre, email, dni) VALUES (?, ?, ?)", ('Maria Cliente', 'maria@email.com', '87654321'))   # id 2
            cursor.execute("INSERT INTO Cliente (nombre, email, dni) VALUES (?, ?, ?)", ('Vendedor Willian', 'willian@tienda.com', '11111111')) # id 3
            cursor.execute("INSERT INTO Cliente (nombre, email, dni) VALUES (?, ?, ?)", ('Super Admin', 'admin@tienda.com', '00000000')) # id 4

        if cursor.execute("SELECT COUNT(id) FROM Usuarios").fetchone()[0] == 0:
            print("Insertando usuarios de ejemplo...")
            # Cliente 1 (usuario es su DNI, id_entidad es 1)
            cursor.execute("INSERT INTO Usuarios (usuario, password, perfil, id_entidad) VALUES (?, ?, ?, ?)", ('12345678', '123', 'Cliente', 1))
            # Vendedor 1 (usuario es su DNI, id_entidad es 3)
            cursor.execute("INSERT INTO Usuarios (usuario, password, perfil, id_entidad) VALUES (?, ?, ?, ?)", ('11111111', '123', 'Vendedor', 3))
            # Supervisor 1 (usuario 'super1', id_entidad es 4)
            cursor.execute("INSERT INTO Usuarios (usuario, password, perfil, id_entidad) VALUES (?, ?, ?, ?)", ('super1', '123', 'Supervisor', 4))
        
        db.commit()
    except Exception as e:
        print(f"Error al insertar datos de ejemplo: {e}")
        db.rollback()
    finally:
        db.close()
        print("Base de datos del servidor lista.")