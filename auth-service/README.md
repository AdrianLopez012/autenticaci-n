# PUCP Cloud Orchestrator - Sistema de Autenticación

Sistema de autenticación para el proyecto PUCP Private Cloud Orchestrator (R1B).

## Estructura del Proyecto

```
cloud-auth/
├── main.py                 # Aplicación principal FastAPI
├── requirements.txt        # Dependencias Python
├── cloud_auth.db          # Base de datos SQLite (se crea automáticamente)
├── templates/             # Plantillas HTML
│   ├── login.html
│   ├── register.html
│   └── dashboard.html
└── README.md
```

## Instalación

### 1. Crear entorno virtual (recomendado)
```bash
python -m venv venv
source venv/bin/activate  # En Linux/Mac
# o
venv\Scripts\activate     # En Windows
```

### 2. Instalar dependencias
```bash
pip install -r requirements.txt
```

### 3. Ejecutar la aplicación
```bash
python main.py
```

La aplicación estará disponible en: `http://localhost:8000`

## Uso del Sistema

### Usuario de Prueba
- **Usuario:** admin
- **Contraseña:** admin123
- **Rol:** admin

### Funcionalidades Implementadas

#### 1. Autenticación
- **Login:** `/` - Página principal de login
- **Registro:** `/register` - Crear nueva cuenta
- **Dashboard:** `/dashboard` - Panel principal (requiere autenticación)

#### 2. APIs REST

**Autenticación:**
- `POST /api/auth/login` - Iniciar sesión
- `POST /api/auth/register` - Registrar usuario
- `GET /api/auth/me` - Información del usuario actual

**Gestión de Slices:**
- `GET /api/slices` - Listar slices del usuario
- `POST /api/slices` - Crear nuevo slice

#### 3. Dashboard
- Ver estadísticas de slices
- Crear topologías (linear, mesh, tree, ring, bus)
- Listar slices creados
- Gestión de sesión

## Base de Datos (SQLite)

### Tablas creadas automáticamente:

**users**
- `id` (Primary Key)
- `username` (Único)
- `email` (Único)
- `password_hash`
- `role` (admin/user)
- `is_active`
- `created_at`
- `last_login`

**slices**
- `id` (Primary Key)
- `name`
- `user_id` (Foreign Key)
- `topology_type`
- `status`
- `config`
- `created_at`

## Tecnologías Utilizadas

- **Backend:** FastAPI (Python)
- **Base de Datos:** SQLite
- **Autenticación:** JWT (JSON Web Tokens)
- **Frontend:** HTML, CSS, JavaScript vanilla
- **Hashing:** SHA256 para contraseñas

## Próximos Pasos

1. **Integración con SSH:** Conectar con los servidores del cluster
2. **CLI:** Crear interfaz de línea de comandos
3. **Recursos:** Implementar gestión de VMs y recursos
4. **Networking:** Integrar funcionalidades de red
5. **Despliegue:** Configurar en el gateway del proyecto

## Configuración para el Proyecto PUCP

### Para desplegar en el gateway (10.20.12.70):

1. **Modificar la configuración:**
```python
# En main.py, cambiar:
uvicorn.run(app, host="0.0.0.0", port=8000)
```

2. **Acceso desde la red PUCP:**
- Gateway: `10.20.12.70:8000`
- Headnode: `10.20.12.70:5801` (SSH)
- Workers: `10.20.12.70:5802-5804` (SSH)

## Seguridad

- Las contraseñas se almacenan hasheadas (SHA256)
- JWT tokens para autenticación stateless
- Validación de entrada en formularios
- Middleware de autenticación en APIs

## Desarrollo

Para añadir nuevas funcionalidades:

1. **Nuevas rutas API:** Agregar en `main.py`
2. **Nuevas páginas:** Crear templates en `/templates`
3. **Base de datos:** Modificar esquema en `init_db()`

## Logs y Debug

La aplicación ejecuta en modo debug. Para producción, cambiar:
```python
uvicorn.run(app, host="0.0.0.0", port=8000, debug=False)
```