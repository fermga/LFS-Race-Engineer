# LFS Race Engineer · Manuel d’utilisation

Studio permet d’analyser des tours, d’enregistrer une session ou de suivre un
pilote en direct. Vous pouvez garder ce manuel ouvert à côté de la fenêtre
principale. Appuyez sur <kbd>Maj</kbd>+<kbd>F1</kbd> pour l’ouvrir et sur
<kbd>F1</kbd> pour consulter le guide des canaux. Les noms en gras correspondent
aux commandes de l’application.

F. Martinez Gamo (wuu sur LFS, naiqun sur CESAV) a créé LFS Race Engineer en s’inspirant de son expérience au sein de la communauté [CESAV](https://www.cesav.es/) et de l’équipe [BRM](https://www.cesav.es/index.php?pid=6&team=46).

[JaumeAC](https://www.cesav.es/index.php?pid=37&piloto=2859) (BRM) · Pilote d’essai et testeur de l’application

## Sommaire

| Tâche | Sections |
| --- | --- |
| Démarrage | [1. Installation](#1-installation-et-mises-à-jour) · [2. Connexion à LFS](#2-connexion-à-lfs) · [3. Fenêtre et raccourcis](#3-se-repérer-dans-studio) · [4. Sélection des tours](#4-choisir-les-tours-et-fixer-une-référence) |
| Comparaison | [5. Analyse et canaux](#5-analyse-et-canaux-de-télémétrie) · [6. Amortisseurs](#6-amortisseurs) · [7. Secteurs](#7-secteurs) · [8. Relais](#8-relais) |
| Direct | [9. Capture](#9-enregistrer-une-session) · [10. Overlay](#10-onglet-overlay) · [11. VR](#11-duplication-vr) · [12. Observateur](#12-onglet-observateur) |
| En piste | [Trafic et radar](#107-distinguer-les-rivaux-du-trafic) · [Carte en direct et couleurs](#108-carte-en-direct-et-couleurs) · [Panneau du pilote](#123-panneau-du-pilote-observé) · [Comparaison des secteurs](#124-comparer-les-secteurs-en-direct) · [Tours de la session](#126-tours-de-la-session) |
| Référence | [13. Carte et dénivelé](#13-carte-du-circuit-et-dénivelé) · [14. Menus et RAF](#14-menus-et-importation-de-replays) · [15. Données des voitures](#15-données-des-voitures) · [16. Fichiers et sauvegardes](#16-fichiers-et-sauvegardes) |
| Partage | [Partager la page](#partager-la-page) · [Partager la vidéo en direct](#partager-la-vidéo-en-direct) · [Partager sur Internet](#partager-sur-internet) · [Partager les commandes de caméra](#partager-les-commandes-de-caméra) · [Prochain arrêt (F12)](#prochain-arrêt-f12) · [Moniteur, Réalisation et habillage](#1210-moniteur-réalisation-et-habillage) · [Réalisation](#109-réalisation) |
| Assistant | [20. Votre propre assistant](#20-votre-propre-assistant) |
| Aide | [17. Exemples](#17-trois-exemples-pratiques) · [18. Dépannage](#18-dépannage) · [19. Limites](#19-interpréter-les-résultats) |

## 1. Installation et mises à jour

Le programme d’installation Windows inclut l’application et ses dépendances.
Il faut Windows 10 64 bits (version 1809) ou une version plus récente.
Pour recevoir les données en direct, utilisez LFS 0.8B ou une version plus
récente. Vous pouvez analyser des tours enregistrés même si LFS est fermé.

1. Téléchargez la dernière version avec le bouton du
   [site web](https://fermga.github.io/LFS-Race-Engineer/fr/). Vous pouvez aussi
   prendre `lfs-race-engineer-setup-x.y.z.exe` et son fichier `.sha256` dans les
   [versions du projet](https://github.com/fermga/LFS-Race-Engineer/releases), où
   se trouvent les précédentes. Le nom d’une compilation locale peut contenir un
   identifiant de commit abrégé. Consultez **Aide → À propos** pour comparer
   deux compilations portant le même numéro de version.
2. Le programme d’installation n’est pas signé. Vérifiez sa provenance avant de
   l’ouvrir. Dans PowerShell, exécutez `Get-FileHash .\file.exe -Algorithm SHA256`
   en indiquant le nom réel du fichier. Comparez le résultat à la somme de
   contrôle fournie pour cette compilation. Si les valeurs diffèrent, arrêtez et
   téléchargez une nouvelle copie.
3. Lancez l’installation pour votre compte ou pour tous les utilisateurs. La
   deuxième option nécessite des droits d’administrateur. Si vous installez
   pour votre seul compte, choisissez aussi le dossier de vos tours. Le
   programme montre comment ils y sont rangés. Vous pouvez ajouter un
   raccourci sur le bureau et proposer Studio pour ouvrir les fichiers CSV.
   Ouvrir un fichier de tour depuis l’Explorateur lance alors Studio avec ce
   tour sélectionné ; l’espace de travail ne change que si le fichier se
   trouve hors de celui en cours.
4. Ouvrez *LFS Race Engineer* dans le menu Démarrer ou avec le raccourci du
   bureau. Pour analyser des tours existants, passez à
   [Choisir les tours](#4-choisir-les-tours-et-fixer-une-référence). Pour
   enregistrer ou exploiter des données en direct, suivez les instructions de
   [Connexion à LFS](#2-connexion-à-lfs).

Avant toute mise à jour, arrêtez l’enregistrement et fermez Studio.
Installez la nouvelle version au même endroit. Si vos anciens panneaux
étaient empilés, la carte et le dénivelé s’ouvrent à droite après la mise à
jour. La fenêtre principale conserve sa taille et sa position, et le journal
de capture garde son état de visibilité. La page de l’installateur pour le
dossier des tours propose celui que vous utilisez déjà.

Si le programme d’installation signale d’autres fichiers dans le dossier,
choisissez un dossier vide ou celui de l’installation précédente de LFS Race
Engineer. La désinstallation préserve les enregistrements, le profil, les vues
enregistrées et les calibrages des voitures. Voir
[Fichiers et sauvegardes](#16-fichiers-et-sauvegardes).

[Retour au sommaire](#sommaire)

## 2. Connexion à LFS

Pour piloter ou suivre la voiture comme ingénieur, configurez OutSim et
OutGauge une seule fois. InSim doit être actif à chaque démarrage de LFS.
Pour le chronométrage seul, passez à [InSim](#22-insim-dans-lfs). Sous Windows,
vous pouvez aussi [lancer LFS en spectateur](#lancer-lfs-en-spectateur-sous-windows).

### 2.1. OutSim et OutGauge

Arrêtez la capture et fermez LFS. Au besoin, lancez le jeu une fois puis
fermez-le pour créer `cfg.txt`. Dans la barre de menus de Studio, ouvrez
**Configurer LFS… → Pilote / Ingénieur**. Dans **Paramètres de capture…**,
choisissez des ports UDP différents pour OutSim et OutGauge.

Sous Windows, avec LFS sur ce PC, **Automatique** est sélectionné par défaut.

1. Cliquez sur **Choisir le dossier de LFS…** et sélectionnez le dossier
   contenant `LFS.exe` et `cfg.txt`. Studio vérifie le fichier à votre
   demande. Au démarrage, il ne recherche pas d’installation.
2. Vérifiez les différences surlignées. Cliquez sur **Appliquer les
   changements** et confirmez. Studio modifie uniquement OutSim et OutGauge,
   utilise les ports actuels et bloque l’écriture en cas de conflit.
3. Une fois les réglages conformes, cliquez sur **Lancer LFS avec InSim**.
   Les options d’affichage du spectateur ne s’appliquent pas et vous pouvez
   ignorer la commande du chat.

Avant de lancer le jeu, dans **Mode d’affichage**, conservez **Selon LFS**
ou choisissez **Fenêtré** ou **Plein écran**. La capture et le partage
s’activent séparément.

Studio mémorise le dossier vérifié dans votre profil local. Avec les mêmes
ports, vous pouvez réutiliser ce bouton sans relire `cfg.txt`. Fermez LFS
et cliquez sur **Actualiser** pour vérifier à nouveau les réglages ou avant
d’annuler une modification.

Les changements persistent. Studio conserve uniquement les réglages concernés
dans votre profil local pour annuler la dernière modification par installation.
Fermez LFS, sélectionnez le même dossier, cliquez sur **Annuler les
changements** et confirmez.

Pour modifier le fichier vous-même, choisissez **Manuel**. Hors de Windows
ou si InSim est sur un autre PC, ces étapes s’affichent directement.
Sauvegardez `cfg.txt` et cliquez sur **Copier les lignes pour
cfg.txt**. Dans un éditeur de texte, remplacez uniquement les entrées OutSim
et OutGauge, gardez une ligne par réglage et enregistrez. Pour deux PC,
adaptez les deux adresses IP selon la section 2.3. `OutSim Opts 1ff` active les
canaux par roue, les commandes du pilote et la distance sur le tour.

Vérification facultative sur ce PC. Dans le fichier `cfg.txt` enregistré,
copiez uniquement les lignes OutSim et OutGauge et cliquez sur **Vérifier
les lignes copiées**. Studio les compare aux réglages actuels pour
`127.0.0.1` et signale les entrées manquantes, les doublons et les
valeurs différentes. Le texte n’est pas conservé.

### 2.2. InSim dans LFS

Si vous avez utilisé **Lancer LFS avec InSim** ou le
[lancement en spectateur](#lancer-lfs-en-spectateur-sous-windows), InSim est
déjà activé. À chaque démarrage manuel de LFS, ouvrez **Configurer LFS…** et
sélectionnez **Copier la commande InSim**. Dans LFS, appuyez sur <kbd>T</kbd>,
collez la commande (`/insim 29999` par défaut) et appuyez sur Entrée. Le voyant de
la barre de capture passe au vert quand Studio se connecte. N’inscrivez pas cette
commande dans `cfg.txt`.

Pour vérifier l’overlay, sélectionnez **Overlay seul (sans enregistrement CSV)**
dans **Paramètres de capture…**, appuyez sur **● CAPTURE** et roulez en vue
cockpit. Activez les indicateurs de rapport et de vitesse dans **Overlay**.

### 2.3. Ports

| Service | Port | Données transmises |
| --- | --- | --- |
| OutSim | 30000 (UDP) | Position, vitesse, accélération et, pour chaque roue, charge, glissement, suspension et température de l’air du pneu |
| OutGauge | 30001 (UDP) | Régime, rapport, carburant, voyants et position des pédales |
| InSim | 29999 (TCP) | Tours, intermédiaires, positions, drapeaux, arrêts aux stands, autres voitures |

Par défaut, LFS envoie les données à `127.0.0.1` sur cet ordinateur.
Dès que vous enregistrez les **Paramètres de capture…**, les ports
affichés dans **Configurer LFS…** se mettent à jour. Pour OutSim ou
OutGauge, répétez la section 2.1 avec les nouvelles lignes. Pour InSim,
utilisez la nouvelle commande à la section 2.2.

Si LFS tourne sur un autre ordinateur, définissez **Hôte InSim** dans
**Paramètres de capture…** sur l’adresse du PC qui exécute LFS. Dans son fichier
`cfg.txt`, réglez `OutSim IP` et `OutGauge IP` sur l’adresse du PC qui exécute
Studio.

### 2.4. Vérifier la connexion

Vérifiez d’abord InSim, puis roulez quelques mètres avec la capture active. Si le
rapport change mais que les graphiques des roues restent vides, vérifiez OutSim.
Si les données de mouvement sont présentes mais qu’il manque le carburant et le
rapport, vérifiez OutGauge. Arrêtez le test et décochez
**Overlay seul (sans enregistrement CSV)** avant d’enregistrer des tours. Le
[voyant et les compteurs de capture](#9-enregistrer-une-session) distinguent la
connexion de l’enregistrement.

[Retour au sommaire](#sommaire)

## 3. Se repérer dans Studio

La barre supérieure reste visible dans toute l’application. Cliquez sur
**Choisir les tours** à gauche pour ouvrir la liste. La partie centrale de la
fenêtre change selon l’espace sélectionné dans la barre.

| Zone | Utilisation |
| --- | --- |
| **Analyse** | Consultez les chronos dans **Résumé**, **Secteurs** et **Relais**. Vérifiez l’adhérence dans **Pneus** et les commandes du pilote dans **Freins** et **Moteur**. Étudiez les réactions de la voiture dans **Suspension**, **Amortisseurs** et **Équilibre de la voiture**. En revenant ici, vous retrouvez le dernier sujet consulté. |
| **Overlay** | Choisissez les indicateurs à superposer au jeu et réglez chaque calque. |
| **Observateur** | Suivez un pilote et partagez la session en direct dans un navigateur. |
| **Crew Chief** | Choisissez ce que vous dit Crew Chief et à quelle fréquence. L’onglet apparaît quand vous [partagez les captures avec lui](#93-paramètres-de-capture). |
| **Canaux de télémétrie** | Choisissez les signaux et organisez vos propres graphiques. Le panneau **Canaux** à gauche agit sur le graphique actif. |

**Carte du circuit** et **Dénivelé** se partagent le panneau de droite. Passez de
l’un à l’autre au bas du panneau. Faites glisser un panneau par son titre pour
l’ancrer ailleurs ou le rendre flottant. Dans **Affichage**, rouvrez les panneaux
fermés, y compris le **Journal de capture**.
**Affichage → Réinitialiser la disposition** rétablit les positions par défaut.

Le bouton rond de l’ingénieur, en bas à droite, donne accès à
[votre propre assistant](#20-votre-propre-assistant), qui peut revoir vos tours
avec vous.

La barre d’état indique la progression du chargement, la position du curseur
en mètres ou en secondes et, à droite, votre espace de travail. Cliquez
dessus pour voir [ses dossiers](#44-ranger-les-tours-dans-des-dossiers).
Cliquez sur l’icône d’information d’une mesure pour savoir comment
l’interpréter. Pour les définitions des canaux, utilisez
**Aide → Guide des canaux…**.

### Ce que mémorise l’application

Studio retient l’espace de travail, les fichiers sélectionnés encore présents dans
ce dossier, les références fixes par voiture et circuit, les vues personnalisées,
les paramètres de capture et la position des calques. La disposition des fenêtres
est enregistrée à la fermeture normale de Studio. Une mise à jour de la
disposition peut replacer les panneaux de leur côté par défaut.

### Langue

Dans **Affichage → Langue**, choisissez **English**, **Español**, **Français**,
**Deutsch**, **Italiano**, **Português**, **Русский**, **简体中文** ou **Türkçe**.
Au premier lancement, Studio utilise la langue du système si elle est
disponible, sinon l’anglais. Le changement prend effet à la prochaine
ouverture de Studio. Vous pouvez relancer Studio tout de suite ou plus tard.

La langue choisie s’applique à Studio, à l’overlay, à l’Observateur, au guide
des canaux et au manuel. Les invités peuvent choisir la langue de la page
d’accès par Internet. Une fois connectés, ils voient l’Observateur dans
la langue de l’hôte.

### Raccourcis clavier

| Touche | Action |
| --- | --- |
| <kbd>Ctrl</kbd>+<kbd>O</kbd> | **Fichier → Ouvrir un espace de travail…** |
| <kbd>Ctrl</kbd>+<kbd>L</kbd> | Ouvrir la liste des tours et placer le curseur dans le champ de recherche |
| <kbd>Espace</kbd> | Cocher ou décocher le tour courant lorsque la liste est active |
| <kbd>Échap</kbd> | Fermer la liste flottante |
| <kbd>F11</kbd> | **Affichage → Plein écran** · Passer du plein écran à la vue précédente et inversement. <kbd>Échap</kbd> permet aussi de quitter le plein écran si aucun menu, panneau ou dialogue n’utilise cette touche. |
| <kbd>F5</kbd> | **Fichier → Actualiser les captures** |
| <kbd>Ctrl</kbd>+<kbd>Q</kbd> | **Fichier → Quitter** |
| <kbd>F1</kbd> | **Aide → Guide des canaux…** |
| <kbd>Maj</kbd>+<kbd>F1</kbd> | **Aide → Manuel d’utilisation…** |

[Retour au sommaire](#sommaire)

## 4. Choisir les tours et fixer une référence

### 4.1. Ouvrir un dossier

Cliquez sur **Choisir les tours** en haut à gauche. Une fois les fichiers choisis,
le bouton affiche **Tours** et le nombre de tours. Le survol du bouton laisse la
liste fermée. Appuyez sur <kbd>Ctrl</kbd>+<kbd>L</kbd> pour saisir un filtre. La
carte reste visible à droite.

Sélectionnez **Ouvrir un dossier…** dans **Captures** ou appuyez sur
<kbd>Ctrl</kbd>+<kbd>O</kbd>. Choisissez le dossier des CSV de capture. Studio
parcourt aussi ses sous-dossiers. Vérifiez le chemin à côté du bouton. Changer de
dossier efface le filtre et la sélection précédente.

Les nouveaux enregistrements vont dans ce même dossier, appelé espace de
travail. Studio y
[range les tours dans des dossiers](#44-ranger-les-tours-dans-des-dossiers).
Le dossier par défaut est `Documents\LFS Race Engineer`. Choisissez un
emplacement accessible en écriture en dehors du dossier du jeu. Utilisez
**Épingler** pour garder la liste ouverte. Fermez le panneau épinglé avec ×
pour rétablir la liste flottante. Celle-ci se ferme au deuxième clic, d’un
clic à l’extérieur ou avec <kbd>Échap</kbd>. Elle se ferme aussi quand vous
éloignez le pointeur, sauf si vous êtes encore en train de chercher.

### 4.2. Sélectionner un tour ou un relais

| Colonne | Contenu |
| --- | --- |
| **Fichier** | Nom du fichier |
| **Tour (s)** | Temps indiqué par LFS ou, à défaut, mesuré dans le fichier. Vide pour une session |
| **Type** | **Session** pour un enregistrement complet. **Tour** et son numéro pour un seul tour. **Tour importé** pour un tour issu d’un fichier RAF de LFS. **(partiel)** indique un tour incomplet et **(départ)** un tour commencé sur la grille |
| **Voiture**, **Circuit** | Codes LFS, par exemple `XFG` et `BL1` |
| **Échantillons** | Nombre d’échantillons du fichier |
| **Dist. (m)** | Distance parcourue |
| **Taille (KB)** | Taille du fichier |
| **Dossier** | Dossier dans l’espace de travail. Vide si le fichier s’y trouve directement |

1. Filtrez par nom de fichier, voiture, circuit ou dossier. Triez en
   cliquant sur les titres de colonnes. Le premier tour choisi garde son
   rang dans la sélection quand vous triez la liste.
2. Cliquez sur une ligne pour analyser ce seul fichier. Cochez les cases des
   autres tours pour les ajouter un à un. Décochez pour retirer un tour. Les
   touches Ctrl et Maj sont facultatives.
3. Pour une série complète, filtrez la liste et utilisez le bouton indiquant le
   nombre de fichiers visibles qu’il sélectionnera. Vérifiez la présence de
   sessions, de tours partiels et de départs arrêtés. **Effacer la sélection**
   décoche toutes les cases.
4. **Actualiser** (<kbd>F5</kbd>) relit le dossier. Studio recharge les fichiers
   sélectionnés dont la taille ou la date de modification a changé. En cours de
   capture, les tours enregistrés apparaissent automatiquement. Les CSV anciens
   peuvent tarder à apparaître pendant leur identification.

Une référence fixe distincte compte dans le nombre de fichiers comparés. Jusqu’à
trois fichiers, les résultats apparaissent au fil du chargement. À partir de
quatre, suivez la barre d’état. Les graphiques de comparaison s’actualisent
ensemble quand chaque fichier est chargé ou a signalé une erreur. La carte peut
afficher les tracés plus tôt. Une nouvelle sélection pendant le chargement
remplace la demande précédente. Vérifiez les tours affichés avant l’export.

### 4.3. Garder le même tour de référence

Le premier tour choisi est la référence par défaut **(réf.)**. Par exemple,
cliquez sur le tour 3 puis cochez le tour 5. La comparaison montre les écarts du
tour 5 par rapport au tour 3. Un tri par temps conserve le tour 3 comme référence.

- Pour garder le tour 3 comme référence, faites un clic droit dessus et choisissez
  **Définir comme tour de référence**. Choisissez un tour complet avec une voiture
  et un circuit connus. Une étoile (★) marque la référence fixe.
- Studio mémorise une référence fixe par voiture et par circuit. Le premier
  fichier sélectionné détermine celle à utiliser. Si le fichier de référence
  existe toujours, Studio l’inclut dans les comparaisons même si sa case est
  décochée.
- Pour revenir au premier tour sélectionné, choisissez
  **Retirer comme tour de référence** dans le même menu.

**Secteurs** et **Relais** utilisent les fichiers que vous sélectionnez
explicitement. **Amortisseurs** compare les deux premiers tours choisis. Cochez
aussi la référence pour l’inclure dans ces pages. Un fichier de session permet
d’examiner l’ensemble du roulage. Utilisez des tours lancés complets et
individuels pour les moyennes, les tendances et le meilleur tour théorique. Les
fichiers de session, les tours partiels et les départs arrêtés sont exclus de ces
calculs.

### 4.4. Ranger les tours dans des dossiers

Studio enregistre chaque tour dès qu’il se termine, dans le dossier de son
circuit, de sa voiture et du début de son relais. Par exemple, les tours
d’un relais avec la XFG à Blackwood GP vont dans
`BL1\XFG\2026-12-26 10-15-30`. Un relais commence avec l’enregistrement,
puis de nouveau si la session redémarre ou si la voiture ou le circuit
change.

Cliquez sur l’espace de travail dans la barre d’état, sur l’icône de dossier
à côté du chemin dans **Captures** ou sur **Fichier → Dossiers des tours…**
pour voir les dossiers et le nombre de captures de chacun. Choisissez-en un
et utilisez les boutons de droite.

- **Nouveau dossier…** et **Renommer…** permettent d’ajouter vos propres
  dossiers, par exemple un pour un championnat.
- **Déplacer ici les tours sélectionnés** place dans ce dossier les tours
  cochés dans la liste. **Annuler les changements** les remet à leur place.
  Vous pouvez aussi faire un clic droit sur un tour et choisir
  **Déplacer vers un dossier…**. Le même menu propose
  **Afficher uniquement son dossier** et **Ouvrir son dossier**.
- **Afficher ses tours** ne laisse dans la liste que les tours de ce
  dossier. Effacez le filtre pour les revoir tous.
- **Ouvrir dans l’Explorateur** ouvre le dossier dans Windows pour copier ou
  supprimer des fichiers.
- **Changer…** choisit un autre espace de travail. Les tours que vous avez
  déjà restent où ils sont.
- **Organiser les captures…** range les enregistrements des versions
  précédentes dans le dossier de leur circuit et de leur voiture. La fenêtre
  montre d’abord ce qui ira où, et rien ne bouge avant votre accord. Les
  dossiers que vous avez nommés vous-même ne sont pas cochés au départ. Elle
  retire aussi les dossiers sans tours laissés par des versions antérieures,
  et laisse en place les captures qui n’indiquent ni leur voiture ni leur
  circuit.

Studio ne remplace jamais un fichier en déplaçant des tours. La sélection et
la référence fixée suivent les tours déplacés ici. Si vous les déplacez dans
l’Explorateur, sélectionnez-les de nouveau.

[Retour au sommaire](#sommaire)

## 5. Analyse et canaux de télémétrie

Dans **Captures**, cochez des tours réalisés avec la même voiture sur le même
circuit. Choisissez l’un des neuf onglets d’**Analyse** selon la comparaison
souhaitée.

| Onglet | Éléments à comparer |
| --- | --- |
| **Résumé** | Temps gagné ou perdu par virage, vitesse, pédales et direction. |
| **Secteurs** | Intermédiaires des tours cochés et meilleure combinaison possible. |
| **Relais** | Rythme, régularité, carburant et évolution des mesures à chaque roue sur une série de tours. |
| **Pneus** | Glissement, température et charge à chaque roue. |
| **Freins** | Point de freinage, pédale, décélération, blocages et force de freinage par essieu. |
| **Moteur** | Rapports, régime, accélérateur, patinage et vitesse de sortie. |
| **Suspension** | Débattement, vitesse d’amortisseur, roulis, tangage et carrossage. |
| **Amortisseurs** | Répartition des vitesses de tige sur les deux premiers tours cochés. |
| **Équilibre de la voiture** | Dérive de chaque essieu, réponse à la direction et accélérations combinées. |

Dans **Résumé**, **Pneus**, **Freins**, **Moteur**, **Suspension** et
**Équilibre de la voiture**, le premier tour de la comparaison (L1) sert de
référence. Il peut s’agir du tour marqué d’une étoile. À partir de deux
tours, l’en-tête affiche d’abord les chiffres de L2. Utilisez **Tour** pour
en choisir un autre. Les six onglets partagent ce choix et conservent les
courbes de tous les tours. Sélectionnez L1 pour voir ses valeurs sans
écarts.

**Secteurs**, **Relais** et **Amortisseurs** utilisent uniquement les tours
cochés. Pour y inclure une référence fixe, cochez aussi sa case. Les sections 6 à
8 expliquent le fonctionnement de ces onglets.

**Voir le graphique** vous amène directement à une section. Dans les cinq onglets
techniques, choisissez un groupe pour réunir les graphiques associés.
**Tous les graphiques** rétablit la liste complète. Cliquez sur ⓘ à côté d’une
valeur ou d’un graphique pour afficher son explication. Appuyez sur
<kbd>Échap</kbd> ou cliquez en dehors de la fenêtre pour la fermer.

### 5.1. Comparer un virage à la référence

Dans **Résumé**, **Temps au tour** utilise le temps valide de LFS ou le temps
mesuré dans l’enregistrement si le temps officiel manque. **Vitesse maximale**
utilise la vitesse au sol si elle est disponible, à défaut celle du compteur.
**Plein gaz** et **Au freinage** indiquent des pourcentages de temps.

Sélectionnez **Distance** et cliquez sur une ligne dans **Virage par virage**. Les
bandes numérotées identifient les virages sur la carte. Le curseur rejoint le
point de corde, l’endroit où la courbe est la plus serrée. Les deux tours
partagent le même point de corde, même si les pilotes atteignent leur vitesse
minimale à des endroits différents. Sans géométrie du circuit, l’application tente
de détecter les virages à partir de la trajectoire enregistrée. Leur numérotation
peut alors varier d’un tour à l’autre.

| Colonne | Interprétation |
| --- | --- |
| **Entrée [km/h]**, **Mini [km/h]**, **Sortie [km/h]** | Vitesse à chaque limite de la bande et vitesse minimale à l’intérieur. Les parenthèses indiquent l’écart à la référence en km/h. |
| **Frein [m avant]** | Distance avant la corde à laquelle la pédale de frein dépasse 2 % pour la première fois. La recherche s’arrête au point de vitesse minimale. `146 (16 m plus tôt)` indique que vous avez freiné 146 m avant la corde, contre 130 m pour la référence. |
| **Plein gaz [m après]** | Distance après la corde à laquelle l’accélérateur atteint au moins 98 % pour la première fois à partir du point de vitesse minimale. Avec `89 (19 m plus tard)`, la référence était à plein gaz 70 m après la corde. Une valeur négative indique un point avant la corde. |
| **Au-delà de la limite [s]** | Durées de blocage, de patinage et de glisse avant ou arrière dans la bande. Les durées d’au moins 0,05 s s’affichent ici. Elles peuvent se chevaucher. |
| **Temps [s]** et **Δ réf. [s]** | Durée de passage sur cette portion et secondes gagnées (−) ou perdues (+) sur la référence. Les barres à gauche indiquent les gains et celles à droite les pertes. |

La recherche du freinage débute jusqu’à 250 m avant la bande, sans remonter
au-delà de la fin du virage précédent. La recherche du plein gaz va jusqu’à 250 m
après la bande. Un tiret dans une colonne de pédale indique qu’aucun point n’a été
détecté. La comparaison nécessite un point sur chaque tour. **Lignes droites**
regroupe les portions entre les virages et **Tour** donne le total.

Passez à **Freins** ou **Moteur** pour examiner le même virage. Les flèches à côté
du sélecteur permettent de passer d’un virage à l’autre. Les graphiques incluent
jusqu’à 100 m de chaque côté pour montrer l’approche et la sortie.
**Temps en virage** couvre uniquement la bande. **Δ temps** affiche ou masque
l’écart cumulé depuis la ligne de départ. Si vous entrez à +0,30 s et ressortez à
+0,10 s, vous avez gagné 0,20 s dans le virage et restez à 0,10 s de retard.

**Tour complet** rétablit les chiffres globaux et la carte complète. Après un zoom
manuel, les chiffres portent de nouveau sur le tour entier. Les écarts numériques
correspondent à la valeur sélectionnée moins la référence. Passer de 64 % à 62 %
donne −2 points de pourcentage (pp).

### 5.2. Freinage et sortie de virage

Dans **Freins**, commencez par **Réponse aux pédales**. Comparez la vitesse,
l’enfoncement de la pédale de frein et l’accélération longitudinale. Une
accélération négative indique un ralentissement. **Freinage maximal** donne son
intensité en g et utilise le 99ᵉ centile pour atténuer les pics. **Freinages**
compte chaque franchissement du seuil de 2 % à l’enfoncement de la pédale, ainsi
que tout freinage déjà en cours sur la ligne de départ.

Dans **Répartition et blocage**, repérez la première roue qui bloque et
vérifiez l’enfoncement de la pédale à cet instant. **Part de freinage
avant** indique la fraction de la force de freinage fournie par les pneus
avant. Le calcul utilise la médiane des échantillons où l’enfoncement de la
pédale dépasse 30 %.

**Puissance de freinage** donne une estimation en kW. Lorsque la pédale de
frein est enfoncée à plus de 5 %, Studio multiplie la force longitudinale
nette de freinage des quatre pneus par la vitesse au sol ou, à défaut, par
la vitesse au compteur. Ce calcul ne mesure pas la température des freins. À
vitesse d’entrée comparable, comparez l’amplitude et la durée des pics de
puissance.

Dans **Moteur**, ouvrez **Changements de rapport** pour suivre la vitesse, le
régime et le rapport. Le curseur identifie le point mort (0) par N et la marche
arrière (−1) par R. Passer par le point mort entre deux rapports compte pour un
seul changement. **Carburant consommé** mesure la baisse du niveau entre le
début et la fin du tour, en pourcentage de la capacité du réservoir. Un tour
avec ravitaillement affiche un tiret.

**Pédales relâchées** indique le pourcentage du temps où l’accélérateur et
le frein sont tous deux à 2 % ou moins. Le canal de télémétrie `coasting`
applique d’autres seuils. Il repère les phases où les deux pédales sont à
moins de 5 % et la vitesse dépasse 3 m/s. Les résultats peuvent donc différer.

Dans **Sortie de virage**, comparez le début de la remise des gaz, le passage à
plein gaz et l’éventuel patinage d’une roue. Si vous réaccélérez plus tôt mais
ressortez moins vite, vérifiez le patinage et la vitesse minimale avant
d’attribuer l’écart au choix du rapport.

### 5.3. Équilibre et adhérence à chaque roue

Dans **Équilibre de la voiture**, **Mise en virage** regroupe le braquage,
la vitesse de lacet et l’écart de dérive entre les essieux. Comparez la
vitesse de lacet mesurée à l’estimation obtenue à partir de la vitesse de
la voiture et du braquage. À signe égal, la courbe la
plus éloignée de zéro indique la rotation la plus rapide. Vérifiez si la voiture
tourne davantage quand vous braquez plus à vitesse comparable.

**Équilibre en virage** indique l’écart médian de dérive (avant moins
arrière) lorsque l’accélération latérale atteint au moins 0,5 g dans un sens
ou dans l’autre. Pour chaque essieu, Studio fait la moyenne des valeurs
absolues de tan(α) des deux roues. Pour de petits angles, cette tangente est
proche de l’angle de dérive α en radians. Après conversion en degrés, un
écart d’au moins +0,5° indique un sous-virage, un écart de −0,5° ou moins un
survirage. Entre les deux, l’équilibre est considéré comme neutre. Quand
vous sélectionnez un virage, **Écart de dérive** utilise les échantillons de
la bande. Comparez cette valeur à la durée de glisse de chaque essieu. Une
médiane proche de zéro peut masquer un changement d’équilibre entre l’entrée
et la sortie. **Angles de dérive** place **Équilibre des angles de dérive**
à côté de **Dérive de la voiture**.

Dans **G-G · tour complet**, chaque point associe accélération latérale sur
l’axe horizontal et accélération longitudinale sur l’axe vertical. Un cercle
marque chaque palier de 0,5 g, jusqu’à la plus grande valeur tracée. Le
diagramme montre les combinaisons atteintes sur le tour entier, même si un
virage est sélectionné.

Dans **Pneus**, deux mesures décrivent des aspects différents de l’adhérence.

- **À la limite** donne le pourcentage de temps pendant lequel au moins 95 % de la
  surface de contact d’au moins un pneu glisse (`SlipFraction` ≥ 0,95). Cela peut
  se produire sans déclencher d’alerte de blocage, de patinage ou de glisse.
- **Glissements** situe ces trois événements à chaque roue. Le blocage inclut les
  roues qui tournent trop lentement à partir de 25 km/h. Le patinage indique une
  rotation excessive. La glisse latérale est comptée à partir de 10,8 km/h. Un
  même événement simultané sur plusieurs roues ne compte qu’une fois dans son
  total. Une roue peut à la fois patiner et glisser latéralement.

Comparez **Adhérence et charge** à **Température et charge** au même endroit du
circuit. La température mesurée est celle de l’air à l’intérieur du pneu.
**Pneu le plus chaud** compare les températures moyennes des quatre pneus sur
les deux dernières secondes du tour. **Relais** utilise le dernier relevé de
chaque pneu.

### 5.4. Mouvements de suspension

Dans **Suspension**, utilisez **Débattement et amortissement** pour repérer les
variations brusques de vitesse de tige d’amortisseur. Les valeurs positives
indiquent la compression, les négatives la détente. En cas de pic isolé, vérifiez
le débattement et la charge de cette roue au même endroit sur la carte.

La valeur de débattement par essieu provient de la roue qui s’est le plus
déplacée. Le calcul écarte les 0,5 % de valeurs extrêmes à chaque bout de la plage
pour limiter l’effet de mesures isolées. Il mesure le mouvement de suspension. À
lui seul, il ne permet ni de connaître la garde au sol ni de confirmer que la
voiture a talonné.

Dans **Assiette et carrossage**, suivez le roulis de la caisse lors des
changements de direction, le tangage au freinage ou à l’accélération et le
carrossage de chaque roue par rapport à la piste. **Roulis par g** résume le
roulis de caisse par g à partir de 0,5 g d’accélération latérale. Sélectionnez un
virage pour obtenir les angles maximaux de roulis et de tangage en valeur absolue
dans ce virage.

### 5.5. Canaux de télémétrie et vues enregistrées

Choisissez **Canaux de télémétrie** dans la barre du haut pour étudier un signal
particulier. Pour examiner une sortie de virage, par exemple, comparez la rotation
des roues à la vitesse au compteur et à la vitesse au sol dans l’onglet
Transmission.

Une vue regroupe des onglets, des graphiques et des signaux. Vous pouvez la
réutiliser avec d’autres tours. Les fichiers choisis dans **Captures** sont
conservés à part.

Le sélecteur du haut propose deux vues intégrées, suivies des vôtres. Choisissez
**Vue vide** pour partir d’un graphique vide, puis cochez les signaux à comparer
dans **Canaux**.

La **Vue standard** répartit les graphiques sur six onglets.

| Onglet | Éléments à comparer |
| --- | --- |
| Pédales | Position et vitesse d’actionnement de chaque pédale, appui simultané (frein et accélérateur à plus de 5 %), roue libre (les deux à moins de 5 % au-dessus de 3 m/s) et freinage avec braquage. Le seuil de **Pédales relâchées** dans **Moteur** est différent (section 5.2). |
| Contact | Glissement longitudinal, angle de dérive et puissance dissipée par chaque pneu. Les barres indiquent la température de l’air dans chaque pneu. |
| Charges | Transferts de charge longitudinal et latéral, répartition de la charge et compression des suspensions avant et arrière. |
| Direction | Angles de braquage des deux roues avant, couple de direction, mouvements et corrections au volant. |
| Forces | Forces longitudinales et latérales des pneus et accélérations de la voiture sur le diagramme G-G. |
| Transmission | Régime moteur, rotation des roues, vitesse au compteur, vitesse au sol et utilisation de l’embrayage. |

**Enregistrer** conserve tous les onglets de la vue, leurs graphiques et les
canaux de chaque graphique. Si vous partez d’une vue intégrée, donnez un nom à
votre copie. Elle apparaît dans le même sélecteur. Un point sur le bouton signale
les modifications non enregistrées.

La flèche à côté d’**Enregistrer** donne accès à **Enregistrer sous…** pour créer
une copie sous un autre nom et à **Supprimer** pour effacer la vue personnelle
ouverte. Les deux vues intégrées restent disponibles. Si vous changez de vue ou
fermez l’application sans avoir enregistré vos modifications, vous pouvez encore
les enregistrer avant de quitter.

### 5.6. Organiser les onglets et les graphiques

- Choisissez **Onglet** dans **+ Ajouter** pour créer un onglet. Double-cliquez
  sur son nom pour le changer ou faites glisser l’onglet pour le déplacer. Un clic
  droit donne accès à **Renommer l’onglet…** et **Fermer l’onglet**. Chaque vue
  conserve au moins un onglet.
- Pour ajouter un graphique à l’onglet actif, ouvrez **+ Ajouter** et choisissez
  **Courbe**, **Barres** ou **Nuage de points XY**.
- Cliquez sur un graphique ou sur son titre. Le cadre bleu désigne le graphique à
  modifier ou à exporter. Ses signaux s’affichent dans le panneau latéral
  **Canaux**. **Isoler le graphique** agrandit le graphique actif. Appuyez de
  nouveau pour rétablir les autres graphiques sans perdre le zoom.
- Les flèches de la barre de titre déplacent le graphique vers le haut ou le bas
  et la croix le supprime. Faites glisser la séparation entre deux graphiques pour
  ajuster leur hauteur. Le crayon ouvre **Modifier le graphique** pour changer le
  titre, le type et les canaux.

Chaque type de graphique offre une façon différente de comparer les signaux.

- Une **Courbe** peut contenir jusqu’à huit canaux. **Superposition** regroupe les
  canaux compatibles par échelle et par unité. Décochez cette option pour afficher
  chaque canal sur sa propre ligne. **Norm.** ramène chaque courbe à une échelle
  de 0 à 1 pour comparer la forme de signaux d’unités différentes.
- **Barres** regroupe les barres par canal, à raison d’une barre par tour.
  **Au curseur** alterne entre la moyenne du tour et le dernier échantillon sous
  le curseur. Les barres indiquent les moyennes des tours jusqu’au premier
  positionnement du curseur.
- **Nuage de points XY** représente un canal en fonction d’un autre. Cochez
  d’abord X, puis Y. Vous pouvez aussi effectuer une recherche dans l’éditeur et
  utiliser **Affecter à X** ou **Affecter à Y**. Le diagramme G-G de l’onglet
  Forces met en regard les accélérations latérale et longitudinale.

### 5.7. Choisir les canaux dans le panneau latéral

Cochez une case pour ajouter un signal au graphique actif et décochez-la pour le
retirer. Si vous fermez le panneau, rouvrez-le avec **Affichage → Canaux** dans
**Canaux de télémétrie**.

| Groupe | Contenu |
| --- | --- |
| **Pilote** | accélérateur, frein, embrayage, frein à main, direction, couple de direction |
| **Véhicule** | vitesse au compteur et vitesse réelle au sol |
| **Moteur** | régime, rapport, carburant, turbo |
| **Châssis** | accélération, vitesse, rotation et assiette de la voiture |
| **Suspension** | débattement, charge, vitesse d’amortisseur, angle de braquage |
| **Pneus** | glissement, forces, température, contact avec le sol |
| **Canaux calculés** | sous-virage, transfert de charge, utilisation de l’adhérence et autres grandeurs |
| **Circuit** | courbure, pente, largeur, distance à la trajectoire de référence |
| **Aides** | voyants du tableau de bord pour l’antipatinage, l’ABS, le limiteur de stands et les clignotants |
| **Tour** | temps et position sur le tour |
| **Contexte** | voiture, circuit, météo, temps au tour et intermédiaires |

Recherchez un nom, un groupe, un identifiant CSV ou une unité. La recherche
accepte plusieurs mots et ignore les accents. Les noms anglais fonctionnent dans
les neuf langues. Par exemple, `wheel_FL` trouve les signaux de la roue avant
gauche. *Disponibles* indique combien de canaux numériques contient le tour de
référence et permet de les afficher seuls.
**Sélection** affiche les canaux du graphique actif. Vous pouvez combiner ces deux
filtres sans changer la sélection ni son ordre. Les canaux absents sont grisés. Le
chargement d’un autre tour conserve la configuration des graphiques.

Un préréglage conserve les canaux d’un seul graphique. Choisissez
**Par défaut**, **Cercle d’adhérence**, **Transfert de charge** ou un préréglage
enregistré pour remplacer les canaux du graphique actif. Dans
**Actions**, utilisez **Enregistrer…** et **Supprimer** pour gérer les
préréglages, **Tout effacer** pour décocher tous les canaux ou **Développer** et
**Réduire** pour afficher ou masquer les groupes.

**Aide → Guide des canaux…** (<kbd>F1</kbd>) explique ce que mesure chaque canal,
son unité et comment l’interpréter.

### 5.8. Lire les graphiques et synchroniser le curseur

**Distance** compare les tours à la même position en mètres depuis la ligne
d’arrivée. De la grille au premier passage sur la ligne, les distances sont
négatives. **Temps** compare les secondes écoulées depuis le premier échantillon
de chaque fichier. Utilisez cet axe pour examiner un arrêt ou un enregistrement
sans position en piste. La carte et le dénivelé suivent l’axe choisi.

- Passez le curseur sur une courbe ou lancez la lecture du tour sur la carte. Dans
  les pages d’analyse, les valeurs les plus proches et celles du tour de référence
  apparaissent à côté du titre du graphique. Pour un signal continu unique,
  l’écart s’affiche aussi si les valeurs diffèrent à l’écran.
- Dans **Canaux de télémétrie**, regardez en bas de **Canaux**. Le tableau
  conserve la dernière position quand le curseur quitte le graphique. À partir de
  trois tours, choisissez celui à lire à côté de L1 sans changer les courbes. Un
  tiret indique une valeur indisponible.
- La molette règle le zoom le long du tour. Faites glisser pour vous déplacer et
  double-cliquez pour afficher le tour entier. **Réinitialiser le zoom** applique
  cette dernière action à toutes les courbes de l’onglet. Dans **Analyse**, les
  graphiques d’une même page qui partagent l’axe du tour se déplacent ensemble.
  Dans **Canaux de télémétrie**, cochez **Lier X** pour les synchroniser.

La légende identifie les tours. Quand une ligne présente un seul signal, chaque
tour a sa propre couleur. Quand plusieurs signaux partagent une ligne, la couleur
identifie le signal et le style de trait identifie le tour. Les bandes des signaux
binaires, comme le blocage, comprennent une ligne par tour, colorée lorsque le
signal est actif.

Les quatre graphiques d’une même grandeur partagent une échelle. Dans la vue des
quatre roues, l’avant se trouve en haut et l’arrière en bas. FL et FR désignent
les roues avant gauche et avant droite, RL et RR les roues arrière gauche et
arrière droite. Une pédale va de 0 à 100 %, l’accélération est centrée sur zéro et
la vitesse part de zéro. Certains axes laissent de côté les pics isolés pour que
le reste du tour soit lisible. L’échelle verticale reste fixe quand vous zoomez le
long du tour.

Avec au moins deux tours comparables en distance, la bande **Δ temps** affiche
l’écart à L1 en secondes. Au-dessus de zéro, vous êtes en retard et en dessous, en
avance. Si la référence contient des intermédiaires InSim, des pointillés les
repèrent. Lorsqu’il est disponible, le trait jaune discontinu indique l’écart
cumulé de la combinaison des meilleurs secteurs. Il s’actualise à chaque fin de
secteur. La trajectoire théorique sur la carte est une estimation géométrique
indépendante.

### 5.9. Exporter les images et les données

Attendez le chargement des tours et vérifiez la légende. Pour exporter le tour
entier à partir d’une courbe agrandie, cliquez sur **Réinitialiser le zoom** avant
d’enregistrer.

Dans **Analyse**, cliquez sur **PNG** à côté d’un graphique pour enregistrer son
image ou sur **CSV** pour enregistrer ses données. Les graphiques en distance ou
en temps exportent la portion visible. Les graphiques des quatre roues sont
enregistrés ensemble. Le diagramme G-G inclut les deux coordonnées de chaque
point. La bande d’écart a ses propres boutons à côté de la légende des tours.

Dans **Canaux de télémétrie**, cliquez sur le graphique à exporter. Si la place
manque, les boutons se réduisent à **PNG** et **CSV** en conservant leurs menus.

- **Exporter en PNG…** enregistre l’image du graphique actif. La flèche propose
  **Graphique actif…** et **Onglet entier…**. Cette dernière option inclut tous
  les graphiques de l’onglet, même en mode **Isoler le graphique**, ainsi que
  l’écart s’il est visible. L’en-tête et la légende identifient la voiture, le
  circuit, les tours, les chronos et les couleurs. Les graphiques en distance ou
  en temps indiquent aussi l’axe et la plage.
- **Exporter en CSV…** enregistre le graphique actif. Une courbe donne une ligne
  par échantillon visible et par tour. Les barres donnent une ligne par tour avec
  la moyenne ou la valeur au curseur. Un nuage de points XY enregistre chaque
  paire de valeurs. Les unités sont conservées même si vous normalisez les courbes
  à l’écran.
- Avec **Distance**, la flèche à côté d’**Exporter en CSV…** permet de regrouper
  les données d’une courbe ou de toutes les courbes d’un onglet par intervalles de
  5 m. Chaque ligne comprend la position, le chrono du tour, l’écart à la
  référence et la moyenne de chaque canal. Un événement vaut 1 s’il s’est produit
  à un moment quelconque de l’intervalle. Le rapport est la dernière valeur
  disponible dans l’intervalle. Une cellule vide indique que les échantillons ne
  contenaient aucune mesure pour ce canal. Si tout un intervalle est sans
  échantillons, les valeurs continues sont interpolées si possible, le rapport
  précédent est reconduit et les événements passent à 0. Si les axes sont
  indépendants, l’exportation de tout l’onglet utilise la plage de la première
  courbe.

Les lignes commençant par `#` décrivent le contenu du CSV. Ouvrez-le dans un
tableur ou lisez-le en Python avec `pandas.read_csv(path, comment="#")`.

Les CSV des graphiques utilisent les unités d’affichage et des valeurs arrondies.
Pour une analyse précise ou pour rouvrir le tour dans Studio, conservez le
[fichier de capture](#9-enregistrer-une-session) d’origine.

[Retour au sommaire](#sommaire)

## 6. Amortisseurs

Cochez un ou deux tours dans **Captures**. Le premier, A, apparaît sous forme de
barres pleines. Le second, B, est dessiné en contour par-dessus A. Si vous cochez
davantage de tours, seuls les deux premiers sont comparés. Vérifiez leurs noms
dans la légende.

Chaque histogramme montre la fréquence des différentes vitesses de
déplacement de la tige d’amortisseur de la roue concernée. La détente est à
gauche et la compression à droite. Chaque barre indique la proportion des
échantillons en mouvement dans cette plage de vitesse. Les relevés où la
tige est immobile sont exclus, même si la voiture roule. Si ces relevés à 0
mm/s représentent au moins 0,05 % des mesures de l’un des tours, leur
proportion est indiquée à part pour cette roue. L’échelle est commune aux
quatre roues et aux deux tours.

Le **Seuil de basse vitesse** fixe les deux lignes en pointillés. Il vaut
initialement 25 mm/s et accepte de 5 à 100 mm/s. La zone centrale traduit souvent
le roulis et le tangage de la caisse. Les mouvements rapides au-delà des lignes
peuvent coïncider avec des bosses ou des vibreurs. Les barres hachurées aux
extrémités regroupent les échantillons hors échelle, par défaut au-delà de
200 mm/s dans les deux sens. Elles sont tracées à part pour préserver l’échelle
des autres barres.

Avec un tour, le tableau donne la vitesse moyenne dans chaque sens ainsi que les
proportions à basse et haute vitesse. Avec deux tours, il compare les moyennes et
les proportions à haute vitesse. L’en-tête met en évidence la plus forte variation
à haute vitesse (B − A), avec la roue, le sens et l’écart en points de
pourcentage. Gardez le même seuil pour comparer des essais. Pour situer un
mouvement rapide sur le tour, consultez le graphique de vitesse des amortisseurs
dans **Suspension**.

**PNG** enregistre les quatre histogrammes. **CSV** inclut la vitesse, le seuil et
le pourcentage d’échantillons par roue et par tour.

[Retour au sommaire](#sommaire)

## 7. Secteurs

Utilisez cet onglet pour trouver la portion où vous avez le plus de temps à
gagner. Quand plus de la moitié des tours cochés ont le même nombre
d’intermédiaires InSim, la position médiane de chaque intermédiaire délimite les
secteurs. L’en-tête affiche **Intermédiaires InSim**. Sinon, l’application divise
la distance en trois parties égales.

- **Meilleure somme des secteurs** désigne le plus petit total réalisé sur un seul
  tour lancé admissible. Les temps de passage aux limites des secteurs sont
  interpolés entre les échantillons. La somme peut différer de quelques
  millisecondes du temps au tour affiché dans **Résumé** et **Relais**.
- **Meilleur tour théorique** additionne les meilleurs secteurs, même s’ils ont
  été réalisés sur des tours différents. Chaque secteur indique le tour dont il
  provient.
- **Temps à gagner** soustrait le meilleur tour théorique de la meilleure somme
  des secteurs. Par exemple, 90,40 s moins 90,10 s donne un écart de 0,30 s.

Cliquez sur un en-tête de colonne pour trier le tableau. Chaque cellule compare
son temps au meilleur de la colonne, surligné en vert. La dernière colonne indique
la **Somme des secteurs** et la dernière ligne le meilleur tour théorique.
Sélectionnez un tour lancé pour voir où vous avez le plus perdu et la part de ce
secteur dans le temps total perdu sur ce tour. Si vous perdez 0,20 s dans un
secteur et 0,50 s au total, ce secteur représente 40 % de la perte.

Les barres regroupent les écarts en secondes par tour, avec une couleur par
secteur. Un départ arrêté apparaît en grisé, avec des barres en contour. Seuls les
tours lancés complets peuvent établir les meilleurs secteurs. Un enregistrement
qui ne couvre pas tous les secteurs est omis du tableau. Consultez les motifs
d’exclusion avant d’interpréter le résultat.

**PNG** enregistre le graphique. **CSV** indique pour chaque tour s’il peut
établir les meilleurs secteurs et donne l’écart au meilleur temps de chaque
secteur.

[Retour au sommaire](#sommaire)

## 8. Relais

Cochez les fichiers de tours individuels d’une même session. L’application les
classe dans l’ordre de passage. Le décompte inclut tous les tours chargés. Les
moyennes et les tendances excluent les fichiers de session, les tours partiels,
les départs arrêtés et les tours d’entrée et de sortie des stands. Les notes sous
les chiffres indiquent les tours exclus et les arrêts aux stands.

Utilisez **Tour affiché** pour marquer un tour d’une ligne verticale sur tous les
graphiques et lire ses valeurs à côté de chaque titre. Avec au moins deux tours
admissibles sur la même voiture et le même circuit, vous pouvez lire l’écart au
meilleur tour. L’écart au tour précédent exige deux tours consécutifs de la même
session. **Tous les tours** rétablit la vue d’ensemble.

### 8.1. Rythme et autonomie

- **Temps moyen** indique combien de tours entrent dans la moyenne. **Régularité**
  donne leur écart type en secondes. Une valeur plus faible indique des chronos
  plus réguliers. Le **Meilleur tour théorique** et son écart sont calculés par
  secteur.
- **Évolution du rythme** estime la variation en secondes par tour en ajustant une
  droite aux chronos. Une valeur positive indique que vos temps au tour
  augmentent, une valeur négative qu’ils diminuent. Deux tours ne donnent qu’un
  intervalle.
  Vérifiez chaque tour avant d’attribuer une tendance à l’usure des pneus.
- **Conso par tour** donne la consommation moyenne en pourcentage du réservoir.
  Les tours de ravitaillement ne fournissent aucune valeur de consommation.
  **Carburant restant** divise le dernier niveau de carburant disponible en fin de
  tour admissible par la consommation moyenne. L’indicateur passe à l’orange sous
  deux tours et au rouge sous un tour.

La vitesse de pointe et les pics d’accélération indiquent le tour où chaque
maximum a été atteint. Le pic longitudinal tient compte de l’accélération et
du freinage en valeur absolue. Comme dans l’analyse d’un tour, les deux pics
utilisent le 99ᵉ centile pour atténuer les valeurs isolées.

### 8.2. Graphiques tour par tour

1. **Temps au tour** marque le meilleur tour d’un trait discontinu. Les points
   creux sont exclus de la moyenne. Une flèche en bordure indique un temps hors
   échelle.
2. **Carburant restant à la fin du tour** indique le pourcentage du réservoir
   encore disponible.
3. **Carburant consommé par tour** a sa propre échelle. Un tour de ravitaillement
   n’a pas de barre.
4. **Température des pneus en fin de tour** utilise la dernière température de
   l’air enregistrée à l’intérieur de chaque pneu.
5. **Pic de charge verticale (suspension)** affiche le maximum pour chaque roue.
   Un pic peut coïncider avec le passage sur un vibreur.
6. **Utilisation de l’adhérence p95 (saturation du cercle)** indique le niveau
   dépassé par environ 5 % des mesures de chaque roue. La ligne à 1,0 marque la
   limite estimée.
7. **Indice d’adhérence (par roue)** est l’adhérence qu’il restait à chaque
   pneu en moyenne sur le tour, de 0 à 100. LFS indique la part de la
   surface de contact qui glisse ; le reste est l’adhérence disponible, le
   pourcentage que l’overlay affiche en direct. Un pneu plus sollicité, ou
   plus longtemps près de sa limite, affiche une valeur plus basse.
8. **Travail des amortisseurs — vitesse RMS de la tige** indique la moyenne
   quadratique de la vitesse de la tige. Les mouvements rapides ont davantage de
   poids.

La légende **Roues** reste visible lors du défilement. Les graphiques sans données
sont masqués. Utilisez **PNG** ou **CSV** sur le graphique à enregistrer. Pour
comparer une hausse de température des pneus à une baisse de rythme, par exemple,
vérifiez le carburant et les épisodes de glissement sur ces mêmes tours.

[Retour au sommaire](#sommaire)

## 9. Enregistrer une session

La barre de capture reste accessible pendant que vous analysez des tours ou suivez
un pilote. Elle indique séparément la connexion InSim et le nombre d’échantillons.

### 9.1. Démarrer et arrêter

1. Vérifiez l’espace de travail et les paramètres de capture avant de quitter le
   garage. Décochez **Overlay seul (sans enregistrement CSV)** pour conserver les
   fichiers.
2. Appuyez sur **● CAPTURE**. Vous pouvez commencer dans un menu, au garage ou en
   piste. Le bouton devient brièvement indisponible le temps que l’enregistreur
   démarre. Le texte sous le voyant précise ce qu’il attend.
3. Roulez en vue cockpit ou personnalisée. Si nécessaire, utilisez V dans
   LFS pour changer de caméra. Vérifiez que le nombre d’échantillons
   augmente. **Tours enregistrés** compte les tours complets écrits à chaque
   passage sur la ligne. Le trajet jusqu’au premier passage et le tour
   interrompu par **■ ARRÊT** ne sont pas des tours : le compteur ajoute
   « (+ tour de sortie) » pour eux.
4. Appuyez sur **■ ARRÊT** et laissez Studio terminer l’écriture. Vérifiez les
   nouveaux fichiers dans **Captures**. Si une erreur s’affiche, lisez-la avant de
   recommencer.

Le bouton devient **■ ARRÊT** dès le lancement du processus.
L’enregistrement des échantillons commence lorsque vous dépassez 3 m/s (10,8
km/h). Une caméra extérieure peut interrompre OutSim même si OutGauge reste
actif. Studio a besoin des deux pour former des échantillons complets. Le
mode overlay seul masque les compteurs d’enregistrement et n’enregistre rien
dans l’espace de travail.

### 9.2. Voyant de connexion

Studio recherche LFS toutes les deux secondes, même quand l’enregistrement est
arrêté. Il utilise une connexion InSim distincte appelée `RaceEngineer UI` pour
demander l’état du jeu. L’enregistreur établit sa propre connexion quand vous le
démarrez.

| Voyant | Signification |
| --- | --- |
| Gris | Recherche de LFS en cours ou aucun jeu détecté en local. |
| Orange | En attente, nouvelle tentative en cours ou InSim inutilisable. Vérifiez le texte à côté du voyant et le port. Si le jeu tourne sur un autre ordinateur, Studio ne peut pas savoir s’il est ouvert. |
| Vert | InSim est connecté. Le texte peut indiquer la version de LFS, le circuit, la voiture et la caméra. Avec **Overlay seul (sans enregistrement CSV)**, le voyant reste vert pendant la capture. |
| Rouge | L’enregistreur est connecté en mode CSV. Vérifiez que le nombre d’échantillons augmente pour confirmer que la voiture envoie des données. |

Un voyant vert confirme uniquement la connexion InSim. Les données des roues et
les valeurs du tableau de bord arrivent séparément via OutSim et OutGauge. Si l’un
des deux groupes manque, suivez les instructions de
[Connexion à LFS](#2-connexion-à-lfs).

### 9.3. Paramètres de capture

Ouvrez **Paramètres…** dans la barre ou **Configurer LFS… → Paramètres de
capture…**. Studio conserve les valeurs pour la prochaine capture.

| Champ | Valeur à saisir |
| --- | --- |
| **Base du nom de fichier** | début des noms de fichiers (`stint` par défaut) |
| **Hôte InSim** | `127.0.0.1` quand LFS tourne sur cet ordinateur |
| **Port InSim** | 29999 sauf si vous avez utilisé un autre numéro dans `/insim` |
| **Port OutSim**, **Port OutGauge** | 30000 et 30001 sauf si vous les avez changés dans LFS |
| **Overlay seul (sans enregistrement CSV)** | cochez cette case pour utiliser l’overlay sans enregistrer de CSV |

**Partager avec d’autres logiciels** retransmet les paquets reçus pendant la
capture. Utilisez un port d’entrée distinct pour chaque flux et envoyez des copies
aux autres applications. La retransmission fonctionne aussi en mode overlay seul.

| Champ | Fonction |
| --- | --- |
| **Crew Chief** | ouvre Crew Chief avec LFS sélectionné au début d’une capture et lui envoie une copie d’OutSim |
| **SimHub** | envoie une copie d’OutSim au port 63393 et d’OutGauge au port 63392, où écoute SimHub |
| **Envoyer aussi OutSim à :**, **Envoyer aussi OutGauge à :** | un port (`4445`), ou un hôte et un port pour un autre ordinateur (`192.168.1.20:30000`). Séparez les destinations par des virgules. |

Crew Chief est un programme distinct, avec son propre installateur. Cochez sa
case et lancez une capture : Studio l’ouvre avec LFS sélectionné. Si Studio ne
le trouve pas sur ce PC, **Télécharger Crew Chief** récupère l’installateur
depuis [thecrewchief.org](https://thecrewchief.org/) et **Choisir
CrewChiefV4.exe** permet d’indiquer une copie que vous avez déjà. Quand LFS
tourne sur ce PC, il n’y a rien à changer dans `cfg.txt` car la capture et Crew
Chief partagent le port 30000. Si Crew Chief est déjà ouvert, Studio le laisse
tel quel.

Si un autre programme a besoin d’un port de la capture, ou si LFS tourne sur un
autre PC, Studio propose un port libre en commençant à 30002 pour OutSim ou
30003 pour OutGauge. Enregistrez les paramètres. Fermez LFS et reprenez la
section 2.1 avec les nouvelles valeurs. Par exemple, la nouvelle ligne peut
être `OutSim Port 30002`.

Laissez la configuration automatique de LFS dans SimHub désactivée avec ce
montage. Vérifiez les destinations avant de rouler. Un flux retransmis inclut
votre télémétrie en direct.

#### Choisir ce que vous dit Crew Chief

Une fois la case cochée et le programme installé, **Crew Chief** apparaît à côté
de l’onglet **Observateur**. Vous y choisissez s’il parle dès l’ouverture, ce
qu’il vous dit, à quelle fréquence et dans quelles unités. Le volume, les voix,
les boutons et la reconnaissance vocale se trouvent dans sa propre fenêtre :
**Ouvrir Crew Chief** lance le programme et **Afficher sa fenêtre** la ramène au
premier plan.

Crew Chief lit ses réglages à l’ouverture. S’il est fermé, **Enregistrer** les
prépare pour la prochaine fois. S’il est ouvert, le bouton indique **Enregistrer
et redémarrer Crew Chief**, car Studio doit le fermer puis le rouvrir. Évitez de
le faire en pleine course : s’il redémarre à ce moment-là, Crew Chief perd le
compte des tours. Pendant une capture, l’onglet vous le rappelle au-dessus du
bouton.

Studio ne modifie que ce que vous choisissez, dans le profil utilisé par Crew
Chief. Il y a une exception. Crew Chief tient une liste des jeux qu’il propose
et une nouvelle installation n’y met pas LFS. Studio l’ajoute donc avant
d’ouvrir le programme.

### 9.4. Journal de capture

**Affichage → Journal de capture** ouvre les messages du processus de capture. Si
le compteur d’échantillons reste à zéro, recherchez dans les messages récents un
conflit de ports, une adresse inaccessible ou une erreur d’écriture. L’application
écrit aussi des [journaux de diagnostic](#16-fichiers-et-sauvegardes).

### 9.5. Fichiers et récupération

Studio enregistre un CSV par tour dans l’espace de travail, dans le
[dossier de son circuit, de sa voiture et de son relais](#44-ranger-les-tours-dans-des-dossiers).
Le fichier apparaît à la fin du tour. Si l’enregistrement est interrompu, le
tour en cours est conservé comme tour partiel. Si Studio s’est fermé lui
aussi, ce tour apparaît au prochain enregistrement. Les enregistrements des
versions précédentes contiennent aussi un fichier de session couvrant tout
le roulage.

- Les fichiers individuels portent le nom de la voiture, le circuit et le
  numéro du tour. Le tour 00 s’étend du début de l’enregistrement au premier
  passage sur la ligne d’arrivée. Il peut s’agir d’un tour de sortie des
  stands ou d’un départ arrêté. Le tour en cours quand vous appuyez sur
  **■ ARRÊT** est aussi conservé. **Captures** signale ces tours par
  **(partiel)** ou **(départ)** selon le cas. Un nom se lit ainsi :
  `stint_20260705-105953_XFG_BL1_lap01.csv`, soit le début du relais, la
  voiture, le circuit et le tour.

Studio écrit pendant que vous roulez et utilise le temps au tour de LFS lorsqu’il
est disponible. Si la barre de capture signale une erreur d’écriture, arrêtez la
capture, vérifiez l’espace libre et les autorisations du dossier, puis lancez un
nouvel enregistrement. Un fichier `.csv.part` peut ne contenir qu’une partie d’un
tour. Écartez-le des comparaisons. Après une interruption, vérifiez le dernier
tour avant de le comparer. Si LFS redémarre pendant la capture, Studio tente de se
reconnecter. Réactivez InSim dans LFS et vérifiez que le nombre d’échantillons
recommence à augmenter.

[Retour au sommaire](#sommaire)

## 10. Onglet Overlay

Ouvrez **Overlay** pour choisir les fenêtres à afficher par-dessus LFS. Vous
pouvez essayer les commandes avant de prendre la piste.

Si vous êtes spectateur, cochez **Réalisation** pour
[commander la caméra de LFS](#109-réalisation). Ce panneau indépendant sur le
bureau fonctionne sans capture. Les étapes ci-dessous concernent les 26 calques
de pilotage.

1. Dans **Calques**, sélectionnez un nom pour lire la description et essayer les
   paramètres dans l’**Aperçu avec des données d’exemple**. Sélectionner un nom ne
   modifie pas la fenêtre en direct.
2. Cochez la case pour afficher un calque. **Tout sélectionner** active les
   26 calques de pilotage. **Tout désélectionner** masque les fenêtres et
   décoche **Réalisation**. **Rétablir la sélection** retrouve les calques
   cochés auparavant, même après le redémarrage de Studio.
3. Appuyez sur **● CAPTURE** dans la barre du haut pour recevoir les données en
   direct. Pour rouler sans enregistrer de tours, cochez d’abord
   **Overlay seul (sans enregistrement CSV)** dans **Paramètres de capture…**.

Pour une disposition simple en essais, essayez **Voyants de delta** et
**Adhérence**. En course, vous pouvez ajouter **Radar**, **Drapeaux** et
**Autonomie en tours**. Studio mémorise les calques cochés, leur position, leur
taille et leur opacité.

### 10.1. Les 26 calques

**Chronos**

| Calque | Lecture |
| --- | --- |
| **Voyants de delta** | Compare votre temps à cet endroit du circuit à celui de votre meilleur tour de la capture. Depuis le centre, des voyants verts s’allument vers la gauche si vous avez de l’avance (`−0.024 s`, 24 millisecondes) et des rouges vers la droite si vous avez du retard (`+0.054 s`, 54 millisecondes). |
| **Cadran de delta** | La même lecture sur un demi-cadran à aiguille. L’aiguille est à la verticale quand il n’y a pas d’écart. Elle penche à gauche, vers le vert, si vous gagnez du temps et à droite, vers le rouge, si vous en perdez. |
| **Voyants d’écart de vitesse** | Compare votre vitesse au même endroit. Ici, un gain correspond à une vitesse supérieure et apparaît en vert à droite. À une vitesse inférieure, des voyants rouges s’allument vers la gauche. L’échelle est de ±20 km/h. |
| **Cadran d’écart de vitesse** | La même comparaison de vitesse sur un demi-cadran à aiguille. |
| **Infos de session** | Type de session, position, tour du pilote, temps du tour en cours, du dernier et du meilleur tour, delta, écarts et classement. En course sur un nombre de tours fixe, `9/20` signifie que le pilote est dans le neuvième des vingt tours. La seule alerte de la vue compacte est votre [pénalité en cours](#122-suivre-la-session), en orange entre les deux écarts. Le classement déployé affiche la pénalité en cours de chaque pilote et marque les abandons d’une croix grise. |
| **Écart devant**, **Écart derrière** | Position du rival, distance et écart en secondes. Ces calques privilégient l’ordre du classement. Si un voisin manque, ils peuvent se fonder sur la proximité physique. |
| **Rythme** | Vos dix derniers tours complets sur une ligne. Un tour est d’autant plus haut qu’il a été rapide, et un point blanc marque le meilleur. En course, la voiture une place devant vous et celle une place derrière ont leur propre ligne, aux couleurs de la carte. **Évolution** indique de combien votre temps change à chaque tour : en vert et négatif tant que vous progressez. |

Les quatre calques de delta nécessitent un tour complet entre deux passages sur
la ligne d’arrivée dans la capture. Un départ arrêté ne compte pas pour cette
référence. Un tiret indique qu’aucune comparaison n’est encore possible.
`+0.000` signale une égalité à la milliseconde. Le tour que vous épinglez pour
analyser les fichiers se choisit séparément. Au-delà de l’échelle, tous les
voyants de ce côté sont allumés, l’aiguille attend en bout de course et la
valeur continue de changer. Vous pouvez sortir d’un virage plus vite et rester
en retard sur le tour si vous avez perdu davantage de temps au freinage.

**Rythme** ne dessine que des tours complets. Un **P** en bas marque un passage
aux stands, après lequel commence une autre ligne. L’évolution se calcule sur
les cinq derniers tours depuis votre dernier arrêt, sans ceux qui sont plus
lents de plus de 3 % que le meilleur d’entre eux, et il en faut au moins quatre.
En essais et en qualifications, le calque ne montre que vos propres tours.

Repérez votre ligne bleu clair dans le classement. En course, comparez le tour en
cours, le chrono du dernier tour, l’écart au leader, l’intervalle avec la voiture
devant vous et les arrêts aux stands. En essais et en qualifications, la
comparaison porte sur les meilleurs tours. Les
[couleurs des positions et des tours](#122-suivre-la-session) sont les mêmes que
dans l’Observateur. Les secondes des calques d’écart et du classement en course
indiquent depuis combien de temps la voiture de devant est passée là où se trouve
maintenant celle de derrière. Un écart constant se lit donc de la même façon en
ligne droite et dans un virage lent. Si la voiture de devant s’arrête, les
secondes diminuent à mesure que l’autre s’en approche. Après un départ arrêté, à
la connexion et après un saut dans un replay, elles apparaissent quand la voiture
de derrière atteint l’endroit où se trouvait celle de devant à ce moment-là.
Jusque-là, les calques d’écart n’affichent que la distance.

**Voiture**

| Calque | Lecture |
| --- | --- |
| **Rapport** | Rapports de marche avant en blanc, point mort (`N`) en bleu clair et marche arrière (`R`) en jaune. |
| **Voyants de régime** | Quinze voyants en ligne, comme sur le volant d’une monoplace, et la valeur en dessous. Ils s’allument un par un à partir de 60 % du régime maximal configuré : cinq verts, cinq rouges et cinq bleus, ces derniers à partir de 84 %. À 95 %, deux voyants orange se mettent à clignoter au bout de la ligne : c’est le moment de monter un rapport. Au régime maximal, les quinze passent au bleu. LFS n’indique pas le régime maximal d’une voiture, mais il allume son témoin de changement de rapport. S’il l’allume alors qu’aucun voyant de la ligne n’est allumé, le régime maximal est trop élevé pour cette voiture et la ligne affiche **Baissez le régime maximal dans Studio** jusqu’à ce que vous le changiez. |
| **Compte-tours** | Cadran à aiguille chiffré en milliers de tr/min, avec la valeur exacte en dessous. Le jaune et le rouge commencent à 84 % et 95 % du régime maximal configuré, là où s’allument les bleus et les orange du calque **Voyants de régime**. |
| **Vitesse** | Vitesse en km/h. Une voiture à l’arrêt peut donner une mesure valide de `0`. |
| **Compteur de vitesse** | Cadran à aiguille en km/h, avec la valeur exacte en dessous. Au-delà de la fin de l’échelle, l’aiguille y reste et la valeur continue d’augmenter. |
| **Pédales et direction** | L’embrayage, le frein et l’accélérateur, dans l’ordre des pédales de la voiture, se remplissent à mesure que vous les enfoncez. Le volant tourne quatre fois plus que les roues avant, pour que vous voyiez les petites corrections. La valeur est l’angle réel des roues, avec une flèche du côté où elles tournent. La direction nécessite OutSim étendu (`OutSim Opts 1ff`). Sans lui, un tiret s’affiche et le volant s’estompe. |
| **Carburant %** | Niveau de carburant à côté d’une pompe, au-dessus d’une bande graduée par quart de réservoir. Jaune sous 15 % et rouge sous 5 %. |
| **Autonomie en tours** | À côté de la pompe, l’autonomie selon votre consommation récente. Quand une estimation à l’arrivée est disponible, la marge apparaît en dessous, à côté d’un drapeau à damier, et sa couleur sert d’alerte. La marge disparaît dans la voie des stands. |
| **Adhérence** | Les quatre pneus vus du dessus, chacun à sa place autour de la voiture. Un pneu se vide à mesure qu’il perd de l’adhérence et s’allume en entier avec un symbole quand il se bloque, patine ou glisse. La section 10.5 explique les couleurs et les symboles. |
| **Évolution de l’adhérence** | Comment cette adhérence évolue d’un tour à l’autre, sous forme de lignes. Chacun de vos dix derniers tours complets porte le niveau moyen de chaque pneu sur ce tour : un tour est d’autant plus haut qu’il restait d’adhérence aux pneus. La ligne épaisse jaune, avec un point à chaque tour, est la moyenne des quatre pneus. Les lignes fines sont les pneus, chacun dans la couleur de sa roue dans **Analyse**, et à côté du dessin figure le dernier chiffre de chacun, en pour cent. **Évolution** indique de combien la moyenne change à chaque tour : rouge et négative tant qu’il reste moins d’adhérence. |
| **Accéléromètre** | Le point va là où les pneus poussent la voiture : vers le haut à l’accélération, vers le bas au freinage et du côté où vous tournez. Les anneaux sont espacés d’un demi-g, ou d’un g entier si l’échelle dépasse 3 g. Le point est vert sous 0,5 g, jaune à partir de 0,5 g et orange à partir de 1 g. S’il atteint le bord, le chiffre indique toujours le total. |

**Course**

| Calque | Lecture |
| --- | --- |
| **Drapeaux** | Deux voyants qui restent en place tant que la case est cochée. Le bleu, à gauche, s’allume avec le drapeau bleu du pilote observé. Le jaune, à droite, s’allume quand LFS signale une voiture lente ou arrêtée. Les deux peuvent être allumés ensemble. |
| **Limiteur de stands** | Reste visible tant que la case est cochée. Un voyant orange s’allume quand le limiteur est actif et clignote jusqu’à ce que vous soyez redescendu à la limite. En piste, limiteur désactivé, le panneau affiche uniquement **LIMITEUR INACTIF** et la limite de vitesse réglée pour les stands. Dans la voie des stands ou si le limiteur est activé, il indique aussi votre vitesse, l’écart par rapport à la limite et signale les excès de vitesse. |
| **Radar** | Vue à 360° des voitures proches sur un instrument rond. Votre flèche verte reste au milieu et pointe vers le haut. Les autres voitures sont des flèches aux couleurs de la [carte](#108-carte-en-direct-et-couleurs), orientées comme chacune d’elles. Le voyant d’un côté s’allume quand une voiture entre de ce côté dans l’anneau rouge. |
| **Trafic en piste** | Votre flèche verte reste au milieu d’un tronçon de piste. Jusqu’à trois voitures devant vous apparaissent au-dessus et trois derrière vous en dessous, aux couleurs de la carte. Les plus proches sont à côté de vous. La colonne de gauche indique la distance en mètres le long du circuit. En course, celle de droite indique la position. |
| **Cercle de course** | Le tour entier sous forme de cercle sur un instrument rond, la ligne d’arrivée en haut. Chaque voiture est une flèche aux couleurs de la carte, placée à la part du tour qu’elle a parcourue, et toutes tournent dans le sens des aiguilles d’une montre. Votre flèche est la plus grande. Une voiture dans la voie des stands est plus petite et se trouve à l’intérieur de la piste. Les repères en travers de la piste sont les fins de secteur, et ceux du bord divisent le tour en douze. |
| **Carte du circuit** | Suivez tout le peloton sur un circuit reconnu grâce aux positions InSim. Chaque flèche indique l’orientation de la voiture. Un repère sans direction signifie que le cap manque. |
| **Trajectoire théorique** | La piste tourne sous votre voiture, avec la trajectoire théorique dessinée. Quand la trajectoire ne passe pas sous la voiture, un voyant s’allume du côté où elle se trouve. Les chiffres sont la part de ce tour et du précédent que vous avez parcourue dessus. Voir [la trajectoire sous votre voiture](#la-trajectoire-sous-votre-voiture). |

**Évolution de l’adhérence** dessine les mêmes tours complets que **Rythme**,
et un **P** en bas marque un passage aux stands, après lequel commence une
autre ligne. Le niveau baisse quand les pneus donnent moins pour une même
conduite, et aussi quand vous leur en demandez plus : lisez-le à côté de
**Rythme**. Des tours plus lents avec moins d’adhérence restante désignent les
pneus. Des tours plus rapides avec moins d’adhérence restante signifient que
vous attaquez davantage. L’évolution se calcule sur les cinq derniers tours
depuis votre dernier arrêt, et il en faut au moins quatre.

Quand l’écart est affiché, le chiffre est vert si vous êtes au moins
1 km/h sous la limite, rouge si vous la dépassez de plus de 1 km/h et
jaune entre les deux. Respectez la limite réelle même si le chiffre
reste jaune. En cas de perte du signal, les voyants **Drapeaux**
s’éteignent et tous les panneaux s’estompent, y compris en VR.

### 10.2. Placer les fenêtres

- Le classement, les écarts, le rythme et l’évolution de l’adhérence
  apparaissent à gauche, les instruments de la voiture en bas, avec le cercle
  de course au-dessus d’eux au milieu, les alertes, le trafic et le radar à
  droite. La carte
  s’ouvre à droite sur les écrans larges et à gauche sur les écrans plus
  étroits. À sa première activation, elle essaie le côté opposé si un autre
  calque occupe son emplacement. Studio conserve les positions et les tailles
  déjà enregistrées.
- Faites glisser une fenêtre pour la déplacer. Faites glisser son coin inférieur
  droit pour la redimensionner. Le contenu s’adapte à la taille.
- Vous pouvez placer n’importe quel calque avant de lancer la capture,
  **Drapeaux** compris. Déverrouillez l’overlay et faites glisser la
  fenêtre. Tant qu’aucune donnée n’arrive, elle est assombrie et affiche
  **AUCUNE DONNÉE**.
- En bas d’**Overlay**, cochez **Verrouiller l’overlay (clics transmis au jeu)**
  pour que les clics parviennent à LFS. Décochez cette option pour déplacer ou
  redimensionner les fenêtres. LFS conserve le contrôle du clavier.

Si les données cessent d’arriver pendant environ 1,5 s, les fenêtres
s’assombrissent et affichent **AUCUNE DONNÉE**. Vérifiez que la capture
tourne et que LFS envoie la télémétrie.

Les fenêtres utilisent des lettres dessinées pour cette application, dans le
style de celles que LFS affiche pendant la conduite. Vos trois temps au tour
dans **Infos de session**, les secondes des calques d’écart, l’autonomie en
tours et les valeurs du compteur de vitesse et du compte-tours utilisent les
chiffres d’un chronomètre. Les caractères absents de ces polices, comme les
caractères chinois, utilisent une police du système.

### 10.3. Régler un calque

Sélectionnez le calque par son nom. Sous **Opacité du fond**, déplacez le curseur
ou saisissez une valeur de 0 % à 100 %. Les chiffres restent opaques et prennent
un contour sombre sur un fond peu visible. **Taille d’origine** rétablit la taille
initiale même si le calque est masqué.

| Calque | Réglage | Valeur par défaut et plage de réglage |
| --- | --- | --- |
| **Voyants de delta**, **Cadran de delta** | **Pleine échelle (±)** | 2 000 ms de chaque côté. De 200 à 10 000 ms. La même pour les deux calques. |
| **Voyants de régime**, **Compte-tours** | **Régime maximal** | 8 000 tr/min. De 2 000 à 20 000 tr/min. Commun aux deux calques. Fixe où les voyants s’allument et clignotent, la fin de l’échelle du cadran et le début de son jaune et de son rouge. |
| **Compteur de vitesse** | **Pleine échelle** | 300 km/h. De 100 à 500 km/h. La dernière valeur du cadran. |
| **Accéléromètre** | **Pleine échelle** | 2 g au bord. De 0,5 à 4 g. |
| **Limiteur de stands** | **Limite de vitesse** | 80 km/h. De 20 à 200 km/h. Alignez-la sur la limite de la session. Ce réglage modifie uniquement l’affichage. |
| **Radar** | **Échelle** | 30 m. De 5 à 200 m. |
| **Radar** | **Rouge**, **Jaune**, **Blanc** | Anneaux à 2, 5 et 12 m. Plages respectives de 0,5 à 50 m, de 1 à 80 m et de 2 à 200 m. Gardez les distances dans l’ordre croissant. |
| **Infos de session** | **Vue compacte** | Masque le classement et conserve les données du pilote et le nom du leader. Vous pouvez aussi double-cliquer sur la fenêtre déverrouillée pour changer de vue. |
| **Carte du circuit** | **Trajectoire théorique** | Désactivée. Cochez-la pour tracer sur la carte la trajectoire théorique du circuit. |

Les cadrans, le radar et le voyant du limiteur de la vue **Pilote** de
l’Observateur suivent ces mêmes réglages.

### 10.4. LFS en plein écran

Sélectionnez **Affichage et VR** sous la liste des calques. Dans
**Compatibilité de l’affichage**, le **Mode fenêtré sans bordure** garde l’overlay
au-dessus des autres fenêtres. Il est activé par défaut.

En plein écran exclusif, Windows empêche ces fenêtres de s’afficher
par-dessus le jeu. Lancez LFS en mode fenêtré ou, LFS fermé, réglez
`Full screen window 1` dans son fichier `cfg.txt`. Cette limitation du
bureau ne concerne pas le casque VR. **Configurer LFS…** le fait pour vous
avec **Mode d’affichage** réglé sur **Fenêtré**.

### 10.5. Lire l’adhérence de chaque roue

Les quatre pneus sont vus du dessus, chacun à sa place autour de la voiture. Les
deux du haut sont les pneus avant (`FL` et `FR`) et les deux du bas les pneus
arrière (`RL` et `RR`). La gauche et la droite correspondent aux côtés de la
voiture. Un pneu est rempli selon la part de sa surface de contact qui adhère
encore à la route, d’après la fraction en glissement signalée par LFS. Le niveau
est lissé pour faciliter la lecture. Un pneu vide peut encore exercer une force
importante.

La couleur suit le niveau. Elle est verte de 31 à 100 %, jaune de 16 à 30 %,
orange de 1 à 15 % et rouge à 0 %. Un pneu gris et vide est délesté ou n’a pas de
mesure. Quand un pneu se bloque, patine ou glisse, il s’allume en entier dans la
couleur de son symbole.

| Symbole et couleur | Signification |
| --- | --- |
| Cadenas sur fond rouge foncé | Blocage. La roue tourne trop lentement par rapport à la vitesse de la voiture. |
| Flèche circulaire sur fond blanc | Patinage. La roue tourne trop vite. |
| Flèche à double sens sur fond bleu clair | Glissement latéral. La roue se déplace latéralement par rapport à son orientation. |

Si un pneu fait plusieurs choses à la fois, les symboles se le partagent. Ils
restent allumés au moins une demi-seconde pour rendre les événements brefs plus
visibles, et le contour garde la couleur du niveau. Du jaune seul peut être normal
dans un virage bien négocié. Si vous voyez **aucune donnée de roue**, vérifiez les
paramètres OutSim de la section 2.

### 10.6. Estimer le carburant à l’arrivée

L’autonomie se calcule en divisant le carburant embarqué par la consommation
moyenne sur un maximum de trois tours complets récents. Il faut au moins un tour
complet entre deux passages sur la ligne d’arrivée avec des mesures valides. Les
tours avec ravitaillement, variation soudaine du niveau ou mesures manquantes sont
exclus. Quand seule l’autonomie s’affiche, le jaune avertit sous deux tours et le
rouge sous un tour.

En course sur un nombre de tours fixe, la valeur à côté du drapeau à damier estime
l’excédent ou le manque à ce rythme de consommation. Le calcul utilise le
carburant au dernier passage sur la ligne, ce qui explique que la marge puisse
rester stable alors que l’autonomie baisse. Une marge de `+0.9` signifie presque
un tour de réserve. Une marge de zéro à moins d’un demi-tour apparaît en jaune et
un manque tel que `−0.4` en rouge. La marge disparaît dès que vous avez un tour de
retard, que vous avez terminé ou que les données ne sont plus fiables.

### 10.7. Distinguer les rivaux du trafic

Utilisez **Radar** pour vérifier l’espace disponible sur les côtés. L’instrument
a un voyant rouge de chaque côté. Il s’allume quand une voiture entre de ce côté
dans l’anneau rouge, mesuré jusqu’à sa carrosserie. Avec une voiture dans
l’anneau juste devant ou juste derrière, les deux s’allument. Les anneaux jaune
et blanc ne servent que de repères de distance.

Le chiffre sur le cadran est la distance jusqu’au bord. Lorsqu’une autre voiture
approche, le radar zoome en deux étapes. Avec les réglages par défaut, la portée
passe de 30 à 15 puis à 10 m. Quand un rival suivi par les calques d’écart se
trouve au-delà du bord, une petite flèche au-dessus ou au-dessous du cadran
indique à quelle distance il est devant ou derrière.

Utilisez **Trafic en piste** pour trouver une portion dégagée. Les voitures y
sont classées par distance le long du circuit, même de part et d’autre de la
ligne d’arrivée. Le tronçon de piste n’est pas à l’échelle : la voiture suivante
est toujours une ligne plus loin. Les voitures à un tour ou plus comptent et
celles aux stands sont exclues. Une voiture à un tour peut par exemple se
trouver à 12 m tandis que votre rival pour la position est à plusieurs secondes.
Les deux indications peuvent être justes. Ce calque nécessite un circuit reconnu
et les positions InSim. **Données partielles** signale des positions manquantes
ou approximatives. Quand vous entrez dans la voie des stands, **AUX STANDS**
remplace la liste.

Utilisez **Cercle de course** pour évaluer un arrêt aux stands. Il montre le
tour entier d’un coup d’œil : la ligne d’arrivée est en haut et les voitures
tournent dans le sens des aiguilles d’une montre, si bien que la voiture qui
vous précède sur la piste est la flèche suivante dans ce sens. Le calque ne
calcule rien. Si un arrêt vous coûte un quart de tour, regardez un quart de
cercle derrière votre flèche : les voitures qui s’y trouvent sont celles parmi
lesquelles vous ressortiriez. Une voiture dans la voie des stands est dessinée
à l’intérieur de la piste, à la hauteur de l’endroit où elle se trouve. Le
cercle représente la distance le long du tour, pas le temps : les voitures se
regroupent donc dans les parties lentes. Ce calque nécessite un circuit
reconnu qui se referme sur lui-même et les positions InSim. Sans cela, la
vitre indique ce qui manque.

### 10.8. Carte en direct et couleurs

Dans **Overlay**, repérez **Course** et sélectionnez **Carte du circuit** pour
lire la légende et essayer le calque avec des données d’exemple. Cochez sa case
pour l’afficher par-dessus LFS. Il est désactivé par défaut. Il fonctionne en
essais, en qualifications et en course, indépendamment de la page Observateur.
Pour voir les trajectoires des tours enregistrés, ouvrez la
[carte d’analyse](#131-carte-du-circuit).

LFS envoie ces positions environ dix fois par seconde. L’overlay fait avancer
chaque flèche depuis sa dernière position, à la vitesse de la voiture et selon
sa rotation, pour un mouvement fluide. L’Observateur déplace les flèches entre
les positions qu’il a déjà reçues.

Le calque montre tout le circuit tant que vous ne le rapprochez pas :

1. Cliquez sur la loupe dans le coin inférieur gauche du calque, au-dessus
   de LFS.
2. Tournez la molette ou utilisez − et +. La carte rapprochée suit la
   voiture observée, nord en haut, et son titre indique combien de mètres
   elle couvre.
3. Le bouton du cadre ou un double clic ramène le circuit entier.
4. Cliquez de nouveau sur la loupe quand vous avez terminé. Jusque-là, les
   boutons restent visibles ; ensuite, ni la molette ni un clic accidentel
   ne changent quoi que ce soit.

Studio mémorise le zoom. Quand les overlays sont verrouillés, le calque
ignore la souris.

Pour voir la trajectoire théorique sur la piste, sélectionnez
**Carte du circuit** dans la liste des calques et cochez
**Trajectoire théorique**. C’est la même ligne que sur la carte de l’analyse :
la plus douce qui garde toute la voiture sur la piste. Elle ne tient compte ni
de votre voiture ni du pilote. Une carte rapprochée montre où elle passe sur la
piste.

Toutes les cartes utilisent de courts traits en travers de la piste, sans texte à
côté. La ligne d’arrivée est blanche et une flèche blanche à côté indique le sens
de circulation. Tous les intermédiaires sont gris clair. Sur les deux cartes en
direct, les marques des intermédiaires nécessitent le chronométrage standard et
des nœuds valides correspondant au tracé fourni. Le repère se trouve sur le nœud
du tracé, parfois à quelques mètres de la ligne exacte de chronométrage. Les temps
de secteur proviennent directement de LFS.

Sur l’overlay, le circuit reste fixe et chaque flèche pivote. Un carré indique
que le cap manque. Chaque voiture est la même flèche dans tous les calques et
dans l’Observateur, et seule sa couleur change. La voiture observée est toujours
vert vif. Un **P** repère les voitures dans la voie des stands. Un meilleur
chrono ne change pas les couleurs de la carte. Activez le calque distinct
**Drapeaux** pour les alertes de drapeau bleu et jaune.

Pour les autres voitures en course, « devant » et « derrière » se réfèrent au
classement. Tous les pilotes suivent le même code couleur, y compris les pilotes
IA. Les couleurs choisies dans le jeu ne modifient pas cette palette.

| Autre voiture | Devant vous | Derrière vous |
| --- | --- | --- |
| Moins d’un tour d’écart | Vert foncé | Rouge |
| Un tour complet d’écart ou plus | Jaune pâle | Rose |

L’écart en tours se mesure le long de la piste, il ne se lit pas sur les
compteurs de tours. Deux voitures qui franchissent la ligne à une seconde
d’intervalle dans le même tour restent à moins d’un tour d’écart même quand
leurs compteurs de tours diffèrent. En essais et en qualifications, ou si le
classement en course est inconnu, les autres voitures prennent une couleur
neutre.

Les couleurs vives désignent vos rivaux directs et les couleurs pâles les
voitures à un tour complet. Elles diffèrent aussi par leur clarté et restent
distinctes pour qui confond le rouge et le vert.

En course, les trois premières places sont or, argent et bronze, quel que soit
l’écart en tours. Votre voiture fait exception et reste verte même sur le
podium.

L’overlay conserve un fond uni même si vous activez la vue aérienne dans Analyse
ou Observateur. Le calque nécessite un circuit reconnu et des positions InSim. Si
le tracé manque, l’[Observateur](#122-suivre-la-session) peut encore montrer les
positions relatives des voitures sur un fond vide.

#### La trajectoire sous votre voiture

Avec **Trajectoire théorique**, vous suivez la trajectoire sans vous chercher
sur la carte. Votre voiture reste immobile tandis que la piste vient vers elle
et tourne, avec la ligne de la carte de l’analyse dessinée. Le calque nécessite
un circuit reconnu et les positions InSim.

- Quand la trajectoire ne passe pas sous la voiture, un voyant s’allume du côté
  où elle se trouve. Dirigez-vous vers ce voyant pour la rejoindre.
- Le grand chiffre est la part de ce tour que vous avez parcourue sur la
  trajectoire. Le petit, en dessous, est celui du tour précédent. LFS n’indique
  pas la largeur de chaque voiture, le calcul prend donc 1,8 m pour toutes.
- La bande à damier est la ligne d’arrivée. Les traits gris clair marquent la
  fin de chaque secteur, comme sur les cartes.
- La voie des stands apparaît à côté de la piste, dans un gris plus foncé, sur
  les 83 tracés dont le passage par les stands est connu. Tant que vous y êtes,
  le voyant reste éteint et la distance ne compte pas.
- Cliquez sur la loupe pour voir plus ou moins de piste devant vous. La molette
  et les boutons − et + fonctionnent alors comme sur la carte, et Studio
  mémorise la distance.

### 10.9. Réalisation

Sur le PC de Studio, rejoignez une session LFS en direct comme spectateur ou
ouvrez un replay multijoueur (`.mpr`) dans LFS.
[Activez InSim en local](#22-insim-dans-lfs) (`127.0.0.1`), arrêtez toute
capture et cochez **Réalisation** dans **Overlay**. Studio se connecte
directement à LFS sans lire les fichiers du jeu ni ouvrir de navigateur.
Déplacez le panneau en faisant glisser son en-tête. Il reste cliquable quand
les calques de pilotage sont verrouillés.

Si les commandes de caméra sont indisponibles, vérifiez que vous êtes spectateur
ou lisez un replay multijoueur. Quittez la vue libre (Maj+U), fermez les boîtes de
dialogue du jeu, reprenez la session et attendez qu’InSim confirme les pilotes.

Sur la [page Observateur](#121-ouvrir-la-page), les fiches des pilotes et
**Suivre sur la carte** fonctionnent indépendamment de **Réalisation**.
Choisissez le même pilote ou des pilotes différents. Pour partager le
contrôle de la caméra de LFS, utilisez le
[lien opérateur du réseau local](#partager-les-commandes-de-caméra) ou
accordez [l’autorisation de caméra à un invité](#partager-sur-internet) dans
Studio.

#### Vues et plans

- Le panneau flottant démarre par défaut en **TV**. Passez de **TV** à
  **Cockpit**, **Poursuite** ou **Aérienne** sans changer de pilote. Studio garde
  la vue choisie quand vous changez de pilote.
- Sous les vues de LFS, **Plans** en propose trois propres à Studio qui
  voyagent avec la voiture. **Avant** la regarde depuis l’avant, avec ses
  poursuivants dans le cadre. **Côté** roule à sa hauteur. **Ras du sol** la
  suit au plus près de la piste. Ils utilisent la vue libre de LFS, que
  Studio replace à chaque position de la voiture, dix fois par seconde :
  rien n’est dessiné sur l’image. Une vue de LFS met fin au plan. Échap dans
  le jeu, non : LFS ignore cette touche tant que sa caméra est déplacée.
  **Auto** garde le plan quand il passe à un autre pilote. LFS conserve le
  champ de vision du dernier plan pour sa propre vue libre (SHIFT+U).
- Le quatrième de la rangée, **Bord de piste**, ne voyage pas : ce sont des
  caméras plantées au bord de la piste, à environ six mètres de haut.
  Chacune pivote avec la voiture et resserre son objectif à mesure qu’elle
  s’éloigne, puis la suivante prend le relais le long du tour. Studio
  calcule leur emplacement à partir du tracé du circuit, environ une tous
  les 275 m et à l’extérieur des virages ; il n’y en a donc pas sur une
  configuration ouverte. Il ne peut pas savoir ce qui borde la piste : de
  temps à autre, un grillage, un mur ou un arbre se trouve devant une
  caméra. Tant que l’une d’elles est à l’antenne, **Écarter cette caméra**
  s’en passe désormais sur ce circuit, et ses voisines couvrent son tronçon
  ; **Tout rétablir** ramène celles que vous avez écartées. Studio le
  retient pour chaque circuit.

#### Panneau LFS

- **Panneau LFS** modifie l’image pour tout le monde. **Pneus (F9)** maintient le
  panneau des pneus à l’écran et **Dégâts (F10)** celui des dégâts. **Alterner**
  affiche les pneus pendant 12 secondes et les dégâts pendant 6 secondes.
  **Désactivé** ferme ces panneaux. Changer de panneau conserve **Auto** et le
  pilote actuel. L’affichage des pédales se règle séparément avant de lancer LFS.

#### Choisir le pilote

- Choisissez un pilote ou cliquez sur **Leader**. Utilisez ↑ **Pilote devant** ou
  ↓ **Pilote derrière** pour passer au voisin disponible dans le classement en
  conservant la vue. Ces boutons suivent l’ordre de la course, même si une autre
  voiture se trouve plus près en piste.
- **À l’écran** identifie le pilote confirmé par LFS. **En attente de LFS**
  signale un changement manuel en attente. Si LFS ne le confirme pas, le panneau
  vous avertit.

#### Alertes

- Le panneau répertorie toutes les alertes actives par ordre de position des
  pilotes. Faites défiler si nécessaire. Cliquez sur **Voir** pour passer au
  pilote concerné. Le bleu clair signale une lutte et vous amène au poursuivant.
  Les alertes corail identifient un contact avec une voiture, un mur ou un objet
  et indiquent l’intensité du choc quand LFS fournit la vitesse de rapprochement.
  L’orange signale les passages aux stands et le jaune les alertes de piste. Les
  alertes de stands durent jusqu’à six secondes, les contacts légers jusqu’à trois
  et les autres incidents ou alertes de piste jusqu’à cinq. Elles disparaissent
  plus tôt si la situation prend fin.
- En essais et en qualifications, une alerte signale un pilote en avance sur son
  record personnel au dernier intermédiaire. En qualifications, cet intermédiaire
  est aussi comparé au rythme de la pole provisoire.

#### Auto

- **Auto** s’active quand vous ouvrez ce panneau ou partagez la vidéo
  spectateur depuis Studio. Le chronométrage seul ne change pas la caméra.
  Auto conserve la vue choisie et adapte la durée de chaque plan à l’action.
  Il privilégie le départ, l’arrivée, les luttes en groupe et les pilotes
  qui réduisent l’écart. Il peut prolonger le plan de quelques secondes
  après un dépassement. En essais, il suit les pilotes en avance sur leur
  record personnel. En qualifications, il privilégie les tours qui
  pourraient valoir la pole, surtout dans le dernier secteur. Les chocs
  violents sont prioritaires. Pour un contact léger, cliquez sur **Voir**.
  Dans les moments calmes, Auto peut passer d’un pilote en piste à l’autre.
  Changer manuellement de pilote ou de vue désactive **Auto**. Si la course
  est relancée, **Auto** reste activé.
- Auto indique sous les alertes pourquoi il montre la voiture à l’écran :
  une lutte, un tour en amélioration, un contact, le leader. Tant qu’une
  lutte dure, Auto la montre par tranches de six secondes depuis la vue que
  vous avez choisie et depuis une autre : d’abord le plan **Ras du sol** de
  la voiture qui suit, avec sa rivale devant elle à l’image, puis son
  cockpit. Le départ d’une course se voit avec le plan **Avant** du leader,
  le peloton derrière lui. Quand la lutte ou le départ est terminé, Auto
  revient à votre vue. Si la vue choisie est l’un des plans, Auto la
  conserve.

#### Replays et skins

Dans un replay multijoueur, l’Observateur affiche *Replay* ou *Pause*. La pause
conserve les positions des voitures sur la carte et arrête **Auto**. Revenir en
arrière efface les références de chronométrage et les sélections. Sélectionnez de
nouveau les pilotes pendant que Studio reconstitue le chronométrage à partir de ce
point.

Pour demander les skins manquantes, mettez le replay en pause dans LFS et cliquez
sur **Skins…** dans le panneau du bureau. Après confirmation, LFS revient à
l’écran d’entrée et recharge le même replay à l’instant de la pause. Le
chronométrage et les sélections peuvent être réinitialisés. Vérifiez vos
paramètres LFS avant de confirmer. Les skins haute résolution peuvent coûter des
crédits LFS. LFS peut accuser réception de la demande même si les skins sont
indisponibles.

[Retour au sommaire](#sommaire)

## 11. Duplication VR

Sous Windows, branchez votre casque, lancez SteamVR et cochez
**Overlay → Affichage et VR → Dupliquer dans SteamVR**. Le programme
d’installation Windows inclut OpenVR. Si vous lancez Studio depuis les sources,
installez l’option `vr`. Les panneaux visibles apparaissent dans le casque.
Décocher un calque le masque aux deux endroits.

### 11.1. Aligner les panneaux sur votre position de conduite

Studio part de l’origine de la position assise dans SteamVR. Pour ajuster tous les
panneaux ensemble pendant la duplication, cliquez sur **Ancrer ici (3 s)**. Vous
avez trois secondes pour prendre votre position de conduite et regarder droit
devant vous, la tête droite. Cliquez de nouveau pendant le compte à rebours pour
annuler.

À la fin du compte à rebours, Studio relève une seule fois la position et le cap
horizontal du casque dans l’espace debout de SteamVR. Cette référence reste fixe
jusqu’à ce que vous désactiviez la duplication ou définissiez un nouvel ancrage.
Les panneaux restent en place quand vous tournez la tête. Ils sont indépendants du
tableau de bord virtuel de LFS. Refaites l’alignement après avoir recentré votre
vue ou changé de cockpit.

### 11.2. Placer un calque

Sélectionnez un calque dans la liste d’**Affichage et VR** ou utilisez
**Placer en VR…** sur le calque lui-même. Faites glisser le repère sur le schéma
ou utilisez les commandes pour un réglage précis.

- **Distance** règle la distance en ligne droite entre vos yeux à la position de
  référence et le centre du panneau, de 40 à 400 cm. Si vous vous penchez en avant
  ou en arrière, la distance réelle au panneau change.
- **Horizontal** va de −75° à +75°. Les valeurs positives déplacent le panneau à
  droite.
- **Vertical** va de −60° à +60°. Les valeurs positives le déplacent vers le haut.
- **Largeur** règle la largeur du panneau de 5 à 120 cm.

Studio enregistre automatiquement chaque calque, même quand SteamVR est fermé.
**Réinitialiser le calque** rétablit uniquement la position et la largeur de ce
calque en VR. La disposition sur le bureau reste indépendante. En VR, l’opacité
des fonds est de 90 %, quel que soit votre réglage sur le moniteur.

### 11.3. Vérifier la connexion

- Le texte sous la case indique l’état de la connexion, le casque connecté et si
  SteamVR affiche LFS.
- Si le suivi du casque échoue pendant l’alignement, Studio conserve la référence
  précédente. Réessayez une fois le suivi rétabli.
- Si SteamVR est indisponible, la case se décoche et un message explique pourquoi.
  Si vous fermez SteamVR, recochez la case après l’avoir relancé.

Si le casque affiche **AUCUNE DONNÉE**, vérifiez qu’une capture est en cours et
reçoit les données de LFS.

[Retour au sommaire](#sommaire)

## 12. Onglet Observateur

Suivez les essais, les qualifications ou la course dans un navigateur
avec **Observateur**. Chaque navigateur dispose de ses propres fiches et
de sa propre carte. Tous les spectateurs de la vidéo voient la même
caméra de LFS.

| Objectif | Point de départ | Conditions |
| --- | --- | --- |
| Suivre une session en direct ou un replay multijoueur | [Spectateur](#spectateur) | InSim suffit. Le chronométrage public sur ce PC fonctionne sans capture, sans vidéo et sans code. |
| Consulter la télémétrie du pilote local | [Ingénieur de course](#ingénieur-de-course) | Lancez la capture sur le PC du pilote. Le pilote doit conduire en direct. Le mode overlay seul convient aussi. |
| Suivre la session sur un téléphone connecté au même réseau | [Partager la page](#partager-la-page) · [Partager la vidéo en direct](#partager-la-vidéo-en-direct) | Ouvrez l’adresse du réseau local sur le téléphone. Pour la vidéo, saisissez dans le lecteur du téléphone le code affiché par Studio. Il est valable cinq minutes. |
| Inviter une personne sur un autre réseau | [Partager sur Internet](#partager-sur-internet) | L’invité demande l’accès depuis son navigateur. L’hôte a deux minutes pour saisir le code de l’invité dans Studio. Chaque navigateur doit être autorisé séparément. |
| Choisir l’image diffusée | [Partager les commandes de caméra](#partager-les-commandes-de-caméra) | Ce PC a l’autorisation quand vous cliquez sur **Ouvrir dans le navigateur** en mode **Spectateur**. Les autres appareils ont besoin de la vôtre. Le choix du pilote à suivre sur la carte ne change que votre carte. |
| Préparer un arrêt | [Prochain arrêt (F12)](#prochain-arrêt-f12) | Le pilote accorde une autorisation distincte. Vérifiez les consignes avant l’envoi. Le pilote décide quand rentrer aux stands. |
| Retransmettre une course avec son habillage | [Moniteur, Réalisation et habillage](#1210-moniteur-réalisation-et-habillage) | Le mode **Spectateur** et la vidéo du jeu. |
| Passer en revue les tours de votre pilote | [Tours de la session](#126-tours-de-la-session) | Le mode **Ingénieur de course**. Par Internet, l’autorisation du pilote. |

Le lien habituel du réseau local reste en lecture seule. Les invités par
Internet commencent avec un accès en lecture seule. Dans les deux modes,
la vidéo est facultative.

### 12.1. Ouvrir la page

Dans Studio, **Mode d’observation** indique comment activer le mode
**Ingénieur de course**. Sous **Accès par navigateur**, utilisez
**Autorisations locales** pour autoriser le contrôle de la caméra en mode
**Spectateur** ou les consignes d’arrêt en mode **Ingénieur de course**.
Pour les invités sur Internet, accordez les autorisations séparément à
chaque appareil. Vous pouvez cocher l’autorisation du premier invité avant
de créer le lien. Studio retient **Activer la page Observateur** après un
redémarrage.

#### Lancer LFS en spectateur sous Windows

1. Arrêtez la capture et fermez LFS. Dans **Configurer LFS… → Paramètres de
   capture…**, indiquez l’adresse de ce PC (`127.0.0.1`) comme **Hôte InSim**.
2. Sur le PC du jeu, choisissez **Observateur** → **Spectateur** dans Studio.
   En bas de l’onglet, vérifiez les deux réglages dans
   **Options de lancement de LFS** et cliquez sur **Lancer LFS en spectateur**.
   La première fois, sélectionnez le fichier `LFS.exe` sur ce PC. Studio
   mémorise son emplacement. Pour le modifier, cliquez sur **Choisir LFS.exe**.
   Le navigateur ne permet pas de lancer le jeu.
3. Studio lance LFS avec le port InSim indiqué dans **Paramètres de capture…**
   (par exemple `/insim=29999`). Inutile de saisir la commande de chat.
   Dans LFS, rejoignez une session en spectateur ou ouvrez un replay
   multijoueur. Vous choisissez la session. La capture et la vidéo gardent
   des commandes distinctes.

InSim suffit pour le chronométrage. Vous pouvez suivre la session en
spectateur sans configurer OutSim ni OutGauge.

Les deux cases sont cochées par défaut. Studio mémorise chaque choix.

- **Afficher les pédales dans LFS** active les indicateurs natifs dans
  `Screen Flags`. En replay multijoueur, ils apparaissent dans les vues
  Cockpit et Poursuite. Les vues TV et Aérienne les masquent.
- **Masquer le rétro en poursuite** masque uniquement le rétroviseur virtuel
  de la vue Poursuite (`Mirror Follow`). Les rétroviseurs du cockpit
  restent inchangés.

Décochez les deux cases pour lancer le jeu sans lire ni modifier `cfg.txt`.
Pour chaque option cochée, le lanceur intervient uniquement si le fichier
contient une seule entrée valide pour ce réglage et que sa valeur doit
changer. Il ne crée jamais de fichier manquant. À la fermeture de LFS,
le lanceur rétablit uniquement les réglages qu’il a modifiés, même si vous
quittez Studio en premier. Vos autres modifications sont conservées.

Si la restauration est interrompue, fermez LFS et rouvrez Studio. La
récupération peut aussi achever une restauration de `OutGauge Mode` laissée
en attente par une version antérieure, à condition que la valeur soit
toujours égale à 2. La récupération ne lance jamais LFS. Une fois celle-ci
terminée, cliquez de nouveau sur le bouton de lancement.

#### Spectateur

1. Utilisez le [lancement en spectateur](#lancer-lfs-en-spectateur-sous-windows)
   ou ouvrez LFS vous-même et [activez InSim](#22-insim-dans-lfs).
   Rejoignez une session ou ouvrez un replay multijoueur sur ce PC.
2. Dans l’onglet **Observateur** de Studio, cochez **Activer la page Observateur**
   ou cliquez sur **Spectateur**. Ce mode utilise le chronométrage public,
   même si vous pilotez. Les invités n’ont pas accès à votre télémétrie
   privée. Si vous partagez aussi la vidéo, ils voient ce que LFS affiche
   dans la fenêtre du jeu.
3. Quand la page est **Disponible**, cliquez sur
   **Ouvrir dans le navigateur**. Vous pouvez suivre le classement, la
   carte, les temps intermédiaires et les **Actions**. Quand la capture est
   arrêtée, la page s’ouvre avec **Réalisation** prête à l’emploi et vous
   pouvez aussi choisir la caméra. Faites un clic droit sur un pilote pour
   [le suivre sur une fiche](#125-suivi-des-pilotes).

Studio utilise les données publiques d’une capture InSim en direct si elle
est disponible. Sinon, il se connecte directement à InSim sans enregistrer
de CSV. La voiture filmée par LFS apparaît comme les autres. Changer de
caméra ne modifie ni les fiches ni la cible de la carte. Si vous arrivez
en cours de course, il se peut que la grille de départ soit inconnue.
Studio calcule le rythme et constitue l’historique à mesure qu’il reçoit
les tours et les événements.

#### Ingénieur de course

1. Pour partager votre télémétrie, [configurez OutSim et OutGauge](#21-outsim-et-outgauge).
   Pilotez en direct sur ce PC et appuyez sur **● CAPTURE**.
   L’option **Overlay seul (sans enregistrement CSV)** fonctionne aussi.
2. Dans **Observateur**, sélectionnez **Ingénieur de course** une fois que
   Studio a vérifié que la capture reçoit les données du pilote humain local.
   Cette option est indisponible pour les spectateurs, les voitures pilotées
   par l’IA, les replays et lorsque la caméra de LFS suit un pilote distant.
3. Dans le navigateur, ouvrez **Pilote** pour afficher la télémétrie du
   pilote à côté de la [vidéo facultative](#diffusion-sur-le-pc-de-lfs).
   La vidéo est désactivée au départ. Vous pouvez
   [la partager avec un autre appareil](#partager-la-vidéo-en-direct).

Sélectionnez **Spectateur** pour cesser de partager votre télémétrie sans
arrêter la capture. Sans invitation par Internet, Studio revient au mode
**Spectateur** en cas de perte des données vérifiées, de changement de
pilote ou de session, de désactivation de la page ou de redémarrage de
Studio. Sélectionnez de nouveau **Ingénieur de course** pour reprendre le
partage. Pour que votre ingénieur reste connecté entre deux courses,
consultez [Partager sur Internet](#partager-sur-internet).

### 12.2. Suivre la session

**Disponible** indique que la page peut être ouverte. En mode spectateur,
**En attente d’InSim** signifie que Studio tente de se connecter.
**InSim connecté** indique que Studio attend l’arrivée de pilotes en piste.
Pendant une capture, **En attente de la session…** signifie que les données
de session ne sont pas encore arrivées.
En cas de perte du signal, **Données en pause** indique que le navigateur
conserve le dernier classement et masque les alertes en direct jusqu’à la
reprise des mises à jour. Si le pilote ne peut plus être identifié avec
certitude, les mesures privées disparaissent chez l’ingénieur distant.
Pendant un changement de pilote, le chronométrage public reste accessible.

Ces mots sont ceux de l’onglet de Studio. La page a les siens, dans
l’en-tête : **direct**, **Replay**, **Pause**, **Différé** tant que vous
revenez en arrière dans la vidéo de **Moniteur**,
**Relais · Chronos publics** pendant un relais et
**En attente de la session…** jusqu’à l’arrivée des premières données. Après
quatre secondes sans réponse de Studio, elle indique
**Aucun signal de l’application**.

Le navigateur vérifie les mises à jour toutes les 100 ms (10 Hz). L’ordre de
course, les changements de position, les écarts en course (au dixième de
seconde), la vitesse, le rapport engagé, les commandes du pilote, la comparaison
avec le meilleur tour, le chrono du tour, la température des pneus, les drapeaux
et les alertes restent en direct. Les cartes et les instruments de la vue
**Pilote** bougent avec fluidité entre deux mises à jour, en général à 60
images par seconde, même si elles arrivent à intervalles irréguliers. Ce que
vous voyez a une fraction de seconde de retard. Cela ne demande aucune requête
supplémentaire à Studio.

Les tendances, le carburant et la différence affichée dans **Performance**
apparaissent dès qu’ils sont disponibles. Ils restent ensuite fixes jusqu’au
prochain intermédiaire ou passage sur la ligne de la voiture concernée. Sur les
circuits sans intermédiaires, ils s’actualisent une fois par tour. Un changement
de rival ou de statut, un passage aux stands ou un ravitaillement actualise
immédiatement les valeurs concernées.

Dans l’onglet, **Position** indique la place du pilote observé dans le
peloton et, en course, son retard sur le leader. **Tour** distingue le
tour du pilote de celui du leader et indique si le pilote est aux stands
ou a terminé. **Dernier tour** compare le dernier chrono au meilleur tour
personnel du pilote. **Meilleur tour** compare ce record personnel au
meilleur temps de la session.

**Session** est la même page pour tout le monde. Le mode
**Ingénieur de course** ajoute deux vues, **Pilote** et **Tours**. Changer
de vue conserve votre sélection et la voiture suivie sur la carte.

| Vue | Fonctions |
| --- | --- |
| **Session** | Suivez sur une seule page le classement, les pilotes que vous marquez, la vidéo, la carte et les **Actions**. Elle est identique dans les deux modes. |
| **Pilote** | Uniquement en mode **Ingénieur de course**. Suivez [votre télémétrie](#123-panneau-du-pilote-observé) en détail, avec les voitures qui vous entourent et les pilotes que vous suivez. Sur ordinateur, la carte et les **Actions** restent à côté. |
| **Tours** | Uniquement en mode **Ingénieur de course**. Revoyez [les tours de la session](#126-tours-de-la-session) à mesure qu’ils se terminent et comparez-en deux sur la carte, sur les graphiques et virage par virage. |
| **Carte** | Uniquement sur téléphone et sur les autres écrans étroits, qui affichent une chose à la fois. Elle réunit le circuit et le panneau [Actions](#lire-les-actions). |

Le bouton à quatre coins dans l’en-tête affiche tout l’Observateur en
plein écran. Appuyez à nouveau pour quitter ce mode. Ce bouton apparaît
si le navigateur prend en charge le plein écran pour une page entière.
Le bouton du lecteur agrandit uniquement la vidéo.

Dans **Session**, les [fiches](#125-suivi-des-pilotes) des pilotes
marqués apparaissent sous le classement. Sur ordinateur, **Agrandir** dans
l’en-tête de la carte donne au circuit la plus grande partie de la page et
**Retour** rétablit la vue précédente. Quand **Classement** est étroit, le
bouton des colonnes permet d’afficher tous les chronos. Faites défiler le
tableau horizontalement en gardant les noms fixes et appuyez à nouveau sur
le bouton pour revenir à la vue compacte.

Sur un téléphone, privilégiez une tâche par vue. Ouvrez **Carte** pour
voir le circuit et les **Actions**, puis revenez à **Session** pour
consulter le classement.

| Dans le navigateur | Informations affichées |
| --- | --- |
| En-tête | Circuit, type de session, tour du leader et progression si le nombre total de tours est connu, meilleur temps et pilote. Le voyant jaune s’allume quand LFS signale une voiture lente ou arrêtée, avec le nom des pilotes concernés à côté. Le drapeau à damier apparaît dès que la course est gagnée. Il porte aussi l’image de la barre de menus de Studio ([Personnalisation](#143-personnalisation)). |
| **Classement** | En course, les voitures sont classées par position avec l’écart au leader, l’intervalle avec la voiture précédente, les chronos au tour et les arrêts aux stands. En essais et en qualifications, le classement se fait au meilleur tour. |
| **Pilote observé** | Position, tour, écarts et [instruments](#123-panneau-du-pilote-observé) de la voiture. Les deux demi-cadrans comparent le pilote à son meilleur tour de la capture au même endroit. |
| **Circuit** | Des flèches sans numéro indiquent l’orientation de chaque voiture. Un **P** indique les voitures dans la voie des stands. Une légende à côté de la carte nomme chaque couleur utilisée. |

#### Lire la carte

- Dans les deux modes, la flèche d’un pilote sélectionné reprend la couleur
  de sa fiche. A est bleu électrique, B fuchsia, C cyan et D lilas.
  En mode **Ingénieur de course**, une fiche ne change jamais la couleur
  de votre voiture. Videz une fiche pour rétablir la couleur habituelle
  du pilote. Les affectations ne modifient pas la carte de l’overlay.
- Pour les autres pilotes, les trois premières places d’une course sont or,
  argent et bronze dans les deux modes. En mode **Ingénieur de course**, votre
  voiture reste verte même sur le podium. Le mode
  **Spectateur** affiche le reste du peloton en blanc. En essais et en
  qualifications, il classe ce trio de tête parmi les pilotes ayant effectué
  un tour chronométré. **Ingénieur de course** reprend pour le reste les
  [couleurs de l’overlay](#108-carte-en-direct-et-couleurs).
- En course, les deux modes de l’Observateur utilisent le même écart que le
  classement. Une voiture ayant au moins un tour complet de retard sur le
  leader apparaît sous forme de flèche creuse ou de carré creux si son
  orientation est inconnue. Le repère conserve sa couleur, le **P** des
  stands et son éventuel halo blanc.
- Une ligne grise indique le passage par les stands sur 83 tracés,
  dont 16 avec deux voies distinctes. Ses extrémités ne délimitent pas
  la zone de limitation de vitesse. Le **P** apparaît à côté de la voiture
  de l’entrée à la sortie des stands, y compris lors d’un drive-through.
  Un retour direct au garage retire la voiture de la carte jusqu’à son
  retour. Un petit carré indique une orientation inconnue.

#### Lire le classement

- Une position en violet signale le meilleur tour en course, la pole ou le
  meilleur tour en essais, même quand le meilleur temps est masqué. À
  égalité en qualifications, seul le premier du classement obtient la pole.
  Le dernier tour apparaît en violet pour un record de session, en vert pour
  un record personnel et en rouge pour un tour plus lent. Le classement, les
  fiches des pilotes et l’overlay de bureau **Infos de session** partagent
  ces couleurs.
- Un trait fin à côté de la position compare le temps cumulé au dernier
  intermédiaire au temps relevé au même endroit lors du meilleur tour
  complet du pilote. Le vert indique de l’avance, le rouge du retard.
  Sans intermédiaire comparable ou en cas d’égalité, le trait disparaît.
- Dans le classement de course de l’Observateur, la couleur de l’écart au
  leader ou de l’intervalle avec la voiture précédente compare les deux
  derniers points de chronométrage officiels. Le vert indique qu’il a
  diminué et le rouge qu’il a augmenté. L’adversaire doit être le même à
  ces deux points.
- Dans le classement, une flèche verte indique un gain de place et une
  rouge une perte. Elles restent visibles environ 12 s. En course, un nombre
  avec un signe à côté de la position indique le bilan depuis le départ.
  Par exemple, P5 avec `+3` indique que le pilote est parti huitième.
  Il faut avoir enregistré la grille complète avant que les voitures
  ne se mettent en mouvement.
- **Classement**, les fiches A à D et l’en-tête **Pilote** affichent les
  mêmes alertes. Seules les pénalités actives et une croix grise en cas
  d’abandon apparaissent. Dans le classement, les lettres A à D et le repère
  de suivi sur la carte identifient les voitures choisies. **Stands**
  indique le nombre d’arrêts.
- `DT` signifie drive-through, `SG` stop-and-go, et `+30 s` ou `+45 s`
  une pénalité en temps. Le libellé disparaît quand LFS retire la pénalité.
  Studio conserve l’ordre fourni par LFS sans appliquer lui-même la pénalité.
- Consultez les [Actions](#lire-les-actions) pour les drapeaux, entrées et
  sorties des stands, réparations, incidents et changements de pilote.
  Le schéma de la voiture dans **Pilote** montre vos
  [voyants du tableau de bord](#123-panneau-du-pilote-observé).
- Les [temps par secteur](#124-comparer-les-secteurs-en-direct)
  s’actualisent à chaque intermédiaire InSim et sur la ligne d’arrivée. Le
  violet marque le meilleur secteur de la session. Le vert signale un record
  personnel ou un secteur plus rapide que celui du meilleur tour du pilote.
  Le rouge indique un secteur plus lent que lors de ce tour. Les couleurs
  restent provisoires jusqu’à la fin du tour. Les secteurs précédents
  restent estompés jusqu’à leur remplacement. Deux intermédiaires donnent
  trois secteurs. Sans intermédiaires, le tableau omet ces colonnes, comme
  sur un écran étroit. Marquez un pilote pour voir ses secteurs sur une
  fiche.

#### Repérer les temps forts du peloton

- En course, recherchez les petits écarts dans **Classement**. La couleur de
  l’**Intervalle** indique si le poursuivant gagne ou perd du temps. En mode
  **Spectateur**, le [panneau de réalisation](#109-réalisation) énumère
  aussi les duels. Il y a duel lorsque deux pilotes classés à des positions
  consécutives restent à moins d’une seconde l’un de l’autre pendant au
  moins deux secondes.
- En essais et en qualifications, **Tours en amélioration** compare le temps
  cumulé au dernier intermédiaire au temps relevé au même endroit lors du
  meilleur tour complet du pilote. En qualifications, les pilotes en avance
  sur le tour de la pole provisoire à cet intermédiaire ont la priorité.
  Le bandeau au-dessus du classement affiche jusqu’à trois pilotes. Cliquez
  sur son titre pour le replier.

#### Lire les actions

Faites défiler les **Actions** sous la carte ou sous la vidéo de l’onglet
[Moniteur](#moniteur). Chaque ligne présente un événement public confirmé
reçu par l’Observateur. Le plus récent apparaît en haut. Studio conserve
jusqu’à 40 entrées en mémoire. Lorsque le journal change, le navigateur
l’actualise si la carte est visible ou si la diffusion a besoin des
événements. Activez **Temps forts uniquement** pour masquer les
intermédiaires et les temps au tour ordinaires tout en gardant les records
personnels, les records de session et les alertes.

L’Observateur et les overlays de session, de trafic et de caméra affichent
les couleurs et les symboles des noms fournis par LFS. Chaque action
conserve le nom utilisé au moment de l’événement, même si le pilote le
change ensuite ou se déconnecte. Les couleurs des noms n’influencent pas
les repères sur la carte.

- Repérez les records personnels, le meilleur tour en course ou en essais
  et la pole provisoire en qualifications. Les trois types de session
  affichent les intermédiaires et les tours chronométrés. Les courses
  indiquent également les changements de leader, les abandons et les
  arrivées. La position à l’arrivée est provisoire et n’apparaît que
  lorsque l’ordre est établi.
- Suivez les entrées et sorties des stands, le numéro de l’arrêt et les
  réparations en cours ou terminées. Les entrées de réparation précisent
  les zones concernées lorsqu’elles sont connues.
- Un changement de pilote confirmé indique le pilote qui cède le volant,
  celui qui le reprend et le tour s’il est connu. Un simple changement
  de nom ne compte jamais comme un changement de pilote.
- Les incidents comprennent les sorties de piste, les contacts avec un mur,
  les contacts entre voitures et les chocs contre des objets. Pour les
  chocs entre voitures ou avec un objet, le journal peut indiquer
  l’intensité et la vitesse de rapprochement en km/h. Un choc est léger
  en dessous de 5 km/h, modéré de 5 à moins de 20 km/h et violent à partir
  de 20 km/h. La vitesse de rapprochement ne mesure pas les dégâts.
  Un signalement de sortie de piste ne suffit pas à confirmer un raccourci.
- Les drapeaux bleus et jaunes donnent lieu à deux entrées distinctes pour
  le début et la fin de l’avertissement. Les pénalités apparaissent dès
  leur signalement. Si une pénalité disparaît ensuite, le journal identifie
  celle qui a pris fin sans en déduire la raison.

#### Suivre une voiture sur la carte

Pour localiser un pilote, cliquez ou appuyez sur sa ligne du classement, sa
flèche sur la carte, sa fiche ou son nom dans **Tours en amélioration**. La
ligne est mise en évidence et un halo blanc entoure la flèche. Si vous avez
agrandi la carte et que la voiture se trouve hors de l’image, un repère au
bord indique sa direction. Cliquez de nouveau sur le même pilote ou appuyez
sur <kbd>Échap</kbd> pour retirer la mise en évidence. Les fiches, le suivi
sur la carte et la caméra LFS restent inchangés.

Faites un clic droit sur une ligne du classement, une flèche de la carte ou
une fiche pour ouvrir le menu du pilote. Sur un écran tactile, gardez le
doigt appuyé dessus.

- Choisissez **Marquer comme** et une lettre de A à D pour attribuer une
  [fiche](#125-suivi-des-pilotes). Si le pilote a déjà une fiche, le menu
  propose **Effacer** pour cette fiche et désactive les autres lettres.
- **Suivre sur la carte**, repéré par un réticule, centre la carte sur
  cette voiture. Si vous la suivez déjà, le menu propose **Carte complète**.
- **Cadrer dans LFS** met ce pilote à l’image et conserve la vue. Cette
  commande n’apparaît que dans un navigateur
  [autorisé à piloter la réalisation](#partager-les-commandes-de-caméra).

La carte s’ouvre sur le circuit entier. Dessous, avec une opacité de 35 %,
se trouve la vue aérienne calibrée que Studio inclut pour chaque
environnement de LFS. Le suivi d’une voiture porte cette valeur à 68 % pour
rendre la chaussée plus visible aux intersections. L’Observateur fournit
uniquement l’image livrée avec Studio pour l’environnement en cours. Vos
propres images de circuits restent sur votre PC.

Une configuration ouverte, comme BL1X, n’a pas de tracé propre. La carte
s’ouvre alors sur les routes de son environnement et affiche la vue
aérienne sous les voitures avec une opacité de 68 %, sans bords de piste,
secteurs ni numéros de virage. Une voiture qui quitte ces routes reste sur
la carte. Layout Square (LA) n’a pas de routes : la carte s’y ouvre sur les
voitures et sur les endroits où elles ont roulé. La carte de **Tours**
affiche la même image sous les tours.

Sur une piste sans tracé propre, la carte apprend par où passent les
voitures. Une bande claire apparaît là où elles ont roulé et se complète
pendant les premiers tours : le parcours d’une configuration ouverte ou
d’un tracé de cônes se voit ainsi sans carte de piste. Elle dépend du
calque **Bords de piste**. La page la garde pour la session affichée et
nulle part ailleurs : une page ouverte plus tard repart de zéro, et une
nouvelle session recommence.

Avec **Calques**, dans l’en-tête de la carte, choisissez ce que la carte
trace du circuit. Ce sont les
[calques de la carte de l’analyse](#1312-calques-et-calibrage) :
**Image aérienne**, **Bords de piste**, **Numéros des virages**,
**Ligne d’arrivée et secteurs** et **Trajectoire théorique**. Tous sauf le
dernier sont cochés au départ, et un calque que le circuit n’a pas est
grisé. Le navigateur mémorise votre choix, qui vaut pour toutes les cartes
de la page. Si l’image ne se charge pas, décochez **Image aérienne** puis
cochez-la à nouveau pour réessayer.

Dans l’en-tête de la carte, utilisez **Suivre sur la carte** pour choisir un
pilote par position et par nom. La carte se centre sur cette voiture avec le
nord en haut. Les repères des intermédiaires restent visibles. Le même
réticule apparaît à côté du nom du pilote dans le classement. Ce choix ne
modifie pas la caméra de LFS.

**Trajectoire théorique** n’est proposé qu’en mode
**Ingénieur de course**. Ce calque trace en tirets blancs la ligne de la
carte de l’analyse.

Utilisez + et − ou la molette pour zoomer. Faites glisser la carte pour la
déplacer. Sur écran tactile, utilisez deux doigts pour zoomer et déplacer la
carte. Cliquez sur **Réinitialiser le zoom** ou double-cliquez en dehors des
flèches pour retrouver le cadrage initial sans changer de pilote.

Choisissez **Carte complète** dans la liste ou utilisez le bouton
**Carte complète** pour revenir en un clic. La perte de la position de la
voiture rétablit aussi la vue du circuit entier. Modifier ou vider une
fiche de pilote ne change pas la cible de la carte. Chaque navigateur
contrôle sa carte indépendamment de la télémétrie et de l’overlay.

### 12.3. Panneau du pilote observé

En mode **Ingénieur de course**, ouvrez **Pilote** pour voir la
télémétrie du pilote observé, les voyants du tableau de bord et le
**Dernier arrêt**. Dès que le pilote autorise les consignes aux stands dans
Studio, **Prochain arrêt** apparaît à côté du titre du panneau pour
[préparer l’arrêt](#prochain-arrêt-f12).

Le panneau **Pilote observé** conserve ses mesures et ses références
automatiques par secteur lorsque vous marquez d’autres pilotes. Un tiret
indique une mesure manquante. Un changement de pilote ouvre un nouvel
historique du rythme et des pneus, même si deux pilotes partagent une
voiture.

Le panneau est le tableau de bord de la voiture observée. Ses cadrans, ses
voyants et ses écrans sont ceux de l’[overlay](#101-les-26-calques), avec les
échelles et les limites que le pilote y a réglées. Chaque voiture est la flèche
qu’elle a sur la carte, de la même couleur. Sans signal, les instruments restent
en place, vides.

En course, le haut du panneau indique aussi l’écart en secondes avec les
voitures de devant et de derrière, et de combien chacun a changé au dernier
tour. Le vert est une bonne nouvelle pour le pilote observé. Il se rapproche
alors de la voiture de devant ou distance celle de derrière. À côté, trois
voyants de l’overlay sont toujours visibles. Le bleu s’allume avec le drapeau
bleu du pilote observé. Le jaune s’allume quand LFS signale une voiture lente ou
arrêtée. L’orange reste allumé tant que le limiteur de stands est activé et
clignote si la voiture dépasse la limite.

- **Δ temps** et **Δ vitesse** sont les cadrans de delta de l’overlay.
  L’aiguille est à la verticale quand le pilote est au niveau de son meilleur
  tour de la capture, au même endroit de la piste. Le vert indique un gain et le
  rouge une perte. Le temps s’affiche en direct avec une seule décimale, pour se
  lire d’un coup d’œil.
- **Performance** affiche le chrono du tour en cours. Le delta personnel
  compare le temps cumulé au dernier intermédiaire au chrono relevé au
  même endroit lors du meilleur tour. Sur la ligne, il compare le tour
  terminé au meilleur tour précédent. **Moy. 3 t.** nécessite trois tours
  complets chronométrés consécutifs sans passage aux stands. Les
  [temps par secteur en direct](#124-comparer-les-secteurs-en-direct)
  apparaissent en dessous.
- **Commandes du pilote** contient le compteur de vitesse et le compte-tours,
  dont le jaune et le rouge suivent la limite réglée par le pilote. Entre les
  deux se trouvent le rapport engagé, le volant et les pédales du calque
  **Pédales et direction**. Chaque pédale se remplit selon le pourcentage
  d’enfoncement fourni en direct par OutGauge, inscrit au-dessus. Le volant
  tourne quatre fois plus que les roues avant, pour que vous voyiez les petites
  corrections. La valeur est l’angle réel des roues en degrés, avec une flèche
  du côté où elles tournent, et nécessite OutSim étendu (`OutSim Opts 1ff`). Le
  volant que le pilote tient en main peut tourner d’un angle différent. Ces
  mesures utilisent uniquement la télémétrie du pilote local et fonctionnent
  même si la vidéo est désactivée. Un tiret (—) indique une mesure manquante.
  Une pédale à 0 % est complètement relâchée.
- **Adhérence** montre les quatre pneus vus de dessus. Les pneus avant (FL, FR) se
  trouvent au-dessus des pneus arrière (RL, RR), la gauche et la droite étant
  celles du pilote. Ce sont ceux du calque **Adhérence** de l’overlay. Chacun se
  vide à mesure qu’il perd de l’adhérence et s’allume en entier quand il se
  bloque, patine ou glisse, avec les
  [mêmes couleurs et symboles](#105-lire-ladhérence-de-chaque-roue). Sur cette
  page, un symbole reste allumé environ une seconde après la dernière détection.

  À côté des pneus, un écran montre comment leur adhérence évolue d’un tour à
  l’autre, comme le [calque de l’overlay](#101-les-26-calques)
  **Évolution de l’adhérence**. La ligne épaisse jaune est la moyenne des
  quatre pneus sur chacun des dix derniers tours complets et les lignes fines
  sont les pneus. Les chiffres à côté sont ceux du dernier tour, et
  **Évolution** indique de combien la moyenne change à chaque tour. Le nombre
  de tours figure à côté du titre. Le niveau baisse quand les pneus donnent
  moins, et aussi quand le pilote leur en demande plus : lisez-le à côté de
  **Rythme**.

  Entre les pneus, les voyants reprennent le champ `ShowLights` d’OutGauge pour
  la voiture observée, même aux stands. Un voyant moteur orange indique des
  dégâts et un voyant moteur rouge accompagné de `!` signale des dégâts graves.
  Les voyants de pression d’huile et de batterie sont rouges. Le niveau bas de
  carburant est signalé en orange. Plusieurs voyants peuvent être allumés en
  même temps. Survolez un symbole pour afficher son nom. Les lecteurs d’écran
  ont aussi accès aux libellés.

  LFS détermine quand les voyants s’éteignent. Ils disparaissent en
  l’absence de données. Un arrêt aux stands, un moteur arrêté ou une perte
  de signal ne confirme jamais une réparation. L’Observateur ne déduit
  aucun dégât sur les autres voitures.
- **Stratégie** contient les deux écrans de carburant de l’overlay. Celui du
  haut indique le carburant restant dans le réservoir. Celui du bas indique
  l’autonomie, avec
  [la consommation moyenne](#106-estimer-le-carburant-à-larrivée) à côté. En
  course à nombre de tours fixe, les pilotes dans le tour du leader ont aussi, à
  côté du drapeau à damier, une estimation à l’arrivée, en tours et en part du
  réservoir. Par exemple, avec une consommation de 2 % du réservoir par tour,
  `−0.5` tour indique un manque de 1 % du réservoir. L’estimation à l’arrivée
  disparaît aux stands, après l’arrivée ou en cas de perte du signal, et
  **Δ vitesse** affiche un tiret.
- **Trafic en piste** montre les voitures qui vous entourent sur la piste,
  comme le [calque de l’overlay](#107-distinguer-les-rivaux-du-trafic) du
  même nom. Votre ligne reste au milieu, avec jusqu’à trois voitures devant
  vous au-dessus et jusqu’à trois derrière vous en dessous, chacune avec sa
  distance en mètres. Les voitures à un tour ou plus comptent et celles aux
  stands sont exclues.
- **Cercle de course** montre toutes les voitures autour du tour, comme le
  [calque de l’overlay](#107-distinguer-les-rivaux-du-trafic) du même nom. La
  ligne d’arrivée est en haut et les voitures tournent dans le sens des
  aiguilles d’une montre, chacune avec la flèche qu’elle a sur la carte. Une
  voiture dans la voie des stands est plus petite et se trouve à l’intérieur
  de la piste. Il sert à évaluer parmi quelles voitures un arrêt aux stands
  ferait ressortir le pilote. La page ne calcule rien.
- **Radar** couvre 360° autour du pilote observé, l’avant de sa voiture orienté
  vers le haut. Il reprend la portée, les anneaux, le zoom automatique et les
  voyants de l’overlay : le voyant rouge d’un côté s’allume quand une voiture
  entre de ce côté dans l’anneau rouge. La portée figure à côté du titre. Le
  radar fonctionne même si la vidéo et l’overlay sont désactivés. Changer les
  fiches ou la cible de la carte le laisse centré sur la voiture observée. Il
  reste vide quand la position de cette voiture est perdue.
- **Trajectoire théorique** montre la piste et
  [la trajectoire sous la voiture](#la-trajectoire-sous-votre-voiture), avec la
  ligne d’arrivée, la fin de chaque secteur et la voie des stands. Les chiffres
  sont la part de ce tour et du précédent que le pilote a parcourue dessus.
- **Rythme** dessine les dix derniers tours complets du pilote observé et, en
  course, ceux des voitures devant et derrière au classement, comme le
  [calque de l’overlay](#101-les-26-calques) du même nom. Le nombre de tours
  figure à côté du titre.
- **Pneus** dessine la température de l’air dans chaque pneu, secteur par
  secteur, sur les dix derniers tours complets. Le titre affiche
  **Air par secteur °C**. Chaque pneu a la couleur de sa roue dans
  **Analyse**, et à côté de sa ligne figure la mesure actuelle. Sous le
  dessin, vous voyez quel essieu et quel côté de la voiture sont plus chauds,
  et de combien. Un `Ø` devant indique que l’on compare les moyennes des
  derniers tours complets, trois au maximum. Jusqu’au premier tour complet, et
  après un passage aux stands, ce sont les mesures actuelles qui sont
  comparées.

  Au cours d’un tour, la température de l’air varie de quelques degrés : c’est
  pourquoi chaque secteur a son point. LFS n’envoie que la température de
  l’air, si bien que l’Observateur ne juge pas si un pneu se trouve dans sa
  meilleure plage. Les températures figurent uniquement sur le panneau du
  pilote, jamais sur la carte du circuit.
- **Suivi** présente les mêmes [fiches](#125-suivi-des-pilotes) que
  **Session** pour les pilotes que vous avez marqués A, B, C ou D.
  Pour marquer un pilote sans quitter **Pilote**, faites un clic droit
  sur sa flèche sur la carte.

### 12.4. Comparer les secteurs en direct

Dans **Performance**, **Secteurs (s)** indique le temps passé dans chaque
secteur. Le classement, les fiches des pilotes et le panneau du pilote
observé s’actualisent à chaque intermédiaire. Sur un circuit à trois
secteurs, le premier intermédiaire actualise S1 tandis que S2 et S3
affichent encore les temps du tour précédent en caractères estompés.
Un tiret (—) indique qu’aucun temps n’est disponible. Le passage sur la
ligne d’arrivée confirme et met brièvement en évidence le dernier secteur
tandis que les autres s’estompent.

En mode **Ingénieur de course**, chaque différence apparaît dès que les
deux temps sont comparables. Le panneau soustrait la référence automatique
de votre temps de secteur. Une valeur négative en vert indique un gain de
temps et une valeur positive en rouge une perte.

| Session | Référence automatique | Disponibilité de la comparaison |
| --- | --- | --- |
| Essais | **Record précédent** | Chaque tour prend comme référence le meilleur tour du pilote enregistré au début de ce tour. Les temps estompés conservent la référence du tour précédent. |
| Qualifications | **Record précédent** et meilleur tour de P1, ou de P2 si le pilote observé est en tête | La même règle s’applique au record personnel. Chaque référence nécessite un temps enregistré pour ce secteur. |
| Course | **Devant** et **Derrière** au classement | Les deux voitures doivent avoir terminé le même secteur dans un tour portant le même numéro. Chaque côté s’actualise indépendamment. |

Supposons que P5 et P6 aient terminé leur tour. Pour P5, la ligne
`Derrière · P6` affiche `−0.292` en S1, `+0.230` en S2 et `−0.174` en S3.
Le poursuivant a gagné 0,230 s en S2, mais le pilote observé a été plus
rapide de 0,236 s sur l’ensemble du tour.
À la radio, vous pourriez dire « Il te reprend deux dixièmes dans le
deuxième secteur. Tu es plus rapide dans les deux autres. »

Pour vérifier si l’avance augmente, consultez **Intervalle** au classement
de la **Session**. Sur votre ligne, le vert signifie que vous vous
rapprochez de la voiture de devant et le rouge qu’elle s’éloigne. Sur la
ligne du dessous, le vert signifie que le poursuivant se rapproche de vous.

### 12.5. Suivi des pilotes

Marquez jusqu’à quatre pilotes pour garder un œil sur leurs performances :
ouvrez le [menu](#suivre-une-voiture-sur-la-carte) d’un pilote et choisissez
**Marquer comme** avec une lettre de A à D. Chaque pilote ne peut avoir
qu’une seule lettre. Pour la libérer, choisissez **Effacer** dans ce menu.

Les fiches sont identiques dans les deux modes. Elles apparaissent sous le
classement dans **Session**, sous l’image dans **Moniteur** et dans
**Pilote**. Cliquez sur une fiche pour localiser son pilote au classement
et sur la carte.

Chaque fiche indique la position, le nom et la vitesse du pilote, son tour,
l’écart avec le leader, l’intervalle avec la voiture de devant, le dernier
tour, la moyenne sur trois tours, le meilleur tour et tous les secteurs. Les
temps et les couleurs sont ceux du classement. Les seules alertes sont les
pénalités actives et une croix grise en cas d’abandon.

En essais et en qualifications, l’écart se mesure par rapport au meilleur
tour de la session. À la place de l’intervalle, `Δ S1`, `Δ S2` ou `Δ S3`
compare le tour en cours au meilleur tour du pilote jusqu’à cet
intermédiaire, si les intermédiaires de ce tour sont disponibles.

La vitesse s’affiche en km/h, y compris aux stands lorsque LFS la
communique. Une voiture à l’arrêt affiche `0`. Un tiret indique l’absence de
relevé InSim récent.

Lors d’un changement de pilote, les fiches, le halo blanc et le suivi sur
la carte restent associés à la voiture. Le nom et ses couleurs s’adaptent
au nouveau pilote. Consultez les [Actions](#lire-les-actions) pour connaître
les pilotes sortant et entrant et le tour, s’il est connu.
Une voiture de remplacement ne peut pas hériter de la sélection.

**Moy. 3 t.** inclut les tours enregistrés avant l’ouverture de la page.
Pour le pilote observé, elle correspond à la valeur du
[panneau du pilote](#123-panneau-du-pilote-observé). Pour les autres
pilotes, le premier passage sur la ligne après la connexion d’InSim ou une
interruption de la série fixe le point de départ. Le même pilote doit
ensuite effectuer trois tours chronométrés consécutifs sans passer par les
stands. Un tiret (—) apparaît tant que la moyenne n’est pas fiable.

En mode **Ingénieur de course**, un point vert identifie le pilote observé
au classement. Pour le comparer aux voitures de devant et de derrière,
utilisez les
[références automatiques](#124-comparer-les-secteurs-en-direct).

### 12.6. Tours de la session

En mode **Ingénieur de course**, ouvrez **Tours** pour revoir les tours de
la session à mesure que le pilote les boucle et pour en comparer deux. La
vue reprend les tours complets et chronométrés que la capture enregistre :
avec **Overlay seul (sans enregistrement CSV)**, elle reste donc vide. Une
autre voiture, un autre circuit ou un autre pilote font repartir la liste
de zéro.

La page ne fait que montrer les tours. Elle n’offre aucun moyen de les
enregistrer et ne garde rien sur l’appareil de l’ingénieur : fermer la
page les efface. Les fichiers restent sur le PC du pilote.

Sur ce PC et sur votre réseau local, **Tours** apparaît dès que la page
affiche la télémétrie du pilote. Un invité sur Internet ne l’obtient que
tant que vous cochez
[**Laisser cet ingénieur voir mes tours**](#partager-sur-internet) pour
cet appareil.

Le premier bloc porte sur le relais en cours.

- Quatre chiffres le résument : **Meilleur tour**, **Temps moyen** avec le
  nombre de tours pris en compte, **Meilleur tour théorique**, qui
  additionne les meilleurs secteurs, et **Conso par tour** avec le nombre
  de tours que permet le carburant restant. La moyenne écarte un départ
  depuis la grille et les tours d’entrée et de sortie des stands.
- La liste place le tour le plus récent en haut, avec son temps, ses
  secteurs et le carburant consommé, en part du réservoir. Le vert signale
  le meilleur tour et le meilleur secteur de chaque type. **Départ** et
  **Stands** signalent un départ depuis la grille et un tour avec un arrêt
  aux stands. Dès qu’il y a deux relais, chacun a son titre.
- **Rythme** trace les temps du relais, avec un point vert sur le meilleur
  tour et des points gris sur ceux qui ne comptent pas. À côté du titre
  figurent la tendance en secondes par tour et **Régularité**, la
  dispersion des temps.
- **Vitesse maximale** trace la vitesse la plus élevée de chaque tour du
  relais, avec un point vert sur les tours qui ont atteint le meilleur
  chiffre, lequel figure à côté du titre. Une aspiration, le vent ou une
  voiture endommagée s’y voient.

Le second bloc compare deux tours. Le tour examiné, marqué `L`, est le plus
récent tant que **Suivre le dernier tour** est coché. Cliquez sur un tour
de la liste, ou choisissez-le dans la première liste déroulante, pour en
examiner un autre. La référence, marquée `R`, est le meilleur des autres
tours, sauf si vous en choisissez une dans la seconde liste déroulante. Le
grand chiffre à côté est l’écart entre les deux temps. Un tour unique est
affiché seul.

La carte est celle des autres vues, avec les mêmes **Calques**, le même
zoom et les mêmes gestes. Elle trace les deux tours, et une voiture marque
l’endroit que vous examinez sur les graphiques. La liste à côté de
**Calques** choisit ce qui colore le tour, comme
[sur la carte de l’analyse](#1311-colorer-les-tours) : **Tour**,
**Temps gagné / perdu**, **Vitesse**, **Accélérateur / frein** ou
**État des pneus**. Tant que vous n’avez rien choisi, deux tours sont
colorés selon le temps gagné ou perdu et un tour seul garde sa couleur. Un
choix pour lequel la capture n’a pas de données est grisé. L’échelle se
trouve sous la carte, et le navigateur mémorise votre choix.

**Virage par virage** est le [tableau de
Studio](#51-comparer-un-virage-à-la-référence), avec les mêmes colonnes. Le
chiffre entre parenthèses donne l’écart avec la référence et, pour les
pédales, le nombre de mètres plus tôt ou plus tard sur la piste. **Lignes
droites** et **Tour** complètent le total : la somme des lignes donne
l’écart entre les deux tours. Cliquez sur un virage et la carte zoome
dessus, les graphiques le montrent avec 100 m de chaque côté et la voiture
se place à son point de corde. Cliquez sur **Tour** pour revoir le tour
entier.

Dans **Au-delà de la limite [s]**, chaque chose que les pneus ont faite
porte un petit signe de la couleur de son voyant sur les pneus, avec ses
secondes : rouge pour le blocage, blanc pour le patinage et bleu pour la
glisse. La glisse indique l’essieu qui a glissé, **Avant** ou
**Arrière**, ou les deux sur deux lignes. Chaque type garde la même place
d’une ligne à l’autre, et pointer un signe indique ce que c’est.

Les graphiques tracent **Δ temps**, **Vitesse**, **Accélérateur et frein**,
**Direction** et **Rapport** le long du tour, avec la référence en
tirets. Les bandes numérotées à l’arrière-plan sont les virages. Passez
le pointeur sur les graphiques, ou touchez-les, pour lire les deux tours à
cet endroit et y voir la voiture sur la carte. L’endroit reste marqué
quand le pointeur s’en va. Zoomez avec la molette, avec deux doigts ou
avec + et −. Une fois le zoom appliqué, faites glisser avec la souris pour vous
déplacer le long du tour. **Réinitialiser le zoom** ou un double-clic affichent à
nouveau le tour entier.

La seconde liste déroulante propose aussi **Autres voitures** : le
meilleur tour de chacune des autres voitures de la session en cours, le
plus rapide d’abord, avec le nom de qui l’a fait. Choisissez-en un pour
placer le tour de votre pilote à côté. LFS indique où se trouve chaque
voiture dix fois par seconde, et rien de ses pédales. Ce tour a donc le
temps le long du tour, la vitesse et la trajectoire sur la carte, et
**Accélérateur et frein**, **Direction** et **Rapport** ne montrent que
votre pilote. Dans **Virage par virage**, **Ralentit [m avant]** prend la
place de **Frein [m avant]** : l’endroit où chacun a commencé à perdre de
la vitesse avant le point de corde, c’est-à-dire là où un pilote lève le
pied quand il le fait avant de freiner. Les temps au tour sont ceux de
LFS, et le temps de chaque virage est donné au centième de seconde.

Le tour d’une autre voiture compte une fois que LFS l’a chronométré, et
seulement si la voiture l’a fait de la ligne à la ligne sans passer par
les stands, sans réinitialisation et sans trou dans ses positions. Les
tours sont ceux de cette session : un redémarrage les oublie. Ils sont
proposés sur les circuits dont l’application a une table, dès que votre
pilote a un tour auquel les comparer. En ligne, la position d’une voiture
qui accuse du retard est moins exacte, et son tour aussi.

### 12.7. Arrêts aux stands

Avec l’autorisation du pilote, l’ingénieur de course prépare le prochain
arrêt depuis la page et lit ce qu’a fait le dernier.

#### Prochain arrêt (F12)

Dans Studio, le pilote peut autoriser un ingénieur de confiance à préparer
le prochain arrêt depuis son navigateur. Le pilote décide quand rentrer
aux stands. Utilisez une capture en direct avec InSim sur le même PC que
Studio et LFS. La vidéo est facultative.

1. Dans **Observateur → Ingénieur de course**, attendez que Studio identifie
   le pilote local en piste. Le lien de chronométrage habituel reste en
   lecture seule. Sur ce PC, cochez
   **Autoriser les consignes pour le prochain arrêt (F12)**, puis cliquez
   sur **Ouvrir dans le navigateur**. Pour un autre appareil sur un réseau
   local de confiance, utilisez **Copier le lien des commandes des stands**.
   Gardez ce lien confidentiel. Toute personne qui le détient peut modifier
   les consignes pour cet arrêt. À chaque arrêt, cochez de nouveau la case
   et utilisez un nouveau lien.
2. Sur Internet, cochez **Confier mes arrêts à cet ingénieur (F12)** sur la
   ligne de l’appareil connecté. Choisir un autre appareil lui transfère les
   commandes. En course, l’entrée dans la voie des stands ou un changement
   de pilote suspend cette autorisation. Elle reprend sans nouveau code
   quand vous reprenez la piste au volant de la même voiture dans la même
   course, à condition que cet appareil soit toujours autorisé. Décochez la
   case pour révoquer l’autorisation, même pendant la suspension. Hors
   course, accordez de nouveau l’accès à chaque arrêt. Vous pouvez aussi
   cocher cette case [avant de créer le lien](#partager-sur-internet).
3. Dans le navigateur, ouvrez l’onglet **Pilote** et sélectionnez
   **Prochain arrêt** à côté de **Pilote observé**. Ce raccourci apparaît si
   vous avez l’autorisation et que la voiture peut recevoir des consignes. Ouvrir le
   panneau n’envoie aucun ordre. Dans **Autonomie visée (tours)**, indiquez
   l’autonomie totale souhaitée à la sortie des stands pour un arrêt immédiat,
   avec au maximum une décimale. S’il vous reste 3 tours de carburant et que
   vous saisissez `8,5`, il faut du carburant pour 5,5 tours supplémentaires.
   Laissez le champ vide pour conserver la consigne de carburant de F12.
   Saisissez `0` pour éviter le ravitaillement. Si vous avez déjà assez de
   carburant, l’aperçu indique **Sans ravitaillement** et la confirmation
   envoie zéro.
4. Une autonomie visée supérieure à zéro nécessite une mesure de la
   consommation. L’Observateur calcule le niveau de carburant nécessaire,
   plafonné à 100 % du réservoir. Il en soustrait le niveau actuel et
   arrondit la quantité à ajouter au point de pourcentage supérieur.
   Par exemple, pour 5,5 tours à 3 % du réservoir par tour,
   il faut ajouter 16,5 %. Si la place le permet, LFS reçoit une consigne
   de 17 %. Vérifiez l’autonomie estimée dans le brouillon puis dans le
   récapitulatif. L’estimation tient compte de la place disponible dans
   le réservoir. L’arrondi peut donner un peu plus que demandé. Même un
   plein peut s’avérer insuffisant.
   Dans une course à nombre de tours fixe, la marge à l’arrivée compare
   cette autonomie à la distance restante jusqu’au drapeau à damier,
   fin du tour en cours comprise. Les deux valeurs sont en tours.
   Le rouge indique un manque de carburant, le jaune une réserve inférieure
   à un demi-tour et le vert une réserve d’au moins un demi-tour.
   La marge reste masquée sans référence valide ou si vous avez au moins
   un tour de retard.
5. Pour afficher les litres à ajouter avec l’estimation en tours, le pilote
   peut confirmer la capacité du réservoir à partir du fichier
   `CAR_info.bin` correspondant dans le profil Studio. Ne confirmez que si
   la valeur correspond au plein de cette voiture. Pour un mod, nommez le
   fichier exporté avec son identifiant à six caractères, par exemple
   `012abc_CAR_info.bin`. La case se trouve sous **Autorisations locales**
   dans Studio et indique « Réservoir », la voiture et les litres.
6. Choisissez si les dégâts doivent être réparés. Dans **Changement de pneus**,
   sélectionnez **Toujours**, **Jamais** ou **Selon l’usure** avec un seuil
   en pourcentage. **Gomme avant** et **Gomme arrière** définissent le type
   de pneu de chaque essieu. La pression en bars et le carrossage en degrés
   restent visibles, en mode **Par roue** au départ. Choisissez **Par essieu**
   pour régler les deux côtés ensemble. Cela peut copier les réglages de
   gauche à droite. Pour conserver le réglage de symétrie de F12, ne touchez
   ni au sélecteur ni à ces champs. Vous ne pouvez modifier l’inclinaison
   d’un aileron que si la voiture permet ce réglage.
7. **Vérifier les modifications** ouvre le récapitulatif. Utilisez **Retour**
   pour le modifier. Seul **Confirmer et envoyer** transmet l’ordre à LFS.
   Faites-le avant d’entrer dans la voie des stands. Si un nouveau relevé de
   carburant modifie l’ordre, vérifiez l’estimation révisée. Après l’envoi,
   la quantité de carburant commandée reste fixe malgré la consommation.
   LFS applique les limites de la voiture et peut retenir une autre valeur.
   Les réponses indiquent les pressions en bars, comme le formulaire.
   En l’absence de réponse, le réglage reste à confirmer. Vérifiez F12 avant
   de réessayer. Une réponse confirme le réglage accepté par LFS. Consultez
   **Dernier arrêt** pour connaître les travaux effectués. Vérifiez et
   confirmez chaque nouvel ordre. Une reconnexion ne renvoie jamais un
   ancien ordre.

**Effacer le brouillon** agit uniquement dans ce navigateur.
Après **Annuler les réglages prévus**, choisissez **Confirmer l’annulation**
pour valider. Les modifications en attente demandées par le pilote sont
également annulées. Cette commande réinitialise la symétrie et conserve
les consignes de carburant et d’usure des pneus. Vérifiez le choix de
réparation dans F12. Révoquer l’accès laisse dans le jeu les consignes
déjà envoyées.

**Dernier arrêt** est disponible dans **Pilote** même sans accès aux
commandes F12. Dès que LFS signale la fin d’un arrêt, le temps d’immobilisation
s’affiche. Si les détails de l’intervention sont disponibles, le panneau
indique aussi le numéro de l’arrêt, les tours accomplis, les pneus montés
ou conservés à chaque roue, le ravitaillement, les réparations et les
modifications de réglage. Un tiret indique un pneu inconnu. Si l’Observateur
détecte la sortie des stands, il peut enregistrer l’autonomie estimée à la
sortie et la marge prévue à l’arrivée. Après un ravitaillement, un nouveau
passage sur la ligne peut être nécessaire pour calculer la marge.

### 12.8. Partager avec d’autres appareils

La page s’ouvre sur ce PC. D’autres appareils l’ouvrent par votre réseau
local ou, avec un lien privé, par Internet.

#### Partager la page

L’accès depuis d’autres appareils est désactivé au départ. Pour un invité
extérieur à votre réseau, consultez [Partager sur Internet](#partager-sur-internet).
Pour un autre appareil de votre réseau local, suivez les étapes ci-dessous.
Studio conserve le réglage du réseau local après un redémarrage.

1. Connectez les appareils au même réseau de confiance et cochez
   **Autoriser l’accès depuis mon réseau local**. Windows peut vous demander
   une autorisation.
2. Cliquez sur **Copier l’adresse** et ouvrez le lien sur l’autre appareil.
   Si plusieurs adresses sont disponibles, **Copier les adresses** en copie
   une par ligne. Choisissez celle du réseau commun aux deux appareils.
   L’adresse `127.0.0.1` fonctionne uniquement sur l’ordinateur qui héberge
   la page.

La page locale utilise HTTP et ne demande aucun mot de passe. Quand l’accès
au réseau local est activé, tout appareil qui peut joindre l’adresse et le
port peut suivre la session, y compris la télémétrie et les tours du pilote
en mode **Ingénieur de course**. Le code vidéo protège uniquement l’accès
au flux.
Studio essaie d’abord le port 8765. S’il est occupé, Studio choisit un port
libre et l’inclut dans l’adresse. Copiez à nouveau le lien s’il change.

Pour réserver la page à ce PC, décochez l’accès depuis le réseau local et
mettez fin à toute invitation par Internet. Pour fermer la page à tout
le monde, décochez **Activer la page Observateur**.

#### Partager sur Internet

Un lien privé permet de connecter jusqu’à deux navigateurs à la fois en mode
**Spectateur** ou **Ingénieur de course**. Chaque navigateur doit obtenir
l’accord de l’hôte et dispose au départ d’un accès en lecture seule. Chaque
invité peut marquer jusqu’à quatre pilotes et suivre une voiture sur la
carte indépendamment de la caméra de LFS.

1. Sur le PC Windows du jeu, ouvrez **Observateur** et cochez
   **Activer la page Observateur**. Laissez **Autoriser l’accès depuis mon réseau local**
   décoché. Si vous partagez déjà une vidéo en local, cliquez d’abord sur
   **Arrêter la vidéo**.
2. Choisissez **Spectateur** pour le chronométrage public. Un lien de
   spectateur ne donne jamais accès à la télémétrie privée, même si vous
   prenez le volant. Pour inclure le carburant, les pneus et les commandes
   du pilote, lancez la capture et sélectionnez
   [**Ingénieur de course**](#ingénieur-de-course) dès que Studio a vérifié
   l’identité du pilote local. Si vous n’avez pas encore pris la piste,
   utilisez l’option de l’étape 4.
3. Ouvrez **Partager sur Internet**. Sur le PC du jeu, utilisez la dernière
   version stable officielle de `cloudflared` pour Windows. Si Studio ne la
   trouve pas, **Télécharger cloudflared** ouvre la page de téléchargement.
   Enregistrez le fichier sur un disque local. Cliquez sur
   **Choisir cloudflared.exe** et sélectionnez `cloudflared.exe` ou
   `cloudflared-windows-amd64.exe`.
4. Pour établir la connexion avant de quitter le garage, cochez
   **Inviter mon ingénieur avant de prendre la piste**. Cette option
   apparaît lorsque la capture est en cours et qu’InSim est connecté, mais
   que LFS ne vous a pas encore identifié comme pilote local. Votre
   ingénieur peut attendre même si d’autres voitures sont déjà en piste.
   Pour ajouter la vidéo, cochez **Inclure la vidéo du jeu en direct**.
   Cochez **Son de LFS** pour inclure le son du jeu. L’invité voit tout ce
   qui apparaît dans la fenêtre du jeu, y compris les menus et le chat. Pour
   décider dès maintenant de ce que votre invité pourra faire, cochez
   **Laisser mon invité choisir le pilote et la caméra LFS** ou, pour un
   ingénieur, **Confier mes arrêts à cet ingénieur (F12)**. Le premier
   appareil que vous autorisez reçoit cette autorisation dès que LFS le
   permet.
5. Cliquez sur **Créer un lien privé**. L’*étape 1* affiche le temps écoulé.
   Studio attend jusqu’à deux minutes pour établir la connexion, puis
   jusqu’à quinze minutes pour que Cloudflare publie l’adresse dans le DNS.
   Vous pouvez interrompre l’attente. L’*étape 2* affiche l’adresse dès
   qu’elle est disponible. Cliquez sur **Copier le lien privé** et envoyez
   le lien par message privé, par exemple sur Discord ou Telegram.
   Si aucun navigateur n’est associé, le lien expire au bout de 10 minutes.
6. Votre invité ouvre le lien et clique sur *Demander l’accès*. Son
   navigateur affiche un code à six chiffres. Demandez-lui de garder la page
   ouverte et de vous lire les chiffres pendant un appel ou de vous les
   envoyer par une messagerie de confiance.
7. Sur le PC du jeu, saisissez les six chiffres dans le champ de l’*étape 3*
   et cliquez sur **Autoriser** avant la fin du compte à rebours. Le code
   est valable deux minutes au maximum et expire au plus tard en même temps
   que le lien. Tant que le lien est actif, votre invité peut cliquer sur
   *Demander un nouveau code*. Si vous avez autorisé l’accès juste avant
   une coupure, le navigateur vérifie d’abord s’il a déjà l’autorisation.
   Validez uniquement le code reçu de la personne que vous souhaitez inviter.
   Le code vidéo local de Studio est distinct.
8. Pour ajouter un deuxième navigateur, par exemple sur un téléphone en
   plus d’un PC, attendez que le premier soit connecté. Cliquez sur
   **Ajouter un appareil** dans Studio. Le même lien privé accepte alors
   un deuxième navigateur pendant 10 minutes. Actualisez la page si vous
   l’aviez ouverte trop tôt. Répétez les étapes 6 et 7 avec le code du
   deuxième navigateur, même si les deux ont la même adresse IP. Studio
   affiche **Appareil 1** et **Appareil 2** dans l’ordre des autorisations.
9. Si vous avez inclus la vidéo, chaque invité peut appuyer sur
   **Voir le direct** dans **Session**. Studio commence à capturer la
   fenêtre du jeu dès que le premier spectateur se connecte. Le lecteur
   démarre en sourdine. Cliquez sur **Activer le son** si le son du jeu est
   disponible. Sur Internet, la vidéo est uniquement en direct, sans pause
   ni retour en arrière.

Les deux modes de partage par Internet visent une résolution maximale de
1920 × 1080 à 30 images/s. Studio conserve les proportions de la fenêtre
sans agrandir les petites fenêtres. Vous pouvez
[vérifier l’image reçue dans le lecteur](#utiliser-le-lecteur).

Chaque navigateur conserve son propre cookie de session. Aucun compte n’est
nécessaire. Fermer ou recharger un onglet conserve son autorisation.
Rouvrez le lien dans le même navigateur tant qu’il possède ce cookie. Si
vous rechargez rapidement le même onglet pendant le direct, l’Observateur
tente de rétablir la connexion en sourdine si le navigateur est toujours
autorisé. Au besoin, appuyez de nouveau sur **Voir le direct**.

*Laisser un ingénieur voir vos tours.* En mode **Ingénieur de course**,
cochez **Laisser cet ingénieur voir mes tours** sur la ligne de l’appareil
autorisé pour donner à ce navigateur la vue
[Tours](#126-tours-de-la-session). Chaque appareil a sa propre case.
Décochez-la pour lui retirer les tours.

*Entre les courses.* Votre ingénieur reste associé pendant les passages
aux stands, les redémarrages de course et les changements de session.
Si la capture ne peut pas vérifier l’identité du pilote local, **En attente du pilote**
remplace les mesures privées. Les données réapparaissent automatiquement
dès que LFS vous identifie à nouveau.

*Changements de pilote.* Quand un autre pilote prend le volant de votre
voiture, l’ingénieur distant ne voit que le chronométrage public. Les
commandes sont désactivées et la vidéo se met en pause. Si vous diffusiez
la vidéo, le navigateur tente de la relancer à votre retour. Les
[commandes des stands](#prochain-arrêt-f12) ont leur propre autorisation.

*Mettre fin à l’accès.* Cliquez sur **Déconnecter** sur la ligne d’un
appareil dans Studio pour retirer l’accès à ce navigateur. Un invité peut
aussi cliquer sur **Déconnecter** dans son navigateur et confirmer.
L’autre navigateur reste connecté. Le partage prend fin à la déconnexion
du dernier appareil. **Arrêter le partage** dans Studio met fin à l’accès
pour tous. Le partage s’arrête aussi si vous changez manuellement de mode
ou d’accès réseau, si vous désactivez la page Observateur, si vous quittez
Studio ou si le tunnel est interrompu. Créez un nouveau lien pour modifier
les autorisations vidéo.

Cloudflare traite la page, l’image de son en-tête, l’image du circuit, les
données de session, la télémétrie et les tours du pilote partagés, les
choix de caméra autorisés et les informations de connexion échangées au
démarrage de la vidéo. Le service
temporaire Quick Tunnel est destiné aux essais et ne garantit pas sa
disponibilité. Partagez uniquement les données que vous acceptez de
transmettre par ce service.

Les deux spectateurs partagent une seule capture Windows. Le PC du jeu
encode et envoie un flux WebRTC distinct à chaque spectateur connecté.
Prévoyez donc un débit montant suffisant pour les deux. La vidéo et le son
facultatif vont directement à chaque spectateur sans passer par le tunnel.
Le serveur STUN de Cloudflare aide chaque appareil à connaître son adresse
publique. L’hôte et chaque spectateur peuvent voir leurs adresses IP
publiques respectives. Aucun relais ne transporte les flux multimédias.
L’adresse IPv4 publique de chaque spectateur doit correspondre à celle
utilisée pour ouvrir la page. IPv6, un VPN, un NAT restrictif ou le blocage
d’UDP peuvent empêcher la transmission vidéo. Si seule la vidéo échoue, le
chronométrage, la carte, les fiches des pilotes et la télémétrie partagée
restent disponibles.

Quand la vidéo échoue, la page indique où : le navigateur de l’invité n’a
fourni aucune adresse IPv4 publique que l’hôte puisse vérifier ; le PC de
l’hôte n’a trouvé aucune adresse publique ou n’a pas pu capturer la fenêtre
de LFS ; le réseau de l’hôte utilise un port public différent pour chaque
destination ; il n’y a pas eu de chemin direct entre les deux réseaux ; ou
la connexion a été perdue après avoir commencé. Studio consigne la même
cause dans son journal, sans adresses.

### 12.9. Vidéo

La page peut afficher l’image du jeu. Studio capture la fenêtre de LFS, ou
le navigateur du PC de LFS la partage.

#### Diffusion sur le PC de LFS

Pour regarder en direct sous Windows, utilisez **Partager la vidéo de LFS**
dans Studio. L’installateur Windows inclut les composants vidéo. Si vous
utilisez le code source sous Windows, ajoutez-les avec
`pip install -e ".[studio,video]"`.
Pour revoir en local une action récente pendant une session en direct,
utilisez le [sélecteur de fenêtre du navigateur](#choisir-la-fenêtre-dans-le-navigateur).

Gardez une seule fenêtre LFS ouverte, non réduite, avec le rendu actif.
Pour jouer en plein écran, utilisez le mode sans bordure. Le plein écran
exclusif peut donner une image vide. Au volant, choisissez la vue Cockpit
dans LFS. Le partage vidéo en mode Spectateur depuis Studio active **Auto**.
Le mode **Ingénieur de course** conserve la vue du pilote.

#### Partager la vidéo en direct

Ces étapes utilisent le code vidéo local. Pour une invitation privée par
Internet, consultez [Partager sur Internet](#partager-sur-internet).

1. Activez la page Observateur. Pour regarder sur un téléphone, une tablette
   ou un second PC, [activez l’accès depuis le réseau local](#partager-la-page)
   sur un réseau de confiance au préalable. La page et les demandes de
   connexion utilisent HTTP sans chiffrement. Si vous regardez la vidéo sur le PC de LFS,
   laissez l’accès réseau désactivé.
2. Sur le PC de LFS, ouvrez **Observateur** → **Vidéo et audio** dans Studio.
   La vidéo et le son sont désactivés au départ. Cochez **Son de LFS** si vous
   le souhaitez, puis cliquez sur **Partager la vidéo de LFS**. Seule une
   personne devant ce PC peut lancer le partage. Studio affiche un code à six
   chiffres à usage unique.
3. Choisissez un navigateur compatible WebRTC. Sur ce PC, cliquez sur
   **Ouvrir dans le navigateur** pour utiliser l’adresse `127.0.0.1`. Si
   l’accès depuis le réseau local est désactivé, la vidéo se connecte toute
   seule. Sur un autre appareil, ouvrez l’adresse réseau habituelle affichée
   par Studio.
4. Repérez le lecteur dans **Session**. S’il n’est pas encore
   connecté, saisissez le code et appuyez sur **Connexion**. Vous disposez
   de cinq minutes pour vous connecter. Ce délai s’applique uniquement à
   l’établissement de la connexion. Le lecteur démarre en sourdine. Appuyez
   sur **Activer le son** pour entendre le jeu.

Si le même onglet du spectateur se recharge dans les 15 secondes,
l’Observateur tente de rétablir la connexion à Studio. Prévoyez une courte
pause. Le lecteur redémarre en sourdine. Cette reprise fonctionne uniquement
pour un spectateur déjà connecté. Le code reste à usage unique.
**Arrêter la vidéo** et les changements de mode annulent la reprise.

Si le chronométrage s’interrompt mais que la vidéo continue d’arriver, la
lecture se poursuit. Si le navigateur perd momentanément le contact avec
Studio, laissez l’onglet ouvert pendant la tentative de reconnexion.

Le chronométrage fonctionne sans code. Il faut un nouveau code pour regarder
dans un autre onglet ou sur un autre appareil, si le code expire ou si la
reconnexion échoue. Dans Studio, cliquez sur **Arrêter la vidéo** si le
partage est toujours actif, puis sur **Partager la vidéo de LFS**. Après
cinq codes erronés, le lecteur demande d’attendre 30 secondes.

Studio lance Windows Graphics Capture uniquement à la connexion du
spectateur. La capture se limite à la fenêtre du jeu appartenant à `LFS.exe`.
Le bureau, les autres fenêtres, le microphone et la webcam restent privés.
Le navigateur qui reçoit la vidéo n’a besoin d’aucune autorisation de
partage d’écran. Le code ne donne aucun contrôle sur la caméra.
Pour cette connexion locale, WebRTC transmet l’image en direct à un seul
spectateur. Les deux modes visent une résolution maximale de 1920 × 1080
à 30 images/s. Studio conserve les proportions de la fenêtre sans agrandir
les petites fenêtres. Si le PC met trop de temps à encoder plusieurs images
de suite, Studio peut passer en 720p et réessayer la résolution initiale
une fois les ressources disponibles. Il n’y a pas de mémoire tampon pour
revoir les images, même sur le PC de LFS.

**Son de LFS** capture le son du jeu sous Windows (build 20348 ou ultérieur).
Si la piste audio est indisponible, le lecteur indique **Sans son**
et la vidéo continue en silence. Pour ajouter le son après le démarrage,
arrêtez la vidéo, cochez **Son de LFS** dans Studio et générez un nouveau
code. Si vous voyez **Son interrompu**, laissez la vidéo tourner.
Le lecteur reprend la piste dès qu’elle est disponible et mémorise votre
choix de mise en sourdine. **Couper le son** et **Activer le son** agissent
uniquement sur le lecteur. Le pilote entend toujours LFS. Si le jeu devient
silencieux quand vous changez de fenêtre, activez *Sound when window is
inactive* dans les options audio de LFS. L’Observateur ne modifie pas
le mélangeur de Windows et n’enregistre ni vidéo ni son sur le disque.

Si les performances baissent, cliquez sur **Arrêter la vidéo** dans Studio.
Cette commande annule un code en attente ou coupe le flux actif et libère
la fenêtre du jeu. Le chronométrage et la télémétrie continuent. Passer
du mode **Ingénieur de course** au mode **Spectateur** ou inversement arrête
aussi la vidéo. Si le chronométrage fonctionne mais que la vidéo ne se connecte pas,
vérifiez que le navigateur prend en charge WebRTC et que le réseau permet
aux appareils de communiquer, puis essayez un nouveau code.

#### Choisir la fenêtre dans le navigateur

1. Laissez la vidéo de Studio désactivée. Pour un autre appareil, activez
   l’accès depuis le réseau local avant d’ouvrir le navigateur. Sur le PC
   de LFS, ouvrez dans Chrome ou Edge l’adresse `http://127.0.0.1` avec
   le port indiqué par Studio.
2. Dans le [lecteur](#utiliser-le-lecteur), cochez **Son de LFS** si vous
   le souhaitez, puis cliquez sur **Afficher la fenêtre LFS**. Choisissez
   la fenêtre du jeu à chaque fois, y compris après un rechargement de la
   page hôte. Le lecteur refuse les écrans et les onglets du navigateur.
   Autorisez uniquement le son de l’application si l’option est proposée.
   Si le lecteur indique **Sans son**, sélectionnez à nouveau la fenêtre et
   vérifiez si le navigateur propose son audio. L’Observateur écarte le son
   du système et les pistes non identifiées.
3. Vérifiez que l’aperçu montre la bonne fenêtre. Pour transmettre l’image en
   direct à un autre appareil, cliquez sur **Partager la vidéo** ou
   **Partager la vidéo et le son**. Ouvrez l’adresse réseau habituelle sur
   l’autre appareil, saisissez le nouveau code dans le même onglet et
   appuyez sur **Connexion**. Le lecteur démarre en sourdine et suit la
   fenêtre en direct même pendant la lecture différée sur le PC de LFS.
4. Cliquez sur **Arrêter le partage** pour couper le flux distant et
   conserver l’aperçu. Cliquez sur **Arrêter la vidéo** dans le navigateur
   hôte pour mettre fin aux deux.

Le sélecteur de fenêtre du navigateur demande jusqu’à 1920 × 1080 à
30 images/s dans les deux modes. Le mode **Ingénieur de course** reste en
direct, sans mémoire tampon de replay ni commandes de caméra. Le lecteur
local démarre en sourdine même si vous incluez le son pour un coéquipier.
Dans **Moniteur**, le son suit la lecture différée. Si vous entendez un
écho, cliquez sur **Couper le son** dans le navigateur du PC de LFS.
Chaque lecteur contrôle son propre son.

#### Utiliser le lecteur

Si l’hôte partage la vidéo sur Internet, appuyez sur **Voir le direct**.
Changer de vue dans l’Observateur conserve la même connexion et le même
flux. Sur écran tactile, les navigateurs compatibles bloquent sur toute
la page le geste de glissement vers le bas qui pourrait la recharger par
inadvertance. Vous pouvez toujours l’actualiser par le menu du navigateur.

Pour vérifier la qualité vidéo sur l’appareil qui reçoit le flux par
réseau local ou Internet, cliquez sur **Agrandir** en mode **Spectateur**
ou ouvrez **Pilote** en mode **Ingénieur de course**. Le lecteur indique
la résolution reçue. Si le navigateur le permet, une estimation du nombre
d’images par seconde apparaît après quelques secondes. La fenêtre source,
l’ordinateur, le navigateur, l’encodeur et le réseau peuvent limiter le
flux. La résolution ou la fréquence d’images peut être inférieure à la
cible même si la fenêtre du jeu est en Full HD.

En mode **Ingénieur de course**, le lecteur est disponible dans **Session**
et **Pilote** ; **Tours** ne l’affiche pas. Ouvrez **Pilote** pour voir
l’image en direct en grand à côté du
[panneau du pilote](#123-panneau-du-pilote-observé). Vous voyez la fenêtre
LFS du pilote, sans commande de caméra. Choisir un pilote pour une fiche ou
pour la carte ne change pas l’image. Vous pouvez passer directement en
**Plein écran** depuis l’une ou l’autre. Son panneau s’y intitule
**Vue du pilote**, et **Moniteur** pour un spectateur.

Cliquez sur **Plein écran** dans le lecteur ou double-cliquez sur l’image.
Si le navigateur ne peut pas utiliser le plein écran natif, le lecteur
remplit sa fenêtre. Touchez l’image ou déplacez le pointeur pour faire
apparaître les commandes. Choisissez **Quitter le plein écran** ou appuyez
sur Échap pour revenir. Les outils de caméra sont disponibles uniquement
dans un navigateur autorisé à contrôler la caméra.

L’Observateur recadre l’image pour retirer les bordures de la fenêtre
lorsqu’il reconnaît la zone de jeu. L’overlay Race Engineer du pilote
utilise des fenêtres distinctes et reste privé. Tout ce que LFS dessine
dans sa propre fenêtre, comme le panneau F9, reste visible.

### 12.10. Moniteur, Réalisation et habillage

En mode spectateur, l’image est le moniteur d’une retransmission.
**Réalisation** choisit la voiture et la vue que LFS montre à tous, et
**Habillage** pose l’habillage sur l’image.

#### Moniteur

En mode **Spectateur**, lancez et regardez la vidéo dans **Session**.
Cliquez sur **Agrandir** dans le lecteur compact pour ouvrir **Moniteur**
avec les commandes de lecture auxquelles vous avez accès. Les pilotes que
vous avez marqués restent sous l’image. Cliquez sur **Retour** pour
retrouver la vue précédente avec le même flux. Le lecteur agrandi conserve
les mêmes autorisations de caméra et de replay.

Dans **Moniteur**, le [classement](#122-suivre-la-session) apparaît à
côté ou en dessous de la vidéo. Si les commandes de caméra sont ouvertes,
sélectionnez **Classement** pour revenir au tableau.

L’image apparaît dans un moniteur plat, qui disparaît en plein écran. Le
cadre préserve les proportions du jeu.

#### Habillage

L’Observateur ne dessine rien sur l’image de LFS, sauf si vous appuyez sur
**Habillage** dans **Moniteur** : c’est celui d’une retransmission sportive.
Le bouton voisin, **Choisir l’habillage**, a une case pour chacun des trois
éléments, et celui que vous décochez reste masqué jusqu’à ce que vous le
cochiez de nouveau :

- **Classement** : le classement, en haut à gauche, avec l’écart au leader
  en course et le meilleur tour en essais et en qualification. Il compte dix
  lignes, et une voiture à l’écran plus loin dans le classement est montrée
  entre ses deux voisines.
- **À l’écran** : le pilote à l’écran, en bas à gauche, avec sa position et
  son meilleur tour et, lorsqu’il est à moins d’une seconde d’une autre
  voiture, la lutte et l’écart.
- **Lutte** : la lutte et l’écart de nouveau, en bas à droite, avec les deux
  noms.

L’habillage appartient à votre navigateur, qui retient le choix ; il suit
les temps de l’image, même en différé, et n’est dessiné ni sur une image
trop petite pour le lire ni sur la vidéo de l’ingénieur.

#### Réalisation

**Réalisation** propose les quatre vues de LFS et, en dessous, la rangée
**Plans** : **Avant**, **Côté**, **Ras du sol** et **Bord de piste**.
**Auto** choisit seul la voiture et la vue, et dit pourquoi.
[Réalisation](#109-réalisation) décrit chaque commande.

*Choisir la vue depuis Studio.* Dans **Observateur → Spectateur**, activez
la page et arrêtez la capture. Quand InSim confirme que vous êtes spectateur
ou que vous regardez un replay multijoueur, utilisez **Réalisation** dans
Studio pour choisir un pilote et la vue **TV**, **Cockpit**, **Poursuite**
ou **Aérienne**, ou l’un des **Plans**. Ouvrir l’Observateur conserve la vue
en cours. Vous pouvez utiliser ce sélecteur sans ouvrir l’overlay flottant
ni confier le contrôle de la caméra à l’un des navigateurs, y compris
pendant le partage par Internet. Le jeu et les deux flux vidéo montrent la
même vue. Les fiches et **Suivre sur la carte** restent indépendants. Les
commandes de caméra sont indisponibles en mode **Ingénieur de course**.

Le bouton **Réalisation** se trouve en haut de la page. Il ouvre les
commandes dans un panneau par-dessus la page affichée, sous l’image pour que
vous voyiez chaque changement de plan. Faites glisser le panneau par son
titre. Il se rouvrira au même endroit. Quand Studio ouvre la page, le
panneau est déjà ouvert, sauf si vous l’aviez laissé fermé. Sur un
téléphone, il s’ouvre le long du bord inférieur. **Moniteur** ancre le même
panneau avec son propre bouton. Un cadenas sur le bouton signifie que ce
navigateur n’a pas l’autorisation. Cliquez dessus pour savoir comment
l’obtenir.

Quand Studio confirme que quelqu’un reçoit la vidéo native en mode
**Spectateur**, il commence à alterner F9 et F10 dans LFS. Vous devez être
spectateur dans le jeu ou regarder un replay multijoueur. Un code
d’association inutilisé, une fenêtre choisie manuellement dans le navigateur
et le mode **Ingénieur de course** laissent les panneaux inchangés. LFS conserve son
propre affichage des noms, des temps et des positions.

Utilisez **Panneau LFS** dans [Réalisation](#109-réalisation), dans Studio
ou dans le navigateur avec l’autorisation de contrôler la caméra sur ce PC
ou le réseau local. Les invités sur Internet voient le résultat. Si vous
changez de panneau dans LFS, le jeu reprend la main. Pour redonner le
contrôle à Studio, choisissez à nouveau une option dans **Panneau LFS**. À
la fin de la diffusion, Studio tente de rétablir le panneau précédent si LFS
confirme le changement dans la même session. Si le panneau initial était
inconnu, Studio ferme celui qu’il a ouvert.

#### Partager les commandes de caméra

Ces étapes concernent une personne qui pilote la caméra depuis ce PC ou
votre réseau local. Pour un invité sur Internet, utilisez
[l’autorisation distincte dans Studio](#partager-sur-internet).

1. Arrêtez la capture et activez la page en mode **Spectateur**. Le
   [panneau flottant Réalisation](#109-réalisation) est facultatif. Pour un
   autre appareil, activez d’abord l’accès depuis le réseau local.
2. Sur ce PC, cliquez sur **Ouvrir dans le navigateur**. La page s’ouvre
   avec les commandes prêtes et Studio coche
   **Autoriser le contrôle de la caméra**. Pour un opérateur sur le réseau
   local, cochez vous-même cette case, utilisez
   **Copier le lien de contrôle** et gardez le lien privé.

Toute personne disposant du lien de contrôle peut ouvrir **Réalisation**
dans le navigateur et utiliser [ses commandes](#109-réalisation), y compris
les vues et les **Plans**, les flèches ↑ et ↓ dans le classement, **Voir**,
**Auto** et **Panneau LFS**. Dans un MPR, l’opérateur peut aussi mettre en
pause le replay de LFS ou s’y déplacer. Pour passer directement à un pilote,
ouvrez son [menu](#suivre-une-voiture-sur-la-carte) et choisissez
**Cadrer dans LFS**. Les demandes de skins restent réservées au panneau de
bureau. La page utilise HTTP sans chiffrement. Utilisez un réseau de
confiance et gardez le lien privé. Pour révoquer le lien, décochez
**Autoriser le contrôle de la caméra**, désactivez la page, fermez le
panneau flottant s’il est ouvert ou quittez Studio. Les anciens liens
expirent aussi au démarrage d’une capture ainsi qu’au début ou à la fin du
partage par Internet. Pendant le partage, cliquez sur
**Ouvrir dans le navigateur** pour piloter la réalisation depuis ce PC dès
que LFS permet les changements de caméra. Confier le contrôle à un invité
sur Internet révoque ce lien de navigateur. Pour reprendre la main, révoquez
l’autorisation de l’invité et cliquez de nouveau sur
**Ouvrir dans le navigateur**.

Si vous avez aussi ouvert le panneau flottant de la caméra, vous pouvez
cocher **Masquer les commandes flottantes** dans Studio après avoir
accordé le contrôle. La révocation de l’accès rétablit la visibilité
précédente du panneau.

*Laisser un invité choisir la vue.* Cette autorisation facultative est
limitée à l’invitation **Spectateur** en cours.

1. Dès qu’InSim permet les changements de caméra, cochez
   **Laisser mon invité choisir le pilote et la caméra LFS** dans Studio,
   sur la ligne de l’appareil autorisé. Si vous l’avez fait avant de créer
   le lien, le premier appareil a déjà cette autorisation. Aucun lien de
   contrôle distinct n’est nécessaire.
2. Sur la page de l’invité, le cadenas du bouton **Réalisation** disparaît.
   L’invité ouvre le panneau et sélectionne un pilote et une vue. Toutes les
   personnes qui regardent la vidéo partagée voient le changement.
3. Un seul invité à la fois peut contrôler la caméra. Cocher la case de
   l’autre appareil lui transfère le contrôle. Décocher la case ou perdre
   l’autorisation InSim retire immédiatement les commandes. Les deux
   navigateurs conservent l’accès à la page et à la vidéo déjà connectée.

Un invité sur Internet ne peut ni utiliser **Auto**, ni mettre en pause,
rembobiner ou avancer un replay dans LFS, ni demander le téléchargement des
skins. Cet invité dispose des vues et des quatre **Plans**, mais pas de
**Panneau LFS**, **Écarter cette caméra** ni **Tout rétablir**.

#### Revoir l’action

*Session en direct en mode Spectateur.* Sur le PC de LFS, utilisez le
sélecteur de fenêtre d’un navigateur compatible pour revoir jusqu’à trois
minutes de vidéo conservées en mémoire. La qualité dépend de l’image
capturée et des capacités d’enregistrement du navigateur. Mettez en pause,
reprenez la lecture, sautez de −10 ou +10 secondes ou faites glisser le
curseur sur la barre de lecture. **Ralenti**, à côté de ces boutons, passe
de 1× à ½×, à ¼×, puis revient à 1×. En direct, il part de l’instant le plus
récent et prend du retard. Il reste muet jusqu’au retour à 1×. La carte, le
classement et les **Actions** suivent votre vidéo locale. LFS et les autres
spectateurs restent en direct. Appuyez sur **Direct** ou **Retour** pour
retrouver le chronométrage en direct et reprendre le contrôle de la caméra.
Si l’instant mis en pause sort de la mémoire tampon, le navigateur revient
automatiquement au direct. Une nouvelle session repart avec une mémoire
tampon vide. Si le navigateur ne prend pas en charge cette fonction, le
direct reste disponible.

*Replay multijoueur (MPR).* Le lien habituel permet de regarder sans agir
sur LFS. Avec
[l’accès local aux commandes](#partager-les-commandes-de-caméra), la barre
de lecture, le bouton de pause et **Ralenti** agissent sur le replay en
cours dans LFS. Cela vaut aussi pour le panneau **Réalisation** de
l’opérateur sur le réseau local. Tous ceux qui regardent voient cette
vitesse et le bouton affiche celle que LFS indique. Si vous retirez cet
accès ou fermez Studio, le replay reprend sa vitesse normale. Les replays
n’ont pas de mémoire tampon de trois minutes distincte.

Dans **Moniteur**, cliquez sur le temps affiché (↶) dans **Actions**.
La lecture reprend environ cinq secondes avant l’action ou au premier
instant disponible. Dans un MPR, LFS passe à cet endroit du replay et
cadre le pilote concerné s’il peut l’identifier en piste.
Le suivi sur la carte et les pilotes sélectionnés en A–D restent inchangés.
En revenant en arrière pendant un direct, vous ne voyez que le plan
enregistré à ce moment-là.

[Retour au sommaire](#sommaire)

## 13. Carte du circuit et dénivelé

### 13.1. Carte du circuit

Sur la **Carte du circuit**, les traits continus représentent les trajectoires
réellement suivies par les voitures pendant les tours enregistrés. Activez
**Trajectoire théorique** pour afficher un guide blanc en tirets calculé à partir
de la géométrie du circuit. La légende et l’échelle de couleurs se trouvent sous
la carte. Une barre d’échelle dans la carte indique les distances.

Le tour de référence est un enregistrement. Si vous en avez épinglé un pour cette
voiture et ce circuit, il vient en premier dans la comparaison même si sa case est
décochée. Sinon, le premier tour sélectionné sert de référence. Les libellés `L1`,
`L2` et suivants indiquent l’ordre de comparaison. Si vous avez plusieurs tours,
choisissez un **Tour enregistré** pour le mettre en évidence sans changer de
référence. La carte suit aussi le tour choisi dans Analyse.

Zoomez avec + et − ou la molette. Faites glisser la carte pour la déplacer. Un
point suit le curseur des graphiques. Quand l’axe de distance est actif,
sélectionnez un virage dans **Résumé** pour agrandir cette portion sur la
carte. Double-cliquez ou appuyez sur **Ajuster** pour retrouver le circuit
entier.

#### 13.1.1. Colorer les tours

Choisissez une valeur dans **Couleur selon**. Avant votre premier choix, la carte
affiche un tour isolé dans sa propre couleur. Avec deux tours comportant des
positions en piste, elle met en évidence les endroits où vous gagnez ou perdez du
temps. La carte mémorise votre choix et revient à **Tour** si les fichiers ne
contiennent pas les données nécessaires.

| Mode | Interprétation |
| --- | --- |
| **Tour** | Chaque trajectoire reprend sa couleur des graphiques. Zoomez sur un virage pour distinguer les trajectoires qui se superposent. |
| **Temps gagné / perdu** | Le vert indique un gain local, le rouge une perte et le gris un rythme similaire. Choisissez un autre tour à comparer à la référence. Les deux doivent contenir des positions en piste. |
| **Vitesse** | Le bleu foncé indique une vitesse plus basse et les tons clairs une vitesse plus élevée. Lisez l’échelle en km/h. |
| **Accélérateur / frein** | Vert à l’accélération, rouge au freinage et gris en roue libre. L’intensité indique l’enfoncement de la pédale. Si les deux pédales sont enfoncées, la commande la plus forte apparaît sur cette portion. |
| **État des pneus** | Pour chaque portion, la carte retient la roue dont l’état physique est le plus critique. Vert, jaune, orange et rouge indiquent respectivement une réserve d’adhérence, la proximité de la limite, son dépassement et un dépassement important. Le [calque **Adhérence**](#105-lire-ladhérence-de-chaque-roue) attribue ces couleurs selon le niveau de chaque pneu. |

Dans les modes fondés sur les données, le tour mis en évidence est en couleur et
les autres en traits fins gris. La variation de l’écart de temps est lissée sur
environ 40 m et exprimée en secondes par 100 m. Si elle reste à `+0.30 s/100 m`
sur 50 m, vous perdez environ 0,15 s sur cette portion. Vous pouvez voir du vert
tout en restant en retard sur le delta cumulé.

#### 13.1.2. Calques et calibrage

**Calques** mémorise les éléments à ajouter. Les options indisponibles sont
grisées. Studio recherche les fichiers facultatifs dans le dossier de données de
l’application (section 16).

- **Image aérienne** affiche l’image calibrée sous vos tours, avec une opacité
  par défaut de 35 %. Studio en inclut une pour chaque environnement de LFS.
  Réglez l’intensité avec **Opacité**.
  Si l’image est mal alignée, ouvrez **Calibrer la carte…**. Vous pouvez déplacer
  l’image en mètres, changer l’échelle et cocher
  **Retourner l’image verticalement**. L’aperçu s’actualise au fil des réglages.
  L’enregistrement applique le calibrage à cet environnement. Les coordonnées des
  tours enregistrés restent intactes.
- **Bords de piste** affiche les deux côtés de la chaussée et les éventuelles
  voies des stands. Analyse, Observateur et l’overlay partagent la géométrie de la
  piste pour 95 tracés. La largeur peut varier le long du tour. La trajectoire de
  référence peut être plus proche d’un bord que de l’autre. Utilisez ces limites
  comme repères. Elles ne délimitent pas précisément les vibreurs ni les zones de
  collision. Dans Analyse, un tracé local correspondant est prioritaire sur les
  bords intégrés. Pour Blackwood GP, par exemple, placez une copie de `BL1.pth`
  dans le sous-dossier `smx` de votre dossier de données.
- **Numéros des virages** compte les virages à partir de la ligne d’arrivée. Les
  numéros s’affichent à l’extérieur des virages et dans **Dénivelé**. Les légers
  changements de direction peuvent rester sans numéro.
- **Ligne d’arrivée et secteurs** affiche la ligne d’arrivée et le sens de
  circulation en blanc, et toutes les lignes intermédiaires disponibles en gris
  clair. Si un enregistrement ne contient pas d’intermédiaires, la carte peut
  utiliser les points de contrôle d’un tracé correspondant sans modifier les
  chronos. Les cartes en direct utilisent les points de contrôle de la session
  transmis par InSim.
- **Trajectoire théorique** est désactivée au départ. Elle utilise les tables
  fournies pour ce tracé. Elle sert de guide et ne peut pas prévoir le tour le
  plus rapide pour votre voiture. L’activer ne modifie pas la comparaison
  chronométrique des tours enregistrés.

#### 13.1.3. Rejouer une comparaison

La barre sous la carte rejoue le tour de référence. Les points des autres tours
suivent le chronométrage de chaque enregistrement. Si tous les tours ont une
position en piste commune, ils sont synchronisés à la première position qu’ils
partagent. Sinon, chacun commence au début de son fichier.

- Lancez la lecture, mettez en pause ou déplacez le curseur de la barre pour
  étudier un point. Le curseur des graphiques suit la référence selon l’axe actif.
- Les commandes de vitesse vont de 0,25× à 8×. Cochez **Boucle** pour recommencer
  à la fin du tour.
- Aller au début ou à la fin met la lecture en pause. L’arrêt masque le curseur.
  Changer de sélection réinitialise la lecture.

### 13.2. Dénivelé

**Dénivelé** représente l’altitude en mètres en fonction de la position sur le
tour. Il trace un seul profil du circuit. Si la géométrie du circuit manque, il
utilise un tour contenant des données d’altitude et de position lorsqu’il en
existe un. Un point indique la position du curseur des graphiques.

- Les numéros du haut identifient les virages sur la carte. Des tirets marquent
  l’arrivée et des pointillés les intermédiaires.
- Les triangles orange signalent les crêtes où la visibilité estimée d’après la
  géométrie du circuit est inférieure à 60 m.
- Zoomez avec la molette et faites glisser pour vous déplacer. Double-cliquez pour
  rétablir le profil complet.

Pour ajouter le terrain, placez le maillage `.smx` de l’environnement dans le
sous-dossier `smx` du dossier de données (section 16). Si le maillage correspond à
la géométrie, une bande grise indique les hauteurs du sol à moins de 25 m de la
piste. La bande colorée distingue l’asphalte, les vibreurs, les dégagements et
l’herbe. L’axe de droite donne le dévers en degrés. Vous pouvez utiliser le profil
d’altitude sans le maillage.

[Retour au sommaire](#sommaire)

## 14. Menus et importation de replays

### 14.1. Fichier

- **Ouvrir un espace de travail…** (<kbd>Ctrl</kbd>+<kbd>O</kbd>) change le
  dossier de lecture et d’enregistrement des tours.
- **Dossiers des tours…** montre les
  [dossiers où les tours sont enregistrés](#44-ranger-les-tours-dans-des-dossiers).
- **Actualiser les captures** (<kbd>F5</kbd>) relance la recherche de fichiers.
- **Vider le cache des tours** supprime les calculs en cache et indique l’espace
  libéré. Les CSV d’origine restent intacts. La première ouverture de chaque tour
  peut prendre plus de temps pendant que Studio recalcule les canaux.
- **Importer un RAF…** convertit un tour d’un replay.
- **Quitter** (<kbd>Ctrl</kbd>+<kbd>Q</kbd>) ferme Studio.

Pour importer un tour d’un replay LFS, procédez comme suit.

1. Lancez le replay. Pendant le tour qui précède celui que vous voulez, appuyez
   sur <kbd>Échap</kbd> dans LFS et choisissez « Output lap data ». Laissez le
   tour suivant se dérouler d’un passage sur la ligne d’arrivée à l’autre.
2. Copiez le fichier RAF de `data\raf` dans un dossier hors de LFS. Conservez le
   fichier d’origine.
3. Dans **Fichier → Importer un RAF…**, sélectionnez votre copie. Vous
   pouvez arrêter la conversion avec **Annuler**. Studio enregistre le tour
   dans le dossier de son circuit et de sa voiture. La colonne **Type**
   indique **Tour importé**.

Les tours RAF ne contiennent pas certains signaux comme le carburant, les
températures, les voyants du tableau de bord, le couple de direction et le
glissement des pneus. Si un graphique en dépend, considérez une valeur absente
comme une limite du fichier. Une absence de mesure ne signifie pas zéro.

### 14.2. Affichage

**Plein écran** (<kbd>F11</kbd>) fait occuper tout l’écran à Studio, et la
même touche rétablit la fenêtre. **Choisir les tours** ouvre la liste des
tours, comme le bouton de la barre supérieure. Utilisez les entrées des
panneaux pour les afficher ou les masquer individuellement. **Réinitialiser
la disposition** rétablit l’agencement d’origine. **Langue** change la langue
au redémarrage. **Bouton de l’ingénieur** affiche ou masque l’accès à [votre
propre assistant](#20-votre-propre-assistant).

### 14.3. Personnalisation

Dans **Personnalisation → Thème**, choisissez parmi treize thèmes.
Le thème par défaut est **LFS Race Engineer**. Vous pouvez aussi choisir
**Aurore boréale**, **Années 90**, **Monoplace**, **Rallye**, **Émeraude**,
**Néon**, **Graphite**, **Carbone**, **Plan technique**, **Haute tension**,
**CESAV** ou **LFS**, qui reprend le noir, le bleu et l’or du logo du jeu
ainsi que les lettres de l’overlay. Chaque thème propose les modes
**Sombre** et **Clair**. Studio applique vos choix immédiatement et les
mémorise.

La page Observateur reprend le thème et le mode clair ou sombre de Studio
sans avoir à la recharger, et affiche dans son en-tête l’image de la barre
de menus. Les cartes et la vidéo s’affichent sans filtre.

Avec **Thème personnalisé**, vous choisissez vos propres couleurs et
polices. Dans **Personnalisation → Thème**, sélectionnez
**Modifier le thème personnalisé…**, choisissez le thème de départ sous
**Basé sur**, puis réglez l’arrière-plan, les panneaux, la barre de menus,
l’accent et les trois couleurs de texte, ainsi que les polices des titres,
du texte et des chiffres. Studio affiche chaque changement immédiatement et
vous avertit quand un texte manque de contraste. Les couleurs qui ont un
sens, comme celles des temps plus rapides ou plus lents et des alertes,
gardent leur teinte et n’ajustent que leur clarté. **Repartir de ce thème**
rétablit les couleurs et les polices du thème choisi. Utilisez
**Enregistrer le fichier de thème…** et **Ouvrir un fichier de thème…** pour
partager un thème. Le fichier ne contient que des couleurs et des noms de
polices. Les treize thèmes intégrés restent disponibles. En choisir un, ou
passer de **Sombre** à **Clair**, laisse votre thème personnalisé enregistré
pour plus tard. La page Observateur reprend aussi votre thème personnalisé.

Dans **Image personnalisée**, cliquez sur **Choisir une image…** pour
afficher votre image dans la barre de menus. Utilisez un fichier PNG,
JPG ou WebP de 8 Mo et 25 mégapixels maximum. Studio enregistre une copie
réduite dans votre profil local. L’image reste en place si vous changez
de thème. Sélectionnez **Aucune image** pour la masquer ou **Live for Speed**
pour rétablir le logo d’origine. L’en-tête de la page Observateur affiche
la même image. Toute personne qui peut ouvrir la page la voit, y compris
les invités sur Internet.

Sous Windows, Studio joue un son bref au démarrage. Pour le désactiver,
décochez **Personnalisation → Son au démarrage**.

### 14.4. Configurer LFS…

Cliquez sur **Configurer LFS…** à côté de **Personnalisation** pour
vérifier la connexion InSim et copier la commande du chat. Sélectionnez
**Pilote / Ingénieur** pour les réglages de `cfg.txt` ou **Spectateur** pour
le chronométrage seul. Voir [Connexion à LFS](#2-connexion-à-lfs).

**Paramètres de capture…** ouvre les
  [options d’enregistrement et de retransmission](#9-enregistrer-une-session).

### 14.5. Aide

- **Guide des canaux…** (<kbd>F1</kbd>) décrit les signaux, leurs unités et leur
  interprétation.
- **Manuel d’utilisation…** (<kbd>Maj</kbd>+<kbd>F1</kbd>) ouvre ce manuel.
- **Interroger votre ingénieur…** ouvre la fiche de [votre propre
  assistant](#20-votre-propre-assistant).
- **À propos** affiche la version et les détails de compilation disponibles,
  ainsi que les adresses Bitcoin et Ethereum pour soutenir le projet.

[Retour au sommaire](#sommaire)

## 15. Données des voitures

Certains canaux (transfert de charge, utilisation de l’adhérence, équilibre)
nécessitent quelques données sur la voiture, notamment sa masse avec le pilote,
l’empattement, la largeur des voies, la hauteur du centre de gravité, la
répartition des masses, les roues motrices et l’adhérence des pneus. Les
graphiques des mesures transmises par LFS, la comparaison des tours et les
secteurs n’en dépendent pas.

Les valeurs proviennent de quatre sources, dans l’ordre suivant. Chacune remplace
uniquement les champs qu’elle fournit. Tous les autres conservent leurs valeurs
précédentes.

1. La table intégrée à l’application, qui contient les 20 voitures de LFS. La
   masse est celle publiée sur lfs.net plus un pilote de 70 kg. La géométrie et
   l’adhérence sont des estimations.
2. Une copie de `CAR_info.bin`. Appuyez sur <kbd>O</kbd> dans le garage de LFS
   pour exporter les données de la voiture. Copiez le fichier du dossier `data` du
   jeu vers `%LOCALAPPDATA%\LFS Race Engineer\car_info`. Créez le dossier de
   destination si nécessaire et gardez le nom de fichier d’origine.
3. Votre propre fichier `cars.json` dans le dossier de données (section 16), où
   vous indiquez les valeurs à imposer pour une voiture.
4. Un calibrage qui mesure la masse et sa répartition lorsque la voiture est
   à l’arrêt sur la piste. Il se lance en ligne de commande
   (`lfs-telemetry calibrate`) et est décrit dans le README du projet. Cette
   commande est fournie par l’installation depuis les sources, pas par
   l’installateur Windows.

Une voiture inconnue de ces quatre sources, un mod par exemple, reçoit les valeurs
d’une monoplace générique jusqu’à ce que vous l’ajoutiez à `cars.json`, copiiez
son export dans `car_info` ou la calibriez.

Lorsque vous comparez les tours d’une voiture peu familière, commencez par
vérifier les canaux mesurés comme la vitesse et la commande de frein. Considérez
le transfert de charge et l’utilisation de l’adhérence comme des estimations tant
que vous n’avez pas vérifié les données du véhicule.

[Retour au sommaire](#sommaire)

## 16. Fichiers et sauvegardes

Les enregistrements vont dans l’espace de travail, dans des
[dossiers par circuit, voiture et relais](#44-ranger-les-tours-dans-des-dossiers).
L’espace par défaut est `Documents\LFS Race Engineer`. Les PNG et CSV de
graphiques vont à l’emplacement choisi lors de l’exportation. Conservez les
CSV de capture pour analyser à nouveau ou partager un tour complet.

Sous Windows, collez `%LOCALAPPDATA%\LFS Race Engineer` dans la barre d’adresse de
l’Explorateur de fichiers pour retrouver vos paramètres.

| Contenu | Emplacement dans ce dossier |
| --- | --- |
| paramètres des fenêtres, de langue, d’apparence, de capture et d’overlay | `settings.ini` |
| miniature de l’image personnalisée de la barre de menus, le cas échéant | `studio-header.png` |
| dernière modification d’OutSim et d’OutGauge par installation, pour pouvoir l’annuler | `telemetry-*.json` |
| cinq dernières versions de chaque profil Crew Chief modifié par Studio | `crew-chief` |
| vues de télémétrie enregistrées | `workbooks` |
| données et calibrages de vos voitures | `cars.json` |
| copies des données des voitures exportées par LFS | `car_info` |
| fichiers de tracé et maillages de terrain facultatifs | `smx` |
| ancien dossier de données, inutilisé par la carte | `knw` |
| placement des images de circuit | `track_overlays.json` |
| cache des tours (peut être supprimé sans risque) | `cache` |
| ce que Studio partage avec [votre assistant](#203-à-garder-à-lesprit), dernières sessions comprises | `assistant` |
| journal | `logs\studio.log` |
| diagnostics des fermetures inattendues, si disponibles | `logs\studio-crash.log` |
| journal de la connexion de votre assistant | `logs\assistant.log` |
| images de circuit et tables de trajectoires personnalisées facultatives | `tracks` et `racing_lines` |

Pour transférer votre travail, arrêtez l’enregistrement, fermez Studio et copiez à
la fois l’espace de travail et le dossier de données. Incluez les exports
enregistrés ailleurs. Si vous changez le chemin des enregistrements, ouvrez le
nouveau dossier et sélectionnez à nouveau les références qui pointaient vers
l’ancien chemin.

Pour signaler un problème, indiquez la version affichée dans **À propos**, l’heure
approximative et les étapes qui ont mené au problème. Partagez seulement la partie
utile du journal. Vérifiez d’abord si elle contient des noms, des chemins
personnels ou des adresses réseau.

[Retour au sommaire](#sommaire)

## 17. Trois exemples pratiques

### 17.1. Comparer deux tours dans un virage

1. Filtrez **Captures** par voiture et circuit. Cliquez sur un tour lancé propre,
   puis cochez le tour à comparer. Vérifiez quel tour porte la mention **(réf.)**.
2. Ouvrez **Résumé**. Choisissez un virage où l’écart évolue et utilisez
   [la carte](#13-carte-du-circuit-et-dénivelé) pour le situer sur le circuit.
   Comparez le point de freinage, la vitesse près du point de corde et le retour à
   plein gaz.
3. Lisez la variation de l’écart sur le virage. Si vous entrez avec 0,30 s de
   retard et ressortez avec 0,10 s de retard, vous avez gagné 0,20 s sur cette
   portion. Regardez la ligne droite suivante pour évaluer l’effet de votre
   vitesse de sortie.
4. Ouvrez **Freins**, **Moteur** ou **Équilibre de la voiture** pour le virage
   choisi. Comparez un autre tour propre pour voir si le phénomène se répète.
   Exportez un PNG pour l’illustrer ou un CSV pour obtenir les valeurs affichées.

### 17.2. Analyser un long relais

1. Sélectionnez les fichiers de tours individuels d’un même roulage. Écartez le
   fichier de session et identifiez les tours perturbés par des arrêts, du trafic
   ou des interruptions.
2. Utilisez **Relais** pour suivre les temps au tour en parallèle de l’évolution
   du carburant et des pneus. Si possible, comparez des tours à des niveaux de
   carburant similaires. Consultez **Secteurs** pour voir où la régularité a
   changé.
3. Cherchez des différences entre les roues dans **Pneus**, **Suspension** et
   **Amortisseurs**. Pour comparer deux tours précis dans **Amortisseurs**,
   sélectionnez-les en premier.
4. Pour étudier un signal absent des pages d’analyse, ouvrez
   **Canaux de télémétrie**, choisissez **Vue vide**, sélectionnez le graphique et
   cochez les canaux nécessaires. Enregistrez la vue pour la réutiliser au
   prochain roulage.

### 17.3. Rouler avec les affichages en direct

1. Dans **Overlay**, prévisualisez un calque, cochez-le, placez-le puis
   verrouillez-le. Activez le partage de l’**Observateur** uniquement si vous
   comptez utiliser sa page.
2. Pour obtenir les données en direct sans enregistrer de CSV, sélectionnez
   **Overlay seul (sans enregistrement CSV)** avant d’appuyer sur **● CAPTURE**.
   Roulez et vérifiez que la vitesse et le rapport réagissent. Pour enregistrer
   une session, décochez cette option.
3. Après avoir roulé, appuyez sur **■ ARRÊT**. Si vous avez partagé la page de
   l’Observateur, arrêtez le partage dans **Observateur**. Vérifiez le mode
   d’enregistrement avant le prochain roulage.

[Retour au sommaire](#sommaire)

## 18. Dépannage

| Symptôme | Cause | Solution |
| --- | --- | --- |
| Le voyant reste orange | InSim n’est pas activé dans LFS ou le port est différent | Dans LFS, appuyez sur <kbd>T</kbd> et tapez la commande indiquée à côté du voyant (`/insim 29999`). Vérifiez **Port InSim** dans **Paramètres de capture…**. |
| Le voyant reste gris alors que LFS est ouvert | Studio n’a pas détecté LFS | Dans LFS, appuyez sur <kbd>T</kbd> et saisissez la commande affichée dans **Configurer LFS…**. |
| Le voyant est rouge mais rien ne s’enregistre | La voiture n’a pas encore bougé, vous êtes en vue extérieure ou LFS n’envoie pas OutSim et OutGauge | Démarrez en vue pilote. Si rien ne s’enregistre encore, lisez le **Journal de capture** et vérifiez les lignes de `cfg.txt` après avoir fermé LFS (section 2.1). |
| La capture s’arrête immédiatement avec une erreur de port | Une autre capture ou un autre logiciel utilise le port | Fermez l’autre logiciel ou changez le port dans **Paramètres de capture…** et dans LFS. |
| Un tour n’a pas de canaux de roues et ne peut pas être tracé en fonction de la distance | LFS envoie son paquet OutSim de base | Fermez LFS, vérifiez que `cfg.txt` contient `OutSim Opts 1ff` et enregistrez un nouveau tour. |
| Les modifications de `cfg.txt` ont disparu | LFS a réécrit le fichier à la fermeture | Fermez LFS avant de modifier le fichier, puis reprenez la section 2.1. |
| Rétablir les réglages précédents d’OutSim et d’OutGauge | Vous souhaitez annuler une modification | Fermez LFS. En mode automatique, sélectionnez le même dossier et confirmez **Annuler les changements**. En mode manuel, restaurez votre sauvegarde. |
| **● CAPTURE** échoue aussitôt | L’espace de travail est un dossier où vous ne pouvez pas écrire | Choisissez-en un autre avec **Fichier → Ouvrir un espace de travail…**. |
| Les fenêtres de l’overlay ne s’affichent pas par-dessus LFS | LFS tourne en plein écran exclusif | Voir la [section 10.4](#104-lfs-en-plein-écran). |
| L’overlay affiche **AUCUNE DONNÉE** | La capture est arrêtée ou les échantillons n’arrivent plus | Vérifiez le [voyant de connexion](#92-voyant-de-connexion) et le journal. Si la capture est arrêtée, appuyez sur **● CAPTURE**. |
| Le calque de carte ou de trafic affiche **Référence du circuit indisponible** | Studio ne reconnaît pas cette configuration du circuit | Vérifiez le code du circuit. La [carte en direct](#108-carte-en-direct-et-couleurs) et le calque de trafic ont tous deux besoin d’une référence pour ce tracé. |
| **Position en piste indisponible** s’affiche | Le circuit est connu mais il manque des positions valides | Vérifiez InSim et assurez-vous que le pilote est en piste. Dans le trafic, **Données partielles** indique que certaines positions manquent ou sont approximatives. |
| La carte d’analyse n’a pas d’image ou de trajectoire théorique | Le calque est désactivé ou le circuit n’a pas ces données : une configuration ouverte, comme BL1X, n’a pas de trajectoire théorique | Ouvrez **Calques** et cochez-le. Les tours restent tracés. |
| Le dénivelé indique que le terrain est désactivé | Le maillage manque ou est illisible | Vérifiez le fichier `.smx` dans votre dossier de données (section 13.2). Le profil d’altitude fonctionne toujours. |
| Le transfert de charge ou l’utilisation de l’adhérence semblent incorrects pour un mod | L’application ne connaît pas la voiture | Voir la section 15. |
| Studio se ferme au démarrage après une mise à jour | La disposition enregistrée des panneaux est peut-être incompatible | Vérifiez la version et les [journaux](#16-fichiers-et-sauvegardes). Conservez `settings.ini` et vos enregistrements. |
| Windows demande l’accès au réseau au démarrage | L’Observateur reprend peut-être une page que vous aviez laissée partagée | Vérifiez le mode de l’[Observateur](#12-onglet-observateur). Vous pouvez désactiver le partage pendant l’analyse des tours enregistrés. |
| Le dossier semble vide | Un filtre masque les fichiers, la recherche est en cours ou le mauvais dossier est ouvert | Effacez le filtre, vérifiez le chemin dans **Captures** et appuyez sur <kbd>F5</kbd>. Choisissez un dossier contenant des fichiers d’enregistrement plutôt qu’un export de graphique. |
| La comparaison utilise un autre tour | Une référence est fixée pour cette voiture et ce circuit | Repérez l’étoile dans la liste et vérifiez la [référence](#4-choisir-les-tours-et-fixer-une-référence). |
| Le nombre de tours varie selon les pages | Une référence peut être hors sélection et certains tours ne sont pas admissibles aux meilleurs temps | Vérifiez les cases, les types de fichiers et la progression du chargement. |
| Les données en direct apparaissent mais aucun CSV n’est enregistré | Le mode overlay seul était activé | Arrêtez la capture, décochez **Overlay seul (sans enregistrement CSV)** et recommencez. Les tours précédents n’ont pas été enregistrés. |
| Les voyants **Drapeaux** restent éteints | Aucun drapeau n’est signalé ou la connexion InSim est perdue | Sélectionnez le calque pour voir les deux voyants allumés dans l’aperçu, puis vérifiez le [voyant de connexion](#92-voyant-de-connexion). |
| L’Observateur s’ouvre mais les données cessent de s’actualiser | La page est disponible mais n’a plus de chronométrage récent | Vérifiez la connexion InSim. Si une capture est en cours, vérifiez aussi les échantillons reçus. Sur un autre écran, vérifiez également l’adresse et le port affichés. |
| Il manque les écarts de secteur | Un temps de secteur manque ou les tours ne correspondent pas | Vérifiez la [référence de la session](#124-comparer-les-secteurs-en-direct). En course, attendez que les deux voitures passent le même intermédiaire dans le même tour. |
| Le rythme moyen et l’évolution de l’adhérence ont disparu | Un passage aux stands, un changement de pilote ou un manque de données a interrompu la série | Vérifiez le [panneau du pilote](#123-panneau-du-pilote-observé). La moyenne demande trois tours chronométrés consécutifs et l’évolution, quatre tours complets consécutifs. Après un changement de pilote, les lignes des pneus recommencent. |
| Le chronométrage fonctionne, mais la vidéo est absente | La vidéo a sa propre connexion | Sur le réseau local, saisissez le [code vidéo](#partager-la-vidéo-en-direct) de Studio dans le lecteur. Pour une [invitation par Internet](#partager-sur-internet) avec vidéo, cliquez sur **Voir le direct**. Gardez la fenêtre de LFS ouverte et visible. |
| Le code est refusé | Le code a expiré ou correspond à l’autre mode de connexion | Saisissez le code vidéo local dans le lecteur. Sur Internet, l’hôte saisit le code de l’invité dans Studio. Demandez un nouveau code si le compte à rebours est terminé. |
| La carte et la vidéo suivent deux pilotes différents | La carte est indépendante de la caméra de LFS | Utilisez **Suivre sur la carte** pour modifier votre carte. Choisir un autre pilote dans **Réalisation** modifie la vue de tous les spectateurs de la vidéo. |
| **Prochain arrêt** est absent | L’autorisation manque ou la voiture ne peut pas recevoir de consignes | Dans Studio, vérifiez [les autorisations et le pilote actif](#prochain-arrêt-f12). Lors d’un relais, attendez que le pilote local reprenne la piste dans la même voiture. |
| **Bord de piste** montre un mur, un grillage ou un arbre | Studio place ces caméras d’après le tracé et ne peut pas savoir ce qui borde la piste | Tant que cette caméra est à l’antenne, appuyez sur **Écarter cette caméra**. Ses voisines couvrent son tronçon, et **Tout rétablir** la ramène. |
| **Bord de piste** est grisé | Le circuit n’a pas de table de tracé : configuration ouverte ou tour très court | Utilisez **Avant**, **Côté** ou **Ras du sol**, qui n’ont pas besoin du tracé. |
| Pas de bouton **Habillage** dans **Moniteur** | L’habillage se pose sur la vidéo, et la page de l’ingénieur n’en a pas | Lancez la vidéo en mode spectateur ; le bouton apparaît avec l’image. |
| Votre assistant ne voit pas vos tours | Il n’a pas relu ses réglages ou n’a pas l’autorisation | Quittez-le complètement, rouvrez-le et commencez une nouvelle conversation. La [fiche de l’ingénieur](#201-le-connecter) indique ce qui manque. |

[Retour au sommaire](#sommaire)

## 19. Interpréter les résultats

- Un delta mesure le temps gagné ou perdu par rapport à un tour précis. L’état des
  pneus, le carburant, le trafic et la trajectoire peuvent tous modifier le
  résultat. Vérifiez plusieurs tours propres avant de conclure.
- Le meilleur tour théorique combine des temps de secteur. La trajectoire
  théorique est une estimation géométrique sur la carte. Aucun des deux ne
  correspond à un tour enregistré.
- Les tests automatisés de connexion et de VR simulent LFS et SteamVR. Les
  résultats sur votre ordinateur dépendent aussi du casque, du pilote matériel et
  du mode d’affichage. Voir [Duplication VR](#11-duplication-vr).
- La lecture du fichier de données de voiture exporté par LFS n’a pas été vérifiée
  sur un fichier produit par une installation réelle de LFS.
- La trajectoire théorique prend les courbes les plus douces qui tiennent sur la
  piste avec toute la voiture. Elle ne tient pas compte des pneus, des
  caractéristiques de la voiture ni du trafic.
- Les images des circuits sont celles que les développeurs de LFS publient sur
  leur forum. Elles leur appartiennent et ne relèvent pas de la licence de cette
  application.

[Retour au sommaire](#sommaire)

## 20. Votre propre assistant

Si vous utilisez sur ce PC un assistant comme ChatGPT ou Claude, il peut lire
vos tours et vos courses et les passer en revue avec vous comme le ferait un
ingénieur de piste. Vous l’interrogez dans sa propre fenêtre, par écrit ou à
la voix, et il y répond avec vos chiffres. Il ne lit que lorsque vous lui
demandez quelque chose.

### 20.1. Le connecter

1. Cliquez sur le bouton rond de l’ingénieur, en bas à droite de la fenêtre,
   ou choisissez **Aide → Interroger votre ingénieur…**.
2. La fiche présente les assistants de ce PC. Cliquez sur **Connexion** à
   côté du vôtre. Studio s’ajoute aux réglages de cet assistant, laisse à
   côté une copie des précédents et ne change rien d’autre.
3. Effectuez l’étape que la fiche vous demande encore. La plupart des
   assistants ne lisent leurs réglages qu’à l’ouverture : quittez
   complètement le vôtre, y compris par un clic droit sur son icône près de
   l’horloge, puis rouvrez-le.

Studio connecte ChatGPT, Claude, Claude Code, Antigravity, GitHub Copilot,
Grok Build, LM Studio Bionic et LM Studio. Les deux derniers répondent avec
des modèles qui tournent sur votre PC.

Pour tout autre assistant qui accepte des serveurs MCP locaux, cliquez sur
**Voir comment** à côté de **Un autre assistant** et copiez-y les réglages.
Certains acceptent aussi le
[plugin](https://github.com/fermga/LFS-Race-Engineer/tree/main/plugin), qui
fait la même chose. Un assistant arrivé de l’une de ces deux façons doit
d’abord vous demander l’autorisation. Le bouton s’allume en orange et la
fiche indique qui la demande : cliquez sur **Autoriser** ou **Pas
maintenant**.

Un assistant ouvert dans un navigateur ne peut pas lire ce qui se trouve sur
votre PC. C’est aussi le cas des applications Windows qui n’acceptent pas de
serveurs locaux, comme celles de Gemini et de Microsoft Copilot.

### 20.2. L’interroger

La fiche indique ce que l’assistant peut lire à cet instant : le tour et le
virage affichés, la session en cours ou tout ce que vous avez enregistré.
Elle propose trois questions courantes pour ce moment, et vous pouvez aussi
écrire la vôtre et cliquer sur **Demander**. L’assistant s’ouvre avec la
question déjà écrite, et c’est vous qui l’envoyez. S’il ne peut pas s’ouvrir
ainsi, la question est copiée pour que vous la colliez.

La fiche n’est qu’un raccourci. Vous pouvez aller dans l’assistant et
l’interroger directement, même avec Studio fermé. Pendant que vous pilotez,
utilisez la voix de son application si elle en a une.

| Interrogez-le sur | Ce qu’il lit |
| --- | --- |
| Un tour | Où il gagne et perd du temps face à un autre, chaque virage, les pneus, les freins, les amortisseurs, l’équilibre et n’importe quel canal |
| Un relais | Le rythme et sa régularité, le carburant, les pneus et les virages où vous perdez du temps à chaque fois |
| Tout votre roulage | Tout ce que contient le dossier de vos tours, ouvert ou non : circuits, voitures, meilleurs tours et vos progrès |
| La session en cours | Classement, écarts, carburant, pneus, arrêts et ce qui est arrivé à chaque pilote, avec Studio ouvert et connecté à LFS |
| Les sessions précédentes | Le classement des dernières, leurs tours et ce qui s’y est passé |
| Studio | Comment faire quelque chose, d’après ce manuel. Demandez-lui de vous montrer un tour ou un virage et il l’ouvre dans Studio |

Les premières fois qu’il lit quelque chose, l’assistant peut vous demander
l’autorisation. Si vous comptez lui parler en pilotant, choisissez-y de ne
plus être interrogé.

### 20.3. À garder à l’esprit

- Il lit, et la seule chose qu’il peut changer est ce que Studio affiche. Il
  ne peut toucher ni à un réglage de la voiture, ni à un tour, ni à une
  option, ni demander un arrêt, ni piloter.
- Ce qu’il lit parvient à l’entreprise de cet assistant, comme le reste de
  votre conversation avec lui. Dans une session avec d’autres pilotes, cela
  comprend leurs noms. Avec un modèle qui tourne sur votre PC, tout y reste.
- Tant qu’un assistant est connecté, Studio garde sur ce PC ce qui se passe dans
  les sessions que vous capturez, avec les noms de leurs pilotes, pour que vous
  puissiez l’interroger ensuite à leur sujet. Il conserve les neuf dernières et
  **Déconnecter** les supprime.
- Il peut se tromper. Demandez-lui les chiffres sur lesquels il s’appuie et
  vérifiez-les dans les graphiques avant de changer votre pilotage ou vos
  réglages.
- **Déconnecter** lui retire aussitôt l’autorisation et efface Studio de ses
  réglages. **Changer d’assistant** passe à un autre.
- Lors d’une mise à jour de LFS Race Engineer, l’installateur coupe la
  connexion pour remplacer les fichiers. Rouvrez ensuite l’assistant.
- Si vous ne voulez pas du bouton à l’écran, décochez **Affichage → Bouton de
  l’ingénieur**. **Aide → Interroger votre ingénieur…** ouvre toujours la
  fiche.

[Retour au sommaire](#sommaire)
