# LFS Race Engineer

[Read in English](README.md)

**Manuales de usuario** · [English](src/lfs_telemetry/data/docs/MANUAL.en.md) · [Español](src/lfs_telemetry/data/docs/MANUAL.es.md) · [Français](src/lfs_telemetry/data/docs/MANUAL.fr.md) · [Deutsch](src/lfs_telemetry/data/docs/MANUAL.de.md) · [Italiano](src/lfs_telemetry/data/docs/MANUAL.it.md) · [Português](src/lfs_telemetry/data/docs/MANUAL.pt.md) · [Русский](src/lfs_telemetry/data/docs/MANUAL.ru.md) · [简体中文](src/lfs_telemetry/data/docs/MANUAL.zh.md) · [Türkçe](src/lfs_telemetry/data/docs/MANUAL.tr.md)

Graba la telemetría de [Live for Speed](https://www.lfs.net/), compara
vueltas curva a curva y sigue la sesión desde el coche o desde otra
pantalla. Entra en una carrera como espectador en LFS y usa el
[Observador](#observador) para ver las posiciones, el mapa y las
comparaciones entre pilotos en directo sin conducir ni grabar vueltas.
**Studio** es la aplicación de escritorio. También puedes grabar,
convertir y analizar archivos desde la línea de comandos o con Python.

[Descargar para Windows de 64 bits](https://github.com/fermga/LFS-Race-Engineer/releases/latest) · [Instalación y actualizaciones](#el-instalador-de-windows)

| Para empezar | Primeros pasos |
| --- | --- |
| Revisar vueltas sin abrir LFS | [Prueba las dos vueltas de ejemplo](#comparar-dos-vueltas) o [importa una vuelta de una repetición](#importar-una-vuelta-de-una-repetición-de-lfs-raf). |
| Grabar una sesión | [Instala Studio](#instalar-y-abrir-la-aplicación), [conecta LFS](#configurar-lfs) y pulsa **CAPTURAR**. |
| Ver datos en directo mientras conduces | [Elige las capas del overlay](#overlay) e inicia la captura. Puedes desactivar la grabación de CSV. |
| Localizar coches en pista | Activa [el mapa y el tráfico](#mapa-y-tráfico-en-pista) para ver el circuito completo y los coches más próximos. |
| Seguir una sesión en directo o una repetición multijugador | Abre el [Observador](#observador) en modo *Espectador* para ver los tiempos públicos, el mapa y la [comparación de sectores](src/lfs_telemetry/data/docs/MANUAL.es.md#124-comparar-sectores-en-directo). |
| Compartir tu telemetría con un ingeniero | Inicia la captura y elige [Ingeniero de carrera](src/lfs_telemetry/data/docs/MANUAL.es.md#ingeniero-de-carrera). Comparte en la red local o [invita a alguien por Internet](src/lfs_telemetry/data/docs/MANUAL.es.md#compartir-por-internet). |

Consulta *Ayuda → Acerca de* para identificar tu compilación y
[CHANGELOG.md](CHANGELOG.md) para ver los cambios de cada versión.

Studio y el instalador de Windows están disponibles en español, inglés,
francés, alemán, italiano, portugués, ruso, chino simplificado y turco. Selecciona *Ver → Idioma*
y reinicia la aplicación para cambiar de idioma. **Mayús+F1** abre el
manual en el idioma activo. **F1** abre la guía de canales con las unidades
y las indicaciones para interpretar cada señal.

En [Personalización](src/lfs_telemetry/data/docs/MANUAL.es.md#143-personalización)
puedes elegir entre trece skins para Studio o hacer el tuyo, alternar entre el modo claro
y el oscuro o sustituir el logotipo de Live for Speed de la barra de
menús por tu propia imagen.
El Observador refleja los cambios de skin y modo sin recargar la página,
y enseña en su cabecera la imagen de la barra de menús a cualquiera que
abra la página.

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
- [Importar una vuelta de una repetición de LFS (RAF)](#importar-una-vuelta-de-una-repetición-de-lfs-raf)
- [Usar el paquete desde Python](#usar-el-paquete-desde-python)
- [Estructura del repositorio](#estructura-del-repositorio)
- [Scripts y herramientas](#scripts-y-herramientas)
- [Desarrollo](#desarrollo)
- [Compilar el instalador de Windows](#compilar-el-instalador-de-windows)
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

### Cinco paneles

| Panel | Controles |
| --- | --- |
| Capturas | Haz clic en el selector de vueltas de arriba a la izquierda o pulsa **Ctrl+L**. Haz clic en una fila, marca varias casillas o filtra y selecciona los archivos visibles. Usa *Fijar* para dejar la lista abierta a la izquierda. |
| Canales | En *Canales de telemetría*, busca por nombre, grupo, identificador del CSV o unidad. Filtra por disponibilidad o selección y compara valores en el cursor. |
| Mapa del circuito | Las líneas continuas corresponden a vueltas grabadas. *Capas → Trazada teórica* añade una línea blanca discontinua, la más suave que mantiene el coche entero dentro de la pista. Reproduce las vueltas a la vez. La escala de colores queda debajo del mapa. |
| Altimetría | Perfil de altura, curvas numeradas, líneas de sector y cambios de rasante sin visibilidad. Una malla local opcional añade terreno, superficie y peralte. |
| Registro de captura | Abre *Ver → Registro de captura* para consultar los mensajes de conexión, las vueltas guardadas y los avisos. |

Usa *Ver → Restablecer disposición* para recuperar la distribución inicial
de los paneles.

Análisis, Observador y el overlay usan la misma geometría para 95
trazados. Una guía gris muestra el recorrido de boxes
en 83 de ellos, 16 con dos ramales. La anchura puede variar a lo largo de la
vuelta y cada borde puede quedar a distinta distancia del trazado de
referencia. Los bordes sirven de guía visual. El mapa no reproduce con
exactitud los pianos ni los límites de colisión.

La imagen aérea calibrada se muestra por defecto al 35 % de opacidad
cuando está disponible. Al seguir un coche en Observador, la opacidad sube
al 68 % para distinguir el asfalto cercano. Para ocultarla o recuperarla, usa *Capas →
Imagen aérea* en Análisis o en cualquier mapa de Observador. LA carece de
imagen y en KY8 y KY8R solo cubre parte del
trazado. Si la imagen no carga, el mapa sigue funcionando. Observador
solo comparte la imagen incluida con la aplicación. Tus propias imágenes
de circuitos se quedan en tu PC.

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

Antes de actualizar, cierra Studio. Ejecuta el instalador para tu usuario
o para todos. El acceso directo del escritorio y la asociación de archivos
CSV son opcionales. Abre **LFS Race Engineer** desde el menú Inicio.
Los accesos directos del mismo grupo abren los archivos README en inglés y español.
Para leer el manual en el idioma seleccionado, pulsa **Mayús+F1** en Studio.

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
`Documents\LFS Race Engineer`.

## Configurar LFS

En la barra de menús de Studio, abre *Configurar LFS…* junto a
*Personalización*. Si quieres cambiar los puertos, pulsa *Ajustes de
captura…* en esa ventana.

**Piloto o ingeniero en un solo PC con Windows**

1. Detén la captura y cierra LFS. En *Piloto / Ingeniero → Automático*
   (la opción predeterminada), pulsa *Elegir carpeta de LFS…* y selecciona
   la que contiene `LFS.exe` y `cfg.txt`. Studio comprueba el archivo a
   petición tuya. Al arrancar no busca el juego.
2. Revisa las diferencias resaltadas. Si hay cambios pendientes, pulsa
   *Aplicar cambios* y confirma. Studio solo ajusta OutSim y OutGauge,
   usa los puertos actuales y bloquea la escritura si detecta conflictos.
3. Cuando los ajustes coincidan, pulsa *Iniciar LFS con InSim*. Así se
   activa InSim sin aplicar las opciones de pantalla de Espectador.
   Si mantienes los mismos puertos UDP, podrás usar este botón en los
   siguientes inicios. Studio recuerda la carpeta comprobada en tu perfil
   y arranca el juego sin volver a leer `cfg.txt`.

Antes de iniciar el juego, en *Modo de pantalla* puedes dejar *Según LFS*
o elegir *En ventana* o *Pantalla completa*. La captura y el uso compartido
se activan por separado.

Los cambios se conservan. Para revisarlos, cierra LFS y pulsa *Actualizar*.
Si quieres revertir el último cambio de esa instalación, pulsa *Deshacer*
y confirma. Para ello, Studio guarda solo los ajustes afectados en tu
perfil local.

**Espectador.** Para seguir el cronometraje basta con InSim. El
[inicio como espectador en Windows](#observador) lo activa por ti. Si
abres LFS a mano, usa el comando del chat que se explica más abajo.

**Configuración manual.** Elige *Manual* si prefieres editar el archivo.
Si InSim está en otro equipo o usas otro sistema operativo, verás estos
pasos directamente. Cierra LFS y haz una copia de seguridad de `cfg.txt`.
Pulsa *Copiar líneas para cfg.txt*, sustituye solo las entradas de OutSim
y OutGauge en un editor de texto y guarda. Deja una línea por ajuste.
Si usas dos equipos, cambia las IP según el apartado [Otras conexiones](#otras-conexiones).
Estos son los valores iniciales para un solo ordenador.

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

En un solo PC, copia del archivo guardado solo las líneas de OutSim y
OutGauge y pulsa *Comprobar líneas copiadas* en *Piloto / Ingeniero*.
Studio compara esas líneas con la configuración para un solo ordenador
y señala entradas ausentes, repetidas o distintas sin guardar el texto.

**Inicio manual de LFS.** Elige *Copiar comando de
InSim*. En LFS pulsa **T**, pega `/insim 29999` o el comando con el puerto
que hayas elegido y pulsa **Intro**. El comando de InSim se introduce
en el chat del juego. No lo añadas a `cfg.txt`.

**Comprueba la conexión y la grabación.** El indicador verde de la
barra de captura confirma la conexión con InSim. Pulsa **CAPTURAR**,
selecciona la vista del piloto o una vista personalizada y conduce.
Cambia de vista con **V** en LFS. Comprueba que aumenta el contador de
muestras. Cruza la meta dos veces para grabar una vuelta lanzada completa
y pulsa **DETENER**. Si solo quieres ver datos en directo, marca
*Solo overlay (sin grabar CSV)* en *Ajustes de captura…* antes de empezar.

### Otras conexiones

- **Cambio de puertos.** Si cambias un puerto UDP, cierra LFS y repite la
  configuración con los puertos nuevos. Si cambias el de InSim, usa el
  nuevo comando del chat o inicia LFS con InSim desde Studio.
- **Otros programas.** *Ajustes de captura… → Compartir con otros
  programas* reenvía la telemetría a Crew Chief, SimHub u otros
  destinos. Studio también abre Crew Chief con LFS elegido al empezar
  una captura, y en la pestaña *Crew Chief* eliges qué te dice. Con LFS
  en el mismo PC no hace falta cambiar puertos. Si un programa necesita
  el puerto de la captura, asigna otro a la captura. Por ejemplo, si LFS
  envía OutSim al puerto 30002, puedes reenviarlo al 30000 con
  `--outsim-port 30002 --forward-outsim 30000`. Repite la opción de
  reenvío si necesitas varios destinos. `--forward-outgauge` funciona
  igual. El reenvío solo funciona durante una captura.
- **Dos ordenadores.** Los valores iniciales usan `127.0.0.1`. En el
  `cfg.txt` del equipo con LFS, cambia `OutSim IP` y `OutGauge IP` a la
  dirección del equipo que va a capturar. En Studio indica la dirección
  del ordenador con LFS en *Host de InSim*. La captura escuchará en
  todas las interfaces. En la línea de comandos puedes elegir una
  dirección local con `--bind-host`.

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

Para mantener la misma referencia por coche y circuito, haz clic con el
botón derecho en una vuelta completa y elige *Usar como vuelta de
referencia*. Una estrella la identifica. Elige *Dejar de usarla como vuelta
de referencia* para volver al orden de selección. La referencia fija
participa en la comparación aunque su casilla esté desmarcada. *Tanda*
y *Sectores* usan solo las vueltas seleccionadas.

Cuando una comparación necesita cuatro archivos o más, incluida la
referencia, Studio muestra el progreso de carga. El mapa puede empezar
a dibujarse mientras las gráficas y las exportaciones esperan a que se
complete la selección. Puedes cambiar de selección durante la carga.
Los archivos que hayan dado error se omiten.

## Conducción en directo y Observador

Inicia la captura para las capas de pilotaje y el ingeniero de carrera,
incluso en modo de solo overlay. Como espectador también puedes seguir
los tiempos directamente por InSim.

### Overlay

Para dirigir la cámara, entra como espectador en una sesión en directo
o abre una repetición multijugador (`.mpr`) en LFS en este equipo.
Activa InSim local, detén la captura si la hay y marca
[Realización](src/lfs_telemetry/data/docs/MANUAL.es.md#109-realización)
en *Overlay*. Este panel de escritorio funciona sin navegador y empieza
en *TV* por defecto. Puedes elegir
entre *TV*, *Cabina*, *Persecución* y *Aérea* en cualquier momento.
Studio conserva la vista que elijas al cambiar de piloto. Debajo,
*Planos* tiene cuatro propios de Studio: *Frontal*, *Lateral* y *Rasante*
viajan con el coche, y *Pista* lo enseña desde cámaras junto al asfalto.

Elige un piloto, pulsa *Líder* o usa *Ver* junto a un aviso. Los avisos siguen
el orden de la clasificación. *En cámara* marca al piloto confirmado
por LFS. Con ↑ y ↓ pasas al piloto de delante o de detrás en la
clasificación sin cambiar de vista. *Auto* se activa al abrir este panel
o compartir el vídeo de espectador desde Studio. En carrera
da preferencia a los incidentes y las luchas, y dice debajo de los
avisos por qué enseña un coche. Elegir piloto o vista a mano, o pausar,
lo apaga. Pulsa *Auto* para reanudarlo. Abrir solo los tiempos deja la
cámara como estaba.

En *Panel LFS* puedes elegir *Gomas (F9)*, *Averías (F10)*, *Alternar*
o *Apagar*. El enlace de control de la red local ofrece los mismos mandos.
Estos paneles se ven en LFS y en el vídeo de todos los espectadores.
Con la repetición en pausa, el panel de escritorio también ofrece *Skins…*
para recargar la carrera en ese punto y pedir a LFS las skins que faltan.
Las de alta resolución pueden consumir créditos de LFS.

Selecciona un módulo en *Overlay* para ver la previsualización y sus
ajustes. Activa los que necesites, coloca las ventanas, ajusta su tamaño
y bloquea la disposición. Usa LFS en ventana o en ventana sin bordes.
La pantalla completa exclusiva puede ocultar los módulos.

Tras pulsar *Marcar todas* o *Desmarcar todas*, usa *Recuperar selección*
para volver a las capas anteriores, incluso si reinicias Studio. Con la
*Opacidad del fondo* al 0 % verás las cifras y los símbolos sin el fondo
del panel.

Puedes colocar cualquier ventana antes de iniciar la captura. Hasta que
lleguen datos se ve atenuada y muestra *SIN DATOS*. Las ventanas usan letras
dibujadas para esta aplicación al estilo de las que muestra LFS mientras
conduces.

| Grupo | Guía para el piloto |
| --- | --- |
| Tiempos | *Luces de delta* y *Luces de delta de velocidad* comparan tu tiempo y tu velocidad en ese punto con tu mejor vuelta de la sesión en directo. *Aguja de delta* y *Aguja de delta de velocidad* muestran lo mismo con una aguja. *Ritmo* dibuja tus últimas diez vueltas enteras y, en carrera, las de los coches un puesto por delante y por detrás. *Información de sesión* alterna entre un resumen compacto y la clasificación. *Diferencia delante* y *Diferencia detrás* se refieren a los coches contiguos en la clasificación. |
| Coche | Consulta marcha, RPM, velocidad, porcentaje y vueltas estimadas de combustible, agarre y aceleración. *Luces de cambio* es una fila de luces que se encienden con las revoluciones, y las dos del final parpadean cuando toca subir de marcha. Puedes ver las RPM y la velocidad en cifras, en las esferas *Cuentarrevoluciones* y *Velocímetro*, o de las dos formas. *Agarre* muestra los cuatro neumáticos desde arriba. Cada uno se vacía según se adhiere menos parte de su huella y se enciende entero con una señal cuando se bloquea, patina o desliza. *Tendencia de agarre* dibuja cuánto agarre le quedó a cada neumático en tus diez últimas vueltas enteras, con la media de los cuatro. *Pedales y dirección* muestra los tres pedales y el volante, y *Medidor de g* un punto que va hacia donde los neumáticos empujan el coche. |
| Carrera | *Radar* cubre los 360° alrededor del coche y enciende una luz en el lado por el que se acerca otro. *Tráfico en pista* y *Mapa del circuito* ayudan a buscar un hueco. *Círculo de carrera* pone todos los coches alrededor de la vuelta, en un círculo, para calcular entre qué coches te dejaría una parada en boxes. *Trazada teórica* gira la pista bajo tu coche, con la trazada dibujada. *Banderas* tiene dos luces piloto que se encienden con las banderas azules y amarillas. *Limitador de boxes* se mantiene visible mientras esté marcada la casilla. Su piloto naranja se enciende con el limitador activo. En pista, con el limitador apagado, solo muestra *LIMITADOR APAGADO* y el límite de velocidad de boxes. En la calle de boxes o con el limitador activo añade tu velocidad, la diferencia y un aviso si vas demasiado rápido. |

### Mapa y tráfico en pista

En *Overlay → Carrera*, pulsa el nombre de una capa para probarla con
datos de ejemplo y marca su casilla para verla sobre LFS. Estas capas
necesitan posiciones de InSim y un trazado reconocido.

- *Mapa del circuito* viene desactivado. Puedes moverlo y cambiar su
  tamaño. El overlay usa un fondo liso. Tu flecha siempre es verde.
  Consulta la [leyenda del mapa](src/lfs_telemetry/data/docs/MANUAL.es.md#108-mapa-en-directo-y-colores).
- *Tráfico en pista* deja tu flecha en el centro de un tramo de pista y
  muestra hasta tres coches delante y tres detrás, por distancia en metros
  siguiendo el circuito. Incluye a los doblados y omite a quienes están en
  boxes. Un coche a 12 m puede estar a una vuelta de ti en la clasificación.
- *Trazada teórica* enciende una luz en el lado en que está la trazada
  cuando no pasa bajo tu coche, y te dice qué parte de cada vuelta haces
  sobre ella. Marca la meta, el final de cada sector y la calle de boxes.
  Consulta
  [la trazada bajo tu coche](src/lfs_telemetry/data/docs/MANUAL.es.md#la-trazada-bajo-tu-coche).

### SteamVR

En Windows, conecta el visor, abre SteamVR y marca
*Overlay → Pantalla y RV → Duplicar en SteamVR*. Los paneles permanecen
en su sitio al girar la cabeza. Para alinearlos con tu postura de
conducción, pulsa *Fijar aquí (3 s)* y mira al frente con la cabeza
nivelada. Vuelve a pulsar durante la cuenta atrás para cancelar.

Elige *Colocar en RV…* en una capa para moverla en el diagrama o ajustar
su distancia, ángulos y anchura. Studio guarda estos ajustes incluso con
SteamVR cerrado. La distribución del escritorio se mantiene aparte.
Consulta la [guía de RV](src/lfs_telemetry/data/docs/MANUAL.es.md#11-duplicar-el-overlay-en-rv).

### Observador

En Studio, abre *Observador*, activa la página y pulsa *Abrir en el
navegador*. Si abriste LFS a mano, [activa InSim](#configurar-lfs) en el
chat. Con LFS cerrado en Windows, puedes
[iniciar LFS como espectador](src/lfs_telemetry/data/docs/MANUAL.es.md#inicio-como-espectador-en-windows)
desde Studio. Así se activa InSim automáticamente. Los cambios de pedales
y retrovisor son temporales. Desmarca ambas opciones antes de iniciar
el juego si quieres dejar `cfg.txt` intacto.

| Modo | Para qué sirve | Qué necesitas |
| --- | --- | --- |
| [Espectador](src/lfs_telemetry/data/docs/MANUAL.es.md#espectador) | Tiempos públicos, clasificación y mapa en directo o en repeticiones multijugador. También puedes usarlo mientras pilotas. | Basta con InSim. Para controlar la cámara como espectador, deja la captura parada. |
| [Ingeniero de carrera](src/lfs_telemetry/data/docs/MANUAL.es.md#ingeniero-de-carrera) | Telemetría de tu coche en directo en un cuadro de mandos con los instrumentos del overlay: esferas, pedales, agarre y su tendencia, temperatura de los neumáticos por sector, combustible, tráfico en pista, círculo de carrera, radar, trazada teórica y ritmo. Añade las diferencias en carrera y los pilotos que sigues. Una segunda vista, *Vueltas*, lista [las vueltas de la sesión](src/lfs_telemetry/data/docs/MANUAL.es.md#126-vueltas-de-la-sesión) y compara dos de ellas, o una con la mejor vuelta de otro coche, en el mapa, en las gráficas y curva a curva. La página solo las enseña: no tiene forma de guardar una vuelta. | Inicia la captura en el PC del piloto. También sirve el modo de solo overlay. Elige este modo cuando Studio identifique al piloto local en pista. |

#### Elegir a quién seguir

- **Localizar un coche.** Pulsa una fila o una flecha para destacar al
  piloto en la clasificación y en el mapa. Otro clic o Esc quita la marca.
- **Seguir a cuatro pilotos.** Haz clic derecho sobre un piloto, o mantén
  el dedo sobre él en una pantalla táctil, y elige una letra de la A a la D.
  Su [ficha](src/lfs_telemetry/data/docs/MANUAL.es.md#125-seguimiento), debajo de la clasificación, muestra
  diferencias, vueltas y sectores. Los tiempos
  atenuados corresponden a la vuelta anterior. Consulta las
  [referencias de cada sesión](src/lfs_telemetry/data/docs/MANUAL.es.md#124-comparar-sectores-en-directo).
  En *Ingeniero de carrera* esas fichas aparecen también junto a la telemetría.
- **Seguir un coche en el mapa.** Elige *Seguir en el mapa* para verlo
  de cerca o *Mapa global* para ver todo el circuito. Ajusta el zoom con
  + y −, con la rueda o con dos dedos. Restablecer el zoom conserva
  el seguimiento del piloto. Cada navegador
  tiene sus fichas y su [propio seguimiento](src/lfs_telemetry/data/docs/MANUAL.es.md#seguir-un-coche-en-el-mapa).
  [Acciones](src/lfs_telemetry/data/docs/MANUAL.es.md#consultar-las-acciones) recoge incidentes, paradas, relevos
  y otros sucesos recientes.
- **Cambiar la imagen compartida.** En *Espectador*, detén la captura.
  Si estás como espectador en LFS o ves una repetición multijugador,
  usa *Realización* en Studio o en la página de este PC para elegir piloto
  y vista. Todos ven la misma imagen. El mapa y las fichas mantienen sus
  selecciones. El ingeniero ve la ventana del piloto y no puede mover la
  cámara.

#### Conectar otro dispositivo

En el PC del juego basta con *Abrir en el navegador*. Si el acceso por red
local está desmarcado, el vídeo compartido se conecta solo.
Para otro dispositivo, elige una de estas opciones. **El código se introduce
en un sitio distinto según la conexión.**

| Conexión | Dónde aparece el código | Quién lo introduce |
| --- | --- | --- |
| [Red local](src/lfs_telemetry/data/docs/MANUAL.es.md#compartir-la-página) | Los tiempos se ven sin código. Para el [vídeo local](src/lfs_telemetry/data/docs/MANUAL.es.md#compartir-vídeo-en-directo), pulsa *Compartir vídeo de LFS* en Studio y verás seis cifras. | El espectador las introduce en su navegador, en *Sesión → Conectar*. Tiene cinco minutos. El código sirve una vez para un dispositivo. |
| [Invitación por Internet](src/lfs_telemetry/data/docs/MANUAL.es.md#compartir-por-internet) | El invitado abre tu enlace privado y pulsa *Solicitar acceso*. Su navegador muestra seis cifras. | El invitado te dice las cifras. Tú las introduces en Studio y pulsas *Autorizar* en un máximo de dos minutos, antes de que caduque el enlace. |

**En una red local de confianza**, marca *Permitir el acceso desde mi red
local* y abre en el otro dispositivo la dirección de red que muestra Studio.
`127.0.0.1` solo funciona en el PC anfitrión. Cualquiera que pueda abrir
la página local puede consultar los datos que compartas, incluidas la
telemetría del ingeniero y las vueltas. La página usa HTTP sin cifrar.
Desactiva el
acceso al terminar. Studio recuerda esta opción.

**Por Internet desde Windows**, detén el vídeo local y desmarca el acceso por red local.
Abre *Compartir por Internet*, elige el ejecutable oficial de `cloudflared`
y decide si quieres incluir el vídeo en directo y el sonido del juego.
Con la captura activa e InSim conectado puedes invitar a tu ingeniero
desde el garaje. Un ingeniero solo ve tus vueltas mientras mantengas
marcada *Permitir que este ingeniero vea mis vueltas* para ese dispositivo.

1. Pulsa *Crear enlace privado*. Espera a que aparezca la dirección en
   el paso 2 y envíala por mensaje privado. El enlace caduca a los diez
   minutos si nadie se conecta. Confirma el código como indica la tabla.
2. Para conectar otro navegador, pulsa *Añadir dispositivo* una vez
   conectado el primero. Usa el mismo enlace y autoriza el código del
   segundo navegador.
3. *Desconectar* retira el acceso a un dispositivo. *Dejar de compartir*
   lo retira a todos. Cerrar la pestaña conserva la autorización durante
   la sesión.

Cloudflare gestiona la página, los datos compartidos y la negociación de
la conexión. El túnel temporal no garantiza disponibilidad. El vídeo y el
audio llegan directamente a cada invitado mediante WebRTC. El anfitrión y
cada invitado pueden ver la IP pública del otro. Necesitas ancho de banda de
subida para cada transmisión. Si la red bloquea el vídeo, los tiempos y la
telemetría pueden seguir funcionando.

#### Autorizar los controles por separado

El enlace normal empieza en modo de solo lectura. Da permiso únicamente
a personas de confianza.

- **[Realización](src/lfs_telemetry/data/docs/MANUAL.es.md#compartir-el-control-de-la-cámara).** En el PC del juego,
  *Abrir en el navegador* trae la página con estos mandos listos. Un operador
  de tu red necesita *Copiar enlace de control*. Un invitado por Internet
  también puede elegir piloto y cámara, y puedes marcar ese permiso antes de
  crear el enlace. El modo automático, los controles de repetición, los
  paneles de LFS y la descarga de skins quedan fuera.
- **[Próxima parada](src/lfs_telemetry/data/docs/MANUAL.es.md#próxima-parada-f12).** El piloto puede autorizar al
  ingeniero a configurar combustible, neumáticos, reparaciones y otras
  opciones de F12. El ingeniero revisa y confirma cada orden. El piloto
  decide cuándo entrar. El enlace de control local sirve para una parada.
  En carrera, un dispositivo autorizado por Internet puede gestionar varias.
  El permiso se suspende en boxes o al ceder el volante y se recupera al
  volver a pista con el mismo piloto, coche y carrera. Si retiras el permiso,
  LFS conserva las órdenes ya enviadas.

#### Ver el vídeo o repetir una acción

El vídeo es opcional. En Windows, deja LFS en ventana o a pantalla completa
sin bordes. Si pilotas, elige la cabina. El invitado ve todo lo que aparece
dentro de la ventana del juego, incluidos menús y chat. El overlay del
piloto usa ventanas independientes y queda en privado. Al compartir vídeo
en *Espectador* desde Studio se activa *Auto*. El Observador no dibuja
nada sobre la imagen salvo que quien mira encienda los *Rótulos* del
Monitor en su navegador.

- El [reproductor](src/lfs_telemetry/data/docs/MANUAL.es.md#usar-el-reproductor) empieza silenciado. Pulsa
  *Activar sonido* si se comparte el audio. El piloto seguirá oyendo el
  juego. Consulta la resolución recibida en *Ampliar* si eres espectador o
  en *Piloto* si ayudas al piloto. El objetivo es hasta 1080p a 30 FPS.
  Studio puede reducir la calidad según la carga. *Detener vídeo* mantiene
  los tiempos y la telemetría.
- Para revisar hasta tres minutos de una **sesión en directo** en el PC
  del juego, usa el [selector de ventanas](src/lfs_telemetry/data/docs/MANUAL.es.md#elegir-la-ventana-en-el-navegador)
  de un navegador compatible en modo *Espectador*. Solo retroceden tu
  imagen y tus tiempos locales. Los demás espectadores siguen viendo el directo.
- En una **repetición multijugador**, si un operador local autorizado
  pausa o mueve la reproducción, el cambio se aplica en LFS y lo ven
  todos los que siguen la transmisión.

## Solución de problemas

| Síntoma | Comprobación |
| --- | --- |
| Indicador rojo sin muestras | El rojo indica que la grabadora está conectada por InSim. Revisa la cámara, los dos puertos UDP y `OutSim Opts 1ff`, y circula a más de 3 m/s. Cierra otros programas que usen el mismo puerto o configura el reenvío. |
| Faltan datos de ruedas o la comparación por distancia | Revisa `OutSim Opts 1ff` en LFS y el formato de paquete que espera la captura. El paquete básico de 64 bytes carece de datos por rueda, mandos del piloto, par de dirección y distancia de vuelta. Usa el eje de tiempo con archivos sin distancia. |
| Faltan vueltas | Comprueba la carpeta de trabajo y el filtro de búsqueda. Actualiza con **F5**. Confirma que el modo de solo overlay estaba desactivado al grabar. Una gráfica exportada es un informe independiente de la captura. |
| La vista en directo está vacía | Inicia la captura, comprueba que el coche esté en movimiento y consulta el registro de captura. Prueba el overlay con *Marcha* y *Velocidad*. Las luces de *Banderas* solo se encienden si LFS muestra una bandera azul o amarilla. |
| Faltan tiempos o diferencias en el Observador | Comprueba qué [referencia usa la sesión](src/lfs_telemetry/data/docs/MANUAL.es.md#124-comparar-sectores-en-directo). Tras un relevo o un paso por boxes, la media de ritmo requiere tres vueltas cronometradas consecutivas. |
| Cambia la posición de los paneles al actualizar | En el primer arranque con la distribución anterior, que dividía la columna del mapa, Studio conserva el tamaño y la posición de la ventana y la visibilidad del registro de captura. Abre el mapa a la derecha. *Ver → Restablecer disposición* recupera la distribución inicial de esta versión. |
| Studio se cierra de forma inesperada | Consulta *Ayuda → Acerca de* si puedes abrir la ventana. Revisa `logs\studio.log` y, si ha fallado una biblioteca nativa, `logs\studio-crash.log` en la [carpeta de datos](#dónde-se-guardan-los-datos). Anota la compilación y la última acción. Oculta los datos privados antes de compartir un extracto. |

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
vuelta en un CSV de vuelta. Consulta [Importar una vuelta](#importar-una-vuelta-de-una-repetición-de-lfs-raf).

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
  logs\studio.log
  logs\studio-crash.log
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
| `logs` | Mensajes de Studio, informes de errores y diagnósticos de cierres inesperados. |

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

## Importar una vuelta de una repetición de LFS (RAF)

Abre la repetición en LFS y elige el piloto. Durante la vuelta anterior
a la que te interesa, pulsa **Esc** y selecciona *Output lap data*.
LFS guarda la siguiente vuelta de meta a meta en `data\raf\<name>.raf`.
Copia el archivo fuera de la carpeta del juego antes de importarlo.

Elige esa copia en *Archivo → Importar RAF…*. Studio la convierte en un
CSV de vuelta en `<workspace>\<TRACK>\<CAR>\<name>\` y muestra una ventana
de progreso con la opción de cancelar. `lfs-telemetry raf-import` escribe
junto a la copia salvo que especifiques `--out-dir`. En ambos casos la
frecuencia predeterminada es de 100 muestras por segundo.

Un RAF carece de datos de combustible, temperaturas, testigos del cuadro,
par de dirección, relación de deslizamiento, ángulo de deriva de la rueda
e indicadores de contacto de las ruedas con el suelo. Esos campos quedan
vacíos. La velocidad se mide respecto al suelo.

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

## Estructura del repositorio

```text
src/lfs_telemetry/
  cli/
  capture/
  telemetry/
    protocol/
    track/
  studio/
    widgets/
    charts/
    models/
    vr/
  app/
  data/
    racing_lines/
    tracks/
    config/
    docs/
    fonts/
  lfs_config.py
  lfs_paths.py
  user_dirs.py
  app_paths.py
  signs.py
tests/
scripts/
tools/
assets/
installer/
requirements/
```

| Ruta | Función |
| --- | --- |
| `cli`, `capture` | Comandos, detección de vueltas, escritura de CSV y datos en directo. |
| `telemetry` | Formato de paquetes y cliente InSim en `protocol`, geometría de los circuitos en `track`, análisis de vueltas y tandas, comparaciones, sectores y canales. |
| `studio` | Interfaz en PySide6. Los componentes incluyen páginas de análisis, diálogos y módulos del overlay. Las gráficas usan pyqtgraph. Los modelos gestionan el índice, la selección y la carga. La duplicación en RV usa SteamVR. |
| `app` | Proceso de captura compartido, vueltas cargadas, servidor y página web del observador. |
| `data` | Tablas de circuitos y manifiesto, imágenes, ejemplos de configuración, manuales en los nueve idiomas y las tipografías. |
| `lfs_config.py`, `lfs_paths.py` | Instrucciones de conexión manual y ajustes de la aplicación. |
| `user_dirs.py`, `app_paths.py` | Perfil de usuario y recursos del paquete, respectivamente. |
| `signs.py` | Trazos de los signos, la flecha de un coche, los neumáticos, los pedales y el volante que dibujan tanto el overlay como el Observador, con los pasos de las luces, las medidas de las esferas y las escalas que comparten. |
| `tests`, `assets` | Pruebas automáticas, dos vueltas sintéticas y el icono. |
| `scripts`, `tools` | Compilación, diagnóstico, informes y generación de muestras. |
| `installer`, `requirements` | Script de Inno Setup, dependencias fijadas para compilar y versiones mínimas admitidas. |

## Scripts y herramientas

Estas utilidades se ejecutan desde el código fuente. Para los scripts que
dibujan gráficas, instala matplotlib con `pip install -e ".[scripts]"`.
Prueba `python scripts/motec_view.py assets/synthetic_BL1_FBM_lap01.csv`
desde la raíz del repositorio.

- Para comprobar la conexión, detén la captura antes de ejecutar
  `sniff_udp.py` para contar paquetes o `live_inspect.py` para ver los
  valores decodificados.
- Para revisar vueltas, `motec_view.py` y `wheel_view.py` dibujan gráficas.
  `full_lap_plots.py` guarda imágenes y `full_lap_report.py` genera
  estadísticas por canal. `synth_stint_v2.py` crea vueltas sintéticas.
- Para los circuitos, `track_view.py` y `racing_line_view.py` trabajan con
  copias de los archivos de pista. `convert_track_images.py` genera
  imágenes WebP.
- Para los colores que comparten un mapa o una gráfica, `colour_palette.py`
  mide cuánto se parecen y ajusta los tonos para separarlos.
- Usa `build.ps1` para empaquetar la aplicación. Ejecuta
  `test_installer.ps1` solo en un equipo de pruebas de Windows que
  puedas restaurar, ya que instala y desinstala programas reales.

<!-- BEGIN scripts -->
| Archivo | Entrada | Resultado |
| --- | --- | --- |
| `scripts/build.ps1` | El proyecto y el entorno de compilación | Genera y prueba la aplicación empaquetada en `dist\`. Con `-Installer` crea también el instalador en `installer\Output\`. |
| `scripts/convert_track_images.py` | Imágenes que Qt pueda leer (TIFF, PNG, JPEG) | Las convierte a WebP. La carpeta de destino inicial es `data/tracks` dentro del paquete. |
| `scripts/live_inspect.py` | OutSim y OutGauge de LFS en ejecución, e InSim al añadir `--insim` | Actualiza en pantalla los datos recibidos cuatro veces por segundo. |
| `scripts/motec_view.py` | CSV de una vuelta | Muestra tres figuras con las señales, el diagrama G-G y el mapa. Con `--output` las guarda como PNG. |
| `scripts/pyi_hooks/hook-pyqtgraph.py` | PyInstaller lo carga al compilar | Determina qué módulos de pyqtgraph se incluyen en el paquete. |
| `scripts/racing_line_view.py` | Copias de archivos `.pth` y `.knw` del circuito | Genera las tablas `<TRACK>_racing.csv`, el resumen, el manifiesto y un PNG por circuito salvo que se use `--no-png`. |
| `scripts/sniff_udp.py` | Ambos puertos UDP sin depender del paquete | Muestra cada segundo el número y tamaño de los datagramas recibidos. |
| `scripts/test_installer.ps1` | Un instalador y, opcionalmente, el de la versión anterior | En un equipo de pruebas desechable instala, ejecuta, actualiza y desinstala la aplicación. Informa de los fallos en cualquiera de los pasos. |
| `scripts/third_party_notices.py` | Licencias de las bibliotecas del entorno de compilación | Escribe `THIRD_PARTY_NOTICES.txt` en la ruta indicada. |
| `scripts/track_view.py` | Copias de archivos `.pth` de los circuitos | Genera en `tracks/` un PNG general por circuito y un CSV con una fila por nodo. |
| `scripts/wheel_view.py` | CSV de una vuelta | Muestra tres figuras por rueda con datos de neumáticos, uso de la adherencia y balance. Con `--output` las guarda como PNG. |
| `tools/colour_palette.py` | Un archivo de paleta de `tools/palettes`, como `map_arrows.json`, `grip_layer.json` o `lamps.json` | Muestra qué pares de colores se parecen más, también para personas daltónicas. Con `--tune` busca los tonos que mejor los separan. |
| `tools/full_lap_plots.py` | CSV de una vuelta | Guarda nueve gráficas PNG en la carpeta indicada. |
| `tools/full_lap_report.py` | CSV de una vuelta | Genera un informe Markdown y un archivo JSON con el intervalo de valores de cada canal. |
| `tools/race_fonts.py` | Nada: las letras se dibujan en el propio script, que necesita fonttools y skia-pathops | Genera en la carpeta indicada las dos tipografías del overlay y de la skin LFS. |
| `tools/synth_stint_v2.py` | Una tabla de circuito y un código de coche | Genera vueltas sintéticas en formato de captura, como las dos de `assets/`. |
| `tools/vulture_allowlist.py` | Vulture lo lee junto al código fuente | Documenta los nombres que Vulture señalaría como no utilizados y explica en cada caso qué uso queda fuera de su análisis. |
<!-- END scripts -->

## Desarrollo

```powershell
pip install -e ".[dev,scripts]"
python -m pytest -q --cov --cov-report=term
python -m ruff check .
python -m ruff format --check .
python -m mypy src
python -m vulture src/lfs_telemetry tools/vulture_allowlist.py --min-confidence 60
```

Las pruebas habituales usan Qt sin pantalla, perfiles aislados y un
simulador de las respuestas de LFS. Instala Node.js para ejecutar las
pruebas del navegador del Observador. La integración continua cubre Python
3.11, 3.12 y 3.13 en Linux, 3.13 en Windows y una ejecución independiente
con las versiones mínimas de las dependencias.
[CONTRIBUTING.md](CONTRIBUTING.md) explica cómo contribuir y
[CHANGELOG.md](CHANGELOG.md) recoge los cambios de cada versión.

Las siguientes pruebas opcionales requieren LFS en ejecución.

```powershell
$env:LFS_TELEMETRY_LIVE_TEST = "1"
python -m pytest tests/test_live_lfs_integration.py -v
```

Obtienen los parámetros de conexión y espera de `LFS_TELEMETRY_HOST`,
`LFS_TELEMETRY_INSIM_PORT`, `LFS_TELEMETRY_OUTSIM_PORT`,
`LFS_TELEMETRY_OUTGAUGE_PORT`, `LFS_TELEMETRY_ADMIN` y
`LFS_TELEMETRY_TIMEOUT`.

## Compilar el instalador de Windows

Usa un entorno limpio de Python 3.13 con las dependencias fijadas en
`requirements/build-win.txt`. Así evitas incluir bibliotecas ajenas al
proyecto. Si cambian las dependencias, actualiza el archivo con el
comando que figura en su cabecera.

`scripts/build.ps1` funciona en Windows PowerShell 5.1 y PowerShell 7.
Lee la versión de `pyproject.toml`, registra el commit de Git, empaqueta
la aplicación con PyInstaller y ejecuta la autoprueba. Elige el paso 2
para generar solo la aplicación o el paso 3 para incluir el instalador.
El paso 3 requiere Inno Setup 6.3 o posterior.

```powershell
# 1. A clean build environment with exactly the locked dependencies.
uv venv .venv-build --python 3.13
uv pip install --python .venv-build\Scripts\python.exe --require-hashes -r requirements\build-win.txt
uv pip install --python .venv-build\Scripts\python.exe --no-deps .

# 2. The application: dist\lfs-race-engineer\lfs-race-engineer.exe
.\scripts\build.ps1

# 3. The application and the installer: installer\Output\lfs-race-engineer-setup-<version>.exe (+ .sha256)
.\scripts\build.ps1 -Installer
```

La autoprueba del ejecutable (`lfs-race-engineer.exe --self-test report.json`)
usa un perfil temporal. Construye la ventana principal, comprueba el
diálogo de conexión manual, lee una tabla y una imagen del circuito,
procesa una vuelta de ejemplo y dibuja una gráfica. El script comprueba
la versión y el commit que devuelve el ejecutable. Para probar una
actualización, inicia también Studio de forma normal con una copia de un
perfil anterior. Comprueba que se cierra y vuelve a abrir con la misma
selección.

El instalador coloca las guías y las licencias junto al ejecutable. La
carpeta `_internal` contiene la información de compilación, los recursos
y las bibliotecas.

```text
lfs-race-engineer.exe
README.txt
README.es.txt
LICENSE.txt
CREDITS.txt
THIRD_PARTY_NOTICES.txt
_internal\
  build_info.json
  lfs_telemetry\data\
  ...
```

El script `installer/lfs-race-engineer.iss` admite los nueve idiomas de Studio.
Solicita cerrar Studio antes de sustituir archivos. Elige una carpeta
vacía para una instalación nueva o la instalación existente para actualizar.
Al desinstalar se conservan las capturas, el perfil, las vistas guardadas
y las calibraciones.

### Publicación de versiones

Subir una etiqueta `vX.Y.Z` activa `.github/workflows/release.yml`.
La versión debe coincidir con la de `pyproject.toml` y tener una sección
en `CHANGELOG.md`. El flujo compila en Windows, verifica el paquete
y prueba la instalación, la actualización desde el último instalador publicado
y la desinstalación. Si pasa las comprobaciones,
la ejecución por etiqueta publica el instalador, su SHA-256 y las notas
correspondientes. La ejecución manual mediante *Run workflow* genera y
sube un artefacto del flujo. El script de compilación local guarda los
resultados en tu ordenador.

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
- Las pruebas de protocolo habituales comprueban los formatos de los
  paquetes con las convenciones documentadas y tráfico simulado. Para
  verificar la conexión en directo, usa las
  [pruebas opcionales de integración](#desarrollo).

## Licencia y créditos

F. Martinez Gamo (wuu en LFS, naiqun en CESAV) creó LFS Race Engineer inspirado por su experiencia como miembro de la comunidad [CESAV](https://www.cesav.es/) y del equipo [BRM](https://www.cesav.es/index.php?pid=6&team=46).

[JaumeAC](https://www.cesav.es/index.php?pid=37&piloto=2859) (BRM) · Piloto de pruebas y tester de la aplicación

El código se distribuye bajo la licencia [MIT](LICENSE) © 2025 F. Martinez
Gamo. Las imágenes de los circuitos pertenecen a los desarrolladores de
Live for Speed y quedan fuera de esa licencia. [CREDITS.md](CREDITS.md)
recoge el material de terceros, las bibliotecas incluidas y los proyectos
que sirvieron de inspiración.
