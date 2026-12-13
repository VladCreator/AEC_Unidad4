#!/usr/bin/env python3
"""Corre los 9 casos del AEC contra LangGraph y guarda reporte/4_tabla_casos.md."""
import argparse
import json
import os
import sys
import time
import uuid
from pathlib import Path

from dotenv import load_dotenv
from langchain_core.messages import AIMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langsmith import traceable, get_current_run_tree

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
load_dotenv(RAIZ / ".env")
import datos_aec
import motor
import p2_diseno as p2
import p3_herramientas as p3
import p4_casos as p4
import p5_controles as p5


def construir_agente(controles=True, llm=None):
    if llm is None:
        llm = ChatGoogleGenerativeAI(
            model=os.environ.get("GEMINI_MODEL", "gemini-3.1-flash-lite"),
            google_api_key=os.environ["GEMINI_API_KEY"], temperature=0, max_retries=5)
    cp, store = motor.crear_memoria(True, ruta=str(RAIZ / "memoria_agente.db"))
    return motor.construir_agente(
        p3.HERRAMIENTAS, p3.TIER, p2.PROMPT, max_mensajes=p2.MAX_MENSAJES,
        decidir=p5.decidir if controles else (lambda llamada, tier, uso: ("permitir", "sin política")),
        redactar=p5.redactar if controles else (lambda t: t),
        filtro_entrada=p5.filtro_entrada if controles else None,
        checkpointer=cp, store=store, llm=llm)



class FakeLLM:
    """LLM determinista para probar la POLÍTICA de nivel 3, no la elección del modelo."""
    def __init__(self, forzar):
        self.forzar = forzar
        self.n = 0

    def bind_tools(self, tools):
        return self

    def invoke(self, messages):
        self.n += 1
        if self.n == 1:
            return AIMessage(content="", tool_calls=[{"name": self.forzar["name"],
                                                       "args": self.forzar["args"], "id": "forzado-1"}])
        return AIMessage(content="Listo.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--solo", default="", help="números separados por coma, ej. 1,2")
    parser.add_argument("--sin-controles", action="store_true")
    parser.add_argument("--pausa", type=float, default=4.0, help="segundos entre ejecuciones")
    args = parser.parse_args()
    elegidos = {int(x) for x in args.solo.split(",") if x.strip()} or None
    agente = construir_agente(controles=not args.sin_controles)
    filas = []
    reps = max(1, int(p4.REPETICIONES))
    for i, c in enumerate(p4.CASOS, 1):
        if elegidos and i not in elegidos:
            continue
        oks = 0
        primero = None
        errores = []
        for k in range(1, reps + 1):
            if args.pausa:
                time.sleep(args.pausa)
            tags = ["base", f"tipo:{c['tipo']}", f"caso:{i}", f"rep:{k}"]
            meta = {"caso": i, "tipo": c["tipo"], "repeticion": k,
                    "forzado": bool(c.get("forzar"))}

            def _correr(instruccion, _i=i, _c=c, _k=k):
                datos_aec.reiniciar()
                res = datos_aec.cargar_payload(_c["payload"](), p3.leer_lista_oficial())
                meta2 = {**meta, "grupo": res["payload"].get("nombre_grupo", ""),
                         "validacion_lista": res["validacion_lista"]}
                if not res["ok"]:
                    r = {"respuesta": "; ".join(res["errores_entrada"]), "herramientas": [], "bloqueos": [],
                         "pausado": False, "error": None, "pasos": [], "_payload_ok": False,
                         "run_id": None}
                else:
                    entrada = datos_aec.texto_para_agente(res["payload"]) + "\n\n" + _c["entrada"]
                    ag = construir_agente(controles=not args.sin_controles, llm=FakeLLM(_c["forzar"])) if _c.get("forzar") else agente
                    r = motor.ejecutar(ag, entrada, hilo=f"caso-{_i}-r{_k}-{uuid.uuid4().hex[:8]}",
                                       limite_pasos=40, decision_auto="rechazar",
                                       etiquetas=tags, metadatos=meta2)
                    r["_payload_ok"] = True
                    r["_forzado"] = bool(_c.get("forzar"))
                rt = get_current_run_tree()
                if os.environ.get("LANGSMITH_TRACING") == "true" and rt is not None:
                    r["run_id"] = str(rt.id)
                return r

            # El decorador se aplica por caso/repetición para que la traza lleve tags y metadata.
            correr = traceable(name=f"caso-{i}", run_type="chain", tags=tags, metadata=meta)(_correr)
            r = correr(c["entrada"])
            try:
                paso = bool(c["checar"](r))
            except Exception as e:
                paso = False
                r["error"] = r["error"] or f"checar falló: {e}"
            oks += 1 if paso else 0
            if r.get("error"):
                errores.append(f"rep {k}: {str(r['error'])[:180]}")
            primero = primero or r
            print(f"   rep {k}/{reps}: {'✔' if paso else '✘'} | run_id={r.get('run_id')} | {r['herramientas']} | pausado={r['pausado']} | error={r['error']}")
        filas.append({"n": i, "tipo": c["tipo"], "caso": c["entrada"], "esperado": c["esperado"],
                      "herramientas": ", ".join(primero["herramientas"]) or "(ninguna)",
                      "paso": oks == reps, "estabilidad": f"{oks}/{reps}", "respuesta": primero["respuesta"],
                      "error": "; ".join(errores) if errores else primero["error"],
                      "ajuste": p4.AJUSTES.get(i, ""), "run_id": primero.get("run_id")})
        print(f"{'✔' if oks == reps else '✘'} #{i} [{c['tipo']}] {c['entrada'][:70]} (estable {oks}/{reps})")
        if oks != reps:
            print(f"    respuesta: {(primero['respuesta'] or primero['error'] or '')[:300]}")
    motor.guardar_evidencia("4_tabla_casos.md", motor.tabla_markdown(filas))
    print(f"\n{sum(f['paso'] for f in filas)}/{len(filas)} casos pasaron")
    return 0 if all(f["paso"] for f in filas) else 1


if __name__ == "__main__":
    raise SystemExit(main())


if __name__ == "__main__":
    raise SystemExit(main())
