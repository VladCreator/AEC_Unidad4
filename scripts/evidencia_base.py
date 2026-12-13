#!/usr/bin/env python3
"""Genera evidencia base (sin LLM): árbol, grafo, estado, herramientas, decisiones y validaciones."""
import inspect
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
import datos_aec
import motor
import p2_diseno as p2
import p3_herramientas as p3
import p5_controles as p5


class FakeLLM:
    def bind_tools(self, tools):
        return self

    def invoke(self, messages):
        raise RuntimeError("no se llama en la evidencia base")


datos_aec.reiniciar()
cp, store = motor.crear_memoria(False)
agente = motor.construir_agente(p3.HERRAMIENTAS, p3.TIER, p2.PROMPT, max_mensajes=p2.MAX_MENSAJES,
                                decidir=p5.decidir, redactar=p5.redactar,
                                filtro_entrada=p5.filtro_entrada, checkpointer=cp, store=store, llm=FakeLLM())
mmd = agente.get_graph().draw_mermaid()
motor.guardar_evidencia("2_grafo.mmd", mmd)
motor.guardar_evidencia("2_estado.txt", inspect.getsource(motor.Estado))
motor.guardar_evidencia("1_arbol.txt", motor.arbol(RAIZ))

filas = ["| Herramienta | Tipo | Nivel | Argumentos | Para qué sirve |", "|---|---|---|---|---|"]
for h in p3.HERRAMIENTAS:
    desc = (h.description or "").strip().split("\n")[0][:90]
    args = ", ".join(h.args.keys()) or "—"
    filas.append(f"| {h.name} | {p3.TIPO.get(h.name, '?')} | {p3.TIER.get(h.name, '?')} | {args} | {desc} |")
motor.guardar_evidencia("3_herramientas.md", "\n".join(filas))

tabla = "| Decisión | Opción elegida | Alternativa | Razón |\n|---|---|---|---|\n" + "\n".join(
    f"| {a} | {b} | {c} | {d} |" for a, b, c, d in p2.DECISIONES_DISENO)
motor.guardar_evidencia("2_decisiones.md", tabla)

print("Herramientas:", [(h.name, p3.TIER[h.name]) for h in p3.HERRAMIENTAS])
print("Nodos:", list(agente.get_graph().nodes))
print("Validaciones:")
aceptadas = motor.probar_validaciones(p3.HERRAMIENTAS, p3.ENTRADAS_MALAS)
print("aceptadas:", aceptadas)
