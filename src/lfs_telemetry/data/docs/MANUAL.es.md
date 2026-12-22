# LFS Race Engineer: manual de uso

Este manual explica cómo usar LFS Race Engineer desde la aplicación
instalada. No necesitas Python ni una consola: todo lo que se describe
aquí se hace en la ventana. Los nombres en negrita son los que ves en
pantalla.

## 1. Instalación

1. Descarga `lfs-race-engineer-setup-x.y.z.exe` de la página de
   versiones del proyecto:
   <https://github.com/fermga/LFS-Race-Engineer/releases>.
2. Ejecútalo y sigue los pasos. Puedes instalarlo solo para tu usuario
   (no pide permisos de administrador) o para todos los del equipo.
3. Abre *LFS Race Engineer* desde el menú Inicio.

El instalador no lleva firma digital, así que la primera vez Windows
puede mostrar el aviso «Windows protegió su PC». Pulsa «Más información»
y después «Ejecutar de todas formas». Si quieres comprobar que el
archivo es el publicado, junto a él hay un `.sha256` con su huella;
compárala con la que da `Get-FileHash` en PowerShell.

La aplicación necesita Windows 10 (versión 1809) o posterior y nada más:
trae consigo todo lo que usa. Funciona con LFS 0.8B o posterior.

Para actualizar, ejecuta el instalador nuevo sobre la versión anterior.
Si la aplicación está abierta, el instalador te pide que la cierres
antes. Tus capturas y tus ajustes no se tocan. Al desinstalar se te
pregunta si quieres borrar también los ajustes; la respuesta por defecto
los conserva.

## 2. Primer arranque: configurar LFS

Studio recibe la telemetría por red. No lee ni escribe archivos en la
carpeta del juego. Configura OutSim y OutGauge una vez y activa InSim
cada vez que abras LFS.

### 2.1. OutSim y OutGauge

1. Cierra LFS. Al salir, el juego reescribe `cfg.txt`. Antes de editarlo,
   guarda una copia de seguridad. Si nunca has abierto LFS, ábrelo y
   ciérralo una vez para que cree el archivo.
2. En Studio, abre **Herramientas → Configurar LFS…** y pulsa **Copiar
   líneas para cfg.txt**. Las líneas usan los puertos de **Herramientas →
   Ajustes de captura…**.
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
| OutSim | 30000 (UDP) | el coche: posición, velocidad, aceleración y, rueda a rueda, carga, deslizamiento, suspensión y temperatura |
| OutGauge | 30001 (UDP) | el cuadro de instrumentos: revoluciones, marcha, combustible, testigos |
| InSim | 29999 (TCP) | la carrera: vueltas, parciales, posiciones, banderas, paradas en boxes, los demás coches |

Por defecto LFS envía los datos a `127.0.0.1` en este equipo. Si cambias
un puerto en **Herramientas → Ajustes de captura…**, vuelve a abrir
**Configurar LFS…**. Si has cambiado el de OutSim o el de OutGauge,
repite la sección 2.1 con las nuevas líneas. Si has cambiado el de
InSim, usa el nuevo comando en la sección 2.2.

Si LFS se ejecuta en otro ordenador, pon la dirección de ese ordenador
en **Host de InSim**, dentro de **Ajustes de captura…**. En su `cfg.txt`,
escribe la dirección del equipo que ejecuta Studio en `OutSim IP` y
`OutGauge IP`.

## 3. La ventana

```text
┌──────────────────────────────────────────────────────────────────┐
│ Archivo   Ver   Herramientas   Ayuda                             │
├──────────────────────────────────────────────────────────────────┤
│ Vueltas ▾   ● CAPTURAR    Análisis    Overlay    Observador   …  │
├───────────────────────────────────────────────────┬──────────────┤
│ Resumen · Sectores · Tanda · Frenos · Motor · …   │ Mapa del     │
│                                                   │ circuito     │
│                                                   │ Altimetría   │
├───────────────────────────────────────────────────┴──────────────┤
│ barra de estado                            posición del cursor   │
└──────────────────────────────────────────────────────────────────┘
```

- La barra de captura, bajo los menús, está siempre a la vista: el botón
  que inicia y detiene una captura y una luz que indica si LFS está
  abierto y conectado (sección 9).
- **Análisis** agrupa los tiempos (**Resumen**, **Sectores** y **Tanda**),
  la conducción (**Frenos**, **Motor** y **Balance**) y el comportamiento
  del chasis (**Neumáticos**, **Suspensión** y **Amortiguadores**).
  Al volver a **Análisis** recuperas el último tema consultado.
- **Overlay** y **Observador** permiten seguir la sesión en directo.
  Al final de la barra, **Canales de telemetría** permite elegir
  los datos que quieres ver y organizar tus propias gráficas.
- Los paneles que las rodean se pueden arrastrar a otro lado, soltar
  como ventanas aparte o cerrar. **Mapa del circuito** y **Altimetría**
  comparten un mismo hueco: haz clic en el nombre, en la parte inferior
  del panel, para pasar de uno a otro. **Canales** es la lista de la
  pestaña **Canales de telemetría**: está en pantalla mientras lo está esa
  pestaña y deja su sitio a las demás. El menú **Ver** muestra u oculta
  cada panel y **Ver → Restablecer disposición** los devuelve a su
  sitio. Un panel más, **Registro de captura**, permanece oculto hasta
  que lo pidas en ese menú.
- La barra de estado muestra el espacio de trabajo, mensajes breves y,
  a la derecha, dónde está el cursor de las gráficas (en metros o en
  segundos).

### Qué recuerda la aplicación

El tamaño de la ventana y la colocación de los paneles, el espacio de
trabajo, las vueltas que tenías seleccionadas, la vista y la pestaña en que
estabas, los ajustes de captura, los módulos del overlay que tenías
marcados con su posición y sus ajustes, y el idioma. Todo vuelve a estar
como lo dejaste la próxima vez que abras la aplicación.

### Idioma

**Ver → Idioma** ofrece **English** y **Castellano**. Al elegir uno, la
aplicación lo guarda y te ofrece reiniciarse para aplicarlo. Si dices
que no, el cambio se aplica la próxima vez que la abras; hasta entonces
toda la interfaz sigue en el idioma anterior, sin mezclar los dos.

### Teclas

| Tecla | Qué hace |
| --- | --- |
| <kbd>Ctrl</kbd>+<kbd>O</kbd> | **Archivo → Abrir espacio de trabajo…** |
| <kbd>F5</kbd> | **Archivo → Actualizar capturas** |
| <kbd>Ctrl</kbd>+<kbd>Q</kbd> | **Archivo → Salir** |
| <kbd>F1</kbd> | **Ayuda → Guía de canales…** |
| <kbd>Mayús</kbd>+<kbd>F1</kbd> | **Ayuda → Manual de usuario…** (este manual) |

## 4. Tus capturas: el panel Capturas

Haz clic en **Elegir vueltas** arriba a la izquierda.
Cuando hay vueltas marcadas, **Vueltas** indica cuántas.
<kbd>Ctrl</kbd>+<kbd>L</kbd> abre la lista con el filtro preparado.
El mapa sigue visible a la derecha. Pulsa una fila para analizar una
vuelta o marca varias casillas para compararlas.

Al salir con el cursor, la lista se oculta. También puedes pulsar
<kbd>Esc</kbd> o hacer clic fuera. **Fijar** deja la lista abierta a la
izquierda. Ciérrala con la × del panel para volver al modo emergente.
La aplicación recuerda el modo elegido.

Pulsa **Abrir carpeta…** en **Capturas** y elige la carpeta de tus vueltas.
También puedes usar **Archivo → Abrir espacio de trabajo…** o
<kbd>Ctrl</kbd>+<kbd>O</kbd>. La ruta aparece junto al botón. Al cambiar
de carpeta se limpia el filtro anterior. Studio recuerda tu elección.

Esa carpeta es tu espacio de trabajo y ahí se guardarán las próximas
capturas. Para grabar necesitas permiso de escritura. La carpeta inicial
es `Documentos\LFS Race Engineer`.

El panel **Capturas** enumera todos los archivos de captura del espacio
de trabajo y de sus subcarpetas.

| Columna | Qué indica |
| --- | --- |
| **Archivo** | el nombre del archivo |
| **Tipo** | **Sesión** para el archivo de una tanda entera; **Vuelta** y su número para una vuelta suelta; **Importada** para una vuelta importada de LFS. **(parcial)** señala una vuelta incompleta y **(salida)**, una que empezó en la parrilla |
| **Coche**, **Circuito** | los códigos que usa LFS, como `XFG` y `BL1` |
| **Muestras** | cuántas muestras tiene el archivo |
| **Vuelta (s)** | el tiempo de vuelta que dio LFS o, si no lo hay, el medido en el archivo. Vacío en una sesión |
| **Dist. (m)** | la longitud recorrida |
| **Tamaño (KB)** | el tamaño del archivo |

- Haz clic en el título de una columna para ordenar por ella.
- Escribe en el cuadro de arriba para filtrar por archivo, coche o
  circuito.
- Haz clic en una fila para cargar solo esa vuelta. Para comparar
  varias, pulsa el cuadrado de cada vuelta que quieras añadir o quitar.
  La barra espaciadora (<kbd>Space</kbd>) cambia el estado de la fila actual.
- Filtra por coche o circuito para marcar todas las vueltas visibles.
  El botón indica cuántas vas a marcar. **Desmarcar** limpia la
  selección. También puedes seguir usando Ctrl y Mayús.
- **Actualizar** (<kbd>F5</kbd>) vuelve a leer la carpeta. Durante una
  captura las vueltas aparecen solas a medida que se escriben.

La vuelta de referencia es aquella con la que se comparan las demás: la
diferencia de tiempo, las cifras en pequeño bajo cada número y el mapa
por tiempo ganado o perdido se miden respecto a ella. La leyenda de las
vueltas la señala con **(ref)**.

- Si no dices otra cosa, es la primera vuelta de la selección.
- Para fijar una, haz clic derecho sobre una vuelta y elige **Usar como
  vuelta de referencia**. Desde entonces esa vuelta va por delante de lo
  que selecciones del mismo coche y circuito, esté seleccionada o no:
  haces clic en cualquier vuelta y se compara con tu referencia. Una
  estrella (★) la señala en la lista y en la cabecera de las páginas de
  análisis. Hay una referencia por coche y circuito, y se recuerda.
  Vale cualquier vuelta completa: tu mejor vuelta, la de un compañero,
  la de la IA o una importada.
- **Dejar de usarla como vuelta de referencia**, en el mismo menú, vuelve
  a la primera vuelta de la selección.

Las pestañas **Sectores**, **Tanda** y **Amortiguadores** miran las
vueltas que seleccionas tal cual: una vuelta de referencia que no hayas
seleccionado no se añade a ellas.

Un archivo de sesión se abre igual que una vuelta y muestra la tanda
entera, pero no entra en las medias, las tendencias ni la mejor vuelta
teórica. Tampoco entran las vueltas parciales ni las que empezaron en la
parrilla.

## 5. Las páginas de análisis y la pestaña Canales de telemetría

Selecciona las vueltas en **Capturas**. Las seis páginas de análisis
comparten esa selección.

| Página | Qué muestra |
|---|---|
| **Resumen** | Tiempo ganado o perdido frente a la vuelta de referencia en cada curva y, debajo, velocidad, acelerador, freno y dirección |
| **Neumáticos** | El agarre que usa cada neumático, dónde ha bloqueado, patinado o deslizado una rueda, temperaturas y cargas |
| **Balance** | Subviraje y sobreviraje según el deslizamiento delantero y trasero, la respuesta a la dirección, la deriva y el diagrama G-G |
| **Frenos** | Velocidad, pedal, deceleración, ruedas bloqueadas, la parte de la frenada que hace el tren delantero y la potencia de frenada |
| **Suspensión** | Recorrido y velocidad de amortiguador de cada rueda, balanceo y cabeceo, caída respecto al asfalto |
| **Motor** | Velocidad, régimen, marcha, acelerador y patinaje |

**Ir a gráfica** lleva directamente al bloque que elijas. Selecciona la
vuelta en la cabecera. Las seis pestañas conservan esa elección al pasar
de una a otra. Al principio se muestra la primera vuelta comparada.

En **Neumáticos**, **Balance**, **Frenos**, **Suspensión** y **Motor**,
pulsa un grupo para reunir las gráficas relacionadas. **Todas** recupera
la lista completa. **Δ tiempo** muestra u oculta la diferencia acumulada.

Con el eje en distancia, elige una curva en el selector o en la tabla de
**Resumen**. Las cinco pestañas conservan la curva y comparan sus cifras
con las de la referencia en el mismo tramo. Por ejemplo, mira en **Frenos**
cuántos metros antes o después frenaste y pasa a **Motor** para comparar
cuándo volviste a fondo y a qué velocidad saliste. Las franjas numeradas
delimitan cada curva. El tiempo en curva solo abarca esa franja. El
diagrama G-G siempre muestra la vuelta completa. **Vuelta completa**
recupera las cifras globales y el mapa entero.

- Junto al valor de referencia aparece la diferencia de la vuelta
  elegida respecto a esa referencia. En los porcentajes, pp significa
  puntos porcentuales. Por ejemplo, pasar del 64 % al 62 % supone −2 pp.
  En tiempo de vuelta, el verde indica ganancia y el rojo, pérdida.
- Mueve el cursor para leer la muestra más cercana junto al título de
  cada gráfica. Verás la referencia junto a cada señal, incluso por
  rueda. Las gráficas de una sola señal continua también indican la
  diferencia cuando cambia el valor mostrado.
  El eje horizontal puede medir metros o segundos. Con dos o más vueltas
  y el eje en distancia, el delta indica los segundos acumulados de
  ganancia (−) o pérdida (+).
- Pulsa el símbolo de información para consultar cada cifra o gráfica.
  Las cuatro ruedas de una magnitud son cuatro gráficas pequeñas
  colocadas como las ruedas del coche visto desde arriba: delantera
  izquierda y delantera derecha arriba, trasera izquierda y trasera
  derecha abajo, las cuatro con la misma escala. Un canal de sí o no
  (una rueda bloqueada) es una franja con un carril por vuelta.

Todas las gráficas de una página se acercan y se desplazan a la vez, y
el cursor es el mismo del mapa y de las demás pestañas. Lo que dice la
sección 5.4 sobre unidades, escalas y colores vale también aquí. Las
bandas sombreadas de las gráficas son las curvas del circuito, con los
números que tienen en el mapa.

Pulsa ⓘ junto a un indicador o una gráfica para ver su explicación.
Ciérrala con Esc o haciendo clic fuera del recuadro.

En **Resumen**, cada fila de **Curva a curva** muestra la velocidad
de entrada, mínima y de salida. El vértice es donde más se cierra la
curva. Las dos vueltas usan el mismo vértice.

- *Frena* indica los metros antes del vértice donde empiezas a frenar.
  Si ves `146 (16 m antes)`, tú frenaste a 146 m y la referencia a 130 m.
- **A fondo** indica los metros después del vértice donde alcanzas el
  98 % de acelerador a partir de la velocidad mínima. Un valor negativo
  sitúa ese punto antes del vértice. Si ves `89 (19 m después)`, la
  referencia alcanzó el pleno gas a 70 m del vértice.
- Los paréntesis comparan con la referencia cuando existen ambas medidas.
  La última columna indica segundos perdidos (+) o ganados (−). **Rectas**
  y **Vuelta** completan la tabla. Pulsa una fila para situar el cursor en
  el vértice tanto en las gráficas como en el mapa.

**Al límite de agarre** indica el porcentaje de tiempo de la vuelta en que al
menos un neumático alcanza un valor de 0,95 en `SlipFraction`. Puede
ocurrir sin derrapar. *Pasado el límite* muestra por curva los segundos
de bloqueo, patinaje o deslizamiento lateral. Pueden coincidir en el tiempo.

Usa **Canales de telemetría** para investigar señales concretas, por
ejemplo la velocidad de cada amortiguador en una curva. Selecciona una
gráfica, busca el parámetro en **Canales** y marca las ruedas que te
interesen. La selección solo modifica la gráfica de borde azul.

### 5.1. Elegir y guardar una vista

Una vista reúne todas las pestañas de **Canales de telemetría** y sus
gráficas. Puedes reutilizarla con cualquier selección de vueltas. Las
vueltas se leen de **Capturas** y se guardan por separado.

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

### 5.2. Organizar pestañas y gráficas

- En **+ Añadir**, elige **Pestaña** para crear otra pestaña. Haz doble
  clic en su nombre para cambiarlo o arrástrala para moverla. El botón
  derecho ofrece **Renombrar pestaña…** y **Cerrar pestaña**.
- Para añadir una gráfica a la pestaña actual, abre **+ Añadir** y
  elige **Gráfica**, **Barras** o **Dispersión XY**.
- Haz clic en una gráfica o en su título para activarla. Sus canales
  aparecen a la derecha. **Solo gráfica** amplía la gráfica activa.
  Vuelve a pulsarlo para ver las demás sin perder el zoom.
- Las flechas del título suben o bajan la gráfica y el aspa la quita.
  Arrastra la línea entre dos gráficas para ajustar su altura. El lápiz
  abre **Editar gráfica** para cambiar el título, el tipo y los canales.

Cada tipo de gráfica permite comparar los datos de una forma distinta.

- **Gráfica** admite hasta ocho canales. **Superpuestas** agrupa los
  compatibles por escala y unidad. Desmárcala para separar las curvas.
  **Norm.** ajusta cada traza a una escala de 0 a 1.
- **Barras** muestra una barra por vuelta para cada canal. **En el cursor**
  pasa de la media de la vuelta al último punto señalado. Hasta que
  señales un punto se muestra la media.
- **Dispersión XY** muestra un canal frente a otro. Marca primero el
  canal X y después el Y. También puedes buscar una señal en el editor
  y pulsar **Asignar a X** o **Asignar a Y**. El diagrama G-G de la
  pestaña Fuerzas compara la aceleración lateral con la longitudinal.

### 5.3. Elegir canales en el panel lateral

**Canales** agrupa las señales por tema. Marca una casilla para añadir
el canal a la gráfica activa o desmárcala para quitarlo. Si cierras el
panel, vuelve a abrirlo desde **Ver** en **Canales de telemetría**.

| Grupo | Qué contiene |
| --- | --- |
| **Piloto** | lo que hace el piloto: acelerador, freno, embrague, freno de mano, dirección y par en el volante |
| **Vehículo** | la velocidad que marca el velocímetro y la velocidad real sobre el suelo |
| **Motor** | revoluciones, marcha, combustible, turbo |
| **Chasis** | aceleración, velocidad, giro e inclinación del coche |
| **Suspensión** | por rueda: recorrido, carga, velocidad del amortiguador, ángulo de dirección |
| **Neumáticos** | por rueda: deslizamiento, fuerzas, temperatura, contacto con el suelo |
| **Derivados** | lo que calcula la aplicación: subviraje, transferencia de carga, uso de fricción y otros |
| **Circuito** | la pista en el punto donde está el coche: curvatura, pendiente, anchura, distancia a la línea de referencia |
| **Ayudas** | testigos del cuadro: control de tracción, ABS, limitador de boxes, intermitentes |
| **Vuelta** | tiempo y posición en la vuelta |
| **Contexto** | la sesión: coche, circuito, meteorología, tiempos de vuelta y parciales |

Busca por nombre, grupo, identificador del CSV o unidad. Puedes escribir
varias palabras sin tildes. *Disponibles* muestra los canales numéricos
de la vuelta de referencia y **Marcados** muestra los de la gráfica
activa. Puedes combinar los dos filtros. La búsqueda conserva las
casillas y el orden de los canales.

Un preajuste guarda la selección de canales de una sola gráfica. Elige
**Predeterminados**, **Círculo de fricción**, **Transferencia de carga**
o un preajuste tuyo para sustituir los canales de la gráfica activa.
En **Acciones** puedes usar **Guardar…** o **Eliminar** para gestionar
tus preajustes, **Desmarcar todo** para vaciar la selección y **Expandir**
o **Contraer** para mostrar u ocultar los grupos.

**Ayuda → Guía de canales…** (<kbd>F1</kbd>) explica cada canal: qué
mide, su unidad y cómo interpretarlo.

### 5.4. Leer las gráficas

- Elige **Distancia** para comparar la misma posición en metros desde
  la meta o **Tiempo** para comparar los segundos desde el inicio de
  cada archivo. El mapa y la altimetría siguen esa elección. La distancia
  es negativa entre la parrilla y la primera pasada por meta.
- Mueve el cursor sobre una gráfica o usa la reproducción del mapa.
  Al pie de **Canales** verás el valor de cada señal de la gráfica
  activa en la muestra más cercana. L1 es la referencia. Con tres o más
  vueltas puedes elegir cuál leer a su lado sin cambiar las curvas.
  Se conserva la última posición al salir de la gráfica. Un guion indica
  que falta el dato. La lectura mantiene sus unidades al normalizar.
- La rueda del ratón acerca y aleja a lo largo de la vuelta, y al
  arrastrar se desplaza la vista. Un doble clic en una gráfica vuelve a
  mostrar la vuelta entera, y **Restablecer zoom** lo hace en todas las
  gráficas de la pestaña. Con **Enlazar X** marcado, todas las gráficas
  de la pestaña se acercan y se desplazan a la vez.
- La franja bajo los botones identifica las vueltas como L1, L2, etc. En una
  fila con un solo canal, cada vuelta tiene su color. En una fila que
  comparten varios canales, cada canal tiene un color, que se indica en
  la línea que hay sobre la gráfica, y las vueltas se distinguen por el
  tipo de línea (continua, a trazos, de puntos), como muestra la franja.
  Las cuatro ruedas tienen siempre los mismos colores y se nombran FL,
  FR, RL, RR (delantera izquierda, delantera derecha, trasera izquierda,
  trasera derecha).
- Cada canal se dibuja en la unidad que lee un piloto (km/h, grados,
  tanto por ciento, g, kN, mm, °C), sea cual sea la unidad en que lo
  guarda el archivo, y su eje sigue una regla propia: un pedal va de 0 a
  100 %, una aceleración está centrada en el cero, una velocidad empieza
  en cero. El rango sale del grueso de la vuelta, así que un pico
  aislado (una rueda que patina un instante) se sale de la gráfica y no
  aplasta el resto. Las cuatro ruedas de una misma magnitud comparten
  escala en todas las gráficas, de modo que una delantera y una trasera
  se comparan de un vistazo. El eje no cambia al acercar la vista a lo
  largo de la vuelta.
- Un canal de sí o no (una rueda bloqueada, un testigo encendido) es una
  franja fina, rellena donde está activo, con un carril por vuelta.
- Con dos o más vueltas por distancia, **Δ tiempo** muestra u oculta
  la diferencia en segundos respecto a L1. Por encima de cero pierdes
  tiempo y por debajo lo ganas. La franja sigue el zoom y el cursor
  de las gráficas. Cuando las vueltas tienen los parciales de LFS, una línea
  amarilla a trazos muestra en ella la mejor vuelta teórica (el mejor
  sector de todas las vueltas, sector a sector) y unas líneas de puntos
  señalan los parciales.
- En un diagrama de dos aceleraciones (el diagrama G-G), los círculos
  marcan 0,5 g, 1 g y 1,5 g de aceleración total.

Una captura hecha sin el paquete completo de OutSim no tiene posición en
la pista: solo se puede dibujar por tiempo. Los canales que una vuelta
no tiene aparecen atenuados en el panel **Canales**.

### 5.5. Exportar

En **Análisis**, pulsa **PNG** junto a una gráfica para guardar su imagen o
**CSV** para guardar sus datos. En las gráficas por distancia o tiempo se
exporta el tramo visible. Los cuatro neumáticos se guardan juntos. El
diagrama g-g incluye los puntos de los dos ejes. La franja del delta
tiene sus propios botones junto a la leyenda de vueltas.

En **Canales de telemetría**, selecciona una gráfica. Si hay poco espacio,
los botones se acortan a **PNG** y **CSV** y conservan sus menús.

**Exportar PNG…** guarda una imagen. En la flecha del botón, elige
**Gráfica activa…** para guardar solo la selección o **Pestaña completa…**
para incluir todas las gráficas de esa pestaña, incluso en modo
**Solo gráfica**. El encabezado identifica el coche, el circuito, el
eje X y el tramo visible. La leyenda muestra el tiempo, el color y el
tipo de línea de cada vuelta. La descripción del archivo incluye los
datos del encabezado.

**Exportar CSV…** guarda los datos de la gráfica activa. En una gráfica
de líneas incluye cada muestra del tramo visible de cada vuelta. La
tabla conserva las unidades de pantalla (km/h, %, grados, g, kN). Las
líneas que empiezan por `#` identifican el coche, el circuito, las
vueltas y sus tiempos, la referencia, el eje X y el tramo. También
explican el significado, el signo y el origen de cada columna.

Con **Distancia** en el eje X, el menú del botón también permite exportar
una fila cada 5 m para la gráfica activa o para todas las gráficas de
líneas de la pestaña. Cada fila incluye la posición, el tiempo de vuelta,
la diferencia con la referencia y la media de cada canal en esos 5 m.
Un canal de sí o no vale 1 si estuvo activo en algún momento del tramo.
En Blackwood obtienes unas 660 filas por vuelta en vez de 11 000.

Puedes abrir los archivos en una hoja de cálculo o leerlos en Python con
`pandas.read_csv(ruta, comment="#")`.

## 6. La pestaña Amortiguadores

El encabezado destaca dónde cambia más el porcentaje de muestras de alta
velocidad entre A y B. Indica rueda, compresión o extensión y diferencia
en puntos porcentuales (B − A). El resultado depende del umbral elegido.

Un histograma de la velocidad del amortiguador por rueda, de la primera
vuelta de la selección, colocados como en el coche: las ruedas delanteras
arriba y las traseras abajo. La extensión (la suspensión se estira) queda
a la izquierda y la compresión, a la derecha; la altura de cada barra es
la parte de la vuelta que se ha pasado a esa velocidad. Los cuatro
histogramas tienen la misma escala, así que la altura de las barras se
puede comparar de una rueda a otra.

Las dos líneas a trazos separan la baja velocidad (el balanceo y el
cabeceo de la carrocería) de la alta (baches y pianos), y cada zona lleva
su nombre encima de la gráfica. **Umbral de baja velocidad** fija dónde:
25 mm/s si no lo cambias.

La barra rayada de cada extremo, separada de las demás, es la parte de la
vuelta pasada más allá del rango del histograma (a más de 200 mm/s), con
su cifra. No cuenta para la escala.

Bajo cada histograma, una tabla da, para la extensión y para la
compresión, la velocidad media y la parte de la vuelta pasada en baja y
en alta velocidad. El tiempo que el coche está parado no cuenta y se
indica aparte.

Con dos vueltas seleccionadas, la segunda se dibuja como un contorno
sobre la primera y la tabla muestra las dos, A y B, y la diferencia entre
ellas. La línea de arriba dice qué vuelta es A y cuál es B.

Sirve para ver si los lados izquierdo y derecho trabajan igual, si se
pasa demasiado tiempo en alta velocidad y cómo ha movido un cambio de
amortiguadores el reparto entre compresión y extensión.

## 7. La pestaña Sectores

Pulsa una vuelta en la tabla. La franja inferior identifica el sector en
el que más tiempo pierde frente al mejor parcial válido y qué porcentaje
representa sobre la suma de las pérdidas de esa vuelta.

Los tiempos de paso por los límites de los sectores se calculan por
interpolación. Por eso su suma puede diferir en milésimas del tiempo
registrado en Resumen y Tanda.

- Los recuadros de arriba dan la **Mejor suma**, la **Mejor teórica**
  (la suma del mejor tiempo de cada sector), el **Tiempo por ganar** (la
  diferencia entre las dos) y el mejor tiempo de cada sector con la
  vuelta que lo marcó.
- La línea que hay debajo dice cuántos sectores hay y de dónde salen
  (**Parciales de InSim** cuando LFS los ha dado; si no, tres partes
  iguales de la vuelta), y qué vueltas no cuentan para los mejores
  sectores.
- La tabla tiene una fila por vuelta, una columna por sector y otra con
  la **Suma de sectores**. Cada celda muestra el tiempo y, a su lado, la
  diferencia con el mejor de su columna. El mejor de cada columna va en
  verde y el peor, marcado levemente; la última fila es la mejor vuelta
  teórica. Haz clic en el título de una columna para ordenar por ella.
- La gráfica muestra el tiempo que cada vuelta perdió frente al mejor de
  cada sector, en segundos: un grupo de barras por vuelta y un color por
  sector, todos en la misma escala.

Solo las vueltas lanzadas completas compiten por los mejores sectores.
Una vuelta que empezó en la parrilla se muestra atenuada, con sus barras
en contorno y la indicación de que no cuenta; una vuelta parcial no se
muestra.

## 8. La pestaña Tanda

En **Leer vuelta**, compara el tiempo con el de la mejor vuelta válida.
La diferencia con la anterior solo aparece si son consecutivas en la
misma sesión. Dos vueltas solo permiten medir un cambio de ritmo.

Selecciona las vueltas de una tanda. Con **Leer vuelta** puedes ver
una vuelta en todas las gráficas a la vez. La línea vertical y las
cifras junto a cada título corresponden a esa vuelta. Elige **Todas las
vueltas** para volver a la vista general.

Los recuadros de arriba dan el número de vueltas con el coche y el
circuito, la mejor vuelta y la media, lo regulares que han sido (la
desviación típica de las vueltas que entran en la media), la mejor vuelta
teórica y la diferencia con ella, cuánto se pierde o se gana de una
vuelta a la siguiente, el combustible gastado por vuelta y las vueltas
que quedan en el depósito (en ámbar por debajo de dos vueltas y en rojo
por debajo de una), la velocidad punta y las aceleraciones máximas.
Debajo, una línea nombra las vueltas que no entran en las medias y las
que tienen parada en boxes.

Siguen ocho gráficas, con un punto por vuelta y el número de vuelta en el
eje inferior:

1. **Tiempos por vuelta**: puntos unidos por una línea, en un eje
   ajustado a los tiempos, con la mejor vuelta como línea a trazos. Una
   vuelta que no entra en las medias va hueca; si se sale del eje, es una
   flecha en su borde con su tiempo.
2. **Combustible restante al final de la vuelta**: porcentaje del
   depósito.
3. **Combustible gastado por vuelta**: porcentaje del depósito, en su
   propia escala.
4. **Temperatura de neumáticos al final de la vuelta**: una línea por rueda.
5. **Carga vertical máxima (suspensión)**: la carga más alta de cada
   rueda.
6. **Uso de fricción p95 (saturación del círculo)**: cuánto se acercó
   cada neumático a su límite; la línea a trazos es el límite.
7. **Índice de agarre (por rueda)**.
8. **Trabajo de amortiguadores — velocidad RMS del vástago**.

Los colores de las cuatro ruedas están en la línea que hay sobre las
gráficas (**Ruedas**), que no se mueve al desplazarlas. Una gráfica para
la que las vueltas no tienen datos no se muestra.

Las vueltas se muestran en el orden en que se dieron. Los archivos de
sesión, las vueltas parciales y las que empezaron en la parrilla no
entran en las medias.

## 9. La barra de captura

La franja que hay bajo los menús graba en el espacio de trabajo lo que
envía LFS y te dice cómo está el enlace con LFS. Está a la vista sea cual
sea la pestaña abierta.

### 9.1. Capturar

1. Pulsa **● CAPTURAR**. Puedes hacerlo en los menús de LFS, en el
   garaje o en pista.
2. La captura espera a LFS y, después, a que el coche se mueva. A partir
   de ahí graba, y en el botón se lee **■ DETENER**.
3. Pulsa **■ DETENER** cuando termines. Los archivos se cierran y la
   captura acaba.

El botón queda atenuado un momento después de cada pulsación, mientras
la captura arranca o se detiene. La línea que hay bajo la luz dice qué
está haciendo la captura, y un error permanece ahí hasta que vuelvas a
pulsar el botón. Una vez iniciada una captura, **Vueltas grabadas**
cuenta las vueltas escritas, y el número que le sigue, las muestras
tomadas.

LFS solo envía la telemetría del coche mientras lo ves desde la vista
del piloto o desde una vista personalizada. Desde una vista exterior
(pulsa V en LFS para cambiarla) la captura se queda esperando y no se
graba nada.

### 9.2. La luz

Una luz y una línea de texto, junto al botón, indican cómo está el
enlace con LFS. Funcionan también sin captura: la aplicación busca LFS
por su cuenta cada dos segundos.

| Luz | Qué significa |
| --- | --- |
| gris | LFS no está abierto |
| ámbar | LFS está abierto e InSim está cerrado: el texto dice qué escribir en LFS (`/insim 29999`, con el puerto de los ajustes de captura). También mientras una captura espera a LFS, o lo ha perdido y está volviendo a conectar |
| verde | conectado: el texto indica la versión de LFS, el circuito, el coche en pantalla y la vista. Desde una vista exterior avisa de que LFS no envía telemetría desde ahí |
| roja | hay una captura grabando |

Una captura iniciada con **Solo overlay (sin grabar CSV)** deja la luz
en verde: no se está grabando nada.

Para mirar, la aplicación mantiene una conexión propia con LFS, aparte
de la de la captura, con el nombre `RaceEngineer UI`. Solo escucha y
pide a LFS su estado; nunca le envía una orden. Si LFS se ejecuta en
otro ordenador, la aplicación no puede saber si está abierto: la luz
está en ámbar y el texto dice que no se puede conectar con InSim.

### 9.3. Ajustes de captura

**Ajustes…**, en la barra, abre las opciones de la captura; también
**Herramientas → Ajustes de captura…**. Se recuerdan, y lo que cambies
se usa en la siguiente captura.

| Campo | Qué poner |
| --- | --- |
| **Nombre base del archivo** | el comienzo del nombre de los archivos (`stint` si no lo cambias) |
| **Host de InSim** | `127.0.0.1` cuando LFS está en este equipo |
| **Puerto de InSim** | 29999, salvo que hayas usado otro número en `/insim` |
| **Puerto de OutSim**, **Puerto de OutGauge** | 30000 y 30001, salvo que los hayas cambiado en LFS |
| **Solo overlay (sin grabar CSV)** | márcalo para alimentar el overlay sin grabar nada |

**Compartir con otros programas.** LFS envía su telemetría a un solo
puerto, y solo un programa puede escuchar en él. Para usar otro programa
a la vez, la captura reenvía lo que recibe mientras está en marcha:

| Campo | Qué hace |
| --- | --- |
| **Crew Chief** | envía una copia de OutSim al puerto 30000, donde escucha Crew Chief |
| **SimHub** | envía una copia de OutSim al puerto 63393 y de OutGauge al puerto 63392, donde escucha SimHub |
| **Enviar OutSim también a:**, **Enviar OutGauge también a:** | otros programas: un puerto (`4445`), o un host y un puerto para otro equipo (`192.168.1.20:30000`), separados por comas |

Crew Chief usa el puerto predeterminado de OutSim. Al marcarlo, la
captura pasa al puerto 30002. Cierra LFS, abre **Herramientas → Configurar
LFS…** y copia las líneas actualizadas en `cfg.txt` como en la sección
2.1. Comprueba que ahora figura `OutSim Port 30002`.

Deja desactivada la configuración automática de LFS en SimHub. Si la
activas, LFS enviará los datos solo a SimHub. Los otros programas reciben
la telemetría mientras haya una captura en marcha. Para eso basta con
**Solo overlay (sin grabar CSV)**.

### 9.4. El registro de captura

**Ver → Registro de captura** abre un panel con los mensajes de la
captura. Está oculto hasta que lo pidas, y es donde mirar cuando una
captura falla sin decir por qué.

### 9.5. Los archivos de una captura

Cada captura tiene su propia carpeta dentro del espacio de trabajo, con
la raíz del nombre, la fecha y la hora. Contiene:

- el archivo de la sesión entera;
- un archivo por vuelta, con el coche, el circuito y el número de vuelta
  en el nombre. El archivo con el número 00 es el tramo desde donde
  empezaste hasta la primera vez que cruzas la línea de meta: la vuelta
  de salida de boxes, o la primera vuelta de una carrera desde la
  parrilla. También se conserva la vuelta que queda a medias al pulsar
  **■ DETENER**. El panel **Capturas** las señala con **(parcial)** o
  **(salida)**.

Los archivos se escriben mientras conduces, de modo que una captura que
termina mal conserva lo que llevaba grabado. Las vueltas se cortan en la
línea de meta y cada una lleva el tiempo que le dio LFS.

Si LFS se cierra o se reinicia durante una captura, la captura vuelve a
conectar por sí sola.

## 10. La pestaña Overlay

En **Overlay** puedes preparar las ventanas que verás sobre el juego
sin iniciar una captura. Para recibir datos en directo, pulsa
**● CAPTURAR** en la barra superior. Si prefieres conducir sin guardar
vueltas, marca antes **Solo overlay (sin grabar CSV)** en **Ajustes de
captura…**.

El overlay usa Oxanium para las cifras grandes y Segoe UI para las
etiquetas, las unidades, los tiempos de vuelta y la clasificación.
Oxanium viene con la aplicación. La misma combinación se usa en RV.
Si no se puede cargar Oxanium, las cifras también usan Segoe UI.

### 10.1. Módulos

En **Capas**, a la izquierda, los módulos se agrupan en **Tiempos**,
**Coche** y **Carrera**. El contador indica cuántas capas tienes
marcadas del total disponible.

- Pulsa el nombre de una capa para ver a la derecha su descripción,
  la **Vista previa con datos de ejemplo** y sus ajustes. Puedes
  probarlos sin abrir la ventana sobre el juego.
- Marca la casilla junto al nombre para mostrar la capa y desmárcala
  para ocultarla. **Desmarcar todos** oculta todas las capas y conserva
  los ajustes de cada una.
- Studio guarda los cambios automáticamente. Al volver a abrir la
  aplicación, recuperas las capas que dejaste marcadas con su
  posición, tamaño y opacidad.

**Tiempos**

| Módulo | Qué muestra |
| --- | --- |
| **Barra de delta** | el tiempo que ganas o pierdes respecto a tu mejor vuelta de esta captura, en este punto de la pista: el número en segundos (`−0.4`, `+1.2`) sobre una barra que crece desde su marca central, hacia la izquierda en verde mientras ganas y hacia la derecha en rojo mientras pierdes. Los extremos de la barra son su fondo de escala; una punta de flecha en un extremo indica que la diferencia es mayor |
| **Delta de velocidad** | la misma barra para la velocidad: cuántos km/h más rápido (verde, hacia la derecha) o más lento (rojo, hacia la izquierda) vas ahora que en tu mejor vuelta en este punto |
| **Información de sesión** | el tipo de sesión, tu posición y tu vuelta, la vuelta actual, la última y la mejor, el delta, las diferencias con el de delante y el de detrás, y la clasificación: una fila por coche con su vuelta, su última vuelta (la mejor, fuera de carrera), la diferencia con el líder, el intervalo con el coche que lo precede y sus paradas en boxes. Si la carrera tiene un número fijo de vueltas, en la cabecera ves la actual y el total, por ejemplo 9/20. Una marca celeste destaca tu fila. La posición, la vuelta y el delta mantienen su sitio también en la vista compacta. |
| **Diferencia delante**, **Diferencia detrás** | los segundos hasta el coche que va delante de ti y hasta el que va detrás en la clasificación, con su posición y la distancia en metros |

**Coche**

| Módulo | Qué muestra |
| --- | --- |
| **Marcha** | Las marchas hacia delante aparecen en blanco, el punto muerto (N) en celeste y la marcha atrás (R) en amarillo. |
| **Barra de RPM** | Muestra las revoluciones en cifras y en una barra con marcas cada 1000 rpm. El aviso de cambio aparece al llegar al 84 % de la línea roja configurada, con una flecha hacia arriba sobre fondo amarillo. A partir del 95 % verás dos flechas sobre fondo rojo. |
| **Velocidad** | la velocidad en km/h |
| **Combustible %** | Porcentaje de combustible y barra con marcas cada cuarto de depósito. El amarillo avisa de que queda poco y el rojo de que está a punto de acabarse. |
| **Vueltas de combustible** | La autonomía indica cuántas vueltas puedes dar al consumo actual. En una carrera a un número fijo de vueltas, «En meta» indica cuánto sobraría (`+0.9`) o faltaría (`−0.4`) en vueltas. Si hay una estimación, el color de aviso se aplica al margen. |
| **Agarre** | El porcentaje indica el agarre que le queda a cada neumático. El número pasa de verde a amarillo al acercarse al límite, a naranja al superarlo y a rojo si lo supera ampliamente. Hay tres pilotos por rueda. Arriba, un candado fucsia indica bloqueo. En el centro, una flecha circular blanca indica patinaje. Abajo, una doble flecha turquesa indica deslizamiento lateral. Pueden encenderse varios a la vez. |
| **Medidor de g** | un punto que se mueve con la frenada, la aceleración y el paso por curva sobre una esfera con un anillo cada medio g: verde por debajo de medio g, amarillo a partir de ahí y naranja desde 1 g. El número es el total, en g |

**Carrera**

| Módulo | Qué muestra |
| --- | --- |
| **Banderas** | Solo ves las banderas activas, la azul a la izquierda y la amarilla a la derecha. Pueden aparecer las dos a la vez. La capa se oculta al retirarse la última o si se pierde la señal, también en RV. |
| **Tráfico en pista** | Tu fila celeste queda fija en el centro. Arriba ves los dos coches más cercanos por delante y abajo los dos más cercanos por detrás. Los más próximos quedan junto a tu fila. A la izquierda ves los metros estimados siguiendo el trazado, incluso al cruzar la meta. A la derecha ves el puesto en carrera. Se incluyen los doblados y se excluyen los coches en boxes. Se necesita un trazado reconocido y una captura con posición de InSim. |
| **Limitador de boxes** | Con la capa marcada, aparece solo cuando InSim sitúa al coche observado en la calle de boxes y se oculta al salir. Ves la velocidad, el límite y la diferencia, incluso con el limitador apagado. Si lo activas, parpadean los pilotos laterales. El verde indica que vas al menos 1 km/h por debajo del límite, el rojo que lo superas en más de 1 km/h y el amarillo cubre el resto. Si se pierde la señal, la capa se oculta también en RV. |
| **Radar** | Ves los coches en los 360° a tu alrededor, dentro del alcance actual. Tu coche es celeste y apunta hacia arriba. El morro y las lunas de cada rival indican su orientación. Los anillos marcan las distancias a las que cambia de color. Un piloto amarillo partido indica que hay un coche cerca por ese lado. Una barra roja continua indica que ya está en paralelo contigo. |

En el radar, la altura del piloto lateral indica si el otro coche va
más adelantado o más retrasado. Los coches justo anterior y posterior
en la clasificación llevan un contorno blanco. Si quedan fuera del
radar, las flechas de la derecha indican la distancia al de delante
arriba y al de detrás abajo. Abajo a la izquierda aparece el alcance
actual. Al acercarse otro coche, el radar
reduce el alcance a la mitad y después a un tercio para mostrarlo
con más detalle.

En los indicadores de tiempo y agarre, el verde indica que ganas
tiempo o que te queda agarre. El amarillo avisa de que te acercas al
límite y el naranja, de que lo has superado. El rojo puede indicar
pérdida de tiempo, un exceso de deslizamiento o que apenas queda
combustible. El azul se reserva para la bandera azul.

### 10.2. Colocar las ventanas

- La primera vez que activas una capa, los módulos de tiempos aparecen
  a la izquierda, los del coche abajo y los de carrera a la derecha.
- Arrastra la ventana sobre el juego para moverla. Arrastra la esquina
  inferior derecha para cambiar su tamaño. El contenido se adapta al
  espacio disponible.
- Al pie de **Overlay** siempre tienes a mano **Bloquear el overlay
  (los clics pasan al juego)**. Actívalo al terminar de colocar las
  ventanas para que los clics lleguen a LFS. Desactívalo para moverlas
  o cambiar su tamaño. Las ventanas dejan el control del teclado a LFS.

Si dejan de llegar datos durante aproximadamente un segundo y medio,
las ventanas se atenúan y muestran **SIN DATOS**. Cuando el coche está
parado y sigue enviando datos, la velocidad se muestra como `0` km/h.

### 10.3. Ajustes

Selecciona el nombre de la capa que quieras ajustar. En **Opacidad del
fondo**, mueve el deslizador o escribe un porcentaje entre el 20 % y el
100 %. Las cifras se mantienen opacas y, con el fondo tenue, llevan un
borde oscuro para facilitar la lectura. **Tamaño original** devuelve
a la ventana su tamaño inicial, incluso si está oculta.

Algunas capas también tienen ajustes propios.

- En **Radar**, **Escala** fija el alcance en metros. **Rojo**,
  **Amarillo** y **Blanco** determinan las distancias de los anillos
  y el color de los coches. Los pilotos laterales dependen de la
  posición de los coches y funcionan con independencia de los anillos.
- En **Barra de delta**, **Fondo de escala (±)** fija la diferencia
  que llena la barra. El valor inicial es de 2000 ms.
- En **Barra de RPM**, **Línea roja** fija el extremo de la barra y
  sirve de referencia para los avisos de cambio. El valor inicial es
  de 8000 rpm.
- En **Medidor de g**, **Fondo de escala** fija la aceleración en el
  borde del círculo. El valor inicial es de 2 g.
- En **Limitador de boxes**, **Límite de velocidad** indica al overlay
  con qué límite comparar tu velocidad. El valor inicial es de 80 km/h.
- En **Información de sesión**, **Disposición compacta** oculta la
  clasificación. También puedes alternar entre las dos disposiciones
  con un doble clic en la ventana de sesión desbloqueada.

### 10.4. LFS a pantalla completa

Pulsa **Pantalla y RV** debajo de la lista de capas. En
**Compatibilidad de pantalla**, **Modo de ventana sin bordes** ayuda a
mantener visibles las ventanas sobre LFS. Viene activado de forma
predeterminada.

En pantalla completa exclusiva, Windows impide que se vean las capas
sobre el juego. Usa LFS en ventana o, con LFS cerrado, pon
`Full screen window 1` en su `cfg.txt`. Esta limitación del escritorio
no afecta al visor de RV.

## 11. Duplicar el overlay en RV

Conecta el visor y abre SteamVR. En **Overlay**, pulsa **Pantalla y RV**
y marca **Duplicar en SteamVR**. Las capas que tengas marcadas también
aparecerán en el visor. Al desmarcar una capa desaparece de ambos sitios.

- Cada panel muestra los mismos datos que en el escritorio. Tiene una
  posición fija a unos 1,5 m por delante del asiento y se queda ahí al
  girar la cabeza. El tamaño, la posición y la opacidad del escritorio
  solo se aplican al monitor.
- Para centrar los paneles, mira al frente desde el habitáculo y recentra
  la vista en SteamVR o en LFS.
- Bajo la casilla puedes comprobar el estado de la conexión, qué visor
  está conectado y si SteamVR está mostrando LFS.
- Si SteamVR no está disponible, la casilla se desmarca y aparece el
  motivo. Si cierras SteamVR, vuelve a marcarla cuando lo abras de nuevo.

Si ves **SIN DATOS** en el visor, comprueba que la captura esté en
marcha y reciba datos de LFS.

## 12. La pestaña Observador

La pestaña separa el acceso a la página del estado de la sesión.
Puedes usarla en carrera, clasificación y práctica.

1. Marca **Activar página del observador**. Cuando aparezca **Disponible**,
   pulsa **Abrir en el navegador** para verla en este equipo.
2. Para verla en un teléfono, una tableta u otro ordenador, marca
   **Permitir el acceso desde mi red local**. Cualquier dispositivo de
   esa red podrá abrir la página. Windows puede pedir permiso.
3. Pulsa **Copiar dirección** y abre el enlace en el otro dispositivo.
   Si el equipo tiene varias direcciones, **Copiar direcciones** copia
   una por línea. Elige la de la red que comparten los dos equipos.
4. Inicia una captura para ver los tiempos. Puedes usar el modo Solo
   overlay. La pestaña distingue la vuelta del piloto de la del líder.
   Debajo de la última vuelta ves la diferencia con la mejor del piloto.
   Debajo de su mejor vuelta ves cuánto le separa de la vuelta rápida
   de la sesión.

Si se interrumpe la telemetría, **Datos en pausa** indica que el navegador
conserva la última actualización. La página es de solo lectura y no envía
órdenes a LFS. Las dos casillas conservan su estado al reiniciar.
El piloto observado se distingue por el color celeste en la tabla y el mapa.

| Parte de la página | Qué muestra |
| --- | --- |
| La línea de arriba | El circuito, el tipo de sesión, la vuelta de la carrera con una barra de cuánto va hecho, la vuelta rápida y de quién es, y la bandera de la pista: libre, amarilla (con el nombre del coche que va lento o está parado donde es un peligro) o a cuadros cuando la carrera ya tiene ganador. |
| Posiciones | La clasificación. En carrera, por posición, con la diferencia con el líder y con el coche de delante, la última vuelta, la mejor y las paradas en boxes; en práctica y clasificación, por mejor vuelta. Durante unos segundos una flecha verde marca al coche que ha ganado una plaza y una roja al que la ha perdido. Una última vuelta en verde fue la mejor de ese coche; en morado, la mejor de la sesión. En una pantalla ancha cada coche tiene además, tras su última vuelta, el tiempo de cada sector de esa vuelta (S1, S2, S3…), con los mismos colores: verde para el mejor tiempo de ese coche en el sector, morado para el mejor que ha hecho nadie en él. Una banderita tras un nombre es la bandera que se le está mostrando a ese coche, o la de cuadros si ya ha terminado. |
| Piloto observado | El puesto, la vuelta del piloto y la diferencia con el líder en carrera o con el mejor tiempo en clasificación y práctica. También ves la marcha, velocidad, revoluciones, pedales, combustible, tiempos y sectores de la última vuelta. Una diferencia negativa por vuelta con el coche de delante o de detrás indica que los dos se están acercando. |
| Circuito | El circuito con todos los coches, numerados por posición. El tuyo es celeste, un coche en boxes es gris y el dueño de la vuelta rápida lleva un aro morado. Un coche al que se le muestra bandera azul se pone azul y lleva una banderita azul; un coche por el que hay bandera amarilla lleva un aro amarillo alrededor y una banderita amarilla. |

El combustible se expresa en porcentaje y en vueltas de autonomía.
En una carrera a un número fijo de vueltas, si el piloto sigue en la
vuelta del líder, también puedes ver el margen estimado al llegar a meta.
Por ejemplo, «Meta ≈ +1,2 v» indica que sobraría combustible para unas
1,2 vueltas. Un signo negativo indica cuánto faltaría al consumo actual.
El margen desaparece si se pierde la señal o si el piloto ya ha terminado.

Conviene saber:

- La página no tiene contraseña: quien esté en tu red y tenga la
  dirección puede verla. Muestra la sesión y nada más de tu ordenador.
  En una red de la que no te fíes, deja sin marcar la segunda casilla.
- No se puede abrir desde fuera de tu red.
- El puerto es el 8765. Si lo tiene otro programa, la aplicación toma
  uno libre y lo muestra en la dirección.
- Cuando la captura se detiene, la página conserva la última imagen y
  dice que está esperando; cuando se cierra Studio, dice que no hay
  señal.
- Los sectores son los que cronometra LFS: un circuito con dos líneas
  de parcial tiene tres. Una vuelta de la que LFS no dio todos los
  parciales no muestra ninguno, y un circuito sin líneas de parcial no
  tiene columnas de sector. En un móvil, y en una ventana demasiado
  estrecha para ellas, la tabla las omite: los tuyos están siempre en tu
  panel.
- Lo que una diferencia ha cambiado en una vuelta se lee cada vez que
  cruzas la meta, así que hacen falta dos vueltas de la carrera frente
  al mismo coche para que aparezca, y empieza de nuevo cuando ese coche
  es otro.

## 13. Los demás paneles

### 13.1. Mapa del circuito

El circuito visto desde arriba, ajustado a la pista, con un punto donde
está el cursor de las gráficas. Una barra en una esquina da la escala.
La rueda del ratón acerca y aleja, al arrastrar se desplaza el mapa y un
doble clic vuelve a encajar el circuito.

Tres vueltas dibujadas sobre un circuito con tres colores son una sola
línea: a ese tamaño se diferencian en un píxel. Por eso el mapa pinta
una vuelta con un dato, como una línea ancha, y dibuja las demás vueltas
seleccionadas como líneas finas y grises por debajo. **Color según**
elige el dato:

- **Vuelta**: cada vuelta con su color, el que tiene en las gráficas. Es
  lo que se ve con una sola vuelta.
- **Tiempo ganado / perdido**: dónde gana tiempo (verde) o lo pierde
  (rojo) la vuelta pintada frente a la de referencia, que es la primera
  que seleccionaste; gris donde van igual. Necesita dos vueltas, y es lo
  que muestra el mapa en cuanto seleccionas dos. Los números son
  segundos cada 100 m: 0,3 son tres décimas perdidas en una curva de
  100 m.
- **Velocidad**: más oscuro donde el coche va despacio, más claro donde
  va deprisa.
- **Acelerador / freno**: verde con el acelerador, rojo con el freno,
  gris sin pisar ninguno; cuanto más intenso el color, más pedal.
- **Estado de los neumáticos**: la rueda que peor va en cada punto, con
  los cuatro colores de **Agarre** en el overlay (sección
  10.1): con agarre de sobra, cerca del límite, pasado el límite y muy
  pasado.

La escala de colores queda debajo del mapa. Las líneas continuas son
las vueltas seleccionadas. Al comparar varias, **Vuelta grabada**
permite destacar una. Si eliges una curva en Resumen con el eje en
distancia, el mapa amplía ese tramo. Haz doble clic o pulsa **Ajustar**
para volver a ver el circuito completo.

**Capas** activa o desactiva lo que se dibuja además de las vueltas, y
el mapa lo recuerda:

- **Imagen aérea**: la imagen del circuito, debajo de todo lo demás.
  **Opacidad** fija su intensidad y **Calibrar mapa…** la desplaza o la
  escala si no coincide con las vueltas.
- **Bordes de la pista** dibuja ambos lados de la calzada a partir de
  un archivo local. Por ejemplo, copia `BL1.pth` en la subcarpeta `smx`
  de tu carpeta de datos (sección 16).
- **Números de las curvas**: las curvas, contadas desde la meta, con el
  número junto a la pista por el exterior de la curva. Una curva que
  apenas hace girar el coche no se cuenta. Los mismos números recorren
  el borde superior del panel **Altimetría**.
- **Meta y sectores**: una barra corta que cruza la pista en la línea de
  meta y en cada línea de sector (S1, S2).
- **Trazada teórica** dibuja una guía blanca discontinua calculada a
  partir de la geometría del circuito. Es independiente de la vuelta
  grabada que uses como referencia.

La aplicación solo busca archivos opcionales en tu carpeta de datos.
Las capas sin datos aparecen atenuadas. La trazada teórica utiliza las
tablas de circuitos incluidas en la aplicación.

La barra que hay bajo el mapa reproduce la primera vuelta de la
selección: reproducir y pausar, parar, más lento, más rápido, saltar al
principio o al final, y un control deslizante para ir a cualquier
momento. El cursor de todas las gráficas la sigue, y las demás vueltas
seleccionadas avanzan a su lado como puntos. **Bucle** vuelve a empezar
al llegar al final.

### 13.2. Altimetría

La altura de la pista a lo largo de la vuelta, en metros, como un único
perfil con un punto en el cursor. Es el perfil del propio circuito: las
vueltas seleccionadas no se dibujan una a una, porque todas suben las
mismas cuestas y sus líneas coinciden al centímetro.

- Los números del borde superior son las curvas, las mismas que en el
  mapa del circuito. Las líneas a trazos son la meta y las de puntos,
  las líneas de sector.
- Unos triángulos naranjas señalan los cambios de rasante, donde se ven
  menos de 60 m de pista. La línea que hay sobre la gráfica lo indica
  mientras haya alguno.
- La rueda del ratón acerca y aleja, y al arrastrar se desplaza la
  vista; un doble clic vuelve a mostrar el perfil entero.

Para ver el terreno, copia la malla `.smx` del entorno en la subcarpeta
`smx` de tu carpeta de datos (sección 16). El panel añade una banda gris
con las alturas del terreno cercano, una franja coloreada según la
superficie y un eje independiente para el peralte. El perfil de altura
funciona sin la malla.

## 14. Los menús

### 14.1. Archivo

- **Abrir espacio de trabajo…** (<kbd>Ctrl</kbd>+<kbd>O</kbd>): elige la
  carpeta de tus capturas.
- **Actualizar capturas** (<kbd>F5</kbd>): vuelve a leer la carpeta.
- **Vaciar caché de vueltas**: borra la caché de vueltas e indica cuánto
  espacio se ha liberado. La caché guarda los canales ya calculados de
  cada vuelta para que abrirla de nuevo sea rápido; al borrarla no se
  pierde nada, y la siguiente vez que abras cada vuelta tardará un poco
  más.
- **Importar RAF…**: importa una vuelta de una repetición de LFS (véase
  más abajo).
- **Salir** (<kbd>Ctrl</kbd>+<kbd>Q</kbd>).

Para analizar una vuelta de una repetición, tuya o de otro piloto:
reproduce la repetición en LFS y, durante la vuelta anterior a la que te
interesa, pulsa <kbd>Esc</kbd> y elige «Output lap data». LFS escribe la
vuelta siguiente, de meta a meta, en `data\raf` dentro de su carpeta.
Copia el RAF fuera de LFS y elige esa copia en **Importar RAF…**.
Studio crea una vuelta en una carpeta nueva del espacio de trabajo.
Aparece en el panel **Capturas** como **Importada**. Una ventana muestra
el progreso, con un botón **Cancelar**.
Una vuelta así no tiene combustible, temperaturas, testigos del cuadro,
par en el volante ni deslizamiento de los neumáticos: esos canales
quedan vacíos.

### 14.2. Ver

Una entrada por panel, para mostrarlo u ocultarlo; **Restablecer
disposición**; e **Idioma**.

### 14.3. Herramientas

- **Ajustes de captura…**: las opciones de la captura (sección 9.3).
- **Configurar LFS…** muestra las líneas para `cfg.txt` y el comando de
  InSim que tienes que copiar (sección 2).

### 14.4. Ayuda

- **Guía de canales…** (<kbd>F1</kbd>): qué mide cada canal y cómo
  interpretarlo.
- **Manual de usuario…** (<kbd>Mayús</kbd>+<kbd>F1</kbd>): este manual.
- **Acerca de**: la versión que estás usando.

## 15. Datos del coche

Algunos canales (transferencia de carga, uso de fricción, equilibrio)
necesitan unos pocos datos del coche: masa con piloto, batalla, anchos
de vía, altura del centro de gravedad, reparto de pesos, ruedas motrices
y agarre de los neumáticos. Las gráficas de lo que envía LFS, la
comparación de vueltas y los sectores no dependen de ellos.

Los datos salen de cuatro sitios, en este orden. Cada uno sustituye solo
los valores que tiene; el resto sigue viniendo del anterior.

1. La tabla interna de la aplicación, con los 20 coches de LFS. La masa
   es la publicada en lfs.net más un piloto de 70 kg; la geometría y el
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

## 16. Dónde están tus datos

Tus capturas están en el espacio de trabajo: `Documentos\LFS Race
Engineer`, salvo que hayas elegido otra carpeta.

Todo lo demás que la aplicación guarda para ti está en una sola carpeta,
`%LOCALAPPDATA%\LFS Race Engineer` (pega ese texto en la barra de
direcciones del explorador de archivos):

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

También puedes crear una carpeta `tracks` para tus imágenes de los
circuitos (por ejemplo, `BL.png`) y otra `racing_lines` para sus tablas.
Las actualizaciones respetan tu carpeta de datos.

Si ocurre algo inesperado, un mensaje indica el archivo de registro.
Adjúntalo cuando informes de un problema.

## 17. Una forma de trabajar

1. Configura OutSim y OutGauge una vez y activa InSim cada vez que
   abras LFS (sección 2).
2. Elige un espacio de trabajo para el coche o la temporada
   (<kbd>Ctrl</kbd>+<kbd>O</kbd>).
3. Pulsa **● CAPTURAR**, da tus vueltas y pulsa **■ DETENER**.
4. En **Capturas**, haz clic primero en tu mejor vuelta y marca las
   casillas de las vueltas que quieras comparar.
5. Recorre **Neumáticos**, **Balance**, **Frenos**, **Suspensión** y
   **Motor** para comparar las vueltas. Para seguir otra señal, abre
   **Vista en blanco** en **Canales de telemetría**, marca los canales
   que te interesen y guarda tu vista.
6. Mira **Sectores** para ver dónde está el tiempo y **Tanda** para ver
   cómo ha evolucionado la tanda.
7. Para una carrera sin grabar, marca **Solo overlay (sin grabar CSV)**
   en **Ajustes de captura…** antes de pulsar **● CAPTURAR**, y elige
   tus módulos en **Overlay**.

## 18. Cuando algo no funciona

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
| Las ventanas del overlay no se ven sobre LFS | LFS se ejecuta a pantalla completa exclusiva | Consulta la sección 10.4. |
| El overlay muestra **SIN DATOS** | No hay ninguna captura en marcha | Pulsa **● CAPTURAR** en la barra de captura. |
| El mapa no tiene imagen o no tiene trazada teórica | El circuito no es uno de los que trae la aplicación | Las vueltas se dibujan igualmente. Puedes añadir tu propia imagen (sección 16). |
| La altimetría dice que el terreno está desactivado | Falta la malla o no se puede leer | Comprueba el archivo `.smx` en tu carpeta de datos (sección 13.2). El perfil de altura sigue disponible. |
| La transferencia de carga o el uso de fricción no cuadran en un mod | La aplicación no conoce el coche | Consulta la sección 15. |

## 19. Limitaciones que conviene conocer

- La conexión con LFS y el espejo de VR se prueban con sustitutos de LFS
  y de SteamVR, no con todas las versiones del juego ni con todos los
  visores. Si algo no coincide con lo que ves en LFS, comunícalo
  adjuntando el registro.
- La lectura del archivo de datos del coche que exporta LFS no se ha
  comprobado con un archivo generado por un LFS real.
- La trazada teórica se estima según la anchura y la curvatura de la
  carretera. No tiene en cuenta el coche, los neumáticos ni el tráfico.
- Las imágenes de los circuitos proceden del mapa del propio LFS y se
  incluyen a la espera del permiso de sus desarrolladores.
