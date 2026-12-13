# ✏️ SECCIÓN 3 · AGENTE FUNCIONANDO (25 pts) · archivo: p3_herramientas.py
# Herramientas del AEC migrado del n8n. No hay Open-Meteo: el valor está en
# la lista oficial del grupo y en la rúbrica de Google Sheets.
import datetime as dt
import json
import os
import re
from statistics import mean
from typing import Annotated

from langchain_core.tools import tool
from pydantic import Field, StrictFloat

import datos_aec
import motor

Puntaje = Annotated[StrictFloat, Field(ge=0, le=10)]
CORREO = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")

MCP_SERVIDORES = {}
_url_mcp = os.environ.get("MCP_NOTIFICADOR_URL", "").strip()
_header_mcp = os.environ.get("MCP_NOTIFICADOR_HEADER", "").strip()
_token_mcp = os.environ.get("MCP_NOTIFICADOR_TOKEN", "").strip()
if _url_mcp:
    conexion = {"transport": "streamable_http", "url": _url_mcp}
    if _header_mcp and _token_mcp:
        valor = _token_mcp
        if _header_mcp.lower() == "authorization" and not valor.lower().startswith("bearer "):
            valor = f"Bearer {valor}"
        conexion["headers"] = {_header_mcp: valor}
    MCP_SERVIDORES = {"notificador": conexion}
MCP_HERRAMIENTA = os.environ.get("MCP_HERRAMIENTA", "").strip()
RESEND_FROM = os.environ.get("RESEND_FROM", "onboarding@resend.dev").strip()


# ── Google Sheets (servicio externo 1) ───────────────────────────────────────
def _modo_sintetico():
    return os.environ.get("AEC_MODO_SINTETICO", "").strip().lower() in ("1", "true", "si", "sí", "yes")


def _sheets_configurado():
    if _modo_sintetico():
        return False
    return bool(os.environ.get("GOOGLE_SHEETS_ID", "").strip()
                and os.environ.get("GOOGLE_SERVICE_ACCOUNT_JSON", "").strip())


def _sheets_service(readonly=True):
    if not _sheets_configurado():
        return None
    from google.oauth2 import service_account
    from googleapiclient.discovery import build
    scopes = (["https://www.googleapis.com/auth/spreadsheets.readonly"] if readonly
              else ["https://www.googleapis.com/auth/spreadsheets"])
    cred = service_account.Credentials.from_service_account_file(
        os.environ["GOOGLE_SERVICE_ACCOUNT_JSON"], scopes=scopes)
    return build("sheets", "v4", credentials=cred, cache_discovery=False)


def _leer_rango(rango):
    servicio = _sheets_service(readonly=True)
    if servicio is None:
        return None
    res = (servicio.spreadsheets().values()
           .get(spreadsheetId=os.environ["GOOGLE_SHEETS_ID"], range=rango).execute())
    return res.get("values", [])


def _append_sheets(filas):
    servicio = _sheets_service(readonly=False)
    if servicio is None:
        return None
    hoja = os.environ.get("GOOGLE_SHEET_CALIFICACIONES", "Calificaciones_AEC_U4")
    res = (servicio.spreadsheets().values()
           .append(spreadsheetId=os.environ["GOOGLE_SHEETS_ID"], range=f"{hoja}!A1:K1",
                   valueInputOption="RAW", insertDataOption="INSERT_ROWS",
                   body={"values": filas}).execute())
    return res.get("updates", {})


def leer_lista_oficial():
    """Lista de ALU activos del grupo. Se usa ANTES del modelo para validar."""
    if _sheets_configurado():
        try:
            filas = _leer_rango("Lista_Oficial!A1:C200") or []
            if filas:
                enc = [str(x).strip().lower() for x in filas[0]]
                idx_id = enc.index("alumno_id") if "alumno_id" in enc else 1
                idx_est = enc.index("estado") if "estado" in enc else 2
                ids = [str(f[idx_id]).strip().upper() for f in filas[1:]
                       if len(f) > idx_id and str(f[idx_est]).strip().upper() == "ACTIVO"]
                if ids:
                    return ids
        except Exception:
            pass
    return list(datos_aec.LISTA_OFICIAL)


@tool
def leer_banco_preguntas(rubrica_id: str) -> dict:
    """Lee de Banco_Preguntas las preguntas del parcial y la rúbrica maestra
    (Procedimiento 4, Resultado 3, Justificación 3). Úsala SIEMPRE antes de
    calificar; no inventes criterios. Devuelve {preguntas, rubrica_maestra, fuente}."""
    rid = str(rubrica_id or "").strip()
    if not rid:
        return {"error": "rubrica_id vacío"}
    if len(rid) > 80 or not re.fullmatch(r"[A-Za-z0-9._-]+", rid):
        return {"error": "rubrica_id inválido: usa letras, números, punto, guion o guion bajo (máximo 80)"}
    if _sheets_configurado():
        try:
            filas = _leer_rango("Banco_Preguntas!A1:C50") or []
        except Exception as exc:
            return {"error": f"Sheets no disponible: {type(exc).__name__}: {str(exc)[:160]}"}
        if not filas:
            return {"error": "Banco_Preguntas está vacío"}
        enc = [str(x).strip().lower() for x in filas[0]]
        try:
            i_rid, i_pre, i_rub = enc.index("rubrica_id"), enc.index("preguntas"), enc.index("rubrica_evaluacion")
        except ValueError:
            return {"error": f"columnas inesperadas en Banco_Preguntas: {enc}"}
        for fila in filas[1:]:
            if len(fila) > i_rid and str(fila[i_rid]).strip() == rid:
                return {"rubrica_id": rid, "preguntas": str(fila[i_pre]).strip(),
                        "rubrica_maestra": str(fila[i_rub]).strip(), "fuente": "sheets"}
        return {"error": f"No hay fila para la rúbrica {rid} en Banco_Preguntas"}
    if rid != datos_aec.RUBRICA_ID:
        return {"error": f"No existe la rúbrica {rid} en el dataset sintético"}
    return {"rubrica_id": rid, "preguntas": datos_aec.PREGUNTAS,
            "rubrica_maestra": datos_aec.RUBRICA, "fuente": "sintetico"}


@tool
def calcular_puntajes_grupo(evaluaciones: list[dict]) -> dict:
    """Suma los puntos de TODAS las respuestas del grupo en UNA sola llamada
    (Procedimiento 4, Resultado 3, Justificación 3). Úsala para la aritmética;
    nunca sumes mentalmente ni llames a una herramienta por cada respuesta.
    `evaluaciones` = [{id_alumno, ejercicio, criterios:[{criterio,puntaje,max}]}].
    Devuelve {evaluaciones:[{id_alumno,ejercicio,puntaje_preliminar,max_total,
    criterios}], promedio_grupal, total_evaluaciones}."""
    if not isinstance(evaluaciones, list) or not evaluaciones:
        return {"error": "evaluaciones no puede estar vacía"}
    salida = []
    for e in evaluaciones:
        if not isinstance(e, dict):
            return {"error": "cada evaluación debe ser un objeto"}
        alumno = datos_aec._norm_id(e.get("id_alumno"))
        if alumno not in datos_aec.LISTA_OFICIAL:
            return {"error": f"id_alumno inválido o fuera de lista: {e.get('id_alumno')}"}
        try:
            ejercicio = int(e.get("ejercicio", 1))
        except (TypeError, ValueError):
            return {"error": f"ejercicio inválido para {alumno}"}
        if ejercicio not in datos_aec.EJERCICIOS:
            return {"error": f"ejercicio {ejercicio} fuera de 1..5 para {alumno}"}
        criterios = e.get("criterios")
        if not isinstance(criterios, list) or not criterios:
            return {"error": f"criterios inválidos para {alumno}/ejercicio {ejercicio}"}
        total, max_total = 0.0, 0.0
        limpios = []
        for c in criterios:
            if not isinstance(c, dict):
                return {"error": "cada criterio debe ser un objeto"}
            try:
                punto, maximo = float(c["puntaje"]), float(c["max"])
            except (KeyError, TypeError, ValueError):
                return {"error": "cada criterio necesita puntaje y max numéricos"}
            if maximo <= 0 or punto < 0 or punto > maximo:
                return {"error": f"puntaje inválido en {c.get('criterio')}: {punto}/{maximo}"}
            total += punto
            max_total += maximo
            limpios.append({"criterio": str(c.get("criterio", "")), "puntaje": punto, "max": maximo})
        if max_total > 10:
            return {"error": f"max_total={max_total}: la rúbrica del AEC suma 10"}
        salida.append({"id_alumno": alumno, "ejercicio": ejercicio,
                       "puntaje_preliminar": round(total, 2), "max_total": round(max_total, 2),
                       "criterios": limpios})
    return {"evaluaciones": salida,
            "promedio_grupal": round(mean(x["puntaje_preliminar"] for x in salida), 2),
            "total_evaluaciones": len(salida)}


@tool
def detectar_patrones_error(evaluaciones: list[dict]) -> dict:
    """Analiza las evaluaciones del grupo y devuelve el promedio, los criterios
    más débiles y la evidencia. `evaluaciones` = [{id_alumno, puntaje_preliminar,
    criterios:[{criterio,puntaje,max}], requiere_revision_docente}].
    Úsala para la analítica grupal; no vuelve a calificar."""
    if not isinstance(evaluaciones, list) or not evaluaciones:
        return {"error": "evaluaciones no puede estar vacía"}
    limpias = []
    for e in evaluaciones:
        if not isinstance(e, dict):
            return {"error": "cada evaluación debe ser un objeto"}
        alumno = datos_aec._norm_id(e.get("id_alumno"))
        if alumno not in datos_aec.LISTA_OFICIAL:
            return {"error": f"id_alumno inválido o fuera de lista: {e.get('id_alumno')}"}
        criterios = e.get("criterios")
        if not isinstance(criterios, list) or not criterios:
            return {"error": f"criterios inválidos para {alumno}"}
        for c in criterios:
            if not isinstance(c, dict) or "criterio" not in c or "puntaje" not in c or "max" not in c:
                return {"error": f"criterio incompleto para {alumno}"}
            if not isinstance(c["puntaje"], (int, float)) or not isinstance(c["max"], (int, float)) or c["max"] <= 0:
                return {"error": f"puntaje/max inválidos para {alumno}/{c.get('criterio')}"}
        total = sum(float(c["puntaje"]) for c in criterios)
        max_total = sum(float(c["max"]) for c in criterios)
        if max_total > 10 or not 0 <= total <= 10:
            return {"error": f"puntaje fuera de 0..10 para {alumno}: {total}/{max_total}"}
        limpias.append({"id_alumno": alumno, "puntaje_preliminar": total,
                        "criterios": criterios,
                        "requiere_revision_docente": bool(e.get("requiere_revision_docente", False))})
    por_criterio = {}
    for e in limpias:
        for c in e["criterios"]:
            nombre = str(c["criterio"]).strip()
            por_criterio.setdefault(nombre, []).append(round(float(c["puntaje"]) / float(c["max"]) * 100, 1))
    resumen = [{"criterio": k, "promedio_pct": round(mean(v), 1), "n": len(v)}
               for k, v in por_criterio.items()]
    resumen.sort(key=lambda x: x["promedio_pct"])
    debiles = [x["criterio"] for x in resumen if x["promedio_pct"] < 80][:3]
    promedio = round(mean(e["puntaje_preliminar"] for e in limpias), 2)
    return {"promedio_grupal": promedio, "top_3_debiles": debiles,
            "por_criterio": resumen, "total_evaluaciones": len(limpias),
            "requiere_revision": sum(1 for e in limpias if e["requiere_revision_docente"])}


@tool
def registrar_calificacion_preliminar(rubrica_id: str, grupo_id: str, evaluaciones: list[dict], analitica: dict) -> dict:
    """Registra la calificación PRELIMINAR aprobada en Calificaciones_AEC_U4.
    Es nivel 3: solo después de la aprobación humana. Hace append de UNA fila
    por grupo; nunca update ni delete. Es idempotente por (grupo, fecha, rúbrica)."""
    payload = datos_aec.PAYLOAD_ACTUAL
    if not payload:
        return {"error": "no hay payload cargado; usa cargar_payload antes de registrar"}
    rid = str(rubrica_id or "").strip()
    grupo = str(grupo_id or "").strip()
    if rid != payload.get("rubrica_id") or grupo != payload.get("nombre_grupo"):
        return {"error": "rubrica_id o grupo no coinciden con el payload normalizado"}
    if not isinstance(evaluaciones, list) or not evaluaciones:
        return {"error": "evaluaciones no puede estar vacía"}
    if not isinstance(analitica, dict) or not analitica:
        return {"error": "analitica no puede estar vacía"}
    if datos_aec.ya_registrado(grupo, payload["fecha_parcial"], rid):
        return {"ok": True, "registrados": 0, "duplicado": True, "destino": "sin_cambios"}
    fila = [dt.datetime.now(dt.timezone.utc).isoformat(), grupo, payload["fecha_parcial"],
            payload["correo_docente"], rid, payload["total_alumnos"], payload["validacion_lista"],
            json.dumps({"evaluaciones": evaluaciones}, ensure_ascii=False),
            json.dumps(analitica, ensure_ascii=False), "APROBADO", ""]
    if _sheets_configurado():
        try:
            updates = _append_sheets([fila])
        except Exception as exc:
            return {"error": f"Sheets append falló: {type(exc).__name__}: {str(exc)[:160]}"}
        destino = "sheets"
        actualizadas = (updates or {}).get("updatedRows", 1)
    else:
        destino, actualizadas = "memoria", 1
    datos_aec.marcar_registrado(grupo, payload["fecha_parcial"], rid)
    datos_aec.REGISTROS.append({"grupo": grupo, "fecha_parcial": payload["fecha_parcial"],
                                "rubrica_id": rid, "total_alumnos": payload["total_alumnos"],
                                "validacion_lista": payload["validacion_lista"]})
    return {"ok": True, "registrados": 1, "duplicado": False, "destino": destino, "actualizadas": actualizadas}


@tool
def notificar_docente(destinatario: str, asunto: str, cuerpo: str) -> dict:
    """Notifica a la docente registrada por el MCP de Resend y deja el intento en
    SALIDA. Es nivel 3: solo después de aprobación humana. Valida que el
    destinatario sea DOCENTE_EMAIL; no envía a alumnos ni a terceros."""
    destino = str(destinatario or "").strip()
    if not CORREO.match(destino):
        return {"error": f"destinatario inválido: {destinatario!r}"}
    if destino.lower() != datos_aec.docente_email().lower():
        return {"error": "el destinatario no es la docente registrada"}
    if not str(asunto or "").strip() or not str(cuerpo or "").strip():
        return {"error": "asunto y cuerpo no pueden estar vacíos"}
    if len(str(cuerpo)) > 4000:
        return {"error": "cuerpo demasiado largo (máximo 4000)"}
    if not MCP_SERVIDORES:
        return {"error": "MCP no configurado; no se inventa un envío"}
    if not MCP_HERRAMIENTA:
        return {"error": "MCP_HERRAMIENTA vacía; falta el nombre de la tool de envío"}
    r = motor.llamar_mcp(MCP_SERVIDORES, MCP_HERRAMIENTA,
                         {"from": RESEND_FROM, "to": [destino],
                          "subject": str(asunto).strip(), "text": str(cuerpo).strip()},
                         timeout=60, intentos=2)
    ahora = dt.datetime.now(dt.timezone.utc).isoformat()
    texto = str(r.get("texto", ""))
    fallo_api = ("Email failed to send" in texto or '"statusCode": 403' in texto
                 or '"statusCode":403' in texto or '"name": "validation_error"' in texto)
    if not r.get("ok") or fallo_api:
        datos_aec.SALIDA.append({"para": destino, "asunto": str(asunto).strip(),
                                 "cuerpo": str(cuerpo).strip(), "canal": "resend-mcp",
                                 "enviado": False, "error": (r.get("error") or texto)[:500],
                                 "timestamp": ahora})
        return {"error": f"Resend MCP falló: {(r.get('error') or texto)[:300]}"}
    datos_aec.SALIDA.append({"para": destino, "asunto": str(asunto).strip(),
                             "cuerpo": str(cuerpo).strip(), "canal": "resend-mcp",
                             "enviado": True, "respuesta": texto[:500], "timestamp": ahora})
    return {"enviado": True, "canal": "resend-mcp", "para": destino,
            "respuesta": texto[:500]}

HERRAMIENTAS = [leer_banco_preguntas, calcular_puntajes_grupo, detectar_patrones_error,
                registrar_calificacion_preliminar, notificar_docente]
TIER = {"leer_banco_preguntas": 1, "calcular_puntajes_grupo": 1,
        "detectar_patrones_error": 1, "registrar_calificacion_preliminar": 3,
        "notificar_docente": 3}
TIPO = {"leer_banco_preguntas": "API", "calcular_puntajes_grupo": "propia",
        "detectar_patrones_error": "propia", "registrar_calificacion_preliminar": "API",
        "notificar_docente": "MCP"}
SERVICIOS = [
    {"nombre": "Google Sheets · Banco_Preguntas / Lista_Oficial / Calificaciones_AEC_U4", "tipo": "API",
     "url": "https://sheets.googleapis.com",
     "para": "Leer rúbrica y lista oficial; append de la calificación aprobada."},
    {"nombre": "MCP en línea · notificador/calendario", "tipo": "MCP", "url": _url_mcp,
     "para": "Notificar a la docente y agendar la revisión de 48 h."},
]
ENTRADAS_MALAS = {
    "leer_banco_preguntas": [{"rubrica_id": ""}, {"rubrica_id": None}, {"rubrica_id": "x" * 300}],
    "calcular_puntajes_grupo": [{"evaluaciones": []},
                                 {"evaluaciones": [{"id_alumno": "ALU-999", "ejercicio": 1, "criterios": []}]},
                                 {"evaluaciones": [{"id_alumno": "ALU-001", "ejercicio": 1,
                                                    "criterios": [{"criterio": "Procedimiento", "puntaje": 5, "max": 4}]}]}],
    "detectar_patrones_error": [{"evaluaciones": []}, {"evaluaciones": [{"id_alumno": "ALU-999", "criterios": []}]}],
    "registrar_calificacion_preliminar": [{"rubrica_id": "", "grupo_id": "", "evaluaciones": [], "analitica": {}}],
    "notificar_docente": [{"destinatario": "no-es-correo", "asunto": "x", "cuerpo": "y"},
                          {"destinatario": "director@externo.example", "asunto": "x", "cuerpo": "y"}],
}
