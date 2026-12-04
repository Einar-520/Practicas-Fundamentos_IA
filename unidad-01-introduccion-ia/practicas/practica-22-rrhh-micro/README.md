# RRHH Micro — Administración de recursos humanos para microempresas

Aplicación web básica (Flask + MongoDB Atlas) con empleados, asistencia y permisos/vacaciones.

## 1. MongoDB Atlas (una sola vez)
1. Crea cuenta en https://www.mongodb.com/atlas y un clúster gratuito (M0).
2. *Database Access* → crea un usuario con contraseña.
3. *Network Access* → agrega tu IP (o 0.0.0.0/0 solo para pruebas en clase).
4. *Connect → Drivers* → copia la cadena de conexión.

## 2. Visual Studio Code
```bash
python -m venv .venv
# Windows:  .venv\Scripts\activate      Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env     # en Windows: copy .env.example .env
# edita .env y pega tu cadena de conexión
python app.py
```
Abre http://127.0.0.1:5000

## 3. Ideas para mejorar (retos para los alumnos)
- Campos nuevos en empleados (RFC, NSS, turno, foto) → `datos_empleado()` y `empleado_form.html`.
- Reporte de asistencia por rango de fechas y exportar a CSV/Excel.
- Retardos: comparar la hora de entrada contra el horario del empleado.
- Saldo de vacaciones por empleado (días ganados − días tomados).
- Inicio de sesión (Flask-Login) con roles: dueño / empleado.
- Cálculo de nómina quincenal, con descuentos y bonos.
- Gráficas en el panel (Chart.js).
- Publicar en Render o PythonAnywhere.

## Estructura
- `db.py` conexión · `app.py` rutas y lógica · `templates/` vistas HTML · `static/style.css` estilos
