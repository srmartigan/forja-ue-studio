# Forja · Estudio de videojuegos con IA

**Forja** es una plantilla que convierte [Claude Code](https://claude.com/claude-code) en un
**estudio de desarrollo de videojuegos** para **Unreal Engine** y **Unity** (Godot y web, en camino):
un equipo de agentes especializados (Game Designer, programador, artistas, Level Designer, sonido,
localización, marketing), un **tablero tipo Trello** con features y tickets, **reuniones de equipo** para
planificar cada feature, skills técnicas de cada motor, hooks de seguridad y una memoria del proyecto
que se mantiene sola.

Forja **averigua el motor** de un proyecto que ya existe, o te deja **elegirlo** si empiezas uno nuevo.

Está pensada para estudios indie pequeños (de 1 a 5 personas) en los que **una persona es el Director
del proyecto**: el humano decide (diseño, historia, alcance, estilo) y el equipo de IA propone, ejecuta
y documenta. Sirve para proyectos **nuevos** y para proyectos **ya empezados**.

> Todo está en **español**: agentes, skills, documentación y la forma de hablar con el Director.

---

## Índice

1. [Qué incluye](#qué-incluye)
2. [Motores compatibles](#motores-compatibles)
3. [Cómo funciona](#cómo-funciona)
4. [Requisitos](#requisitos)
5. [Instalación](#instalación)
6. [Primer uso](#primer-uso)
7. [Guía de uso](#guía-de-uso)
   - [Hablar con el estudio](#hablar-con-el-estudio)
   - [El equipo de agentes](#el-equipo-de-agentes)
   - [El tablero](#el-tablero)
   - [Reuniones de feature](#reuniones-de-feature)
   - [Skills](#skills)
   - [Hooks y seguridad](#hooks-y-seguridad)
   - [Índice del proyecto](#índice-del-proyecto)
   - [Memoria del proyecto](#memoria-del-proyecto)
8. [Configuración](#configuración)
9. [Personalizar](#personalizar)
10. [Actualizar la plantilla en tus proyectos](#actualizar-la-plantilla-en-tus-proyectos)
11. [Estructura de carpetas](#estructura-de-carpetas)
12. [Solución de problemas](#solución-de-problemas)
13. [Contribuir](#contribuir)
14. [Licencia](#licencia)

---

## Qué incluye

- **8 agentes por rol**, con reglas de trabajo y límites claros (qué pueden hacer solos y qué necesita
  tu aprobación).
- **Tablero tipo Trello local** (sin servicios externos): features, tickets con columnas, prioridades,
  agente asignado, criterio de "hecho", **checklist de tareas** con progreso (3/10) e **imágenes**
  adjuntas. Se abre solo al iniciar Claude Code y se cierra al terminar.
- **Reuniones de feature**: los agentes implicados proponen en paralelo alcance, riesgos y tickets;
  Claude lo junta en un plan y tú lo apruebas antes de que se cree nada.
- **Perfiles de motor**: cada motor trae sus reglas (skill `motor`), estándar de código, cómo compilar y
  probar, uso del editor vía MCP, perfilado, iluminación y checklist de release.
- **Skills de producción** comunes: reuniones, sprints, tablero, lore, bugs, traducción, pulido de niveles.
- **Hooks de seguridad**: impiden editar assets del motor como texto (`.uasset`, escenas y prefabs de Unity,
  `.meta`…), bloquean comandos destructivos y revisan el código y las traducciones tras cada edición.
- **Índice del proyecto** en segundo plano (clases, funciones, assets, escenas, textos) para que la
  IA encuentre las cosas sin recorrer todo el proyecto.
- **Documentación viva** en `docs/`: estado, GDD, lore, glosario, niveles, rendimiento, decisiones.
- **Instalador** que añade la plantilla a un proyecto existente **sin borrar ni pisar nada**.

---

## Motores compatibles

| Motor | Estado | Qué trae su perfil |
|---|---|---|
| **Unreal Engine 5** | Completo | C++ y Blueprints, UnrealBuildTool, migrar Blueprints a C++, Lumen/Niagara/MetaSounds, Unreal Insights, MCP de Unreal, índice de C++ y `Content/` |
| **Unity** (2021 LTS en adelante, Unity 6) | Completo | C# y su estándar, compilación y tests en batchmode (o lectura del `Editor.log` con el editor abierto), protección de `.meta`, escenas y prefabs, URP/HDRP, Profiler, Localization, índice de C# y `Assets/` |
| **Godot 4** | En preparación | Se detecta; funcionan las partes comunes (tablero, reuniones, agentes, docs) |
| **Web** (Phaser, Three.js, Babylon.js, PixiJS…) | En preparación | Se detecta; funcionan las partes comunes |

**Cómo se elige el motor**
- **Proyecto existente**: Forja lo averigua solo (`*.uproject` → Unreal, `ProjectSettings/ProjectVersion.txt`
  → Unity, `project.godot` → Godot, `package.json` con una librería de juegos → web) y lee la versión.
- **Proyecto nuevo**: `/adaptar-plantilla` te pregunta qué motor quieres, o lo indicas al instalar con `--motor unity`.
- **Cambiar de motor**: `python .claude/motores/motor.py activar <motor>`. Se cambian las skills técnicas y la
  protección de archivos; tu tablero y tus documentos no se tocan.

---

## Cómo funciona

```
        Tú (Director)                         decides: diseño, historia, alcance, prioridades
             │
             ▼
   Claude Code (jefe de producción)           coordina, reparte el trabajo y te informa
             │
   ┌─────────┼─────────────┬───────────────┬──────────────┬─────────────┐
 diseno-   programador   artista-3d    artista-tecnico  diseno-     sonido · localizacion
  juego                                                  niveles      · marketing
             │
             ▼
   Tablero (docs/tablero/)  ◄──►  Proyecto del juego (archivos + editor vía MCP)
                                    reglas técnicas: skill `motor` del motor activo
```

**El flujo de trabajo** gira en torno a features:

1. **Feature** — creas una feature en el tablero («Inventario», «Combate cuerpo a cuerpo»…).
2. **Reunión** — pulsas «Pedir reunión al equipo» o escribes `haz la reunión de F-003`. Cada agente
   implicado propone, desde su área, qué hay que hacer, qué necesita que decidas, riesgos y tickets.
3. **Plan aprobado** — Claude junta las propuestas en un plan con las decisiones que te tocan (con
   opciones y una recomendación). Tú decides; entonces se escriben el plan, el acta y los tickets.
4. **Desarrollo** — ticket a ticket (Por hacer → En curso → Revisión → Hecho), en una rama
   `feature/<nombre>`, compilando y verificando. Un ticket solo pasa a Hecho si cumple su criterio.

---

## Requisitos

| Necesitas | Para qué | Notas |
|---|---|---|
| [Claude Code](https://claude.com/claude-code) | Todo | CLI, app de escritorio o extensión de IDE |
| **Python 3.10 o superior** en el PATH | Hooks, tablero, índice, scripts | Sin dependencias externas. En Windows comprueba si el comando es `python` o `py` |
| **Git** y **Git LFS** | Versionar el proyecto y los binarios | `git lfs install`. Si usas Perforce, ignora `.gitattributes` |
| Tu motor: **Unreal Engine 5** o **Unity** | Tu juego | Godot y web: solo las partes comunes por ahora |
| Un **servidor MCP para el editor** | Que los agentes trabajen dentro del editor (niveles, escenas, luces…) | Recomendado. Unreal: plugin *Unreal MCP*. Unity: un servidor MCP para Unity (ver skill `uso-mcp-editor`). Sin él, los agentes trabajan con archivos y te dan instrucciones paso a paso |
| *Python Editor Script Plugin* (Unreal) | Exportar Blueprints al índice | Opcional |
| Microsoft Edge o Google Chrome | Abrir el tablero en su propia ventana | Opcional: si no hay, se abre en el navegador predeterminado |
| MCP de Blender o Mixar | Que `artista-3d` modele y texture | Opcional |

---

## Instalación

### Opción A — Proyecto nuevo

1. En GitHub, pulsa **Use this template → Create a new repository** (o clona este repositorio).
2. Clona tu repositorio nuevo y crea el proyecto de tu motor **dentro** de esa carpeta
   (o copia dentro un proyecto que ya tengas).
3. Sigue con [Primer uso](#primer-uso).

### Opción B — Proyecto ya empezado (recomendado para juegos en marcha)

Clona Forja en cualquier carpeta y ejecuta el instalador apuntando a tu proyecto:

```bash
git clone https://github.com/<usuario>/forja-ue-studio.git
cd forja-ue-studio

# 1. Ver qué haría, sin tocar nada
python scripts/instalar.py "D:/Proyectos/MiJuego" --dry-run

# 2. Instalar (detecta el motor)
python scripts/instalar.py "D:/Proyectos/MiJuego"

# Proyecto nuevo y vacío: indica el motor
python scripts/instalar.py "D:/Proyectos/MiJuego" --motor unity

# En Windows, si tu comando de Python es "py":
py scripts/instalar.py "D:/Proyectos/MiJuego" --python py
```

| Opción | Qué hace |
|---|---|
| `--motor` | `auto` (por defecto: detectar), `unreal`, `unity` o `ninguno` |
| `--dry-run` | Muestra lo que haría, sin escribir nada |
| `--python py` | Comando de Python que usarán los hooks (`python`, `py` o `python3`) |
| `--actualizar` | Refresca agentes, skills, hooks, perfiles de motor y el tablero con la última versión |

**El instalador nunca borra nada de tu proyecto:**

- Detecta el motor y su versión (y en Unreal el módulo principal; en Unity el render pipeline y los paquetes),
  activa su perfil y crea `studio.config.json`.
- Si ya tienes un `CLAUDE.md`, deja `CLAUDE.plantilla.md` al lado para que los fusiones (a mano o pidiéndoselo a Claude).
- Fusiona `.claude/settings.json`, `.mcp.json`, `.gitignore` y `.gitattributes` sin pisar lo tuyo
  (cada motor añade sus carpetas generadas y sus reglas de Git LFS).
- Solo crea los documentos de `docs/` que falten. El tablero empieza vacío.

---

## Primer uso

1. **Abre el editor de tu motor** (con su servidor MCP, si lo usas).
   - **Unreal**: `.mcp.json` apunta a `http://127.0.0.1:8000/mcp`. Si tu plugin usa otro puerto o URL,
     cámbialo ahí (con el plugin de Epic, el comando de consola `ModelContextProtocol.GenerateClientConfig`
     genera la configuración).
   - **Unity**: instala el servidor MCP para Unity que prefieras y añádelo a `.mcp.json` siguiendo sus
     instrucciones. Comprueba en *Project Settings → Editor* que usas **Force Text** y **Visible Meta Files**.
2. **Abre Claude Code en la carpeta del proyecto** (`claude` en la terminal o la app de escritorio).
   Acepta el servidor MCP del proyecto y los hooks cuando te lo pregunte.
   - Al iniciar, se abrirá **el tablero** en una ventana propia (`http://localhost:8765`).
3. Escribe **`/adaptar-plantilla`**. Claude:
   - detecta el motor (o te pregunta cuál quieres si el proyecto es nuevo) y activa su perfil;
   - te pregunta lo que no pueda saber (género, tono, plataformas, FPS objetivo, idiomas);
   - rellena `studio.config.json`, la sección 8 de `CLAUDE.md` y `docs/ESTADO.md`;
   - genera el índice del proyecto y comprueba que el tablero arranca;
   - te propone un primer sprint.
4. Crea tu primera feature en el tablero y pide la reunión: `haz la reunión de F-001`.

---

## Guía de uso

### Hablar con el estudio

Habla con Claude como con tu jefe de producción. Él decide qué agente hace cada cosa. Ejemplos:

| Quieres… | Escribe algo como… |
|---|---|
| Saber qué hacer | «¿Qué hacemos ahora?» · «¿Cómo vamos?» |
| Planificar una feature | «Haz la reunión de F-004» |
| Trabajar un ticket | «Empieza el T-0012» · «Sigue con lo que estaba en curso» |
| Arreglar un bug | «Este es el log del crash: [pegar]. Regístralo y busca la causa» |
| Rendimiento | «El nivel del sótano va a 40 FPS. Encuentra por qué» |
| Compilar | «¿Compila?» · «Pasa los tests» |
| Migrar Blueprints (Unreal) | «Audita los Blueprints y dime cuáles merece la pena pasar a C++» |
| Historia | «Revisa la coherencia del lore entre todos los niveles» |
| Traducción | «Revisa la traducción al inglés de los menús; explícame cada cambio» |
| Niveles | «Pase de pulido del nivel 3» · «Pase de iluminación del pasillo principal» |
| Buscar | «¿Qué clases heredan de MonoBehaviour?» · «¿Qué Blueprints heredan de BP_InteractableBase?» |
| Marketing | «Prepara la página de Steam y un plan para el Next Fest» |
| Publicar | «Prepara la build de la demo» |

También puedes pedir un agente concreto: «que el artista técnico revise los materiales del nivel 2».

### El equipo de agentes

| Agente | Rol | Qué hace |
|---|---|---|
| `diseno-juego` | **Game Designer** | Mecánicas, reglas, números y equilibrio (tablas de datos del motor), prototipos, diseño narrativo y lore, planificación de sprints e informes de estado |
| `programador` | **Programador** | Código de gameplay en el lenguaje del motor (C++ en Unreal, C# en Unity): IA, UI, físicas, guardado, red; pasar lógica visual a código, QA de bugs y revisión de código (en modo solo lectura) |
| `artista-3d` | **Artista 3D** | Modelado y texturas (con Blender/Mixar vía MCP o encargos paso a paso), preparación de assets para el motor, presupuestos de polígonos y memoria |
| `artista-tecnico` | **Technical Artist** | Materiales y shaders, VFX (Niagara, VFX Graph…), iluminación, herramientas de pipeline y todo el rendimiento (medir antes y después) |
| `diseno-niveles` | **Level Designer** | Blockout, layout, colocación de enemigos y secretos, ritmo, guía de la mirada, playtest y pulido final |
| `sonido` | **Diseño de sonido** | SFX, música, ambientes y voces; sistema de audio del motor (MetaSounds, Audio Mixer…), atenuación, límite de voces y mezcla |
| `localizacion` | **Localización** | Traducciones (por defecto EN ⇄ ES), glosario, texto sin localizar, marcadores y longitud en UI. Explica cada cambio en español |
| `marketing` | **Marketing y comunidad** | Posicionamiento, página de tienda, plan de lanzamiento, guion de tráiler, press kit, redes. **Solo borradores: nunca publica ni envía nada** |

Los agentes no llevan nada de un motor concreto: para lo técnico consultan la skill **`motor`** del
perfil activo (carpetas, archivos intocables, lenguaje, cómo compilar, logs, localización…).

**Qué necesita siempre tu aprobación** (definido en `CLAUDE.md`):
cambios de canon o de diseño jugable, borrar o renombrar assets, clases, scripts, Blueprints o prefabs,
migraciones grandes, cambios en la configuración global del proyecto y cualquier cosa irreversible
(`git push`, reescribir historial).
Para lo demás (bugs obvios, revisar textos, perfilar, documentar) el equipo trabaja y te informa al terminar.

### El tablero

El tablero es una página web local servida por `herramientas/tablero/servidor.py`. Los datos son
**archivos del repositorio** en `docs/tablero/`, así que se versionan con git y los agentes los leen.

**Abrir y cerrar**
- Se abre **solo** al iniciar Claude Code en el proyecto (servidor en `http://localhost:8765` y una
  ventana propia de Edge/Chrome) y se cierra al terminar la **última** sesión abierta.
- A mano:
  ```bash
  python herramientas/tablero/servidor.py servir            # en primer plano (Ctrl+C para parar)
  python herramientas/tablero/servidor.py estado            # ¿está en marcha?
  python herramientas/tablero/servidor.py resumen           # resumen en texto
  python herramientas/tablero/servidor.py parar --forzar    # cerrarlo
  ```

**Vista Tickets** — columnas **Backlog · Por hacer · En curso · Revisión · Hecho**.
- Arrastra las tarjetas entre columnas. Filtra por feature, por agente o buscando texto.
- **+ Añadir ticket** al pie de cada columna. Pulsa una tarjeta para abrir su ficha:
  columna, feature, agente, prioridad, tipo, descripción, **criterio de hecho** y notas del agente.
- **Tareas (checklist)**: añade tareas con Enter, márcalas, edítalas pulsando el texto o quítalas con ×.
  La tarjeta muestra el avance (**3/10** y una barra) y la ficha el porcentaje.
- **Imágenes**: «Subir imágenes», **arrastra** archivos a la ficha o **pega una captura con Ctrl+V**.
  La primera imagen es la portada de la tarjeta. Pulsa una miniatura para verla en grande.
  PNG, JPG, GIF o WebP de hasta 20 MB.

**Vista Features** — columnas **Idea · Reunión pedida · Planificada · En desarrollo · Hecha**.
- Cada feature muestra cuántos de sus tickets están hechos.
- Su ficha guarda el **objetivo**, el **plan** del equipo, el **acta** de la reunión y la lista de tickets.
- **Pedir reunión al equipo** la mueve a «Reunión pedida»: Claude lo ve al iniciar la sesión.

**Claude y el tablero**: al iniciar cada sesión, Claude recibe un resumen (reuniones pedidas, tickets
en curso, por hacer y su avance). Mientras trabaja mueve los tickets, marca tareas y deja notas.
Lo que hagas en el tablero le llega a él y lo que haga él aparece en el tablero en un par de segundos.

### Reuniones de feature

1. Claude lee la feature, el estado del proyecto, el GDD, el lore y lo que ya existe en el código.
2. Si el objetivo es ambiguo, te hace 1-3 preguntas antes de empezar.
3. Convoca **en paralelo** solo a los agentes que la feature toca. En la reunión nadie modifica
   archivos ni usa el editor.
4. Te presenta un plan: **alcance** (y lo que queda fuera), **decisiones que necesitas tomar** con
   opciones y recomendación, **riesgos**, **fases de trabajo** y **tickets** con agente, prioridad,
   tamaño, dependencias y criterio de hecho.
5. Cuando lo apruebas (o cambias lo que quieras), escribe el plan, el acta y los tickets en el tablero,
   guarda las decisiones de diseño en `docs/decisiones/` y actualiza `docs/ESTADO.md`.

### Skills

Las skills son procedimientos que Claude sigue solo cuando hacen falta. También puedes invocarlas con `/nombre`.

**Comunes a cualquier motor**

| Skill | Para qué |
|---|---|
| `adaptar-plantilla` | Configurar la plantilla: detectar o elegir el motor, activar su perfil (primer uso) |
| `tablero-tickets` | Leer y actualizar el tablero |
| `reunion-feature` | Reunir al equipo para planificar una feature |
| `planificar-sprint` | Backlog priorizado, sprint e informes de estado |
| `indice-proyecto` | Buscar clases, funciones, assets, escenas y textos |
| `pulido-nivel` | Checklist de nivel terminado |
| `revision-traduccion` | Revisar traducciones (`.po`, CSV, String Tables), marcadores y texto sin localizar |
| `biblia-lore` | Mantener la biblia de lore y su coherencia |
| `reportar-bug` | Registrar, clasificar (S1–S4), investigar y verificar bugs |

**Del motor activo** (mismo nombre en todos los motores; cada perfil trae su versión)

| Skill | Unreal | Unity |
|---|---|---|
| `motor` | Reglas técnicas de Unreal y equivalencias por rol | Reglas técnicas de Unity (`.meta`, escenas, prefabs) y equivalencias por rol |
| `compilar` | UnrealBuildTool | Batchmode, tests EditMode/PlayMode, errores del `Editor.log` |
| `estandares-codigo` | C++ de Unreal | C# de Unity |
| `uso-mcp-editor` | MCP de Unreal | MCP para Unity |
| `perfilado-rendimiento` | `stat unit`, CSV Profiler, Unreal Insights | Profiler, Frame Debugger, Memory Profiler |
| `pase-iluminacion` | Lumen, sombras virtuales, post-proceso | URP/HDRP, lightmaps, probes, Volumes |
| `checklist-release` | RunUAT, Shipping | Player Settings, IL2CPP, Build Profiles |
| `migrar-blueprint-a-cpp` | Pasar Blueprints a C++ | — |

### Hooks y seguridad

Los hooks son scripts que Claude Code ejecuta automáticamente. Están en `.claude/hooks/` y se
activan o desactivan en `studio.config.json → hooks`.

| Cuándo | Qué hace | Interruptor |
|---|---|---|
| Al iniciar sesión | Da a Claude el contexto (rama, últimos commits, `docs/ESTADO.md`, resumen del tablero) y reindexa en segundo plano | `contexto_al_iniciar`, `indexar_en_segundo_plano` |
| Al iniciar / cerrar sesión | Arranca el tablero y abre su ventana / los cierra al terminar la última sesión | `tablero_auto` |
| Antes de editar | **Bloquea** editar assets del motor como texto y carpetas generadas (Unreal: `.uasset`, `.umap`, `Binaries/`…; Unity: escenas, prefabs, `.asset`, `.meta`, `Library/`…); pide confirmación para la configuración global (`DefaultEngine.ini`, `.uproject`, `Packages/manifest.json`, `.asmdef`…) | `bloquear_binarios` |
| Antes de un comando | **Bloquea** comandos destructivos: borrados recursivos de carpetas del proyecto, borrar `.meta` de Unity, `git push --force`, `git reset --hard`, `git clean`, `git lfs prune`, reescribir historial… | `bash_seguro` |
| Después de editar | Revisa el código con las reglas del motor (Unreal: `.generated.h`, `GENERATED_BODY`, punteros sin `UPROPERTY`…; Unity: clase y archivo con el mismo nombre, `UnityEditor` fuera de `Editor/`, trabajo costoso en `Update`, texto sin localizar…) y valida los `.po` | `lint_codigo`, `validar_po` |

Si un hook bloquea algo que de verdad hace falta, Claude te explica qué y por qué, y lo ejecutas tú.

### Índice del proyecto

Para que la IA no recorra el proyecto entero cada vez:

- `indexar.py` recorre el código y los assets según el motor (Unreal: C++, `UFUNCTION`, `UPROPERTY`,
  `Content/`; Unity: C#, campos serializados, eventos, ensamblados, `Assets/`) y los textos de los `.po`.
  Se lanza solo, en segundo plano, y guarda el resultado en `.claude/indice/` (no se sube a git).
- `buscar.py` encuentra cosas al instante:
  ```bash
  python .claude/skills/indice-proyecto/scripts/buscar.py Interact
  python .claude/skills/indice-proyecto/scripts/buscar.py --hijos MonoBehaviour
  python .claude/skills/indice-proyecto/scripts/buscar.py --tipo Scene
  ```
- Solo Unreal: `exportar_desde_editor.py` se ejecuta **dentro del editor** y añade la clase padre y las
  dependencias de cada Blueprint (lo que no se puede leer desde fuera de los `.uasset`).

### Memoria del proyecto

| Archivo | Contenido |
|---|---|
| `CLAUDE.md` | Las reglas del estudio: quién decide, flujo de trabajo, reglas técnicas comunes |
| `docs/ESTADO.md` | Estado actual, sprint, bloqueos. Se carga al iniciar cada sesión |
| `docs/tablero/` | Features, tickets, tareas e imágenes |
| `docs/gdd/` | Documento de diseño (lo mantiene el Director) |
| `docs/lore/` | Biblia de lore: canon, personajes, cronología, revelaciones, preguntas abiertas |
| `docs/decisiones/` | Decisiones importantes, una por archivo (formato ADR) |
| `docs/localizacion/glosario.md` | Términos fijos y cómo se traducen |
| `docs/niveles/` | Ficha y checklist de pulido por nivel |
| `docs/rendimiento/presupuestos.md` | FPS objetivo, ms por hilo, memoria |
| `docs/bugs/` | Bugs, si no usas GitHub Issues |

---

## Configuración

Todo lo propio de tu proyecto está en **`studio.config.json`** (lo rellena `/adaptar-plantilla`):

| Sección | Qué contiene |
|---|---|
| `proyecto` | Nombre, versión del motor, plataformas (en Unreal, también `.uproject` y módulo principal) |
| `motor` | `id` del motor activo (`unreal`, `unity`…), ruta del editor y datos propios (configuración de compilación, render pipeline, paquetes…) |
| `idiomas` | Idioma de origen, idiomas objetivo, idioma del Director, ruta de localización |
| `rendimiento` | FPS objetivo y PC de referencia |
| `equipo` | Personas del equipo y su rol |
| `tablero` | `puerto` (8765), carpeta de `datos` (`docs/tablero`) y `abrir_ventana` (true/false) |
| `hooks` | Interruptores de cada hook (ver [Hooks y seguridad](#hooks-y-seguridad)) |
| `extensiones_binarias` | Extensiones que Claude nunca edita como texto (comunes + las del motor) |
| `rutas_protegidas` / `rutas_con_aviso` | Carpetas bloqueadas y archivos que piden confirmación |

Al activar un motor, sus listas de protección se combinan con las comunes **sin perder las que hayas añadido tú**.

---

## Personalizar

- **Reglas y tono del estudio** → `CLAUDE.md`. Lo personal y no compartido, en `CLAUDE.local.md` (ignorado por git).
- **Agentes** → `.claude/agents/*.md`. La `description` del encabezado decide cuándo Claude usa cada
  agente: escríbela clara. Puedes añadir agentes nuevos con el mismo formato.
- **Skills** → `.claude/skills/<nombre>/SKILL.md` (más scripts si hacen falta).
- **Sin revisión automática de código** → desactiva `lint_codigo`.
- **Otro servidor MCP** para tu editor → cambia `.mcp.json`; el resto funciona igual.
- **Añadir un motor nuevo** → crea `.claude/motores/<id>/` copiando la estructura de `unity/`:
  - `motor.json`: protección de archivos, configuración por defecto, líneas de `.gitignore`/`.gitattributes`,
    servidor MCP y lista de skills;
  - `skills/`: al menos `motor`, `compilar`, `estandares-codigo` y `uso-mcp-editor`;
  - `lint.py` e `indice.py` (opcionales): revisión de código e índice, con la misma interfaz que los de Unity;
  - la detección del motor, en `.claude/motores/motor.py`.
- **Otros idiomas** → `studio.config.json → idiomas`. Los agentes y la documentación están en español.

---

## Actualizar la plantilla en tus proyectos

Cuando haya una versión nueva de Forja:

```bash
cd forja-ue-studio
git pull
python scripts/instalar.py "D:/Proyectos/MiJuego" --actualizar
```

Se refrescan `.claude/agents`, `.claude/skills`, `.claude/hooks`, `.claude/motores` y `herramientas/`, y se
vuelve a activar tu motor para traer sus skills nuevas. Tu configuración, tus documentos y tu tablero no
se tocan, y se retiran los agentes y skills de versiones anteriores de la plantilla. Los proyectos de
Unreal instalados con versiones antiguas de Forja se detectan y se pasan al perfil de Unreal solos.
Si has personalizado un agente para un proyecto, ponle otro nombre de archivo para que no se sobrescriba.

---

## Estructura de carpetas

```
CLAUDE.md                     Reglas del estudio (lo lee Claude al empezar cada sesión)
studio.config.json            Motor, datos del proyecto, tablero e interruptores de hooks
.mcp.json                     (al activar el motor) conexión al editor vía MCP
.claude/
  settings.json               Permisos y hooks
  agents/                     8 agentes por rol (sin nada de un motor concreto)
  skills/                     Skills comunes + las del motor activo (se copian al activarlo)
  motores/                    Perfiles de motor: motor.py (detectar/activar), unreal/, unity/…
  hooks/                      Scripts de los hooks (Python)
  indice/                     (generado) índice del proyecto — no se sube a git
  tablero-runtime/            (generado) estado del servidor del tablero — no se sube a git
herramientas/tablero/         Tablero: página (tablero.html) y servidor (servidor.py)
docs/
  ESTADO.md                   Estado del proyecto
  tablero/                    Features, tickets e imágenes
  gdd/ lore/ localizacion/ niveles/ rendimiento/ decisiones/ bugs/
.github/                      Plantillas de bug y de pull request para tu juego
scripts/instalar.py           Instala o actualiza la plantilla en cualquier proyecto
```

---

## Solución de problemas

**Los hooks no se ejecutan o fallan con «python no encontrado».**
En Windows el comando puede ser `py`. Reinstala con `--python py` o cambia `python` por `py` en
`.claude/settings.json`. Comprueba la versión con `python --version` (3.10 o superior).

**El tablero no se abre al iniciar Claude Code.**
- Comprueba `studio.config.json → hooks.tablero_auto` (debe ser `true`) y que aceptaste los hooks del proyecto.
- Mira el estado: `python herramientas/tablero/servidor.py estado`.
- Si el puerto 8765 está ocupado, cambia `tablero.puerto` (el servidor también prueba los 9 siguientes).
- Errores del servidor: `.claude/tablero-runtime/servidor.log`.
- Si no quieres la ventana automática, pon `tablero.abrir_ventana` a `false` y abre `http://localhost:8765` cuando quieras.

**El servidor del tablero se queda abierto al cerrar Claude Code.**
Algunos cierres (por ejemplo, si se cierra la app de golpe) no avisan del fin de sesión. Ciérralo con
`python herramientas/tablero/servidor.py parar --forzar`.

**El MCP del editor no responde.**
El editor tiene que estar abierto con el servidor MCP activo, y la URL de `.mcp.json` tiene que coincidir
con la del servidor. El MCP trabaja en el hilo principal del editor: **nunca dos agentes usando el editor
a la vez** (la plantilla ya lo respeta).

**No se ha detectado el motor, o se ha detectado el que no es.**
Mira qué ve Forja con `python .claude/motores/motor.py detectar` y actívalo a mano con
`python .claude/motores/motor.py activar unity` (o `unreal`).

**Unity: «another Unity instance is running» al compilar.**
Unity no deja abrir en batchmode un proyecto que ya está abierto en el editor. Con el editor abierto,
`compilar` lee los errores del `Editor.log`; para tests o builds por línea de comandos, cierra el editor.

**Claude dice que un hook le ha bloqueado.**
Es intencionado: editar binarios o lanzar comandos destructivos está prohibido para la IA. Si la acción
es necesaria, Claude te explica qué hace el comando y lo ejecutas tú.

**Las imágenes del tablero no se suben a GitHub.**
Necesitan Git LFS: `git lfs install` una vez por equipo.

**Uso Perforce en vez de Git.**
Ignora `.gitattributes` y la sección de git de `CLAUDE.md`; todo lo demás funciona igual.

---

## Contribuir

Las mejoras son bienvenidas: agentes, skills, hooks, el tablero o la documentación.

1. Abre un *issue* explicando el problema o la idea.
2. Haz un *fork*, crea una rama (`feature/...` o `fix/...`) y envía un *pull request*.
3. Mantén el español como idioma de agentes, skills y documentación, y los scripts en Python sin
   dependencias externas.
4. Si cambias el instalador, pruébalo con `--dry-run` sobre un proyecto vacío y sobre uno existente.
5. **Perfiles de Godot y web**: son las contribuciones más útiles ahora mismo. Sigue la estructura de
   `.claude/motores/unity/` (ver [Personalizar](#personalizar)).

---

## Licencia

[MIT](LICENSE). Puedes usar, modificar y distribuir Forja, también en proyectos comerciales.

Forja es un proyecto independiente. No está afiliado a Epic Games, Unity Technologies, la Godot Foundation
ni Anthropic. Unreal Engine es una marca de Epic Games, Inc.; Unity es una marca de Unity Technologies;
Claude y Claude Code son marcas de Anthropic.
