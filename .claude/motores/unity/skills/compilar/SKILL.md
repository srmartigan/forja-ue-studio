---
name: compilar
description: Comprueba que el proyecto de Unity compila, ejecuta sus tests (EditMode/PlayMode) o lanza una build por línea de comandos, y resume los errores de C#. Usar después de cualquier cambio en scripts .cs, o cuando el Director pida "compila", "¿compila?" o "pasa los tests".
---

# Compilar y probar (Unity)

```bash
S=.claude/skills/compilar/scripts
python $S/unity.py                      # ¿compila? (batchmode; si el editor está abierto, lee su Editor.log)
python $S/unity.py --log-editor         # errores de la última compilación del editor abierto
python $S/unity.py --tests editmode     # tests EditMode (necesita el editor cerrado)
python $S/unity.py --tests playmode     # tests PlayMode (necesita el editor cerrado)
python $S/unity.py --metodo Build.Windows   # build con un método estático del proyecto (Editor/)
python $S/unity.py --dry-run            # muestra el comando sin ejecutarlo
```

El script lee la ruta del editor de `studio.config.json → motor.ruta` (o la deduce de la versión y de
Unity Hub) y resume: `archivo:línea CSxxxx mensaje`.

## Cómo trabajar
1. **Con el editor abierto** (lo normal): guardar los `.cs`, dejar que Unity recompile (al volver al editor
   o vía MCP) y leer los errores con `--log-editor` o con la consola del editor vía MCP.
2. **Con el editor cerrado**: `unity.py` abre Unity en batchmode, compila y sale. La primera vez puede tardar
   mientras importa `Library/`.
3. Corregir **todos** los errores antes de dar la tarea por terminada: un script con errores impide entrar
   en Play al resto del equipo.
4. Avisos importantes: campos sin usar, `obsolete` (API que desaparecerá), conversiones con pérdida.

## Errores típicos
| Error | Causa habitual |
|---|---|
| `CS0246` tipo no encontrado | Falta `using`, o el `.asmdef` no referencia al ensamblado que lo define |
| `CS0234` el namespace no existe | Paquete no instalado (revisar `Packages/manifest.json`) |
| `CS0103` el nombre no existe | Variable o método mal escrito o fuera de ámbito |
| `UnityEditor` en la build | Código de editor fuera de `Editor/` o sin `#if UNITY_EDITOR` |
| "another Unity instance is running" | El proyecto está abierto en el editor: usar `--log-editor` |
