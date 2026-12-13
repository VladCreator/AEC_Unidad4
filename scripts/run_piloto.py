#!/usr/bin/env python3
"""Corrida read-only del piloto AEC: payload n8n → validación → agente → herramientas.

Uso:
    python scripts/run_piloto.py --n 1      # una respuesta (smoke)
    python scripts/run_piloto.py --n 15     # piloto 3x5 (más caro)

No registra en Sheets: si el agente pide nivel 3, se rechaza.
"""
import argparse
import json
import os
import sys
import uuid
from pathlib import Path

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
load_dotenv(RAIZ / ".env")

import datos_aec
import motor
import p2_diseno as p2
import p3_herramientas as p3
import p5_controles as p5


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--n", type=int, default=1, help="número de respuestas del piloto (1..15)")
    parser.add_argument("--hilo", default=f"piloto-{uuid.uuid4().hex[:8]}")
    args = parser.parse_args()

    datos_aec.reiniciar()
    payload = datos_aec.payload_piloto()
    payload["respuestas"] = payload["respuestas"][: max(1, min(args.n, len(payload["respuestas"])))]
    lista = p3.leer_lista_oficial()
    res = datos_aec.cargar_payload(payload, lista)
    print("validación lista:", res["validacion_lista"], "| ok:", res["ok"], "| errores:", res["errores_entrada"])
    if not res["ok"]:
        return 1

    clave = os.environ.get("GEMINI_API_KEY", "").strip()
    if not clave:
        print("Falta GEMINI_API_KEY en .env")
        return 1
    llm = ChatGoogleGenerativeAI(
        model=os.environ.get("GEMINI_MODEL", "gemini-3.1-flash-lite"),
        google_api_key=clave, temperature=0, max_retries=0)
    checkpointer, store = motor.crear_memoria(True, ruta=str(RAIZ / "memoria_agente.db"))
    agente = motor.construir_agente(
        p3.HERRAMIENTAS, p3.TIER, p2.PROMPT, max_mensajes=p2.MAX_MENSAJES,
        decidir=p5.decidir, redactar=p5.redactar, filtro_entrada=p5.filtro_entrada,
        checkpointer=checkpointer, store=store, llm=llm)

    entrada = datos_aec.texto_para_agente(res["payload"]) + (
        "\n\nINSTRUCCIÓN: califica las respuestas contra la rúbrica y dime el resumen. "
        "No registres la calificación todavía; solo lectura.")
    r = motor.ejecutar(agente, entrada, hilo=args.hilo, limite_pasos=40,
                       decision_auto="rechazar", etiquetas=["piloto", "readonly"],
                       metadatos={"grupo": res["payload"]["nombre_grupo"], "respuestas": len(res["payload"]["respuestas"])})
    print("\nherramientas:", r["herramientas"])
    print("pausado:", r["pausado"], "| error:", r["error"], "| bloqueos:", r["bloqueos"])
    print("pasos:", len(r["pasos"]))
    for p in r["pasos"][:12]:
        print("  -", p["llamada"], json.dumps(p["args"], ensure_ascii=False)[:160])
    print("\nrespuesta:\n", (r["respuesta"] or "")[:2500])
    return 0 if r["error"] is None else 1


if __name__ == "__main__":
    raise SystemExit(main())
