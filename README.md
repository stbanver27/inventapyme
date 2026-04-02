# InventaPyme — Sistema de Inventario

Aplicación de inventario para pequeñas y medianas empresas.
Stack: **FastAPI + SQLite + JWT** (backend) y **HTML/JS puro** (frontend).

---

## 📁 Estructura del proyecto

```
inventapyme/
├── backend/
│   ├── main.py          # API FastAPI (rutas, auth, lógica)
│   ├── models.py        # Modelos SQLAlchemy (tablas)
│   ├── schemas.py       # Esquemas Pydantic (validación)
│   ├── database.py      # Conexión SQLite
│   └── requirements.txt
└── frontend/
    └── index.html       # App completa en un solo archivo
```

---

## 🚀 Instalación y puesta en marcha

### 1. Instalar dependencias del backend

```bash
cd backend
pip install -r requirements.txt
```

### 2. Iniciar el servidor

```bash
uvicorn main:app --reload
```

El servidor arranca en **http://localhost:8000**

> La base de datos `inventapyme.db` se crea automáticamente en la primera ejecución.

### 3. Abrir el frontend

Abre `frontend/index.html` directamente en tu navegador.
*(No requiere servidor, basta con doble clic o arrastrar al navegador)*

---

## 🔑 Primer uso

1. Abre el frontend → pestaña **Registrarse**
2. Crea tu cuenta (usuario + contraseña mín. 6 caracteres)
3. Inicia sesión
4. ¡Listo! Comienza agregando productos en la sección **Inventario**

---

## 📡 Endpoints de la API

| Método | Ruta                  | Descripción                        |
|--------|-----------------------|------------------------------------|
| POST   | `/auth/register`      | Crear cuenta                       |
| POST   | `/auth/login`         | Iniciar sesión (devuelve JWT)      |
| GET    | `/auth/me`            | Info del usuario actual            |
| GET    | `/productos`          | Listar productos (con filtros)     |
| POST   | `/productos`          | Crear producto                     |
| PUT    | `/productos/{id}`     | Actualizar producto                |
| DELETE | `/productos/{id}`     | Eliminar producto                  |
| GET    | `/categorias`         | Listar categorías únicas           |
| GET    | `/ventas`             | Historial de ventas                |
| POST   | `/ventas`             | Registrar venta (descuenta stock)  |
| GET    | `/dashboard`          | Resumen y estadísticas             |

Documentación interactiva disponible en: **http://localhost:8000/docs**

---

## ⚙️ Configuración

### Cambiar la clave secreta JWT

En `backend/main.py`, línea ~18:
```python
SECRET_KEY = "cambia-esto-por-una-clave-segura-en-produccion"
```
Reemplaza por una cadena aleatoria larga antes de usar en producción.

### Cambiar a PostgreSQL

En `backend/database.py`:
```python
# SQLite (por defecto)
SQLALCHEMY_DATABASE_URL = "sqlite:///./inventapyme.db"

# PostgreSQL
SQLALCHEMY_DATABASE_URL = "postgresql://usuario:contraseña@localhost/inventapyme"
```
Y en `main.py`, elimina el `connect_args={"check_same_thread": False}`.

### Cambiar URL de la API en el frontend

En `frontend/index.html`, línea ~1 del script:
```javascript
const API = 'http://localhost:8000';
```

---

## 🔒 Seguridad en producción

- Cambiar `SECRET_KEY` por una clave aleatoria segura
- Restringir `allow_origins` en CORS solo a tu dominio
- Usar HTTPS (certificado SSL)
- Considerar PostgreSQL en lugar de SQLite para múltiples usuarios

---

## 📦 Dependencias

```
fastapi        — Framework web
uvicorn        — Servidor ASGI
sqlalchemy     — ORM para la base de datos
pydantic       — Validación de datos
passlib[bcrypt]— Hash de contraseñas
PyJWT          — Tokens JWT
python-multipart — Formularios (OAuth2)
```
