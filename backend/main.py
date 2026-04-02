from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from typing import Optional
import jwt
from passlib.context import CryptContext

from database import SessionLocal, engine
import models, schemas
from models import Base

Base.metadata.create_all(bind=engine)

app = FastAPI(title="InventaPyme API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Auth config ──────────────────────────────────────────────
SECRET_KEY = "cambia-esto-por-una-clave-segura-en-produccion"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 8  # 8 horas

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def verify_password(plain, hashed):
    return pwd_context.verify(plain, hashed)


def hash_password(password):
    return pwd_context.hash(password)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=15))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Token inválido o expirado",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except jwt.PyJWTError:
        raise credentials_exception
    user = db.query(models.User).filter(models.User.username == username).first()
    if user is None:
        raise credentials_exception
    return user


# ── Helpers de permisos ──────────────────────────────────────
def require_admin(current_user: models.User = Depends(get_current_user)):
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Solo el administrador puede realizar esta acción")
    return current_user


# ── Auth routes ──────────────────────────────────────────────
@app.post("/auth/setup", response_model=schemas.UserOut, tags=["Auth"])
def setup_admin(user: schemas.UserCreate, db: Session = Depends(get_db)):
    """Crea el primer administrador. Solo funciona si no existe ningún usuario."""
    if db.query(models.User).count() > 0:
        raise HTTPException(status_code=403, detail="Ya existe un administrador. Usa /auth/usuarios para crear más cuentas.")
    admin = models.User(
        username=user.username,
        hashed_password=hash_password(user.password),
        nombre=user.nombre,
        is_admin=1,
    )
    db.add(admin)
    db.commit()
    db.refresh(admin)
    return admin


@app.post("/auth/usuarios", response_model=schemas.UserOut, status_code=201, tags=["Auth"])
def crear_usuario(
    user: schemas.UserCreate,
    db: Session = Depends(get_db),
    admin: models.User = Depends(require_admin),
):
    """Solo el admin puede crear nuevos usuarios."""
    if db.query(models.User).filter(models.User.username == user.username).first():
        raise HTTPException(status_code=400, detail="El usuario ya existe")
    new_user = models.User(
        username=user.username,
        hashed_password=hash_password(user.password),
        nombre=user.nombre,
        is_admin=user.is_admin,
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user


@app.get("/auth/usuarios", response_model=list[schemas.UserOut], tags=["Auth"])
def listar_usuarios(
    db: Session = Depends(get_db),
    admin: models.User = Depends(require_admin),
):
    return db.query(models.User).order_by(models.User.creado_en).all()


@app.delete("/auth/usuarios/{user_id}", tags=["Auth"])
def eliminar_usuario(
    user_id: int,
    db: Session = Depends(get_db),
    admin: models.User = Depends(require_admin),
):
    if admin.id == user_id:
        raise HTTPException(status_code=400, detail="No puedes eliminar tu propia cuenta")
    u = db.query(models.User).filter(models.User.id == user_id).first()
    if not u:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    db.delete(u)
    db.commit()
    return {"ok": True}


@app.post("/auth/login", tags=["Auth"])
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.username == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Credenciales incorrectas")
    token = create_access_token(
        data={"sub": user.username},
        expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
    )
    return {"access_token": token, "token_type": "bearer", "nombre": user.nombre, "is_admin": user.is_admin}


@app.get("/auth/me", response_model=schemas.UserOut, tags=["Auth"])
def me(current_user: models.User = Depends(get_current_user)):
    return current_user


# ── Productos ────────────────────────────────────────────────
@app.get("/productos", response_model=list[schemas.ProductoOut], tags=["Productos"])
def listar_productos(
    search: str = "",
    categoria: str = "",
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    q = db.query(models.Producto)
    if search:
        q = q.filter(models.Producto.nombre.ilike(f"%{search}%"))
    if categoria:
        q = q.filter(models.Producto.categoria == categoria)
    return q.order_by(models.Producto.nombre).all()


@app.post("/productos", response_model=schemas.ProductoOut, status_code=201, tags=["Productos"])
def crear_producto(
    prod: schemas.ProductoCreate,
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    nuevo = models.Producto(**prod.dict())
    db.add(nuevo)
    db.commit()
    db.refresh(nuevo)
    return nuevo


@app.put("/productos/{prod_id}", response_model=schemas.ProductoOut, tags=["Productos"])
def actualizar_producto(
    prod_id: int,
    prod: schemas.ProductoCreate,
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    existing = db.query(models.Producto).filter(models.Producto.id == prod_id).first()
    if not existing:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    for k, v in prod.dict().items():
        setattr(existing, k, v)
    db.commit()
    db.refresh(existing)
    return existing


@app.delete("/productos/{prod_id}", tags=["Productos"])
def eliminar_producto(
    prod_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    prod = db.query(models.Producto).filter(models.Producto.id == prod_id).first()
    if not prod:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    db.delete(prod)
    db.commit()
    return {"ok": True}


@app.get("/categorias", tags=["Productos"])
def listar_categorias(
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    rows = db.query(models.Producto.categoria).distinct().all()
    return [r[0] for r in rows if r[0]]


# ── Ventas ───────────────────────────────────────────────────
@app.get("/ventas", response_model=list[schemas.VentaOut], tags=["Ventas"])
def listar_ventas(
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    return db.query(models.Venta).order_by(models.Venta.fecha.desc()).limit(100).all()


@app.post("/ventas", response_model=schemas.VentaOut, status_code=201, tags=["Ventas"])
def registrar_venta(
    venta: schemas.VentaCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    total = 0
    items_db = []
    for item in venta.items:
        prod = db.query(models.Producto).filter(models.Producto.id == item.producto_id).first()
        if not prod:
            raise HTTPException(status_code=404, detail=f"Producto {item.producto_id} no encontrado")
        if prod.stock < item.cantidad:
            raise HTTPException(status_code=400, detail=f"Stock insuficiente para '{prod.nombre}'")
        prod.stock -= item.cantidad
        subtotal = prod.precio_venta * item.cantidad
        total += subtotal
        items_db.append(models.VentaItem(
            producto_id=prod.id,
            nombre_producto=prod.nombre,
            cantidad=item.cantidad,
            precio_unitario=prod.precio_venta,
            subtotal=subtotal,
        ))
    nueva_venta = models.Venta(
        total=total,
        metodo_pago=venta.metodo_pago,
        notas=venta.notas,
        usuario_id=current_user.id,
        items=items_db,
    )
    db.add(nueva_venta)
    db.commit()
    db.refresh(nueva_venta)
    return nueva_venta


# ── Dashboard ────────────────────────────────────────────────
@app.get("/dashboard", tags=["Dashboard"])
def dashboard(
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    from sqlalchemy import func
    productos = db.query(models.Producto).all()
    ventas_all = db.query(models.Venta).all()

    hoy = datetime.utcnow().date()
    inicio_mes = hoy.replace(day=1)

    ventas_hoy = sum(v.total for v in ventas_all if v.fecha.date() == hoy)
    ventas_mes = sum(v.total for v in ventas_all if v.fecha.date() >= inicio_mes)

    # Ventas últimos 7 días
    ventas_7d = []
    for i in range(6, -1, -1):
        dia = hoy - timedelta(days=i)
        total_dia = sum(v.total for v in ventas_all if v.fecha.date() == dia)
        ventas_7d.append({"fecha": dia.isoformat(), "total": total_dia})

    # Top productos
    item_counts = {}
    for v in ventas_all:
        for it in v.items:
            item_counts[it.nombre_producto] = item_counts.get(it.nombre_producto, 0) + it.cantidad
    top_productos = sorted(item_counts.items(), key=lambda x: x[1], reverse=True)[:5]

    # Categorías
    cats = {}
    for p in productos:
        cats[p.categoria] = cats.get(p.categoria, 0) + 1

    # Métodos de pago
    metodos = {}
    for v in ventas_all:
        metodos[v.metodo_pago] = metodos.get(v.metodo_pago, 0) + v.total

    return {
        "total_productos": len(productos),
        "total_stock": sum(p.stock for p in productos),
        "valor_inventario": sum(p.stock * p.precio_venta for p in productos),
        "capital_inventario": sum(p.stock * p.precio_costo for p in productos),
        "ventas_hoy": ventas_hoy,
        "ventas_mes": ventas_mes,
        "ticket_promedio": (sum(v.total for v in ventas_all) / len(ventas_all)) if ventas_all else 0,
        "ganancia_total": sum(
            (it.precio_unitario - (db.query(models.Producto).filter(models.Producto.id == it.producto_id).first() or models.Producto(precio_costo=0)).precio_costo) * it.cantidad
            for v in ventas_all for it in v.items
        ),
        "stock_bajo": [
            {"id": p.id, "nombre": p.nombre, "stock": p.stock, "stock_minimo": p.stock_minimo, "categoria": p.categoria}
            for p in productos if p.stock <= p.stock_minimo
        ],
        "ventas_7d": ventas_7d,
        "top_productos": [{"nombre": k, "cantidad": v} for k, v in top_productos],
        "categorias": [{"nombre": k, "count": v} for k, v in cats.items()],
        "metodos_pago": [{"metodo": k, "total": v} for k, v in metodos.items()],
    }
