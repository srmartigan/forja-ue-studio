---
name: revision-traduccion
description: Flujo para revisar y corregir la localización EN/ES de un juego (archivos .po, CSV o JSON de traducción, String Tables del motor), detectar texto sin localizar en el código y validar marcadores. Usar cuando se hable de traducción, textos, idiomas, inglés o localización.
---

# Revisión de traducción

## Dónde están los textos
Depende del motor: consulta la skill **`motor`** (sección *Localización*). Resumen:
| Motor | Textos editables | No tocar |
|---|---|---|
| Unreal | `Content/Localization/Game/<idioma>/Game.po` (Localization Dashboard → Export Text) | `.archive`, `.manifest`, `.locres`, String Tables `.uasset` (exportarlas a CSV) |
| Unity | Exportación CSV/XLIFF de las String Tables del paquete Localization | Los assets `.asset` de las tablas (se reimporta desde el editor) |
| Godot | `.po` / `.csv` de traducción del proyecto | `.translation` (los genera el editor) |
| Web | Archivos JSON o `.po` de i18n del proyecto | Los generados en la carpeta de build |

La ruta del proyecto está en `studio.config.json → idiomas.ruta_localizacion`.

## Paso a paso
1. **Exportar** desde el motor si hace falta (Director o vía MCP).
2. **Inventario** (para `.po`; con CSV/JSON, leer el archivo directamente):
   ```bash
   S=.claude/skills/revision-traduccion/scripts
   python $S/po_tool.py resumen <ruta_localizacion>
   python $S/po_tool.py exportar <ruta_localizacion>/es/<archivo>.po --csv docs/localizacion/revision-es.csv
   python $S/po_tool.py comprobar <ruta_localizacion>/es/<archivo>.po
   ```
   `comprobar` señala: vacías, marcadores distintos, etiquetas `<>` distintas, saltos de línea
   distintos, traducción idéntica al original y textos >30 % más largos.
3. **Texto sin localizar en el código**: cadenas visibles por el jugador escritas a pelo. En Unreal:
   `python $S/po_tool.py sin-localizar Source`. En otros motores, buscar asignaciones de texto a la UI
   con literales (la skill `estandares-codigo` dice qué API de localización usar).
4. **Revisar** por lotes de ~50 entradas, empezando por menús/UI (lo que más se ve) y luego
   diálogos/notas por nivel. Aplicar el glosario `docs/localizacion/glosario.md`.
5. **Editar** solo la traducción (o el texto origen si el inglés está mal: en ese caso el cambio real se
   hace en la fuente —código, tabla o asset— y se avisa).
6. **Importar y compilar** en el motor (Director o MCP) y probar el juego en ambos idiomas.

## Cómo informar al Director (que no domina el inglés)
Tabla: `Clave | Inglés antes | Inglés después | Qué significa (español) | Motivo`.
Explica en español los matices: "‘You’re done for’ suena más natural que ‘You are finished’; significa ‘estás acabado’".

## Errores típicos de un inglés escrito por hispanohablantes
- Falsos amigos: *actually* ≠ actualmente, *sensible* ≠ sensible, *library* ≠ librería, *assist* ≠ asistir.
- Calcos: "make a photo", "I have 20 years", "explain me", "the people is".
- Mayúsculas en títulos (Title Case en menús en inglés), signos ¿¡ que no existen en inglés.
- Tiempos verbales en notas/diarios: el pasado narrativo en inglés es *simple past*, no *present perfect*.
