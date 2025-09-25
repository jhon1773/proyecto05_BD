from flask import Flask, render_template, request, flash, redirect, url_for # importar render_template para usar templates
from config import Config                                # importar la configuración de la base de datos   
from models import db, ContactMessage, Oficina, Usuario, Producto, Proveedor  # importar el modelo de las tablas y la instancia db    
from datetime import datetime, timedelta                 # importar datetime y timedelta para manejar fechas
from decimal import Decimal




app = Flask(__name__)                   # crear la instancia de Flask
app.config.from_object(Config)          # cargar la configuración desde la clase Config, lo que incluye la URI de la base de datos y la clave secreta
                                        # URI es mysql+pymysql://root:@localhost:3306/contacto_db
                                   
# Inicializar SQLAlchemy
db.init_app(app)                        # Esto vincula la instancia de db con la aplicación Flask


# Crear tablas al inicio
with app.app_context():                 # Esto es necesario para que SQLAlchemy sepa en qué contexto de aplicación está trabajando
    db.create_all()                     # Crea las tablas en la base de datos según los modelos definidos



# semillas (seed data) para oficinas, usuarios y productos
#después de crear las tablas se puede "sembrar" datos mínimos si está vacío

    # Semilla opcional: solo si no hay oficinas/usuarios/productos
    if Oficina.query.count() == 0:
        bog = Oficina(nombre="Sede Central", ciudad="Bogotá")
        med = Oficina(nombre="Sucursal Norte", ciudad="Medellín")
        db.session.add_all([bog, med])
        db.session.flush()

        u1 = Usuario(nombre="Ana Torres", email="ana@empresa.com", oficina_id=bog.id)
        u2 = Usuario(nombre="Luis Pérez", email="luis@empresa.com", oficina_id=med.id)
        db.session.add_all([u1, u2])
        db.session.flush()

        p1 = Producto(nombre="Licencia Pro", precio=Decimal("199.99"), oficina_id=bog.id, creado_por_id=u1.id)
        p2 = Producto(nombre="Soporte Anual", precio=Decimal("79.00"), oficina_id=med.id, creado_por_id=u2.id)
        db.session.add_all([p1, p2])
        db.session.flush()

        # Semilla para proveedores
        prov1 = Proveedor(nombre="TechCorp Solutions", telefono="555-0101", producto_id=p1.id)
        prov2 = Proveedor(nombre="Support Services Inc", telefono="555-0202", producto_id=p2.id)
        prov3 = Proveedor(nombre="Global Software", telefono="555-0303", producto_id=p1.id)
        db.session.add_all([prov1, prov2, prov3])

        db.session.commit()
# cierra semillas 



# Este es el endpoint raíz: para la URL "/" que ejecuta la función home()
@app.route("/")  
def home():
    return render_template("index.html", titulo="APP Jinja y CSS", mensaje="App Flask con template base y CSS")

# este es el endpoint /acerca que ejecuta la función acerca()
@app.route("/acerca")
def acerca():
    return render_template("acerca.html")

# este es el endpoint /contacto que ejecuta la función contacto()
@app.route("/contacto", methods=["GET", "POST"])
def contacto():
    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        correo = request.form.get("correo", "").strip()
        mensaje = request.form.get("mensaje", "").strip()

        if not nombre or not correo or not mensaje:
            flash("Todos los campos son obligatorios.", "danger")
            return render_template("contacto.html", enviado=False)

        try:
            nuevo = ContactMessage(nombre=nombre, correo=correo, mensaje=mensaje)
            db.session.add(nuevo) # Agregar el nuevo mensaje a la sesión
            db.session.commit()   # Confirmar los cambios en la base de datos
            return render_template("contacto.html", enviado=True, nombre=nombre)
        except Exception as e:
            db.session.rollback()
            flash("Ocurrió un error guardando el mensaje. Inténtalo nuevamente.", "danger")
            return render_template("contacto.html", enviado=False)

    return render_template("contacto.html", enviado=False)


# ======= ADMIN CONTACTOS =======
# ======= LISTAR =======
# este es el endpoint /admin/contactos que ejecuta la función admin_contactos()
@app.route("/admin/contactos")
def admin_contactos():
    # --- Parámetros de filtro (GET) ---
    q = request.args.get("q", "", type=str).strip()               # q es el parámetro de búsqueda (correo contiene)
    date_from_str = request.args.get("from", "", type=str).strip() # YYYY-MM-DD
    date_to_str = request.args.get("to", "", type=str).strip()     # YYYY-MM-DD

    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 10, type=int)

    query = ContactMessage.query

    # Filtro por correo (contiene)
    if q:  # si q no es cadena vacía, hacer el filtro, si es cadena vacía no filtra nada
        query = query.filter(ContactMessage.correo.ilike(f"%{q}%"))
        # ilike es case-insensitive, like es case-sensitive, quiere decir que no distingue mayúsculas de minúsculas
    # Filtro por fechas (incluyente)
    date_from = None
    date_to = None
    try:
        if date_from_str:  # filtro por fecha desde
            date_from = datetime.strptime(date_from_str, "%Y-%m-%d")
            query = query.filter(ContactMessage.created_at >= date_from)
        if date_to_str:   # filtro por fecha hasta
            # incluir todo el día to (23:59:59.999999)
            date_to = datetime.strptime(date_to_str, "%Y-%m-%d") + timedelta(days=1) - timedelta(microseconds=1)
            query = query.filter(ContactMessage.created_at <= date_to)  # hasta el final del día
    except ValueError:  # en caso de que falle el strptime
                        # Si viene una fecha malformada, no rompe; podrías hacer flash() si quieres
        pass
    # Ordenar por fecha descendente (más reciente primero)    
    query = query.order_by(ContactMessage.created_at.desc())

    # Paginación, usando el método paginate() de SQLAlchemy, equivale a LIMIT y OFFSET en SQL, es decir, trae solo los registros de la página actual
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    items = pagination.items

    return render_template(         # render_template busca el archivo HTML en la carpeta templates
        "admin_contactos.html",     # el template a usar
        items=items,                # items es la lista de mensajes de contacto para la página actual
        pagination=pagination,      # pagination es el objeto de paginación para manejar los enlaces de paginación en el template
        q=q,                        # mantener el valor en el formulario
        date_from=date_from_str,    # mantener el valor en el formulario
        date_to=date_to_str,        # mantener el valor en el formulario
        per_page=per_page           # mantener el valor en el formulario
    )


# ======= EDITAR =======
@app.route("/admin/contactos/<int:contact_id>/editar", methods=["GET", "POST"])
def admin_contacto_editar(contact_id):                  # contact_id es un entero, equivale a <contact_id> en la URL
    c = ContactMessage.query.get_or_404(contact_id)     # c es el objeto ContactMessage con id=contact_id o 404 si no existe

    if request.method == "POST":                        # si el método es POST, procesar el formulario
        nombre = request.form.get("nombre", "").strip()
        correo = request.form.get("correo", "").strip()
        mensaje = request.form.get("mensaje", "").strip()

        if not nombre or not correo or not mensaje:     # validar que no estén vacíos
            flash("Todos los campos son obligatorios.", "danger")
            return render_template("admin_contacto_editar.html", c=c)

        try:
            c.nombre = nombre   # el c. es el objeto ContactMessage obtenido arriba, para editar sus atributos y actualizar en la base de datos
            c.correo = correo   # el c. es el objeto ContactMessage obtenido arriba, para editar sus atributos y actualizar en la base de datos
            c.mensaje = mensaje # el c. es el objeto ContactMessage obtenido arriba, para editar sus atributos y actualizar en la base de datos
            db.session.commit()
            flash(f"Mensaje #{c.id} actualizado correctamente.", "success")
            # Regresar a la lista conservando filtros si venían en la URL
            return redirect(url_for("admin_contactos", **{   # el ** es para pasar un diccionario como argumentos nombrados
                "q": request.args.get("q", ""),              # q equivale a query     
                "from": request.args.get("from", ""),        # from equivale a date_from    
                "to": request.args.get("to", ""),            # to equivale a date_to    
                "page": request.args.get("page", 1),         # page equivale a page
                "per_page": request.args.get("per_page", 10) # per_page equivale a per_page
            }))
        except Exception:
            db.session.rollback()                       # en caso de error, deshacer los cambios
            flash("No se pudo actualizar el registro.", "danger")

    return render_template("admin_contacto_editar.html", c=c)


# ======= ELIMINAR =======
@app.route("/admin/contactos/<int:contact_id>/eliminar", methods=["POST"])
def admin_contacto_eliminar(contact_id):
    c = ContactMessage.query.get_or_404(contact_id)  # c es el objeto ContactMessage con id=contact_id o 404 si no existe
    try:
        db.session.delete(c)              # eliminar el objeto de la sesión y esto eliminará el registro de la base de datos
        db.session.commit()               # confirmar los cambios en la base de datos  
        flash(f"Mensaje #{contact_id} eliminado.", "success")
    except Exception:                     # en caso de error, deshacer los cambios
        db.session.rollback()
        flash("No se pudo eliminar el registro.", "danger")

    # Redirige a la lista conservando filtros si venían
    return redirect(url_for("admin_contactos", **{
        "q": request.args.get("q", ""),
        "from": request.args.get("from", ""),
        "to": request.args.get("to", ""),
        "page": request.args.get("page", 1),
        "per_page": request.args.get("per_page", 10)
    }))




# ======= NUEVOS CRUD PARA LAS 3 TABLAS RELACIONADAS =======

# Oficinas
# ======= OFICINAS: LISTAR con filtros/paginación =======
@app.route("/admin/oficinas", methods=["GET", "POST"])
def admin_oficinas():
    # Crear por POST (igual que antes)
    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        ciudad = request.form.get("ciudad", "").strip()
        if not nombre or not ciudad:
            flash("Nombre y ciudad son obligatorios.", "danger")
        else:
            try:
                o = Oficina(nombre=nombre, ciudad=ciudad)
                db.session.add(o)
                db.session.commit()
                flash("Oficina creada.", "success")
                return redirect(url_for("admin_oficinas"))
            except Exception:
                db.session.rollback()
                flash("Error creando oficina (¿duplicado nombre+ciudad?).", "danger")

    # --- Filtros GET ---
    q_nombre = request.args.get("q_nombre", "", type=str).strip()
    q_ciudad = request.args.get("q_ciudad", "", type=str).strip()
    date_from_str = request.args.get("from", "", type=str).strip()
    date_to_str   = request.args.get("to", "", type=str).strip()
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 10, type=int)

    query = Oficina.query
    if q_nombre:
        query = query.filter(Oficina.nombre.ilike(f"%{q_nombre}%"))
    if q_ciudad:
        query = query.filter(Oficina.ciudad.ilike(f"%{q_ciudad}%"))
    try:
        if date_from_str:
            df = datetime.strptime(date_from_str, "%Y-%m-%d")
            query = query.filter(Oficina.created_at >= df)
        if date_to_str:
            dt = datetime.strptime(date_to_str, "%Y-%m-%d") + timedelta(days=1) - timedelta(microseconds=1)
            query = query.filter(Oficina.created_at <= dt)
    except ValueError:
        pass

    query = query.order_by(Oficina.created_at.desc())
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    oficinas = pagination.items

    return render_template("admin_oficinas.html",
                           oficinas=oficinas, pagination=pagination,
                           q_nombre=q_nombre, q_ciudad=q_ciudad,
                           date_from=date_from_str, date_to=date_to_str,
                           per_page=per_page)

# Usuarios
# ======= USUARIOS: LISTAR con filtros/paginación =======
@app.route("/admin/usuarios", methods=["GET", "POST"])
def admin_usuarios():
    oficinas_all = Oficina.query.order_by(Oficina.nombre.asc()).all()

    # Crear por POST (igual que antes)
    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        email = request.form.get("email", "").strip()
        oficina_id = request.form.get("oficina_id", type=int)
        if not nombre or not email or not oficina_id:
            flash("Todos los campos son obligatorios.", "danger")
        else:
            try:
                u = Usuario(nombre=nombre, email=email, oficina_id=oficina_id)
                db.session.add(u)
                db.session.commit()
                flash("Usuario creado.", "success")
                return redirect(url_for("admin_usuarios"))
            except Exception:
                db.session.rollback()
                flash("Error creando usuario (¿email duplicado?).", "danger")

    # --- Filtros GET ---
    q_nombre = request.args.get("q_nombre", "", type=str).strip()
    q_email  = request.args.get("q_email", "", type=str).strip()
    filtro_oficina_id = request.args.get("of", type=int)  # oficina
    date_from_str = request.args.get("from", "", type=str).strip()
    date_to_str   = request.args.get("to", "", type=str).strip()
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 10, type=int)

    query = Usuario.query.join(Oficina)
    if q_nombre:
        query = query.filter(Usuario.nombre.ilike(f"%{q_nombre}%"))
    if q_email:
        query = query.filter(Usuario.email.ilike(f"%{q_email}%"))
    if filtro_oficina_id:
        query = query.filter(Usuario.oficina_id == filtro_oficina_id)
    try:
        if date_from_str:
            df = datetime.strptime(date_from_str, "%Y-%m-%d")
            query = query.filter(Usuario.created_at >= df)
        if date_to_str:
            dt = datetime.strptime(date_to_str, "%Y-%m-%d") + timedelta(days=1) - timedelta(microseconds=1)
            query = query.filter(Usuario.created_at <= dt)
    except ValueError:
        pass

    query = query.order_by(Usuario.created_at.desc())
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    usuarios = pagination.items

    return render_template("admin_usuarios.html",
                           usuarios=usuarios, oficinas=oficinas_all,
                           pagination=pagination,
                           q_nombre=q_nombre, q_email=q_email,
                           filtro_oficina_id=filtro_oficina_id,
                           date_from=date_from_str, date_to=date_to_str,
                           per_page=per_page)

# Productos
# ======= PRODUCTOS: LISTAR con filtros/paginación =======
@app.route("/admin/productos", methods=["GET", "POST"])
def admin_productos():
    oficinas_all = Oficina.query.order_by(Oficina.nombre.asc()).all()
    usuarios_all = Usuario.query.order_by(Usuario.nombre.asc()).all()

    # Crear por POST (igual que antes)
    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        precio = request.form.get("precio", "").strip()
        oficina_id = request.form.get("oficina_id", type=int)
        creado_por_id = request.form.get("creado_por_id", type=int)
        if not nombre or not precio or not oficina_id:
            flash("Nombre, precio y oficina son obligatorios.", "danger")
        else:
            try:
                from decimal import Decimal
                precio_val = Decimal(precio)
                if precio_val <= 0:
                    raise ValueError("Precio debe ser > 0")
                p = Producto(
                    nombre=nombre,
                    precio=precio_val,
                    oficina_id=oficina_id,
                    creado_por_id=creado_por_id if creado_por_id else None
                )
                db.session.add(p)
                db.session.commit()
                flash("Producto creado.", "success")
                return redirect(url_for("admin_productos"))
            except Exception as e:
                db.session.rollback()
                flash(f"Error creando producto: {e}", "danger")

    # --- Filtros GET ---
    q_nombre = request.args.get("q_nombre", "", type=str).strip()
    filtro_oficina_id = request.args.get("of", type=int)     # oficina
    filtro_creador_id = request.args.get("cr", type=int)     # creado_por
    price_min = request.args.get("pmin", "", type=str).strip()
    price_max = request.args.get("pmax", "", type=str).strip()
    date_from_str = request.args.get("from", "", type=str).strip()
    date_to_str   = request.args.get("to", "", type=str).strip()
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 10, type=int)

    query = Producto.query.join(Oficina).outerjoin(Usuario)
    if q_nombre:
        query = query.filter(Producto.nombre.ilike(f"%{q_nombre}%"))
    if filtro_oficina_id:
        query = query.filter(Producto.oficina_id == filtro_oficina_id)
    if filtro_creador_id:
        query = query.filter(Producto.creado_por_id == filtro_creador_id)
    # precios
    from decimal import Decimal, InvalidOperation
    try:
        if price_min:
            query = query.filter(Producto.precio >= Decimal(price_min))
    except InvalidOperation:
        pass
    try:
        if price_max:
            query = query.filter(Producto.precio <= Decimal(price_max))
    except InvalidOperation:
        pass
    # fechas
    try:
        if date_from_str:
            df = datetime.strptime(date_from_str, "%Y-%m-%d")
            query = query.filter(Producto.created_at >= df)
        if date_to_str:
            dt = datetime.strptime(date_to_str, "%Y-%m-%d") + timedelta(days=1) - timedelta(microseconds=1)
            query = query.filter(Producto.created_at <= dt)
    except ValueError:
        pass

    query = query.order_by(Producto.created_at.desc())
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    productos = pagination.items

    return render_template("admin_productos.html",
                           productos=productos, oficinas=oficinas_all, usuarios=usuarios_all,
                           pagination=pagination,
                           q_nombre=q_nombre, filtro_oficina_id=filtro_oficina_id, filtro_creador_id=filtro_creador_id,
                           price_min=price_min, price_max=price_max,
                           date_from=date_from_str, date_to=date_to_str,
                           per_page=per_page)




# =========================
# OFICINAS: EDITAR / ELIMINAR
# =========================
@app.route("/admin/oficinas/<int:oficina_id>/editar", methods=["GET", "POST"])
def admin_oficina_editar(oficina_id):
    o = Oficina.query.get_or_404(oficina_id)
    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        ciudad = request.form.get("ciudad", "").strip()
        if not nombre or not ciudad:
            flash("Nombre y ciudad son obligatorios.", "danger")
            return render_template("admin_oficina_editar.html", o=o)
        try:
            o.nombre = nombre
            o.ciudad = ciudad
            db.session.commit()
            flash("Oficina actualizada.", "success")
            return redirect(url_for("admin_oficinas"))
        except Exception:
            db.session.rollback()
            flash("Error actualizando oficina (¿duplicado nombre+ciudad?).", "danger")
    return render_template("admin_oficina_editar.html", o=o)

@app.route("/admin/oficinas/<int:oficina_id>/eliminar", methods=["POST"])
def admin_oficina_eliminar(oficina_id):
    o = Oficina.query.get_or_404(oficina_id)
    try:
        db.session.delete(o)
        db.session.commit()
        flash("Oficina eliminada.", "success")
    except Exception as e:
        db.session.rollback()
        # Si hay usuarios/productos asociados, RESTRICT disparará error
        flash("No se pudo eliminar la oficina: revise si tiene usuarios o productos asociados.", "danger")
    return redirect(url_for("admin_oficinas"))


# =========================
# USUARIOS: EDITAR / ELIMINAR
# =========================
@app.route("/admin/usuarios/<int:usuario_id>/editar", methods=["GET", "POST"])
def admin_usuario_editar(usuario_id):
    u = Usuario.query.get_or_404(usuario_id)
    oficinas = Oficina.query.order_by(Oficina.nombre.asc()).all()
    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        email = request.form.get("email", "").strip()
        oficina_id = request.form.get("oficina_id", type=int)
        if not nombre or not email or not oficina_id:
            flash("Todos los campos son obligatorios.", "danger")
            return render_template("admin_usuario_editar.html", u=u, oficinas=oficinas)
        try:
            u.nombre = nombre
            u.email = email
            u.oficina_id = oficina_id
            db.session.commit()
            flash("Usuario actualizado.", "success")
            return redirect(url_for("admin_usuarios"))
        except Exception:
            db.session.rollback()
            flash("Error actualizando usuario (¿email duplicado?).", "danger")
    return render_template("admin_usuario_editar.html", u=u, oficinas=oficinas)

@app.route("/admin/usuarios/<int:usuario_id>/eliminar", methods=["POST"])
def admin_usuario_eliminar(usuario_id):
    u = Usuario.query.get_or_404(usuario_id)
    try:
        db.session.delete(u)
        db.session.commit()
        flash("Usuario eliminado.", "success")
    except Exception:
        db.session.rollback()
        # Por ondelete=SET NULL en productos.creado_por_id, no debería fallar
        flash("No se pudo eliminar el usuario.", "danger")
    return redirect(url_for("admin_usuarios"))


# =========================
# PRODUCTOS: EDITAR / ELIMINAR
# =========================
@app.route("/admin/productos/<int:producto_id>/editar", methods=["GET", "POST"])
def admin_producto_editar(producto_id):
    from decimal import Decimal
    p = Producto.query.get_or_404(producto_id)
    oficinas = Oficina.query.order_by(Oficina.nombre.asc()).all()
    usuarios = Usuario.query.order_by(Usuario.nombre.asc()).all()
    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        precio = request.form.get("precio", "").strip()
        oficina_id = request.form.get("oficina_id", type=int)
        creado_por_id = request.form.get("creado_por_id", type=int)
        if not nombre or not precio or not oficina_id:
            flash("Nombre, precio y oficina son obligatorios.", "danger")
            return render_template("admin_producto_editar.html", p=p, oficinas=oficinas, usuarios=usuarios)
        try:
            precio_val = Decimal(precio)
            if precio_val <= 0:
                raise ValueError("El precio debe ser mayor que 0.")
            p.nombre = nombre
            p.precio = precio_val
            p.oficina_id = oficina_id
            p.creado_por_id = creado_por_id if creado_por_id else None
            db.session.commit()
            flash("Producto actualizado.", "success")
            return redirect(url_for("admin_productos"))
        except Exception as e:
            db.session.rollback()
            flash(f"No se pudo actualizar el producto: {e}", "danger")
    return render_template("admin_producto_editar.html", p=p, oficinas=oficinas, usuarios=usuarios)

@app.route("/admin/productos/<int:producto_id>/eliminar", methods=["POST"])
def admin_producto_eliminar(producto_id):
    p = Producto.query.get_or_404(producto_id)
    try:
        db.session.delete(p)
        db.session.commit()
        flash("Producto eliminado.", "success")
    except Exception:
        db.session.rollback()
        flash("No se pudo eliminar el producto.", "danger")
    return redirect(url_for("admin_productos"))


# ======= PROVEEDORES =======
# ======= PROVEEDORES: LISTAR con filtros/paginación =======
@app.route("/admin/proveedores", methods=["GET", "POST"])
def admin_proveedores():
    productos_all = Producto.query.order_by(Producto.nombre.asc()).all()

    # Crear por POST
    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        telefono = request.form.get("telefono", "").strip()
        producto_id = request.form.get("producto_id", type=int)
        if not nombre or not telefono or not producto_id:
            flash("Todos los campos son obligatorios.", "danger")
        else:
            try:
                prov = Proveedor(nombre=nombre, telefono=telefono, producto_id=producto_id)
                db.session.add(prov)
                db.session.commit()
                flash("Proveedor creado.", "success")
                return redirect(url_for("admin_proveedores"))
            except Exception:
                db.session.rollback()
                flash("Error creando proveedor (¿nombre duplicado?).", "danger")

    # --- Filtros GET ---
    q_nombre = request.args.get("q_nombre", "", type=str).strip()
    q_telefono = request.args.get("q_telefono", "", type=str).strip()
    filtro_producto_id = request.args.get("pr", type=int)  # producto
    date_from_str = request.args.get("from", "", type=str).strip()
    date_to_str = request.args.get("to", "", type=str).strip()
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 10, type=int)

    query = Proveedor.query.join(Producto)
    if q_nombre:
        query = query.filter(Proveedor.nombre.ilike(f"%{q_nombre}%"))
    if q_telefono:
        query = query.filter(Proveedor.telefono.ilike(f"%{q_telefono}%"))
    if filtro_producto_id:
        query = query.filter(Proveedor.producto_id == filtro_producto_id)
    try:
        if date_from_str:
            df = datetime.strptime(date_from_str, "%Y-%m-%d")
            query = query.filter(Proveedor.created_at >= df)
        if date_to_str:
            dt = datetime.strptime(date_to_str, "%Y-%m-%d") + timedelta(days=1) - timedelta(microseconds=1)
            query = query.filter(Proveedor.created_at <= dt)
    except ValueError:
        pass

    query = query.order_by(Proveedor.created_at.desc())
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    proveedores = pagination.items

    return render_template("admin_proveedores.html",
                           proveedores=proveedores, productos=productos_all,
                           pagination=pagination,
                           q_nombre=q_nombre, q_telefono=q_telefono,
                           filtro_producto_id=filtro_producto_id,
                           date_from=date_from_str, date_to=date_to_str,
                           per_page=per_page)


# =========================
# PROVEEDORES: EDITAR / ELIMINAR
# =========================
@app.route("/admin/proveedores/<int:proveedor_id>/editar", methods=["GET", "POST"])
def admin_proveedor_editar(proveedor_id):
    prov = Proveedor.query.get_or_404(proveedor_id)
    productos = Producto.query.order_by(Producto.nombre.asc()).all()
    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        telefono = request.form.get("telefono", "").strip()
        producto_id = request.form.get("producto_id", type=int)
        if not nombre or not telefono or not producto_id:
            flash("Todos los campos son obligatorios.", "danger")
            return render_template("admin_proveedor_editar.html", prov=prov, productos=productos)
        try:
            prov.nombre = nombre
            prov.telefono = telefono
            prov.producto_id = producto_id
            db.session.commit()
            flash("Proveedor actualizado.", "success")
            return redirect(url_for("admin_proveedores"))
        except Exception:
            db.session.rollback()
            flash("Error actualizando proveedor (¿nombre duplicado?).", "danger")
    return render_template("admin_proveedor_editar.html", prov=prov, productos=productos)

@app.route("/admin/proveedores/<int:proveedor_id>/eliminar", methods=["POST"])
def admin_proveedor_eliminar(proveedor_id):
    prov = Proveedor.query.get_or_404(proveedor_id)
    try:
        db.session.delete(prov)
        db.session.commit()
        flash("Proveedor eliminado.", "success")
    except Exception:
        db.session.rollback()
        flash("No se pudo eliminar el proveedor.", "danger")
    return redirect(url_for("admin_proveedores"))






if __name__ == "__main__":  
    app.run(debug=True, host="0.0.0.0", port=8080)
