---
name: estandares-codigo
description: Estándar de código C# para Unity del estudio (nombres, serialización, ciclo de vida, rendimiento, eventos, null de objetos de Unity, ensamblados, localización, pruebas). Consultar SIEMPRE antes de escribir o revisar C#.
---

# Estándar C# para Unity

## Nombres
- `PascalCase`: tipos, métodos, propiedades, eventos, constantes. `camelCase`: variables locales y parámetros.
- Campos privados: `_camelCase`. Interfaces con `I` (`IInteractuable`). Un tipo público por archivo,
  **archivo = nombre de la clase** (obligatorio en `MonoBehaviour` y `ScriptableObject`).
- `namespace` por juego y área: `MiJuego.Interaccion`, `MiJuego.UI`.

## Serialización e Inspector
- Nada de campos públicos para el Inspector: `[SerializeField] private float _velocidad = 5f;`
- Exponer al código con propiedades: `public float Velocidad => _velocidad;`
- Ordenar con `[Header]`, explicar con `[Tooltip]`, limitar con `[Range]`/`[Min]`.
- Dependencias obligatorias con `[RequireComponent(typeof(Rigidbody))]`.
- **Datos de diseño en `ScriptableObject`s** (`[CreateAssetMenu]`), no números mágicos en el código.

## Ciclo de vida y rendimiento
- `Awake`: referencias propias (`GetComponent`, `TryGetComponent`). `Start`: referencias a otros objetos.
  `OnEnable`/`OnDisable`: suscribirse y desuscribirse de eventos (siempre en pareja).
- **Nada costoso en `Update`**: ni `GetComponent`, ni `Find*`, ni `Camera.main`, ni LINQ, ni asignaciones
  (`new`, concatenar strings, `foreach` sobre interfaces). Guardar en variables y usar eventos o temporizadores.
- Física en `FixedUpdate`; input y lógica de frame en `Update`; cámara en `LateUpdate`.
- Objetos que se crean y destruyen mucho → **pool** (`UnityEngine.Pool.ObjectPool<T>`).
- Comparar etiquetas con `CompareTag("Player")`, no con `tag ==`.
- Asíncrono: corrutinas o `Awaitable`/`async Task` (Unity 6); `async void` solo en manejadores de eventos.
- `Debug.Log` fuera de rutas calientes; envolver los de depuración en `[Conditional("UNITY_EDITOR")]` o `#if`.

## Null y objetos de Unity
- Los `UnityEngine.Object` destruidos son "null falsos": **no usar `?.` ni `??`** con ellos; usar `== null`,
  `if (obj)` o `TryGetComponent`.

## Comunicación entre sistemas
- Eventos C# (`event Action<T>`) entre código; `UnityEvent` cuando diseño/sonido deban conectarlo en el Inspector.
- Dejar **ganchos** para `sonido` y `artista-tecnico` (eventos `OnAbierto`, `OnUsado`…) en vez de llamar a audio o VFX desde la lógica.
- Nada de `SendMessage` ni `Invoke("Nombre")`: frágiles y lentos.

## Ensamblados y editor
- Un `.asmdef` por área (`MiJuego.Interaccion.asmdef`) para compilar más rápido y aislar dependencias.
- Código de editor en carpetas `Editor/` (con su `.asmdef` solo-Editor) o dentro de `#if UNITY_EDITOR`.

## Localización
- Texto para el jugador con `LocalizedString` (paquete Localization) o `LocalizeStringEvent` en la UI.
  Nunca `texto.text = "Abrir puerta"`.

## Pruebas
- Unity Test Framework: lógica pura en tests **EditMode** (rápidos); comportamiento en escena en **PlayMode**.
- Ejecutarlos con la skill `compilar` (`--tests editmode`).
