import re
import db

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    abort
)

from mysql.connector import Error


app = Flask(__name__)

# Clave para utilizar los mensajes flash
# Solo para esta practica local
app.secret_key = "academico_practica_2"


# ==========================================
# VALIDACIONES
# ==========================================

def validar_carrera(datos):

    if not datos["nombre"]:
        return "El nombre de la carrera es obligatorio"

    if len(datos["nombre"]) > 100:
        return "El nombre no puede superar 100 caracteres"

    if len(datos["descripcion"]) > 255:
        return "La descripcion no puede superar 255 caracteres"

    return None


def validar_estudiante(datos):

    if not datos["nombre"]:
        return "El nombre es obligatorio"

    if not datos["apellido"]:
        return "El apellido es obligatorio"

    if not datos["correo"]:
        return "El correo es obligatorio"

    if len(datos["nombre"]) > 80:
        return "El nombre no puede superar 80 caracteres"

    if len(datos["apellido"]) > 80:
        return "El apellido no puede superar 80 caracteres"

    if len(datos["correo"]) > 120:
        return "El correo no puede superar 120 caracteres"

    # Validar formato del correo
    patron = r"[A-Za-z0-9_%+-]+(?:\.[A-Za-z0-9_%+-]+)*@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+"

    if not re.fullmatch(patron, datos["correo"]):
        return "El formato del correo no es valido"

    # Validar que el ID de carrera sea un entero
    try:
        carrera_id = int(datos["carrera_id"])

        if carrera_id <= 0 or carrera_id > 2147483647:
            return "Seleccione una carrera valida"

    except (ValueError, TypeError):
        return "Debe seleccionar una carrera"

    # Verificar que la carrera exista en la BD
    if db.obtener_carrera(carrera_id) is None:
        return "La carrera seleccionada no existe"

    return None


# ==========================================
# RUTA PRINCIPAL
# ==========================================

@app.route("/")
def inicio():

    return redirect(url_for("listar_carreras"))


# ==========================================
# CARRERAS
# ==========================================

# Listar carreras
@app.route("/carreras", methods=["GET"])
def listar_carreras():

    carreras = db.obtener_carreras()

    return render_template(
        "carreras/lista.html",
        carreras=carreras
    )


# Crear carrera
@app.route("/carreras/nueva", methods=["GET", "POST"])
def crear_carrera():

    carrera = {
        "nombre": "",
        "descripcion": ""
    }

    return formulario_carrera(carrera)


# Editar carrera
@app.route("/carreras/<int:id>/editar", methods=["GET", "POST"])
def editar_carrera(id):

    carrera = db.obtener_carrera(id)

    if carrera is None:
        abort(404)

    return formulario_carrera(carrera, id)


# Funcion auxiliar para crear y editar carreras
def formulario_carrera(carrera, id=None):

    if request.method == "POST":

        carrera = {
            "nombre": request.form.get("nombre", "").strip(),
            "descripcion": request.form.get("descripcion", "").strip()
        }

        error = validar_carrera(carrera)

        if error:
            flash(error, "danger")

        else:

            try:

                if id is None:

                    db.insertar_carrera(
                        carrera["nombre"],
                        carrera["descripcion"]
                    )

                    flash("Carrera registrada correctamente", "success")

                else:

                    db.actualizar_carrera(
                        id,
                        carrera["nombre"],
                        carrera["descripcion"]
                    )

                    flash("Carrera modificada correctamente", "success")

                return redirect(url_for("listar_carreras"))

            except Error as error:

                if error.errno == 1062:
                    flash("El nombre de la carrera ya existe", "danger")

                else:
                    app.logger.exception("Error al guardar carrera")
                    flash("No se pudo guardar la carrera", "danger")

    return render_template(
        "carreras/form.html",
        carrera=carrera,
        id=id
    )


# Eliminar carrera
@app.route("/carreras/<int:id>/eliminar", methods=["POST"])
def eliminar_carrera(id):

    carrera = db.obtener_carrera(id)

    if carrera is None:
        abort(404)

    # Verificar si tiene estudiantes
    total = db.contar_estudiantes_carrera(id)

    if total > 0:

        flash(
            "No se puede eliminar la carrera porque tiene estudiantes registrados",
            "warning"
        )

        return redirect(url_for("listar_carreras"))

    try:

        filas = db.borrar_carrera(id)

        if filas == 0:
            abort(404)

        flash("Carrera eliminada correctamente", "success")

    except Error as error:

        if error.errno == 1451:

            flash(
                "No se puede eliminar una carrera con estudiantes",
                "warning"
            )

        else:
            app.logger.exception("Error al eliminar carrera")
            flash("Error al eliminar la carrera", "danger")

    return redirect(url_for("listar_carreras"))


# Detalle de una carrera
@app.route("/carreras/<int:id>", methods=["GET"])
def detalle_carrera(id):

    carrera = db.obtener_carrera(id)

    if carrera is None:
        abort(404)

    estudiantes = db.obtener_estudiantes_carrera(id)

    return render_template(
        "carreras/detalle.html",
        carrera=carrera,
        estudiantes=estudiantes
    )


# ==========================================
# ESTUDIANTES
# ==========================================

# Listar estudiantes, buscar, filtrar y paginar
@app.route("/estudiantes", methods=["GET"])
def listar_estudiantes():

    buscar = request.args.get("buscar", "").strip()

    carrera_id = request.args.get(
        "carrera_id", default=0, type=int
    )

    pagina = request.args.get(
        "pagina", default=1, type=int
    )

    if carrera_id < 0 or carrera_id > 2147483647:
        carrera_id = 0

    if pagina < 1:
        pagina = 1

    # Cantidad de estudiantes por pagina
    limite = 5

    # Contar estudiantes segun la busqueda
    total = db.contar_estudiantes(buscar, carrera_id)

    # Calcular el numero total de paginas
    total_paginas = max(
        1,
        (total + limite - 1) // limite
    )

    if pagina > total_paginas:
        pagina = total_paginas

    desplazamiento = (pagina - 1) * limite

    estudiantes = db.obtener_estudiantes(
        buscar,
        carrera_id,
        limite,
        desplazamiento
    )

    carreras = db.obtener_carreras()

    return render_template(
        "estudiantes/lista.html",
        estudiantes=estudiantes,
        carreras=carreras,
        buscar=buscar,
        carrera_id=carrera_id,
        pagina=pagina,
        total_paginas=total_paginas,
        total=total
    )


# Crear estudiante
@app.route("/estudiantes/nuevo", methods=["GET", "POST"])
def crear_estudiante():

    estudiante = {
        "nombre": "",
        "apellido": "",
        "correo": "",
        "carrera_id": ""
    }

    return formulario_estudiante(estudiante)


# Editar estudiante
@app.route("/estudiantes/<int:id>/editar",
           methods=["GET", "POST"])
def editar_estudiante(id):

    estudiante = db.obtener_estudiante(id)

    if estudiante is None:
        abort(404)

    return formulario_estudiante(estudiante, id)


# Funcion auxiliar para crear y editar estudiantes
def formulario_estudiante(estudiante, id=None):

    if request.method == "POST":

        estudiante = {
            "nombre": request.form.get("nombre", "").strip(),
            "apellido": request.form.get("apellido", "").strip(),
            "correo": request.form.get("correo", "").strip(),
            "carrera_id": request.form.get("carrera_id", "").strip()
        }

        try:

            error = validar_estudiante(estudiante)

            if error:
                flash(error, "danger")

            else:

                carrera_id = int(estudiante["carrera_id"])

                if id is None:

                    db.insertar_estudiante(
                        estudiante["nombre"],
                        estudiante["apellido"],
                        estudiante["correo"],
                        carrera_id
                    )

                    flash(
                        "Estudiante registrado correctamente",
                        "success"
                    )

                else:

                    db.actualizar_estudiante(
                        id,
                        estudiante["nombre"],
                        estudiante["apellido"],
                        estudiante["correo"],
                        carrera_id
                    )

                    flash(
                        "Estudiante modificado correctamente",
                        "success"
                    )

                return redirect(url_for("listar_estudiantes"))

        except Error as error:

            if error.errno == 1062:
                flash("El correo ya se encuentra registrado", "danger")

            elif error.errno == 1452:
                flash("La carrera seleccionada no existe", "danger")

            else:
                app.logger.exception("Error al guardar estudiante")
                flash("No se pudo guardar el estudiante", "danger")

    carreras = db.obtener_carreras()

    ids_validos = [str(carrera["id"]) for carrera in carreras]

    return render_template(
        "estudiantes/form.html",
        estudiante=estudiante,
        carreras=carreras,
        ids_validos=ids_validos,
        id=id
    )


# Eliminar estudiante
@app.route("/estudiantes/<int:id>/eliminar",
           methods=["POST"])
def eliminar_estudiante(id):

    estudiante = db.obtener_estudiante(id)

    if estudiante is None:
        abort(404)

    try:

        filas = db.borrar_estudiante(id)

        if filas == 0:
            abort(404)

        flash("Estudiante eliminado correctamente", "success")

    except Error:
        app.logger.exception("Error al eliminar estudiante")
        flash("Error al eliminar el estudiante", "danger")

    return redirect(url_for("listar_estudiantes"))


# ==========================================
# MANEJO DE ERRORES
# ==========================================

@app.errorhandler(404)
def pagina_no_encontrada(error):

    return render_template("404.html"), 404


@app.errorhandler(Error)
def error_base_datos(error):

    app.logger.error("Error de base de datos: %s", error)

    return (
        "No se pudo acceder a la base de datos. "
        "Verifique que MySQL este funcionando en XAMPP.",
        503
    )


# ==========================================
# EJECUTAR FLASK
# ==========================================

if __name__ == "__main__":
    app.run(debug=True)