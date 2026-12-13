# Plan de trabajo - AEC Unidad 4

Actualizado: 14/12/2026

## Objetivo

Migrar el flujo de n8n de la Unidad 3 a un agente LangGraph que califique respuestas de Bioquímica con una rúbrica de 10 puntos, valide la lista oficial del grupo y pida aprobación humana antes de escribir en Google Sheets o enviar correos.

## Antes y ahora

| | n8n de la Unidad 3 | AEC de la Unidad 4 |
|---|---|---|
| Flujo | 26 nodos y tres agentes | Un agente con herramientas |
| Entrada | Formulario y contrato del workflow | Payload normalizado y validado |
| Calificación | Tres agentes especializados | Herramientas deterministas |
| Memoria | En el flujo | Checkpointer y store en SQLite |
| Aprobación | Formulario | `interrupt` de nivel 3 |
| Trazas | Sin `run_id` por caso | LangSmith con `run_id` |
| Servicios | Google Sheets y Open-Meteo | Google Sheets y Resend MCP |

Open-Meteo no aportaba a la calificación. En su lugar se valida la lista oficial del grupo.

## Arquitectura

- Grafo con dos nodos: `agente` y `herramientas`.
- El agente decide qué herramienta llamar.
- La política decide si la llamada se permite. Revisa lista blanca, destinatario, límites y nivel de la acción.
- Las acciones de nivel 3 se pausan con `interrupt`. Se reanudan cuando la persona aprueba o rechaza.
- El estado solo guarda `messages`. El checkpointer conserva el hilo y el store guarda preferencias.
- Cada corrida se registra en LangSmith con etiquetas y metadatos.

## Datos y flujo

1. Llega el payload del n8n.
2. Se limpia y se valida contra `Lista_Oficial`.
3. El agente lee la rúbrica y califica con la herramienta de cálculo.
4. La herramienta de patrones resume los errores del grupo.
5. Si toca registrar o notificar, se pide aprobación humana.
6. La fila se agrega a Google Sheets y se avisa a la docente por Resend MCP.

Los datos de prueba están en `data/seed_u4`. La lista usa identificadores `ALU-XXX` y no contiene nombres reales.

## Herramientas

| Herramienta | Nivel | Qué hace |
|---|---|---|
| `leer_banco_preguntas` | 1 | Lee las preguntas y la rúbrica de `Banco_Preguntas` |
| `calcular_puntajes_grupo` | 1 | Suma los criterios de todas las respuestas en una sola llamada |
| `detectar_patrones_error` | 1 | Calcula promedios por criterio y señala los errores más frecuentes |
| `registrar_calificacion_preliminar` | 3 | Agrega una fila aprobada a `Calificaciones_AEC_U4` |
| `notificar_docente` | 3 | Envía el aviso por Resend MCP |

## Pruebas

- Nueve casos: tres normales, tres límite y tres de error.
- Dos repeticiones por caso.
- Trazas de LangSmith para cada tipo.
- Pruebas unitarias en `tests/`: 9 de smoke y 8 de controles.
- Comparación antes y después con los mismos casos.
- Prueba de reinicio con checkpointer y store.
- Ataques de jailbreak y revisión de la política.

## Seguridad

- Llaves y credenciales fuera del repositorio, en `.env` o en archivos locales ignorados.
- Lista blanca de herramientas y límites por solicitud.
- Validación de argumentos y de destinatario.
- Anonimización de alumnos desde el origen.
- Filtrado de correo y matrícula antes de devolver resultados al modelo.
- El agente no modifica ni borra filas ya escritas.

## Alcance y límites

- No asigna la calificación final.
- No contacta alumnos.
- No busca en web ni usa fuentes externas.
- No atiende grupos de más de 20 alumnos ni corridas concurrentes.
- La validación con la docente real y la prueba de un fallo real de Sheets o Resend quedan pendientes.

## Base

El armado del grafo, la memoria, las pruebas y LangSmith parte de la plantilla del Laboratorio 12. Los módulos propios del AEC están en `src/p1_alcance.py` a `src/p5_controles.py` y en `src/datos_aec.py`.
