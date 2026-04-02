from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    nombre = Column(String, default="")
    is_admin = Column(Integer, default=0)   # 1 = admin, 0 = cajero
    creado_en = Column(DateTime, default=datetime.utcnow)

    ventas = relationship("Venta", back_populates="usuario")


class Producto(Base):
    __tablename__ = "productos"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String, nullable=False, index=True)
    categoria = Column(String, default="General")
    stock = Column(Integer, default=0)
    stock_minimo = Column(Integer, default=5)
    precio_costo = Column(Float, default=0.0)
    precio_venta = Column(Float, default=0.0)
    creado_en = Column(DateTime, default=datetime.utcnow)
    actualizado_en = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    venta_items = relationship("VentaItem", back_populates="producto")


class Venta(Base):
    __tablename__ = "ventas"

    id = Column(Integer, primary_key=True, index=True)
    fecha = Column(DateTime, default=datetime.utcnow)
    total = Column(Float, default=0.0)
    metodo_pago = Column(String, default="Efectivo")
    notas = Column(Text, default="")
    usuario_id = Column(Integer, ForeignKey("users.id"))

    usuario = relationship("User", back_populates="ventas")
    items = relationship("VentaItem", back_populates="venta", cascade="all, delete-orphan")


class VentaItem(Base):
    __tablename__ = "venta_items"

    id = Column(Integer, primary_key=True, index=True)
    venta_id = Column(Integer, ForeignKey("ventas.id"))
    producto_id = Column(Integer, ForeignKey("productos.id"))
    nombre_producto = Column(String)  # snapshot del nombre al momento de venta
    cantidad = Column(Integer)
    precio_unitario = Column(Float)
    subtotal = Column(Float)

    venta = relationship("Venta", back_populates="items")
    producto = relationship("Producto", back_populates="venta_items")
