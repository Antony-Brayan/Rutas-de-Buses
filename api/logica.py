"""Lógica del MVP: usuarios, búsqueda, simulación del bus, IA de tiempo estimado y estado del servicio.
No depende de FastAPI, así se puede probar por separado."""
import hashlib
import math
import secrets
import sqlite3
import sys
import time
from datetime import datetime
from pathlib import Path

import joblib
import pandas as pd

from api.datos_rutas import RUTAS

BASE = Path(__file__).resolve().parent.parent
DB = BASE / "data" / "app.db"
MODELO_PATH = BASE / "models" / "eta.pkl"
CLAVE_CONDUCTOR = "admin"  # contraseña obligatoria para cuentas de conductor

DURACION_VUELTA_SEG = 240  # simulación acelerada: el bus recorre toda la ruta en 4 minutos


# ---------------- Base de datos ----------------
ESQUEMA = """
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL, apellido TEXT NOT NULL, fecha_nacimiento TEXT,
            correo TEXT UNIQUE NOT NULL, sal TEXT NOT NULL, clave_hash TEXT NOT NULL,
            rol TEXT NOT NULL DEFAULT 'pasajero');
        CREATE TABLE IF NOT EXISTS sesiones (
            token TEXT PRIMARY KEY, usuario_id INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS esperas (
            usuario_id INTEGER NOT NULL, ruta TEXT NOT NULL, paradero INTEGER NOT NULL,
            estado TEXT NOT NULL, PRIMARY KEY (usuario_id, ruta));
"""


def conectar():
    DB.parent.mkdir(exist_ok=True)
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    con.executescript(ESQUEMA)  # crea las tablas si no existen
    return con


def iniciar_bd():
    con = conectar()
    cols = [r["name"] for r in con.execute("PRAGMA table_info(usuarios)")]
    if "rol" not in cols:  # migración: bases creadas antes de existir el tipo de cuenta
        con.execute("ALTER TABLE usuarios ADD COLUMN rol TEXT NOT NULL DEFAULT 'pasajero'")
    con.commit()
    con.close()


# ---------------- Usuarios (RF1, RF2, RNF3) ----------------
def _hash(clave, sal):
    # La contraseña nunca se guarda en texto plano (requisito no funcional 3)
    return hashlib.pbkdf2_hmac("sha256", clave.encode(), bytes.fromhex(sal), 100_000).hex()


def registrar(nombre, apellido, fecha_nacimiento, correo, clave, rol="pasajero"):
    correo = correo.strip().lower()
    if rol not in ("pasajero", "conductor"):
        raise ValueError("Tipo de cuenta no válido")
    if not nombre.strip() or not apellido.strip():
        raise ValueError("Nombre y apellido son obligatorios")
    if "@" not in correo or "." not in correo.split("@")[-1]:
        raise ValueError("Correo electrónico no válido")
    if rol == "conductor" and clave != CLAVE_CONDUCTOR:
        raise ValueError("La contraseña de conductor es incorrecta")
    if not clave:
        raise ValueError("Escribe una contraseña")
    sal = secrets.token_hex(16)
    try:
        with conectar() as con:
            con.execute(
                "INSERT INTO usuarios (nombre, apellido, fecha_nacimiento, correo, sal, clave_hash, rol) VALUES (?,?,?,?,?,?,?)",
                (nombre.strip(), apellido.strip(), fecha_nacimiento, correo, sal, _hash(clave, sal), rol))
    except sqlite3.IntegrityError:
        raise ValueError("Ese correo ya está registrado")
    return iniciar_sesion(correo, clave)


def iniciar_sesion(correo, clave, rol=None):
    with conectar() as con:
        u = con.execute("SELECT * FROM usuarios WHERE correo = ?", (correo.strip().lower(),)).fetchone()
        if not u or _hash(clave, u["sal"]) != u["clave_hash"]:
            raise ValueError("Correo o contraseña incorrectos")
        if rol and u["rol"] != rol:
            raise ValueError("Esta cuenta no es de conductor" if rol == "conductor" else "Esta cuenta no es de pasajero")
        token = secrets.token_hex(24)
        con.execute("INSERT INTO sesiones (token, usuario_id) VALUES (?, ?)", (token, u["id"]))
    return {"token": token, "usuario": {"nombre": u["nombre"], "apellido": u["apellido"],
                                        "correo": u["correo"], "rol": u["rol"]}}


def usuario_por_token(token):
    if not token:
        return None
    with conectar() as con:
        return con.execute(
            "SELECT u.* FROM sesiones s JOIN usuarios u ON u.id = s.usuario_id WHERE s.token = ?",
            (token,)).fetchone()


def cerrar_sesion(token):
    with conectar() as con:
        con.execute("DELETE FROM sesiones WHERE token = ?", (token,))


# ---------------- Rutas (RF3) ----------------
def _normalizar(texto):
    reemplazos = str.maketrans("áéíóúü", "aeiouu")
    return texto.lower().translate(reemplazos)


def buscar_rutas(texto=""):
    q = _normalizar(texto.strip())
    resultado = []
    for r in RUTAS.values():
        campos = [r["id"], r["nombre"], r["origen"], r["destino"]] + [p["nombre"] for p in r["paraderos"]]
        if not q or any(q in _normalizar(c) for c in campos):
            resultado.append({k: r[k] for k in ("id", "nombre", "origen", "destino", "color")})
    return resultado


# ---------------- Geometría ----------------
def distancia_km(a, b):
    R = 6371
    la1, la2 = math.radians(a["lat"]), math.radians(b["lat"])
    dla, dlo = la2 - la1, math.radians(b["lng"] - a["lng"])
    h = math.sin(dla / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin(dlo / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))


def _acumuladas(paraderos):
    acum = [0.0]
    for i in range(1, len(paraderos)):
        acum.append(acum[-1] + distancia_km(paraderos[i - 1], paraderos[i]))
    return acum


# ---------------- IA de tiempo estimado ----------------
_modelo = None


def modelo():
    global _modelo
    if _modelo is None:
        if not MODELO_PATH.exists():
            sys.path.insert(0, str(BASE))
            from entrenar_modelo import entrenar
            entrenar()
        _modelo = joblib.load(MODELO_PATH)
    return _modelo


def predecir_minutos(dist_km, hora, dia_semana, paraderos_intermedios):
    datos = pd.DataFrame([{"distancia_km": dist_km, "hora": hora, "dia_semana": dia_semana,
                           "paraderos_intermedios": paraderos_intermedios}])
    return max(1.0, round(float(modelo().predict(datos)[0]), 1))


def predecir_varios(filas):
    if not filas:
        return []
    pred = modelo().predict(pd.DataFrame(filas))
    return [max(1.0, round(float(p), 1)) for p in pred]


# ---------------- Seguimiento en tiempo real (RF4, RF5) ----------------
def posicion_bus(ruta, ahora=None):
    """Simula la ubicación GPS del bus: avanza por la ruta y vuelve a empezar."""
    ahora = time.time() if ahora is None else ahora
    paraderos = ruta["paraderos"]
    acum = _acumuladas(paraderos)
    total = acum[-1]
    recorrido = (ahora % DURACION_VUELTA_SEG) / DURACION_VUELTA_SEG * total
    for i in range(1, len(paraderos)):
        if recorrido <= acum[i]:
            tramo = acum[i] - acum[i - 1]
            f = (recorrido - acum[i - 1]) / tramo if tramo else 0
            a, b = paraderos[i - 1], paraderos[i]
            return {"lat": a["lat"] + (b["lat"] - a["lat"]) * f,
                    "lng": a["lng"] + (b["lng"] - a["lng"]) * f,
                    "recorrido_km": recorrido, "siguiente": i}
    ult = paraderos[-1]
    return {"lat": ult["lat"], "lng": ult["lng"], "recorrido_km": total, "siguiente": len(paraderos) - 1}


def seguimiento(ruta_id, ahora=None):
    ruta = RUTAS.get(ruta_id)
    if not ruta:
        raise KeyError("Ruta no encontrada")
    fecha = datetime.now()
    bus = posicion_bus(ruta, ahora)
    acum = _acumuladas(ruta["paraderos"])
    sig = bus["siguiente"]

    filas, indices = [], []
    for i, p in enumerate(ruta["paraderos"]):
        if i >= sig:
            dist = max(0.05, acum[i] - bus["recorrido_km"])
            filas.append({"distancia_km": dist, "hora": fecha.hour, "dia_semana": fecha.weekday(),
                          "paraderos_intermedios": i - sig})
            indices.append(i)
    minutos = dict(zip(indices, predecir_varios(filas)))

    paraderos = []
    for i, p in enumerate(ruta["paraderos"]):
        pasado = i < sig
        paraderos.append({
            "indice": i, "nombre": p["nombre"], "lat": p["lat"], "lng": p["lng"],
            "pasado": pasado,
            "distancia_km": None if pasado else round(max(0.0, acum[i] - bus["recorrido_km"]), 2),
            "minutos_estimados": None if pasado else minutos[i],
        })
    destino = paraderos[-1]
    return {
        "ruta": {k: ruta[k] for k in ("id", "nombre", "origen", "destino", "color")},
        "bus": {"lat": bus["lat"], "lng": bus["lng"], "estado": "En ruta"},
        "proximo_paradero": paraderos[sig],
        "distancia_restante_km": destino["distancia_km"],
        "tiempo_restante_min": destino["minutos_estimados"],
        "paraderos": paraderos,
        "actualizado": fecha.strftime("%H:%M:%S"),
    }


# ---------------- Estado del servicio (RF6) ----------------
ESTADOS = ("confirmado", "pendiente", "cancelado")


def _base_simulada(ruta_id, i):
    # Otros pasajeros simulados para que el mapa no se vea vacío en la demo
    semilla = sum(map(ord, ruta_id)) * 31 + i * 17 + datetime.now().hour
    return {"confirmado": semilla % 6, "pendiente": (semilla // 3) % 4, "cancelado": (semilla // 7) % 2}


def marcar_espera(usuario_id, ruta_id, paradero, estado):
    if ruta_id not in RUTAS:
        raise KeyError("Ruta no encontrada")
    if estado not in ESTADOS:
        raise ValueError("Estado no válido")
    if not 0 <= paradero < len(RUTAS[ruta_id]["paraderos"]):
        raise ValueError("Paradero no válido")
    with conectar() as con:
        con.execute("INSERT OR REPLACE INTO esperas (usuario_id, ruta, paradero, estado) VALUES (?,?,?,?)",
                    (usuario_id, ruta_id, paradero, estado))


def estado_servicio(ruta_id, usuario_id=None):
    ruta = RUTAS.get(ruta_id)
    if not ruta:
        raise KeyError("Ruta no encontrada")
    with conectar() as con:
        filas = con.execute("SELECT usuario_id, paradero, estado FROM esperas WHERE ruta = ?", (ruta_id,)).fetchall()
    resultado, mio = [], None
    for i, p in enumerate(ruta["paraderos"]):
        conteo = _base_simulada(ruta_id, i)
        for f in filas:
            if f["paradero"] == i:
                conteo[f["estado"]] += 1
                if f["usuario_id"] == usuario_id:
                    mio = {"paradero": i, "estado": f["estado"]}
        if conteo["confirmado"] >= max(conteo["pendiente"], conteo["cancelado"]) and conteo["confirmado"] > 0:
            color = "verde"
        elif conteo["pendiente"] >= conteo["cancelado"] and conteo["pendiente"] > 0:
            color = "amarillo"
        elif conteo["cancelado"] > 0:
            color = "rojo"
        else:
            color = "gris"
        resultado.append({"indice": i, "nombre": p["nombre"], "conteo": conteo, "color": color})
    return {"ruta": ruta_id, "paraderos": resultado, "mi_espera": mio}


# ---------------- Vista del conductor ----------------
def vista_conductor(ruta_id, ahora=None):
    """Pasajeros esperando en cada paradero, para el panel del conductor.
    Solo muestra cantidades, nunca nombres ni datos personales."""
    seg = seguimiento(ruta_id, ahora)
    est = estado_servicio(ruta_id)
    sig = seg["proximo_paradero"]["indice"]
    paraderos = []
    for p_seg, p_est in zip(seg["paraderos"], est["paraderos"]):
        c = p_est["conteo"]
        paraderos.append({
            "indice": p_seg["indice"],
            "nombre": p_seg["nombre"],
            "pasado": p_seg["pasado"],
            "es_proximo": p_seg["indice"] == sig,
            "minutos_estimados": p_seg["minutos_estimados"],
            "esperando": c["confirmado"] + c["pendiente"],
            "confirmados": c["confirmado"],
            "pendientes": c["pendiente"],
            "cancelados": c["cancelado"],
            "color": p_est["color"],
        })
    total = sum(p["esperando"] for p in paraderos if not p["pasado"])
    return {
        "ruta": seg["ruta"],
        "bus": seg["bus"],
        "proximo_indice": sig,
        "total_esperando": total,
        "paraderos": paraderos,
        "actualizado": seg["actualizado"],
    }
