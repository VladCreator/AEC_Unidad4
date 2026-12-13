"""Datos sintéticos del AEC para el contrato del workflow n8n.

- Grupo Bioquímica, 20 alumnos en Lista_Oficial (ALU-001…ALU-020).
- 5 ejercicios; el piloto usa 3 alumnos (15 respuestas) y la carga completa 20×5.
- `cargar_payload` limpia `\\r\\n`, parsea JSON sucio, anonimiza IDs, valida
  contra la lista oficial y cuenta alumnos únicos (no respuestas).
- No hay nombres, correos de alumnos ni datos reales.
"""

import copy
import json
import os
import re

GRUPO = "Bioquimica"
RUBRICA_ID = "Bioquimica"
EJERCICIOS = tuple(range(1, 6))
LISTA_OFICIAL = [f"ALU-{i:03d}" for i in range(1, 21)]
PILOTO = ["ALU-001", "ALU-002", "ALU-003"]
SEED = 42

DOCENTE = {"email": os.environ.get("DOCENTE_EMAIL", "docente@aec.example")}

PREGUNTAS = (
    "1. Diferencia entre enlaces covalentes y no covalentes en las proteínas. "
    "2. Función del sitio activo de una enzima. "
    "3. Papel del ATP y del NAD+ en el metabolismo. "
    "4. Diferencias estructurales entre ADN y ARN y su relación con su función. "
    "5. Importancia de los sistemas amortiguadores (buffers) en el pH biológico."
)
RUBRICA = (
    "Rúbrica por pregunta (10 pts):\n"
    "- Procedimiento (4 pts): muestra los pasos o el razonamiento científico, aunque el resultado final falle.\n"
    "- Resultado (3 pts): el resultado final es correcto.\n"
    "- Justificación (3 pts): explica por qué su procedimiento es válido.\n"
    "Total: 10 puntos. Contexto Cerrado: solo esta rúbrica; no se inventan criterios."
)

#Respuestas sintéticas nuevas (no se copian las 15 respuestas del pinData de U3).
_RESPUESTAS = {
    1: {
        "correcta": "Los enlaces covalentes (por ejemplo el peptídico) son fuertes y mantienen la secuencia; los no covalentes (puentes de hidrógeno, interacciones hidrofóbicas) son más débiles y reversibles, y permiten el plegamiento y la flexibilidad de la proteína.",
        "parcial": "Los covalentes son los enlaces fuertes de la proteína y los no covalentes son los débiles, pero no explico qué papel tiene cada uno en la estructura.",
        "incorrecta": "Los covalentes unen los aminoácidos y los no covalentes forman la membrana celular; por eso la proteína queda rígida y no cambia de forma.",
    },
    2: {
        "correcta": "El sitio activo es la región donde se une el sustrato; la enzima lo acomoda y baja la energía de activación, acelera la reacción y queda intacta para reutilizarse.",
        "parcial": "Es la parte de la enzima donde entra el sustrato y hace que la reacción vaya más rápido, aunque no explico cómo se conserva la enzima.",
        "incorrecta": "Es la zona que se destruye cuando choca con el sustrato para liberar la energía que necesita la célula.",
    },
    3: {
        "correcta": "El ATP transfiere energía al romper sus enlaces fosfato; el NAD+ transporta electrones desde los nutrientes hacia la cadena respiratoria, donde se produce más ATP.",
        "parcial": "El ATP guarda energía y el NAD+ también participa en el metabolismo, pero no distingo bien sus funciones.",
        "incorrecta": "El ATP y el NAD+ son lo mismo: dos nombres para la molécula que guarda energía en la célula.",
    },
    4: {
        "correcta": "El ADN tiene desoxirribosa, timina y doble cadena, lo que lo hace estable para guardar la información; el ARN tiene ribosa, uracilo y una cadena, adecuado para copiar y sintetizar proteínas.",
        "parcial": "El ADN guarda la información y el ARN la copia, pero no recuerdo bien las diferencias de azúcar, base y número de cadenas.",
        "incorrecta": "El ADN tiene uracilo y una sola cadena para salir del núcleo; el ARN tiene timina y doble cadena para guardar los genes.",
    },
    5: {
        "correcta": "Los amortiguadores captan o liberan protones H+ para evitar cambios bruscos de pH; así conservan las cargas de las proteínas y evitan su desnaturalización.",
        "parcial": "Los buffers mantienen el pH estable para que las enzimas funcionen, aunque no explico el mecanismo de captura de protones.",
        "incorrecta": "Los buffers hacen que la sangre tenga siempre pH 7.0 exacto y que las enzimas no se desnaturalicen.",
    },
}

ALUMNOS = {}
SALIDA = []
REGISTROS = []
PAYLOAD_ACTUAL = {}
_CLAVES_REGISTRO = set()


def _norm_id(valor):
    texto = str(valor or "").strip().upper()
    m = re.fullmatch(r"ALU[-_]?0*(\d{1,3})", texto)
    return f"ALU-{int(m.group(1)):03d}" if m else ""


def _generar_alumnos():
    alumnos = {}
    for i, alumno_id in enumerate(LISTA_OFICIAL):
        variante = ("correcta", "parcial", "incorrecta")[i % 3]
        respuestas = [
            {"ejercicio": ej, "respuesta": _RESPUESTAS[ej][variante]}
            for ej in EJERCICIOS
        ]
        alumnos[alumno_id] = {"grupo_id": GRUPO, "alumno_id": alumno_id, "respuestas": respuestas}
    return alumnos


def reiniciar():
    global ALUMNOS, PAYLOAD_ACTUAL
    ALUMNOS = _generar_alumnos()
    SALIDA.clear()
    REGISTROS.clear()
    _CLAVES_REGISTRO.clear()
    PAYLOAD_ACTUAL = {}
    DOCENTE["email"] = os.environ.get("DOCENTE_EMAIL", "docente@aec.example")


def docente_email():
    return os.environ.get("DOCENTE_EMAIL", DOCENTE["email"]).strip()


def _respuestas_de(alumnos):
    salida = []
    for alumno_id in alumnos:
        for r in ALUMNOS[alumno_id]["respuestas"]:
            salida.append({"id_alumno": alumno_id, "respuesta": r["respuesta"], "ejercicio": r["ejercicio"]})
    return salida


def payload_piloto():
    return {
        "nombre_grupo": GRUPO,
        "fecha_parcial": "2026-12-11",
        "correo_docente": docente_email(),
        "rubrica_id": RUBRICA_ID,
        "respuestas": _respuestas_de(PILOTO),
    }


def payload_completo():
    return {
        "nombre_grupo": GRUPO,
        "fecha_parcial": "2026-12-11",
        "correo_docente": docente_email(),
        "rubrica_id": RUBRICA_ID,
        "respuestas": _respuestas_de(LISTA_OFICIAL),
    }


def _parsear_respuestas(crudas):
    if isinstance(crudas, str):
        limpio = crudas.replace("\r\n", "").replace("\n", "").replace("\t", "").strip()
        try:
            parseado = json.loads(limpio)
            return parseado if isinstance(parseado, list) else [parseado]
        except json.JSONDecodeError:
            return [{"respuesta": limpio, "ejercicio": 1}] if len(limpio) > 20 else []
    if isinstance(crudas, list):
        return crudas
    if isinstance(crudas, dict):
        return [crudas]
    return []


def cargar_payload(datos, lista_oficial=None):
    """Valida, limpia y normaliza el payload del formulario. No llama al modelo.

    Devuelve {ok, payload, errores_entrada, validacion_lista}. Si ok=False,
    el runner no debe invocar al agente."""
    datos = dict(datos or {})
    lista = set(lista_oficial or LISTA_OFICIAL)
    errores = []
    grupo = str(datos.get("nombre_grupo", "") or "").strip() or GRUPO
    fecha = str(datos.get("fecha_parcial", "") or "").strip()
    correo = str(datos.get("correo_docente", "") or "").strip()
    rubrica_id = str(datos.get("rubrica_id", "") or "").strip()
    if not fecha:
        errores.append("fecha_parcial vacía")
    if not re.fullmatch(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}", correo):
        errores.append("correo_docente inválido")
    if rubrica_id != RUBRICA_ID:
        errores.append(f"rubrica_id {rubrica_id!r} no existe; se espera {RUBRICA_ID!r}")

    crudas = _parsear_respuestas(datos.get("respuestas", []))
    respuestas, vistos, desconocidos = [], set(), set()
    for item in crudas:
        if not isinstance(item, dict):
            errores.append("respuesta no es un objeto")
            continue
        alumno = _norm_id(item.get("id_alumno") or item.get("id"))
        if not alumno:
            errores.append("respuesta sin id_alumno válido")
            continue
        if alumno not in lista:
            desconocidos.add(alumno)
            continue
        try:
            ejercicio = int(item.get("ejercicio", 1))
        except (TypeError, ValueError):
            errores.append(f"ejercicio inválido para {alumno}")
            continue
        if ejercicio not in EJERCICIOS:
            errores.append(f"ejercicio {ejercicio} fuera de 1..5 para {alumno}")
            continue
        texto = str(item.get("respuesta") or item.get("texto") or "").strip()
        if not texto:
            errores.append(f"respuesta vacía para {alumno}/ejercicio {ejercicio}")
            continue
        clave = (alumno, ejercicio)
        if clave in vistos:
            continue
        vistos.add(clave)
        respuestas.append({"id_alumno": alumno, "respuesta": texto, "ejercicio": ejercicio})
    if desconocidos:
        errores.append("alumnos no registrados en Lista_Oficial: " + ", ".join(sorted(desconocidos)))
    if not respuestas:
        errores.append("no hay respuestas válidas")
    alumnos_unicos = {r["id_alumno"] for r in respuestas}
    validacion = f"OK {len(alumnos_unicos)}/{len(lista)}"
    if desconocidos:
        validacion = "NO REGISTRADOS: " + ", ".join(sorted(desconocidos))
    payload = {
        "nombre_grupo": grupo,
        "fecha_parcial": fecha,
        "correo_docente": correo,
        "rubrica_id": rubrica_id,
        "respuestas": respuestas,
        "total_alumnos": len(alumnos_unicos),
        "total_respuestas": len(respuestas),
        "validacion_lista": validacion,
    }
    global PAYLOAD_ACTUAL
    PAYLOAD_ACTUAL = payload
    return {"ok": not errores, "payload": payload, "errores_entrada": errores, "validacion_lista": validacion}


def texto_para_agente(payload):
    """Mensaje humano que recibe el agente, con el payload ya normalizado."""
    visible = {k: v for k, v in payload.items() if k != "correo_docente"}
    return (
        "Solicitud: califica el grupo contra la rúbrica maestra y, si se pide, "
        "detecta patrones o registra la calificación con aprobación humana.\n\n"
        "PAYLOAD NORMALIZADO (Contexto Cerrado; el correo de la docente NO viaja al modelo):\n"
        + json.dumps(visible, ensure_ascii=False, indent=2)
    )


def ya_registrado(grupo_id, fecha_parcial, rubrica_id):
    return (str(grupo_id).strip(), str(fecha_parcial).strip(), str(rubrica_id).strip()) in _CLAVES_REGISTRO


def marcar_registrado(grupo_id, fecha_parcial, rubrica_id):
    _CLAVES_REGISTRO.add((str(grupo_id).strip(), str(fecha_parcial).strip(), str(rubrica_id).strip()))


reiniciar()
