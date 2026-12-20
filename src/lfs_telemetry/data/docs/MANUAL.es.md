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

LFS no envía telemetría hasta que se le pide. Esto se hace una sola vez.

### 2.1. OutSim y OutGauge

1. Cierra LFS. Al salir reescribe su archivo de configuración, así que
   un cambio hecho con LFS abierto se perdería; por eso la aplicación se
   niega a hacerlo.
2. Abre **Herramientas → Configurar LFS…**
3. **Carpeta de LFS** muestra la carpeta que la aplicación ha encontrado
   (por ejemplo, `C:\LFS`). Si está vacía o no es la correcta, pulsa
   **Examinar…** y elige la carpeta que contiene `LFS.exe` y `cfg.txt`.
4. Pulsa **Parchear cfg.txt automáticamente**.

La aplicación escribe en `cfg.txt` las entradas de OutSim y OutGauge,
deja el resto del archivo como estaba y guarda el archivo anterior como
`cfg.txt.bak`. Un mensaje enumera lo que ha cambiado.

Si prefieres hacerlo a mano, **Copiar fragmento** copia las líneas que
hay que pegar al final de `cfg.txt`.

### 2.2. InSim, dentro de LFS

InSim no se puede activar desde `cfg.txt`. Elige una de estas formas:

- En el mismo cuadro, marca **Abrir InSim cada vez que se inicie LFS**.
  La aplicación añade la línea `/insim 29999` al
  guion que LFS ejecuta al arrancar (`data\script\autoexec.lfs`, que
  antes guarda como `autoexec.lfs.bak`), e InSim queda activado siempre
  desde el siguiente arranque de LFS. Desmárcala para quitar la línea.
- O cada vez que abras LFS, pulsa <kbd>T</kbd>, escribe `/insim 29999`
  y pulsa Intro.
- O arranca LFS con `/insim=29999` (añádelo al acceso directo que uses).

### 2.3. Puertos

| Servicio | Puerto | Qué transporta |
| --- | --- | --- |
| OutSim | 30000 (UDP) | el coche: posición, velocidad, aceleración y, rueda a rueda, carga, deslizamiento, suspensión y temperatura |
| OutGauge | 30001 (UDP) | el cuadro de instrumentos: revoluciones, marcha, combustible, testigos |
| InSim | 29999 (TCP) | la carrera: vueltas, parciales, posiciones, banderas, paradas en boxes, los demás coches |

Todo se queda en este equipo: LFS envía a `127.0.0.1` y la aplicación
solo escucha ahí. Si cambias un puerto en **Herramientas → Ajustes de
captura…**, vuelve a abrir **Configurar LFS…** y escribirá los puertos
que hayas elegido.

Si LFS se ejecuta en otro ordenador, escribe la dirección de ese
ordenador en **Host de InSim**, en ese mismo cuadro de diálogo, y pon en
su `cfg.txt` la dirección de este en `OutSim IP` y `OutGauge IP`.

## 3. La ventana

```text
┌──────────────────────────────────────────────────────────────────┐
│ Archivo   Ver   Herramientas   Ayuda                             │
├──────────────────────────────────────────────────────────────────┤
│ [● CAPTURAR]  ● LFS 0.8D · BL1 · XFG · vista interior [Ajustes…] │
├───────────┬───────────────────────────────────────┬──────────────┤
│ Capturas  │  Resumen · Neumáticos · … · Libro de  │ Canales      │
│           │  trabajo · Overlay · Observador       │              │
├───────────┤                                       │              │
│ Mapa del  │                                       │              │
│ circuito  │                                       │              │
│ Altimetría│                                       │              │
├───────────┴───────────────────────────────────────┴──────────────┤
│ barra de estado                            posición del cursor   │
└──────────────────────────────────────────────────────────────────┘
```

- La barra de captura, bajo los menús, está siempre a la vista: el botón
  que inicia y detiene una captura y una luz que indica si LFS está
  abierto y conectado (sección 9).
- Las pestañas del centro están siempre ahí. Las seis primeras
  responden cada una a una pregunta sobre las vueltas que seleccionas:
  **Resumen**, **Neumáticos**, **Balance**, **Frenos**, **Suspensión** y
  **Motor**.
  Después vienen **Reglajes**, que dice qué cambiar en los reglajes
  (sección 5.6), **Amortiguadores**, **Sectores**, **Stint**, el **Libro
  de trabajo**, donde organizas las gráficas a tu gusto, **Overlay** y
  **Observador**, la página para quien sigue la sesión a tu lado
  (sección 12).
- Los paneles que las rodean se pueden arrastrar a otro lado, soltar
  como ventanas aparte o cerrar. **Mapa del circuito** y **Altimetría**
  comparten un mismo hueco: haz clic en el nombre, en la parte inferior
  del panel, para pasar de uno a otro. **Canales** es la lista de la
  pestaña **Libro de trabajo**: está en pantalla mientras lo está esa
  pestaña y deja su sitio a las demás. El menú **Ver** muestra u oculta
  cada panel y **Ver → Restablecer disposición** los devuelve a su
  sitio. Un panel más, **Registro de captura**, permanece oculto hasta
  que lo pidas en ese menú.
- La barra de estado muestra el espacio de trabajo, mensajes breves y,
  a la derecha, dónde está el cursor de las gráficas (en metros o en
  segundos).

### Qué recuerda la aplicación

El tamaño de la ventana y la colocación de los paneles, el espacio de
trabajo, las vueltas que tenías seleccionadas, el libro y la hoja en que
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

El espacio de trabajo es la carpeta donde están tus capturas. La primera
vez es `Documentos\LFS Race Engineer`; con **Archivo → Abrir espacio de
trabajo…** eliges otra. Tiene que ser una carpeta en la que puedas
escribir: no se puede iniciar una captura en una carpeta como
`C:\Program Files`.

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
- Haz clic en una vuelta para cargarla. Para cargar varias, mantén
  pulsada <kbd>Ctrl</kbd> y haz clic en cada una, o mantén pulsada
  <kbd>Mayús</kbd> y haz clic en la última de una serie. Todas las
  pestañas mostrarán esas vueltas.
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
  estrella (★) la señala en la lista y en la cabecera de las páginas por
  preguntas. Hay una referencia por coche y circuito, y se recuerda.
  Vale cualquier vuelta completa: tu mejor vuelta, la de un compañero,
  la de la IA o una importada.
- **Dejar de usarla como vuelta de referencia**, en el mismo menú, vuelve
  a la primera vuelta de la selección.

Las pestañas **Sectores**, **Stint** y **Amortiguadores** miran las
vueltas que seleccionas tal cual: una vuelta de referencia que no hayas
seleccionado no se añade a ellas.

Un archivo de sesión se abre igual que una vuelta y muestra la tanda
entera, pero no entra en las medias, las tendencias ni la mejor vuelta
teórica. Tampoco entran las vueltas parciales ni las que empezaron en la
parrilla.

## 5. Las páginas por preguntas y la pestaña Libro de trabajo

Las seis primeras pestañas responden cada una a una pregunta, con las
vueltas seleccionadas en el panel **Capturas**:

| Pestaña | La pregunta | Qué muestra |
|---|---|---|
| **Resumen** | ¿Dónde gano y pierdo tiempo, y por qué? | La vuelta curva a curva frente a la de referencia y, debajo, velocidad, acelerador y freno, y dirección |
| **Neumáticos** | ¿Trabajan los neumáticos dentro de su agarre? | El agarre que usa cada neumático, dónde ha bloqueado, patinado o deslizado una rueda, temperaturas y cargas |
| **Balance** | ¿El coche subvira o sobrevira, y dónde? | Deslizamiento delantero frente al trasero, lo que gira el coche frente a lo que pide la dirección, la deriva y el diagrama G-G |
| **Frenos** | ¿Freno tarde, fuerte y sin bloquear? | Velocidad, pedal, deceleración, ruedas bloqueadas, la parte de la frenada que hace el tren delantero y la potencia de frenada |
| **Suspensión** | ¿Trabaja la suspensión dentro de su recorrido? | Recorrido y velocidad de amortiguador de cada rueda, balanceo y cabeceo, caída respecto al asfalto |
| **Motor** | ¿Aprovecho bien el motor y el cambio? | Velocidad, régimen, marcha, acelerador y patinaje |

Una página se lee de arriba abajo:

- La pregunta. A su derecha, la vuelta que describen las cifras (la
  primera que se compara con la de referencia, salvo que elijas otra),
  el **Eje X** y **Restablecer zoom**.
- Una fila de cifras de esa vuelta: velocidad punta, segundos con una
  rueda bloqueada, parte de la vuelta a fondo y otras por el estilo.
  Debajo de cada una, en pequeño, la misma cifra de la vuelta de
  referencia.
- La leyenda de las vueltas y, con dos vueltas o más y el eje X por
  distancia, la diferencia con la vuelta de referencia, una sola vez.
- Las gráficas, cada una con su título y una línea sobre cómo leerla.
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

**Resumen** empieza con la tabla **Curva a curva**: una fila por curva
con la velocidad a la que llegó la vuelta, la mínima a la que bajó y la
velocidad con la que salió, cuántos metros antes del vértice se pisó el
freno y cuántos después se volvió a ir a fondo, los segundos con una
rueda bloqueada, patinando o deslizando, y el tiempo empleado en la
curva. Con una vuelta de referencia, cada cifra lleva entre paréntesis
su diferencia con ella, y la última columna es el tiempo que costó la
curva (en rojo) o que dio (en verde). Las filas **Rectas** y **Vuelta**
cierran la tabla, de modo que la columna suma la diferencia entre las
dos vueltas. Empieza por la curva que más costó: un clic en su fila la
muestra en todas las gráficas de la página y lleva el cursor, también en
el mapa, a su vértice.

La pestaña **Libro de trabajo** es para elegir tú los canales. Muestra
gráficas que organizas a tu gusto, en tres niveles:

- Un *libro de trabajo* es un conjunto de páginas. Solo hay uno abierto
  cada vez.
- Una *hoja* es una página: una pestaña dentro de la pestaña Libro de
  trabajo.
- Una *tarjeta* es una gráfica de la página. Una página es una columna
  de tarjetas.

### 5.1. Libros de trabajo y plantillas

La lista que hay junto a **Libro de trabajo** contiene las siete plantillas
incluidas (**Predeterminada**, **Mandos del piloto**, **Neumáticos**, **Suspensión**,
**Frenos**, **Chasis / Aero** y **Motor**) y los libros que hayas
guardado. **Plantillas** abre una plantilla directamente.

- **Guardar** guarda el libro en su archivo. Un punto junto al nombre del
  botón indica que hay cambios sin guardar. Una plantilla no se puede
  modificar: al guardarla se te pide un nombre y se crea un libro tuyo.
- **Guardar como…** guarda una copia con otro nombre. Pregunta antes de
  sustituir un libro y no admite el nombre de una plantilla.
- **Eliminar** borra el libro guardado que está abierto. Las plantillas
  no se pueden borrar.

Si dejas un libro con cambios, o cierras la aplicación, se te pregunta
si quieres guardarlos.

### 5.2. Hojas y tarjetas

- **+ Hoja** añade una página. Haz doble clic en la pestaña de una
  página para cambiarle el nombre, arrástrala para moverla y ciérrala
  con el aspa de la pestaña. Con el botón derecho sobre la pestaña
  aparecen **Renombrar hoja…** y **Cerrar hoja**.
- **+ Gráfica** añade una tarjeta con una gráfica y **+ Barras**, una tarjeta
  de barras.
- Haz clic en la barra de título de una tarjeta para convertirla en la
  tarjeta activa. El panel **Canales** y los botones de exportación
  actúan sobre la tarjeta activa.
- En la barra de título de una tarjeta, las flechas la suben o la bajan,
  el lápiz abre **Editar componente** y el aspa la quita. Arrastra la línea
  que separa dos tarjetas para cambiar su altura.

Una tarjeta es de uno de estos tres tipos, que se eligen en **Editar
componente**:

- **Gráfica**: líneas a lo largo de la vuelta, hasta ocho canales. Con
  **Overlay** marcado, los canales que tienen la misma unidad comparten
  una fila; sin marcar, cada canal tiene su propia fila. **Norm.**
  lleva cada canal a una escala de 0 a 1, de modo que canales de
  unidades distintas puedan compartir fila.
- **Barras**: un grupo de barras por canal y una barra por vuelta, con la
  media del canal en la vuelta. La tarjeta **Temperatura de neumáticos (instantánea)** de
  las plantillas muestra, en cambio, el valor en el cursor.
- **Dispersión XY**: un canal frente a otro, con una nube de puntos por
  vuelta. El **Diagrama g-g** de las plantillas es una de ellas:
  aceleración lateral frente a longitudinal.

### 5.3. Elegir canales: el panel Canales

El panel **Canales** enumera todos los canales por grupos. Marca un
canal para añadirlo a la tarjeta activa y desmárcalo para quitarlo. En
una tarjeta caben hasta ocho. El panel solo está en pantalla mientras lo
está la pestaña **Libro de trabajo**: las demás pestañas eligen ellas
sus canales. Si lo cierras ahí, el menú **Ver** lo recupera.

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

Los botones que hay sobre la lista marcan un conjunto ya preparado:
**Predeterminados** (velocidad, pedales, dirección, revoluciones y marcha),
**Círculo de fricción** y **Transferencia de carga**. **Desmarcar todo**
vacía la selección; **Expandir** y **Contraer** abren y cierran los
grupos.

**Preajuste** guarda conjuntos tuyos: **Guardar…** almacena con un
nombre los canales marcados en ese momento, al elegir un nombre de la
lista se vuelven a marcar y **Eliminar** borra el preajuste elegido.

**Ayuda → Guía de canales…** (<kbd>F1</kbd>) explica cada canal: qué
mide, su unidad y cómo interpretarlo.

### 5.4. Leer las gráficas

- **Eje X** elige sobre qué avanzan las gráficas: **Distancia**
  (posición en la pista, en metros desde la línea de meta) o **Tiempo**
  (segundos desde el comienzo del archivo). El mapa, la altimetría y la
  barra de estado siguen esa elección. Por distancia, la primera vuelta
  de una carrera empieza antes del cero: es su tramo desde la parrilla
  hasta la línea.
- Al mover el ratón sobre una gráfica, una línea vertical señala el
  mismo punto en todas las gráficas, con un punto en el mapa y otro en
  la altimetría.
- La rueda del ratón acerca y aleja a lo largo de la vuelta, y al
  arrastrar se desplaza la vista. Un doble clic en una gráfica vuelve a
  mostrar la vuelta entera, y **Restablecer zoom** lo hace en todas las
  gráficas de la página. Con **Enlazar X** marcado, todas las gráficas
  de la página se acercan y se desplazan a la vez.
- La franja que hay bajo los botones nombra las vueltas cargadas. En una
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
- Con dos o más vueltas y el eje X por distancia, una franja encima de
  las hojas, `Δt frente a ref. [s]`, muestra el tiempo que cada vuelta gana o
  pierde respecto a la de referencia a lo largo de la pista: por encima
  de cero va por detrás de la referencia; por debajo, por delante. Está
  una sola vez, para todas las hojas, y sigue el zoom y el cursor de las
  gráficas. Cuando las vueltas tienen los parciales de LFS, una línea
  amarilla a trazos muestra en ella la mejor vuelta teórica (el mejor
  sector de todas las vueltas, sector a sector) y unas líneas de puntos
  señalan los parciales.
- En un diagrama de dos aceleraciones (el diagrama G-G), los círculos
  marcan 0,5 g, 1 g y 1,5 g de aceleración total.

Una captura hecha sin el paquete completo de OutSim no tiene posición en
la pista: solo se puede dibujar por tiempo. Los canales que una vuelta
no tiene aparecen atenuados en el panel **Canales**.

### 5.5. Exportar

Lo que sale de Studio dice qué es, para que quien lo abra después (tú la
semana que viene, un compañero, un asistente que ayuda con el reglaje)
no tenga que adivinarlo.

**Exportar PNG…** guarda una imagen de la tarjeta activa bajo un
encabezado: su título, el coche y el circuito, qué es el eje X y qué
tramo se ve, cómo leer lo dibujado, y cada vuelta con su color, su tipo
de línea y su tiempo. La flecha del botón ofrece **Hoja completa…**: la
franja de delta y todas las tarjetas de la página en una sola imagen. El
encabezado se guarda también dentro del archivo, como su descripción.

**Exportar CSV…** guarda los datos de la tarjeta activa en una tabla que
se explica sola. El archivo empieza con unas líneas que comienzan por
`#`: qué contiene la tabla, el coche y el circuito, las vueltas (con la
de referencia señalada) y sus tiempos, el eje X y el tramo, y una línea
por columna con su significado, su signo cuando lo tiene y la columna de
la captura de la que sale. La tabla está en las unidades que se muestran
(km/h, %, grados, g, kN), cada columna con su nombre y su unidad, y con
los decimales que esa unidad merece. En una gráfica contiene todas las
muestras del tramo que se ve, de cada vuelta.

La flecha del botón ofrece dos tablas más, con una fila cada 5 m de
vuelta en lugar de una cada centésima de segundo, de la tarjeta activa o
de la hoja completa (los canales de todas sus gráficas). Cada fila
lleva la posición, el reloj de vuelta, el tiempo perdido o ganado
respecto a la vuelta de referencia y la media de cada canal en esos 5 m
(un canal de sí o no vale 1 si estuvo activo en algún momento). Una
vuelta a Blackwood son unas 660 filas en vez de 11 000: la tabla para
dársela a un asistente, o para leerla a ojo. Necesita el eje X por
distancia.

Una hoja de cálculo abre estos archivos tal cual; en Python,
`pandas.read_csv(ruta, comment="#")`.

### 5.6. La pestaña Reglajes

Tras las páginas que responden a una pregunta viene **Reglajes**: ¿qué
cambio en los reglajes? Le das el archivo de reglajes con el que diste
las vueltas y te devuelve unos únicos reglajes: los tuyos, con lo que las
vueltas muestran que va mal corregido. Están pensados como una base
estable: unos solos reglajes para todas las curvas y rectas de la vuelta,
desde los que ir más allá según tu pilotaje. La aplicación no lee nada
del juego ni escribe nada en él: el archivo que lee es el que le das, y
el que propone va adonde tú digas.

Los reglajes no se sacan de una vez. Un cambio mueve aquello de lo que
se lee el siguiente, así que el trabajo se hace en tres calibraciones, y
tú participas en él: cada una se lee de un stint de cinco vueltas
lanzadas que das con los reglajes de la anterior.

| Calibración | Qué corrige | Por qué ahí |
| --- | --- | --- |
| 1 · Base | la fuerza de frenado, el reparto de frenada, el giro de la dirección y las marchas | de ellos depende todo lo demás que se lee: ruedas que bloquean al entrar, neumáticos delanteros girados más allá de su agarre o un motor en el corte falsean lo que las vueltas dicen del balance |
| 2 · Balance | las dos barras estabilizadoras | el agarre de cada eje en las curvas, cuando el coche ya frena, gira y tira como debe |
| 3 · Afinado | el diferencial, y todo otra vez | la salida de las curvas, y una lectura más con todos los cambios puestos, porque cada uno mueve un poco a los demás |

Es el orden de las guías de reglajes del manual de LFS y de la práctica
de la ingeniería de pista: primero aquello a través de lo que se mide lo
demás, luego el balance sostenido, luego las transiciones. La fila de las
tres calibraciones, arriba en la página, marca aquella en la que estás, y
la línea de debajo dice qué espera la página.

1. Da cinco vueltas lanzadas con tus reglajes y selecciónalas en el
   panel Capturas: vueltas lanzadas completas de un mismo coche y
   circuito.
2. Da el archivo de reglajes de esas vueltas con **Elegir el archivo de
   reglajes…**, o suelta el archivo sobre la página. LFS no dice con qué
   reglajes se dio una vuelta. Los guarda en `data\setups` de su carpeta,
   como `COCHE_nombre.set`; los reglajes que trae LFS no tienen archivo
   hasta que los guardas con un nombre en el garaje. Sin archivo la
   página sigue diciendo lo que muestran las vueltas, con un sentido y
   un tamaño para cada cambio («un 15 % menos») en lugar de un valor
   («604 → 515 Nm»).
3. Lee lo que muestran las vueltas en esta calibración, primero lo que
   más descoloca al coche. Cada entrada dice qué cambiar, las cifras de
   las que sale, qué debería dar el cambio, qué cuesta y dónde está el
   ajuste en el garaje. Una entrada marcada como pilotaje viene de los
   mandos más que del coche (un mando o un teclado son todo o nada): el
   cambio hace que el coche los perdone. Una cosa, el acelerador usado
   como un interruptor, no tiene cambio alguno: está en el pedal. Lo que
   las vueltas también muestran y corresponde a una calibración
   posterior aparece debajo, sin casilla que marcar: se vuelve a leer en
   las vueltas dadas con los reglajes de esta calibración, que pueden
   cambiarlo.
4. **Guardar los reglajes propuestos…** escribe los reglajes que diste
   con todos los cambios marcados hechos, como un archivo nuevo. La
   carpeta que se ofrece es la de la propia aplicación (`setups`, junto a
   tus capturas) y el nombre es el de tu archivo con `_RE1`, `_RE2` o
   `_RE3` detrás, la calibración de la que salió; el archivo que diste
   nunca se sobrescribe. Desmarca un cambio para dejarlo fuera.
5. Copia el archivo a `data\setups` de tu carpeta de LFS, elígelo en el
   garaje y da cinco vueltas lanzadas con él. Selecciónalas: el archivo
   guardado ya es el que está dado, y la página las lee para la
   calibración siguiente. Dice además cómo quedan esas vueltas frente al
   stint del que se leyeron los reglajes (la vuelta media de cada uno),
   para que veas lo que valió la calibración.

Una calibración sin nada que cambiar no necesita un stint propio: la
página la pasa y lee las mismas vueltas para la siguiente. Cuando ninguna
calibración pide nada más, los reglajes son una base tan buena como estas
reglas saben dar; la última calibración se puede volver a leer con otro
stint cuando quieras.

Conviene saber:

- Pide cinco vueltas lanzadas y quiere tres o más; con menos avisa de
  que lo que ves es una primera impresión. Una vuelta desde la parrilla
  y una vuelta de salida no se cuentan cuando hay vueltas lanzadas, y
  tampoco la vuelta fijada como referencia.
- Conoce los reglajes que guardó por su contenido, se llamen como se
  llamen y los copies donde los copies. Así sabe qué calibración viene
  después, y así distingue las vueltas grabadas antes de guardarse unos
  reglajes (entonces espera el stint dado con ellos) del propio stint.
  Unos reglajes cambiados después en el garaje se conocen por su nombre
  (`_RE2`: dos calibraciones hechas); cualquier otro archivo empieza en
  la primera.
- Comprueba las vueltas con el archivo donde puede: el escalonamiento de
  las marchas leído en las vueltas tiene que ser el del archivo. Cuando
  no lo es, las vueltas se dieron con otros reglajes, y la página lo
  dice.
- Nada en ella está escrito para un coche ni para un circuito. Lo que
  lee son proporciones, no segundos: ruedas bloqueadas frente al tiempo
  de frenada, deslizamiento frente al tiempo en curva, patinaje frente
  al tiempo acelerando. Una vuelta de cuarenta segundos y una de tres
  minutos se leen igual. Lo que depende del coche lo toma del archivo de
  reglajes: el giro de la dirección y el diferencial que tiene cada eje.
- Puede mover nueve ajustes: la fuerza de frenado, el reparto de
  frenada, el giro máximo de la dirección, la caída de cada eje, las dos
  barras estabilizadoras, el bloqueo al acelerar de un diferencial de
  discos y la relación de cada marcha.
- La caída se lee de cómo se apoyan los neumáticos en el asfalto. LFS da
  la inclinación de cada rueda; en una curva la carrocería balancea, y el
  neumático que lleva la carga puede acabar inclinado hacia fuera, sobre
  su borde exterior. La página dice cuántos grados lo hace, y mueve la
  caída de ese eje otro tanto hacia negativo, las dos ruedas por igual,
  hasta donde llegue el garaje. Medido en LFS moviendo solo la caída
  delantera de un XFG: cada grado menos de inclinación valió una décima
  por vuelta, y la frenada no cambió. Solo se mueve el eje que más
  trabaja en las curvas (aquel cuyos neumáticos deslizan más): en un FBM,
  llevar los neumáticos delanteros a la vertical ganó una décima y hacer
  lo mismo con los traseros perdió tiempo. Y nunca más allá de la
  vertical: un neumático que se inclina hacia dentro con carga perdió el
  triple que uno que se inclina hacia fuera. Va en la primera
  calibración: los neumáticos van antes que lo que se lee a través de
  ellos.
- Los frenos se dimensionan contra los neumáticos de LFS, con tus
  propias vueltas. De la frenada en recta la página saca la curva de los
  neumáticos de cada eje: su agarre según cuánto desliza la rueda, tal
  como lo da LFS. Sube hasta un máximo y cae pasado él, hasta lo que da
  una rueda bloqueada. Frenar todo lo que esos neumáticos permiten es
  tener los dos ejes en el máximo de su curva a la vez, el trasero un
  poco por debajo para que sea el delantero el que llegue primero: un
  coche cuyas ruedas traseras bloquean antes se cruza. La página calcula
  la fuerza de frenado que pone ahí el pedal a fondo, y dice la
  deceleración que tienes con el pedal a fondo y la que darían los
  neumáticos.
- El reparto de frenada es el que deja los dos ejes igual de cerca de su
  límite. En la frenada fuerte en recta la página lee qué parte de la
  fuerza hacen los neumáticos delanteros, y lo que podría aguantar cada
  eje con la carga que lleva ahí cada rueda. En LFS un neumático poco
  cargado aguanta más para su carga que uno muy cargado, y la página
  mide cuánto con tus vueltas, en las curvas, donde cada rueda se ve
  desde una fracción de su carga hasta el doble. El reparto con el que
  los dos ejes quedan igual de cerca de su límite es el que propone: con
  él ningún eje cede antes. Medido con la IA de LFS en tres coches, la
  página propuso el mismo reparto, con un punto de margen, desde
  cualquier reparto con el que se dieran las vueltas, y en un solo paso.
- Ese reparto equilibrado es el de carrera y el de una base. Para una
  vuelta de clasificación puede ir unos puntos más hacia atrás: la IA de
  LFS rodó hasta una décima de segundo más rápido con 3 a 4 puntos más
  atrás, con los neumáticos traseros pasados de su agarre hasta la mitad
  de la frenada fuerte. Eso es también lo que cruza un coche, así que no
  es para carrera. Las cifras bajo las gráficas dicen cuánto tiempo va
  cada eje pasado de su agarre en tus vueltas.
- Dos precauciones que la página toma por ti. Un eje que pasa buena
  parte de la frenada pasado de su agarre hace lo que dan sus
  neumáticos, pida lo que pida su freno: la parte de la fuerza que hace
  ya no dice lo que piden los frenos, y se toma el reparto de tu archivo
  de reglajes. Y el reparto solo se mueve hacia atrás si frenas con al
  menos la mitad de lo que aguantan los neumáticos: una frenada suave
  deja menos peso en el eje delantero que una frenada al límite, y un
  eje trasero con demasiado freno bloquea antes.
- El dimensionado sigue tu forma de usar el pedal, que la página lee en
  las vueltas. Si lo dosificas y lo alivias en el límite, los frenos se
  dimensionan para el máximo de los neumáticos. Si lo mantienes a fondo
  (un mando, un teclado), se dimensionan para lo que los neumáticos
  siguen dando una vez pasado su máximo: un freno que le pide a un
  neumático su máximo solo es estable mientras nada perturbe la rueda, y
  con el pedal mantenido una rueda que se pasa del máximo se frena más y
  bloquea. Dimensionado para lo que queda pasado el máximo, una rueda que
  desliza vuelve sola. La entrada dice cuándo se dimensiona así.
- Debajo de las entradas la página lo dibuja. Una gráfica por eje: la
  curva de sus neumáticos, una línea discontinua donde está su máximo,
  una roja en lo que el pedal a fondo les pide ahora y una verde en lo
  que les pediría con los frenos dimensionados. Una línea roja por
  encima de la curva es un eje que bloquea; una muy por debajo, unos
  frenos que se acaban antes que los neumáticos. La barra bajo cada
  gráfica dice dónde pasa el eje la frenada fuerte: por debajo de su
  máximo, en él, pasado, bloqueado.
- Para eso hacen falta vueltas en las que se frene lo bastante fuerte
  como para que los neumáticos enseñen lo que aguantan, y los datos de
  rueda de OutSim. Con vueltas que no lo dicen, la página mueve el
  reparto dos puntos en contra del eje que bloquea primero y quita
  fuerza a un pedal usado como un interruptor.
- Una rueda bloqueada cuenta por la carga que lleva. La rueda interior
  de un coche que frena mientras gira lleva poca, y deja de girar con
  solo rozar el pedal sin que el coche pierda frenada por ello: las dos
  ruedas de un eje bloqueadas son el eje bloqueado, una rueda en el aire
  es casi nada. Medido en LFS: las ruedas traseras de un XFR entrando en
  las curvas de Blackwood iban bloqueadas 2,9 s por vuelta con cerca del
  7 % de su carga encima, que contado por carga son 0,15 s del eje, y
  adelantar el reparto de frenada por ello solo hizo el coche más lento.
- La caja de cambios se juzga con el propio motor. LFS dice, en cada
  momento, el par máximo que puede dar el motor a las vueltas a las que
  gira; con eso la página calcula cuánta de la potencia máxima del motor
  dejan disponible las marchas mientras vas a fondo, y la potencia que
  tiene el motor en la marcha más larga a la velocidad punta de la
  vuelta, al final de su recta más larga. Mueve las marchas una a una
  para dejar la mayor potencia disponible, con el motor en su potencia a
  esa velocidad punta (la mayor punta que puede dar) y sin más cambios
  de marcha por vuelta que antes. Dice las cifras haya o no algo que
  cambiar: cuando otras marchas añadirían menos de un punto, es
  demasiado poco para notarse en el tiempo por vuelta.
- Las reglas son sencillas y sus umbrales se fijaron con pocos coches (un
  turismo de tracción delantera y un monoplaza): toma lo que dice como
  el consejo de alguien que ha mirado tus vueltas, no como un veredicto.
  Los valores propuestos son pasos a partir de los tuyos; la página no
  conoce el rango que permite el garaje para cada coche, y no mira
  alerones, neumáticos ni amortiguadores.
- Los desarrolladores de LFS no publican el formato del archivo de
  reglajes. La aplicación cambia solo los valores citados y deja como
  estaba cada uno de los demás bytes del archivo. Unos reglajes escritos
  así se comprobaron en LFS 0.8D: el juego los cargó y el coche frenó
  con la fuerza que se había cambiado.

## 6. La pestaña Amortiguadores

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

Dónde está el tiempo, sector a sector, en las vueltas seleccionadas.

- Los recuadros de arriba dan la **Mejor vuelta**, la **Mejor teórica**
  (la suma del mejor tiempo de cada sector), el **Tiempo por ganar** (la
  diferencia entre las dos) y el mejor tiempo de cada sector con la
  vuelta que lo marcó.
- La línea que hay debajo dice cuántos sectores hay y de dónde salen
  (**Parciales de InSim** cuando LFS los ha dado; si no, tres partes
  iguales de la vuelta), y qué vueltas no cuentan para los mejores
  sectores.
- La tabla tiene una fila por vuelta, una columna por sector y otra con
  el **Tiempo de vuelta**. Cada celda muestra el tiempo y, a su lado, la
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

## 8. La pestaña Stint

Cómo cambian el coche y el ritmo vuelta a vuelta. Selecciona las vueltas
de una tanda.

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

Crew Chief escucha en el puerto que la captura usa por defecto, y no
pueden tenerlo los dos: al marcarlo, la captura pasa al puerto 30002 y el
cuadro lo dice. LFS tiene que enviar entonces a ese puerto: cierra LFS y
vuelve a ejecutar **Configurar LFS…**, que escribe en `cfg.txt` los
puertos de la captura. No dejes que SimHub configure LFS por su cuenta:
haría que LFS enviara solo a SimHub. Los otros programas reciben la
telemetría mientras haya una captura en marcha; para eso basta con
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

Pequeñas ventanas con datos en vivo que se quedan por encima del juego.
Necesitan una captura en marcha: pulsa **● CAPTURAR** en la barra de
captura (con **Solo overlay (sin grabar CSV)** marcado en **Ajustes de
captura…** si no quieres grabar) y marca después los módulos que
quieras.

### 10.1. Módulos

Los módulos están en tres grupos. Cada fila tiene la casilla que
muestra el módulo, una línea que dice qué enseña, un porcentaje y una
flecha circular.

**Tiempos**

| Módulo | Qué muestra |
| --- | --- |
| **Barra de delta** | el tiempo que ganas o pierdes respecto a tu mejor vuelta de esta captura, en este punto de la pista: el número en segundos (`−0.4`, `+1.2`) sobre una barra que crece desde su marca central, hacia la izquierda en verde mientras ganas y hacia la derecha en rojo mientras pierdes. Los extremos de la barra son su fondo de escala; una punta de flecha en un extremo indica que la diferencia es mayor |
| **Delta de velocidad** | la misma barra para la velocidad: cuántos km/h más rápido (verde, hacia la derecha) o más lento (rojo, hacia la izquierda) vas ahora que en tu mejor vuelta en este punto |
| **Información de sesión** | el tipo de sesión, tu posición y tu vuelta, la vuelta actual, la última y la mejor, el delta, las diferencias con el de delante y el de detrás, y la clasificación: una fila por coche con su vuelta, su última vuelta (la mejor, fuera de carrera), la diferencia con el líder, el intervalo con el coche que lo precede y sus paradas en boxes. Tu fila va en negrita sobre una franja más clara |
| **Diferencia delante**, **Diferencia detrás** | los segundos hasta el coche que va delante de ti y hasta el que va detrás en la clasificación, con su posición y la distancia en metros |

**Coche**

| Módulo | Qué muestra |
| --- | --- |
| **Marcha** | la marcha, en un dígito grande |
| **Barra de RPM** | las revoluciones, en número y en una barra que termina en la línea roja: verde, amarilla cerca de la línea roja y roja al llegar a ella, con una marca cada 1000 rpm |
| **Velocidad** | la velocidad en km/h |
| **Combustible %** | el combustible que queda, en porcentaje del depósito: amarillo cuando queda poco y rojo cuando está a punto de acabarse |
| **Vueltas de combustible** | las vueltas que dura el combustible con el consumo de las vueltas ya dadas. En una carrera a un número de vueltas, también cuántas vueltas de combustible sobran en la bandera (`+0.9`) o faltan (`−0.4`), y el color va por eso |
| **Agarre** | el agarre que le queda a cada neumático: verde, amarillo cerca del límite, naranja si lo ha pasado, rojo si lo ha pasado de largo (el triple del deslizamiento de su mejor agarre). Junto a cada neumático, tres casillas dicen cómo lo pasó y se rellenan de naranja cuando ocurre: **BLOQUEA** (la rueda gira más despacio que el asfalto), **PATINA** (una rueda motriz gira más deprisa) y **DESLIZA** (se va de lado). La flecha junto a cada número dice si ese agarre sube o baja, y arriba se nombra el neumático al que menos le queda |
| **Medidor de g** | un punto que se mueve con la frenada, la aceleración y el paso por curva sobre una esfera con un anillo cada medio g: verde por debajo de medio g, amarillo a partir de ahí y naranja desde 1 g. El número es el total, en g |

**Carrera**

| Módulo | Qué muestra |
| --- | --- |
| **Banderas** | la bandera azul a la izquierda y la amarilla a la derecha: cada una se enciende en su color, con su nombre |
| **Limitador de boxes** | una banda que parpadea mientras el limitador está activado y, en la calle de boxes, tu velocidad frente al límite: verde por debajo, amarilla en el límite, roja por encima (la banda también se pone roja). En pista y con el limitador apagado solo dice que está apagado |
| **Radar** | los coches que te rodean, vistos desde arriba, cada uno dibujado con el tamaño de un coche y girado hacia donde apunta; el tuyo es el blanco del centro. Un coche es blanco, amarillo o rojo según lo cerca que esté, y los tres anillos son esas distancias. Una barra a un lado del círculo es un coche en ese carril, a la altura a la que va respecto al tuyo: amarilla mientras está a punto de ponerse en paralelo, roja mientras se solapa contigo. Los coches que van justo delante y justo detrás de ti en la clasificación llevan el contorno blanco; mientras uno de ellos queda fuera del borde, una flecha arriba o abajo dice a qué distancia está. En la esquina está escrita la distancia hasta el borde: es la escala de los ajustes mientras no hay nadie cerca, y el círculo se cierra a la mitad y a un tercio cuando se acerca un coche, para que los que importan se vean grandes |

Un color significa lo mismo en todas las ventanas: el verde es bueno
(ganas tiempo, te queda agarre), el amarillo pide atención, el naranja
es haber pasado el límite y el rojo es malo (pierdes tiempo, te has
pasado de largo, te quedas sin combustible). El azul es solo la bandera
azul. El blanco y el gris no dicen nada por sí mismos.

El porcentaje de cada fila fija la opacidad del fondo de su ventana.
Los números no se aclaran, y llevan un borde oscuro cuando el fondo es
tenue, para que se sigan leyendo sobre un cielo claro. La flecha
circular devuelve a la ventana su tamaño original. **Desmarcar todos**
oculta todos los módulos.

### 10.2. Colocar las ventanas

- La primera vez que marcas un módulo aparece en un sitio propio junto
  a los bordes de la pantalla: los tiempos a la izquierda, el coche
  abajo y la carrera a la derecha. A partir de ahí vuelve a donde lo
  dejaste.
- Arrastra una ventana para moverla y arrastra su esquina inferior
  derecha para cambiar su tamaño. Todo lo que contiene crece o encoge
  con ella; no se puede hacer tan pequeña que no se lea.
- **Bloquear el overlay (los clics pasan al juego)** hace que las
  ventanas ignoren el ratón: un clic sobre una de ellas llega al juego y
  nada se mueve por accidente. Desmárcalo para recolocarlas.
- Las ventanas nunca le quitan el teclado a LFS.

Aproximadamente un segundo y medio después de que dejen de llegar datos
(la captura se ha detenido o ha terminado), todas las ventanas atenúan
lo que muestran y dicen **SIN DATOS**. Un coche parado no es eso: `0`
km/h se muestra como cualquier otra velocidad.

### 10.3. Ajustes

- **Radar**: **Escala** es la distancia que abarca el radar. **Rojo**,
  **Amarillo** y **Blanco** son las distancias a las que un coche toma
  cada color.
- **Barra de delta**: **Fondo de escala (±)** es la diferencia que llena
  la barra, 2000 ms de entrada.
- **RPM**: **Línea roja** es donde termina la barra, 8000 rpm de
  entrada.
- **Medidor de g**: **Fondo de escala** es la aceleración en el borde del círculo,
  2 g de entrada.
- **Limitador de boxes**: **Límite de velocidad** es el límite de velocidad de la calle
  de boxes, 80 km/h de entrada.
- **Información de sesión**: **Disposición compacta** deja fuera la clasificación. Un
  doble clic en la ventana de sesión pasa de un formato al otro.
- **Compatibilidad de pantalla**: **Compatibilidad con ventana sin bordes o a pantalla completa**
  ayuda a que las ventanas sigan viéndose sobre LFS en ventana o en
  pantalla completa sin bordes. Viene marcado de entrada.

### 10.4. LFS a pantalla completa

Windows no puede dibujar nada encima de un juego que se ejecuta a
pantalla completa exclusiva, y eso incluye estas ventanas. Si no las ves
sobre LFS, pon `Full screen window 1` en el `cfg.txt` de LFS (con LFS
cerrado) o ejecuta LFS en una ventana. El espejo de VR no tiene esta
limitación.

## 11. Espejo de VR

En el grupo **VR** de la pestaña Overlay, **Duplicar el overlay en
VR (SteamVR / OpenVR)** muestra dentro del visor los módulos que tengas
marcados, como paneles fijos delante del asiento. No se mueven cuando
giras la cabeza.

Qué hace falta:

- SteamVR en marcha antes de marcar la casilla.
- El visor conectado.

Cómo se comporta:

- Cada panel muestra lo mismo que su ventana en el escritorio. Su lugar
  en el visor es fijo: a un metro y medio, más o menos, delante del
  asiento, cada módulo en un sitio propio. La posición, el tamaño y la
  opacidad que elegiste en el escritorio no se aplican en VR, y los
  paneles no se pueden mover dentro del visor.
- Mira al frente en el habitáculo y recentra la vista en SteamVR o en
  LFS: eso fija dónde quedan los paneles.
- El texto que hay bajo la casilla dice si el espejo funciona, qué visor
  está conectado y si LFS es la aplicación que SteamVR está mostrando.
- Si SteamVR no está en marcha, la casilla se desmarca sola y el texto
  explica por qué. Si SteamVR se cierra, el espejo se apaga; vuelve a
  marcar la casilla cuando SteamVR esté otra vez en marcha.
- Un módulo que desmarques desaparece también del visor.

Si los paneles están en el visor pero muestran **SIN DATOS**, es que
ninguna captura los está alimentando.

## 12. La pestaña Observador

Una página para quien sigue la sesión a tu lado, en un móvil, una
tableta u otro ordenador: la aplicación la sirve y un navegador la abre.
Es una retransmisión de la sesión, no una herramienta: solo muestra, no
envía nada a LFS y nada sale de tu red. Como el overlay, necesita una
captura en marcha, y vale para carrera, clasificación y práctica.

La pestaña es un interruptor y una dirección:

- **Servir la página del observador** la pone en marcha; hasta que la
  marcas no se sirve nada. La pestaña dice entonces **Disponible** y
  muestra la dirección que hay que abrir. **Abrirla en el navegador** la
  abre en este ordenador.
- **Permitir que la abran otros dispositivos de mi red** es lo que deja
  entrar a un móvil o a otro ordenador. Sin ello la página solo se abre
  en este ordenador. Con ello, cualquier dispositivo conectado a la
  misma red (el mismo router o la misma wifi) puede abrir la dirección
  que se muestra, parecida a `http://192.168.1.20:8765/`. La primera
  vez Windows puede preguntar si deja pasar a la aplicación por el
  cortafuegos: permítelo para redes privadas.

Las dos elecciones se recuerdan. Lo que muestra la página:

| Parte de la página | Qué muestra |
| --- | --- |
| La línea de arriba | El circuito, el tipo de sesión, la vuelta de la carrera con una barra de cuánto va hecho, la vuelta rápida y de quién es, y la bandera de la pista: libre, amarilla (con el nombre del coche que va lento o está parado donde es un peligro) o a cuadros cuando la carrera ya tiene ganador. |
| Posiciones | La clasificación. En carrera, por posición, con la diferencia con el líder y con el coche de delante, la última vuelta, la mejor y las paradas en boxes; en práctica y clasificación, por mejor vuelta. Durante unos segundos una flecha verde marca al coche que ha ganado una plaza y una roja al que la ha perdido. Una última vuelta en verde fue la mejor de ese coche; en morado, la mejor de la sesión. En una pantalla ancha cada coche tiene además, tras su última vuelta, el tiempo de cada sector de esa vuelta (S1, S2, S3…), con los mismos colores: verde para el mejor tiempo de ese coche en el sector, morado para el mejor que ha hecho nadie en él. Una banderita tras un nombre es la bandera que se le está mostrando a ese coche, o la de cuadros si ya ha terminado. |
| Piloto observado | Tú: tu puesto y, mientras conduces, la marcha que llevas, tu velocidad, el régimen del motor y cuánto pisas el acelerador y el freno, en dos barras. Después, los coches de delante y de detrás con la diferencia con cada uno y, en carrera, lo que esa diferencia ha cambiado en tu última vuelta: una cifra negativa significa que estáis más cerca, y va en verde cuando eso es buena noticia para ti y en rojo cuando no lo es. Después, el combustible que queda en porcentaje y en vueltas, el tiempo de la vuelta en curso y cómo va frente a tu mejor vuelta, tu última vuelta y la mejor, y los sectores de tu última vuelta, con los colores de la tabla. |
| Circuito | El circuito con todos los coches, numerados por posición. El tuyo es naranja, un coche en boxes es gris y el dueño de la vuelta rápida lleva un aro morado. Un coche al que se le muestra bandera azul se pone azul y lleva una banderita azul; un coche por el que hay bandera amarilla lleva un aro amarillo alrededor y una banderita amarilla. |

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

Una leyenda en una esquina del mapa dice qué significan los colores. Con
más de una vuelta seleccionada, **Vuelta** elige cuál se pinta. Una
entrada que no se puede dibujar con las vueltas seleccionadas aparece
atenuada y dice por qué.

**Capas** activa o desactiva lo que se dibuja además de las vueltas, y
el mapa lo recuerda:

- **Imagen aérea**: la imagen del circuito, debajo de todo lo demás.
  **Opacidad** fija su intensidad y **Calibrar mapa…** la desplaza o la
  escala si no coincide con las vueltas.
- **Bordes de la pista**: los dos bordes del asfalto, leídos de tu
  carpeta de LFS (**Herramientas → Configurar LFS…**).
- **Números de las curvas**: las curvas, contadas desde la meta, con el
  número junto a la pista por el exterior de la curva. Una curva que
  apenas hace girar el coche no se cuenta. Los mismos números recorren
  el borde superior del panel **Altimetría**.
- **Meta y sectores**: una barra corta que cruza la pista en la línea de
  meta y en cada línea de sector (S1, S2).
- **Línea de referencia**: la línea de referencia del circuito, a
  trazos.
- **Línea de la IA**: la trazada que sigue la IA de LFS con el coche de
  la vuelta, a puntos. Necesita la carpeta de LFS.

Una capa que no se puede dibujar aparece atenuada; deja el puntero
encima para leer el motivo.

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

Con la malla SMX del circuito, el panel añade una banda gris (el terreno
más bajo y más alto cerca de la pista), una franja coloreada según la
superficie (asfalto, piano, escapatoria, hierba) y el peralte de la
calzada, en un eje propio a la derecha. LFS no instala estas mallas: son
una descarga aparte de lfs.net (Programmer, SMX meshes), que hay que
descomprimir en `data\smx` dentro de tu carpeta de LFS. Mientras falte
la malla, la línea que hay bajo la gráfica lo dice e indica dónde se ha
buscado.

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
**Importar RAF…** convierte ese archivo en una vuelta, en una carpeta
nueva del espacio de trabajo, y aparece en el panel **Capturas** como
**Importada**. Una ventana muestra el progreso, con un botón **Cancelar**.
Una vuelta así no tiene combustible, temperaturas, testigos del cuadro,
par en el volante ni deslizamiento de los neumáticos: esos canales
quedan vacíos.

### 14.2. Ver

Una entrada por panel, para mostrarlo u ocultarlo; **Restablecer
disposición**; e **Idioma**.

### 14.3. Herramientas

- **Ajustes de captura…**: las opciones de la captura (sección 9.3).
- **Configurar LFS…**: el cuadro de diálogo de la sección 2.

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
2. El archivo que exporta LFS cuando pulsas <kbd>O</kbd> en el garaje,
   con los datos reales del coche tal como está configurado. La
   aplicación lo lee de tu carpeta de LFS (**Herramientas → Configurar
   LFS…**).
3. Tu propio archivo, `cars.json`, en la carpeta de datos (sección 16),
   donde escribes los valores que quieras imponer para un coche.
4. Una calibración, que mide la masa y el reparto de pesos con el coche
   parado en pista. Se ejecuta desde la línea de comandos
   (`lfs-telemetry calibrate`) y está descrita en el README del
   proyecto.

Un coche que ninguna de las fuentes conoce (un mod, por ejemplo) recibe
los valores de un monoplaza genérico hasta que lo añadas a `cars.json`,
exportes sus datos desde LFS o lo calibres.

## 16. Dónde están tus datos

Tus capturas están en el espacio de trabajo: `Documentos\LFS Race
Engineer`, salvo que hayas elegido otra carpeta. Los reglajes que propone
la pestaña Reglajes se ofrecen en su carpeta `setups`, salvo que los
guardes en otro sitio.

Todo lo demás que la aplicación guarda para ti está en una sola carpeta,
`%LOCALAPPDATA%\LFS Race Engineer` (pega ese texto en la barra de
direcciones del explorador de archivos):

| Qué | Dónde, dentro de esa carpeta |
| --- | --- |
| ajustes: ventana, idioma, carpeta de LFS, captura, overlay | `settings.ini` |
| los libros de trabajo que has guardado | `workbooks` |
| tus datos de coches y calibraciones | `cars.json` |
| la colocación que diste a la imagen de un circuito | `track_overlays.json` |
| la caché de vueltas (se puede borrar sin riesgo) | `cache` |
| el registro | `logs\studio.log` |

Puedes añadir ahí dos carpetas: `tracks`, para una imagen propia de un
entorno (por ejemplo, `BL.png`), y `racing_lines`, para la tabla de un
circuito que la aplicación no trae. Las actualizaciones no tocan esa
carpeta.

Si ocurre algo inesperado, un mensaje indica el archivo de registro.
Adjúntalo cuando informes de un problema.

## 17. Una forma de trabajar

1. Configura LFS una vez (sección 2) y arráncalo con `/insim=29999`.
2. Elige un espacio de trabajo para el coche o la temporada
   (<kbd>Ctrl</kbd>+<kbd>O</kbd>).
3. Pulsa **● CAPTURAR**, da tus vueltas y pulsa **■ DETENER**.
4. En **Capturas**, haz clic primero en tu mejor vuelta y añade las que
   quieras comparar con <kbd>Ctrl</kbd> y un clic.
5. Recorre **Neumáticos**, **Balance**, **Frenos**, **Suspensión** y
   **Motor**: cada una responde a su pregunta con las vueltas que has
   elegido. Para lo demás, en **Libro de trabajo**, parte de una
   plantilla, marca los canales que te interesen y guarda el libro con
   un nombre tuyo.
6. Mira **Sectores** para ver dónde está el tiempo y **Stint** para ver
   cómo ha evolucionado la tanda.
7. Para una carrera sin grabar, marca **Solo overlay (sin grabar CSV)**
   en **Ajustes de captura…** antes de pulsar **● CAPTURAR**, y elige
   tus módulos en **Overlay**.

## 18. Cuando algo no funciona

| Qué ves | Por qué | Qué hacer |
| --- | --- | --- |
| La luz se queda en ámbar | InSim no está activado en LFS, o el puerto es otro | En LFS pulsa <kbd>T</kbd> y escribe lo que dice el texto que hay junto a la luz (`/insim 29999`). Comprueba **Puerto de InSim** en **Ajustes de captura…**. |
| La luz se queda en gris con LFS abierto | InSim no está activado en LFS, y la aplicación no ha reconocido la ventana de LFS | En LFS pulsa <kbd>T</kbd> y escribe `/insim 29999`: la luz se pone verde. |
| La luz está roja pero no se graba nada | El coche aún no se ha movido, lo ves desde una vista exterior, o LFS no está enviando OutSim y OutGauge | Arranca, desde la vista del piloto. Si sigue sin grabar, repite **Herramientas → Configurar LFS…** con LFS cerrado y lee el **Registro de captura**. |
| La captura termina enseguida con un error sobre un puerto | Otra captura, u otro programa, está usando el puerto | Cierra el otro programa, o cambia el puerto en **Ajustes de captura…** y en LFS. |
| Una vuelta no tiene canales de rueda y no se puede dibujar por distancia | LFS está enviando su paquete básico de OutSim | Repite **Herramientas → Configurar LFS…**: pone `OutSim Opts 1ff`. |
| **Configurar LFS…** dice que LFS está abierto | LFS reescribe `cfg.txt` al salir | Cierra LFS y pulsa el botón otra vez. |
| **Configurar LFS…** no acepta la carpeta | No contiene `LFS.exe` ni `cfg.txt` | Elige la carpeta correcta con **Examinar…**. Si LFS no se ha abierto nunca, ábrelo una vez. |
| Quieres recuperar el `cfg.txt` anterior | El cuadro de diálogo lo guardó como `cfg.txt.bak` | Con LFS cerrado, cámbiale el nombre a `cfg.txt`. |
| **● CAPTURAR** falla enseguida | El espacio de trabajo es una carpeta en la que no puedes escribir | Elige otra con **Archivo → Abrir espacio de trabajo…**. |
| Las ventanas del overlay no se ven sobre LFS | LFS se ejecuta a pantalla completa exclusiva | Consulta la sección 10.4. |
| El overlay muestra **SIN DATOS** | No hay ninguna captura en marcha | Pulsa **● CAPTURAR** en la barra de captura. |
| El mapa no tiene imagen o no tiene línea de referencia | El circuito no es uno de los que trae la aplicación | Las vueltas se dibujan igualmente. Puedes añadir tu propia imagen (sección 16). |
| La altimetría dice que el terreno está desactivado | Las mallas SMX no están en tu carpeta de LFS | Consulta la sección 13.2. |
| La transferencia de carga o el uso de fricción no cuadran en un mod | La aplicación no conoce el coche | Consulta la sección 15. |

## 19. Limitaciones que conviene conocer

- La conexión con LFS y el espejo de VR se prueban con sustitutos de LFS
  y de SteamVR, no con todas las versiones del juego ni con todos los
  visores. Si algo no coincide con lo que ves en LFS, comunícalo
  adjuntando el registro.
- La lectura del archivo de datos del coche que exporta LFS no se ha
  comprobado con un archivo generado por un LFS real.
- La línea de referencia y la velocidad objetivo son orientativas: la
  línea es la que sigue la IA de LFS y la velocidad es la máxima que
  permitirían los neumáticos, no una simulación de la vuelta.
- Las imágenes de los circuitos proceden del mapa del propio LFS y se
  incluyen a la espera del permiso de sus desarrolladores.
