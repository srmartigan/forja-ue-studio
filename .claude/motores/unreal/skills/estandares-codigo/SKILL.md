---
name: estandares-codigo
description: Estándar de código C++ para Unreal Engine 5 del estudio (nombres, punteros, UPROPERTY, includes, Tick, localización, rendimiento). Consultar SIEMPRE antes de escribir o revisar C++ en Source/.
---

# Estándar C++ para Unreal Engine 5

## Nombres
| Prefijo | Para | Ejemplo |
|---|---|---|
| `U` | Clases que heredan de UObject (componentes, subsistemas) | `UInventoryComponent` |
| `A` | Actores | `ADoorActor` |
| `F` | Structs y clases no-UObject | `FItemData` |
| `E` | Enums (`enum class`, `UENUM(BlueprintType)`) | `EDoorState` |
| `I` / `U` | Interfaces | `IInteractable` / `UInteractable` |
| `T` | Plantillas | `TArray` |
| `b` | Booleanos | `bIsLocked` |

Identificadores en **inglés** (convención del motor). Comentarios: español o inglés, según `CLAUDE.md`.

## Memoria y GC
- Punteros a UObject como miembro: **`UPROPERTY() TObjectPtr<UFoo> Foo;`** Sin `UPROPERTY` el GC puede borrarlo.
- Referencia que no debe mantener vivo el objeto: `TWeakObjectPtr<>`.
- Assets opcionales o pesados: `TSoftObjectPtr<>` / `TSoftClassPtr<>` + carga asíncrona. Evitar
  referencias duras que cargan medio juego al abrir un nivel.
- Nunca `new`/`delete` con UObjects: `NewObject<>()`, `CreateDefaultSubobject<>()` (solo en constructor), `GetWorld()->SpawnActor<>()`.
- Comprobar validez con `IsValid(Ptr)`.

## Headers
- `#include "MiClase.generated.h"` **siempre el último** include del header.
- `GENERATED_BODY()` en toda `UCLASS`/`USTRUCT`.
- Forward declarations en el `.h`, includes en el `.cpp`.
- Macro de export del módulo en clases usadas desde otros módulos: `class MIJUEGO_API AFoo`.

## Exponer a diseño (Blueprint)
- Valores ajustables: `UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Door|Timing", meta=(ClampMin=0))`.
- `EditAnywhere` solo si cada instancia en el nivel debe poder cambiarlo.
- Lógica que diseño quiere sobrescribir: `UFUNCTION(BlueprintNativeEvent)` + `_Implementation`.
- Ganchos para efectos/sonido en BP: `UFUNCTION(BlueprintImplementableEvent)`.
- Comunicación entre sistemas: delegados (`DECLARE_DYNAMIC_MULTICAST_DELEGATE_...`) en vez de casts directos.

## Rendimiento
- `PrimaryActorTick.bCanEverTick = false` por defecto. Si hace falta Tick: `TickInterval` o activarlo solo cuando toca.
- Prohibido por frame: `GetAllActorsOfClass`, `FindComponentByClass`, `LoadObject`, `StaticLoadObject`.
  Cachear en `BeginPlay`.
- Pasar `const FString&`, `const TArray<>&` — no por valor.
- `TArray::Reserve` si se conoce el tamaño.

## Texto y localización
- Texto visible por el jugador → `FText`:
  ```cpp
  #define LOCTEXT_NAMESPACE "Door"
  const FText Msg = LOCTEXT("DoorLocked", "The door is locked.");
  #undef LOCTEXT_NAMESPACE
  ```
- Nunca `FText::FromString(TEXT("..."))` para texto al jugador (no se localiza).
- Formatos: `FText::Format(LOCTEXT("Key", "{0} keys left"), FText::AsNumber(N))`.

## Logs
- Categoría propia: `DECLARE_LOG_CATEGORY_EXTERN(LogMiJuego, Log, All);`
- `UE_LOG(LogMiJuego, Warning, TEXT("..."))`. Nada de `GEngine->AddOnScreenDebugMessage` en código final sin `#if !UE_BUILD_SHIPPING`.
