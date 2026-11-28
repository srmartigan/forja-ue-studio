"""Exporta datos de assets desde DENTRO del editor de Unreal → .claude/indice/blueprints.json

Lo que no se puede leer de los .uasset binarios desde fuera (clase real, clase padre de cada
Blueprint, dependencias) se saca del Asset Registry del editor. No abre ni modifica ningún asset.

Cómo ejecutarlo (cualquiera de las tres):
  - Editor → Tools → Execute Python Script… → elegir este archivo
  - Consola del editor (Cmd):  py "<ruta>/.claude/skills/indice-proyecto/scripts/exportar_desde_editor.py"
  - Vía MCP de Unreal, si expone ejecución de Python

Trabaja POR LOTES en cada tick del editor: el editor no se congela aunque haya miles de assets.
Requiere el plugin "Python Editor Script Plugin" activado.
"""
import json
import os
import time

import unreal

LOTE = 200          # assets procesados por tick
RAICES = ["/Game"]  # añade "/MiPlugin" si quieres incluir contenido de plugins
CON_DEPENDENCIAS = True


def _ruta_salida():
    proyecto = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
    carpeta = os.path.join(proyecto, ".claude", "indice")
    os.makedirs(carpeta, exist_ok=True)
    return os.path.join(carpeta, "blueprints.json")


def _clase(ad):
    try:
        return str(ad.asset_class_path.asset_name)
    except Exception:
        return str(getattr(ad, "asset_class", ""))


def _tag(ad, nombre):
    try:
        v = ad.get_tag_value(nombre)
        return str(v) if v else ""
    except Exception:
        return ""


def _limpiar_padre(valor):
    # "/Script/CoreUObject.Class'/Script/MiJuego.MiClaseBase'" → "MiClaseBase"
    if not valor:
        return ""
    v = valor.split("'")[-2] if "'" in valor else valor
    v = v.split(".")[-1]
    return v[:-2] if v.endswith("_C") else v


class Exportador:
    def __init__(self):
        self.reg = unreal.AssetRegistryHelpers.get_asset_registry()
        self.assets = []
        for r in RAICES:
            self.assets += list(self.reg.get_assets_by_path(r, recursive=True))
        self.i = 0
        self.salida = []
        self.t0 = time.time()
        self.opciones = None
        try:
            self.opciones = unreal.AssetRegistryDependencyOptions(include_soft_package_references=True,
                                                                  include_hard_package_references=True)
        except Exception:
            pass
        unreal.log(f"[indice] Exportando {len(self.assets)} assets por lotes de {LOTE}…")
        self.handle = unreal.register_slate_post_tick_callback(self.tick)

    def tick(self, _dt):
        fin = min(self.i + LOTE, len(self.assets))
        for ad in self.assets[self.i:fin]:
            clase = _clase(ad)
            if clase not in ("Blueprint", "WidgetBlueprint", "AnimBlueprint", "EditorUtilityBlueprint",
                             "EditorUtilityWidgetBlueprint", "World", "DataTable", "DataAsset", "LevelSequence"):
                continue
            paquete = str(ad.package_name)
            item = {"nombre": str(ad.asset_name), "ruta": paquete, "clase": clase,
                    "padre": _limpiar_padre(_tag(ad, "ParentClass")),
                    "padre_nativo": _limpiar_padre(_tag(ad, "NativeParentClass"))}
            if clase == "DataTable":
                item["struct_fila"] = _limpiar_padre(_tag(ad, "RowStructure"))
            if CON_DEPENDENCIAS and self.opciones is not None:
                try:
                    deps = self.reg.get_dependencies(paquete, self.opciones) or []
                    item["dependencias"] = sorted(str(d) for d in deps if str(d).startswith("/Game"))[:200]
                except Exception:
                    pass
            self.salida.append(item)
        self.i = fin
        if self.i >= len(self.assets):
            unreal.unregister_slate_post_tick_callback(self.handle)
            with open(_ruta_salida(), "w", encoding="utf-8") as fh:
                json.dump({"generado": time.time(), "blueprints": self.salida}, fh, ensure_ascii=False, indent=1)
            unreal.log(f"[indice] Listo: {len(self.salida)} entradas en {time.time() - self.t0:.1f}s → {_ruta_salida()}")
            unreal.log("[indice] Ejecuta indexar.py (o espera al siguiente indexado en segundo plano) para incluirlo en INDICE.md")


_exportador = Exportador()
