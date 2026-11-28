---
name: checklist-release
description: Checklist para preparar una build de release o demo de un juego en Unreal (empaquetado Shipping, ajustes de proyecto, localización compilada, rendimiento, logs, tienda). Usar cuando se hable de empaquetar, sacar la demo, versión final o subir a Steam/itch.
---

# Checklist de release

## Proyecto
- [ ] Versión en `Project Settings → Description` y en `DefaultGame.ini` (`ProjectVersion`)
- [ ] Mapa inicial y Game Mode por defecto correctos
- [ ] Mapas a empaquetar listados (`Packaging → List of maps to include`)
- [ ] Idiomas a empaquetar (`Packaging → Localizations to Package`) = los de `studio.config.json`
- [ ] `Use Pak File` / IoStore activados; `Full Rebuild` y `For Distribution` en Shipping
- [ ] Sin plugins de editor/depuración activados en runtime innecesariamente

## Contenido
- [ ] Textos compilados en todos los idiomas (Localization Dashboard → Compile)
- [ ] Sin `Print String` / mensajes de depuración visibles (todo con `#if !UE_BUILD_SHIPPING` en C++)
- [ ] Bugs S1 y S2 a cero
- [ ] Créditos y licencias de terceros (assets, fuentes, música, plugins)

## Build
```
<Motor>/Engine/Build/BatchFiles/RunUAT.bat BuildCookRun -project="<ruta>.uproject" -platform=Win64 -clientconfig=Shipping -cook -stage -pak -archive -archivedirectory="<salida>" -build
```
- [ ] La build arranca en un PC limpio (sin el motor instalado)
- [ ] Prueba completa de principio a fin en ambos idiomas
- [ ] Guardado/carga funcionando en la build (no solo en editor)
- [ ] Ajustes gráficos: cambios se aplican y se guardan
- [ ] Rendimiento medido en la build Shipping/Development empaquetada

## Entrega
- [ ] Etiqueta en git: `vX.Y.Z` (confirmada por el Director)
- [ ] Notas de versión en español e inglés (revisadas por `localizacion`)
- [ ] Página de tienda, press kit y tráiler listos (`marketing`, textos EN revisados por `localizacion`)
