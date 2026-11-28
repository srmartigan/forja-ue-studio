---
name: motor
description: Reglas técnicas del motor de este proyecto (Unity) - carpetas, archivos que no se tocan (.meta, escenas, prefabs), C# y su estándar, cómo compilar y probar, editor vía MCP, logs, localización y equivalencias para cada rol. Consultar SIEMPRE antes de tocar el proyecto o de proponer trabajo técnico.
---

# Motor del proyecto: Unity

Los datos concretos (versión, ruta del editor, render pipeline, paquetes) están en `studio.config.json → motor`.

## Carpetas
| Carpeta | Qué es | ¿Se edita? |
|---|---|---|
| `Assets/` | Todo el contenido: scripts `.cs`, escenas, prefabs, materiales, texturas… | Los `.cs` sí (`estandares-codigo`). El resto **desde el editor** |
| `Packages/` | `manifest.json` (paquetes) y paquetes locales | `manifest.json` con aprobación del Director |
| `ProjectSettings/` | Configuración global del proyecto (`.asset` en YAML) | **Desde el editor**, con aprobación del Director |
| `Library/` `Temp/` `Obj/` `Logs/` `UserSettings/` `Build(s)/` | Generadas por Unity | **Nunca** (se pueden leer) |

## Reglas no negociables
- **Los `.meta` son sagrados.** Cada archivo de `Assets/` tiene un `.meta` con su GUID; las escenas y prefabs
  enlazan por GUID. Si se borra, se pierde o se regenera un `.meta`, se rompen todas las referencias.
  - Nunca borrar, editar ni dejar huérfano un `.meta` (un hook lo bloquea).
  - **Mover o renombrar assets solo desde el editor** (o vía MCP). Si no queda otra que hacerlo en disco,
    mover el archivo **y su `.meta` juntos**, con el editor cerrado, y avisar al Director.
  - Crear scripts `.cs` nuevos en disco está bien: Unity les genera el `.meta` al reimportar.
- **Escenas, prefabs, materiales y `.asset` no se editan como texto** aunque sean YAML (un hook lo bloquea):
  se modifican desde el editor (vía MCP) o se le dan instrucciones paso a paso al Director.
- El proyecto debe usar **Asset Serialization: Force Text** y **Version Control: Visible Meta Files**
  (Project Settings → Editor). Si no, avisar al Director.
- **El MCP del editor ejecuta en serie**: nunca dos agentes usándolo a la vez (skill `uso-mcp-editor`).
- **Tras cambiar código, compilar** (skill `compilar`). Unity recompila al volver al editor; un script con
  errores impide entrar en Play y bloquea al resto del equipo.
- **Texto para el jugador → paquete Localization** (`LocalizedString`), nunca literales en la UI.
- `using UnityEditor` solo en carpetas `Editor/` o dentro de `#if UNITY_EDITOR` (si no, la build falla).

## Equivalencias por rol
| Rol | En Unity se usa… |
|---|---|
| Lógica de juego | C# (`MonoBehaviour`, clases normales), ensamblados con `.asmdef` por área |
| Datos de diseño | `ScriptableObject`s (assets de datos), tablas importadas desde CSV |
| Input | Input System (`.inputactions`, `PlayerInput`) |
| UI | UI Toolkit (`.uxml`/`.uss`) o uGUI (Canvas + TextMeshPro) |
| Materiales y shaders | Shader Graph (`.shadergraph`), materiales por render pipeline (URP / HDRP / Built-in) |
| VFX | VFX Graph (`.vfx`, GPU) o Particle System (Shuriken, CPU) |
| Iluminación | Lightmaps, Light Probes / Adaptive Probe Volumes, Reflection Probes, Volumes de post-proceso (`pase-iluminacion`) |
| Mallas | Import Settings del modelo (escala, LODs con LOD Group, colisión con Mesh/Box Collider) |
| Audio | AudioSource + **Audio Mixer** (grupos y snapshots), atenuación 3D en el AudioSource, límite de voces en Project Settings → Audio |
| Niveles | Escenas (`.unity`), carga aditiva, NavMesh (AI Navigation), Tilemaps en 2D |
| Animación | Animator Controller, Timeline, Animation Events para sincronizar sonido y efectos |
| Guardado | Serialización propia (JSON/binario) en `Application.persistentDataPath` |
| Carga de contenido | Addressables (recomendado) o `Resources/` |
| Rendimiento | Profiler, Frame Debugger, Memory Profiler (`perfilado-rendimiento`) |
| Build | Build Profiles / Build Settings, línea de comandos `-batchmode` (`compilar`, `checklist-release`) |
| Pruebas | Unity Test Framework (EditMode / PlayMode) |

## Nombres y organización
- Scripts: **PascalCase** y el archivo **igual que la clase** (obligatorio para `MonoBehaviour`/`ScriptableObject`).
- Carpetas por área o por tipo según `docs/arte/README.md`; prefijos opcionales si el equipo los usa
  (`PF_` prefab, `M_` material, `T_` textura, `SO_` ScriptableObject, `SFX_`/`MUS_` audio).
- Escenas en `Assets/Scenes/`; código en `Assets/Scripts/<Área>/` con su `.asmdef`.

## Logs y errores
- Editor: `%LOCALAPPDATA%\Unity\Editor\Editor.log` (Windows) · `~/Library/Logs/Unity/Editor.log` (macOS) ·
  `~/.config/unity3d/Editor.log` (Linux). Los errores de compilación aparecen como `error CS0000`.
- Juego compilado: `Player.log` en `%USERPROFILE%\AppData\LocalLow\<Compañía>\<Producto>\` (Windows),
  `~/Library/Logs/<Compañía>/<Producto>/Player.log` (macOS).
- `NullReferenceException` → referencia sin asignar en el Inspector o objeto destruido.
  `MissingReferenceException` → se usa un objeto destruido. `The referenced script is missing` → `.meta` perdido.

## Localización
- Paquete **Localization** (`com.unity.localization`): String Tables y Asset Tables, *Smart Strings* (`{0}`, `{nombre}`).
- Para revisar textos: exportar las String Tables a **CSV o XLIFF** desde el editor, revisar (skill
  `revision-traduccion`) y volver a importar. Los `.asset` de las tablas no se editan a mano.
- Si el paquete no está instalado y hay texto para el jugador, proponer instalarlo (aprobación del Director).

## Índice del proyecto
El índice lee el C# de `Assets/` y de los paquetes locales (clases, métodos, campos serializados, eventos,
ensamblados) y lista los assets por tipo (escenas, prefabs, materiales…) sin abrirlos.
