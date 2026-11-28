---
name: revision-traduccion
description: Flujo para revisar y corregir la localización EN/ES de un juego de Unreal (archivos .po del Localization Dashboard, String Tables CSV), detectar texto sin localizar en C++ y validar marcadores. Usar cuando se hable de traducción, textos, idiomas, inglés o localización.
---

# Revisión de traducción

## Dónde están los textos en Unreal
- `Content/Localization/Game/<idioma>/Game.po` — exportados desde el **Localization Dashboard**
  (Export Text). Es texto plano: se puede revisar y editar.
- `.archive` / `.manifest` — los genera el motor; **no editar a mano**.
- `.locres` — binario compilado; **nunca** editar.
- String Tables: assets `.uasset`; exportar a CSV (MCP o editor) para revisarlas.
- Textos en C++: `LOCTEXT` / `NSLOCTEXT`.

## Paso a paso
1. **Exportar** (Director o MCP): Localization Dashboard → Gather Text → Export Text.
2. **Inventario**:
   ```bash
   python .claude/skills/revision-traduccion/scripts/po_tool.py resumen Content/Localization/Game
   python .claude/skills/revision-traduccion/scripts/po_tool.py exportar Content/Localization/Game/es/Game.po --csv docs/localizacion/revision-es.csv
   python .claude/skills/revision-traduccion/scripts/po_tool.py comprobar Content/Localization/Game/es/Game.po
   ```
   `comprobar` señala: vacías, marcadores distintos, etiquetas `<>` distintas, saltos de línea
   distintos, traducción idéntica al original y textos >30 % más largos.
3. **Texto sin localizar en C++**:
   ```bash
   python .claude/skills/revision-traduccion/scripts/po_tool.py sin-localizar Source
   ```
4. **Revisar** por lotes de ~50 entradas, empezando por menús/UI (lo que más se ve) y luego
   diálogos/notas por nivel. Aplicar el glosario `docs/localizacion/glosario.md`.
5. **Editar** el `.po` (solo `msgstr`, o el `msgid` del idioma origen si el inglés está mal: en ese
   caso el cambio real se hace en la fuente — `LOCTEXT`, String Table o asset — y se avisa).
6. **Importar y compilar** (Director o MCP): Import Text → Compile Text. Probar el juego en ambos idiomas.

## Cómo informar al Director (que no domina el inglés)
Tabla: `Clave | Inglés antes | Inglés después | Qué significa (español) | Motivo`.
Explica en español los matices: "‘You’re done for’ suena más natural que ‘You are finished’; significa ‘estás acabado’".

## Errores típicos de un inglés escrito por hispanohablantes
- Falsos amigos: *actually* ≠ actualmente, *sensible* ≠ sensible, *library* ≠ librería, *assist* ≠ asistir.
- Calcos: "make a photo", "I have 20 years", "explain me", "the people is".
- Mayúsculas en títulos (Title Case en menús en inglés), signos ¿¡ que no existen en inglés.
- Tiempos verbales en notas/diarios: el pasado narrativo en inglés es *simple past*, no *present perfect*.
