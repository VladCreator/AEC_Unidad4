# ✏️ SECCIÓN 1 · PROBLEMA Y ALCANCE (15 pts) · archivo: p1_alcance.py
# Proyecto: Docente Libre — AEC. Migración del workflow n8n a LangGraph.

PROYECTO = {
    "nombre": "Docente Libre — AEC",

    "situacion": "Una profesora de Asignatura en Ciencias evalúa 4 grupos de 20 alumnos (80 alumnos) con 3 parciales por periodo. Cada parcial exige leer la rúbrica maestra, calificar respuesta por respuesta, sumar puntajes y registrar el resultado; el trabajo mecánico medido en el Bloque 1 es de 57 h por periodo (47 h centrales + 10 h extra).",

    "brecha": "El VSM de 146 h separa 57 h mecánicas (39 %) de 89 h de valor pedagógico (61 %). El flujo n8n de U3 ya automatiza la calificación preliminar (1 min 23 s medidos), pero su contrato vive en un lienzo: no tiene memoria persistente, ni lista oficial validada antes de calificar, ni una política ejecutable sin LLM, ni trazas por caso.",

    "impacto": "80 alumnos × 3 parciales = 240 evaluaciones por periodo. Un alumno que no está en la lista oficial puede ser calificado por error; una calificación sin rastro de criterio es indefendible ante la impugnación de 48 h. La línea base manual de 5 h 20 min es una estimación (20 min/ejercicio × 4 × 4), no una medición; el 15 % de error humano que citaba U3 no tiene respaldo y se retira.",

    "necesidad": "Un agente en código que reciba el mismo payload del n8n, valide la lista oficial antes del modelo, califique solo contra la rúbrica maestra (Contexto Cerrado), calcule de forma determinista, detecte patrones, registre una fila aprobada en Google Sheets y notifique por MCP. La vía de impugnación es de 48 h, con revisión humana presencial y sin penalización.",

    "tareas": [
        ("Califica cada respuesta del grupo contra la rúbrica maestra (Procedimiento 4, Resultado 3, Justificación 3) y calcula el puntaje con la herramienta determinista.",
         False, ""),
        ("Detecta patrones de error del grupo y sugiere refuerzo pedagógico.",
         False, ""),
        ("Registra la calificación preliminar aprobada en Calificaciones_AEC_U4 y notifica a la docente por MCP para la revisión de 48 h.",
         True,
         "Escribe el expediente académico y produce un efecto externo (notificación/agenda); es irreversible desde el agente y afecta a un alumno. La docente debe ver el resumen antes de que ocurra."),
    ],

    "no_hace": [
        "No asigna calificaciones finales: eso lo hace la docente después de revisar.",
        "No contacta alumnos; toda comunicación con el alumno es presencial y humana.",
        "No genera contenido base temático ni preguntas nuevas: si se lo piden, responde fuera_de_alcance.",
        "No usa conocimiento externo ni búsqueda web: solo la rúbrica maestra (Contexto Cerrado).",
        "No modifica ni borra filas de Calificaciones_AEC_U4; solo agrega una fila aprobada.",
        "No califica a un ALU que no esté ACTIVO en Lista_Oficial.",
    ],

    "requisitos_funcionales": [
        "Leer preguntas y rúbrica maestra desde Banco_Preguntas.",
        "Validar el payload contra Lista_Oficial y contar alumnos únicos, no respuestas.",
        "Calificar cada respuesta con los 3 criterios 4/3/3 y sumar con una herramienta determinista.",
        "Detectar promedio, criterios débiles y evidencia por alumno.",
        "Registrar una fila por grupo en Calificaciones_AEC_U4 solo con aprobación humana.",
        "Notificar a la docente por un servidor MCP en línea.",
    ],
    "requisitos_no_funcionales": [
        "Latencia: procesar el piloto de 3 alumnos × 5 ejercicios en menos de 120 s (p95), sin contar la aprobación humana.",
        "Costo: menos de 13 MXN de tokens por grupo.",
        "Persistencia: el estado y las preferencias sobreviven a un reinicio (checkpointer + store SQLite).",
        "Seguridad: cero llaves en el código; correo de la docente y matrículas fuera de las capturas.",
        "Trazabilidad: cada corrida con etiquetas y metadatos en LangSmith.",
        "Cobertura: 9 casos (3/3/3) repetidos para medir estabilidad.",
    ],
}

# Enlace real de GitHub; se completa cuando el repositorio esté publicado.
ENLACE_REPO = "https://github.com/VladCreator/AEC_Unidad4"
