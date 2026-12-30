"""Enlace del dashboard DE UN PERSONAJE (nunca la raíz :5001). Uso: python3 url_dashboard.py <carpeta>"""
import pathlib, sys

RAIZ = pathlib.Path(__file__).resolve().parent


def url(carpeta):
    rel = pathlib.Path(carpeta).resolve().relative_to(RAIZ)
    return f"http://localhost:5001/aprobar/{rel.as_posix()}/"


if __name__ == "__main__":
    print(url(sys.argv[1]))
