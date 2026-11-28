"""Revisión rápida de C# de Unity tras cada edición (lo usa el hook revisar_edicion.py).

revisar(path, texto) -> (errores, avisos)
  errores → se devuelven a Claude para que los corrija.
  avisos  → se le dan como contexto.
"""
import re
from pathlib import Path

EXTENSIONES = {".cs"}

METODOS_POR_FRAME = ("Update", "FixedUpdate", "LateUpdate", "OnGUI")
RX_CLASE = re.compile(r"^\s*(?:public\s+|internal\s+)?(?:sealed\s+|abstract\s+|partial\s+)*class\s+(\w+)\s*(?:<[^>]*>)?\s*:\s*([\w\.]+)")
RX_METODO_FRAME = re.compile(r"\bvoid\s+(" + "|".join(METODOS_POR_FRAME) + r")\s*\(\s*\)")
RX_COSTOSO = re.compile(r"\b(GetComponent(?:s|InChildren|InParent)?\s*<|GetComponent\s*\(|GameObject\.Find\w*\s*\(|"
                        r"FindObjectOfType|FindObjectsOfType|FindFirstObjectByType|FindAnyObjectByType|"
                        r"FindObjectsByType|Camera\.main\b|Resources\.Load)")
RX_CAMPO_PUBLICO = re.compile(r"^\s*public\s+(?!static\b|const\b|readonly\b|override\b|event\b|class\b|struct\b|enum\b|"
                              r"interface\b|record\b|abstract\b|virtual\b|delegate\b|async\b|void\b|partial\b|new\b)"
                              r"[\w<>\[\],\.\s\?]+?\s+(\w+)\s*(=[^;]*)?;\s*(//.*)?$")
BASES_UNITY = {"MonoBehaviour", "ScriptableObject", "NetworkBehaviour", "StateMachineBehaviour", "EditorWindow", "Editor"}


def _sin_comentario(linea: str) -> str:
    return linea.split("//", 1)[0]


def revisar(path: Path, texto: str):
    errores, avisos = [], []
    lineas = texto.splitlines()

    # MonoBehaviour / ScriptableObject: el archivo debe llamarse igual que la clase o Unity no puede usarlo
    for i, l in enumerate(lineas, 1):
        m = RX_CLASE.match(l)
        if m and m.group(2).split(".")[-1] in BASES_UNITY and "<" not in l.split(":")[0]:
            if m.group(1) != path.stem:
                errores.append(f"L{i}: la clase '{m.group(1)}' hereda de {m.group(2)} pero el archivo se llama "
                               f"'{path.name}'. Unity exige que coincidan (si no, no se puede añadir como componente/asset).")
            break

    # Trabajo costoso dentro de métodos que se ejecutan cada frame
    dentro, profundidad, metodo = False, 0, ""
    for i, l in enumerate(lineas, 1):
        s = _sin_comentario(l)
        if not dentro:
            m = RX_METODO_FRAME.search(s)
            if m:
                dentro, metodo, profundidad = True, m.group(1), 0
                if "{" not in s:
                    continue
            else:
                continue
        profundidad += s.count("{") - s.count("}")
        mc = RX_COSTOSO.search(s)
        if mc:
            avisos.append(f"L{i}: '{mc.group(1).strip('(<')}' dentro de {metodo}() se ejecuta cada frame → "
                          f"guárdalo en una variable en Awake/Start.")
        if "{" in s or "}" in s:
            if profundidad <= 0:
                dentro = False

    en_editor = False
    for i, l in enumerate(lineas, 1):
        s = _sin_comentario(l).strip()
        if s.startswith("#if UNITY_EDITOR"):
            en_editor = True
        elif s.startswith("#endif"):
            en_editor = False
        if not s:
            continue
        m = RX_CAMPO_PUBLICO.match(l)
        if m and "{" not in s and "=>" not in s:
            avisos.append(f"L{i}: campo público '{m.group(1)}' → mejor `[SerializeField] private` "
                          f"(se ve en el Inspector sin abrirlo a todo el código).")
        if re.search(r'\.text\s*=\s*\$?"', s) or re.search(r'\.SetText\s*\(\s*\$?"', s):
            avisos.append(f"L{i}: texto literal en la UI → usar el paquete Localization (LocalizedString) para que se pueda traducir.")
        if re.search(r'\b(SendMessage|BroadcastMessage)\s*\(\s*"|\bInvoke(Repeating)?\s*\(\s*"', s):
            avisos.append(f"L{i}: llamada por nombre en texto (SendMessage/Invoke) → frágil y lenta; usa eventos o referencias.")
        if re.search(r"\basync\s+void\b", s) and not re.search(r"\bvoid\s+On\w+\s*\(", s):
            avisos.append(f"L{i}: 'async void' oculta excepciones → usa 'async Task' / Awaitable salvo en manejadores de eventos.")
        if re.search(r"\?\.\s*\w", s) and re.search(r"\b(GetComponent|gameObject|transform)\b", s):
            avisos.append(f"L{i}: '?.' con objetos de Unity no detecta objetos destruidos → compara con '== null' o usa TryGetComponent.")
        if not en_editor and re.search(r"\busing\s+UnityEditor\s*;", s) and "/Editor/" not in path.as_posix():
            errores.append(f"L{i}: 'using UnityEditor' fuera de una carpeta Editor/ o de '#if UNITY_EDITOR' → la build fallará.")
    return errores, avisos
