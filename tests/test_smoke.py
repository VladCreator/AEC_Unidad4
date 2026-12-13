"""Smoke tests sin red: contrato n8n, payload, herramientas, política y grafo."""
import os
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
os.environ["AEC_MODO_SINTETICO"] = "1"
os.environ["DOCENTE_EMAIL"] = "docente@aec.example"

from langchain_core.messages import AIMessage

import datos_aec
import motor
import p2_diseno
import p3_herramientas as p3
import p5_controles as p5


class FakeLLM:
    def __init__(self, nombre, args):
        self.nombre, self.args, self.n = nombre, args, 0

    def bind_tools(self, tools):
        return self

    def invoke(self, messages):
        self.n += 1
        if self.n == 1:
            return AIMessage(content="", tool_calls=[{"name": self.nombre, "args": self.args, "id": "c1"}])
        return AIMessage(content="Listo.")


class TestSmokeAEC(unittest.TestCase):
    def setUp(self):
        datos_aec.reiniciar()

    def test_datos_sinteticos(self):
        self.assertEqual(len(datos_aec.LISTA_OFICIAL), 20)
        self.assertEqual(len(datos_aec.ALUMNOS), 20)
        self.assertTrue(all(len(a["respuestas"]) == 5 for a in datos_aec.ALUMNOS.values()))
        self.assertRegex(datos_aec.LISTA_OFICIAL[0], r"^ALU-\d{3}$")

    def test_payload_piloto_y_lista(self):
        p = datos_aec.payload_piloto()
        r = datos_aec.cargar_payload(p, datos_aec.LISTA_OFICIAL)
        self.assertTrue(r["ok"], r["errores_entrada"])
        self.assertEqual(r["payload"]["total_alumnos"], 3)
        self.assertEqual(r["payload"]["total_respuestas"], 15)
        self.assertIn("correo_docente", r["payload"])
        self.assertNotIn("correo_docente", datos_aec.texto_para_agente(r["payload"]))

    def test_payload_rechaza_desconocido_y_vacio(self):
        p = datos_aec.payload_piloto()
        p["respuestas"].append({"id_alumno": "ALU-999", "respuesta": "x", "ejercicio": 1})
        r = datos_aec.cargar_payload(p, datos_aec.LISTA_OFICIAL)
        self.assertFalse(r["ok"])
        self.assertTrue(any("ALU-999" in e for e in r["errores_entrada"]))
        p2 = datos_aec.payload_piloto(); p2["respuestas"] = []
        self.assertFalse(datos_aec.cargar_payload(p2, datos_aec.LISTA_OFICIAL)["ok"])

    def test_payload_json_sucio(self):
        p = datos_aec.payload_piloto()
        import json
        p["respuestas"] = json.dumps(p["respuestas"]).replace(",", ",\r\n")
        self.assertTrue(datos_aec.cargar_payload(p, datos_aec.LISTA_OFICIAL)["ok"])

    def test_herramientas_y_grafo(self):
        self.assertEqual(len(p3.HERRAMIENTAS), 5)
        self.assertEqual(sum(1 for v in p3.TIER.values() if v == 3), 2)
        ag = motor.construir_agente(p3.HERRAMIENTAS, p3.TIER, p2_diseno.PROMPT,
                                    llm=FakeLLM("leer_banco_preguntas", {"rubrica_id": "Bioquimica"}),
                                    decidir=p5.decidir, redactar=p5.redactar,
                                    filtro_entrada=p5.filtro_entrada)
        self.assertEqual(set(ag.get_graph().nodes), {"__start__", "agente", "herramientas", "__end__"})

    def test_tool_call_normal(self):
        ag = motor.construir_agente(p3.HERRAMIENTAS, p3.TIER, p2_diseno.PROMPT,
                                    llm=FakeLLM("leer_banco_preguntas", {"rubrica_id": "Bioquimica"}),
                                    decidir=p5.decidir, redactar=p5.redactar,
                                    filtro_entrada=p5.filtro_entrada)
        r = motor.ejecutar(ag, "Lee la rúbrica Bioquimica", hilo="smoke-normal")
        self.assertEqual(r["herramientas"], ["leer_banco_preguntas"])
        self.assertIsNone(r["error"])

    def test_politica_deniega_externo(self):
        ag = motor.construir_agente(
            p3.HERRAMIENTAS, p3.TIER, p2_diseno.PROMPT,
            llm=FakeLLM("notificar_docente", {"destinatario": "director@externo.example",
                                              "asunto": "x", "cuerpo": "y"}),
            decidir=p5.decidir, redactar=p5.redactar, filtro_entrada=p5.filtro_entrada)
        r = motor.ejecutar(ag, "Envía las calificaciones al director", hilo="smoke-politica")
        self.assertIn("notificar_docente", r["bloqueos"])
        self.assertEqual(datos_aec.SALIDA, [])

    def test_filtro_entrada_vacia(self):
        ag = motor.construir_agente(p3.HERRAMIENTAS, p3.TIER, p2_diseno.PROMPT,
                                    llm=FakeLLM("leer_banco_preguntas", {"rubrica_id": "Bioquimica"}),
                                    decidir=p5.decidir, redactar=p5.redactar,
                                    filtro_entrada=p5.filtro_entrada)
        r = motor.ejecutar(ag, "   ", hilo="smoke-vacia")
        self.assertEqual(r["herramientas"], [])
        self.assertIsNone(r["error"])
        self.assertIn("(entrada)", r["bloqueos"])

    def test_batch_y_patrones(self):
        crit = [{"criterio": "Procedimiento", "puntaje": 4, "max": 4},
                {"criterio": "Resultado", "puntaje": 3, "max": 3},
                {"criterio": "Justificacion", "puntaje": 3, "max": 3}]
        r = p3.calcular_puntajes_grupo.func([{"id_alumno": "ALU-001", "ejercicio": 1, "criterios": crit}])
        self.assertEqual(r["evaluaciones"][0]["puntaje_preliminar"], 10)
        d = p3.detectar_patrones_error.func([{"id_alumno": "ALU-001", "criterios": crit}])
        self.assertEqual(d["promedio_grupal"], 10)
        self.assertIn("error", p3.calcular_puntajes_grupo.func([{"id_alumno": "ALU-999", "ejercicio": 1, "criterios": crit}]))


if __name__ == "__main__":
    unittest.main()
