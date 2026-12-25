"""The engineer's optional pit instructions. LFS retains the final say on each setting."""

from __future__ import annotations

# These labels belong to the browser. The commands themselves are language-independent.
_LABELS = {
    "en": {
        "title": "Next stop",
        "last": "Last stop",
        "stopped": "Stationary",
        "completed_laps": "Laps completed",
        "exit_range": "Pit exit range",
        "kept": "Kept",
        "refuelled": "Refuelled",
        "setup": "Setup adjusted",
        "repairs": "Repairs",
        "partial": "Service details unavailable",
        "hint": "Leave fields blank to keep the driver’s settings. LFS applies the car’s limits.",
        "keep": "Keep",
        "fuel": "Target range (laps)",
        "fuel_hint": "Enter total laps after the stop. Leave blank to keep the current order or enter 0 to skip refuelling.",
        "add": "Fuel to add",
        "none": "No refuelling",
        "update": "The required fuel has changed. Review the new estimate.",
        "full": "The target exceeds the range of a full tank.",
        "now": "If stopping now",
        "range": "After refuelling",
        "distance": "To the flag",
        "laps_left": "Laps left incl. this lap",
        "waiting": "Waiting for fuel use data",
        "tyres": "When to change tyres",
        "always": "Always",
        "never": "Never",
        "wear": "By wear",
        "threshold": "Wear above (%)",
        "repair": "Repair damage",
        "yes": "Yes",
        "no": "No",
        "symmetric": "Pressure and camber",
        "linked": "By axle",
        "separate": "By wheel",
        "split_hint": "Choosing By axle may copy the left wheel’s settings to the right wheel.",
        "front": "Front",
        "rear": "Rear",
        "left": "Left",
        "right": "Right",
        "front_compound": "Front compound",
        "rear_compound": "Rear compound",
        "pressure": "Pressure (bar)",
        "camber": "Camber (°)",
        "front_wing": "Front wing (°)",
        "rear_wing": "Rear wing (°)",
        "reset": "Clear draft",
        "cancel": "Cancel setup changes",
        "cancel_note": "Confirming cancels pending setup changes, including the driver’s, and resets symmetry. LFS keeps the fuel and tyre wear instructions. Check repairs in F12.",
        "review": "Review changes",
        "edit": "Back",
        "send": "Confirm and send",
        "cancel_send": "Confirm cancellation",
        "empty": "Choose at least one change.",
        "invalid": "Check the highlighted field.",
        "invalid_fuel": "Enter zero or more laps with up to one decimal.",
        "invalid_wear": "Enter a whole number from 1 to 99.",
        "invalid_pressure": "Use 0.01 to 99.99 bar with up to two decimals.",
        "invalid_camber": "Use −4.5° to 4.5° with up to one decimal.",
        "invalid_wing": "Enter a whole number from −180° to 180°.",
        "sending": "Sending to LFS…",
        "cancelled": "Cancellation sent.",
        "adjusted": "Adjusted by LFS",
        "missing": "Unconfirmed",
        "sent": "Sent to LFS. Check F12 now. After the stop, check Last stop for the work LFS reports.",
        "rejected": "Invalid instructions. Check the values.",
        "busy": "Unavailable now. Check the driver and session.",
        "wait": "Please wait before sending again.",
        "unknown": "Delivery unconfirmed. Check F12 before sending again.",
    },
    "es": {
        "title": "Próxima parada",
        "last": "Última parada",
        "stopped": "Detenido",
        "completed_laps": "Vueltas completadas",
        "exit_range": "Autonomía al salir",
        "kept": "Conservada",
        "refuelled": "Repostaje",
        "setup": "Reglaje ajustado",
        "repairs": "Reparaciones",
        "partial": "Sin detalle de los trabajos",
        "hint": "Los campos vacíos conservan los ajustes del piloto. LFS aplica los límites del coche.",
        "keep": "Sin cambios",
        "fuel": "Autonomía al salir (vueltas)",
        "fuel_hint": "Indica la autonomía total al salir. Deja el campo vacío para mantener la orden actual o escribe 0 para no repostar.",
        "add": "Repostaje",
        "none": "Sin repostaje",
        "update": "Ha cambiado el combustible necesario. Revisa la nueva previsión.",
        "full": "La autonomía solicitada supera la de un depósito lleno.",
        "now": "Si paras ahora",
        "range": "Tras repostar",
        "distance": "Hasta meta",
        "laps_left": "Quedan, incluida la actual",
        "waiting": "Esperando datos de consumo",
        "tyres": "Cuándo cambiar gomas",
        "always": "Siempre",
        "never": "Nunca",
        "wear": "Por desgaste",
        "threshold": "Desgaste superior al (%)",
        "repair": "Reparar daños",
        "yes": "Sí",
        "no": "No",
        "symmetric": "Presión y caída",
        "linked": "Por eje",
        "separate": "Por rueda",
        "split_hint": "Al elegir «Por eje», los valores de la rueda izquierda pueden copiarse a la derecha.",
        "front": "Delante",
        "rear": "Detrás",
        "left": "Izquierda",
        "right": "Derecha",
        "front_compound": "Compuesto delantero",
        "rear_compound": "Compuesto trasero",
        "pressure": "Presión (bar)",
        "camber": "Caída (°)",
        "front_wing": "Alerón delantero (°)",
        "rear_wing": "Alerón trasero (°)",
        "reset": "Borrar borrador",
        "cancel": "Anular cambios de reglaje",
        "cancel_note": "Al confirmar, se anulan también los cambios de reglaje pendientes del piloto y se restablece la simetría. LFS conserva la cantidad de combustible y el umbral de desgaste de los neumáticos. Comprueba las reparaciones en F12.",
        "review": "Revisar cambios",
        "edit": "Volver",
        "send": "Confirmar y enviar",
        "cancel_send": "Confirmar anulación",
        "empty": "Elige al menos un cambio.",
        "invalid": "Revisa el campo marcado.",
        "invalid_fuel": "Indica cero o más vueltas con un decimal como máximo.",
        "invalid_wear": "Introduce un entero entre 1 y 99.",
        "invalid_pressure": "Usa de 0,01 a 99,99 bar con hasta dos decimales.",
        "invalid_camber": "Usa de −4,5° a 4,5° con un decimal como máximo.",
        "invalid_wing": "Introduce un entero entre −180° y 180°.",
        "sending": "Enviando a LFS…",
        "cancelled": "Cancelación enviada.",
        "adjusted": "Ajustado por LFS",
        "missing": "Sin confirmar",
        "sent": "Orden enviada a LFS. Comprueba las instrucciones en F12. Tras la parada, consulta el trabajo realizado en «Última parada».",
        "rejected": "Orden incorrecta. Revisa los valores.",
        "busy": "No disponible ahora. Comprueba el piloto y la sesión.",
        "wait": "Espera antes de volver a enviar.",
        "unknown": "Envío sin confirmar. Comprueba F12 antes de volver a enviar.",
    },
    "fr": {
        "title": "Prochain arrêt",
        "last": "Dernier arrêt",
        "stopped": "Temps à l’arrêt",
        "completed_laps": "Tours bouclés",
        "exit_range": "Autonomie à la sortie",
        "kept": "Conservé",
        "refuelled": "Ravitaillement",
        "setup": "Réglages modifiés",
        "repairs": "Réparations",
        "partial": "Détail des travaux indisponible",
        "hint": "Laissez les champs vides pour conserver les réglages du pilote. LFS applique les limites de la voiture.",
        "keep": "Inchangé",
        "fuel": "Autonomie visée (tours)",
        "fuel_hint": "Indiquez l’autonomie totale à la sortie. Laissez le champ vide pour conserver la consigne ou saisissez 0 pour ne pas ravitailler.",
        "add": "Carburant à ajouter",
        "none": "Sans ravitaillement",
        "update": "La quantité de carburant requise a changé. Vérifiez la nouvelle estimation.",
        "full": "L’autonomie visée dépasse celle d’un plein.",
        "now": "En cas d’arrêt immédiat",
        "range": "Après ravitaillement",
        "distance": "Jusqu’à l’arrivée",
        "laps_left": "Tours restants, tour en cours inclus",
        "waiting": "En attente des données de consommation",
        "tyres": "Changement de pneus",
        "always": "Toujours",
        "never": "Jamais",
        "wear": "Selon l’usure",
        "threshold": "Usure supérieure à (%)",
        "repair": "Réparer les dégâts",
        "yes": "Oui",
        "no": "Non",
        "symmetric": "Pression et carrossage",
        "linked": "Par essieu",
        "separate": "Par roue",
        "split_hint": "Avec « Par essieu », les réglages de la roue gauche peuvent être repris à droite.",
        "front": "Avant",
        "rear": "Arrière",
        "left": "Gauche",
        "right": "Droite",
        "front_compound": "Gomme avant",
        "rear_compound": "Gomme arrière",
        "pressure": "Pression (bar)",
        "camber": "Carrossage (°)",
        "front_wing": "Aileron avant (°)",
        "rear_wing": "Aileron arrière (°)",
        "reset": "Effacer le brouillon",
        "cancel": "Annuler les réglages prévus",
        "cancel_note": "La confirmation annule les réglages en attente, y compris ceux du pilote, et rétablit la symétrie. LFS conserve les consignes de ravitaillement et d’usure des pneus. Vérifiez les réparations dans F12.",
        "review": "Vérifier les modifications",
        "edit": "Retour",
        "send": "Confirmer et envoyer",
        "cancel_send": "Confirmer l’annulation",
        "empty": "Choisissez au moins une modification.",
        "invalid": "Vérifiez le champ signalé.",
        "invalid_fuel": "Saisissez un nombre de tours positif ou nul avec au maximum une décimale.",
        "invalid_wear": "Saisissez un entier de 1 à 99.",
        "invalid_pressure": "Saisissez de 0,01 à 99,99 bar avec au maximum deux décimales.",
        "invalid_camber": "Saisissez de −4,5° à 4,5° avec au maximum une décimale.",
        "invalid_wing": "Saisissez un nombre entier de −180° à 180°.",
        "sending": "Envoi à LFS…",
        "cancelled": "Annulation envoyée.",
        "adjusted": "Ajusté par LFS",
        "missing": "Non confirmé",
        "sent": "Consignes envoyées à LFS. Vérifiez-les dans F12. Après l’arrêt, consultez les interventions dans « Dernier arrêt ».",
        "rejected": "Consignes non valides. Vérifiez les valeurs.",
        "busy": "Indisponible pour le moment. Vérifiez le pilote et la session.",
        "wait": "Patientez avant de renvoyer les consignes.",
        "unknown": "Réception non confirmée. Vérifiez dans F12 avant de renvoyer les consignes.",
    },
    "de": {
        "title": "Nächster Stopp",
        "last": "Letzter Stopp",
        "stopped": "Standzeit",
        "completed_laps": "Gefahrene Runden",
        "exit_range": "Reichweite bei Ausfahrt",
        "kept": "Beibehalten",
        "refuelled": "Getankt",
        "setup": "Setup geändert",
        "repairs": "Reparaturen",
        "partial": "Keine Angaben zu den Arbeiten",
        "hint": "Leere Felder behalten die Einstellungen des Fahrers bei. Es gelten die Fahrzeuggrenzen von LFS.",
        "keep": "Unverändert",
        "fuel": "Zielreichweite (Runden)",
        "fuel_hint": "Gib die gesamte Reichweite nach dem Stopp ein. Lass das Feld leer, um die Anweisung beizubehalten. Mit 0 wird nicht nachgetankt.",
        "add": "Nachtankmenge",
        "none": "Nicht nachtanken",
        "update": "Der Kraftstoffbedarf hat sich geändert. Neue Schätzung prüfen.",
        "full": "Die gewünschte Reichweite übersteigt die einer Tankfüllung.",
        "now": "Bei sofortigem Stopp",
        "range": "Nach dem Tanken",
        "distance": "Bis zum Ziel",
        "laps_left": "Rest inkl. laufender Runde",
        "waiting": "Warte auf Verbrauchsdaten",
        "tyres": "Reifenwechsel",
        "always": "Immer",
        "never": "Nie",
        "wear": "Nach Verschleiß",
        "threshold": "Verschleiß über (%)",
        "repair": "Schäden reparieren",
        "yes": "Ja",
        "no": "Nein",
        "symmetric": "Reifendruck und Sturz",
        "linked": "Pro Achse",
        "separate": "Pro Rad",
        "split_hint": "Bei „Pro Achse“ können die Werte des linken Rads für das rechte übernommen werden.",
        "front": "Vorne",
        "rear": "Hinten",
        "left": "Links",
        "right": "Rechts",
        "front_compound": "Reifenmischung vorn",
        "rear_compound": "Reifenmischung hinten",
        "pressure": "Druck (bar)",
        "camber": "Sturz (°)",
        "front_wing": "Frontflügel (°)",
        "rear_wing": "Heckflügel (°)",
        "reset": "Entwurf löschen",
        "cancel": "Setupänderungen zurücknehmen",
        "cancel_note": "Die Bestätigung verwirft auch die ausstehenden Setupänderungen des Fahrers und setzt die Symmetrie zurück. Tankvorgabe und Verschleißgrenze bleiben erhalten. Prüfe die Reparaturen in F12.",
        "review": "Änderungen prüfen",
        "edit": "Zurück",
        "send": "Bestätigen und senden",
        "cancel_send": "Rücknahme bestätigen",
        "empty": "Mindestens eine Änderung auswählen.",
        "invalid": "Markiertes Feld prüfen.",
        "invalid_fuel": "Mindestens 0 Runden mit höchstens einer Nachkommastelle eingeben.",
        "invalid_wear": "Ganze Zahl von 1 bis 99 eingeben.",
        "invalid_pressure": "0,01 bis 99,99 bar mit höchstens zwei Nachkommastellen eingeben.",
        "invalid_camber": "−4,5° bis 4,5° mit höchstens einer Nachkommastelle eingeben.",
        "invalid_wing": "Ganze Zahl von −180° bis 180° eingeben.",
        "sending": "Sende an LFS…",
        "cancelled": "Rücknahme gesendet.",
        "adjusted": "Von LFS angepasst",
        "missing": "Unbestätigt",
        "sent": "An LFS gesendet. Prüfe die Anweisungen in F12. Nach dem Stopp siehst du die gemeldeten Arbeiten unter „Letzter Stopp“.",
        "rejected": "Ungültige Anweisungen. Werte prüfen.",
        "busy": "Derzeit nicht verfügbar. Fahrer und Sitzung prüfen.",
        "wait": "Vor dem erneuten Senden bitte warten.",
        "unknown": "Empfang unbestätigt. Vor dem erneuten Senden F12 prüfen.",
    },
    "it": {
        "title": "Prossima sosta",
        "last": "Ultima sosta",
        "stopped": "Tempo da fermo",
        "completed_laps": "Giri completati",
        "exit_range": "Autonomia all’uscita dai box",
        "kept": "Invariati",
        "refuelled": "Rifornimento",
        "setup": "Assetto modificato",
        "repairs": "Riparazioni",
        "partial": "Dettagli della sosta non disponibili",
        "hint": "Lascia i campi vuoti per mantenere le impostazioni del pilota. LFS applica i limiti dell’auto.",
        "keep": "Mantieni",
        "fuel": "Autonomia desiderata (giri)",
        "fuel_hint": "Indica i giri totali di autonomia dopo la sosta. Lascia vuoto per mantenere l’ordine attuale o inserisci 0 per non fare rifornimento.",
        "add": "Carburante da aggiungere",
        "none": "Nessun rifornimento",
        "update": "La quantità di carburante necessaria è cambiata. Verifica la nuova stima.",
        "full": "L’autonomia richiesta supera quella di un pieno.",
        "now": "Con sosta adesso",
        "range": "Dopo il rifornimento",
        "distance": "Al traguardo",
        "laps_left": "Giri rimasti incluso quello in corso",
        "waiting": "In attesa dei dati sul consumo",
        "tyres": "Cambio gomme",
        "always": "Sempre",
        "never": "Mai",
        "wear": "In base all’usura",
        "threshold": "Usura oltre (%)",
        "repair": "Ripara danni",
        "yes": "Sì",
        "no": "No",
        "symmetric": "Pressione e campanatura",
        "linked": "Per asse",
        "separate": "Per ruota",
        "split_hint": "Se scegli Per asse, le impostazioni della ruota sinistra potrebbero essere copiate su quella destra.",
        "front": "Anteriore",
        "rear": "Posteriore",
        "left": "Sinistra",
        "right": "Destra",
        "front_compound": "Mescola anteriore",
        "rear_compound": "Mescola posteriore",
        "pressure": "Pressione (bar)",
        "camber": "Campanatura (°)",
        "front_wing": "Ala anteriore (°)",
        "rear_wing": "Ala posteriore (°)",
        "reset": "Cancella bozza",
        "cancel": "Annulla modifiche all’assetto",
        "cancel_note": "La conferma annulla le modifiche all’assetto in sospeso, comprese quelle del pilota, e ripristina la simmetria. LFS conserva le istruzioni sul carburante e sull’usura delle gomme. Verifica le riparazioni in F12.",
        "review": "Rivedi modifiche",
        "edit": "Indietro",
        "send": "Conferma e invia",
        "cancel_send": "Conferma annullamento",
        "empty": "Scegli almeno una modifica.",
        "invalid": "Controlla il campo evidenziato.",
        "invalid_fuel": "Inserisci un numero di giri pari o superiore a zero, con al massimo un decimale.",
        "invalid_wear": "Inserisci un numero intero da 1 a 99.",
        "invalid_pressure": "Usa un valore da 0,01 a 99,99 bar con al massimo due decimali.",
        "invalid_camber": "Usa un valore da −4,5° a 4,5° con al massimo un decimale.",
        "invalid_wing": "Inserisci un numero intero da −180° a 180°.",
        "sending": "Invio a LFS…",
        "cancelled": "Annullamento inviato.",
        "adjusted": "Corretto da LFS",
        "missing": "Non confermato",
        "sent": "Inviato a LFS. Controlla subito F12. Dopo la sosta, verifica gli interventi comunicati da LFS in Ultima sosta.",
        "rejected": "Istruzioni non valide. Verifica i valori.",
        "busy": "Al momento non disponibile. Controlla pilota e sessione.",
        "wait": "Attendi prima di inviare di nuovo.",
        "unknown": "Consegna non confermata. Controlla F12 prima di inviare di nuovo.",
    },
    "pt": {
        "title": "Próxima paragem",
        "last": "Última paragem",
        "stopped": "Tempo parado",
        "completed_laps": "Voltas concluídas",
        "exit_range": "Autonomia à saída",
        "kept": "Mantido",
        "refuelled": "Reabastecido",
        "setup": "Afinação alterada",
        "repairs": "Reparações",
        "partial": "Detalhes da paragem indisponíveis",
        "hint": "Deixe os campos em branco para manter as escolhas do piloto. O LFS aplica os limites do carro.",
        "keep": "Manter",
        "fuel": "Autonomia pretendida (voltas)",
        "fuel_hint": "Indique a autonomia total após a paragem. Deixe em branco para manter a ordem atual ou introduza 0 para não reabastecer.",
        "add": "Combustível a adicionar",
        "none": "Sem reabastecimento",
        "update": "A quantidade de combustível necessária mudou. Reveja a estimativa.",
        "full": "A autonomia pedida excede a de um depósito cheio.",
        "now": "Se parar agora",
        "range": "Após reabastecer",
        "distance": "Até à meta",
        "laps_left": "Voltas restantes, incluindo a atual",
        "waiting": "A aguardar dados de consumo",
        "tyres": "Quando trocar os pneus",
        "always": "Sempre",
        "never": "Nunca",
        "wear": "Por desgaste",
        "threshold": "Desgaste superior a (%)",
        "repair": "Reparar danos",
        "yes": "Sim",
        "no": "Não",
        "symmetric": "Pressão e cambagem",
        "linked": "Por eixo",
        "separate": "Por roda",
        "split_hint": "A opção Por eixo pode copiar os valores da roda esquerda para a direita.",
        "front": "Frente",
        "rear": "Traseira",
        "left": "Esquerda",
        "right": "Direita",
        "front_compound": "Composto dianteiro",
        "rear_compound": "Composto traseiro",
        "pressure": "Pressão (bar)",
        "camber": "Cambagem (°)",
        "front_wing": "Asa dianteira (°)",
        "rear_wing": "Asa traseira (°)",
        "reset": "Limpar rascunho",
        "cancel": "Cancelar alterações à afinação",
        "cancel_note": "Ao confirmar, cancela também as alterações pendentes do piloto e repõe a simetria. O LFS mantém as instruções de combustível e o limite de desgaste dos pneus. Verifique as reparações em F12.",
        "review": "Rever alterações",
        "edit": "Voltar",
        "send": "Confirmar e enviar",
        "cancel_send": "Confirmar cancelamento",
        "empty": "Escolha pelo menos uma alteração.",
        "invalid": "Verifique o campo assinalado.",
        "invalid_fuel": "Indique um número de voltas igual ou superior a zero, com uma casa decimal no máximo.",
        "invalid_wear": "Introduza um número inteiro de 1 a 99.",
        "invalid_pressure": "Indique um valor de 0,01 a 99,99 bar com duas casas decimais no máximo.",
        "invalid_camber": "Indique um valor de −4,5° a 4,5° com uma casa decimal no máximo.",
        "invalid_wing": "Introduza um número inteiro de −180° a 180°.",
        "sending": "A enviar para o LFS…",
        "cancelled": "Cancelamento enviado.",
        "adjusted": "Ajustado pelo LFS",
        "missing": "Por confirmar",
        "sent": "Enviado para o LFS. Verifique as instruções em F12. Depois, consulte os trabalhos indicados em Última paragem.",
        "rejected": "Instruções inválidas. Verifique os valores.",
        "busy": "Indisponível de momento. Verifique o piloto e a sessão.",
        "wait": "Aguarde antes de voltar a enviar.",
        "unknown": "Envio por confirmar. Consulte F12 antes de voltar a enviar.",
    },
    "ru": {
        "title": "Следующий пит-стоп",
        "last": "Последний пит-стоп",
        "stopped": "Время стоянки",
        "completed_laps": "Пройдено кругов",
        "exit_range": "Запас хода на выезде",
        "kept": "Без замены",
        "refuelled": "Дозаправка",
        "setup": "Настройки изменены",
        "repairs": "Ремонт",
        "partial": "Нет сведений о работах",
        "hint": "Оставьте поля пустыми, чтобы сохранить настройки пилота. LFS учитывает ограничения машины.",
        "keep": "Без изменений",
        "fuel": "Запас хода после остановки (круги)",
        "fuel_hint": "Укажите, на сколько кругов должно хватить топлива после пит-стопа. Пустое поле сохранит текущую команду, 0 отменит дозаправку.",
        "add": "Долить",
        "none": "Без дозаправки",
        "update": "Требуемое количество топлива изменилось. Проверьте новый расчёт.",
        "full": "Даже полного бака не хватит на указанную дистанцию.",
        "now": "Если заехать сейчас",
        "range": "После дозаправки",
        "distance": "До финиша",
        "laps_left": "Осталось кругов с учётом текущего",
        "waiting": "Ожидание данных о расходе топлива",
        "tyres": "Когда менять шины",
        "always": "Всегда",
        "never": "Никогда",
        "wear": "По износу",
        "threshold": "Износ выше (%)",
        "repair": "Устранить повреждения",
        "yes": "Да",
        "no": "Нет",
        "symmetric": "Давление и развал",
        "linked": "По осям",
        "separate": "По колёсам",
        "split_hint": "При выборе «По осям» настройки левого колеса могут скопироваться на правое.",
        "front": "Передняя",
        "rear": "Задняя",
        "left": "Слева",
        "right": "Справа",
        "front_compound": "Состав передних шин",
        "rear_compound": "Состав задних шин",
        "pressure": "Давление (бар)",
        "camber": "Развал (°)",
        "front_wing": "Переднее антикрыло (°)",
        "rear_wing": "Заднее антикрыло (°)",
        "reset": "Очистить черновик",
        "cancel": "Отменить изменения настроек",
        "cancel_note": "Подтверждение отменит все ожидающие изменения настроек, в том числе сделанные пилотом, и сбросит симметрию. LFS сохранит указания по топливу и износу шин. Проверьте ремонт в F12.",
        "review": "Проверить изменения",
        "edit": "Назад",
        "send": "Подтвердить и отправить",
        "cancel_send": "Подтвердить отмену",
        "empty": "Выберите хотя бы одно изменение.",
        "invalid": "Проверьте выделенное поле.",
        "invalid_fuel": "Введите число кругов от нуля и выше, не более одного знака после запятой.",
        "invalid_wear": "Введите целое число от 1 до 99.",
        "invalid_pressure": "Укажите давление от 0,01 до 99,99 бар, не более двух знаков после запятой.",
        "invalid_camber": "Укажите угол от −4,5° до 4,5°, не более одного знака после запятой.",
        "invalid_wing": "Введите целое число от −180° до 180°.",
        "sending": "Отправка в LFS…",
        "cancelled": "Команда отмены отправлена.",
        "adjusted": "Скорректировано LFS",
        "missing": "Нет подтверждения",
        "sent": "Отправлено в LFS. Проверьте F12. После остановки откройте «Последний пит-стоп», чтобы увидеть работы, о которых сообщила LFS.",
        "rejected": "Неверные указания. Проверьте значения.",
        "busy": "Сейчас недоступно. Проверьте пилота и сессию.",
        "wait": "Подождите перед повторной отправкой.",
        "unknown": "Доставка не подтверждена. Перед повторной отправкой проверьте F12.",
    },
    "zh": {
        "title": "下次进站",
        "last": "上次进站",
        "stopped": "停车时间",
        "completed_laps": "已完成圈数",
        "exit_range": "出站续航",
        "kept": "保留",
        "refuelled": "已加油",
        "setup": "已调整设置",
        "repairs": "维修",
        "partial": "暂无进站作业详情",
        "hint": "留空可保留车手设置。LFS 会按车辆允许的范围调整数值。",
        "keep": "保留",
        "fuel": "目标续航（圈）",
        "fuel_hint": "输入出站后希望行驶的总圈数。留空保留当前指令，输入 0 则不加油。",
        "add": "需加油量",
        "none": "不加油",
        "update": "所需油量已变化，请复核最新估算。",
        "full": "目标续航超出满油可跑圈数。",
        "now": "若现在进站",
        "range": "加油后",
        "distance": "距终点",
        "laps_left": "剩余圈数（含本圈）",
        "waiting": "等待油耗数据",
        "tyres": "换胎时机",
        "always": "每次都换",
        "never": "不换",
        "wear": "按磨损程度",
        "threshold": "磨损超过 (%)",
        "repair": "修复损伤",
        "yes": "是",
        "no": "否",
        "symmetric": "胎压与外倾角",
        "linked": "按轴",
        "separate": "按轮",
        "split_hint": "选择“按轴”可能会将左轮设置复制到右轮。",
        "front": "前",
        "rear": "后",
        "left": "左",
        "right": "右",
        "front_compound": "前轮配方",
        "rear_compound": "后轮配方",
        "pressure": "胎压 (bar)",
        "camber": "外倾角 (°)",
        "front_wing": "前翼角度 (°)",
        "rear_wing": "尾翼角度 (°)",
        "reset": "清空草稿",
        "cancel": "取消设置更改",
        "cancel_note": "确认后将取消所有待生效的设置更改，包括车手的更改，并重置左右对称设置。LFS 会保留加油和轮胎磨损指令。请在 F12 中核对维修选项。",
        "review": "复核更改",
        "edit": "返回",
        "send": "确认并发送",
        "cancel_send": "确认取消",
        "empty": "请至少选择一项更改。",
        "invalid": "请检查高亮字段。",
        "invalid_fuel": "请输入不小于 0 的圈数，最多保留一位小数。",
        "invalid_wear": "请输入 1 至 99 的整数。",
        "invalid_pressure": "请输入 0.01 至 99.99 bar，最多保留两位小数。",
        "invalid_camber": "请输入 −4.5° 至 4.5°，最多保留一位小数。",
        "invalid_wing": "请输入 −180° 至 180° 的整数。",
        "sending": "正在发送到 LFS…",
        "cancelled": "已发送取消指令。",
        "adjusted": "已由 LFS 调整",
        "missing": "未确认",
        "sent": "已发送到 LFS。请立即核对 F12。停车作业完成后，查看“上次进站”了解 LFS 报告的作业内容。",
        "rejected": "指令无效，请检查数值。",
        "busy": "当前不可用，请检查车手和场次。",
        "wait": "请稍后再发送。",
        "unknown": "尚未确认送达。再次发送前请核对 F12。",
    },
    "tr": {
        "title": "Sonraki pit stop",
        "last": "Son pit stop",
        "stopped": "Duruş süresi",
        "completed_laps": "Tamamlanan tur",
        "exit_range": "Pit çıkışı menzili",
        "kept": "Değişmedi",
        "refuelled": "Yakıt ikmali yapıldı",
        "setup": "Araç ayarı değiştirildi",
        "repairs": "Onarımlar",
        "partial": "İşlem ayrıntıları mevcut değil",
        "hint": "Pilotun ayarlarını korumak için alanları boş bırakın. LFS, aracın sınırlarını uygular.",
        "keep": "Ayarı koru",
        "fuel": "Hedef menzil (tur)",
        "fuel_hint": "Pit stoptan sonraki toplam menzili tur olarak girin. Mevcut talimatı korumak için boş bırakın veya yakıt ikmalini atlamak için 0 girin.",
        "add": "Eklenecek yakıt",
        "none": "Yakıt ikmali yok",
        "update": "Gereken yakıt miktarı değişti. Yeni tahmini inceleyin.",
        "full": "Hedef, dolu bir deponun menzilini aşıyor.",
        "now": "Şimdi pit stop yapılırsa",
        "range": "Yakıt ikmalinden sonra",
        "distance": "Damalı bayrağa kadar",
        "laps_left": "Kalan tur (bu tur dahil)",
        "waiting": "Yakıt tüketimi verileri bekleniyor",
        "tyres": "Lastik değişimi",
        "always": "Her zaman",
        "never": "Asla",
        "wear": "Aşınmaya göre",
        "threshold": "Aşınma eşiği (%)",
        "repair": "Hasarı onar",
        "yes": "Evet",
        "no": "Hayır",
        "symmetric": "Basınç ve kamber",
        "linked": "Aksa göre",
        "separate": "Tekerleğe göre",
        "split_hint": "“Aksa göre” seçildiğinde sol tekerleğin ayarları sağ tekerleğe kopyalanabilir.",
        "front": "Ön",
        "rear": "Arka",
        "left": "Sol",
        "right": "Sağ",
        "front_compound": "Ön lastik hamuru",
        "rear_compound": "Arka lastik hamuru",
        "pressure": "Basınç (bar)",
        "camber": "Kamber (°)",
        "front_wing": "Ön kanat (°)",
        "rear_wing": "Arka kanat (°)",
        "reset": "Taslağı temizle",
        "cancel": "Araç ayarı değişikliklerini iptal et",
        "cancel_note": "Onaylandığında, pilotunkiler dahil bekleyen araç ayarı değişiklikleri iptal edilir ve simetri sıfırlanır. LFS, yakıt ve lastik aşınması talimatlarını korur. Onarımları F12’de kontrol edin.",
        "review": "Değişiklikleri incele",
        "edit": "Geri",
        "send": "Onayla ve gönder",
        "cancel_send": "İptali onayla",
        "empty": "En az bir değişiklik seçin.",
        "invalid": "Vurgulanan alanı kontrol edin.",
        "invalid_fuel": "En fazla bir ondalık basamakla sıfır veya daha fazla tur girin.",
        "invalid_wear": "1 ile 99 arasında bir tam sayı girin.",
        "invalid_pressure": "En fazla iki ondalık basamakla 0,01 ile 99,99 bar arasında bir değer kullanın.",
        "invalid_camber": "En fazla bir ondalık basamakla −4,5° ile 4,5° arasında bir değer kullanın.",
        "invalid_wing": "−180° ile 180° arasında bir tam sayı girin.",
        "sending": "LFS’ye gönderiliyor…",
        "cancelled": "İptal gönderildi.",
        "adjusted": "LFS tarafından ayarlandı",
        "missing": "Doğrulanmadı",
        "sent": "LFS’ye gönderildi. Şimdi F12’yi kontrol edin. Pit stoptan sonra, LFS’nin bildirdiği işlemler için “Son pit stop” bölümüne bakın.",
        "rejected": "Geçersiz talimatlar. Değerleri kontrol edin.",
        "busy": "Şu anda kullanılamıyor. Pilotu ve seansı kontrol edin.",
        "wait": "Lütfen yeniden göndermeden önce bekleyin.",
        "unknown": "İletim doğrulanmadı. Yeniden göndermeden önce F12’yi kontrol edin.",
    },
}


def pit_strings(language: str) -> dict[str, str]:
    """Labels for the Observer's existing strings document."""
    labels = _LABELS.get(language, _LABELS["en"])
    return {"f12_" + key: text for key, text in labels.items()}


PITS_PANEL = r"""
        <details id="engineer-pits" class="block" hidden>
          <summary>
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 3v18m0-16c5-6 10 5 15-1v10c-5 5-10-6-15 0"/></svg>
            <span id="f12-title"></span>
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>
          </summary>
          <p id="f12-status" role="status" aria-live="polite"></p>
          <ul id="f12-results" aria-live="polite"></ul>
          <fieldset id="f12-draft" disabled></fieldset>
          <div id="f12-projection"></div>
          <p id="f12-volume"></p>
          <div id="f12-review" hidden>
            <ul id="f12-order"></ul>
            <div class="pit-actions">
              <button type="button" id="f12-edit"></button>
              <button type="button" id="f12-send"></button>
            </div>
          </div>
        </details>
"""

PITS_STYLE = r"""
  main:not([data-view=driver]) #engineer-pits { display:none; }
  #me #engineer-pits { grid-column:1/-1; order:3; padding-block:4px;
    border:1px solid var(--outline); font:600 14px/1.35 var(--font); color:var(--text); }
  #me #engineer-pits[open] { padding-bottom:12px; }
  .last-stop { grid-column:1/-1; order:2; font-size:13px; color:var(--dim); }
  .last-stop h3 { flex-wrap:wrap; }
  .last-stop h3 strong, .last-stop .stop-fuel b { color:var(--text); font:650 16px/1.3 var(--figures);
    white-space:nowrap; margin-left:3px; }
  .last-stop .stop-fuel, .last-stop .stop-work { display:flex; align-items:center;
    flex-wrap:wrap; gap:5px 14px; margin-top:7px; }
  .last-stop .stop-fuel .fuel-margin { margin:0; }
  .last-stop .stop-tyres { display:grid; grid-template-columns:repeat(4,minmax(0,1fr));
    gap:5px; margin-top:7px; }
  .last-stop .stop-tyres > span { display:flex; align-items:center; gap:6px; flex-wrap:wrap;
    padding:6px 9px; background:var(--panel); border-radius:6px; justify-content:space-between; }
  .last-stop .stop-work > span { display:inline-flex; align-items:center; gap:5px; }
  @container (max-width:570px) {
    .last-stop .stop-tyres { grid-template-columns:repeat(2,minmax(0,1fr)); }
  }
  #engineer-pits summary { display:flex; align-items:center; gap:9px; cursor:pointer;
    min-height:var(--control); color:var(--me); font:650 14px/1.4 var(--title-font); }
  #engineer-pits summary::-webkit-details-marker { display:none; }
  #engineer-pits summary svg:last-child { margin-left:auto; }
  #engineer-pits[open] summary svg:last-child { transform:rotate(180deg); }
  #engineer-pits summary:hover { color:var(--text); }
  #engineer-pits :is(summary,button,input,select):focus-visible {
    outline:2px solid var(--accent); outline-offset:2px; }
  #engineer-pits fieldset { border:0; margin:0; min-width:0; padding:0; }
  #engineer-pits .pit-wheel { display:grid; gap:6px; align-items:center;
    grid-template-columns:1.15fr 1fr 1fr; margin-top:5px; font-size:12px; }
  #engineer-pits .wheel-id { display:inline-block; min-width:28px; text-align:center;
    background:var(--panel); border:1px solid var(--line); border-radius:4px; padding:3px; margin-right:6px; }
  #engineer-pits .pit-wheel > span { min-width:0; overflow-wrap:anywhere; }
  #engineer-pits .pit-wheel label span { position:absolute; width:1px; height:1px;
    overflow:hidden; clip-path:inset(50%); }
  #engineer-pits .pit-wheel-title { color:var(--dim); }
  #engineer-pits :is(#f12-symmetric-field,#f12-tyres-group,#f12-wings) {
    padding-top:9px; margin-top:10px; border-top:1px solid var(--line); }
  #engineer-pits #f12-symmetric-field { grid-template-columns:1fr minmax(124px,auto); align-items:center; }
  #engineer-pits #f12-symmetric-field span { color:var(--text); }
  #engineer-pits p { margin:7px 0; color:var(--dim); font-size:13px; font-weight:400; }
  #engineer-pits p:empty { display:none; }
  #f12-projection:not(:empty) { margin-top:10px; padding:8px 10px; background:var(--panel);
    border-radius:5px; border:1px solid var(--line); }
  #f12-projection .fuel { display:grid; grid-template-columns:repeat(auto-fit,minmax(min(99px,100%),1fr));
    gap:6px; margin:0; }
  #f12-projection .fuel-margin { margin-top:6px; font-variant-numeric:tabular-nums; }
  #engineer-pits .pit-group { display:grid; gap:8px; margin:8px 0; grid-template-columns:repeat(2,minmax(0,1fr)); }
  #engineer-pits #f12-tyres-field:has(+ [hidden]) { grid-column:1/-1; }
  #engineer-pits label { display:grid; align-content:end; gap:5px; min-width:0; color:var(--dim); }
  #engineer-pits label > span { display:flex; align-items:center; gap:5px; }
  #engineer-pits :is(input,select,button) { color:var(--text); padding:7px 9px; min-height:var(--control);
    background:var(--field); border:1px solid var(--outline); border-radius:7px; font:600 14px var(--font); }
  #engineer-pits :is(input,select) { width:100%; min-width:0; }
  #engineer-pits input { font:650 16px var(--figures); }
  #engineer-pits :is(input,select)[aria-invalid=true] { border-color:var(--bad); }
  #engineer-pits button { cursor:pointer; }
  #engineer-pits button:disabled { opacity:.5; cursor:default; }
  #engineer-pits :is(#f12-prepare,#f12-send) { color:var(--ink-on-accent);
    background:var(--solid,var(--accent)); border-color:var(--solid,var(--accent)); }
  #engineer-pits :is(#f12-cancel,#f12-send.cancel) { color:var(--warn); background:var(--panel);
    border-color:currentColor; }
  #engineer-pits button:enabled:hover { box-shadow:0 0 0 1px var(--outline); }
  #engineer-pits .pit-actions { display:flex; flex-wrap:wrap; gap:8px; justify-content:end; margin-top:12px; }
  #engineer-pits #f12-cancel { margin-inline-end:auto; }
  #engineer-pits ul { display:grid; gap:4px; margin:8px 0; padding:0; list-style:none; }
  #engineer-pits li { display:flex; justify-content:space-between; align-items:center; gap:8px; }
  #engineer-pits li b { color:var(--me); text-align:end; font:650 16px/1.35 var(--figures); }
  #engineer-pits #f12-status { font-weight:600; }
  #engineer-pits #f12-status.ok { color:var(--good); }
  #engineer-pits #f12-status.warn, #engineer-pits li.warn b { color:var(--warn); }
  #engineer-pits ul:empty { display:none; }
  #engineer-pits #f12-results li { flex-wrap:wrap; }
  @container (min-width:600px) {
    #engineer-pits #f12-tyres-group { grid-template-columns:repeat(auto-fit,minmax(135px,1fr)); }
    #engineer-pits #f12-tyres-field:has(+ [hidden]) { grid-column:auto; }
  }
  @container (max-width:540px) {
    #engineer-pits :is(summary,input,select,button) { min-height:42px; }
    #engineer-pits select { font-size:16px; padding-inline:4px; }
    #engineer-pits .pit-actions button { flex:auto; }
    #engineer-pits #f12-cancel { flex-basis:100%; }
  }
  @container (max-width:380px) {
    #engineer-pits .wheel-name { display:none; }
    #engineer-pits .pit-wheel { grid-template-columns:54px minmax(0,1fr) minmax(0,1fr); }
  }
  @container (max-width:315px) {
    #engineer-pits .pit-group { grid-template-columns:minmax(0,1fr); }
  }
"""

PITS_JS = r"""
// A historical receipt is read-only. It outlives the grant for the next stop.
function lastStop(stop) {
  if (!Number.isInteger(stop?.time_ms) || stop.time_ms <= 0) return "";
  const number = Number.isInteger(stop.number) ? " · "+stop.number : "";
  const duration = decimal((stop.time_ms/1000).toFixed(3))+" s";
  let html = '<div class="block last-stop"><h3>'+esc(say("f12_last")+number)
    +'<span>'+esc(say("f12_stopped"))+' <strong>'+esc(duration)+'</strong></span></h3>';
  if (!Array.isArray(stop.zones)) return html+'<div>'+esc(say("f12_partial"))+'</div></div>';
  const facts = [];
  if (Number.isInteger(stop.laps_done)) facts.push(esc(say("f12_completed_laps"))+' <b>'+esc(stop.laps_done)+'</b>');
  if (Number.isFinite(stop.fuel_laps)) facts.push(esc(say("f12_exit_range"))+' <b>'+esc(fuelLaps(stop.fuel_laps))+'</b>');
  const finish = fuelFinish(stop.margin_laps);
  if (facts.length || finish) html += '<div class="stop-fuel">'+facts.map(f=>'<span>'+f+'</span>').join("")+finish+'</div>';
  if (stop.tyres) {
    html += '<div class="stop-tyres">'+WHEEL_CORNERS.map(corner=>{
      const tyre = stop.tyres[corner];
      const label = tyre === null ? esc(say("f12_kept")) : tyre ? '<b class="good">'+esc(tyre)+'</b>' : "—";
      return '<span><b class="wheel-id">'+corner+'</b>'+label+'</span>';
    }).join("")+'</div>';
  }
  const work = [];
  if (stop.refuel) work.push(esc(say("f12_refuelled")));
  if (stop.zones.length) work.push(notice("repaired",say("f12_repairs"))
    +esc(stop.zones.map(zone=>say("zone_"+zone)).join(", ")));
  if (stop.setup) work.push(esc(say("f12_setup")));
  if (work.length) html += '<div class="stop-work">'+work.map(w=>'<span>'+w+'</span>').join("")+'</div>';
  return html+'</div>';
}

function pitDriver(state) {
  const session = state?.session;
  const row = state?.me && state.rows?.[state.me.row];
  return state?.live === true && session && !session.replay && !session.waiting_driver
    && row && driverKey(row) && !row.pit && !row.finished && !row.events?.retired ? row : null;
}

// The host supplies a per-operator grant. Never put it in the DOM, a URL or storage.
const syncPits = (() => {
  let panel, shortcut, fields, draft, review, send, edit, status, litres;
  let owner = "", grant = "", blocked = "", seen = 0, timer = null;
  let current = null, lapsLeft = null, staged = null, pending = null, symmetryChosen = false;

  // Only the engineer column scrolls. A long form must keep its start in view.
  function reveal(first, last=first) {
    if (!panel.open || panel.hidden || workspace?.dataset.view !== "driver") return;
    const driver = $("driver"), view = driver.getBoundingClientRect();
    const rect = first.getBoundingClientRect();
    const top = rect.top-view.top-8;
    const bottom = Math.max(rect.bottom,last.getBoundingClientRect().bottom)-view.bottom+8;
    const shift = Math.min(top,Math.max(0,bottom));
    if (shift) driver.scrollTop += shift;
  }
  function fieldGroup(input) {
    return input.closest(".pit-wheel,.pit-group") || input.parentElement;
  }
  function mount() {
    panel = $("engineer-pits");
    shortcut = $("open-next-stop");
    draft = $("f12-draft"); review = $("f12-review"); status = $("f12-status");
    send = $("f12-send"); edit = $("f12-edit"); litres = $("f12-volume");
    fields = [];
    updateText($("f12-title"),say("f12_title"));
    updateText(edit,say("f12_edit"));
    const yesNo = {yes:say("f12_yes"),no:say("f12_no")};
    const compounds = {r1:"R1",r2:"R2",r3:"R3",r4:"R4",normal:"Road Normal",super:"Road Super",
      hybrid:"Hybrid",knobbly:"Knobbly"};
    const types = {always:say("f12_always"),never:say("f12_never"),wear:say("f12_wear")};
    const symmetry = {no:say("f12_separate"),yes:say("f12_linked")};
    function field(key,label,options=null,group="",axis="") {
      const id = "f12-"+key;
      const title = axis ? axis+" · "+label : label;
      fields.push({key,id,label:title,options,group});
      const icon = key === "repair" ? notice("repairing",label) : "";
      const input = options
        ? '<select id="'+id+'">'+(key==="symmetric" ? "" : '<option value="">'+esc(say("f12_keep"))+'</option>')
          + Object.entries(options).map(([v,text])=>'<option value="'+v+'">'+esc(text)+'</option>').join("")
          + '</select>'
        : '<input id="'+id+'" inputmode="'+(key==="wear" ? "numeric" : key==="fuel" || key.includes("pressure") ? "decimal" : "text")
          + '" autocomplete="off" placeholder="—">';
      return '<label id="'+id+'-field"><span>'+icon+esc(title)+'</span>'+input+'</label>';
    }
    function wheel(prefix,axis,side="",name="") {
      const group = side ? "wheel" : "axle", suffix = side ? " · "+name : "";
      const code = (prefix+side.slice(1)).toUpperCase();
      const position = side ? '<b class="wheel-id">'+code+'</b><span class="wheel-name">'+esc(axis+suffix)+'</span>'
        : esc(axis);
      return '<div class="pit-wheel"><span title="'+esc(axis+suffix)+'">'+position+'</span>'
        +field(prefix+"pressure"+side,say("f12_pressure")+suffix,null,group,axis)
        +field(prefix+"camber"+side,say("f12_camber")+suffix,null,group,axis)+'</div>';
    }
    function pair(key,axis) {
      return wheel(key,axis,"_l",say("f12_left"))+wheel(key,axis,"_r",say("f12_right"));
    }
    const front = say("f12_front"), rear = say("f12_rear");
    draft.innerHTML = '<p>'+esc(say("f12_hint"))+'</p><div class="pit-group">'
      +field("fuel",say("f12_fuel"))+field("repair",say("f12_repair"),yesNo)
      +'</div><p>'+esc(say("f12_fuel_hint"))+'</p>'
      +'<div class="pit-group" id="f12-tyres-group">'
      +field("tyres",say("f12_tyres"),types)+field("wear",say("f12_threshold"),null,"wear")
      +field("ftyre",say("f12_front_compound"),compounds)+field("rtyre",say("f12_rear_compound"),compounds)+'</div>'
      +field("symmetric",say("f12_symmetric"),symmetry)
      +'<p id="f12-copy">'+esc(say("f12_split_hint"))+'</p>'
      +'<div class="pit-wheel pit-wheel-title"><span></span><span>'+esc(say("f12_pressure"))
      +'</span><span>'+esc(say("f12_camber"))+'</span></div>'
      +'<div id="f12-wheels">'+pair("f",front)+pair("r",rear)+'</div>'
      +'<div id="f12-axles">'+wheel("f",front)+wheel("r",rear)+'</div>'
      +'<div class="pit-group" id="f12-wings">'
      +field("fwing",say("f12_front_wing"))+field("rwing",say("f12_rear_wing"))+'</div>'
      +'<div class="pit-actions" id="f12-draft-actions"><button type="button" id="f12-cancel">'+esc(say("f12_cancel"))+'</button>'
      +'<button type="button" id="f12-reset">'+esc(say("f12_reset"))+'</button>'
      +'<button type="button" id="f12-prepare">'+esc(say("f12_review"))+'</button></div>';
    for (const f of fields) {
      f.input = $(f.id);
      f.wrapper = $(f.id+"-field");
    }
    draft.addEventListener("input",change);
    draft.addEventListener("change",change);
    panel.addEventListener("toggle",() => reveal(panel));
    shortcut.onclick = () => {
      if (!ready() || panel.hidden) return;
      panel.open = true;
      panel.querySelector("summary").focus({preventScroll:true});
      reveal(panel);
    };
    $("f12-reset").onclick = () => reset();
    $("f12-prepare").onclick = () => prepare(false);
    $("f12-cancel").onclick = () => prepare(true);
    edit.onclick = () => {
      if (!ready() || !staged) return;
      editor();
      // Focus a group rather than an input so a phone keeps its keyboard closed.
      const first = fields.find(f => !f.input.disabled && f.input.value.trim()
        && (f.key !== "symmetric" || symmetryChosen));
      const group = first ? fieldGroup(first.input) : draft;
      group.tabIndex = -1;
      group.focus({preventScroll:true});
      reveal(group);
    };
    send.onclick = submit;
    window.addEventListener("pagehide",disablePits);
  }

  function message(text="",kind="",anchor=$("f12-results")) {
    if (status.nextElementSibling !== anchor) anchor.before(status);
    status.className = kind;
    updateText(status,text);
    if (text) reveal(status,anchor);
  }
  // LFS only accepts whole tank percentages. Keep the driver's measured burn
  // as the conversion factor, even when the tank capacity in litres is unknown.
  function fuelTarget(raw) {
    if (!/^(?:\d+(?:[.,]\d)?|[.,]\d)$/.test(raw)) return null;
    const target = Number(raw.replace(",","."));
    if (!Number.isFinite(target)) return null;
    const burn = current?.fuel_burn_pct_per_lap, range = current?.fuel_laps;
    const level = current?.fuel_pct;
    if (!Number.isFinite(burn) || burn <= 0 || !Number.isFinite(range) || range < 0
        || !Number.isFinite(level) || level < 0 || level > 100) {
      return {order:target === 0 ? "0" : null, measured:false};
    }
    const needed = Math.min(100,target*burn)-level;
    // Ignore floating-point dust at exact integer boundaries.
    const add = Math.max(0,Math.ceil(needed-1e-9));
    const gain = Math.min(add,100-level)/burn;
    return {order:String(add), measured:true, gain, after:range+gain, full:target*burn>100+1e-9};
  }
  function fuelAdded(order) {
    if (order === "0") return say("f12_none");
    const level = current?.fuel_pct, burn = current?.fuel_burn_pct_per_lap;
    if (!Number.isFinite(level) || !Number.isFinite(burn) || burn <= 0) return say("f12_waiting");
    const added = Math.min(Number(order),100-level);
    const capacity = current?.fuel_capacity_l;
    const volume = Number.isFinite(capacity) && capacity>0
      ? " · "+decimal((capacity*added/100).toFixed(1))+" L" : "";
    return "+"+fuelLaps(added/burn)+volume;
  }
  function projection(fuel) {
    const range = current?.fuel_laps, margin = current?.fuel_margin_laps;
    const after = fuel.measured ? fuelLaps(fuel.after) : say("f12_waiting");
    let metrics = fuelMetric(say("f12_range"),after), finish = "";
    if (lapsLeft !== null) {
      // The line-based margin already accounts for the part of this lap driven.
      // Range minus that margin estimates the fraction still to drive.
      const distance = fuel.measured && Number.isFinite(margin) ? range-margin : null;
      if (distance !== null && distance > 0 && distance <= lapsLeft+0.01 && distance >= lapsLeft-1.01) {
        metrics += fuelMetric(say("f12_distance"),"≈ "+fuelLaps(distance));
        finish = fuelFinish(Number((margin+fuel.gain).toFixed(8)));
      } else {
        metrics += fuelMetric(say("f12_laps_left"),fuelLaps(lapsLeft,0));
      }
    }
    return '<div class="fuel">'+metrics+'</div>'+finish;
  }
  function estimate() {
    if (pending) return;
    const fuel = staged && staged.fuel === undefined ? null : fuelTarget($("f12-fuel").value.trim());
    if (staged?.fuel !== undefined && staged.fuel !== fuel?.order) {
      editor();
      message(say("f12_update"),"warn");
      return;
    }
    updateMarkup($("f12-projection"),fuel ? projection(fuel) : "");
    const note = fuel?.order != null && !staged ? say("f12_now")+" · "+fuelAdded(fuel.order) : "";
    updateText(litres,[note,fuel?.full ? say("f12_full") : ""].filter(Boolean).join(" · "));
  }
  function change(event) {
    if (pending || staged) return;
    message();
    updateMarkup($("f12-results"),"");
    const symmetry = $("f12-symmetric").value, wear = $("f12-tyres").value === "wear";
    if (event?.target === $("f12-symmetric")) symmetryChosen = true;
    updateHidden($("f12-wheels"),symmetry==="yes");
    updateHidden($("f12-axles"),symmetry!=="yes");
    updateHidden($("f12-copy"),symmetry!=="yes");
    for (const {input,group,wrapper} of fields) {
      const hidden = (group==="wear" && !wear) || (group==="wheel" && symmetry!=="no")
        || (group==="axle" && symmetry!=="yes");
      updateHidden(wrapper,hidden);
      updateDisabled(input,hidden);
      if (hidden) input.value = "";
      input.removeAttribute("aria-invalid");
      input.removeAttribute("aria-describedby");
    }
    estimate();
  }
  function editor() {
    staged = null;
    $("f12-tyres-group").before($("f12-projection"),litres);
    draft.disabled = draft.hidden = false;
    review.hidden = true;
    updateMarkup($("f12-order"),"");
    edit.disabled = send.disabled = false;
    change();
  }
  function reset() {
    for (const f of fields) f.input.value = "";
    $("f12-symmetric").value = "no";
    symmetryChosen = false;
    editor();
  }
  function close() {
    if (!grant) return;
    clearTimeout(timer);
    timer = null;
    pending?.abort();
    pending = current = lapsLeft = null;
    grant = owner = "";
    reset();
    panel.open = false;
    shortcut.hidden = panel.hidden = draft.disabled = send.disabled = edit.disabled = true;
  }
  function expire() {
    const left = LOST_MS - (Date.now()-seen);
    if (left <= 0) disablePits();
    else timer = setTimeout(expire,left);
  }
  function ready() {
    if (!grant || grant !== pitGrant || Date.now()-seen >= LOST_MS || remoteEnded || leaving) {
      close();
      return false;
    }
    return !pending && workspace.dataset.view === "driver";
  }
  function number(key,text) {
    if (key === "fuel") return fuelTarget(text)?.order ?? null;
    if (key === "wear") {
      const n = Number(text);
      return /^\d+$/.test(text) && n > 0 && n < 100 ? String(n) : null;
    }
    const clean = text.replace(",",".");
    if (!/^-?(?:\d+(?:\.\d+)?|\.\d+)$/.test(clean)) return null;
    const n = Number(clean);
    const decimals = clean.split(".")[1]?.length || 0;
    if (!Number.isFinite(n)) return null;
    if (key.includes("pressure") && (n <= 0 || n > 99.99 || decimals > 2)) return null;
    if (key.includes("camber") && (Math.abs(n) > 4.5 || decimals > 1)) return null;
    if (key.includes("wing") && (Math.abs(n) > 180 || decimals)) return null;
    return String(n);
  }
  function invalid(key) {
    if (key === "fuel") return say("f12_invalid_fuel");
    if (key === "wear") return say("f12_invalid_wear");
    if (key.includes("pressure")) return say("f12_invalid_pressure");
    if (key.includes("camber")) return say("f12_invalid_camber");
    if (key.includes("wing")) return say("f12_invalid_wing");
    return say("f12_invalid");
  }
  function prepare(cancel) {
    if (!ready() || staged) return;
    const plan = {}, lines = [];
    const wheelEdit = fields.some(f=>(f.group==="wheel" || f.group==="axle")
      && !f.input.disabled && f.input.value.trim());
    if (cancel) {
      plan.cancel = "yes";
      lines.push('<li>'+notice("warning",say("f12_cancel"))+esc(say("f12_cancel_note"))+'</li>');
    } else for (const {key,input,label,options} of fields) {
      if (input.disabled || (key==="symmetric" && !wheelEdit && !symmetryChosen)) continue;
      const raw = input.value.trim();
      if ((!raw && key !== "wear") || (key === "tyres" && raw === "wear")) continue;
      const value = options ? (Object.hasOwn(options,raw) ? raw : null) : number(key,raw);
      if (value === null) {
        input.setAttribute("aria-invalid","true");
        input.setAttribute("aria-describedby","f12-status");
        const waiting = key==="fuel" && fuelTarget(raw)?.order === null;
        message(label+" · "+(waiting ? say("f12_waiting") : invalid(key)),"warn",fieldGroup(input));
        input.focus({preventScroll:true});
        return;
      }
      plan[key==="wear" ? "tyres" : key] = value;
      const shown = key==="fuel" ? fuelAdded(value) : options ? options[raw] : decimal(value);
      lines.push('<li><span>'+esc(key==="fuel" ? say("f12_add") : label)+'</span><b>'+esc(shown)+'</b></li>');
    }
    if (!lines.length) return message(say("f12_empty"),"warn",$("f12-draft-actions"));
    message();
    updateMarkup($("f12-results"),"");
    staged = plan;
    review.before($("f12-projection"),litres);
    estimate();
    updateMarkup($("f12-order"),lines.join(""));
    draft.disabled = draft.hidden = true;
    review.hidden = false;
    send.classList.toggle("cancel",cancel);
    updateText(send,cancel ? say("f12_cancel_send") : say("f12_send"));
    edit.focus();
  }

  function showResults(plan,values) {
    let warning = false;
    const lines = Object.entries(plan).map(([key,requested])=>{
      const byWear = key === "tyres" && /^\d+$/.test(requested);
      const {label,options} = fields.find(f=>f.key === (byWear ? "wear" : key));
      const raw = values?.[key];
      let actual = typeof raw === "string" ? raw.trim() : "";
      if (key.includes("pressure")) actual = actual.replace(/\s*bar$/i,"");
      if (/^-?\d+(?:\.\d+)?$/.test(actual)) actual = String(Number(actual));
      const display = text => key==="fuel" ? fuelAdded(text)
        : options && Object.hasOwn(options,text) ? options[text] : decimal(text);
      const changed = actual !== requested;
      warning ||= changed;
      let shown = actual ? display(actual) : say("f12_missing");
      if (changed && actual) shown = say("f12_adjusted")+" · "+display(requested)+" → "+shown;
      return '<li'+(changed ? ' class="warn"' : '')+'><span>'+esc(key==="fuel" ? say("f12_add") : label)+'</span><b>'+esc(shown)+'</b></li>';
    });
    updateMarkup($("f12-results"),lines.join(""));
    message(say("f12_sent"),warning ? "warn" : "ok");
  }

  async function submit() {
    if (!ready() || !staged || pending) return;
    estimate();
    if (!staged) return;
    const plan = staged;
    const request = pending = new AbortController();
    const timeout = setTimeout(()=>request.abort(),7000);
    edit.disabled = send.disabled = true;
    message(say("f12_sending"));
    let code = 0, values = null;
    try {
      const response = await fetch("pits",{
        method:"POST", mode:"same-origin", credentials:"same-origin", cache:"no-store",
        redirect:"error", referrerPolicy:"origin", signal:request.signal,
        headers:{"Content-Type":"application/json",Authorization:"Bearer "+grant},
        body:JSON.stringify(plan)
      });
      // The response body can be interrupted after the headers arrive.
      // Even a cancellation returns a receipt with an empty values object.
      if (response.status === 200) {
        values = (await response.json())?.values;
        if (!request.signal.aborted && values && typeof values === "object" && !Array.isArray(values))
          code = 200;
      } else if (!request.signal.aborted) code = response.status;
    } catch { /* An interrupted order may already be in LFS. Never resend automatically. */ }
    finally { clearTimeout(timeout); }
    if (pending !== request) return;
    pending = null;
    if (code === 403) { blocked = grant; disablePits(); return; }
    if (grant !== pitGrant || Date.now()-seen >= LOST_MS || remoteEnded || leaving) return close();
    if (code === 400 || code === 429) editor();
    else reset();
    if (code === 200 && plan.cancel) message(say("f12_cancelled"),"ok");
    else if (code === 200) showResults(plan,values);
    else message(code === 400 ? say("f12_rejected") : code === 409 ? say("f12_busy")
      : code === 429 ? say("f12_wait") : say("f12_unknown"),"warn");
  }

  return function sync(state) {
    const row = pitDriver(state);
    if (!row || remoteEnded || leaving || typeof pitGrant !== "string" || !pitGrant || pitGrant === blocked
        || (globalThis.LFS_REMOTE && globalThis.LFS_REMOTE.engineer !== true)) {
      pitGrant = "";
      return close();
    }
    const {me,session} = state;
    const id = JSON.stringify([session.track,session.epoch,session.mode,row.plid,row.entry_id,
      row.handover?.count,row.name,row.stops]);
    if (grant !== pitGrant || id !== owner) {
      close();
      if (!panel) mount();
      grant = pitGrant;
      owner = id;
      reset();
      shortcut.hidden = panel.hidden = false;
    }
    current = me;
    lapsLeft = session.mode === "race" && !row.laps_down && !state.flags?.finish
      && Number.isInteger(session.laps_total) && Number.isInteger(row.lap)
      && row.lap > 0 && row.lap <= session.laps_total ? session.laps_total-row.lap+1 : null;
    seen = Date.now();
    timer ??= setTimeout(expire,LOST_MS);
    if (panel.open) estimate();
  };
})();
"""
