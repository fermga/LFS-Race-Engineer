# LFS Race Engineer

[English](README.md) · [Manual de usuario](src/lfs_telemetry/data/docs/MANUAL.es.md) · [User manual](src/lfs_telemetry/data/docs/MANUAL.en.md)

Graba la telemetría de [Live for Speed](https://www.lfs.net/), compara
vueltas curva a curva y sigue la sesión desde el coche o desde otra
pantalla. Entra en una carrera como espectador en LFS y usa el
[Observador](#observador) para ver las posiciones, el mapa y las
comparaciones entre pilotos en directo sin conducir ni grabar vueltas.
**Studio** es la aplicación de escritorio. También puedes grabar,
convertir y analizar archivos desde la línea de comandos o con Python.

| Para empezar | Primeros pasos |
| --- | --- |
| Revisar vueltas sin abrir LFS | [Prueba las dos vueltas de ejemplo](#comparar-dos-vueltas) o [importa una vuelta de una repetición](#importar-una-vuelta-de-una-repetición-de-lfs-raf). |
| Grabar una sesión | [Instala Studio](#instalar-y-abrir-la-aplicación), [conecta LFS](#configurar-lfs) y pulsa **CAPTURAR**. |
| Ver datos en directo mientras conduces | [Elige las capas del overlay](#overlay) e inicia la captura. Puedes desactivar la grabación de CSV. |
| Localizar coches en pista | Activa [el mapa y el tráfico](#mapa-y-tráfico-en-pista) para ver el circuito completo y los coches más próximos. |
| Seguir a un piloto en otra pantalla | Activa la [página del observador](#observador), abre la dirección que muestra Studio y [compara los sectores](src/lfs_telemetry/data/docs/MANUAL.es.md#124-comparar-sectores-en-directo). |

Esta guía describe el código de esta rama. Un instalador publicado puede
tener una interfaz anterior. Consulta *Ayuda → Acerca de* para identificar
tu compilación y [CHANGELOG.md](CHANGELOG.md) para ver los cambios desde la
última versión publicada.

Studio está disponible en español e inglés. Selecciona *Ver → Idioma*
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
Al grabar, guarda un CSV de la sesión y otro por vuelta. Usa el cruce de
la línea de meta y los tiempos que comunica LFS. Si la grabación se
interrumpe, las muestras ya escritas permanecen en el disco. Las vistas
en directo leen un archivo independiente que se actualiza diez veces por
segundo.

### Cuatro áreas de trabajo

| Área | Uso |
| --- | --- |
| **Análisis** | Abre cualquiera de las nueve pestañas de la tabla siguiente. Al volver desde otra área se recupera la última que utilizaste. |
| **Overlay** | Elige entre 17 ventanas independientes de tiempos, coche y carrera. Previsualiza cada módulo, colócalo sobre LFS o duplícalo en SteamVR. |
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
| Frenos | Comienzo de la frenada, liberación del pedal, deceleración y bloqueos por rueda. |
| Motor | Velocidad de salida, acelerador, cambios de marcha y revoluciones hasta la siguiente frenada. |
| Balance | Dirección, rotación y ángulos de deriva en el mismo punto de la pista. |
| Neumáticos | Agarre, episodios de deslizamiento, carga y temperatura del aire en cada rueda. |
| Suspensión | Compresión, velocidad de los amortiguadores, balanceo, cabeceo y ángulos de las ruedas en marcha. |
| Amortiguadores | Histogramas de compresión y extensión por rueda en las dos primeras vueltas de la comparación. La alta velocidad se refiere aquí al movimiento del amortiguador. |

### Cinco paneles

| Panel | Controles |
| --- | --- |
| Capturas | Haz clic en el selector de vueltas de arriba a la izquierda o pulsa **Ctrl+L**. Haz clic en una fila, marca varias casillas o filtra y selecciona los archivos visibles. Usa *Fijar* para dejar la lista abierta a la izquierda. |
| Canales | En *Canales de telemetría*, busca por nombre, grupo, identificador del CSV o unidad. Filtra por disponibilidad o selección y compara valores en el cursor. |
| Mapa del circuito | Las líneas continuas corresponden a vueltas grabadas. *Capas → Trazada teórica* añade una línea blanca discontinua calculada a partir de la geometría del circuito. Reproduce las vueltas a la vez. La escala de colores queda debajo del mapa. |
| Altimetría | Perfil de altura, curvas numeradas, líneas de sector y cambios de rasante sin visibilidad. Una malla local opcional añade terreno, superficie y peralte. |
| Registro de captura | Abre *Ver → Registro de captura* para consultar los mensajes de conexión, las vueltas guardadas y los avisos. |

Usa *Ver → Restablecer disposición* para recuperar la distribución inicial
de los paneles.

Análisis, Observador y el overlay usan la misma geometría para 95
trazados. Una guía de color azul grisáceo muestra el recorrido de boxes
en 83 de ellos, 16 con dos ramales. La anchura puede variar a lo largo de la
vuelta y cada borde puede quedar a distinta distancia del trazado de
referencia. Los bordes sirven de guía visual. El mapa no reproduce con
exactitud los pianos ni los límites de colisión.

La imagen aérea calibrada se muestra por defecto al 35 % de opacidad
cuando está disponible. Al seguir un coche en Observador, la opacidad sube
al 68 % para distinguir el asfalto cercano. Para ocultarla o recuperarla, usa *Capas →
Imagen aérea* en Análisis o el botón de imagen bajo *Mapa* en
Observador. LA carece de imagen y en KY8 y KY8R solo cubre parte del
trazado. Si la imagen no carga, el mapa sigue funcionando. Observador
solo comparte la imagen incluida con la aplicación. Las imágenes
privadas se quedan en tu PC.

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
Los accesos directos del mismo grupo abren las guías en inglés y español.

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
usaste. Al principio utiliza `Documents\LFS Race Engineer`.

## Configurar LFS

Studio recibe la telemetría por red. Para la configuración manual,
abre *Herramientas → Configurar LFS…*. La ventana usa los puertos de
*Herramientas → Ajustes de captura…*. Tú editas el archivo.

Para seguir el cronometraje público basta con InSim. El [inicio como
espectador en Windows](#observador) lo activa por ti. Si abres LFS a
mano, sigue el paso 2.

**1. Configura OutSim y OutGauge una sola vez.** Cierra LFS antes de
editar `cfg.txt`, ya que el juego vuelve a escribirlo al salir. Guarda una
copia de seguridad del archivo. En Studio elige *Copiar líneas para
cfg.txt*, sustituye las entradas de OutSim y OutGauge en tu editor de
texto y guarda los cambios. Deja una sola entrada por parámetro. Estos
son los valores iniciales para un solo ordenador.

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

**2. Activa InSim cuando abras LFS a mano.** Elige *Copiar comando de
InSim*. En LFS pulsa **T**, pega `/insim 29999` o el comando con el puerto
que hayas elegido y pulsa **Intro**. El comando de InSim se introduce
en el chat del juego. No lo añadas a `cfg.txt`.

**3. Comprueba la conexión y la grabación.** El indicador verde de la
barra de captura confirma la conexión con InSim. Pulsa **CAPTURAR**,
selecciona la vista del piloto o una vista personalizada y conduce.
Cambia de vista con **V** en LFS. Comprueba que aumenta el contador de
muestras. Cruza la meta dos veces para grabar una vuelta lanzada completa
y pulsa **DETENER**. Si solo quieres ver datos en directo, marca
*Solo overlay (sin grabar CSV)* en *Ajustes de captura…* antes de empezar.

### Otras conexiones

- **Cambio de puertos.** Vuelve a abrir *Configurar LFS…*. Si cambias un
  puerto UDP, cierra LFS y actualiza `cfg.txt`. Si cambias el de InSim,
  envía el nuevo comando en LFS.
- **Otros programas.** Asigna puertos UDP propios a la captura. Usa
  *Ajustes de captura… → Compartir con otros programas* para Crew Chief,
  SimHub u otros destinos. Por ejemplo, si LFS envía OutSim al puerto
  30002, puedes reenviarlo al 30000 con `--outsim-port 30002
  --forward-outsim 30000`. Repite la opción de reenvío si necesitas varios
  destinos. `--forward-outgauge` funciona igual. El reenvío solo
  funciona durante una captura.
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
[Cámara de espectador](src/lfs_telemetry/data/docs/MANUAL.es.md#109-cámara-de-espectador)
en *Overlay*. Este panel de escritorio funciona sin navegador y empieza
en *TV* por defecto. Puedes elegir
entre *TV*, *Cabina*, *Persecución* y *Aérea* en cualquier momento.
Studio conserva la vista que elijas al cambiar de piloto.

Elige un piloto, pulsa *Líder* o usa *Ver* junto a un aviso. Los avisos siguen
el orden de la clasificación. *En cámara* marca al piloto confirmado
por LFS. Con ↑ y ↓ pasas al piloto de delante o de detrás en la
clasificación sin cambiar de vista. *Auto* se activa al abrir el panel
de cámara de espectador o compartir su vídeo desde Studio. En carrera
da preferencia a los incidentes y las luchas. Si eliges piloto o vista
a mano o pausas la repetición, pulsa *Auto* para reanudarlo. Abrir
solo los tiempos deja la cámara como estaba.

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

Para colocar *Banderas* o *Limitador de boxes* sin esperar al aviso,
desbloquea el overlay, selecciona la capa y pulsa *Colocar en pantalla*.
Arrastra la muestra y pulsa *Terminar de colocar*. Deja marcada la
casilla de la capa para recibir los avisos en pista.

| Grupo | Guía para el piloto |
| --- | --- |
| Tiempos | *Barra de delta* y *Delta de velocidad* comparan tu paso por ese punto con tu mejor vuelta de la sesión en directo. *Información de sesión* alterna entre un resumen compacto y la clasificación. *Diferencia delante* y *Diferencia detrás* se refieren a los coches contiguos en la clasificación. |
| Coche | Consulta marcha, RPM, velocidad, porcentaje y vueltas estimadas de combustible, agarre y aceleración. *Agarre* indica qué parte de la zona de contacto de cada neumático conserva adherencia. Los pilotos laterales indican bloqueo, patinaje y deslizamiento lateral. Pueden encenderse varios a la vez. |
| Carrera | *Radar* cubre los 360° alrededor del coche. *Tráfico en pista* y *Mapa del circuito* ayudan a buscar un hueco. *Banderas* aparece si hay una bandera azul o amarilla activa. *Limitador de boxes* aparece en la calle de boxes aunque el limitador esté apagado. Comprueba el límite de velocidad configurado. |

### Mapa y tráfico en pista

En *Overlay → Carrera*, pulsa el nombre de una capa para probarla con
datos de ejemplo y marca su casilla para verla sobre LFS. Las dos capas
necesitan posiciones de InSim y un trazado reconocido.

- *Mapa del circuito* viene desactivado. Puedes moverlo y cambiar su
  tamaño. El overlay usa un fondo liso. Tu flecha siempre es verde.
  Consulta la [leyenda del mapa](src/lfs_telemetry/data/docs/MANUAL.es.md#108-mapa-en-directo-y-colores).
- *Tráfico en pista* deja tu fila en el centro y muestra hasta tres
  coches delante y tres detrás, por distancia en metros siguiendo el
  circuito. Incluye a los doblados y omite a quienes están en boxes.
  Un coche a 12 m puede estar a una vuelta de ti en la clasificación.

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

En Windows, detén la captura y cierra LFS. En Studio, desde el PC del
juego, elige *Observador → Espectador → Iniciar LFS como espectador*.
La primera vez selecciona `LFS.exe`. Studio recuerda la ruta. Pulsa *…*
para cambiarla. Studio abre LFS con el puerto de InSim configurado.
En LFS eliges una sesión en directo o una repetición multijugador.
El vídeo y la captura siguen desactivados.

Hay dos opciones marcadas de inicio. *Mostrar pedales en LFS* muestra
los indicadores del juego en Cabina y Persecución. TV y Aérea los
ocultan. *Ocultar retrovisor de persecución* oculta solo el retrovisor
virtual de Persecución. Los espejos de cabina se mantienen intactos.
Studio recuerda ambas preferencias, aplica las opciones marcadas que
existan en `cfg.txt` y las restaura al cerrar LFS. Desmarca ambas para
que el lanzador no lea ni escriba `cfg.txt`. El arranque conserva
la configuración de OutGauge. Si queda una
restauración pendiente, incluida la de OutGauge de versiones anteriores,
cierra LFS y vuelve a abrir Studio para completarla.

También puedes abrir LFS a mano y activar InSim en el chat
(`/insim 29999` por defecto). En ambos casos, activa la página en
*Observador* y pulsa *Abrir en el navegador*. La página local ofrece
dos modos.

- **Espectador** es el modo inicial, incluso si pilotas. Muestra el
  cronometraje público. Si ninguna captura recibe datos de InSim, Studio
  se conecta directamente por InSim sin grabar CSV.
- **Ingeniero de carrera** añade tu telemetría. Inicia la captura
  (también sirve *Solo overlay*) y elige *Ingeniero de carrera* cuando
  Studio verifique que los datos en directo son de un piloto humano
  de este equipo. No está disponible si eres espectador, sigues a otro
  piloto, usas la IA o ves una repetición.
  También puedes [autorizar al ingeniero a preparar tu próxima parada](src/lfs_telemetry/data/docs/MANUAL.es.md#próxima-parada-f12).
  Puede revisar las instrucciones de combustible, neumáticos, reparación
  y reglaje antes de enviarlas a tu LFS. Este permiso empieza desactivado.
  *Última parada* muestra el tiempo detenido, los trabajos registrados y
  las estimaciones de combustible disponibles incluso sin permiso de F12.

Sin una invitación por Internet, la página vuelve a *Espectador* si se
pierde la verificación, cambia el piloto o la sesión, desactivas la
página o reinicias Studio.

El acceso desde otros equipos empieza desactivado. Para invitar a
alguien de fuera de tu red, usa [Compartir por Internet](src/lfs_telemetry/data/docs/MANUAL.es.md#compartir-por-internet)
en el PC de Windows donde juegas.

1. Activa la página de *Observador*, deja desmarcado *Permitir el acceso
   desde mi red local* y detén el vídeo local si lo compartes. Elige
   *Espectador* o, si quieres incluir tu telemetría local verificada,
   *Ingeniero de carrera*.
2. Abre *Compartir por Internet*. Si hace falta, usa *Descargar cloudflared*
   y *Elegir cloudflared.exe* para seleccionar la última versión estable
   oficial de Windows. También sirve `cloudflared-windows-amd64.exe`.
3. Si la captura está activa e InSim está conectado pero LFS aún no
   te ha identificado, marca *Invitar a mi ingeniero antes de salir a
   pista*. También funciona si ya hay otros coches en pista. Una
   invitación de *Espectador* nunca da acceso a tu telemetría privada.
4. Si quieres, marca *Incluir vídeo del juego* y *Audio de LFS*. Pulsa
   *Crear enlace privado*. El paso 1 muestra el tiempo de espera mientras
   Cloudflare publica la dirección. Puede tardar varios minutos. Cuando
   aparezca la dirección privada en el paso 2, pulsa *Copiar
   enlace privado* y envíalo por mensaje privado en Discord o Telegram.
   Si nadie se vincula en 10 minutos, el enlace caduca.
5. **El invitado** abre el enlace y pulsa *Solicitar acceso*. Deja la
   página abierta y te comunica las seis cifras de su navegador por
   llamada o chat de confianza.
6. **Como anfitrión**, escribe las cifras en el paso 3 de Studio y pulsa
   *Autorizar* antes de que termine la cuenta atrás (hasta dos minutos).
   Una cookie de sesión conserva el permiso. No hace falta crear una cuenta.
7. **Para usar el PC y el móvil a la vez**, espera a que se conecte el
   primer navegador y pulsa *Añadir dispositivo* en Studio. El mismo
   enlace admite un segundo navegador durante 10 minutos. Si ya estaba
   abierto, recarga la página. Repite los pasos 5 y 6 con el código del
   segundo navegador, aunque ambos compartan IP. Los dos modos admiten
   hasta dos navegadores. Studio los enumera por orden de autorización
   como *Dispositivo 1* y *Dispositivo 2*.

**Elige la vista desde Studio.** En *Observador → Espectador*, activa
la página y detén la captura. Cuando InSim confirme que eres espectador
o estás viendo una repetición multijugador, usa *Cámara de LFS* para
elegir un piloto y la vista *TV*, *Cabina*, *Persecución* o *Aérea*.
Abrir el Observador conserva la vista actual. Puedes dirigir el vídeo
compartido con el panel flotante del overlay cerrado y ambos navegadores
en modo de solo lectura. Todos ven la misma imagen de LFS. Cada navegador
puede elegir sus propias fichas y el coche que sigue en el mapa.

**El control de cámara** empieza desactivado. En *Espectador*, marca
*Permitir que mi invitado elija el piloto y la cámara de LFS* en la fila
del dispositivo en Studio. Solo un invitado a la vez puede usar *Cámara
de LFS*. Marcar la otra fila transfiere el control. Si desmarcas la
casilla o se pierde el permiso, los mandos desaparecen de inmediato y
los tiempos y el vídeo siguen activos. Los invitados por Internet no pueden
usar *Auto*, cambiar *Panel LFS*, controlar repeticiones ni descargar skins.
*Ingeniero de carrera* no permite controlar la cámara.

**Entre carreras**, tu ingeniero conserva el acceso incluso si se reinicia
la carrera o entras en boxes. Las lecturas privadas requieren un piloto
local verificado. Durante un relevo solo queda el cronometraje público.
Se desactivan los controles y se pausa el vídeo. Si había una transmisión
activa, el reproductor intenta reanudarla cuando vuelves al volante.

**El control remoto de boxes** se pausa al entrar en boxes o ceder el
volante en carrera. Se reactiva sin repetir el código para el mismo
dispositivo autorizado cuando vuelves a pista con el mismo coche en esa
carrera. Puedes revocarlo durante la pausa. Cada orden requiere revisión
y confirmación. En red local, el enlace de control sirve para una parada.

**Para retirar el acceso a un dispositivo**, pulsa *Desconectar* en su
fila de Studio. El invitado también puede pulsar *Desconectar* en su
navegador y confirmar. Al salir el último, termina la sesión compartida.
*Dejar de compartir* en Studio finaliza el acceso para todos. Cerrar o
recargar una pestaña conserva el permiso. Si estabas viendo el vídeo
y recargas enseguida la misma pestaña, el Observador intenta recuperarlo
sin sonido mientras el navegador siga autorizado. El enlace se revoca si cambias
manualmente de modo o de acceso a la red, desactivas la página en Studio,
sales de Studio o se pierde el túnel.

Cloudflare gestiona la página, la imagen del circuito, los tiempos, la
telemetría compartida, los cambios de cámara autorizados y la negociación
del vídeo. Su Quick Tunnel temporal es para pruebas y no garantiza
disponibilidad.

En *Espectador* e *Ingeniero de carrera*, *Ver en directo* intenta
transmitir hasta 1920 × 1080 a 30 fps. Studio conserva las proporciones
de la imagen sin ampliar las ventanas pequeñas.
Dos invitados comparten una única captura de Windows. El PC del juego
codifica y envía a cada uno su propia transmisión WebRTC directa, con
audio de LFS opcional. Comprueba que tienes suficiente ancho de banda de
subida para ambas. WebRTC usa STUN para conocer las direcciones públicas.
El anfitrión y cada invitado pueden ver la IP pública del otro.
Algunas redes con NAT o IPv6 pueden impedir el vídeo. Los tiempos,
el mapa, las fichas y la telemetría compartida siguen disponibles.

Para usar un móvil **en tu propia red**, activa *Permitir el acceso desde
mi red local* y abre la dirección de red. Studio usa normalmente el puerto 8765 y puede
elegir otro libre. Recuerda el ajuste de red al reiniciar. Desactiva el
acceso cuando termines.

El enlace normal es de solo lectura. Para elegir piloto y cámara desde
el PC de LFS, detén la captura, activa *Observador → Espectador*, marca
*Permitir control de cámara* y pulsa *Abrir control local*. El panel
flotante es opcional. Empezar o terminar de compartir por Internet revoca
los enlaces de control anteriores. Mientras compartes, puedes volver a
abrir el control local cuando LFS permita cambiar de cámara.
Si cedes la cámara a un invitado, el navegador local pierde
el control. Para un operador de confianza en tu red local, activa el
acceso por red y usa *Copiar enlace de control*. Mantén el enlace en
privado. Desmarca el permiso para revocarlo. Las fichas y *Seguir en el mapa*
funcionan de forma independiente de *Cámara de LFS*.

El **[vídeo local opcional](src/lfs_telemetry/data/docs/MANUAL.es.md#retransmisión-en-el-pc-de-lfs)**
está desactivado por defecto. Para ver el directo en Windows, deja LFS
en ventana o a pantalla completa sin bordes. Si pilotas, elige la cabina
en LFS. Al compartir vídeo de espectador desde Studio se activa *Auto*.
El ingeniero ve la ventana del piloto y no puede cambiar la cámara de LFS.

1. Activa la página en la pestaña *Observador* de Studio. Para
   [verlo en el móvil](src/lfs_telemetry/data/docs/MANUAL.es.md#compartir-vídeo-en-directo),
   activa también el acceso desde la red local.
2. Marca *Audio de LFS* si quieres incluirlo. Pulsa *Compartir vídeo de LFS*
   debajo de la dirección. Pulsa *Abrir en el navegador* en este PC
   o abre la dirección de red normal en el móvil.
3. En un navegador con WebRTC, busca el reproductor en *General* o
   pulsa el botón del monitor de la cabecera si ocultaste el vídeo
   de espectador. Introduce el código de
   seis cifras que muestra Studio y pulsa *Conectar*. Tienes cinco
   minutos para conectar un dispositivo. Puedes consultar los tiempos
   sin código. Para cambiar de dispositivo, pulsa *Detener vídeo* en
   Studio y vuelve a compartirlo.

El código de vídeo local es de un solo uso. Si recargas la misma
pestaña del receptor en menos de 15 segundos, el Observador intenta
recuperar el vídeo tras una breve pausa y con el sonido silenciado.
Una pestaña nueva requiere otro código. Detener el vídeo o cambiar de
modo finaliza la emisión y cancela la reconexión.

Studio empieza a capturar la ventana de LFS cuando se conecta el receptor.
En ambos modos intenta transmitir hasta 1920 × 1080 a 30 fps. Como por
Internet, se respetan las proporciones sin ampliar las ventanas pequeñas.
Si baja el rendimiento, pulsa *Detener vídeo* en Studio.
El cronometraje y la telemetría siguen activos. El reproductor empieza
silenciado. El audio del juego requiere Windows con la compilación 20348
o posterior. Si no está disponible, el vídeo continúa sin sonido.

**Comprueba la calidad del vídeo** en el dispositivo que lo recibe,
tanto por red local como por Internet. En *Espectador*, pulsa *Ampliar*.
En *Ingeniero de carrera*, abre *Ingeniero*. El reproductor indica la
resolución recibida y, si el navegador lo permite, al cabo de unos
segundos muestra también los fps aproximados.
La emisión puede bajar de resolución o de frecuencia según la ventana
de origen, el equipo, el navegador, el codificador y la red.

Si oyes eco, pulsa *Silenciar*. El piloto seguirá oyendo LFS.
*Activar sonido* recupera el audio del reproductor. Si LFS
deja de sonar al cambiar de ventana, activa el sonido en segundo plano
en las opciones del juego.

El Observador recorta el marco de la ventana si reconoce el área de
juego. El overlay de Race Engineer del piloto queda en privado. Cuando
alguien recibe el vídeo de *Espectador* compartido desde Studio,
*Panel LFS* alterna por defecto 12 segundos de gomas y seis de averías.
Un cambio manual en LFS tiene prioridad. Elegir la ventana desde el
navegador por sí solo no activa la alternancia.

En *Ingeniero de carrera*, el vídeo opcional está disponible en
*General*, *Seguimiento*, *Mapa* e *Ingeniero*. Abre *Ingeniero* para ver
la imagen en grande junto a la telemetría del piloto. Puedes pasar a
*Pantalla completa* desde cualquiera de esas vistas. Al cambiar de
pestaña se mantiene la misma emisión. Elegir pilotos en las fichas o en el mapa
no cambia la imagen. El vídeo sigue en directo, sin capas, filtros
ni mandos de la cámara de LFS.

En *Espectador* puedes iniciar el vídeo desde cualquier vista de
cronometraje. *Vídeo en otras pestañas* viene activado por defecto.
Pulsa *Ampliar* en el reproductor compacto para abrir *Retransmisión*
con todos sus mandos. *Volver* recupera la vista anterior sin cambiar
de emisión. Si desmarcas *Vídeo en otras pestañas*, usa el botón del
monitor de la cabecera para abrir el reproductor ampliado.

En *Espectador*, *En cámara* viene activado. Cuando LFS confirma qué
coche se ve, una franja encima de la imagen muestra el nombre del piloto
con sus colores de LFS. Funciona a pantalla completa, en la red local y
por Internet sin permiso de cámara. Al rebobinar, el nombre sigue al vídeo.
Para ocultarlo, desmarca *En cámara* en *Retransmisión → Capas*.

La clasificación aparece al lado del vídeo o debajo, sin tapar la imagen.
Si tienes abiertos los mandos de cámara, pulsa *Posiciones* para volver
a la tabla. Los avisos temporales empiezan desactivados.

En *Cuando ocurra*, activa por separado los avisos de nueva mejor vuelta,
luchas en pista, entradas en boxes e incidentes destacados. Un aviso puede
referirse a otro coche. Estos ajustes solo afectan a tu reproductor. El modo
*Auto* elige por separado a qué piloto seguir. La lista de *Acciones* sigue
fuera del vídeo.

A pantalla completa, *Retransmisión* mantiene visibles las capas activas.
Solo el operador autorizado ve los mandos de cámara.

Para **revisar una acción durante una sesión en directo**, usa el selector
de ventanas del navegador en el PC de LFS. Deja el vídeo de Studio apagado.
En Chrome o Edge, abre `127.0.0.1` con el puerto de Studio. Marca *Audio de
LFS* si quieres oír el juego, pulsa *Ver ventana de LFS* y elige su ventana.
Si recargas esta página, vuelve a elegir la ventana.
El navegador solicita hasta 1920 × 1080 a 30 fps en ambos modos.
Con el acceso por red activo, *Compartir vídeo* o *Compartir vídeo y audio*
genera un código para ver el directo en otro dispositivo.
*Dejar de compartir* conserva la vista local. En modo
*Espectador*, *Retransmisión* ofrece los siguientes controles.

- **Sesión en directo.** Si el navegador lo permite, puedes pausar
  o revisar hasta tres minutos en memoria. Salta ±10 segundos o arrastra
  la línea de tiempo. Pulsa ↶ junto a una acción para ver los cinco
  segundos anteriores. Solo retroceden tu retransmisión, mapa y clasificación.
  Pulsa *Directo* o *Volver* para recuperar el cronometraje en directo.
- **Repetición multijugador (MPR).** Usa el enlace normal para mirar
  sin intervenir. Si marcas *Permitir control de cámara*, puedes usar
  *Abrir control local* o el enlace de control de la red local. Los mandos
  de reproducción mueven la partida **en LFS**, incluso desde la pestaña
  *Cámara de LFS* del operador.

En *General* tienes la clasificación, cuatro selectores de pilotos y una
síntesis de cada piloto elegido. En el ordenador también ves el mapa
y la lista de *Acciones*. Pulsa *Mapa* para ampliarlos o *Seguimiento*
para ver las fichas completas. Ambas vistas conservan la clasificación
compacta en el ordenador.

En modo *Ingeniero de carrera*, *General* añade tus datos principales.
Pulsa *Ingeniero* para ver la telemetría completa junto al mapa y a
la lista de *Acciones*. Ese panel muestra solo tus propios mandos de
acelerador, freno, embrague y dirección, incluso con el vídeo apagado.
En el móvil, abre *Mapa* para consultar las acciones de la sesión.
Al cambiar de vista conservas las fichas y el seguimiento en el mapa.
En navegadores compatibles, puedes deslizar el dedo hacia abajo en
cualquier parte del Observador sin recargar la página por accidente.

El navegador consulta los datos cada 100 ms (10 Hz). Las posiciones,
la velocidad, la marcha, el cronómetro de vuelta, las gomas y los avisos
siguen en directo. El mapa reutiliza el fondo fijo y suaviza el movimiento
de las flechas hasta 30 fotogramas por segundo aunque las posiciones
lleguen a intervalos irregulares, sin hacer más consultas.

Los intervalos, las tendencias, la estrategia de combustible y las
diferencias de tiempo y velocidad respecto a la mejor vuelta se
actualizan en cada parcial y en meta. Sin parciales, cambian una vez
por vuelta. Las entradas en boxes, los repostajes y los cambios de rival
actualizan los datos afectados al instante.

El Observador, el panel *Sesión* del vídeo e *Información de sesión*
del overlay señalan en morado el puesto de quien marca la vuelta rápida
de carrera, la pole o la mejor vuelta de entrenamientos. Una raya fina
junto a cada puesto indica si el piloto gana tiempo (verde) o lo pierde
(rojo) respecto al mismo parcial de su mejor vuelta. El mapa conserva sus
colores. Consulta la [guía de tiempos](src/lfs_telemetry/data/docs/MANUAL.es.md#122-seguir-la-sesión).

En carrera, un intervalo en verde indica que la distancia en tiempo
se ha reducido desde el parcial anterior. En rojo, ha aumentado. Si se captó
la parrilla de salida, la clasificación también muestra los
puestos ganados o perdidos. En entrenamientos y clasificación,
*Vueltas en mejora* indica quién va por debajo de su mejor marca al
pasar por el último parcial. En clasificación también destaca a quien
bate el tiempo de la pole provisional en ese punto.

En [*Acciones*](src/lfs_telemetry/data/docs/MANUAL.es.md#consultar-las-acciones),
bajo el mapa o el vídeo, verás los últimos 40 avisos públicos que recibe el
Observador, con el más reciente arriba. Desplázate por la lista para
consultar tiempos, cambios de líder, banderas, paradas, relevos, reparaciones,
sanciones, incidentes, abandonos y llegadas a meta.

Abre [*Seguimiento*](src/lfs_telemetry/data/docs/MANUAL.es.md#125-seguimiento).
Elige un nombre para ver una sola ficha o hasta cuatro pilotos distintos
en los desplegables de *Piloto A* a *Piloto D*. Para vaciar una ficha,
elige la opción sin nombre. Consulta velocidad, tiempos, media de tres
vueltas, sectores, paradas y, en carrera, el intervalo con el piloto de
delante. En un relevo, las fichas, el halo del mapa y el seguimiento
se mantienen en el mismo coche. El nombre y los colores se actualizan
con el nuevo piloto.

- Cada ficha compara a su piloto con los demás elegidos. En A,
  `Δ B` significa `A − B`, `Δ C` significa `A − C` y `Δ D` significa `A − D`.
- En *Ingeniero de carrera*, si tu coche está fuera de la selección,
  puedes activar `Δ Obs` en la ficha que quieras para comparar a ese
  piloto contigo. Esta opción empieza desactivada.

La tabla de posiciones y las fichas se actualizan sector a sector.
Cada pareja conserva el último dato comparable hasta que ambos
pilotos completan ese sector de nuevo. Los tiempos anteriores
se atenúan y un guion indica que falta el dato. Al cruzar la meta se
destaca brevemente el último sector.

Para localizar a un piloto, pulsa su fila en la tabla, su flecha en
el mapa, su nombre en *Vueltas en mejora* o la letra de su ficha.
Se resalta la fila y un halo blanco rodea su flecha.
Las fichas, el seguimiento en el mapa y la cámara de LFS se mantienen.
Esc quita solo el resaltado.

Haz clic derecho en una flecha del mapa o una fila de la tabla para
asignar una letra de la A a la D o elegir *Seguir en el mapa*. Si el
piloto ya tiene ficha, verás *Quitar de* con su letra y las demás
estarán desactivadas. Si sigues su coche, el menú ofrece *Mapa global*.
En una pantalla táctil usa los desplegables de pilotos y *Seguir en el mapa*.

En *Seguir en el mapa*, elige al piloto por puesto y nombre. El mapa
centra su coche con zoom fijo y el norte arriba. El icono de mira del
menú también identifica en la tabla a quién sigues. El punto verde
marca al piloto observado. Para volver al circuito completo, elige
*Mapa global*.

Las fichas de piloto y las tablas del Observador y de la capa
*Información de sesión* del overlay solo muestran avisos de sanciones
vigentes y abandonos. La vista compacta personal solo muestra las
sanciones de tu piloto. Consulta los demás sucesos en *Acciones*.
En *Seguimiento*, pulsa la letra para
ir a una ficha o activa *Vista compacta* para ver juntos los tiempos y
parciales de hasta cuatro pilotos.

En *Ingeniero de carrera*, el panel *Piloto observado* mantiene tu
telemetría independientemente de las fichas. La marcha y la velocidad se
actualizan en directo. La diferencia de velocidad compara el último
punto de cronometraje con el mismo punto de tu mejor vuelta.

- **Rendimiento** muestra los tiempos de vuelta y la media de tres vueltas
  cronometradas consecutivas sin pasar por boxes. La comparación por
  sectores se adapta a la sesión. En entrenamientos y clasificación
  usa la mejor vuelta personal al inicio de cada vuelta. En clasificación
  añade la mejor del primero, o del segundo si lideras. En carrera
  compara con los pilotos justo por delante y por detrás en cuanto
  ambos coches completan el mismo sector en la misma vuelta.
  Si en `Detrás · P6` aparece `+0.230` en S2,
  el perseguidor recortó 0,230 s en ese sector.
- **Coche** muestra el vehículo desde arriba con la temperatura del
  aire de cada neumático en directo. Junto a la cifra aparece una flecha
  pequeña durante dos segundos, naranja ↑ si sube o azul ↓ si baja.
  Cada rueda muestra también el cambio de temperatura entre pasos por
  meta. Los símbolos se encienden al detectar un bloqueo, un patinaje
  o un deslizamiento lateral. Sobre el chasis aparecen los avisos de
  daños de motor, presión de aceite, batería y reserva de combustible
  que LFS envía por OutGauge para el coche observado, incluso en boxes.
- En carrera, **Rivales** indica la distancia en tiempo a los pilotos
  justo por delante y por detrás y cómo cambia vuelta a vuelta. En
  entrenamientos y clasificación, **Mejores vueltas** muestra sus
  mejores tiempos y la diferencia con el del piloto observado.
- **Estrategia** muestra el combustible, el consumo medio y la autonomía.
  En carreras a un número fijo de vueltas, los pilotos en la vuelta del
  líder ven cuánto les sobraría o faltaría en meta, en vueltas y en
  porcentaje del depósito.

Ambos mapas usan flechas del mismo tamaño y sin números. Los dos modos
del Observador muestran **A en azul eléctrico**, **B en fucsia**, **C en cian**
y **D en lila**. En *Ingeniero de carrera* tu coche sigue en verde
aunque esté en una ficha. Al pulsar un piloto aparece un halo blanco
sin cambiar el color de su flecha.

Para los demás pilotos, *Espectador* usa oro para P1, plata azulada para
P2, bronce para P3 y blanco para el resto. En práctica y clasificación
solo cuentan para el podio los pilotos con vuelta cronometrada.
*Ingeniero de carrera* usa la posición relativa y las vueltas de
diferencia en carrera. El overlay mantiene tu coche en verde y sus
colores relativos con independencia de las fichas de comparación.

En carrera, ambos modos del Observador muestran una flecha hueca si
el coche está a una vuelta completa o más del líder. Si falta la
orientación, aparece un cuadrado hueco. Se conservan el color, la
marca de boxes y el halo.
La **P** señala los coches en boxes.
Para ver los avisos, activa la capa **Banderas** del overlay o consulta
la cabecera y *Acciones* en el Observador.

## Solución de problemas

| Síntoma | Comprobación |
| --- | --- |
| Indicador verde sin muestras | El verde confirma InSim. Revisa la cámara, los dos puertos UDP y `OutSim Opts 1ff`, y circula a más de 3 m/s. Cierra otros programas que usen el mismo puerto o configura el reenvío. |
| Faltan datos de ruedas o la comparación por distancia | Revisa `OutSim Opts 1ff` en LFS y el formato de paquete que espera la captura. El paquete básico de 64 bytes carece de datos por rueda, mandos del piloto, par de dirección y distancia de vuelta. Usa el eje de tiempo con archivos sin distancia. |
| Faltan vueltas | Comprueba la carpeta de trabajo y el filtro de búsqueda. Actualiza con **F5**. Confirma que el modo de solo overlay estaba desactivado al grabar. Una gráfica exportada es un informe independiente de la captura. |
| La vista en directo está vacía | Inicia la captura, comprueba que el coche esté en movimiento y consulta el registro de captura. Prueba el overlay con *Marcha* y *Velocidad*. Las banderas y la información de boxes dependen de lo que sucede en LFS. |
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
| Generar los mismos archivos de vuelta que Studio | Usa `--per-lap --include-out-lap` para conservar las dos vueltas parciales, incluido el tramo hasta el primer cruce de meta. Esto también hace que se espere a que el coche se mueva. Añade `--no-aggregate` solo si quieres omitir el archivo de sesión. |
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
| `--no-aggregate` | desactivado | Omite el CSV de sesión cuando se usa `--per-lap`. |
| `--include-out-lap` | desactivado | Con `--per-lap`, guarda también el tramo hasta el primer cruce de meta (`_lap00.csv`) y la vuelta interrumpida al finalizar la captura. Activa `--wait-on-track`. Es incompatible con `--warmup-laps` y `--trim-out-lap`. |
| `--wait-on-track` | desactivado | Reintenta la conexión TCP con InSim hasta que LFS esté disponible. Descarta las muestras hasta superar los 3 m/s para sincronizar la grabación con la salida de carrera o de boxes. Se activa al usar `--include-out-lap`. |
| `--debug-insim` | desactivado | Envía los paquetes InSim recibidos a la salida de error estándar y muestra el estado de `RaceContext` cada 5 s. |
| `--stop-file PATH` | — | Vigila la ruta indicada desde el inicio. Cuando aparece el archivo, finaliza la captura de forma ordenada. La barra de captura de Studio usa este mecanismo. |
| `--status-events` | desactivado | Escribe en la salida estándar una línea JSON por evento, por ejemplo al conectar, preparar la captura, guardar una vuelta o detenerse. Los mensajes de texto se mantienen en la salida de error estándar. |
| `--live-file PATH` | — | Ruta del archivo JSON que se actualiza diez veces por segundo mientras se ejecuta el comando. Contiene posición, tiempos, delta respecto a la mejor vuelta, combustible, tráfico y radar. Lo leen Overlay y Observador en Studio. |
| `--no-csv` | desactivado | Modo de solo overlay. Actualiza los datos en directo mediante `--live-file` y omite los CSV. Es incompatible con `--per-lap`, `--no-aggregate`, `--include-out-lap`, `--trim-out-lap` y `--warmup-laps`. |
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
el destino de las nuevas grabaciones. Cada sesión grabada tiene su
propia subcarpeta `<stem>_<date>-<time>` con el archivo de sesión, las
vueltas y `live.json`. Si el nombre ya existe, Studio añade `_2`, `_3`
y así sucesivamente al nombre de la carpeta y a la base del nombre
de los archivos. El modo de solo overlay reutiliza
`_overlay\live.json` sin escribir archivos CSV.

**Ajustes y datos locales.** Escribe `%LOCALAPPDATA%\LFS Race Engineer`
en el Explorador de Windows para abrir tu perfil. Algunas carpetas solo
aparecen cuando usas la función correspondiente o añades archivos.

```text
%LOCALAPPDATA%\LFS Race Engineer\
  settings.ini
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
  logs\studio.log
  logs\studio-crash.log
```

| Archivo o carpeta | Contenido |
| --- | --- |
| `settings.ini` | Idioma, disposición de ventanas, carpeta de trabajo, puertos de captura, vueltas de referencia y preferencias de las vistas en directo. |
| `cache` | Índice de capturas y cálculos de vueltas. *Archivo → Vaciar caché de vueltas* borra los cálculos guardados en caché. Los CSV originales permanecen en la carpeta de trabajo. |
| `workbooks` | Vistas guardadas de Canales de telemetría. |
| `cars.json`, `car_info` | Datos personalizados de los coches, calibración y copias opcionales de los archivos exportados. Consulta [Datos del coche](#datos-del-coche). |
| `track_overlays.json` | Posición de la imagen guardada al calibrar el mapa. |
| `racing_lines`, `tracks` | Tablas de circuitos e imágenes opcionales. Un archivo local tiene prioridad sobre el incluido en la aplicación. Se admiten imágenes PNG, JPEG, TIFF y WebP. |
| `smx`, `knw` | En Análisis, un archivo del trazado en `smx`, como `BL1.pth` para Blackwood GP, tiene prioridad sobre los bordes incluidos. Una malla `.smx` local puede añadir el terreno. La trazada teórica usa la geometría del circuito. Los archivos antiguos de `knw` están en desuso en el mapa. |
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
`<stem>_<date>-<time>_<CAR>_<TRACK>_lapNN.csv`. `_lap00` contiene el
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
CSV de vuelta en `<workspace>\<name>_raf_laps\` y muestra una ventana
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
| `data` | Tablas de circuitos y manifiesto, imágenes, ejemplos de configuración, ambos manuales y la fuente Oxanium. |
| `lfs_config.py`, `lfs_paths.py` | Instrucciones de conexión manual y ajustes de la aplicación. |
| `user_dirs.py`, `app_paths.py` | Perfil de usuario y recursos del paquete, respectivamente. |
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
| `tools/full_lap_plots.py` | CSV de una vuelta | Guarda nueve gráficas PNG en la carpeta indicada. |
| `tools/full_lap_report.py` | CSV de una vuelta | Genera un informe Markdown y un archivo JSON con el intervalo de valores de cada canal. |
| `tools/synth_stint_v2.py` | Una tabla de circuito y un código de coche | Genera vueltas sintéticas en formato de captura, como las dos de `assets/`. |
| `tools/vulture_allowlist.py` | Vulture lo lee junto al código fuente | Documenta los nombres que Vulture señalaría como no utilizados y explica en cada caso qué uso queda fuera de su análisis. |
<!-- END scripts -->

## Desarrollo

```powershell
pip install -e ".[dev]"
python -m pytest -q --cov --cov-report=term
python -m ruff check .
python -m ruff format --check .
python -m mypy src
python -m vulture src/lfs_telemetry tools/vulture_allowlist.py --min-confidence 60
```

Las pruebas habituales usan Qt sin pantalla, perfiles aislados y un
simulador de las respuestas de LFS. La integración continua cubre Python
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

El script `installer/lfs-race-engineer.iss` admite español e inglés.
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

El código se distribuye bajo la licencia [MIT](LICENSE) © 2025 F. Martinez
Gamo. Las imágenes de los circuitos pertenecen a los desarrolladores de
Live for Speed y quedan fuera de esa licencia. [CREDITS.md](CREDITS.md)
recoge el material de terceros, las bibliotecas incluidas y los proyectos
que sirvieron de inspiración.
