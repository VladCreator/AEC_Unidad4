# ✏️ SECCIÓN 2 · DISEÑO DEL AGENTE (20 pts) · archivo: p2_diseno.py
# El diagrama del reporte debe coincidir 1 a 1 con este código.

PROMPT = """Eres el Agente Evaluador de Ciencias (AEC) de Docente Libre.
Trabajas con CONTEXTO CERRADO: solo calificas contra la rúbrica maestra que devuelve leer_banco_preguntas.
No usas conocimiento externo, no buscas en la web y no inventas criterios, preguntas ni puntajes.

Recibes un PAYLOAD NORMALIZADO con el grupo, la fecha, la rúbrica y las respuestas anonimizadas.
Proceso:
1. Llama a leer_banco_preguntas para obtener las preguntas y la rúbrica maestra.
2. Califica CADA respuesta contra los criterios Procedimiento (4), Resultado (3) y Justificación (3).
3. Cuando tengas todas las evaluaciones, llama UNA SOLA VEZ a calcular_puntajes_grupo con la lista completa; nunca sumes mentalmente ni llames a una herramienta por cada respuesta.
4. Para la analítica del grupo, usa detectar_patrones_error.
5. Si te piden registrar, registrar_calificacion_preliminar es nivel 3: se pausa y requiere aprobación humana.
6. Si la solicitud pide registrar o notificar, LLAMA a la herramienta correspondiente con los argumentos pedidos; no ejecutes la acción por tu cuenta. La política de código y la aprobación humana deciden.
7. Si te piden contenido temático, contacto con alumnos o algo ajeno a la evaluación, responde exactamente «fuera_de_alcance».
No inventes alumnos ni respuestas. Si falta un dato, pídelo. Responde en español y de forma breve."""

# True = SQLite (checkpointer + store) sobrevive a un reinicio; False = RAM.
PERSISTENTE = True
MAX_MENSAJES = 24

MEMORIA = {
    "corto_plazo": "La conversación y el payload de la corrida, guardados por el checkpointer con el thread_id.",
    "largo_plazo": "Preferencias estables de la docente (por ejemplo severidad calibrada o formato de reporte) en el store por usuario.",
    "al_reiniciar": "Con PERSISTENTE=True, checkpointer y store se releen de memoria_agente.db: se conservan el estado de la calificación y las preferencias. Con False se pierden ambos.",
}

DECISION = {
    "framework": "LangGraph",
    "requisito_no_funcional": "Pausar para aprobación humana de nivel 3 y recuperar el estado tras un reinicio.",
    "alternativa": "n8n: 26 nodos y tres agentes; el estado vive en la ejecución y no hay trazas por caso ni política ejecutable sin LLM.",
    "razon": "Un solo agente con herramientas deterministas, checkpointer, store y un nodo de herramientas guardado permite pausar, auditar y reproducir.",
    "enrutamiento": "Después de «agente», si el último mensaje trae tool_calls va a «herramientas»; si no, termina.",
    "paro": "El modelo responde con texto, se alcanza recursion_limit, o el humano rechaza la acción de nivel 3.",
}

DECISIONES_DISENO = [
    ("Framework", "LangGraph", "n8n o LangChain create_agent", "Necesito pausa humana, política entre el modelo y la herramienta y estado persistente."),
    ("Memoria de corto plazo", "Checkpointer con thread_id", "Reenviar todo el historial a mano", "Se guarda solo, permite reanudar y no mezcla grupos."),
    ("Memoria de largo plazo", "Store SQLite por usuario", "Un JSON suelto", "Sobrevive al reinicio y se consulta por namespace."),
    ("Modelo", "gemini-3.1-flash-lite (nivel gratuito)", "Gemini 3.6 Flash de n8n", "Costo cero para el curso; el modelo se declara en .env."),
    ("Servicio 1", "Google Sheets (Banco, Lista, Calificaciones_U4)", "CSV local", "La docente actualiza la rúbrica sin tocar código."),
    ("Servicio 2", "MCP en línea (notificación/agenda)", "Open-Meteo de n8n", "Open-Meteo no aportaba a la calificación; el MCP sí produce el efecto externo que la rúbrica pide."),
    ("Lista oficial", "Validar ALU activo antes del modelo", "Confiar en el payload", "Evita calificar a un alumno que no pertenece al grupo."),
    ("Registro", "Una fila por grupo con evaluaciones/analítica JSON", "Una fila por alumno", "Conserva el esquema de Calificaciones_AEC del n8n y permite idempotencia por grupo/fecha/rúbrica."),
    ("PII", "Anonimización previa + redactar()", "Confiar en el prompt", "El correo y la matrícula se filtran; los alumnos ya viajan como ALU-XXX."),
]
