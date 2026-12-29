# LFS Race Engineer · Manual do utilizador

O Studio permite analisar voltas, gravar uma sessão e acompanhar um piloto em
direto. Mantenha este manual aberto ao lado da janela principal. Prima
<kbd>Shift</kbd>+<kbd>F1</kbd> para abrir o manual e <kbd>F1</kbd> para consultar
o guia de canais. Os nomes em negrito correspondem aos controlos da aplicação.

F. Martinez Gamo (wuu no LFS, naiqun na CESAV) criou o LFS Race Engineer inspirado pela sua experiência como membro da comunidade [CESAV](https://www.cesav.es/) e da equipa [BRM](https://www.cesav.es/index.php?pid=6&team=46).

[JaumeAC](https://www.cesav.es/index.php?pid=37&piloto=2859) (BRM) · Piloto de testes e responsável por testar a aplicação

## Índice

| Tarefa | Secções |
| --- | --- |
| Início | [1. Instalação](#1-instalação-e-atualizações) · [2. Ligar ao LFS](#2-ligação-ao-lfs) · [3. Janela e atalhos](#3-a-janela-do-studio) · [4. Escolher voltas](#4-selecionar-voltas-e-fixar-uma-referência) |
| Comparação | [5. Análise e canais](#5-análise-e-canais-de-telemetria) · [6. Amortecedores](#6-amortecedores) · [7. Setores](#7-setores) · [8. Série de voltas](#8-série-de-voltas) |
| Em direto | [9. Gravar](#9-gravar-uma-sessão) · [10. Overlay](#10-o-separador-overlay) · [11. RV](#11-duplicar-o-overlay-em-rv) · [12. Observador](#12-o-separador-observador) |
| Na pista | [Tráfego e radar](#107-distinguir-adversários-e-tráfego) · [Mapa em direto e cores](#108-mapa-em-direto-e-cores) · [Painel do piloto](#123-painel-do-piloto-observado) · [Comparar setores](#124-comparar-setores-em-direto) · [Voltas da sessão](#126-voltas-da-sessão) |
| Consulta | [13. Mapa e altimetria](#13-mapa-e-altimetria) · [14. Menus e RAF](#14-menus-e-importação-de-repetições) · [15. Dados do carro](#15-dados-do-carro) · [16. Ficheiros e cópias](#16-ficheiros-e-cópias-de-segurança) |
| Partilhar | [Partilhar a página](#partilhar-a-página) · [Partilhar vídeo em direto](#partilhar-vídeo-em-direto) · [Partilhar pela Internet](#partilhar-pela-internet) · [Partilhar o controlo da câmara](#partilhar-o-controlo-da-câmara) · [Próxima paragem (F12)](#próxima-paragem-f12) · [Monitor, Realização e grafismos](#1210-monitor-realização-e-grafismos) · [Realização](#109-realização) |
| Assistente | [20. O seu próprio assistente](#20-o-seu-próprio-assistente) |
| Ajuda | [17. Exemplos](#17-três-formas-de-trabalhar) · [18. Resolver problemas](#18-resolução-de-problemas) · [19. Limites](#19-como-interpretar-os-resultados) |

## 1. Instalação e atualizações

O instalador inclui a aplicação e as respetivas dependências. Precisa do Windows
10 de 64 bits (versão 1809) ou posterior. Para receber dados em direto é
necessário o LFS 0.8B ou posterior. Pode analisar voltas guardadas com o LFS
fechado.

1. Descarregue a versão mais recente com o botão do
   [site](https://fermga.github.io/LFS-Race-Engineer/pt/). Também encontra
   `lfs-race-engineer-setup-x.y.z.exe` e o ficheiro `.sha256` correspondente na
   [página de versões](https://github.com/fermga/LFS-Race-Engineer/releases),
   onde estão as anteriores. O nome de uma compilação local pode incluir o
   identificador curto do commit. Para distinguir compilações da mesma versão,
   consulte **Ajuda → Acerca de**.
2. O instalador não tem assinatura digital. Confirme a origem antes de o abrir.
   Execute `Get-FileHash .\ficheiro.exe -Algorithm SHA256` no PowerShell com o
   nome real do ficheiro. Compare o resultado com a soma de verificação publicada
   para essa compilação. Se forem diferentes, interrompa a instalação e obtenha
   outra cópia.
3. Escolha entre instalar apenas para o seu utilizador ou para todos os
   utilizadores do computador. A segunda opção requer permissões de
   administrador. Se instalar apenas para o seu utilizador, escolha também a
   pasta das suas voltas. O instalador mostra como ficam arrumadas. Pode
   criar um atalho no ambiente de trabalho e incluir o Studio entre as
   aplicações que abrem ficheiros CSV. Abrir um ficheiro de volta no
   Explorador inicia então o Studio com essa volta selecionada; a área de
   trabalho só muda se o ficheiro estiver fora da que está em uso.
4. Abra *LFS Race Engineer* pelo menu Iniciar ou pelo atalho. Se já tem voltas
   gravadas, consulte
   [Selecionar voltas](#4-selecionar-voltas-e-fixar-uma-referência). Para gravar
   ou ver dados em direto, consulte [Ligação ao LFS](#2-ligação-ao-lfs).

Antes de atualizar, pare a captura e feche o Studio. Execute o novo
instalador na mesma pasta. Se usava a disposição antiga com painéis
empilhados, o mapa e a altimetria passam para a direita. A janela principal
mantém o tamanho e a posição. A visibilidade do registo da captura também se
mantém. A página do instalador para a pasta das voltas propõe a que já
utiliza.

Se o instalador avisar que há outros ficheiros na pasta, escolha uma pasta vazia
ou a instalação anterior do LFS Race Engineer. A desinstalação preserva as
gravações, o perfil, as vistas guardadas e as calibrações dos carros. Consulte
[Ficheiros e cópias de segurança](#16-ficheiros-e-cópias-de-segurança).

[Voltar ao índice](#índice)

## 2. Ligação ao LFS

Para conduzir ou acompanhar o carro como engenheiro, configure o OutSim
e o OutGauge uma vez. O InSim deve estar ativo sempre que abrir o LFS.
Para acompanhar os tempos basta o [InSim](#22-insim-dentro-do-lfs). No
Windows, também pode [iniciar o LFS como espectador](#iniciar-como-espectador-no-windows).

### 2.1. OutSim e OutGauge

Pare a captura e feche o LFS. Na primeira utilização, abra-o e feche-o para criar
`cfg.txt`. Na barra de menus do Studio, abra **Configurar LFS… → Piloto /
Engenheiro**. Em **Definições de captura…**, escolha portas UDP diferentes
para o OutSim e o OutGauge.

No Windows, com o LFS neste PC, **Automático** está selecionado por predefinição.

1. Clique em **Escolher pasta do LFS…** e selecione a pasta que contém
   `LFS.exe` e `cfg.txt`. O Studio verifica o ficheiro a seu pedido.
   Ao arrancar não procura instalações.
2. Reveja as diferenças destacadas. Clique em **Aplicar alterações** e
   confirme. O Studio altera apenas o OutSim e o OutGauge, usa as portas
   atuais e bloqueia a escrita se detetar um conflito.
3. Quando as definições coincidirem, clique em **Iniciar LFS com InSim**.
   Pode dispensar o comando do chat. As opções de visualização do
   espectador não são aplicadas.

Antes de iniciar o jogo, em **Modo de ecrã**, mantenha **Conforme o LFS**
ou escolha **Em janela** ou **Ecrã inteiro**. A captura e a partilha
ativam-se em separado.

O Studio guarda a pasta verificada no perfil local. Se mantiver as portas,
pode voltar a usar o botão de arranque sem reler `cfg.txt`. Com o LFS
fechado, clique em **Atualizar** para verificar novamente as definições ou
antes de desfazer uma alteração.

As alterações mantêm-se. O Studio guarda no perfil local apenas as definições
afetadas para desfazer a última alteração em cada instalação. Feche o LFS,
escolha a mesma pasta, clique em **Desfazer** e confirme.

Para editar o ficheiro, escolha **Manual**. Se o InSim estiver noutro
computador ou se não usar o Windows, estes passos aparecem diretamente.
Faça uma cópia de segurança de `cfg.txt` e clique em **Copiar linhas de cfg.txt**.
Num editor de texto, substitua apenas as entradas do OutSim e do OutGauge,
mantenha uma linha por definição e guarde. Com dois computadores, ajuste os
dois endereços IP de acordo com a secção 2.3. `OutSim Opts 1ff` ativa os
canais de cada roda, os comandos do piloto e a distância percorrida na volta.

Verificação opcional neste PC. Copie apenas as linhas do OutSim e do
OutGauge do ficheiro `cfg.txt` que guardou e clique em **Verificar linhas
copiadas**. O Studio compara-as com as definições atuais para `127.0.0.1`
e assinala entradas em falta, duplicados e valores diferentes. O texto
não é guardado.

### 2.2. InSim dentro do LFS

Se usou **Iniciar LFS com InSim** ou o
[arranque como espectador](#iniciar-como-espectador-no-windows), o InSim já
está ativo. Ao iniciar o LFS manualmente, abra **Configurar LFS…** e clique em **Copiar comando do InSim**. No LFS
prima <kbd>T</kbd>, cole o comando (`/insim 29999` por predefinição) e prima
Enter. Quando o Studio estabelecer a ligação, o indicador da barra de captura
passa a verde. O comando é para o chat, não deve ser escrito em `cfg.txt`.

Para experimentar o overlay, marque **Só overlay (sem gravar CSV)** em
**Definições de captura…**, prima **● CAPTURAR** e conduza na vista do piloto. Em
**Overlay**, ative os indicadores de mudança e velocidade.

### 2.3. Portas

| Serviço | Porta | Dados |
| --- | --- | --- |
| OutSim | 30000 (UDP) | Posição, velocidade, aceleração e, por roda, carga, deslizamento, suspensão e temperatura do ar no pneu |
| OutGauge | 30001 (UDP) | Regime, mudança, combustível, luzes do painel e posição dos pedais |
| InSim | 29999 (TCP) | Voltas, parciais, posições, bandeiras, paragens nas boxes e outros carros |

Por predefinição, o LFS envia os dados para `127.0.0.1` neste computador.
Ao guardar as alterações em **Definições de captura…**, as portas mostradas
em **Configurar LFS…** são atualizadas. Para OutSim ou OutGauge, repita a
secção 2.1 com as novas linhas. Para InSim, use o novo comando na secção 2.2.

Se o LFS estiver noutro computador, indique o endereço desse computador em
**Anfitrião do InSim** nas **Definições de captura…**. No respetivo `cfg.txt`,
introduza o endereço do PC do Studio em `OutSim IP` e `OutGauge IP`.

### 2.4. Verificar a ligação

Verifique primeiro o InSim e percorra alguns metros com a captura ativa. Se a
mudança variar mas faltarem dados das rodas, verifique o OutSim. Se houver dados
de movimento mas faltarem combustível e mudança, verifique o OutGauge. Pare o
teste e desmarque **Só overlay (sem gravar CSV)** antes de gravar voltas. O
[indicador e os contadores](#9-gravar-uma-sessão) permitem distinguir a ligação
da gravação.

[Voltar ao índice](#índice)

## 3. A janela do Studio

A barra superior permanece visível em toda a aplicação. Clique em
**Escolher voltas**, à esquerda, para abrir a lista. A opção selecionada na barra
determina o conteúdo da área central.

| Área | Para que serve |
| --- | --- |
| **Análise** | Consulte os tempos em **Resumo**, **Setores** e **Série de voltas**. Verifique a aderência em **Pneus** e os comandos do piloto em **Travões** e **Motor**. Analise a resposta do carro em **Suspensão**, **Amortecedores** e **Equilíbrio do carro**. Ao regressar, verá a última página consultada. |
| **Overlay** | Escolha os indicadores que aparecem sobre o jogo e configure cada camada. |
| **Observador** | Acompanhe um piloto e partilhe a sessão em direto num navegador. |
| **Crew Chief** | Escolha o que lhe diz o Crew Chief e com que frequência. Aparece quando [partilha as capturas com ele](#93-definições-de-captura). |
| **Canais de telemetria** | Escolha sinais individuais e organize os gráficos. O painel **Canais**, à esquerda, atua sobre o gráfico ativo. |

**Mapa do circuito** e **Altimetria** partilham o painel direito. Alterne entre
ambos na parte inferior. Arraste o cabeçalho de um painel para o colocar noutro
lado ou o deixar flutuante. Em **Ver**, pode recuperar painéis fechados e mostrar
o **Registo da captura**. Use **Ver → Repor disposição** para voltar à posição
inicial.

O botão redondo do engenheiro, em baixo à direita, é a entrada para
[o seu próprio assistente](#20-o-seu-próprio-assistente), que pode rever as
voltas consigo.

A barra de estado indica o progresso do carregamento, a posição do cursor em
metros ou segundos e, à direita, o seu espaço de trabalho. Clique nele para ver
[as suas pastas](#44-arrumar-as-voltas-em-pastas). Clique no ícone de informação
junto a uma medida para saber como a interpretar. Consulte
**Ajuda → Guia de canais…** para ver as definições dos sinais.

### O que a aplicação guarda

O Studio guarda o espaço de trabalho, a seleção dos ficheiros que ainda se
encontram na pasta, as referências por carro e circuito, as vistas, as definições
de captura e a posição das camadas. Ao fechar o Studio normalmente, a disposição
da janela é guardada. Uma atualização da interface pode repor os painéis na
posição original.

### Idioma

Em **Ver → Idioma**, escolha **English**, **Español**, **Français**, **Deutsch**,
**Italiano**, **Português**, **Русский**, **简体中文** ou **Türkçe**. Na primeira utilização, o
Studio adota o idioma do sistema se estiver disponível. Caso contrário, abre em
inglês. A alteração aplica-se na próxima abertura. Pode reiniciar agora ou mais
tarde.

O idioma aplica-se ao Studio, ao overlay, ao Observador, ao guia de canais e a
este manual. Os convidados podem escolher o idioma da página de acesso pela
Internet. Depois de entrarem, veem o Observador no idioma do anfitrião.

### Atalhos de teclado

| Tecla | Ação |
| --- | --- |
| <kbd>Ctrl</kbd>+<kbd>O</kbd> | **Ficheiro → Abrir espaço de trabalho…** |
| <kbd>Ctrl</kbd>+<kbd>L</kbd> | Abrir a lista de voltas com o cursor no campo de pesquisa |
| <kbd>Espaço</kbd> | Marcar ou desmarcar a volta atual com a lista ativa |
| <kbd>Esc</kbd> | Fechar a lista flutuante |
| <kbd>F11</kbd> | **Ver → Ecrã inteiro** · Alternar entre o ecrã inteiro e a vista anterior. <kbd>Esc</kbd> também permite sair do ecrã inteiro se nenhum menu, painel ou caixa de diálogo usar essa tecla. |
| <kbd>F5</kbd> | **Ficheiro → Atualizar capturas** |
| <kbd>Ctrl</kbd>+<kbd>Q</kbd> | **Ficheiro → Sair** |
| <kbd>F1</kbd> | **Ajuda → Guia de canais…** |
| <kbd>Shift</kbd>+<kbd>F1</kbd> | **Ajuda → Manual do utilizador…** |

[Voltar ao índice](#índice)

## 4. Selecionar voltas e fixar uma referência

### 4.1. Abrir uma pasta

Clique em **Escolher voltas** no canto superior esquerdo. Se já houver ficheiros
selecionados, o botão apresenta **Voltas** e a quantidade. Passar o rato por cima
não abre a lista.
Use <kbd>Ctrl</kbd>+<kbd>L</kbd> para escrever diretamente no filtro.
O mapa continua visível à direita.

Clique em **Abrir pasta…** no painel **Capturas** ou prima
<kbd>Ctrl</kbd>+<kbd>O</kbd>. Escolha a pasta dos ficheiros CSV de captura.
O Studio pesquisa também as subpastas. Confirme o caminho junto ao botão. Mudar
de pasta limpa o filtro e a seleção anterior.

Esta pasta torna-se o espaço de trabalho das próximas gravações. O Studio
[arruma as voltas em pastas](#44-arrumar-as-voltas-em-pastas) dentro dela. A
pasta inicial é `Documentos\LFS Race Engineer`. Escolha uma localização fora da
pasta do jogo com permissão de escrita. **Fixar** mantém a lista aberta. Feche o
painel com × para voltar à lista flutuante. Esta fecha ao voltar a clicar no
botão, ao clicar fora ou ao premir <kbd>Esc</kbd>. Também se oculta quando
afasta o rato, exceto durante a pesquisa.

### 4.2. Selecionar uma volta ou uma série de voltas

| Coluna | Significado |
| --- | --- |
| **Ficheiro** | Nome do ficheiro |
| **Volta (s)** | Tempo do LFS ou, se faltar, tempo medido no ficheiro. Em branco numa sessão. |
| **Tipo** | **Sessão** para uma série completa, **Volta** e número para uma volta individual, **Importada** para uma volta importada do LFS. **(parcial)** indica uma volta incompleta e **(início)** uma partida da grelha. |
| **Carro**, **Circuito** | Códigos usados pelo LFS, por exemplo `XFG` e `BL1` |
| **Amostras** | Número de amostras do ficheiro |
| **Dist. (m)** | Distância percorrida |
| **Tamanho (KB)** | Tamanho do ficheiro |
| **Pasta** | Pasta dentro do espaço de trabalho. Em branco se o ficheiro estiver diretamente nele. |

1. Filtre por ficheiro, carro, circuito ou pasta. Clique no cabeçalho de uma
   coluna para ordenar. A volta selecionada em primeiro lugar mantém a
   prioridade.
2. Clique numa linha para analisar uma volta. Marque as caixas de outras voltas
   para as adicionar e desmarque-as para as retirar. Ctrl e Shift são opcionais.
3. Para analisar uma série, filtre a lista e clique no botão que indica quantos
   ficheiros visíveis serão selecionados. Verifique se inclui sessões, voltas
   parciais ou partidas da grelha. **Desmarcar** limpa a seleção.
4. **Atualizar** (<kbd>F5</kbd>) volta a ler a pasta. O Studio recarrega os
   ficheiros selecionados se o tamanho ou a data de modificação mudar. Durante a
   gravação, cada volta aparece assim que é guardada. Os CSV antigos podem
   demorar um pouco a ser identificados.

A referência fixa conta como mais um ficheiro se não estiver na seleção. Até três
ficheiros, os resultados aparecem à medida que são carregados. A partir de
quatro, consulte a barra de estado. Os gráficos são atualizados em conjunto após
o carregamento ou erro de todos os ficheiros. O mapa pode apresentar as
trajetórias antes. Se alterar a seleção durante a leitura, a nova seleção terá
prioridade. Confirme as voltas antes de exportar.

### 4.3. Comparar sempre com a mesma volta

A primeira volta marcada é a referência **(ref)**. Clique, por exemplo, na volta
3 e marque a caixa da volta 5. A comparação mostra as diferenças da volta 5 face
à 3. A volta 3 continua a ser a referência depois de ordenar por tempo.

- Clique com o botão direito na volta 3 e escolha
  **Usar como volta de referência**. Escolha uma volta completa com carro e
  circuito identificados. Uma estrela (★) indica a referência fixa.
- O Studio guarda uma referência por carro e circuito. O primeiro ficheiro
  selecionado determina qual se aplica. Se o ficheiro de referência ainda
  existir, o Studio inclui-o nas comparações mesmo que a caixa esteja desmarcada.
- Escolha **Deixar de usar como referência** no mesmo menu para voltar a utilizar
  a primeira volta marcada.

**Setores** e **Série de voltas** usam os ficheiros marcados. **Amortecedores**
compara as duas primeiras voltas marcadas. Marque a referência para a incluir
nestas páginas. Um ficheiro de sessão permite percorrer a série completa. As
médias, tendências e a melhor volta teórica usam voltas lançadas completas.
Excluem ficheiros de sessão, voltas parciais e partidas da grelha.

### 4.4. Arrumar as voltas em pastas

O Studio guarda cada volta assim que termina, na pasta do seu circuito, do seu
carro e do início da sua série de voltas. Por exemplo, as voltas de uma série
com o XFG em Blackwood GP vão para `BL1\XFG\2026-12-26 10-15-30`. A série começa
com a gravação e recomeça se a sessão for reiniciada ou se mudar o carro ou o
circuito.

Clique no espaço de trabalho da barra de estado, no ícone de pasta junto ao
caminho em **Capturas** ou em **Ficheiro → Pastas de voltas…** para ver as
pastas e quantas capturas tem cada uma. Escolha uma e use os botões à direita.

- **Nova pasta…** e **Mudar nome…** permitem acrescentar pastas suas, por
  exemplo uma para um campeonato.
- **Mover para aqui as voltas selecionadas** leva para essa pasta as voltas
  marcadas na lista. **Desfazer** devolve-as ao seu lugar. Também pode
  clicar com o botão direito numa volta e escolher
  **Mover para uma pasta…**. O mesmo menu tem **Mostrar só a sua pasta** e
  **Abrir a sua pasta**.
- **Mostrar as suas voltas** deixa na lista só as voltas dessa pasta. Limpe o
  filtro para voltar a ver todas.
- **Abrir no Explorador** abre a pasta no Windows para copiar ou eliminar
  ficheiros.
- **Alterar…** escolhe outro espaço de trabalho. As voltas que já tem ficam onde
  estão.
- **Organizar capturas…** leva as gravações de versões anteriores para a
  pasta do seu circuito e do seu carro. Mostra primeiro o que vai para cada
  sítio e nada se move até aceitar. As pastas com um nome dado por si
  começam desmarcadas. Também remove as pastas sem voltas deixadas por
  versões anteriores e deixa onde estão as capturas que não indicam o carro
  ou o circuito.

Ao mover voltas, o Studio nunca substitui um ficheiro. A seleção e a referência
fixa acompanham as voltas movidas aqui. Se as mover no Explorador, volte a
selecioná-las.

[Voltar ao índice](#índice)

## 5. Análise e canais de telemetria

Em **Capturas**, marque voltas do mesmo carro no mesmo circuito. Escolha um dos
nove separadores de **Análise** consoante os dados que pretende comparar.

| Separador | O que pode comparar |
| --- | --- |
| **Resumo** | Tempo ganho ou perdido em cada curva, velocidade, pedais e direção. |
| **Setores** | Tempos parciais de todas as voltas marcadas e melhor combinação possível. |
| **Série de voltas** | Ritmo, regularidade, combustível e evolução das quatro rodas. |
| **Pneus** | Deslizamento, temperatura e carga de cada roda. |
| **Travões** | Início da travagem, posição do pedal, desaceleração, bloqueios e força de travagem por eixo. |
| **Motor** | Mudanças, regime do motor, acelerador, patinagem e velocidade à saída da curva. |
| **Suspensão** | Curso, velocidade do amortecedor, rolamento e cabeceio da carroçaria e cambagem. |
| **Amortecedores** | Distribuição das velocidades da haste nas duas primeiras voltas marcadas. |
| **Equilíbrio do carro** | Deriva de cada eixo, resposta à direção e acelerações combinadas. |

Em **Resumo**, **Pneus**, **Travões**, **Motor**, **Suspensão** e
**Equilíbrio do carro**, a primeira volta da comparação (L1) serve de
referência. Pode ser a que fixou com a estrela. Se comparar duas ou mais
voltas, o cabeçalho mostra inicialmente os valores da L2. Use **Volta** para
escolher outra. A escolha aplica-se aos seis separadores e os gráficos
mantêm as curvas de todas as voltas. Se escolher a L1, verá os valores dessa
volta sem diferenças.

Os separadores **Setores**, **Série de voltas** e **Amortecedores** usam apenas
as voltas marcadas. Para incluir a referência fixa nestes três separadores,
marque também a respetiva caixa. As secções 6 a 8 explicam os cálculos.

Use **Ir para o gráfico** para aceder ao bloco pretendido. Nos cinco separadores
técnicos, clique num grupo para reunir os gráficos relacionados.
**Todos os gráficos** repõe a lista completa. Clique em ⓘ junto de um indicador
ou gráfico para ler a explicação. Para a fechar, prima <kbd>Esc</kbd> ou clique
fora da caixa.

### 5.1. Comparar uma curva com a referência

Em **Resumo**, **Tempo de volta** usa o tempo válido do LFS ou, na falta de um
tempo oficial, o da captura. **Velocidade máxima** dá prioridade à velocidade em
relação ao solo e recorre ao velocímetro se esse dado faltar. **A fundo** e
**A travar** indicam percentagens de tempo.

Escolha **Distância** e clique numa linha de **Curva a curva**. As faixas
numeradas delimitam as curvas do mapa. O cursor desloca-se para o vértice, o
ponto mais apertado da curva. O vértice é o mesmo nas duas voltas, mesmo que
cada piloto atinja a velocidade mínima num ponto diferente. Se não dispuser da
geometria do circuito, a aplicação tenta identificar as curvas a partir da
trajetória registada. Nesse caso, a numeração pode variar de volta para volta.

| Coluna | Como interpretar |
| --- | --- |
| **Entrada [km/h]**, **Mín. [km/h]**, **Saída [km/h]** | Velocidades nos limites da faixa e velocidade mínima no seu interior. Entre parênteses surge a diferença face à referência em km/h. |
| **Trava [m antes]** | Primeiro ponto em que o pedal do travão ultrapassa os 2 % até se atingir a velocidade mínima. `146 (16 m antes)` indica que começou a travar a 146 m do vértice e a referência a 130 m. |
| **A fundo [m depois]** | Primeiro ponto com pelo menos 98 % de acelerador a partir da velocidade mínima. `89 (19 m depois)` indica que a referência acelerou a fundo a 70 m do vértice. Um valor negativo situa o ponto antes do vértice. |
| **Além do limite [s]** | Segundos de bloqueio, patinagem e deslizamento lateral dianteiro ou traseiro dentro da faixa. Só aparecem durações a partir de 0,05 s. Os fenómenos podem ocorrer em simultâneo. |
| **Tempo [s]** e **Δ ref. [s]** | Duração do troço e segundos ganhos (−) ou perdidos (+) face à referência. As barras à esquerda indicam ganhos e as da direita, perdas. |

A procura do início da travagem começa até 250 m antes da faixa, sem recuar para
lá do fim da curva anterior. A procura do ponto de aceleração a fundo
prolonga-se até 250 m depois da faixa. Um travessão nas colunas dos pedais
indica que o ponto não foi detetado. Só há comparação se o ponto tiver sido
detetado nas duas voltas. **Retas** agrupa os troços entre curvas e **Volta**
apresenta o total.

Passe a **Travões** ou **Motor** para examinar a mesma curva. Use as setas junto
ao seletor para percorrer as curvas. Os gráficos incluem até 100 m de cada lado
para mostrar a aproximação e a saída. **Tempo em curva** mede apenas o tempo
dentro da faixa. **Δ tempo** mostra ou oculta a diferença de tempo acumulada
desde a linha de meta. Se entrar com +0,30 s e sair com +0,10 s, ganhou 0,20 s
nessa curva e continua 0,10 s atrás.

**Volta completa** repõe os valores gerais e o mapa completo. Ao ajustar o zoom
manualmente, os indicadores voltam a referir-se à volta inteira. As diferenças
numéricas resultam de subtrair a referência ao valor selecionado. Passar de 64 %
para 62 % corresponde a −2 pontos percentuais (pp).

### 5.2. Travagem e saída de curva

Em **Travões**, comece por **Resposta dos pedais**. Compare a velocidade, a
posição do pedal do travão e a aceleração longitudinal. Um valor negativo indica
desaceleração. **Travagem máxima** exprime a sua intensidade em g e usa o
percentil 99 para reduzir a influência de picos isolados. **Travagens** conta
cada vez que o pedal ultrapassa os 2 % e inclui uma travagem já em curso ao
cruzar a meta.

Em **Repartição e bloqueios**, identifique a primeira roda a bloquear e
verifique quanto carregou no pedal nesse ponto. **Travagem dianteira** resume a
proporção da força de travagem exercida pelos pneus dianteiros. O cálculo usa a
mediana das amostras em que o pedal ultrapassa os 30 %.

**Potência de travagem** estima em kW a energia que o carro perde por segundo ao
travar. Quando o pedal do travão ultrapassa os 5 %, o Studio multiplica a força
longitudinal resultante dos pneus que se opõe ao movimento pela velocidade do
carro. Nos restantes casos, mostra zero. Compare travagens com velocidades de
entrada semelhantes. Esta estimativa não permite determinar a temperatura dos
travões.

Em **Motor**, abra **Passagens de caixa** para acompanhar a velocidade, o
regime do motor e a mudança engrenada. No cursor, N indica o ponto morto (0)
e R a marcha-atrás (−1). A passagem pelo ponto morto entre duas mudanças
conta como uma só passagem de caixa. **Combustível usado** indica a
diferença entre os níveis inicial e final em percentagem do depósito. Numa
volta com reabastecimento aparece um travessão.

**Sem usar os pedais** mede a percentagem de tempo com o acelerador e o
travão a 2 % ou menos, independentemente da velocidade. O canal `coasting`
usa uma regra diferente. Só fica ativo se ambos os pedais estiverem abaixo
de 5 % e a velocidade for superior a 3 m/s.

Em **Saída de curva**, compare o ponto em que começa a acelerar, o momento em
que acelera a fundo e a eventual patinagem de uma roda. Se acelerar mais cedo e
sair mais devagar, verifique a patinagem e a velocidade mínima antes de atribuir
a diferença à mudança escolhida.

### 5.3. Equilíbrio e aderência por roda

Em **Equilíbrio do carro**, **Entrada em curva** reúne a direção, a rotação do
carro e a deriva. Compare a rotação medida com a estimada a partir da velocidade
e da direção. Se as duas curvas do gráfico tiverem o mesmo sinal, a mais
afastada de zero indica uma rotação mais rápida. Verifique se, a velocidades
semelhantes, o carro roda mais quando vira mais o volante.

**Equilíbrio em curva** estima qual dos eixos desliza mais. Para cada
amostra, o Studio calcula o valor absoluto da tangente do ângulo de deriva
de cada roda e tira a média por eixo. Depois subtrai a média traseira à
dianteira. Para ângulos pequenos, o resultado aproxima-se da diferença de
deriva entre eixos. O valor da volta é a mediana das amostras com pelo menos
0,5 g de aceleração lateral em qualquer dos sentidos. O Studio indica
subviragem a partir de +0,5°, sobreviragem para valores iguais ou inferiores
a −0,5° e equilíbrio neutro entre estes limites. Ao escolher uma curva,
**Equilíbrio de deriva** usa as amostras dessa faixa. Compare os valores com
os segundos de deslizamento de cada eixo. Uma mediana próxima de zero pode
ocultar uma mudança de comportamento entre a entrada e a saída.
**Ângulos de deriva** coloca **Equilíbrio de deriva** ao lado de
**Deriva do carro**.

Em **G-G · volta completa**, cada ponto combina a aceleração lateral no eixo
horizontal com a longitudinal no eixo vertical. Há um círculo a cada 0,5 g,
até ao maior valor traçado. O diagrama mostra as combinações atingidas ao
longo de toda a volta, mesmo que tenha escolhido uma curva.

Em **Pneus**, distinga estas duas medidas.

- **No limite** indica a percentagem de tempo com pelo menos um pneu em que 95 %
  ou mais da zona de contacto está a deslizar (`SlipFraction` ≥ 0,95). Isto pode
  acontecer sem que se assinale um bloqueio, patinagem ou deslizamento lateral.
- **Deslizamentos** permite localizar esses três fenómenos por roda. O bloqueio
  inclui as rodas que giram demasiado devagar a partir dos 25 km/h. A patinagem
  indica uma rotação excessiva. O deslizamento lateral é contabilizado a partir
  dos 10,8 km/h. Se o mesmo fenómeno ocorrer em várias rodas ao mesmo tempo,
  conta apenas uma vez no total desse tipo. Uma roda pode patinar e deslizar
  lateralmente em simultâneo.

Compare **Aderência e carga** com **Temperatura e carga** no mesmo ponto. A
temperatura é a do ar no interior do pneu. **Pneu mais quente** compara as
médias dos últimos dois segundos de cada roda. Em **Série de voltas** usa-se a
última leitura de cada roda.

### 5.4. Movimento da suspensão

Em **Suspensão**, use **Curso e amortecimento** para localizar movimentos
rápidos da haste do amortecedor. Um valor positivo indica compressão e um valor
negativo, extensão. Se detetar um pico isolado, verifique o curso e a carga
dessa roda no mesmo ponto do mapa.

O curso utilizado em cada eixo corresponde ao da roda com maior curso. Para
reduzir a influência de leituras isoladas, excluem-se 0,5 % das amostras de cada
extremo. O valor indica quanto se deslocou a suspensão. Por si só, não permite
determinar a altura ao solo nem confirmar se o fundo do carro tocou no asfalto.

Em **Atitude e cambagem**, acompanhe o rolamento da carroçaria nas mudanças de
direção, o cabeceio ao travar ou acelerar e a cambagem de cada roda em relação
ao piso. **Rolamento por g** resume a inclinação lateral por cada g a partir de
0,5 g de aceleração lateral. Ao escolher uma curva, verá as inclinações máximas
da carroçaria em valor absoluto.

### 5.5. Canais de telemetria e vistas guardadas

Abra **Canais de telemetria** na barra superior para investigar um sinal
específico. Por exemplo, para estudar a saída de uma curva, compare a rotação
das rodas, a velocidade indicada e a velocidade em relação ao solo no separador
Transmissão.

Uma vista reúne separadores, gráficos e sinais. Pode reutilizá-la com outras
voltas. A seleção de ficheiros em **Capturas** é guardada à parte.

O seletor superior apresenta duas vistas, seguidas das que guardou. Escolha
**Vista em branco** para começar com um gráfico vazio e marque em **Canais** os
sinais que pretende comparar.

A **Vista padrão** organiza os gráficos em seis separadores.

| Separador | O que pode comparar |
| --- | --- |
| Pedais | Posição e velocidade de acionamento do acelerador e do travão, sobreposição (ambos acima de 5 %), andamento por inércia (ambos abaixo de 5 % a mais de 3 m/s) e travagem com direção. O indicador **Sem usar os pedais** de **Motor** usa outro limiar (secção 5.2). |
| Contacto | Deslizamento longitudinal, ângulo de deriva e potência dissipada por cada pneu, com a temperatura do ar num gráfico de barras. |
| Cargas | Transferências de carga longitudinais e laterais, repartição da carga e compressão das suspensões dianteira e traseira. |
| Direção | Ângulos das duas rodas dianteiras, binário no volante, movimentos e correções da direção. |
| Forças | Forças longitudinais e laterais dos pneus e acelerações do carro no diagrama G-G. |
| Transmissão | Regime do motor, rotação das rodas, velocidade indicada e em relação ao solo e utilização da embraiagem. |

**Guardar** conserva todos os separadores da vista, os respetivos gráficos e os
canais de cada gráfico. Se partir de uma das duas vistas incluídas, escolha um
nome para a sua. Depois poderá abri-la no mesmo seletor. Um ponto no botão
indica alterações por guardar.

A seta junto a **Guardar** dá acesso a **Guardar como…** para criar uma cópia
com outro nome e a **Eliminar** para apagar a vista personalizada que está
aberta. As duas vistas incluídas mantêm-se sempre disponíveis. Se mudar de vista
ou fechar a aplicação com alterações pendentes, pode guardá-las antes de sair.

### 5.6. Organizar separadores e gráficos

- Em **+ Adicionar**, escolha **Separador** para criar outro separador. Faça
  duplo clique no nome para o alterar ou arraste o separador para o mover.
  Clique com o botão direito para aceder a **Mudar nome do separador…** e
  **Fechar separador**. A vista mantém pelo menos um separador.
- Para adicionar um gráfico ao separador atual, abra **+ Adicionar** e escolha
  **Gráfico**, **Barras** ou **Dispersão XY**.
- Clique num gráfico ou no respetivo título. A moldura azul identifica o gráfico
  a editar ou exportar. Os sinais aparecem no painel lateral **Canais**.
  **Só este gráfico** amplia o gráfico ativo. Volte a clicar no botão para ver
  os restantes sem perder o nível de zoom.
- As setas na barra de título deslocam o gráfico para cima ou para baixo e o X
  remove-o. Arraste a linha entre dois gráficos para ajustar a altura de cada
  um. Clique no lápis para abrir **Editar gráfico** e alterar o título, o tipo e
  os canais.

Cada tipo de gráfico permite comparar os dados de uma forma diferente.

- **Gráfico** admite até oito canais. **Sobrepostas** agrupa os sinais com
  escalas e unidades compatíveis. Desmarque a opção para separar as curvas.
  **Norm** ajusta cada curva a uma escala de 0 a 1 para comparar a forma de
  sinais com unidades diferentes.
- **Barras** mostra uma barra por volta para cada canal. **No cursor** substitui
  a média da volta pelo valor no último ponto assinalado. Até assinalar um
  ponto, verá a média.
- **Dispersão XY** representa um canal em função de outro. Marque primeiro o
  canal X e depois o Y. Também pode procurar um sinal no editor e clicar em
  **Atribuir a X** ou **Atribuir a Y**. O diagrama G-G do separador Forças
  compara a aceleração lateral com a longitudinal.

### 5.7. Escolher canais no painel lateral

Marque uma caixa para adicionar um sinal ao gráfico ativo ou desmarque-a para o
remover. Se fechar o painel, volte a abri-lo em **Ver → Canais** enquanto
estiver em **Canais de telemetria**.

| Grupo | Conteúdo |
| --- | --- |
| **Piloto** | Acelerador, travão, embraiagem, travão de mão, direção e binário no volante |
| **Veículo** | Velocidade indicada no velocímetro e velocidade real em relação ao solo |
| **Motor** | Regime do motor, mudança engrenada, combustível e turbo |
| **Chassis** | Aceleração, velocidade, rotação e inclinação do carro |
| **Suspensão** | Curso, carga, velocidade do amortecedor e ângulo de direção |
| **Pneus** | Deslizamento, forças, temperatura e contacto com o solo |
| **Calculados** | Subviragem, transferência de carga, utilização do atrito e outros dados |
| **Circuito** | Curvatura, inclinação, largura e distância à trajetória de referência |
| **Ajudas** | Indicadores do controlo de tração, ABS, limitador das boxes e piscas |
| **Volta** | Tempo e posição na volta |
| **Contexto** | Carro, circuito, condições meteorológicas, tempos de volta e parciais |

Pesquise por nome, grupo, identificador no CSV ou unidade. Pode combinar
palavras sem acentos e pesquisar também pelo nome em inglês. Por exemplo,
`wheel_FL` encontra os sinais da roda dianteira esquerda. *Disponíveis* mostra
os canais numéricos da referência. **Marcados** mostra os do gráfico ativo. Pode
combinar os dois filtros sem alterar a seleção nem a ordem das caixas. Se faltar
um canal, aparece esbatido. Ao abrir outra volta, a configuração do gráfico
mantém-se.

Uma predefinição guarda a seleção de canais de um único gráfico. Abra
**Predefinições** e escolha **Círculo de aderência**, **Transferência de carga**
ou uma predefinição sua para substituir os canais do gráfico ativo. Em
**Ações**, use **Guardar…** ou **Eliminar** para gerir as suas predefinições,
**Limpar tudo** para anular a seleção e **Expandir** ou **Recolher** para
mostrar ou ocultar o conteúdo dos grupos.

**Ajuda → Guia de canais…** (<kbd>F1</kbd>) explica o que mede cada canal, em
que unidade e como interpretar os valores.

### 5.8. Ler os gráficos e sincronizar o cursor

**Distância** compara a mesma posição em metros a partir da linha de meta. Os
metros percorridos desde a grelha de partida até à primeira passagem pela meta
são negativos. **Tempo** compara os segundos decorridos desde a primeira amostra
de cada ficheiro. Use este eixo para analisar uma paragem ou uma captura sem
dados de posição em pista. O mapa e o perfil altimétrico acompanham o eixo
escolhido.

- Desloque o cursor sobre um gráfico ou use a reprodução no mapa. Nos
  separadores de análise, junto ao título, verá as leituras mais próximas do
  cursor e as da referência. Se houver apenas um sinal contínuo e os valores
  forem diferentes, aparece também a diferença.
- Em **Canais de telemetria**, consulte a tabela na parte inferior de
  **Canais**. A tabela conserva a última posição quando o cursor sai do gráfico.
  Com três ou mais voltas, pode escolher a que pretende ver ao lado de L1 sem
  alterar as curvas. Um travessão indica que falta a leitura.
- Use a roda do rato para ampliar ou reduzir o troço da volta apresentado.
  Arraste para se deslocar e faça duplo clique para voltar a ver a volta
  completa. **Repor zoom** faz o mesmo em todos os gráficos do separador. Em
  **Análise**, os gráficos da mesma página com o mesmo eixo deslocam-se em
  conjunto. Em **Canais de telemetria**, ative **Ligar eixos X** para os
  sincronizar.

A legenda identifica as voltas. Se uma linha do painel mostrar um único sinal,
cada volta tem uma cor. Se mostrar vários, cada sinal tem uma cor e o tipo de
traço distingue as voltas. Para sinais com dois estados, como o bloqueio de uma
roda, cada volta ocupa uma faixa que fica preenchida enquanto o sinal estiver
ativo.

Os quatro gráficos da mesma grandeza usam a mesma escala. Na vista das quatro
rodas, as dianteiras ficam em cima e as traseiras em baixo. FL e FR identificam
as rodas dianteiras esquerda e direita. RL e RR identificam as traseiras
esquerda e direita. A escala de um pedal vai de 0 a 100 %, a da aceleração
centra-se em zero e a da velocidade começa em zero. Alguns eixos excluem picos
isolados para facilitar a leitura do resto da volta. Ao ampliar o eixo
horizontal, a escala vertical mantém-se.

Com pelo menos duas voltas comparáveis por distância, a faixa de **Δ tempo**
indica a diferença em segundos face à L1. Acima de zero está atrás e abaixo de
zero está à frente. Se a referência incluir parciais do InSim, as linhas de
pontos assinalam a sua posição. A linha amarela tracejada mostra, quando é
possível calculá-la, a diferença acumulada ao combinar os melhores setores. É
atualizada no fim de cada setor. A trajetória teórica do mapa é uma estimativa
geométrica independente.

### 5.9. Exportar imagens e dados

Aguarde até as voltas estarem carregadas e verifique a legenda. Para exportar a
volta inteira a partir de um gráfico ampliado, clique em **Repor zoom** antes de
guardar.

Em **Análise**, clique em **PNG** junto ao gráfico para guardar a imagem ou em
**CSV** para guardar os dados. Os gráficos por distância ou tempo exportam o
troço visível. Os gráficos das quatro rodas são guardados em conjunto. O
diagrama G-G inclui as duas coordenadas de cada ponto. A faixa da diferença de
tempo tem botões próprios junto à legenda.

Em **Canais de telemetria**, clique no gráfico que pretende exportar. Se houver
pouco espaço, os nomes dos botões ficam reduzidos a **PNG** e **CSV**, mantendo
os respetivos menus.

- **Exportar PNG…** guarda a imagem do gráfico ativo. A seta dá acesso a
  **Gráfico ativo…** e **Separador completo…**. A última opção inclui todos os
  gráficos do separador, mesmo no modo **Só este gráfico**, e a diferença de
  tempo se estiver visível. O cabeçalho e a legenda identificam o carro, o
  circuito, as voltas, os tempos e as cores. Os gráficos por distância ou tempo
  indicam também o eixo e o troço.
- **Exportar CSV…** guarda os dados do gráfico ativo. Um gráfico de linhas gera
  uma linha por amostra visível e por volta. Um gráfico de barras gera uma linha
  por volta com a média ou a leitura no cursor. Um gráfico de dispersão XY
  guarda cada par de valores. As unidades mantêm-se mesmo que normalize as
  curvas para as ver no ecrã.
- Com **Distância** selecionada, a seta junto a **Exportar CSV…** permite
  agrupar os dados de um gráfico de linhas ou de todos os gráficos de linhas do
  separador em intervalos de 5 m. Cada linha inclui a posição, o tempo de volta,
  a diferença face à referência e a média de cada canal. Um evento assume o
  valor 1 se tiver ocorrido em qualquer ponto do intervalo. A mudança é a última
  registada nesse troço. Uma célula vazia indica que as amostras não continham
  leituras desse canal. Se faltarem todas as amostras de um troço, os valores
  contínuos são interpolados sempre que possível, mantém-se a mudança anterior e
  os eventos ficam a 0. Se os eixos estiverem desligados entre si, a exportação
  do separador completo usa o troço do primeiro gráfico de linhas.

As linhas que começam por `#` descrevem o conteúdo do CSV. Pode abri-lo numa
folha de cálculo ou lê-lo em Python com `pandas.read_csv(caminho, comment="#")`.

Os CSV dos gráficos usam as unidades apresentadas no ecrã e valores
arredondados. Para analisar as amostras originais ou reabrir a volta no Studio,
conserve o [ficheiro de captura](#9-gravar-uma-sessão).

[Voltar ao índice](#índice)

## 6. Amortecedores

Marque uma ou duas voltas em **Capturas**. A primeira é a volta A, representada
por barras preenchidas. A segunda é a volta B, representada por um contorno
sobre as barras de A. Se marcar mais voltas, apenas as duas primeiras entram na
comparação. Confirme os nomes na legenda.

Cada histograma indica com que frequência a haste do amortecedor dessa roda
se deslocou a diferentes velocidades. À esquerda fica a extensão e à direita
a compressão. A altura de uma barra é a percentagem de amostras nesse
intervalo de velocidade entre as amostras com a haste em movimento.
Excluem-se as amostras com a haste imóvel (0 mm/s), mesmo com o carro em
andamento. Se representarem pelo menos 0,05 % das amostras de uma das
voltas, a percentagem aparece à parte para essa roda. As quatro rodas e as
duas voltas usam a mesma escala.

**Limiar de baixa velocidade** define a posição das duas linhas tracejadas. O
valor inicial é 25 mm/s e pode escolher entre 5 e 100 mm/s. A zona central
costuma refletir o rolamento e o cabeceio da carroçaria. Os movimentos rápidos,
fora das linhas, podem coincidir com irregularidades no piso ou com a passagem
pelos corretores. As barras às riscas nas extremidades indicam a percentagem de
amostras fora da escala, por predefinição acima de 200 mm/s em cada sentido. São
desenhadas à parte para preservar a escala das restantes.

Com uma volta, a tabela mostra a velocidade média em cada sentido e as
percentagens a baixa e alta velocidade. Com duas, compara as médias e a
percentagem a alta velocidade. O cabeçalho destaca a maior diferença a alta
velocidade (B − A), indicando a roda, o sentido e os pontos percentuais.
Mantenha o mesmo limiar ao comparar duas séries de voltas. Para localizar um
movimento rápido, consulte o gráfico de velocidade do amortecedor em
**Suspensão**.

**PNG** guarda os quatro histogramas. **CSV** inclui a velocidade, o limiar e a
percentagem de amostras por roda e por volta.

[Voltar ao índice](#índice)

## 7. Setores

Use este separador para localizar o troço onde pode recuperar mais tempo. Se
mais de metade das voltas marcadas tiverem o mesmo número de parciais do InSim,
o Studio usa a mediana da posição de cada parcial. O cabeçalho indica
**Parciais do InSim**. Caso contrário, a aplicação divide a distância em três
partes iguais.

- **Melhor soma de setores** é o menor tempo obtido ao somar todos os setores de
  uma única volta lançada válida. O instante de passagem em cada limite de setor
  é interpolado entre amostras. A soma pode diferir alguns milésimos do tempo
  registado em **Resumo** e **Série de voltas**.
- **Melhor teórica** soma o melhor tempo de cada setor, mesmo que os tempos
  provenham de voltas diferentes. Cada setor identifica a volta em que foi
  marcado o melhor tempo.
- **Tempo a recuperar** é a diferença entre a melhor soma de setores e a melhor
  volta teórica. Por exemplo, 90,40 s menos 90,10 s dão 0,30 s.

Clique no cabeçalho de uma coluna para ordenar a tabela. Cada célula compara o
tempo com o melhor da coluna, assinalado a verde. A última coluna mostra a
**Soma de setores** e a última linha, a melhor volta teórica. Selecione uma
volta lançada para ver em que setor perdeu mais tempo e que parte da perda total
da volta se deve a esse setor. Se perder 0,20 s num setor e 0,50 s no total,
esse setor representa 40 %.

As barras agrupam as diferenças em segundos por volta, com uma cor por setor.
Uma volta com partida parada aparece esbatida, com as barras apenas em contorno.
Só as voltas lançadas completas podem marcar os melhores tempos por setor. Uma
captura que não abranja todos os setores fica fora da tabela. Consulte os avisos
de exclusão antes de interpretar o resultado.

**PNG** guarda o gráfico. **CSV** indica a volta, se pode marcar os melhores
tempos por setor e a diferença de cada setor face ao melhor tempo.

[Voltar ao índice](#índice)

## 8. Série de voltas

Marque os ficheiros de volta da mesma sessão. A aplicação organiza as voltas por
ordem cronológica. O contador inclui as voltas carregadas. As médias e a
tendência excluem ficheiros de sessão, voltas parciais, partidas paradas e
voltas de entrada e saída das boxes. Os pormenores das exclusões e das paragens
aparecem por baixo dos indicadores.

Em **Ler volta**, escolha uma volta para ver uma linha vertical em todos os
gráficos e os respetivos valores junto a cada título. Com duas ou mais voltas
válidas do mesmo carro no mesmo circuito, verá a diferença face à melhor. A
diferença face à anterior requer duas voltas consecutivas da mesma sessão.
**Todas as voltas** repõe a vista geral.

### 8.1. Ritmo e autonomia

- **Tempo médio** indica quantas voltas entram na média. **Regularidade**
  apresenta o desvio-padrão dos tempos em segundos. Quanto menor for o valor,
  mais próximos são os tempos. A **Melhor teórica** e a respetiva diferença são
  calculadas por setores.
- **Tendência do ritmo** estima a variação em segundos por volta através de uma
  reta ajustada aos tempos. Um valor positivo indica perda de ritmo e um valor
  negativo, ganho de ritmo. Com duas voltas há apenas um intervalo. Verifique
  cada volta antes de atribuir a tendência ao desgaste.
- **Consumo por volta** indica a média em percentagem do depósito. As voltas com
  reabastecimento não entram no cálculo do consumo. **Combustível restante**
  divide o combustível no fim da última volta válida com dados pelo consumo
  médio. O valor aparece a âmbar abaixo de duas voltas e a vermelho abaixo de
  uma.

A velocidade máxima e os picos de aceleração indicam a volta em que foram
registados. O pico longitudinal considera tanto a aceleração como a travagem
em valor absoluto. Tal como na análise de uma volta, os dois picos usam o
percentil 99 para reduzir a influência de valores isolados.

### 8.2. Gráficos por volta

1. **Tempos de volta** assinala a melhor volta com uma linha tracejada. Os
   pontos sem preenchimento ficam fora da média. Uma seta na margem indica que o
   tempo está fora da escala.
2. **Combustível no fim da volta** indica a percentagem do depósito que resta.
3. **Combustível usado por volta** usa uma escala própria. Se reabastecer, não
   aparece a barra dessa volta.
4. **Temperatura dos pneus no fim da volta** usa a última leitura da temperatura
   do ar no interior de cada pneu.
5. **Carga vertical máxima (suspensão)** mostra o valor máximo de cada roda. Um
   pico pode corresponder à passagem por um corretor.
6. **Uso de atrito p95 (saturação)** mostra o nível ultrapassado por cerca de
   5 % das amostras de cada roda. A linha em 1,0 assinala o limite estimado.
7. **Índice de aderência por roda** é a aderência que restou a cada pneu, em
   média, ao longo da volta, de 0 a 100. O LFS indica a parte da zona de
   contacto que desliza; o resto é a aderência que resta, a percentagem que
   o overlay mostra em direto. Um pneu mais exigido, ou mais tempo perto do
   limite, marca um valor mais baixo.
8. **Amortecedores — velocidade RMS da haste** mostra a raiz quadrada da média
   dos quadrados da velocidade. Os movimentos rápidos têm maior peso no
   resultado.

A legenda **Rodas** mantém-se visível ao percorrer a página. Os gráficos sem
dados ficam ocultos. Use **PNG** ou **CSV** no gráfico que pretende guardar.
Para relacionar, por exemplo, um aumento de temperatura com uma perda de ritmo,
verifique também o combustível e os deslizamentos nessas mesmas voltas.

[Voltar ao índice](#índice)

## 9. Gravar uma sessão

A barra de captura continua disponível enquanto analisa voltas ou acompanha um
piloto. Mostra o estado da ligação ao InSim e, em separado, o número de amostras
recebidas.

### 9.1. Iniciar e parar

1. Antes de sair da garagem, confirme o espaço de trabalho e as definições de
   captura. Para guardar ficheiros, desmarque **Só overlay (sem gravar CSV)**.
2. Clique em **● CAPTURAR**. Pode fazê-lo nos menus, na garagem ou em pista. O
   botão fica temporariamente indisponível durante o arranque da captura. O
   texto por baixo do indicador diz o que falta para começar a gravar.
3. Conduza na vista do piloto ou numa vista personalizada. Se necessário,
   prima V no LFS para mudar de câmara. Verifique se o número de amostras
   aumenta. O contador **Voltas gravadas** indica quantas voltas completas
   foram gravadas à passagem pela meta. O percurso até à primeira passagem e
   a volta interrompida por **■ PARAR** não são voltas: o contador
   acrescenta «(+ volta de saída)» por elas.
4. Clique em **■ PARAR** e aguarde que o Studio termine de gravar os ficheiros.
   Verifique se as novas gravações aparecem em **Capturas**. Se surgir uma
   mensagem de erro, leia-a antes de recomeçar.

O botão passa a **■ PARAR** assim que o processo arranca. A gravação das
amostras começa quando ultrapassa os 3 m/s (10,8 km/h). Uma câmara exterior pode
interromper o OutSim mesmo que o OutGauge continue ativo. O Studio precisa dos
dois para obter amostras completas. O modo só de overlay oculta os contadores de
gravação e não guarda nada no espaço de trabalho.

### 9.2. Indicador de ligação

O Studio procura o LFS a cada dois segundos, mesmo com a gravação parada.
Consulta o estado através de uma ligação InSim chamada `RaceEngineer UI`. Ao
iniciar a captura, o gravador estabelece uma ligação própria.

| Cor | Significado |
| --- | --- |
| Cinzento | O Studio está à procura do LFS ou ainda não detetou o jogo neste computador. |
| Âmbar | O Studio aguarda uma resposta do InSim, tenta restabelecer a ligação ou não recebeu uma resposta válida. Leia a mensagem junto ao indicador e verifique a porta. Se o LFS estiver noutro computador, o Studio não consegue saber se o jogo está aberto. |
| Verde | A ligação ao InSim está ativa. O texto pode indicar a versão do LFS, o circuito, o carro e a câmara. Com **Só overlay (sem gravar CSV)**, o indicador mantém-se verde durante a captura. |
| Vermelho | O gravador está ligado no modo de gravação CSV. Verifique se o número de amostras aumenta para confirmar que o carro está a enviar dados. |

O verde confirma apenas a ligação ao InSim. Os dados das rodas e do painel de
instrumentos chegam separadamente pelo OutSim e pelo OutGauge. Se faltar algum
destes grupos, consulte [Ligação ao LFS](#2-ligação-ao-lfs).

### 9.3. Definições de captura

Clique em **Definições…** na barra ou abra **Configurar LFS… → Definições de
captura…**. O Studio guarda os valores para a próxima captura.

| Campo | O que indicar |
| --- | --- |
| **Nome base do ficheiro** | Início do nome dos ficheiros. Por predefinição, `stint`. |
| **Anfitrião do InSim** | `127.0.0.1` se o LFS estiver neste computador. |
| **Porta do InSim** | 29999, a menos que tenha indicado outro número no comando `/insim`. |
| **Porta do OutSim**, **Porta do OutGauge** | 30000 e 30001, respetivamente, se não as tiver alterado no LFS. |
| **Só overlay (sem gravar CSV)** | Selecione esta opção para usar o overlay sem gravar ficheiros CSV. |

A opção **Partilhar com outros programas** reencaminha os pacotes recebidos
enquanto a captura está ativa. Use uma porta de entrada diferente para cada
fluxo e envie cópias para as outras aplicações. O reencaminhamento também
funciona no modo só de overlay.

| Campo | Função |
| --- | --- |
| **Crew Chief** | Abre o Crew Chief com o LFS selecionado ao iniciar uma captura e envia-lhe uma cópia do OutSim. |
| **SimHub** | Envia uma cópia do OutSim para a porta 63393 e do OutGauge para a porta 63392, usadas pelo SimHub. |
| **Enviar também o OutSim para**, **Enviar também o OutGauge para** | Indique uma porta (`4445`) ou o endereço e a porta de outro computador (`192.168.1.20:30000`). Separe vários destinos por vírgulas. |

O Crew Chief é um programa à parte, com o seu próprio instalador. Assinale a
respetiva caixa e inicie uma captura: o Studio abre-o com o LFS selecionado. Se
o Studio não o encontrar neste PC, **Obter o Crew Chief** descarrega o
instalador de [thecrewchief.org](https://thecrewchief.org/) e **Escolher
CrewChiefV4.exe** permite indicar uma cópia que já tenha. Com o LFS neste PC,
não há nada a alterar no `cfg.txt`, porque a captura e o Crew Chief partilham a
porta 30000. Se o Crew Chief já estiver aberto, o Studio deixa-o como está.

Se outro programa precisar de uma porta da captura, ou se o LFS estiver noutro
PC, o Studio propõe uma porta livre a partir de 30002 para o OutSim ou de 30003
para o OutGauge. Guarde as definições. Com o LFS fechado, repita os passos da
secção 2.1 com os novos valores. Por exemplo, a linha do OutSim pode passar a
`OutSim Port 30002`.

Ao usar este método, mantenha desativada a configuração automática do LFS no
SimHub. Confirme os destinos antes de conduzir. O reencaminhamento partilha a
sua telemetria em direto.

#### Escolher o que lhe diz o Crew Chief

Com a caixa assinalada e o programa instalado, **Crew Chief** aparece ao lado de
**Observador**. Aí escolhe se começa logo a falar, o que lhe diz, com que
frequência e em que unidades. O volume, as vozes, os botões e o reconhecimento
de voz estão na janela do programa: **Abrir o Crew Chief** inicia-o e **Mostrar
a janela** trá-la para a frente.

O Crew Chief lê as definições quando abre. Se estiver fechado, **Guardar**
deixa-as prontas para a próxima vez. Se estiver aberto, o botão passa a
**Guardar e reiniciar o Crew Chief**, porque o Studio tem de o fechar e voltar a
abrir. Evite fazê-lo a meio de uma corrida: se reiniciar nessa altura, o Crew
Chief perde a conta das voltas. Durante uma captura, o separador lembra-o disso
por cima do botão.

O Studio altera apenas o que escolher, no perfil que o Crew Chief está a usar.
Há uma exceção. O Crew Chief tem uma lista dos jogos que oferece e uma
instalação nova não inclui o LFS, por isso o Studio acrescenta-o antes de abrir
o programa.

### 9.4. Registo da captura

**Ver → Registo da captura** abre as mensagens do processo de gravação. Se o
contador de amostras ficar a zero, procure nas últimas mensagens um conflito de
portas, um endereço inacessível ou um erro de escrita. A aplicação também guarda
[registos de diagnóstico](#16-ficheiros-e-cópias-de-segurança).

### 9.5. Ficheiros e recuperação

O Studio guarda um ficheiro CSV por volta no espaço de trabalho, na
[pasta do seu circuito, do seu carro e da sua série de voltas](#44-arrumar-as-voltas-em-pastas).
O ficheiro aparece quando a volta termina. Se a gravação for interrompida, a
volta em curso é conservada como volta parcial. Se o Studio também se fechou,
essa volta aparece na gravação seguinte. As gravações de versões anteriores
incluem também um ficheiro da sessão com toda a série.

- Os ficheiros individuais indicam o carro, o circuito e o número da volta
  no nome. A volta 00 vai do início da captura à primeira passagem pela
  meta. Pode corresponder à saída das boxes ou à partida da grelha. A volta
  em curso ao clicar em **■ PARAR** também fica guardada. Em **Capturas**,
  estas voltas recebem a indicação **(parcial)** ou **(início)**, conforme o
  caso. Um nome tem esta forma: `stint_20260705-105953_XFG_BL1_lap01.csv`,
  com o início da série de voltas, o carro, o circuito e a volta.

O Studio grava à medida que conduz e usa o tempo de volta do LFS quando
disponível. Se a barra de captura indicar um erro de escrita, pare a
captura, verifique o espaço livre e as permissões da pasta e inicie uma nova
gravação. Um ficheiro `.csv.part` pode conter apenas parte da volta.
Exclua-o das comparações. Após uma interrupção, verifique a última volta
antes de a comparar. Se reiniciar o LFS durante a captura, o Studio tenta
restabelecer a ligação. Volte a ativar o InSim no LFS e confirme que o
contador de amostras volta a aumentar.

[Voltar ao índice](#índice)

## 10. O separador Overlay

Em **Overlay**, escolha as janelas a apresentar sobre o LFS. Pode testar os
controlos e ajustar o aspeto antes de entrar em pista.

Se estiver a assistir à sessão, selecione **Realização** para
[mudar a câmara do LFS](#109-realização). Este painel independente funciona no
ambiente de trabalho sem iniciar a captura. Os passos seguintes aplicam-se às
26 camadas de condução.

1. Em **Camadas**, clique no nome de uma camada para ler a descrição e testar as
   definições na **Pré-visualização com dados de exemplo**. Clicar no nome
   mantém a janela sobre o jogo no estado em que se encontra.
2. Marque a caixa para mostrar a camada. **Marcar tudo** ativa as 26 camadas
   de condução. **Desmarcar tudo** oculta as janelas e desmarca
   **Realização**. **Recuperar seleção** repõe a seleção anterior, mesmo
   depois de reiniciar o Studio.
3. Clique em **● CAPTURAR** na barra superior para receber dados em direto. Para
   conduzir sem guardar voltas, selecione primeiro
   **Só overlay (sem gravar CSV)** em **Definições de captura…**.

Para começar com poucas janelas, experimente as **Luzes do delta** e a
**Aderência** nos treinos. Em corrida, pode acrescentar **Radar**,
**Bandeiras** e **Autonomia em voltas**. O Studio guarda as camadas
selecionadas, a posição, o tamanho e a opacidade de cada uma.

### 10.1. As 26 camadas

**Tempos**

| Camada | Como interpretar |
| --- | --- |
| **Luzes do delta** | Compara o tempo neste ponto da pista com o da sua melhor volta da captura. A partir do centro, acendem-se luzes verdes para a esquerda se estiver a ganhar tempo (`−0.024 s`, 24 milésimos) e vermelhas para a direita se estiver a perder (`+0.054 s`, 54 milésimos). |
| **Mostrador do delta** | A mesma leitura num meio mostrador com ponteiro. O ponteiro fica na vertical quando não há diferença. Inclina-se para a esquerda, para o verde, se ganhar tempo e para a direita, para o vermelho, se perder. |
| **Luzes da diferença de velocidade** | Compara a velocidade no mesmo ponto. Aqui, uma velocidade superior é um ganho, a verde para a direita. A uma velocidade inferior, acendem-se luzes vermelhas para a esquerda. A escala é de ±20 km/h. |
| **Mostrador da diferença de velocidade** | A mesma comparação de velocidade num meio mostrador com ponteiro. |
| **Informação da sessão** | Tipo de sessão, posição, volta do piloto, tempos da volta atual, anterior e melhor, delta, diferenças e classificação. Numa corrida com número de voltas definido, `9/20` indica a nona volta de vinte. Na vista compacta, o único aviso é a sua [penalização em vigor](#122-acompanhar-a-sessão), a laranja entre as duas diferenças. A classificação alargada mostra as penalizações em vigor de cada piloto e assinala os abandonos com uma cruz cinzenta. |
| **Diferença à frente**, **Diferença atrás** | Posição do adversário, distância e diferença em segundos. A ordem da classificação tem prioridade. Se faltar uma posição vizinha, podem usar a proximidade em pista. |
| **Ritmo** | As suas últimas dez voltas completas numa linha. Uma volta fica tanto mais alta quanto mais rápida foi, e um ponto branco assinala a melhor. Em corrida, o carro que está uma posição à frente e o que está uma posição atrás têm a sua própria linha, nas cores do mapa. **Tendência** indica quanto muda o seu tempo em cada volta: a verde e negativo enquanto melhora. |

As quatro camadas de delta precisam de uma volta completa entre duas passagens
pela meta na mesma captura. A volta de partida da grelha não serve de
referência. Um traço indica que ainda não é possível comparar. `+0.000`
significa igualdade ao milésimo de segundo. A volta fixada para análise dos
ficheiros é uma referência independente. Para lá da escala, acendem-se todas
as luzes desse lado, o ponteiro espera na extremidade e o valor continua a
mudar. Pode sair de uma curva com mais velocidade e continuar atrasado na
volta se tiver perdido mais tempo na travagem.

**Ritmo** desenha apenas voltas completas. Um **P** em baixo assinala uma
passagem pelas boxes, depois da qual começa outra linha. A tendência usa as
últimas cinco voltas desde a sua última paragem, sem as que são mais de 3 %
mais lentas do que a melhor delas, e precisa de pelo menos quatro. Nos treinos
e na qualificação, a camada mostra apenas as suas voltas.

Na classificação, procure a sua linha a azul-claro. Em corrida, compare a volta
em curso, o tempo da última volta, a diferença para o líder, o intervalo para o
adversário da frente e as paragens. Nos treinos e na qualificação compara-se a
melhor volta. As [cores das posições e dos tempos](#122-acompanhar-a-sessão)
coincidem com as do Observador. Os segundos nas camadas de diferenças e na
classificação em corrida indicam há quanto tempo o carro da frente passou pelo
ponto onde está agora o de trás. Assim, uma diferença constante lê-se da mesma
forma numa reta e numa curva lenta. Se o carro da frente parar, os segundos
diminuem à medida que o outro se aproxima. Após uma partida parada, ao ligar e
depois de um salto numa repetição, aparecem quando o carro de trás chega ao ponto
onde estava o da frente nesse momento. Até lá, as camadas de diferenças mostram
apenas a distância.

**Carro**

| Camada | Como interpretar |
| --- | --- |
| **Mudança** | Mudanças para a frente a branco, ponto morto (`N`) a azul-claro e marcha-atrás (`R`) a amarelo. |
| **Luzes de mudança** | Quinze luzes em fila, como no volante de um monolugar, e o valor por baixo. Acendem-se uma a uma a partir dos 60 % do limite configurado: cinco verdes, cinco vermelhas e cinco azuis, estas a partir dos 84 %. Aos 95 %, outras duas, laranja, começam a piscar no fim da fila: é altura de subir de mudança. No limite, as quinze ficam azuis. O LFS não indica o limite de rotações de um carro, mas acende a luz de mudança do próprio carro. Se a acender sem que nenhuma luz da fila esteja acesa, o limite é demasiado alto para esse carro e a fila mostra **Baixe o limite de RPM no Studio** até o alterar. |
| **Conta-rotações** | Mostrador com ponteiro, numerado em milhares de rpm, com o valor exato por baixo. O amarelo e o vermelho começam aos 84 % e aos 95 % do limite configurado, onde se acendem as azuis e as laranja de **Luzes de mudança**. |
| **Velocidade** | Velocidade em km/h. Com o carro parado, `0` é uma leitura válida. |
| **Velocímetro** | Mostrador com ponteiro em km/h, com o valor exato por baixo. Para lá do fim da escala, o ponteiro fica aí parado e o número continua a subir. |
| **Pedais e direção** | A embraiagem, o travão e o acelerador, pela ordem que têm no carro, enchem-se à medida que os pisa. O volante roda quatro vezes mais do que as rodas dianteiras, para que veja as pequenas correções. O valor é o ângulo real das rodas, com uma seta para o lado para onde viram. A direção requer os dados alargados do OutSim (`OutSim Opts 1ff`). Sem eles, aparece um traço e o volante fica esbatido. |
| **Combustível %** | Nível de combustível junto a uma bomba, sobre uma faixa com marcas a cada quarto do depósito. Amarelo abaixo de 15 % e vermelho abaixo de 5 %. |
| **Autonomia em voltas** | Junto à bomba, a autonomia com base no consumo recente. Quando há uma estimativa para o fim da corrida, a margem à chegada aparece por baixo, junto a uma bandeira de xadrez, e a sua cor é o aviso. A margem fica oculta na via das boxes. |
| **Aderência** | Os quatro pneus vistos de cima, cada um no seu lugar à volta do carro. Um pneu esvazia-se à medida que perde aderência e acende-se por inteiro com um símbolo quando bloqueia, patina ou desliza. A secção 10.5 explica as cores e os símbolos. |
| **Tendência de aderência** | Como evolui essa aderência de uma volta para a outra, em linhas. Cada uma das suas últimas dez voltas completas tem o nível médio de cada pneu nessa volta: uma volta fica mais acima quanto mais aderência restou aos pneus. A linha grossa amarela, com um ponto em cada volta, é a média dos quatro pneus. As linhas finas são os pneus, cada um com a cor que a sua roda tem em **Análise**, e junto ao desenho está o último valor de cada um, em percentagem. **Tendência** é quanto a média muda em cada volta: vermelha e negativa enquanto resta menos aderência. |
| **Medidor G** | O ponto vai para onde os pneus empurram o carro: para cima ao acelerar, para baixo ao travar e para o lado para onde vira. Entre dois anéis há meio g, ou um g inteiro se a escala passar de 3 g. O ponto é verde abaixo de 0,5 g, amarelo a partir de 0,5 g e laranja a partir de 1 g. Mesmo quando chega ao limite da escala, o valor numérico continua a indicar a aceleração total. |

**Corrida**

| Camada | Como interpretar |
| --- | --- |
| **Bandeiras** | Duas luzes avisadoras que ficam no seu lugar enquanto a caixa estiver assinalada. A azul, à esquerda, acende com a bandeira azul do piloto observado. A amarela, à direita, acende quando o LFS assinala um carro lento ou parado. Podem estar acesas em simultâneo. |
| **Limitador das boxes** | Fica visível enquanto a caixa estiver assinalada. Uma luz avisadora laranja acende com o limitador ligado e pisca até a velocidade descer ao limite. Em pista, com o limitador desligado, mostra apenas **LIMITADOR DESLIGADO** e o limite de velocidade definido para as boxes. Na via das boxes ou com o limitador ligado, mostra também a sua velocidade e a diferença em relação ao limite e avisa em caso de excesso de velocidade. |
| **Radar** | Vista de 360° dos carros próximos num instrumento redondo. A sua seta verde fica ao centro e aponta para cima. Os outros carros são setas nas cores do [mapa](#108-mapa-em-direto-e-cores), viradas para onde cada um aponta. A luz de um lado acende-se quando um carro entra por esse lado no anel vermelho. |
| **Tráfego em pista** | A sua seta verde fica ao centro de um troço de pista. Por cima aparecem até três carros à frente e por baixo até três atrás, nas cores do mapa. Os mais próximos ficam junto a si. À esquerda vê a distância em metros ao longo da pista e, em corrida, à direita vê a posição. |
| **Círculo de corrida** | A volta inteira como um círculo num instrumento redondo, com a meta em cima. Cada carro é uma seta com as cores do mapa, na parte da volta que já percorreu, e todos rodam no sentido dos ponteiros do relógio. A sua seta é a maior. Um carro na via das boxes é mais pequeno e fica por dentro da pista. As marcas que atravessam a pista são os fins dos setores, e as da borda dividem a volta em doze. |
| **Mapa do circuito** | Mostra os carros num traçado reconhecido com base nas posições recebidas do InSim. Cada seta aponta na direção da frente do carro. Se faltar a orientação, o marcador não indica a direção. |
| **Trajetória teórica** | A pista roda sob o seu carro, com a trajetória teórica desenhada. Quando a trajetória não passa por baixo do carro, acende-se uma luz do lado em que ela está. Os valores são a parte desta volta e da anterior que percorreu sobre ela. Consulte [a trajetória sob o seu carro](#a-trajetória-sob-o-seu-carro). |

**Tendência de aderência** desenha as mesmas voltas completas que **Ritmo**, e
um **P** em baixo assinala uma passagem pelas boxes, depois da qual começa
outra linha. O nível desce quando os pneus dão menos com a mesma condução, e
também quando lhes pede mais: leia-a ao lado de **Ritmo**. Voltas mais lentas
com menos aderência de reserva apontam para os pneus. Voltas mais rápidas com
menos aderência de reserva significam que está a puxar mais. A tendência usa
as últimas cinco voltas desde a sua última paragem e precisa de pelo menos
quatro.

Quando a diferença é apresentada, o número fica verde se circular pelo
menos 1 km/h abaixo do limite, vermelho se o ultrapassar em mais de 1 km/h
e amarelo nos restantes casos. Respeite o limite em vigor mesmo que o
número ainda esteja amarelo. Se perder o sinal, as luzes de **Bandeiras**
apagam-se e todos os painéis ficam esbatidos, inclusive em RV.

### 10.2. Posicionar as janelas

- A classificação, as diferenças, o ritmo e a tendência de aderência
  aparecem à esquerda, os instrumentos do carro em baixo, com o círculo de
  corrida por cima deles ao centro, e os avisos, o tráfego e o radar à direita. O
  mapa abre à direita em ecrãs largos e à esquerda nos mais estreitos. Se
  outra camada já ocupar esse espaço quando ativar o mapa pela primeira vez, o
  Studio tenta colocá-lo do lado oposto. Mantém as posições e os tamanhos já
  guardados.
- Arraste a janela para a deslocar ou arraste o canto inferior direito para a
  redimensionar. O conteúdo adapta-se ao espaço disponível.
- Pode posicionar qualquer camada antes de iniciar a captura, incluindo
  **Bandeiras**. Desbloqueie o overlay e arraste a janela. Enquanto não
  chegarem dados, a janela fica esbatida e mostra **SEM DADOS**.
- Na parte inferior de **Overlay**, assinale
  **Bloquear camadas (cliques passam para o jogo)** para encaminhar os cliques
  para o LFS. Desmarque a caixa para deslocar ou redimensionar as janelas. O LFS
  mantém o controlo do teclado.

Se os dados deixarem de chegar durante cerca de 1,5 s, as janelas ficam
esbatidas e mostram **SEM DADOS**. Verifique se a captura continua ativa e se
o LFS está a enviar telemetria.

As janelas usam letras desenhadas para esta aplicação ao estilo das que o LFS
mostra durante a condução. Os seus três tempos por volta em
**Informação da sessão**, os segundos das camadas de diferenças, a autonomia
em voltas e os valores do velocímetro e do conta-rotações usam os algarismos
de um cronómetro. Os caracteres que faltam nestes tipos de letra, como os
chineses, usam um tipo de letra do sistema.

### 10.3. Ajustar uma camada

Clique no nome da camada. Em **Opacidade do fundo**, mova o controlo deslizante
ou introduza um valor entre 0 % e 100 %. Os algarismos mantêm-se opacos e
ganham um contorno escuro quando o fundo é pouco opaco. **Tamanho original**
repõe o tamanho inicial mesmo com a camada oculta.

| Camada | Definição | Valor inicial e intervalo de ajuste |
| --- | --- | --- |
| **Luzes do delta**, **Mostrador do delta** | **Escala máxima (±)** | 2000 ms para cada lado. Pode escolher entre 200 e 10 000 ms. É a mesma para as duas camadas. |
| **Luzes de mudança**, **Conta-rotações** | **Limite de RPM** | 8000 rpm. Pode escolher entre 2000 e 20 000 rpm. É o mesmo para as duas camadas. Define onde as luzes se acendem e piscam, onde acaba a escala do mostrador e onde começam o seu amarelo e o seu vermelho. |
| **Velocímetro** | **Escala máxima** | 300 km/h. Pode escolher entre 100 e 500 km/h. É o último valor do mostrador. |
| **Medidor G** | **Escala máxima** | 2 g no limite exterior. Pode escolher entre 0,5 e 4 g. |
| **Limitador das boxes** | **Limite de velocidade** | 80 km/h. Pode escolher entre 20 e 200 km/h. Ajuste o valor ao limite da sessão. Esta definição só altera a indicação. |
| **Radar** | **Escala** | 30 m. Pode escolher entre 5 e 200 m. |
| **Radar** | **Vermelho**, **Amarelo**, **Branco** | Anéis a 2, 5 e 12 m. Os intervalos de ajuste são de 0,5 a 50 m, de 1 a 80 m e de 2 a 200 m, respetivamente. Mantenha as distâncias por ordem crescente. |
| **Informação da sessão** | **Vista compacta** | Oculta a classificação e mantém os dados do piloto e o nome do líder. Também pode alternar entre vistas com um duplo clique na janela desbloqueada. |
| **Mapa do circuito** | **Trajetória teórica** | Desligada. Assinale-a para desenhar no mapa a trajetória teórica do circuito. |

Os mostradores, o radar e a luz do limitador da vista **Piloto** do
Observador seguem estas mesmas definições.

### 10.4. LFS em ecrã inteiro

Clique em **Ecrã e RV** por baixo da lista de camadas. Em
**Compatibilidade de imagem**, a opção **Janela sem margens** mantém as janelas
do overlay por cima das restantes. Está ativa por predefinição.

Em modo de ecrã inteiro exclusivo, o Windows impede que estas janelas
apareçam sobre o jogo. Use o LFS em modo de janela ou, com o LFS fechado,
defina `Full screen window 1` no ficheiro `cfg.txt` do jogo. Esta limitação
do ambiente de trabalho não afeta o visor de RV. **Configurar LFS…** faz
isso por si com **Modo de ecrã** em **Em janela**.

### 10.5. Interpretar a aderência por roda

Os quatro pneus são vistos de cima, cada um no seu lugar à volta do carro. Os
dois de cima são os dianteiros (`FL` e `FR`) e os dois de baixo os traseiros (`RL`
e `RR`). A esquerda e a direita coincidem com os lados do carro. Um pneu está tão
cheio como a parte da sua superfície de contacto que ainda adere à pista, a partir
da fração que desliza no LFS. O nível é suavizado para facilitar a leitura. Um
pneu vazio pode continuar a gerar muita força.

A cor depende do nível. É verde de 31 a 100 %, amarela de 16 a 30 %, laranja de
1 a 15 % e vermelha a 0 %. Um pneu cinzento e vazio está sem carga ou não tem
leitura. Quando um pneu bloqueia, patina ou desliza, acende-se por inteiro na cor
do seu símbolo.

| Símbolo e cor | Interpretação |
| --- | --- |
| Cadeado sobre vermelho-escuro | Bloqueio. A roda gira demasiado devagar para a velocidade do carro. |
| Seta circular sobre branco | Patinagem. A roda gira demasiado depressa. |
| Seta dupla sobre azul-claro | Deslizamento lateral. A roda desloca-se lateralmente em relação à direção para que aponta. |

Se um pneu fizer várias coisas ao mesmo tempo, os símbolos dividem-no entre si.
Ficam acesos pelo menos meio segundo para que consiga ver ocorrências breves, e o
contorno mantém a cor do nível. O amarelo, por si só, pode indicar que está a
aproveitar bem a aderência numa curva. Se aparecer **sem dados das rodas**,
verifique a configuração do OutSim na secção 2.

### 10.6. Estimar o combustível até à meta

A autonomia obtém-se dividindo o combustível disponível pelo consumo médio das
últimas voltas completas, até um máximo de três. É necessária pelo menos uma
volta entre duas passagens pela meta com leituras válidas. Excluem-se as voltas
com reabastecimento, variações bruscas do nível ou falhas de dados. Enquanto só
aparece a autonomia, o amarelo avisa que resta combustível para menos de duas
voltas e o vermelho para menos de uma.

Numa corrida com um número fixo de voltas, o valor junto à bandeira de xadrez
estima quanto combustível sobraria ou faltaria se mantivesse esse consumo. O
cálculo é feito à passagem pela meta com o combustível disponível nesse momento.
Por isso, a margem pode manter-se estável enquanto a autonomia diminui. Uma
margem de `+0.9` equivale a quase uma volta de sobra. Uma margem entre zero e
menos de meia volta aparece a amarelo e um défice como `−0.4` a vermelho. A
margem fica oculta se já tiver sido dobrado, tiver terminado a corrida ou
faltarem dados fiáveis.

### 10.7. Distinguir adversários e tráfego

Use o **Radar** para verificar se tem espaço ao lado. O instrumento tem uma
luz vermelha de cada lado. Acende-se quando um carro entra por esse lado no
anel vermelho, medido até à carroçaria. Com um carro dentro do anel mesmo à
frente ou atrás, acendem-se as duas. Os anéis amarelo e branco servem apenas
de guia de distância.

O valor no vidro é a distância até à margem. Quando um carro se aproxima, o
radar amplia a vista em duas etapas. Com as definições iniciais, o alcance
passa de 30 para 15 e depois para 10 m. Quando um adversário acompanhado pelas
camadas de diferenças está para lá da margem, uma pequena seta por cima ou por
baixo do vidro indica a que distância vai à frente ou atrás.

Use **Tráfego em pista** para encontrar espaço livre. A lista ordena os carros
pela distância ao longo do circuito, mesmo na passagem pela meta. O troço de
pista não está à escala: o carro seguinte fica sempre uma linha mais adiante.
Inclui os dobrados e exclui os carros nas boxes. Por exemplo, pode ter um
dobrado a 12 m e o adversário com quem disputa a posição a vários segundos. As
duas leituras são compatíveis. É necessário um traçado reconhecido e dados de
posição do InSim. **Dados parciais** indica que as posições estão incompletas
ou são aproximadas. Ao entrar nas boxes, a lista dá lugar à indicação
**NAS BOXES**.

Use **Círculo de corrida** para avaliar uma paragem nas boxes. Mostra a volta
inteira de relance: a meta fica em cima e os carros rodam no sentido dos
ponteiros do relógio, pelo que o carro que tem à frente na pista é a seta
seguinte nesse sentido. A camada não calcula nada. Se uma paragem lhe custar
um quarto de volta, olhe um quarto de círculo para trás da sua seta: os carros
que lá estão são aqueles entre os quais voltaria à pista. Um carro na via das
boxes é desenhado por dentro da pista, à altura do ponto onde está. O círculo
mostra a distância ao longo da volta, não o tempo, pelo que os carros se
juntam nas zonas lentas. É necessário um traçado reconhecido que se feche
sobre si mesmo e dados de posição do InSim. Se faltar alguma coisa, o vidro
indica o quê.

### 10.8. Mapa em direto e cores

Em **Overlay**, procure **Corrida** e clique em **Mapa do circuito** para ver a
legenda e experimentar a camada com dados de exemplo. Assinale a caixa para a
mostrar sobre o LFS. Por predefinição, a camada está desativada. Pode usá-la nos
treinos, na qualificação e na corrida, independentemente da página do
Observador. Para ver as trajetórias das voltas guardadas, abra o
[mapa de análise](#131-mapa-do-circuito).

O LFS envia estas posições cerca de dez vezes por segundo. O overlay leva cada
seta para a frente desde a última posição, à velocidade do carro e com a sua
rotação, para que se mova com suavidade. O Observador move as setas entre as
posições que já recebeu.

A camada mostra todo o circuito até a aproximar:

1. Clique na lupa no canto inferior esquerdo da camada, sobre o LFS.
2. Rode a roda do rato ou use − e +. O mapa ampliado segue o carro observado
   com o norte para cima, e o título indica quantos metros abrange.
3. O botão da moldura ou um duplo clique repõe o circuito completo.
4. Volte a clicar na lupa quando terminar. Até lá, os botões ficam à vista;
   depois, nem a roda nem um clique acidental alteram nada.

O Studio memoriza o zoom. Com as camadas bloqueadas, a camada não responde
ao rato.

Para ver a trajetória teórica sobre a pista, selecione **Mapa do circuito** na
lista de camadas e assinale **Trajetória teórica**. É a mesma linha do mapa da
análise: a mais suave que mantém o carro inteiro dentro da pista. Não tem em
conta o seu carro nem o piloto. Com o mapa aproximado vê-se por onde passa na
pista.

Todos os mapas usam linhas transversais sem legendas. A linha da meta é branca e
uma seta junto a ela indica o sentido da prova. As linhas dos parciais aparecem
todas a cinzento-claro. Nos dois mapas em direto, os parciais só aparecem se a
cronometragem for a padrão e os nós forem válidos e compatíveis com o traçado
incluído. A marca fica no nó do circuito, que pode estar a alguns metros da
linha exata. O LFS fornece os tempos de cada setor.

No overlay, a pista mantém-se fixa e cada seta roda com o carro. Um quadrado
indica que falta a orientação. Cada carro é a mesma seta em todas as camadas e
no Observador, e só muda a cor. O carro observado é sempre verde-vivo. A letra
**P** identifica os carros nas boxes. Fazer o melhor tempo não altera a cor da
seta. Ative a camada **Bandeiras** para ver os avisos de bandeira azul e
amarela.

Para os restantes carros em corrida, «à frente» e «atrás» referem-se à posição
na classificação. O código de cores é o mesmo para todos os pilotos, incluindo
os da IA. A paleta mantém-se mesmo que personalize as cores no jogo.

| Outro carro | À sua frente | Atrás de si |
| --- | --- | --- |
| Menos de uma volta de diferença | Verde-escuro | Vermelho |
| Uma volta completa ou mais de diferença | Amarelo-claro | Rosa |

A diferença em voltas mede-se ao longo da pista, não pelos contadores de
voltas. Se dois carros completarem a mesma volta com um segundo de
diferença, mantêm as cores habituais mesmo que os contadores de voltas sejam
diferentes durante esse segundo. Nos treinos e na qualificação, ou quando
não há dados sobre a ordem da corrida, os restantes carros aparecem num tom
neutro.

As cores fortes são os rivais diretos e as claras estão a uma volta completa.
Também diferem na luminosidade, para que as distinga quem confunde o vermelho
e o verde.

Em corrida, os três primeiros lugares são dourado, prateado e bronze, seja
qual for a diferença de voltas. O seu carro é a exceção: continua verde mesmo
no pódio.

O overlay mantém o fundo liso mesmo que ative a imagem aérea na Análise ou no
Observador. A camada requer um traçado reconhecido e posições do InSim. Se
faltarem os dados do traçado, o [Observador](#122-acompanhar-a-sessão) ainda
pode mostrar a posição relativa dos carros sobre um fundo sem circuito.

#### A trajetória sob o seu carro

Com **Trajetória teórica** pode seguir a trajetória sem se procurar no mapa. O
seu carro fica parado enquanto a pista vem ao seu encontro e roda, com a linha
do mapa da análise desenhada. A camada precisa de um circuito reconhecido e
das posições do InSim.

- Quando a trajetória não passa por baixo do carro, acende-se uma luz do lado
  em que ela está. Vá em direção à luz para voltar a ela.
- O valor grande é a parte desta volta que percorreu sobre a trajetória. O
  pequeno, por baixo, é o da volta anterior. O LFS não indica a largura de
  cada carro, por isso a conta usa 1,8 m para todos.
- A faixa em xadrez é a meta. Os traços cinzento-claros assinalam o fim de
  cada setor, como nos mapas.
- A via das boxes aparece ao lado da pista, num cinzento mais escuro, nos 83
  traçados com percurso das boxes conhecido. Enquanto lá estiver, a luz fica
  apagada e a distância não conta.
- Clique na lupa para ver mais ou menos pista à frente. A roda do rato e os
  botões − e + funcionam então como no mapa, e o Studio guarda a distância.

### 10.9. Realização

No computador onde está o Studio, entre como espectador numa sessão em direto ou
abra uma repetição multijogador (`.mpr`) no LFS.
[Ative o InSim local](#22-insim-dentro-do-lfs) (`127.0.0.1`), pare a captura se
estiver em curso e assinale **Realização** em **Overlay**. O Studio liga-se
diretamente ao LFS sem ler ficheiros do jogo nem abrir o navegador. Arraste o
painel pelo cabeçalho. O painel continua a aceitar cliques mesmo que bloqueie as
camadas de condução.

Se o controlo estiver indisponível, confirme que entrou como espectador ou está
a ver uma repetição multijogador. Saia da vista livre (Shift+U), feche as caixas
de diálogo do jogo, retome a sessão e aguarde que o InSim confirme os pilotos.

Na [página do Observador](#121-abrir-a-página), as fichas e a opção
**Seguir no mapa** são independentes da **Realização**. Pode escolher o mesmo
piloto ou pilotos diferentes. Para partilhar o controlo da câmara do LFS, use a
[ligação de controlo da rede local](#partilhar-o-controlo-da-câmara) ou conceda
[permissão ao convidado pela Internet](#partilhar-pela-internet) no Studio.

#### Vistas e planos

- Por predefinição, o painel flutuante começa em **TV**. Pode alternar entre
  **TV**, **Cockpit**, **Perseguição** e **Aérea** sem mudar de piloto. O Studio
  mantém a vista escolhida quando passa para outro piloto.
- Por baixo das vistas do LFS, **Planos** tem três próprios do Studio que
  viajam com o carro. **Frontal** olha para ele pela frente, com quem o
  segue dentro do enquadramento. **Lateral** vai ao seu lado. **Rasante**
  segue-o rente ao chão. Usam a vista livre do LFS, que o Studio volta a
  colocar a cada posição do carro, dez vezes por segundo: nada é desenhado
  sobre a imagem. Uma vista do LFS termina o plano. ESC dentro do jogo não:
  o LFS ignora essa tecla enquanto a sua câmara é movida. O modo **Auto**
  mantém o plano ao passar para outro piloto. O LFS fica com o campo de
  visão do último plano para a sua própria vista livre (SHIFT+U).
- O quarto da fila, **Pista**, não viaja: são câmaras colocadas junto ao
  asfalto, a cerca de seis metros de altura. Cada uma roda com o carro e
  fecha a objetiva à medida que ele se afasta, e a seguinte assume ao longo
  da volta. O Studio calcula onde ficam a partir do traçado do circuito,
  mais ou menos uma a cada 275 m e pelo exterior das curvas, pelo que não
  existem numa configuração aberta. Não pode saber o que há junto à pista:
  de vez em quando uma rede, um muro ou uma árvore fica à frente de uma
  câmara. Enquanto uma delas está no ar, **Retirar esta câmara** prescinde
  dela nesse circuito a partir daí, e as vizinhas cobrem o seu troço;
  **Recuperar todas** devolve as que tiver retirado. O Studio lembra-se
  disso para cada circuito.

#### Painel do LFS

- **Painel do LFS** altera a imagem que todos veem. **Pneus (F9)** mantém aberto
  o painel F9 e **Danos (F10)** mantém aberto o F10. **Alternar** mostra os
  pneus durante 12 segundos e os danos durante 6. **Desligado** fecha os dois
  painéis. Pode mudar de painel sem sair de **Auto** nem mudar de piloto. A
  apresentação dos pedais configura-se antes de iniciar o LFS e é independente
  destes botões.

#### Escolher o piloto

- Selecione um piloto ou clique em **Líder**. Use ↑ **Piloto à frente** ou ↓
  **Piloto atrás** para passar à posição disponível seguinte sem mudar de vista.
  Estes botões seguem a ordem da classificação, mesmo que haja outro carro mais
  próximo em pista.
- **Em imagem** identifica o piloto confirmado pelo LFS. **A aguardar o LFS**
  indica que há uma mudança manual pendente. Se o LFS não a confirmar, o painel
  apresenta um aviso.

#### Avisos

- O painel mostra todos os avisos ativos por ordem de posição dos pilotos. Se
  não couberem todos, percorra a lista. Clique em **Ver** para passar ao piloto
  envolvido. O azul-claro indica uma disputa e leva a câmara até ao perseguidor.
  Os avisos a coral distinguem colisões com outro carro, um muro ou um objeto e
  indicam a intensidade se o LFS fornecer a velocidade relativa. O laranja
  indica uma passagem pelas boxes e o amarelo um aviso de pista. Os avisos de
  boxes duram até seis segundos, os de contacto ligeiro até três e os restantes
  incidentes e avisos de pista até cinco. Desaparecem mais cedo se a situação
  terminar.
- Nos treinos e na qualificação, um aviso indica se, à passagem pelo último
  parcial registado, o piloto está a melhorar o tempo da sua melhor volta. Na
  qualificação, o tempo nessa passagem também é comparado com o da pole
  provisória.

#### Auto

- O modo **Auto** é ativado ao abrir este painel ou ao partilhar o vídeo de
  espectador a partir do Studio. Abrir apenas a cronometragem não move a
  câmara. O modo automático conserva a vista escolhida e adapta a duração de
  cada plano à ação. Privilegia a partida, a chegada, as disputas em grupo e
  os pilotos que encurtam distâncias. Pode manter o plano durante alguns
  segundos após uma ultrapassagem. Nos treinos, acompanha quem está a
  melhorar a sua marca pessoal. Na qualificação, privilegia as voltas que
  podem valer a pole, sobretudo no último setor. Os impactos fortes têm
  prioridade. Para ver um contacto ligeiro, clique em **Ver**. Nos momentos
  mais calmos, a câmara pode alternar entre pilotos em pista. Mudar de
  piloto ou de vista manualmente desativa o modo **Auto**. Se a corrida for
  reiniciada, **Auto** continua ligado.
- O modo **Auto** diz, por baixo dos avisos, porque mostra o carro que está
  no ecrã: uma luta, uma volta a melhorar, um toque, o líder. Enquanto uma
  luta dura, mostra-a em turnos de seis segundos a partir da vista que
  escolheu e de outra: primeiro o plano **Rasante** do carro de trás, com o
  rival à frente na imagem, e depois o seu cockpit. A partida de uma corrida
  vê-se com o plano **Frontal** do líder, com o pelotão atrás. Quando a luta
  ou a partida acabam, volta à sua vista. Se a vista que escolheu for um dos
  planos, o modo **Auto** mantém-na.

#### Repetições e skins

Numa repetição multijogador, o Observador indica *Repetição* ou *Em pausa*. Ao
pôr a repetição em pausa, as posições no mapa mantêm-se e o modo **Auto** é
desativado. Ao recuar, são apagadas as referências de tempo e as seleções. Volte
a selecionar os pilotos enquanto o Studio reconstrói a cronometragem a partir
desse ponto.

Para pedir as skins em falta, ponha a repetição em pausa no LFS e clique em
**Skins…** no painel do ambiente de trabalho. Se confirmar, o LFS volta ao menu
e carrega a mesma repetição no ponto onde fez a pausa. Os tempos e as seleções
podem ser reiniciados. Verifique as definições do LFS antes de confirmar. As
skins de alta resolução podem consumir créditos do LFS. Mesmo que o jogo aceite
o pedido, as skins podem não estar disponíveis.

[Voltar ao índice](#índice)

## 11. Duplicar o overlay em RV

No Windows, ligue o visor, abra o SteamVR e assinale
**Overlay → Ecrã e RV → Duplicar no SteamVR**. O instalador para Windows inclui
o OpenVR. Se executar o Studio a partir do código-fonte, instale o extra `vr`.
Os painéis visíveis aparecem no visor. Ao desmarcar uma camada, esta desaparece
tanto do monitor como do visor.

### 11.1. Alinhar os painéis com o banco

Por predefinição, o Studio usa a posição sentada do SteamVR. Para alinhar todos
os painéis com a duplicação ativa, clique em **Fixar aqui (3 s)**. Tem três
segundos para adotar a sua postura de condução e olhar em frente com a cabeça
nivelada. Volte a clicar durante a contagem decrescente para cancelar.

No fim da contagem decrescente, o Studio faz uma única leitura da posição e da
orientação horizontal do visor nas coordenadas da sala do SteamVR. Esta
referência mantém-se até desativar a duplicação ou fixar outra. Os painéis ficam
no mesmo sítio quando roda a cabeça e são independentes do tablier virtual do
LFS. Repita o alinhamento se voltar a centrar a vista ou mudar de habitáculo.

### 11.2. Posicionar uma camada

Selecione uma camada na lista de **Ecrã e RV** ou clique em
**Posicionar em RV…** na própria camada. Arraste o marcador no diagrama ou use
os controlos para ajustar a posição com precisão.

- **Distância** define a distância em linha reta entre os olhos na posição de
  referência e o centro do painel, de 40 a 400 cm. Se se inclinar para a frente
  ou para trás, a distância real muda.
- **Horizontal** aceita valores de −75° a +75°. Os valores positivos deslocam o
  painel para a direita.
- **Vertical** aceita valores de −60° a +60°. Os valores positivos deslocam o
  painel para cima.
- **Largura** ajusta a largura do painel entre 5 e 120 cm.

O Studio guarda automaticamente as definições de cada camada, mesmo com o
SteamVR fechado. **Repor camada** repõe apenas a posição e a largura originais
dessa camada em RV. A disposição no ambiente de trabalho é independente. No
visor, a opacidade do fundo é de 90 %, mesmo que escolha outro valor no monitor.

### 11.3. Verificar a ligação

- Por baixo da caixa de seleção pode consultar o estado da ligação, ver qual é o
  visor ligado e se o SteamVR está a mostrar o LFS.
- Se o seguimento do visor falhar durante o alinhamento dos painéis, o Studio
  mantém a referência anterior. Repita a operação quando o seguimento for
  restabelecido.
- Se o SteamVR estiver indisponível, a caixa fica desmarcada e aparece o motivo.
  Se fechar o SteamVR, volte a assinalar a caixa quando o abrir de novo.

Se vir **SEM DADOS** no visor, verifique se a captura está ativa e a receber
dados do LFS.

[Voltar ao índice](#índice)

## 12. O separador Observador

Use o **Observador** para acompanhar treinos, qualificação ou corrida no
navegador. Cada navegador tem as suas fichas e o seu mapa. Todos os que veem o
vídeo partilham a mesma câmara do LFS.

| Tarefa | Onde começar | O que precisa |
| --- | --- | --- |
| Ver uma sessão em direto ou uma repetição multijogador | [Espectador](#espectador) | Basta o InSim. Para consultar os tempos públicos neste PC pode dispensar a captura, o vídeo e o código. |
| Ver a telemetria do piloto local | [Engenheiro de pista](#engenheiro-de-pista) | Inicie a captura no PC do piloto enquanto este conduz em direto. Também pode usar o modo só overlay. |
| Ver a sessão no telemóvel na mesma rede | [Partilhar a página](#partilhar-a-página) · [Partilhar vídeo em direto](#partilhar-vídeo-em-direto) | Abra o endereço da rede local no telemóvel. Para o vídeo, introduza no leitor do telemóvel o código apresentado no Studio. É válido durante cinco minutos. |
| Convidar alguém de outra rede | [Partilhar pela Internet](#partilhar-pela-internet) | O convidado pede acesso no navegador. O anfitrião tem dois minutos para introduzir o código do convidado no Studio. Cada navegador requer autorização própria. |
| Escolher a imagem que todos veem | [Partilhar o controlo da câmara](#partilhar-o-controlo-da-câmara) | Este PC tem autorização quando clica em **Abrir no navegador** em **Espectador**. Os outros dispositivos precisam da sua. Escolher quem seguir no mapa só altera o seu mapa. |
| Preparar uma paragem | [Próxima paragem (F12)](#próxima-paragem-f12) | O piloto concede autorização específica. Reveja a ordem antes de a enviar. O piloto decide quando entrar nas boxes. |
| Transmitir uma corrida com os grafismos | [Monitor, Realização e grafismos](#1210-monitor-realização-e-grafismos) | O modo **Espectador** e o vídeo do jogo. |
| Rever as voltas do seu piloto | [Voltas da sessão](#126-voltas-da-sessão) | O modo **Engenheiro de pista**. Pela Internet, a autorização do piloto. |

O link normal da rede local é só de leitura. Os convidados pela Internet começam
também com acesso apenas de leitura. O vídeo é opcional nos dois modos.

### 12.1. Abrir a página

No Studio, **Modo de observação** indica o que falta para ativar o modo
**Engenheiro de pista**. Em **Acesso pelo navegador** →
**Permissões locais**, pode autorizar o controlo da câmara no modo
**Espectador** ou as instruções de paragem no modo **Engenheiro de pista**.
Para convidados pela Internet, conceda as permissões a cada dispositivo em
separado. Pode marcar a permissão do primeiro convidado antes de criar o
link. O Studio memoriza **Ativar página do Observador** após reiniciar.

#### Iniciar como espectador no Windows

1. Pare a captura e feche o LFS. Em **Configurar LFS… → Definições de
   captura…**, confirme que **Anfitrião do InSim** aponta para este PC
   (`127.0.0.1`).
2. No PC do jogo, escolha **Observador** → **Espectador** no Studio. No fim do
   separador, reveja as duas definições em **Opções de arranque do LFS** e
   clique em **Iniciar LFS como espectador**. Na primeira vez, selecione o
   ficheiro local `LFS.exe`. O Studio guarda o caminho. Para o mudar, clique em
   **Escolher LFS.exe**. O navegador não pode iniciar o LFS.
3. O Studio abre o LFS com a porta de InSim indicada nas
   **Definições de captura…** (por exemplo, `/insim=29999`). Pode dispensar o
   comando no chat. No LFS, escolha uma sessão para assistir ou uma repetição
   multijogador. Ative o vídeo e a captura separadamente.

Para acompanhar os tempos basta o InSim. Pode assistir sem configurar o OutSim e
o OutGauge.

Ambas as opções vêm marcadas e o Studio memoriza cada escolha.

- **Mostrar pedais no LFS** ativa os indicadores do jogo em `Screen Flags`. Numa
  repetição multijogador aparecem em Cockpit e Perseguição e ficam ocultos em TV
  e Aérea.
- **Ocultar espelho na perseguição** oculta apenas o espelho virtual da vista de
  perseguição (`Mirror Follow`). Os espelhos do cockpit ficam intactos.

Desmarque ambas as opções para iniciar sem ler nem escrever `cfg.txt`. O
assistente de arranque só aplica cada opção marcada se houver uma única entrada
válida e for necessário alterá-la. Se o ficheiro não existir, não o cria. Ao
fechar o LFS, repõe apenas as alterações feitas pelo assistente, mesmo que tenha
fechado o Studio. As restantes definições mantêm-se.

Se a reposição for interrompida, feche o LFS e reabra o Studio. Uma alteração de
`OutGauge Mode` pendente de uma versão anterior só pode ser recuperada se o valor
ainda for 2. A recuperação não inicia o jogo. Quando terminar, prima de novo o
botão de arranque.

#### Espectador

1. Use o [arranque como espectador](#iniciar-como-espectador-no-windows) ou abra
   o LFS manualmente e [ative o InSim](#22-insim-dentro-do-lfs). Entre numa
   sessão ou abra uma repetição multijogador neste PC.
2. No separador **Observador**, marque **Ativar página do Observador** ou clique
   em **Espectador**. A página começa com dados públicos, mesmo que esteja a
   conduzir. Um convite de espectador dá acesso apenas a esses dados.
3. Quando a página estiver **Disponível**, prima **Abrir no navegador**.
   Consulte posições, mapa, parciais e **Ações**. Com a captura parada, a página
   abre com a **Realização** pronta e também pode escolher a câmara. Clique com
   o botão direito num piloto para
   [o acompanhar numa ficha](#125-acompanhamento).

Se já houver uma captura a receber dados do InSim, o Studio utiliza a parte
pública. Caso contrário, liga-se diretamente ao InSim sem gravar CSV. O carro em
imagem aparece como qualquer outro. Mudar a câmara no LFS mantém as fichas e o
acompanhamento no mapa. Ao entrar a meio da corrida, a grelha de partida pode
estar indisponível. O ritmo e o histórico são atualizados à medida que chegam
voltas e eventos.

#### Engenheiro de pista

1. Para partilhar a sua telemetria,
   [configure o OutSim e o OutGauge](#21-outsim-e-outgauge). Conduza numa sessão
   em direto a partir deste PC e prima **● CAPTURAR**. Também pode usar
   **Só overlay (sem gravar CSV)**.
2. Em **Observador**, escolha **Engenheiro de pista** quando o Studio confirmar
   que a captura recebe dados do piloto humano local. A opção está indisponível
   para espectadores, pilotos de IA, repetições ou quando a câmara do LFS segue
   um piloto remoto.
3. Abra **Piloto** no navegador para ver a telemetria ao lado do
   [vídeo opcional](#transmissão-no-pc-do-lfs) da janela do piloto. O vídeo
   começa desligado. Pode
   [partilhá-lo com outro dispositivo](#partilhar-vídeo-em-direto).

Selecione **Espectador** para deixar de partilhar a sua telemetria sem parar a
captura. Sem convite pela Internet, o Studio regressa a **Espectador** se deixar
de receber dados verificados, se mudar o piloto ou a sessão, se desativar a
página ou se reiniciar o Studio. Selecione novamente **Engenheiro de pista** para
voltar a partilhar a telemetria. Para manter a ligação do engenheiro entre
corridas, use
[Partilhar pela Internet](#partilhar-pela-internet).

### 12.2. Acompanhar a sessão

**Disponível** indica que já pode abrir a página. No modo espectador,
**A aguardar o InSim** indica que o Studio está a tentar estabelecer a ligação.
**InSim ligado** indica que aguarda a entrada dos pilotos em pista. Durante uma
captura, **A aguardar a sessão…** significa que ainda faltam dados. Se o sinal
for interrompido, **Dados em pausa** avisa que o navegador conserva a última
classificação e oculta os avisos em direto até voltar a receber dados. Se deixar
de ser possível confirmar a identidade do piloto, o engenheiro remoto deixa de
ver os dados privados. Durante uma troca de piloto, mantém o acesso aos tempos
públicos.

Essas palavras são do separador do Studio. A página tem as suas, no
cabeçalho: **em direto**, **Repetição**, **Em pausa**, **Em diferido**
enquanto recua no vídeo de **Monitor**,
**Troca de piloto · Tempos públicos** durante uma troca de piloto e
**A aguardar a sessão…** até chegarem os primeiros dados. Após quatro
segundos sem resposta do Studio, indica **Sem sinal da aplicação**.

O navegador consulta o Studio a cada 100 ms (10 Hz). A ordem de corrida, as
mudanças de posição, as diferenças de corrida (à décima de segundo), a
velocidade, a mudança engrenada, os pedais, a direção, a comparação com a
melhor volta, o cronómetro da volta, a temperatura dos pneus, as bandeiras e
os avisos são atualizados em direto. Os mapas e os instrumentos da vista
**Piloto** movem-se com suavidade entre uma atualização e a seguinte,
normalmente a 60 imagens por segundo, mesmo quando os dados chegam a
intervalos irregulares. O que vê tem uma fração de segundo de atraso. Isto não
exige mais consultas ao Studio.

As tendências, o combustível e a diferença em **Desempenho** aparecem assim
que há dados. Os valores mantêm-se até o carro passar pelo ponto de
cronometragem seguinte ou pela meta. Sem parciais, são atualizados uma vez por
volta. As mudanças de adversário ou de estado, as entradas nas boxes e os
reabastecimentos atualizam de imediato os valores afetados.

No separador, **Posição** indica o lugar do piloto observado entre os
participantes da sessão e, em corrida, a diferença para o líder. **Volta**
distingue a volta do piloto da do líder e indica se o piloto está nas boxes ou já
terminou. **Última volta** compara o tempo com o melhor do piloto e
**Melhor volta** compara o melhor tempo do piloto com o mais rápido da sessão.

**Sessão** é a mesma página para todos. **Engenheiro de pista** acrescenta
duas vistas, **Piloto** e **Voltas**. Ao mudar de vista, mantém os pilotos
selecionados e o carro que segue no mapa.

| Vista | O que pode fazer |
| --- | --- |
| **Sessão** | Acompanhe numa só página a classificação, os pilotos que marcar, o vídeo, o mapa e o painel **Ações**. É igual nos dois modos. |
| **Piloto** | Só no modo **Engenheiro de pista**. Consulte [a sua telemetria](#123-painel-do-piloto-observado) em pormenor, com os carros que o rodeiam e os pilotos que acompanha. No computador, o mapa e o painel **Ações** aparecem ao lado. |
| **Voltas** | Só no modo **Engenheiro de pista**. Reveja [as voltas da sessão](#126-voltas-da-sessão) à medida que cada uma termina e compare duas delas no mapa, nos gráficos e curva a curva. |
| **Mapa** | Só no telemóvel e noutros ecrãs estreitos, que mostram uma coisa de cada vez. Reúne o circuito e o painel [Ações](#consultar-as-ações). |

Para ver todo o Observador em ecrã inteiro, clique no ícone com quatro cantos no
cabeçalho. Volte a clicar para sair. O ícone só aparece se o navegador permitir
este modo. O botão do leitor amplia apenas o vídeo.

Em **Sessão**, as [fichas](#125-acompanhamento) dos pilotos que marcar aparecem
por baixo da classificação. No computador, **Ampliar** no cabeçalho do mapa dá
ao circuito a maior parte da página e **Voltar** repõe a vista anterior. Se
houver pouco espaço para a **Classificação**, clique no ícone das colunas para
ver todos os tempos. Desloque a tabela na horizontal mantendo os nomes fixos.
Volte a clicar no ícone para regressar à vista compacta.

No telemóvel, cada vista centra-se numa tarefa. Abra **Mapa** para consultar o
circuito e as **Ações** e volte a **Sessão** para ver a classificação.

| No navegador | O que mostra |
| --- | --- |
| Cabeçalho | Circuito, tipo de sessão, volta do líder, progresso quando se conhece o total de voltas, volta mais rápida e respetivo piloto. A luz avisadora amarela acende quando o LFS assinala um carro lento ou parado, com os nomes dos pilotos envolvidos ao lado. A bandeira de xadrez aparece quando já há vencedor. Tem também a imagem da barra de menus do Studio ([Personalização](#143-personalização)). |
| **Classificação** | Em corrida, os carros aparecem por ordem de posição, com a diferença para o líder, o intervalo para o carro da frente, os tempos e as paragens. Nos treinos e na qualificação, a ordem depende do melhor tempo por volta. |
| **Piloto observado** | Posição, volta, diferenças e os [instrumentos](#123-painel-do-piloto-observado) do carro. Os dois meios mostradores comparam o piloto com a sua melhor volta da captura no mesmo ponto. |
| **Circuito** | As setas não têm números e indicam para onde está virada a frente de cada carro. A letra **P** identifica os carros nas boxes. Uma legenda junto ao mapa identifica cada cor em uso. |

#### Ler o mapa

- Nos dois modos, a seta de cada piloto selecionado assume a cor da respetiva
  ficha. A é azul elétrico, B é fúcsia, C é ciano e D é lilás. Em
  **Engenheiro de pista**, uma ficha nunca altera a cor do seu carro. Ao retirar um piloto da ficha, a seta recupera a cor habitual. As fichas
  não alteram o mapa do overlay.
- Entre os pilotos sem ficha, os três primeiros lugares de uma corrida são
  dourado, prateado e bronze nos dois modos. Em **Engenheiro de pista**, o seu
  carro continua verde mesmo no pódio.
  O modo **Espectador** mostra os restantes a branco. Nos treinos e na
  qualificação, só os pilotos com uma volta cronometrada podem receber as cores
  do pódio. O modo **Engenheiro de pista** usa para os restantes as
  [cores do overlay](#108-mapa-em-direto-e-cores).
- Em corrida, os dois modos do Observador usam a mesma distância que a
  classificação. Se o líder tiver uma vantagem de pelo menos uma volta completa
  sobre um carro, a seta desse carro aparece apenas em contorno. Se faltar a
  orientação, aparece um quadrado sem preenchimento. Mantêm-se a cor, o **P** das
  boxes e o halo branco, caso exista.
- A linha cinzenta assinala o percurso das boxes em 83 traçados. Em 16
  deles há dois ramais. Os extremos dos ramais não indicam onde começa ou termina
  o limite de velocidade. O **P** aparece junto ao carro quando este entra na via
  das boxes e desaparece à saída, mesmo que o piloto passe sem parar. Se
  regressar diretamente à garagem, o carro desaparece do mapa até voltar à pista.
  Um pequeno quadrado indica que falta a orientação.

#### Ler a classificação

- A posição a roxo identifica o autor da volta mais rápida da corrida, da pole
  ou da melhor volta dos treinos, mesmo com a coluna do melhor tempo oculta. Em
  caso de empate na qualificação, só o primeiro da tabela fica com a pole. A
  última volta aparece a roxo se for a melhor da sessão, a verde se for a melhor
  do piloto e a vermelho se for mais lenta. A tabela, as fichas dos pilotos e a
  camada **Informação da sessão** do overlay do computador usam as mesmas cores.
- Um traço fino junto à posição compara o tempo acumulado até ao último parcial
  com o tempo no mesmo ponto da melhor volta completa do piloto. O traço é verde
  se o piloto ganhar tempo e vermelho se o perder. Se não houver um parcial
  comparável ou se os tempos coincidirem, o traço não aparece.
- Na classificação da corrida no Observador, a cor da diferença para o líder e
  do intervalo para o carro da frente compara os dois últimos pontos oficiais de
  cronometragem. O verde indica que diminuiu e o vermelho que aumentou. O
  adversário tem de ser o mesmo nos dois pontos.
- Na tabela, uma seta verde indica que o carro ganhou uma posição e uma seta
  vermelha que perdeu uma posição. As setas ficam visíveis durante cerca de 12 s.
  Em corrida, o número com sinal junto à posição indica a variação líquida desde
  a partida. Por exemplo, P5 com `+3` significa que o piloto partiu do oitavo
  lugar. Este dado só está disponível se o Studio tiver registado a grelha
  completa com os carros parados.
- A **Classificação**, as fichas A–D e o cabeçalho de **Piloto** mostram os
  mesmos avisos. Só verá as penalizações ativas e, em caso de abandono, um X
  cinzento. Na tabela, as letras A–D e o indicador de acompanhamento no mapa
  identificam os carros que escolheu. **Boxes** indica o número de paragens.
- `DT` exige uma passagem pelas boxes sem parar e `SG` obriga a parar e voltar a
  sair (stop-go). `+30 s` e `+45 s` indicam penalizações de tempo. O aviso
  desaparece quando o LFS retira a penalização. O Studio mantém a ordem do LFS
  sem recalcular a classificação.
- Consulte [Ações](#consultar-as-ações) para ver as bandeiras, as entradas e
  saídas das boxes, as reparações, os incidentes e as trocas de piloto. Os
  [indicadores do painel de instrumentos](#123-painel-do-piloto-observado) do seu
  carro aparecem no diagrama de **Piloto**.
- Os [tempos por setor](#124-comparar-setores-em-direto) são atualizados à
  passagem por cada parcial do InSim e pela meta. O roxo assinala o melhor tempo
  da sessão nesse setor. O verde indica um novo recorde pessoal ou um setor mais
  rápido do que na melhor volta do piloto. O vermelho indica um setor mais
  lento. As cores são provisórias até ao fim da volta. Os tempos anteriores
  ficam esbatidos até serem substituídos. Com duas linhas de parcial há três
  setores. Sem linhas de parcial, a tabela omite essas colunas, tal como em
  ecrãs estreitos. Marque um piloto para ver os setores dele numa ficha.

#### Localizar lutas e melhorias de tempo

- Em corrida, procure intervalos curtos na **Classificação**. A cor de
  **Intervalo** indica se o perseguidor está a ganhar ou a perder tempo. No modo
  **Espectador**, o [painel de realização](#109-realização) também enumera as
  lutas. Para contar como luta, dois pilotos em posições consecutivas têm de se
  manter separados por um segundo ou menos durante pelo menos dois segundos.
- Nos treinos e na qualificação, **Voltas em melhoria** compara o tempo acumulado
  até ao último parcial com o tempo no mesmo ponto da melhor volta completa do
  piloto. Na qualificação, têm prioridade os pilotos que estão a bater o tempo da
  pole provisória nesse parcial. A faixa sobre a tabela mostra até três pilotos.
  Clique no título para a recolher.

#### Consultar as ações

Percorra o painel **Ações** por baixo do mapa ou do vídeo de
[Monitor](#monitor). Cada linha mostra um evento público confirmado que o
Observador recebeu. O mais recente aparece no topo. O Studio guarda até 40
entradas em memória. O navegador obtém as atualizações quando o mapa está
visível ou a transmissão precisa do histórico. Ative **Só destaques** para
ocultar os parciais e as voltas sem melhoria de tempo. As melhores marcas e
os avisos continuam visíveis.

O Observador e as camadas da sessão, do tráfego e da câmara mostram as cores e os
símbolos do nome enviado pelo LFS. Cada ação conserva o nome que o piloto usava
nesse momento, mesmo que depois o altere ou se desligue. As cores do nome não
afetam os marcadores do mapa.

- Consulte os recordes pessoais, a volta mais rápida da corrida, o melhor tempo
  dos treinos e a pole provisória na qualificação. Os parciais e as voltas
  cronometradas aparecem nos três tipos de sessão. Em corrida, verá também as
  mudanças de líder, os abandonos e as chegadas à meta. A posição à chegada é
  provisória e só aparece se a ordem for clara.
- Acompanhe as entradas e saídas das boxes, o número da paragem e as reparações
  em curso ou concluídas, com indicação das zonas intervencionadas quando
  conhecidas.
- Uma troca de piloto confirmada indica quem sai, quem entra e, se conhecida, a
  volta em que ocorreu. Uma simples alteração de nome não conta como troca de
  piloto.
- Os incidentes incluem saídas de pista, contactos com o muro, toques entre
  carros e colisões com objetos. Nestes dois últimos casos, podem aparecer a
  intensidade do impacto e a velocidade relativa em km/h. Um impacto é ligeiro
  abaixo de 5 km/h, moderado dos 5 até menos de 20 km/h e forte a partir dos 20
  km/h. A velocidade relativa não mede os danos. Uma saída de pista por si só não
  confirma que o piloto tenha usado um atalho.
- O início e o fim de cada aviso de bandeira azul ou amarela têm entradas
  distintas. As penalizações aparecem assim que são comunicadas. Quando uma
  penalização deixa de constar da lista, o Observador indica qual era sem
  atribuir um motivo.

#### Seguir um carro no mapa

Para localizar um piloto, clique ou toque na respetiva linha da classificação,
na seta do mapa, na ficha ou no nome em **Voltas em melhoria**. A linha fica em
destaque e surge um halo branco à volta da seta. Se ampliou o mapa e o carro
ficou fora da imagem, uma marca na margem indica a direção. Volte a clicar no
mesmo piloto ou prima <kbd>Esc</kbd> para retirar o destaque. As fichas, o carro
seguido no mapa e a câmara do LFS mantêm-se inalterados.

Clique com o botão direito do rato numa linha da classificação, numa seta do
mapa ou numa ficha para abrir o menu do piloto. Num ecrã tátil, mantenha o dedo
premido.

- Escolha **Marcar como** e uma letra de A a D para atribuir uma
  [ficha](#125-acompanhamento) ao piloto. Se já tiver uma ficha, verá a opção
  **Limpar** seguida da respetiva letra. As outras letras ficam desativadas.
- **Seguir no mapa**, com o símbolo de uma mira, centra o mapa no carro desse
  piloto. Se já estiver a seguir o carro, o menu apresenta a opção
  **Mapa completo**.
- **Focar no LFS** põe esse piloto na imagem e mantém a vista. Só aparece num
  navegador [com autorização para realizar](#partilhar-o-controlo-da-câmara).

Ao abrir o mapa, vê todo o circuito. Por baixo, com 35 % de opacidade, está a
imagem aérea calibrada que o Studio inclui de cada local do LFS. Ao seguir um
carro, a opacidade sobe para 68 % para que se distinga melhor o asfalto nos
cruzamentos e nos acessos. O Observador só partilha a imagem incluída no
Studio para o local da sessão. As suas próprias imagens de circuitos ficam no
seu PC.

Uma configuração aberta, como BL1X, não tem traçado próprio. O mapa abre
então com as estradas do seu local e mostra a imagem aérea por baixo dos
carros com 68 % de opacidade, sem limites da pista, setores nem números das
curvas. Um carro que saia dessas estradas continua no mapa. O Layout
Square (LA) não tem estradas: aí o mapa abre com os carros e com os sítios
por onde rodaram. O mapa de **Voltas** mostra a mesma imagem por baixo das
voltas.

Numa pista sem traçado próprio, o mapa aprende por onde passam os carros.
Aparece uma faixa clara por onde rodaram, que se completa nas primeiras
voltas: assim o percurso de uma configuração aberta ou de um traçado de
cones vê-se sem mapa da pista. Depende da camada **Limites da pista**. A
página guarda-a para a sessão no ecrã e em mais lado nenhum: uma página
aberta mais tarde começa do zero, e uma sessão nova recomeça.

Com **Camadas**, no cabeçalho do mapa, escolhe o que o mapa desenha do
circuito. São as
[camadas do mapa da análise](#1312-camadas-e-calibração):
**Imagem aérea**, **Limites da pista**, **Números das curvas**,
**Meta e setores** e **Trajetória teórica**. Todas menos a última começam
marcadas, e uma camada que o circuito não tem aparece esbatida. O navegador
lembra-se da sua escolha, que é a mesma para todos os mapas da página. Se a
imagem não carregar, desmarque **Imagem aérea** e volte a marcá-la para
tentar de novo.

Na lista **Seguir no mapa**, no cabeçalho, selecione o piloto pela posição e
pelo nome. O mapa centra-se no carro, com o norte para cima. As marcas dos
parciais continuam visíveis. A mesma mira aparece junto ao nome do piloto na
classificação. Esta escolha não altera a câmara do LFS.

**Trajetória teórica** só é oferecida em **Engenheiro de pista**. Desenha a
tracejado branco a linha do mapa da análise.

Use + e − ou a roda do rato para ajustar o zoom. Arraste o mapa para o
deslocar. Num ecrã tátil, use dois dedos para ajustar o zoom e deslocar o
mapa. Prima **Repor zoom** ou faça duplo clique numa zona sem setas para
recuperar o enquadramento inicial e continuar a seguir o mesmo piloto.

Selecione **Mapa completo** na lista ou prima o botão **Mapa completo** para
voltar à vista geral com um clique. Se deixar de haver dados de posição do carro,
o mapa também volta a mostrar o circuito inteiro. Alterar ou limpar uma ficha não
muda o carro seguido no mapa. Cada navegador controla o seu próprio mapa sem
afetar a telemetria nem o overlay.

### 12.3. Painel do piloto observado

No modo **Engenheiro de pista**, abra **Piloto** para consultar a telemetria
do piloto observado, as luzes de aviso do carro e a **Última paragem**. Quando o
piloto autoriza no Studio as instruções às boxes, junto ao título do painel
aparece **Próxima paragem** para [preparar a paragem](#próxima-paragem-f12).

O painel **Piloto observado** mantém as suas leituras e as referências
automáticas de cada setor, mesmo que marque outros pilotos. Um traço indica que
falta uma leitura. Sempre que muda o piloto, o Observador volta a calcular o
ritmo e inicia um novo histórico dos pneus, mesmo que os pilotos se revezem no
mesmo carro.

O painel é o tabliê do carro observado. Os mostradores, as luzes e os ecrãs
são os do [overlay](#101-as-26-camadas), com as escalas e os limites que o
piloto lá definiu. Cada carro é a seta que tem no mapa, da mesma cor. Sem
sinal, os instrumentos ficam no seu lugar, vazios.

Em corrida, o topo do painel mostra também a diferença em segundos para os
carros da frente e de trás, e quanto mudou cada uma na última volta. O verde é
uma boa notícia para o piloto observado: aproxima-se do carro da frente ou
afasta-se do de trás. Ao lado, três luzes avisadoras do overlay estão sempre
visíveis. A azul acende com a bandeira azul do piloto observado. A amarela
acende quando o LFS assinala um carro lento ou parado. A cor de laranja fica
acesa enquanto o limitador das boxes está ligado e pisca se o carro
ultrapassar o limite.

- **Δ tempo** e **Δ velocidade** são os mostradores do delta do overlay. O
  ponteiro fica na vertical quando o piloto está a par da sua melhor volta da
  captura, no mesmo ponto da pista. O verde é um ganho e o vermelho uma perda.
  O tempo surge em direto e com uma só casa decimal, para que o leia de
  relance.
- **Desempenho** mostra o cronómetro da volta em curso. O delta pessoal compara o
  tempo acumulado até ao último parcial com o tempo no mesmo ponto da melhor
  volta. Na meta, compara a volta acabada de concluir com a melhor volta
  anterior. A **Média 3 v.** requer três voltas cronometradas completas e
  consecutivas sem passagem pelas boxes. Por baixo aparecem os
  [tempos dos setores em direto](#124-comparar-setores-em-direto).
- **Comandos do piloto** tem o velocímetro e o conta-rotações, cujo amarelo e
  vermelho seguem o limite definido pelo piloto. Entre os dois estão a mudança
  engrenada, o volante e os pedais da camada **Pedais e direção**. Cada pedal
  enche-se de acordo com a percentagem enviada em direto pelo OutGauge,
  escrita por cima. O volante roda quatro vezes mais do que as rodas
  dianteiras, para que veja as pequenas correções. O valor é o ângulo real das
  rodas em graus, com uma seta para o lado para onde viram, e requer os dados
  alargados do OutSim (`OutSim Opts 1ff`). O volante que o piloto tem nas mãos
  pode rodar um ângulo diferente. Estas leituras provêm apenas da telemetria
  do piloto local e estão disponíveis mesmo com o vídeo desligado. Um traço
  (—) indica que não há leitura. Um pedal a 0 % está completamente solto.
- **Aderência** mostra os quatro pneus vistos de cima. Os dianteiros (FL, FR)
  aparecem acima dos traseiros (RL, RR). A esquerda e a direita correspondem
  aos lados do piloto. São os da camada **Aderência** do overlay. Cada um
  esvazia-se à medida que perde aderência e acende-se por inteiro quando
  bloqueia, patina ou desliza, com
  [as mesmas cores e símbolos](#105-interpretar-a-aderência-por-roda). Nesta
  página, um símbolo permanece aceso durante cerca de um segundo após a última
  deteção.

  Junto aos pneus, um ecrã mostra como evolui a sua aderência de uma volta
  para a outra, como a [camada do overlay](#101-as-26-camadas)
  **Tendência de aderência**. A linha grossa amarela é a média dos quatro
  pneus em cada uma das últimas dez voltas completas e as finas são os pneus.
  Os valores ao lado são os da última volta, e **Tendência** é quanto a média
  muda em cada volta. O número de voltas está junto ao título. O nível desce
  quando os pneus dão menos, e também quando o piloto lhes pede mais: leia-a
  ao lado de **Ritmo**.

  Entre os pneus aparecem as luzes de aviso comunicadas pelo OutGauge
  (`ShowLights`) para o carro observado, mesmo nas boxes. O símbolo do motor a
  âmbar indica danos e a vermelho com `!` indica danos graves. As luzes da
  pressão do óleo e da bateria são vermelhas. A da reserva de combustível é
  âmbar. Podem acender-se várias ao mesmo tempo. Passe o cursor sobre um
  símbolo para ver o respetivo nome. Os leitores de ecrã também conseguem ler
  as etiquetas.

  O LFS determina quando se apagam as luzes. Na falta de dados, o painel
oculta-as. Uma paragem nas boxes, o motor desligado ou uma perda de sinal não
confirmam que houve uma reparação. O Observador não estima os danos dos outros
carros.
- **Estratégia** tem os dois ecrãs de combustível do overlay. O de cima indica
  o combustível que resta no depósito. O de baixo indica a autonomia, com o
  [consumo médio](#106-estimar-o-combustível-até-à-meta) ao lado. Numa corrida
  com um número fixo de voltas, o painel estima a margem à chegada junto à
  bandeira de xadrez, em voltas e em parte do depósito, enquanto o piloto
  estiver na mesma volta do líder. Por exemplo, com um consumo de 2 % do
  depósito por volta, `−0.5` voltas significa que falta 1 % da capacidade do
  depósito. A margem fica oculta nas boxes, depois de terminar a corrida ou se
  houver perda de sinal, e **Δ velocidade** mostra um traço.
- **Tráfego em pista** mostra os carros que o rodeiam na pista, como a
  [camada do overlay](#107-distinguir-adversários-e-tráfego) com o mesmo nome.
  A sua linha fica ao centro. Por cima aparecem até três carros à frente e por
  baixo até três atrás, cada um com a distância em metros. Inclui os dobrados e
  exclui os carros nas boxes.
- **Círculo de corrida** mostra todos os carros ao longo da volta, como a
  [camada do overlay](#107-distinguir-adversários-e-tráfego) com o mesmo nome.
  A meta fica em cima e os carros rodam no sentido dos ponteiros do relógio,
  cada um com a seta que tem no mapa. Um carro na via das boxes é mais pequeno
  e fica por dentro da pista. Serve para avaliar entre que carros uma paragem
  nas boxes deixaria o piloto. A página não calcula nada.
- **Radar** mostra os 360° em redor do piloto observado, com a frente do carro
  virada para cima. Usa o mesmo alcance, os mesmos anéis, o mesmo zoom
  automático e as mesmas luzes do overlay: a vermelha de um lado acende-se
  quando um carro entra por esse lado no anel vermelho. O alcance está junto
  ao título. O radar funciona mesmo com o vídeo e o overlay desligados.
  Mantém-se centrado no carro observado quando muda as fichas ou o carro
  seguido no mapa. Se perder a posição do carro observado, o radar fica vazio.
- **Trajetória teórica** mostra a pista e
  [a trajetória sob o carro](#a-trajetória-sob-o-seu-carro), com a meta, o fim
  de cada setor e a via das boxes. Os valores são a parte desta volta e da
  anterior que o piloto percorreu sobre ela.
- **Ritmo** desenha as últimas dez voltas completas do piloto observado e, em
  corrida, as dos carros à frente e atrás na classificação, como a
  [camada do overlay](#101-as-26-camadas) com o mesmo nome. O número de voltas
  está junto ao título.
- **Pneus** desenha a temperatura do ar em cada pneu, setor a setor, nas
  últimas dez voltas completas. O título indica **Ar por setor °C**. Cada pneu
  tem a cor que a sua roda tem em **Análise**, e junto à sua linha está a
  leitura atual. Por baixo do desenho vê que eixo e que lado do carro estão
  mais quentes, e por quanto. Um `Ø` antes indica que se comparam as médias
  das últimas voltas completas, três no máximo. Até à primeira volta completa,
  e depois de passar pelas boxes, comparam-se as leituras atuais.

  Ao longo de uma volta, a temperatura do ar varia alguns graus, e é por isso
  que cada setor tem o seu ponto. O LFS só envia a temperatura do ar, por isso
  o Observador não avalia se um pneu está no seu melhor intervalo. As
  temperaturas aparecem apenas no painel do piloto e ficam fora do mapa.
- **Acompanhamento** mostra as mesmas [fichas](#125-acompanhamento) que
  **Sessão** para os pilotos que marcou como A, B, C ou D. Para marcar um piloto
  sem sair de **Piloto**, clique com o botão direito na seta dele no mapa.

### 12.4. Comparar setores em direto

Em **Desempenho**, a linha **Setores (s)** mostra quanto tempo o piloto observado
demorou a percorrer cada setor. A classificação, as fichas e o painel do piloto
observado atualizam-se a cada passagem por um ponto de cronometragem. Num
circuito com três setores, o primeiro parcial atualiza S1, enquanto S2 e S3 ainda
mostram os tempos da volta anterior em tom esbatido. Um traço (—) indica que não
há tempo disponível. Ao cruzar a meta, o tempo do último setor é confirmado e
fica brevemente em destaque, enquanto os restantes ficam esbatidos.

No modo **Engenheiro de pista**, cada diferença aparece assim que há dois tempos
comparáveis. O painel subtrai o tempo da referência automática ao seu tempo no
setor. Um valor negativo a verde indica que ganhou tempo. Um valor positivo a
vermelho indica que perdeu tempo.

| Sessão | Referência automática | Quando é possível comparar |
| --- | --- | --- |
| Treinos | **Melhor anterior** | No início de cada volta, a referência é a melhor volta do piloto até esse momento. Os tempos esbatidos conservam a referência da volta a que pertencem. |
| Qualificação | **Melhor anterior** e a melhor volta de P1, ou de P2 se o piloto observado estiver na liderança | Aplica-se a mesma regra à melhor volta pessoal. Cada referência precisa de um tempo registado para esse setor. |
| Corrida | **À frente** e **Atrás** na classificação | Os dois carros têm de ter concluído o mesmo setor na mesma volta. Cada linha é atualizada de forma independente. |

Suponha que P5 e P6 já completaram a volta. No painel de P5, a linha `Atrás · P6`
mostra `−0.292` em S1, `+0.230` em S2 e `−0.174` em S3. O perseguidor recuperou
0,230 s em S2, mas o piloto observado foi 0,236 s mais rápido no conjunto da
volta. Uma mensagem útil pelo rádio seria «Ele está a ganhar-te duas décimas no
segundo setor. És mais rápido nos outros dois.»

Para verificar se a vantagem está a aumentar, consulte **Intervalo** na
classificação de **Sessão**. Na sua linha, o verde significa que se aproxima do
carro da frente e o vermelho que ele se afasta. Na linha de baixo, o verde
significa que o perseguidor se aproxima de si.

### 12.5. Acompanhamento

Marque até quatro pilotos para não perder de vista o seu desempenho: abra o
[menu](#seguir-um-carro-no-mapa) de um piloto e escolha **Marcar como** com
uma letra de A a D. Cada piloto só pode ter uma letra. Para a retirar,
escolha **Limpar** nesse menu.

As fichas são iguais nos dois modos. Aparecem por baixo da classificação em
**Sessão**, por baixo da imagem em **Monitor** e em **Piloto**. Clique numa
ficha para localizar o piloto na classificação e no mapa.

Cada ficha mostra a posição, o nome e a velocidade do piloto, a volta em que
vai, a diferença para o líder, o intervalo para o carro da frente, a última
volta, a média de três voltas, a melhor volta e todos os setores. Os tempos e as
cores são os da classificação. Os únicos avisos são as penalizações em vigor e
uma cruz cinzenta nos abandonos.

Nos treinos e na qualificação, a diferença é medida em relação à melhor volta da
sessão. Em vez do intervalo, `Δ S1`, `Δ S2` ou `Δ S3` compara a volta em curso
com a melhor volta do piloto até esse parcial, se houver parciais dessa volta.

A velocidade aparece em km/h, mesmo nas boxes se o LFS comunicar esse valor. Um
carro parado indica `0`. Um traço significa que não há uma leitura recente do
InSim.

Numa troca de piloto, as fichas, o halo branco e o acompanhamento no mapa
mantêm-se associados ao mesmo carro. O nome e as cores passam a ser os do novo
piloto. Em [Ações](#consultar-as-ações) pode consultar quem cedeu o volante, quem
assumiu a condução e em que volta, quando esses dados estiverem disponíveis. Se o
carro for substituído por outro, a seleção é anulada.

A **Média 3 v.** inclui as voltas registadas antes de abrir a página.
Para o piloto observado, coincide com a média do
[respetivo painel](#123-painel-do-piloto-observado). Para os restantes pilotos,
a primeira passagem pela meta depois da ligação ao InSim ou de uma interrupção
serve de ponto de partida. A partir daí, o piloto tem de completar três voltas
cronometradas consecutivas sem passar pelas boxes. Até a média ser fiável,
aparece um traço (—).

No modo **Engenheiro de pista**, um ponto verde na classificação assinala o
piloto observado. Para o comparar com os carros da frente e de trás, use as
[referências automáticas](#124-comparar-setores-em-direto).

### 12.6. Voltas da sessão

Em **Engenheiro de pista**, abra **Voltas** para rever as voltas da sessão
à medida que o piloto as completa e para comparar duas delas. A vista
reúne as voltas completas e cronometradas que a captura grava, pelo que
com **Só overlay (sem gravar CSV)** fica vazia. Outro carro, outro circuito
ou outro piloto fazem a lista recomeçar.

A página limita-se a mostrar as voltas. Não tem forma de as guardar nem
deixa nada no dispositivo do engenheiro: ao fechar a página, são
esquecidas. Os ficheiros ficam no PC do piloto.

Neste PC e na sua rede local, **Voltas** aparece sempre que a página mostra
a telemetria do piloto. Um convidado pela Internet só a tem enquanto
mantiver marcada
[**Permitir a este engenheiro ver as minhas voltas**](#partilhar-pela-internet)
para esse dispositivo.

O primeiro bloco trata da série em curso.

- Quatro valores resumem-na: **Melhor volta**, **Tempo médio** com o
  número de voltas que contam, **Melhor teórica**, que soma os melhores
  setores, e **Consumo por volta** com as voltas que o combustível restante
  permite. A média deixa de fora uma partida da grelha e as voltas de
  entrada e de saída das boxes.
- A lista tem a volta mais recente em cima, com o tempo, os setores e o
  combustível gasto, em parte do depósito. O verde assinala a melhor volta
  e o melhor setor de cada tipo. **Partida** e **Boxes** assinalam uma
  partida da grelha e uma volta com paragem nas boxes. Quando há mais de
  uma série, cada uma tem o seu título.
- **Ritmo** desenha os tempos da série, com um ponto verde na melhor volta
  e pontos cinzentos nas que não contam. Junto ao título estão a tendência
  em segundos por volta e **Regularidade**, a dispersão dos tempos.
- **Velocidade máxima** desenha a velocidade mais alta de cada volta da
  série, com um ponto verde nas voltas que atingiram o melhor valor, que está
  junto ao título. Um cone de aspiração, o vento ou um carro danificado
  notam-se nela.

O segundo bloco compara duas voltas. A volta que está a ver, marcada com
`L`, é a mais recente enquanto **Seguir a volta mais recente** estiver
marcada. Clique numa volta da lista, ou escolha-a na primeira lista
pendente, para ver outra. A referência, marcada com `R`, é a melhor das
restantes, a menos que escolha uma na segunda lista pendente. O valor
grande ao lado é a diferença entre os dois tempos. Uma volta única é
mostrada sozinha.

O mapa é o das outras vistas, com as mesmas **Camadas**, o mesmo zoom e os
mesmos gestos. Desenha as duas voltas, e um carro assinala o ponto que
está a ver nos gráficos. A lista ao lado de **Camadas** escolhe com que se
pinta a volta, como
[no mapa da análise](#1311-colorir-as-voltas): **Volta**,
**Tempo ganho / perdido**, **Velocidade**, **Acelerador / travão** ou
**Estado dos pneus**. Enquanto não escolher, duas voltas são pintadas pelo
tempo ganho ou perdido e uma volta única mantém a sua cor. Uma opção para
a qual a captura não tem dados aparece esbatida. A escala fica por baixo
do mapa, e o navegador lembra-se da sua escolha.

**Curva a curva** é a [tabela do
Studio](#51-comparar-uma-curva-com-a-referência), com as mesmas colunas. O
valor entre parênteses é a variação em relação à referência e, nos pedais,
quantos metros mais cedo ou mais tarde na pista. **Retas** e **Volta**
completam a soma: as linhas dão, em conjunto, a diferença entre as duas
voltas. Clique numa curva e o mapa aproxima-se dela, os gráficos mostram-na
com 100 m de cada lado e o carro vai para o seu vértice. Clique em **Volta**
para voltar a ver a volta inteira.

Em **Além do limite [s]**, cada coisa que os pneus fizeram tem um pequeno
sinal com a cor da sua luz nos pneus e os seus segundos: vermelho para o
bloqueio, branco para a patinagem e azul para o deslizamento. O
deslizamento diz que eixo deslizou, **Frente** ou **Traseira**, ou os
dois em duas linhas. Cada tipo mantém o mesmo lugar em todas as linhas, e
ao apontar para um sinal lê-se o que é.

Os gráficos desenham **Δ tempo**, **Velocidade**, **Acelerador e travão**,
**Direção** e **Mudança** ao longo da volta, com a referência a tracejado.
As faixas numeradas do fundo são as curvas. Passe o ponteiro pelos
gráficos, ou toque-lhes, para ler as duas voltas nesse ponto e ver aí o
carro no mapa. O ponto fica assinalado quando o ponteiro sai. Amplie com a
roda do rato, com dois dedos ou com + e −. Com o zoom aplicado, arraste
com o rato para se deslocar ao longo da volta. **Repor zoom** ou um duplo clique
voltam a mostrar a volta inteira.

A segunda lista pendente oferece também **Outros carros**: a melhor volta
de cada um dos outros carros da sessão em curso, a mais rápida primeiro,
com quem a fez. Escolha uma para pôr a volta do seu piloto ao lado dela. O
LFS diz onde está cada carro dez vezes por segundo, e nada dos seus
pedais. Por isso essa volta tem o tempo ao longo da volta, a velocidade e
a trajetória no mapa, e **Acelerador e travão**, **Direção** e
**Mudança** mostram só o seu piloto. Em **Curva a curva**,
**Abranda [m antes]** ocupa o lugar de **Trava [m antes]**: onde cada um
dos dois começou a perder velocidade antes do vértice, que é onde um
piloto levanta o pé quando o faz antes de travar. Os tempos por volta são
os do LFS, e o tempo de cada curva é dado ao centésimo de segundo.

A volta de outro carro conta quando o LFS a cronometrou, e só se o carro a
fez de meta a meta sem passar pelas boxes, sem um reinício e sem uma falha
nas suas posições. As voltas são as desta sessão: um reinício esquece-as.
São oferecidas nos circuitos de que a aplicação tem tabela, assim que o
seu piloto tem uma volta com que as comparar. Em linha, a posição de um
carro com atraso é menos exata, e a sua volta também.

### 12.7. Paragens nas boxes

Com a autorização do piloto, o engenheiro de pista prepara a próxima paragem
a partir da página e lê o que foi feito na última.

#### Próxima paragem (F12)

O piloto pode autorizar um engenheiro de confiança a preparar a paragem. O piloto
decide quando entrar nas boxes. É necessária uma captura em direto com InSim,
Studio e LFS no mesmo PC. O vídeo é opcional.

1. Em **Observador → Engenheiro de pista**, aguarde a identificação do piloto
   local em pista. O link normal dos tempos continua a ser só de leitura. Neste
   PC, marque **Permitir instruções para a próxima paragem (F12)** e clique
   depois em **Abrir no navegador**. Para outro dispositivo numa rede local de
   confiança, use **Copiar link de controlo das boxes**. Mantenha o link
   privado. Quem o tiver pode alterar as instruções desta paragem. Em cada
   paragem, volte a marcar a opção e use um link novo.
2. Pela Internet, marque
   **Permitir a este engenheiro gerir as minhas paragens (F12)** na linha do
   dispositivo ligado. Ao escolher outro dispositivo transfere a autorização. Em
   corrida, a autorização fica suspensa quando entra nas boxes ou entrega o
   volante. É reativada sem repetir o código quando volta à pista no mesmo carro
   e na mesma corrida, desde que o dispositivo continue autorizado. Pode
   desmarcar a opção mesmo durante a pausa. Fora de corrida, autorize cada
   paragem separadamente. Também pode marcar a opção
   [antes de criar o link](#partilhar-pela-internet).
3. No navegador, abra **Piloto** e clique em **Próxima paragem** junto a
   **Piloto observado**. O botão aparece quando tem autorização e o carro aceita
   instruções. Abrir o painel não envia ordens. Em
   **Autonomia pretendida (voltas)** indique o total de voltas que pretende
   poder fazer se parar agora, com uma casa decimal no máximo. Se ainda tiver
   combustível para 3 voltas e introduzir `8,5`, precisa de combustível para
   mais 5,5 voltas. Deixe o campo vazio para manter a instrução de F12.
   Introduza `0` para não reabastecer. Se já tiver combustível suficiente, verá
   **Sem reabastecimento** e, ao confirmar, será enviado zero.
4. Para um objetivo acima de zero é preciso conhecer o consumo medido. O
   Observador multiplica o número de voltas pretendido pelo consumo por volta e
   limita o resultado a 100 % do depósito. Subtrai o nível atual e, se faltar
   combustível, arredonda a quantidade a adicionar por excesso para uma
   percentagem inteira antes de enviar a ordem ao LFS. Por exemplo, mais 5,5
   voltas a 3 % por volta requerem 16,5 % do depósito. O valor enviado é 17 %. A
   previsão de autonomia limita o reabastecimento ao espaço livre no depósito.
   Verifique a autonomia no rascunho e na revisão. O arredondamento pode
   aumentar ligeiramente a autonomia. Se o pedido exceder a capacidade do
   depósito, nem um depósito cheio será suficiente. Numa corrida por voltas, a
   margem na meta compara a autonomia com as voltas restantes, incluindo a
   fração da volta atual. Vermelho indica falta de combustível, amarelo uma
   margem de zero a menos de meia volta e verde uma margem de meia volta ou
   mais. Sem referência válida ou com pelo menos uma volta de atraso, a margem é
   omitida.
5. Para ver a quantidade em litros, o piloto pode confirmar a capacidade do
   depósito se o perfil do Studio tiver um ficheiro `CAR_info.bin` do carro.
   Marque a caixa apenas se o valor corresponder ao depósito cheio. Para um
   mod, use o identificador de seis dígitos no nome do ficheiro, por exemplo
   `012abc_CAR_info.bin`. A caixa está em **Permissões locais** no Studio e
   diz «Depósito cheio de», o carro e os litros.
6. Escolha se pretende reparar danos. Em **Quando trocar os pneus**, selecione
   **Sempre**, **Nunca** ou **Por desgaste** com um limite em percentagem.
   **Composto dianteiro** e **Composto traseiro** indicam o pneu de cada eixo. A
   pressão em bar e a cambagem em graus ficam visíveis, inicialmente
   **Por roda**. Selecione **Por eixo** para ajustar os dois lados em conjunto.
   Esta opção pode copiar os valores da esquerda para a direita. Se não alterar o
   seletor nem os campos, mantém-se a simetria de F12. Os ângulos das asas só se
   aplicam a carros com asas reguláveis.
7. **Rever alterações** abre o resumo. Prima **Voltar** para editar. Só
   **Confirmar e enviar** transmite a ordem ao LFS. Faça-o antes de entrar nas
   boxes. Se mudar a quantidade a adicionar, reveja a estimativa antes de
   confirmar. Uma vez enviada, a quantidade fica fixa mesmo que continue a
   consumir combustível. O LFS aplica os limites do carro e pode substituir um
   valor. A resposta mostra a pressão em bar, como no formulário. Se faltar uma
   resposta, verifique F12 antes de repetir a ordem. A resposta indica o que o
   LFS aceitou. Consulte **Última paragem** para confirmar os trabalhos
   realizados. Reveja e confirme cada nova ordem. Restabelecer a ligação não
   reenvia ordens anteriores.

**Limpar rascunho** elimina as alterações ainda não enviadas deste navegador.
Para retirar alterações de afinação pendentes no LFS, prima
**Cancelar alterações à afinação** e depois **Confirmar cancelamento**. Esta ação
também cancela as alterações pendentes do piloto. Repõe a simetria e conserva as
instruções de combustível e desgaste. Verifique a opção de reparação em F12.
Revogar a autorização mantém no jogo as ordens já enviadas.

Em **Piloto**, consulte **Última paragem** mesmo sem permissão para F12.
Quando o LFS confirma o fim da paragem, aparece o tempo parado. Se houver dados
do serviço, verá também o número da paragem, as voltas concluídas, os pneus
montados ou mantidos em cada roda, o reabastecimento, as reparações e os ajustes.
Um traço indica um composto desconhecido. Se o Observador registar a saída das
boxes, pode guardar a autonomia à saída e a margem estimada na meta. Após
reabastecer pode ser necessária outra passagem pela meta para calcular a margem.

### 12.8. Partilhar com outros dispositivos

A página abre-se neste PC. Outros dispositivos abrem-na pela sua rede local
ou, com uma ligação privada, pela Internet.

#### Partilhar a página

O acesso a partir de outros dispositivos começa desativado. Para convidar alguém
de fora da rede, use [Partilhar pela Internet](#partilhar-pela-internet). Para
outro dispositivo da rede local siga os passos abaixo. O Studio mantém a escolha
ao reiniciar.

1. Ligue os dois dispositivos à mesma rede de confiança e marque
   **Permitir acesso pela minha rede local**. O Windows pode pedir autorização.
2. Clique em **Copiar endereço** e abra o link no outro dispositivo. Se houver
   vários, **Copiar endereços** copia um por linha. Escolha o endereço da rede
   comum. O endereço `127.0.0.1` só funciona no computador que disponibiliza a
   página.

A página local usa HTTP sem palavra-passe. Ao ativar o acesso local, qualquer
dispositivo que consiga chegar ao endereço e à porta pode consultar a sessão,
incluindo a telemetria e as voltas do piloto em **Engenheiro de pista**. O
código de vídeo protege apenas a transmissão. O Studio tenta usar a
porta 8765. Se estiver
ocupada, escolhe outra e inclui-a no endereço. Copie novamente o link se este
mudar.

Para limitar o acesso a este PC, desmarque o acesso pela rede local e encerre os
convites pela Internet. Para fechar a página a todos, desmarque
**Ativar página do Observador**.

#### Partilhar pela Internet

O mesmo link privado permite ligar dois navegadores em simultâneo, tanto em
**Espectador** como em **Engenheiro de pista**. O anfitrião autoriza cada
navegador separadamente. De início, ambos têm acesso apenas para consulta. Em
cada dispositivo, pode marcar até quatro pilotos e seguir um carro no mapa
independentemente da câmara do LFS.

1. No PC Windows onde joga, abra **Observador** e marque
   **Ativar página do Observador**. Deixe
   **Permitir acesso pela minha rede local** desmarcado. Se estiver a partilhar
   vídeo na rede local, clique primeiro em **Parar vídeo**.
2. Escolha **Espectador** para partilhar os tempos públicos. Mesmo que comece a
   conduzir, o link de espectador nunca dá acesso à telemetria privada. Para
   partilhar também os dados do combustível, dos pneus e dos comandos, inicie a
   captura e escolha [**Engenheiro de pista**](#engenheiro-de-pista) assim que o
   Studio identificar o piloto local. Se ainda estiver na garagem, use a opção do
   passo 4.
3. Abra **Partilhar pela Internet**. No PC do jogo, use a versão estável oficial
   mais recente do `cloudflared` para Windows. Se o Studio não a encontrar,
   clique em **Obter cloudflared** para abrir a página de transferência. Guarde o
   ficheiro num disco local. Clique em **Escolher cloudflared.exe** e selecione
   `cloudflared.exe` ou `cloudflared-windows-amd64.exe`.
4. Para associar o navegador ainda na garagem, marque
   **Convidar o meu engenheiro antes de entrar em pista**. Esta opção aparece
   com a captura ativa e o InSim ligado, enquanto o LFS ainda não o tiver
   identificado como piloto local. O engenheiro pode ficar à espera mesmo que já
   haja outros carros em pista. Para transmitir a imagem, marque
   **Incluir vídeo do jogo em direto**. Para incluir o áudio, marque
   **Som do LFS**. O convidado verá tudo o que aparecer na janela do LFS,
   incluindo os menus e o chat. Para decidir já o que o convidado poderá fazer,
   marque **Permitir ao convidado escolher o piloto e a câmara do LFS** ou, para
   um engenheiro, **Permitir a este engenheiro gerir as minhas paragens (F12)**.
   O primeiro dispositivo que autorizar recebe essa permissão assim que o LFS o
   permitir.
5. Clique em **Criar link privado**. O *passo 1* mostra o tempo decorrido. O
   Studio aguarda até dois minutos pela ligação e até quinze minutos para que a
   Cloudflare publique o endereço no DNS. Pode cancelar a espera. Quando o
   endereço estiver disponível, aparece no *passo 2*. Clique em
   **Copiar link privado** e envie o link por mensagem privada, por exemplo no
   Discord ou no Telegram. O link expira se não associar um navegador no prazo de
   10 minutos.
6. O convidado abre o link e clica em *Pedir acesso*. O navegador mostra um
   código de seis algarismos. Peça ao convidado que mantenha a página aberta e
   lhe comunique o código por telefone ou através de uma conversa privada de
   confiança.
7. No PC do jogo, o *passo 3* indica que há um pedido de acesso. Introduza os
   seis algarismos nesse campo e clique em **Autorizar** antes de terminar a
   contagem decrescente. O código expira ao fim de dois minutos ou quando o link
   expirar, consoante o que ocorrer primeiro. Se o link continuar ativo, o
   convidado pode clicar em *Pedir outro código*. Se a ligação cair logo após a
   autorização, o navegador verifica primeiro se já tem acesso. Autorize apenas o
   código que o convidado lhe comunicar. O código de vídeo apresentado pelo
   Studio para a rede local é independente.
8. Para ligar um segundo navegador, por exemplo o do telemóvel além do PC,
   aguarde que o primeiro estabeleça ligação. Clique em **Adicionar dispositivo**
   no Studio. O mesmo link privado aceita um segundo navegador durante 10
   minutos. Se já tinha a página aberta, recarregue-a. Repita os passos 6 e 7 com
   o código do segundo navegador, mesmo que ambos usem o mesmo endereço IP. O
   Studio apresenta **Dispositivo 1** e **Dispositivo 2** pela ordem de
   autorização.
9. Se incluiu vídeo, clique em **Ver em direto** no separador **Sessão** de cada
   navegador. O Studio começa a captar a janela do jogo quando o primeiro
   convidado se liga. O leitor começa sem som. Se houver áudio do jogo, clique
   em **Ativar som**. O vídeo remoto é transmitido em direto, sem pausa nem
   possibilidade de recuar.

Pela Internet, ambos os modos tentam transmitir até 1920 × 1080 a 30 fps. O
Studio mantém as proporções da imagem e não amplia janelas pequenas. Pode
[verificar a qualidade no leitor](#usar-o-leitor).

Cada navegador guarda o seu próprio cookie de sessão. Não precisa de criar uma
conta. A autorização mantém-se ao recarregar ou fechar um separador. Pode voltar
a abrir o link nesse navegador enquanto o cookie se mantiver. Se estiver a ver o
vídeo e recarregar de imediato o mesmo separador, o Observador tenta retomar a
reprodução sem som enquanto o navegador estiver autorizado. Se necessário, clique
de novo em **Ver em direto**.

*Deixar um engenheiro ver as suas voltas.* Em **Engenheiro de pista**, marque
**Permitir a este engenheiro ver as minhas voltas** na linha do dispositivo
autorizado para dar a esse navegador a vista
[Voltas](#126-voltas-da-sessão). Cada dispositivo tem a sua caixa.
Desmarque-a para lhe retirar as voltas.

*Entre corridas.* O engenheiro mantém a ligação quando entra nas boxes, a corrida
recomeça ou a sessão muda. Se a captura não conseguir confirmar a identidade do
piloto local, aparece **A aguardar o piloto** no lugar dos dados privados. Assim
que o LFS voltar a identificá-lo, os novos dados aparecem automaticamente.

*Trocas de piloto.* Enquanto outro piloto estiver ao volante do seu carro, o
engenheiro remoto só vê a cronometragem pública. Os comandos ficam desativados e
o vídeo entra em pausa. Se havia uma transmissão em curso, o navegador tenta
retomá-la quando regressar ao volante. O
[controlo das boxes](#próxima-paragem-f12) tem uma autorização própria.

*Terminar o acesso.* Clique em **Desligar** na linha de um dispositivo no Studio
para retirar o acesso a esse navegador. O convidado também pode clicar em
**Desligar** no navegador e confirmar. O outro navegador mantém a ligação. Quando
o último dispositivo se desliga, a sessão partilhada termina. **Parar partilha**
no Studio termina o acesso de todos. O link também deixa de funcionar se alterar
manualmente o modo ou o acesso à rede, desativar a página do Observador, sair do
Studio ou perder a ligação ao túnel. Para alterar as permissões de vídeo, crie
outro link.

A página, a imagem do seu cabeçalho, a imagem do circuito, os dados da sessão,
a telemetria e as voltas que decidir partilhar, os comandos de câmara
autorizados e os dados necessários para estabelecer a ligação de vídeo passam
pela Cloudflare. O serviço temporário Quick
Tunnel destina-se a testes e não garante disponibilidade. Partilhe apenas os
dados que aceita enviar através desse serviço.

Os dois convidados partilham uma única captura do Windows. O PC do jogo codifica
e envia uma transmissão WebRTC independente para cada um. Verifique se tem
largura de banda de envio suficiente para as duas. O vídeo e o áudio opcional
chegam diretamente a cada dispositivo, sem passar pelo túnel. O servidor STUN da
Cloudflare ajuda cada dispositivo a identificar o seu endereço público. O
anfitrião e cada convidado podem ver o IP público um do outro. Não há servidor
intermédio de retransmissão. O IPv4 público de cada convidado tem de coincidir
com o que usa para abrir a página. O uso de IPv6, uma VPN, uma NAT restritiva ou
o bloqueio de UDP podem impedir a transmissão de vídeo. Se falhar apenas o
vídeo, continuam disponíveis os tempos, o mapa, as fichas dos pilotos e a
telemetria partilhada.

Quando o vídeo falha, a página diz onde: o navegador do convidado não deu um
endereço IPv4 público que o anfitrião possa verificar; o PC do anfitrião não
encontrou um endereço público ou não conseguiu capturar a janela do LFS; a
rede do anfitrião usa uma porta pública diferente para cada destino; não
houve caminho direto entre as duas redes; ou a ligação perdeu-se depois de
começar. O Studio anota a mesma causa no seu registo, sem endereços.

### 12.9. Vídeo

A página pode mostrar a imagem do jogo. O Studio captura a janela do LFS, ou
o navegador do PC do LFS partilha-a.

#### Transmissão no PC do LFS

Para ver a transmissão em direto no Windows, use **Partilhar vídeo do LFS** no
Studio. O instalador para Windows inclui os componentes de vídeo. Se executar o
Studio a partir do código-fonte no Windows, instale-os com
`pip install -e ".[studio,video]"`. Para rever uma ação recente durante uma
sessão em direto, use o
[seletor de janelas do navegador](#escolher-a-janela-no-navegador).

Deixe uma só janela do LFS aberta, sem a minimizar e com a imagem em movimento.
Para jogar em ecrã inteiro, use o modo sem margens. O modo exclusivo pode deixar
a imagem a preto. Se estiver a conduzir, escolha o cockpit no LFS. Ao partilhar
vídeo de espectador a partir do Studio, o modo **Auto** é ativado. Em
**Engenheiro de pista** vê a mesma janela que o piloto.

#### Partilhar vídeo em direto

Estes passos usam o código de vídeo local. Para fazer um convite privado pela
Internet, consulte [Partilhar pela Internet](#partilhar-pela-internet).

1. Ative a página do Observador. Se for usar um telemóvel, um tablet ou outro
   computador, [ative o acesso pela rede local](#partilhar-a-página) numa rede de
   confiança. A página e os pedidos de ligação usam HTTP sem cifragem. Para ver o
   vídeo no PC do LFS, deixe o acesso pela rede desativado.
2. No PC do jogo, abra **Observador** → **Vídeo e áudio** no Studio. O vídeo e
   o som vêm desativados. Marque **Som do LFS** se quiser incluir o áudio e
   clique em **Partilhar vídeo do LFS**. Só pode iniciar a transmissão neste
   computador. O Studio mostra um código de seis algarismos que só pode usar
   uma vez.
3. Escolha um navegador compatível com WebRTC. No PC do LFS, clique em
   **Abrir no navegador** para usar o endereço `127.0.0.1`. Se o acesso pela
   rede local estiver desativado, o vídeo liga-se sozinho. Noutro dispositivo,
   abra o endereço normal da rede indicado pelo Studio.
4. Procure o leitor em **Sessão**. Se ainda não estiver ligado, introduza o
   código e clique em **Ligar**. Tem cinco minutos para estabelecer a ligação
   inicial. Esse prazo não limita a duração da transmissão. O leitor começa sem
   som. Clique em **Ativar som** para ouvir o jogo.

Se recarregar o mesmo separador no dispositivo recetor em menos de 15 segundos, o
Observador tenta restabelecer a ligação ao Studio. O vídeo pode demorar alguns
instantes a voltar e começa sem som. Só é possível recuperar uma ligação já
estabelecida. O código continua a ser de utilização única. Clicar em
**Parar vídeo** ou mudar de modo cancela a tentativa de restabelecer a ligação.

Se a cronometragem falhar mas o vídeo continuar a chegar, a imagem mantém-se. Se
o navegador perder brevemente a comunicação com o Studio, deixe o separador
aberto enquanto tenta recuperar a ligação.

Para consultar os tempos não precisa de código. Peça outro código para ver o
vídeo noutro separador ou dispositivo, se o anterior expirar ou se a ligação
não for recuperada. Se ainda estiver a transmitir, clique em **Parar vídeo**
no Studio. Volte a clicar em **Partilhar vídeo do LFS**. Após cinco códigos
errados, o leitor pede para aguardar 30 segundos.

O Studio só inicia a captura de imagem do Windows quando o espectador se liga.
Capta a janela do jogo associada a `LFS.exe`. O ambiente de trabalho, as
restantes janelas, o microfone e a câmara Web ficam de fora. O navegador que
recebe o vídeo não precisa de autorização para partilhar o ecrã. O código não dá
acesso ao controlo da câmara. Nesta ligação local, o WebRTC envia a transmissão
em direto para um único dispositivo. Em ambos os modos, o Studio tenta transmitir
até 1920 × 1080 a 30 fps. Mantém as proporções da imagem sem ampliar janelas
pequenas. Se o PC demorar demasiado a codificar o vídeo, o Studio pode baixar
para 720p e voltar a tentar a resolução original quando o desempenho melhorar.
Esta modalidade não guarda imagens para rever, nem sequer no PC do LFS.

A partir da compilação 20348 do Windows, **Som do LFS** capta apenas o áudio do
jogo. Se faltar a faixa de áudio, o leitor indica **Sem som** e o vídeo continua
em silêncio. Para acrescentar som a uma transmissão em curso, pare o vídeo,
marque **Som do LFS** no Studio e gere outro código. Se aparecer
**Som interrompido**, deixe o vídeo a correr. O leitor retoma o áudio assim que a
faixa voltar a estar disponível e mantém a opção de silêncio que escolheu.
**Silenciar** e **Ativar som** só afetam o leitor. O piloto continua a ouvir o
LFS. Se o jogo ficar sem som ao mudar de janela, ative o som em segundo plano nas
opções do LFS (*Sound when window is inactive*). O Observador não altera o
misturador do Windows nem grava vídeo ou áudio no disco.

Se notar uma quebra de desempenho, clique em **Parar vídeo** no Studio. Esta
opção cancela o código pendente ou termina a transmissão e liberta a janela do
jogo. A cronometragem e a telemetria continuam ativas. Mudar entre
**Engenheiro de pista** e **Espectador** também interrompe o vídeo. Se vir os
tempos mas o vídeo não ligar, confirme que o navegador suporta WebRTC e que a
rede permite a comunicação entre dispositivos. Experimente um novo código.

#### Escolher a janela no navegador

1. Deixe o vídeo do Studio desativado. Se for usar outro dispositivo, ative o
   acesso pela rede antes de abrir o navegador. No PC do LFS, abra no Chrome ou
   no Edge o endereço `http://127.0.0.1` com a porta indicada pelo Studio.
2. No [leitor](#usar-o-leitor), marque **Som do LFS** se quiser ouvir o jogo e
   clique em **Mostrar janela do LFS**. Selecione a janela do jogo sempre que lhe
   for pedido, incluindo ao recarregar a página no PC do LFS. O leitor rejeita
   ecrãs e separadores. Se o navegador o permitir, partilhe apenas o som da
   aplicação. Se aparecer **Sem som**, volte a selecionar a janela e verifique se
   o navegador permite partilhar o respetivo som. O Observador rejeita o áudio do
   sistema e as faixas sem identificação.
3. Confirme que vê a janela certa. Para enviar a transmissão para outro
   dispositivo, clique em **Partilhar vídeo** ou **Partilhar vídeo e som**. Abra
   o endereço normal da rede no outro dispositivo, introduza o novo código no
   mesmo separador e clique em **Ligar**. O leitor começa sem som e mostra a
   transmissão em direto mesmo que esteja a rever uma ação anterior no PC.
4. Clique em **Parar partilha** para terminar a transmissão e manter a imagem
   local. Clicar em **Parar vídeo** no navegador do PC do LFS também fecha a
   vista local.

O seletor de janelas do navegador pede até 1920 × 1080 a 30 fps em ambos os
modos. **Engenheiro de pista** mantém a transmissão em direto, sem repetições nem
controlos de câmara. O leitor local começa sem som mesmo que inclua o áudio para
um colega. Em **Monitor**, o áudio acompanha o vídeo também em diferido. Se
ouvir eco, clique em **Silenciar** no navegador do PC do LFS. Cada leitor tem o
seu próprio controlo de som.

#### Usar o leitor

Se o anfitrião partilhar vídeo pela Internet, clique em **Ver em direto**. Pode
mudar de vista no Observador sem interromper a ligação ou a transmissão. Nos
navegadores compatíveis, pode deslizar o dedo para baixo em qualquer zona do
Observador sem recarregar a página por engano. Para a recarregar, use o menu do
navegador.

Pode verificar a qualidade no dispositivo que recebe o vídeo, tanto na rede local
como pela Internet. Em **Espectador**, clique em **Ampliar**. Em
**Engenheiro de pista**, abra **Piloto**. O leitor indica a resolução
recebida e, se o navegador o permitir, após alguns segundos mostra também os fps
aproximados. A resolução e o número de fotogramas por segundo podem diminuir
consoante a janela de origem, o equipamento, o navegador, o codificador e a rede.

Em **Engenheiro de pista**, o leitor está disponível em **Sessão** e em
**Piloto**; **Voltas** não o mostra. Abra **Piloto** para ver a imagem em
direto ampliada junto da telemetria do
[painel do piloto](#123-painel-do-piloto-observado). Vê a mesma janela do
LFS que o piloto, sem controlos de câmara. A seleção de pilotos nas fichas
ou no mapa não altera essa imagem. Pode passar diretamente para
**Ecrã inteiro** em qualquer das duas. Aí o seu painel tem o título
**Vista do piloto**, e **Monitor** para um espectador.

Clique em **Ecrã inteiro** no leitor ou faça duplo clique na imagem. Se o
navegador não permitir o ecrã inteiro, o leitor ocupa toda a janela. Toque na
imagem ou mova o ponteiro para ver os comandos. Clique em
**Sair do ecrã inteiro** ou prima Esc para voltar. Só o navegador autorizado a
mudar de câmara mostra os respetivos comandos.

O Observador recorta a moldura da janela quando reconhece a área do jogo. O
overlay do Race Engineer usa janelas independentes e só o piloto o vê. Os
elementos que o próprio LFS desenha no jogo, como o painel F9, continuam
visíveis.

### 12.10. Monitor, Realização e grafismos

No modo espectador, a imagem é o monitor de uma transmissão. **Realização**
escolhe o carro e a vista que o LFS mostra a todos, e **Grafismos** coloca
os grafismos sobre a imagem.

#### Monitor

Em **Espectador**, inicie e veja o vídeo em **Sessão**. Clique em **Ampliar** no
leitor compacto para abrir **Monitor** com os controlos de reprodução
disponíveis. Os pilotos que marcou continuam por baixo da imagem. Clique em
**Voltar** para regressar à vista anterior sem mudar de transmissão. Ampliar o
leitor mantém as mesmas permissões de câmara e de repetição.

Em **Monitor**, a [classificação](#122-acompanhar-a-sessão) fica ao lado ou
por baixo do vídeo, sem tapar a imagem. Se os controlos de câmara estiverem
abertos, clique em **Classificação** para voltar à tabela.

A imagem aparece dentro de um monitor plano, que desaparece em ecrã inteiro.
A moldura respeita as proporções do jogo.

#### Grafismos

O Observador não desenha nada sobre a imagem do LFS, a não ser que prima
**Grafismos** em **Monitor**: são os de uma transmissão desportiva. O botão
ao lado, **Escolher grafismos**, tem uma caixa para cada um dos três, e o
que desmarcar fica oculto até voltar a marcá-lo:

- **Classificação**: a classificação, em cima à esquerda, com a diferença
  para o líder em corrida e a melhor volta em treino e qualificação. Tem dez
  linhas, e um carro em câmara mais atrás é mostrado entre os seus dois
  vizinhos.
- **Em imagem**: o piloto em câmara, em baixo à esquerda, com a posição e a
  melhor volta e, quando está a menos de um segundo de outro carro, a luta e
  a diferença.
- **Luta**: de novo a luta e a diferença, em baixo à direita, com os dois
  nomes.

Os grafismos são do seu navegador, que guarda a escolha; seguem os tempos da
imagem, também em diferido, e não são desenhados numa imagem demasiado
pequena para os ler nem no vídeo do engenheiro.

#### Realização

**Realização** tem as quatro vistas do LFS e, por baixo, a fila **Planos**:
**Frontal**, **Lateral**, **Rasante** e **Pista**. **Auto** escolhe sozinho
o carro e a vista, e diz porquê. [Realização](#109-realização) descreve cada
controlo.

*Escolher a vista no Studio.* Em **Observador → Espectador**, ative a página
e pare a captura. Quando o InSim confirmar que é espectador ou está a ver
uma repetição multijogador, use **Realização** no Studio para escolher um
piloto e uma das vistas **TV**, **Cockpit**, **Perseguição** ou **Aérea**,
ou um dos **Planos**. Abrir o Observador mantém a vista atual. Pode
controlar a câmara sem abrir o painel flutuante do overlay nem autorizar um
navegador, mesmo durante uma partilha pela Internet. O jogo e as duas
transmissões mostram a mesma imagem. As fichas e **Seguir no mapa**
continuam independentes. O modo **Engenheiro de pista** não permite
controlar a câmara.

O botão **Realização** está no topo da página. Abre os comandos num painel sobre
a página em uso, abaixo da imagem para que veja cada corte. Arraste o painel
pelo título e ele voltará a abrir onde o deixou. Quando é o Studio a abrir a
página, o painel já está aberto, a não ser que o tenha deixado fechado. Num
telemóvel abre junto à margem inferior. O **Monitor** acopla o mesmo painel com
o seu próprio botão. Um cadeado no botão indica que esse navegador não tem
autorização. Clique nele para ver como a obter.

Quando o Studio recebe a confirmação de que alguém está a ver o vídeo nativo de
**Espectador**, começa a alternar entre F9 e F10 no LFS. Tem de estar como
espectador no jogo ou a ver uma repetição multijogador em curso. O código de
ligação por si só, a captura manual de uma janela no navegador e o modo
**Engenheiro de pista** não ativam esta função. O LFS mantém os seus próprios nomes,
tempos e posições.

Use **Painel do LFS** na [Realização](#109-realização), no Studio ou num
navegador com autorização de controlo neste PC ou na rede local. Os convidados
pela Internet veem o resultado. Se mudar de painel no jogo, o Studio cede-lhe o
controlo. Para o devolver ao Studio, selecione um botão. No fim da transmissão,
o Studio tenta repor o painel anterior se ainda estiver na mesma sessão e o LFS
confirmar a alteração. Se desconhecer o painel inicial, fecha o que abriu.

#### Partilhar o controlo da câmara

Siga estes passos para dar o controlo a alguém neste PC ou na rede local. Para um
convidado pela Internet, use a
[autorização específica do Studio](#partilhar-pela-internet).

1. Pare a captura e ative a página em modo **Espectador**. O painel flutuante
   [Realização](#109-realização) é opcional. Se for usar outro dispositivo,
   permita primeiro o acesso pela rede local.
2. Neste PC, clique em **Abrir no navegador**. A página abre com os controlos
   prontos e o Studio marca **Permitir controlo da câmara**. Para um operador da
   rede local, marque essa opção, use **Copiar link de controlo** e mantenha o
   link em privado.

Quem tiver o link de controlo pode abrir **Realização** no navegador e usar
os [respetivos controlos](#109-realização), incluindo as vistas e os
**Planos**, as setas ↑ e ↓ para percorrer a classificação, **Ver**, **Auto**
e **Painel do LFS**. Numa MPR também pode pausar, recuar ou avançar a
repetição no LFS. Para passar diretamente a um piloto, abra o
[menu](#seguir-um-carro-no-mapa) desse piloto e escolha **Focar no LFS**. Só
é possível pedir as pinturas dos carros no painel do ambiente de trabalho. A
página usa HTTP sem cifragem. Use uma rede de confiança e mantenha o link em
privado. Para revogar o acesso, desmarque **Permitir controlo da câmara**,
desative a página, feche o painel flutuante se estiver aberto ou saia do
Studio. Os links de controlo anteriores também expiram ao iniciar a captura
e ao iniciar ou terminar uma partilha pela Internet. Durante a partilha,
clique em **Abrir no navegador** para realizar a partir deste PC quando o
LFS permitir mudar de câmara. Se ceder o controlo a um convidado pela
Internet, o link local perde a validade. Para o recuperar, retire a
autorização ao convidado e volte a clicar em **Abrir no navegador**.

Se também abriu o painel flutuante, pode marcar **Ocultar controlos flutuantes**
no Studio depois de autorizar o controlo. Quando retirar a autorização, o painel
volta ao estado de visibilidade anterior.

*Permitir que um convidado escolha a vista.* Esta autorização é opcional e só
vale para o convite de **Espectador** em curso.

1. Quando o InSim permitir mudar de câmara, marque
   **Permitir ao convidado escolher o piloto e a câmara do LFS** na linha do
   dispositivo autorizado no Studio. Se o fez antes de criar o link, o primeiro
   dispositivo já tem essa permissão. Não precisa de enviar outro link.
2. Na página do convidado desaparece o cadeado do botão **Realização**. O
   convidado abre o painel e escolhe o piloto e a vista. A mudança reflete-se no
   jogo e em todas as transmissões.
3. Só um convidado de cada vez pode controlar a câmara. Para transferir o
   controlo, marque a caixa do outro dispositivo. Os comandos desaparecem de
   imediato se desmarcar a caixa ou se o InSim deixar de permitir o controlo.
   Ambos os navegadores continuam com acesso à página e ao vídeo em curso.

O convidado ligado pela Internet não pode usar **Auto**, pausar, recuar ou
avançar numa repetição do LFS, nem pedir a transferência de pinturas dos
carros. Esse convidado tem as vistas e os quatro **Planos**, mas não
**Painel do LFS**, **Retirar esta câmara** nem **Recuperar todas**.

#### Rever a ação

*Sessão em direto no modo Espectador.* Com o seletor de janelas e um navegador
compatível no PC do LFS, pode rever até três minutos de vídeo guardados em
memória. A qualidade depende da imagem captada e da capacidade de gravação do
navegador. Pode pausar, retomar, saltar −10 ou +10 segundos ou arrastar a linha
temporal. **Câmara lenta**, ao lado desses botões, passa de 1× a ½×, a ¼× e
volta a 1×. Em direto, começa no instante mais recente e vai ficando para trás.
Fica sem som até voltar a 1×. O mapa, a classificação e as **Ações** acompanham
o vídeo local. O LFS e os outros espectadores continuam em direto. Clique em
**Em direto** ou **Voltar** para regressar à transmissão em direto e recuperar o
controlo da câmara. Se o momento em pausa deixar de estar disponível, o
navegador regressa automaticamente ao direto. O histórico de vídeo é limpo ao
mudar de sessão. Mesmo sem memória temporária, pode ver o direto.

*Repetição multijogador (MPR).* O link normal permite assistir sem interferir no
LFS. Com [autorização de operador local](#partilhar-o-controlo-da-câmara), a
linha temporal, a pausa e **Câmara lenta** atuam sobre a repetição aberta no
LFS. O mesmo acontece a partir do painel **Realização** do operador da sua rede
local. Quem está a assistir vê essa velocidade e o botão mostra a que o LFS
comunica. Se retirar essa autorização ou fechar o Studio, a repetição volta à
velocidade normal. Numa MPR não existe uma memória temporária independente de
três minutos.

Em **Monitor**, clique na indicação de tempo (↶) em **Ações**.
A reprodução começa cerca de cinco segundos antes da ação ou no primeiro
instante disponível. Numa MPR, o LFS salta para esse ponto e foca o piloto envolvido
se o conseguir identificar em pista. O seguimento no mapa e os pilotos
selecionados em A–D mantêm-se. Ao recuar numa transmissão em direto, vê
apenas o enquadramento gravado nesse momento.

[Voltar ao índice](#índice)

## 13. Mapa e altimetria

### 13.1. Mapa do circuito

No **Mapa do circuito**, as linhas contínuas mostram as trajetórias que
os carros percorreram nas voltas gravadas. Ative **Trajetória teórica**
para ver uma linha branca tracejada, calculada a partir da geometria do
circuito. A legenda e a escala de cores ficam por baixo do mapa. Uma barra
no interior do mapa indica a escala das distâncias.

A volta de referência é uma das voltas gravadas. Se fixou uma referência
para esse carro e circuito, essa volta aparece em primeiro lugar na
comparação, mesmo que a respetiva caixa esteja desmarcada. Caso contrário,
a referência é a primeira volta que selecionou. As etiquetas `L1`, `L2` e
seguintes indicam a ordem de comparação. Se selecionou várias voltas,
use **Volta gravada** para destacar uma delas sem mudar de referência.
O mapa também acompanha a volta escolhida em Análise.

Use + e − ou a roda do rato para ajustar o zoom e arraste o mapa para o
deslocar. Um ponto acompanha o cursor dos gráficos. Com a distância no eixo
horizontal, selecione uma curva em **Resumo** para ampliar esse troço no mapa.
Faça duplo clique ou prima **Ajustar** para voltar a ver todo o circuito.

#### 13.1.1. Colorir as voltas

Escolha o parâmetro em **Cor por**. Antes da primeira escolha, o mapa
mostra uma volta isolada na sua própria cor. Ao comparar duas voltas
com dados de posição em pista, destaca os troços onde ganha ou perde
tempo. O mapa memoriza a sua escolha e recorre a **Volta** se os
ficheiros não tiverem os dados necessários.

| Modo | Como interpretar |
| --- | --- |
| **Volta** | Cada trajetória tem a mesma cor que no gráfico. Amplie uma curva para distinguir as linhas sobrepostas. |
| **Tempo ganho / perdido** | O verde indica um ganho no troço, o vermelho uma perda e o cinzento um ritmo semelhante. Selecione outra volta para a comparar com a referência. Ambas precisam de dados de posição em pista. |
| **Velocidade** | O azul-escuro indica velocidades mais baixas e os tons claros velocidades mais altas. Consulte a escala em km/h. |
| **Acelerador / travão** | Verde ao acelerar, vermelho ao travar e cinzento com ambos os pedais soltos. A intensidade da cor indica até que ponto carregou no pedal. Se usar os dois ao mesmo tempo, o mapa mostra o que estiver mais pressionado nesse troço. |
| **Estado dos pneus** | Cada troço assume a cor do pneu em pior estado entre os quatro. O verde indica que ainda há margem de aderência, o amarelo que está perto do limite, o laranja que o ultrapassou e o vermelho que foi muito além dele. No [painel de aderência](#105-interpretar-a-aderência-por-roda), a cor depende do nível de cada pneu, pelo que o mesmo troço pode ter outra cor. |

Nos modos que representam um parâmetro, a volta em destaque aparece a
cores e as restantes em linhas cinzentas finas. A variação da diferença
de tempo é suavizada ao longo de cerca de 40 m e expressa em segundos por
100 m. Se se mantiver em `+0,30 s/100 m` durante 50 m, perde cerca de
0,15 s nesse troço. Pode ver um troço a verde mesmo que ainda esteja em
desvantagem no tempo acumulado.

#### 13.1.2. Camadas e calibração

**Camadas** memoriza os elementos que pretende ver. As opções sem dados
aparecem esbatidas. O Studio procura os ficheiros opcionais na pasta de
dados da aplicação (secção 16).

- **Imagem aérea** mostra a imagem calibrada por baixo das trajetórias,
  com 35 % de opacidade por predefinição. O Studio inclui uma de cada local
  do LFS. Regule a intensidade em **Opacidade**. Se a imagem estiver
  desalinhada, abra **Calibrar mapa…**. Pode deslocá-la em metros,
  alterar a escala e ativar **Inverter imagem na vertical**. A
  pré-visualização acompanha os ajustes. Ao guardar, aplica a calibração
  a esse local sem alterar as coordenadas das voltas gravadas.
- **Limites da pista** mostra as duas margens da pista e os acessos às
  boxes disponíveis. A Análise, o Observador e o overlay usam a mesma
  geometria para 95 traçados. A largura pode variar ao longo da volta e
  a linha de referência pode passar mais perto de uma margem do que da
  outra. Estes limites são indicativos. Não assinalam com precisão os
  corretores nem os limites de colisão.
  Na Análise, um ficheiro local do traçado tem prioridade sobre os
  limites incluídos. Para Blackwood GP, por exemplo, coloque uma cópia
  de `BL1.pth` na subpasta `smx` da pasta de dados.
- **Números das curvas** numera as curvas a partir da linha de meta. Os
  números aparecem do lado de fora das curvas e também em **Altimetria**.
  As mudanças de direção ligeiras podem ficar sem número.
- **Meta e setores** assinala a meta e o sentido de circulação a branco
  e todas as linhas de cronometragem intermédia disponíveis a cinzento-claro.
  Quando faltam parciais na captura, o mapa pode usar os pontos do
  traçado correspondente sem alterar os tempos da volta. Os mapas em
  direto usam os pontos de cronometragem da sessão comunicados pelo InSim.
- **Trajetória teórica** está inicialmente desativada. O cálculo usa
  as tabelas incluídas para esse traçado. A linha serve de orientação
  e não prevê qual será a volta mais rápida com o seu carro. Ativá-la
  não altera a comparação de tempos entre as voltas gravadas.

#### 13.1.3. Reproduzir a comparação

A barra por baixo do mapa permite reproduzir a volta de referência. Os
pontos das outras voltas avançam de acordo com o tempo de cada gravação.
Se todas as voltas partilharem uma posição em pista, a reprodução
sincroniza-as no primeiro ponto comum. Caso contrário, cada volta começa
no início do respetivo ficheiro.

- Inicie a reprodução, faça uma pausa ou arraste o cursor da barra para
  estudar um ponto. O cursor dos gráficos acompanha a volta de referência
  de acordo com o eixo ativo.
- Regule a velocidade entre 0,25× e 8×. Ative **Repetir** para regressar
  ao início no fim da volta.
- Saltar para o início ou para o fim coloca a reprodução em pausa.
  Parar a reprodução oculta o cursor. Alterar a seleção reinicia a
  reprodução.

### 13.2. Altimetria

**Altimetria** mostra a altitude em metros em função da posição em pista.
O gráfico apresenta um único perfil do circuito. Na falta de dados
geométricos, recorre a uma volta com dados de altitude e posição, se
existir. Um ponto assinala a posição do cursor dos gráficos.

- Os números na parte superior identificam as curvas do mapa. As linhas
  tracejadas assinalam a meta e as linhas a pontilhado os pontos de
  cronometragem intermédia.
- Os triângulos cor de laranja assinalam lombas onde, segundo o perfil,
  são visíveis menos de 60 m de pista. É uma estimativa com base na
  geometria do circuito.
- Use a roda do rato para ampliar e arraste para deslocar a vista.
  Faça duplo clique para voltar a ver o perfil completo.

Para acrescentar o terreno, coloque a malha `.smx` do local na subpasta
`smx` da pasta de dados (secção 16). Quando a geometria e a malha são
compatíveis, a faixa cinzenta mostra a altitude do terreno até 25 m da
pista. A faixa colorida distingue o asfalto, os corretores, as zonas de
escapatória e a relva. O eixo da direita mostra a inclinação transversal
da pista em graus. Pode consultar o perfil de altitude sem a malha.

[Voltar ao índice](#índice)

## 14. Menus e importação de repetições

### 14.1. Ficheiro

- **Abrir espaço de trabalho…** (<kbd>Ctrl</kbd>+<kbd>O</kbd>) muda a
  pasta de leitura e gravação das voltas.
- **Pastas de voltas…** mostra as
  [pastas onde as voltas são guardadas](#44-arrumar-as-voltas-em-pastas).
- **Atualizar capturas** (<kbd>F5</kbd>) volta a procurar ficheiros.
- **Limpar cache de voltas** elimina os cálculos guardados em cache e
  indica o espaço libertado. Os CSV originais ficam intactos. Ao abrir
  cada volta pela primeira vez, o Studio pode demorar mais algum tempo
  a recalcular os canais.
- **Importar RAF…** converte uma volta de uma repetição.
- **Sair** (<kbd>Ctrl</kbd>+<kbd>Q</kbd>) fecha o Studio.

Para importar uma volta de uma repetição do LFS, siga estes passos.

1. Inicie a reprodução. Durante a volta anterior à que pretende importar,
   prima <kbd>Esc</kbd> no LFS e selecione «Output lap data». Deixe
   decorrer a volta seguinte na íntegra, de meta a meta.
2. Copie o ficheiro RAF criado em `data\raf` para uma pasta fora do LFS.
   Conserve o original.
3. Em **Ficheiro → Importar RAF…**, selecione a cópia. Pode interromper a
   conversão com **Cancelar**. O Studio guarda a volta na pasta do seu circuito
   e do seu carro e identifica-a com **Importada**.

Uma volta em formato RAF não inclui sinais como o nível de combustível,
as temperaturas, as luzes do painel de instrumentos, o binário de direção
e o deslizamento das rodas. Se um gráfico depender desses sinais, a falta
de dados deve-se ao formato do ficheiro. Uma lacuna não equivale a zero.

### 14.2. Ver

**Ecrã inteiro** (<kbd>F11</kbd>) faz o Studio ocupar todo o ecrã, e a mesma
tecla repõe a janela. **Escolher voltas** abre a lista de voltas, tal como o
botão da barra superior. Use a opção de cada painel para o mostrar ou
ocultar. **Repor disposição** recupera a organização inicial dos painéis.
**Idioma** muda a língua da interface ao reiniciar o Studio. **Botão do
engenheiro** mostra ou oculta o acesso ao [seu próprio
assistente](#20-o-seu-próprio-assistente).

### 14.3. Personalização

Em **Personalização → Tema**, pode escolher entre treze temas.
O tema predefinido é **LFS Race Engineer**. Também pode escolher
**Aurora**, **Anos 90**, **Monolugar**, **Rali**, **Esmeralda**, **Néon**,
**Grafite**, **Carbono**, **Desenho técnico**, **Alta tensão**, **CESAV** ou
**LFS**, que usa o preto, o azul e o dourado do logótipo do jogo e as letras
do overlay. Em qualquer tema pode alternar entre **Escuro** e **Claro**. O
Studio aplica as alterações de imediato e guarda as suas escolhas.

O Observador adota o tema e o modo claro ou escuro do Studio sem que
seja preciso recarregar a página, e mostra no seu cabeçalho a imagem da
barra de menus. Os mapas e o vídeo são apresentados sem filtros.

Com **Tema personalizado** escolhe as suas próprias cores e tipos de letra.
Em **Personalização → Tema**, selecione **Editar tema personalizado…**,
escolha o tema de partida em **Baseado em** e defina o fundo, os painéis, a
barra de menus, o destaque e as três cores do texto, além dos tipos de letra
de títulos, texto e números. O Studio mostra cada alteração de imediato e
avisa quando um texto fica com pouco contraste. As cores com significado,
como as dos tempos mais rápidos ou mais lentos e dos avisos, mantêm o tom e
só ajustam a luminosidade. **Recomeçar a partir deste tema** repõe as cores
e os tipos de letra do tema escolhido. Com **Guardar ficheiro de tema…** e
**Abrir ficheiro de tema…** pode partilhar um tema. O ficheiro contém apenas
cores e nomes de tipos de letra. Os treze temas incluídos continuam
disponíveis. Ao escolher um, ou ao alternar entre **Escuro** e **Claro**, o
seu tema personalizado fica guardado para mais tarde. O Observador também
adota o seu tema personalizado.

Em **Imagem personalizada**, clique em **Escolher imagem…** para mostrar
a sua imagem na barra de menus. Use um ficheiro PNG, JPG ou WebP com
até 8 MB e 25 megapíxeis. O Studio guarda uma cópia reduzida no perfil
local. A imagem mantém-se quando muda de tema. Selecione **Sem imagem**
para a ocultar ou **Live for Speed** para repor o logótipo original. O
cabeçalho da página do Observador mostra a mesma imagem. Vê-a quem puder
abrir a página, incluindo os convidados pela Internet.

No Windows, o Studio reproduz um som breve ao iniciar. Para o desativar,
desmarque **Personalização → Som de arranque**.

### 14.4. Configurar LFS…

Clique em **Configurar LFS…** junto a **Personalização** para verificar a
ligação do InSim e copiar o comando do chat. Escolha **Piloto / Engenheiro**
para as definições de `cfg.txt` ou **Espectador** para acompanhar apenas
os tempos. Consulte [Ligação ao LFS](#2-ligação-ao-lfs).

**Definições de captura…** abre as [definições de gravação e reencaminhamento](#9-gravar-uma-sessão).

### 14.5. Ajuda

- **Guia de canais…** (<kbd>F1</kbd>) descreve os sinais, as unidades
  e a forma de interpretar os valores.
- **Manual do utilizador…** (<kbd>Shift</kbd>+<kbd>F1</kbd>) abre este manual.
- **Perguntar ao seu engenheiro…** abre o cartão do [seu próprio
  assistente](#20-o-seu-próprio-assistente).
- **Acerca de** apresenta a versão, os dados de compilação disponíveis e os
  endereços de Bitcoin e Ethereum para apoiar o projeto.

[Voltar ao índice](#índice)

## 15. Dados do carro

Alguns canais, como a transferência de carga, a utilização do atrito e
o equilíbrio do carro, precisam de dados sobre o veículo. Entre eles
estão a massa com o piloto, a distância entre eixos, as larguras das vias
dianteira e traseira, a altura do centro de gravidade, a distribuição de
peso, as rodas motrizes e a aderência dos pneus. Os gráficos dos sinais
enviados pelo LFS, a comparação de voltas e os setores funcionam sem
estes dados.

O Studio recebe os valores de quatro fontes, pela ordem abaixo. Cada fonte
substitui apenas os valores dos campos que fornece. Os restantes mantêm
os valores anteriores.

1. A tabela interna da aplicação inclui os 20 carros do LFS. À massa
   publicada em lfs.net soma-se um piloto de 70 kg. A geometria e a
   aderência são estimativas.
2. Uma cópia de `CAR_info.bin`. Prima <kbd>O</kbd> na garagem do LFS
   para exportar os dados do carro. Copie o ficheiro da pasta `data`
   do jogo para `%LOCALAPPDATA%\LFS Race Engineer\car_info`. Crie a pasta
   de destino se for necessário e mantenha o nome original do ficheiro.
3. O seu ficheiro `cars.json`, na pasta de dados (secção 16), onde pode
   indicar os valores que pretende usar para um determinado carro.
4. Uma calibração que mede a massa e a distribuição de peso com o carro
   parado em pista. Execute-a na linha de comandos
   (`lfs-telemetry calibrate`). O README do projeto descreve o procedimento.
   Esse comando vem com a instalação a partir do código-fonte, não com o
   instalador do Windows.

Se nenhuma destas fontes reconhecer o carro, por exemplo no caso de um
mod, o Studio usa os valores de um monolugar genérico até que adicione o
carro a `cars.json`, copie o ficheiro exportado para `car_info` ou faça a
calibração.

Ao comparar voltas de um carro que não conhece, comece pelos sinais
medidos, como a velocidade e a posição do pedal do travão. Até confirmar
os dados do carro, trate a transferência de carga e a utilização do
atrito como estimativas.

[Voltar ao índice](#índice)

## 16. Ficheiros e cópias de segurança

As capturas ficam no espaço de trabalho, em
[pastas por circuito, carro e série de voltas](#44-arrumar-as-voltas-em-pastas).
O espaço predefinido é `Documentos\LFS Race Engineer`. Os PNG e CSV dos gráficos
ficam no local que indicar ao exportá-los. Guarde os CSV de captura para voltar
a analisar ou partilhar uma volta completa.

Para localizar as definições no Windows, cole `%LOCALAPPDATA%\LFS Race Engineer`
na barra de endereços do Explorador de Ficheiros.

| Conteúdo | Localização nessa pasta |
| --- | --- |
| Definições da janela, do idioma, do aspeto, da captura e do overlay | `settings.ini` |
| Miniatura da imagem personalizada da barra de menus, se existir | `studio-header.png` |
| Última alteração do OutSim e do OutGauge por instalação, para a poder desfazer | `telemetry-*.json` |
| Últimas cinco versões de cada perfil do Crew Chief alterado pelo Studio | `crew-chief` |
| Vistas de telemetria guardadas | `workbooks` |
| Dados e calibrações dos seus carros | `cars.json` |
| Cópias dos dados dos carros exportados pelo LFS | `car_info` |
| Ficheiros de traçado e malhas de terreno opcionais | `smx` |
| Pasta antiga que o mapa já não utiliza | `knw` |
| Posição atribuída à imagem de cada circuito | `track_overlays.json` |
| Cache de voltas (pode eliminá-la em segurança) | `cache` |
| O que o Studio partilha com [o seu assistente](#203-o-que-convém-ter-em-conta), incluindo as últimas sessões | `assistant` |
| Registo da aplicação | `logs\studio.log` |
| Diagnóstico de encerramentos inesperados, quando disponível | `logs\studio-crash.log` |
| Registo da ligação do seu assistente | `logs\assistant.log` |
| Imagens de circuitos e tabelas de trajetórias personalizadas, opcionais | `tracks` e `racing_lines` |

Para transferir o trabalho, pare a captura, feche o Studio e copie o
espaço de trabalho e a pasta de dados. Inclua também os ficheiros
exportados para outros locais. Se mudar o caminho das capturas, abra a
nova pasta e volte a selecionar as voltas de referência que apontavam
para o caminho antigo.

Ao comunicar um problema, indique a versão que aparece em **Acerca de**,
a hora aproximada e os passos que levaram ao problema. Partilhe apenas o
excerto relevante do registo. Antes de o enviar, verifique se contém
nomes, caminhos pessoais ou endereços de rede.

[Voltar ao índice](#índice)

## 17. Três formas de trabalhar

### 17.1. Comparar duas voltas numa curva

1. Em **Capturas**, filtre por carro e circuito. Clique numa volta lançada
   sem incidentes e assinale a volta que pretende comparar. Verifique qual
   das duas tem a indicação **(ref)**.
2. Em **Resumo**, escolha uma curva onde a diferença de tempo varie e
   localize-a no [mapa](#13-mapa-e-altimetria). Compare o ponto de travagem,
   a velocidade perto do vértice e o momento em que volta a acelerar a fundo.
3. Observe como varia a diferença ao longo da curva. Se entrar com 0,30 s
   de atraso e sair com 0,10 s de atraso, ganhou 0,20 s nesse troço. Veja
   o efeito da velocidade de saída na reta seguinte.
4. Abra **Travões**, **Motor** ou **Equilíbrio do carro** com essa curva
   selecionada. Compare outra volta sem incidentes para ver se o padrão
   se repete. Exporte o gráfico em PNG para ilustrar a diferença ou em
   CSV para consultar os valores apresentados.

### 17.2. Analisar uma série longa de voltas

1. Selecione os ficheiros das voltas individuais de uma mesma série.
   Exclua o ficheiro da sessão e identifique as voltas afetadas por
   paragens, tráfego em pista ou interrupções.
2. Em **Série de voltas**, acompanhe a evolução dos tempos, do combustível
   e dos pneus. Sempre que possível, compare voltas com quantidades de
   combustível semelhantes. Abra **Setores** para localizar os troços
   onde a regularidade mudou.
3. Consulte **Pneus**, **Suspensão** e **Amortecedores** para identificar
   diferenças entre as rodas. Para comparar duas voltas específicas em
   **Amortecedores**, selecione essas duas em primeiro lugar.
4. Se precisar de um sinal que não conste das páginas de análise, abra
   **Canais de telemetria**, escolha **Vista em branco**, selecione o
   gráfico e assinale os canais. Guarde a vista para a próxima série
   de voltas.

### 17.3. Conduzir com os indicadores em direto

1. Em **Overlay**, veja a pré-visualização de uma camada, assinale a
   respetiva caixa, posicione a camada e bloqueie-a. Ative a página
   do **Observador** apenas se a quiser utilizar.
2. Para ver os dados sem gravar ficheiros CSV, selecione **Só overlay
   (sem gravar CSV)** antes de premir **● CAPTURAR**. Comece a conduzir
   e verifique se os indicadores de mudança e velocidade respondem.
   Para gravar a sessão, desmarque essa opção.
3. Quando terminar, prima **■ PARAR**. Se partilhou a página, termine
   a partilha no **Observador**. Confirme o modo de gravação antes da
   próxima série de voltas.

[Voltar ao índice](#índice)

## 18. Resolução de problemas

| Sintoma | Causa possível | O que fazer |
| --- | --- | --- |
| O indicador mantém-se âmbar | O Studio aguarda a ligação ou está a tentar restabelecê-la | Leia a mensagem junto ao indicador. Se lhe for pedido que ative o InSim, prima <kbd>T</kbd> no LFS e introduza o comando indicado (`/insim 29999` por predefinição). Confirme que a porta coincide com a **Porta do InSim** em **Definições de captura…**. |
| O indicador mantém-se cinzento com o LFS aberto | O Studio ainda não detetou o LFS | Prima <kbd>T</kbd> no LFS e introduza o comando apresentado em **Configurar LFS…**. |
| O indicador está vermelho, mas nada fica gravado | O carro ainda não se moveu, a câmara mostra uma vista exterior ou o LFS não está a enviar dados do OutSim e do OutGauge | Arranque na vista do piloto. Se continuar sem gravar, leia o **Registo da captura** e verifique as entradas de `cfg.txt` com o LFS fechado (secção 2.1). |
| A captura termina de imediato com um erro relativo a uma porta | Outra captura ou outro programa está a usar a porta | Feche o outro programa ou altere a porta em **Definições de captura…** e no LFS. |
| Faltam os canais das rodas e não é possível traçar a volta em função da distância | O LFS está a enviar o pacote básico do OutSim | Feche o LFS, confirme que `cfg.txt` contém `OutSim Opts 1ff` e grave outra volta. |
| As alterações a `cfg.txt` desapareceram | O LFS reescreveu o ficheiro ao sair | Feche o LFS antes de editar o ficheiro e repita os passos da secção 2.1. |
| Recuperar as definições anteriores do OutSim e do OutGauge | Quer reverter uma alteração | Feche o LFS. Na configuração automática selecione a mesma pasta e confirme **Desfazer**. Na manual reponha a cópia de segurança. |
| **● CAPTURAR** falha de imediato | Não tem permissão para escrever na pasta do espaço de trabalho | Selecione outra pasta em **Ficheiro → Abrir espaço de trabalho…**. |
| As janelas do overlay não aparecem sobre o LFS | O LFS está em modo de ecrã inteiro exclusivo | Consulte a [secção 10.4](#104-lfs-em-ecrã-inteiro). |
| O overlay mostra **SEM DADOS** | A captura parou ou deixaram de chegar amostras | Verifique o [indicador de ligação](#92-indicador-de-ligação) e o registo. Se a captura estiver parada, prima **● CAPTURAR**. |
| O mapa ou a camada de tráfego mostram **Referência de pista indisponível** | O Studio não reconhece esta configuração do circuito | Verifique o código do circuito. Tanto o [mapa em direto](#108-mapa-em-direto-e-cores) como a camada de tráfego precisam de uma referência para esse traçado. |
| Aparece **Posição em pista indisponível** | Existe uma referência do circuito, mas faltam posições válidas | Verifique a ligação ao InSim e confirme que o piloto está em pista. Na camada de tráfego, **Dados parciais** indica que faltam posições ou que algumas são aproximadas. |
| Falta a imagem ou a trajetória teórica no mapa de análise | A camada está desligada ou faltam dados do circuito: uma configuração aberta, como BL1X, não tem trajetória teórica | Abra **Camadas** e assinale-a. As trajetórias gravadas continuam visíveis. |
| A altimetria indica que o terreno está desativado | A malha está em falta ou não pode ser lida | Verifique o ficheiro `.smx` na pasta de dados (secção 13.2). O perfil de altitude continua disponível. |
| A transferência de carga ou a utilização do atrito parecem incorretas num mod | A aplicação não reconhece o carro | Consulte a secção 15. |
| O Studio fecha-se ao iniciar após uma atualização | A disposição guardada dos painéis pode ser incompatível | Verifique a versão e os [registos](#16-ficheiros-e-cópias-de-segurança). Conserve `settings.ini` e as suas gravações. |
| O Windows pede acesso à rede ao iniciar | O Observador pode estar a reativar uma página que ficou partilhada | Verifique o modo do [Observador](#12-o-separador-observador). Para consultar voltas gravadas, pode terminar a partilha da página. |
| A pasta parece vazia | Um filtro oculta os ficheiros, a pesquisa ainda está a decorrer ou abriu outra pasta | Limpe o filtro, verifique o caminho em **Capturas** e prima <kbd>F5</kbd>. Escolha a pasta dos ficheiros de captura. Os gráficos exportados não servem para carregar voltas. |
| A comparação usa outra volta | Há uma referência fixa para esse carro e circuito | Procure a estrela na lista e verifique a [referência](#4-selecionar-voltas-e-fixar-uma-referência). |
| O número de voltas varia de página para página | A referência pode estar fora da seleção e algumas voltas não contam para os melhores tempos | Verifique as caixas assinaladas, os tipos de ficheiro e o progresso do carregamento. |
| Há dados em direto, mas não há ficheiros CSV | Estava ativo o modo só de overlay | Pare a captura, desmarque **Só overlay (sem gravar CSV)** e reinicie a captura. As voltas anteriores não ficaram gravadas. |
| As luzes de **Bandeiras** não acendem | Não há bandeiras nesse momento ou a ligação InSim caiu | Selecione a camada para ver as duas luzes acesas na pré-visualização e verifique o [indicador de ligação](#92-indicador-de-ligação). |
| A página do Observador abre, mas os dados não se atualizam | A página está disponível, mas não há dados de cronometragem recentes | Verifique a ligação ao InSim. Se estiver a decorrer uma captura, confirme também que chegam amostras. Se estiver a usar outro ecrã, verifique ainda o endereço e a porta apresentados. |
| Faltam as diferenças por setor | Falta um tempo de setor ou as voltas não coincidem | Confirme a [referência da sessão](#124-comparar-setores-em-direto). Em corrida, espere que ambos os carros passem pelo mesmo ponto de cronometragem na mesma volta. |
| Desapareceram o tempo médio e a tendência de aderência | Uma paragem, uma troca de piloto ou uma falha nos dados interrompeu a sequência | Consulte a [telemetria do piloto](#123-painel-do-piloto-observado). A média requer três voltas cronometradas consecutivas e a tendência quatro voltas completas consecutivas. Depois de uma troca de piloto, as linhas dos pneus recomeçam. |
| Vejo os tempos, mas não o vídeo | O vídeo usa uma ligação própria | Na rede local, introduza no leitor o [código de vídeo](#partilhar-vídeo-em-direto) que o Studio apresenta. Se recebeu um [convite pela Internet](#partilhar-pela-internet) com vídeo, prima **Ver em direto**. Mantenha a janela do LFS aberta e visível. |
| O código é recusado | O código expirou ou corresponde ao outro tipo de ligação | Introduza o código de vídeo local no leitor. Numa ligação pela Internet, o anfitrião introduz no Studio o código do convidado. Se a contagem decrescente já terminou, peça outro código. |
| O mapa segue um piloto diferente do que aparece no vídeo | O mapa e a câmara do LFS são independentes | Use **Seguir no mapa** para alterar apenas o seu mapa. Escolher outro piloto na **Realização** afeta todas as pessoas que estão a ver o vídeo. |
| Não aparece **Próxima paragem** | Falta a autorização ou o carro não pode receber instruções nesse momento | Verifique no Studio [as permissões das boxes e o piloto ativo](#próxima-paragem-f12). Durante uma troca de piloto, aguarde até o piloto local voltar à pista com o mesmo carro. |
| **Pista** mostra um muro, uma rede ou uma árvore | O Studio coloca essas câmaras a partir do traçado e não pode saber o que há junto à pista | Enquanto essa câmara está no ar, prima **Retirar esta câmara**. As vizinhas cobrem o seu troço, e **Recuperar todas** devolve-a. |
| **Pista** aparece esbatido | O circuito não tem tabela de traçado: configuração aberta ou volta muito curta | Use **Frontal**, **Lateral** ou **Rasante**, que não precisam do traçado. |
| Não há botão **Grafismos** em **Monitor** | Os grafismos ficam sobre o vídeo, e a página do engenheiro não os tem | Inicie o vídeo em modo espectador; o botão aparece com a imagem. |
| O seu assistente não vê as suas voltas | Não voltou a ler as suas definições ou não tem autorização | Feche-o por completo, volte a abri-lo e comece uma conversa nova. O [cartão do engenheiro](#201-como-ligá-lo) diz o que falta. |

[Voltar ao índice](#índice)

## 19. Como interpretar os resultados

- O delta mede o tempo ganho ou perdido em relação a uma determinada
  volta. O estado dos pneus, o combustível, o tráfego em pista e a
  trajetória podem alterar o resultado. Compare várias voltas sem
  incidentes antes de tirar conclusões.
- A melhor volta teórica é a soma dos melhores tempos válidos de cada
  setor. Esses tempos podem ter sido obtidos em voltas diferentes.
  Use o total para identificar a margem de melhoria e verifique se
  consegue ligar a saída de um setor à entrada do seguinte.
- Os testes automáticos de ligação e de RV simulam o LFS e o SteamVR.
  No seu computador, o resultado também depende dos óculos de RV, do
  controlador e do modo de visualização. Consulte a [secção de RV](#11-duplicar-o-overlay-em-rv).
- A leitura dos dados do carro ainda não foi verificada com um ficheiro
  exportado diretamente pelo LFS.
- A trajetória teórica a tracejado segue as curvas mais suaves que cabem na
  pista com o carro inteiro lá dentro. Compare-a com as linhas contínuas das
  voltas que gravou. A melhor trajetória depende também do carro, dos pneus,
  do tráfego em pista e da curva seguinte.
- As imagens dos circuitos são as que os criadores do LFS publicam no seu
  fórum. Pertencem-lhes e ficam fora da licença desta aplicação.

[Voltar ao índice](#índice)

## 20. O seu próprio assistente

Se usa neste PC um assistente como o ChatGPT ou o Claude, ele pode ler as
suas voltas e corridas e revê-las consigo como faria um engenheiro de pista.
Pergunta-lhe na janela dele, por escrito ou por voz, e é aí que ele responde
com os seus números. Só lê quando lhe pergunta alguma coisa.

### 20.1. Como ligá-lo

1. Prima o botão redondo do engenheiro, em baixo à direita na janela, ou
   escolha **Ajuda → Perguntar ao seu engenheiro…**.
2. O cartão mostra os assistentes deste PC. Prima **Ligar** junto ao seu. O
   Studio acrescenta-se às definições desse assistente, deixa ao lado uma
   cópia das anteriores e não muda mais nada.
3. Faça o passo que o cartão ainda lhe pedir. Quase todos os assistentes só
   leem as definições ao abrir: feche o seu por completo, também com o botão
   direito no ícone junto ao relógio, e volte a abri-lo.

O Studio liga ChatGPT, Claude, Claude Code, Antigravity, GitHub Copilot, Grok
Build, LM Studio Bionic e LM Studio. Os dois últimos respondem com modelos
que correm no seu PC.

Para qualquer outro que aceite servidores MCP locais, prima **Ver como**
junto a **Outro assistente** e copie daí as definições. Alguns aceitam também
o [plugin](https://github.com/fermga/LFS-Race-Engineer/tree/main/plugin), que
faz o mesmo. Um assistente que chega de uma destas duas formas tem primeiro
de lhe pedir autorização. O botão acende em âmbar e o cartão diz quem a pede:
prima **Permitir** ou **Agora não**.

Um assistente aberto no navegador não consegue ler o que está no seu PC. O
mesmo acontece com as aplicações do Windows que não aceitam servidores
locais, como as do Gemini e do Microsoft Copilot.

### 20.2. Como perguntar-lhe

O cartão diz o que o assistente pode ler nesse momento: a volta e a curva que
estão no ecrã, a sessão em curso ou tudo o que gravou. Propõe três perguntas
habituais para esse momento, e também pode escrever a sua e premir
**Perguntar**. O assistente abre com a pergunta já escrita, e só falta
enviá-la. Se não for possível abri-lo assim, a pergunta é copiada para a
colar.

O cartão é apenas um atalho. Pode ir ao assistente e perguntar-lhe
diretamente, mesmo com o Studio fechado. Enquanto conduz, use a voz da
aplicação dele, se a tiver.

| Pergunte-lhe por | O que lê |
| --- | --- |
| Uma volta | Onde ganha e perde tempo face a outra, cada curva, os pneus, os travões, os amortecedores, o equilíbrio e qualquer canal |
| Uma série de voltas | O ritmo e a sua regularidade, o combustível, os pneus e as curvas onde perde tempo repetidamente |
| Tudo o que rodou | Tudo o que há na pasta das suas voltas, aberto ou não: circuitos, carros, melhores voltas e o seu progresso |
| A sessão em curso | Classificação, diferenças, combustível, pneus, paragens e o que aconteceu a cada piloto, com o Studio aberto e ligado ao LFS |
| Sessões anteriores | A classificação das últimas, as suas voltas e o que nelas aconteceu |
| O Studio | Como se faz alguma coisa, segundo este manual. Peça-lhe que mostre uma volta ou uma curva e ele abre-a no Studio |

Nas primeiras vezes que lê alguma coisa, o assistente pode pedir-lhe
autorização. Se vai falar com ele enquanto conduz, escolha aí que não volte a
perguntar.

### 20.3. O que convém ter em conta

- Lê, e a única coisa que pode mudar é o que o Studio tem no ecrã. Não pode
  mexer numa afinação, numa volta ou numa definição, nem pedir uma paragem,
  nem conduzir.
- O que lê chega à empresa desse assistente, como o resto da sua conversa com
  ele. Numa sessão com mais pilotos, isso inclui os nomes deles. Com um
  modelo que corre no seu PC, fica aí.
- Enquanto houver um assistente ligado, o Studio guarda neste PC o que acontece
  nas sessões que captura, com os nomes dos pilotos, para poder perguntar por
  elas mais tarde. Conserva as últimas nove e **Desligar** apaga-as.
- Pode enganar-se. Peça-lhe os números em que se baseia e confirme-os nos
  gráficos antes de mudar a sua condução ou a sua afinação.
- **Desligar** retira-lhe a autorização de imediato e apaga o Studio das
  definições dele. **Mudar de assistente** passa para outro.
- Ao atualizar o LFS Race Engineer, o instalador corta a ligação para
  substituir os ficheiros. Depois, volte a abrir o assistente.
- Se não quiser o botão no ecrã, desmarque **Ver → Botão do engenheiro**.
  **Ajuda → Perguntar ao seu engenheiro…** continua a abrir o cartão.

[Voltar ao índice](#índice)
