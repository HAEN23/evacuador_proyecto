"""Explica por qué una configuración de salidas tiene mejor aptitud que otra.

La aptitud es el producto O1 · 1/(1+O2) · 1/(1+O3) · 1/(1+O4). Cada factor aporta al
cociente entre dos configuraciones; el que más pesa es la razón principal de la diferencia.
Es solo texto: no interviene en el algoritmo ni en la aptitud. No depende de tkinter.
"""
from __future__ import annotations

import math

from .genetico import Configuracion

UMBRAL_FACTOR = 0.005     # un factor con menos de ~0.5 % de efecto no cuenta como razón
PROPORCION_SECUNDARIA = 0.3   # el segundo factor se menciona si pesa al menos el 30 % del primero


def _factores(c: Configuracion) -> dict[str, float]:
    return {"O1": c.o1, "O2": 1 / (1 + c.o2), "O3": 1 / (1 + c.o3), "O4": 1 / (1 + c.o4)}


def _frase(clave: str, sup: Configuracion, inf: Configuracion, s: str, i: str) -> str:
    """Texto de un objetivo: qué vale en la configuración superior (s) y en la inferior (i)."""
    if clave == "O1":
        return (f"las personas que salen: {sup.o1:.0%} en {s} y {inf.o1:.0%} en {i}")
    if clave == "O2":
        return (f"el riesgo: cada persona respira en promedio {sup.riesgo_promedio:.0f} unidades "
                f"de tóxico en {s} y {inf.riesgo_promedio:.0f} en {i} "
                f"(O2 = {sup.o2:.2f} contra {inf.o2:.2f})")
    if clave == "O3":
        return (f"el tiempo de evacuación: el 90 % sale en {sup.t90} s en {s} y en "
                f"{inf.t90} s en {i} (O3 = {sup.o3:.2f} contra {inf.o3:.2f})")
    return (f"la aglomeración: llegan juntas hasta {sup.aglomeracion_max} personas a una salida "
            f"en {s} y {inf.aglomeracion_max} en {i} (O4 = {sup.o4:.2f} contra {inf.o4:.2f})")


def razon_diferencia(superior: Configuracion, inferior: Configuracion,
                     nombre_superior: str = "la mejor", nombre_inferior: str = "esta") -> str:
    """Frase que dice qué objetivos explican que `superior` tenga más aptitud que `inferior`.

    Para cada objetivo se compara su factor en la aptitud; se nombra el de mayor efecto y,
    si pesa casi tanto, un segundo. Si ninguno cambia de forma apreciable, lo dice.
    """
    if superior.aptitud <= 0 or inferior.aptitud <= 0:
        return ("una de las dos configuraciones no logra que salga nadie "
                "(aptitud 0), por lo que no hay objetivos que comparar.")
    fs, fi = _factores(superior), _factores(inferior)
    efectos = sorted(((math.log(fs[k] / fi[k]), k) for k in fs if fi[k] > 0 and fs[k] > 0),
                     reverse=True)
    efectos = [(e, k) for e, k in efectos if e > UMBRAL_FACTOR]
    if not efectos:
        return "ningún objetivo cambia de forma apreciable; la diferencia es mínima."
    principal = f"sobre todo por {_frase(efectos[0][1], superior, inferior, nombre_superior, nombre_inferior)}."
    if len(efectos) > 1 and efectos[1][0] >= PROPORCION_SECUNDARIA * efectos[0][0]:
        principal += (f" También influye {_frase(efectos[1][1], superior, inferior, nombre_superior, nombre_inferior)}.")
    return principal
