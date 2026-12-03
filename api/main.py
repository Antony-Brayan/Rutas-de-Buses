"""Servidor del MVP: entrega la app web y la API (incluida la IA de tiempo estimado)."""
from pathlib import Path

from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from api import logica

app = FastAPI(title="MVP - App de seguimiento de buses con IA")
WEB = Path(__file__).resolve().parent.parent / "web"


@app.on_event("startup")
def inicio():
    logica.iniciar_bd()
    logica.modelo()  # carga (o entrena) el modelo de IA al arrancar


# ---------- Modelos de entrada ----------
class Registro(BaseModel):
    nombre: str
    apellido: str
    fecha_nacimiento: str = ""
    correo: str
    clave: str
    rol: str = "pasajero"


class Login(BaseModel):
    correo: str
    clave: str
    rol: str = ""


class Espera(BaseModel):
    paradero: int
    estado: str


def _usuario(authorization):
    token = (authorization or "").replace("Bearer ", "")
    u = logica.usuario_por_token(token)
    if not u:
        raise HTTPException(401, "Inicia sesión para continuar")
    return u


# ---------- App web ----------
@app.get("/", include_in_schema=False)
def pagina():
    return FileResponse(WEB / "index.html")


# ---------- Usuarios ----------
@app.post("/api/registro")
def registro(d: Registro):
    try:
        return logica.registrar(d.nombre, d.apellido, d.fecha_nacimiento, d.correo, d.clave, d.rol)
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.post("/api/login")
def login(d: Login):
    try:
        return logica.iniciar_sesion(d.correo, d.clave, d.rol or None)
    except ValueError as e:
        raise HTTPException(401, str(e))


@app.get("/api/yo")
def yo(authorization: str = Header(None)):
    u = _usuario(authorization)
    return {"nombre": u["nombre"], "apellido": u["apellido"], "correo": u["correo"], "rol": u["rol"]}


@app.post("/api/logout")
def logout(authorization: str = Header(None)):
    logica.cerrar_sesion((authorization or "").replace("Bearer ", ""))
    return {"ok": True}


# ---------- Rutas y seguimiento ----------
@app.get("/api/rutas")
def rutas(q: str = "", authorization: str = Header(None)):
    _usuario(authorization)
    return logica.buscar_rutas(q)


@app.get("/api/rutas/{ruta_id}/seguimiento")
def seguimiento(ruta_id: str, authorization: str = Header(None)):
    _usuario(authorization)
    try:
        return logica.seguimiento(ruta_id)
    except KeyError as e:
        raise HTTPException(404, str(e))


# ---------- Estado del servicio ----------
@app.get("/api/rutas/{ruta_id}/estado")
def estado(ruta_id: str, authorization: str = Header(None)):
    u = _usuario(authorization)
    try:
        return logica.estado_servicio(ruta_id, u["id"])
    except KeyError as e:
        raise HTTPException(404, str(e))


@app.post("/api/rutas/{ruta_id}/espera")
def espera(ruta_id: str, d: Espera, authorization: str = Header(None)):
    u = _usuario(authorization)
    try:
        logica.marcar_espera(u["id"], ruta_id, d.paradero, d.estado)
        return logica.estado_servicio(ruta_id, u["id"])
    except KeyError as e:
        raise HTTPException(404, str(e))
    except ValueError as e:
        raise HTTPException(400, str(e))


# ---------- IA: tiempo estimado de llegada ----------
@app.get("/eta")
def tiempo_estimado(distancia_km: float, hora: int, dia_semana: int, paraderos_intermedios: int):
    return {"minutos_estimados": logica.predecir_minutos(distancia_km, hora, dia_semana, paraderos_intermedios)}

# ---------- Vista del conductor ----------
@app.get("/conductor", include_in_schema=False)
def pagina_conductor():
    return FileResponse(WEB / "conductor.html")


@app.get("/api/conductor/{ruta_id}")
def conductor(ruta_id: str, authorization: str = Header(None)):
    if _usuario(authorization)["rol"] != "conductor":
        raise HTTPException(403, "Esta vista es solo para conductores")
    try:
        return logica.vista_conductor(ruta_id)
    except KeyError as e:
        raise HTTPException(404, str(e))
