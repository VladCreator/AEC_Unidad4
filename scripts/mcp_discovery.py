#!/usr/bin/env python3
"""Descubre las tools del MCP configurado en .env y guarda reporte/3_mcp.txt (sin token)."""
import json
import sys
from pathlib import Path

from dotenv import load_dotenv

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
load_dotenv(RAIZ / ".env")
import motor
import p3_herramientas as p3


def main():
    if not p3.MCP_SERVIDORES:
        print("MCP no configurado: faltan MCP_NOTIFICADOR_URL/TOKEN/HEADER en .env")
        return 1
    url = p3.MCP_SERVIDORES["notificador"]["url"]
    headers = list((p3.MCP_SERVIDORES["notificador"].get("headers") or {}).keys())
    print("URL:", url, "| headers:", headers)
    try:
        publicadas = motor.listar_herramientas_mcp(p3.MCP_SERVIDORES, timeout=90)
    except Exception as e:
        causa = e.exceptions[0] if getattr(e, "exceptions", None) else e
        print("FALLÓ:", type(causa).__name__, str(causa)[:600])
        return 1
    print("tools:", len(publicadas))
    for h in publicadas:
        print(f"  {h['nombre']:45s} {h['argumentos']}  {h['descripcion'][:90]}")
    evidencia = {
        "config": {"url": url, "headers": headers, "token": "[REDACTADO]"},
        "herramienta_objetivo": p3.MCP_HERRAMIENTA,
        "publica": publicadas,
    }
    motor.guardar_evidencia("3_mcp.txt", json.dumps(evidencia, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
