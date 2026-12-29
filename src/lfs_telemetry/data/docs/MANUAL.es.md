# LFS Race Engineer · Manual de uso

Studio permite analizar vueltas guardadas, grabar una tanda y seguir
a un piloto en directo. Puedes dejar el manual abierto junto a la
ventana principal. Pulsa <kbd>Mayús</kbd>+<kbd>F1</kbd> para abrirlo
y <kbd>F1</kbd> para consultar la guía de canales. Los nombres en
negrita coinciden con los controles de la aplicación.

F. Martinez Gamo (wuu en LFS, naiqun en CESAV) creó LFS Race Engineer inspirado por su experiencia como miembro de la comunidad [CESAV](https://www.cesav.es/) y del equipo [BRM](https://www.cesav.es/index.php?pid=6&team=46).

[JaumeAC](https://www.cesav.es/index.php?pid=37&piloto=2859) (BRM) · Piloto de pruebas y tester de la aplicación

## Índice

| Tarea | Secciones |
| --- | --- |
| Inicio | [1. Instalación](#1-instalación-y-actualizaciones) · [2. Conectar LFS](#2-conexión-con-lfs) · [3. Ventana y atajos](#3-la-ventana-de-studio) · [4. Elegir vueltas](#4-seleccionar-vueltas-y-fijar-una-referencia) |
| Comparación | [5. Análisis y canales](#5-análisis-y-canales-de-telemetría) · [6. Amortiguadores](#6-amortiguadores) · [7. Sectores](#7-sectores) · [8. Tanda](#8-tanda) |
| En directo | [9. Grabar](#9-grabar-una-sesión) · [10. Overlay](#10-la-pestaña-overlay) · [11. RV](#11-duplicar-el-overlay-en-rv) · [12. Observador](#12-la-pestaña-observador) |
| En pista | [Tráfico y radar](#107-distinguir-rivales-y-tráfico) · [Mapa en directo y colores](#108-mapa-en-directo-y-colores) · [Panel del piloto](#123-panel-del-piloto-observado) · [Comparar sectores](#124-comparar-sectores-en-directo) · [Vueltas de la sesión](#126-vueltas-de-la-sesión) |
| Consulta | [13. Mapa y altimetría](#13-mapa-y-altimetría) · [14. Menús y RAF](#14-menús-e-importación-de-repeticiones) · [15. Datos del coche](#15-datos-del-coche) · [16. Archivos y copias](#16-archivos-y-copias-de-seguridad) |
| Compartir | [Compartir la página](#compartir-la-página) · [Compartir vídeo en directo](#compartir-vídeo-en-directo) · [Compartir por Internet](#compartir-por-internet) · [Compartir el control de la cámara](#compartir-el-control-de-la-cámara) · [Próxima parada (F12)](#próxima-parada-f12) · [Monitor, Realización y rótulos](#1210-monitor-realización-y-rótulos) · [Realización](#109-realización) |
| Asistente | [20. Tu propio asistente](#20-tu-propio-asistente) |
| Ayuda | [17. Ejemplos](#17-tres-formas-de-trabajar) · [18. Solucionar problemas](#18-solución-de-problemas) · [19. Límites](#19-cómo-interpretar-los-resultados) |

## 1. Instalación y actualizaciones

El instalador incluye la aplicación y sus dependencias. Necesitas Windows 10
de 64 bits (versión 1809) o posterior. Puedes analizar vueltas guardadas con
LFS cerrado. Para recibir telemetría en directo, usa LFS 0.8B o posterior.

1. Descarga la última versión con el botón de la
   [página web](https://fermga.github.io/LFS-Race-Engineer/es/). También
   puedes bajar `lfs-race-engineer-setup-x.y.z.exe` y su archivo `.sha256`
   de la [página de versiones](https://github.com/fermga/LFS-Race-Engineer/releases),
   donde están las anteriores. Una compilación local puede incluir el
   identificador corto del commit en el nombre. Si dos compilaciones tienen
   la misma versión, consulta **Ayuda → Acerca de** para distinguirlas.
2. El instalador carece de firma digital. Comprueba su procedencia antes
   de abrirlo. En PowerShell, ejecuta `Get-FileHash .\archivo.exe -Algorithm SHA256`
   con el nombre real del archivo. Compara el resultado con la huella
   de esa compilación. Si difieren, detente y consigue otra copia.
3. Elige si quieres instalarlo para tu usuario o para todos los usuarios del
   equipo. La segunda opción requiere permisos de administrador. Si lo
   instalas solo para tu usuario, elige también la carpeta de tus vueltas.
   El instalador explica cómo se ordenan en ella. Puedes crear un acceso
   directo en el Escritorio y añadir Studio a las aplicaciones disponibles
   para abrir archivos CSV. Abrir un archivo de vuelta desde el Explorador
   arranca entonces Studio con esa vuelta seleccionada; el espacio de
   trabajo solo cambia si el archivo está fuera del que se usa.
4. Abre *LFS Race Engineer* desde Inicio o el acceso directo. Si ya
   tienes vueltas, ve a [Seleccionar vueltas](#4-seleccionar-vueltas-y-fijar-una-referencia). Para grabar o ver
   datos en directo, sigue los pasos de [Conexión con LFS](#2-conexión-con-lfs).

Antes de actualizar, detén la grabación y cierra Studio. Ejecuta el
instalador nuevo en la misma ubicación. Si usabas la distribución antigua
con paneles apilados, el mapa y la altimetría aparecerán a la derecha. Se
mantienen el tamaño y la posición de la ventana principal y la visibilidad
del registro de captura. La página del instalador para la carpeta de las
vueltas ofrece la que ya usas.

Si el instalador avisa de que la carpeta contiene otros archivos, elige
una carpeta vacía o la instalación anterior de LFS Race Engineer.
Al desinstalar se conservan las grabaciones, el perfil, las vistas
guardadas y las calibraciones de coches.
Consulta [Archivos y copias de seguridad](#16-archivos-y-copias-de-seguridad).

[Volver al índice](#índice)

## 2. Conexión con LFS

Para pilotar o trabajar como ingeniero, configura OutSim y OutGauge una
vez. InSim debe estar activo cada vez que abras LFS. Para seguir el
cronometraje como espectador basta con [InSim](#22-insim-dentro-de-lfs).
En Windows también puedes [iniciar LFS como espectador](#inicio-como-espectador-en-windows).

### 2.1. OutSim y OutGauge

Detén la captura y cierra LFS. Si es la primera vez, ábrelo y ciérralo para crear
`cfg.txt`. En la barra de menús de Studio, abre **Configurar LFS… → Piloto /
Ingeniero**. Elige puertos UDP distintos para OutSim y OutGauge en
**Ajustes de captura…**.

En Windows, con LFS en este PC, se selecciona **Automático** por defecto.

1. Pulsa **Elegir carpeta de LFS…** y selecciona la que contiene `LFS.exe`
   y `cfg.txt`. Studio comprueba el archivo a petición tuya. Al arrancar
   no busca instalaciones.
2. Revisa las diferencias resaltadas. Pulsa **Aplicar cambios** y confirma.
   Studio solo modifica los ajustes de OutSim y OutGauge, usa los puertos
   actuales y bloquea la escritura si detecta un conflicto.
3. Cuando los ajustes coincidan, pulsa **Iniciar LFS con InSim**. Así no
   tienes que escribir el comando del chat ni se aplican las opciones
   de pantalla de Espectador.

Antes de iniciar el juego, en **Modo de pantalla** puedes dejar **Según LFS**
o elegir **En ventana** o **Pantalla completa**. La captura y el uso compartido
se activan por separado.

Studio recuerda la carpeta que has comprobado en tu perfil local. Si mantienes los
puertos, podrás usar el mismo botón para iniciar el juego sin volver a
leer `cfg.txt`. Con LFS cerrado, pulsa **Actualizar** para volver a
comprobarlo o antes de deshacer un cambio.

Los cambios se mantienen al cerrar LFS. Studio guarda en tu perfil local
solo los ajustes afectados para deshacer el último cambio de cada instalación.
Para revertirlo, cierra LFS, selecciona la misma carpeta, pulsa
**Deshacer** y confirma.

Para editar el archivo tú mismo, elige **Manual**. Si InSim está en otro
equipo o usas otro sistema operativo, verás estos pasos directamente.
Haz una copia de seguridad de `cfg.txt` y pulsa **Copiar líneas para cfg.txt**.
En un editor de texto, sustituye solo las entradas de OutSim y OutGauge,
deja una línea por ajuste y guarda. Con dos equipos, ajusta ambas IP según
la sección 2.3. La línea `OutSim Opts 1ff` activa los canales de rueda, los
mandos del piloto y la distancia recorrida en la vuelta.

Comprobación opcional en este PC. Copia solo las líneas de OutSim y
OutGauge del `cfg.txt` que acabas de guardar y pulsa **Comprobar líneas
copiadas**. Studio las compara con los ajustes actuales para `127.0.0.1`
y señala las entradas que faltan, se repiten o tienen valores distintos.
El texto no se guarda.

### 2.2. InSim, dentro de LFS

Si has usado **Iniciar LFS con InSim** o el
[inicio como espectador](#inicio-como-espectador-en-windows), InSim ya está
activo. Cada vez que abras LFS a mano, ve a **Configurar LFS…** y pulsa
**Copiar comando de InSim**. En LFS pulsa <kbd>T</kbd>, pega el comando
(`/insim 29999` por defecto) y pulsa Intro. Cuando Studio se conecte, la
luz de la barra de captura se pondrá verde. El comando no va en `cfg.txt`.

Para probar el overlay, marca **Solo overlay (sin grabar CSV)** en
**Ajustes de captura…**, pulsa **● CAPTURAR** y conduce desde la vista
del piloto. Activa los indicadores de marcha y velocidad en **Overlay**.

### 2.3. Puertos

| Servicio | Puerto | Qué transporta |
| --- | --- | --- |
| OutSim | 30000 (UDP) | Posición, velocidad, aceleración y, rueda a rueda, carga, deslizamiento, suspensión y temperatura del aire del neumático |
| OutGauge | 30001 (UDP) | Revoluciones, marcha, combustible, testigos y posición de los pedales |
| InSim | 29999 (TCP) | Vueltas, parciales, posiciones, banderas, paradas en boxes, los demás coches |

Por defecto LFS envía los datos a `127.0.0.1` en este equipo. Al guardar
los cambios en **Ajustes de captura…**, se actualizan los puertos en
**Configurar LFS…**. Si has cambiado el de OutSim o el de OutGauge,
repite la sección 2.1 con las nuevas líneas. Si has cambiado el de
InSim, usa el nuevo comando en la sección 2.2.

Si LFS se ejecuta en otro ordenador, pon la dirección de ese ordenador
en **Host de InSim**, dentro de **Ajustes de captura…**. En su `cfg.txt`,
escribe la dirección del equipo que ejecuta Studio en `OutSim IP` y
`OutGauge IP`.

### 2.4. Comprobar la conexión

Comprueba primero InSim y conduce unos metros con la captura activa.
Si cambia la marcha pero faltan las señales de rueda, revisa OutSim. Si
hay datos de movimiento pero faltan el combustible y la marcha, revisa
OutGauge. Detén la prueba y desmarca **Solo overlay (sin grabar CSV)**
antes de grabar vueltas. La [luz y los contadores](#9-grabar-una-sesión) permiten distinguir
la conexión de la grabación.

[Volver al índice](#índice)

## 3. La ventana de Studio

La barra superior permanece visible en toda la aplicación. Pulsa
**Elegir vueltas** a la izquierda para abrir la lista. El contenido
central cambia según la opción que elijas en la barra.

| Área | Para qué sirve |
| --- | --- |
| **Análisis** | Revisa los tiempos en **Resumen**, **Sectores** y **Tanda**. Comprueba el agarre en **Neumáticos** y los mandos del piloto en **Frenos** y **Motor**. Estudia la respuesta del coche en **Suspensión**, **Amortiguadores** y **Balance**. Al volver se recupera el último tema consultado. |
| **Overlay** | Elige los indicadores que verás sobre el juego y configura cada capa. |
| **Observador** | Sigue a un piloto y comparte la sesión en directo desde un navegador. |
| **Crew Chief** | Elige qué te dice Crew Chief y con qué frecuencia. Aparece cuando [compartes las capturas con él](#93-ajustes-de-captura). |
| **Canales de telemetría** | Elige señales individuales y organiza tus propias gráficas. El panel **Canales** de la izquierda actúa sobre la gráfica activa. |

**Mapa del circuito** y **Altimetría** comparten el panel derecho.
Cambia entre ellos en la parte inferior del panel. Arrastra la cabecera
de un panel para acoplarlo a otro lado o dejarlo flotante. En **Ver**
puedes recuperar paneles cerrados y mostrar el **Registro de captura**.
**Ver → Restablecer disposición** devuelve los paneles a su sitio.

El botón redondo del ingeniero, abajo a la derecha, es la entrada a
[tu propio asistente](#20-tu-propio-asistente), que puede repasar tus
vueltas contigo.

En la barra de estado verás el progreso de carga, la posición del cursor en
metros o segundos y, a la derecha, tu espacio de trabajo. Haz clic en él
para ver [sus carpetas](#44-ordenar-las-vueltas-en-carpetas). Pulsa el icono
de información junto a una medida para interpretar el dato. Las definiciones
de las señales están en **Ayuda → Guía de canales…**.

### Qué recuerda la aplicación

Studio recuerda el espacio de trabajo, los archivos seleccionados que
siguen en esa carpeta, las referencias por coche y circuito, las vistas
personalizadas, los ajustes de captura y la posición de las capas del
overlay. Al cerrar Studio normalmente se guarda la disposición de la
ventana. Una actualización del diseño puede devolver los paneles a su
lado predeterminado.

### Idioma

En **Ver → Idioma**, elige **English**, **Español**, **Français**,
**Deutsch**, **Italiano**, **Português**, **Русский**, **简体中文** o **Türkçe**. La primera vez, Studio usa el idioma del sistema si está
disponible. En los demás casos se abre en inglés. El cambio se aplica
al volver a abrir Studio. Puedes reiniciar ahora o más tarde.

El idioma se aplica a Studio, al overlay, al Observador, a la guía de
canales y al manual. Los invitados pueden elegir el idioma de la página
de acceso por Internet. Una vez dentro, ven el Observador en el idioma
del anfitrión.

### Atajos de teclado

| Tecla | Acción |
| --- | --- |
| <kbd>Ctrl</kbd>+<kbd>O</kbd> | **Archivo → Abrir espacio de trabajo…** |
| <kbd>Ctrl</kbd>+<kbd>L</kbd> | Abrir la lista de vueltas y situar el cursor en el buscador |
| <kbd>Espacio</kbd> | Marcar o desmarcar la vuelta actual con la lista activa |
| <kbd>Esc</kbd> | Cerrar la lista emergente |
| <kbd>F11</kbd> | **Ver → Pantalla completa** · Alternar entre pantalla completa y la vista anterior. <kbd>Esc</kbd> también permite salir si ningún menú, panel o diálogo usa esa tecla. |
| <kbd>F5</kbd> | **Archivo → Actualizar capturas** |
| <kbd>Ctrl</kbd>+<kbd>Q</kbd> | **Archivo → Salir** |
| <kbd>F1</kbd> | **Ayuda → Guía de canales…** |
| <kbd>Mayús</kbd>+<kbd>F1</kbd> | **Ayuda → Manual de usuario…** |

[Volver al índice](#índice)

## 4. Seleccionar vueltas y fijar una referencia

### 4.1. Abrir una carpeta

Haz clic en **Elegir vueltas**, arriba a la izquierda. Cuando ya hay
archivos seleccionados, el botón indica **Vueltas** y la cantidad.
Si solo pasas el ratón por encima, la lista permanece cerrada. Con
<kbd>Ctrl</kbd>+<kbd>L</kbd> puedes empezar a escribir en el filtro.
El mapa sigue visible a la derecha.

Pulsa **Abrir carpeta…** en **Capturas** o usa
<kbd>Ctrl</kbd>+<kbd>O</kbd>. Elige la carpeta de los CSV de captura.
Studio busca también en sus subcarpetas. Comprueba la ruta junto al
botón. Al cambiar de carpeta se borran el filtro y la selección anterior.

Esa carpeta es tu espacio de trabajo. Ahí se guardarán las próximas
grabaciones, [ordenadas en carpetas](#44-ordenar-las-vueltas-en-carpetas).
La inicial es `Documentos\LFS Race Engineer`. Elige una ubicación con
permiso de escritura fuera de la carpeta del juego. **Fijar** deja la lista
abierta. Cierra el panel con la × para volver al modo emergente. La lista
emergente se cierra al pulsar otra vez el botón, hacer clic fuera o pulsar
<kbd>Esc</kbd>. También se oculta al retirar el ratón, salvo que estés
usando el buscador.

### 4.2. Seleccionar una vuelta o una tanda

| Columna | Qué indica |
| --- | --- |
| **Archivo** | Nombre del archivo |
| **Vuelta (s)** | Tiempo que dio LFS o, si no lo hay, el medido en el archivo. Vacío en una sesión |
| **Tipo** | **Sesión** para el archivo de una tanda entera. **Vuelta** y su número para una vuelta suelta. **Importada** para una vuelta importada de LFS. **(parcial)** señala una vuelta incompleta y **(salida)**, una que empezó en la parrilla |
| **Coche**, **Circuito** | los códigos que usa LFS, como `XFG` y `BL1` |
| **Muestras** | cuántas muestras tiene el archivo |
| **Dist. (m)** | la longitud recorrida |
| **Tamaño (KB)** | el tamaño del archivo |
| **Carpeta** | Carpeta dentro del espacio de trabajo. Vacía si el archivo está directamente en él |

1. Filtra por archivo, coche, circuito o carpeta. Ordena la lista pulsando
   la cabecera de una columna. La primera vuelta que hayas elegido seguirá
   siendo la primera al ordenar.
2. Pulsa una fila para analizar solo esa vuelta. Marca los cuadrados
   de otras vueltas para añadirlas una a una. Desmarca una casilla
   para retirar esa vuelta. Ctrl y Mayús son opcionales.
3. Para analizar una tanda, filtra la lista y pulsa el botón que indica
   cuántos archivos visibles se marcarán. Revisa si incluye sesiones,
   vueltas parciales o salidas desde parrilla. **Desmarcar** limpia
   la selección.
4. **Actualizar** (<kbd>F5</kbd>) vuelve a leer la carpeta. Studio recarga
   los archivos seleccionados si cambia su tamaño o su fecha de
   modificación. Durante la grabación, las vueltas aparecen a medida que
   se guardan. Los CSV antiguos pueden tardar un momento en aparecer
   mientras Studio los identifica.

La comparación cuenta también la referencia fija si es un archivo
adicional. Con hasta tres archivos, los resultados aparecen a medida
que se cargan. Con cuatro o más, mira la barra de estado. Las gráficas
de comparación se actualizan juntas cuando cada archivo ha terminado
de cargarse o ha dado error. El mapa puede mostrar trazadas antes.
Puedes cambiar la selección durante la carga. Studio dará prioridad a
la nueva. Comprueba qué vueltas aparecen antes de exportar.

### 4.3. Comparar siempre con la misma vuelta

La primera vuelta que marcas es la referencia **(ref)**. Por ejemplo,
pulsa la vuelta 3 y marca después la casilla de la 5. La comparación
muestra en qué se diferencia la vuelta 5 de la 3. Al ordenar por tiempo,
la 3 sigue siendo la referencia.

- Para seguir comparando con la 3, haz clic derecho en ella y elige
  **Usar como vuelta de referencia**. Elige una vuelta completa con
  coche y circuito identificados. Una estrella (★) señala la referencia fija.
- Studio recuerda una referencia por coche y circuito. El primer archivo
  seleccionado determina cuál se aplica. Si el archivo de referencia
  sigue disponible, Studio lo incluye en las comparaciones aunque su
  casilla esté desmarcada.
- Selecciona **Dejar de usarla como vuelta de referencia** en el mismo
  menú para volver a usar la primera vuelta marcada.

**Sectores** y **Tanda** trabajan con los archivos que marcas.
**Amortiguadores** compara las dos primeras vueltas marcadas. Marca
también la referencia si quieres incluirla en esas páginas. Un archivo
de sesión permite recorrer la tanda entera. Para calcular medias,
tendencias y la mejor vuelta teórica se usan vueltas lanzadas completas.
Se excluyen los archivos de sesión, las vueltas parciales y las salidas
desde parrilla.

### 4.4. Ordenar las vueltas en carpetas

Studio guarda cada vuelta en cuanto termina, en la carpeta de su circuito,
su coche y el inicio de su tanda. Por ejemplo, las vueltas de una tanda con
el XFG en Blackwood GP van a `BL1\XFG\2026-12-26 10-15-30`. La tanda empieza
con la grabación y vuelve a empezar si se reinicia la sesión o cambia el
coche o el circuito.

Haz clic en el espacio de trabajo de la barra de estado, en el icono de
carpeta junto a la ruta de **Capturas** o en
**Archivo → Carpetas de vueltas…** para ver las carpetas y cuántas capturas
hay en cada una. Elige una y usa los botones de la derecha.

- **Nueva carpeta…** y **Renombrar…** te permiten añadir carpetas propias,
  por ejemplo una para una liga.
- **Mover aquí las vueltas seleccionadas** lleva a esa carpeta las vueltas
  marcadas en la lista. **Deshacer** las devuelve a su sitio. También puedes
  hacer clic derecho en una vuelta y elegir **Mover a una carpeta…**. El
  mismo menú tiene **Mostrar solo su carpeta** y **Abrir su carpeta**.
- **Ver sus vueltas** deja en la lista solo las vueltas de esa carpeta.
  Borra el filtro para volver a verlas todas.
- **Abrir en el Explorador** abre la carpeta en Windows para copiar o borrar
  archivos.
- **Cambiar…** elige otro espacio de trabajo. Las vueltas que ya tienes se
  quedan donde están.
- **Organizar capturas…** lleva las grabaciones de versiones anteriores a la
  carpeta de su circuito y su coche. Primero muestra qué irá a cada sitio y
  no mueve nada hasta que aceptas. Las carpetas con un nombre puesto por ti
  empiezan sin marcar. También quita las carpetas sin vueltas que dejaron
  versiones anteriores, y deja donde están las capturas que no dicen su
  coche o su circuito.

Al mover vueltas, Studio nunca sustituye un archivo. La selección y la
referencia fija siguen a las vueltas que muevas aquí. Si las mueves en el
Explorador, vuelve a seleccionarlas.

[Volver al índice](#índice)

## 5. Análisis y Canales de telemetría

Marca vueltas del mismo coche y circuito en **Capturas**. Elige una de las
nueve pestañas de **Análisis** según lo que quieras comparar.

| Pestaña | Qué puedes comparar |
| --- | --- |
| **Resumen** | Ganancias y pérdidas por curva, velocidad, pedales y dirección. |
| **Sectores** | Parciales de todas las vueltas marcadas y mejor suma posible. |
| **Tanda** | Ritmo, regularidad, combustible y evolución de las cuatro ruedas. |
| **Neumáticos** | Deslizamiento, temperatura y carga de cada rueda. |
| **Frenos** | Inicio de frenada, pedal, deceleración, bloqueos y fuerza por eje. |
| **Motor** | Marchas, revoluciones, acelerador, patinaje y velocidad de salida. |
| **Suspensión** | Recorrido, velocidad del amortiguador, balanceo, cabeceo y caída. |
| **Amortiguadores** | Distribución de velocidades del vástago en las dos primeras vueltas marcadas. |
| **Balance** | Deriva de cada eje, respuesta a la dirección y aceleraciones combinadas. |

En **Resumen**, **Neumáticos**, **Frenos**, **Motor**, **Suspensión** y
**Balance**, la primera vuelta de la comparativa (L1) sirve de referencia.
Puede ser la vuelta que fijaste con la estrella. Con dos o más vueltas, la
cabecera muestra inicialmente las cifras de L2. Usa **Vuelta** para elegir
otra. Las seis pestañas comparten esa elección y mantienen las trazas de
todas las vueltas. Si eliges L1, lees sus cifras sin diferencias.

**Sectores**, **Tanda** y **Amortiguadores** usan solo las vueltas
marcadas. Para incluir la referencia fija en esas tres pestañas, marca
también su casilla. Las secciones 6 a 8 explican sus cálculos.

**Ir a gráfica** lleva al bloque que elijas. En las cinco pestañas
técnicas, pulsa un grupo para reunir las gráficas relacionadas.
**Todas** recupera la lista completa. Pulsa ⓘ junto a un indicador o una
gráfica para leer su explicación. Ciérrala con <kbd>Esc</kbd> o con un
clic fuera del recuadro.

### 5.1. Comparar una curva con la referencia

En **Resumen**, **Tiempo de vuelta** usa el tiempo válido de LFS o el
medido en la captura si falta el oficial. **Velocidad punta** da
prioridad a la velocidad sobre el suelo y recurre al velocímetro si
aquella falta. **A fondo** y **Frenando** expresan porcentajes de tiempo.

Elige **Distancia** y pulsa una fila de **Curva a curva**.
Las franjas numeradas delimitan las curvas del mapa. El cursor se coloca
en el vértice, el punto donde más se cierra la curva. Las dos vueltas
usan el mismo vértice, aunque cada piloto alcance su velocidad mínima
en un sitio distinto. Si falta la geometría del circuito, la aplicación
intenta detectar las curvas a partir de la trayectoria registrada. En ese
caso, la numeración puede variar entre vueltas.

| Columna | Cómo se lee |
| --- | --- |
| **Entrada [km/h]**, **Mínima [km/h]**, **Salida [km/h]** | Velocidad en los bordes de la franja y mínima dentro de ella. Entre paréntesis aparece la diferencia en km/h respecto a la referencia. |
| **Frena [m antes]** | Primera vez que el pedal supera el 2 % hasta el punto de velocidad mínima. `146 (16 m antes)` indica que frenaste a 146 m del vértice y la referencia a 130 m. |
| **A fondo [m después]** | Primer punto con al menos un 98 % de acelerador desde la velocidad mínima. `89 (19 m después)` indica que la referencia llegó a fondo a 70 m del vértice. Un valor negativo sitúa el punto antes del vértice. |
| **Pasado el límite [s]** | Segundos de bloqueo, patinaje y deslizamiento lateral delantero o trasero dentro de la franja. Se muestran duraciones desde 0,05 s. Pueden coincidir en el tiempo. |
| **Tiempo [s]** y **Δ ref. [s]** | Duración del tramo y segundos ganados (−) o perdidos (+) frente a la referencia. Las barras a la izquierda indican ganancia y las de la derecha, pérdida. |

La búsqueda de la frenada empieza hasta 250 m antes de la franja y
respeta el final de la curva anterior. La del gas a fondo llega hasta
250 m después de la franja. Un guion en los pedales indica que no se
detectó el punto. Solo hay comparación si se detectó en ambas vueltas.
**Rectas** agrupa los tramos entre curvas y **Vuelta** da el total.

Pasa a **Frenos** o **Motor** para examinar esa misma curva. Usa las
flechas junto al selector para recorrer las curvas. Las gráficas añaden
hasta 100 m a cada lado para ver la aproximación y la salida. **Tiempo en curva** solo mide el interior de la franja. **Δ tiempo** muestra u
oculta el tiempo acumulado desde meta. Si entras con +0,30 s y sales
con +0,10 s, has ganado 0,20 s en esa curva y aún vas 0,10 s por detrás.

**Vuelta completa** recupera las cifras generales y el mapa entero.
Al hacer zoom manual, los indicadores vuelven a describir la vuelta.
Las diferencias numéricas son el valor elegido menos la referencia.
En un porcentaje, pasar del 64 % al 62 % supone −2 puntos porcentuales
(pp).

### 5.2. Frenada y salida de curva

En **Frenos**, empieza por **Respuesta al pedal**. Compara velocidad,
freno y aceleración longitudinal. Un valor negativo indica deceleración.
**Frenada máxima** expresa su magnitud en g y usa el percentil 99 para
reducir el efecto de picos aislados. **Frenadas** cuenta cada vez que
el pedal supera el 2 %, incluida una frenada ya iniciada al cruzar la meta.

En **Reparto y bloqueos**, localiza la primera rueda que bloquea y mira
cuánto pisaste el pedal en ese punto. **Frenada delantera** resume
la proporción de fuerza de frenado que aportan los neumáticos delanteros.
Se calcula con la mediana de las muestras en las que el pedal supera el 30 %.

**Potencia de frenada** estima en kW la energía que pierde el coche por
segundo al frenar. Si pisas el freno más del 5 %, Studio multiplica la
fuerza longitudinal neta de los neumáticos que se opone al avance por
la velocidad del coche. En los demás casos muestra cero. Compara frenadas
con velocidades de entrada parecidas. Esta estimación no permite saber
la temperatura de los frenos.

En **Motor**, abre **Cambios de marcha** para seguir la velocidad, el
régimen y la marcha. El cursor muestra N para el punto muerto (0) y R
para la marcha atrás (−1). Pasar por punto muerto entre dos marchas
cuenta como un solo cambio. **Combustible gastado** expresa la diferencia
entre el nivel inicial y el final como porcentaje del depósito. En una
vuelta con repostaje aparece un guion.

**Sin usar pedales** mide el porcentaje de tiempo con acelerador y freno
al 2 % o menos, a cualquier velocidad. El canal `coasting` usa otro
criterio. Ambos pedales deben estar por debajo del 5 % y la velocidad
debe superar los 3 m/s (10,8 km/h). Por ejemplo, si estás parado y sueltas
los dos pedales, solo el indicador de Motor cuenta ese tiempo.

En **Tracción en salida**, compara en qué punto das gas, cuándo llegas
a fondo y si patina alguna rueda. Si adelantas el gas y sales más
despacio, consulta el patinaje y la velocidad mínima antes de atribuir
la diferencia a la marcha elegida.

### 5.3. Balance y agarre por rueda

En **Balance**, **Entrada en curva** reúne dirección, giro y deriva.
Compara el giro medido con la estimación basada en velocidad y dirección.
Si ambas curvas tienen el mismo signo, la más alejada de cero indica
un giro más rápido. Comprueba si al girar más el volante consigues
más rotación a velocidad parecida.

**Balance en curva** estima qué eje desliza más. En cada muestra, Studio
promedia por eje el valor absoluto de la tangente del ángulo de deriva de
cada rueda. A la media delantera le resta la trasera. Para ángulos pequeños,
el resultado se aproxima a la diferencia de deriva entre ejes. El dato de la
vuelta es la mediana de las muestras con al menos 0,5 g de aceleración
lateral en cualquier sentido. Studio indica subviraje a partir de +0,5°,
sobreviraje si el valor es igual o inferior a −0,5° y equilibrio neutro
entre ambos. Al elegir una curva, **Balance de deriva** usa las muestras de
esa franja. Compara sus valores con los segundos de deslizamiento de cada
eje. Una mediana cercana a cero puede ocultar un cambio de comportamiento
entre entrada y salida. **Ángulos de deriva** pone
**Deriva delantera − trasera** junto a **Deriva del coche**.

En **G-G · vuelta completa**, cada punto combina aceleración lateral en
horizontal y longitudinal en vertical. Hay un círculo cada 0,5 g, hasta el
mayor valor dibujado. El diagrama muestra las combinaciones alcanzadas en
toda la vuelta, incluso si habías elegido una curva.

En **Neumáticos**, distingue dos medidas.

- **Al límite de agarre** es el porcentaje de tiempo con al menos un
  neumático en el que desliza el 95 % o más de la zona de contacto
  (`SlipFraction` ≥ 0,95). Puede ocurrir sin que se marque un bloqueo,
  un patinaje o un deslizamiento lateral.
- **Deslizamientos** permite localizar esos tres sucesos por rueda.
  El bloqueo incluye ruedas que giran demasiado despacio desde 25 km/h.
  El patinaje marca un giro excesivo. El deslizamiento lateral se cuenta
  desde 10,8 km/h. Un suceso simultáneo en varias ruedas cuenta una
  sola vez en el total de ese tipo. Una rueda puede patinar y deslizar
  a la vez.

Cruza **Agarre y carga** con **Temperatura y carga** en el mismo punto.
La temperatura corresponde al aire interior del neumático. **Neumático más caliente** compara las medias de los últimos dos segundos de cada
rueda. En **Tanda** se usa la última lectura de cada una.

### 5.4. Movimiento de la suspensión

En **Suspensión**, usa **Recorrido y amortiguación** para localizar
movimientos rápidos del vástago. Un valor positivo indica compresión
y uno negativo, extensión. Si ves un pico aislado, comprueba el
recorrido y la carga de esa rueda en el mismo punto del mapa.

El recorrido usado de cada eje se toma de la rueda con mayor recorrido.
Se descarta el 0,5 % de cada extremo para reducir el efecto de lecturas
aisladas. La cifra mide cuánto se movió la suspensión. Por sí sola no
permite deducir la altura al suelo ni confirmar que el coche haya tocado
el asfalto.

En **Inclinación y caída**, sigue el balanceo al cambiar de dirección,
el cabeceo al frenar o acelerar y la caída de cada rueda respecto a la
calzada. **Balanceo por g** resume la inclinación lateral por cada g a
partir de 0,5 g laterales. Al elegir una curva se muestran las mayores
inclinaciones de la carrocería en valor absoluto.

### 5.5. Canales de telemetría y vistas guardadas

Abre **Canales de telemetría** en la barra superior para investigar
una señal concreta. Por ejemplo, para estudiar la salida de una curva,
compara el giro de las ruedas con la velocidad indicada y la velocidad
sobre el suelo en la pestaña Transmisión.

Una vista reúne pestañas, gráficas y señales. Puedes reutilizarla con
otras vueltas. Los archivos que elijas en **Capturas** se guardan por
separado.

El selector superior ofrece dos vistas y, a continuación, las que hayas
guardado. Elige **Vista en blanco** para empezar con una gráfica vacía
y marca en **Canales** las señales que quieras comparar.

**Vista inicial** organiza las gráficas en seis pestañas.

| Pestaña | Qué puedes comparar |
| --- | --- |
| Pedales | Posición y velocidad de accionamiento del acelerador y el freno, solape (ambos por encima del 5 %), avance por inercia (ambos por debajo del 5 % a más de 3 m/s) y frenada con giro. **Sin usar pedales** en **Motor** aplica otro umbral (apartado 5.2). |
| Contacto | Deslizamiento longitudinal, ángulo de deriva y potencia disipada por cada neumático, con la temperatura del aire en barras. |
| Cargas | Transferencias longitudinales y laterales, reparto de carga y compresión de la suspensión delantera y trasera. |
| Dirección | Ángulos de las dos ruedas delanteras, par en el volante, movimiento y correcciones de dirección. |
| Fuerzas | Fuerzas longitudinales y laterales de los neumáticos y aceleraciones del coche en el diagrama G-G. |
| Transmisión | Revoluciones del motor, giro de las ruedas, velocidad indicada y sobre el suelo, y uso del embrague. |

**Guardar** conserva todas las pestañas de la vista, sus gráficas y los
canales de cada una. Si partes de una de las dos vistas incluidas, elige
un nombre para la tuya. Podrás abrirla desde el mismo selector. Un punto
en el botón indica cambios pendientes.

La flecha de **Guardar** abre **Guardar como…** para crear una copia
con otro nombre y **Eliminar** para borrar la vista propia que tengas
abierta. Las dos vistas incluidas se conservan siempre. Si cambias de
vista o cierras la aplicación con cambios pendientes, puedes guardarlos
antes de salir.

### 5.6. Organizar pestañas y gráficas

- En **+ Añadir**, elige **Pestaña** para crear otra pestaña. Haz doble
  clic en su nombre para cambiarlo o arrástrala para moverla. El botón
  derecho ofrece **Renombrar pestaña…** y **Cerrar pestaña**.
  La vista conserva al menos una pestaña.
- Para añadir una gráfica a la pestaña actual, abre **+ Añadir** y
  elige **Gráfica**, **Barras** o **Dispersión XY**.
- Haz clic en una gráfica o en su título. El borde azul identifica
  la gráfica que vas a editar o exportar. Sus señales aparecen en el
  panel lateral **Canales**. **Solo gráfica** amplía la gráfica activa.
  Vuelve a pulsar el botón para ver las demás sin perder el zoom.
- Las flechas del título suben o bajan la gráfica y el aspa la quita.
  Arrastra la línea entre dos gráficas para ajustar su altura. El lápiz
  abre **Editar gráfica** para cambiar el título, el tipo y los canales.

Cada tipo de gráfica permite comparar los datos de una forma distinta.

- **Gráfica** admite hasta ocho canales. **Superpuestas** agrupa los
  compatibles por escala y unidad. Desmárcala para separar las curvas.
  **Norm.** ajusta cada traza a una escala de 0 a 1 para comparar la
  forma de señales con unidades distintas.
- **Barras** muestra una barra por vuelta para cada canal. **En el cursor**
  pasa de la media de la vuelta al último punto señalado. Hasta que
  señales un punto se muestra la media.
- **Dispersión XY** muestra un canal frente a otro. Marca primero el
  canal X y después el Y. También puedes buscar una señal en el editor
  y pulsar **Asignar a X** o **Asignar a Y**. El diagrama G-G de la
  pestaña Fuerzas compara la aceleración lateral con la longitudinal.

### 5.7. Elegir canales en el panel lateral

Marca una casilla para añadir una señal a la gráfica activa o desmárcala
para quitarla. Si cierras el panel, vuelve a abrirlo con **Ver → Canales**
mientras estás en **Canales de telemetría**.

| Grupo | Qué contiene |
| --- | --- |
| **Piloto** | acelerador, freno, embrague, freno de mano, dirección y par en el volante |
| **Vehículo** | la velocidad que marca el velocímetro y la velocidad real sobre el suelo |
| **Motor** | revoluciones, marcha, combustible, turbo |
| **Chasis** | aceleración, velocidad, giro e inclinación del coche |
| **Suspensión** | recorrido, carga, velocidad del amortiguador, ángulo de dirección |
| **Neumáticos** | deslizamiento, fuerzas, temperatura, contacto con el suelo |
| **Derivados** | subviraje, transferencia de carga, uso de fricción y otros |
| **Circuito** | curvatura, pendiente, anchura, distancia a la línea de referencia |
| **Ayudas** | testigos de control de tracción, ABS, limitador de boxes, intermitentes |
| **Vuelta** | tiempo y posición en la vuelta |
| **Contexto** | coche, circuito, meteorología, tiempos de vuelta y parciales |

Busca por nombre, grupo, identificador del CSV o unidad. Puedes combinar
palabras sin tildes y buscar también el nombre inglés. Por ejemplo,
`wheel_FL` encuentra las señales de la rueda delantera izquierda.
*Disponibles* muestra los canales numéricos de la referencia. **Marcados**
muestra los de la gráfica activa. Puedes combinar ambos filtros sin
alterar las casillas ni su orden. Si falta un canal, se verá atenuado.
Abrir otra vuelta conserva la configuración de la gráfica.

Un preajuste guarda la selección de canales de una sola gráfica. Elige
**Predeterminados**, **Círculo de fricción**, **Transferencia de carga**
o un preajuste tuyo para sustituir los canales de la gráfica activa.
En **Acciones** puedes usar **Guardar…** o **Eliminar** para gestionar
tus preajustes, **Desmarcar todo** para vaciar la selección y **Expandir**
o **Contraer** para mostrar u ocultar los grupos.

**Ayuda → Guía de canales…** (<kbd>F1</kbd>) explica qué mide cada
canal, su unidad y cómo interpretarlo.

### 5.8. Leer las gráficas y sincronizar el cursor

**Distancia** compara la misma posición en metros desde la meta. Los
metros recorridos desde la parrilla antes del primer paso por meta son
negativos. **Tiempo** compara los segundos desde la primera muestra de
cada archivo. Usa este eje para examinar una parada o una captura sin
posición en pista. El mapa y la altimetría siguen el eje elegido.

- Mueve el cursor por una gráfica o usa la reproducción del mapa.
  En las páginas de análisis, junto al título verás las lecturas más
  cercanas al cursor y las de la referencia. Para una sola señal
  continua se indica también la diferencia si las cifras difieren.
- En **Canales de telemetría**, mira al pie de **Canales**. La tabla
  conserva la última posición al salir de la gráfica. Con tres o más
  vueltas puedes elegir cuál leer junto a L1 sin cambiar las trazas.
  Un guion indica que falta la lectura.
- La rueda del ratón acerca o aleja la vista a lo largo de la vuelta.
  Arrastra para desplazarte y haz doble clic para recuperar la vuelta
  entera. **Restablecer zoom** lo hace en todas las gráficas de la
  pestaña. En **Análisis** se desplazan juntas las gráficas de una
  página con el mismo eje. En **Canales de telemetría**, activa
  **Enlazar X** para sincronizarlas.

La leyenda identifica las vueltas. Si una fila muestra una sola señal,
cada vuelta tiene su color. Si muestra varias, cada señal tiene un
color y las vueltas se distinguen por el tipo de línea. Las franjas de
sí o no, como un bloqueo, se rellenan donde se activa la señal y tienen
un carril por vuelta.

Los cuatro gráficos de una misma magnitud comparten escala. En la vista
de cuatro ruedas, las delanteras van arriba y las traseras abajo. FL y
FR son la delantera izquierda y derecha. RL y RR son la trasera izquierda
y derecha. La gráfica de un pedal va del 0 al 100 %, una aceleración
se centra en cero y la velocidad empieza en cero. Algunos ejes dejan
fuera picos aislados para que se distinga el resto de la vuelta. Al
ampliar el eje horizontal se mantiene la escala vertical.

Con al menos dos vueltas comparables por distancia, la franja de
**Δ tiempo** mide segundos respecto a L1. Por encima de cero vas por
detrás y por debajo vas por delante. Si la referencia aporta parciales
de InSim, las líneas de puntos los sitúan. La línea amarilla discontinua
muestra, cuando se puede calcular, la diferencia acumulada al combinar
los mejores sectores. Se actualiza al final de cada sector. La trazada
teórica del mapa es una estimación geométrica distinta.

### 5.9. Exportar imágenes y datos

Espera a que termine la carga de las vueltas y comprueba la leyenda.
Para exportar la vuelta entera desde una gráfica ampliada, pulsa
**Restablecer zoom** antes de guardar.

En **Análisis**, usa **PNG** junto a la gráfica para guardar su imagen o
**CSV** para guardar sus datos. Las gráficas de distancia o tiempo
exportan el tramo visible. Los cuatro gráficos de rueda se guardan
juntos. El diagrama g-g incluye las dos coordenadas de cada punto.
La franja del delta tiene botones propios junto a la leyenda.

En **Canales de telemetría**, pulsa la gráfica que quieras exportar.
Si hay poco espacio, los botones se acortan a **PNG** y **CSV** y
conservan sus menús.

- **Exportar PNG…** guarda la imagen de la gráfica activa. La flecha
  ofrece **Gráfica activa…** y **Pestaña completa…**. Esta última incluye
  todas las gráficas de la pestaña, incluso en modo **Solo gráfica**, y
  el delta si está visible. La cabecera y la leyenda identifican coche,
  circuito, vueltas, tiempos y colores. Las gráficas por distancia o
  tiempo indican además el eje y el tramo.
- **Exportar CSV…** guarda la gráfica activa. Una gráfica de líneas da
  una fila por muestra visible y vuelta. Las barras dan una fila por
  vuelta con la media o la lectura del cursor. Una dispersión XY guarda
  cada par de valores. Las unidades se conservan aunque normalices las
  trazas para verlas en pantalla.
- Con **Distancia**, la flecha de **Exportar CSV…** permite agrupar una
  gráfica de líneas o todas las de la pestaña en intervalos de 5 m.
  Cada fila incluye posición, tiempo de vuelta, diferencia con la
  referencia y media de cada canal. Un suceso vale 1 si ocurrió en
  cualquier punto del intervalo. La marcha es la última registrada en
  ese tramo. Una celda vacía indica que las muestras carecían de lecturas
  de ese canal. Si faltan todas las muestras de un tramo, se interpolan
  los valores continuos cuando es posible, se conserva la marcha anterior
  y los sucesos se marcan con 0.
  Si los ejes están desenlazados, la exportación de toda la pestaña usa
  el tramo de la primera gráfica de líneas.

Las líneas que empiezan por `#` describen el contenido del CSV. Puedes
abrirlo en una hoja de cálculo o leerlo en Python con
`pandas.read_csv(ruta, comment="#")`.

Los CSV de las gráficas usan las unidades de pantalla y valores
redondeados. Para analizar las muestras originales o volver a abrir la
vuelta en Studio, conserva el [archivo de captura](#9-grabar-una-sesión).

[Volver al índice](#índice)

## 6. Amortiguadores

Marca una o dos vueltas en **Capturas**. La primera es A y se representa
con barras rellenas. La segunda es B y se dibuja como un contorno sobre
las barras de A. Si marcas más vueltas, solo se comparan las dos primeras.
Comprueba sus nombres en la leyenda.

Cada histograma indica con qué frecuencia se movió el vástago de esa rueda a
distintas velocidades. A la izquierda está la extensión y a la derecha, la
compresión. La altura de una barra es el porcentaje de muestras en ese
intervalo de velocidad, entre las muestras en movimiento. Las muestras con
el vástago inmóvil (0 mm/s) se excluyen aunque el coche circule. Si alcanzan
el 0,05 % en alguna de las vueltas, su porcentaje se muestra aparte para esa
rueda. Las cuatro ruedas y ambas vueltas comparten escala.

**Umbral de baja velocidad** fija las dos líneas discontinuas. Empieza
en 25 mm/s y admite de 5 a 100 mm/s. La zona central suele reflejar el
balanceo y el cabeceo. Los movimientos rápidos, fuera de las líneas,
pueden coincidir con baches o pianos. Las barras rayadas de los extremos
indican el porcentaje fuera del rango, por defecto más de 200 mm/s en
cada sentido. Se dibujan aparte para mantener la escala de las demás.

Con una vuelta, la tabla muestra la velocidad media en cada sentido y
los porcentajes en baja y alta velocidad. Con dos, compara las medias y
el porcentaje en alta velocidad. La cabecera destaca la mayor diferencia
en alta velocidad (B − A), con rueda, sentido y puntos porcentuales.
Mantén el mismo umbral al comparar dos tandas. Para localizar un movimiento
rápido, consulta la gráfica de velocidad del amortiguador en **Suspensión**.

**PNG** guarda los cuatro histogramas. **CSV** incluye la velocidad,
el umbral y el porcentaje de muestras por rueda y vuelta.

[Volver al índice](#índice)

## 7. Sectores

Usa esta pestaña para localizar el tramo con más tiempo por recuperar.
Si más de la mitad de las vueltas marcadas tienen el mismo número de
parciales de InSim, se usa la mediana de la posición de cada parcial.
La cabecera indica **Parciales de InSim**. En otro caso, la aplicación
divide la distancia en tres partes iguales.

- **Mejor suma** es el menor tiempo al sumar todos los sectores de una
  sola vuelta lanzada válida. El tiempo de paso por cada límite se
  interpola entre muestras. La suma puede diferir en milésimas del
  tiempo registrado en **Resumen** y **Tanda**.
- **Mejor teórica** suma el mejor tiempo de cada sector, aunque procedan
  de vueltas distintas. Cada sector identifica la vuelta que lo marcó.
- **Tiempo por ganar** resta la mejor teórica a la mejor suma. Por
  ejemplo, 90,40 s menos 90,10 s dejan 0,30 s entre ambas.

Pulsa el encabezado de una columna para ordenar la tabla. Cada celda
compara el tiempo con el mejor de su columna. El mejor se marca en verde.
La última columna muestra la **Suma de sectores** y la última fila,
la mejor teórica. Selecciona una vuelta lanzada para ver su mayor pérdida
y qué parte representa sobre el total perdido en esa vuelta. Si pierdes
0,20 s en un sector y 0,50 s en total, ese sector aporta el 40 %.

Las barras agrupan por vuelta las diferencias en segundos, con un color
por sector. Una salida desde parado se muestra atenuada y con barras de
contorno. Solo las vueltas lanzadas completas pueden marcar mejores
sectores. Una captura que no cubre todos los sectores se omite de la tabla.
Revisa los avisos de exclusión antes de interpretar el resultado.

**PNG** guarda la gráfica. **CSV** recoge la vuelta, si puede marcar
mejores sectores y la diferencia de cada sector respecto al mejor.

[Volver al índice](#índice)

## 8. Tanda

Marca los archivos de vuelta de una misma sesión. La aplicación los
ordena según se rodaron. El contador incluye las vueltas cargadas.
Las medias y la tendencia excluyen archivos de sesión, vueltas parciales,
salidas desde parado y vueltas de entrada y salida de boxes. Bajo los
indicadores se detallan las exclusiones y paradas.

En **Leer vuelta**, elige una vuelta para ver una línea vertical en
todas las gráficas y sus valores junto a cada título. Con dos o más
vueltas válidas del mismo coche y circuito, verás la diferencia con la
mejor. La diferencia con la anterior requiere dos vueltas consecutivas
de la misma sesión. **Todas las vueltas** recupera la vista general.

### 8.1. Ritmo y autonomía

- **Vuelta media** indica cuántas vueltas entran en la media.
  **Regularidad** da su desviación típica en segundos. Un valor menor
  indica tiempos más parecidos. **Mejor teórica** y su diferencia se
  calculan por sectores.
- **Tendencia de ritmo** estima el cambio en segundos por vuelta mediante
  una recta ajustada a los tiempos. Un valor positivo indica que vas
  perdiendo ritmo y uno negativo, que lo ganas. Con dos vueltas solo
  hay un intervalo. Comprueba las vueltas individuales antes de atribuir
  una tendencia al desgaste.
- **Consumo por vuelta** es la media en porcentaje del depósito. Las
  vueltas con repostaje no aportan consumo. **Autonomía** divide el
  combustible al final de la última vuelta válida con dato por el consumo
  medio. Se marca en ámbar por debajo de dos vueltas y en rojo por debajo
  de una.

La velocidad punta y los picos de aceleración indican en qué vuelta se
registraron. El pico longitudinal incluye tanto aceleración como frenada en
valor absoluto. Como en el análisis de una vuelta, los dos picos usan el
percentil 99 para reducir el efecto de valores aislados.

### 8.2. Gráficas por vuelta

1. **Tiempos por vuelta** marca la mejor con una línea discontinua.
   Los puntos huecos quedan fuera de la media. Una flecha en el borde
   indica que el tiempo se sale de la escala.
2. **Combustible restante al final de la vuelta** indica el porcentaje
   de depósito que queda.
3. **Combustible gastado por vuelta** usa su propia escala. Si repostaste,
   falta la barra de esa vuelta.
4. **Temperatura de neumáticos al final de la vuelta** usa la última
   lectura de la temperatura del aire interior de cada neumático.
5. **Carga vertical máxima (suspensión)** muestra el máximo de cada rueda.
   Un pico puede corresponder al paso por un piano.
6. **Uso de fricción p95 (saturación del círculo)** muestra el nivel
   que supera aproximadamente el 5 % de las muestras de cada rueda.
   La línea en 1,0 marca el límite estimado.
7. **Índice de agarre (por rueda)** es el agarre que le quedó a cada
   neumático de media durante la vuelta, de 0 a 100. LFS da la parte de la
   zona de contacto que desliza; el resto es el agarre que queda, el
   porcentaje que el overlay enseña en directo. Un neumático más exigido, o
   más tiempo cerca de su límite, marca menos.
8. **Trabajo de amortiguadores — velocidad RMS del vástago** muestra la
   raíz de la media de los cuadrados de la velocidad. Los movimientos
   rápidos pesan más en la cifra.

La leyenda **Ruedas** permanece visible al desplazarte. Se ocultan las
gráficas sin datos. Usa **PNG** o **CSV** en la gráfica que quieras
guardar. Para comparar, por ejemplo, un aumento de temperatura con una
pérdida de ritmo, comprueba también combustible y deslizamientos en esas
mismas vueltas.

[Volver al índice](#índice)

## 9. Grabar una sesión

La barra de captura sigue disponible mientras analizas vueltas o sigues
a un piloto. Informa por separado del enlace con InSim y del recuento
de muestras.

### 9.1. Iniciar y detener

1. Antes de salir del garaje, comprueba el espacio de trabajo y los
   ajustes de captura. Para guardar archivos, desmarca **Solo overlay
   (sin grabar CSV)**.
2. Pulsa **● CAPTURAR**. Puedes hacerlo en los menús, en el garaje o en
   pista. El botón queda atenuado mientras arranca la captura. La línea
   bajo la luz indica qué está esperando.
3. Conduce desde la vista del piloto o una vista personalizada. Si hace
   falta, pulsa V en LFS para cambiar de cámara. Comprueba que aumenta el
   contador de muestras. **Vueltas grabadas** cuenta las vueltas completas
   escritas al pasar por meta. El tramo hasta el primer paso por meta y la
   vuelta que corta **■ DETENER** no son vueltas: el contador añade
   «(+ vuelta de salida)» por ellas.
4. Pulsa **■ DETENER** y deja que Studio termine de escribir. Comprueba
   los nuevos archivos en **Capturas**. Si aparece un error, léelo
   antes de volver a empezar.

El botón cambia a **■ DETENER** en cuanto arranca el proceso. La grabación
de muestras comienza cuando superas los 3 m/s (10,8 km/h). Una cámara
exterior puede interrumpir OutSim aunque OutGauge siga activo. Studio
necesita ambos para formar muestras completas. El modo de solo overlay
oculta los contadores de grabación y no guarda nada en el espacio de
trabajo.

### 9.2. Luz de conexión

Studio busca LFS cada dos segundos, incluso con la grabación detenida.
Usa una conexión InSim llamada `RaceEngineer UI` para consultar el
estado. La captura establece su propia conexión al iniciarse.

| Luz | Cómo interpretarla |
| --- | --- |
| Gris | Studio está buscando LFS o aún no ha detectado el juego en este equipo. |
| Ámbar | InSim está en espera, en reconexión o sin respuesta válida. Comprueba el mensaje junto a la luz y el puerto. Si LFS está en otro equipo, Studio no puede detectar si está abierto. |
| Verde | InSim está conectado. El texto puede indicar versión de LFS, circuito, coche y cámara. Con **Solo overlay (sin grabar CSV)** la luz permanece verde durante la captura. |
| Roja | La captura está conectada en modo de grabación CSV. Comprueba que aumenten las muestras para confirmar que el coche envía datos. |

La luz verde confirma la conexión con InSim. Las señales de las ruedas
y las del cuadro de instrumentos llegan por separado a través de OutSim
y OutGauge. Si falta uno de esos grupos, revisa [Conexión con LFS](#2-conexión-con-lfs).

### 9.3. Ajustes de captura

Abre **Ajustes…** en la barra o **Configurar LFS… → Ajustes de captura…**.
Studio recuerda los valores para la siguiente captura.

| Campo | Qué poner |
| --- | --- |
| **Nombre base del archivo** | el comienzo del nombre de los archivos (`stint` si no lo cambias) |
| **Host de InSim** | `127.0.0.1` cuando LFS está en este equipo |
| **Puerto de InSim** | 29999, salvo que hayas usado otro número en `/insim` |
| **Puerto de OutSim**, **Puerto de OutGauge** | 30000 y 30001, salvo que los hayas cambiado en LFS |
| **Solo overlay (sin grabar CSV)** | márcalo para usar el overlay sin grabar CSV |

**Compartir con otros programas** reenvía los paquetes recibidos
mientras la captura está activa. Usa un puerto de entrada distinto
para cada flujo y envía copias a las otras aplicaciones. El reenvío
también funciona en el modo de solo overlay.

| Campo | Qué hace |
| --- | --- |
| **Crew Chief** | abre Crew Chief con LFS elegido al empezar una captura y le envía una copia de OutSim |
| **SimHub** | envía una copia de OutSim al puerto 63393 y de OutGauge al puerto 63392, donde escucha SimHub |
| **Enviar OutSim también a:**, **Enviar OutGauge también a:** | Un puerto (`4445`), o un host y un puerto para otro equipo (`192.168.1.20:30000`), separados por comas |

Crew Chief es un programa aparte, con su propio instalador. Marca su casilla y
empieza una captura: Studio lo abre con LFS elegido. Si Studio no lo encuentra
en este PC, **Descargar Crew Chief** baja el instalador de
[thecrewchief.org](https://thecrewchief.org/) y **Elegir CrewChiefV4.exe** te
permite indicar dónde está la copia que ya tienes. Con LFS en este PC no hay que
cambiar nada en `cfg.txt`: la captura y Crew Chief comparten el puerto 30000. Si
Crew Chief ya está abierto, Studio lo deja como está.

Si otro programa necesita un puerto de la captura, o LFS está en otro PC,
Studio propone un puerto libre a partir de 30002 para OutSim o de 30003 para
OutGauge. Guarda los ajustes. Con LFS cerrado, repite el paso 2.1 con los
valores nuevos. Por ejemplo, la línea de OutSim puede quedar como
`OutSim Port 30002`.

Mantén desactivada la configuración automática de LFS en SimHub cuando
uses este método. Comprueba los destinos antes de conducir. El reenvío
comparte tu telemetría en directo.

#### Elegir qué te dice Crew Chief

Con la casilla marcada y el programa instalado, **Crew Chief** aparece junto a
**Observador**. Ahí eliges si empieza a hablar enseguida, qué te dice, con qué
frecuencia y en qué unidades. El volumen, las voces, los botones y el
reconocimiento de voz están en su propia ventana: **Abrir Crew Chief** arranca
el programa y **Mostrar su ventana** la trae al frente.

Crew Chief lee sus ajustes al abrirse. Si está cerrado, **Guardar** los deja
listos para la próxima vez. Si está abierto, el botón dice **Guardar y reiniciar
Crew Chief**, porque Studio tiene que cerrarlo y volver a abrirlo. Evítalo en
mitad de una carrera: si se reinicia ahí, Crew Chief pierde la cuenta de las
vueltas. Con una captura en marcha, la pestaña te lo recuerda encima del botón.

Studio solo cambia lo que tú eliges, en el perfil que usa Crew Chief. Hay una
excepción. Crew Chief tiene una lista de los juegos que ofrece y una instalación
nueva no incluye LFS, así que Studio lo añade antes de abrir el programa.

### 9.4. Registro de captura

**Ver → Registro de captura** abre los mensajes del proceso de grabación.
Si el contador de muestras sigue a cero, busca al final del registro un
conflicto de puertos, una dirección inaccesible o un error de escritura.
La aplicación también genera [registros de diagnóstico](#16-archivos-y-copias-de-seguridad).

### 9.5. Archivos y recuperación

Studio guarda un CSV por vuelta en el espacio de trabajo, en la
[carpeta de su circuito, su coche y su tanda](#44-ordenar-las-vueltas-en-carpetas).
El archivo aparece al terminar la vuelta. Si la grabación se corta, la
vuelta en curso se conserva como vuelta parcial. Si también se cerró Studio,
esa vuelta aparecerá la próxima vez que grabes. Las grabaciones de versiones
anteriores incluyen además un archivo de sesión con toda la tanda.

- Los archivos individuales llevan el coche, el circuito y el número de
  vuelta en el nombre. La vuelta 00 cubre desde el inicio de la captura
  hasta el primer paso por meta. Puede ser una salida de boxes o una salida
  desde la parrilla. Se conserva también la vuelta en curso al pulsar
  **■ DETENER**. En **Capturas** verás **(parcial)** o **(salida)** según
  corresponda. Un nombre es así: `stint_20260705-105953_XFG_BL1_lap01.csv`,
  con el momento en que empezó la tanda, el coche, el circuito y la vuelta.

Studio escribe mientras conduces y usa el tiempo de LFS cuando está
disponible. Si la barra de captura indica un error de escritura, detén la
captura, comprueba el espacio libre y los permisos de la carpeta e inicia
otra grabación. Un archivo `.csv.part` puede contener solo una parte de
la vuelta. Déjalo fuera de las comparaciones.
Tras una interrupción, revisa la última vuelta antes de
compararla. Si reinicias LFS durante una captura, Studio intenta recuperar
la conexión. Vuelve a activar InSim en LFS y comprueba que aumente el
contador de muestras.

[Volver al índice](#índice)

## 10. La pestaña Overlay

En **Overlay** eliges las ventanas que verás sobre LFS. Puedes ajustar
su aspecto antes de entrar en pista.

Si eres espectador, marca **Realización** para
[cambiar la cámara de LFS](#109-realización). Este panel de escritorio
independiente funciona sin captura. Los siguientes pasos corresponden a las 26
capas de pilotaje.

1. En **Capas**, pulsa el nombre de una capa para leer su descripción y
   probar los ajustes en la **Vista previa con datos de ejemplo**.
   Seleccionar el nombre deja la ventana en su estado actual.
2. Marca la casilla para mostrar la capa. **Marcar todas** activa las 26
   capas de pilotaje. **Desmarcar todas** oculta las ventanas y desmarca
   **Realización**. Con **Recuperar selección** vuelves a la selección
   anterior, incluso después de reiniciar Studio.
3. Pulsa **● CAPTURAR** en la barra superior para recibir datos reales.
   Si quieres conducir sin guardar vueltas, marca antes **Solo overlay
   (sin grabar CSV)** en **Ajustes de captura…**.

Para empezar con pocas ventanas, prueba **Luces de delta** y **Agarre** en
práctica. En carrera puedes añadir **Radar**, **Banderas** y
**Vueltas de combustible**. La aplicación recuerda las capas marcadas, su
posición, tamaño y opacidad.

### 10.1. Las 26 capas

**Tiempos**

| Capa | Lectura |
| --- | --- |
| **Luces de delta** | Compara el tiempo al pasar por el mismo punto de tu mejor vuelta de la captura. Desde el centro se encienden luces verdes hacia la izquierda si ganas tiempo (`−0.024 s`, 24 milésimas) y rojas hacia la derecha si lo pierdes (`+0.054 s`, 54 milésimas). |
| **Aguja de delta** | La misma lectura en media esfera con aguja. La aguja está vertical cuando no hay diferencia. Se inclina a la izquierda, hacia el verde, si ganas y a la derecha, hacia el rojo, si pierdes. |
| **Luces de delta de velocidad** | Compara la velocidad en ese punto. Aquí ganas al ir más rápido, en verde hacia la derecha. Si vas más lento, se encienden luces rojas hacia la izquierda. La escala es de ±20 km/h. |
| **Aguja de delta de velocidad** | La misma comparación de velocidad en media esfera con aguja. |
| **Información de sesión** | Tipo de sesión, posición, vuelta, tiempos actual, anterior y mejor, delta, diferencias y clasificación. En una carrera a vueltas, `9/20` significa que el piloto va por la novena de veinte. El único aviso de la vista compacta es tu [sanción activa](#122-seguir-la-sesión), en naranja entre las diferencias. La clasificación ampliada muestra las sanciones de cada piloto y marca los abandonos con un aspa gris. |
| **Diferencia delante**, **Diferencia detrás** | Puesto del rival, distancia y diferencia en segundos. Dan prioridad al orden de la clasificación. Si falta un puesto, pueden usar la proximidad física. |
| **Ritmo** | Tus diez últimas vueltas enteras en una línea. Una vuelta está más alta cuanto más rápida fue, y un punto blanco marca la mejor. En carrera, el coche que va un puesto por delante y el que va uno por detrás tienen su propia línea, con los colores del mapa. **Tendencia** indica cuánto cambia tu tiempo en cada vuelta: en verde y negativo mientras mejoras. |

Las cuatro capas de delta necesitan una vuelta completa de meta a meta en la
captura. Si sales de parrilla, la vuelta de salida no sirve de referencia. Un
guion indica que falta la comparación. `+0.000` indica empate al milisegundo.
La vuelta que fijas para analizar archivos se usa por separado. Más allá de la
escala se encienden todas las luces de ese lado, la aguja espera en el extremo
y la cifra sigue cambiando. Puedes ir más rápido en una salida y seguir
perdiendo tiempo en la vuelta si has cedido más en la frenada.

**Ritmo** solo dibuja vueltas enteras. Una **P** al pie marca una visita a
boxes, tras la que empieza otra línea. La tendencia usa las cinco últimas
vueltas desde tu última parada, sin las que son más de un 3 % más lentas que
la mejor de ellas, y necesita al menos cuatro. En práctica y clasificación la
capa muestra solo tus vueltas.

En la clasificación, busca tu fila celeste. En carrera, compara la
vuelta en curso, la última vuelta, la diferencia con el líder, el
intervalo con el rival anterior y las paradas. En práctica y clasificación
se compara la mejor vuelta. Los [colores del puesto y de los tiempos](#122-seguir-la-sesión)
coinciden con los del Observador. Los segundos de las capas de diferencias
y de la clasificación en carrera indican cuánto hace que el coche de
delante pasó por donde está ahora el de detrás. Así, una diferencia
constante se lee igual en una recta que en una curva lenta. Si el de
delante se para, los segundos bajan a medida que el otro se acerca. Tras
una salida desde parado, al conectar y después de un salto en una
repetición, aparecen cuando el coche de detrás llega a donde estaba el de
delante en ese momento. Hasta entonces, las capas de diferencias muestran
solo la distancia.

**Coche**

| Capa | Lectura |
| --- | --- |
| **Marcha** | Marchas hacia delante en blanco, punto muerto (`N`) en celeste y marcha atrás (`R`) en amarillo. |
| **Luces de cambio** | Quince luces en fila, como las del volante de un monoplaza, y debajo la cifra. Se encienden una a una desde el 60 % del límite de RPM configurado: cinco verdes, cinco rojas y cinco azules, estas desde el 84 %. Al 95 % empiezan a parpadear otras dos, naranjas, al final de la fila: es el momento de subir de marcha. Al llegar al límite, las quince se ponen azules. LFS no dice el límite de revoluciones de un coche, pero sí enciende su testigo de cambio. Si lo enciende sin que haya ninguna luz de la fila encendida, el límite es demasiado alto para ese coche y la fila muestra **Baja el límite de RPM en Studio** hasta que lo cambies. |
| **Cuentarrevoluciones** | Esfera con aguja, numerada en miles de rpm, y debajo la cifra exacta. El amarillo y el rojo empiezan en el 84 % y el 95 % del límite de RPM configurado, donde se encienden las azules y las naranjas de **Luces de cambio**. |
| **Velocidad** | Velocidad en km/h. Un `0` con el coche detenido es una lectura válida. |
| **Velocímetro** | Esfera con aguja, en km/h, y debajo la cifra exacta. Si pasas del final de la escala, la aguja espera ahí y la cifra sigue subiendo. |
| **Pedales y dirección** | El embrague, el freno y el acelerador, en el orden que tienen en el coche, se llenan a medida que los pisas. El volante gira cuatro veces más que las ruedas delanteras para que veas las correcciones pequeñas. La cifra es el ángulo real de las ruedas, con una flecha hacia el lado al que giran. La dirección necesita OutSim ampliado (`OutSim Opts 1ff`). Sin él aparece un guion y el volante se atenúa. |
| **Combustible %** | Nivel junto a un surtidor, sobre una tira con marcas cada cuarto de depósito. Amarillo por debajo del 15 % y rojo por debajo del 5 %. |
| **Vueltas de combustible** | Junto al surtidor, la autonomía según el consumo reciente. Si se puede estimar el combustible al terminar la carrera, debajo aparece el margen en meta, junto a una bandera a cuadros, y su color es el aviso. Ese margen se oculta en la calle de boxes. |
| **Agarre** | Los cuatro neumáticos vistos desde arriba, cada uno en su sitio alrededor del coche. Un neumático se vacía según pierde agarre y se enciende entero con una señal cuando se bloquea, patina o desliza. La sección 10.5 explica los colores y las señales. |
| **Tendencia de agarre** | Cómo va ese agarre de una vuelta a otra, en líneas. Cada una de tus diez últimas vueltas enteras lleva el nivel medio de cada neumático en ella: una vuelta queda más arriba cuanto más agarre les quedó a los neumáticos. La línea gruesa amarilla, con un punto en cada vuelta, es la media de los cuatro. Las líneas finas son los neumáticos, cada uno con el color que tiene su rueda en **Análisis**, y junto al dibujo está la última cifra de cada uno, en tanto por ciento. **Tendencia** es cuánto cambia la media con cada vuelta: roja y negativa mientras queda menos agarre. |
| **Medidor de g** | El punto va hacia donde las gomas empujan al coche: arriba al acelerar, abajo al frenar y hacia el lado al que giras. Entre un anillo y otro hay medio g, o uno entero si la escala pasa de 3 g. El punto es verde por debajo de 0,5 g, amarillo desde 0,5 g y naranja desde 1 g. Si llega al borde, la cifra sigue indicando el total. |

**Carrera**

| Capa | Lectura |
| --- | --- |
| **Banderas** | Dos luces piloto que siguen en su sitio mientras esté marcada la casilla. La azul, a la izquierda, se enciende con la bandera azul del piloto observado. La amarilla, a la derecha, cuando LFS señala un coche lento o detenido. Pueden encenderse las dos a la vez. |
| **Limitador de boxes** | Se mantiene visible mientras esté marcada la casilla. Un piloto naranja se enciende con el limitador activo y parpadea hasta que bajas al límite. En pista, con el limitador apagado, solo muestra **LIMITADOR APAGADO** y el límite de velocidad de boxes configurado. En la calle de boxes o con el limitador activo también muestra tu velocidad, la diferencia respecto al límite y un aviso si vas demasiado rápido. |
| **Radar** | Vista de 360° de los coches cercanos en un instrumento redondo. Tu flecha verde queda en el centro y apunta hacia arriba. Los demás coches son flechas con los colores del [mapa](#108-mapa-en-directo-y-colores), giradas hacia donde apunta cada uno. La luz de un lado se enciende cuando un coche entra por ahí en el anillo rojo. |
| **Tráfico en pista** | Tu flecha verde queda en el centro de un tramo de pista. Arriba aparecen hasta tres coches por delante y abajo hasta tres por detrás, con los colores del mapa. Los más cercanos quedan junto a ti. A la izquierda ves los metros siguiendo la pista y, en carrera, a la derecha el puesto. |
| **Círculo de carrera** | La vuelta entera como un círculo en un instrumento redondo, con la meta arriba. Cada coche es una flecha con los colores del mapa, en la parte de la vuelta que lleva recorrida, y todos giran en el sentido de las agujas del reloj. Tu flecha es la más grande. Un coche en la calle de boxes es más pequeño y va por dentro de la pista. Las marcas que cruzan la pista son los finales de los sectores y las del borde dividen la vuelta en doce. |
| **Mapa del circuito** | Sitúa los coches en un trazado reconocido con los datos de posición de InSim. Cada flecha apunta hacia el morro del coche. Si falta la orientación, el marcador no indica dirección. |
| **Trazada teórica** | La pista gira bajo tu coche con la trazada teórica dibujada. Cuando la trazada no pasa por debajo del coche, se enciende una luz en el lado donde está. Las cifras son la parte de esta vuelta y de la anterior que has ido sobre ella. Consulta [la trazada bajo tu coche](#la-trazada-bajo-tu-coche). |

**Tendencia de agarre** dibuja las mismas vueltas enteras que **Ritmo**, y
una **P** al pie marca una visita a boxes, tras la que empieza otra línea. El
nivel baja cuando los neumáticos dan menos con la misma conducción, y también
cuando les pides más, así que léela junto a **Ritmo**. Vueltas más lentas en
las que queda menos agarre apuntan a los neumáticos. Vueltas más rápidas en
las que queda menos agarre indican que estás apretando más. La tendencia usa
las cinco últimas vueltas desde tu última parada y necesita al menos cuatro.

Cuando se muestra la diferencia, la cifra es verde si vas al menos
1 km/h por debajo del límite, roja si lo superas en más de 1 km/h y
amarilla en el intervalo restante. Respeta el límite real aunque la
cifra siga amarilla. Si se pierde la señal, las luces de **Banderas**
se apagan y todos los paneles se atenúan, también en RV.

### 10.2. Colocar las ventanas

- La clasificación, las diferencias, el ritmo y la tendencia de agarre
  aparecen a la izquierda, los instrumentos del coche abajo, con el círculo de
  carrera encima de ellos en el centro, y las alertas, el tráfico y el radar a
  la derecha. El mapa se abre a la derecha en pantallas anchas y a la izquierda
  en las estrechas. Si al activarlo por primera vez otra capa ocupa su sitio,
  Studio prueba el lado opuesto. Respeta las posiciones y tamaños que ya
  guardaste.
- Arrastra la ventana para moverla y su esquina inferior derecha para
  cambiar el tamaño. El contenido se adapta al espacio disponible.
- Puedes colocar cualquier capa antes de iniciar la captura, también
  **Banderas**. Desbloquea el overlay y arrastra la ventana. Hasta que
  lleguen datos se ve atenuada y muestra **SIN DATOS**.
- Al pie de **Overlay**, marca **Bloquear el overlay (los clics pasan al
  juego)** para que los clics lleguen a LFS. Desmarca la casilla para mover o
  redimensionar las ventanas. LFS conserva el control del teclado.

Si dejan de llegar datos durante unos 1,5 s, las ventanas se atenúan y
muestran **SIN DATOS**. Comprueba que la captura sigue activa y que LFS
está enviando telemetría.

Las ventanas usan letras dibujadas para esta aplicación al estilo de las que
muestra LFS mientras conduces. Tus tres tiempos de vuelta en
**Información de sesión**, los segundos de las capas de diferencias, las
vueltas de combustible y las cifras del velocímetro y del cuentarrevoluciones
usan los dígitos de un cronómetro. Los caracteres que no están en estas
fuentes, como los chinos, usan una fuente del sistema.

### 10.3. Ajustar una capa

Pulsa el nombre de la capa. En **Opacidad del fondo**, mueve el
deslizador o escribe un valor del 0 % al 100 %. Las cifras se mantienen
opacas y llevan un contorno oscuro cuando el fondo es tenue.
**Tamaño original** recupera el tamaño inicial incluso con la capa oculta.

| Capa | Ajuste | Valor inicial y margen de ajuste |
| --- | --- | --- |
| **Luces de delta**, **Aguja de delta** | **Fondo de escala (±)** | 2000 ms a cada lado. Admite de 200 a 10 000 ms. Es el mismo para las dos capas. |
| **Luces de cambio**, **Cuentarrevoluciones** | **Límite de RPM** | 8000 rpm. Admite de 2000 a 20 000 rpm. Es el mismo para las dos capas. Determina dónde se encienden y parpadean las luces, dónde acaba la escala de la esfera y dónde empiezan su amarillo y su rojo. |
| **Velocímetro** | **Fondo de escala** | 300 km/h. Admite de 100 a 500 km/h. Es el último valor de la esfera. |
| **Medidor de g** | **Fondo de escala** | 2 g en el borde. Admite de 0,5 a 4 g. |
| **Limitador de boxes** | **Límite de velocidad** | 80 km/h. Admite de 20 a 200 km/h. Ajusta el valor al límite de la sesión. Este control solo cambia la indicación. |
| **Radar** | **Escala** | 30 m. Admite de 5 a 200 m. |
| **Radar** | **Rojo**, **Amarillo**, **Blanco** | Anillos a 2, 5 y 12 m. Admiten de 0,5 a 50 m, de 1 a 80 m y de 2 a 200 m respectivamente. Mantén las distancias en orden creciente. |
| **Información de sesión** | **Disposición compacta** | Oculta la clasificación y conserva los datos del piloto y el nombre del líder. También puedes alternar las vistas con doble clic en la ventana desbloqueada. |
| **Mapa del circuito** | **Trazada teórica** | Apagada. Márcala para dibujar en el mapa la trazada teórica del circuito. |

Las esferas, el radar y la luz del limitador de la vista **Piloto** del
Observador siguen estos mismos ajustes.

### 10.4. LFS a pantalla completa

Pulsa **Pantalla y RV** debajo de la lista de capas. En
**Compatibilidad de pantalla**, **Modo de ventana sin bordes** mantiene
las ventanas del overlay encima de otras ventanas. Viene activado.

En pantalla completa exclusiva, Windows impide dibujar estas ventanas sobre
el juego. Usa LFS en ventana o, con LFS cerrado, configura
`Full screen window 1` en su `cfg.txt`. Esta limitación del escritorio no
afecta al visor de RV. **Configurar LFS…** lo hace por ti con
**Modo de pantalla** en **En ventana**.

### 10.5. Leer el agarre de cada rueda

Los cuatro neumáticos se ven desde arriba, cada uno en su sitio alrededor
del coche. Los dos de arriba son los delanteros (`FL` y `FR`) y los dos de
abajo, los traseros (`RL` y `RR`). La izquierda y la derecha coinciden con
los lados del coche. Un neumático está tan lleno como la parte de su huella
que aún se adhiere a la pista, según la fracción que desliza en LFS. El
nivel se suaviza para facilitar la lectura. Un neumático vacío puede seguir
generando mucha fuerza.

El color depende del nivel. Es verde del 31 al 100 %, amarillo del 16 al
30 %, naranja del 1 al 15 % y rojo al 0 %. Un neumático gris y vacío está
descargado o no tiene lectura. Cuando un neumático se bloquea, patina o
desliza, se enciende entero con el color de su señal.

| Señal y color | Interpretación |
| --- | --- |
| Candado sobre rojo oscuro | Bloqueo. La rueda gira demasiado despacio para la velocidad del coche. |
| Flecha circular sobre blanco | Patinaje. La rueda gira demasiado deprisa. |
| Doble flecha sobre azul claro | Deslizamiento lateral. La rueda se desplaza de lado respecto a su orientación. |

Si a un neumático le ocurren varias cosas a la vez, las señales se lo
reparten. Permanecen encendidas al menos medio segundo para que veas
sucesos breves, y el borde conserva el color del nivel. El amarillo por sí
solo puede corresponder a una curva bien aprovechada. Si aparece **sin
telemetría de ruedas**, revisa la configuración de OutSim de la sección 2.

### 10.6. Estimar el combustible hasta la meta

La autonomía divide el combustible actual entre el consumo medio de
hasta tres vueltas completas recientes. Hace falta al menos una vuelta
entre dos pasos por meta con lecturas válidas. Las vueltas con repostaje,
saltos de nivel o datos ausentes se excluyen. Mientras solo se muestra
la autonomía, el amarillo avisa por debajo de dos vueltas y el rojo por
debajo de una.

En una carrera a un número fijo de vueltas, la cifra junto a la bandera a
cuadros estima cuánto sobraría o faltaría si mantuvieras ese consumo. Se
calcula al pasar por meta con el combustible de ese instante. Por eso puede
mantenerse estable mientras baja la autonomía. Un margen de `+0.9` equivale
a casi una vuelta de sobra. De cero a menos de media vuelta aparece en
amarillo y un déficit como `−0.4`, en rojo. El margen se oculta si vas
doblado, ya has terminado o faltan datos fiables.

### 10.7. Distinguir rivales y tráfico

Usa **Radar** para comprobar si hay espacio a tu lado. El instrumento tiene
una luz roja a cada lado. Se enciende cuando un coche entra por ese lado en el
anillo rojo, que se mide hasta su carrocería. Con un coche dentro del anillo
justo delante o detrás, se encienden las dos. Los anillos amarillo y blanco
solo sirven de guía de distancia.

La cifra del cristal es la distancia hasta el borde. Al acercarse un coche, el
radar amplía la vista en dos pasos. Con los ajustes iniciales pasa de 30 a 15
y a 10 m. Cuando un rival de los que siguen las capas de diferencias queda más
allá del borde, una flecha pequeña encima o debajo del cristal indica a
cuántos metros va por delante o por detrás.

Usa **Tráfico en pista** para buscar un hueco. Ordena los coches por distancia
a lo largo del circuito, incluso al cruzar la meta. El tramo de pista no está
a escala: el coche siguiente queda siempre una fila más allá. Incluye a los
doblados y omite los coches en boxes. Por ejemplo, puedes tener a un doblado a
12 m y a tu rival por posición a varios segundos. Ambas lecturas son
compatibles. Hace falta un trazado reconocido e información de posición de
InSim. **Datos parciales** avisa de posiciones incompletas o aproximadas. Si
entras en boxes, la lista se sustituye por **EN BOXES**.

Usa **Círculo de carrera** para valorar una parada en boxes. Enseña la vuelta
entera de un vistazo: la meta está arriba y los coches giran en el sentido de
las agujas del reloj, así que el coche que llevas delante en la pista es la
siguiente flecha en ese sentido. La capa no calcula nada. Si una parada te
cuesta un cuarto de vuelta, mira un cuarto de círculo por detrás de tu flecha:
los coches que hay allí son aquellos entre los que saldrías. Un coche en la
calle de boxes se dibuja por dentro de la pista, a la altura del punto en el
que está. El círculo representa distancia a lo largo de la vuelta, no tiempo,
así que los coches se juntan en las zonas lentas. Hace falta un trazado
reconocido que se cierre sobre sí mismo e información de posición de InSim.
Si falta algo, el cristal dice qué.

### 10.8. Mapa en directo y colores

En **Overlay**, busca **Carrera** y pulsa **Mapa del circuito** para
ver la leyenda y probar la capa con datos de ejemplo. Marca su casilla
para mostrarla sobre LFS. Viene desactivada. Puedes usarla en práctica,
clasificación y carrera, con independencia de la página del Observador.
Para ver las trazadas de vueltas guardadas, abre el
[mapa de análisis](#131-mapa-del-circuito).

LFS envía estas posiciones unas diez veces por segundo. El overlay lleva cada
flecha adelante desde su última posición, a la velocidad del coche y con su
giro, para que se mueva con suavidad. El Observador mueve las flechas entre
las posiciones que ya ha recibido.

La capa muestra todo el circuito hasta que la acercas:

1. Haz clic en la lupa de la esquina inferior izquierda de la capa, sobre
   LFS.
2. Gira la rueda del ratón o usa − y +. El mapa acercado sigue al coche
   observado con el norte arriba, y su título indica cuántos metros abarca.
3. El botón del marco o un doble clic devuelven el circuito completo.
4. Vuelve a hacer clic en la lupa al terminar. Hasta entonces los botones
   siguen a la vista; después, ni la rueda ni un clic accidental cambian
   nada.

Studio recuerda el zoom. Con los overlays bloqueados, la capa no responde al
ratón.

Para ver la trazada teórica sobre la pista, selecciona **Mapa del circuito**
en la lista de capas y marca **Trazada teórica**. Es la misma línea que en el
mapa de Análisis: la más suave que mantiene el coche entero dentro de la
pista. No tiene en cuenta qué coche llevas ni al piloto. Con el mapa acercado
se ve por dónde pasa dentro de la pista.

Todos los mapas usan líneas transversales sin rótulos. La meta es
blanca y una flecha junto a ella indica el sentido de marcha. Todos los
parciales son de color gris claro. En los dos mapas en directo solo se
marcan si el cronometraje es estándar y los nodos son válidos y
compatibles con el trazado incluido. La marca se sitúa en el nodo del
circuito, que puede quedar a unos metros de la línea exacta. Los
tiempos de cada sector los da LFS.

En el overlay, la pista permanece fija y cada flecha gira con el coche. Un
cuadrado indica que falta la orientación. Cada coche es la misma flecha en
todas las capas y en el Observador, y solo cambia su color. El coche observado
es siempre verde vivo. La **P** señala los coches en boxes. Marcar un mejor
tiempo no cambia el color de la flecha. Activa la capa **Banderas** para ver
los avisos de bandera azul y amarilla.

Para los demás coches en carrera, «delante» y «detrás» se refieren al
puesto en la clasificación. Todos los pilotos siguen el mismo código
de color, incluidos los de la IA.
La paleta se mantiene aunque personalices los colores en el juego.

| Otro coche | Por delante de ti | Por detrás de ti |
| --- | --- | --- |
| Menos de una vuelta de diferencia | Verde oscuro | Rojo |
| Una vuelta completa o más de diferencia | Amarillo pálido | Rosa |

La diferencia de vueltas se mide sobre la pista, no con los contadores de
vueltas. Si dos coches completan la misma vuelta con un segundo de
diferencia, conservan sus colores habituales aunque durante ese segundo sus
contadores de vueltas sean distintos. En práctica y clasificación, o si
falta el orden de carrera, los otros coches aparecen en un tono neutro.

Los colores intensos son rivales directos y los pálidos están a una vuelta
completa. También se diferencian por su claridad, para que los distinga
quien confunde el rojo y el verde.

En carrera, los tres primeros puestos son oro, plata y bronce, sea cual
sea la diferencia de vueltas. Tu coche es la excepción: sigue verde
también en el podio.

El overlay conserva el fondo liso aunque actives la imagen aérea en
Análisis u Observador. La capa necesita un trazado reconocido y
posiciones de InSim. Si faltan
los datos del trazado, el [Observador](#122-seguir-la-sesión) aún puede
mostrar la posición relativa de los coches sobre un fondo sin circuito.

#### La trazada bajo tu coche

Con **Trazada teórica** puedes seguir la trazada sin buscarte en el mapa. Tu
coche se queda quieto mientras la pista viene hacia él y gira, con la línea
del mapa de Análisis dibujada. La capa necesita un circuito reconocido y los
datos de posición de InSim.

- Cuando la trazada no pasa por debajo del coche, se enciende una luz en el
  lado donde está. Ve hacia la luz para volver a ella.
- La cifra grande es la parte de esta vuelta que has ido sobre la trazada. La
  pequeña, debajo, es la de la vuelta anterior. LFS no dice qué ancho tiene
  cada coche, así que la cuenta toma 1,8 m para todos.
- La banda a cuadros es la meta. Las rayas gris claro marcan el final de cada
  sector, como en los mapas.
- La calle de boxes aparece junto a la pista, en un gris más oscuro, en los 83
  trazados con recorrido de boxes conocido. Mientras estás en ella, la luz
  sigue apagada y la distancia no cuenta.
- Haz clic en la lupa para ver más o menos pista por delante. La rueda del
  ratón y los botones − y + funcionan entonces como en el mapa, y Studio
  recuerda la distancia.

### 10.9. Realización

En el equipo de Studio, entra como espectador en una sesión en directo o
abre una repetición multijugador (`.mpr`) en LFS.
[Activa InSim local](#22-insim-dentro-de-lfs) (`127.0.0.1`), detén la
captura si la hay y marca **Realización** en **Overlay**. Studio se conecta
directamente a LFS sin leer archivos del juego ni abrir un navegador.
Arrastra el panel por la cabecera. Sigue aceptando clics aunque bloquees las
capas de pilotaje.

Si el control no está disponible, comprueba que eres espectador o que
estás viendo una repetición multijugador. Sal de la vista libre (Mayús+U),
cierra los cuadros de diálogo del juego, reanuda la sesión y espera
a que InSim confirme los pilotos.

En la [página del Observador](#121-abrir-la-página), las fichas y
**Seguir en el mapa** son independientes de **Realización**. Puedes elegir
el mismo piloto u otros distintos. Para compartir el control de la cámara de
LFS, usa el
[enlace de control de la red local](#compartir-el-control-de-la-cámara) o
concede [permiso al invitado por Internet](#compartir-por-internet) en
Studio.

#### Vistas y planos

- El panel flotante empieza en **TV** por defecto.
  Puedes cambiar entre **TV**, **Cabina**, **Persecución** y **Aérea**
  sin cambiar de piloto. Studio conserva la vista que elijas al pasar
  a otro piloto.
- Debajo de las vistas de LFS, **Planos** tiene tres propios de Studio que
  viajan con el coche. **Frontal** lo mira desde delante, con quien le sigue
  dentro del cuadro. **Lateral** va a su lado. **Rasante** lo sigue pegado
  al suelo. Usan la vista libre de LFS, que Studio recoloca con cada
  posición del coche, diez veces por segundo: no se dibuja nada sobre la
  imagen. Una vista de LFS termina el plano. ESC dentro del juego no: LFS
  ignora esa tecla mientras se le mueve la cámara. **Auto** conserva el
  plano al pasar a otro piloto. LFS se queda con el campo de visión del
  último plano para su propia vista libre (SHIFT+U).
- El cuarto de la fila, **Pista**, no viaja: son cámaras plantadas junto al
  asfalto, a unos seis metros de altura. Cada una gira con el coche y cierra
  el objetivo según se aleja, y la siguiente toma el relevo a lo largo de la
  vuelta. Studio calcula dónde van a partir del trazado del circuito, más o
  menos una cada 275 m y por el exterior de las curvas, así que no las hay
  en una configuración abierta. No puede saber qué hay junto a la pista: de
  vez en cuando una valla, un muro o un árbol queda delante de una cámara.
  Mientras una de ellas está en el aire, **Quitar esta cámara** prescinde de
  ella en ese circuito desde entonces, y sus vecinas cubren su tramo;
  **Recuperar todas** devuelve las que hayas quitado. Studio lo recuerda
  para cada circuito.

#### Panel LFS

- **Panel LFS** cambia la imagen que ven todos. **Gomas** fija F9 y
  **Averías** fija F10. **Alternar** muestra 12 segundos de gomas y
  6 de averías. **Apagar** cierra esos paneles. Puedes cambiar de
  panel sin salir de **Auto** ni cambiar de piloto. Los pedales se
  configuran antes de iniciar LFS y son independientes de estos botones.

#### Elegir el piloto

- Elige un piloto o pulsa **Líder**. Usa ↑ **Piloto de delante** o
  ↓ **Piloto de detrás** para pasar al siguiente puesto disponible
  sin cambiar de vista. Estos botones siguen la clasificación, aunque
  haya otro coche físicamente más cerca en la pista.
- **En cámara** marca al piloto confirmado por LFS. **Esperando a LFS**
  indica que hay un cambio manual pendiente. Si LFS no lo confirma,
  el panel te avisa.

#### Avisos

- El panel muestra todos los avisos activos por posición del piloto.
  Si no caben, desplázate por la lista. Pulsa **Ver** para pasar al
  piloto implicado. El azul claro marca una lucha y te lleva al
  perseguidor. Los avisos en coral distinguen golpes con otro coche,
  un muro o un objeto e indican la intensidad si LFS informa de la
  velocidad relativa. El naranja indica un paso por boxes y el
  amarillo, un aviso de pista. Los avisos de boxes duran hasta seis
  segundos, los roces leves hasta tres y el resto de incidentes y
  avisos de pista hasta cinco. Desaparecen antes si acaba la situación.
- En práctica y clasificación, un aviso indica si el piloto mejora su
  mejor vuelta al paso por el último parcial. En clasificación también
  se compara ese paso con el de la pole provisional.

#### Auto

- **Auto** se activa al abrir este panel o al compartir el vídeo de
  espectador desde Studio. Abrir solo los tiempos no mueve la cámara. Auto
  conserva la vista elegida y adapta la duración de cada plano a la acción.
  Da preferencia a la salida, la llegada, las luchas en grupo y los pilotos
  que recortan distancias. Puede mantener el plano unos segundos tras un
  adelantamiento. En práctica sigue a quienes van camino de mejorar su marca
  personal. En clasificación prefiere las vueltas con opciones de pole,
  sobre todo en el último sector. Los golpes fuertes tienen prioridad. Para
  ver un roce leve, pulsa **Ver**. Si hay poca acción, Auto puede alternar
  entre pilotos en pista. Cambiar de piloto o de vista a mano desactiva
  **Auto**. Si la carrera se reinicia, **Auto** sigue encendido.
- Auto dice debajo de los avisos por qué enseña el coche que está en
  pantalla: una lucha, una vuelta que mejora, un golpe, el líder. Mientras
  dura una lucha, Auto la enseña por turnos de seis segundos desde la vista
  que elegiste y desde otra: primero el plano **Rasante** del coche que va
  detrás, con su rival delante en la imagen, y después su cabina. La salida
  de una carrera se ve con el plano **Frontal** del líder, con el pelotón
  detrás. Cuando la lucha o la salida acaban, Auto vuelve a tu vista. Si la
  vista que elegiste es uno de los planos, Auto la conserva.

#### Repeticiones y skins

En una repetición multijugador, el Observador indica *Repetición* o
*En pausa*. Al pausar se mantienen las posiciones en el mapa y se
desactiva **Auto**. Al rebobinar se borran las referencias de tiempo
y las selecciones. Vuelve a elegir los pilotos mientras Studio reconstruye
los tiempos desde ese punto.

Para pedir las skins que faltan, pausa la repetición en LFS y pulsa
**Skins…** en el panel de escritorio. Si confirmas, LFS vuelve al menú
y carga la misma repetición en el punto de pausa. Los tiempos y
selecciones pueden reiniciarse. Revisa los ajustes de LFS antes
de confirmar. Las skins de alta resolución pueden consumir créditos de
LFS. Aunque el juego acepte la solicitud, puede que las skins no estén
disponibles.

[Volver al índice](#índice)

## 11. Duplicar el overlay en RV

En Windows, conecta el visor, abre SteamVR y marca
**Overlay → Pantalla y RV → Duplicar en SteamVR**. El instalador de
Windows incluye OpenVR. Si ejecutas Studio desde el código fuente,
instala el extra `vr`. Los paneles visibles aparecen en el visor.
Al desmarcar una capa desaparece de ambos sitios.

### 11.1. Alinear los paneles con el asiento

Por defecto, Studio usa la posición de asiento de SteamVR. Para alinear
todos los paneles con la duplicación activa, pulsa **Fijar aquí (3 s)**.
Tienes tres segundos para adoptar tu postura de conducción y mirar al
frente con la cabeza nivelada. Vuelve a pulsar durante la cuenta atrás
para cancelar.

Al terminar la cuenta atrás, Studio toma una sola lectura de la posición
y la orientación horizontal del visor en las coordenadas de la sala de
SteamVR. Esta referencia se mantiene hasta que desactives la duplicación
o fijes otra. Los paneles permanecen en su sitio al girar la cabeza y
son independientes del salpicadero virtual de LFS. Repite la alineación
si recentras la vista o cambias de habitáculo.

### 11.2. Colocar una capa

Selecciona una capa en la lista de **Pantalla y RV** o pulsa
**Colocar en RV…** en la propia capa. Arrastra el marcador del diagrama
o usa los controles para ajustar su posición con precisión.

- **Distancia** fija la separación en línea recta desde los ojos en la
  posición de referencia hasta el centro del panel, entre 40 y 400 cm.
  Si te inclinas hacia delante o hacia atrás, la distancia real cambia.
- **Horizontal** admite de −75° a +75°. Los valores positivos desplazan
  el panel a la derecha.
- **Vertical** admite de −60° a +60°. Los valores positivos lo suben.
- **Anchura** ajusta el ancho del panel entre 5 y 120 cm.

Studio guarda los ajustes de cada capa automáticamente, incluso con
SteamVR cerrado. **Restablecer capa** recupera solo la posición y la
anchura originales de esa capa en RV. La distribución del escritorio se
mantiene aparte. En el visor, el fondo tiene un 90 % de opacidad aunque
elijas otro valor en el monitor.

### 11.3. Comprobar la conexión

- Bajo la casilla puedes comprobar el estado de la conexión, qué visor
  está conectado y si SteamVR está mostrando LFS.
- Si falla el seguimiento del visor al alinear los paneles, Studio
  mantiene la referencia anterior. Repite la operación cuando se
  recupere el seguimiento.
- Si SteamVR no está disponible, la casilla se desmarca y aparece el
  motivo. Si cierras SteamVR, vuelve a marcarla cuando lo abras de nuevo.

Si ves **SIN DATOS** en el visor, comprueba que la captura esté en
marcha y reciba datos de LFS.

[Volver al índice](#índice)

## 12. La pestaña Observador

Usa **Observador** para seguir práctica, clasificación o carrera
desde un navegador. Cada navegador tiene sus propias fichas y su propio
mapa. Todos los que ven el vídeo comparten la misma cámara de LFS.

| Tarea | Dónde empezar | Qué necesitas |
| --- | --- | --- |
| Seguir una sesión en directo o una repetición multijugador | [Espectador](#espectador) | Basta con InSim. Para ver los tiempos públicos en este PC puedes prescindir de la captura, el vídeo y el código. |
| Ver la telemetría del piloto local | [Ingeniero de carrera](#ingeniero-de-carrera) | Inicia la captura en el PC del piloto. Debe estar conduciendo en directo. También sirve el modo de solo overlay. |
| Ver la sesión en el móvil desde la misma red | [Compartir la página](#compartir-la-página) · [Compartir vídeo en directo](#compartir-vídeo-en-directo) | Abre la dirección de la red local en el móvil. Para el vídeo, introduce en el reproductor del móvil el código que muestra Studio. Dura cinco minutos. |
| Invitar a alguien desde otra red | [Compartir por Internet](#compartir-por-internet) | El invitado pide acceso en su navegador. El anfitrión tiene dos minutos para introducir en Studio el código del invitado. Cada navegador se autoriza por separado. |
| Elegir la imagen que verán todos | [Compartir el control de la cámara](#compartir-el-control-de-la-cámara) | Este PC tiene permiso al pulsar **Abrir en el navegador** en **Espectador**. Los demás dispositivos necesitan el tuyo. Elegir a quién seguir en el mapa solo cambia tu mapa. |
| Preparar una parada | [Próxima parada (F12)](#próxima-parada-f12) | El piloto concede un permiso específico. Revisa la orden antes de enviarla. El piloto decide cuándo entrar en boxes. |
| Retransmitir una carrera con sus rótulos | [Monitor, Realización y rótulos](#1210-monitor-realización-y-rótulos) | El modo **Espectador** y el vídeo del juego. |
| Repasar las vueltas de tu piloto | [Vueltas de la sesión](#126-vueltas-de-la-sesión) | El modo **Ingeniero de carrera**. Por Internet, el permiso del piloto. |

El enlace normal de la red local es de solo lectura. Los invitados por
Internet empiezan con acceso de solo lectura. El vídeo es opcional en
ambos modos.

### 12.1. Abrir la página

En Studio, **Modo de observación** indica qué necesitas para habilitar
**Ingeniero de carrera**. En **Acceso desde el navegador**, usa
**Permisos locales** para autorizar el control de cámara en **Espectador** o
las instrucciones de boxes en **Ingeniero de carrera**. Si compartes por
Internet, concede los permisos por separado a cada dispositivo. Puedes
marcar el permiso del primer invitado antes de crear el enlace. Studio
recuerda **Activar página del observador** al reiniciar.

#### Inicio como espectador en Windows

1. Detén la captura y cierra LFS. En **Configurar LFS… → Ajustes de
   captura…**, comprueba que **Host de InSim** apunte a este PC (`127.0.0.1`).
2. En el PC del juego, elige **Observador** → **Espectador** en Studio. Al
   final de la pestaña, revisa las dos casillas de
   **Opciones de inicio de LFS** y pulsa **Iniciar LFS como espectador**. La
   primera vez selecciona el archivo local `LFS.exe`. Studio recuerda la ruta.
   Para cambiarla, pulsa **Elegir LFS.exe**. El navegador no puede iniciar LFS.
3. Studio abre LFS con el puerto de InSim de **Ajustes de captura…**
   (por ejemplo `/insim=29999`). Puedes omitir el comando del chat.
   En LFS eliges a qué sesión entrar como espectador o qué repetición
   multijugador abrir. El vídeo y la captura se activan por separado.

El cronometraje solo necesita InSim. Puedes seguir la sesión sin
configurar OutSim ni OutGauge.

Las dos casillas vienen marcadas y Studio recuerda cada elección.

- **Mostrar pedales en LFS** activa los indicadores del juego en
  `Screen Flags`. En una repetición multijugador se ven en Cabina y
  Persecución. TV y Aérea los ocultan.
- **Ocultar retrovisor de persecución** oculta solo el retrovisor virtual
  de Persecución (`Mirror Follow`). Los espejos de cabina se mantienen
  intactos.

Desmarca ambas para iniciar sin leer ni escribir `cfg.txt`. El lanzador
aplica cada opción marcada solo si hay una única entrada válida y hace
falta cambiarla. Si falta el archivo, no lo crea. Al cerrar LFS se
restauran solo los cambios del lanzador, aunque ya hayas cerrado Studio.
Se conservan los demás ajustes.

Si se interrumpe la restauración, cierra LFS y vuelve a abrir Studio.
También se puede recuperar un `OutGauge Mode` pendiente de una versión
anterior solo si el valor sigue siendo 2. La recuperación no inicia el
juego. Cuando termine, vuelve a pulsar el botón de inicio.

#### Espectador

1. Usa el [inicio como espectador](#inicio-como-espectador-en-windows)
   o abre LFS a mano y [activa InSim](#22-insim-dentro-de-lfs). Entra
   en una sesión o abre una repetición multijugador en este equipo.
2. En la pestaña **Observador** de Studio, marca **Activar página del
   observador** o pulsa **Espectador**. La página empieza solo con
   datos públicos, incluso si pilotas. Una invitación de espectador
   solo da acceso a esos datos.
3. Cuando la página esté **Disponible**, pulsa **Abrir en el navegador**.
   Puedes seguir las posiciones, el mapa, los parciales y las **Acciones**.
   Con la captura detenida, la página se abre con **Realización** preparada
   y también puedes elegir la cámara. Haz clic derecho sobre un piloto para
   [seguirlo en una ficha](#125-seguimiento).

Si ya hay una captura que recibe datos de InSim, Studio usa su parte
pública. En caso contrario, se conecta directamente por InSim sin
grabar CSV. El coche que sigue la cámara de LFS aparece como uno más.
Si cambias la cámara de LFS, las fichas y el seguimiento en el mapa se mantienen.
Si entras a mitad de carrera puede faltar la
parrilla de salida. El ritmo y el historial se completan a medida que
Studio recibe vueltas y sucesos.

#### Ingeniero de carrera

1. Para compartir tu telemetría, [configura OutSim y OutGauge](#21-outsim-y-outgauge).
   Pilota en una sesión en directo desde este equipo y pulsa **● CAPTURAR**.
   También sirve **Solo overlay (sin grabar CSV)**.
2. En **Observador**, selecciona **Ingeniero de carrera** cuando Studio
   verifique que la captura recibe datos del piloto humano local. Esta
   opción no está disponible para espectadores, coches de la IA,
   repeticiones ni cuando la cámara de LFS sigue a un piloto remoto.
3. Abre **Piloto** en el navegador para ver la telemetría junto al
   [vídeo opcional](#retransmisión-en-el-pc-de-lfs) de la ventana del piloto.
   El vídeo está desactivado por defecto. Puedes [compartirlo con otro dispositivo](#compartir-vídeo-en-directo).

Pulsa **Espectador** para dejar de compartir tu telemetría sin
interrumpir la captura. Sin una invitación por Internet, Studio vuelve
a **Espectador** si deja de recibir datos verificados, cambia el piloto
o la sesión, desactivas la página o reinicias Studio. Vuelve a elegir
**Ingeniero de carrera** para compartir de nuevo tu telemetría. Para
mantener a tu ingeniero conectado entre carreras, usa
[Compartir por Internet](#compartir-por-internet).

### 12.2. Seguir la sesión

**Disponible** indica que la página se puede abrir. En modo espectador,
**Esperando a InSim** indica que Studio intenta conectarse. **InSim
conectado** indica que espera a que salgan pilotos a pista. Durante una
captura, **Esperando a la sesión…** indica que aún faltan datos.
Si se interrumpe la señal, **Datos en pausa** avisa de que el navegador
conserva la última clasificación y oculta los avisos en directo hasta
que vuelvan los datos.
Si se pierde la verificación del piloto, el ingeniero remoto deja de
ver las lecturas privadas. Durante un relevo conserva el cronometraje
público.

Esas palabras están en la pestaña de Studio. La página tiene las suyas, en
la cabecera: **en directo**, **Repetición**, **En pausa**, **En diferido**
mientras miras hacia atrás en el vídeo de **Monitor**,
**Relevo · Tiempos públicos** durante un relevo y **Esperando a la sesión…**
hasta que llegan los primeros datos. Tras cuatro segundos sin respuesta de
Studio dice **Sin señal de la aplicación**.

El navegador consulta los datos cada 100 ms (10 Hz). El orden de carrera, los
cambios de posición, las diferencias de carrera (con un decimal), la
velocidad, la marcha, los pedales, la dirección, la comparación con la mejor
vuelta, el cronómetro de vuelta, la temperatura de las gomas, las banderas y
los avisos siguen en directo. Los mapas y los instrumentos de **Piloto** se
mueven con suavidad entre un dato y el siguiente, normalmente a 60 imágenes
por segundo, aunque lleguen a intervalos irregulares. Lo que ves va una
fracción de segundo por detrás. El navegador mantiene la misma frecuencia de
consulta a Studio.

Las tendencias, el combustible y la diferencia de **Rendimiento** aparecen en
cuanto hay datos. Se mantienen hasta que el coche pasa por el siguiente
parcial o por meta. Sin parciales, se actualizan una vez por vuelta. Los
cambios de rival o de estado, las entradas en boxes y los repostajes
actualizan las cifras afectadas al instante.

En la pestaña, **Posición** muestra el puesto del piloto observado
entre los coches de la sesión y, en carrera, la diferencia con el líder.
**Vuelta** distingue la del piloto de la del líder e indica si está en
boxes o ha acabado. **Última vuelta** compara con la mejor del piloto
y **Mejor vuelta** compara con la más rápida de la sesión.

**Sesión** es la misma página para todos. **Ingeniero de carrera** añade
dos vistas, **Piloto** y **Vueltas**. Al cambiar de vista conservas la
selección y el coche que sigues en el mapa.

| Vista | Qué puedes hacer |
| --- | --- |
| **Sesión** | Sigue en una sola página la clasificación, los pilotos que marques, el vídeo, el mapa y el panel **Acciones**. Es igual en los dos modos. |
| **Piloto** | Solo en modo **Ingeniero de carrera**. Consulta [tu telemetría](#123-panel-del-piloto-observado) en detalle, con los coches que te rodean y los pilotos que sigues. En el ordenador tendrás al lado el mapa y el panel **Acciones**. |
| **Vueltas** | Solo en modo **Ingeniero de carrera**. Repasa [las vueltas de la sesión](#126-vueltas-de-la-sesión) según acaba cada una y compara dos de ellas en el mapa, en las gráficas y curva a curva. |
| **Mapa** | Solo en el móvil y en otras pantallas estrechas, que muestran cada cosa por separado. Reúne el circuito y el panel [Acciones](#consultar-las-acciones). |

El botón de las cuatro esquinas de la cabecera amplía todo el
Observador. Vuelve a pulsarlo para salir. Aparece si el navegador
admite pantalla completa para la página. El botón del reproductor
amplía solo el vídeo.

En **Sesión**, las [fichas](#125-seguimiento) de los pilotos que marques
aparecen debajo de la clasificación. En el ordenador, **Ampliar** en la
cabecera del mapa da al circuito la mayor parte de la página y **Volver**
recupera la vista anterior. Si **Posiciones** ocupa poco ancho, pulsa el
icono de columnas para ver todos los tiempos. Desplázate en horizontal con
los nombres fijos y vuelve a pulsarlo para recuperar la vista compacta.

En el móvil, cada vista se centra en una tarea. Abre **Mapa** para
consultar el circuito y las **Acciones** y vuelve a **Sesión** para ver
la clasificación.

| En el navegador | Qué muestra |
| --- | --- |
| Cabecera | Circuito, tipo de sesión, vuelta del líder y progreso cuando se conoce el total, vuelta rápida y piloto. La luz piloto amarilla se enciende cuando LFS señala un coche lento o detenido, con los nombres de los implicados al lado. La bandera a cuadros aparece cuando ya hay ganador. Lleva también la imagen de la barra de menús de Studio ([Personalización](#143-personalización)). |
| **Posiciones** | En carrera se ordena por puesto. Ves la diferencia con el líder, el intervalo con el coche anterior, tiempos y paradas. En práctica y clasificación se ordena por mejor vuelta. |
| **Piloto observado** | Posición, vuelta, diferencias y los [instrumentos](#123-panel-del-piloto-observado) del coche. Las dos medias esferas comparan al piloto con su mejor vuelta de la captura en el mismo punto. |
| **Circuito** | Las flechas no llevan números y apuntan hacia el morro de cada coche. La **P** señala los coches en boxes. Una leyenda junto al mapa nombra cada color en uso. |

#### Leer el mapa

- En ambos modos, la flecha de cada piloto seleccionado toma el color de
  su ficha. A es azul eléctrico, B fucsia, C cian y D lila. En **Ingeniero
  de carrera** una ficha nunca cambia el color de tu coche. Al quitar al piloto
  de la ficha, la flecha recupera su color habitual. Las fichas dejan
  intacto el mapa del overlay.
- Para los demás pilotos, los tres primeros puestos de una carrera son oro,
  plata y bronce en ambos modos. En **Ingeniero de carrera** tu coche sigue
  verde también en el podio.
  **Espectador** pinta al resto de blanco. En práctica y clasificación
  ordena el podio entre los pilotos con vuelta cronometrada.
  **Ingeniero de carrera** usa para el resto los
  [colores del overlay](#108-mapa-en-directo-y-colores).
- En carrera, ambos modos del Observador usan la misma distancia que
  la clasificación. Si el líder le saca una vuelta completa o más a un
  coche, su flecha aparece hueca. Si falta la orientación, se ve un
  cuadrado hueco. Se mantienen el color, la **P** de boxes y el halo
  blanco si lo hay.
- La guía gris muestra el recorrido de boxes en 83 trazados.
  En 16 de ellos hay dos ramales. Sus extremos no indican dónde empieza
  ni termina el límite de velocidad. La **P** junto al coche aparece al entrar en
  la calle de boxes y se quita al salir, incluso si el piloto
  pasa sin parar. Si salta al garaje, desaparece del mapa hasta que
  vuelve a pista. Un cuadrado pequeño indica que falta la orientación.

#### Leer la clasificación

- El puesto en morado identifica la vuelta rápida de carrera, la pole o la
  mejor vuelta de práctica, incluso si se oculta la columna del mejor
  tiempo. En caso de empate en clasificación, solo el primero de la tabla
  logra la pole. La última vuelta aparece en morado si es la mejor de la
  sesión, en verde si es la mejor personal y en rojo si es más lenta. La
  tabla, las fichas de los pilotos y la capa **Información de sesión** del
  overlay de escritorio comparten estos colores.
- Una raya fina junto al puesto compara el tiempo acumulado hasta el último
  parcial con el del mismo punto de la mejor vuelta completa del piloto.
  Si gana tiempo es verde y si lo pierde, roja. Sin un parcial comparable
  o si los tiempos coinciden, no aparece.
- En la tabla de carrera del Observador, el color de la diferencia con el
  líder y del intervalo con el coche de delante compara los dos últimos
  puntos de cronometraje oficiales. El verde indica que ha disminuido y el
  rojo, que ha aumentado. El rival debe ser el mismo en ambos puntos.
- En la tabla, una flecha verde indica que un coche ha ganado posición
  y una roja, que ha perdido. Permanecen unos 12 s. En carrera, la cifra
  con signo junto al puesto indica el cambio neto desde la salida.
  Por ejemplo, P5 con `+3` significa que el piloto salió octavo. Este
  dato requiere haber captado la parrilla completa con los coches parados.
- **Posiciones**, las fichas A–D y la cabecera de **Piloto** muestran los
  mismos avisos. Solo verás las sanciones activas y un aspa gris en caso de
  abandono. En la tabla, las letras A–D y el indicador de seguimiento del
  mapa identifican los coches que has elegido. **Boxes** cuenta las paradas.
- `DT` exige pasar por boxes sin detenerse y `SG` obliga a parar y volver
  a salir (stop-go). `+30 s` y `+45 s` indican sanciones de tiempo. El aviso
  desaparece cuando LFS retira la sanción. Studio conserva el orden de LFS
  sin recalcular la clasificación.
- Consulta [Acciones](#consultar-las-acciones) para ver las banderas,
  las entradas y salidas de boxes, las reparaciones, los incidentes y los
  relevos. Los [testigos del cuadro](#123-panel-del-piloto-observado)
  de tu coche se ven en el diagrama de **Piloto**.
- Los [tiempos de sector](#124-comparar-sectores-en-directo) se actualizan
  al pasar por cada parcial de InSim y por meta. El morado indica el mejor
  sector de la sesión. El verde indica una mejor marca personal o que el
  piloto ha completado ese sector más rápido que en su mejor vuelta. El rojo
  indica que ha sido más lento. Los colores son provisionales hasta
  completar la vuelta. Los tiempos anteriores se atenúan hasta que se
  sustituyen. Con dos líneas de parcial hay tres sectores. Sin líneas de
  parcial, la tabla omite esas columnas, igual que en pantallas estrechas.
  Marca a un piloto para ver sus sectores en una ficha.

#### Localizar las luchas y las vueltas en mejora

- En carrera, busca intervalos pequeños en **Posiciones**. El color de
  **Intervalo** indica si el perseguidor recorta o pierde tiempo. En modo
  **Espectador**, el [panel de realización](#109-realización) también
  enumera las luchas. Para contar como lucha, dos pilotos en puestos
  consecutivos deben mantenerse a un segundo o menos durante al menos dos
  segundos.
- En práctica y clasificación, **Vueltas en mejora** compara el tiempo
  acumulado hasta el último parcial con el del mismo punto de la mejor
  vuelta completa del piloto. En clasificación tienen prioridad quienes
  mejoran el tiempo de la pole provisional en ese parcial. La franja
  sobre la tabla muestra hasta tres pilotos. Pulsa el título para plegarla.

#### Consultar las acciones

Desplázate por **Acciones** bajo el mapa o el vídeo de [Monitor](#monitor).
Cada línea muestra un suceso público confirmado que ha recibido el
Observador. El más reciente aparece arriba. Studio guarda hasta 40 entradas
en memoria. El navegador recoge los cambios cuando el mapa está visible o la
retransmisión necesita el historial. Activa **Solo destacados** para ocultar
los parciales y las vueltas sin mejora. Las mejores marcas y los avisos
siguen visibles.

El Observador y las capas de sesión, tráfico y cámara muestran los
colores y símbolos del nombre que envía LFS. Cada acción conserva el
nombre que usaba el piloto en ese momento, incluso si luego lo cambia
o se desconecta. Los colores del nombre no afectan a las marcas del mapa.

- Consulta las mejores marcas personales, la vuelta rápida de carrera,
  el mejor tiempo en práctica y la pole provisional en clasificación.
  Los parciales y las vueltas cronometradas aparecen en los tres tipos
  de sesión. En carrera también se indican cambios de líder, abandonos
  y llegadas a meta. El puesto de llegada es provisional y solo se muestra
  si el orden está claro.
- Sigue las entradas y salidas de boxes, el número de parada y las
  reparaciones en curso o terminadas, con las zonas intervenidas si se conocen.
- Un relevo confirmado muestra quién sale, quién entra y la vuelta si
  se conoce. Un cambio de nombre por sí solo no cuenta como relevo.
- Los incidentes incluyen salidas de trazado, contactos con el muro,
  toques entre coches y golpes con objetos. En estos dos últimos casos
  pueden aparecer la intensidad y la velocidad relativa en km/h. Un impacto
  se considera leve por debajo de 5 km/h, moderado desde 5 hasta menos de
  20 km/h y fuerte desde 20 km/h. La velocidad relativa no mide los daños.
  Una salida de trazado por sí sola no confirma un atajo.
- Las banderas azules y amarillas tienen entradas distintas para el
  inicio y el fin del aviso. Las sanciones aparecen al comunicarse.
  Cuando una deja de figurar, se indica cuál era sin atribuir el motivo.

#### Seguir un coche en el mapa

Para localizar a un piloto, pulsa su fila en la clasificación, su flecha en
el mapa, su ficha o su nombre en **Vueltas en mejora**. Se resalta la fila y
un halo blanco rodea su flecha. Si has acercado el mapa y el coche queda
fuera, una marca en el borde indica hacia dónde está. Pulsa otra vez sobre
el mismo piloto o la tecla <kbd>Esc</kbd> para quitar el resaltado. Las
fichas, el seguimiento en el mapa y la cámara de LFS se mantienen.

Haz clic derecho en una fila de la clasificación, una flecha del mapa o una
ficha para abrir el menú del piloto. En una pantalla táctil, mantén el dedo
encima.

- Elige **Marcar como** y una letra de la A a la D para asignar una
  [ficha](#125-seguimiento). Si el piloto ya tiene ficha, verás
  **Quitar de** con su letra y las demás estarán desactivadas.
- **Seguir en el mapa**, con el icono de mira, centra el mapa en su
  coche. Si ya lo sigues, el menú ofrece **Mapa global**.
- **Enfocar en LFS** pone en cámara a ese piloto y conserva la vista. Solo
  aparece en un navegador
  [con permiso para dirigir](#compartir-el-control-de-la-cámara).

El mapa se abre con el circuito completo. Debajo, al 35 % de opacidad,
está la imagen aérea calibrada que Studio incluye de cada entorno de LFS.
Al seguir un coche sube al 68 % para distinguir el asfalto en los cruces y
accesos. Observador solo comparte la imagen incluida con Studio para el
entorno actual. Tus propias imágenes de circuitos se quedan en tu PC.

Una configuración abierta, como BL1X, no tiene trazado propio. El mapa se
abre entonces con las carreteras de su entorno y muestra la imagen aérea
bajo los coches al 68 % de opacidad, sin bordes de pista, sectores ni
números de curva. Un coche que se sale de esas carreteras sigue en el
mapa. Layout Square (LA) no tiene carreteras: allí el mapa se abre con los
coches y con los sitios por donde han rodado. El mapa de **Vueltas**
muestra la misma imagen bajo las vueltas.

En una pista sin trazado propio, el mapa aprende por dónde pasan los
coches. Aparece una banda clara por donde han rodado, que se completa en
las primeras vueltas, de modo que el recorrido de una configuración
abierta o de un trazado de conos se ve sin mapa de pista. Va con la capa
**Bordes de la pista**. La página la guarda para la sesión en pantalla y
en ningún otro sitio: una página abierta más tarde empieza de cero, y una
sesión nueva empieza otra vez.

Con **Capas**, en la cabecera del mapa, eliges qué dibuja el mapa del
circuito. Son las
[capas del mapa de Análisis](#1312-capas-y-calibración):
**Imagen aérea**, **Bordes de la pista**, **Números de las curvas**,
**Meta y sectores** y **Trazada teórica**. Todas menos la última empiezan
marcadas, y una capa que el circuito no tiene aparece atenuada. El
navegador recuerda tu elección, que es la misma para todos los mapas de la
página. Si la imagen no llega a cargarse, desmarca **Imagen aérea** y
vuelve a marcarla para reintentarlo.

En el desplegable **Seguir en el mapa** de la cabecera, elige al piloto por
puesto y nombre. El mapa centra su coche con el norte arriba. Las marcas de
los parciales siguen visibles. La misma mira aparece junto al nombre del
piloto en la clasificación. Esta elección no cambia la cámara de LFS.

**Trazada teórica** solo se ofrece en **Ingeniero de carrera**. Dibuja
con trazos blancos la línea del mapa de Análisis.

Ajusta el zoom con + y − o con la rueda del ratón. Arrastra para moverte por
el mapa. En una pantalla táctil, usa dos dedos para ampliar o desplazar la
vista. Pulsa **Restablecer zoom** o haz doble clic en una zona sin flechas
para recuperar el encuadre inicial y seguir al mismo piloto.

Elige **Mapa global** en la lista o pulsa el botón **Mapa global**
para volver con un clic. Si se pierde la posición del coche también
vuelve a verse todo el circuito. Cambiar o quitar fichas mantiene el
seguimiento en el mapa. Cada navegador controla su propio mapa sin
alterar la telemetría ni el overlay.

### 12.3. Panel del piloto observado

En modo **Ingeniero de carrera**, abre **Piloto** para ver la telemetría
del piloto observado, los testigos del coche y **Última parada**. Cuando el
piloto permite en Studio las instrucciones de boxes, junto al título del
panel aparece **Próxima parada** para
[preparar la parada](#próxima-parada-f12).

El panel **Piloto observado** mantiene tus lecturas y las referencias
automáticas de sector aunque marques a otros pilotos. Un guion indica que
falta una lectura. Si cambia el piloto, se vuelve a calcular el ritmo y
empieza un nuevo historial de neumáticos, incluso en un relevo con el mismo
coche.

El panel es el cuadro de mandos del coche observado. Sus esferas, luces y
pantallas son las del [overlay](#101-las-26-capas), con las escalas y los
límites que el piloto ha puesto allí. Cada coche es la flecha que tiene en el
mapa, con el mismo color. Sin señal, los instrumentos siguen en su sitio,
vacíos.

En carrera, la parte de arriba del panel muestra también la diferencia en
segundos con los coches de delante y de detrás, y cuánto ha cambiado cada una
en la última vuelta. El verde es una buena noticia para el piloto observado:
se acerca al de delante o se aleja del de detrás. Al lado están siempre a la
vista tres luces piloto del overlay. La azul se enciende con la bandera azul
del piloto observado. La amarilla, cuando LFS señala un coche lento o
detenido. La naranja está encendida mientras el limitador de boxes está puesto
y parpadea si el coche supera el límite.

- **Δ tiempo** y **Δ velocidad** son las agujas de delta del overlay. La aguja
  está vertical si el piloto va igual que en su mejor vuelta de la captura, en
  el mismo punto de la pista. El verde es ganancia y el rojo, pérdida. El
  tiempo va en directo y con un solo decimal, para que lo leas de un vistazo.
- **Rendimiento** muestra el cronómetro de la vuelta en curso. El delta
  personal compara el tiempo acumulado hasta el último parcial con el
  del mismo punto de la mejor vuelta. En meta compara la vuelta recién
  completada con la mejor anterior. **Media 3 v** requiere tres
  vueltas cronometradas completas y consecutivas sin pasar por boxes.
  Debajo aparecen los [tiempos de sector en directo](#124-comparar-sectores-en-directo).
- **Mandos** tiene el velocímetro y el cuentarrevoluciones, cuyo amarillo y
  rojo siguen el límite que ha puesto el piloto. Entre los dos están la
  marcha, el volante y los pedales de la capa **Pedales y dirección**. Cada
  pedal se llena según el porcentaje que envía OutGauge en directo, escrito
  encima. El volante gira cuatro veces más que las ruedas delanteras para que
  veas las correcciones pequeñas. La cifra es el ángulo real de las ruedas en
  grados, con una flecha hacia el lado al que giran, y requiere OutSim
  ampliado (`OutSim Opts 1ff`). El volante que el piloto tiene en las manos
  puede girar un ángulo distinto. Estas lecturas proceden solo de la
  telemetría del piloto local y funcionan con el vídeo apagado. Un guion (—)
  indica que falta el dato. El 0 % indica que el pedal está suelto.
- **Agarre** muestra los cuatro neumáticos desde arriba. Los delanteros (FL,
  FR) aparecen encima de los traseros (RL, RR). Izquierda y derecha coinciden
  con las del piloto. Son los de la capa **Agarre** del overlay. Cada uno se
  vacía a medida que pierde agarre y se enciende entero cuando se bloquea,
  patina o desliza, con los
  [mismos colores y signos](#105-leer-el-agarre-de-cada-rueda). En esta
  página, el signo sigue encendido alrededor de un segundo tras la última
  detección.

  Junto a los neumáticos, una pantalla enseña cómo va su agarre de una vuelta
  a otra, como la [capa del overlay](#101-las-26-capas)
  **Tendencia de agarre**. La línea gruesa amarilla es la media de los cuatro
  neumáticos en cada una de las diez últimas vueltas enteras y las finas son
  los neumáticos. Las cifras de al lado son las de la última vuelta y
  **Tendencia** es cuánto cambia la media con cada vuelta. El número de
  vueltas figura junto al título. El nivel baja cuando los neumáticos dan
  menos, y también cuando el piloto les pide más: léela junto a **Ritmo**.

  Entre los neumáticos aparecen los testigos que indica OutGauge
  (`ShowLights`) para el coche observado, incluso en boxes. El motor en ámbar
  indica daños y en rojo con `!`, daños graves. Los testigos de presión de
  aceite y batería son rojos y el de reserva de combustible es ámbar. Pueden
  encenderse varios a la vez. Deja el cursor sobre cualquier símbolo para ver
  su nombre. Los lectores de pantalla también leen las etiquetas.

  LFS decide cuándo se apagan los testigos. Si faltan datos, se
  ocultan. Una parada en boxes, el motor parado o una pérdida de señal
  no confirman una reparación. El Observador no estima los daños
  de otros coches.
- **Estrategia** tiene las dos pantallas de combustible del overlay. La de
  arriba indica el combustible que queda en el depósito. La de abajo, la
  autonomía, con el [consumo medio](#106-estimar-el-combustible-hasta-la-meta)
  al lado. En una carrera a un número fijo de vueltas, si el piloto sigue en
  la vuelta del líder, junto a la bandera a cuadros se estima el margen en
  meta, en vueltas y en parte del depósito. Por ejemplo, con un consumo del 2
  % del depósito por vuelta, `−0.5` vueltas equivalen a un déficit del 1 % del
  depósito. El margen se oculta en boxes, al terminar o si se pierde la señal,
  y **Δ velocidad** muestra un guion.
- **Tráfico en pista** muestra los coches que te rodean en la pista, como
  la [capa del overlay](#107-distinguir-rivales-y-tráfico) del mismo
  nombre. Tu fila queda en el centro, con hasta tres coches por delante
  arriba y hasta tres por detrás abajo, cada uno con su distancia en
  metros. Incluye a los doblados y omite los coches en boxes.
- **Círculo de carrera** muestra todos los coches alrededor de la vuelta,
  como la [capa del overlay](#107-distinguir-rivales-y-tráfico) del mismo
  nombre. La meta está arriba y los coches giran en el sentido de las agujas
  del reloj, cada uno con la flecha que tiene en el mapa. Un coche en la calle
  de boxes es más pequeño y va por dentro de la pista. Sirve para valorar
  entre qué coches dejaría al piloto una parada en boxes. La página no
  calcula nada.
- **Radar** muestra los 360° alrededor del piloto observado, con el morro
  hacia arriba. Comparte con el overlay el alcance, los anillos, el zoom
  automático y las luces: la roja de un lado se enciende cuando un coche entra
  por ahí en el anillo rojo. El alcance figura junto al título. Funciona con
  el vídeo y el overlay apagados. Cambiar las fichas o el seguimiento del mapa
  no cambia el centro del radar. Si se pierde la posición del piloto, el radar
  queda vacío.
- **Trazada teórica** muestra la pista y
  [la trazada bajo el coche](#la-trazada-bajo-tu-coche), con la meta, el final
  de cada sector y la calle de boxes. Las cifras son la parte de esta vuelta y
  de la anterior que el piloto ha ido sobre ella.
- **Ritmo** dibuja las diez últimas vueltas enteras del piloto observado y, en
  carrera, las de los coches que van delante y detrás en la clasificación,
  como la [capa del overlay](#101-las-26-capas) del mismo nombre. El número de
  vueltas figura junto al título.
- **Neumáticos** dibuja la temperatura del aire de dentro de cada neumático,
  sector a sector, en las diez últimas vueltas enteras. El título dice
  **Aire por sector °C**. Cada neumático lleva el color que tiene su rueda en
  **Análisis**, y junto a su línea está la lectura de ahora. Debajo del dibujo
  ves qué eje y qué lado del coche van más calientes, y por cuánto. Una `Ø`
  delante indica que se comparan las medias de las últimas vueltas completas,
  hasta tres. Hasta la primera vuelta completa, y después de pasar por boxes,
  se comparan las lecturas de ahora.

  A lo largo de una vuelta la temperatura del aire varía unos grados, y por
  eso cada sector tiene su punto. LFS solo envía la temperatura del aire, de
  modo que el Observador no juzga si un neumático está en su mejor margen. Las
  temperaturas se muestran solo en el panel del piloto y quedan fuera del
  mapa.
- **Seguimiento** muestra las mismas [fichas](#125-seguimiento) que
  **Sesión** para los pilotos que has marcado como A, B, C o D. Para marcar
  a un piloto sin salir de **Piloto**, haz clic derecho sobre su flecha
  en el mapa.

### 12.4. Comparar sectores en directo

En **Rendimiento**, la fila **Sectores (s)** muestra cuánto tardó el
piloto observado en recorrer cada sector. La tabla de posiciones, las
fichas y el panel del piloto observado se actualizan al cruzar cada
parcial. En un circuito de tres sectores,
el primer parcial actualiza S1 mientras S2 y S3 conservan atenuados
los tiempos de la vuelta anterior. Un guion (—) indica que falta el
dato. Al cruzar la meta se confirma el último sector, que se resalta
brevemente mientras los demás se atenúan.

En **Ingeniero de carrera**, cada diferencia aparece en cuanto hay dos
tiempos comparables. El panel resta el tiempo de la referencia automática
al de tu sector. Un valor negativo en verde indica que ganaste tiempo y
uno positivo en rojo, que lo perdiste.

| Sesión | Referencia automática | Cuándo se puede comparar |
| --- | --- | --- |
| Práctica | **Mejor previa** | Al iniciar cada vuelta se toma como referencia la mejor vuelta anterior del piloto. Los tiempos atenuados conservan la referencia de su vuelta. |
| Clasificación | **Mejor previa** y la mejor vuelta de P1, o de P2 si el piloto observado lidera | Se aplica la misma regla a la mejor personal. Cada referencia necesita un tiempo registrado para ese sector. |
| Carrera | **Delante** y **Detrás** en la clasificación | Ambos coches deben haber completado el mismo sector en el mismo número de vuelta. Cada fila se actualiza por separado. |

Supón que P5 y P6 han completado la vuelta. En el panel de P5, la fila
`Detrás · P6` muestra `−0.292` en S1, `+0.230` en S2 y `−0.174` en S3.
El perseguidor recuperó 0,230 s en S2, pero el piloto observado fue
0,236 s más rápido en el conjunto de la vuelta. Un mensaje útil por
radio sería «Te recorta dos décimas en el segundo sector. Le ganas
tiempo en los otros dos».

Para comprobar si la ventaja crece, mira **Intervalo** en la
clasificación de **Sesión**. En tu fila, el verde significa que te
acercas al coche de delante y el rojo, que se te escapa. En la fila de
debajo, el verde significa que el perseguidor se acerca a ti.

### 12.5. Seguimiento

Marca hasta cuatro pilotos para no perder de vista su rendimiento: abre el
[menú](#seguir-un-coche-en-el-mapa) de un piloto y elige **Marcar como** con
una letra de la A a la D. Cada piloto solo puede tener una letra. Para
quitársela, elige **Quitar de** en ese menú.

Las fichas son iguales en los dos modos. Aparecen debajo de la clasificación
en **Sesión**, debajo de la imagen en **Monitor** y en **Piloto**. Pulsa
una ficha para localizar a su piloto en la clasificación y en el mapa.

Cada ficha muestra el puesto, el nombre y la velocidad del piloto, su
vuelta, la diferencia con el líder, el intervalo con el coche de delante, la
última vuelta, la media de tres vueltas, la mejor vuelta y todos los
sectores. Los tiempos y los colores son los de la clasificación. Los únicos
avisos son las sanciones activas y el aspa gris de los abandonos.

En práctica y clasificación, la diferencia se mide con la mejor vuelta de la
sesión. En lugar del intervalo, `Δ S1`, `Δ S2` o `Δ S3` compara la vuelta en
curso con la mejor del propio piloto hasta ese parcial, si se conocen los
parciales de esa vuelta.

La velocidad se muestra en km/h, incluso en boxes si LFS la comunica. Un
coche parado marca `0`. Un guion indica que falta una lectura reciente de
InSim.

En un relevo, las fichas, el halo blanco y el seguimiento del mapa se
mantienen en el mismo coche. El nombre y sus colores se actualizan
con el nuevo piloto. En [Acciones](#consultar-las-acciones) puedes
consultar quién cedió el volante, quién lo recibió y en qué vuelta, si se
conocen esos datos. Si el coche se sustituye por otro, se borra su selección.

**Media 3 v** incluye las vueltas registradas antes de abrir la página.
Para el piloto observado coincide con la de [su panel](#123-panel-del-piloto-observado).
Para los demás, el primer paso por meta tras conectar InSim o tras una
interrupción sirve de referencia. A partir de ahí, el mismo piloto debe
completar tres vueltas cronometradas consecutivas sin pasar por boxes.
Hasta que la media sea fiable, verás un guion largo (—).

En **Ingeniero de carrera**, un punto verde en la tabla marca al piloto
observado. Para compararlo con los coches de delante y de detrás, usa las
[referencias automáticas](#124-comparar-sectores-en-directo).

### 12.6. Vueltas de la sesión

En **Ingeniero de carrera**, abre **Vueltas** para repasar las vueltas de
la sesión según las completa el piloto y comparar dos de ellas. La vista
recoge las vueltas completas y cronometradas que graba la captura, así que
con **Solo overlay (sin grabar CSV)** se queda vacía. Otro coche, otro
circuito u otro piloto empiezan la lista de nuevo.

La página solo enseña las vueltas. No tiene forma de guardarlas ni deja
nada en el dispositivo del ingeniero, así que al cerrarla se olvidan. Los
archivos se quedan en el PC del piloto.

En este PC y en tu red local, **Vueltas** aparece siempre que la página
muestra la telemetría del piloto. Un invitado por Internet solo la tiene
mientras mantengas marcada
[**Permitir que este ingeniero vea mis vueltas**](#compartir-por-internet)
para ese dispositivo.

El primer bloque trata de la tanda en curso.

- Cuatro cifras la resumen: **Mejor vuelta**, **Vuelta media** con el
  número de vueltas que cuenta, **Mejor teórica**, que suma los mejores
  sectores, y **Consumo por vuelta** con las vueltas que da el combustible
  que queda. La media deja fuera la salida desde la parrilla y las vueltas
  de entrada y de salida de boxes.
- La lista tiene la vuelta más reciente arriba, con su tiempo, sus sectores
  y el combustible que gastó, como parte del depósito. El verde marca la
  mejor vuelta y el mejor sector de cada tipo. **Salida** y **Boxes**
  señalan una salida desde la parrilla y una vuelta con parada en boxes.
  Cuando hay más de una tanda, cada una lleva su título.
- **Ritmo** dibuja los tiempos de la tanda, con un punto verde en la mejor
  vuelta y puntos grises en las que no cuentan. Junto al título están la
  tendencia en segundos por vuelta y **Regularidad**, la dispersión de los
  tiempos.
- **Velocidad punta** dibuja la velocidad más alta de cada vuelta de la
  tanda, con un punto verde en las vueltas que alcanzaron la mejor cifra, que
  figura junto al título. En ella se notan un rebufo, el viento o un coche
  dañado.

El segundo bloque compara dos vueltas. La que miras, marcada con `L`, es la
más reciente mientras **Seguir la última vuelta** esté marcada. Pulsa una
vuelta de la lista, o elígela en el primer desplegable, para mirar otra. La
referencia, marcada con `R`, es la mejor de las demás, salvo que elijas una
en el segundo desplegable. La cifra grande que hay al lado es la diferencia
entre los dos tiempos. Si solo hay una vuelta, se muestra sola.

El mapa es el de las otras vistas, con las mismas **Capas**, el mismo zoom
y los mismos gestos. Dibuja las dos vueltas, y un coche marca el punto que
miras en las gráficas. La lista que hay junto a **Capas** elige con qué se
pinta la vuelta, como
[en el mapa de Análisis](#1311-colorear-las-vueltas): **Vuelta**,
**Tiempo ganado / perdido**, **Velocidad**, **Acelerador / freno** o
**Estado de los neumáticos**. Mientras no elijas, dos vueltas se pintan por
el tiempo ganado o perdido y una sola conserva su color. Una opción para la
que la captura no tiene datos aparece atenuada. La escala está debajo del
mapa, y el navegador recuerda tu elección.

**Curva a curva** es la [tabla de
Studio](#51-comparar-una-curva-con-la-referencia), con sus mismas columnas.
La cifra entre paréntesis es el cambio respecto a la referencia y, en los
pedales, cuántos metros antes o después en la pista. **Rectas** y **Vuelta**
completan la suma, de modo que las filas dan la diferencia entre las dos
vueltas. Pulsa una curva y el mapa se acerca a ella, las gráficas la
muestran con 100 m a cada lado y el coche se coloca en su vértice. Pulsa
**Vuelta** para ver de nuevo la vuelta entera.

En **Pasado el límite [s]**, cada cosa que hicieron los neumáticos lleva
un signo pequeño con el color de su luz en los neumáticos y sus segundos:
rojo para el bloqueo, blanco para el patinaje y azul para el
deslizamiento. El deslizamiento dice qué eje deslizó, **Delante** o
**Detrás**, o los dos en dos líneas. Cada tipo ocupa el mismo sitio en
todas las filas, y al señalar un signo se lee qué es.

Las gráficas dibujan **Δ tiempo**, **Velocidad**, **Acelerador y freno**,
**Dirección** y **Marcha** a lo largo de la vuelta, con la referencia en
línea discontinua. Las franjas numeradas del fondo son las curvas. Pasa el
puntero por las gráficas, o tócalas, para leer las dos vueltas en ese punto
y ver el coche allí en el mapa. El punto sigue marcado cuando el puntero
sale. Amplía con la rueda del ratón, con dos dedos o con + y −. Con el zoom
puesto, arrastra con el ratón para moverte por la vuelta. **Restablecer zoom** o un
doble clic enseñan de nuevo la vuelta entera.

El segundo desplegable ofrece además **Otros coches**: la mejor vuelta de
cada uno de los demás coches de la sesión en curso, la más rápida primero,
con quién la dio. Elige una para poner la vuelta de tu piloto a su lado.
LFS dice dónde está cada coche diez veces por segundo, y nada de sus
pedales. Por eso esa vuelta tiene el tiempo a lo largo de la vuelta, la
velocidad y la trazada en el mapa, y **Acelerador y freno**, **Dirección**
y **Marcha** enseñan solo a tu piloto. En **Curva a curva**,
**Decelera [m antes]** ocupa el lugar de **Frena [m antes]**: dónde empezó
cada uno a perder velocidad antes del vértice, que es donde un piloto
levanta el pie si lo hace antes de frenar. Los tiempos de vuelta son los
de LFS, y el tiempo de cada curva se da en centésimas de segundo.

La vuelta de otro coche cuenta cuando LFS la ha cronometrado, y solo si el
coche la dio de meta a meta sin pasar por boxes, sin un reinicio y sin un
hueco en sus posiciones. Las vueltas son las de esta sesión: un reinicio
las olvida. Se ofrecen en los circuitos de los que la aplicación tiene
tabla, en cuanto tu piloto tiene una vuelta con la que compararlas. En
línea, la posición de un coche con retraso es menos exacta, y su vuelta
también.

### 12.7. Paradas en boxes

Con permiso del piloto, el ingeniero de carrera prepara la próxima parada
desde la página y lee qué se hizo en la última.

#### Próxima parada (F12)

El piloto puede autorizar a un ingeniero de confianza para preparar
la parada. El piloto decide cuándo entrar a boxes. Hace falta una
captura en directo con InSim, Studio y LFS en el mismo PC. El vídeo
es opcional.

1. En **Observador → Ingeniero de carrera**, espera a que Studio identifique
   al piloto local en pista. El enlace normal de tiempos sigue siendo de
   solo lectura. En este PC, marca
   **Permitir instrucciones para la próxima parada (F12)** y después pulsa
   **Abrir en el navegador**. Para otro dispositivo de una red local de
   confianza, usa **Copiar enlace de control de boxes**. Guarda el enlace en
   privado. Quien lo tenga puede modificar tus instrucciones para esa
   parada. En cada parada hay que volver a marcar la casilla y usar un
   enlace nuevo.
2. Por Internet, marca
   **Permitir que este ingeniero configure mis paradas (F12)** en la fila
   del dispositivo conectado. Al elegir otro dispositivo le transfieres el
   permiso. En carrera, el permiso se pausa al entrar en boxes o ceder el
   volante. Se reactiva sin repetir el código cuando vuelves a pista al
   volante del mismo coche en la misma carrera, si el dispositivo sigue
   autorizado. Puedes desmarcar la casilla incluso durante la pausa. Fuera
   de carrera, autoriza cada parada por separado. También puedes marcar la
   casilla [antes de crear el enlace](#compartir-por-internet).
3. En el navegador, abre **Piloto** y pulsa **Próxima parada** junto
   a **Piloto observado**. El botón aparece cuando tienes permiso y el
   coche admite instrucciones. Abrir el panel no envía ninguna orden. En
   **Autonomía al salir (vueltas)** indica el total de vueltas que
   quieres poder dar si paras ahora. Admite hasta un decimal.
   Si te queda combustible para 3 vueltas y escribes `8,5`, necesitas
   repostar para otras 5,5. Deja el campo vacío para conservar la
   instrucción de combustible de F12. Escribe `0` para no repostar.
   Si ya tienes suficiente, verás **Sin repostaje** y al confirmar
   se enviará un cero.
4. Para calcular un repostaje hace falta conocer el consumo por vuelta.
   El Observador convierte la autonomía deseada en un nivel de combustible,
   con un máximo del 100 % del depósito. Resta el nivel actual y redondea
   hacia arriba el porcentaje que hay que añadir. Por ejemplo, si faltan
   5,5 vueltas de combustible y gastas un 3 % por vuelta, necesitas un
   16,5 % y se envía un 17 %. Comprueba la autonomía prevista antes de
   confirmar. El redondeo puede darte algo más de lo pedido, pero la
   previsión solo cuenta el combustible que cabe en el depósito.
   En una carrera a vueltas, el margen en meta compara esa autonomía
   con la distancia hasta la bandera, incluida la parte pendiente de
   la vuelta actual. Ambas cifras se indican en vueltas. El margen es
   rojo si falta combustible, amarillo de cero a menos de media vuelta
   y verde a partir de media vuelta. Sin una referencia válida o con
   vuelta perdida se omite el margen.
5. Para ver también cuántos litros se añadirán, el piloto puede confirmar la
   capacidad del depósito si el perfil de Studio contiene un `CAR_info.bin`
   del coche. Marca esa casilla solo si la cifra corresponde al depósito
   lleno de ese coche. Para un mod, nombra el archivo con su identificador
   de seis dígitos, por ejemplo `012abc_CAR_info.bin`. La casilla está bajo
   **Permisos locales** en Studio y dice «Depósito lleno del», el coche y
   los litros.
6. Elige si se reparan los daños. En **Cuándo cambiar gomas**, elige
   **Siempre**, **Nunca** o **Por desgaste** con un umbral en porcentaje.
   **Compuesto delantero** y **Compuesto trasero** indican qué goma
   montar en cada eje. La presión en bar y la caída en grados están
   siempre a la vista, inicialmente **Por rueda**. Elige **Por eje**
   para ajustar los dos lados a la vez. Esto puede copiar los ajustes de
   la izquierda a la derecha. Si dejas el selector y esos campos intactos,
   se conserva la simetría de F12. Los ángulos de alerón requieren que
   el coche tenga alerones regulables.
7. **Revisar cambios** muestra el resumen. Puedes pulsar **Volver**
   para corregirlo. Solo **Confirmar y enviar** transmite la orden a LFS.
   Hazlo antes de entrar al carril de boxes. Si cambia la cantidad
   que hay que añadir, revisa la nueva previsión antes de confirmar.
   Una vez enviada, la orden de repostaje se mantiene fija aunque sigas
   gastando combustible.
   LFS aplica los límites del coche y puede sustituir un valor por otro.
   Las respuestas muestran la presión en bar, igual que el formulario.
   Si falta alguna respuesta, comprueba F12 antes de repetir
   la orden. La respuesta indica el ajuste que aceptó LFS. Consulta
   **Última parada** para comprobar el trabajo realizado. Revisa y
   confirma cada orden nueva. Al reconectar no se reenvían órdenes
   anteriores.

**Borrar borrador** descarta los cambios que aún no has enviado desde ese
navegador. Para retirar los cambios de reglaje pendientes en LFS, pulsa
**Anular cambios de reglaje** y después **Confirmar anulación**. Esto
también anula los cambios pendientes del piloto. Se reinicia
la simetría y se conservan las instrucciones de combustible y desgaste.
Comprueba la reparación en F12. Retirar el permiso deja en el juego las
instrucciones que ya se habían enviado.

En **Piloto** puedes consultar **Última parada** sin permiso de F12.
Cuando LFS confirma el final de la parada, verás el tiempo detenido.
Si hay datos de los trabajos, también verás el número de parada, las
vueltas completadas, las gomas montadas o conservadas en cada rueda,
el repostaje, las reparaciones y los cambios de reglaje. Un guion
indica que se desconoce la goma. Si el Observador registra la salida
de boxes, puede guardar la autonomía estimada al salir y el margen
previsto en meta. Tras repostar, el cálculo del margen puede requerir
otro paso por meta.

### 12.8. Compartir con otros dispositivos

La página se abre en este PC. Otros dispositivos la abren por tu red local
o, con un enlace privado, por Internet.

#### Compartir la página

El acceso desde otros equipos empieza desactivado. Para invitar a
alguien de fuera de tu red, usa [Compartir por Internet](#compartir-por-internet).
Para otro dispositivo de tu red local, sigue los pasos de abajo.
Studio recuerda el ajuste de red local al reiniciar.

1. Conecta los equipos a la misma red de confianza y marca **Permitir
   el acceso desde mi red local**. Windows puede pedir permiso.
2. Pulsa **Copiar dirección** y abre el enlace en el otro dispositivo.
   Si hay varias, **Copiar direcciones** copia una por línea. Elige la
   de la red que comparten los dos equipos. La dirección `127.0.0.1`
   solo funciona en el ordenador que sirve la página.

La página local usa HTTP y no pide contraseña. Si activas el acceso local,
cualquier dispositivo que pueda alcanzar esa dirección y puerto puede
consultar la sesión, incluidas la telemetría y las vueltas del piloto en
**Ingeniero de carrera**. El código de vídeo solo protege el acceso a la
emisión.
La aplicación intenta usar el puerto 8765. Si está
ocupado, elige otro libre y lo incluye en la dirección. Copia de nuevo
el enlace si cambia.

Para limitar la página a este equipo, desmarca el acceso desde la red
local y cierra cualquier invitación por Internet. Para cerrarla a todos,
desmarca **Activar página del observador**.

#### Compartir por Internet

Puedes usar el mismo enlace privado en dos navegadores a la vez, tanto en
**Espectador** como en **Ingeniero de carrera**. Cada navegador necesita la
autorización del anfitrión y empieza en modo de solo lectura. En cada uno
puedes marcar hasta cuatro pilotos y seguir un coche en el mapa con
independencia de la cámara de LFS.

1. En el PC de Windows donde juegas, abre **Observador** y marca
   **Activar página del observador**. Deja desmarcado **Permitir el
   acceso desde mi red local**. Si ya compartes vídeo en local, pulsa
   primero **Detener vídeo**.
2. Elige **Espectador** para compartir los tiempos públicos. Un enlace
   de espectador nunca da acceso a telemetría privada, aunque empieces
   a pilotar. Para incluir combustible, neumáticos y mandos, inicia la
   captura y elige [**Ingeniero de carrera**](#ingeniero-de-carrera)
   cuando Studio identifique al piloto local. Si aún no has salido
   a pista, usa la opción del paso 4.
3. Abre **Compartir por Internet**. En el PC del juego usa la última
   versión estable oficial de `cloudflared` para Windows. Si Studio
   no la encuentra, **Descargar cloudflared** abre la página de descarga.
   Guarda el archivo en un disco local. Pulsa **Elegir cloudflared.exe**
   y selecciona `cloudflared.exe` o `cloudflared-windows-amd64.exe`.
4. Para vincular el navegador desde el garaje, marca
   **Invitar a mi ingeniero antes de salir a pista**. Esta opción aparece
   cuando la captura está activa e InSim está conectado pero LFS aún no te
   ha identificado como piloto local. El ingeniero puede esperar aunque ya
   haya otros coches en pista. Si quieres compartir la imagen en directo,
   marca **Incluir vídeo del juego**. Marca **Audio de LFS** para incluir el
   sonido. El invitado verá todo lo que aparezca en la ventana de LFS,
   incluidos los menús y el chat. Para decidir ya qué podrá hacer tu
   invitado, marca
   **Permitir que mi invitado elija el piloto y la cámara de LFS** o, si es
   tu ingeniero,
   **Permitir que este ingeniero configure mis paradas (F12)**. El primer
   dispositivo que autorices recibe ese permiso en cuanto LFS lo permita.
5. Pulsa **Crear enlace privado**. El *paso 1* muestra el tiempo
   transcurrido. Studio espera hasta dos minutos para conectar y hasta
   quince para que Cloudflare publique la dirección en el DNS. Puedes
   cancelar la espera. El *paso 2* muestra la dirección privada cuando
   esté lista. Pulsa **Copiar enlace privado** y envía el enlace
   por mensaje privado, por ejemplo en Discord o Telegram. Si no vinculas
   un navegador en 10 minutos, el enlace caduca.
6. El invitado abre el enlace y pulsa *Solicitar acceso*. Su navegador
   muestra un código de seis cifras. Pídele que mantenga la página
   abierta y te lea las cifras por llamada o te las envíe por un chat
   de confianza.
7. En el PC del juego, el *paso 3* indica que hay una solicitud de
   acceso. Escribe ahí las seis cifras y pulsa **Autorizar** antes de
   que termine la cuenta atrás.
   El código caduca a los dos minutos o al vencer el enlace, lo que
   ocurra primero. Si el enlace sigue activo, el invitado puede pulsar
   *Solicitar otro código*. Si autorizaste el acceso justo antes de un
   corte, el navegador comprueba primero si ya tiene permiso.
   Autoriza solo el código que te comunique tu invitado. El código de
   vídeo que muestra Studio para compartir en local se usa por separado.
8. Para añadir un segundo navegador, por ejemplo el del móvil junto al
   del PC, espera a que se conecte el primero. Pulsa **Añadir dispositivo**
   en Studio. El mismo enlace privado admite un segundo navegador durante
   10 minutos. Si ya tenías la página abierta, recárgala. Repite los
   pasos 6 y 7 con el código del segundo navegador, aunque ambos compartan
   IP. Studio muestra **Dispositivo 1** y **Dispositivo 2** por orden de
   autorización.
9. Si incluiste vídeo, en cada navegador puedes pulsar **Ver en directo** en
   **Sesión**. Studio empieza a capturar la ventana del juego cuando se
   conecta el primer invitado. El reproductor empieza silenciado. Pulsa
   **Activar sonido** si hay audio del juego. El vídeo remoto se ve en
   directo, sin pausa ni rebobinado.

Por Internet, ambos modos intentan transmitir hasta 1920 × 1080 a
30 fps. Studio respeta las proporciones de la ventana sin ampliar las
ventanas pequeñas. Puedes [comprobar la calidad en el reproductor](#usar-el-reproductor).

Cada navegador guarda su propia cookie de sesión. No hace falta crear
una cuenta. Recargar o cerrar una pestaña conserva el permiso. Puedes
volver a abrir el enlace en ese navegador mientras conserve la cookie.
Si estabas viendo el vídeo y recargas enseguida la misma pestaña,
el Observador intenta recuperarlo sin sonido mientras el navegador
siga autorizado. Si hace falta, vuelve a pulsar **Ver en directo**.

*Dejar que un ingeniero vea tus vueltas.* En **Ingeniero de carrera**,
marca **Permitir que este ingeniero vea mis vueltas** en la fila del
dispositivo autorizado para darle a ese navegador la vista
[Vueltas](#126-vueltas-de-la-sesión). Cada dispositivo tiene su casilla.
Desmárcala para retirarle las vueltas.

*Entre carreras.* Tu ingeniero sigue vinculado cuando entras en boxes,
se reinicia una carrera o cambia la sesión. Si la captura no puede
verificar al piloto local, **Esperando al piloto** sustituye las lecturas
privadas. En cuanto LFS vuelve a identificarte, los datos nuevos
aparecen automáticamente.

*Relevos.* Mientras otro piloto conduce tu coche, el ingeniero remoto
solo ve el cronometraje público. Se desactivan los controles y se
pausa el vídeo. Si había una transmisión activa, el navegador intenta
reanudarla cuando vuelves al volante. El [control de boxes](#próxima-parada-f12)
tiene su propio permiso.

*Finalizar el acceso.* Pulsa **Desconectar** en la fila de un dispositivo
en Studio para retirar el acceso a ese navegador. El invitado también
puede pulsar **Desconectar** en su navegador y confirmar. El otro navegador
sigue conectado. Al desconectarse el último dispositivo, termina la sesión
compartida. **Dejar de compartir** en Studio finaliza el acceso para todos.
También se cierra el enlace al cambiar manualmente de modo o de acceso a
la red, desactivar la página del Observador, salir de Studio o perder
el túnel. Crea otro enlace para cambiar los permisos de vídeo.

Cloudflare gestiona la página, la imagen de su cabecera, la imagen del
circuito, los datos de sesión, la telemetría y las vueltas que compartas,
los cambios de cámara autorizados y la información que se intercambia para
conectar el vídeo. El servicio temporal Quick Tunnel está pensado para
pruebas y no garantiza disponibilidad. Comparte solo los datos que estés
dispuesto a enviar a través de ese servicio.

Dos invitados comparten una única captura de Windows. El PC del juego
codifica y envía una transmisión WebRTC independiente a cada uno. Comprueba
que tienes suficiente ancho de banda de subida para las dos. El vídeo y el
audio opcional llegan directamente a cada dispositivo, sin pasar por el
túnel. El servidor STUN de Cloudflare ayuda a cada equipo a conocer su
dirección pública. El anfitrión y cada invitado pueden ver la IP pública del
otro. No hay servidor de retransmisión intermedio. La IPv4 pública de cada
invitado debe coincidir con la que usa para abrir la página. IPv6, una VPN,
una NAT restrictiva o el bloqueo de UDP pueden impedir el vídeo. Si solo
falla el vídeo, siguen disponibles los tiempos, el mapa, las fichas de los
pilotos y la telemetría compartida.

Cuando el vídeo falla, la página dice dónde: el navegador del invitado no ha
dado una dirección IPv4 pública que el anfitrión pueda comprobar; el PC del
anfitrión no ha encontrado una dirección pública o no ha podido capturar la
ventana de LFS; la red del anfitrión usa un puerto público distinto para
cada destino; no ha habido camino directo entre las dos redes; o la conexión
se ha perdido después de empezar. Studio anota la misma causa en su
registro, sin direcciones.

### 12.9. Vídeo

La página puede enseñar la imagen del juego. Studio captura la ventana de
LFS, o la comparte el navegador del PC de LFS.

#### Retransmisión en el PC de LFS

Para ver el directo en Windows, usa **Compartir vídeo de LFS** en Studio.
El instalador de Windows incluye los componentes de vídeo. Si ejecutas
Studio desde el código fuente en Windows, añádelos con
`pip install -e ".[studio,video]"`. Para revisar una acción reciente
durante una sesión en directo, usa el
[selector de ventanas del navegador](#elegir-la-ventana-en-el-navegador).

Deja una sola ventana de LFS abierta, sin minimizar y con la imagen en
movimiento. A pantalla completa, usa el modo sin bordes. El modo exclusivo
puede dejar la imagen en negro. Si pilotas, elige la cabina en LFS.
Al compartir vídeo de espectador desde Studio se activa **Auto**.
**Ingeniero de carrera** muestra la misma ventana que ve el piloto.

#### Compartir vídeo en directo

Estos pasos usan el código de vídeo local. Para una invitación privada
por Internet, consulta [Compartir por Internet](#compartir-por-internet).

1. Activa la página del Observador. Si vas a verla en un móvil, una
   tableta u otro ordenador, [activa el acceso desde la red local](#compartir-la-página)
   en una red de confianza. La página y las solicitudes de conexión usan
   HTTP sin cifrar. Para verlo en el PC de LFS, deja desactivado el acceso
   desde la red.
2. En el PC del juego, abre **Observador** → **Vídeo y audio** en Studio. El
   vídeo y el sonido están desactivados por defecto. Marca **Audio de LFS** si
   quieres incluirlo y pulsa **Compartir vídeo de LFS**. Solo se puede iniciar
   la emisión desde este equipo. Studio muestra un código de seis cifras de un
   solo uso.
3. Elige un navegador compatible con WebRTC. En el PC de LFS, pulsa
   **Abrir en el navegador** para usar la dirección `127.0.0.1`. Sin acceso
   desde la red local, el vídeo se conecta solo. Desde otro dispositivo,
   abre la dirección de red normal que muestra Studio.
4. Busca el reproductor en **Sesión**. Si aún no está conectado, introduce
   el código y pulsa **Conectar**. Tienes cinco minutos para conectarte. Ese
   plazo solo se aplica a la conexión inicial. El reproductor empieza
   silenciado. Pulsa **Activar sonido** si quieres oír el juego.

Si recargas la misma pestaña del receptor en menos de 15 segundos,
el Observador intenta volver a conectarse a Studio. El vídeo puede
tardar unos instantes y vuelve silenciado. Solo se recupera una conexión
ya establecida. El código sigue siendo de un solo uso. **Detener vídeo**
y los cambios de modo cancelan la reconexión.

Si se interrumpe el cronometraje pero sigue llegando vídeo, la imagen
continúa. Si el navegador pierde brevemente la comunicación con Studio, deja
abierta la pestaña mientras intenta recuperar la conexión.

Para ver los tiempos no hace falta código. Necesitas un código nuevo para
ver el vídeo en otra pestaña u otro dispositivo, si caduca el anterior o si
falla la reconexión. En Studio, pulsa **Detener vídeo** si aún hay una
emisión activa y vuelve a pulsar **Compartir vídeo de LFS**. Tras cinco
códigos equivocados, el reproductor pide esperar 30 segundos.

Studio inicia la captura de imagen de Windows solo cuando el espectador
se conecta. Captura la ventana del juego que pertenece a `LFS.exe`.
El escritorio, las demás ventanas, el micrófono y la cámara web quedan
fuera de la emisión. El navegador que recibe el vídeo no necesita permiso
para compartir la pantalla. El código no concede el control de cámara.
En esta conexión local WebRTC envía el directo a un solo dispositivo.
En ambos modos Studio intenta transmitir hasta 1920 × 1080 a 30 fps.
Conserva las proporciones de la imagen sin ampliar las ventanas
pequeñas. Si el PC tarda demasiado en codificar el vídeo, Studio puede
bajar a 720p y volver a probar la resolución original cuando se recupere.
Esta modalidad no guarda imágenes para repetirlas, ni
siquiera en el PC de LFS.

**Audio de LFS** recoge solo el sonido del juego en Windows a partir de
la compilación 20348. Si falta la pista, el reproductor indica **Sin audio**
y el vídeo continúa en silencio. Para añadir el sonido una vez iniciada
la emisión, detén el vídeo, marca **Audio de LFS** en Studio y genera otro
código. Si aparece **Audio interrumpido**, deja el vídeo en marcha.
El reproductor vuelve a usar la pista en cuanto se recupera y recuerda
si la habías silenciado. **Silenciar** y **Activar sonido** solo afectan al reproductor.
El piloto seguirá oyendo LFS. Si al cambiar de ventana deja de sonar el
juego, activa el sonido en segundo plano en las opciones de LFS
(*Sound when window is inactive*). El Observador mantiene el mezclador
de Windows intacto y no graba vídeo ni audio en disco.

Si baja el rendimiento, pulsa **Detener vídeo** en Studio. Así cancelas
el código pendiente o terminas la emisión y liberas la ventana del juego.
El cronometraje y la telemetría siguen activos. Cambiar entre **Ingeniero
de carrera** y **Espectador** también detiene el vídeo. Si ves los tiempos
y falla la conexión de vídeo, comprueba que el navegador admita WebRTC y
que la red permita la comunicación entre dispositivos. Prueba con otro código.

#### Elegir la ventana en el navegador

1. Deja el vídeo de Studio desactivado. Si vas a usar otro dispositivo,
   activa el acceso por red antes de abrir el navegador. En el PC de LFS,
   abre en Chrome o Edge la dirección `http://127.0.0.1` con el puerto
   que muestra Studio.
2. En el [reproductor](#usar-el-reproductor), marca **Audio de LFS**
   si quieres oír el juego y pulsa **Ver ventana de LFS**. Elige la
   ventana del juego cada vez, también si recargas la página del PC de
   LFS. El reproductor rechaza pantallas y pestañas. Si te lo ofrece,
   permite compartir solo el audio de la aplicación. Si ves **Sin audio**,
   vuelve a elegir la ventana y comprueba si el navegador ofrece su
   sonido. El Observador descarta el audio
   del sistema y las pistas sin identificar.
3. Comprueba que ves la ventana correcta. Para enviar el directo a otro
   dispositivo, pulsa **Compartir vídeo** o **Compartir vídeo y audio**.
   Abre la dirección de red normal en el otro dispositivo, introduce el
   nuevo código en la misma pestaña y pulsa **Conectar**. El reproductor
   empieza silenciado y muestra el directo aunque en el PC revises una
   acción anterior.
4. Pulsa **Dejar de compartir** para cortar la emisión y mantener la
   imagen local. **Detener vídeo** en el navegador del PC de LFS
   también cierra la vista local.

El selector de ventanas del navegador solicita hasta 1920 × 1080 a
30 fps en ambos modos. **Ingeniero de carrera** sigue en directo,
sin repeticiones ni controles de cámara. El reproductor local empieza
silenciado aunque incluyas el audio para un compañero. En **Monitor**,
el sonido sigue al vídeo también en diferido. Si oyes eco, pulsa
**Silenciar** en el navegador del PC de LFS. Cada reproductor regula
su propio sonido.

#### Usar el reproductor

Si el anfitrión comparte vídeo por Internet, pulsa **Ver en directo**.
Cambiar de vista dentro del Observador mantiene la conexión y la emisión.
En navegadores compatibles, puedes deslizar el dedo hacia abajo en
cualquier parte del Observador sin recargar la página por accidente.
Si quieres recargarla, usa el menú del navegador.

Puedes comprobar la calidad en el dispositivo que recibe el vídeo,
tanto por red local como por Internet. En **Espectador**, pulsa
**Ampliar**. En **Ingeniero de carrera**, abre **Piloto**. El
reproductor indica la resolución recibida y, si el navegador lo permite,
al cabo de unos segundos muestra también los fps aproximados. La emisión
puede bajar de resolución o mostrar menos fotogramas por segundo según
la ventana de origen, el equipo, el navegador, el codificador y la red.

En **Ingeniero de carrera**, el reproductor está disponible en **Sesión** y
en **Piloto**; **Vueltas** no lo lleva. Abre **Piloto** para ver el directo
en grande junto a la telemetría del
[panel del piloto](#123-panel-del-piloto-observado). Ves la misma ventana de
LFS que el piloto, sin mandos de cámara. Elegir pilotos en las fichas o en
el mapa no cambia esa imagen. Puedes pasar a **Pantalla completa**
directamente desde cualquiera de las dos. Su panel se titula ahí
**Vista del piloto**, y **Monitor** para un espectador.

Pulsa **Pantalla completa** en el reproductor o haz doble clic en la imagen.
Si el navegador no permite la pantalla completa, el reproductor ocupa toda
la ventana. Toca la imagen o mueve el puntero para ver los mandos. Pulsa
**Salir de pantalla completa** o Esc para volver. Solo el navegador
autorizado para cambiar la cámara muestra sus mandos.

El Observador recorta el marco de la ventana cuando reconoce el área de
juego. El overlay de Race Engineer del piloto usa ventanas independientes
y queda en privado. Lo que dibuja el propio LFS dentro del juego, como el
panel de F9, sigue visible.

### 12.10. Monitor, Realización y rótulos

En modo espectador la imagen es el monitor de una retransmisión.
**Realización** elige el coche y la vista que LFS enseña a todos, y
**Rótulos** pone los rótulos sobre la imagen.

#### Monitor

En **Espectador**, inicia y mira el vídeo en **Sesión**. Pulsa **Ampliar**
en el reproductor compacto para abrir **Monitor** con los mandos de
reproducción disponibles. Los pilotos que has marcado siguen debajo de la
imagen. Pulsa **Volver** para regresar a la vista anterior sin cambiar de
emisión. Al ampliar el reproductor se mantienen los mismos permisos de
cámara y repetición.

En **Monitor**, la [clasificación](#122-seguir-la-sesión) aparece
al lado del vídeo o debajo, sin tapar la imagen. Si tienes abiertos los
mandos de cámara, pulsa **Posiciones** para volver a la tabla.

La imagen aparece dentro de un monitor plano, que desaparece a pantalla
completa. El marco respeta las proporciones del juego.

#### Rótulos

El Observador no dibuja nada encima de la imagen de LFS salvo que pulses
**Rótulos** en **Monitor**: son los de una retransmisión deportiva. El botón
de al lado, **Elegir rótulos**, tiene una casilla para cada uno de los tres,
y el que desmarques no se enseña hasta que lo vuelvas a marcar:

- **Posiciones**: la clasificación, arriba a la izquierda, con la diferencia
  con el líder en carrera y la mejor vuelta en práctica y clasificación.
  Tiene diez líneas, y un coche en cámara que va más atrás se enseña entre
  sus dos vecinos.
- **En cámara**: el piloto en cámara, abajo a la izquierda, con su puesto y
  su mejor vuelta y, cuando está a menos de un segundo de otro coche, la
  lucha y la diferencia.
- **Lucha**: la lucha y la diferencia otra vez, abajo a la derecha, con los
  dos nombres.

Los rótulos son de tu navegador, que recuerda la elección; siguen los
tiempos de la imagen, también en diferido, y no se dibujan en una imagen
demasiado pequeña para leerlos ni en el vídeo del ingeniero.

#### Realización

**Realización** tiene las cuatro vistas de LFS y, debajo, la fila
**Planos**: **Frontal**, **Lateral**, **Rasante** y **Pista**. **Auto**
elige por sí solo el coche y la vista, y dice por qué.
[Realización](#109-realización) describe cada control.

*Elegir la vista desde Studio.* En **Observador → Espectador**, activa la
página y detén la captura. Cuando InSim confirme que eres espectador o estás
viendo una repetición multijugador, usa **Realización** en Studio para
elegir un piloto y la vista **TV**, **Cabina**, **Persecución** o **Aérea**,
o uno de los **Planos**. Abrir el Observador conserva la vista actual.
Puedes manejar la cámara sin abrir el panel flotante del overlay ni dar
permiso a ningún navegador, incluso mientras compartes por Internet. El
juego y los dos vídeos muestran la misma vista. Las fichas y
**Seguir en el mapa** siguen siendo independientes. **Ingeniero de carrera**
no permite controlar la cámara.

El botón **Realización** está en la parte superior de la página. Abre los
mandos en un panel sobre la página que estés usando, debajo de la imagen
para que veas cada corte. Arrastra el panel por su título y volverá a
abrirse donde lo dejaste. Cuando Studio abre la página, el panel ya está
abierto, salvo que lo dejaras cerrado. En un móvil se abre junto al borde
inferior. **Monitor** acopla el mismo panel con su propio botón. Un candado
en el botón indica que ese navegador no tiene permiso. Púlsalo para ver cómo
conseguirlo.

Si Studio recibe confirmación de que alguien está viendo el vídeo
nativo de **Espectador**, empieza a alternar F9 y F10 en LFS.
Hace falta estar como espectador en el juego o ver una repetición
multijugador en marcha. El código de conexión por sí solo, la captura
manual de una ventana en el navegador y el modo **Ingeniero de carrera**
no activan esta función. LFS conserva sus propios nombres, tiempos y posiciones.

Usa **Panel LFS** en [Realización](#109-realización), en Studio o en el
navegador con permiso de control local o de red local. Los invitados por
Internet ven el resultado. Si cambias de panel en el juego, Studio te cede
el control. Para retomarlo, elige un botón. Al acabar la emisión, Studio
intenta recuperar el panel anterior si sigue en la misma sesión y LFS
confirma el cambio. Si desconoce el panel de partida, cierra el que abrió.

#### Compartir el control de la cámara

Estos pasos son para un operador en este PC o en tu red local. Para
un invitado por Internet, usa el [permiso específico de Studio](#compartir-por-internet).

1. Detén la captura y activa la página en modo **Espectador**. El panel
   flotante [Realización](#109-realización) es opcional. Si vas a usar otro
   dispositivo, permite primero el acceso desde la red local.
2. En este PC, pulsa **Abrir en el navegador**. La página se abre con los
   mandos listos y Studio marca **Permitir control de cámara**. Para un
   operador de tu red local, marca tú esa casilla, usa
   **Copiar enlace de control** y mantén el enlace en privado.

Quien tenga el enlace de control puede abrir **Realización** en el navegador
y usar [sus mandos](#109-realización), incluidas las vistas y los
**Planos**, las flechas ↑ y ↓ para moverse por la clasificación, **Ver**,
**Auto** y **Panel LFS**. En una MPR también puede pausar o mover la
repetición en LFS. Para pasar directamente a un piloto, abre su
[menú](#seguir-un-coche-en-el-mapa) y elige **Enfocar en LFS**. Las skins
solo se pueden pedir en el panel de escritorio. La página usa HTTP sin
cifrar. Usa una red de confianza y mantén el enlace en privado. Para
revocarlo, desmarca **Permitir control de cámara**, desactiva la página,
cierra el panel flotante si está abierto o sal de Studio. Los enlaces de
control anteriores también caducan al iniciar la captura o al empezar o
terminar de compartir por Internet. Mientras compartes, pulsa
**Abrir en el navegador** para dirigir desde este PC cuando LFS permita
cambiar de cámara. Al ceder el control a un invitado por Internet se revoca
el enlace local. Para recuperarlo, retira el permiso al invitado y vuelve a
pulsar **Abrir en el navegador**.

Si también has abierto el panel flotante, puedes marcar
**Ocultar controles flotantes** en Studio tras autorizar
el control. Al retirar el permiso, el panel recupera su visibilidad anterior.

*Permitir que un invitado elija la vista.* Este permiso opcional solo
vale para la invitación actual de **Espectador**.

1. Cuando InSim permita cambiar de cámara, marca
   **Permitir que mi invitado elija el piloto y la cámara de LFS** en la
   fila del dispositivo autorizado en Studio. Si lo marcaste antes de crear
   el enlace, el primer dispositivo ya lo tiene. No hace falta enviar otro
   enlace.
2. En la página del invitado desaparece el candado del botón
   **Realización**. El invitado abre el panel y elige piloto y vista. El
   cambio se refleja en el juego y en cada transmisión.
3. Solo un invitado a la vez puede controlar la cámara. Si marcas la
   casilla del otro dispositivo, le transfieres el control. Al desmarcarla
   o perder el permiso de InSim, los mandos desaparecen de inmediato.
   Ambos navegadores conservan el acceso a la página y al vídeo conectado.

El invitado por Internet no puede usar **Auto**, pausar, retroceder o
avanzar en una repetición de LFS ni solicitar descargas de skins. Ese
invitado tiene las vistas y los cuatro **Planos**, pero no **Panel LFS**,
**Quitar esta cámara** ni **Recuperar todas**.

#### Repetir la acción

*Sesión en directo en modo Espectador.* Con el selector de ventanas y un
navegador compatible en el PC de LFS, puedes revisar hasta tres minutos de
vídeo en memoria. La calidad depende de la imagen capturada y de la
capacidad de grabación del navegador. Puedes pausar, reanudar, saltar −10 o
+10 segundos o arrastrar la línea de tiempo. **Cámara lenta**, junto a esos
botones, pasa de 1× a ½×, a ¼× y vuelve. Si la pulsas en directo, empieza en
el instante más reciente y se va quedando atrás. Se ve sin sonido hasta
volver a 1×. El mapa, la clasificación y las **Acciones** siguen tu vídeo
local. LFS y los demás espectadores siguen en directo. Pulsa **Directo** o
**Volver** para volver al directo y recuperar el control de cámara. Si
caduca el instante en pausa, el navegador vuelve al directo automáticamente.
El historial de vídeo se reinicia al cambiar de sesión. Sin búfer puedes ver
el directo.

*Repetición multijugador (MPR).* El enlace normal permite mirar sin mover
LFS. Con [permiso de operador local](#compartir-el-control-de-la-cámara), la
línea de tiempo, la pausa y **Cámara lenta** actúan sobre la repetición
abierta en LFS. También lo hacen desde el panel **Realización** del operador
de tu red local. Todos los que miran ven esa velocidad y el botón muestra la
que comunica LFS. Si retiras ese permiso o cierras Studio, la repetición
vuelve a su velocidad normal. En una MPR no hay un búfer aparte de tres
minutos.

En **Monitor**, pulsa la marca de tiempo (↶) de una entrada de
**Acciones** para verla desde unos cinco segundos antes o desde el primer
instante disponible. En una MPR, LFS salta a ese punto y enfoca al piloto
implicado si puede identificarlo en pista. Se mantienen el seguimiento del
mapa y los pilotos seleccionados en A–D. Al rebobinar un directo solo ves
el encuadre que se grabó en ese momento.

[Volver al índice](#índice)

## 13. Mapa y altimetría

### 13.1. Mapa del circuito

En **Mapa del circuito**, las líneas continuas muestran por dónde pasaron
los coches en las vueltas grabadas. Si activas **Trazada teórica**, verás
una guía blanca discontinua calculada a partir de la geometría del
circuito. La leyenda y la escala de colores quedan debajo del mapa.
Una barra dentro del mapa indica la distancia.

La vuelta de referencia es una grabación. Si has fijado una para ese
coche y circuito, encabeza la comparación aunque no esté marcada. En
otro caso se usa la primera de la selección. Los identificadores `L1`,
`L2` y siguientes indican el orden de comparación. Con varias vueltas,
**Vuelta grabada** permite destacar una sin cambiar la referencia.
El mapa también sigue la vuelta que elijas en Análisis.

Usa + y − o la rueda del ratón para ajustar el zoom. Arrastra para desplazar
el mapa. El punto sigue al cursor de las gráficas. Si seleccionas una curva en
**Resumen** con el eje en distancia, el mapa amplía ese tramo. Haz doble clic
o pulsa **Ajustar** para recuperar la vista completa.

#### 13.1.1. Colorear las vueltas

Elige el dato en **Color según**. Si aún no has elegido uno, el mapa
muestra una sola vuelta en su color y, al comparar dos con posición en
pista, destaca dónde se gana o pierde tiempo. Recuerda tu elección y usa
**Vuelta** si los archivos no tienen los datos necesarios.

| Modo | Interpretación |
| --- | --- |
| **Vuelta** | Cada trazada tiene el color de su gráfica. Acerca el mapa en una curva para distinguir las líneas que se superponen. |
| **Tiempo ganado / perdido** | El verde indica ganancia local, el rojo pérdida y el gris un ritmo similar. Elige otra vuelta para compararla con la referencia. Ambas necesitan posición en pista. |
| **Velocidad** | El azul oscuro indica menos velocidad y los tonos claros más velocidad. Comprueba los km/h en la escala. |
| **Acelerador / freno** | Verde al acelerar, rojo al frenar y gris con los pedales sueltos. La intensidad indica cuánto se pisa. Si coinciden, se representa el pedal más pisado en el tramo. |
| **Estado de los neumáticos** | Cada tramo toma el peor estado de las cuatro ruedas. El verde indica margen de agarre, el amarillo cercanía al límite, el naranja que se ha superado y el rojo que se ha sobrepasado ampliamente. En el [panel de agarre](#105-leer-el-agarre-de-cada-rueda) el color depende del nivel de cada neumático, por lo que puede diferir en el mismo tramo. |

En los modos por dato, la vuelta destacada se dibuja en color y las
demás con líneas grises finas. La diferencia de tiempo se suaviza sobre
unos 40 m y se expresa en segundos por 100 m. Si se mantiene en
`+0,30 s/100 m` durante 50 m, en ese tramo pierdes unos 0,15 s. Puedes
ver verde mientras sigues por detrás en el delta acumulado.

#### 13.1.2. Capas y calibración

**Capas** recuerda qué elementos quieres añadir. Las opciones sin datos
aparecen atenuadas. Los archivos opcionales se buscan en la carpeta de
datos de la aplicación (sección 16).

- **Imagen aérea** muestra por defecto la imagen calibrada bajo las
  vueltas al 35 % de opacidad. Studio incluye una de cada entorno de LFS.
  Ajusta su intensidad con **Opacidad**. Si está desplazada, abre
  **Calibrar mapa…**. Puedes moverla en metros, cambiar la escala y activar
  **Voltear la imagen verticalmente**. La vista previa se actualiza al
  editar. Al guardar se aplica la calibración a ese entorno. Las
  coordenadas de las vueltas se conservan.
- **Bordes de la pista** muestra ambos lados de la calzada y los
  ramales de boxes disponibles. Análisis, Observador y el overlay
  comparten la geometría de 95 trazados. La anchura puede variar a lo largo de la vuelta
  y el trazado de referencia puede quedar más cerca de un lado que
  del otro. Los bordes son orientativos.
  No indican con exactitud los pianos ni los límites de colisión.
  En Análisis, un archivo local del trazado tiene prioridad sobre los
  bordes incluidos. Para Blackwood GP, por ejemplo, coloca una copia
  de `BL1.pth` en la subcarpeta `smx` de la carpeta de datos.
- **Números de las curvas** cuenta los giros desde la meta. Los números
  aparecen por el exterior de las curvas y también en **Altimetría**.
  Los cambios leves de dirección pueden quedar sin número.
- **Meta y sectores** muestra la meta y el sentido de marcha en blanco
  y todos los parciales disponibles en gris claro.
  Cuando faltan parciales en la captura, el mapa puede usar los puntos
  del trazado compatible sin modificar los tiempos de la vuelta. Los
  mapas en directo usan los parciales de la sesión que transmite InSim.
- **Trazada teórica** está desactivada al principio. Se calcula con las
  tablas incluidas para el trazado. Sirve de orientación y no predice la
  vuelta más rápida para tu coche. Activarla no altera la comparación
  de tiempos entre las vueltas reales.

#### 13.1.3. Reproducir la comparación

La barra inferior reproduce la vuelta de referencia. Los puntos de
las demás avanzan según el tiempo de cada grabación. Si todas tienen
una posición común, se sincronizan en el primer punto compartido.
En caso contrario, parten del inicio de cada archivo.

- Reproduce, pausa o arrastra el deslizador para estudiar un punto.
  El cursor de las gráficas sigue a la referencia según el eje activo.
- Los controles de velocidad permiten pasar de 0,25× a 8×. Activa
  **Bucle** para volver al inicio cuando termine la vuelta.
- Saltar al inicio o al final deja la reproducción en pausa. Parar
  oculta el cursor. Al cambiar la selección se reinicia la reproducción.

### 13.2. Altimetría

**Altimetría** muestra la altura en metros frente a la posición en
pista. Dibuja un único perfil del circuito. Cuando falta la geometría,
utiliza una vuelta con datos de altura y posición si la hay. Un punto
indica dónde está el cursor de las gráficas.

- Los números superiores identifican las curvas del mapa. Las líneas
  a trazos señalan la meta y las de puntos los parciales.
- Los triángulos naranjas marcan cambios de rasante donde el perfil
  indica que se ven menos de 60 m de pista. Es una estimación a partir
  de la geometría del circuito.
- Usa la rueda del ratón para ampliar y arrastra para desplazar la
  vista. Un doble clic recupera el perfil completo.

Para añadir el terreno, coloca la malla `.smx` del entorno en la
subcarpeta `smx` de tus datos (sección 16). Con geometría y malla
compatibles, la banda gris muestra las alturas del terreno a menos de
25 m de la pista. La franja de color distingue asfalto, piano, escapatoria
y hierba. El eje derecho muestra el peralte en grados. Puedes consultar
el perfil de altura sin la malla.

[Volver al índice](#índice)

## 14. Menús e importación de repeticiones

### 14.1. Archivo

- **Abrir espacio de trabajo…** (<kbd>Ctrl</kbd>+<kbd>O</kbd>) cambia
  la carpeta de lectura y grabación.
- **Carpetas de vueltas…** muestra las
  [carpetas donde se guardan las vueltas](#44-ordenar-las-vueltas-en-carpetas).
- **Actualizar capturas** (<kbd>F5</kbd>) vuelve a buscar archivos.
- **Vaciar caché de vueltas** elimina los cálculos guardados en caché
  e indica el espacio liberado. Conserva los CSV originales. La primera
  lectura de cada vuelta puede tardar más mientras se recalculan los canales.
- **Importar RAF…** convierte una vuelta de una repetición.
- **Salir** (<kbd>Ctrl</kbd>+<kbd>Q</kbd>) cierra Studio.

Para importar una vuelta desde una repetición de LFS, sigue estos pasos.

1. Reproduce la repetición. Durante la vuelta anterior a la que te
   interesa, pulsa <kbd>Esc</kbd> en LFS y elige «Output lap data».
   Deja que se complete la vuelta siguiente, de meta a meta.
2. Copia el archivo RAF generado en `data\raf` a una carpeta fuera de
   LFS. Conserva el original.
3. En **Archivo → Importar RAF…**, elige la copia. Puedes detener el proceso
   con **Cancelar**. Studio guarda la vuelta en la carpeta de su circuito y
   su coche y la marca como **Importada**.

En una vuelta RAF faltan señales como el combustible, las temperaturas,
los testigos del cuadro, el par en el volante y el deslizamiento de las
ruedas. Si una gráfica depende de ellas, interpreta la ausencia de
datos como una limitación del archivo. Un hueco no equivale a cero.

### 14.2. Ver

**Pantalla completa** (<kbd>F11</kbd>) hace que Studio ocupe toda la
pantalla, y la misma tecla devuelve la ventana. **Elegir vueltas** abre la
lista de vueltas, como el botón de la barra superior. Usa las entradas de
cada panel para mostrarlo u ocultarlo. **Restablecer disposición** recupera
la distribución inicial. **Idioma** cambia el idioma al reiniciar. **Botón
del ingeniero** muestra u oculta la entrada a [tu propio
asistente](#20-tu-propio-asistente).

### 14.3. Personalización

En **Personalización → Skin** puedes elegir entre trece diseños.
El predeterminado es **LFS Race Engineer**. También puedes elegir
**Aurora**, **Años 90**, **Monoplaza**, **Rally**, **Esmeralda**, **Neón**,
**Grafito**, **Carbono**, **Plano técnico**, **Voltaje**, **CESAV** o
**LFS**, que lleva el negro, el azul y el dorado del logotipo del juego y
las letras del overlay. Con cualquier diseño puedes alternar entre
**Oscuro** y **Claro**. Studio aplica los cambios al momento y recuerda tu
elección.

El Observador adopta la skin y el modo claro u oscuro de Studio sin
recargar la página, y enseña en su cabecera la imagen de la barra de menús.
Los mapas y el vídeo se muestran sin filtros.

Con **Skin a medida** eliges tus propios colores y tipografías. En
**Personalización → Skin**, pulsa **Editar skin a medida…**, elige en
**Basada en** el diseño del que partes y cambia el fondo, los paneles, la
barra de menús, el acento y los tres colores de letra, además de las
tipografías de títulos, texto y cifras. Studio enseña cada cambio al momento
y te avisa si un texto queda con poco contraste. Los colores con
significado, como los de tiempos más rápidos o más lentos y los avisos,
conservan su tono y solo ajustan su claridad.
**Empezar de nuevo desde este diseño** recupera los colores y tipografías
del diseño elegido. Con **Guardar archivo de skin…** y
**Abrir archivo de skin…** puedes compartir una skin. El archivo solo
contiene colores y nombres de tipografías. Las trece skins de serie siguen
disponibles. Al elegir una, o al cambiar entre **Oscuro** y **Claro**, tu
skin a medida queda guardada para más adelante. El Observador también adopta
tu skin a medida.

En **Imagen personalizada** pulsa **Elegir imagen…** para poner tu propia
imagen en la barra de menús. Usa un archivo PNG, JPG o WebP de hasta 8 MB
y 25 megapíxeles. Studio guarda una copia reducida en tu perfil local.
Al cambiar de skin se conserva la imagen. Selecciona **Sin imagen** para
ocultarla o **Live for Speed** para recuperar el logotipo original. La
cabecera de la página del Observador enseña la misma imagen. La ve
cualquiera que pueda abrir la página, también los invitados por Internet.

En Windows, Studio reproduce un sonido breve al iniciarse. Para silenciarlo,
desmarca **Personalización → Sonido de inicio**.

### 14.4. Configurar LFS…

Pulsa **Configurar LFS…**, junto a **Personalización**, para comprobar
la conexión de InSim y copiar el comando del chat. Elige **Piloto / Ingeniero**
para configurar `cfg.txt` o **Espectador** si solo necesitas el cronometraje.
Consulta [Conexión con LFS](#2-conexión-con-lfs).

**Ajustes de captura…** abre los [ajustes de grabación y reenvío](#9-grabar-una-sesión).

### 14.5. Ayuda

- **Guía de canales…** (<kbd>F1</kbd>) describe las señales, sus
  unidades y su interpretación.
- **Manual de usuario…** (<kbd>Mayús</kbd>+<kbd>F1</kbd>) abre este manual.
- **Preguntar a tu ingeniero…** abre la tarjeta de [tu propio
  asistente](#20-tu-propio-asistente).
- **Acerca de** muestra la versión y los datos de compilación disponibles, y
  las direcciones de Bitcoin y Ethereum para apoyar el proyecto.

[Volver al índice](#índice)

## 15. Datos del coche

Algunos canales (transferencia de carga, uso de fricción, equilibrio)
necesitan datos del coche como la masa con piloto, batalla, anchos
de vía, altura del centro de gravedad, reparto de pesos, ruedas motrices
y agarre de los neumáticos. Las gráficas de lo que envía LFS, la
comparación de vueltas y los sectores no dependen de ellos.

Los datos salen de cuatro sitios, en este orden. Cada uno sustituye solo
los valores que tiene. El resto sigue viniendo del anterior.

1. La tabla interna de la aplicación, con los 20 coches de LFS. La masa
   es la publicada en lfs.net más un piloto de 70 kg. La geometría y el
   agarre son estimaciones.
2. Una copia de `CAR_info.bin`. Pulsa <kbd>O</kbd> en el garaje de LFS
   para exportar los datos del coche. Copia el archivo desde la carpeta
   `data` del juego a `%LOCALAPPDATA%\LFS Race Engineer\car_info`.
   Crea la carpeta de destino si hace falta y conserva el nombre original.
3. Tu propio archivo, `cars.json`, en la carpeta de datos (sección 16),
   donde escribes los valores que quieras imponer para un coche.
4. Una calibración, que mide la masa y el reparto de pesos con el coche
   parado en pista. Se ejecuta desde la línea de comandos
   (`lfs-telemetry calibrate`) y está descrita en el README del proyecto.
   Ese comando viene con la instalación desde el código fuente, no con el
   instalador de Windows.

Un coche que ninguna de las fuentes conoce (un mod, por ejemplo) recibe
los valores de un monoplaza genérico hasta que lo añadas a `cars.json`,
copies el archivo exportado en `car_info` o lo calibres.

Al comparar vueltas de un coche desconocido, empieza por las señales
medidas, como la velocidad y el freno. Interpreta la transferencia de
carga y el uso de fricción como estimaciones hasta comprobar los datos
del coche.

[Volver al índice](#índice)

## 16. Archivos y copias de seguridad

Las capturas se guardan en el espacio de trabajo, en
[carpetas por circuito, coche y tanda](#44-ordenar-las-vueltas-en-carpetas).
El predeterminado es `Documentos\LFS Race Engineer`. Los PNG y los CSV que
exportas desde las gráficas se guardan donde hayas elegido al exportar.
Conserva los CSV de captura si quieres volver a analizar o compartir una
vuelta completa.

Para localizar tus ajustes en Windows, pega `%LOCALAPPDATA%\LFS Race Engineer`
en la barra de direcciones del Explorador de archivos.

| Qué | Dónde, dentro de esa carpeta |
| --- | --- |
| ajustes de ventana, idioma, personalización, captura y overlay | `settings.ini` |
| miniatura de la imagen personalizada de la barra de menús, si la has elegido | `studio-header.png` |
| último cambio de OutSim y OutGauge por instalación, para deshacerlo | `telemetry-*.json` |
| las cinco últimas versiones de cada perfil de Crew Chief que Studio ha cambiado | `crew-chief` |
| las vistas de telemetría que has guardado | `workbooks` |
| tus datos de coches y calibraciones | `cars.json` |
| copias de los datos de coches exportados por LFS | `car_info` |
| archivos de pista y mallas de terreno opcionales | `smx` |
| carpeta antigua que el mapa ya no usa | `knw` |
| la colocación que diste a la imagen de un circuito | `track_overlays.json` |
| la caché de vueltas (se puede borrar sin riesgo) | `cache` |
| lo que Studio comparte con [tu asistente](#203-qué-conviene-tener-en-cuenta), incluidas las últimas sesiones | `assistant` |
| el registro | `logs\studio.log` |
| diagnóstico de cierres inesperados, si está disponible | `logs\studio-crash.log` |
| el registro de la conexión de tu asistente | `logs\assistant.log` |
| imágenes de circuito y tablas de trazadas propias, opcionales | `tracks` y `racing_lines` |

Para trasladar tu trabajo, detén la captura, cierra Studio y copia
tanto el espacio de trabajo como la carpeta de datos. Incluye cualquier
exportación que hayas guardado aparte. Si cambias la ruta de las
capturas, abre la nueva carpeta y vuelve a elegir las referencias que
apuntaban a la ruta anterior.

Para informar de un problema, indica la versión de **Acerca de**, la
hora aproximada y los pasos que lo provocaron. Comparte solo el fragmento
relevante del registro. Revisa antes si contiene nombres, rutas
personales o direcciones de red.

[Volver al índice](#índice)

## 17. Tres formas de trabajar

### 17.1. Comparar dos vueltas en una curva

1. Filtra **Capturas** por coche y circuito. Pulsa una vuelta lanzada
   limpia y marca la que quieras comparar. Comprueba cuál lleva **(ref)**.
2. En **Resumen**, elige una curva donde cambie la diferencia y
   localízala en [el mapa](#13-mapa-y-altimetría). Compara el punto de frenada, la
   velocidad cerca del vértice y la vuelta al acelerador a fondo.
3. Fíjate en cómo cambia la diferencia al pasar por la curva. Si entras
   0,30 s por detrás y sales 0,10 s por detrás, has ganado 0,20 s en
   ese tramo. Revisa la recta siguiente para ver el efecto de la
   velocidad de salida.
4. Abre **Frenos**, **Motor** o **Balance** en esa curva. Contrasta
   otra vuelta limpia para ver si el patrón se repite. Exporta un PNG
   para ilustrarlo o un CSV con los valores que muestra la gráfica.

### 17.2. Revisar una tanda larga

1. Selecciona los archivos individuales de una misma tanda. Deja fuera
   el archivo de sesión e identifica las vueltas afectadas por paradas,
   tráfico o interrupciones.
2. Sigue en **Tanda** cómo evolucionan el tiempo, el combustible y los
   neumáticos. Compara vueltas con cargas de combustible parecidas
   cuando sea posible. Abre **Sectores** para localizar dónde cambia la
   regularidad.
3. Revisa **Neumáticos**, **Suspensión** y **Amortiguadores** para
   identificar diferencias entre ruedas. Si quieres comparar dos
   vueltas concretas en **Amortiguadores**, márcalas primero.
4. Si necesitas una señal que no aparece en las páginas de análisis,
   abre **Canales de telemetría**, elige **Vista en blanco**, selecciona
   la gráfica y marca los canales. Guarda la vista para la próxima tanda.

### 17.3. Conducir con los indicadores en directo

1. En **Overlay**, previsualiza una capa, marca su casilla, colócala y
   bloquéala. Activa la página de **Observador** solo si vas a usarla.
2. Para ver datos sin grabar CSV, marca **Solo overlay (sin grabar
   CSV)** antes de pulsar **● CAPTURAR**. Conduce y comprueba que la
   marcha y la velocidad responden. Para grabar, desmarca esa opción.
3. Al terminar, pulsa **■ DETENER**. Si compartiste la página, deja
   de compartirla en **Observador**. Revisa el modo de grabación antes
   de la siguiente tanda.

[Volver al índice](#índice)

## 18. Solución de problemas

| Qué ves | Por qué | Qué hacer |
| --- | --- | --- |
| La luz se queda en ámbar | Studio espera la conexión o intenta recuperarla. | Lee el mensaje junto a la luz. Si pide activar InSim, pulsa <kbd>T</kbd> en LFS y escribe el comando indicado (`/insim 29999` por defecto). Comprueba que el puerto coincida con **Puerto de InSim** en **Ajustes de captura…**. |
| La luz se queda en gris con LFS abierto | Studio no ha detectado LFS | En LFS pulsa <kbd>T</kbd> e introduce el comando que muestra **Configurar LFS…**. |
| La luz está roja pero no se graba nada | El coche aún no se ha movido, lo ves desde una vista exterior o LFS no envía OutSim y OutGauge | Arranca desde la vista del piloto. Si sigue sin grabar, lee el **Registro de captura** y comprueba las entradas de `cfg.txt` con LFS cerrado (sección 2.1). |
| La captura termina enseguida con un error sobre un puerto | Otra captura, u otro programa, está usando el puerto | Cierra el otro programa, o cambia el puerto en **Ajustes de captura…** y en LFS. |
| Una vuelta no tiene canales de rueda y no se puede dibujar por distancia | LFS está enviando su paquete básico de OutSim | Cierra LFS, comprueba que `cfg.txt` contiene `OutSim Opts 1ff` y graba otra vuelta. |
| Se han perdido los cambios de `cfg.txt` | LFS reescribió el archivo al salir | Cierra LFS antes de editar el archivo y repite la sección 2.1. |
| Quieres recuperar los ajustes anteriores de OutSim y OutGauge | Necesitas revertir un cambio | Cierra LFS. Si usaste la configuración automática, elige la misma carpeta y confirma **Deshacer**. Si editaste el archivo a mano, restaura tu copia de seguridad. |
| **● CAPTURAR** falla enseguida | El espacio de trabajo es una carpeta en la que no puedes escribir | Elige otra con **Archivo → Abrir espacio de trabajo…**. |
| Las ventanas del overlay no se ven sobre LFS | LFS se ejecuta a pantalla completa exclusiva | Consulta la [sección 10.4](#104-lfs-a-pantalla-completa). |
| El overlay muestra **SIN DATOS** | La captura está detenida o han dejado de llegar muestras | Comprueba la [luz de conexión](#92-luz-de-conexión) y el registro. Si la captura está detenida, pulsa **● CAPTURAR**. |
| El mapa o el tráfico indican **Sin referencia del trazado** | La aplicación no reconoce esa configuración del circuito | Comprueba el código del circuito. El [mapa en directo](#108-mapa-en-directo-y-colores) y el tráfico necesitan una referencia para ese trazado. |
| Aparece **Sin posición en pista** | Hay una referencia del circuito, pero faltan posiciones válidas | Comprueba InSim y que el piloto esté en pista. **Datos parciales** en el tráfico indica que faltan posiciones o que alguna es aproximada. |
| El mapa de análisis no tiene imagen o no tiene trazada teórica | La capa está apagada o al circuito le faltan los datos: una configuración abierta, como BL1X, no tiene trazada teórica | Abre **Capas** y márcala. Las vueltas se dibujan igualmente. |
| La altimetría dice que el terreno está desactivado | Falta la malla o no se puede leer | Comprueba el archivo `.smx` en tu carpeta de datos (sección 13.2). El perfil de altura sigue disponible. |
| La transferencia de carga o el uso de fricción no cuadran en un mod | La aplicación no conoce el coche | Consulta la sección 15. |
| Studio se cierra al abrirlo tras una actualización | La distribución de paneles guardada puede ser incompatible | Comprueba la versión y los [registros](#16-archivos-y-copias-de-seguridad). Conserva `settings.ini` y tus grabaciones. |
| Aparece un aviso de red al arrancar | El Observador puede reactivar una página que dejaste compartida | Comprueba el modo de [Observador](#12-la-pestaña-observador). Para consultar vueltas guardadas puedes dejar de compartir la página. |
| La carpeta parece vacía | El filtro oculta archivos, la lectura sigue en curso o has abierto otra carpeta | Borra el filtro, comprueba la ruta en **Capturas** y pulsa <kbd>F5</kbd>. Elige una carpeta con archivos de captura, no una exportación de gráfica. |
| La comparación usa otra vuelta | Hay una referencia fija para ese coche y circuito | Busca la estrella en la lista y revisa la [referencia](#4-seleccionar-vueltas-y-fijar-una-referencia). |
| El recuento de vueltas difiere entre páginas | La referencia puede estar fuera de la selección y algunas vueltas no cuentan para los mejores tiempos | Comprueba las casillas, el tipo de archivo y el progreso de carga. |
| Hay datos en directo pero faltan CSV | Se activó el modo de solo overlay | Detén la captura, desmarca **Solo overlay (sin grabar CSV)** y vuelve a iniciarla. Las vueltas anteriores no quedaron grabadas. |
| Las luces de **Banderas** no se encienden | No hay ninguna bandera en ese momento o se ha perdido la conexión InSim | Selecciona la capa para ver las dos encendidas en la vista previa y comprueba la [luz de conexión](#92-luz-de-conexión). |
| La página del Observador abre pero no actualiza | La página está disponible y faltan datos recientes | Comprueba la conexión InSim. Si hay una captura en marcha, revisa también la entrada de muestras. Para otra pantalla revisa la dirección y el puerto mostrados. |
| Faltan diferencias por sector | Falta un tiempo de sector o las vueltas no coinciden | Comprueba la [referencia de la sesión](#124-comparar-sectores-en-directo). En carrera, espera a que ambos coches crucen el mismo parcial en la misma vuelta. |
| Han desaparecido la media de ritmo y la tendencia de agarre | Una parada, un relevo o un corte de datos interrumpió la serie | Comprueba la [telemetría del piloto](#123-panel-del-piloto-observado). La media necesita tres vueltas cronometradas seguidas y la tendencia, cuatro vueltas enteras seguidas. Tras un relevo, las líneas de los neumáticos empiezan de nuevo. |
| Veo los tiempos pero no el vídeo | El vídeo tiene su propia conexión | En la red local, introduce el [código de vídeo](#compartir-vídeo-en-directo) de Studio en el reproductor. Con una [invitación por Internet](#compartir-por-internet) que incluya vídeo, pulsa **Ver en directo**. Mantén abierta y visible la ventana de LFS. |
| El sistema rechaza el código | Ha caducado o corresponde al otro tipo de conexión | El código de vídeo local se introduce en el reproductor. Por Internet, el anfitrión introduce en Studio el código del invitado. Si la cuenta atrás ha terminado, pide otro código. |
| El mapa sigue a un piloto distinto al del vídeo | El mapa y la cámara de LFS son independientes | Usa **Seguir en el mapa** para cambiar solo tu mapa. Elegir otro piloto en **Realización** afecta a todos los que ven el vídeo. |
| No aparece **Próxima parada** | Falta el permiso o el coche no admite órdenes en ese momento | Comprueba en Studio los [permisos de boxes y el piloto activo](#próxima-parada-f12). Durante un relevo, espera a que el piloto local vuelva a pista con el mismo coche. |
| **Pista** enseña un muro, una valla o un árbol | Studio coloca esas cámaras a partir del trazado y no puede saber qué hay junto a la pista | Mientras esa cámara está en el aire, pulsa **Quitar esta cámara**. Sus vecinas cubren su tramo, y **Recuperar todas** la devuelve. |
| **Pista** aparece atenuado | El circuito no tiene tabla de trazado: es una configuración abierta o una vuelta muy corta | Usa **Frontal**, **Lateral** o **Rasante**, que no necesitan trazado. |
| No hay botón **Rótulos** en **Monitor** | Los rótulos van sobre el vídeo, y la página del ingeniero no los lleva | Inicia el vídeo en modo espectador; el botón aparece con la imagen. |
| Tu asistente no ve tus vueltas | No ha vuelto a leer sus ajustes o no tiene permiso | Ciérralo del todo, ábrelo otra vez y empieza una conversación nueva. La [tarjeta del ingeniero](#201-cómo-conectarlo) dice qué falta. |

[Volver al índice](#índice)

## 19. Cómo interpretar los resultados

- El delta mide el tiempo ganado o perdido frente a una vuelta concreta.
  El estado de las gomas, el combustible, el tráfico y la trazada pueden
  alterar el resultado. Contrasta varias vueltas limpias antes de concluir.
- La mejor vuelta teórica suma los mejores sectores válidos. Pueden
  proceder de vueltas distintas. Utiliza el total para localizar margen
  de mejora y comprueba si puedes enlazar la salida de un sector con
  la entrada del siguiente.
- Las pruebas automáticas de conexión y RV simulan LFS y SteamVR.
  El resultado en tu equipo también depende del visor, el controlador y
  el modo de pantalla. Consulta la [sección de RV](#11-duplicar-el-overlay-en-rv).
- La lectura del archivo de datos del coche que exporta LFS no se ha
  comprobado con un archivo generado por un LFS real.
- La trazada teórica discontinua toma las curvas más suaves que caben en la
  pista con el coche entero dentro. Compárala con las líneas continuas de tus
  vueltas. La mejor trazada también depende del coche, las gomas, el tráfico y
  la curva siguiente.
- Las imágenes de los circuitos son las que los desarrolladores de LFS
  publican en su foro. Les pertenecen y quedan fuera de la licencia de esta
  aplicación.

[Volver al índice](#índice)

## 20. Tu propio asistente

Si usas en este PC un asistente como ChatGPT o Claude, puede leer tus vueltas
y tus carreras y repasarlas contigo como haría un ingeniero de pista. Le
preguntas en su propia ventana, escribiendo o de viva voz, y allí te contesta
con tus cifras. Solo lee cuando le preguntas algo.

### 20.1. Cómo conectarlo

1. Pulsa el botón redondo del ingeniero, abajo a la derecha de la ventana, o
   elige **Ayuda → Preguntar a tu ingeniero…**.
2. La tarjeta muestra los asistentes de este PC. Pulsa **Conectar** junto al
   tuyo. Studio se añade a los ajustes de ese asistente, deja al lado una
   copia de los anteriores y no cambia nada más.
3. Haz el paso que la tarjeta todavía te pida. Casi todos los asistentes leen
   sus ajustes solo al abrirse: cierra el tuyo del todo, también con clic
   derecho en su icono junto al reloj, y ábrelo otra vez.

Studio conecta ChatGPT, Claude, Claude Code, Antigravity, GitHub Copilot,
Grok Build, LM Studio Bionic y LM Studio. Los dos últimos contestan con
modelos que funcionan en tu PC.

Para cualquier otro que admita servidores MCP locales, pulsa **Ver cómo**
junto a **Otro asistente** y copia de ahí los ajustes. Algunos admiten
también el [plugin](https://github.com/fermga/LFS-Race-Engineer/tree/main/plugin),
que hace lo mismo. Un asistente que llega de una de estas dos formas tiene
que pedirte permiso. El botón se enciende en ámbar y la tarjeta dice quién lo
pide: pulsa **Permitir** o **Ahora no**.

Un asistente que abres en el navegador no puede leer lo que hay en tu PC.
Tampoco pueden las aplicaciones de Windows que no admiten servidores locales,
como las de Gemini y Microsoft Copilot.

### 20.2. Cómo preguntarle

La tarjeta dice qué puede leer el asistente en ese momento: la vuelta y la
curva que hay en pantalla, la sesión en curso o todo lo que has grabado. Te
ofrece tres preguntas habituales para ese momento, y también puedes escribir
la tuya y pulsar **Preguntar**. El asistente se abre con la pregunta escrita
y la envías tú. Si no se puede abrir así, la pregunta se copia para que la
pegues.

La tarjeta es solo un atajo. Puedes ir al asistente y preguntarle
directamente, también con Studio cerrado. Mientras pilotas, usa la voz de su
aplicación si la tiene.

| Pregúntale por | Qué lee |
| --- | --- |
| Una vuelta | Dónde gana y pierde tiempo frente a otra, cada curva, los neumáticos, los frenos, los amortiguadores, el equilibrio y cualquier canal |
| Una tanda | El ritmo y su regularidad, el combustible, los neumáticos y las curvas en las que pierdes tiempo una y otra vez |
| Todo lo que has rodado | Todo lo que hay en la carpeta de tus vueltas, abierto o no: circuitos, coches, mejores vueltas y tu progreso |
| La sesión en curso | Clasificación, diferencias, combustible, neumáticos, paradas y lo que le ha pasado a cada piloto, con Studio abierto y conectado a LFS |
| Sesiones anteriores | La clasificación de las últimas, sus vueltas y lo que pasó en ellas |
| Studio | Cómo se hace algo, según este manual. Pídele que te enseñe una vuelta o una curva y la abre en Studio |

Las primeras veces que lee algo, el asistente puede pedirte permiso. Si vas a
hablar con él mientras pilotas, elige allí que no te vuelva a preguntar.

### 20.3. Qué conviene tener en cuenta

- Lee, y lo único que puede cambiar es lo que Studio tiene en pantalla. No
  puede tocar un reglaje, una vuelta ni un ajuste, ni pedir una parada, ni
  pilotar.
- Lo que lee llega a la empresa de ese asistente, como el resto de tu
  conversación con él. En una sesión con más pilotos eso incluye sus nombres.
  Con un modelo que funciona en tu PC, se queda ahí.
- Mientras hay un asistente conectado, Studio guarda en este PC lo que ocurre
  en las sesiones que capturas, con los nombres de sus pilotos, para que
  puedas preguntar por ellas después. Conserva las nueve últimas y
  **Desconectar** las borra.
- Puede equivocarse. Pídele las cifras en las que se basa y compruébalas en
  las gráficas antes de cambiar tu pilotaje o tu reglaje.
- **Desconectar** le quita el permiso en el acto y borra Studio de sus
  ajustes. **Cambiar de asistente** pasa a otro.
- Al actualizar LFS Race Engineer, el instalador corta la conexión para
  sustituir los archivos. Abre después el asistente otra vez.
- Si no quieres el botón en pantalla, desmarca **Ver → Botón del ingeniero**.
  **Ayuda → Preguntar a tu ingeniero…** sigue abriendo la tarjeta.

[Volver al índice](#índice)
