from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


# ── Users ────────────────────────────────────────────────────
class UserCreate(BaseModel):
    username: str = Field(..., min_length=3)
    password: str = Field(..., min_length=6)
    nombre: str = ""
    is_admin: int = 0   # 1 = admin, 0 = cajero


class UserOut(BaseModel):
    id: int
    username: str
    nombre: str
    is_admin: int
    creado_en: datetime

    class Config:
        from_attributes = True


# ── Productos ────────────────────────────────────────────────
class ProductoCreate(BaseModel):
    nombre: str = Field(..., min_length=1)
    categoria: str = "General"
    stock: int = Field(0, ge=0)
    stock_minimo: int = Field(5, ge=0)
    precio_costo: float = Field(0.0, ge=0)
    precio_venta: float = Field(0.0, ge=0)


class ProductoOut(BaseModel):
    id: int
    nombre: str
    categoria: str
    stock: int
    stock_minimo: int
    precio_costo: float
    precio_venta: float
    creado_en: datetime
    actualizado_en: Optional[datetime]

    class Config:
        from_attributes = True


# ── Ventas ───────────────────────────────────────────────────
class VentaItemCreate(BaseModel):
    producto_id: int
    cantidad: int = Field(..., gt=0)


class VentaCreate(BaseModel):
    items: List[VentaItemCreate]
    metodo_pago: str = "Efectivo"
    notas: str = ""


class VentaItemOut(BaseModel):
    id: int
    producto_id: int
    nombre_producto: str
    cantidad: int
    precio_unitario: float
    subtotal: float

    class Config:
        from_attributes = True


class VentaOut(BaseModel):
    id: int
    fecha: datetime
    total: float
    metodo_pago: str
    notas: str
    items: List[VentaItemOut]

    class Config:
        from_attributes = True
