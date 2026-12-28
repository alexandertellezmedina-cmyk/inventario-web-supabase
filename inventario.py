import psycopg


DB_CONFIG = {
    "dbname": "inventario_tienda",
    "user": "postgres",
    "password": "31921327",
    "host": "localhost",
    "port": 5432,
}


def conectar():
    return psycopg.connect(**DB_CONFIG)


def inicializar_tabla():
    sql = """
        CREATE TABLE IF NOT EXISTS productos (
            id SERIAL PRIMARY KEY,
            nombre VARCHAR(120) NOT NULL,
            categoria VARCHAR(60) NOT NULL,
            precio NUMERIC(12, 2) NOT NULL CHECK (precio >= 0),
            stock INTEGER NOT NULL DEFAULT 0 CHECK (stock >= 0),
            stock_minimo INTEGER NOT NULL DEFAULT 5 CHECK (stock_minimo >= 0)
        );
    """
    with conectar() as conn:
        with conn.cursor() as cur:
            cur.execute(sql)
        conn.commit()


def crear_producto(nombre: str, categoria: str, precio: float, stock: int, stock_minimo: int = 5):
    if not nombre.strip() or not categoria.strip():
        raise ValueError("El nombre y la categoría no pueden estar vacíos.")
    if precio < 0 or stock < 0 or stock_minimo < 0:
        raise ValueError("El precio, el stock y el stock mínimo no pueden ser negativos.")

    sql = """
        INSERT INTO productos (nombre, categoria, precio, stock, stock_minimo)
        VALUES (%s, %s, %s, %s, %s)
        RETURNING id;
    """
    with conectar() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, (nombre.strip(), categoria.strip(), precio, stock, stock_minimo))
            nuevo_id = cur.fetchone()[0]
        conn.commit()
    return nuevo_id


def listar_productos():
    sql = """
        SELECT id, nombre, categoria, precio, stock, stock_minimo,
               (precio * stock) AS valor_total
        FROM productos
        ORDER BY id ASC;
    """
    with conectar() as conn:
        with conn.cursor() as cur:
            cur.execute(sql)
            return cur.fetchall()


def listar_bajo_stock():
    sql = """
        SELECT id, nombre, categoria, precio, stock, stock_minimo
        FROM productos
        WHERE stock <= stock_minimo
        ORDER BY stock ASC, id ASC;
    """
    with conectar() as conn:
        with conn.cursor() as cur:
            cur.execute(sql)
            return cur.fetchall()


def actualizar_producto(producto_id: int, precio: float, delta_stock: int = 0):
    if precio < 0:
        raise ValueError("El precio no puede ser negativo.")

    sql = """
        UPDATE productos
        SET precio = %s,
            stock = stock + %s
        WHERE id = %s AND (stock + %s) >= 0
        RETURNING id, nombre, precio, stock;
    """
    with conectar() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, (precio, delta_stock, producto_id, delta_stock))
            actualizado = cur.fetchone()
        conn.commit()
    return actualizado


def eliminar_producto(producto_id: int) -> bool:
    sql = "DELETE FROM productos WHERE id = %s;"
    with conectar() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, (producto_id,))
            eliminados = cur.rowcount
        conn.commit()
    return eliminados > 0


def mostrar_menu():
    print("\n=== INVENTARIO DE TIENDA (CRUD) ===")
    print("1. Crear producto")
    print("2. Listar productos")
    print("3. Ver productos con bajo stock")
    print("4. Actualizar precio / mover stock")
    print("5. Eliminar producto")
    print("0. Salir")


if __name__ == "__main__":
    try:
        inicializar_tabla()
    except psycopg.Error as err:
        print(f"No se pudo conectar a PostgreSQL: {err}")
        raise SystemExit(1)

    while True:
        mostrar_menu()
        opcion = input("Selecciona una opción: ").strip()

        try:
            if opcion == "1":
                nombre = input("Nombre del producto: ")
                categoria = input("Categoría: ")
                precio = float(input("Precio unitario: "))
                stock = int(input("Cantidad inicial (stock): "))
                minimo_texto = input("Stock mínimo [Enter para 5]: ").strip()
                stock_minimo = int(minimo_texto) if minimo_texto else 5

                nuevo_id = crear_producto(nombre, categoria, precio, stock, stock_minimo)
                print(f"Producto guardado con ID {nuevo_id}.")

            elif opcion == "2":
                filas = listar_productos()
                if not filas:
                    print("No hay productos registrados todavía.")
                else:
                    for f in filas:
                        print(
                            f"ID: {f[0]} | {f[1]} | Cat: {f[2]} | "
                            f"Precio: {f[3]} | Stock: {f[4]} | Total: {f[6]}"
                        )

            elif opcion == "3":
                filas = listar_bajo_stock()
                if not filas:
                    print("No hay productos con bajo stock.")
                else:
                    for f in filas:
                        print(f"ALERTA ID: {f[0]} | {f[1]} | Stock: {f[4]} (Mínimo: {f[5]})")

            elif opcion == "4":
                prod_id = int(input("ID del producto: "))
                precio = float(input("Nuevo precio: "))
                delta = int(input("Cambio de stock (ej. 5 suma, -2 resta, 0 igual): "))

                actualizado = actualizar_producto(prod_id, precio, delta)
                if actualizado:
                    print(
                        f"Actualizado -> ID: {actualizado[0]} | {actualizado[1]} | "
                        f"Precio: {actualizado[2]} | Stock: {actualizado[3]}"
                    )
                else:
                    print("No se actualizó: revisa el ID o que el stock no quede negativo.")

            elif opcion == "5":
                prod_id = int(input("ID del producto a eliminar: "))
                if eliminar_producto(prod_id):
                    print("Producto eliminado.")
                else:
                    print("No existe un producto con ese ID.")

            elif opcion == "0":
                print("Saliendo...")
                break
            else:
                print("Opción no válida.")

        except ValueError as err:
            print(f"Dato inválido: {err}")
        except psycopg.Error as err:
            print(f"Error de PostgreSQL: {err}")