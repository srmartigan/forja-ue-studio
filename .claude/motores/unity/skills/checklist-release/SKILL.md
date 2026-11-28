---
name: checklist-release
description: Checklist para preparar una build de release o demo de un juego en Unity (Player Settings, IL2CPP, Build Profiles, Addressables, localización, rendimiento, logs, tienda). Usar cuando se hable de empaquetar, sacar la demo, versión final o subir a Steam/itch.
---

# Checklist de release (Unity)

## Proyecto
- [ ] **Player Settings**: Company Name, Product Name, versión (`bundleVersion`), iconos, pantalla de inicio
- [ ] Escenas a incluir y su orden en **Build Profiles** (Unity 6) / Build Settings; la primera es la de arranque
- [ ] **Scripting Backend**: IL2CPP para la versión final (Mono solo para pruebas rápidas)
- [ ] **Managed Stripping Level** probado; `link.xml` si la reflexión o la serialización pierden tipos
- [ ] *Development Build* y *Script Debugging* **desactivados**
- [ ] Scripting Define Symbols de depuración quitados
- [ ] Quality Settings por defecto y opciones gráficas del menú funcionando

## Contenido
- [ ] **Addressables**: build de contenido hecha y perfil correcto (si se usan)
- [ ] **Localization**: tablas de todos los idiomas incluidas; selector de idioma probado
- [ ] Sin logs de depuración visibles ni objetos de prueba en las escenas
- [ ] Bugs S1 y S2 a cero
- [ ] Créditos y licencias de terceros (assets de la Asset Store, fuentes, música, paquetes)

## Build
Desde el editor (Build Profiles → Build) o por línea de comandos con un método propio en `Assets/Editor/`:
```bash
python .claude/skills/compilar/scripts/unity.py --metodo Build.Windows
```
- [ ] La build arranca en un PC limpio (sin Unity instalado)
- [ ] Prueba completa de principio a fin en todos los idiomas
- [ ] Guardado/carga funcionando en la build (rutas de `Application.persistentDataPath`)
- [ ] Rendimiento medido en la build (no en el editor)
- [ ] `Player.log` sin errores ni excepciones durante una partida completa

## Entrega
- [ ] Etiqueta en git: `vX.Y.Z` (confirmada por el Director)
- [ ] Notas de versión en español e inglés (revisadas por `localizacion`)
- [ ] Página de tienda, press kit y tráiler listos (`marketing`, textos EN revisados por `localizacion`)
