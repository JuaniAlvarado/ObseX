"""Equipos y vehículos (los activos con QR): el código, la lista, el alta o la corrección, la baja, el estado de cada uno
para las páginas de equipos y flota, y el informe que ve quien escanea el QR.

La lista pública (/api/equipos) y el informe del QR los ve cualquiera: llevan solo lo necesario para elegir el activo y
saber si se puede usar. Responsable, kilómetros y vencimientos salen solo en `estado_activos`, que pide revisor.
"""
import json
import re
from datetime import date

from ..bd import equipos as bd_equipos, observaciones as bd_observaciones
from ..bd.conexion import ahora, conexion
from .errores import Rechazo

EQ_OK = re.compile(r"^[A-Z0-9][A-Z0-9_-]{0,23}$")
FECHA_OK = re.compile(r"^\d{4}-\d{2}-\d{2}$")
TIPOS_EQUIPO = ("bomba_centrifuga", "compresor", "tanque", "tablero", "otro")
TIPOS_VEHICULO = ("camioneta", "camion", "utilitario", "automovil", "maquinaria_vial", "otro")
NOMBRE_TIPO_VEHICULO = {"camioneta": "Camioneta", "camion": "Camión", "utilitario": "Utilitario", "automovil": "Automóvil",
                        "maquinaria_vial": "Máquina vial", "otro": "Vehículo"}
PUBLICOS = ("codigo", "nombre", "tipo", "ubicacion", "clase", "marca", "modelo", "anio", "fuera_servicio")
DIAS_AVISO = 30   # "vence pronto": menos de un mes


def normalizar_codigo(texto):
    """El código en mayúsculas si es válido (letras, números, guion o guion bajo, hasta 24 caracteres); si no, None."""
    cod = (texto or "").strip().upper()
    return cod if EQ_OK.match(cod) else None


def normalizar_patente(texto):
    """La patente sin espacios ni puntos ('AB 123 CD' → 'AB123CD'), o None si no sirve como código."""
    return normalizar_codigo(re.sub(r"[\s.]", "", texto or ""))


def publico(activo):
    return {k: activo.get(k) for k in PUBLICOS}


def listar(clase=None):
    with conexion() as c:
        activos = bd_equipos.listar(c, clase)
    return [publico(a) for a in activos]


def _texto(cuerpo, clave, largo=90):
    return str(cuerpo.get(clave) or "").strip()[:largo] or None


def _fecha(cuerpo, clave, nombre):
    v = str(cuerpo.get(clave) or "").strip()
    if not v:
        return None
    try:
        if not FECHA_OK.match(v):
            raise ValueError
        date.fromisoformat(v)
    except ValueError:
        raise Rechazo(400, f"Fecha inválida en {nombre}: usá AAAA-MM-DD") from None
    return v


def _entero(cuerpo, clave, nombre, minimo, maximo):
    v = cuerpo.get(clave)
    if v in (None, ""):
        return None
    if isinstance(v, bool):
        raise Rechazo(400, f"{nombre} tiene que ser un número")
    if isinstance(v, float):
        if not v.is_integer():
            raise Rechazo(400, f"{nombre} tiene que ser un número entero")
        v = int(v)
    t = str(v).strip()
    # "84.200" se acepta como separador de miles; "15800.5" o "15800,5" (con decimales) se rechazan, no se multiplican
    if re.fullmatch(r"\d{1,3}(\.\d{3})+", t):
        t = t.replace(".", "")
    try:
        n = int(t)
    except ValueError:
        raise Rechazo(400, f"{nombre} tiene que ser un número") from None
    if not minimo <= n <= maximo:
        raise Rechazo(400, f"{nombre} fuera de rango ({minimo} a {maximo})")
    return n


def _si_no(v):
    """true/false de JSON, o "1"/"0", "true"/"false", "si"/"no" de un formulario: un "false" de texto no marca nada."""
    if isinstance(v, str):
        return v.strip().lower() in ("1", "true", "si", "sí", "on")
    return bool(v)


def guardar(cuerpo):
    """Alta o corrección de un equipo o de un vehículo. Devuelve el código guardado."""
    vehiculo = cuerpo.get("clase") == "vehiculo"
    codigo = normalizar_patente(cuerpo.get("codigo")) if vehiculo else normalizar_codigo(cuerpo.get("codigo"))
    if not codigo:
        raise Rechazo(400, ("Patente inválida: letras y números, sin símbolos" if vehiculo else
                            "Código inválido: letras, números, guion o guion bajo, hasta 24 caracteres"))
    tipos = TIPOS_VEHICULO if vehiculo else TIPOS_EQUIPO
    tipo = cuerpo.get("tipo") if cuerpo.get("tipo") in tipos else "otro"
    datos = {
        "codigo": codigo, "tipo": tipo, "clase": "vehiculo" if vehiculo else "equipo",
        "nombre": _texto(cuerpo, "nombre"), "ubicacion": _texto(cuerpo, "ubicacion"),
        "marca": _texto(cuerpo, "marca", 40), "modelo": _texto(cuerpo, "modelo", 60),
        "anio": _entero(cuerpo, "anio", "El año", 1950, date.today().year + 1),
        "km": _entero(cuerpo, "km", "El kilometraje", 0, 9_999_999),
        "responsable": _texto(cuerpo, "responsable", 60),
        "revision_vence": _fecha(cuerpo, "revision_vence", "VTV / RTO"),
        "seguro_vence": _fecha(cuerpo, "seguro_vence", "seguro"),
        "service_vence": _fecha(cuerpo, "service_vence", "service"),
        "fuera_servicio": _si_no(cuerpo.get("fuera_servicio")),
    }
    if vehiculo and not datos["nombre"]:
        partes = [NOMBRE_TIPO_VEHICULO[tipo], datos["marca"], datos["modelo"], codigo]
        datos["nombre"] = " ".join(p for p in partes if p)[:90]
    if not datos["nombre"]:
        raise Rechazo(400, "Falta el nombre")
    with conexion() as c:
        previo = bd_equipos.uno(c, codigo)
        # un alta ("nuevo": true) nunca pisa un activo que ya existe, y una corrección no cambia un equipo en vehículo
        if previo and cuerpo.get("nuevo"):
            raise Rechazo(409, f"Ya existe {'un vehículo' if previo['clase'] == 'vehiculo' else 'un equipo'} con el código {codigo}")
        if previo and previo["clase"] != datos["clase"]:
            raise Rechazo(409, f"{codigo} ya está cargado como {'vehículo' if previo['clase'] == 'vehiculo' else 'equipo'}")
        bd_equipos.guardar(c, datos, ahora())
    return codigo


def borrar(codigo):
    codigo = (codigo or "").strip().upper()
    with conexion() as c:
        if not bd_equipos.borrar(c, codigo):
            raise Rechazo(404, "No existe")
    return codigo


def vencimiento(fecha, hoy=None):
    """'vencido', 'pronto' (menos de DIAS_AVISO días) u 'ok'; None si no hay fecha."""
    if not fecha:
        return None
    hoy = hoy or date.today()
    dias = (date.fromisoformat(fecha) - hoy).days
    return "vencido" if dias < 0 else ("pronto" if dias <= DIAS_AVISO else "ok")


def _resumen_fichas(filas):
    # "simuladas": las fichas armadas en modo de prueba, para que los informes de flota y de equipos lo rotulen (regla 1)
    tot = {"total": 0, "en_revision": 0, "abiertas": 0, "resueltas": 0, "urgentes_abiertas": 0, "simuladas": 0, "ultima": None}
    for f in filas:
        if f["estado"] == "descartada":
            continue
        fin = json.loads(f["datos_final"])
        est = "resuelta" if f["resuelta_en"] else ("en_revision" if f["estado"] == "pendiente" else "revisada")
        tot["total"] += 1
        tot["en_revision"] += est == "en_revision"
        tot["resueltas"] += est == "resuelta"
        tot["abiertas"] += est != "resuelta"
        tot["urgentes_abiertas"] += bool(fin["urgente_ahora"]) and est != "resuelta"
        tot["simuladas"] += f["modo_registro"] == "simulado"
        tot["ultima"] = max(tot["ultima"] or "", f["recibido"] or "") or None
    return tot


def estado_activos(clase=None):
    """Para las páginas de equipos y flota (revisor): todos los datos de cada activo, sus fichas abiertas y los vencimientos."""
    hoy = date.today()
    salida = []
    with conexion() as c:
        for a in bd_equipos.listar(c, clase):
            fichas = _resumen_fichas(bd_observaciones.de_equipo(c, a["codigo"]))
            venc = {k: vencimiento(a[k], hoy) for k in ("revision_vence", "seguro_vence", "service_vence")}
            if a["fuera_servicio"]:
                situacion = "fuera_servicio"
            elif fichas["urgentes_abiertas"] or fichas["abiertas"] or "vencido" in venc.values():
                situacion = "atencion"
            else:
                situacion = "operativo"
            salida.append(dict(a, fichas=fichas, vencimientos=venc, situacion=situacion))
    return salida


def informe(codigo):
    """Lo que ve quien escanea el QR: las condiciones registradas en ese activo. Sin nombres de personas."""
    codigo = (codigo or "").strip().upper()
    with conexion() as c:
        eq = bd_equipos.uno(c, codigo)
        filas = bd_observaciones.de_equipo(c, codigo)
    if not eq and not filas:
        raise Rechazo(404, "Equipo no encontrado")
    items = []
    tot = {"total": 0, "en_revision": 0, "abiertas": 0, "resueltas": 0, "urgentes_abiertas": 0}
    for f in filas:
        if f["estado"] == "descartada":
            continue
        fin = json.loads(f["datos_final"])
        est = "resuelta" if f["resuelta_en"] else ("en_revision" if f["estado"] == "pendiente" else "revisada")
        tot["total"] += 1
        tot["en_revision"] += est == "en_revision"
        tot["resueltas"] += est == "resuelta"
        tot["abiertas"] += est != "resuelta"
        tot["urgentes_abiertas"] += bool(fin["urgente_ahora"]) and est != "resuelta"
        items.append({"resumen": fin["resumen"], "prioridad": fin["prioridad_sugerida"], "urgente": bool(fin["urgente_ahora"]),
                      "estado": est, "recibido": f["recibido"], "resuelta_en": f["resuelta_en"]})
    vacio = {"codigo": codigo, "nombre": None, "tipo": None, "ubicacion": None, "clase": "equipo", "marca": None,
             "modelo": None, "anio": None, "fuera_servicio": False}
    return {"equipo": publico(eq) if eq else vacio, "registrado": bool(eq), "items": items, "totales": tot}
