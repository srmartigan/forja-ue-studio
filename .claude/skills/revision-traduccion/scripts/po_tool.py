#!/usr/bin/env python3
"""Herramienta de localización para proyectos de Unreal.

Subcomandos:
  resumen <carpeta_localizacion>          Estado de cada idioma (.po)
  exportar <archivo.po> --csv <salida>     Exporta entradas a CSV para revisar
  comprobar <archivo.po>                   Problemas técnicos y de calidad
  sin-localizar <carpeta_Source>           Texto al jugador que no es FText localizable
"""
import argparse
import csv
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

RE_MARCADOR = re.compile(r"\{[A-Za-z0-9_]*\}|%[sdif]")
RE_ETIQUETA = re.compile(r"</?[A-Za-z][^<>]*>|</>")


@dataclass
class Entrada:
    linea: int
    msgctxt: str = ""
    msgid: str = ""
    msgstr: str = ""
    comentarios: list = field(default_factory=list)
    fuzzy: bool = False

    @property
    def clave(self):
        return self.msgctxt or self.msgid[:40]


def _desescapar(s: str) -> str:
    return s.replace('\\"', '"').replace("\\n", "\n").replace("\\t", "\t").replace("\\\\", "\\")


class ErrorPO(Exception):
    pass


def parsear_po(texto: str):
    """Devuelve lista de Entrada. Lanza ErrorPO si la sintaxis es inválida."""
    entradas, actual, campo = [], None, None
    for n, raw in enumerate(texto.splitlines(), 1):
        linea = raw.strip()
        if not linea:
            if actual and (actual.msgid or actual.msgctxt):
                entradas.append(actual)
            actual, campo = None, None
            continue
        if actual is None:
            actual = Entrada(linea=n)
        if linea.startswith("#"):
            if linea.startswith("#,") and "fuzzy" in linea:
                actual.fuzzy = True
            actual.comentarios.append(linea)
            continue
        m = re.match(r'^(msgctxt|msgid|msgstr)(\[\d+\])?\s+"(.*)"$', linea)
        if m:
            campo = m.group(1)
            setattr(actual, campo, _desescapar(m.group(3)))
            continue
        m = re.match(r'^"(.*)"$', linea)
        if m and campo:
            setattr(actual, campo, getattr(actual, campo) + _desescapar(m.group(1)))
            continue
        if linea.startswith("msgid_plural"):
            continue
        raise ErrorPO(f"línea {n}: sintaxis no válida → {raw[:80]}")
    if actual and (actual.msgid or actual.msgctxt):
        entradas.append(actual)
    # El encabezado tiene msgid vacío
    return [e for e in entradas if e.msgid]


def leer_po(path: Path):
    return parsear_po(path.read_text(encoding="utf-8-sig", errors="replace"))


def problemas(entradas, umbral_longitud=1.3, es_origen=False):
    """es_origen=True para el .po del idioma original (msgstr == msgid es lo normal)."""
    out = []
    for e in entradas:
        if not e.msgstr:
            out.append((e, "VACÍA", "sin traducir"))
            continue
        if e.fuzzy:
            out.append((e, "FUZZY", "marcada como dudosa"))
        a, b = sorted(RE_MARCADOR.findall(e.msgid)), sorted(RE_MARCADOR.findall(e.msgstr))
        if a != b:
            out.append((e, "MARCADORES", f"original {a} ≠ traducción {b}"))
        a, b = sorted(RE_ETIQUETA.findall(e.msgid)), sorted(RE_ETIQUETA.findall(e.msgstr))
        if a != b:
            out.append((e, "ETIQUETAS", f"original {a} ≠ traducción {b}"))
        if e.msgid.count("\n") != e.msgstr.count("\n"):
            out.append((e, "SALTOS", f"{e.msgid.count(chr(10))} vs {e.msgstr.count(chr(10))} saltos de línea"))
        if not es_origen and e.msgid.strip() == e.msgstr.strip() and len(e.msgid) > 3 and re.search(r"[A-Za-z]{3}", e.msgid):
            out.append((e, "IDÉNTICA", "igual que el original (¿sin traducir?)"))
        if len(e.msgid) >= 8 and len(e.msgstr) > len(e.msgid) * umbral_longitud:
            pct = (len(e.msgstr) / len(e.msgid) - 1) * 100
            out.append((e, "LARGA", f"+{pct:.0f}% de longitud (riesgo en UI)"))
        if e.msgid[:1].isspace() != e.msgstr[:1].isspace() or e.msgid[-1:].isspace() != e.msgstr[-1:].isspace():
            out.append((e, "ESPACIOS", "espacios al inicio/fin distintos"))
    return out


def cmd_resumen(a):
    raiz = Path(a.carpeta)
    pos = sorted(raiz.rglob("*.po"))
    if not pos:
        print(f"No hay .po en {raiz}. Exporta los textos desde el Localization Dashboard.")
        return 1
    print(f"{'Idioma/archivo':<45}{'total':>7}{'vacías':>8}{'fuzzy':>7}{'avisos':>8}")
    for p in pos:
        try:
            ents = leer_po(p)
        except ErrorPO as ex:
            print(f"{str(p.relative_to(raiz)):<45}  ERROR: {ex}")
            continue
        vac = sum(1 for e in ents if not e.msgstr)
        fz = sum(1 for e in ents if e.fuzzy)
        av = len([x for x in problemas(ents, es_origen=p.parent.name.lower() == a.origen_idioma.lower()) if x[1] not in ("VACÍA", "FUZZY")])
        print(f"{str(p.relative_to(raiz)):<45}{len(ents):>7}{vac:>8}{fz:>7}{av:>8}")
    return 0


def cmd_exportar(a):
    ents = leer_po(Path(a.po))
    with open(a.csv, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(["linea", "clave", "original", "traduccion", "fuente", "nota_revisor", "propuesta"])
        for e in ents:
            fuente = " ".join(c[2:].strip() for c in e.comentarios if c.startswith("#:"))
            w.writerow([e.linea, e.clave, e.msgid, e.msgstr, fuente, "", ""])
    print(f"Exportadas {len(ents)} entradas a {a.csv}")
    return 0


def cmd_comprobar(a):
    try:
        ents = leer_po(Path(a.po))
    except ErrorPO as ex:
        print(f"ERROR de sintaxis: {ex}")
        return 2
    ps = problemas(ents, es_origen=a.origen)
    if not ps:
        print(f"OK — {len(ents)} entradas sin problemas.")
        return 0
    por_tipo = {}
    for e, tipo, det in ps:
        por_tipo.setdefault(tipo, []).append((e, det))
    for tipo, lista in por_tipo.items():
        print(f"\n## {tipo} ({len(lista)})")
        for e, det in lista[: a.max]:
            print(f"  L{e.linea} [{e.clave}] {det}\n     EN: {e.msgid[:90]!r}\n     TR: {e.msgstr[:90]!r}")
        if len(lista) > a.max:
            print(f"  ... y {len(lista) - a.max} más")
    graves = sum(1 for _, t, _ in ps if t in ("MARCADORES", "ETIQUETAS"))
    return 1 if graves else 0


RE_SIN_LOC = [
    (re.compile(r'FText::FromString\s*\(\s*(TEXT\()?\s*"'), "FText::FromString con literal → usar LOCTEXT"),
    (re.compile(r'FText::AsCultureInvariant\s*\(\s*(TEXT\()?\s*"'), "AsCultureInvariant con literal (no se traduce)"),
    (re.compile(r'INVTEXT\s*\('), "INVTEXT no se localiza"),
    (re.compile(r'SetText\s*\(\s*FText::FromString'), "SetText con FromString"),
]


def cmd_sin_localizar(a):
    total = 0
    for p in sorted(Path(a.carpeta).rglob("*")):
        if p.suffix not in (".cpp", ".h"):
            continue
        for n, linea in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if "UE_LOG" in linea or linea.strip().startswith("//"):
                continue
            for rx, msg in RE_SIN_LOC:
                if rx.search(linea):
                    print(f"{p}:{n}: {msg}\n    {linea.strip()[:110]}")
                    total += 1
    print(f"\nTotal: {total} posibles textos sin localizar.")
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("resumen"); s.add_argument("carpeta"); s.add_argument("--origen-idioma", default="en"); s.set_defaults(f=cmd_resumen)
    s = sub.add_parser("exportar"); s.add_argument("po"); s.add_argument("--csv", required=True); s.set_defaults(f=cmd_exportar)
    s = sub.add_parser("comprobar"); s.add_argument("po"); s.add_argument("--max", type=int, default=25); s.add_argument("--origen", action="store_true", help="es el .po del idioma original"); s.set_defaults(f=cmd_comprobar)
    s = sub.add_parser("sin-localizar"); s.add_argument("carpeta"); s.set_defaults(f=cmd_sin_localizar)
    a = ap.parse_args()
    sys.exit(a.f(a))


if __name__ == "__main__":
    main()
