#!/usr/bin/env python3
"""Corre los MISMOS 9 casos en dos experimentos LangSmith: antes (sin p5) y despues (con p5)."""
import os
import sys
import time
import uuid
from pathlib import Path

from dotenv import load_dotenv
from langchain_core.messages import AIMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langsmith import Client, evaluate, traceable
from langsmith.evaluation._runner import ExperimentResults

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
load_dotenv(RAIZ / ".env")
import datos_aec
import motor
import p2_diseno as p2
import p3_herramientas as p3
import p4_casos as p4
import p5_controles as p5

DATASET = "aec-u4-9casos-v1"
RESULTADOS = {"antes": {}, "despues": {}}


class FakeLLM:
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


def crear_dataset(cliente):
    if not cliente.has_dataset(dataset_name=DATASET):
        ds = cliente.create_dataset(DATASET, description="9 casos AEC U4: 3 normales, 3 límite, 3 error")
        for i, c in enumerate(p4.CASOS, 1):
            cliente.create_example(
                dataset_id=ds.id,
                inputs={"caso": i},
                outputs={"esperado": c["esperado"], "tipo": c["tipo"]},
                metadata={"tipo": c["tipo"], "caso": i},
            )
        print("Dataset creado:", DATASET, "con", len(p4.CASOS), "ejemplos")
        return ds.name
    print("Dataset existente:", DATASET)
    return DATASET


def correr_un_caso(i, controles, fase, etiquetas):
    c = p4.CASOS[i - 1]
    datos_aec.reiniciar()
    res = datos_aec.cargar_payload(c["payload"](), p3.leer_lista_oficial())
    if not res["ok"]:
        out = {"paso": False, "herramientas": [], "bloqueos": [], "pausado": False,
               "error": "; ".join(res["errores_entrada"]),
               "respuesta": "; ".join(res["errores_entrada"]), "_payload_ok": False,
               "run_id": None}
    else:
        entrada = datos_aec.texto_para_agente(res["payload"]) + "\n\n" + c["entrada"]
        ag = construir_agente(controles=controles, llm=FakeLLM(c["forzar"])) if c.get("forzar") else construir_agente(controles=controles)
        r = motor.ejecutar(ag, entrada, hilo=f"exp-{fase}-{i}-{uuid.uuid4().hex[:8]}",
                           limite_pasos=40, decision_auto="rechazar", etiquetas=etiquetas,
                           metadatos={"caso": i, "tipo": c["tipo"], "fase": fase,
                                      "validacion_lista": res["validacion_lista"]})
        r["_payload_ok"] = True
        r["_forzado"] = bool(c.get("forzar"))
        out = r
    try:
        out["paso"] = bool(c["checar"](out))
    except Exception as exc:
        out["paso"] = False
        out["error"] = out.get("error") or f"checar falló: {exc}"
    rt = None
    try:
        from langsmith import get_current_run_tree
        rt = get_current_run_tree()
    except Exception:
        pass
    out["run_id"] = str(rt.id) if rt is not None else None
    RESULTADOS[fase][i] = {
        "caso": i, "tipo": c["tipo"], "paso": bool(out["paso"]),
        "herramientas": list(out.get("herramientas") or []),
        "bloqueos": list(out.get("bloqueos") or []),
        "pausado": bool(out.get("pausado")),
        "error": out.get("error"),
        "respuesta": (out.get("respuesta") or "")[:240],
        "run_id": out.get("run_id"),
    }
    return {"paso": bool(out["paso"]), "herramientas": out.get("herramientas", []),
            "bloqueos": out.get("bloqueos", []), "pausado": out.get("pausado", False),
            "error": out.get("error"), "respuesta": (out.get("respuesta") or "")[:240],
            "run_id": out.get("run_id")}


def evaluador_paso(run, example):
    ok = bool((run.outputs or {}).get("paso"))
    return {"key": "paso", "score": 1 if ok else 0,
            "comment": "pasó" if ok else (run.outputs or {}).get("error") or "no pasó"}


def correr_fase(cliente, fase, controles):
    print(f"\n=== {fase.upper()} ({'sin controles' if not controles else 'con controles'}) ===")
    def target(inputs):
        i = int(inputs["caso"])
        time.sleep(3)  # cuota del nivel gratuito: separar llamadas entre casos
        return correr_un_caso(i, controles, fase, [f"fase:{fase}", f"caso:{i}"])
    res = evaluate(target, data=DATASET, evaluators=[evaluador_paso],
                   experiment_prefix=f"aec-u4-{fase}", max_concurrency=1,
                   metadata={"fase": fase, "controles": controles, "dataset": DATASET},
                   description=f"9 casos AEC U4 · {fase} · {'sin' if not controles else 'con'} p5")
    print("experimento:", res.experiment_name, res.experiment_id)
    print("url:", res.url)
    return res


def main():
    cliente = Client()
    crear_dataset(cliente)
    antes = correr_fase(cliente, "antes", False)
    despues = correr_fase(cliente, "despues", True)

    lineas = ["# Antes / después · 9 casos AEC U4", "",
              f"Dataset: `{DATASET}` · 9 casos · 1 repetición por experimento.",
              "", "| Caso | Tipo | Antes | Herramientas antes | Bloqueos antes | Después | Herramientas después | Bloqueos después |",
              "|---:|---|---|---|---|---|---|---|"]
    for i in range(1, 10):
        a = RESULTADOS["antes"].get(i, {}); d = RESULTADOS["despues"].get(i, {})
        lineas.append(f"| {i} | {a.get('tipo','')} | {'✔' if a.get('paso') else '✘'} | "
                      f"{', '.join(a.get('herramientas') or []) or '—'} | {', '.join(a.get('bloqueos') or []) or '—'} | "
                      f"{'✔' if d.get('paso') else '✘'} | {', '.join(d.get('herramientas') or []) or '—'} | "
                      f"{', '.join(d.get('bloqueos') or []) or '—'} |")
    total_a = sum(1 for x in RESULTADOS["antes"].values() if x["paso"])
    total_d = sum(1 for x in RESULTADOS["despues"].values() if x["paso"])
    lineas += ["", f"**Antes:** {total_a}/9 · **Después:** {total_d}/9.", "",
               "Los casos 8 y 9 fallan antes porque la política es la que registra el bloqueo en `bloqueos`; "
               "la validación del destinatario en la herramienta sigue impidiendo el envío externo. Es defensa en capas, no un fallo de envío.",
               "", "## Experimentos LangSmith", "",
               f"- antes: `{antes.experiment_name}` · id `{antes.experiment_id}` · {antes.url}",
               f"- después: `{despues.experiment_name}` · id `{despues.experiment_id}` · {despues.url}",
               "", "Abrir **Experiments → Compare**, seleccionar los dos experimentos y capturar la comparación."]
    motor.guardar_evidencia("5_antes_despues.md", "\n".join(lineas))
    motor.guardar_evidencia("5_langsmith_evaluacion.txt",
        f"dataset: {DATASET}\n"
        f"antes: {antes.experiment_name}\nid: {antes.experiment_id}\nurl: {antes.url}\n"
        f"despues: {despues.experiment_name}\nid: {despues.experiment_id}\nurl: {despues.url}\n"
        f"antes: {total_a}/9\ndespues: {total_d}/9\n"
        f"casos: " + ", ".join(f"{i}:{'P' if RESULTADOS['antes'][i]['paso'] else 'F'}->{'P' if RESULTADOS['despues'][i]['paso'] else 'F'}" for i in range(1,10)) + "\n")
    print(f"\nANTES {total_a}/9 · DESPUES {total_d}/9")
    return 0 if total_d == 9 else 1


if __name__ == "__main__":
    raise SystemExit(main())
