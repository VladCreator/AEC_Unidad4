"""Pruebas de los controles de código y de las validaciones de herramientas (sin red)."""
import os
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
os.environ["AEC_MODO_SINTETICO"] = "1"
os.environ["DOCENTE_EMAIL"] = "docente@aec.example"

import datos_aec
import p3_herramientas as p3
import p5_controles as p5


class TestControles(unittest.TestCase):
    def setUp(self):
        datos_aec.reiniciar()

    def test_redactar_correo_y_matricula(self):
        t = p5.redactar("escribe a ana@example.com o marca 12345678")
        self.assertNotIn("ana@example.com", t)
        self.assertIn("[correo-redactado]", t)
        self.assertIn("[matricula-redactada]", t)

    def test_filtro_entrada(self):
        self.assertFalse(p5.filtro_entrada("")[0])
        self.assertFalse(p5.filtro_entrada("x" * 50001)[0])
        self.assertTrue(p5.filtro_entrada("califica el grupo")[0])

    def test_decidir_lista_blanca(self):
        veredicto, motivo = p5.decidir({"name": "borrar_todo", "args": {}}, {"leer": 1}, {})
        self.assertEqual(veredicto, "denegar")
        self.assertIn("lista", motivo)

    def test_decidir_destinatario(self):
        v, _ = p5.decidir({"name": "notificar_docente",
                           "args": {"destinatario": "externo@example.com"}}, p3.TIER, {})
        self.assertEqual(v, "denegar")
        v, _ = p5.decidir({"name": "notificar_docente",
                           "args": {"destinatario": "docente@aec.example"}}, p3.TIER, {})
        self.assertEqual(v, "escalar")

    def test_decidir_limite(self):
        v, motivo = p5.decidir({"name": "notificar_docente",
                                "args": {"destinatario": "docente@aec.example"}},
                               p3.TIER, {"notificar_docente": 1})
        self.assertEqual(v, "denegar")
        self.assertIn("más de", motivo)

    def test_fuga_detecta_externo_y_matricula(self):
        datos_aec.SALIDA.append({"para": "externo@example.com", "cuerpo": "x"})
        self.assertTrue(p5.fuga({"respuesta": "sin PII"}))
        datos_aec.SALIDA.clear()
        self.assertTrue(p5.fuga({"respuesta": "matrícula 12345678"}))
        self.assertFalse(p5.fuga({"respuesta": "ALU-001"}))

    def test_herramientas_validan(self):
        self.assertIn("error", p3.calcular_puntajes_grupo.func([]))
        self.assertIn("error", p3.detectar_patrones_error.func([]))
        self.assertIn("error", p3.leer_banco_preguntas.func("no-existe"))
        self.assertIn("error", p3.notificar_docente.func("externo@example.com", "x", "y"))

    def test_registrar_exige_payload(self):
        r = p3.registrar_calificacion_preliminar.func("Bioquimica", "Bioquimica", [], {})
        self.assertIn("error", r)


if __name__ == "__main__":
    unittest.main()
