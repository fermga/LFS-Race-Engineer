# LFS Race Engineer · Manual de uso

Studio permite analizar vueltas guardadas, grabar una tanda y seguir
a un piloto en directo. Puedes dejar el manual abierto junto a la
ventana principal. Pulsa <kbd>Mayús</kbd>+<kbd>F1</kbd> para abrirlo
y <kbd>F1</kbd> para consultar la guía de canales. Los nombres en
negrita coinciden con los controles de la aplicación.

## Índice

| Tarea | Secciones |
| --- | --- |
| Inicio | [1. Instalación](#1-instalación-y-actualizaciones) · [2. Conectar LFS](#2-conexión-con-lfs) · [3. Ventana y atajos](#3-la-ventana-de-studio) · [4. Elegir vueltas](#4-seleccionar-vueltas-y-fijar-una-referencia) |
| Comparación | [5. Análisis y canales](#5-análisis-y-canales-de-telemetría) · [6. Amortiguadores](#6-amortiguadores) · [7. Sectores](#7-sectores) · [8. Tanda](#8-tanda) |
| En directo | [9. Grabar](#9-grabar-una-sesión) · [10. Overlay](#10-la-pestaña-overlay) · [11. RV](#11-duplicar-el-overlay-en-rv) · [12. Observador](#12-la-pestaña-observador) |
| En pista | [Tráfico y radar](#107-distinguir-rivales-y-tráfico) · [Mapa en directo y colores](#108-mapa-en-directo-y-colores) · [Panel del piloto](#123-panel-del-piloto-observado) · [Comparar sectores](#124-comparar-sectores-en-directo) |
| Consulta | [13. Mapa y altimetría](#13-mapa-y-altimetría) · [14. Menús y RAF](#14-menús-e-importación-de-repeticiones) · [15. Datos del coche](#15-datos-del-coche) · [16. Archivos y copias](#16-archivos-y-copias-de-seguridad) |
| Ayuda | [17. Ejemplos](#17-tres-formas-de-trabajar) · [18. Solucionar problemas](#18-solución-de-problemas) · [19. Límites](#19-cómo-interpretar-los-resultados) |

## 1. Instalación y actualizaciones

El instalador incluye la aplicación y sus dependencias. Necesitas
Windows 10 de 64 bits (versión 1809) o posterior y LFS 0.8B o posterior.
Puedes analizar vueltas guardadas con LFS cerrado.

1. Para usar una versión publicada, descarga `lfs-race-engineer-setup-x.y.z.exe`
   y su archivo `.sha256` de la [página de versiones](https://github.com/fermga/LFS-Race-Engineer/releases).
   Una compilación local puede incluir el identificador corto del commit
   en el nombre. Si dos compilaciones tienen la misma versión, consulta
   **Ayuda → Acerca de** para distinguirlas.
2. El instalador carece de firma digital. Comprueba su procedencia antes
   de abrirlo. En PowerShell, ejecuta `Get-FileHash .\archivo.exe -Algorithm SHA256`
   con el nombre real del archivo. Compara el resultado con la huella
   de esa compilación. Si difieren, detente y consigue otra copia.
3. Elige si quieres instalarlo para tu usuario o para todos los usuarios
   del equipo. La segunda opción requiere permisos de administrador.
   Puedes crear un acceso directo en el Escritorio y añadir Studio
   a las aplicaciones disponibles para abrir archivos CSV.
4. Abre *LFS Race Engineer* desde Inicio o el acceso directo. Si ya
   tienes vueltas, ve a [Seleccionar vueltas](#4-seleccionar-vueltas-y-fijar-una-referencia). Para grabar o ver
   datos en directo, sigue los pasos de [Conexión con LFS](#2-conexión-con-lfs).

Antes de actualizar, detén la grabación y cierra Studio. Ejecuta el
instalador nuevo en la misma ubicación. Si usabas la distribución antigua
con paneles apilados, el mapa y la altimetría aparecerán a la derecha.
Se mantienen el tamaño y la posición de la ventana principal y la
visibilidad del registro de captura.

Si el instalador avisa de que la carpeta contiene otros archivos, elige
una carpeta vacía o la instalación anterior de LFS Race Engineer.
Al desinstalar se conservan las grabaciones, el perfil, las vistas
guardadas y las calibraciones de coches.
Consulta [Archivos y copias de seguridad](#16-archivos-y-copias-de-seguridad).

[Volver al índice](#índice)

## 2. Conexión con LFS

Studio recibe la telemetría por red. No lee ni escribe archivos en la
carpeta del juego. Configura OutSim y OutGauge una vez y activa InSim
cada vez que abras LFS.

### 2.1. OutSim y OutGauge

1. Cierra LFS. Al salir, el juego reescribe `cfg.txt`. Antes de editarlo,
   guarda una copia de seguridad. Si nunca has abierto LFS, ábrelo y
   ciérralo una vez para que cree el archivo.
2. En Studio, abre **Herramientas → Configurar LFS…** y pulsa **Copiar
   líneas para cfg.txt**. Las líneas usan los puertos de **Herramientas →
   Ajustes de captura…**. Usa puertos UDP distintos para OutSim y OutGauge.
3. Abre el `cfg.txt` original de la carpeta de LFS con un editor de texto.
   Sustituye las entradas de OutSim y OutGauge por las líneas que has
   copiado. Deja una sola línea por ajuste y conserva el resto del archivo.
4. Guarda el archivo. La línea `OutSim Opts 1ff` activa los canales de
   rueda, los mandos del piloto y la distancia recorrida en la vuelta.

### 2.2. InSim, dentro de LFS

Cada vez que abras LFS, ve a **Herramientas → Configurar LFS…** y pulsa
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
| OutGauge | 30001 (UDP) | Revoluciones, marcha, combustible, testigos |
| InSim | 29999 (TCP) | Vueltas, parciales, posiciones, banderas, paradas en boxes, los demás coches |

Por defecto LFS envía los datos a `127.0.0.1` en este equipo. Si cambias
un puerto en **Herramientas → Ajustes de captura…**, vuelve a abrir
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
| **Análisis** | Revisa los tiempos en **Resumen**, **Sectores** y **Tanda**. Compara los mandos del piloto con la respuesta del coche en **Frenos**, **Motor** y **Balance**. Estudia el chasis en **Neumáticos**, **Suspensión** y **Amortiguadores**. Al volver se recupera el último tema consultado. |
| **Overlay** | Elige los indicadores que verás sobre el juego y configura cada capa. |
| **Observador** | Sigue a un piloto y comparte la sesión en directo desde un navegador. |
| **Canales de telemetría** | Elige señales individuales y organiza tus propias gráficas. El panel **Canales** de la izquierda actúa sobre la gráfica activa. |

**Mapa del circuito** y **Altimetría** comparten el panel derecho.
Cambia entre ellos en la parte inferior del panel. Arrastra la cabecera
de un panel para acoplarlo a otro lado o dejarlo flotante. En **Ver**
puedes recuperar paneles cerrados y mostrar el **Registro de captura**.
**Ver → Restablecer disposición** devuelve los paneles a su sitio.

En la barra de estado verás la carpeta activa, el progreso de carga
y la posición del cursor en metros o segundos. Pulsa el icono de
información junto a una medida para interpretar el dato. Las definiciones
de las señales están en **Ayuda → Guía de canales…**.

### Qué recuerda la aplicación

Studio recuerda el espacio de trabajo, los archivos seleccionados que
siguen en esa carpeta, las referencias por coche y circuito, las vistas
personalizadas, los ajustes de captura y la posición de las capas del
overlay. Al cerrar Studio normalmente se guarda la disposición de la
ventana. Una actualización del diseño puede devolver los paneles a su
lado predeterminado.

### Idioma

Elige **Ver → Idioma → English** o **Castellano**. Puedes reiniciar
la aplicación en ese momento o esperar al siguiente arranque. Tanto la
interfaz como el manual se muestran en el idioma activo.

### Atajos de teclado

| Tecla | Acción |
| --- | --- |
| <kbd>Ctrl</kbd>+<kbd>O</kbd> | **Archivo → Abrir espacio de trabajo…** |
| <kbd>Ctrl</kbd>+<kbd>L</kbd> | Abrir la lista de vueltas y situar el cursor en el buscador |
| <kbd>Space</kbd> | Marcar o desmarcar la vuelta actual con la lista activa |
| <kbd>Esc</kbd> | Cerrar la lista emergente |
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
grabaciones. La inicial es `Documentos\LFS Race Engineer`. Elige una
ubicación con permiso de escritura fuera de la carpeta del juego.
**Fijar** deja la lista abierta. Cierra el panel con la × para volver
al modo emergente. La lista emergente se cierra al pulsar otra vez el
botón, hacer clic fuera o pulsar <kbd>Esc</kbd>. También se oculta al
retirar el ratón, salvo que estés usando el buscador.

### 4.2. Seleccionar una vuelta o una tanda

| Columna | Qué indica |
| --- | --- |
| **Archivo** | Nombre del archivo |
| **Tipo** | **Sesión** para el archivo de una tanda entera. **Vuelta** y su número para una vuelta suelta. **Importada** para una vuelta importada de LFS. **(parcial)** señala una vuelta incompleta y **(salida)**, una que empezó en la parrilla |
| **Coche**, **Circuito** | los códigos que usa LFS, como `XFG` y `BL1` |
| **Muestras** | cuántas muestras tiene el archivo |
| **Vuelta (s)** | Tiempo que dio LFS o, si no lo hay, el medido en el archivo. Vacío en una sesión |
| **Dist. (m)** | la longitud recorrida |
| **Tamaño (KB)** | el tamaño del archivo |

1. Filtra por archivo, coche o circuito. Ordena la lista pulsando la
   cabecera de una columna. La primera vuelta que hayas elegido
   seguirá siendo la primera al ordenar.
2. Pulsa una fila para analizar solo esa vuelta. Marca los cuadrados
   de otras vueltas para añadirlas una a una. Desmarca una casilla
   para retirar esa vuelta. Ctrl y Mayús son opcionales.
3. Para analizar una tanda, filtra la lista y pulsa el botón que indica
   cuántos archivos visibles se marcarán. Revisa si incluye sesiones,
   vueltas parciales o salidas desde parrilla. **Desmarcar** limpia
   la selección.
4. **Actualizar** (<kbd>F5</kbd>) vuelve a leer la carpeta. Mientras
   grabas, las vueltas van apareciendo a medida que se escriben.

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

[Volver al índice](#índice)

## 5. Análisis y Canales de telemetría

Marca vueltas del mismo coche y circuito en **Capturas**. Elige una de las
nueve pestañas de **Análisis** según lo que quieras comparar.

| Pestaña | Qué puedes comparar |
| --- | --- |
| **Resumen** | Ganancias y pérdidas por curva, velocidad, pedales y dirección. |
| **Sectores** | Parciales de todas las vueltas marcadas y mejor suma posible. |
| **Tanda** | Ritmo, regularidad, combustible y evolución de las cuatro ruedas. |
| **Frenos** | Inicio de frenada, pedal, deceleración, bloqueos y fuerza por eje. |
| **Motor** | Marchas, revoluciones, acelerador, patinaje y velocidad de salida. |
| **Balance** | Deriva de cada eje, respuesta a la dirección y aceleraciones combinadas. |
| **Neumáticos** | Deslizamiento, temperatura y carga de cada rueda. |
| **Suspensión** | Recorrido, velocidad del amortiguador, balanceo, cabeceo y caída. |
| **Amortiguadores** | Distribución de velocidades del vástago en las dos primeras vueltas marcadas. |

En **Resumen** y en las cinco pestañas de **Frenos** a **Suspensión**,
la primera vuelta de la comparativa (L1) sirve de referencia. Puede
ser la vuelta que fijaste con la estrella. Con dos o más vueltas, la
cabecera muestra inicialmente las cifras de L2. Usa **Vuelta** para
elegir otra. Las seis pestañas comparten esa elección y mantienen las
trazas de todas las vueltas. Si eliges L1, lees sus cifras sin diferencias.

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
Es la mediana de las muestras con más del 30 % de pedal. **Potencia de frenada** estima en kW la energía disipada por segundo. Compara frenadas
con velocidades de entrada parecidas.

En **Motor**, abre **Cambios de marcha** para seguir la velocidad, el
régimen y la marcha. El cursor identifica el punto muerto (0) con N y
la marcha atrás (−1) con R. Pasar por punto muerto entre dos marchas
cuenta como un solo cambio.
**Sin usar pedales** mide el tiempo en porcentaje con acelerador y freno
al 2 % o menos. **Combustible gastado** expresa la diferencia entre el
nivel inicial y el final como porcentaje del depósito.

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

**Balance en curva** usa la mediana de la deriva delantera menos la
trasera cuando la aceleración lateral alcanza 0,5 g en cualquier sentido.
La aplicación indica subviraje desde +0,5°, sobreviraje desde −0,5°
hacia abajo y neutro entre ambos. Al elegir una curva, **Balance de deriva** usa las muestras de esa franja. Compara sus valores con los
segundos de deslizamiento de cada eje. Una mediana cercana a cero puede
ocultar un cambio de comportamiento entre entrada y salida.

En **G-G · vuelta completa**, cada punto combina aceleración lateral
en horizontal y longitudinal en vertical. Los círculos marcan 0,5 g,
1 g y 1,5 g. El diagrama muestra las combinaciones alcanzadas en toda
la vuelta, incluso si habías elegido una curva.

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
| Pedales | Posición y velocidad de los pedales, solape entre acelerador y freno, tramos por inercia y frenada al girar el volante. |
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
  cualquier punto del intervalo. La marcha es la del final del intervalo.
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

Cada histograma indica con qué frecuencia se movió el vástago de esa
rueda a distintas velocidades. A la izquierda está la extensión y a la
derecha, la compresión. La altura de una barra es el porcentaje de
muestras en ese intervalo de velocidad, entre las muestras en movimiento.
Los valores de velocidad cero se excluyen y se indican aparte cuando
son apreciables. Las cuatro ruedas y ambas vueltas comparten escala.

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

La velocidad punta y los picos de aceleración indican en qué vuelta
se registraron. El pico longitudinal incluye tanto aceleración como
frenada en valor absoluto.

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
7. **Índice de agarre (por rueda)** estima el margen de agarre de 0 a
   100 a partir de las señales disponibles de fricción, deslizamiento
   y temperatura. Cuanto mayor sea la cifra, más margen estima. La línea
   en 70 es una guía. El índice resume la vuelta y se calcula de forma
   distinta al porcentaje instantáneo del overlay.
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
   falta, pulsa V en LFS para cambiar de cámara. Comprueba que aumenta
   el contador de muestras. **Vueltas grabadas** cuenta los archivos
   escritos al pasar por meta.
4. Pulsa **■ DETENER** y deja que Studio termine de escribir. Comprueba
   los nuevos archivos en **Capturas**. Si aparece un error, léelo
   antes de volver a empezar.

El botón cambia a **■ DETENER** en cuanto arranca el proceso. La
grabación de muestras comienza cuando superas los 3 m/s (10,8 km/h).
Una cámara exterior puede interrumpir OutSim aunque OutGauge siga
activo. Studio necesita ambos para formar muestras completas. El
modo de solo overlay oculta los contadores de grabación y reutiliza
`_overlay\live.json` en la carpeta elegida, sin crear una carpeta de
tanda ni archivos CSV.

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

Abre **Ajustes…** en la barra o **Herramientas → Ajustes de captura…**.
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
| **Crew Chief** | envía una copia de OutSim al puerto 30000, donde escucha Crew Chief |
| **SimHub** | envía una copia de OutSim al puerto 63393 y de OutGauge al puerto 63392, donde escucha SimHub |
| **Enviar OutSim también a:**, **Enviar OutGauge también a:** | Un puerto (`4445`), o un host y un puerto para otro equipo (`192.168.1.20:30000`), separados por comas |

Crew Chief suele utilizar el puerto predeterminado de OutSim. Si activas
el reenvío y hay un conflicto, Studio propone un puerto libre a partir de
30002 para OutSim o de 30003 para OutGauge. Guarda los ajustes y vuelve a
abrir **Herramientas → Configurar LFS…**. Con LFS cerrado, repite el paso
2.1 con los valores nuevos. Por ejemplo, la línea de OutSim puede quedar
como `OutSim Port 30002`.

Mantén desactivada la configuración automática de LFS en SimHub cuando
uses este método. Comprueba los destinos antes de conducir. El reenvío
comparte tu telemetría en directo.

### 9.4. Registro de captura

**Ver → Registro de captura** abre los mensajes del proceso de grabación.
Si el contador de muestras sigue a cero, busca al final del registro un
conflicto de puertos, una dirección inaccesible o un error de escritura.
La aplicación también genera [registros de diagnóstico](#16-archivos-y-copias-de-seguridad).

### 9.5. Archivos y recuperación

Cada grabación crea una subcarpeta en el espacio de trabajo con el
nombre base, la fecha y la hora. Si el nombre ya existe, Studio añade un
número como `_2` para conservar ambas grabaciones. Hay dos tipos de CSV.

- El archivo de sesión abarca toda la tanda, incluidas las vueltas
  incompletas.
- Los archivos individuales llevan el coche, el circuito y el número de
  vuelta en el nombre. La vuelta 00 cubre desde el inicio de la captura
  hasta el primer paso por meta. Puede ser una salida de boxes o una
  salida desde la parrilla. Se conserva también la vuelta en curso al
  pulsar **■ DETENER**. En **Capturas** verás **(parcial)** o **(salida)**
  según corresponda.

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

1. En **Capas**, pulsa el nombre de una capa para leer su descripción y
   probar los ajustes en la **Vista previa con datos de ejemplo**.
   Seleccionar el nombre deja la ventana en su estado actual.
2. Marca la casilla para mostrar la capa. El contador incluye las alertas
   que esperan a que ocurra algo. **Desmarcar todos** oculta las ventanas
   y conserva sus ajustes.
3. Pulsa **● CAPTURAR** en la barra superior para recibir datos reales.
   Si quieres conducir sin guardar vueltas, marca antes **Solo overlay
   (sin grabar CSV)** en **Ajustes de captura…**.

Para empezar con pocas ventanas, prueba **Barra de delta** y **Agarre**
en práctica. En carrera puedes añadir **Radar**, **Banderas** y
**Vueltas de combustible**. La aplicación recuerda las capas marcadas,
su posición, tamaño y opacidad.

### 10.1. Las 17 capas

**Tiempos**

| Capa | Lectura |
| --- | --- |
| **Barra de delta** | Compara el tiempo al pasar por el mismo punto de tu mejor vuelta de la captura. Verde a la izquierda indica que ganas tiempo (`−0.024 s`, 24 milésimas). Rojo a la derecha indica que lo pierdes (`+0.054 s`, 54 milésimas). |
| **Delta de velocidad** | Compara la velocidad en ese punto. Aquí ganas al ir más rápido, en verde hacia la derecha. Si vas más lento, la barra crece en rojo hacia la izquierda. La escala es de ±20 km/h. |
| **Información de sesión** | Tipo de sesión, posición, vuelta del piloto, tiempos actual, anterior y mejor, delta, diferencias y clasificación. En una carrera a vueltas, `9/20` significa que el piloto va por la novena de veinte. |
| **Diferencia delante**, **Diferencia detrás** | Puesto del rival, distancia y diferencia estimada en segundos. Dan prioridad al orden de la clasificación. Si falta un puesto, pueden usar la proximidad física. |

Las barras de delta necesitan una vuelta completa de meta a meta en la
captura. Si sales de parrilla, la vuelta de salida no sirve de referencia.
Un guion indica que falta la comparación. `+0.000` indica empate al milisegundo.
La vuelta que fijas para analizar archivos se usa por separado. Una punta
de flecha al final de la barra indica que la cifra excede la escala.
Puedes ir más rápido en una salida y seguir perdiendo tiempo en la vuelta
si has cedido más en la frenada.

En la clasificación, busca tu fila celeste. En carrera, compara la
vuelta en curso, la última vuelta, la diferencia con el líder, el
intervalo con el rival anterior y las paradas. En práctica y clasificación
se compara la mejor vuelta. Los segundos de las capas de diferencias se
estiman a partir de la distancia y la velocidad. A muy baja velocidad
puede quedar solo la distancia.

**Coche**

| Capa | Lectura |
| --- | --- |
| **Marcha** | Marchas hacia delante en blanco, punto muerto (`N`) en celeste y marcha atrás (`R`) en amarillo. |
| **Barra de RPM** | Cifra y barra con marcas cada 1000 rpm. Una flecha sobre fondo amarillo aparece al alcanzar el 84 % de la línea roja configurada. Desde el 95 % verás dos flechas sobre fondo rojo. |
| **Velocidad** | Velocidad en km/h. Un `0` con el coche detenido es una lectura válida. |
| **Combustible %** | Nivel con marcas cada cuarto de depósito. Amarillo por debajo del 15 % y rojo por debajo del 5 %. |
| **Vueltas de combustible** | Autonomía según el consumo reciente. Si se puede estimar el combustible al terminar la carrera, el color de aviso pasa al margen en meta. |
| **Agarre** | Cuatro porcentajes centrales con tres pilotos en el lado exterior de cada rueda. La sección 10.5 explica los colores y los símbolos. |
| **Medidor de g** | El punto combina la aceleración longitudinal y la lateral. Cada anillo representa medio g. El punto es verde por debajo de 0,5 g, amarillo desde 0,5 g y naranja desde 1 g. Si llega al borde, la cifra sigue indicando el total. |

**Carrera**

| Capa | Lectura |
| --- | --- |
| **Banderas** | A la izquierda aparece la azul del piloto observado. A la derecha, la amarilla si LFS señala un coche lento o detenido. Pueden aparecer juntas. La capa se oculta al retirarse la última. |
| **Limitador de boxes** | Aparece solo cuando InSim sitúa al coche observado en la calle de boxes. Indica velocidad, límite y diferencia aunque el limitador esté apagado. Al activarlo parpadean los pilotos laterales. |
| **Radar** | Vista de 360° de los coches cercanos. Tu coche celeste apunta hacia arriba. El morro y las lunas indican hacia dónde apunta cada rival. |
| **Tráfico en pista** | Tu fila celeste queda en el centro. Arriba aparecen hasta tres coches por delante y abajo hasta tres por detrás. Los más cercanos quedan junto a ti. A la izquierda ves los metros siguiendo la pista y, en carrera, a la derecha el puesto. |
| **Mapa del circuito** | Sitúa los coches en un trazado reconocido con los datos de posición de InSim. Cada flecha apunta hacia el morro del coche. Si falta la orientación, el marcador no indica dirección. |

En boxes, el indicador es verde si vas al menos 1 km/h por debajo del
límite, rojo si lo superas en más de 1 km/h y amarillo en el intervalo
restante. El color es una ayuda visual. Respeta el límite real aunque
el indicador siga amarillo. Al salir de boxes la capa se oculta. Tanto
esta capa como la de banderas desaparecen al perder la señal, también
en RV.

### 10.2. Colocar las ventanas

- La clasificación y las diferencias aparecen a la izquierda, los datos
  del coche y los deltas abajo y las alertas a la derecha. El mapa se
  abre a la derecha en pantallas anchas y a la izquierda en las estrechas.
  Si al activarlo por primera vez otra capa ocupa su sitio, Studio prueba
  el lado opuesto. Respeta las posiciones y tamaños que ya guardaste.
- Arrastra la ventana para moverla y su esquina inferior derecha para
  cambiar el tamaño. El contenido se adapta al espacio disponible.
- Para colocar **Banderas** o **Limitador de boxes**, desbloquea el
  overlay. Al marcar la casilla antes de iniciar la captura aparece una
  muestra en el escritorio. También puedes pulsar el nombre de la capa
  y luego *Colocar en pantalla* sin marcarla. Mueve la muestra, ajusta
  su tamaño y pulsa *Terminar de colocar*. Studio guarda la disposición.
  La muestra desaparece al cambiar de capa, salir de Studio o llegar el
  aviso real de esa capa. La muestra queda fuera de la RV. Deja marcada
  la casilla para recibir los avisos en pista.
- Al pie de **Overlay**, marca **Bloquear el overlay (los clics pasan al
  juego)** para que los clics lleguen a LFS. Desmarca la casilla para mover o
  redimensionar las ventanas. LFS conserva el control del teclado.

Si dejan de llegar datos durante unos 1,5 s, las ventanas que siguen
visibles se atenúan y muestran **SIN DATOS**. Comprueba que la captura
sigue activa y que LFS está enviando telemetría.

Las cifras grandes usan Oxanium, que viene con la aplicación. Las
etiquetas, unidades, tiempos y tablas usan Segoe UI. Si Oxanium no
está disponible, las cifras también usan Segoe UI.

### 10.3. Ajustar una capa

Pulsa el nombre de la capa. En **Opacidad del fondo**, mueve el
deslizador o escribe un valor del 20 % al 100 %. Las cifras se mantienen
opacas y llevan un contorno oscuro cuando el fondo es tenue.
**Tamaño original** recupera el tamaño inicial incluso con la capa oculta.

| Capa | Ajuste | Valor inicial y margen de ajuste |
| --- | --- | --- |
| **Barra de delta** | **Fondo de escala (±)** | 2000 ms a cada lado. Admite de 200 a 10 000 ms. |
| **Barra de RPM** | **Línea roja** | 8000 rpm. Admite de 2000 a 20 000 rpm. Determina el final de la barra y los avisos de cambio. |
| **Medidor de g** | **Fondo de escala** | 2 g en el borde. Admite de 0,5 a 4 g. |
| **Limitador de boxes** | **Límite de velocidad** | 80 km/h. Admite de 20 a 200 km/h. Ajusta el valor al límite de la sesión. Este control solo cambia la indicación. |
| **Radar** | **Escala** | 30 m. Admite de 5 a 200 m. |
| **Radar** | **Rojo**, **Amarillo**, **Blanco** | Anillos a 2, 5 y 12 m. Admiten de 0,5 a 50 m, de 1 a 80 m y de 2 a 200 m respectivamente. Mantén las distancias en orden creciente. |
| **Información de sesión** | **Disposición compacta** | Oculta la clasificación y conserva los datos del piloto y el nombre del líder. También puedes alternar las vistas con doble clic en la ventana desbloqueada. |

### 10.4. LFS a pantalla completa

Pulsa **Pantalla y RV** debajo de la lista de capas. En
**Compatibilidad de pantalla**, **Modo de ventana sin bordes** mantiene
las ventanas del overlay encima de otras ventanas. Viene activado.

En pantalla completa exclusiva, Windows impide dibujar estas ventanas
sobre el juego. Usa LFS en ventana o, con LFS cerrado, configura
`Full screen window 1` en su `cfg.txt`. Esta limitación del escritorio
no afecta al visor de RV.

### 10.5. Leer el agarre de cada rueda

La fila superior corresponde al eje delantero (`FL` y `FR`) y la
inferior al trasero (`RL` y `RR`). La izquierda y la derecha coinciden
con los lados del coche. El porcentaje estima qué parte de la huella
del neumático aún se adhiere a la pista a partir de la fracción que
desliza en LFS. Se suaviza para facilitar la lectura. Un `0 %` puede
aparecer incluso cuando la goma genera mucha fuerza. Un guion indica
que falta una lectura válida o que la rueda está descargada.

El color depende del porcentaje que ves en cada rueda. Es verde del
31 al 100 %, amarillo del 16 al 30 %, naranja del 1 al 15 %
y rojo al 0 %. Los pilotos exteriores indican por separado lo que
le ocurre a esa rueda. Por ejemplo, un bloqueo breve puede encender el
candado mientras la cifra sigue verde.

| Posición | Símbolo y color | Interpretación |
| --- | --- | --- |
| Arriba | Candado fucsia | Bloqueo. La rueda gira demasiado despacio para la velocidad del coche. |
| Centro | Flecha circular blanca | Patinaje. La rueda gira demasiado deprisa. |
| Abajo | Doble flecha turquesa | Deslizamiento lateral. La rueda se desplaza de lado respecto a su orientación. |

Pueden encenderse varios pilotos a la vez. Permanecen encendidos unas
décimas para que veas sucesos breves. El amarillo por sí solo puede
corresponder a una curva bien aprovechada. Si aparece **sin telemetría
de ruedas**, revisa la configuración de OutSim de la sección 2.

### 10.6. Estimar el combustible hasta la meta

La autonomía divide el combustible actual entre el consumo medio de
hasta tres vueltas completas recientes. Hace falta al menos una vuelta
entre dos pasos por meta con lecturas válidas. Las vueltas con repostaje,
saltos de nivel o datos ausentes se excluyen. Mientras solo se muestra
la autonomía, el amarillo avisa por debajo de dos vueltas y el rojo por
debajo de una.

En una carrera a un número fijo de vueltas, **EN META** estima cuánto
sobraría o faltaría si mantuvieras ese consumo. Se calcula al pasar por
meta con el combustible de ese instante. Por eso puede mantenerse
estable mientras baja la autonomía. Un margen de `+0.9` equivale a casi
una vuelta de sobra. De cero a menos de media vuelta aparece en amarillo
y un déficit como `−0.4`, en rojo. El margen se oculta si vas doblado,
ya has terminado o faltan datos fiables.

### 10.7. Distinguir rivales y tráfico

Usa **Radar** para comprobar si hay espacio a tu lado. El piloto amarillo
partido avisa de un coche cercano por ese lado y la barra roja continua
indica que está a tu altura. La posición vertical del aviso señala
si va algo por delante o por detrás. Estos pilotos dependen de la
posición relativa, con independencia de los anillos de color.

El alcance actual figura abajo a la izquierda. Al acercarse un coche,
el radar amplía la zona central en dos pasos. Con los ajustes iniciales
pasa de 30 a 15 y a 10 m. Un contorno blanco distingue a los rivales que
siguen las capas de diferencias. Si están fuera del radar, las flechas
de la derecha dan la distancia disponible al de delante arriba y al de
detrás abajo.

Usa **Tráfico en pista** para buscar un hueco. Ordena los coches por
distancia a lo largo del circuito, incluso al cruzar la meta. Incluye
a los doblados y omite los coches en boxes. Por ejemplo, puedes tener a
un doblado a 12 m y a tu rival por posición a varios segundos. Ambas
lecturas son compatibles. Hace falta un trazado reconocido e información
de posición de InSim. **Datos parciales** avisa de posiciones incompletas
o aproximadas. Si entras en boxes, la lista se sustituye por **EN BOXES**.

### 10.8. Mapa en directo y colores

En **Overlay**, busca **Carrera** y pulsa **Mapa del circuito** para
ver la leyenda y probar la capa con datos de ejemplo. Marca su casilla
para mostrarla sobre LFS. Viene desactivada. Puedes usarla en práctica,
clasificación y carrera, con independencia de la página del Observador.
Para ver las trazadas de vueltas guardadas, abre el
[mapa de análisis](#131-mapa-del-circuito).

La pista permanece fija y cada flecha gira con el coche. Un cuadrado
indica que falta la orientación. Todas las flechas tienen el mismo tamaño
y brillo. El coche observado siempre es verde. La **P** señala los coches
en boxes. En la tabla verás los puestos y la vuelta rápida. Marcar un
mejor tiempo no cambia el color de la flecha. Activa la capa
**Banderas** para ver los avisos de bandera azul y amarilla.

Para los demás coches en carrera, «delante» y «detrás» se refieren al
puesto en la clasificación. Los colores coinciden con la captura del
[manual de la interfaz de LFS](https://en.lfsmanual.net/wiki/Options/Interface).
La paleta se mantiene aunque personalices los colores en el juego.

| Otro coche | Por delante de ti | Por detrás de ti |
| --- | --- | --- |
| Piloto humano | Amarillo | Naranja |
| Piloto de IA | Azul claro | Azul intenso |
| Una vuelta completa o más de diferencia, incluida la IA | Amarillo pálido | Naranja oscuro |

La última fila tiene prioridad. Si dos coches completan la misma vuelta
con un segundo de diferencia, conservan sus colores habituales aunque
durante ese segundo sus contadores de vueltas sean distintos.
En práctica y clasificación, o si falta el orden de carrera, los otros
coches aparecen en un tono neutro.

La capa necesita un trazado reconocido y posiciones de InSim. Si faltan
los datos del trazado, el [Observador](#122-seguir-la-sesión) aún puede
mostrar la posición relativa de los coches sobre un fondo sin circuito.

[Volver al índice](#índice)

## 11. Duplicar el overlay en RV

Conecta el visor y abre SteamVR. En **Overlay**, pulsa **Pantalla y RV**
y marca **Duplicar en SteamVR**. Las ventanas visibles se duplican
en el visor. Al desmarcar una capa desaparece de ambos sitios.

- Los paneles se quedan fijos a unos 1,5 m por delante del asiento al
  girar la cabeza. Tienen posición y ancho propios en RV. El fondo se
  muestra al 90 % de opacidad, aunque elijas otro valor en el monitor.
- Para centrar los paneles, mira al frente desde el habitáculo y recentra
  la vista en SteamVR o en LFS.
- Bajo la casilla puedes comprobar el estado de la conexión, qué visor
  está conectado y si SteamVR está mostrando LFS.
- Si SteamVR no está disponible, la casilla se desmarca y aparece el
  motivo. Si cierras SteamVR, vuelve a marcarla cuando lo abras de nuevo.

Si ves **SIN DATOS** en el visor, comprueba que la captura esté en
marcha y reciba datos de LFS.

[Volver al índice](#índice)

## 12. La pestaña Observador

**Observador** permite seguir la sesión desde un navegador. La página es
de solo lectura. Puedes consultar la carrera, la clasificación o la práctica
sin enviar órdenes a LFS.

### 12.1. Abrir la página

1. Marca **Activar página del observador**. Cuando aparezca **Disponible**,
   pulsa **Abrir en el navegador** para verla en este equipo.
2. Para compartirla con un móvil, una tableta u otro ordenador, conecta
   ambos dispositivos a la misma red de confianza y marca **Permitir el
   acceso desde mi red local**. Windows puede pedir permiso. Si la vas
   a consultar solo en el PC, deja esta casilla desmarcada.
3. Pulsa **Copiar dirección** y abre el enlace en el otro dispositivo.
   Si hay varias, **Copiar direcciones** copia una por línea. Elige la
   de la red que comparten los dos equipos. La dirección `127.0.0.1`
   solo funciona en el ordenador que sirve la página.
4. Inicia una captura para recibir datos. También puedes usar **Solo
   overlay (sin grabar CSV)**. Comprueba en **Sesión** si llegan tiempos.

La página usa HTTP y no pide contraseña. Con el acceso de red activado,
cualquier dispositivo que pueda alcanzar esa dirección y puerto puede
consultar la sesión. La aplicación intenta usar el puerto 8765. Si está
ocupado, elige otro libre y lo incluye en la dirección. Copia de nuevo
el enlace si cambia.

Las dos casillas conservan su estado al reiniciar. Para terminar de
compartir y seguir consultando los datos en el PC, desmarca el acceso
desde la red. Para cerrar la página a todos, desmarca **Activar página
del observador**.

### 12.2. Seguir la sesión

**Disponible** indica que la página se puede abrir. **Esperando a la
sesión…** indica que aún faltan datos de la sesión. Si se interrumpe la
telemetría, **Datos en pausa** avisa de que el navegador conserva la
última actualización. Al cerrar la aplicación, la página abierta avisa
de que ha perdido la señal.

En la pestaña, **Posición** muestra el puesto del piloto observado
entre los coches de la sesión y, en carrera, la diferencia con el líder.
**Vuelta** distingue la del piloto de la del líder e indica si está en
boxes o ha acabado. **Última vuelta** compara con la mejor del piloto
y **Mejor vuelta** compara con la más rápida de la sesión.

| En el navegador | Qué muestra |
| --- | --- |
| Cabecera | Circuito, tipo de sesión, vuelta del líder y progreso cuando se conoce el total, vuelta rápida y piloto. La bandera de pista señala pista libre, amarilla con los coches implicados o cuadros cuando ya hay ganador. |
| **Posiciones** | En carrera se ordena por puesto. Ves la diferencia con el líder, el intervalo con el coche anterior, tiempos y paradas. En práctica y clasificación se ordena por mejor vuelta. |
| **Piloto observado** | La cabecera indica posición, vuelta, diferencia, marcha y velocidad. «Δ ref. −3,2» indica que el piloto pasa por ese punto 3,2 km/h más despacio que en su mejor vuelta de la captura. |
| **Circuito** | Cada flecha apunta hacia el morro del coche. El coche observado siempre es verde. La **P** señala los coches en boxes. |

- Las flechas comparten la [leyenda del mapa del overlay](#108-mapa-en-directo-y-colores).
- El mapa sitúa el coche donde lo indica LFS, también en boxes. Solo
  se dibuja el trazado principal. La **P** junto al coche aparece al
  entrar en la calle de boxes y se quita al salir, incluso si el piloto
  pasa sin parar. Si salta al garaje, desaparece del mapa hasta que
  vuelve a pista. Un cuadrado pequeño indica que falta la orientación.
- En la tabla, una flecha verde indica que un coche ha ganado posición
  y una roja, que ha perdido. Permanecen unos 12 s. Las banderas junto
  al nombre indican quién recibe la azul, qué coche lento o detenido
  provoca la amarilla y quién ha terminado. El panel del piloto
  también muestra los avisos del coche observado.
- En la última vuelta y sus sectores, el verde destaca la mejor marca
  personal y el morado la mejor de la sesión. Con dos líneas de parcial
  hay tres sectores. Si faltan parciales, esa vuelta queda sin tiempos
  de sector. En pantallas estrechas consulta el panel del piloto para
  verlos. Sin líneas de parcial, la tabla omite esas columnas.

### 12.3. Panel del piloto observado

En el navegador, busca **Piloto observado**. En un móvil aparece
encima del mapa. Un guion indica que falta una lectura. Si cambia el
piloto, se vuelve a calcular el ritmo y empieza un nuevo historial de
neumáticos, incluso en un relevo con el mismo coche.

- **Rendimiento** muestra el tiempo de la vuelta en curso y su delta
  respecto a la mejor vuelta de la captura. **Media 3 v** requiere tres
  vueltas cronometradas completas y consecutivas sin pasar por boxes.
  Debajo aparecen los [sectores de la última vuelta](#124-comparar-sectores-en-directo).
- **Neumáticos** muestra la temperatura del aire dentro de cada rueda.
  FL y FR son las delanteras izquierda y derecha, RL y RR las traseras
  izquierda y derecha. **Δ en meta °C** compara las lecturas de los
  dos últimos pasos consecutivos por meta. Los contadores estiman
  cuántos bloqueos, patinajes y deslizamientos laterales empezaron en
  cada rueda durante la última vuelta completa. Un deslizamiento continuo
  cuenta una sola vez, aunque cruce la meta. Un cero indica que no se
  detectó ningún episodio. Si faltan muestras de rueda, el contador
  queda sin dato.
- En práctica y clasificación, **Mejores vueltas** muestra los mejores
  tiempos de los pilotos que ocupan el puesto anterior y el siguiente.
  **Δ con tu mejor (s)** resta cada uno de esos tiempos al mejor del
  piloto observado. Un valor de `+0.016` indica que le faltan 16 milésimas
  para igualar esa marca.
- En carrera, **Rivales** muestra el intervalo con esos dos pilotos.
  **Δ s / vuelta** indica cuánto ha cambiado el intervalo entre dos
  pasos consecutivos por meta. Se necesitan nuevas lecturas si cambia
  el rival, si uno entra en boxes o si se pierde el dato.
- **Estrategia** indica el combustible disponible, el
  [consumo medio y la autonomía](#106-estimar-el-combustible-hasta-la-meta).
  En una carrera a un número fijo de vueltas, si el piloto sigue en la
  vuelta del líder, se estima el margen en meta. Por ejemplo, con un
  consumo del 2 % del depósito por vuelta, `−0,5 v` equivale a un
  déficit del 1 % del depósito. El margen y la comparación de velocidad
  se ocultan en boxes, al terminar o si se pierde la señal.

### 12.4. Comparar sectores en directo

En **Rendimiento**, la fila **Última vuelta (s)** muestra cuánto tardó
el piloto observado en recorrer cada sector. Las filas inferiores
muestran su tiempo menos el de referencia. Un valor negativo en verde
indica tiempo ganado y uno positivo en rojo, tiempo perdido.
Cada fila se calcula por separado y requiere todos los parciales de
ambas vueltas.

| Sesión | Referencia automática | Cuándo se puede comparar |
| --- | --- | --- |
| Práctica | **Mejor previa** | Al disponer de una vuelta anterior cronometrada. Si el piloto acaba de batir su récord, se compara con el récord anterior. |
| Clasificación | **Mejor previa** y la mejor vuelta de P1, o de P2 si el piloto observado lidera | Se usa la vuelta real de cada referencia. Si falta un parcial de la mejor vuelta, aparecen guiones en esa fila. |
| Carrera | **Delante** y **Detrás** en la clasificación | Ambos coches deben estar en pista y haber completado la misma vuelta. El líder solo ve la fila de detrás y el último, la de delante. |

Si el piloto va quinto, en `Detrás · P6` puedes ver `−0.292` en S1,
`+0.230` en S2 y `−0.174` en S3. El perseguidor recuperó 0,230 s en
S2, pero el piloto observado fue 0,236 s más rápido en el conjunto de
la vuelta. Un mensaje útil por radio sería «Te recorta dos décimas en
el segundo sector. Le ganas tiempo en los otros dos».

Para comprobar si la ventaja crece, mira **Rivales**. Aquí un valor
negativo en **Δ s / vuelta** siempre significa que los coches se
acercan. Si aparece `−0.3` en **Delante**, el piloto observado recorta
tres décimas. Si aparece en **Detrás**, el perseguidor se las recorta
al piloto observado.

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

Gira la rueda del ratón para acercar o alejar y arrastra para desplazar
el mapa. El punto sigue al cursor de las gráficas. Si seleccionas una
curva en **Resumen** con el eje en distancia, el mapa amplía ese tramo.
Haz doble clic o pulsa **Ajustar** para recuperar la vista completa.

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
| **Estado de los neumáticos** | Muestra el peor estado detectado entre las cuatro ruedas en cada tramo. Usa las cuatro bandas de color de **Agarre** de la sección 10.5. |

En los modos por dato, la vuelta destacada se dibuja en color y las
demás con líneas grises finas. La diferencia de tiempo se suaviza sobre
unos 40 m y se expresa en segundos por 100 m. Si se mantiene en
`+0,30 s/100 m` durante 50 m, en ese tramo pierdes unos 0,15 s. Puedes
ver verde mientras sigues por detrás en el delta acumulado.

#### 13.1.2. Capas y calibración

**Capas** recuerda qué elementos quieres añadir. Las opciones sin datos
aparecen atenuadas. Los archivos opcionales se buscan en la carpeta de
datos de la aplicación (sección 16).

- **Imagen aérea** coloca la imagen debajo de las vueltas. Ajusta su
  intensidad con **Opacidad**. Si está desplazada, abre **Calibrar
  mapa…**. Puedes moverla en metros, cambiar la escala y activar
  **Voltear la imagen verticalmente**. La vista previa se actualiza al
  editar. Al guardar se aplica la calibración a ese entorno. Las
  coordenadas de las vueltas se conservan.
- **Bordes de la pista** dibuja ambos lados de la calzada si tienes el
  archivo de trazado correspondiente. Por ejemplo, coloca una copia de
  `BL1.pth` en la subcarpeta `smx` de la carpeta de datos.
- **Números de las curvas** cuenta los giros desde la meta. Los números
  aparecen por el exterior de las curvas y también en **Altimetría**.
  Los cambios leves de dirección pueden quedar sin número.
- **Meta y sectores** dibuja barras transversales en meta y en las
  líneas de parcial disponibles.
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
3. En **Archivo → Importar RAF…**, elige la copia. Puedes detener el
   proceso con **Cancelar**. Studio crea un archivo de vuelta en una
   subcarpeta del espacio de trabajo y lo marca como **Importada**.

En una vuelta RAF faltan señales como el combustible, las temperaturas,
los testigos del cuadro, el par en el volante y el deslizamiento de las
ruedas. Si una gráfica depende de ellas, interpreta la ausencia de
datos como una limitación del archivo. Un hueco no equivale a cero.

### 14.2. Ver

Usa las entradas de cada panel para mostrarlo u ocultarlo.
**Restablecer disposición** recupera la distribución inicial.
**Idioma** cambia el idioma al reiniciar.

### 14.3. Herramientas

- **Ajustes de captura…** abre los [ajustes de grabación y reenvío](#9-grabar-una-sesión).
- **Configurar LFS…** permite copiar las líneas de `cfg.txt` y el
  comando de InSim. Consulta [Conexión con LFS](#2-conexión-con-lfs).

### 14.4. Ayuda

- **Guía de canales…** (<kbd>F1</kbd>) describe las señales, sus
  unidades y su interpretación.
- **Manual de usuario…** (<kbd>Mayús</kbd>+<kbd>F1</kbd>) abre este manual.
- **Acerca de** muestra la versión y los datos de compilación disponibles.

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
   (`lfs-telemetry calibrate`) y está descrita en el README del
   proyecto.

Un coche que ninguna de las fuentes conoce (un mod, por ejemplo) recibe
los valores de un monoplaza genérico hasta que lo añadas a `cars.json`,
copies el archivo exportado en `car_info` o lo calibres.

Al comparar vueltas de un coche desconocido, empieza por las señales
medidas, como la velocidad y el freno. Interpreta la transferencia de
carga y el uso de fricción como estimaciones hasta comprobar los datos
del coche.

[Volver al índice](#índice)

## 16. Archivos y copias de seguridad

Las capturas se guardan en la carpeta que elegiste en **Capturas**.
La predeterminada es `Documentos\LFS Race Engineer`. Los PNG y los
CSV que exportas desde las gráficas se guardan donde hayas elegido
al exportar. Conserva los CSV de captura si quieres volver a analizar
o compartir una vuelta completa.

Para localizar tus ajustes en Windows, pega `%LOCALAPPDATA%\LFS Race Engineer`
en la barra de direcciones del Explorador de archivos.

| Qué | Dónde, dentro de esa carpeta |
| --- | --- |
| ajustes de ventana, idioma, captura y overlay | `settings.ini` |
| las vistas de telemetría que has guardado | `workbooks` |
| tus datos de coches y calibraciones | `cars.json` |
| copias de los datos de coches exportados por LFS | `car_info` |
| archivos de pista y mallas de terreno opcionales | `smx` |
| carpeta antigua que el mapa ya no usa | `knw` |
| la colocación que diste a la imagen de un circuito | `track_overlays.json` |
| la caché de vueltas (se puede borrar sin riesgo) | `cache` |
| el registro | `logs\studio.log` |
| diagnóstico de cierres inesperados, si está disponible | `logs\studio-crash.log` |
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
| La luz se queda en ámbar | InSim no está activado en LFS, o el puerto es otro | En LFS pulsa <kbd>T</kbd> y escribe lo que dice el texto que hay junto a la luz (`/insim 29999`). Comprueba **Puerto de InSim** en **Ajustes de captura…**. |
| La luz se queda en gris con LFS abierto | Studio no ha detectado LFS | En LFS pulsa <kbd>T</kbd> e introduce el comando que muestra **Herramientas → Configurar LFS…**. |
| La luz está roja pero no se graba nada | El coche aún no se ha movido, lo ves desde una vista exterior o LFS no envía OutSim y OutGauge | Arranca desde la vista del piloto. Si sigue sin grabar, lee el **Registro de captura** y comprueba las entradas de `cfg.txt` con LFS cerrado (sección 2.1). |
| La captura termina enseguida con un error sobre un puerto | Otra captura, u otro programa, está usando el puerto | Cierra el otro programa, o cambia el puerto en **Ajustes de captura…** y en LFS. |
| Una vuelta no tiene canales de rueda y no se puede dibujar por distancia | LFS está enviando su paquete básico de OutSim | Cierra LFS, comprueba que `cfg.txt` contiene `OutSim Opts 1ff` y graba otra vuelta. |
| Se han perdido los cambios de `cfg.txt` | LFS reescribió el archivo al salir | Cierra LFS antes de editar el archivo y repite la sección 2.1. |
| Quieres recuperar el `cfg.txt` anterior | Necesitas la configuración original | Cierra LFS y restaura la copia que hiciste en la sección 2.1. |
| **● CAPTURAR** falla enseguida | El espacio de trabajo es una carpeta en la que no puedes escribir | Elige otra con **Archivo → Abrir espacio de trabajo…**. |
| Las ventanas del overlay no se ven sobre LFS | LFS se ejecuta a pantalla completa exclusiva | Consulta la [sección 10.4](#104-lfs-a-pantalla-completa). |
| El overlay muestra **SIN DATOS** | La captura está detenida o han dejado de llegar muestras | Comprueba la [luz de conexión](#92-luz-de-conexión) y el registro. Si la captura está detenida, pulsa **● CAPTURAR**. |
| El mapa o el tráfico indican **Sin referencia del trazado** | La aplicación no reconoce esa configuración del circuito | Comprueba el código del circuito. El [mapa en directo](#108-mapa-en-directo-y-colores) y el tráfico necesitan una referencia para ese trazado. |
| Aparece **Sin posición en pista** | Hay una referencia del circuito, pero faltan posiciones válidas | Comprueba InSim y que el piloto esté en pista. **Datos parciales** en el tráfico indica que faltan posiciones o que alguna es aproximada. |
| El mapa de análisis no tiene imagen o no tiene trazada teórica | Pueden faltar datos de ese circuito | Las vueltas se dibujan igualmente. Puedes añadir tu propia imagen (sección 16). |
| La altimetría dice que el terreno está desactivado | Falta la malla o no se puede leer | Comprueba el archivo `.smx` en tu carpeta de datos (sección 13.2). El perfil de altura sigue disponible. |
| La transferencia de carga o el uso de fricción no cuadran en un mod | La aplicación no conoce el coche | Consulta la sección 15. |
| Studio se cierra al abrirlo tras una actualización | La distribución de paneles guardada puede ser incompatible | Comprueba la versión y los [registros](#16-archivos-y-copias-de-seguridad). Si el fallo ocurre en `_restore_state` al agrupar paneles, usa una compilación con la corrección de migración. Conserva `settings.ini` y tus grabaciones. |
| Aparece un aviso de red al arrancar | El Observador puede reactivar una página que dejaste compartida | Comprueba el modo de [Observador](#12-la-pestaña-observador). Para consultar vueltas guardadas puedes dejar de compartir la página. |
| La carpeta parece vacía | El filtro oculta archivos, la lectura sigue en curso o has abierto otra carpeta | Borra el filtro, comprueba la ruta en **Capturas** y pulsa <kbd>F5</kbd>. Elige una carpeta con archivos de captura, no una exportación de gráfica. |
| La comparación usa otra vuelta | Hay una referencia fija para ese coche y circuito | Busca la estrella en la lista y revisa la [referencia](#4-seleccionar-vueltas-y-fijar-una-referencia). |
| El recuento de vueltas difiere entre páginas | La referencia puede estar fuera de la selección y algunas vueltas no cuentan para los mejores tiempos | Comprueba las casillas, el tipo de archivo y el progreso de carga. |
| Hay datos en directo pero faltan CSV | Se activó el modo de solo overlay | Detén la captura, desmarca **Solo overlay (sin grabar CSV)** y vuelve a iniciarla. Las vueltas anteriores no quedaron grabadas. |
| Una capa activada desaparece al conducir | Los avisos de boxes y banderas aparecen cuando corresponden | Comprueba la vista previa y las condiciones de cada [capa](#10-la-pestaña-overlay). |
| La página del Observador abre pero no actualiza | La página está disponible y faltan datos recientes | Comprueba la captura y la entrada de muestras. Para otra pantalla revisa también la dirección y el puerto mostrados. |
| Faltan diferencias por sector | Falta una vuelta de referencia completa o los coches han completado vueltas distintas | Comprueba la [referencia de la sesión](#124-comparar-sectores-en-directo). Si acabas de pasar por meta, espera a que cruce también el perseguidor. |
| Han desaparecido la media y los contadores de neumáticos | Una parada, un relevo o un corte de datos interrumpió la serie | Comprueba la [telemetría del piloto](#123-panel-del-piloto-observado). Espera una vuelta completa para los contadores y tres seguidas para la media. |

[Volver al índice](#índice)

## 19. Cómo interpretar los resultados

- El delta mide el tiempo ganado o perdido frente a una vuelta concreta.
  El estado de las gomas, el combustible, el tráfico y la trazada pueden
  alterar el resultado. Contrasta varias vueltas limpias antes de concluir.
- La mejor vuelta teórica combina tiempos de sectores. La trazada
  teórica del mapa es una estimación geométrica. Ambas son referencias
  calculadas, distintas de las vueltas grabadas.
- Las pruebas automáticas de conexión y RV simulan LFS y SteamVR.
  El resultado en tu equipo también depende del visor, el controlador y
  el modo de pantalla. Consulta la [sección de RV](#11-duplicar-el-overlay-en-rv).
- La lectura del archivo de datos del coche que exporta LFS no se ha
  comprobado con un archivo generado por un LFS real.
- La trazada teórica se estima según la anchura y la curvatura de la
  carretera. No tiene en cuenta el coche, los neumáticos ni el tráfico.
- Las imágenes de los circuitos proceden del mapa del propio LFS y se
  incluyen a la espera del permiso de sus desarrolladores.

[Volver al índice](#índice)
