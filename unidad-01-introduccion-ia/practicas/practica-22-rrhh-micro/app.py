"""Sistema básico de RRHH para microempresas.
Módulos: empleados, asistencia y permisos/vacaciones.
Ejecutar:  python app.py   ->  http://127.0.0.1:5000
"""
import os
import re
from datetime import datetime, date
from math import ceil

from bson import ObjectId
from bson.errors import InvalidId
from flask import Flask, render_template, request, redirect, url_for, flash, abort

try:
    from .db import get_db      # ejecución como módulo: python -m rrhh_micro.app
except ImportError:
    from db import get_db       # ejecución directa: python app.py

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "cambia-esta-clave")
db = get_db()

empleados = db["empleados"]
asistencias = db["asistencias"]
permisos = db["permisos"]


# ---------- utilidades ----------
def oid(valor):
    try:
        return ObjectId(valor)
    except (InvalidId, TypeError):
        abort(404)


def hoy():
    return date.today().isoformat()


def ahora():
    return datetime.now().strftime("%H:%M")


def datos_empleado(form):
    """Convierte el formulario en un documento de MongoDB.
    Si tu microempresa necesita más campos (RFC, NSS, turno...), agrégalos aquí."""
    try:
        salario = float(form.get("salario", 0) or 0)
    except ValueError:
        salario = 0.0
    return {
        "nombre": form.get("nombre", "").strip(),
        "puesto": form.get("puesto", "").strip(),
        "departamento": form.get("departamento", "").strip(),
        "correo": form.get("correo", "").strip(),
        "telefono": form.get("telefono", "").strip(),
        "salario_mensual": salario,
        "fecha_ingreso": form.get("fecha_ingreso") or hoy(),
    }


# ---------- paginación (para colecciones grandes, ej. 100,000 empleados) ----------
POR_PAGINA = 50
# _id desempata nombres repetidos: sin él, un empleado podría salir en dos páginas o en ninguna.
# Este orden coincide con los índices de crear_indices.py, así MongoDB no ordena en memoria.
ORDEN_NOMBRE = [("nombre", 1), ("_id", 1)]


def pagina_pedida():
    try:
        return max(1, int(request.args.get("pagina", 1)))
    except ValueError:
        return 1


def paginar(coleccion, filtro, orden=ORDEN_NOMBRE):
    """Trae solo los 50 documentos de la página pedida, no toda la colección."""
    total = coleccion.count_documents(filtro)
    paginas = max(1, ceil(total / POR_PAGINA))
    pagina = min(pagina_pedida(), paginas)
    docs = list(coleccion.find(filtro).sort(orden)
                .skip((pagina - 1) * POR_PAGINA).limit(POR_PAGINA))
    return docs, {"pagina": pagina, "paginas": paginas, "total": total}


def filtro_texto(q, campos):
    """Búsqueda sin distinguir mayúsculas. re.escape evita que '(' o '*' rompan la consulta."""
    patron = {"$regex": re.escape(q), "$options": "i"}
    return {"$or": [{campo: patron} for campo in campos]}


def regresar(endpoint):
    """Después de una acción, vuelve a la misma página y búsqueda de la lista."""
    return redirect(url_for(endpoint, pagina=request.args.get("pagina"),
                            q=request.args.get("q") or None))


# ---------- dashboard ----------
@app.route("/")
def index():
    activos = empleados.count_documents({"activo": True})
    presentes = asistencias.count_documents({"fecha": hoy()})
    pendientes = permisos.count_documents({"estado": "Pendiente"})
    nomina = list(empleados.aggregate([
        {"$match": {"activo": True}},
        {"$group": {"_id": None, "total": {"$sum": "$salario_mensual"}}},
    ]))
    total_nomina = nomina[0]["total"] if nomina else 0
    return render_template("index.html", activos=activos, presentes=presentes,
                           pendientes=pendientes, nomina=total_nomina)


# ---------- empleados ----------
@app.route("/empleados")
def lista_empleados():
    q = request.args.get("q", "").strip()
    filtro = filtro_texto(q, ["nombre", "puesto", "departamento"]) if q else {}
    lista, pag = paginar(empleados, filtro)
    return render_template("empleados.html", lista=lista, q=q, **pag)


@app.route("/empleados/nuevo", methods=["GET", "POST"])
def nuevo_empleado():
    if request.method == "POST":
        doc = datos_empleado(request.form)
        if not doc["nombre"]:
            flash("El nombre es obligatorio.", "error")
            return render_template("empleado_form.html", e=doc, titulo="Nuevo empleado")
        doc["activo"] = True
        empleados.insert_one(doc)
        flash("Empleado registrado.", "ok")
        return redirect(url_for("lista_empleados"))
    return render_template("empleado_form.html", e={"fecha_ingreso": hoy()}, titulo="Nuevo empleado")


@app.route("/empleados/<id>/editar", methods=["GET", "POST"])
def editar_empleado(id):
    e = empleados.find_one({"_id": oid(id)}) or abort(404)
    if request.method == "POST":
        empleados.update_one({"_id": e["_id"]}, {"$set": datos_empleado(request.form)})
        flash("Datos actualizados.", "ok")
        return redirect(url_for("lista_empleados"))
    return render_template("empleado_form.html", e=e, titulo="Editar empleado")


@app.route("/empleados/<id>/estado", methods=["POST"])
def cambiar_estado(id):
    e = empleados.find_one({"_id": oid(id)}) or abort(404)
    empleados.update_one({"_id": e["_id"]}, {"$set": {"activo": not e.get("activo", True)}})
    flash("Estado actualizado.", "ok")
    return regresar("lista_empleados")


@app.route("/empleados/<id>/eliminar", methods=["POST"])
def eliminar_empleado(id):
    empleados.delete_one({"_id": oid(id)})
    asistencias.delete_many({"empleado_id": oid(id)})
    permisos.delete_many({"empleado_id": oid(id)})
    flash("Empleado eliminado.", "ok")
    return regresar("lista_empleados")


# ---------- asistencia ----------
@app.route("/asistencia")
def lista_asistencia():
    q = request.args.get("q", "").strip()
    filtro = {"activo": True}
    if q:
        filtro.update(filtro_texto(q, ["nombre"]))
    activos, pag = paginar(empleados, filtro)
    # Solo la asistencia de hoy de los 50 empleados de esta página
    ids = [e["_id"] for e in activos]
    registros = {a["empleado_id"]: a
                 for a in asistencias.find({"fecha": hoy(), "empleado_id": {"$in": ids}})}
    filas = [{"e": e, "a": registros.get(e["_id"])} for e in activos]
    return render_template("asistencia.html", filas=filas, fecha=hoy(), q=q, **pag)


@app.route("/asistencia/<id>/entrada", methods=["POST"])
def marcar_entrada(id):
    eid = oid(id)
    if not asistencias.find_one({"empleado_id": eid, "fecha": hoy()}):
        asistencias.insert_one({"empleado_id": eid, "fecha": hoy(),
                                "entrada": ahora(), "salida": None})
    return regresar("lista_asistencia")


@app.route("/asistencia/<id>/salida", methods=["POST"])
def marcar_salida(id):
    asistencias.update_one({"empleado_id": oid(id), "fecha": hoy(), "salida": None},
                           {"$set": {"salida": ahora()}})
    return regresar("lista_asistencia")


# ---------- permisos y vacaciones ----------
@app.route("/permisos", methods=["GET", "POST"])
def lista_permisos():
    if request.method == "POST":
        inicio, fin = request.form.get("inicio"), request.form.get("fin")
        if not (inicio and fin) or fin < inicio:
            flash("Revisa las fechas del permiso.", "error")
        else:
            permisos.insert_one({
                "empleado_id": oid(request.form.get("empleado_id")),
                "tipo": request.form.get("tipo", "Permiso"),
                "inicio": inicio, "fin": fin,
                "motivo": request.form.get("motivo", "").strip(),
                "estado": "Pendiente",
            })
            flash("Solicitud registrada.", "ok")
        return redirect(url_for("lista_permisos"))
    solicitudes = list(permisos.find().sort("inicio", -1))
    # Nombres solo de los empleados que tienen solicitudes (no de los 100,000)
    ids = list({s["empleado_id"] for s in solicitudes})
    nombres = {e["_id"]: e["nombre"] for e in empleados.find({"_id": {"$in": ids}}, {"nombre": 1})}
    for s in solicitudes:
        s["nombre"] = nombres.get(s["empleado_id"], "(eliminado)")
    # La lista desplegable muestra máximo 50 activos; con "buscar" se filtra por nombre
    buscar = request.args.get("buscar", "").strip()
    filtro = {"activo": True}
    if buscar:
        filtro.update(filtro_texto(buscar, ["nombre"]))
    activos = list(empleados.find(filtro, {"nombre": 1}).sort(ORDEN_NOMBRE).limit(POR_PAGINA))
    return render_template("permisos.html", solicitudes=solicitudes, activos=activos,
                           buscar=buscar, limite=POR_PAGINA)


@app.route("/permisos/<id>/<estado>", methods=["POST"])
def resolver_permiso(id, estado):
    if estado not in ("Aprobado", "Rechazado"):
        abort(400)
    permisos.update_one({"_id": oid(id)}, {"$set": {"estado": estado}})
    return redirect(url_for("lista_permisos"))


if __name__ == "__main__":
    app.run(debug=True)
