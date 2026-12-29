# LFS Race Engineer · Manuale utente

Usa Studio per analizzare i giri registrati, acquisire una sessione o seguire un
pilota in diretta. Puoi tenere il manuale aperto accanto alla finestra
principale. Premi <kbd>Maiusc</kbd>+<kbd>F1</kbd> per aprirlo e <kbd>F1</kbd>
per la guida ai canali. I nomi in grassetto corrispondono ai comandi
dell’applicazione.

F. Martinez Gamo (wuu su LFS, naiqun su CESAV) ha creato LFS Race Engineer ispirandosi alla sua esperienza come membro della comunità [CESAV](https://www.cesav.es/) e del team [BRM](https://www.cesav.es/index.php?pid=6&team=46).

[JaumeAC](https://www.cesav.es/index.php?pid=37&piloto=2859) (BRM) · Pilota collaudatore e tester dell’applicazione

## Indice

| Attività | Sezioni |
| --- | --- |
| Primi passi | [1. Installazione](#1-installazione-e-aggiornamenti) · [2. Collegare LFS](#2-collegamento-a-lfs) · [3. Finestra e tasti](#3-orientarsi-in-studio) · [4. Scegliere i giri](#4-scegliere-i-giri-e-fissare-un-riferimento) |
| Confronto | [5. Analisi e canali](#5-analisi-e-canali-di-telemetria) · [6. Ammortizzatori](#6-ammortizzatori) · [7. Settori](#7-settori) · [8. Stint](#8-stint) |
| Diretta | [9. Registrazione](#9-registrare-una-sessione) · [10. Overlay](#10-scheda-overlay) · [11. VR](#11-duplicazione-vr) · [12. Osservatore](#12-scheda-osservatore) |
| In pista | [Traffico e radar](#107-distinguere-gli-avversari-dal-traffico) · [Mappa in diretta e colori](#108-mappa-in-diretta-e-colori) · [Pannello del pilota](#123-pannello-del-pilota-osservato) · [Confronto dei settori](#124-confrontare-i-settori-in-diretta) · [Giri della sessione](#126-giri-della-sessione) |
| Consultazione | [13. Mappa e altimetria](#13-mappa-del-circuito-e-altimetria) · [14. Menu e RAF](#14-menu-e-importazione-di-replay) · [15. Dati delle auto](#15-dati-delle-auto) · [16. File e backup](#16-file-e-backup) |
| Condivisione | [Condividere la pagina](#condividere-la-pagina) · [Condividere il video in diretta](#condividere-il-video-in-diretta) · [Condividere via Internet](#condividere-via-internet) · [Condividere il controllo della telecamera](#condividere-il-controllo-della-telecamera) · [Prossima sosta (F12)](#prossima-sosta-f12) · [Monitor, Regia e grafiche](#1210-monitor-regia-e-grafiche) · [Regia](#109-regia) |
| Assistente | [20. Il tuo assistente](#20-il-tuo-assistente) |
| Aiuto | [17. Esempi](#17-tre-esempi-pratici) · [18. Risoluzione dei problemi](#18-risoluzione-dei-problemi) · [19. Limiti](#19-interpretare-i-risultati) |

## 1. Installazione e aggiornamenti

Il programma di installazione include l’applicazione e le sue dipendenze.
Serve Windows 10 a 64 bit (versione 1809) o successiva. Puoi analizzare i
giri salvati anche con LFS chiuso. Per la telemetria in tempo reale serve
LFS 0.8B o successivo.

1. Scarica l’ultima versione con il pulsante del
   [sito](https://fermga.github.io/LFS-Race-Engineer/it/). Trovi
   `lfs-race-engineer-setup-x.y.z.exe` e il relativo file `.sha256` anche nella
   [pagina delle versioni del progetto](https://github.com/fermga/LFS-Race-Engineer/releases),
   insieme alle versioni precedenti. Il nome di una build locale può includere
   l’ID abbreviato del commit. Per confrontare due build con lo stesso numero di
   versione, controlla **Aiuto → Informazioni**.
2. Il programma di installazione non è firmato. Prima di aprirlo verificane la
   provenienza. In PowerShell esegui `Get-FileHash .\file.exe -Algorithm SHA256`
   con il nome effettivo del file. Confronta il risultato con il checksum
   fornito per quella build. Se non corrisponde, fermati e scarica una nuova
   copia.
3. Esegui l’installazione per il tuo account o per tutti gli utenti. La
   seconda opzione richiede i diritti di amministratore. Se installi solo
   per il tuo account, scegli anche la cartella dei tuoi giri. Il programma
   mostra come vengono ordinati al suo interno. Puoi aggiungere un
   collegamento sul desktop e proporre Studio tra le applicazioni per aprire
   i CSV. Aprire un file di giro da Esplora file avvia quindi Studio con
   quel giro selezionato; l’area di lavoro cambia solo se il file è fuori da
   quella in uso.
4. Apri *LFS Race Engineer* dal menu Start o dal collegamento sul desktop. Per
   esaminare giri esistenti, passa a
   [Scegliere i giri](#4-scegliere-i-giri-e-fissare-un-riferimento). Per
   registrare o usare dati in diretta, segui
   [Collegamento a LFS](#2-collegamento-a-lfs).

Prima di aggiornare, ferma la registrazione e chiudi Studio. Installa la
nuova versione nella stessa cartella. Se avevi la vecchia disposizione con i
pannelli sovrapposti, mappa e altimetria si apriranno a destra. La finestra
principale conserva dimensioni e posizione e il registro di acquisizione
mantiene il proprio stato di visibilità. La pagina dell’installer per la
cartella dei giri propone quella già in uso.

Se il programma di installazione segnala altri file nella cartella, scegli una
cartella vuota o quella della precedente installazione di LFS Race Engineer. La
disinstallazione conserva registrazioni, profilo, viste salvate e calibrazioni
delle auto. Vedi [File e backup](#16-file-e-backup).

[Torna all’indice](#indice)

## 2. Collegamento a LFS

Per guidare o seguire l’auto come ingegnere configura OutSim e OutGauge
una sola volta. InSim deve essere attivo a ogni avvio di LFS. Se ti
interessano solo i tempi da spettatore passa a [InSim](#22-insim-in-lfs).
Su Windows puoi anche [avviare LFS come spettatore](#avviare-lfs-come-spettatore-su-windows).

### 2.1. OutSim e OutGauge

Interrompi la registrazione e chiudi LFS. Al primo uso avvialo e chiudilo per creare
`cfg.txt`. Nella barra dei menu di Studio apri **Configura LFS… → Pilota /
Ingegnere**. Scegli porte UDP diverse per OutSim e OutGauge in
**Impostazioni di registrazione…**.

Su Windows, con LFS su questo PC, **Automatico** è selezionato per impostazione
predefinita.

1. Fai clic su **Scegli cartella di LFS…** e seleziona la cartella che
   contiene `LFS.exe` e `cfg.txt`. Studio controlla il file solo su richiesta.
   All’avvio non cerca installazioni.
2. Controlla le differenze evidenziate. Fai clic su **Applica modifiche**
   e conferma. Studio modifica solo OutSim e OutGauge, usa le porte attuali
   e blocca la scrittura in caso di conflitti.
3. Quando le impostazioni coincidono, scegli **Avvia LFS con InSim**.
   Non serve il comando in chat e le opzioni di visualizzazione dello
   spettatore non vengono applicate.

Prima dell’avvio, in **Modalità schermo** lascia **Come in LFS** oppure
scegli **In finestra** o **Schermo intero**. La registrazione e la
condivisione si attivano separatamente.

Studio memorizza la cartella verificata nel profilo locale. Se le porte
sono le stesse puoi riusare il pulsante di avvio senza rileggere `cfg.txt`.
Con LFS chiuso fai clic su **Aggiorna** per controllare di nuovo le
impostazioni o prima di annullare una modifica.

Le modifiche rimangono attive. Studio conserva nel profilo locale solo le
impostazioni interessate per annullare l’ultima modifica per ogni installazione.
Chiudi LFS, seleziona la stessa cartella, fai clic su **Annulla modifiche**
e conferma.

Per modificare il file direttamente, scegli **Manuale**. Se InSim è su
un altro PC o il sistema operativo è diverso da Windows, questi passaggi
compaiono direttamente.
Fai una copia di sicurezza di `cfg.txt`, poi scegli **Copia righe per cfg.txt**.
Con un editor di testo sostituisci solo le voci di OutSim e OutGauge, lascia
una riga per impostazione e salva. Con due PC modifica i due indirizzi IP
come nella sezione 2.3. `OutSim Opts 1ff` attiva i canali delle ruote,
i comandi del pilota e la distanza percorsa nel giro.

Verifica facoltativa su questo PC. Dal file `cfg.txt` salvato copia solo
le righe di OutSim e OutGauge e seleziona **Verifica righe copiate**.
Studio le confronta con le impostazioni attuali per `127.0.0.1` e segnala
voci mancanti o duplicate e valori diversi. Il testo non viene salvato.

### 2.2. InSim in LFS

Se hai usato **Avvia LFS con InSim** o l’[avvio come spettatore](#avviare-lfs-come-spettatore-su-windows),
InSim è già attivo. A ogni avvio manuale di LFS apri **Configura LFS…** e seleziona **Copia comando InSim**. In LFS premi
<kbd>T</kbd>, incolla il comando (per impostazione predefinita `/insim 29999`) e
premi Invio. La spia della barra di registrazione diventa verde quando Studio si
collega. Non inserire il comando in `cfg.txt`.

Per verificare l’overlay seleziona **Solo overlay (senza registrare CSV)** in
**Impostazioni di registrazione…**, premi **● REGISTRA** e guida dalla visuale
dell’abitacolo. Attiva gli indicatori di marcia e velocità in **Overlay**.

### 2.3. Porte

| Servizio | Porta | Dati trasmessi |
| --- | --- | --- |
| OutSim | 30000 (UDP) | Posizione, velocità, accelerazione e, per ogni ruota, carico, slittamento, sospensione e temperatura dell’aria nello pneumatico |
| OutGauge | 30001 (UDP) | Regime, marcia, carburante, spie e posizione dei pedali |
| InSim | 29999 (TCP) | Giri, intertempi, posizioni, bandiere, soste ai box e altre auto |

Per impostazione predefinita LFS invia i dati a `127.0.0.1` su questo computer.
Quando salvi le modifiche in **Impostazioni di registrazione…**, le porte in
**Configura LFS…** si aggiornano. Per OutSim o OutGauge ripeti la sezione 2.1
con le nuove righe. Per InSim usa il nuovo comando nella sezione 2.2.

Se LFS gira su un altro computer, imposta **Host InSim** in
**Impostazioni di registrazione…** sull’indirizzo del PC che esegue LFS. Nel suo
`cfg.txt` imposta `OutSim IP` e `OutGauge IP` sull’indirizzo del computer che
esegue Studio.

### 2.4. Verificare il collegamento

Controlla prima InSim, poi percorri qualche metro con la registrazione attiva.
Se la marcia cambia ma i grafici delle ruote restano vuoti, verifica OutSim. Se
i dati di movimento arrivano ma mancano carburante e marcia, verifica OutGauge.
Ferma la prova e deseleziona **Solo overlay (senza registrare CSV)** prima di
registrare i giri. La
[spia e i contatori di registrazione](#9-registrare-una-sessione) distinguono la
connessione dalla registrazione.

[Torna all’indice](#indice)

## 3. Orientarsi in Studio

La barra superiore è sempre visibile. Fai clic su **Scegli giri** a sinistra per
aprire l’elenco dei giri. La parte centrale della finestra cambia in base
all’area scelta sulla barra.

| Area | Funzione |
| --- | --- |
| **Analisi** | Controlla i tempi in **Riepilogo**, **Settori** e **Stint**. Verifica l’aderenza in **Gomme** e i comandi del pilota in **Freni** e **Motore**. Esamina la risposta dell’auto in **Sospensioni**, **Ammortizzatori** e **Bilanciamento**. Quando torni qui ritrovi l’ultima scheda aperta. |
| **Overlay** | Scegli gli indicatori da mostrare sopra il gioco e regola ogni livello. |
| **Osservatore** | Segui un pilota e condividi la sessione in diretta nel browser. |
| **Crew Chief** | Scegli che cosa ti dice Crew Chief e quanto spesso. Compare quando [condividi le registrazioni con Crew Chief](#93-impostazioni-di-registrazione). |
| **Canali di telemetria** | Seleziona singoli segnali e organizza grafici personalizzati. Il pannello **Canali** a sinistra agisce sul grafico attivo. |

**Mappa del circuito** e **Altimetria** condividono il pannello destro. Passa
dall’una all’altra sul bordo inferiore. Trascina un pannello dal titolo per
agganciarlo altrove o renderlo mobile. Usa **Visualizza** per riaprire i
pannelli chiusi, incluso **Registro di acquisizione**.
**Visualizza → Ripristina disposizione** riporta i pannelli nelle posizioni
predefinite.

Il pulsante rotondo con l’ingegnere, in basso a destra, dà accesso al
[tuo assistente](#20-il-tuo-assistente), che può ripercorrere i giri con te.

La barra di stato indica l’avanzamento del caricamento, la posizione del
cursore in metri o secondi e, a destra, la tua area di lavoro. Fai clic su di
essa per vedere [le sue cartelle](#44-ordinare-i-giri-in-cartelle). Fai clic
sull’icona delle informazioni accanto a una misura per sapere come leggerla.
Per le definizioni dei canali usa **Aiuto → Guida ai canali…**.

### Cosa ricorda l’applicazione

Studio memorizza l’area di lavoro, i file selezionati ancora presenti nella
cartella, i riferimenti fissati per auto e circuito, le viste personalizzate, le
impostazioni di registrazione e le posizioni degli overlay. La disposizione
della finestra viene salvata alla chiusura regolare di Studio. Un aggiornamento
della disposizione può riportare i pannelli sul lato predefinito.

### Lingua

Apri **Visualizza → Lingua** e scegli **English**, **Español**, **Français**,
**Deutsch**, **Italiano**, **Português**, **Русский**, **简体中文** o **Türkçe**. Al primo avvio
Studio usa la lingua del sistema se supportata, altrimenti l’inglese. La scelta
avrà effetto al prossimo avvio. Puoi riavviare subito o più tardi.

Studio, l’overlay, il pannello dell’Osservatore ed entrambe le finestre di aiuto
usano la lingua scelta. Gli ospiti possono scegliere una lingua nella pagina di
accesso via Internet. Dopo la connessione vedono il pannello nella lingua del PC
che condivide la sessione.

### Scorciatoie da tastiera

| Tasto | Azione |
| --- | --- |
| <kbd>Ctrl</kbd>+<kbd>O</kbd> | **File → Apri area di lavoro…** |
| <kbd>Ctrl</kbd>+<kbd>L</kbd> | Apri l’elenco dei giri e attiva il campo di ricerca |
| <kbd>Spazio</kbd> | Seleziona o deseleziona il giro corrente quando l’elenco è attivo |
| <kbd>Esc</kbd> | Chiudi l’elenco mobile |
| <kbd>F11</kbd> | **Visualizza → Schermo intero** · Passa a schermo intero o torna alla vista precedente. Puoi uscire anche con <kbd>Esc</kbd> se nessun menu, pannello o finestra di dialogo usa il tasto. |
| <kbd>F5</kbd> | **File → Aggiorna registrazioni** |
| <kbd>Ctrl</kbd>+<kbd>Q</kbd> | **File → Esci** |
| <kbd>F1</kbd> | **Aiuto → Guida ai canali…** |
| <kbd>Maiusc</kbd>+<kbd>F1</kbd> | **Aiuto → Manuale utente…** |

[Torna all’indice](#indice)

## 4. Scegliere i giri e fissare un riferimento

### 4.1. Aprire una cartella

Fai clic su **Scegli giri** in alto a sinistra. Dopo la selezione dei file il
pulsante mostra **Giri** e il relativo conteggio. Passarci sopra con il
puntatore non apre l’elenco. Premi <kbd>Ctrl</kbd>+<kbd>L</kbd> per iniziare a
digitare un filtro. La mappa rimane visibile a destra.

Scegli **Apri cartella…** in **Registrazioni** o premi
<kbd>Ctrl</kbd>+<kbd>O</kbd>. Seleziona la cartella che contiene i CSV delle
registrazioni. Studio cerca anche nelle sottocartelle. Verifica il percorso
accanto al pulsante. Cambiare cartella cancella il filtro e la selezione
precedente.

Le nuove registrazioni vengono salvate in questa stessa cartella, chiamata area
di lavoro. Al suo interno Studio
[ordina i giri in cartelle](#44-ordinare-i-giri-in-cartelle). Il percorso
predefinito è `Documents\LFS Race Engineer`. Scegli una cartella con accesso in
scrittura esterna a quella del gioco. Usa **Fissa** per lasciare aperto
l’elenco. Chiudi il pannello fissato con × per ripristinare l’elenco mobile.
Quest’ultimo si chiude con un secondo clic, con un clic all’esterno o con
<kbd>Esc</kbd>. Si chiude anche quando allontani il puntatore, a meno che tu
stia ancora eseguendo una ricerca.

### 4.2. Selezionare un giro o uno stint

| Colonna | Contenuto |
| --- | --- |
| **File** | Nome del file |
| **Giro (s)** | Tempo sul giro fornito da LFS o, in mancanza, misurato nel file. Vuoto per le sessioni |
| **Tipo** | **Sessione** per il file di un’intera uscita. **Giro** e relativo numero per un solo giro. **Giro importato** per un giro importato da LFS. **(parziale)** indica un giro incompleto e **(partenza)** un giro iniziato dalla griglia |
| **Auto**, **Circuito** | Codici usati da LFS, ad esempio `XFG` e `BL1` |
| **Campioni** | Numero di campioni nel file |
| **Dist. (m)** | Distanza percorsa |
| **Dim. (KB)** | Dimensioni del file |
| **Cartella** | Cartella dentro l’area di lavoro. Vuota se il file si trova direttamente in essa |

1. Filtra per nome del file, auto, circuito o cartella. Fai clic sulle
   intestazioni delle colonne per ordinare l’elenco. Il primo giro scelto
   mantiene il primo posto nella selezione anche dopo aver riordinato l’elenco.
2. Fai clic su una riga per analizzare solo quel file. Spunta le caselle degli
   altri giri per aggiungerli uno alla volta. Togli la spunta per rimuovere un
   giro. I tasti Ctrl e Maiusc sono facoltativi.
3. Per un’intera uscita, filtra l’elenco e usa il pulsante che indica quanti
   file visibili selezionerà. Controlla se ci sono sessioni, giri parziali e
   partenze da fermo. **Deseleziona tutto** toglie tutte le spunte.
4. **Aggiorna** (<kbd>F5</kbd>) ripete la ricerca nella cartella. Studio
   ricarica i file selezionati se cambiano le dimensioni o l’ora di modifica.
   Durante la registrazione i nuovi giri appaiono automaticamente. I CSV meno
   recenti possono richiedere qualche istante per essere identificati.

Il totale dei file a confronto comprende anche un eventuale riferimento fisso
separato. Fino a tre file, i risultati appaiono man mano che vengono caricati.
Da quattro in su, controlla la barra di stato. I grafici di confronto si
aggiornano insieme quando tutti i file sono stati caricati o hanno restituito un
errore. La mappa può mostrare le traiettorie prima. Cambiare selezione durante
il caricamento sostituisce la richiesta precedente. Verifica quali giri
compaiono prima di esportare.

### 4.3. Confrontare i giri con lo stesso riferimento

Il primo giro scelto diventa il riferimento predefinito **(rif.)**. Ad esempio,
fai clic sul giro 3 e poi spunta il giro 5. Il confronto mostra le differenze
del giro 5 rispetto al 3. Anche ordinando per tempo, il giro 3 resta il
riferimento.

- Per continuare a confrontare i giri con il 3, fai clic destro sul giro 3 e
  scegli **Usa come giro di riferimento**. Scegli un giro completo con auto e
  circuito noti. Una stella (★) indica il riferimento fisso.
- Studio ricorda un riferimento fisso per ogni combinazione di auto e circuito.
  Il primo file selezionato determina quale usare. Se il file di riferimento
  esiste ancora, Studio lo include nei confronti anche se la sua casella non è
  spuntata.
- Seleziona **Rimuovi come giro di riferimento** nello stesso menu per tornare
  al primo giro selezionato.

**Settori** e **Stint** usano i file che selezioni esplicitamente.
**Ammortizzatori** confronta i primi due selezionati. Spunta anche il
riferimento per includerlo in queste pagine. Un file di sessione permette di
esaminare tutta l’uscita. Per medie, tendenze e miglior tempo teorico usa
singoli giri lanciati completi. File di sessione, giri parziali e partenze da
fermo sono esclusi da questi calcoli.

### 4.4. Ordinare i giri in cartelle

Studio salva ogni giro appena finisce, nella cartella del suo circuito, della
sua auto e dell’inizio del suo stint. Per esempio, i giri di uno stint con la
XFG a Blackwood GP vanno in `BL1\XFG\2026-12-26 10-15-30`. Lo stint inizia con
la registrazione e ricomincia se la sessione riparte o se cambiano l’auto o il
circuito.

Fai clic sull’area di lavoro nella barra di stato, sull’icona della cartella
accanto al percorso in **Registrazioni** o su **File → Cartelle dei giri…** per
vedere le cartelle e quante registrazioni contiene ciascuna. Scegline una e usa
i pulsanti a destra.

- **Nuova cartella…** e **Rinomina…** ti permettono di aggiungere cartelle tue,
  per esempio una per un campionato.
- **Sposta qui i giri selezionati** porta in quella cartella i giri spuntati
  nell’elenco. **Annulla modifiche** li riporta al loro posto. Puoi anche
  fare clic destro su un giro e scegliere **Sposta in una cartella…**. Lo
  stesso menu ha **Mostra solo la sua cartella** e **Apri la sua cartella**.
- **Mostra i suoi giri** lascia nell’elenco solo i giri di quella cartella.
  Cancella il filtro per rivederli tutti.
- **Apri in Esplora file** apre la cartella in Windows per copiare o eliminare
  file.
- **Cambia…** sceglie un’altra area di lavoro. I giri che hai già restano dove
  sono.
- **Organizza registrazioni…** porta le registrazioni delle versioni
  precedenti nella cartella del loro circuito e della loro auto. Mostra
  prima che cosa va e dove, e non sposta nulla finché non confermi. Le
  cartelle a cui hai dato tu il nome non sono selezionate all’inizio.
  Rimuove anche le cartelle senza giri lasciate dalle versioni precedenti e
  lascia dove sono le registrazioni che non indicano auto o circuito.

Quando sposta i giri, Studio non sostituisce mai un file. La selezione e il
riferimento fissato seguono i giri spostati qui. Se li sposti in Esplora file,
selezionali di nuovo.

[Torna all’indice](#indice)

## 5. Analisi e canali di telemetria

In **Registrazioni** spunta giri della stessa auto sullo stesso circuito. Scegli
una delle nove schede di **Analisi** in base al confronto da fare.

| Scheda | Cosa puoi confrontare |
| --- | --- |
| **Riepilogo** | Tempo guadagnato o perso per curva, velocità, pedali e sterzo. |
| **Settori** | Tempi di settore dei giri selezionati e loro migliore combinazione possibile. |
| **Stint** | Passo, costanza, carburante e variazioni a ogni ruota durante uno stint. |
| **Gomme** | Slittamento, temperatura e carico a ogni ruota. |
| **Freni** | Punto di frenata, pedale, decelerazione, bloccaggi e forza frenante per asse. |
| **Motore** | Marce, regime, acceleratore, pattinamento e velocità in uscita. |
| **Sospensioni** | Escursione, velocità degli ammortizzatori, rollio, beccheggio e campanatura. |
| **Ammortizzatori** | Distribuzione delle velocità dello stelo nei primi due giri selezionati. |
| **Bilanciamento** | Deriva a ogni asse, risposta dello sterzo e accelerazione combinata. |

In **Riepilogo**, **Gomme**, **Freni**, **Motore**, **Sospensioni** e
**Bilanciamento** il primo giro del confronto (L1) è il riferimento. Può
essere quello fissato con la stella. Con due o più giri l’intestazione
mostra inizialmente i dati di L2. Usa **Giro** per sceglierne un altro. Le
sei schede condividono la scelta e conservano le tracce di tutti i giri.
Seleziona L1 per vederne i dati senza differenze.

**Settori**, **Stint** e **Ammortizzatori** usano solo i giri spuntati. Per
includere un riferimento fisso in queste tre schede, spunta anche la sua
casella. Le sezioni da 6 a 8 ne spiegano il funzionamento.

**Vai al grafico** porta direttamente a una sezione. Nelle cinque schede
tecniche scegli un gruppo per riunire i grafici correlati. **Tutti i grafici**
ripristina l’elenco completo. Fai clic su ⓘ accanto a una misura o a un grafico
per leggerne la spiegazione. Premi <kbd>Esc</kbd> o fai clic all’esterno per
chiuderla.

### 5.1. Confrontare una curva con il riferimento

In **Riepilogo**, **Tempo sul giro** usa il tempo valido di LFS o quello
ricavato dalla registrazione se manca il tempo ufficiale. **Velocità massima**
usa la velocità al suolo, se disponibile, altrimenti quella del tachimetro.
**A pieno gas** e **In frenata** sono percentuali di tempo.

Seleziona **Distanza** e fai clic su una riga in **Curva per curva**. Le fasce
numerate identificano le curve sulla mappa. Il cursore si sposta al punto di
corda, dove la curva è più stretta. I due giri usano lo stesso punto di corda
anche se i piloti raggiungono la velocità minima in punti diversi. Se manca la
geometria del circuito, l’applicazione prova a individuare le curve dalla
traiettoria registrata. In tal caso la numerazione può variare fra i giri.

| Colonna | Come leggerla |
| --- | --- |
| **Ingr. [km/h]**, **Min. [km/h]**, **Usc. [km/h]** | Velocità ai due estremi della fascia e minima al suo interno. Tra parentesi compare la differenza dal riferimento in km/h. |
| **Freno [m prima]** | Primo punto in cui il pedale del freno supera il 2 %, cercato fino al punto di velocità minima. `146 (16 m prima)` indica una frenata 146 m prima della corda, contro 130 m per il riferimento. |
| **Pieno gas [m dopo]** | Primo punto in cui l’acceleratore raggiunge almeno il 98 % a partire dalla velocità minima. Con `89 (19 m dopo)`, il riferimento era a pieno gas 70 m dopo la corda. Un valore negativo indica un punto prima della corda. |
| **Oltre il limite [s]** | Secondi di bloccaggio, pattinamento e scivolamento anteriore o posteriore nella fascia. Compaiono le durate di almeno 0,05 s, che possono sovrapporsi. |
| **Tempo [s]** e **Δ rif. [s]** | Tempo impiegato nel tratto e secondi guadagnati (−) o persi (+) rispetto al riferimento. Le barre verso sinistra indicano guadagni, quelle verso destra perdite. |

La ricerca della frenata inizia fino a 250 m prima della fascia, senza risalire
oltre la fine della curva precedente. La ricerca del pieno gas si estende fino a
250 m oltre la fascia. Un trattino nella colonna di un pedale indica che non è
stato trovato un punto. Per il confronto occorre un punto su entrambi i giri.
**Rettilinei** raggruppa i tratti tra le curve e **Giro** indica il totale.

Passa a **Freni** o **Motore** per esaminare la stessa curva. Usa le frecce
accanto al selettore per passare da una curva all’altra. I grafici includono
fino a 100 m per lato per mostrare avvicinamento e uscita. **Tempo in curva**
riguarda solo la fascia. **Δ tempo** mostra o nasconde il distacco cumulato
dalla linea di partenza. Se entri a +0,30 s ed esci a +0,10 s, hai guadagnato
0,20 s in curva ma resti in ritardo di 0,10 s.

**Giro completo** ripristina i dati complessivi e la mappa completa. Dopo uno
zoom manuale i valori tornano a descrivere l’intero giro. Le differenze
numeriche si ottengono sottraendo il riferimento dal valore selezionato. Passare
dal 64 % al 62 % corrisponde a −2 punti percentuali (pp).

### 5.2. Frenata e uscita di curva

In **Freni** inizia da **Risposta ai pedali**. Confronta velocità, comando freno
e accelerazione longitudinale. Un’accelerazione negativa indica un
rallentamento. **Picco di frenata** ne dà l’intensità in g e usa il 99º
percentile per ridurre l’effetto dei picchi. **Frenate** conta ogni superamento
del 2 % di corsa del pedale, inclusa un’eventuale frenata già in corso al
passaggio sulla linea di partenza.

In **Ripartizione e bloccaggi** individua la prima ruota che si blocca e
controlla la posizione del pedale in quel punto. **Quota di frenata anteriore**
indica la frazione di forza frenante sviluppata dagli pneumatici anteriori. Usa
la mediana dei campioni con il freno oltre il 30 %.

**Potenza frenante** stima in kW quanta energia perde l’auto ogni secondo in
frenata. Oltre il 5 % di freno, Studio moltiplica la forza longitudinale netta
degli pneumatici che si oppone al moto per la velocità dell’auto. Altrimenti il
grafico indica zero. Confronta frenate con velocità d’ingresso simili. Da questa
stima non si può dedurre la temperatura dei freni.

In **Motore** apri **Cambi marcia** per seguire velocità, regime e marcia.
Il cursore indica la folle (0) con N e la retromarcia (−1) con R. Il
passaggio per la folle fra due marce conta come una sola cambiata.
**Carburante consumato** misura il calo del livello dall’inizio alla fine
del giro in percentuale del serbatoio. In un giro con rifornimento compare
un trattino.

**Pedali rilasciati** indica la percentuale di tempo con acceleratore e
freno entrambi al 2 % o meno, a qualsiasi velocità. Il canale `coasting` usa
una regola diversa. Si attiva solo quando entrambi i pedali sono sotto il
5 % e la velocità supera 3 m/s.

In **Uscita di curva** confronta la prima riapertura del gas, il punto in cui
raggiungi il pieno gas e l’eventuale pattinamento di una ruota. Se anticipi la
riapertura ma esci più lentamente, verifica il pattinamento e la velocità minima
prima di attribuire lo scarto alla marcia scelta.

### 5.3. Bilanciamento e aderenza di ogni ruota

In **Bilanciamento**, **Inserimento** riunisce sterzo, rotazione e deriva.
Confronta la velocità di imbardata misurata con quella stimata da velocità e
sterzo. A parità di segno, la linea più distante da zero indica la rotazione più
veloce. Verifica se aumentando la sterzata l’auto ruota di più a velocità
simili.

**Bilanciamento in curva** stima quale asse presenta più deriva. Per ogni
campione Studio calcola la media dei valori assoluti della tangente
dell’angolo di deriva delle due ruote di ciascun asse, poi sottrae la media
posteriore da quella anteriore. Per piccoli angoli di deriva il risultato
approssima la differenza fra gli angoli. Il valore sul giro è la mediana nei
tratti con accelerazione laterale di almeno 0,5 g in una delle due
direzioni. Studio indica sottosterzo da +0,5° in su, sovrasterzo da −0,5° in
giù e comportamento neutro fra i due valori. Se selezioni una curva,
**Differenza di deriva** usa i campioni nella fascia. Confronta il valore
con il tempo di scivolamento di ogni asse. Una mediana vicina a zero può
nascondere un cambio di bilanciamento fra ingresso e uscita.
**Angoli di deriva** affianca **Bilanciamento degli angoli di deriva** e
**Angolo di assetto**.

In **G-G · giro completo** ogni punto combina l’accelerazione laterale
sull’asse orizzontale e quella longitudinale sull’asse verticale. Un cerchio
segna ogni 0,5 g, fino al valore più alto tracciato. Il diagramma mostra le
combinazioni raggiunte nell’intero giro anche quando selezioni una curva.

In **Gomme** due misure descrivono aspetti diversi dell’aderenza.

- **Al limite** indica la percentuale di tempo in cui scivola almeno il 95 %
  dell’impronta a terra di almeno uno pneumatico (`SlipFraction` ≥ 0,95). Può
  accadere senza attivare un avviso di bloccaggio, pattinamento o scivolamento
  laterale.
- **Eventi di slittamento** localizza questi tre fenomeni a ogni ruota. Il
  bloccaggio comprende le ruote che girano troppo lentamente da 25 km/h in su.
  Il pattinamento segnala una rotazione eccessiva. Lo scivolamento laterale
  conta a partire da 10,8 km/h. Lo stesso fenomeno simultaneo su più ruote conta
  una sola volta nel totale. Una ruota può pattinare e scivolare lateralmente
  nello stesso istante.

Confronta **Aderenza e carico** e **Temperatura e carico** nello stesso punto
della pista. La temperatura misurata è quella dell’aria all’interno dello
pneumatico. **Gomma più calda** confronta le medie degli ultimi due secondi di
ogni ruota. **Stint** usa l’ultima lettura di ciascuna.

### 5.4. Movimento delle sospensioni

In **Sospensioni** usa **Escursione e smorzamento** per individuare brusche
variazioni della velocità dello stelo dell’ammortizzatore. I valori positivi
indicano compressione, quelli negativi estensione. Se trovi un picco isolato,
verifica l’escursione e il carico su quella ruota nello stesso punto della
mappa.

Il dato di escursione per asse proviene dalla ruota che si è mossa di più. Il
calcolo scarta lo 0,5 % dei valori a ciascuna estremità dell’intervallo per
ridurre l’effetto di letture isolate. Misura il movimento della sospensione. Da
solo non basta per ricavare l’altezza da terra o confermare che il fondo
dell’auto abbia toccato l’asfalto.

In **Assetto e campanatura** osserva il rollio della scocca nei cambi di
direzione, il beccheggio in frenata e accelerazione e la campanatura di ogni
ruota rispetto alla pista. **Rollio per g** riassume il rollio per g a partire
da 0,5 g di accelerazione laterale. Selezionando una curva ottieni gli angoli
massimi di rollio e beccheggio in valore assoluto al suo interno.

### 5.5. Canali di telemetria e viste salvate

Scegli **Canali di telemetria** sulla barra superiore per esaminare un segnale
specifico. Per studiare l’uscita di curva, ad esempio, confronta la rotazione
delle ruote con la velocità indicata e quella al suolo nella scheda
Trasmissione.

Una vista raggruppa schede, grafici e segnali e si può riutilizzare con altri
giri. I file scelti in **Registrazioni** sono salvati separatamente.

Il selettore in alto elenca due viste integrate seguite dalle tue. Scegli
**Vista vuota** per partire da un grafico vuoto, poi spunta in **Canali** i
segnali da confrontare.

**Vista standard** organizza i grafici in sei schede.

| Scheda | Cosa puoi confrontare |
| --- | --- |
| Pedali | Posizione e velocità di azionamento di acceleratore e freno, uso simultaneo (entrambi oltre il 5 %), avanzamento per inerzia (entrambi sotto il 5 % a più di 3 m/s) e frenata con sterzo. **Pedali rilasciati** in **Motore** usa una soglia diversa (sezione 5.2). |
| Contatto | Slittamento longitudinale, angolo di deriva e potenza dissipata da ogni pneumatico, con le temperature dell’aria negli pneumatici sotto forma di barre. |
| Carichi | Trasferimento di carico longitudinale e laterale, distribuzione del carico e compressione delle sospensioni anteriori e posteriori. |
| Sterzo | Angoli delle due ruote anteriori, coppia allo sterzo, movimento e correzioni. |
| Forze | Forze longitudinali e laterali degli pneumatici e accelerazioni dell’auto sul diagramma G-G. |
| Trasmissione | Regime motore, rotazione delle ruote, velocità indicata, velocità al suolo e uso della frizione. |

**Salva** memorizza ogni scheda della vista, i grafici e i canali di ogni
grafico. Se parti da una vista integrata, assegna un nome alla tua copia.
Apparirà nello stesso selettore. Un punto sul pulsante segnala modifiche non
salvate.

La freccia accanto a **Salva** apre **Salva con nome…** per creare una copia con
un nuovo nome e **Elimina** per rimuovere la vista salvata attualmente aperta.
Le due viste integrate restano disponibili. Se cambi vista o chiudi
l’applicazione con modifiche in sospeso, puoi salvarle prima di uscire.

### 5.6. Organizzare schede e grafici

- Scegli **Scheda** in **+ Aggiungi** per creare una scheda. Fai doppio clic sul
  nome per rinominarla o trascinala per spostarla. Un clic destro apre
  **Rinomina scheda…** e **Chiudi scheda**. Ogni vista conserva almeno una
  scheda.
- Per aggiungere un grafico alla scheda attuale apri **+ Aggiungi** e scegli
  **Grafico**, **Barre** o **Dispersione XY**.
- Fai clic su un grafico o sul titolo. Il bordo blu indica il grafico da
  modificare o esportare. I suoi segnali appaiono nel pannello laterale
  **Canali**. **Solo grafico** ingrandisce il grafico attivo. Premilo ancora per
  ripristinare gli altri grafici senza perdere lo zoom.
- Le frecce sulla barra del titolo spostano il grafico in alto o in basso e la
  croce lo rimuove. Trascina la linea tra due grafici per regolarne l’altezza.
  La matita apre **Modifica grafico** per cambiare titolo, tipo e canali.

Ogni tipo di grafico permette di confrontare i segnali in modo diverso.

- Un **Grafico** contiene fino a otto canali. **Sovrapposte** raggruppa i canali
  compatibili per scala e unità. Togli la spunta per vederli su righe separate.
  **Norm.** ridimensiona ogni traccia da 0 a 1 per confrontare la forma di
  segnali con unità diverse.
- **Barre** raggruppa le barre per canale, una per giro. **Al cursore** alterna
  la media sul giro e l’ultimo campione sotto il cursore. Prima di ricevere una
  posizione del cursore le barre indicano le medie sul giro.
- **Dispersione XY** rappresenta un canale in funzione di un altro. Spunta prima
  X e poi Y. Puoi anche cercare nell’editor e usare **Assegna a X** o
  **Assegna a Y**. Il diagramma G-G nella scheda Forze mette in relazione
  accelerazione laterale e longitudinale.

### 5.7. Scegliere i canali nel pannello laterale

Spunta una casella per aggiungere il segnale al grafico attivo e togli la spunta
per rimuoverlo. Se chiudi il pannello, riaprilo con **Visualizza → Canali**
mentre sei in **Canali di telemetria**.

| Gruppo | Contenuto |
| --- | --- |
| **Pilota** | acceleratore, freno, frizione, freno a mano, sterzo e coppia allo sterzo |
| **Veicolo** | velocità indicata dal tachimetro e velocità reale al suolo |
| **Motore** | regime, marcia, carburante e turbo |
| **Telaio** | accelerazione, velocità, rotazione e assetto dell’auto |
| **Sospensioni** | escursione, carico, velocità dell’ammortizzatore e angolo di sterzata |
| **Gomme** | slittamento, forze, temperatura e contatto a terra |
| **Canali calcolati** | sottosterzo, trasferimento di carico, utilizzo dell’attrito e altro |
| **Circuito** | curvatura, pendenza, larghezza e distanza dalla linea di riferimento |
| **Ausili** | spie di controllo trazione, ABS, limitatore box e indicatori di direzione |
| **Giro** | tempo e posizione sul giro |
| **Contesto** | auto, circuito, meteo, tempi sul giro e intertempi |

Cerca per nome, gruppo, identificativo CSV o unità. La ricerca accetta più
parole e ignora gli accenti. I nomi inglesi funzionano in tutte le lingue. Ad
esempio, `wheel_FL` trova i segnali della ruota anteriore sinistra.
*Disponibili* mostra i canali numerici del giro di riferimento. **Selezionati**
mostra i canali del grafico attivo. Puoi combinare i due filtri senza cambiare
la selezione o il suo ordine. I canali mancanti appaiono attenuati. Caricare un
altro giro mantiene la configurazione dei grafici.

Una preimpostazione salva i canali di un singolo grafico. Scegli
**Predefiniti**, **Cerchio di aderenza**, **Trasferimento di carico** o una
preimpostazione salvata per sostituire i canali del grafico attivo. In
**Azioni** usa **Salva…** ed **Elimina** per gestire le preimpostazioni,
**Deseleziona tutti** per togliere la spunta da tutti i canali oppure
**Espandi** e **Comprimi** per mostrare o nascondere i gruppi.

**Aiuto → Guida ai canali…** (<kbd>F1</kbd>) spiega cosa misura ogni canale, la
sua unità e come leggerlo.

### 5.8. Leggere i grafici e sincronizzare il cursore

**Distanza** confronta la stessa posizione in metri dal traguardo. Le distanze
dalla griglia al primo passaggio sul traguardo sono negative. **Tempo**
confronta i secondi dal primo campione di ogni file. Usalo per esaminare una
sosta o una registrazione senza posizione in pista. Mappa e altimetria seguono
l’asse scelto.

- Sposta il cursore su un grafico o riproduci il giro sulla mappa. Nelle pagine
  di analisi i valori più vicini e quelli del giro di riferimento appaiono
  accanto al titolo del grafico. Per un singolo segnale continuo vedi anche la
  differenza quando i valori visualizzati sono diversi.
- In **Canali di telemetria** guarda in fondo a **Canali**. La tabella conserva
  l’ultima posizione quando il puntatore esce dal grafico. Con almeno tre giri
  puoi scegliere quale leggere accanto a L1 senza modificare le tracce. Un
  trattino indica un dato non disponibile.
- La rotellina del mouse regola lo zoom lungo il giro. Trascina per spostarti e
  fai doppio clic per vedere tutto il giro. **Reimposta zoom** lo fa per tutti i
  grafici della scheda. In **Analisi** i grafici della pagina che condividono
  l’asse del giro si muovono insieme. In **Canali di telemetria** spunta
  **Collega X** per sincronizzarli.

La legenda identifica i giri. Quando una riga mostra un solo segnale ogni giro
ha il proprio colore. Quando più segnali condividono una riga il colore
identifica il segnale e lo stile della linea identifica il giro. Le fasce sì/no
come il bloccaggio hanno una riga per giro, colorata dove il segnale è attivo.

I quattro grafici della stessa grandezza condividono la scala. Nella vista a
quattro ruote le anteriori sono in alto e le posteriori in basso. FL e FR
indicano l’anteriore sinistra e destra, RL e RR la posteriore sinistra e destra.
Un pedale va da 0 a 100 %, l’accelerazione è centrata sullo zero e la velocità
parte da zero. Alcuni assi lasciano fuori i picchi isolati per mantenere
leggibile il resto del giro. La scala verticale rimane fissa quando ingrandisci
lungo il giro.

Con almeno due giri confrontabili per distanza, la fascia **Δ tempo** mostra il
distacco da L1 in secondi. Sopra lo zero sei in ritardo, sotto sei in vantaggio.
Le linee verticali punteggiate indicano gli intertempi InSim del riferimento, se
presenti. Quando disponibile, la linea gialla tratteggiata mostra il distacco
cumulato della combinazione dei migliori settori. Si aggiorna a ogni fine
settore. La traiettoria teorica sulla mappa è una stima geometrica indipendente.

### 5.9. Esportare immagini e dati

Attendi che i giri siano caricati e controlla la legenda. Per esportare tutto il
giro da un grafico ingrandito fai clic su **Reimposta zoom** prima di salvare.

In **Analisi** fai clic su **PNG** accanto a un grafico per salvarne l’immagine
o su **CSV** per salvarne i dati. I grafici per distanza e tempo esportano il
tratto visibile. I grafici delle quattro ruote vengono salvati insieme. Il
diagramma G-G include entrambe le coordinate di ogni punto. La fascia del delta
ha pulsanti propri accanto alla legenda dei giri.

In **Canali di telemetria** fai clic sul grafico da esportare. Se lo spazio è
ridotto, le etichette dei pulsanti si abbreviano in **PNG** e **CSV** ma i menu
restano disponibili.

- **Esporta PNG…** salva l’immagine del grafico attivo. La freccia offre
  **Grafico attivo…** e **Intera scheda…**. Quest’ultima voce include tutti i
  grafici della scheda, anche in modalità **Solo grafico**, e il delta se
  visibile. Intestazione e legenda identificano auto, circuito, giri, tempi e
  colori. I grafici per distanza e tempo riportano anche asse e intervallo.
- **Esporta CSV…** salva il grafico attivo. Un grafico a linee genera una riga
  per campione visibile per giro. Le barre generano una riga per giro con la
  media o la lettura al cursore. Un grafico a dispersione XY salva ogni coppia
  di valori. Le unità restano invariate anche quando normalizzi le tracce sullo
  schermo.
- Con **Distanza**, la freccia accanto a **Esporta CSV…** permette di
  raggruppare in intervalli di 5 m un solo grafico a linee o tutti quelli della
  scheda. Ogni riga contiene posizione, cronometro del giro, distacco dal
  riferimento e media di ogni canale. Un evento vale 1 se si verifica in
  qualsiasi punto dell’intervallo. La marcia è l’ultima rilevata
  nell’intervallo. Una cella vuota indica che nei campioni mancava il dato di
  quel canale. Se manca ogni campione in un intero intervallo, i valori continui
  vengono interpolati quando possibile, si riprende la marcia precedente e gli
  eventi valgono 0. Se gli assi non sono collegati, l’esportazione dell’intera
  scheda usa l’intervallo del primo grafico a linee.

Le righe che iniziano con `#` descrivono il contenuto del CSV. Aprilo in un
foglio di calcolo o leggilo in Python con `pandas.read_csv(path, comment="#")`.

I CSV dei grafici usano le unità visualizzate e valori arrotondati. Per analisi
precise o per riaprire il giro in Studio, conserva il
[file di registrazione](#9-registrare-una-sessione) originale.

[Torna all’indice](#indice)

## 6. Ammortizzatori

Spunta uno o due giri in **Registrazioni**. Il primo è A, rappresentato da barre
piene. Il secondo è B, tracciato come contorno sopra A. Se spunti più giri,
vengono confrontati solo i primi due. Controlla i nomi nella legenda.

Ogni istogramma mostra la frequenza con cui lo stelo dell’ammortizzatore di
quella ruota si è mosso alle diverse velocità. A sinistra trovi
l’estensione, a destra la compressione. Ogni barra indica la percentuale dei
campioni in movimento in quella fascia di velocità. I campioni con stelo
fermo (0 mm/s) sono esclusi anche quando l’auto è in movimento. Se
rappresentano almeno lo 0,05 % di uno dei due giri, la loro quota appare
separatamente per quella ruota. La scala è comune alle quattro ruote e ai
due giri.

**Soglia di bassa velocità** fissa le due linee tratteggiate. Il valore iniziale
è 25 mm/s e puoi sceglierlo da 5 a 100 mm/s. La zona centrale spesso riflette
rollio e beccheggio della scocca. I movimenti rapidi oltre le linee possono
coincidere con sconnessioni o cordoli. Le barre tratteggiate alle estremità
raccolgono i campioni fuori scala, per impostazione predefinita oltre 200 mm/s
in entrambe le direzioni. Sono disegnate a parte per conservare la scala delle
altre barre.

Con un giro la tabella indica la velocità media in ogni direzione e le quote a
bassa e alta velocità. Con due giri confronta le medie e le quote ad alta
velocità. L’intestazione evidenzia la variazione maggiore ad alta velocità (B −
A), con ruota, direzione e scarto in punti percentuali. Mantieni la stessa
soglia fra le prove. Per localizzare un movimento rapido sul giro, consulta il
grafico della velocità degli ammortizzatori in **Sospensioni**.

**PNG** salva i quattro istogrammi. **CSV** include velocità, soglia e
percentuale di campioni per ruota e per giro.

[Torna all’indice](#indice)

## 7. Settori

Usa questa scheda per trovare il tratto in cui puoi recuperare più tempo. Quando
più della metà dei giri selezionati ha lo stesso numero di intertempi InSim, la
posizione mediana di ogni intermedio delimita il settore. L’intestazione mostra
**Intertempi InSim**. In caso contrario l’applicazione divide la distanza in tre
parti uguali.

- **Migliore somma dei settori** è il totale più basso di un singolo giro
  lanciato valido. I tempi di passaggio ai confini dei settori sono interpolati
  fra i campioni. La somma può differire di qualche millisecondo dal tempo sul
  giro in **Riepilogo** e **Stint**.
- **Miglior tempo teorico** somma i migliori settori anche se ottenuti in giri
  diversi. Ogni settore identifica il giro in cui è stato realizzato.
- **Tempo recuperabile** sottrae il miglior tempo teorico dalla migliore somma
  dei settori. Ad esempio, 90,40 s meno 90,10 s lascia un margine di 0,30 s.

Fai clic sull’intestazione di una colonna per ordinare la tabella. Ogni cella
confronta il tempo con il migliore della colonna, evidenziato in verde. L’ultima
colonna mostra la **Somma dei settori** e l’ultima riga il miglior tempo
teorico. Seleziona un giro lanciato per vedere la perdita maggiore e il peso di
quel settore sul tempo totale perso nel giro. Se perdi 0,20 s in un settore e
0,50 s in totale, quel settore incide per il 40 %.

Le barre raggruppano le differenze in secondi per giro, con un colore per
settore. Una partenza da fermo appare attenuata, con barre vuote. Solo i giri
lanciati completi possono stabilire i migliori settori. Una registrazione che
non copre tutti i settori non compare in tabella. Leggi le note di esclusione
prima di interpretare i risultati.

**PNG** salva il grafico. **CSV** elenca ogni giro, la sua validità ai fini dei
migliori settori e il distacco dal miglior tempo di ciascun settore.

[Torna all’indice](#indice)

## 8. Stint

Spunta file di giri singoli della stessa sessione. L’applicazione li mette in
ordine di percorrenza. Il conteggio comprende tutti i giri caricati. Medie e
tendenze escludono file di sessione, giri parziali, partenze da fermo e giri di
ingresso e uscita dai box. Le note sotto i dati indicano i giri esclusi e le
soste.

Usa **Esamina giro** per contrassegnare un giro con una linea verticale su ogni
grafico e leggerne i valori accanto a ciascun titolo. Con almeno due giri validi
della stessa auto sullo stesso circuito puoi leggere il distacco dal migliore.
Per il distacco dal giro precedente servono due giri consecutivi della stessa
sessione. **Tutti i giri** ripristina la panoramica.

### 8.1. Passo e autonomia

- **Tempo medio** mostra quanti giri contribuiscono alla media. **Costanza**
  indica la loro deviazione standard in secondi. Più il valore è basso, più i
  tempi sono regolari. **Miglior tempo teorico** e il relativo distacco sono
  calcolati per settore.
- **Andamento del passo** stima la variazione in secondi per giro adattando una
  retta ai tempi. Valori positivi indicano che i tempi aumentano, negativi che
  diminuiscono. Due giri danno un solo intervallo. Esamina i singoli giri prima
  di attribuire una tendenza all’usura delle gomme.
- **Consumo per giro** indica il consumo medio in percentuale del serbatoio. I
  giri con rifornimento non forniscono un dato di consumo.
  **Carburante residuo** divide l’ultimo livello disponibile a fine giro valido
  per il consumo medio. Diventa arancione sotto i due giri e rosso sotto un
  giro.

La velocità massima e i picchi di accelerazione indicano il giro in cui è
stato raggiunto ogni massimo. Il picco longitudinale considera accelerazione
e frenata in valore assoluto. Come nell’analisi di un giro, i due picchi
usano il 99º percentile per ridurre l’effetto dei valori isolati.

### 8.2. Grafici giro per giro

1. **Tempi sul giro** segna il miglior giro con una linea tratteggiata. I punti
   vuoti sono esclusi dalla media. Una freccia sul bordo indica un tempo fuori
   scala.
2. **Carburante residuo a fine giro** indica la percentuale di carburante
   rimasta nel serbatoio.
3. **Carburante consumato per giro** ha una scala propria. I giri con
   rifornimento non hanno una barra.
4. **Temperatura gomme a fine giro** usa l’ultima temperatura dell’aria
   registrata all’interno di ogni pneumatico.
5. **Picco di carico verticale (sospensioni)** indica il picco di ogni ruota. Un
   picco può coincidere con il passaggio su un cordolo.
6. **Uso dell’attrito p95 (saturazione del cerchio)** mostra il livello superato
   da circa il 5 % dei campioni di ogni ruota. La linea a 1,0 indica il limite
   stimato.
7. **Indice di aderenza (per ruota)** è l’aderenza rimasta a ogni gomma in
   media nel giro, da 0 a 100. LFS riporta la parte dell’impronta a terra
   che slitta; il resto è l’aderenza rimasta, la percentuale che l’overlay
   mostra in diretta. Una gomma più sollecitata, o più a lungo vicina al
   limite, segna un valore più basso.
8. **Attività ammortizzatori — velocità RMS dello stelo** indica la media
   quadratica della velocità dello stelo. I movimenti rapidi hanno più peso.

La legenda **Ruote** resta visibile durante lo scorrimento. I grafici senza dati
sono nascosti. Usa **PNG** o **CSV** sul grafico da salvare. Per confrontare ad
esempio un aumento della temperatura delle gomme con un calo del passo,
controlla il carburante e gli eventi di slittamento negli stessi giri.

[Torna all’indice](#indice)

## 9. Registrare una sessione

La barra di registrazione resta disponibile mentre analizzi i giri o segui un
pilota. Indica la connessione InSim separatamente dal conteggio dei campioni.

### 9.1. Avvio e arresto

1. Controlla l’area di lavoro e le impostazioni di registrazione prima di
   lasciare il garage. Deseleziona **Solo overlay (senza registrare CSV)** per
   conservare i file.
2. Premi **● REGISTRA**. Puoi iniziare in un menu, in garage o in pista. Il
   pulsante si disabilita brevemente durante l’avvio del registratore. Il testo
   sotto la spia indica cosa sta aspettando.
3. Guida dalla visuale dell’abitacolo o da quella personalizzata. Se
   necessario, premi V in LFS per cambiare telecamera. Verifica che il
   conteggio dei campioni aumenti. **Giri registrati** conta i giri completi
   scritti quando passi sul traguardo. Il tratto fino al primo passaggio e
   il giro interrotto da **■ FERMA** non sono giri: il contatore aggiunge
   «(+ giro di uscita)» per questi.
4. Premi **■ FERMA** e attendi che Studio finisca di scrivere. Controlla i nuovi
   file in **Registrazioni**. Se compare un errore, leggilo prima di ripartire.

Il pulsante diventa **■ FERMA** appena si avvia il processo. La registrazione
dei campioni inizia quando superi 3 m/s (10,8 km/h). Una telecamera esterna può
interrompere OutSim anche se OutGauge resta attivo. Studio ha bisogno di
entrambi per formare campioni completi. La modalità Solo overlay nasconde i
contatori di registrazione e non salva nulla nell’area di lavoro.

### 9.2. Spia di connessione

Studio cerca LFS ogni due secondi, anche a registrazione ferma. Usa una
connessione InSim separata chiamata `RaceEngineer UI` per richiedere lo stato.
Il registratore stabilisce una propria connessione all’avvio.

| Spia | Significato |
| --- | --- |
| Grigio | Ricerca di LFS in corso o gioco non rilevato sul PC locale. |
| Arancione | Attesa, nuovo tentativo o impossibilità di usare InSim. Controlla il testo accanto alla spia e la porta. Se il gioco è su un altro computer, Studio non può sapere se è aperto. |
| Verde | InSim è connesso. Il testo può indicare versione di LFS, circuito, auto e telecamera. Con **Solo overlay (senza registrare CSV)** la spia resta verde durante la registrazione. |
| Rosso | Il registratore è connesso in modalità CSV. Controlla che il numero di campioni aumenti per confermare che l’auto stia inviando dati. |

La spia verde da sola conferma la connessione InSim. I dati delle ruote e del
cruscotto arrivano separatamente da OutSim e OutGauge. Se manca uno dei due
gruppi, segui [Collegamento a LFS](#2-collegamento-a-lfs).

### 9.3. Impostazioni di registrazione

Apri **Impostazioni…** sulla barra o **Configura LFS… → Impostazioni di
registrazione…**. Studio memorizza i valori per la prossima registrazione.

| Campo | Valore da inserire |
| --- | --- |
| **Nome base del file** | Parte iniziale dei nomi dei file (`stint` se non la cambi) |
| **Host InSim** | `127.0.0.1` quando LFS è in esecuzione su questo computer |
| **Porta InSim** | 29999 se non hai usato un altro numero in `/insim` |
| **Porta OutSim**, **Porta OutGauge** | 30000 e 30001 se non le hai cambiate in LFS |
| **Solo overlay (senza registrare CSV)** | Spunta la casella per usare l’overlay senza registrare CSV |

**Condividi con altri programmi** inoltra i pacchetti in arrivo durante la
registrazione. Usa una porta di ingresso diversa per ogni flusso e invia copie
alle altre applicazioni. L’inoltro funziona anche in modalità Solo overlay.

| Campo | Funzione |
| --- | --- |
| **Crew Chief** | apre Crew Chief con LFS selezionato all’avvio di una registrazione e gli invia una copia di OutSim |
| **SimHub** | Invia una copia di OutSim alla porta 63393 e di OutGauge alla porta 63392 su cui è in ascolto SimHub |
| **Invia OutSim anche a:**, **Invia OutGauge anche a:** | Una porta (`4445`) oppure un host e una porta per un altro computer (`192.168.1.20:30000`). Separa le voci con virgole |

Crew Chief è un programma a parte, con il proprio programma di installazione.
Spunta la sua casella e avvia una registrazione: Studio lo apre con LFS
selezionato. Se Studio non lo trova su questo PC, **Scarica Crew Chief** preleva
il programma di installazione da [thecrewchief.org](https://thecrewchief.org/) e
**Scegli CrewChiefV4.exe** ti permette di indicare una copia che hai già. Con
LFS su questo PC non c’è nulla da cambiare in `cfg.txt`, perché la registrazione
e Crew Chief condividono la porta 30000. Se Crew Chief è già aperto, Studio lo
lascia com’è.

Se un altro programma ha bisogno di una porta della registrazione, o se LFS è
su un altro PC, Studio propone una porta libera a partire da 30002 per OutSim o
30003 per OutGauge. Salva le impostazioni. Con LFS chiuso ripeti la sezione 2.1
con i nuovi valori. Ad esempio, la nuova riga potrebbe essere
`OutSim Port 30002`.

Con questa configurazione lascia disattivata la configurazione automatica di LFS
in SimHub. Controlla le destinazioni prima di partire. Il flusso inoltrato
include la tua telemetria in diretta.

#### Scegliere che cosa ti dice Crew Chief

Con la casella spuntata e il programma installato, **Crew Chief** compare
accanto a **Osservatore**. Lì scegli se inizia subito a parlare, che cosa ti
dice, quanto spesso e in quali unità. Volume, voci, pulsanti e riconoscimento
vocale sono nella sua finestra: **Apri Crew Chief** avvia il programma e
**Mostra la sua finestra** la porta in primo piano.

Crew Chief legge le impostazioni quando si apre. Se è chiuso, **Salva** le
lascia pronte per la volta successiva. Se è aperto, il pulsante diventa **Salva
e riavvia Crew Chief**, perché Studio deve chiuderlo e riaprirlo. Evita di farlo
nel mezzo di una gara: se si riavvia in quel momento, Crew Chief perde il conto
dei giri. Durante una registrazione la scheda te lo ricorda sopra il pulsante.

Studio cambia solo ciò che scegli, nel profilo usato da Crew Chief. C’è
un’eccezione. Crew Chief tiene un elenco dei giochi che propone e una nuova
installazione non comprende LFS, quindi Studio lo aggiunge prima di aprire il
programma.

### 9.4. Registro di acquisizione

**Visualizza → Registro di acquisizione** apre i messaggi del processo di
registrazione. Se il conteggio dei campioni resta a zero, verifica negli ultimi
messaggi se ci sono conflitti fra porte, indirizzi irraggiungibili o errori di
scrittura. L’applicazione scrive anche
[registri diagnostici](#16-file-e-backup).

### 9.5. File e recupero dei dati

Studio salva un CSV per giro nell’area di lavoro, nella
[cartella del suo circuito, della sua auto e del suo stint](#44-ordinare-i-giri-in-cartelle).
Il file compare alla fine del giro. Se la registrazione si interrompe, il giro
in corso resta come giro parziale. Se si è chiuso anche Studio, quel giro
compare alla registrazione successiva. Le registrazioni delle versioni
precedenti contengono anche un file di sessione con l’intera uscita.

- I nomi dei file singoli comprendono auto, circuito e numero del giro. Il
  giro 00 va dall’inizio della registrazione al primo passaggio sul
  traguardo. Può essere un giro di uscita o una partenza da fermo. Viene
  conservato anche il giro in corso quando premi **■ FERMA**. Il pannello
  **Registrazioni** identifica questi casi con **(parziale)** o
  **(partenza)**, secondo il caso. Un nome si legge così:
  `stint_20260705-105953_XFG_BL1_lap01.csv`, cioè inizio dello stint, auto,
  circuito e giro.

Studio scrive mentre guidi e usa il tempo di LFS quando disponibile. Se la barra
segnala un errore di scrittura, ferma la registrazione, verifica spazio libero e
permessi della cartella e avviane una nuova. Un file `.csv.part` può contenere
solo una parte del giro. Escludilo dai confronti. Dopo un’interruzione controlla
l’ultimo giro prima di confrontarlo. Se LFS si riavvia durante la registrazione,
Studio riprova a collegarsi. Riattiva InSim in LFS e verifica che riprenda il
conteggio dei campioni.

[Torna all’indice](#indice)

## 10. Scheda Overlay

Apri **Overlay** per scegliere quali finestre mostrare sopra LFS. Puoi provare i
comandi prima di scendere in pista.

Se sei spettatore, spunta **Regia** per
[controllare la telecamera di LFS](#109-regia). Questo pannello separato sul
desktop funziona anche senza registrazione. I passaggi seguenti riguardano i 26
livelli per la guida.

1. In **Livelli** seleziona un nome per leggere la descrizione e provare le
   impostazioni nell’**Anteprima con dati di esempio**. Selezionare il nome non
   modifica la finestra in diretta.
2. Spunta la casella per mostrare un livello. **Seleziona tutto** attiva i
   26 livelli di guida. **Deseleziona tutto** nasconde le finestre e toglie
   la spunta a **Regia**. Con **Ripristina selezione** recuperi la selezione
   precedente anche dopo il riavvio di Studio.
3. Premi **● REGISTRA** sulla barra superiore per ricevere i dati in diretta.
   Per guidare senza salvare i giri spunta prima
   **Solo overlay (senza registrare CSV)** in
   **Impostazioni di registrazione…**.

Per una disposizione semplice in prova usa **Luci delta** e **Aderenza**. In
gara puoi aggiungere **Radar**, **Bandiere** e **Autonomia in giri**. Studio
ricorda i livelli selezionati, la loro posizione, le dimensioni e l’opacità.

### 10.1. I 26 livelli

**Tempi**

| Livello | Come leggerlo |
| --- | --- |
| **Luci delta** | Confronta il tuo tempo in questo punto della pista con quello del tuo miglior giro della registrazione. Dal centro si accendono luci verdi verso sinistra se sei in vantaggio (`−0.024 s`, 24 millisecondi) e rosse verso destra se sei in ritardo (`+0.054 s`, 54 millisecondi). |
| **Quadrante delta** | La stessa lettura su un mezzo quadrante con lancetta. La lancetta è verticale quando non c’è differenza. Si inclina a sinistra, verso il verde, se guadagni e a destra, verso il rosso, se perdi. |
| **Luci delta velocità** | Confronta la velocità nello stesso punto. Qui un guadagno corrisponde a una velocità maggiore e appare in verde a destra. A una velocità inferiore si accendono luci rosse verso sinistra. La scala è ±20 km/h. |
| **Quadrante delta velocità** | Lo stesso confronto di velocità su un mezzo quadrante con lancetta. |
| **Info sessione** | Tipo di sessione, posizione, giro del pilota, tempi del giro attuale, dell’ultimo e del migliore, delta, distacchi e classifica. In una gara a giri `9/20` indica che il pilota è al nono giro di venti. L’unico avviso nella vista compatta è la tua [penalità attiva](#122-seguire-la-sessione), in arancione fra i due distacchi. La classifica estesa mostra le penalità attive di ciascun pilota e indica i ritiri con una croce grigia. |
| **Distacco davanti**, **Distacco dietro** | Posizione del rivale, distanza e distacco in secondi. Hanno la precedenza i vicini in classifica. Se uno manca, il livello può usare la vicinanza fisica. |
| **Passo** | I tuoi ultimi dieci giri interi su una linea. Un giro è tanto più in alto quanto più è stato veloce, e un punto bianco segna il migliore. In gara l’auto una posizione davanti a te e quella una posizione dietro hanno una linea propria, nei colori della mappa. **Andamento** indica di quanto cambia il tuo tempo a ogni giro: verde e negativo finché migliori. |

Per i quattro livelli del delta serve un giro completo fra due passaggi sul
traguardo nella registrazione. La partenza da fermo non vale per questo
riferimento. Un trattino indica che il confronto non è ancora disponibile.
`+0.000` indica parità al millisecondo. Il giro fissato per analizzare i file è
una scelta indipendente. Oltre la scala si accendono tutte le luci di quel lato,
la lancetta aspetta a fondo corsa e il numero continua a cambiare. Puoi essere
più veloce in uscita di curva e restare in ritardo sul giro se hai perso più
tempo in frenata.

**Passo** disegna solo giri interi. Una **P** in basso segna un passaggio ai
box, dopo il quale comincia un’altra linea. L’andamento usa gli ultimi cinque
giri dalla tua ultima sosta, senza quelli più lenti di oltre il 3 % rispetto al
migliore di essi, e ne servono almeno quattro. In prova e in qualifica il
livello mostra solo i tuoi giri.

Cerca la tua riga azzurra in classifica. In gara confronta il giro in corso, il
tempo dell’ultimo giro, il distacco dal leader, l’intervallo dall’auto davanti e
le soste. In prova e in qualifica si confrontano i migliori giri. I
[colori di posizioni e giri](#122-seguire-la-sessione) coincidono con quelli
dell’Osservatore. I secondi nei livelli dei distacchi e nella classifica di gara
indicano da quanto tempo l’auto davanti è passata nel punto in cui si trova ora
quella dietro. Un distacco costante si legge quindi allo stesso modo in
rettilineo e in una curva lenta. Se l’auto davanti si ferma, i secondi calano man
mano che l’altra si avvicina. Dopo una partenza da fermo, alla connessione e dopo
un salto in un replay compaiono quando l’auto dietro arriva dove si trovava in
quel momento quella davanti. Fino ad allora i livelli dei distacchi mostrano solo
la distanza.

**Auto**

| Livello | Come leggerlo |
| --- | --- |
| **Marcia** | Marce avanti in bianco, folle (`N`) in azzurro e retromarcia (`R`) in giallo. |
| **Luci di cambiata** | Quindici luci in fila, come sul volante di una monoposto, e sotto il numero. Si accendono una dopo l’altra dal 60 % del limite di giri configurato: cinque verdi, cinque rosse e cinque blu, queste ultime dall’84 %. Al 95 % altre due, arancioni, iniziano a lampeggiare alla fine della fila: è il momento di salire di marcia. Al limite tutte e quindici diventano blu. LFS non comunica il limite di giri di un’auto, ma ne accende la spia di cambiata. Se la accende mentre nessuna luce della fila è accesa, il limite è troppo alto per quell’auto e la fila mostra **Abbassa il limite di giri in Studio** finché non lo cambi. |
| **Contagiri** | Quadrante con lancetta, numerato in migliaia di giri/min, con il valore esatto sotto. Il giallo e il rosso iniziano all’84 % e al 95 % del limite di giri configurato, dove si accendono le blu e le arancioni di **Luci di cambiata**. |
| **Velocità** | Velocità in km/h. Un’auto ferma può dare una lettura valida di `0`. |
| **Tachimetro** | Quadrante con lancetta in km/h, con il valore esatto sotto. Oltre la fine della scala la lancetta resta ferma lì e il numero continua a salire. |
| **Pedali e sterzo** | La frizione, il freno e l’acceleratore, nell’ordine che hanno nell’auto, si riempiono man mano che li premi. Il volante gira quattro volte più delle ruote anteriori, così vedi le piccole correzioni. Il numero è l’angolo reale delle ruote, con una freccia verso il lato in cui girano. Lo sterzo richiede OutSim esteso (`OutSim Opts 1ff`). Senza, compare un trattino e il volante si attenua. |
| **Carburante %** | Livello del carburante accanto a una pompa, sopra una striscia con tacche a ogni quarto di serbatoio. Giallo sotto il 15 % e rosso sotto il 5 %. |
| **Autonomia in giri** | Accanto alla pompa, l’autonomia al ritmo di consumo recente. Quando è disponibile una stima all’arrivo, sotto compare il margine al traguardo, accanto a una bandiera a scacchi, e il suo colore è l’avviso. Il margine scompare in corsia box. |
| **Aderenza** | Le quattro gomme viste dall’alto, ognuna al suo posto attorno all’auto. Una gomma si svuota man mano che perde aderenza e si accende per intero con un simbolo quando si blocca, pattina o scivola. La sezione 10.5 spiega i colori e i simboli. |
| **Andamento dell’aderenza** | Come va quell’aderenza da un giro all’altro, in linee. Ognuno dei tuoi ultimi dieci giri interi ha il livello medio di ogni gomma in quel giro: un giro sta più in alto quanta più aderenza restava alle gomme. La linea spessa gialla, con un punto a ogni giro, è la media delle quattro gomme. Le linee sottili sono le gomme, ciascuna nel colore che la sua ruota ha in **Analisi**, e accanto al disegno c’è l’ultimo valore di ognuna, in percentuale. **Andamento** è quanto cambia la media a ogni giro: rosso e negativo finché resta meno aderenza. |
| **Misuratore G** | Il punto va dove le gomme spingono l’auto: in alto in accelerazione, in basso in frenata e dal lato verso cui giri. Tra un anello e l’altro c’è mezzo g, o un g intero se la scala supera i 3 g. Il punto è verde sotto 0,5 g, giallo da 0,5 g e arancione da 1 g. Se raggiunge il bordo, il numero continua a indicare il totale. |

**Gara**

| Livello | Come leggerlo |
| --- | --- |
| **Bandiere** | Due spie che restano al loro posto finché la casella è spuntata. La blu, a sinistra, si accende con la bandiera blu del pilota osservato. La gialla, a destra, si accende quando LFS segnala un’auto lenta o ferma. Possono essere accese insieme. |
| **Limitatore box** | Resta visibile finché la casella è spuntata. Una spia arancione si accende con il limitatore attivo e lampeggia finché non scendi al limite. In pista, con il limitatore disattivato, mostra solo **LIMITATORE OFF** e il limite di velocità impostato per la corsia box. In corsia box o con il limitatore attivo mostra anche la tua velocità e la differenza rispetto al limite e segnala l’eccesso di velocità. |
| **Radar** | Vista a 360° delle auto vicine su uno strumento rotondo. La tua freccia verde resta al centro e punta verso l’alto. Le altre auto sono frecce nei colori della [mappa](#108-mappa-in-diretta-e-colori), orientate come ciascuna di esse. La spia di un lato si accende quando da quella parte un’auto entra nell’anello rosso. |
| **Traffico in pista** | La tua freccia verde resta al centro di un tratto di pista. Sopra vedi fino a tre auto che ti precedono e sotto fino a tre che ti seguono, nei colori della mappa. Le più vicine sono accanto a te. La colonna sinistra mostra i metri lungo il tracciato. In gara quella destra indica la posizione. |
| **Cerchio di gara** | L’intero giro come un cerchio su uno strumento rotondo, con il traguardo in alto. Ogni auto è una freccia nei colori della mappa, alla parte di giro che ha percorso, e tutte girano in senso orario. La tua freccia è la più grande. Un’auto in corsia box è più piccola e sta all’interno della pista. I segni che attraversano la pista sono le fini dei settori, e quelli sul bordo dividono il giro in dodici. |
| **Mappa del circuito** | Segui tutto il gruppo su un circuito riconosciuto grazie alle posizioni InSim. Ogni freccia punta nella direzione del muso dell’auto. Un simbolo senza direzione indica che manca l’orientamento. |
| **Traiettoria teorica** | La pista gira sotto la tua auto, con la traiettoria teorica disegnata. Quando la traiettoria non passa sotto l’auto, si accende una spia dal lato in cui si trova. Le cifre sono la parte di questo giro e del precedente che hai percorso su di essa. Vedi [la traiettoria sotto la tua auto](#la-traiettoria-sotto-la-tua-auto). |

**Andamento dell’aderenza** disegna gli stessi giri interi di **Passo**, e una
**P** in basso segna un passaggio ai box, dopo il quale comincia un’altra
linea. Il livello scende quando le gomme danno meno a parità di guida, e anche
quando chiedi loro di più: leggilo accanto a **Passo**. Giri più lenti con
meno aderenza residua indicano le gomme. Giri più veloci con meno aderenza
residua significano che stai spingendo di più. L’andamento usa gli ultimi
cinque giri dalla tua ultima sosta, e ne servono almeno quattro.

Quando viene mostrata la differenza, la cifra è verde se sei almeno
1 km/h sotto il limite, rossa se lo superi di oltre 1 km/h e gialla tra
le due soglie. Rispetta il limite effettivo anche se la cifra è ancora
gialla. Se si perde il segnale, le spie di **Bandiere** si spengono e tutti i
pannelli si attenuano, anche in VR.

### 10.2. Disporre le finestre

- Classifica, distacchi, passo e andamento dell’aderenza appaiono a sinistra,
  gli strumenti dell’auto in basso, con il cerchio di gara sopra di essi al
  centro, e avvisi, traffico e radar a destra. La mappa si apre a destra sugli
  schermi larghi e a sinistra su quelli più stretti. Alla prima attivazione
  prova il lato opposto se un altro livello ne occupa lo spazio. Studio mantiene
  le posizioni e le dimensioni già salvate.
- Trascina una finestra per spostarla. Trascina l’angolo inferiore destro per
  ridimensionarla. Il contenuto si adatta allo spazio disponibile.
- Puoi disporre qualsiasi livello prima di avviare la registrazione, anche
  **Bandiere**. Sblocca l’overlay e trascina la finestra. Finché non arrivano
  dati, la finestra è attenuata e mostra **NESSUN DATO**.
- In fondo a **Overlay** spunta **Blocca overlay (i clic passano al gioco)** per
  fare in modo che i clic raggiungano LFS. Togli la spunta per spostare o
  ridimensionare le finestre. LFS mantiene il controllo della tastiera.

Se i dati smettono di arrivare per circa 1,5 s, le finestre si attenuano e
mostrano **NESSUN DATO**. Verifica che la registrazione sia in corso e che LFS
invii la telemetria.

Le finestre usano lettere disegnate per questa applicazione nello stile di
quelle che LFS mostra durante la guida. I tuoi tre tempi sul giro in
**Info sessione**, i secondi dei livelli dei distacchi, l’autonomia in giri e i
valori del tachimetro e del contagiri usano le cifre di un cronometro. I
caratteri che mancano in questi font, come quelli cinesi, usano un font di
sistema.

### 10.3. Regolare un livello

Seleziona il livello per nome. In **Opacità dello sfondo** sposta il cursore o
inserisci un valore dal 0 % al 100 %. I numeri restano opachi e su uno sfondo
tenue acquistano un contorno scuro. **Dimensioni originali** ripristina la
dimensione iniziale anche con il livello nascosto.

| Livello | Impostazione | Valore iniziale e intervallo |
| --- | --- | --- |
| **Luci delta**, **Quadrante delta** | **Fondo scala (±)** | 2000 ms per lato. Regolabile da 200 a 10 000 ms. Vale per entrambi i livelli. |
| **Luci di cambiata**, **Contagiri** | **Limite di giri** | 8000 giri/min. Regolabile da 2000 a 20 000 giri/min. Vale per entrambi i livelli. Determina dove si accendono e lampeggiano le luci, dove finisce la scala del quadrante e dove iniziano il suo giallo e il suo rosso. |
| **Tachimetro** | **Fondo scala** | 300 km/h. Regolabile da 100 a 500 km/h. È l’ultimo valore del quadrante. |
| **Misuratore G** | **Fondo scala** | 2 g sul bordo. Regolabile da 0,5 a 4 g. |
| **Limitatore box** | **Limite di velocità** | 80 km/h. Regolabile da 20 a 200 km/h. Imposta il limite della sessione. Cambia solo la visualizzazione. |
| **Radar** | **Scala** | 30 m. Regolabile da 5 a 200 m. |
| **Radar** | **Rosso**, **Giallo**, **Bianco** | Anelli a 2, 5 e 12 m. Gli intervalli sono rispettivamente da 0,5 a 50 m, da 1 a 80 m e da 2 a 200 m. Mantieni le distanze in ordine crescente. |
| **Info sessione** | **Vista compatta** | Nasconde la classifica e mantiene i dati del pilota e il nome del leader. Puoi anche fare doppio clic sulla finestra sbloccata per cambiare vista. |
| **Mappa del circuito** | **Traiettoria teorica** | Disattivata. Selezionala per disegnare sulla mappa la traiettoria teorica del circuito. |

I quadranti, il radar e la spia del limitatore nella vista **Pilota**
dell’Osservatore seguono queste stesse impostazioni.

### 10.4. LFS a schermo intero

Seleziona **Schermo e VR** sotto l’elenco dei livelli. Nella sezione
**Compatibilità dello schermo**, **Finestra senza bordi** mantiene l’overlay
sopra le altre finestre. È attiva per impostazione predefinita.

A schermo intero esclusivo Windows impedisce a queste finestre di apparire
sopra il gioco. Esegui LFS in finestra oppure, con LFS chiuso, imposta
`Full screen window 1` nel suo `cfg.txt`. Questa limitazione del desktop non
influisce sul visore VR. **Configura LFS…** lo fa per te con
**Modalità schermo** impostata su **In finestra**.

### 10.5. Leggere l’aderenza di ogni ruota

Le quattro gomme sono viste dall’alto, ognuna al suo posto attorno all’auto. Le
due in alto sono le anteriori (`FL` e `FR`) e le due in basso le posteriori (`RL`
e `RR`). Sinistra e destra corrispondono ai lati dell’auto. Una gomma è piena
quanto la parte della sua impronta che aderisce ancora alla pista, in base alla
frazione in slittamento comunicata da LFS. Il livello è filtrato per facilitarne
la lettura. Una gomma vuota può produrre ancora una forza considerevole.

Il colore segue il livello. È verde dal 31 al 100 %, giallo dal 16 al 30 %,
arancione dall’1 al 15 % e rosso allo 0 %. Una gomma grigia e vuota è senza carico
o non ha un dato. Quando una gomma si blocca, pattina o scivola, si accende per
intero nel colore del suo simbolo.

| Simbolo e colore | Significato |
| --- | --- |
| Lucchetto su rosso scuro | Bloccaggio. La ruota gira troppo lentamente rispetto alla velocità dell’auto. |
| Freccia circolare su bianco | Pattinamento. La ruota gira troppo velocemente. |
| Freccia bidirezionale su azzurro | Scivolamento laterale. La ruota si muove di lato rispetto al suo orientamento. |

Se una gomma fa più cose insieme, i simboli se la dividono. Restano accesi almeno
mezzo secondo per rendere più visibili gli eventi brevi, e il contorno mantiene il
colore del livello. Il solo giallo può essere normale in una curva ben percorsa. Se
vedi **nessun dato ruote**, controlla le impostazioni di OutSim nella sezione 2.

### 10.6. Stimare il carburante all’arrivo

L’autonomia si calcola dividendo il carburante a bordo per il consumo medio
degli ultimi tre giri completi disponibili, anche se sono meno di tre. Serve
almeno un giro intero fra due passaggi sul traguardo con letture valide. Sono
esclusi i giri con rifornimenti, brusche variazioni del livello o letture
mancanti. Quando compare solo l’autonomia, il giallo avverte sotto i due giri e
il rosso sotto un giro.

In una gara con numero di giri fisso, il numero accanto alla bandiera a scacchi
stima l’eccedenza o la mancanza di carburante a quel ritmo di consumo. Usa il
livello all’ultimo passaggio sul traguardo, quindi il margine può restare
invariato anche se l’autonomia cala. Un margine di `+0.9` indica quasi un giro
di riserva. Da zero a meno di mezzo giro compare in giallo e un deficit come
`−0.4` in rosso. Il margine scompare se vieni doppiato, hai finito la gara o
mancano dati affidabili.

### 10.7. Distinguere gli avversari dal traffico

Usa **Radar** per controllare lo spazio ai lati. Lo strumento ha una spia rossa
per lato. Si accende quando da quella parte un’auto entra nell’anello rosso,
misurato fino alla sua carrozzeria. Con un’auto nell’anello proprio davanti o
dietro si accendono entrambe. Gli anelli giallo e bianco servono solo da guida
per la distanza.

Il numero sul vetro è la distanza fino al bordo. Quando si avvicina un’altra
auto, il radar aumenta lo zoom in due passaggi. Con i valori predefiniti la
portata passa da 30 a 15 e poi a 10 m. Quando un rivale seguito dai livelli dei
distacchi è oltre il bordo, una piccola freccia sopra o sotto il vetro indica di
quanto è avanti o indietro.

Usa **Traffico in pista** per trovare un tratto libero. Ordina le auto per
distanza lungo il circuito anche a cavallo del traguardo. Il tratto di pista non
è in scala: l’auto successiva è sempre una riga più in là. Include i doppiati ed
esclude le auto ai box. Ad esempio, un doppiato può essere a 12 m mentre il
rivale in classifica è a diversi secondi. Entrambi i dati possono essere
corretti. Questo livello richiede un circuito riconosciuto e le posizioni InSim.
**Dati parziali** segnala posizioni mancanti o approssimative. Quando entri in
corsia box, **AI BOX** sostituisce l’elenco.

Usa **Cerchio di gara** per valutare una sosta ai box. Mostra l’intero giro a
colpo d’occhio: il traguardo è in alto e le auto girano in senso orario, quindi
l’auto che hai davanti in pista è la freccia successiva in quel senso. Il
livello non calcola nulla. Se una sosta ti costa un quarto di giro, guarda un
quarto di cerchio dietro la tua freccia: le auto che si trovano lì sono quelle
fra cui rientreresti. Un’auto in corsia box è disegnata all’interno della
pista, all’altezza del punto in cui si trova. Il cerchio mostra la distanza
lungo il giro, non il tempo: perciò le auto si raggruppano nei tratti lenti.
Questo livello richiede un circuito riconosciuto che si chiude su sé stesso e
le posizioni InSim. Se manca qualcosa, il vetro dice che cosa.

### 10.8. Mappa in diretta e colori

In **Overlay** cerca **Gara** e seleziona **Mappa del circuito** per vedere la
legenda e provare il livello con dati di esempio. Spunta la casella per
mostrarlo sopra LFS. È disattivato per impostazione predefinita. Funziona in
prova, in qualifica e in gara indipendentemente dalla pagina Osservatore. Per le
traiettorie dei giri registrati apri la
[mappa di analisi](#131-mappa-del-circuito).

LFS invia queste posizioni circa dieci volte al secondo. L’overlay porta avanti
ogni freccia dalla sua ultima posizione, alla velocità dell’auto e con la sua
rotazione, perché si muova in modo fluido. L’Osservatore muove le frecce tra le
posizioni che ha già ricevuto.

Il livello mostra tutto il circuito finché non lo avvicini:

1. Fai clic sulla lente nell’angolo in basso a sinistra del livello, sopra
   LFS.
2. Ruota la rotellina del mouse o usa − e +. La mappa ravvicinata segue
   l’auto osservata con il nord in alto, e il titolo indica quanti metri
   copre.
3. Il pulsante della cornice o un doppio clic riporta il circuito intero.
4. Fai di nuovo clic sulla lente quando hai finito. Fino ad allora i
   pulsanti restano visibili; dopo, né la rotellina né un clic accidentale
   cambiano qualcosa.

Studio ricorda lo zoom. Con gli overlay bloccati, il livello ignora il
mouse.

Per vedere la traiettoria teorica sulla pista, seleziona **Mappa del circuito**
nell’elenco dei livelli e spunta **Traiettoria teorica**. È la stessa linea
della mappa dell’analisi: la più dolce che tiene tutta l’auto sulla pista. Non
tiene conto della tua auto né del pilota. Con la mappa ingrandita si vede dove
passa sulla pista.

Tutte le mappe usano brevi linee trasversali sulla pista senza scritte accanto.
Il traguardo è bianco, con una freccia bianca che indica il senso di marcia. Gli
intermedi sono grigio chiaro. Sulle due mappe in diretta i segni degli intermedi
richiedono cronometraggio standard e nodi validi che corrispondano al tracciato
incluso. Ogni segno si trova su un nodo della pista, anche a qualche metro dalla
linea di cronometraggio effettiva. I tempi di settore arrivano direttamente da
LFS.

Nell’overlay il circuito resta fisso mentre le frecce ruotano. Un quadrato
indica che manca l’orientamento. Ogni auto è la stessa freccia in tutti i
livelli e nell’Osservatore, e cambia solo il colore. L’auto osservata è sempre
verde brillante. Una **P** identifica le auto in corsia box. Un tempo più veloce
non cambia i colori della mappa. Attiva il livello separato **Bandiere** per gli
avvisi di bandiera blu e gialla.

Per le altre auto in gara, davanti e dietro si riferiscono alla posizione in
classifica. Tutti i piloti usano gli stessi colori, compresi quelli controllati
dall’IA. I colori personalizzati nel gioco non modificano questa legenda.

| Altra auto | Davanti a te | Dietro di te |
| --- | --- | --- |
| Meno di un giro di differenza | Verde scuro | Rosso |
| Un giro intero o più di differenza | Giallo chiaro | Rosa |

Il distacco in giri si misura lungo la pista, non si legge dai contatori dei
giri. Due auto che nello stesso giro superano il traguardo a un secondo di
distanza restano a meno di un giro di distacco anche quando i contatori
differiscono. In prova e in qualifica, o se non si conosce l’ordine di gara,
le altre auto hanno un colore neutro.

I colori intensi indicano i rivali diretti, quelli chiari le auto a un giro
intero di distanza. I colori si distinguono anche per luminosità e restano
riconoscibili per chi confonde rosso e verde.

In gara, i primi tre posti sono invece oro, argento e bronzo, qualunque sia
il distacco in giri. La tua auto fa eccezione: resta verde anche sul podio.

L’overlay mantiene lo sfondo semplice anche se attivi l’immagine aerea in
Analisi o Osservatore. Il livello richiede un circuito riconosciuto e le
posizioni InSim. Se manca il profilo della pista,
l’[Osservatore](#122-seguire-la-sessione) può comunque mostrare le posizioni
relative delle auto su uno sfondo vuoto.

#### La traiettoria sotto la tua auto

Con **Traiettoria teorica** segui la traiettoria senza cercarti sulla mappa. La
tua auto resta ferma mentre la pista le viene incontro e gira, con la linea
della mappa dell’analisi disegnata. Il livello richiede un circuito riconosciuto
e le posizioni InSim.

- Quando la traiettoria non passa sotto l’auto, si accende una spia dal lato in
  cui si trova. Spostati verso la spia per ritrovarla.
- Il numero grande è la parte di questo giro che hai percorso sulla traiettoria.
  Quello piccolo, sotto, è del giro precedente. LFS non indica la larghezza di
  ogni auto, perciò il calcolo usa 1,8 m per tutte.
- La fascia a scacchi è il traguardo. Le righe grigio chiaro segnano la fine di
  ogni settore, come sulle mappe.
- La corsia box appare accanto alla pista, in un grigio più scuro, sugli 83
  tracciati con percorso dei box noto. Finché sei lì la spia resta spenta e la
  distanza non conta.
- Fai clic sulla lente per vedere più o meno pista davanti a te. La rotellina e
  i pulsanti − e + funzionano allora come sulla mappa, e Studio ricorda la
  distanza.

### 10.9. Regia

Sullo stesso PC di Studio entra come spettatore in una sessione in diretta di
LFS o apri un replay multigiocatore (`.mpr`) in LFS.
[Attiva InSim locale](#22-insim-in-lfs) (`127.0.0.1`), ferma l’eventuale
registrazione e spunta **Regia** in **Overlay**. Studio si connette
direttamente a LFS senza leggere i file di gioco né aprire un browser. Trascina
il pannello per il titolo. Resta cliccabile anche con i livelli di guida
bloccati.

Se i comandi della telecamera non sono disponibili, verifica di essere
spettatore o di avere avviato un replay multigiocatore. Esci dalla visuale
libera (Maiusc+U), chiudi le finestre di dialogo del gioco, riprendi la sessione
e attendi che InSim confermi i piloti.

Nella [pagina Osservatore](#121-aprire-la-pagina) le schede dei piloti e
**Segui sulla mappa** funzionano indipendentemente da **Regia**. Puoi scegliere
lo stesso pilota o piloti diversi. Per condividere il controllo della
telecamera di LFS usa il
[link per l’operatore in LAN](#condividere-il-controllo-della-telecamera)
oppure concedi
[l’autorizzazione alla telecamera per un ospite](#condividere-via-internet) in
Studio.

#### Viste e riprese

- Il pannello mobile si apre nella vista **TV** predefinita. Passa fra **TV**,
  **Abitacolo**, **Inseguimento** e **Aerea** senza cambiare pilota. Quando
  cambi pilota, Studio mantiene la visuale scelta.
- Sotto le viste di LFS, **Riprese** ne offre tre proprie di Studio che
  viaggiano con l’auto. **Frontale** la guarda da davanti, con chi la
  insegue nell’inquadratura. **Laterale** le corre accanto. **Radente** la
  segue a filo d’asfalto. Usano la vista libera di LFS, che Studio
  riposiziona a ogni posizione dell’auto, dieci volte al secondo:
  sull’immagine non viene disegnato nulla. Una vista di LFS chiude la
  ripresa. ESC nel gioco no: LFS ignora quel tasto mentre la sua telecamera
  viene spostata. **Auto** mantiene la ripresa quando passa a un altro
  pilota. LFS conserva il campo visivo dell’ultima ripresa per la propria
  vista libera (SHIFT+U).
- La quarta della fila, **Bordo pista**, non viaggia: sono telecamere
  piantate accanto all’asfalto, a circa sei metri di altezza. Ognuna ruota
  con l’auto e stringe l’obiettivo man mano che si allontana, poi la
  successiva prende il testimone lungo il giro. Studio ne calcola la
  posizione dal tracciato del circuito, circa una ogni 275 m e all’esterno
  delle curve; perciò non ce ne sono in una configurazione aperta. Non può
  sapere che cosa c’è accanto alla pista: ogni tanto una rete, un muro o un
  albero si trova davanti a una telecamera. Mentre una di esse è in onda,
  **Escludi questa telecamera** ne fa a meno su quel circuito da quel
  momento, e le vicine coprono il suo tratto; **Ripristina tutte** riporta
  quelle escluse. Studio lo ricorda per ogni circuito.

#### Pannello LFS

- **Pannello LFS** cambia l’immagine per tutti. **Gomme** mantiene aperto F9 e
  **Danni** mantiene aperto F10. **Alterna** mostra le gomme per 12 secondi e i
  danni per 6 secondi. **Disattivato** chiude questi pannelli. Cambiare pannello
  mantiene **Auto** e il pilota attuale. La visualizzazione dei pedali è
  un’impostazione separata da scegliere prima di avviare LFS.

#### Scegliere il pilota

- Scegli un pilota o fai clic su **Leader**. Usa ↑ **Pilota davanti** o ↓
  **Pilota dietro** per spostarti di una posizione disponibile in classifica
  mantenendo la visuale. Questi pulsanti seguono l’ordine di gara anche se
  un’altra auto è fisicamente più vicina in pista.
- **Inquadrato** indica il pilota confermato da LFS. **In attesa di LFS**
  significa che è in sospeso un cambio manuale. Se LFS non lo conferma, il
  pannello lo segnala.

#### Avvisi

- Il pannello elenca tutti gli avvisi attivi in ordine di posizione del pilota.
  Scorri per vederne altri. Fai clic su **Guarda** per passare al pilota
  coinvolto. L’azzurro indica un duello e porta all’inseguitore. Il color
  corallo segnala contatti con auto, muri o oggetti e mostra l’intensità
  dell’urto quando LFS comunica la velocità di avvicinamento. L’arancione indica
  i passaggi ai box, il giallo gli avvisi in pista. Gli avvisi dei box durano
  fino a sei secondi, i contatti lievi fino a tre, gli altri incidenti e gli
  avvisi in pista fino a cinque. Scompaiono prima se la situazione finisce.
- In prova e in qualifica un avviso compare quando un pilota migliora il proprio
  tempo all’ultimo intermedio. In qualifica si confronta anche l’intermedio con
  il ritmo della pole provvisoria.

#### Auto

- **Auto** si attiva quando apri questo pannello o condividi il video da
  spettatore in Studio. Se apri solo i tempi, la telecamera resta invariata.
  Auto conserva la visuale scelta e adatta la durata di ogni inquadratura
  all’azione. Privilegia la partenza, l’arrivo, le lotte in gruppo e i
  piloti che riducono il distacco. Può mantenere l’inquadratura per qualche
  secondo dopo un sorpasso. In prova segue chi sta migliorando il proprio
  tempo. In qualifica privilegia i giri che possono valere la pole,
  soprattutto nell’ultimo settore. Gli urti forti hanno la priorità. Per i
  contatti lievi premi **Guarda**. Nei momenti di calma Auto può alternare i
  piloti in pista. Cambiare manualmente pilota o visuale disattiva **Auto**.
  Se la gara viene riavviata, **Auto** resta attivo.
- Auto dice sotto gli avvisi perché mostra l’auto in onda: una lotta, un
  giro in miglioramento, un contatto, il leader. Finché una lotta continua,
  Auto la mostra a turni di sei secondi dalla vista che hai scelto e da
  un’altra: prima la ripresa **Radente** dell’auto che segue, con il rivale
  davanti nell’inquadratura, poi il suo abitacolo. La partenza di una gara
  si vede con la ripresa **Frontale** del leader, con il gruppo alle spalle.
  Quando la lotta o la partenza finiscono, Auto torna alla tua vista. Se la
  vista che hai scelto è una delle riprese, Auto la mantiene.

#### Replay e livree

In un replay multigiocatore l’Osservatore mostra *Replay* o *In pausa*. La pausa
conserva le posizioni delle auto sulla mappa e sospende **Auto**. Tornare
indietro cancella i riferimenti cronometrici e le selezioni. Seleziona di nuovo
i piloti mentre Studio ricostruisce i tempi da quel punto.

Per richiedere le livree mancanti, metti in pausa il replay in LFS e fai clic su
**Livree…** nel pannello del desktop. Alla conferma LFS torna alla schermata
iniziale e ricarica lo stesso replay al punto di pausa. I tempi e le selezioni
possono azzerarsi. Verifica le impostazioni di LFS prima di confermare. Le
livree ad alta risoluzione possono costare crediti LFS. LFS può confermare la
richiesta anche se le livree non sono disponibili.

[Torna all’indice](#indice)

## 11. Duplicazione VR

Su Windows collega il visore, avvia SteamVR e spunta
**Overlay → Schermo e VR → Duplica in SteamVR**. Il programma di installazione
per Windows include OpenVR. Se esegui Studio dai sorgenti, installa il
componente aggiuntivo `vr`. I pannelli visibili appaiono nel visore. Togliendo
la spunta a un livello lo nascondi in entrambi i punti.

### 11.1. Allineare i pannelli alla posizione di guida

Studio parte dall’origine della posizione seduta di SteamVR. Per regolare tutti
i pannelli insieme durante la duplicazione, fai clic su **Ancora qui (3 s)**.
Hai tre secondi per sistemarti in posizione di guida e guardare dritto davanti a
te con la testa in piano. Fai di nuovo clic durante il conto alla rovescia per
annullare.

Alla fine del conto alla rovescia Studio legge una volta la posizione del visore
e il suo orientamento orizzontale nel sistema di coordinate della stanza di
SteamVR. Il riferimento rimane fisso finché non disattivi la duplicazione o
imposti un nuovo ancoraggio. I pannelli restano al loro posto quando giri la
testa. Non sono collegati al cruscotto virtuale di LFS. Ripeti l’allineamento
dopo aver ricentrato la visuale o cambiato abitacolo.

### 11.2. Posizionare un livello

Seleziona un livello dall’elenco in **Schermo e VR** o usa **Posiziona in VR…**
sul livello stesso. Trascina l’indicatore nel diagramma oppure usa i comandi per
regolazioni precise.

- **Distanza** imposta la distanza in linea retta dagli occhi nella posizione di
  riferimento al centro del pannello, da 40 a 400 cm. Inclinarti avanti o
  indietro cambia la distanza effettiva dal pannello.
- **Orizzontale** va da −75° a +75°. I valori positivi spostano il pannello a
  destra.
- **Verticale** va da −60° a +60°. I valori positivi lo spostano in alto.
- **Larghezza** imposta la larghezza del pannello da 5 a 120 cm.

Studio salva automaticamente ogni livello anche con SteamVR chiuso.
**Ripristina livello** ripristina solo la posizione e la larghezza in VR di quel
livello. La disposizione sul desktop resta indipendente. Gli sfondi in VR usano
un’opacità del 90 % a prescindere dall’impostazione del monitor.

### 11.3. Controllare la connessione

- Il testo sotto la casella indica lo stato della connessione, il visore
  collegato e se SteamVR sta mostrando LFS.
- Se il tracciamento del visore non funziona durante l’allineamento, Studio
  conserva il riferimento precedente. Riprova quando il tracciamento riprende.
- Se SteamVR non è disponibile la casella si deseleziona e un messaggio spiega
  il motivo. Se chiudi SteamVR, spunta di nuovo la casella dopo averlo
  riavviato.

Se il visore mostra **NESSUN DATO**, verifica che sia in corso una registrazione
e che riceva dati da LFS.

[Torna all’indice](#indice)

## 12. Scheda Osservatore

Usa **Osservatore** per seguire prove, qualifiche o gara da un browser. Ogni
browser ha le proprie schede dei piloti e la propria mappa. Tutti gli spettatori
della trasmissione vedono la stessa telecamera di LFS.

| Attività | Da dove iniziare | Cosa serve |
| --- | --- | --- |
| Seguire una sessione in diretta o un replay multigiocatore | [Spettatore](#spettatore) | InSim. Per i tempi pubblici su questo PC non servono registrazione, video o codice. |
| Vedere la telemetria del pilota locale | [Ingegnere di pista](#ingegnere-di-pista) | Avvia la registrazione sul PC del pilota. Il pilota deve essere al volante in una sessione in diretta. Funziona anche con Solo overlay. |
| Guardare da un telefono sulla stessa rete | [Condividere la pagina](#condividere-la-pagina) · [Condividere il video in diretta](#condividere-il-video-in-diretta) | Apri l’indirizzo LAN sul telefono. Per il video inserisci nel lettore del telefono il codice mostrato in Studio. Dura cinque minuti. |
| Invitare un ospite esterno alla rete | [Condividere via Internet](#condividere-via-internet) | L’ospite richiede l’accesso dal browser. Chi lo invita inserisce il codice dell’ospite in Studio entro due minuti. Autorizza ogni browser separatamente. |
| Scegliere l’inquadratura visibile a tutti | [Condividere il controllo della telecamera](#condividere-il-controllo-della-telecamera) | Questo PC è autorizzato quando fai clic su **Apri nel browser** in **Spettatore**. Gli altri dispositivi hanno bisogno della tua autorizzazione. Scegliere un pilota sulla mappa cambia solo la tua mappa. |
| Preparare una sosta | [Prossima sosta (F12)](#prossima-sosta-f12) | Il pilota concede l’autorizzazione separatamente. Controlla l’ordine prima di inviarlo. Il pilota decide quando rientrare ai box. |
| Trasmettere una gara con le grafiche | [Monitor, Regia e grafiche](#1210-monitor-regia-e-grafiche) | La modalità **Spettatore** e il video del gioco. |
| Ripassare i giri del tuo pilota | [Giri della sessione](#126-giri-della-sessione) | La modalità **Ingegnere di pista**. Via Internet, il permesso del pilota. |

Il normale link LAN è in sola lettura. Gli ospiti via Internet iniziano con
accesso in sola lettura. In entrambe le modalità il video è facoltativo.

### 12.1. Aprire la pagina

In Studio, **Modalità di osservazione** indica cosa serve per attivare la
modalità **Ingegnere di pista**. In **Accesso dal browser** →
**Permessi locali** puoi autorizzare il controllo della telecamera in
modalità **Spettatore** o le istruzioni per la sosta in modalità
**Ingegnere di pista**. Per gli ospiti via Internet, concedi i permessi a
ciascun dispositivo separatamente. Puoi spuntare il permesso del primo
ospite prima di creare il link. Studio ricorda **Attiva pagina Osservatore**
dopo un riavvio.

#### Avviare LFS come spettatore su Windows

1. Ferma la registrazione e chiudi LFS. In **Configura LFS… → Impostazioni di
   registrazione…** imposta **Host InSim** su questo PC (`127.0.0.1`).
2. Sul PC di gioco seleziona **Osservatore** → **Spettatore** in Studio. In
   fondo alla scheda, controlla le due impostazioni in
   **Opzioni di avvio di LFS** e fai clic su **Avvia LFS come spettatore**. La
   prima volta seleziona il file `LFS.exe` locale. Studio ricorda il percorso.
   Per cambiarlo in seguito fai clic su **Scegli LFS.exe**. Il browser non
   offre un comando di avvio.
3. Studio avvia LFS con la porta InSim indicata in
   **Impostazioni di registrazione…** (ad esempio `/insim=29999`). Non occorre
   il comando in chat. Entra in una sessione di LFS come spettatore o apri un
   replay multigiocatore. Scegli tu la sessione. Registrazione e video hanno
   comandi separati.

Per il cronometraggio basta InSim. Puoi seguire la sessione da spettatore senza
configurare OutSim né OutGauge.

All’inizio entrambe le caselle sono spuntate. Studio ricorda ogni scelta.

- **Mostra pedali in LFS** attiva gli indicatori nativi in `Screen Flags`. Nei
  replay multigiocatore sono visibili nelle viste Abitacolo e Inseguimento. TV e
  Aerea li nascondono.
- **Nascondi specchio in inseguimento** nasconde solo lo specchietto virtuale
  della vista Inseguimento (`Mirror Follow`). Gli specchietti dell’abitacolo
  restano invariati.

Togli entrambe le spunte per avviare il gioco senza leggere né scrivere
`cfg.txt`. Il programma di avvio applica un’opzione selezionata solo se esiste
una sola voce valida e occorre modificarla. Non crea mai un file mancante. Alla
chiusura di LFS ripristina solo le impostazioni che ha modificato, anche se
chiudi prima Studio. Le tue altre modifiche vengono conservate.

Se il ripristino si interrompe, chiudi LFS e riapri Studio. La procedura può
anche completare un ripristino di `OutGauge Mode` rimasto in sospeso da una
versione precedente, solo se il valore è ancora 2. Il recupero non avvia mai
LFS. Al termine fai di nuovo clic sul pulsante di avvio.

#### Spettatore

1. Usa l’[avvio come spettatore](#avviare-lfs-come-spettatore-su-windows) oppure
   apri LFS manualmente e [attiva InSim](#22-insim-in-lfs). Entra in una
   sessione o apri un replay multigiocatore su questo computer.
2. Nella scheda **Osservatore** di Studio spunta **Attiva pagina Osservatore** o
   fai clic su **Spettatore**. All’avvio la pagina mostra solo dati pubblici
   anche se sei alla guida. Un invito da spettatore condivide solo i dati
   pubblici di cronometraggio.
3. Quando la pagina è **Disponibile**, fai clic su **Apri nel browser**. Puoi
   seguire classifica, mappa, intertempi e **Azioni**. A registrazione ferma la
   pagina si apre con la **Regia** pronta e puoi scegliere anche la telecamera.
   Fai clic destro su un pilota per
   [seguirlo su una scheda](#125-piloti-seguiti).

Studio usa i dati pubblici di una registrazione InSim in diretta quando
disponibile. Altrimenti si collega direttamente tramite InSim senza registrare
CSV. L’auto inquadrata da LFS compare come le altre. Cambiare telecamera non
modifica le schede né l’auto seguita sulla mappa. Se entri a gara iniziata la
griglia potrebbe essere sconosciuta. Studio calcola il passo e ricostruisce la
cronologia man mano che riceve giri ed eventi.

#### Ingegnere di pista

1. Per condividere la tua telemetria,
   [configura OutSim e OutGauge](#21-outsim-e-outgauge). Guida in una sessione
   in diretta su questo PC e premi **● REGISTRA**. Funziona anche con
   **Solo overlay (senza registrare CSV)**.
2. In **Osservatore** seleziona **Ingegnere di pista** dopo che Studio ha
   verificato che la registrazione riceve i dati del pilota umano locale.
   L’opzione non è disponibile per gli spettatori, per le auto controllate
   dall’IA, nei replay o quando la telecamera di LFS segue un pilota remoto.
3. Apri **Pilota** nel browser per vedere la telemetria del pilota accanto al
   [video facoltativo](#trasmissione-sul-pc-di-lfs). Il video è inizialmente
   disattivato. Puoi
   [condividerlo con un altro dispositivo](#condividere-il-video-in-diretta).

Seleziona **Spettatore** per smettere di condividere la telemetria senza fermare
la registrazione. Senza un invito via Internet, Studio torna a **Spettatore** in
caso di perdita dei dati verificati, cambio di pilota o sessione, disattivazione
della pagina o riavvio di Studio. Per riprendere la condivisione seleziona di
nuovo **Ingegnere di pista**. Per mantenere collegato l’ingegnere tra una gara e
l’altra usa [Condividere via Internet](#condividere-via-internet).

### 12.2. Seguire la sessione

**Disponibile** indica che puoi aprire la pagina. In modalità spettatore,
**In attesa di InSim** indica che Studio prova a collegarsi. **InSim connesso**
indica che Studio attende i piloti in pista. Con una registrazione attiva,
**In attesa della sessione…** indica che i dati di sessione non sono ancora
arrivati. Se si perde il segnale, **Dati in pausa** indica che il browser
mantiene visibile l’ultima classifica e nasconde gli avvisi in diretta fino alla
ripresa degli aggiornamenti. Se il pilota non è più verificato, le letture
private dell’ingegnere remoto spariscono. Durante un cambio pilota il
cronometraggio pubblico resta disponibile.

Queste parole sono della scheda di Studio. La pagina ha le sue,
nell’intestazione: **in diretta**, **Replay**, **In pausa**,
**In differita** mentre guardi indietro nel video di **Monitor**,
**Cambio pilota · Tempi pubblici** durante un cambio pilota e
**In attesa della sessione…** finché non arrivano i primi dati. Dopo quattro
secondi senza risposta da Studio indica
**Nessun segnale dall’applicazione**.

Il browser cerca aggiornamenti ogni 100 ms (10 Hz). Ordine di gara, cambi di
posizione, distacchi in gara (al decimo di secondo), velocità, marcia, comandi
del pilota, confronto con il miglior giro, cronometro del giro, temperature
delle gomme, bandiere e avvisi restano in diretta. Le mappe e gli strumenti
della vista **Pilota** si muovono in modo fluido tra un aggiornamento e
l’altro, di solito a 60 immagini al secondo, anche se arrivano a intervalli
irregolari. Ciò che vedi è in ritardo di una frazione di secondo. Studio non
riceve altre richieste.

Tendenze, carburante e differenza in **Prestazioni** compaiono appena
disponibili. Restano poi invariati fino al passaggio dell’auto al successivo
intermedio o sul traguardo. Sui circuiti senza intermedi si aggiornano una volta
per giro. Un cambio di rivale o di stato, un passaggio ai box o un rifornimento
aggiorna subito le misure interessate.

Nella scheda, **Posizione** mostra il piazzamento del pilota osservato e, in
gara, il distacco dal leader. **Giro** distingue il giro del pilota da quello
del leader e indica se il pilota è ai box o ha finito. **Ultimo giro** mostra il
confronto con il miglior tempo personale. **Miglior giro** mostra quello con il
giro più veloce della sessione.

**Sessione** è la stessa pagina per tutti. **Ingegnere di pista** aggiunge
due viste, **Pilota** e **Giri**. Passando da una vista all’altra conservi
la selezione e l’auto seguita sulla mappa.

| Vista | Funzioni |
| --- | --- |
| **Sessione** | Segui in un’unica pagina la classifica, i piloti che contrassegni, il video, la mappa e le **Azioni**. È uguale nelle due modalità. |
| **Pilota** | Solo in **Ingegnere di pista**. Segui [la tua telemetria](#123-pannello-del-pilota-osservato) in dettaglio, con le auto che ti circondano e i piloti che segui. Su desktop trovi a lato mappa e **Azioni**. |
| **Giri** | Solo in **Ingegnere di pista**. Ripercorri [i giri della sessione](#126-giri-della-sessione) man mano che terminano e confrontane due sulla mappa, nei grafici e curva per curva. |
| **Mappa** | Solo sul telefono e sugli altri schermi stretti, che mostrano una cosa alla volta. Riunisce il circuito e il pannello [Azioni](#leggere-le-azioni). |

Il pulsante con quattro angoli nell’intestazione mostra l’intero Osservatore a
schermo intero. Premilo ancora per uscire. Compare quando il browser supporta lo
schermo intero per una pagina. Il pulsante del lettore ingrandisce solo il
video.

In **Sessione** le [schede](#125-piloti-seguiti) dei piloti contrassegnati
compaiono sotto la classifica. Su desktop, **Ingrandisci** nell’intestazione
della mappa dà al circuito la maggior parte della pagina e **Indietro**
ripristina la vista precedente. Se **Classifica** è stretta, usa il pulsante
delle colonne per vedere tutti i tempi. Scorri lateralmente mantenendo fermi i
nomi e premi di nuovo il pulsante per la vista compatta.

Su un telefono concentrati su un’attività per vista. Apri **Mappa** per il
circuito e le **Azioni**, poi torna a **Sessione** per la classifica.

| Nel browser | Contenuto |
| --- | --- |
| Intestazione | Circuito, tipo di sessione, giro del leader e avanzamento quando il totale è noto, giro più veloce e pilota. La spia gialla si accende quando LFS segnala un’auto lenta o ferma, con i nomi dei piloti coinvolti accanto. La bandiera a scacchi compare quando il vincitore ha tagliato il traguardo. Porta anche l’immagine della barra dei menu di Studio ([Personalizzazione](#143-personalizzazione)). |
| **Classifica** | In gara le auto sono elencate per posizione con distacco dal leader, intervallo dall’auto davanti, tempi sul giro e soste. In prova e in qualifica sono ordinate per miglior giro. |
| **Pilota osservato** | Posizione, giro, distacchi e gli [strumenti](#123-pannello-del-pilota-osservato) dell’auto. I due mezzi quadranti confrontano il pilota con il suo miglior giro della registrazione nello stesso punto. |
| **Circuito** | Le frecce senza numeri indicano l’orientamento di ogni auto. Una **P** identifica le auto in corsia box. Una legenda accanto alla mappa indica il nome di ogni colore in uso. |

#### Leggere la mappa

- In entrambe le modalità la freccia di un pilota selezionato ha il colore della
  scheda. A è blu elettrico, B fucsia, C ciano e D lilla. In
  **Ingegnere di pista** una scheda non cambia mai il colore della tua auto.
  Svuota la scheda per ripristinare il colore abituale del pilota. Le
  assegnazioni non modificano la mappa dell’overlay.
- Per gli altri piloti, i primi tre posti di una gara sono oro, argento e
  bronzo in entrambe le modalità. In **Ingegnere di pista** la tua auto resta
  verde anche sul podio.
  **Spettatore** mostra gli altri in bianco. In prova e in qualifica solo i
  piloti con un giro cronometrato possono rientrare nei primi tre.
  **Ingegnere di pista** usa per gli altri i
  [colori dell’overlay](#108-mappa-in-diretta-e-colori).
- In gara entrambe le modalità dell’Osservatore usano il distacco della
  classifica. Un’auto ad almeno un giro intero dal leader ha una freccia vuota o
  un quadrato vuoto se manca l’orientamento. Il simbolo conserva il colore, la
  **P** in corsia box e l’eventuale alone bianco.
- Una linea grigia indica il percorso dei box su 83 tracciati, di cui 16
  con due percorsi distinti. Gli estremi non delimitano la zona del limite di
  velocità. La **P** compare accanto all’auto dall’ingresso all’uscita dei box,
  anche durante un drive-through. Il ritorno diretto in garage rimuove l’auto
  finché non rientra in pista. Un quadratino indica che manca l’orientamento.

#### Leggere la classifica

- La posizione in viola identifica il giro più veloce in gara, la pole o il
  miglior giro in prova, anche quando il miglior tempo è nascosto. A parità di
  tempo in qualifica, la pole va solo al primo in classifica. L’ultimo giro è
  viola per il record della sessione, verde per un primato personale e rosso
  per un giro più lento. Classifica, schede dei piloti e overlay
  **Info sessione** sul desktop condividono questi colori.
- Una linea sottile accanto alla posizione confronta il tempo trascorso fino
  all’ultimo intermedio con lo stesso punto del miglior giro completo del
  pilota. Verde indica vantaggio e rosso ritardo. Se manca un intermedio
  confrontabile o i tempi coincidono, la linea non compare.
- Nella classifica di gara dell’Osservatore il colore del distacco dal leader o
  dell’intervallo dall’auto davanti confronta gli ultimi due rilevamenti
  ufficiali. Il verde indica che si è ridotto e il rosso che è aumentato.
  L’avversario deve essere lo stesso in entrambi i rilevamenti.
- In classifica una freccia verde indica un guadagno di posizione e una rossa
  una perdita. Rimangono visibili per circa 12 s. In gara un numero con segno
  accanto alla posizione indica il saldo dalla partenza. Ad esempio P5 con `+3`
  significa che il pilota è partito ottavo. Serve la griglia completa acquisita
  prima che le auto si muovano.
- **Classifica**, schede A–D e intestazione **Pilota** mostrano gli stessi
  avvisi. Vedrai solo penalità attive e una croce grigia per i ritiri. In
  classifica le lettere A–D e l’indicatore di inseguimento sulla mappa
  identificano le auto scelte. **Box** mostra il numero di soste.
- `DT` indica un drive-through, `SG` uno stop-and-go e `+30 s` o `+45 s` una
  penalità di tempo. L’etichetta scompare quando LFS rimuove la penalità. Studio
  mantiene l’ordine comunicato da LFS senza applicare autonomamente la penalità.
- Consulta [Azioni](#leggere-le-azioni) per bandiere, ingressi e uscite dai box,
  riparazioni, incidenti e cambi pilota. Lo schema dell’auto in **Pilota**
  mostra le [spie del cruscotto](#123-pannello-del-pilota-osservato).
- I [tempi di settore](#124-confrontare-i-settori-in-diretta) si aggiornano a
  ogni intermedio InSim e sul traguardo. Il viola indica il miglior settore
  della sessione. Il verde indica un primato personale o un settore più veloce
  dello stesso settore nel miglior giro del pilota. Il rosso segnala un settore
  più lento rispetto a quel giro. I colori sono provvisori fino alla fine del
  giro. I settori precedenti restano attenuati finché non vengono sostituiti.
  Due intermedi danno tre settori. Se non ci sono intermedi, la tabella omette
  queste colonne, come sugli schermi stretti. Contrassegna un pilota per
  vederne i settori su una scheda.

#### Individuare i momenti salienti in pista

- In gara cerca i distacchi ridotti in **Classifica**. Il colore di
  **Intervallo** mostra se l’inseguitore guadagna o perde tempo. In modalità
  **Spettatore** anche il [pannello di regia](#109-regia) elenca i duelli. C’è
  un duello quando due piloti in posizioni consecutive restano entro un secondo
  di distacco per almeno due secondi.
- In prova e in qualifica, **Giri in miglioramento** confronta il tempo cumulato
  fino all’ultimo intermedio con lo stesso punto del miglior giro completo del
  pilota. In qualifica hanno la priorità i piloti in vantaggio sul giro della
  pole provvisoria a quell’intermedio. La fascia sopra la classifica mostra fino
  a tre piloti. Fai clic sull’intestazione per comprimerla.

#### Leggere le azioni

Scorri le **Azioni** sotto la mappa o il video della scheda
[Monitor](#monitor). Ogni riga riporta un evento pubblico confermato
ricevuto dall’Osservatore. Il più recente appare in alto. Studio conserva
fino a 40 voci in memoria. Il browser recupera gli aggiornamenti quando la
mappa è visibile o la trasmissione richiede il registro degli eventi. Attiva
**Solo eventi principali** per nascondere gli intertempi e i normali tempi
sul giro mantenendo visibili primati personali, record di sessione e avvisi.

L’Osservatore e gli overlay di sessione, traffico e telecamera mostrano i colori
e i simboli dei nomi forniti da LFS. Ogni azione conserva il nome usato al
momento dell’evento, anche se il pilota lo cambia o si disconnette. I colori dei
nomi non influiscono sui simboli della mappa.

- Cerca i primati personali, il giro più veloce in gara o in prova e la pole
  provvisoria in qualifica. Tutti e tre i tipi di sessione mostrano gli
  intertempi e i giri cronometrati. In gara compaiono anche cambi al comando,
  ritiri e arrivi. La posizione all’arrivo è provvisoria e compare solo quando
  l’ordine è chiaro.
- Segui ingressi e uscite dai box, numero della sosta e riparazioni in corso o
  completate. Le voci delle riparazioni indicano le zone interessate quando
  note.
- Un cambio pilota confermato indica chi cede il volante, chi lo prende e il
  giro, se noto. Cambiare solo il nome non conta mai come cambio pilota.
- Gli incidenti comprendono uscite di pista, contatti con il muro, contatti fra
  auto e urti con oggetti. Per gli impatti con auto e oggetti il registro può
  indicare l’intensità e la velocità di avvicinamento in km/h. Un impatto è
  lieve sotto 5 km/h, moderato da 5 a meno di 20 km/h e forte da 20 km/h. La
  velocità di avvicinamento non misura i danni. Una segnalazione di uscita di
  pista da sola non conferma un taglio.
- Le bandiere blu e gialle hanno voci separate per l’inizio e la fine
  dell’avviso. Le penalità appaiono quando vengono segnalate. Se una penalità
  scompare, il registro la identifica senza dedurre il motivo.

#### Seguire un’auto sulla mappa

Per localizzare un pilota, fai clic o tocca la sua riga in classifica, la sua
freccia sulla mappa, la sua scheda o il suo nome in **Giri in miglioramento**.
La riga viene evidenziata e un alone bianco circonda la freccia. Se hai
ingrandito la mappa e l’auto è fuori dall’immagine, un segno sul bordo ne
indica la direzione. Fai di nuovo clic sullo stesso pilota o premi
<kbd>Esc</kbd> per togliere l’evidenziazione. Le schede, l’auto seguita sulla
mappa e la telecamera di LFS non cambiano.

Fai clic destro su una riga della classifica, una freccia della mappa o una
scheda per aprire il menu del pilota. Su un touchscreen tieni il dito premuto.

- Scegli **Contrassegna come** e una lettera da A a D per assegnare una
  [scheda](#125-piloti-seguiti). Se il pilota ne ha già una, il menu offre
  **Libera** per quella scheda e disabilita le altre lettere.
- **Segui sulla mappa**, indicato da un mirino, centra la mappa su quell’auto.
  Se la stai già seguendo, il menu propone **Mappa completa**.
- **Inquadra in LFS** porta quel pilota nell’inquadratura e mantiene la
  visuale. Appare solo in un browser
  [autorizzato alla regia](#condividere-il-controllo-della-telecamera).

La mappa si apre sull’intero circuito. Sotto, con opacità del 35 %, c’è
l’immagine aerea calibrata che Studio include per ogni ambiente di LFS.
Seguendo un’auto l’opacità sale al 68 % per distinguere meglio la sede
stradale agli incroci. L’Osservatore fornisce solo l’immagine inclusa in
Studio per l’ambiente attuale. Le tue immagini dei circuiti restano sul tuo
PC.

Una configurazione aperta, come BL1X, non ha un tracciato proprio. La mappa
si apre allora sulle strade del suo ambiente e mostra l’immagine aerea sotto
le auto con opacità del 68 %, senza bordi della pista, settori né numeri
delle curve. Un’auto che esce da quelle strade resta sulla mappa. Layout
Square (LA) non ha strade: lì la mappa si apre sulle auto e sui punti dove
hanno girato. La mappa di **Giri** mostra la stessa immagine sotto i giri.

Su una pista senza un tracciato proprio, la mappa impara dove passano le
auto. Dove hanno girato compare una fascia chiara, che si completa nei
primi giri: così il percorso di una configurazione aperta o di un
tracciato di coni si vede anche senza mappa della pista. Dipende dal
livello **Bordi della pista**. La pagina la conserva per la sessione
mostrata e in nessun altro posto: una pagina aperta più tardi parte da
zero, e una nuova sessione ricomincia.

Con **Livelli**, nell’intestazione della mappa, scegli che cosa la mappa
disegna del circuito. Sono i
[livelli della mappa dell’analisi](#1312-livelli-e-calibrazione):
**Immagine aerea**, **Bordi della pista**, **Numeri delle curve**,
**Traguardo e settori** e **Traiettoria teorica**. Tutti tranne l’ultimo
partono spuntati, e un livello che il circuito non ha appare in grigio. Il
browser ricorda la tua scelta, che vale per tutte le mappe della pagina. Se
l’immagine non si carica, deseleziona **Immagine aerea** e spuntala di nuovo
per riprovare.

Nell’intestazione della mappa usa **Segui sulla mappa** per scegliere un pilota
per posizione e nome. La mappa si centra sull’auto con il nord in alto. I segni
degli intermedi restano visibili. Lo stesso mirino appare accanto al nome del
pilota in classifica. Questa scelta non modifica la telecamera di LFS.

**Traiettoria teorica** è disponibile solo in **Ingegnere di pista**.
Disegna con trattini bianchi la linea della mappa dell’analisi.

Regola lo zoom con + e − o con la rotellina. Trascina la mappa per spostarla.
Su uno schermo tattile usa due dita per regolare lo zoom e spostare la mappa.
Premi **Reimposta zoom** o fai doppio clic lontano dalle frecce per
ripristinare l’inquadratura iniziale e continuare a seguire lo stesso pilota.

Scegli **Mappa completa** nell’elenco o usa il pulsante **Mappa completa** per
tornare indietro con un clic. Anche la perdita della posizione dell’auto
ripristina la vista dell’intero circuito. Cambiare o svuotare una scheda non
modifica l’auto seguita sulla mappa. Ogni browser controlla la propria mappa
indipendentemente da telemetria e overlay.

### 12.3. Pannello del pilota osservato

In **Ingegnere di pista** apri **Pilota** per vedere la telemetria del
pilota osservato, le spie del cruscotto e **Ultima sosta**. Quando il pilota
autorizza in Studio le istruzioni ai box, accanto al titolo del pannello
compare **Prossima sosta** per [preparare la sosta](#prossima-sosta-f12).

Il pannello **Pilota osservato** conserva le letture e i riferimenti automatici
di settore quando contrassegni altri piloti. Un trattino indica un dato
mancante. Un cambio pilota avvia una nuova cronologia del passo e delle gomme
anche se i due piloti condividono l’auto.

Il pannello è il cruscotto dell’auto osservata. Quadranti, spie e schermi sono
quelli dell’[overlay](#101-i-26-livelli), con le scale e i limiti che il pilota
ha impostato lì. Ogni auto è la freccia che ha sulla mappa, dello stesso colore.
Senza segnale gli strumenti restano al loro posto, vuoti.

In gara la parte alta del pannello mostra anche il distacco in secondi dalle
auto davanti e dietro, e quanto è cambiato ciascuno nell’ultimo giro. Il verde è
una buona notizia per il pilota osservato: si avvicina all’auto davanti o si
allontana da quella dietro. Accanto, tre spie dell’overlay sono sempre visibili.
La blu si accende con la bandiera blu del pilota osservato. La gialla si accende
quando LFS segnala un’auto lenta o ferma. L’arancione resta accesa finché il
limitatore box è inserito e lampeggia se l’auto supera il limite.

- **Δ tempo** e **Δ velocità** sono i quadranti delta dell’overlay. La lancetta
  è verticale quando il pilota è alla pari con il suo miglior giro della
  registrazione, nello stesso punto della pista. Il verde è un guadagno e il
  rosso una perdita. Il tempo è in diretta e ha un solo decimale, così lo leggi
  a colpo d’occhio.
- **Prestazioni** mostra il cronometro del giro in corso. Il delta personale
  confronta il tempo cumulato fino all’ultimo intermedio con lo stesso punto del
  miglior giro. Al traguardo confronta il giro completato con il precedente
  migliore. **Med. 3 g.** richiede tre giri cronometrati completi consecutivi
  senza passaggi ai box. Sotto compaiono i
  [tempi di settore in diretta](#124-confrontare-i-settori-in-diretta).
- **Comandi del pilota** ha il tachimetro e il contagiri, con il giallo e il
  rosso che seguono il limite impostato dal pilota. Tra i due ci sono la marcia,
  il volante e i pedali del livello **Pedali e sterzo**. Ogni pedale si riempie
  secondo la percentuale inviata in diretta da OutGauge, scritta sopra. Il
  volante gira quattro volte più delle ruote anteriori, così vedi le piccole
  correzioni. Il numero è l’angolo reale delle ruote in gradi, con una freccia
  verso il lato in cui girano, e richiede OutSim esteso (`OutSim Opts 1ff`). Il
  volante impugnato dal pilota può ruotare di un angolo diverso. Le letture
  usano solo la telemetria del pilota locale e funzionano anche senza video. Un
  trattino (—) indica un dato assente. Un pedale allo 0 % è completamente
  rilasciato.
- **Aderenza** mostra le quattro gomme dall’alto. Le anteriori (FL, FR) sono sopra
  le posteriori (RL, RR), con destra e sinistra viste dal pilota. Sono quelle
  del livello **Aderenza** dell’overlay. Ciascuna si svuota man mano che perde
  aderenza e si accende per intero quando si blocca, pattina o scivola, con
  [gli stessi colori e simboli](#105-leggere-laderenza-di-ogni-ruota). In questa
  pagina un simbolo rimane acceso per circa un secondo dall’ultima rilevazione.

  Accanto alle gomme, uno schermo mostra come va la loro aderenza da un giro
  all’altro, come il [livello dell’overlay](#101-i-26-livelli)
  **Andamento dell’aderenza**. La linea spessa gialla è la media delle quattro
  gomme in ciascuno degli ultimi dieci giri interi e quelle sottili sono le
  gomme. I valori accanto sono quelli dell’ultimo giro, e **Andamento** è
  quanto cambia la media a ogni giro. Il numero di giri è accanto al titolo. Il
  livello scende quando le gomme danno meno, e anche quando il pilota chiede
  loro di più: leggilo accanto a **Passo**.

  Le spie tra le gomme rispecchiano il campo `ShowLights` di OutGauge per l’auto
  osservata, anche ai box. L’icona del motore arancione indica danni e quella
  rossa con `!` danni gravi. Le spie di pressione dell’olio e batteria sono
  rosse. La riserva di carburante è arancione. Più spie possono apparire
  insieme. Passa il puntatore su un simbolo per vederne il nome. Anche i lettori
  di schermo possono leggere le etichette.

  LFS determina quando si spengono le spie. Spariscono se mancano i dati. Una
  sosta ai box, il motore spento o la perdita del segnale non confermano mai una
  riparazione. L’Osservatore non deduce i danni delle altre auto.
- **Strategia** ha i due schermi del carburante dell’overlay. Quello in alto
  mostra il carburante rimasto nel serbatoio. Quello in basso mostra
  l’autonomia, con [il consumo medio](#106-stimare-il-carburante-allarrivo)
  accanto. Nelle gare a giri i piloti nello stesso giro del leader hanno anche,
  accanto alla bandiera a scacchi, una stima all’arrivo, in giri e in parte del
  serbatoio. Ad esempio, con un consumo del 2 % del serbatoio per giro, `−0.5`
  giri indica che manca l’1 % del serbatoio. La stima all’arrivo scompare ai
  box, a gara finita o quando si perde il segnale, e **Δ velocità** mostra un
  trattino.
- **Traffico in pista** mostra le auto che ti circondano in pista, come il
  [livello dell’overlay](#107-distinguere-gli-avversari-dal-traffico) con lo
  stesso nome. La tua riga resta al centro. Sopra vedi fino a tre auto che ti
  precedono e sotto fino a tre che ti seguono, ciascuna con la distanza in
  metri. Include i doppiati ed esclude le auto ai box.
- **Cerchio di gara** mostra tutte le auto lungo il giro, come il
  [livello dell’overlay](#107-distinguere-gli-avversari-dal-traffico) con lo
  stesso nome. Il traguardo è in alto e le auto girano in senso orario,
  ciascuna con la freccia che ha sulla mappa. Un’auto in corsia box è più
  piccola e sta all’interno della pista. Serve a valutare fra quali auto una
  sosta ai box farebbe rientrare il pilota. La pagina non calcola nulla.
- **Radar** mostra i 360° attorno al pilota osservato, con il muso dell’auto in
  alto. Usa la stessa portata, gli stessi anelli, lo stesso zoom automatico e le
  stesse spie dell’overlay: quella rossa di un lato si accende quando da quella
  parte un’auto entra nell’anello rosso. La portata è accanto al titolo. Il
  radar funziona anche con video e overlay disattivati. Cambiando schede o auto
  seguita sulla mappa resta centrato sull’auto osservata. Rimane vuoto quando si
  perde la posizione di quell’auto.
- **Traiettoria teorica** mostra la pista e
  [la traiettoria sotto l’auto](#la-traiettoria-sotto-la-tua-auto), con il
  traguardo, la fine di ogni settore e la corsia box. Le cifre sono la parte di
  questo giro e del precedente che il pilota ha percorso su di essa.
- **Passo** disegna gli ultimi dieci giri interi del pilota osservato e, in
  gara, quelli delle auto davanti e dietro in classifica, come il
  [livello dell’overlay](#101-i-26-livelli) con lo stesso nome. Il numero di
  giri è accanto al titolo.
- **Gomme** disegna la temperatura dell’aria in ogni gomma, settore per
  settore, negli ultimi dieci giri interi. Il titolo riporta
  **Aria per settore °C**. Ogni gomma ha il colore che la sua ruota ha in
  **Analisi**, e accanto alla sua linea c’è la lettura attuale. Sotto il
  disegno vedi quale asse e quale lato dell’auto sono più caldi, e di quanto.
  Una `Ø` davanti indica che si confrontano le medie degli ultimi giri
  completi, al massimo tre. Fino al primo giro completo, e dopo un passaggio
  ai box, si confrontano le letture attuali.

  Nel corso di un giro la temperatura dell’aria varia di qualche grado: per
  questo ogni settore ha il suo punto. LFS invia solo la temperatura
  dell’aria, perciò l’Osservatore non giudica se una gomma è nel suo
  intervallo migliore. Le temperature compaiono solo nel pannello del pilota,
  mai sulla mappa del circuito.
- **Piloti seguiti** mostra le stesse [schede](#125-piloti-seguiti) di
  **Sessione** per i piloti che hai contrassegnato come A, B, C o D. Per
  contrassegnare un pilota senza uscire da **Pilota**, fai clic destro sulla
  sua freccia nella mappa.

### 12.4. Confrontare i settori in diretta

In **Prestazioni**, **Settori (s)** indica il tempo trascorso in ciascun
settore. Classifica, schede dei piloti e pannello del pilota osservato si
aggiornano a ogni intermedio. Su un circuito con tre settori il primo
intermedio aggiorna S1 mentre S2 e S3 mostrano ancora i tempi del giro
precedente attenuati. Un trattino (—) indica che manca il tempo. Il passaggio
sul traguardo conferma ed evidenzia brevemente l’ultimo settore mentre gli
altri si attenuano.

In **Ingegnere di pista** ogni differenza appare appena i due tempi sono
confrontabili. Il pannello sottrae il riferimento automatico dal tuo tempo di
settore. Un valore negativo verde indica un guadagno, uno positivo rosso una
perdita.

| Sessione | Riferimento automatico | Quando è disponibile il confronto |
| --- | --- | --- |
| Prove | **Personale precedente** | Ogni giro usa il miglior giro del pilota registrato al momento di iniziarlo. I tempi attenuati mantengono il riferimento del giro precedente. |
| Qualifiche | **Personale precedente** e miglior giro di P1 o di P2 se il pilota osservato è in testa | Per il personale vale la stessa regola. Ogni riferimento richiede un tempo registrato per quel settore. |
| Gara | **Davanti** e **Dietro** in classifica | Entrambe le auto devono aver completato lo stesso settore nello stesso numero di giro. Ogni lato si aggiorna indipendentemente. |

Supponiamo che P5 e P6 abbiano completato il giro. Per P5 la riga `Dietro · P6`
mostra `−0.292` in S1, `+0.230` in S2 e `−0.174` in S3. L’inseguitore ha
guadagnato 0,230 s in S2, ma il pilota osservato è stato più veloce di 0,236 s
sull’intero giro. Alla radio potresti dire «Ti riprende due decimi nel secondo
settore. Sei più veloce negli altri due».

Per verificare se il vantaggio aumenta guarda **Intervallo** nella classifica di
**Sessione**. Nella tua riga il verde significa che ti avvicini all’auto davanti
e il rosso che si allontana. Nella riga sotto il verde significa che
l’inseguitore si avvicina a te.

### 12.5. Piloti seguiti

Contrassegna fino a quattro piloti per tenerne d’occhio le prestazioni: apri
il [menu](#seguire-unauto-sulla-mappa) di un pilota e scegli
**Contrassegna come** con una lettera da A a D. Ogni pilota può avere una
sola lettera. Per toglierla scegli **Libera** in quel menu.

Le schede sono uguali nelle due modalità. Compaiono sotto la classifica in
**Sessione**, sotto l’immagine in **Monitor** e in **Pilota**. Fai clic su
una scheda per localizzare il suo pilota in classifica e sulla mappa.

Ogni scheda mostra posizione, nome e velocità del pilota, il suo giro, il
distacco dal leader, l’intervallo dall’auto davanti, l’ultimo giro, la media su
tre giri, il miglior giro e tutti i settori. Tempi e colori sono quelli della
classifica. Gli unici avvisi sono le penalità attive e una croce grigia per i
ritiri.

In prova e in qualifica il distacco è la differenza dal miglior giro della
sessione. Al posto dell’intervallo, `Δ S1`, `Δ S2` o `Δ S3` confronta il giro
in corso con il miglior giro del pilota fino a quell’intermedio, se gli
intertempi di quel giro sono disponibili.

La velocità è in km/h, anche ai box quando LFS la comunica. Un’auto ferma
indica `0`. Un trattino indica che non c’è un dato InSim recente.

Durante un cambio pilota le schede, l’alone bianco e il monitoraggio sulla mappa
restano associati all’auto. Nome e colori si aggiornano per il nuovo pilota.
Consulta [Azioni](#leggere-le-azioni) per vedere chi ha ceduto il volante, chi
l’ha preso e il giro, se noto. Un’auto sostitutiva non eredita la selezione.

**Med. 3 g.** comprende i giri registrati prima di aprire la pagina. Per il
pilota osservato coincide con il
[pannello del pilota](#123-pannello-del-pilota-osservato). Per gli altri piloti
il primo passaggio sul traguardo dopo la connessione di InSim o dopo
un’interruzione della serie fissa il punto di partenza. Lo stesso pilota deve
poi completare tre giri cronometrati consecutivi senza passare dai box. Finché
la media non è affidabile appare un trattino (—).

In **Ingegnere di pista** un punto verde identifica il pilota osservato in
classifica. Per confrontarlo con le auto davanti e dietro usa i
[riferimenti automatici](#124-confrontare-i-settori-in-diretta).

### 12.6. Giri della sessione

In **Ingegnere di pista**, apri **Giri** per ripercorrere i giri della
sessione man mano che il pilota li completa e per confrontarne due. La
vista elenca i giri completi e cronometrati che la registrazione salva,
quindi con **Solo overlay (senza registrare CSV)** resta vuota. Un’altra
auto, un altro circuito o un altro pilota fanno ripartire l’elenco.

La pagina mostra soltanto i giri. Non ha modo di salvarli e non lascia
nulla sul dispositivo dell’ingegnere: chiudendo la pagina vengono
dimenticati. I file restano sul PC del pilota.

Su questo PC e nella tua rete locale, **Giri** compare ogni volta che la
pagina mostra la telemetria del pilota. Un ospite via Internet la ottiene
solo finché tieni spuntata
[**Consenti a questo ingegnere di vedere i miei giri**](#condividere-via-internet)
per quel dispositivo.

Il primo blocco riguarda lo stint in corso.

- Quattro cifre lo riassumono: **Miglior giro**, **Tempo medio** con il
  numero di giri considerati, **Miglior tempo teorico**, che somma i
  migliori settori, e **Consumo per giro** con i giri che il carburante
  rimasto consente. La media esclude una partenza dalla griglia e i giri
  di ingresso e di uscita dai box.
- L’elenco ha il giro più recente in alto, con il tempo, i settori e il
  carburante consumato, come quota del serbatoio. Il verde indica il
  miglior giro e il miglior settore di ogni tipo. **Partenza** e **Box**
  segnalano una partenza dalla griglia e un giro con una sosta ai box.
  Quando gli stint sono più di uno, ognuno ha il suo titolo.
- **Passo** disegna i tempi dello stint, con un punto verde sul giro
  migliore e punti grigi su quelli che non contano. Accanto al titolo ci
  sono l’andamento in secondi al giro e **Costanza**, la dispersione dei
  tempi.
- **Velocità massima** disegna la velocità più alta di ogni giro dello
  stint, con un punto verde sui giri che hanno raggiunto il valore migliore,
  riportato accanto al titolo. Vi si notano una scia, il vento o un’auto
  danneggiata.

Il secondo blocco confronta due giri. Il giro che guardi, contrassegnato
con `L`, è il più recente finché **Segui l’ultimo giro** è spuntato. Fai
clic su un giro dell’elenco, o sceglilo nel primo elenco a discesa, per
guardarne un altro. Il riferimento, contrassegnato con `R`, è il migliore
degli altri giri, a meno che tu ne scelga uno nel secondo elenco a discesa.
La cifra grande accanto è la differenza fra i due tempi. Un giro solo viene
mostrato da solo.

La mappa è quella delle altre viste, con gli stessi **Livelli**, lo stesso
zoom e gli stessi gesti. Disegna entrambi i giri, e un’auto segna il punto
che guardi nei grafici. L’elenco accanto a **Livelli** sceglie con che cosa
si colora il giro, come
[nella mappa dell’analisi](#1311-colorare-i-giri): **Giro**,
**Tempo guadagnato / perso**, **Velocità**, **Acceleratore / freno** o
**Stato gomme**. Finché non scegli, due giri sono colorati in base al tempo
guadagnato o perso e un giro solo mantiene il suo colore. Una scelta per
cui la registrazione non ha dati appare in grigio. La scala è sotto la
mappa, e il browser ricorda la tua scelta.

**Curva per curva** è la [tabella di
Studio](#51-confrontare-una-curva-con-il-riferimento), con le stesse
colonne. La cifra tra parentesi è la variazione rispetto al riferimento e,
per i pedali, quanti metri prima o dopo in pista. **Rettilinei** e **Giro**
completano la somma: le righe danno insieme la differenza fra i due giri.
Fai clic su una curva e la mappa la ingrandisce, i grafici la mostrano con
100 m per lato e l’auto si porta al suo punto di corda. Fai clic su **Giro**
per rivedere il giro intero.

In **Oltre il limite [s]**, ogni cosa che hanno fatto le gomme ha un
piccolo segno del colore della sua spia sulle gomme, con i suoi secondi:
rosso per il bloccaggio, bianco per il pattinamento e blu per lo
scivolamento. Lo scivolamento dice quale asse è scivolato, **Davanti** o
**Dietro**, o tutti e due su due righe. Ogni tipo tiene lo stesso posto
in tutte le righe, e puntando un segno si legge che cos’è.

I grafici disegnano **Δ tempo**, **Velocità**, **Acceleratore e freno**,
**Sterzo** e **Marcia** lungo il giro, con il riferimento a linea
tratteggiata. Le fasce numerate sullo sfondo sono le curve. Passa il
puntatore sui grafici, o toccali, per leggere i due giri in quel punto e
vedere lì l’auto sulla mappa. Il punto resta segnato quando il puntatore
esce. Ingrandisci con la rotellina del mouse, con due dita o con + e −.
Con lo zoom attivo, trascina con il mouse per spostarti lungo il giro.
**Reimposta zoom** o un doppio clic mostrano di nuovo il giro intero.

Il secondo elenco a discesa offre anche **Altre auto**: il giro migliore
di ciascuna delle altre auto della sessione in corso, il più veloce per
primo, con chi l’ha fatto. Scegline uno per mettere accanto il giro del
tuo pilota. LFS dice dove si trova ogni auto dieci volte al secondo, e
nulla dei suoi pedali. Quel giro ha quindi il tempo lungo il giro, la
velocità e la traiettoria sulla mappa, e **Acceleratore e freno**,
**Sterzo** e **Marcia** mostrano solo il tuo pilota. In
**Curva per curva**, **Rallenta [m prima]** prende il posto di
**Freno [m prima]**: dove ciascuno dei due ha cominciato a perdere
velocità prima del punto di corda, cioè dove un pilota alza il piede
quando lo fa prima di frenare. I tempi sul giro sono quelli di LFS, e il
tempo di ogni curva è dato al centesimo di secondo.

Il giro di un’altra auto conta quando LFS lo ha cronometrato, e solo se
l’auto lo ha fatto da traguardo a traguardo senza passare dai box, senza
un reset e senza un vuoto nelle sue posizioni. I giri sono quelli di
questa sessione: un riavvio li dimentica. Sono offerti sui circuiti di cui
l’applicazione ha una tabella, appena il tuo pilota ha un giro con cui
confrontarli. In linea, la posizione di un’auto in ritardo è meno esatta,
e il suo giro anche.

### 12.7. Soste ai box

Con il permesso del pilota, l’ingegnere di pista prepara la prossima sosta
dalla pagina e legge che cosa è stato fatto nell’ultima.

#### Prossima sosta (F12)

Il pilota può autorizzare un ingegnere fidato a preparare la prossima sosta. Il
momento del rientro resta a discrezione del pilota. Usa una registrazione in
diretta con InSim sullo stesso PC di Studio e LFS. Il video è facoltativo.

1. In **Osservatore → Ingegnere di pista** attendi che il pilota locale venga
   identificato in pista. Il normale link dei tempi resta in sola lettura. Su
   questo PC spunta **Consenti istruzioni per la prossima sosta (F12)** e poi
   fai clic su **Apri nel browser**. Per un altro dispositivo su una LAN fidata
   usa **Copia link comandi box**. Mantieni privato il link. Chiunque lo abbia
   può modificare le istruzioni per quella sosta. Per ogni sosta metti di nuovo
   la spunta e usa un nuovo link.
2. Via Internet spunta
   **Consenti a questo ingegnere di gestire le soste (F12)** nella riga del
   dispositivo connesso. Scegliere un altro dispositivo trasferisce il
   controllo. In gara, l’ingresso ai box o un cambio pilota sospende
   l’autorizzazione. Si riattiva senza un nuovo codice quando torni in pista
   con la stessa auto nella stessa gara, purché il dispositivo sia ancora
   autorizzato. Togli la spunta per revocarla anche durante la sospensione.
   Fuori gara concedi di nuovo l’accesso per ogni sosta. Puoi mettere la spunta
   anche [prima di creare il link](#condividere-via-internet).
3. Apri **Pilota** nel browser e seleziona **Prossima sosta** accanto a
   **Pilota osservato**. Il collegamento compare quando hai l’autorizzazione e
   l’auto può ricevere istruzioni. Aprire il pannello non invia ordini. In
   **Autonomia desiderata (giri)** inserisci l’autonomia totale desiderata
   all’uscita dai box se ti fermassi adesso. Usa al massimo una cifra decimale.
   Se hai ancora carburante per 3 giri e inserisci `8,5`, serve carburante per
   altri 5,5 giri. Lascia il campo vuoto per mantenere l’attuale istruzione di
   F12. Inserisci `0` per saltare il rifornimento. Se il carburante è già
   sufficiente, l’anteprima mostra **Nessun rifornimento** e la conferma invia
   zero.
4. Per un obiettivo superiore a zero occorre il consumo misurato. L’Osservatore
   moltiplica i giri richiesti per il consumo a giro, fino a un massimo del
   100 % del serbatoio. Sottrae il livello attuale e, se manca carburante,
   arrotonda per eccesso al punto percentuale intero per inviare l’ordine a LFS.
   Ad esempio, 5,5 giri in più al 3 % per giro richiedono il 16,5 % del
   serbatoio, quindi l’ordine è del 17 %. La stima dell’autonomia considera solo
   il carburante che può ancora entrare nel serbatoio. Verificala nella bozza e
   nel riepilogo. L’arrotondamento può aumentare leggermente l’autonomia. Se la
   richiesta supera la capacità del serbatoio, nemmeno il pieno sarà
   sufficiente. Nelle gare a giri il margine all’arrivo confronta questa
   autonomia con la distanza dal traguardo, compresa la parte restante del giro
   in corso. Entrambi i valori sono in giri. Il rosso indica un deficit, il
   giallo una riserva inferiore a mezzo giro e il verde almeno mezzo giro di
   riserva. Il margine resta nascosto senza un riferimento valido o se sei
   doppiato.
5. Per vedere i litri da aggiungere accanto alla stima in giri, il pilota
   può confermare la capacità del serbatoio dal file `CAR_info.bin`
   corrispondente nel profilo di Studio. Conferma solo se il dato è corretto
   per il pieno di questa auto. Per una mod usa come prefisso l’ID di sei
   caratteri, ad esempio `012abc_CAR_info.bin`. La casella si trova sotto
   **Permessi locali** in Studio e riporta «Serbatoio pieno per», l’auto e i
   litri.
6. Scegli se riparare i danni. In **Cambio gomme** seleziona **Sempre**, **Mai**
   o **In base all’usura** con una soglia percentuale. **Mescola anteriore** e
   **Mescola posteriore** definiscono il tipo di gomma per ogni asse. Pressione
   in bar e campanatura in gradi sono sempre visibili, inizialmente in modalità
   **Per ruota**. Scegli **Per asse** per regolare i due lati insieme. Le
   impostazioni di sinistra possono essere copiate a destra. Lasciando invariati
   il selettore e questi campi mantieni la simmetria di F12. Gli angoli delle
   ali richiedono ali regolabili.
7. **Rivedi modifiche** apre il riepilogo. Usa **Indietro** per modificarlo.
   Solo **Conferma e invia** trasmette l’ordine a LFS. Fallo prima di entrare in
   corsia box. Se una nuova lettura del carburante cambia l’ordine, controlla la
   stima aggiornata. Dopo l’invio, la quantità richiesta resta fissa anche
   mentre consumi carburante. LFS applica i limiti dell’auto e può sostituire un
   valore. Le risposte sulle pressioni usano i bar come il modulo. Senza
   risposta l’impostazione resta da confermare. Controlla F12 prima di
   riprovare. Una risposta conferma l’impostazione accettata da LFS. Verifica
   gli interventi effettuati in **Ultima sosta**. Rivedi e conferma ogni nuovo
   ordine. Una riconnessione non invia mai di nuovo un vecchio ordine.

**Cancella bozza** elimina le modifiche non inviate in questo browser. Per
ritirare le modifiche all’assetto in sospeso in LFS scegli
**Annulla modifiche all’assetto** e poi **Conferma annullamento**. Vengono
annullate anche quelle del pilota. La simmetria viene ripristinata e restano
valide le istruzioni su carburante e usura delle gomme. Verifica la scelta delle
riparazioni in F12. Revocare l’accesso lascia in gioco le istruzioni già
inviate.

**Ultima sosta** è disponibile in **Pilota** anche senza il controllo di F12.
Appena LFS segnala la fine di una sosta, mostra il tempo da fermo. Se arrivano i
dettagli dell’intervento, mostra anche numero della sosta, giri completati,
gomme montate o mantenute su ciascuna ruota, rifornimento, riparazioni e
modifiche all’assetto. Un trattino indica una gomma sconosciuta. Se rileva
l’uscita dai box, l’Osservatore può salvare l’autonomia stimata all’uscita e il
margine previsto all’arrivo. Dopo un rifornimento il margine può richiedere un
altro passaggio sul traguardo.

### 12.8. Condividere con altri dispositivi

La pagina si apre su questo PC. Altri dispositivi la aprono dalla tua rete
locale o, con un link privato, via Internet.

#### Condividere la pagina

L’accesso da altri dispositivi è inizialmente disattivato. Per un ospite esterno
alla rete usa [Condividere via Internet](#condividere-via-internet). Per un
altro dispositivo sulla tua rete locale segui i passaggi sotto. Studio ricorda
l’impostazione della rete locale dopo il riavvio.

1. Collega i dispositivi alla stessa rete fidata e spunta
   **Consenti accesso dalla rete locale**. Windows potrebbe chiedere
   l’autorizzazione.
2. Fai clic su **Copia indirizzo** e apri il link sull’altro dispositivo. Se gli
   indirizzi sono più di uno, **Copia indirizzi** ne copia uno per riga. Scegli
   l’indirizzo della rete condivisa dai due dispositivi. L’indirizzo `127.0.0.1`
   funziona solo sul computer che ospita la pagina.

La pagina locale usa HTTP e non richiede password. Con l’accesso LAN attivo,
qualsiasi dispositivo che possa raggiungere indirizzo e porta può vedere la
sessione, inclusi la telemetria e i giri del pilota in
**Ingegnere di pista**. Il codice video protegge solo l’accesso alla
trasmissione. Studio prova prima la
porta 8765. Se è occupata ne sceglie una libera e la include nell’indirizzo.
Copia di nuovo il link se cambia.

Per limitare la pagina a questo PC, disattiva l’accesso dalla rete locale e
termina ogni invito via Internet. Per chiudere la pagina a tutti togli la spunta
da **Attiva pagina Osservatore**.

#### Condividere via Internet

Puoi usare un link privato su un massimo di due browser contemporaneamente in
**Spettatore** o **Ingegnere di pista**. Ogni browser deve essere autorizzato
da chi condivide la sessione e inizia in sola lettura. Ogni spettatore può
contrassegnare fino a quattro piloti e seguire un’auto sulla mappa
indipendentemente dalla telecamera di LFS.

1. Sul PC di gioco Windows apri **Osservatore** e spunta
   **Attiva pagina Osservatore**. Lascia disattivato
   **Consenti accesso dalla rete locale**. Se stai già condividendo il video
   locale, fai prima clic su **Ferma video**.
2. Scegli **Spettatore** per i tempi pubblici. Un link da spettatore non ha mai
   accesso alla telemetria privata, anche se inizi a guidare. Per includere
   carburante, gomme e comandi di guida, avvia la registrazione e scegli
   [**Ingegnere di pista**](#ingegnere-di-pista) quando Studio ha verificato il
   pilota locale. Se non sei ancora sceso in pista, usa l’opzione del passaggio
   4.
3. Apri **Condividi via Internet**. Sul PC di gioco usa l’ultima versione
   stabile ufficiale di `cloudflared` per Windows. Se Studio non la trova,
   **Scarica cloudflared** apre la pagina di download. Salva il file su un’unità
   locale. Fai clic su **Scegli cloudflared.exe** e seleziona `cloudflared.exe`
   o `cloudflared-windows-amd64.exe`.
4. Per associare il dispositivo prima di uscire dal garage, spunta
   **Invita il mio ingegnere prima di partire**. L’opzione appare quando la
   registrazione è in corso e InSim è connesso ma LFS non ti ha ancora
   identificato come pilota locale. Il tuo ingegnere può attendere anche se
   altre auto sono già in pista. Per il video facoltativo spunta
   **Includi il video del gioco in diretta**. Spunta **Audio di LFS** per
   includere il suono del gioco. L’ospite vede tutto ciò che appare nella
   finestra di gioco, inclusi menu e chat. Per decidere subito che cosa potrà
   fare il tuo ospite, spunta
   **Consenti all’ospite di scegliere pilota e telecamera di LFS** o, per un
   ingegnere, **Consenti a questo ingegnere di gestire le soste (F12)**. Il
   primo dispositivo che autorizzi riceve quel permesso appena LFS lo consente.
5. Fai clic su **Crea link privato**. Il *passaggio 1* mostra il tempo
   trascorso. Studio attende fino a due minuti per la connessione e fino a
   quindici perché Cloudflare pubblichi l’indirizzo nel DNS. Puoi annullare
   l’attesa. Il *passaggio 2* mostra l’indirizzo quando è pronto. Fai clic su
   **Copia link privato** e invia il link in un messaggio privato, ad esempio su
   Discord o Telegram. Un link senza associazione scade dopo 10 minuti.
6. L’ospite apre il link e fa clic su *Richiedi accesso*. Il browser mostra un
   codice di sei cifre. Chiedigli di tenere aperta la pagina e di leggerti le
   cifre durante una chiamata o inviartele in una chat fidata.
7. Sul PC di gioco inserisci le sei cifre nella casella del *passaggio 3* e fai
   clic su **Autorizza** prima che finisca il conto alla rovescia. Il codice
   dura due minuti o fino alla scadenza del link, se precedente. Finché il link
   è attivo, l’ospite può fare clic su *Richiedi un altro codice*. Se hai
   autorizzato l’accesso appena prima di una disconnessione, il browser verifica
   anzitutto se è già autorizzato. Approva solo il codice ricevuto dall’ospite
   previsto. Il codice di Studio per il video locale è separato.
8. Per aggiungere un secondo browser, ad esempio su un telefono oltre al PC,
   attendi la connessione del primo browser. Fai clic su
   **Aggiungi dispositivo** in Studio. Lo stesso link privato ora accetta un
   secondo browser per 10 minuti. Aggiorna la pagina se l’hai aperta prima.
   Ripeti i passaggi 6 e 7 con il codice del secondo browser, anche se entrambi
   condividono lo stesso indirizzo IP. Studio elenca **Dispositivo 1** e
   **Dispositivo 2** in ordine di autorizzazione.
9. Se hai incluso il video, ogni spettatore può premere **Guarda in diretta**
   in **Sessione**. Studio inizia ad acquisire la finestra del gioco quando si
   collega il primo spettatore. Il lettore parte con l’audio disattivato. Fai
   clic su **Attiva audio** se l’audio del gioco è disponibile. Il video remoto
   è solo in diretta, senza pausa né riavvolgimento.

Entrambe le modalità Internet puntano a un massimo di 1920 × 1080 a 30 fps.
Studio mantiene le proporzioni della finestra senza ingrandire quelle più
piccole. Puoi [verificare l’immagine ricevuta nel lettore](#usare-il-lettore).

Ogni browser conserva il proprio cookie di sessione. Non serve un account.
Chiudendo o ricaricando una scheda mantieni l’autorizzazione. Riapri il link
nello stesso browser finché conserva il cookie. Se ricarichi rapidamente la
stessa scheda mentre guardi il video in diretta, l’Osservatore prova a
riconnettersi con l’audio disattivato se il browser è ancora autorizzato. Se
necessario, premi di nuovo **Guarda in diretta**.

*Lasciare che un ingegnere veda i tuoi giri.* In **Ingegnere di pista**,
spunta **Consenti a questo ingegnere di vedere i miei giri** nella riga del
dispositivo autorizzato per dare a quel browser la vista
[Giri](#126-giri-della-sessione). Ogni dispositivo ha la sua casella.
Deselezionala per togliergli i giri.

*Fra una gara e l’altra.* Il tuo ingegnere rimane associato durante passaggi ai
box, riavvii della gara e cambi di sessione. Se la registrazione non riesce a
verificare il pilota locale, **In attesa del pilota** sostituisce le letture
private. I dati aggiornati ricompaiono automaticamente quando LFS ti identifica
di nuovo.

*Cambi di pilota.* Mentre un altro pilota guida la tua auto, l’ingegnere remoto
vede solo i tempi pubblici. I comandi sono disattivati e il video si interrompe
temporaneamente. Se stavi trasmettendo, il browser prova a riprendere il video
al tuo ritorno. Il [controllo dei box](#prossima-sosta-f12) ha un’autorizzazione
separata.

*Terminare l’accesso.* Fai clic su **Disconnetti** nella riga del dispositivo in
Studio per rimuovere quel browser. Anche l’ospite può premere **Disconnetti**
nel browser e confermare. L’altro browser resta connesso. La condivisione
termina quando si disconnette l’ultimo dispositivo. **Interrompi condivisione**
in Studio chiude l’accesso a tutti. La condivisione termina anche cambiando
manualmente modalità o accesso di rete, disattivando la pagina Osservatore,
chiudendo Studio o perdendo il tunnel. Crea un nuovo link per cambiare le
autorizzazioni video.

Cloudflare gestisce pagina, immagine della sua intestazione, immagine del
circuito, dati della sessione, telemetria e giri condivisi del pilota,
scelte di telecamera autorizzate e informazioni di connessione scambiate per
avviare il video. Il servizio temporaneo Quick
Tunnel è pensato per le prove e non offre garanzie di disponibilità. Condividi
solo dati che accetti di inviare tramite questo servizio.

I due spettatori condividono un’unica acquisizione di Windows. Il PC di gioco
codifica e invia un flusso WebRTC separato a ogni spettatore connesso. Prevedi
quindi banda in uscita sufficiente per entrambi. Il video e l’eventuale audio
arrivano direttamente a ciascuno senza passare per il tunnel. Il server STUN di
Cloudflare aiuta ogni dispositivo a individuare il proprio indirizzo pubblico.
Chi trasmette e ogni spettatore possono vedere i rispettivi indirizzi IP
pubblici. Non ci sono server intermedi per i contenuti multimediali.
L’indirizzo IPv4 pubblico di ogni spettatore deve essere quello usato per
aprire la pagina. IPv6, una VPN, un NAT restrittivo o il blocco di UDP possono
impedire il video. Se non funziona solo il video, tempi, mappa, schede dei
piloti e telemetria condivisa restano disponibili.

Quando il video non funziona, la pagina dice dove: il browser dell’invitato
non ha fornito un indirizzo IPv4 pubblico che il PC di gioco possa
verificare; il PC di gioco non ha trovato un indirizzo pubblico o non è
riuscito a catturare la finestra di LFS; la rete del PC di gioco usa una
porta pubblica diversa per ogni destinazione; non c’è stato un percorso
diretto tra le due reti; oppure la connessione si è interrotta dopo l’avvio.
Studio annota la stessa causa nel suo registro, senza indirizzi.

### 12.9. Video

La pagina può mostrare l’immagine del gioco. Studio cattura la finestra di
LFS, oppure la condivide il browser del PC di LFS.

#### Trasmissione sul PC di LFS

Per una vista in diretta su Windows usa **Condividi video di LFS** in Studio. Il
programma di installazione per Windows include i componenti video. Se esegui
Studio dai sorgenti su Windows, aggiungili con
`pip install -e ".[studio,video]"`. Per rivedere sul PC locale un’azione recente
di una sessione in diretta usa il
[selettore di finestre del browser](#scegliere-la-finestra-nel-browser).

Tieni una finestra di LFS aperta, non ridotta a icona e con l’immagine in
aggiornamento. Per lo schermo intero usa la modalità senza bordi. Lo schermo
intero esclusivo può dare un’immagine vuota. Se guidi, scegli l’abitacolo in
LFS. Condividendo il video da spettatore in Studio si attiva **Auto**. La
modalità **Ingegnere di pista** mantiene la visuale del pilota.

#### Condividere il video in diretta

Questi passaggi usano il codice per il video locale. Per un invito privato via
Internet segui [Condividere via Internet](#condividere-via-internet).

1. Attiva la pagina Osservatore. Per guardare da telefono, tablet o secondo PC,
   [attiva l’accesso dalla rete locale](#condividere-la-pagina) su una rete
   fidata. La pagina e le richieste di connessione usano HTTP non cifrato. Per
   guardare sul PC di LFS lascia disattivato l’accesso di rete.
2. Sul PC di LFS, apri **Osservatore** → **Video e audio** in Studio. Video e
   audio sono inizialmente disattivati. Se vuoi, spunta **Audio di LFS** e poi
   fai clic su **Condividi video di LFS**. Solo chi è davanti a questo PC può
   avviare la condivisione. Studio mostra un codice monouso di sei cifre.
3. Scegli un browser che supporti WebRTC. Su questo PC fai clic su
   **Apri nel browser** per usare l’indirizzo `127.0.0.1`. Se l’accesso dalla
   rete locale è disattivato, il video si connette da solo. Su un altro
   dispositivo apri il normale indirizzo di rete indicato da Studio.
4. Trova il lettore in **Sessione**. Se non è ancora connesso, inserisci il
   codice e tocca **Connetti**. Hai cinque minuti per collegarti. Questo limite
   vale solo per l’accesso. Il lettore parte con l’audio disattivato. Tocca
   **Attiva audio** per sentire il gioco.

Se la stessa scheda dello spettatore si ricarica entro 15 secondi, l’Osservatore
prova a riconnettersi a Studio. È normale una breve pausa. Il lettore riparte
con l’audio disattivato. Questa funzione vale solo per uno spettatore già
connesso. Il codice resta monouso. **Ferma video** e i cambi di modalità
annullano il recupero.

Se il cronometraggio si interrompe ma il video continua ad arrivare, la
riproduzione prosegue. Se il browser perde brevemente il contatto con Studio,
lascia aperta la scheda mentre tenta di riconnettersi.

Il cronometraggio funziona senza codice. Serve un nuovo codice per guardare
in un’altra scheda o su un altro dispositivo, se il codice scade o se la
riconnessione non riesce. In Studio fai clic su **Ferma video** se la
condivisione è ancora attiva, poi su **Condividi video di LFS**. Dopo cinque
codici sbagliati il lettore chiede di attendere 30 secondi.

Studio avvia Windows Graphics Capture solo quando si collega lo spettatore.
Acquisisce la finestra di gioco di `LFS.exe`. Desktop, altre finestre, microfono
e webcam restano privati. Il browser ricevente non richiede l’autorizzazione a
condividere lo schermo. Il codice non concede il controllo della telecamera. Per
questa connessione locale WebRTC trasmette direttamente a un solo spettatore le
immagini in tempo reale. Entrambe le modalità puntano a un massimo di 1920 ×
1080 a 30 fps. Studio mantiene le proporzioni della finestra senza ingrandire le
finestre più piccole. Se il PC impiega troppo tempo a codificare diversi
fotogrammi di seguito, Studio può passare a 720p e riprovare la risoluzione
iniziale quando tornano disponibili le risorse. Non viene conservata una copia
temporanea per rivedere le immagini, nemmeno sul PC di LFS.

**Audio di LFS** acquisisce il suono del gioco su Windows dalla build 20348 in
poi. Se la traccia non è disponibile, il lettore indica **Senza audio** e il
video continua in silenzio. Per aggiungere l’audio dopo l’avvio ferma il video,
spunta **Audio di LFS** in Studio e genera un nuovo codice. Se vedi
**Audio interrotto**, lascia il video in esecuzione. Il lettore riprende la
traccia appena torna disponibile e ricorda la tua preferenza per l’audio.
**Disattiva audio** e **Attiva audio** agiscono solo sul lettore. Il pilota
continua a sentire LFS. Se il gioco diventa muto quando cambi finestra, attiva
*Sound when window is inactive* nelle opzioni audio di LFS. L’Osservatore non
modifica il mixer di Windows e non salva video o audio su disco.

Se le prestazioni calano, fai clic su **Ferma video** in Studio. Questo annulla
un codice in attesa o termina la trasmissione attiva e libera la finestra del
gioco. Cronometraggio e telemetria continuano. Anche passare da
**Ingegnere di pista** a **Spettatore** o viceversa termina il video. Se i tempi
funzionano ma il video non si collega, verifica il supporto WebRTC e che la rete
permetta ai dispositivi di comunicare, poi prova un nuovo codice.

#### Scegliere la finestra nel browser

1. Lascia disattivato il video in Studio. Per un altro dispositivo attiva
   l’accesso LAN prima di aprire il browser. Sul PC di LFS apri in Chrome o Edge
   l’indirizzo `http://127.0.0.1` con la porta indicata da Studio.
2. Nel [lettore](#usare-il-lettore), se vuoi, spunta **Audio di LFS** e poi fai
   clic su **Mostra finestra di LFS**. Scegli la finestra del gioco ogni volta,
   anche dopo aver ricaricato la pagina sul PC che trasmette. Il lettore rifiuta
   schermi e schede del browser. Se disponibile, autorizza solo l’audio
   dell’applicazione. Se vedi **Senza audio**, seleziona di nuovo la finestra e
   verifica se il browser ne propone l’audio. L’Osservatore scarta l’audio di
   sistema e le tracce non identificate.
3. Verifica che l’anteprima mostri la finestra corretta. Per inviare le immagini
   in diretta a un altro dispositivo, fai clic su **Condividi video** o
   **Condividi video e audio**. Apri il normale indirizzo di rete sull’altro
   dispositivo, inserisci il nuovo codice nella stessa scheda e tocca
   **Connetti**. Il lettore parte con l’audio disattivato e segue la finestra in
   diretta anche durante la riproduzione locale in differita.
4. Fai clic su **Interrompi condivisione** per terminare la trasmissione remota
   mantenendo l’anteprima. Fai clic su **Ferma video** nel browser che trasmette
   per terminare entrambe.

Il selettore di finestre del browser richiede fino a 1920 × 1080 a 30 fps in
entrambe le modalità. **Ingegnere di pista** resta in diretta senza memoria per
il replay né comandi della telecamera. Il lettore locale parte con l’audio
disattivato anche se lo includi per un compagno di squadra. In **Monitor**
l’audio segue la riproduzione in differita. Se senti un’eco, fai clic su
**Disattiva audio** nel browser sul PC di LFS. Ogni lettore controlla il proprio
audio.

#### Usare il lettore

Se chi ospita la sessione condivide il video via Internet, premi
**Guarda in diretta**. Cambiare vista nell’Osservatore mantiene la stessa
connessione e lo stesso flusso. Sui touchscreen i browser compatibili bloccano
in tutta la pagina il gesto di trascinamento verso il basso che potrebbe
ricaricarla per errore. Puoi comunque ricaricarla dal menu del browser.

Per controllare la qualità del video sul dispositivo ricevente in rete locale o
via Internet, fai clic su **Ingrandisci** in **Spettatore** o apri **Pilota**
in **Ingegnere di pista**. Il lettore mostra la risoluzione ricevuta. Nei
browser compatibili dopo alcuni secondi compare anche la frequenza
approssimativa dei fotogrammi. La finestra di origine, il computer, il browser,
il codificatore e la rete possono limitare il flusso. Risoluzione o frequenza
possono essere inferiori anche con il gioco in Full HD.

In **Ingegnere di pista** il lettore è disponibile in **Sessione** e in
**Pilota**; **Giri** non lo mostra. Apri **Pilota** per vedere un’immagine
grande in diretta accanto al
[pannello del pilota](#123-pannello-del-pilota-osservato). Vedi la finestra
di LFS del pilota, senza comandi della telecamera. Scegliere un pilota per
una scheda o la mappa non cambia l’immagine. Puoi attivare
**Schermo intero** direttamente da entrambe. Lì il suo pannello si intitola
**Visuale del pilota**, e **Monitor** per uno spettatore.

Fai clic su **Schermo intero** nel lettore o doppio clic sull’immagine. Se il
browser non può usare lo schermo intero nativo, il lettore riempie la finestra
del browser. Tocca l’immagine o sposta il puntatore per mostrare i comandi.
Scegli **Esci da schermo intero** o premi Esc per tornare indietro. Gli
strumenti della telecamera sono disponibili solo in un browser autorizzato a
controllarla.

L’Osservatore ritaglia la cornice della finestra quando riconosce l’area del
gioco. L’overlay di Race Engineer del pilota usa finestre separate e resta
privato. Tutto ciò che LFS disegna all’interno della propria finestra, come il
pannello F9, rimane visibile.

### 12.10. Monitor, Regia e grafiche

In modalità spettatore l’immagine è il monitor di una trasmissione.
**Regia** sceglie l’auto e la vista che LFS mostra a tutti, e **Grafiche**
mette le grafiche sopra l’immagine.

#### Monitor

In **Spettatore** avvia e guarda il video in **Sessione**. Fai clic su
**Ingrandisci** nel lettore compatto per aprire **Monitor** con i comandi di
riproduzione disponibili. I piloti che hai contrassegnato restano sotto
l’immagine. Fai clic su **Indietro** per tornare alla vista precedente
mantenendo la stessa trasmissione. Il lettore ingrandito usa le stesse
autorizzazioni per telecamera e replay.

In **Monitor** la [classifica](#122-seguire-la-sessione) compare accanto o
sotto il video. Se sono aperti i comandi della telecamera, seleziona
**Classifica** per tornare alla tabella.

L’immagine appare dentro un monitor piatto, che scompare a schermo intero.
La cornice conserva le proporzioni del gioco.

#### Grafiche

L’Osservatore non disegna nulla sopra l’immagine di LFS, a meno che tu non
prema **Grafiche** in **Monitor**: sono quelle di una trasmissione sportiva.
Il pulsante accanto, **Scegli le grafiche**, ha una casella per ciascuna
delle tre, e quella che deselezioni resta nascosta finché non la selezioni
di nuovo:

- **Classifica**: la classifica, in alto a sinistra, con il distacco dal
  leader in gara e il giro migliore in prova e in qualifica. Ha dieci righe,
  e un’auto in onda più indietro è mostrata fra le sue due vicine.
- **Inquadrato**: il pilota in onda, in basso a sinistra, con la posizione e
  il giro migliore e, quando è a meno di un secondo da un’altra auto, la
  lotta e il distacco.
- **Lotta**: di nuovo la lotta e il distacco, in basso a destra, con i due
  nomi.

Le grafiche sono del tuo browser, che ricorda la scelta; seguono i tempi
dell’immagine, anche in differita, e non vengono disegnate su un’immagine
troppo piccola per leggerle né sul video dell’ingegnere.

#### Regia

**Regia** ha le quattro viste di LFS e, sotto, la fila **Riprese**:
**Frontale**, **Laterale**, **Radente** e **Bordo pista**. **Auto** sceglie
da sé l’auto e la vista, e dice perché. [Regia](#109-regia) descrive ogni
comando.

*Scegliere l’inquadratura da Studio.* In **Osservatore → Spettatore** attiva
la pagina e ferma la registrazione. Quando InSim conferma che sei spettatore
o stai guardando un replay multigiocatore, usa **Regia** in Studio per
scegliere un pilota e la vista **TV**, **Abitacolo**, **Inseguimento** o
**Aerea**, oppure una delle **Riprese**. Aprire l’Osservatore non modifica
la visuale attuale. Puoi usare questo selettore senza aprire l’overlay
mobile né concedere il controllo della telecamera ai browser, anche durante
la condivisione via Internet. Il gioco e le due trasmissioni mostrano la
stessa inquadratura. Le schede e **Segui sulla mappa** rimangono
indipendenti. Il controllo della telecamera non è disponibile in
**Ingegnere di pista**.

Il pulsante **Regia** si trova in alto nella pagina. Apre i comandi in un
pannello sopra la pagina in uso, sotto l’immagine così vedi ogni stacco.
Trascina il pannello dal titolo e si riaprirà dove l’hai lasciato. Quando
Studio apre la pagina, il pannello è già aperto, a meno che tu non l’abbia
lasciato chiuso. Su un telefono si apre lungo il bordo inferiore. **Monitor**
aggancia lo stesso pannello con il proprio pulsante. Un lucchetto sul pulsante
indica che questo browser non è autorizzato. Fai clic per vedere come ottenere
l’autorizzazione.

Quando Studio conferma che qualcuno riceve il video nativo in modalità
**Spettatore**, inizia ad alternare F9 e F10 in LFS. Devi essere spettatore nel
gioco o guardare un replay multigiocatore. Un codice di associazione
inutilizzato, una finestra scelta manualmente nel browser e la modalità
**Ingegnere di pista** lasciano invariati i pannelli. LFS mantiene i propri
nomi, tempi e posizioni.

Usa **Pannello LFS** nella [Regia](#109-regia), in Studio o nel browser con
l’autorizzazione per la telecamera su questo PC o sulla LAN. Gli ospiti via
Internet vedono il risultato. Se cambi pannello nel gioco, LFS riprende il
controllo. Scegli di nuovo una delle opzioni per restituirlo a Studio. Alla
fine della trasmissione Studio prova a ripristinare il pannello precedente se
LFS conferma il cambio nella stessa sessione. Se il pannello originale era
sconosciuto, chiude quello che ha aperto.

#### Condividere il controllo della telecamera

Questi passaggi valgono per un operatore su questo PC o sulla rete locale. Per
un ospite via Internet usa
[l’autorizzazione separata in Studio](#condividere-via-internet).

1. Ferma la registrazione e attiva la pagina in modalità **Spettatore**. Il
   [pannello mobile Regia](#109-regia) è facoltativo. Per un altro dispositivo
   attiva prima l’accesso dalla rete locale.
2. Su questo PC fai clic su **Apri nel browser**. La pagina si apre con i
   comandi pronti e Studio spunta **Consenti controllo telecamera**. Per un
   operatore sulla LAN spunta tu l’opzione, usa **Copia link di controllo** e
   mantieni privato il link.

Chiunque abbia il link di controllo può aprire **Regia** nel browser e usare
i [suoi comandi](#109-regia), incluse le viste e le **Riprese**, ↑ e ↓ in
classifica, **Guarda**, **Auto** e **Pannello LFS**. In un MPR l’operatore
può anche mettere in pausa o spostarsi nel replay di LFS. Per passare
direttamente a un pilota, apri il suo [menu](#seguire-unauto-sulla-mappa) e
scegli **Inquadra in LFS**. Le richieste di livree restano sul pannello del
desktop. La pagina usa HTTP non cifrato. Usa una rete fidata e mantieni
privato il link. Per revocarlo, togli la spunta da
**Consenti controllo telecamera**, disattiva la pagina, chiudi il pannello
mobile se aperto o esci da Studio. I vecchi link scadono anche quando avvii
la registrazione o inizi o termini la condivisione via Internet. Durante la
condivisione fai clic su **Apri nel browser** per curare la regia da questo
PC appena LFS consente i cambi di telecamera. Concedere il controllo a un
ospite via Internet revoca il link del browser. Per riprenderlo, revoca
l’autorizzazione dell’ospite e fai di nuovo clic su **Apri nel browser**.

Se hai aperto anche il pannello mobile della telecamera, puoi spuntare
**Nascondi comandi mobili** in Studio dopo aver concesso il controllo. Revocare
l’accesso ripristina la visibilità precedente del pannello.

*Lasciare scegliere l’inquadratura a un ospite.* Questa autorizzazione
facoltativa vale solo per l’invito **Spettatore** attuale.

1. Quando InSim permette i cambi di telecamera, spunta
   **Consenti all’ospite di scegliere pilota e telecamera di LFS** nella riga
   del dispositivo autorizzato in Studio. Se l’hai fatto prima di creare il
   link, il primo dispositivo ha già il permesso. Non serve un link di
   controllo separato.
2. Nella pagina dell’ospite scompare il lucchetto dal pulsante **Regia**.
   L’ospite apre il pannello e seleziona un pilota e una visuale. Tutti gli
   spettatori del video condiviso vedono il cambiamento.
3. Solo un ospite alla volta può controllare la telecamera. Spuntare la casella
   dell’altro dispositivo trasferisce il controllo. Togliendo la spunta o
   perdendo l’autorizzazione di InSim, i comandi spariscono subito. Entrambi i
   browser possono continuare a vedere la pagina e l’eventuale video collegato.

Un ospite via Internet non può usare **Auto**, mettere in pausa, riavvolgere
o far avanzare un replay di LFS né richiedere il download delle livree.
Questo ospite ha le viste e le quattro **Riprese**, ma non **Pannello LFS**,
**Escludi questa telecamera** né **Ripristina tutte**.

#### Rivedere l’azione

*Sessione in diretta da spettatore.* Con il selettore di finestre di un browser
compatibile sul PC di LFS puoi rivedere fino a tre minuti di video conservati
in memoria. La qualità dipende dall’immagine acquisita e dalle capacità di
registrazione del browser. Puoi mettere in pausa, riprendere, saltare di −10 o
+10 secondi o trascinare la barra temporale. **Rallentatore**, accanto a questi
pulsanti, passa da 1× a ½×, a ¼× e torna a 1×. In diretta parte dall’istante
più recente e resta indietro. L’audio resta spento fino al ritorno a 1×. Mappa,
classifica e **Azioni** seguono il tuo video locale. LFS e gli altri spettatori
restano in diretta. Premi **In diretta** o **Indietro** per tornare ai tempi in
diretta e riprendere il controllo della telecamera. Quando il punto di pausa
esce dalla memoria, il browser torna automaticamente in diretta. Una nuova
sessione azzera la memoria temporanea. Anche senza questa funzione puoi
guardare in diretta.

*Replay multigiocatore (MPR).* Il link normale permette di guardare senza
modificare LFS. Con
[l’accesso da operatore locale](#condividere-il-controllo-della-telecamera), la
barra temporale, il pulsante di pausa e **Rallentatore** controllano il replay
in esecuzione in LFS. Vale anche per il pannello **Regia** dell’operatore sulla
LAN. Tutti gli spettatori vedono quella velocità e il pulsante mostra quella
comunicata da LFS. Se revochi l’accesso o chiudi Studio, il replay torna alla
velocità normale. Per i replay non esiste una memoria separata di tre minuti.

In **Monitor**, fai clic sul tempo (↶) di un evento in **Azioni** per
rivederlo da circa cinque secondi prima o dal primo istante disponibile.
In un MPR, LFS passa a quel punto del replay e inquadra il pilota coinvolto
se riesce a identificarlo in pista. Il pilota seguito sulla mappa e le
selezioni A–D restano invariati. Se torni indietro durante una diretta,
vedi solo l’inquadratura registrata in quel momento.

[Torna all’indice](#indice)

## 13. Mappa del circuito e altimetria

### 13.1. Mappa del circuito

Sulla **Mappa del circuito** le linee continue rappresentano le traiettorie
effettivamente percorse dalle auto nei giri registrati. Attiva
**Traiettoria teorica** per vedere una guida bianca tratteggiata derivata dalla
geometria del circuito. Legenda e scala dei colori si trovano sotto la mappa.
Una barra graduata all’interno della mappa indica la distanza.

Il giro di riferimento è una registrazione. Se ne hai fissato uno per quell’auto
e quel circuito compare per primo nel confronto anche se la casella non è
spuntata. Altrimenti il riferimento è il primo giro selezionato. Le etichette
`L1`, `L2` e così via indicano l’ordine di confronto. Con più giri scegli un
**Giro registrato** per evidenziarlo senza cambiare il riferimento. La mappa
segue anche il giro scelto in Analisi.

Usa + e − o la rotellina per lo zoom e trascina per spostarti. Un punto segue
il cursore dei grafici. Seleziona una curva in **Riepilogo** con l’asse della
distanza attivo per ingrandire quel tratto sulla mappa. Fai doppio clic o
premi **Adatta** per rivedere tutto il circuito.

#### 13.1.1. Colorare i giri

Scegli un valore in **Colora per**. Fino alla prima scelta, la mappa mostra un
giro singolo nel suo colore. Con due giri dotati di dati sulla posizione in
pista evidenzia dove guadagni o perdi tempo. La mappa ricorda la scelta e torna
a **Giro** se i file non contengono i dati necessari.

| Modalità | Interpretazione |
| --- | --- |
| **Giro** | Ogni traiettoria ha lo stesso colore dei grafici. Ingrandisci una curva per distinguere le traiettorie sovrapposte. |
| **Tempo guadagnato / perso** | Verde indica un guadagno locale, rosso una perdita e grigio un passo simile. Scegli un altro giro da confrontare con il riferimento. Entrambi devono avere dati di posizione in pista. |
| **Velocità** | Il blu scuro indica velocità inferiori e le tonalità chiare velocità superiori. Leggi la scala in km/h. |
| **Acceleratore / freno** | Verde quando acceleri, rosso quando freni e grigio quando procedi per inerzia. L’intensità indica quanto premi il pedale. Se premi entrambi viene mostrato il comando più intenso per quel tratto. |
| **Stato gomme** | Ogni tratto prende lo stato peggiore fra le quattro gomme. Verde indica aderenza residua, giallo vicinanza al limite, arancione superamento del limite e rosso limite ampiamente superato. L’[indicatore di aderenza in diretta](#105-leggere-laderenza-di-ogni-ruota) sceglie il colore in base al livello di ogni gomma, quindi lo stesso tratto può apparire diverso. |

Nelle modalità basate sui dati, il giro evidenziato appare a colori e gli altri
come linee grigie sottili. La variazione del distacco è filtrata su circa 40 m
ed espressa in secondi per 100 m. Se rimane a `+0.30 s/100 m` per 50 m, perdi
circa 0,15 s in quel tratto. Puoi vedere verde anche se sei ancora in ritardo
sul delta cumulato.

#### 13.1.2. Livelli e calibrazione

**Livelli** ricorda gli elementi che vuoi aggiungere. Le opzioni non disponibili
sono in grigio. Studio cerca i file facoltativi nella cartella dati
dell’applicazione (sezione 16).

- **Immagine aerea** mostra l’immagine calibrata sotto i giri, con opacità
  predefinita del 35 %. Studio ne include una per ogni ambiente di LFS.
  Regola l’intensità con **Opacità**.
  Se l’immagine non è allineata, apri **Calibra mappa…**. Puoi spostarla in
  metri, cambiare la scala e spuntare **Capovolgi immagine in verticale**.
  L’anteprima si aggiorna durante le modifiche. Il salvataggio applica la
  calibrazione a quell’ambiente. Le coordinate dei giri registrati restano
  intatte.
- **Bordi della pista** mostra i due lati della pista e gli eventuali percorsi
  dei box. Analisi, Osservatore e overlay condividono la geometria di 95
  tracciati. La larghezza può variare lungo il giro. La linea di riferimento può
  essere più vicina a un bordo che all’altro. Considera questi confini
  indicativi. Non identificano con precisione i cordoli o i limiti delle
  collisioni. In Analisi un file di tracciato locale corrispondente ha la
  priorità sui bordi inclusi. Ad esempio, per Blackwood GP inserisci una copia
  di `BL1.pth` nella sottocartella `smx` della cartella dati.
- **Numeri delle curve** numera le curve a partire dal traguardo. I numeri
  appaiono all’esterno delle curve e in **Altimetria**. Lievi cambi di direzione
  possono non essere numerati.
- **Traguardo e settori** mostra il traguardo e il senso di marcia in bianco e
  tutte le linee intermedie disponibili in grigio chiaro. Se una registrazione
  non contiene intertempi, la mappa può usare i punti di controllo del tracciato
  corrispondente senza modificare i tempi sul giro. Le mappe in diretta usano i
  punti della sessione comunicati da InSim.
- **Traiettoria teorica** è inizialmente disattivata. Usa le tabelle incluse per
  quel tracciato. Offre un’indicazione e non può prevedere il giro più veloce
  della tua auto. Attivarla non modifica il confronto cronometrico fra i giri
  registrati.

#### 13.1.3. Rivedere un confronto

La barra sotto la mappa riproduce il giro di riferimento. I punti sugli altri
giri seguono i tempi di ogni registrazione. Se tutti i giri hanno una posizione
in pista in comune, vengono sincronizzati alla prima posizione condivisa.
Altrimenti ciascuno parte dall’inizio del proprio file.

- Avvia la riproduzione, mettila in pausa o trascina il cursore per esaminare un
  punto. Il cursore dei grafici segue il riferimento in base all’asse attivo.
- I comandi della velocità vanno da 0,25× a 8×. Spunta **Ripeti** per
  ricominciare a fine giro.
- Passare all’inizio o alla fine mette in pausa la riproduzione. Fermarla
  nasconde il cursore. Cambiare la selezione riporta la riproduzione all’inizio.

### 13.2. Altimetria

**Altimetria** rappresenta la quota in metri in funzione della posizione sul
giro. Disegna un solo profilo del circuito. Se manca la geometria, usa un giro
con dati di quota e posizione quando disponibile. Un punto indica la posizione
del cursore dei grafici.

- I numeri in alto identificano le curve sulla mappa. Le linee tratteggiate
  segnano il traguardo e quelle punteggiate gli intermedi.
- I triangoli arancioni segnalano i dossi ciechi dove il profilo indica meno di
  60 m di pista visibile. È una stima basata sulla geometria del circuito.
- Usa la rotellina per lo zoom e trascina per spostarti. Fai doppio clic per
  ripristinare il profilo completo.

Per aggiungere il terreno, inserisci il modello `.smx` dell’ambiente nella
sottocartella `smx` della cartella dati (sezione 16). Se geometria e modello
corrispondono, una fascia grigia mostra le quote del terreno entro 25 m dalla
pista. La fascia colorata distingue asfalto, cordolo, via di fuga ed erba.
L’asse destro indica l’inclinazione trasversale in gradi. Puoi usare il profilo
altimetrico anche senza il modello.

[Torna all’indice](#indice)

## 14. Menu e importazione di replay

### 14.1. File

- **Apri area di lavoro…** (<kbd>Ctrl</kbd>+<kbd>O</kbd>) cambia la cartella di
  lettura e registrazione dei giri.
- **Cartelle dei giri…** mostra le
  [cartelle in cui vengono salvati i giri](#44-ordinare-i-giri-in-cartelle).
- **Aggiorna registrazioni** (<kbd>F5</kbd>) ripete la ricerca dei file.
- **Svuota cache dei giri** elimina i calcoli in cache e indica lo spazio
  liberato. I CSV originali restano intatti. La prima apertura di ogni giro può
  richiedere più tempo mentre Studio ricalcola i canali.
- **Importa RAF…** converte un giro da un replay.
- **Esci** (<kbd>Ctrl</kbd>+<kbd>Q</kbd>) chiude Studio.

Per importare un giro da un replay di LFS segui questi passaggi.

1. Avvia il replay. Durante il giro precedente a quello desiderato, premi
   <kbd>Esc</kbd> in LFS e scegli «Output lap data». Lascia scorrere il giro
   successivo da un passaggio sul traguardo all’altro.
2. Copia il file RAF da `data\raf` in una cartella esterna a LFS. Conserva
   l’originale.
3. In **File → Importa RAF…** seleziona la copia. Puoi interrompere la
   conversione con **Annulla**. Studio salva il giro nella cartella del suo
   circuito e della sua auto e lo contrassegna come **Giro importato**.

Ai giri RAF mancano segnali come carburante, temperature, spie del cruscotto,
coppia allo sterzo e slittamento degli pneumatici. Se un grafico ne dipende,
considera una lettura assente un limite del file. Un dato assente non equivale a
zero.

### 14.2. Visualizza

**Schermo intero** (<kbd>F11</kbd>) fa occupare a Studio tutto lo schermo, e
lo stesso tasto ripristina la finestra. **Scegli giri** apre l’elenco dei
giri, come il pulsante della barra superiore. Usa le voci dei pannelli per
mostrarli o nasconderli singolarmente. **Ripristina disposizione** ripristina
la disposizione originale. **Lingua** cambia la lingua al riavvio. **Pulsante
dell’ingegnere** mostra o nasconde l’accesso al [tuo
assistente](#20-il-tuo-assistente).

### 14.3. Personalizzazione

In **Personalizzazione → Tema** puoi scegliere fra tredici temi.
Il tema predefinito è **LFS Race Engineer**. Puoi anche scegliere
**Aurora**, **Anni 90**, **Monoposto**, **Rally**, **Smeraldo**, **Neon**,
**Grafite**, **Carbonio**, **Disegno tecnico**, **Alta tensione**, **CESAV**
o **LFS**, che riprende il nero, il blu e l’oro del logo del gioco e le
lettere dell’overlay. Per ogni tema puoi passare da **Scuro** a **Chiaro** e
viceversa. Studio applica subito le modifiche e ricorda le tue scelte.

La pagina Osservatore adotta il tema e la modalità chiara o scura di
Studio senza dover ricaricare la pagina, e mostra nella sua intestazione
l’immagine della barra dei menu. Le mappe e il video rimangono senza filtri.

Con **Tema personalizzato** scegli i tuoi colori e caratteri. In
**Personalizzazione → Tema** seleziona **Modifica tema personalizzato…**,
scegli il tema di partenza in **Basato su** e imposta lo sfondo, i pannelli,
la barra dei menu, l’accento e i tre colori del testo, oltre ai caratteri di
titoli, testo e cifre. Studio mostra subito ogni modifica e ti avvisa quando
un testo ha poco contrasto. I colori con un significato, come quelli dei
tempi più veloci o più lenti e degli avvisi, mantengono la tonalità e
regolano solo la luminosità. **Ricomincia da questo tema** ripristina i
colori e i caratteri del tema scelto. Con **Salva file del tema…** e
**Apri file del tema…** puoi condividere un tema. Il file contiene solo
colori e nomi di caratteri. I tredici temi integrati restano disponibili. Se
ne scegli uno, o passi da **Scuro** a **Chiaro**, il tuo tema personalizzato
resta salvato per dopo. Anche la pagina Osservatore adotta il tuo tema
personalizzato.

In **Immagine personalizzata** fai clic su **Scegli immagine…** per
mostrare la tua immagine nella barra dei menu. Usa un file PNG, JPG
o WebP di massimo 8 MB e 25 megapixel. Studio salva una copia ridotta
nel profilo locale. L’immagine resta visibile quando cambi tema. Seleziona
**Nessuna immagine** per nasconderla o **Live for Speed** per ripristinare
il logo originale. L’intestazione della pagina Osservatore mostra la stessa
immagine. La vede chiunque possa aprire la pagina, compresi gli ospiti via
Internet.

Su Windows, Studio riproduce un breve suono all’avvio. Per disattivarlo,
deseleziona **Personalizzazione → Suono di avvio**.

### 14.4. Configura LFS…

Seleziona **Configura LFS…** accanto a **Personalizzazione** per verificare
la connessione InSim e copiare il comando per la chat. Scegli
**Pilota / Ingegnere** per le impostazioni di `cfg.txt` o **Spettatore**
se ti interessano solo i tempi. Vedi [Collegamento a LFS](#2-collegamento-a-lfs).

**Impostazioni di registrazione…** apre le
  [opzioni di registrazione e inoltro](#9-registrare-una-sessione).

### 14.5. Aiuto

- **Guida ai canali…** (<kbd>F1</kbd>) descrive i segnali, le unità e come
  interpretarli.
- **Manuale utente…** (<kbd>Maiusc</kbd>+<kbd>F1</kbd>) apre questo manuale.
- **Chiedi al tuo ingegnere…** apre il riquadro del [tuo
  assistente](#20-il-tuo-assistente).
- **Informazioni** mostra la versione, le informazioni disponibili sulla build
  e gli indirizzi Bitcoin ed Ethereum per sostenere il progetto.

[Torna all’indice](#indice)

## 15. Dati delle auto

Alcuni canali, fra cui trasferimento di carico, uso dell’attrito e
bilanciamento, richiedono dati dell’auto come massa con pilota, passo,
carreggiate, altezza del baricentro, distribuzione dei pesi, ruote motrici e
aderenza degli pneumatici. I grafici dei dati inviati da LFS, il confronto dei
giri e i settori non ne dipendono.

I valori provengono da quattro fonti in questo ordine. Ognuna sostituisce solo i
campi che fornisce. Gli altri mantengono i valori precedenti.

1. La tabella integrata nell’applicazione con le 20 auto di LFS. La massa è
   quella pubblicata su lfs.net più un pilota di 70 kg. Geometria e aderenza
   sono stime.
2. Una copia di `CAR_info.bin`. Premi <kbd>O</kbd> nel garage di LFS per
   esportare i dati dell’auto. Copia il file dalla cartella `data` del gioco in
   `%LOCALAPPDATA%\LFS Race Engineer\car_info`. Se necessario crea la cartella
   di destinazione e mantieni il nome originale del file.
3. Il tuo file `cars.json` nella cartella dati (sezione 16), dove specifichi i
   valori da usare per una determinata auto.
4. Una calibrazione che misura massa e distribuzione dei pesi con l’auto
   ferma in pista. Si avvia dalla riga di comando
   (`lfs-telemetry calibrate`) ed è descritta nel README del progetto.
   Questo comando arriva con l’installazione dai sorgenti, non con
   l’installer di Windows.

Per un’auto sconosciuta a tutte le fonti, ad esempio una mod, si usano i valori
di una monoposto generica finché non aggiungi l’auto a `cars.json`, copi
l’esportazione in `car_info` o esegui una calibrazione.

Quando confronti un’auto poco conosciuta, inizia dai canali misurati come
velocità e comando freno. Considera trasferimento di carico e uso dell’attrito
come stime finché non hai verificato i dati del veicolo.

[Torna all’indice](#indice)

## 16. File e backup

Le registrazioni vengono salvate nell’area di lavoro, in
[cartelle per circuito, auto e stint](#44-ordinare-i-giri-in-cartelle). Il
percorso predefinito è `Documents\LFS Race Engineer`. I PNG e i CSV dei grafici
vanno nel percorso scelto all’esportazione. Conserva i CSV delle registrazioni
per analizzare di nuovo o condividere un giro completo.

Su Windows incolla `%LOCALAPPDATA%\LFS Race Engineer` nella barra degli
indirizzi di Esplora file per trovare le impostazioni.

| Contenuto | Posizione nella cartella |
| --- | --- |
| Impostazioni di finestra, lingua, aspetto, registrazione e overlay | `settings.ini` |
| Miniatura dell’immagine personalizzata della barra dei menu, se presente | `studio-header.png` |
| Ultima modifica di OutSim e OutGauge per installazione, per poterla annullare | `telemetry-*.json` |
| Ultime cinque versioni di ogni profilo di Crew Chief modificato da Studio | `crew-chief` |
| Viste di telemetria salvate | `workbooks` |
| Dati e calibrazioni delle auto | `cars.json` |
| Copie dei dati delle auto esportati da LFS | `car_info` |
| File facoltativi dei tracciati e modelli del terreno | `smx` |
| Cartella dati precedente, non usata dalla mappa | `knw` |
| Posizionamento delle immagini dei circuiti | `track_overlays.json` |
| Cache dei giri (eliminabile senza rischi) | `cache` |
| Ciò che Studio condivide con [il tuo assistente](#203-che-cosa-tenere-presente), comprese le ultime sessioni | `assistant` |
| Registro | `logs\studio.log` |
| Diagnostica delle chiusure impreviste, quando disponibile | `logs\studio-crash.log` |
| Registro della connessione del tuo assistente | `logs\assistant.log` |
| Immagini personalizzate facoltative dei circuiti e tabelle delle traiettorie | `tracks` e `racing_lines` |

Per trasferire il tuo lavoro, ferma la registrazione, chiudi Studio e copia sia
l’area di lavoro sia la cartella dati. Includi anche le esportazioni salvate
altrove. Se cambi percorso delle registrazioni, apri la nuova cartella e
seleziona di nuovo i riferimenti che puntavano al vecchio percorso.

Quando segnali un problema includi la versione indicata in **Informazioni**,
l’ora approssimativa e i passaggi che hanno causato il problema. Condividi solo
la parte pertinente del registro. Prima verifica che non contenga nomi, percorsi
personali o indirizzi di rete.

[Torna all’indice](#indice)

## 17. Tre esempi pratici

### 17.1. Confrontare due giri in una curva

1. Filtra **Registrazioni** per auto e circuito. Fai clic su un giro lanciato
   pulito, poi spunta il giro da confrontare. Verifica quale giro ha la dicitura
   **(rif.)**.
2. Apri **Riepilogo**. Scegli una curva in cui cambia il distacco e usa
   [la mappa](#13-mappa-del-circuito-e-altimetria) per localizzarla sul
   circuito. Confronta il punto di frenata, la velocità vicino alla corda e il
   ritorno a pieno gas.
3. Leggi come varia il distacco nella curva. Se entri con 0,30 s di ritardo ed
   esci con 0,10 s di ritardo, hai guadagnato 0,20 s in quel tratto. Controlla
   il rettilineo successivo per valutare l’effetto della velocità in uscita.
4. Apri **Freni**, **Motore** o **Bilanciamento** per la curva selezionata.
   Confronta un altro giro pulito per vedere se il comportamento si ripete.
   Esporta un PNG per illustrarlo o un CSV con i valori visualizzati.

### 17.2. Esaminare uno stint lungo

1. Seleziona i file dei singoli giri di una stessa uscita. Escludi il file di
   sessione e identifica i giri influenzati da soste, traffico o interruzioni.
2. Usa **Stint** per seguire i tempi sul giro insieme all’andamento del
   carburante e delle gomme. Se possibile confronta giri con livelli di
   carburante simili. Passa a **Settori** per capire dove è cambiata la
   costanza.
3. Controlla **Gomme**, **Sospensioni** e **Ammortizzatori** per trovare
   differenze fra le ruote. Per confrontare due giri specifici in
   **Ammortizzatori** seleziona prima quei due.
4. Per un segnale assente dalle pagine di analisi, apri
   **Canali di telemetria**, scegli **Vista vuota**, seleziona il grafico e
   spunta i canali necessari. Salva la vista per usarla nell’uscita successiva.

### 17.3. Guidare con gli indicatori in diretta

1. In **Overlay** guarda l’anteprima di un livello, spuntalo, poi posizionalo e
   bloccalo. Attiva la condivisione dell’**Osservatore** solo se intendi usarne
   la pagina.
2. Per i dati in diretta senza registrare CSV, seleziona
   **Solo overlay (senza registrare CSV)** prima di premere **● REGISTRA**.
   Guida e verifica che velocità e marcia rispondano. Per registrare una
   sessione, deseleziona l’opzione.
3. Dopo la guida premi **■ FERMA**. Se hai condiviso la pagina, interrompi la
   condivisione in **Osservatore**. Verifica la modalità di registrazione prima
   della prossima uscita.

[Torna all’indice](#indice)

## 18. Risoluzione dei problemi

| Sintomo | Causa | Cosa fare |
| --- | --- | --- |
| La spia resta arancione | Studio attende InSim o prova a riconnettersi | Leggi il messaggio accanto alla spia. Controlla **Porta InSim** in **Impostazioni di registrazione…**. Se InSim è disattivato, premi <kbd>T</kbd> in LFS e inserisci il comando indicato da Studio (di norma `/insim 29999`). |
| La spia resta grigia con LFS aperto | Studio non ha rilevato LFS | In LFS premi <kbd>T</kbd> e inserisci il comando indicato in **Configura LFS…**. |
| La spia è rossa ma non si registra nulla | L’auto non si è ancora mossa, la vedi dall’esterno oppure LFS non invia OutSim e OutGauge | Parti dalla visuale dell’abitacolo. Se ancora non registra, leggi il **Registro di acquisizione** e verifica le voci in `cfg.txt` con LFS chiuso (sezione 2.1). |
| La registrazione termina subito con un errore relativo a una porta | Un’altra registrazione o un altro programma usa la porta | Chiudi l’altro programma o cambia la porta in **Impostazioni di registrazione…** e in LFS. |
| Un giro non contiene canali delle ruote e non si può rappresentare per distanza | LFS invia il pacchetto base di OutSim | Chiudi LFS, verifica che `cfg.txt` contenga `OutSim Opts 1ff` e registra un nuovo giro. |
| Le modifiche a `cfg.txt` sono scomparse | LFS ha riscritto il file alla chiusura | Chiudi LFS prima di modificarlo, poi ripeti la sezione 2.1. |
| Ripristinare le impostazioni precedenti di OutSim e OutGauge | Vuoi annullare una modifica | Chiudi LFS. Per la configurazione automatica seleziona la stessa cartella e conferma **Annulla modifiche**. Per quella manuale ripristina la copia di sicurezza. |
| **● REGISTRA** non parte | Non hai accesso in scrittura alla cartella di lavoro | Scegline un’altra con **File → Apri area di lavoro…**. |
| Le finestre dell’overlay non appaiono sopra LFS | LFS è a schermo intero esclusivo | Vedi la [sezione 10.4](#104-lfs-a-schermo-intero). |
| L’overlay mostra **NESSUN DATO** | La registrazione è ferma o non arrivano più campioni | Controlla la [spia di connessione](#92-spia-di-connessione) e il registro. Se la registrazione è ferma premi **● REGISTRA**. |
| La mappa o il livello del traffico mostra **Riferimento del circuito non disponibile** | Studio non riconosce questa configurazione del circuito | Controlla il codice del circuito. La [mappa in diretta](#108-mappa-in-diretta-e-colori) e il livello del traffico richiedono un riferimento per quel tracciato. |
| Compare **Posizione in pista non disponibile** | Il circuito è noto ma mancano posizioni valide | Controlla InSim e assicurati che il pilota sia in pista. Nel traffico **Dati parziali** indica che alcune posizioni mancano o sono approssimative. |
| Sulla mappa di analisi manca l’immagine o la traiettoria teorica | Il livello è disattivato o al circuito mancano i dati: una configurazione aperta, come BL1X, non ha una traiettoria teorica | Apri **Livelli** e selezionalo. I giri restano visibili. |
| L’altimetria indica che il terreno è disattivato | Il modello manca o è illeggibile | Controlla il file `.smx` nella cartella dati (sezione 13.2). Il profilo altimetrico funziona comunque. |
| Il trasferimento di carico o l’uso dell’attrito sembrano errati per una mod | L’applicazione non conosce l’auto | Vedi la sezione 15. |
| Studio si chiude all’avvio dopo un aggiornamento | La disposizione dei pannelli salvata potrebbe essere incompatibile | Verifica la versione e i [registri](#16-file-e-backup). Conserva `settings.ini` e le registrazioni. |
| Windows chiede l’accesso alla rete all’avvio | L’Osservatore potrebbe riaprire una pagina che avevi lasciato condivisa | Verifica la modalità dell’[Osservatore](#12-scheda-osservatore). Puoi disattivare la condivisione quando analizzi giri salvati. |
| La cartella sembra vuota | Un filtro nasconde i file, la ricerca è in corso o è aperta la cartella sbagliata | Cancella il filtro, controlla il percorso in **Registrazioni** e premi <kbd>F5</kbd>. Scegli una cartella con file di registrazione, non un grafico esportato. |
| Il confronto usa un altro giro | C’è un riferimento fisso per questa auto e questo circuito | Cerca la stella nell’elenco e verifica il [riferimento](#4-scegliere-i-giri-e-fissare-un-riferimento). |
| Il numero di giri varia tra le pagine | Il riferimento può essere fuori dalla selezione e alcuni giri non sono validi per i migliori tempi | Controlla caselle, tipi di file e avanzamento del caricamento. |
| Vedi i dati in diretta ma non vengono salvati CSV | Era attiva la modalità Solo overlay | Ferma la registrazione, deseleziona **Solo overlay (senza registrare CSV)** e riparti. I giri precedenti non sono stati registrati. |
| Le spie di **Bandiere** restano spente | Non ci sono bandiere in quel momento o la connessione InSim è caduta | Seleziona il livello per vedere entrambe le spie accese nell’anteprima, poi controlla la [spia di connessione](#92-spia-di-connessione). |
| L’Osservatore si apre ma i dati non si aggiornano | La pagina è disponibile ma non riceve nuovi tempi | Controlla la connessione InSim. Se registri, verifica anche i campioni in arrivo. Su un altro schermo controlla anche indirizzo e porta visualizzati. |
| Mancano le differenze di settore | Manca un tempo di settore o i giri non coincidono | Controlla il [riferimento della sessione](#124-confrontare-i-settori-in-diretta). In gara attendi il passaggio delle due auto allo stesso intermedio nello stesso giro. |
| Sono scomparsi la media del passo e l’andamento dell’aderenza | Un passaggio ai box, un cambio pilota o un’interruzione dei dati ha spezzato la sequenza | Controlla il [pannello del pilota](#123-pannello-del-pilota-osservato). La media richiede tre giri cronometrati consecutivi e l’andamento quattro giri interi consecutivi. Dopo un cambio pilota le linee delle gomme ricominciano. |
| I tempi funzionano ma non c’è video | Il video ha una connessione separata | Sulla LAN inserisci nel lettore il [codice video](#condividere-il-video-in-diretta) di Studio. Per un [invito via Internet](#condividere-via-internet) con video scegli **Guarda in diretta**. Mantieni aperta e visibile la finestra di LFS. |
| Il codice viene rifiutato | Il codice è scaduto o appartiene all’altro metodo di connessione | Il codice video locale va nel lettore. Per l’accesso via Internet chi ospita la sessione inserisce in Studio il codice dell’ospite. Richiedi un altro codice se il conto alla rovescia è terminato. |
| La mappa segue un’auto diversa da quella del video | La mappa e la telecamera di LFS sono indipendenti | Usa **Segui sulla mappa** per la tua mappa. Scegliere un altro pilota in **Regia** influisce su tutti gli spettatori della trasmissione. |
| Manca **Prossima sosta** | Il controllo dei box non è disponibile o non è stato autorizzato | Verifica [pilota e autorizzazioni per i box](#prossima-sosta-f12) in Studio. Durante un cambio pilota attendi che il pilota locale torni in pista con la stessa auto. |
| **Bordo pista** mostra un muro, una rete o un albero | Studio colloca queste telecamere in base al tracciato e non può sapere che cosa c’è accanto alla pista | Mentre quella telecamera è in onda, premi **Escludi questa telecamera**. Le vicine coprono il suo tratto, e **Ripristina tutte** la riporta. |
| **Bordo pista** è disattivato | Il circuito non ha la tabella del tracciato: configurazione aperta o giro molto corto | Usa **Frontale**, **Laterale** o **Radente**, che non richiedono il tracciato. |
| In **Monitor** manca il pulsante **Grafiche** | Le grafiche stanno sopra il video, e la pagina dell’ingegnere non le ha | Avvia il video in modalità spettatore; il pulsante compare con l’immagine. |
| Il tuo assistente non vede i tuoi giri | Non ha riletto le sue impostazioni o non ha il permesso | Chiudilo del tutto, riaprilo e inizia una nuova conversazione. Il [riquadro dell’ingegnere](#201-come-collegarlo) dice che cosa manca. |

[Torna all’indice](#indice)

## 19. Interpretare i risultati

- Un delta misura il tempo guadagnato o perso rispetto a un giro specifico.
  Stato delle gomme, carburante, traffico e traiettoria possono modificare il
  risultato. Esamina più di un giro pulito prima di trarre conclusioni.
- Il miglior tempo teorico somma i settori validi più veloci. Possono provenire
  da giri diversi, quindi usa il totale per individuare potenziali guadagni.
  Verifica se riesci a collegare le uscite e gli ingressi.
- Le prove automatiche di connessione e VR simulano LFS e SteamVR. I risultati
  sul tuo computer dipendono anche dal visore, dal driver e dalla modalità di
  visualizzazione. Vedi [Duplicazione VR](#11-duplicazione-vr).
- Il lettore dei dati delle auto deve ancora essere verificato con un file
  esportato direttamente da LFS.
- La traiettoria teorica tratteggiata segue le curve più dolci che stanno nella
  pista con tutta l’auto dentro. Confrontala con le linee continue dei giri
  registrati. La traiettoria migliore per una determinata auto dipende anche
  dalle gomme, dal traffico e dalla curva successiva.
- Le immagini dei circuiti sono quelle che gli sviluppatori di LFS pubblicano
  nel loro forum. Appartengono a loro e sono escluse dalla licenza di questa
  applicazione.

[Torna all’indice](#indice)

## 20. Il tuo assistente

Se su questo PC usi un assistente come ChatGPT o Claude, può leggere i tuoi
giri e le tue gare e ripassarli con te come farebbe un ingegnere di pista.
Gli chiedi nella sua finestra, scrivendo o a voce, e lì ti risponde con i
tuoi numeri. Legge solo quando gli chiedi qualcosa.

### 20.1. Come collegarlo

1. Premi il pulsante rotondo con l’ingegnere, in basso a destra nella
   finestra, oppure scegli **Aiuto → Chiedi al tuo ingegnere…**.
2. Il riquadro mostra gli assistenti di questo PC. Premi **Connetti** accanto
   al tuo. Studio si aggiunge alle impostazioni di quell’assistente, lascia
   accanto una copia di quelle precedenti e non cambia altro.
3. Completa il passaggio che il riquadro ti chiede ancora. Quasi tutti gli
   assistenti leggono le impostazioni solo quando si aprono: chiudi il tuo
   del tutto, anche con un clic destro sulla sua icona accanto all’orologio,
   e riaprilo.

Studio collega ChatGPT, Claude, Claude Code, Antigravity, GitHub Copilot,
Grok Build, LM Studio Bionic e LM Studio. Gli ultimi due rispondono con
modelli che girano sul tuo PC.

Per qualsiasi altro che accetti server MCP locali, premi **Come si fa**
accanto a **Un altro assistente** e copia da lì le impostazioni. Alcuni
accettano anche il
[plugin](https://github.com/fermga/LFS-Race-Engineer/tree/main/plugin), che
fa la stessa cosa. Un assistente che arriva in uno di questi due modi deve
prima chiederti il permesso. Il pulsante diventa arancione e il riquadro dice
chi lo chiede: premi **Consenti** o **Non ora**.

Un assistente che apri nel browser non può leggere ciò che c’è sul tuo PC.
Non possono farlo nemmeno le app per Windows che non accettano server locali,
come quelle di Gemini e Microsoft Copilot.

### 20.2. Come interrogarlo

Il riquadro dice che cosa può leggere l’assistente in quel momento: il giro e
la curva sullo schermo, la sessione in corso o tutto quello che hai
registrato. Ti propone tre domande comuni per quel momento, e puoi anche
scrivere la tua e premere **Chiedi**. L’assistente si apre con la domanda già
scritta, e sei tu a inviarla. Se non si può aprire così, la domanda viene
copiata perché tu la incolli.

Il riquadro è solo una scorciatoia. Puoi andare dall’assistente e chiedergli
direttamente, anche con Studio chiuso. Mentre guidi, usa la voce della sua
app, se ce l’ha.

| Chiedigli di | Che cosa legge |
| --- | --- |
| Un giro | Dove guadagna e perde tempo rispetto a un altro, ogni curva, le gomme, i freni, gli ammortizzatori, il bilanciamento e qualsiasi canale |
| Uno stint | Il passo e la sua costanza, il carburante, le gomme e le curve in cui continui a perdere tempo |
| Tutto quello che hai guidato | Tutto ciò che c’è nella cartella dei tuoi giri, aperto o no: circuiti, auto, giri migliori e i tuoi progressi |
| La sessione in corso | Classifica, distacchi, carburante, gomme, soste e che cosa è successo a ogni pilota, con Studio aperto e collegato a LFS |
| Sessioni precedenti | La classifica delle ultime, i loro giri e che cosa è successo |
| Studio | Come si fa qualcosa, secondo questo manuale. Chiedigli di mostrarti un giro o una curva e li apre in Studio |

Le prime volte che legge qualcosa, l’assistente può chiederti il permesso. Se
vuoi parlargli mentre guidi, scegli lì di non ricevere più la richiesta.

### 20.3. Che cosa tenere presente

- Legge, e l’unica cosa che può cambiare è ciò che Studio mostra sullo
  schermo. Non può toccare un assetto, un giro o un’impostazione, né chiedere
  una sosta, né guidare.
- Ciò che legge arriva all’azienda di quell’assistente, come il resto della
  tua conversazione. In una sessione con altri piloti questo comprende i loro
  nomi. Con un modello che gira sul tuo PC, resta lì.
- Finché un assistente è collegato, Studio conserva su questo PC ciò che accade
  nelle sessioni che registri, con i nomi dei loro piloti, così puoi chiedergliene
  in seguito. Tiene le ultime nove e **Disconnetti** le cancella.
- Può sbagliare. Chiedigli i numeri su cui si basa e controllali nei grafici
  prima di cambiare la tua guida o il tuo assetto.
- **Disconnetti** gli toglie subito il permesso e cancella Studio dalle sue
  impostazioni. **Cambia assistente** passa a un altro.
- Quando aggiorni LFS Race Engineer, il programma di installazione chiude la
  connessione per sostituire i file. Dopo, riapri l’assistente.
- Se non vuoi il pulsante sullo schermo, deseleziona **Visualizza → Pulsante
  dell’ingegnere**. **Aiuto → Chiedi al tuo ingegnere…** continua ad aprire
  il riquadro.

[Torna all’indice](#indice)
