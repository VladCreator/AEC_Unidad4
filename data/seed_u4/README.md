# Seed U4 · limpieza del ODS de U3

**Origen:** `docs/AEC_Bioquimica.ods`, descargado de Drive como OpenDocument.
**Uso:** semilla para crear la **copia U4** de Google Sheets. No es la app en ejecución ni evidencia de U4.

## Qué se conservó

- `Banco_Preguntas`: `rubrica_id`, `preguntas`, `rubrica_evaluacion`.
  - Se conservaron las 5 preguntas de Bioquímica del ODS.
  - La rúbrica se reescribió a **Procedimiento 4 + Resultado 3 + Justificación 3**, que es la que usa el Agente Evaluador del n8n. El ODS traía una rúbrica general por bandas (Correcto 9–10, Parcial 5–8, Incorrecto 0–4); tener dos rúbricas era una inconsistencia.
- `Lista_Oficial`: se agregó, porque el ODS no la tiene. 20 alumnos `ALU-001`…`ALU-020` del grupo `Bioquimica`, todos `ACTIVO`, sin nombres reales.
- `Calificaciones_AEC`: solo encabezados U4.
  - Se eliminaron las filas de U3 (son evidencia de otro entregable).
  - Se eliminó el correo real que traía el ODS.
  - Se eliminó la columna duplicada `fecha_parcial` del final.
  - `clima_decision` se sustituyó por `validacion_lista`.
- `Errores_AEC`: solo encabezados, sin filas de U3.

## Qué NO se copió

- Las filas de `Calificaciones_AEC` y `Errores_AEC` del ODS: son evidencia U3 y contienen un correo real.
- Las capturas, tablas V1→V2 y figuras U3.
- El correo real del `pinData` del workflow n8n.

## Cómo convertirlo en el Google Sheet de U4

1. Crea un Google Sheet nuevo llamado, por ejemplo, `AEC_U4`.
2. Importa cada CSV como una pestaña con el mismo nombre:
   - `Banco_Preguntas`
   - `Lista_Oficial`
   - `Calificaciones_AEC`
   - `Errores_AEC`
3. Comparte el libro con la service account:
   - `Banco_Preguntas` y `Lista_Oficial`: **Viewer**.
   - `Calificaciones_AEC` y `Errores_AEC`: **Editor** (el código solo hace *append*).
4. Copia el `GOOGLE_SHEETS_ID` de la URL al `.env`.
5. No escribas la evidencia U4 en la hoja U3.

## Por qué el ODS no basta como Paso 0 final

El ODS es un archivo estático. La rúbrica U4 pide **dos servicios externos reales, uno por MCP en línea**; `leer_banco_preguntas` y `registrar_calificacion_preliminar` deben hablar con Google Sheets, no con un archivo local. El ODS sirve para fijar el esquema y para el modo sintético de desarrollo; la evidencia final necesita el Google Sheet compartido y el MCP.
