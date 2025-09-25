from flask_sqlalchemy import SQLAlchemy
from datetime import datetime


db = SQLAlchemy()

#  tabla con mensajes de contacto
class ContactMessage(db.Model):  
    __tablename__ = "contact_messages"
    __table_args__ = (
        db.Index("ix_contact_messages_correo", "correo"),
        db.Index("ix_contact_messages_created_at", "created_at"),
    )
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    nombre = db.Column(db.String(120), nullable=False)
    correo = db.Column(db.String(120), nullable=False)
    mensaje = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now, nullable=False)

    def __repr__(self):
        return f"<ContactMessage {self.id} {self.correo}>"

# ======= NUEVAS TABLAS =======

class Oficina(db.Model):
    __tablename__ = "oficinas"
    __table_args__ = (
        db.UniqueConstraint("nombre", "ciudad", name="uq_oficina_nombre_ciudad"),
        db.Index("ix_oficinas_ciudad", "ciudad"),
    )
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(120), nullable=False)
    ciudad = db.Column(db.String(120), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now, nullable=False)

    # Relaciones
    usuarios = db.relationship(
        "Usuario",
        back_populates="oficina",
        cascade="all, delete-orphan",
        passive_deletes=True
    )
    productos = db.relationship(
        "Producto",
        back_populates="oficina",
        cascade="all, delete-orphan",
        passive_deletes=True
    )

    def __repr__(self):
        return f"<Oficina {self.id} {self.nombre} - {self.ciudad}>"

class Usuario(db.Model):
    __tablename__ = "usuarios"
    __table_args__ = (
        db.UniqueConstraint("email", name="uq_usuarios_email"),
        db.Index("ix_usuarios_email", "email"),
    )
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(150), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now, nullable=False)

    oficina_id = db.Column(
        db.Integer,
        db.ForeignKey("oficinas.id", ondelete="RESTRICT"),
        nullable=False
    )

    # Relaciones
    oficina = db.relationship("Oficina", back_populates="usuarios")
    productos_creados = db.relationship(
        "Producto",
        back_populates="creado_por",
        passive_deletes=True
    )

    def __repr__(self):
        return f"<Usuario {self.id} {self.email}>"

class Producto(db.Model):
    __tablename__ = "productos"
    __table_args__ = (
        db.Index("ix_productos_nombre", "nombre"),
    )
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(120), nullable=False)
    precio = db.Column(db.Numeric(10, 2), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now, nullable=False)

    oficina_id = db.Column(
        db.Integer,
        db.ForeignKey("oficinas.id", ondelete="RESTRICT"),
        nullable=False
    )

    creado_por_id = db.Column(
        db.Integer,
        db.ForeignKey("usuarios.id", ondelete="SET NULL"),
        nullable=True
    )

    # Relaciones
    oficina = db.relationship("Oficina", back_populates="productos")
    creado_por = db.relationship("Usuario", back_populates="productos_creados")

    def __repr__(self):
        return f"<Producto {self.id} {self.nombre} ${self.precio}>"

class Proveedor(db.Model):
    __tablename__ = "proveedores"
    __table_args__ = (
        db.UniqueConstraint("nombre", name="uq_proveedor_nombre"),
        db.Index("ix_proveedores_nombre", "nombre"),
        db.Index("ix_proveedores_telefono", "telefono"),
    )
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(120), nullable=False)
    telefono = db.Column(db.String(20), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now, nullable=False)

    producto_id = db.Column(
        db.Integer,
        db.ForeignKey("productos.id", ondelete="RESTRICT"),
        nullable=False
    )

    # Relaciones
    producto = db.relationship("Producto", backref="proveedores")

    def __repr__(self):
        return f"<Proveedor {self.id} {self.nombre} - Tel: {self.telefono}>"
