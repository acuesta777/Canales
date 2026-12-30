"""Reparto de un hueco entre clips de relleno (lo usan render.py y armar_relleno.py: deben coincidir)."""
import random

MIN_CLIP, MAX_CLIP = 3.0, 7.0  # duración variable: un ritmo fijo de 5 s se nota como plantilla


def pieza(resto, fin=0.0):
    """Duración (3–7 s) de la próxima pieza de relleno cuando quedan `resto` s hasta el próximo evento fijo.
    Depende de `resto` y de dónde termina el hueco (`fin`), así dos huecos iguales no se cortan igual y la propuesta y el render cortan igual. Nunca deja una sobra menor de 3 s."""
    if resto <= MAX_CLIP:
        return resto
    d = random.Random(f"{int(round(fin))}-{int(round(resto * 2))}").uniform(MIN_CLIP, MAX_CLIP)
    return min(d, resto - MIN_CLIP)
