from fastapi import FastAPI, Depends, HTTPException, status, Request, Form
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
import sqlite3
import hashlib
import jwt
import datetime
from typing import Optional
import uvicorn
import os

app = FastAPI(title="PUCP Cloud Orchestrator - Auth Service")

# Configuración
SECRET_KEY = "your-secret-key-change-in-production"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_HOURS = 24

# Configurar templates
templates = Jinja2Templates(directory="templates")
security = HTTPBearer()

# Crear directorio para templates si no existe
os.makedirs("templates", exist_ok=True)
os.makedirs("static", exist_ok=True)

# Inicializar base de datos
def init_db():
    conn = sqlite3.connect('cloud_auth.db')
    cursor = conn.cursor()
    
    # Tabla de usuarios
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT DEFAULT 'user',
            is_active BOOLEAN DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_login TIMESTAMP
        )
    ''')
    
    # Tabla de slices
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS slices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            user_id INTEGER,
            topology_type TEXT,
            status TEXT DEFAULT 'stopped',
            config TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    # Crear usuario admin por defecto
    admin_password = hash_password("admin123")
    cursor.execute('''
        INSERT OR IGNORE INTO users (username, email, password_hash, role) 
        VALUES (?, ?, ?, ?)
    ''', ("admin", "admin@pucp.edu.pe", admin_password, "admin"))
    
    conn.commit()
    conn.close()

def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()

def verify_password(password: str, hashed: str) -> bool:
    return hash_password(password) == hashed

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.datetime.utcnow() + datetime.timedelta(hours=ACCESS_TOKEN_EXPIRE_HOURS)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        token = credentials.credentials
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise HTTPException(status_code=401, detail="Token inválido")
        return username
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Token inválido")

def get_user_from_db(username: str):
    conn = sqlite3.connect('cloud_auth.db')
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
    user = cursor.fetchone()
    conn.close()
    return user

# Rutas de autenticación
@app.post("/api/auth/login")
async def login(username: str = Form(...), password: str = Form(...)):
    conn = sqlite3.connect('cloud_auth.db')
    cursor = conn.cursor()
    cursor.execute("SELECT id, username, password_hash, role FROM users WHERE username = ? AND is_active = 1", (username,))
    user = cursor.fetchone()
    
    if not user or not verify_password(password, user[2]):
        conn.close()
        raise HTTPException(status_code=401, detail="Credenciales incorrectas")
    
    # Actualizar último login
    cursor.execute("UPDATE users SET last_login = CURRENT_TIMESTAMP WHERE id = ?", (user[0],))
    conn.commit()
    conn.close()
    
    access_token = create_access_token(data={"sub": user[1], "role": user[3]})
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": user[0],
            "username": user[1],
            "role": user[3]
        }
    }

@app.post("/api/auth/register")
async def register(username: str = Form(...), email: str = Form(...), password: str = Form(...)):
    conn = sqlite3.connect('cloud_auth.db')
    cursor = conn.cursor()
    
    # Verificar si el usuario ya existe
    cursor.execute("SELECT id FROM users WHERE username = ? OR email = ?", (username, email))
    if cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=400, detail="Usuario o email ya existe")
    
    password_hash = hash_password(password)
    cursor.execute(
        "INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)",
        (username, email, password_hash)
    )
    conn.commit()
    conn.close()
    
    return {"message": "Usuario creado exitosamente"}

@app.get("/api/auth/me")
async def get_current_user_info(current_user: str = Depends(get_current_user)):
    user = get_user_from_db(current_user)
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    
    return {
        "id": user[0],
        "username": user[1],
        "email": user[2],
        "role": user[4],
        "created_at": user[6]
    }

# Rutas de slices (topologías)
@app.get("/api/slices")
async def list_slices(current_user: str = Depends(get_current_user)):
    user = get_user_from_db(current_user)
    conn = sqlite3.connect('cloud_auth.db')
    cursor = conn.cursor()
    
    if user[4] == 'admin':  # Admin ve todos los slices
        cursor.execute("SELECT * FROM slices ORDER BY created_at DESC")
    else:  # Usuario normal solo ve sus slices
        cursor.execute("SELECT * FROM slices WHERE user_id = ? ORDER BY created_at DESC", (user[0],))
    
    slices = cursor.fetchall()
    conn.close()
    
    return [
        {
            "id": slice_data[0],
            "name": slice_data[1],
            "topology_type": slice_data[3],
            "status": slice_data[4],
            "created_at": slice_data[6]
        }
        for slice_data in slices
    ]

@app.post("/api/slices")
async def create_slice(
    name: str = Form(...),
    topology_type: str = Form(...),
    current_user: str = Depends(get_current_user)
):
    user = get_user_from_db(current_user)
    conn = sqlite3.connect('cloud_auth.db')
    cursor = conn.cursor()
    
    cursor.execute(
        "INSERT INTO slices (name, user_id, topology_type, status) VALUES (?, ?, ?, ?)",
        (name, user[0], topology_type, "creating")
    )
    conn.commit()
    slice_id = cursor.lastrowid
    conn.close()
    
    return {"message": "Slice creado exitosamente", "slice_id": slice_id}

# Rutas web (interfaz)
@app.get("/", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request):
    return templates.TemplateResponse("dashboard.html", {"request": request})

@app.get("/register", response_class=HTMLResponse)
async def register_page(request: Request):
    return templates.TemplateResponse("register.html", {"request": request})

if __name__ == "__main__":
    init_db()
    uvicorn.run(app, host="0.0.0.0", port=8000)