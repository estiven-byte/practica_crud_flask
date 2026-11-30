import mysql.connector


# CONEXION A LA BASE DE DATOS

def conectar():
    conexion = mysql.connector.connect(
        host="localhost",
        user="root",
        password="",
        database="academico",
        port=3306
    )

    return conexion


# Funcion general para ejecutar consultas SQL
def ejecutar(sql, parametros=(), tipo="todos"):

    conexion = conectar()
    cursor = None

    try:
        cursor = conexion.cursor(dictionary=True)

        cursor.execute(sql, parametros)

        if tipo == "todos":
            resultado = cursor.fetchall()

        elif tipo == "uno":
            resultado = cursor.fetchone()

        else:
            resultado = cursor.rowcount

        conexion.commit()

        return resultado

    except Exception:
        conexion.rollback()
        raise

    finally:
        try:
            if cursor is not None:
                cursor.close()
        finally:
            conexion.close()


# Comprobar la conexion
def probar_conexion():
    sql = "SELECT DATABASE() AS base_datos"
    return ejecutar(sql, tipo="uno")


# CRUD DE CARRERAS

# Listar carreras con cantidad de estudiantes
def obtener_carreras():

    sql = """
        SELECT c.id, c.nombre, c.descripcion,
               COUNT(e.id) AS total_estudiantes
        FROM carreras c
        LEFT JOIN estudiantes e
            ON c.id = e.carrera_id
        GROUP BY c.id, c.nombre, c.descripcion
        ORDER BY c.id
    """

    return ejecutar(sql)


# Obtener una carrera por ID
def obtener_carrera(id):

    sql = "SELECT * FROM carreras WHERE id = %s"

    return ejecutar(sql, (id,), tipo="uno")


# Registrar una carrera
def insertar_carrera(nombre, descripcion):

    sql = """
        INSERT INTO carreras (nombre, descripcion)
        VALUES (%s, %s)
    """

    return ejecutar(
        sql,
        (nombre, descripcion),
        tipo="cambio"
    )


# Modificar una carrera
def actualizar_carrera(id, nombre, descripcion):

    sql = """
        UPDATE carreras
        SET nombre = %s, descripcion = %s
        WHERE id = %s
    """

    return ejecutar(
        sql,
        (nombre, descripcion, id),
        tipo="cambio"
    )


# Contar estudiantes de una carrera
def contar_estudiantes_carrera(id):

    sql = """
        SELECT COUNT(*) AS total
        FROM estudiantes
        WHERE carrera_id = %s
    """

    resultado = ejecutar(sql, (id,), tipo="uno")

    return resultado["total"]


# Eliminar una carrera
def borrar_carrera(id):

    sql = "DELETE FROM carreras WHERE id = %s"

    return ejecutar(sql, (id,), tipo="cambio")


# Obtener estudiantes de una carrera
def obtener_estudiantes_carrera(id):

    sql = """
        SELECT id, nombre, apellido, correo
        FROM estudiantes
        WHERE carrera_id = %s
        ORDER BY apellido, nombre, id
    """

    return ejecutar(sql, (id,))

# CRUD DE ESTUDIANTES

# Obtener un estudiante por ID
def obtener_estudiante(id):

    sql = "SELECT * FROM estudiantes WHERE id = %s"

    return ejecutar(sql, (id,), tipo="uno")


# Registrar un estudiante
def insertar_estudiante(nombre, apellido, correo, carrera_id):

    sql = """
        INSERT INTO estudiantes
        (nombre, apellido, correo, carrera_id)
        VALUES (%s, %s, %s, %s)
    """

    return ejecutar(
        sql,
        (nombre, apellido, correo, carrera_id),
        tipo="cambio"
    )


# Modificar un estudiante
def actualizar_estudiante(id, nombre, apellido,
                          correo, carrera_id):

    sql = """
        UPDATE estudiantes
        SET nombre = %s,
            apellido = %s,
            correo = %s,
            carrera_id = %s
        WHERE id = %s
    """

    return ejecutar(
        sql,
        (nombre, apellido, correo, carrera_id, id),
        tipo="cambio"
    )


# Eliminar un estudiante
def borrar_estudiante(id):

    sql = "DELETE FROM estudiantes WHERE id = %s"

    return ejecutar(sql, (id,), tipo="cambio")


# BUSCADOR, FILTRO Y PAGINACION

# Construir condiciones de busqueda
def condiciones_busqueda(buscar, carrera_id):

    sql = " WHERE 1 = 1"
    parametros = []

    if buscar:
        sql += """
            AND (e.apellido LIKE %s OR e.correo LIKE %s)
        """

        texto = "%" + buscar + "%"

        parametros.extend([texto, texto])

    if carrera_id > 0:
        sql += " AND e.carrera_id = %s"
        parametros.append(carrera_id)

    return sql, parametros


# Contar estudiantes que cumplen los filtros
def contar_estudiantes(buscar="", carrera_id=0):

    sql = """
        SELECT COUNT(*) AS total
        FROM estudiantes e
    """

    condiciones, parametros = condiciones_busqueda(
        buscar, carrera_id
    )

    sql += condiciones

    resultado = ejecutar(
        sql,
        tuple(parametros),
        tipo="uno"
    )

    return resultado["total"]


# Listar estudiantes con filtros y paginacion
def obtener_estudiantes(buscar="", carrera_id=0,
                        limite=5, desplazamiento=0):

    sql = """
        SELECT e.id, e.nombre, e.apellido,
               e.correo, e.carrera_id,
               c.nombre AS carrera
        FROM estudiantes e
        INNER JOIN carreras c
            ON e.carrera_id = c.id
    """

    condiciones, parametros = condiciones_busqueda(
        buscar, carrera_id
    )

    sql += condiciones

    sql += """
        ORDER BY e.id
        LIMIT %s OFFSET %s
    """

    parametros.extend([limite, desplazamiento])

    return ejecutar(sql, tuple(parametros))