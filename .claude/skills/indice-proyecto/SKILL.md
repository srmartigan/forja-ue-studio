---
name: indice-proyecto
description: Índice del proyecto de Unreal (clases C++, UFUNCTION/UPROPERTY, assets por tipo, mapas, Blueprints con su clase padre y dependencias, textos localizados) para encontrar cosas rápido. Usar ANTES de buscar a mano con grep/glob por el proyecto, para preguntas como "¿dónde está…?", "¿qué hereda de…?", "¿qué Blueprint usa…?", "¿en qué nota aparece…?", o para regenerar el índice.
---

# Índice del proyecto

El índice vive en `.claude/indice/` (no se sube a git; se regenera solo).
**Se actualiza en segundo plano**: al abrir cada sesión y cada vez que se edita un `.h/.cpp/.po`,
un hook lanza `indexar.py --segundo-plano --si-cambio`, que corre como proceso aparte y no bloquea nada.

## 1. Para orientarse: leer `INDICE.md`
`.claude/indice/INDICE.md` — resumen: módulos, mapas, assets por tipo, carpetas, clases C++ con su padre, Blueprints por clase padre.

## 2. Para encontrar algo: `buscar.py` (mucho más rápido que grep sobre el proyecto)
```bash
S=.claude/skills/indice-proyecto/scripts
python $S/buscar.py Door                       # todo lo que se llame "door": clases, funciones, assets, textos
python $S/buscar.py Interact --en funciones
python $S/buscar.py "sótano" --en textos       # en qué claves/notas aparece un texto (ES o EN)
python $S/buscar.py --hijos ACharacter         # qué clases C++ y Blueprints heredan de ACharacter
python $S/buscar.py --usa /Game/Audio/S_Scream # qué Blueprints/mapas dependen de un asset
python $S/buscar.py --tipo Map                 # todos los mapas
```
Después de localizar el archivo y la línea, abrir solo ese archivo.

## 3. Regenerar a mano
```bash
python $S/indexar.py                          # en primer plano, muestra el resumen
python $S/indexar.py --segundo-plano          # proceso aparte, vuelve al instante
python $S/indexar.py --vigilar 30             # se queda corriendo en otra terminal y reindexa al ver cambios
```
- Un cerrojo (`.claude/indice/.lock`) impide dos indexaciones a la vez; si hubo cambios durante una, se repite una vez al terminar.
- El C++ tiene caché por archivo: solo se relee lo que cambió.
- Log del proceso en segundo plano: `.claude/indice/indexar.log`.

## 4. Blueprints (desde el editor)
Desde fuera, los `.uasset` son binarios: el índice solo sabe nombre, carpeta y tipo por prefijo
(`BP_`, `WBP_`, `DT_`, `M_`…). Para saber **clase padre y dependencias** de cada Blueprint:
ejecutar `scripts/exportar_desde_editor.py` dentro del editor (Tools → Execute Python Script, o
consola `py "<ruta>"`, o vía MCP). Procesa por lotes en cada tick, así que el editor no se congela.
Genera `blueprints.json`, que la siguiente indexación incorpora a `INDICE.md`.
Repetirlo de vez en cuando (p. ej. al empezar un sprint o tras crear muchos Blueprints).

## Si el índice no encuentra algo
1. Puede ser reciente: `indexar.py --si-cambio` (tarda segundos) y volver a buscar.
2. Puede no seguir la convención de prefijos → buscar por ruta: `buscar.py Maps/Hotel`.
3. Solo entonces usar Grep/Glob directamente.
