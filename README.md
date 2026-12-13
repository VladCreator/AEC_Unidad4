# Docente Libre - AEC (Agente Evaluador de Ciencias)

El AEC (Agente Evaluador de Ciencias) ayuda a una docente de Ciencias a calificar exámenes de bioquímica. Recibe el payload que envía n8n, valida que los alumnos estén en la lista oficial, califica cada respuesta con una rúbrica de 10 puntos, detecta patrones de error del grupo y deja la calificación preliminar lista para revisión. Solo registra en Google Sheets y avisa a la docente cuando una persona aprueba la acción.

El flujo de n8n de la Unidad 3 se migró a un agente LangGraph. El agente tiene cinco herramientas, guarda memoria de la conversación y de las preferencias de la docente, y registra las trazas en LangSmith.

## Qué hace

- Califica las respuestas con la rúbrica de 10 puntos: 4 de Procedimiento, 3 de Resultado y 3 de Justificación.
- Detecta patrones de error del grupo y propone refuerzo.
- Pide aprobación humana antes de registrar en Google Sheets y antes de enviar el correo a la docente.
- Valida el payload contra `Lista_Oficial` antes de llamar al modelo.
- Usa solo la rúbrica maestra; no busca en web ni usa conocimiento externo.

## Qué no hace

- No asigna la calificación final. La revisión queda en manos de la docente.
- No contacta alumnos.
- No modifica ni borra filas de `Calificaciones_AEC_U4`; solo agrega.
- No califica a un alumno que no esté activo en `Lista_Oficial`.
- Si falta un dato, lo pide; no lo completa por su cuenta.

## Flujo de una solicitud

El payload entra por validación de lista, pasa al agente, este llama herramientas y, si la acción es de nivel 3, se detiene en un `interrupt` hasta que una persona aprueba o rechaza. Las tareas de nivel 1 (leer, calcular, detectar patrones) se ejecutan sin aprobación.

## Instalación

Requiere Python 3.12.

Comprueba que tu `python3` sea 3.12:

```bash
python3 --version
```

Si la salida no empieza por `3.12`, instala Python 3.12 y asegúrate de que `python3` apunte a esa versión.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp env_example .env
# Edita .env con las llaves y rutas de tu entorno.
python3 src/main.py
```

Modo sin Google Sheets, útil para probar herramientas:

```bash
AEC_MODO_SINTETICO=1 python3 -c "import sys; sys.path.insert(0,'src'); import p3_herramientas as p3; print(p3.leer_banco_preguntas.func('Bioquimica'))"
```

## Datos de ejemplo

En [data/seed_u4](data/seed_u4) están los CSV base del proyecto: `Banco_Preguntas`, `Lista_Oficial`, `Calificaciones_AEC` y `Errores_AEC`. La lista tiene 20 alumnos identificados como `ALU-001` a `ALU-020`, sin nombres, correos ni matrículas reales. La hoja de trabajo se llama `AEC_U4`.

## Servicios externos

| Servicio | Tipo | Uso |
|---|---|---|
| Google Sheets (`Banco_Preguntas`, `Lista_Oficial`, `Calificaciones_AEC_U4`) | API | Leer la rúbrica, validar la lista y hacer append de la calificación aprobada |
| Resend MCP (`https://mcp.resend.com/mcp`) | MCP | Enviar el correo a la docente con la aprobación humana ya dada |

La service account solo necesita lectura sobre la rúbrica y la lista, y permiso de append sobre `Calificaciones_AEC_U4`. Para Resend se usa una API key de tipo Sending access.

## Memoria

- Corto plazo: `checkpointer` por hilo. Guarda los mensajes, la pausa y el payload de la corrida.
- Largo plazo: `store` por usuario. Guarda preferencias estables de la docente.
- `p2_diseno.PERSISTENTE = True` usa `SqliteSaver` y `SqliteStore` en `memoria_agente.db`, que no se versiona.

## Modelo

El modelo se configura en `GEMINI_MODEL` y por defecto es `gemini-3.1-flash-lite` de Google AI Studio, en nivel gratuito. La cuota del nivel gratuito puede variar. Si Gemini devuelve un 429, el agente informa el error y deja el caso para revisión.

## Pruebas

El repositorio tiene 17 pruebas en `tests/`: 9 smoke sin red y 8 de controles.

```bash
python3 -m unittest discover -s tests -v
```

Los 9 casos de aplicación están en `src/p4_casos.py`. Se corrieron dos veces y en la última pasada pasaron 9/9. Cada caso tiene su `run_id` en LangSmith. El reporte de entrega documenta los casos, las trazas y las figuras. Se guarda fuera del repositorio porque incluye nombres y capturas del entorno.

## Seguridad

- No hay llaves en el código. `.env` está en `.gitignore`; el JSON de la service account se guarda fuera del repo.
- `datos_aec.py` usa `seed=42` y nombres `ALU-XXX`. No hay nombres, correos ni matrículas reales.
- `p5_controles.redactar()` enmascara correo y matrícula.
- `p5_controles.decidir()` aplica lista blanca, límites por solicitud y validación de destinatario.
- `motor.revisar_llaves()` puede revisar el repositorio antes de publicarlo.

## Estructura

```text
src/
├── motor.py              # Grafo, memoria, LangSmith, casos y autoevaluación
├── datos_aec.py          # Payload, lista oficial y validaciones
├── p1_alcance.py         # Problema y alcance
├── p2_diseno.py          # Prompt, memoria y decisiones
├── p3_herramientas.py    # Herramientas, Sheets y MCP
├── p4_casos.py           # Los 9 casos
├── p5_controles.py       # Lista blanca, límites, PII y matriz de riesgos
└── main.py               # Arranque por terminal
data/seed_u4/             # Banco, lista de alumnos y hojas vacías
tests/                    # 17 pruebas unitarias
scripts/                  # Utilidades para generar evidencia y correr casos
requirements.txt
env_example
PLAN.md
```

`reporte/` y `docs/` son carpetas locales y no se versionan.

## Base y créditos

El armado del grafo, la memoria, las pruebas, LangSmith y la evaluación se apoyan en la plantilla del Laboratorio 12. La lógica propia del AEC está en `src/p1_alcance.py` a `src/p5_controles.py` y en `src/datos_aec.py`. El plan de trabajo está en [PLAN.md](PLAN.md).

## Autor

Vladimir Pérez. Repositorio: https://github.com/VladCreator/AEC_Unidad4
