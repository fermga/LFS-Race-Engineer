# LFS Race Engineer

[Página web](https://fermga.github.io/LFS-Race-Engineer/es/) · [Read in English](README.md)

**Manuales de usuario** · [English](src/lfs_telemetry/data/docs/MANUAL.en.md) · [Español](src/lfs_telemetry/data/docs/MANUAL.es.md) · [Français](src/lfs_telemetry/data/docs/MANUAL.fr.md) · [Deutsch](src/lfs_telemetry/data/docs/MANUAL.de.md) · [Italiano](src/lfs_telemetry/data/docs/MANUAL.it.md) · [Português](src/lfs_telemetry/data/docs/MANUAL.pt.md) · [Русский](src/lfs_telemetry/data/docs/MANUAL.ru.md) · [简体中文](src/lfs_telemetry/data/docs/MANUAL.zh.md) · [Türkçe](src/lfs_telemetry/data/docs/MANUAL.tr.md)

Graba la telemetría de [Live for Speed](https://www.lfs.net/), compara
vueltas curva a curva y sigue la sesión desde el coche o desde otra
pantalla. Entra en una carrera como espectador en LFS y usa el
[Observador](src/lfs_telemetry/data/docs/MANUAL.es.md#12-la-pestaña-observador) para ver las posiciones, el mapa y las
comparaciones entre pilotos en directo sin conducir ni grabar vueltas.
**Studio** es la aplicación de escritorio. También puedes grabar,
convertir y analizar archivos desde la línea de comandos o con Python.

[Descargar para Windows de 64 bits](https://github.com/fermga/LFS-Race-Engineer/releases/latest) · [Instalación y actualizaciones](#el-instalador-de-windows)

| Para empezar | Primeros pasos |
| --- | --- |
| Revisar vueltas sin abrir LFS | [Prueba las dos vueltas de ejemplo](#comparar-dos-vueltas) o [importa una vuelta de una repetición](src/lfs_telemetry/data/docs/MANUAL.es.md#141-archivo). |
| Grabar una sesión | [Instala Studio](#instalar-y-abrir-la-aplicación), [conecta LFS](#configurar-lfs) y pulsa **CAPTURAR**. |
| Ver datos en directo mientras conduces | [Elige las capas del overlay](src/lfs_telemetry/data/docs/MANUAL.es.md#10-la-pestaña-overlay) e inicia la captura. Puedes desactivar la grabación de CSV. |
| Localizar coches en pista | Activa [el mapa y el tráfico](src/lfs_telemetry/data/docs/MANUAL.es.md#108-mapa-en-directo-y-colores) para ver el circuito completo y los coches más próximos. |
| Seguir una sesión en directo o una repetición multijugador | Abre el [Observador](src/lfs_telemetry/data/docs/MANUAL.es.md#12-la-pestaña-observador) en modo *Espectador* para ver los tiempos públicos, el mapa y la [comparación de sectores](src/lfs_telemetry/data/docs/MANUAL.es.md#124-comparar-sectores-en-directo). |
| Compartir tu telemetría con un ingeniero | Inicia la captura y elige [Ingeniero de carrera](src/lfs_telemetry/data/docs/MANUAL.es.md#ingeniero-de-carrera). Comparte en la red local o [invita a alguien por Internet](src/lfs_telemetry/data/docs/MANUAL.es.md#compartir-por-internet). |
| Preguntar por tus vueltas a tu propio asistente | [Conecta ChatGPT, Claude, Copilot u otro](src/lfs_telemetry/data/docs/MANUAL.es.md#20-tu-propio-asistente) con el botón redondo de Studio, o instala el [plugin](plugin/README.md). |

Consulta *Ayuda → Acerca de* para identificar tu compilación y
[CHANGELOG.md](CHANGELOG.md) para ver los cambios de cada versión.

Studio y el instalador de Windows están disponibles en español, inglés,
francés, alemán, italiano, portugués, ruso, chino simplificado y turco. Selecciona *Ver → Idioma*
y reinicia la aplicación para cambiar de idioma. **Mayús+F1** abre el
manual en el idioma activo. **F1** abre la guía de canales con las unidades
y las indicaciones para interpretar cada señal.

## Índice

- [Funciones principales](#funciones-principales)
- [Instalar y abrir la aplicación](#instalar-y-abrir-la-aplicación)
- [Configurar LFS](#configurar-lfs)
- [Comparar dos vueltas](#comparar-dos-vueltas)
- [Conducción en directo y Observador](#conducción-en-directo-y-observador)
- [Solución de problemas](#solución-de-problemas)
- [Línea de comandos](#línea-de-comandos)
- [Dónde se guardan los datos](#dónde-se-guardan-los-datos)
- [Archivos de captura](#archivos-de-captura)
- [Datos del coche](#datos-del-coche)
- [Usar el paquete desde Python](#usar-el-paquete-desde-python)
- [Colaborar](#colaborar)
- [Limitaciones conocidas](#limitaciones-conocidas)
- [Licencia y créditos](#licencia-y-créditos)

## Funciones principales

Studio combina los datos de OutSim, OutGauge e InSim mientras conduces.
Al grabar, guarda un CSV por vuelta. Usa el cruce de
la línea de meta y los tiempos que comunica LFS. Si la grabación se
interrumpe, las muestras ya escritas permanecen en el disco, incluida la
vuelta en curso. Las vistas
en directo leen un archivo independiente que se actualiza diez veces por
segundo.

### Cuatro áreas de trabajo

| Área | Uso |
| --- | --- |
| **Análisis** | Abre cualquiera de las nueve pestañas de la tabla siguiente. Al volver desde otra área se recupera la última que utilizaste. |
| **Overlay** | Elige entre 26 ventanas independientes de tiempos, coche y carrera. Previsualiza cada módulo, colócalo sobre LFS o duplícalo en SteamVR. |
| **Observador** | Sigue los tiempos como espectador o comparte tu telemetría con un ingeniero de carrera. Usa un enlace privado por Internet para dos navegadores como máximo o una red local de confianza. Cada navegador empieza en modo de solo lectura. |
| **Canales de telemetría** | Examina señales concretas. Hay dos vistas integradas. *Vista inicial* agrupa Pedales, Contacto, Cargas, Dirección, Fuerzas y Transmisión. *Vista en blanco* empieza con una gráfica vacía. |

En *Canales de telemetría* puedes añadir gráficas de líneas o barras
de hasta ocho canales cada una o cruzar dos señales en una gráfica XY.
*Solo gráfica* amplía una gráfica. Un preajuste se aplica a la gráfica
activa. Guarda la vista para reutilizar todas sus pestañas y gráficas
con otras vueltas.

**Preguntar a tu ingeniero**, el botón redondo de abajo a la derecha,
conecta el asistente que ya usas, como ChatGPT o Claude. Lee tus vueltas,
tus carreras y la sesión en curso y las repasa contigo en su propia
ventana. Lo explica [Tu propio asistente](src/lfs_telemetry/data/docs/MANUAL.es.md#20-tu-propio-asistente).

### Nueve pestañas de análisis

| Pestaña | Qué puedes ver |
| --- | --- |
| Resumen | Tiempo ganado o perdido en cada curva y recta. Selecciona una curva para centrar en ella el mapa y las gráficas. |
| Sectores | Tiempos por sector y mayor pérdida de la vuelta seleccionada. El mejor tiempo teórico suma los mejores sectores, que pueden proceder de vueltas distintas. Si faltan parciales comunes, Studio divide la pista en tres tramos iguales. |
| Tanda | Ritmo, combustible, temperatura del aire de los neumáticos, carga máxima por rueda, agarre y trabajo de los amortiguadores. Compara una vuelta con la mejor válida o con la inmediatamente anterior de la misma sesión. |
| Neumáticos | Agarre, episodios de deslizamiento, carga y temperatura del aire en cada rueda. |
| Frenos | Comienzo de la frenada, liberación del pedal, deceleración y bloqueos por rueda. |
| Motor | Velocidad de salida, acelerador, cambios de marcha y revoluciones hasta la siguiente frenada. |
| Suspensión | Compresión, velocidad de los amortiguadores, balanceo, cabeceo y ángulos de las ruedas en marcha. |
| Amortiguadores | Histogramas de compresión y extensión por rueda en las dos primeras vueltas de la comparación. La alta velocidad se refiere aquí al movimiento del amortiguador. |
| Balance | Dirección, rotación y ángulos de deriva en el mismo punto de la pista. |

El manual describe los paneles laterales (Capturas, Canales, Mapa del
circuito, Altimetría y Registro de captura) en
[La ventana de Studio](src/lfs_telemetry/data/docs/MANUAL.es.md#3-la-ventana-de-studio) y el mapa en
[Mapa y altimetría](src/lfs_telemetry/data/docs/MANUAL.es.md#13-mapa-y-altimetría).

## Instalar y abrir la aplicación

Para recibir telemetría en directo usa LFS 0.8B o posterior con InSim
versión 10. Puedes abrir vueltas grabadas con el simulador cerrado.

### El instalador de Windows

Necesitas Windows 10 de 64 bits, versión 1809 o posterior. El instalador
incluye Python. Para instalar una versión publicada, descarga
`lfs-race-engineer-setup-<version>.exe` y su archivo `.sha256` desde la
[página de versiones](https://github.com/fermga/LFS-Race-Engineer/releases).
El instalador carece de firma digital y Windows puede mostrar un aviso.
Comprueba el origen del archivo y usa `Get-FileHash` en PowerShell para
comparar su SHA-256 con el del archivo correspondiente.

Antes de actualizar, cierra Studio. Un asistente conectado puede quedarse
abierto. Ejecuta el instalador para tu usuario o para todos. El acceso
directo del escritorio y la asociación de archivos CSV son opcionales.
Abre **LFS Race Engineer** desde el menú Inicio.
Los accesos directos del mismo grupo abren los archivos README en inglés y español.
Para leer el manual en el idioma seleccionado, pulsa **Mayús+F1** en Studio.

Al desinstalar se conservan las capturas, el perfil, las vistas guardadas
y las calibraciones.

### Desde el código fuente

Usa Python 3.11 o posterior. Los ejemplos emplean PowerShell en Windows.
El código también funciona en Linux. En ese sistema sustituye la línea
de activación de PowerShell por `source .venv/bin/activate`.

```powershell
git clone https://github.com/fermga/LFS-Race-Engineer
cd LFS-Race-Engineer
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[studio]"
```

El extra `studio` instala PySide6 y pyqtgraph. Añade `vr` para duplicar el
overlay en SteamVR en Windows, `scripts` para las herramientas de
matplotlib, `dev` para las pruebas y el análisis del código (incluye Studio)
o `build` para PyInstaller. La instalación básica incluye la captura, el
análisis y la línea de comandos.

En Windows, añade el extra `video` para usar **Compartir vídeo de LFS**
en el Observador con `pip install -e ".[studio,video]"`. El instalador
de Windows ya incluye estas dependencias.

```powershell
# Studio
lfs-race-engineer
lfs-race-engineer D:\laps\blackwood
python -m lfs_telemetry.studio

# The command line
lfs-telemetry capture --help
python -m lfs_telemetry capture --help
```

`lfs-race-engineer` acepta la ruta de una carpeta de trabajo o de un
archivo de captura. Sin argumentos, Studio abre la última carpeta que
usaste. Al principio utiliza la que elegiste en el instalador o, si no,
`Documents\LFS Race Engineer`. Con `--mcp` no abre ninguna ventana: así lo
arranca [un asistente](src/lfs_telemetry/data/docs/MANUAL.es.md#20-tu-propio-asistente)
para leer tus vueltas.

## Configurar LFS

En la barra de menús de Studio, abre *Configurar LFS…* junto a
*Personalización*. En un solo PC con Windows, deja marcado *Automático*
y pulsa *Elegir carpeta de LFS…*. Studio enseña los ajustes de OutSim
y OutGauge de `cfg.txt` que no coinciden. Pulsa *Aplicar cambios* y
después *Iniciar LFS con InSim*.
[Conexión con LFS](src/lfs_telemetry/data/docs/MANUAL.es.md#2-conexión-con-lfs), en el manual, explica
cada paso, los modos de pantalla, cómo deshacer un cambio, otros puertos,
otros programas y el uso con dos equipos.

Si prefieres editar el archivo, elige *Manual*, cierra LFS y sustituye
solo estas entradas. Los valores son para un solo ordenador.

```text
OutSim Mode 2
OutSim Opts 1ff
OutSim Delay 1
OutSim IP 127.0.0.1
OutSim Port 30000
OutSim ID 0

OutGauge Mode 1
OutGauge Delay 1
OutGauge IP 127.0.0.1
OutGauge Port 30001
OutGauge ID 0
```

`OutSim Mode 2` envía datos al conducir y en las repeticiones.
`OutSim Opts 1ff` solicita el paquete completo con ruedas, pedales y
distancia de vuelta. `Delay 1` solicita un paquete cada centésima de
segundo.

InSim se activa con un comando del chat y no tiene entrada en `cfg.txt`.
Si abres LFS a mano, pulsa **T** en LFS, escribe `/insim 29999` (o el
comando con el puerto que hayas elegido) y pulsa **Intro**.

El indicador verde de la barra de captura confirma la conexión con
InSim. Pulsa **CAPTURAR**, selecciona la vista del piloto o una vista
personalizada y conduce. El contador de muestras tiene que aumentar.
Cruza la meta dos veces para grabar una vuelta lanzada completa y pulsa
**DETENER**.

## Comparar dos vueltas

El repositorio incluye dos vueltas sintéticas de FBM en Blackwood GP.
Usa la [vuelta 1](assets/synthetic_BL1_FBM_lap01.csv) y la
[vuelta 2](assets/synthetic_BL1_FBM_lap02.csv) de `assets` o descarga
los archivos originales en una carpeta de tu elección. Puedes practicar
con estas muestras sin conectar LFS.

1. Pulsa **Ctrl+O** y elige la carpeta. Studio busca también en las
   subcarpetas y usará esta ubicación para las próximas capturas.
   Pulsa **Ctrl+L** para abrir la lista y busca `FBM`. **F5** actualiza
   la lista y vuelve a cargar las capturas seleccionadas cuyo tamaño
   o fecha de modificación hayan cambiado.
2. Selecciona la vuelta 1 y marca la casilla de la vuelta 2. La primera
   selección sigue siendo la referencia aunque reordenes la lista.
   Los archivos indican 1:18,096 y 1:18,752. Según esos tiempos, la
   vuelta 2 es 0,656 s más lenta.
3. En *Resumen*, selecciona una curva. Los puntos de frenada y aceleración
   se expresan en metros respecto al vértice. Los valores entre paréntesis
   indican cuántos metros antes o después llegaste a esos puntos respecto
   a la referencia. Un guion indica que no se detectó el punto. El icono
   de ayuda amplía la explicación.
4. Abre *Frenos* o *Motor* y sigue la misma curva. Compara velocidad de
   entrada, velocidad mínima y velocidad al salir a la recta. En el mapa,
   los colores de tiempo muestran el cambio **local** por cada 100 m.
   El delta de la gráfica acumula la diferencia en el tramo común. Su
   signo indica si pierdes tiempo (positivo) o lo ganas (negativo). El
   valor final puede variar respecto al resultado del cronometraje.
5. Usa el botón **PNG** de la gráfica para guardar una imagen o **CSV**
   para guardar los datos. En las gráficas por tiempo o distancia, el
   intervalo visible determina qué muestras se exportan. Los CSV de
   gráficas usan las unidades de pantalla y valores redondeados. Conserva
   los archivos de vuelta originales para futuros análisis.

## Conducción en directo y Observador

Inicia la captura para las capas de pilotaje y el ingeniero de carrera,
incluso en modo de solo overlay. Como espectador también puedes seguir
los tiempos directamente por InSim. El manual dedica un capítulo a cada
cosa.

| Para esto | Lee |
| --- | --- |
| Poner tiempos, datos del coche e información de carrera sobre LFS | [La pestaña Overlay](src/lfs_telemetry/data/docs/MANUAL.es.md#10-la-pestaña-overlay): las 26 capas, cómo colocarlas y ajustarlas, y LFS a pantalla completa. |
| Ver todos los coches y los que tienes alrededor | [Mapa en directo y colores](src/lfs_telemetry/data/docs/MANUAL.es.md#108-mapa-en-directo-y-colores) y [Distinguir rivales y tráfico](src/lfs_telemetry/data/docs/MANUAL.es.md#107-distinguir-rivales-y-tráfico). |
| Elegir lo que enseña LFS, a mano o con **Auto** | [Realización](src/lfs_telemetry/data/docs/MANUAL.es.md#109-realización), en *Overlay* y en la página del Observador. |
| Duplicar las capas en SteamVR | [Duplicar el overlay en RV](src/lfs_telemetry/data/docs/MANUAL.es.md#11-duplicar-el-overlay-en-rv). |
| Seguir una sesión como espectador o compartir tu telemetría con un ingeniero | [La pestaña Observador](src/lfs_telemetry/data/docs/MANUAL.es.md#12-la-pestaña-observador): tiempos, mapa, sectores, vueltas, paradas, vídeo y el Monitor. |
| Leer el mapa y la altimetría de una vuelta | [Mapa y altimetría](src/lfs_telemetry/data/docs/MANUAL.es.md#13-mapa-y-altimetría). |

## Solución de problemas

[Solución de problemas](src/lfs_telemetry/data/docs/MANUAL.es.md#18-solución-de-problemas), en el manual,
dice qué comprobar ante cada síntoma de la captura, el overlay, el mapa
y el Observador. Si Studio se cierra de forma inesperada, consulta
`logs\studio.log` y, si el fallo es del sistema, `logs\studio-crash.log`
en la [carpeta de datos](#dónde-se-guardan-los-datos). Quita los datos
privados antes de compartir un fragmento.

## Línea de comandos

En una instalación de Python, `lfs-telemetry` y `python -m lfs_telemetry`
ejecutan los mismos cuatro comandos. Los ejemplos utilizan el entorno de
[Desde el código fuente](#desde-el-código-fuente). Usa un nombre distinto
para cada sesión que quieras conservar.

```powershell
# Record until Ctrl+C: a session file and one file per lap
lfs-telemetry capture captures\stint.csv --insim-host 127.0.0.1 --per-lap

# Record five complete laps and stop
lfs-telemetry capture captures\stint.csv --insim-host 127.0.0.1 --per-lap --laps 5

# Cut a session file into lap files again
lfs-telemetry reslice captures\stint.csv --out-dir captures\laps

# Measure the mass and weight distribution of the car you are sitting in
lfs-telemetry calibrate

# Convert a RAF file copied from LFS to your exports folder
lfs-telemetry raf-import exports\mylap.raf --out-dir captures\raf
```

Las tablas conservan los nombres de las opciones y los valores
predeterminados del programa. El comando `python -m tests.test_docs`
regenera las tablas de la guía inglesa a partir de la ayuda de la línea
de comandos. Las descripciones en español se traducen a mano. Las pruebas
comprueban automáticamente las opciones, sus argumentos y sus valores
predeterminados en ambas guías.

### `capture`

Graba un CSV de sesión y, con `--per-lap`, un CSV por vuelta. Sigue hasta
que pulses Ctrl+C o se cumpla la condición de parada de `--seconds`,
`--laps` o del archivo de parada. Sin `--insim-host`, detecta el cruce por
la distancia de vuelta de OutSim y el archivo carece del tiempo oficial
de LFS.

| Objetivo de la captura | Opciones que puedes combinar |
| --- | --- |
| Generar los mismos archivos de vuelta que Studio | Usa `--per-lap --include-out-lap` para conservar las dos vueltas parciales, incluido el tramo hasta el primer cruce de meta. Esto también hace que se espere a que el coche se mueva. Studio añade además `--no-aggregate` para no escribir el archivo de sesión y `--lap-folders` para que cada vuelta vaya a la [carpeta de su circuito, su coche y su tanda](#dónde-se-guardan-los-datos). |
| Empezar en meta | Usa `--trim-out-lap` o descarta además las N primeras vueltas completas con `--warmup-laps N`. Ambas opciones requieren `--per-lap` o `--laps` y son incompatibles con `--include-out-lap`. |
| Esperar al piloto | `--wait-on-track` espera a que el coche supere 3 m/s. Si usas `--seconds`, el límite de tiempo empieza a contar en ese momento. `--laps` cuenta vueltas completas entre dos cruces de meta. |
| Alimentar una pantalla en directo | `--live-file PATH` actualiza un archivo JSON. Añade `--no-csv` para desactivar la grabación y omite las opciones anteriores relacionadas con los archivos. Sigue siendo obligatorio indicar la ruta de salida como argumento posicional. |
| Diagnosticar la conexión | Ajusta `--outsim-opts` al valor hexadecimal de LFS. Revisa las direcciones y los puertos anteriores y usa `--debug-insim` para ver los detalles de los paquetes InSim. |

<!-- BEGIN options:capture -->
| Opción | Valor predeterminado | Descripción |
| --- | --- | --- |
| `output` (posicional) | — | Ruta del CSV de sesión. Se añade `.csv` si falta la extensión. `--per-lap` guarda las vueltas en la misma carpeta. Con `--no-csv` o `--per-lap --no-aggregate` se omite el archivo de sesión. |
| `--outsim-port PORT` | `30000` | Puerto UDP de recepción de OutSim. Debe coincidir con `OutSim Port` en el archivo `cfg.txt` de LFS. |
| `--outgauge-port PORT` | `30001` | Puerto UDP de recepción de OutGauge. Debe coincidir con `OutGauge Port` en `cfg.txt`. |
| `--outsim-opts HEX` | `1ff` | Valor hexadecimal de `OutSim Opts` en `cfg.txt`. El valor inicial `1ff` solicita el paquete ampliado completo. Se ignoran paquetes de otros formatos. |
| `--bind-host ADDRESS` | — | Dirección local para recibir OutSim y OutGauge. Se usa `127.0.0.1` por defecto, o todas las interfaces (`0.0.0.0`) si `--insim-host` apunta a otro equipo. Usa `0.0.0.0` para recibir los datos de otro equipo sin InSim. |
| `--forward-outsim [HOST:]PORT` | — | Reenvía una copia de cada paquete OutSim a otro programa como Crew Chief. Si indicas solo el puerto, el destino es este equipo. Asigna un puerto propio a `OutSim Port` y `--outsim-port` y reenvía al puerto del otro programa. Repite la opción para varios destinos. |
| `--forward-outgauge [HOST:]PORT` | — | Reenvía los paquetes OutGauge con las mismas reglas que `--forward-outsim`. |
| `--insim-host HOST` | — | Conecta con InSim en el equipo indicado, por ejemplo `127.0.0.1`, para obtener tiempos de vuelta, contexto de carrera y tráfico. Si se omite, solo se usan OutSim y OutGauge. |
| `--insim-port PORT` | `29999` | Puerto TCP de InSim. El comando predeterminado en LFS es `/insim 29999`. Solo se usa con `--insim-host`. |
| `--insim-admin PASSWORD` | `""` | Contraseña de administración de LFS si el servidor la requiere. Solo se usa con `--insim-host`. |
| `--seconds N` | `0.0` | Detiene la captura a los N segundos de empezar. Con `--wait-on-track` cuenta desde que se mueve el coche. Una vez iniciado, el plazo corre aunque no lleguen datos. El valor 0 elimina el límite de tiempo. |
| `--laps N` | `0` | Detiene la captura tras N vueltas completas. El tramo hasta el primer cruce de meta queda fuera del recuento. Se usa InSim (`--insim-host`) o la distancia de OutSim (bloque `0x40` en `--outsim-opts`). El valor 0 elimina el límite de vueltas. |
| `--warmup-laps N` | `0` | Descarta el tramo hasta el primer cruce de meta y las N vueltas de calentamiento siguientes. La grabación empieza en meta. Requiere `--laps` o `--per-lap`. |
| `--trim-out-lap` | desactivado | Empieza a grabar al cruzar la meta por primera vez y omite el tramo anterior. Requiere `--laps` o `--per-lap`. |
| `--per-lap` | desactivado | Guarda también un CSV por vuelta junto al de la sesión. El nombre incluye fecha, hora, coche y circuito, por ejemplo `stint_20260514-153012_FBM_BL1_lap01.csv`. La distancia de OutSim marca los cruces de meta. Con `--insim-host` se añade el tiempo comunicado por LFS. |
| `--lap-stem NAME` | — | Con `--per-lap`, usa este prefijo en los archivos de vuelta en lugar del nombre base de la sesión. |
| `--lap-folders` | desactivado | Con `--per-lap`, guarda cada vuelta en la carpeta de su circuito, su coche y el inicio de su tanda, por ejemplo `BL1/XFG/2026-12-26 10-15-30`, dentro de la carpeta del CSV de sesión. Es lo que hace Studio en su espacio de trabajo. |
| `--no-aggregate` | desactivado | Omite el CSV de sesión cuando se usa `--per-lap`. Entonces solo quedan los archivos de vuelta: salvo que `--include-out-lap` conserve todos los tramos, algo tiene que decir dónde acaba una vuelta (InSim con `--insim-host`, o el bloque de distancia, 0x40, en `--outsim-opts`). |
| `--include-out-lap` | desactivado | Con `--per-lap`, guarda también el tramo hasta el primer cruce de meta (`_lap00.csv`) y la vuelta interrumpida al finalizar la captura. Activa `--wait-on-track`. Es incompatible con `--warmup-laps` y `--trim-out-lap`. |
| `--wait-on-track` | desactivado | Reintenta la conexión TCP con InSim hasta que LFS esté disponible. Descarta las muestras hasta superar los 3 m/s para sincronizar la grabación con la salida de carrera o de boxes. Se activa al usar `--include-out-lap`. |
| `--debug-insim` | desactivado | Envía los paquetes InSim recibidos a la salida de error estándar y muestra el estado de `RaceContext` cada 5 s. |
| `--stop-file PATH` | — | Vigila la ruta indicada desde el inicio. Cuando aparece el archivo, finaliza la captura de forma ordenada. La barra de captura de Studio usa este mecanismo. |
| `--status-events` | desactivado | Escribe en la salida estándar una línea JSON por evento, por ejemplo al conectar, preparar la captura, guardar una vuelta o detenerse. Los mensajes de texto se mantienen en la salida de error estándar. |
| `--live-file PATH` | — | Ruta del archivo JSON que se actualiza diez veces por segundo mientras se ejecuta el comando. Contiene posición, tiempos, delta respecto a la mejor vuelta, combustible, tráfico y radar. Lo leen Overlay y Observador en Studio. |
| `--no-csv` | desactivado | Modo de solo overlay. Actualiza los datos en directo mediante `--live-file` y omite los CSV. Es incompatible con `--per-lap`, `--lap-folders`, `--no-aggregate`, `--include-out-lap`, `--trim-out-lap` y `--warmup-laps`. |
<!-- END options:capture -->

El comando comprueba las opciones incompatibles antes de empezar y
explica cualquier conflicto.

### `calibrate`

Mide la masa y el reparto de peso entre ejes con aproximadamente un
segundo de telemetría del coche parado en pista. Guarda el
resultado en `cars.json`. Consulta [Datos del coche](#datos-del-coche).

Usa `--timeout` para limitar la espera de una medición, `--store` para
elegir otro archivo o `--show` para consultar los valores sin conexión.

<!-- BEGIN options:calibrate -->
| Opción | Valor predeterminado | Descripción |
| --- | --- | --- |
| `--outsim-port PORT` | `30000` | Puerto UDP de recepción de OutSim. Debe coincidir con `OutSim Port` en el archivo `cfg.txt` de LFS. |
| `--outgauge-port PORT` | `30001` | Puerto UDP de recepción de OutGauge. Debe coincidir con `OutGauge Port` en `cfg.txt`. |
| `--outsim-opts HEX` | `1ff` | Valor hexadecimal de `OutSim Opts` en `cfg.txt`. El valor inicial `1ff` solicita el paquete ampliado completo. Se ignoran paquetes de otros formatos. |
| `--bind-host ADDRESS` | — | Dirección local para recibir OutSim y OutGauge. Se usa `127.0.0.1` por defecto, o todas las interfaces (`0.0.0.0`) si `--insim-host` apunta a otro equipo. Usa `0.0.0.0` para recibir los datos de otro equipo sin InSim. |
| `--forward-outsim [HOST:]PORT` | — | Reenvía una copia de cada paquete OutSim a otro programa como Crew Chief. Si indicas solo el puerto, el destino es este equipo. Asigna un puerto propio a `OutSim Port` y `--outsim-port` y reenvía al puerto del otro programa. Repite la opción para varios destinos. |
| `--forward-outgauge [HOST:]PORT` | — | Reenvía los paquetes OutGauge con las mismas reglas que `--forward-outsim`. |
| `--insim-host HOST` | — | Conecta con InSim en el equipo indicado, por ejemplo `127.0.0.1`, para facilitar el diagnóstico si falta telemetría. Si se omite, solo se usan OutSim y OutGauge. |
| `--insim-port PORT` | `29999` | Puerto TCP de InSim. El comando predeterminado en LFS es `/insim 29999`. Solo se usa con `--insim-host`. |
| `--insim-admin PASSWORD` | `""` | Contraseña de administración de LFS si el servidor la requiere. Solo se usa con `--insim-host`. |
| `--timeout N` | `120.0` | Finaliza tras N segundos sin obtener una medición, aunque llegue telemetría. El valor 0 permite esperar indefinidamente. |
| `--store PATH` | — | Ruta alternativa del archivo `cars.json` que se lee y actualiza. Por defecto se usa el de la carpeta de datos del usuario. |
| `--show` | desactivado | Enumera los coches guardados, los valores en uso y el origen de cada uno. Después termina. |
<!-- END options:calibrate -->

### `reslice`

Divide el CSV de una sesión en archivos de vuelta con el mismo criterio
de cruce de meta y la misma numeración que la captura en directo.

Elige `--out-dir` para indicar la carpeta de destino. `--stem`,
`--suffix` y `--session-tag` controlan los nombres de archivo. Añade
`--include-out-lap` para conservar las vueltas parciales.

<!-- BEGIN options:reslice -->
| Opción | Valor predeterminado | Descripción |
| --- | --- | --- |
| `input` (posicional) | — | CSV de sesión generado por `lfs-telemetry capture`. |
| `--out-dir DIR` | — | Carpeta de destino. Por defecto se usa la del archivo de entrada. |
| `--stem NAME` | — | Nombre base de los archivos de salida. Por defecto se usa el del archivo de entrada sin su extensión. |
| `--suffix EXT` | `.csv` | Extensión de salida. El valor predeterminado es `.csv`. |
| `--session-tag TAG` | `""` | Etiqueta opcional que se inserta entre el nombre base y `lapNN`. |
| `--include-out-lap` | desactivado | Guarda también el tramo hasta el primer cruce de meta (`_lap00`) y la vuelta interrumpida al final de la grabación, igual que `capture --include-out-lap`. |
<!-- END options:reslice -->

### `raf-import`

Convierte un Replay Analyser File (`.raf`) de versión 2 que contiene una
vuelta en un CSV de vuelta. [Archivo](src/lfs_telemetry/data/docs/MANUAL.es.md#141-archivo), en el manual,
explica cómo sacar el archivo de LFS y qué le falta a una vuelta RAF.

Usa `--inspect N` para leer la cabecera y N bloques sin generar archivos
CSV. `--keep-outlap` admite una vuelta incompleta, `--min-samples` establece
la longitud mínima en muestras y `--full-rate` conserva la frecuencia de
muestreo de origen.

<!-- BEGIN options:raf-import -->
| Opción | Valor predeterminado | Descripción |
| --- | --- | --- |
| `input` (posicional) | — | Archivo `.raf` generado por LFS. |
| `--out-dir DIR` | — | Carpeta de destino. Por defecto se crea `<input>_raf_laps` junto al archivo de entrada. |
| `--keep-outlap` | desactivado | Convierte también un archivo que termina antes de completar la vuelta. |
| `--min-samples N` | `100` | Omite el CSV si tendría menos muestras que el mínimo indicado. |
| `--full-rate` | desactivado | Conserva todas las muestras de origen (1000 por segundo en LFS 0.8) en lugar de las 100 por segundo de una captura habitual. |
| `--inspect N` | `0` | Examina el archivo sin escribir ningún CSV. Muestra en la salida estándar la cabecera y los N primeros bloques decodificados. Para diagnosticar datos incorrectos, prueba con un valor entre 5 y 10. |
<!-- END options:raf-import -->

### Códigos de salida y parada

| Código | Significado |
| --- | --- |
| 0 | Operación completada. En `capture` incluye la parada con Ctrl+C o mediante el archivo de parada. |
| 1 | Error, por ejemplo un puerto UDP ocupado, una conexión InSim rechazada o un fallo al escribir un CSV. Revisa el último archivo antes de usarlo. |
| 2 | Opciones incorrectas o incompatibles. |
| 3 | `capture` alcanzó el límite de `--seconds` sin grabar ninguna muestra. |
| 130 | Ctrl+C interrumpió `calibrate`, `reslice` o `raf-import`. |

Ctrl+C, Ctrl+Pausa y una solicitud de terminación indican a `capture` que
cierre sus archivos y finalice de forma ordenada. La aparición del archivo
indicado por `--stop-file` tiene el mismo efecto. Studio usa ese método
para detener la captura. `--status-events` imprime una línea JSON por
evento en la salida estándar y deja el texto informativo en la salida
de error estándar.

## Dónde se guardan los datos

**Capturas.** Al principio Studio usa `Documents\LFS Race Engineer`.
Elige *Abrir carpeta…* en Capturas o *Archivo → Abrir espacio de
trabajo…* (**Ctrl+O**) para cambiar tanto la carpeta de búsqueda como
el destino de las nuevas grabaciones. Cada vuelta se guarda en cuanto
termina en la carpeta de su circuito, su coche y el inicio de su tanda:

```text
Documents\LFS Race Engineer\
  BL1\
    XFG\
      2026-12-26 10-15-30\
        stint_20261226-101530_XFG_BL1_lap00.csv
        stint_20261226-101530_XFG_BL1_lap01.csv
```

*Archivo → Carpetas de vueltas…*, o un clic en el espacio de trabajo de
la barra de estado, muestra esas carpetas, crea otras y mueve vueltas
entre ellas. *Organizar capturas…* lleva allí las grabaciones de versiones
anteriores, que se quedan donde están hasta que lo pidas. El modo de solo
overlay no guarda nada en el espacio de trabajo.

**Ajustes y datos locales.** Escribe `%LOCALAPPDATA%\LFS Race Engineer`
en el Explorador de Windows para abrir tu perfil. Algunas carpetas solo
aparecen cuando usas la función correspondiente o añades archivos.

```text
%LOCALAPPDATA%\LFS Race Engineer\
  settings.ini
  studio-header.png
  telemetry-*.json
  cache\
  workbooks\*.json
  cars.json
  car_info\CAR_info.bin
  track_overlays.json
  racing_lines\<TRACK>_racing.csv
  tracks\<ENV>.webp
  smx\<TRACK>.pth
  smx\*.smx
  knw\
  crew-chief\
  assistant\
  logs\studio.log
  logs\studio-crash.log
  logs\assistant.log
```

| Archivo o carpeta | Contenido |
| --- | --- |
| `settings.ini` | Idioma, personalización, disposición de ventanas, carpeta de trabajo, puertos de captura, vueltas de referencia y preferencias de las vistas en directo. |
| `studio-header.png` | Copia reducida de la imagen personalizada de la barra de menús, si la has elegido. |
| `telemetry-*.json` | Último cambio de OutSim y OutGauge por instalación, para deshacerlo. |
| `cache` | Índice de capturas y cálculos de vueltas. *Archivo → Vaciar caché de vueltas* borra los cálculos guardados en caché. Los CSV originales permanecen en la carpeta de trabajo. |
| `workbooks` | Vistas guardadas de Canales de telemetría. |
| `cars.json`, `car_info` | Datos personalizados de los coches, calibración y copias opcionales de los archivos exportados. Consulta [Datos del coche](#datos-del-coche). |
| `track_overlays.json` | Posición de la imagen guardada al calibrar el mapa. |
| `racing_lines`, `tracks` | Tablas de circuitos e imágenes opcionales. Un archivo local tiene prioridad sobre el incluido en la aplicación. Se admiten imágenes PNG, JPEG, TIFF y WebP. |
| `smx`, `knw` | En Análisis, un archivo del trazado en `smx`, como `BL1.pth` para Blackwood GP, tiene prioridad sobre los bordes incluidos. Una malla `.smx` local puede añadir el terreno. La trazada teórica usa los bordes de las tablas incluidas. Los archivos antiguos de `knw` están en desuso en el mapa. |
| `crew-chief` | Las cinco últimas versiones de cada perfil de Crew Chief que Studio ha cambiado. |
| `assistant` | Lo que Studio comparte con el asistente que conectes, incluidas las nueve últimas sesiones. *Desconectar* las borra. |
| `logs` | Mensajes de Studio y de la conexión del asistente, informes de errores y diagnósticos de cierres inesperados. |

En Linux, la ubicación habitual de los datos es
`~/.local/share/lfs-race-engineer`. En macOS es
`~/Library/Application Support/LFS Race Engineer`.

- Define `LFS_RACE_ENGINEER_HOME` para usar un perfil independiente.
  Su subcarpeta `captures` pasa a ser la carpeta de trabajo inicial.
  Las pruebas también utilizan esta opción.
- `LFS_RACE_ENGINEER_CACHE_MB` limita el tamaño de la caché de vueltas.
  El valor inicial es 512 MB. Se descartan primero las entradas que
  llevan más tiempo sin abrirse.

En el primer arranque, Studio migra los ajustes, las vistas guardadas y
las calibraciones de sus ubicaciones anteriores. Las actualizaciones
sustituyen los datos incluidos en `lfs_telemetry/data`. Guarda tus cambios
y archivos adicionales en el perfil.

## Archivos de captura

El CSV de una captura nativa comienza con la versión del esquema y una
línea de metadatos. Este ejemplo muestra el principio de la cabecera.

```text
# lfs-telemetry telemetry schema=1.1
# meta {"car":"XFG","complete":true,"created_utc":"2026-07-05T11:01:40Z","duration_s":106.36,"kind":"lap","lap_index":1,"lap_time_ms":106580,"samples":10637,"track":"BL1"}
time_ms,ang_vel_x,ang_vel_y,ang_vel_z,heading,pitch,roll,accel_x,...
```

La línea `# meta` indica el tipo de grabación y permite mostrar los
detalles en la lista de capturas sin leer todas las filas. Cada fila es
una muestra. `OutSim Delay 1` solicita 100 muestras por segundo. La
aceleración `accel_x/y/z` y la velocidad `vel_x/y/z` usan los ejes del
mapa. Las columnas de cada rueda empiezan por `wheel_RL_`, `wheel_RR_`,
`wheel_FL_` y `wheel_FR_`. Las columnas que empiezan por `ctx_` describen
el contexto de carrera.

Los archivos de vuelta siguen el patrón
`<stem>_<date>-<time>_<CAR>_<TRACK>_lapNN.csv`. Studio usa la hora de inicio
de la tanda y el coche y circuito registrados en cada vuelta. Si cambias
de coche o circuito durante la grabación, empieza otra tanda, con su propia
carpeta, y continúa la numeración de las vueltas. `_lap00` contiene el
tramo hasta el primer cruce de meta. Para guardar ese archivo y la vuelta
incompleta del final desde la línea de comandos, usa `--include-out-lap`.
Studio los solicita al grabar. Para comparar ritmos en condiciones
similares, elige vueltas lanzadas completas.

Al abrir una vuelta se calculan canales adicionales como la aceleración
en los ejes del coche, la velocidad respecto al suelo, el ángulo de
deriva, la transferencia de carga, el uso de la adherencia, las fuerzas
en cada neumático, la velocidad de los amortiguadores y la geometría del
circuito. El CSV original conserva las columnas grabadas.

## Datos del coche

Algunos cálculos, como la transferencia de carga y el aprovechamiento de
los neumáticos, dependen del modelo del coche. Studio determina cada
campo por separado. Una fuente posterior sustituye el valor anterior solo
cuando proporciona ese campo.

1. **Tabla integrada** (`stock`). Incluye los 20 coches de serie. Usa
   la masa total publicada más un piloto de 70 kg, sin combustible,
   y las ruedas motrices publicadas. La geometría, el reparto de peso
   y la adherencia máxima son estimaciones.
2. **Exportación de LFS** (`car_info`). Pulsa **O** en el garaje de LFS.
   Copia el archivo `CAR_info.bin` exportado desde la carpeta `data` del
   juego a `%LOCALAPPDATA%\LFS Race Engineer\car_info`. Crea la carpeta
   de destino si hace falta y conserva el nombre del archivo. Studio lee
   la copia para obtener masa, batalla, ancho de vías, altura del centro
   de gravedad, reparto de peso y ruedas motrices.
3. **Datos propios** (`user`). Añade únicamente los valores que quieras
   sustituir para cada coche en `%LOCALAPPDATA%\LFS Race Engineer\cars.json`.
   El ejemplo `lfs_telemetry/data/config/cars.example.json` documenta
   los campos.
4. **Calibración** (`calibration`). Detén la captura en directo para
   liberar sus puertos. Con el coche parado en pista, ejecuta
   `lfs-telemetry calibrate` para medir la masa y el reparto entre ejes.
   El resultado se guarda en el bloque `calibration` del coche
   correspondiente en `cars.json`. Haz una copia de seguridad antes
   de eliminar ese bloque para volver a usar las fuentes anteriores.

Los valores del ejemplo ilustran el formato del archivo.

```json
{
  "version": 2,
  "cars": {
    "XFG": { "mu_lat": 1.02 },
    "A1B2C3": { "mass_kg": 720, "wheelbase_m": 2.60, "driven": "RWD" }
  }
}
```

| Campo | Significado |
| --- | --- |
| `mass_kg` | Masa con piloto en kg |
| `wheelbase_m` | Distancia entre ejes en m |
| `track_front_m`, `track_rear_m` | Anchos de vía en m |
| `cg_height_m` | Altura del centro de gravedad sobre el suelo en m |
| `weight_dist_front` | Fracción del peso en el eje delantero, de 0 a 1 |
| `driven` | `RWD`, `FWD` o `AWD` |
| `mu_lat`, `mu_long` | Coeficientes máximos de adherencia lateral y longitudinal |
| `mu_lat_aero_k` | Aumento del agarre lateral por (m/s)² debido a la carga aerodinámica |
| `steer_torque_ref_nm` | Par de dirección que corresponde al máximo de respuesta de fuerza en N·m |

Usa el identificador comunicado por LFS, como `XFG` o los seis caracteres
de un mod. Se admiten mayúsculas y minúsculas. Si el coche es desconocido
se usan los valores de un monoplaza genérico. Puedes seguir grabando y
comparando vueltas. Interpreta como estimaciones los canales calculados
que dependen de los datos que faltan.

`lfs-telemetry calibrate --show` muestra los valores y las fuentes de los
coches de tu archivo. Studio anota en el registro cada campo incorrecto
y lo ignora. Si el propio archivo resulta ilegible, Studio sigue con las
demás fuentes y `calibrate` evita sobrescribirlo. Corrige el archivo y
vuelve a abrir la vuelta para usar los nuevos valores.

## Usar el paquete desde Python

`lfs_telemetry.telemetry` funciona con independencia de Studio y Qt.
Ejecuta estos ejemplos desde la raíz del repositorio con las vueltas
sintéticas incluidas.

```python
from lfs_telemetry.telemetry import LapTelemetry

lap = LapTelemetry.from_csv("assets/synthetic_BL1_FBM_lap01.csv")
print(lap.summary["car"], lap.summary["track"], lap.summary["lap_time_s"])

table = lap.enriched  # the columns of the file plus the derived channels
print(len(lap.raw.columns), "columns in the file,", len(table.columns), "with the derived ones")
print(table[["speed_ms", "ground_speed_ms", "accel_lat_mps2"]].describe())
```

```python
from lfs_telemetry.telemetry import LapComparison, LapTelemetry

reference = LapTelemetry.from_csv("assets/synthetic_BL1_FBM_lap01.csv")
other = LapTelemetry.from_csv("assets/synthetic_BL1_FBM_lap02.csv")

comparison = LapComparison.from_laps(reference, other)
print(f"lost {comparison.total_delta_s:+.3f} s over the lap")
print(comparison.channel("speed_ms").head())  # both laps at the same places of the track
```

La [guía de telemetría](src/lfs_telemetry/telemetry/README.md) incluye
ejemplos verificados con pruebas. La [guía de Studio](src/lfs_telemetry/studio/README.md)
explica la arquitectura de la aplicación de escritorio.

## Colaborar

[CONTRIBUTING.md](CONTRIBUTING.md), en inglés, recoge la estructura del
repositorio, los scripts y herramientas, las comprobaciones que hay que
pasar antes de un cambio, cómo se compila el instalador de Windows y cómo
se publica una versión. [CHANGELOG.md](CHANGELOG.md) lleva el historial
de cada versión.

## Limitaciones conocidas

- La línea discontinua del mapa es una guía geométrica independiente del
  coche y del piloto. Puede faltar si la tabla del circuito está
  incompleta. La estimación de velocidad de las tablas de circuito usa
  únicamente la adherencia.
- La precisión de los cálculos que dependen del coche está condicionada
  por los datos de entrada. Comprueba las unidades, los valores aplicados
  y el identificador del vehículo antes de interpretar un canal derivado.
- Usa LFS en ventana o en ventana sin bordes (`Full screen window 1`) para
  ver el overlay de escritorio. Los paneles de RV usan las coordenadas de
  SteamVR y son independientes del salpicadero virtual de LFS.
  Las pruebas automáticas simulan SteamVR.

## Licencia y créditos

F. Martinez Gamo (wuu en LFS, naiqun en CESAV) creó LFS Race Engineer inspirado por su experiencia como miembro de la comunidad [CESAV](https://www.cesav.es/) y del equipo [BRM](https://www.cesav.es/index.php?pid=6&team=46).

[JaumeAC](https://www.cesav.es/index.php?pid=37&piloto=2859) (BRM) · Piloto de pruebas y tester de la aplicación

El código se distribuye bajo la licencia [MIT](LICENSE) © 2025 F. Martinez
Gamo. Las imágenes de los circuitos pertenecen a los desarrolladores de
Live for Speed y quedan fuera de esa licencia. [CREDITS.md](CREDITS.md)
recoge el material de terceros, las bibliotecas incluidas y los proyectos
que sirvieron de inspiración.
