# Levelgas para Home Assistant

[English](README.md) · [Español (México)](README.es-MX.md)

<img src="custom_components/levelgas/brand/icon.png" alt="Ícono de tanque de la integración Levelgas" width="96">

Consulta el nivel y el volumen disponible de tus tanques en Home Assistant y recibe alertas de nivel crítico.
Levelgas también proporciona el consumo promedio diario y las fechas estimadas de nivel crítico y de agotamiento.

[![Validación](https://github.com/ChaconC/ha-levelgas/actions/workflows/validate.yaml/badge.svg)](https://github.com/ChaconC/ha-levelgas/actions/workflows/validate.yaml)
[![Última versión](https://img.shields.io/github/v/release/ChaconC/ha-levelgas)](https://github.com/ChaconC/ha-levelgas/releases/latest)
[![Home Assistant 2026.10+](https://img.shields.io/badge/Home_Assistant-2026.10%2B-18BCF2?logo=homeassistant&logoColor=white)](https://www.home-assistant.io/)
[![Licencia: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

[Instalación](#instalación) · [Configuración](#configuración-inicial) · [Opciones](#opciones) ·
[Suavizado](#cómo-funciona-el-suavizado) · [Solución de problemas](#solución-de-problemas) ·
[Contribuciones](#contribuciones)

> [!NOTE]
> Esta es una integración comunitaria no oficial que consulta la API de Levelgas
> en la nube. Los cambios en esa API pueden requerir una actualización de la integración.

## Funciones

- **Las alertas de nivel crítico** se activan cuando el nivel reportado es igual o inferior al umbral.
- **La mediana móvil** reduce los picos aislados del sensor.
- **Los ajustes por tanque** permiten elegir el intervalo de consulta, la ventana de la mediana y la zona horaria, y modificar la capacidad y el umbral crítico.
- **El historial de suavizado** se conserva al reiniciar o actualizar la integración. Ambos sensores de nivel admiten historial y estadísticas de largo plazo en Home Assistant.
- **Las sesiones vencidas** se renuevan automáticamente. Si Levelgas rechaza las credenciales, aparece una reparación en Home Assistant.
- **Las credenciales y sesiones** se guardan en el almacenamiento de configuración de Home Assistant. La integración no añade telemetría.

<img src="docs/assets/sensors.png" alt="Sensores de Home Assistant con nivel del tanque, nivel suavizado, última lectura y batería" width="428">

| Sensor | Qué muestra |
| --- | --- |
| Nivel del tanque | Porcentaje reportado directamente por Levelgas |
| Nivel del tanque suavizado | Mediana móvil de lecturas distintas, con una ventana de cinco por defecto |
| Batería | Porcentaje de batería del sensor |
| Última lectura | Fecha y hora del sensor, interpretadas con la zona horaria configurada |
| Volumen disponible | Capacidad del tanque en litros multiplicada por el porcentaje reportado |
| Nivel crítico del tanque | Sensor binario. Se activa cuando el nivel es igual o inferior al umbral y se desactiva al superarlo |
| Consumo promedio diario de Levelgas | Estimación del proveedor en L/día |
| Fecha estimada de nivel crítico de Levelgas | Pronóstico para el umbral del proveedor, indicado en el atributo `levelgas_threshold_percent` |
| Fecha estimada sin gas de Levelgas | Día en que Levelgas estima que se agotará el gas |

Si la consulta tiene éxito pero falta un dato opcional, la entidad muestra `unknown` (desconocido). Por ejemplo, la fecha estimada de nivel crítico puede ser desconocida aunque sus atributos indiquen el umbral de Levelgas.

## Instalación

### Requisitos

- **Home Assistant 2026.10 o posterior.**
- Una cuenta de Levelgas con correo electrónico, contraseña y al menos un tanque.

<!-- ha-marketplace:exclude-start -->

### Marketplace (Home Assistant 2026.11 o posterior)

[![Abrir Levelgas en Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=ChaconC&repository=ha-levelgas&category=integration)

1. Usa el botón de arriba o abre **Ajustes → Marketplace → Añadir desde un enlace** e ingresa `https://github.com/ChaconC/ha-levelgas`.
2. Conecta tu cuenta de GitHub si se te solicita y selecciona **Levelgas → Instalar**.
3. Continúa con la [configuración inicial](#configuración-inicial). La primera instalación desde Marketplace no requiere reiniciar Home Assistant.

<details>
<summary>Solo para Home Assistant 2026.10 (HACS)</summary>

1. Abre [Levelgas en HACS](https://my.home-assistant.io/redirect/hacs_repository/?owner=ChaconC&repository=ha-levelgas&category=integration) y agrega el repositorio si se te solicita.
2. Instala **Levelgas** y sigue las indicaciones de reinicio que aparezcan antes de la [configuración inicial](#configuración-inicial).

</details>

### Instalación manual con el archivo ZIP

1. Descarga `levelgas.zip` de la [última versión](https://github.com/ChaconC/ha-levelgas/releases/latest).
2. Extrae su contenido en `/config/custom_components/levelgas/`.
3. Reinicia Home Assistant.
4. Continúa con la [configuración inicial](#configuración-inicial).

> [!IMPORTANT]
> `manifest.json` debe quedar directamente dentro de `/config/custom_components/levelgas/`,
> sin una carpeta adicional entre ambos.

<!-- ha-marketplace:exclude-end -->

### Actualizaciones

En Home Assistant 2026.11 o posterior, abre **Ajustes → Actualizaciones** y selecciona **Levelgas**.
Marketplace también gestiona las instalaciones que migraron desde HACS. En 2026.10, usa HACS.

Si la integración ya está en uso, sigue las indicaciones de **Ajustes → Sistema → Reparaciones**
para aplicar la actualización. Solo se reinicia Home Assistant. No necesitas reiniciar el equipo.
Se conserva la configuración de tus tanques.

## Configuración inicial

[![Configurar Levelgas en Home Assistant](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=levelgas)

1. Usa el botón de arriba o abre **Ajustes → Dispositivos y servicios → Añadir integración → Levelgas**.
2. Ingresa tu correo electrónico y contraseña de Levelgas.
3. Selecciona un tanque si tu cuenta tiene varios. Si solo tiene uno, se selecciona automáticamente.
4. Repite la configuración para agregar otro tanque.

La configuración se realiza desde la interfaz de Home Assistant; no necesitas YAML.

## Opciones

Abre las opciones de la integración en **Ajustes → Dispositivos y servicios**.

| Opción | Valor predeterminado | Valores permitidos |
| --- | --- | --- |
| Intervalo de consulta | 2 horas | De 1 a 24 horas |
| Ventana de la mediana | 5 lecturas distintas | Números impares de 3 a 31 |
| Capacidad local del tanque | Capacidad reportada por Levelgas | Volumen positivo en litros o galones estadounidenses |
| Umbral crítico local | Umbral reportado por Levelgas | 0–100% |
| Zona horaria del sensor | `America/Mexico_City` | Un nombre de zona horaria válido que coincida con el horario de tu tanque en la app de Levelgas |

Deja en blanco cualquiera de los dos campos para volver al valor de Levelgas. Al cambiar
la capacidad se actualiza el volumen disponible. Al cambiar el umbral se actualiza el
sensor binario con la última lectura reportada. Levelgas calcula sus estimaciones de
consumo y fechas con la configuración de su servicio.

> [!IMPORTANT]
> La API devuelve fechas y horas sin indicar la diferencia respecto a UTC. Usa
> la zona horaria que muestra la app de Levelgas para tu tanque. Al cambiarla,
> se borra el conjunto de muestras del suavizado y se carga uno nuevo desde el
> historial de la API.

## Cómo funciona el suavizado

El nivel suavizado usa una mediana móvil para reducir caídas falsas aisladas,
como `69 → 30 → 72`. El nivel reportado directamente sigue disponible para comparar.

- **El historial reciente de la API inicializa el filtro** en cuanto arranca la integración.
- **Solo cuentan las lecturas con fechas y horas distintas.** Consultar la misma lectura doce veces agrega una sola muestra.
- **Las muestras se conservan** al reiniciar o actualizar la integración.
- **Los atributos del sensor muestran el número de muestras, el inicio de la ventana y la fecha de la última lectura.**

> [!TIP]
> El suavizado también tarda en reflejar una recarga real de gas. Con una ventana
> completa de cinco lecturas, se necesitan tres lecturas del nuevo nivel para
> que este se convierta en la mediana. Consulta el nivel reportado directamente
> para verificar una recarga. El nivel suavizado no es un pronóstico de consumo.

> [!NOTE]
> El historial de la API inicializa el filtro, pero **no se incorpora como
> historial previo en Recorder de Home Assistant**. Home Assistant comienza a
> registrar estas entidades cuando instalas la integración.

### Ejemplo de tarjeta para el panel

Ajusta los identificadores de las entidades para que coincidan con los de tu tanque:

```yaml
type: history-graph
title: Nivel del tanque de gas
hours_to_show: 168
entities:
  - entity: sensor.levelgas_tank_level
    name: Reportado
  - entity: sensor.levelgas_tank_level_smoothed
    name: Suavizado
```

## Solución de problemas

| Síntoma | Comportamiento o siguiente paso |
| --- | --- |
| Los sensores no están disponibles | Las fallas de la API dejan los sensores como no disponibles. Los porcentajes inválidos o faltantes nunca se reemplazan por cero. |
| Se rechazan las credenciales | Abre **Ajustes → Sistema → Reparaciones** e inicia sesión de nuevo para reanudar las actualizaciones. Las sesiones vencidas se renuevan automáticamente una vez. |
| La última lectura parece antigua | Una consulta exitosa conserva la fecha real de la lectura. Es posible que el sensor aún no haya enviado una nueva. |
| La hora de la lectura es incorrecta | Revisa la zona horaria del sensor en las opciones de la integración. |
| El nivel suavizado tarda en cambiar después de una recarga | Es normal con un filtro de mediana. Compara el nivel reportado directamente y consulta [cómo funciona el suavizado](#cómo-funciona-el-suavizado). |

Para otros problemas, [abre un issue](https://github.com/ChaconC/ha-levelgas/issues).

## Contribuciones

Los pull requests ejecutan revisiones de lint y formato de Python, pruebas,
validación de metadatos de la integración, generación del archivo de instalación,
validación de HACS y hassfest. La instalación de dependencias también comprueba
que `uv.lock` coincida con `pyproject.toml`.

Consulta la [guía de desarrollo](CONTRIBUTING.md) para ver los comandos locales y
las verificaciones requeridas en los PR, el [historial de cambios](CHANGELOG.md)
para las notas de cada versión y la [licencia MIT](LICENSE).

## Desinstalación

1. Elimina cada entrada de Levelgas en **Ajustes → Dispositivos y servicios**. Esto también borra sus muestras de suavizado guardadas.
2. Desinstala **Levelgas** desde **Ajustes → Marketplace** (HACS en 2026.10).
3. Si aparece un aviso de reinicio en **Ajustes → Sistema → Reparaciones**, sigue las indicaciones.

El historial existente de Recorder sigue la política habitual de retención de Home Assistant.
