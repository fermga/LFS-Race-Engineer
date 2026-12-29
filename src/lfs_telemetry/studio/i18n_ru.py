"""Russian translations of the English Studio and Observer interface strings."""

from __future__ import annotations

RU: dict[str, str] = {
    "Choose laps": "Выбрать круги",
    "Close the lap list (Esc)": "Закрыть список кругов (Esc)",
    "Pin": "Закрепить",
    "Keep the list on the left": "Оставить список слева",
    "Find a lap (Ctrl+L)": "Найти круг (Ctrl+L)",
    "Click to choose laps (Ctrl+L)": "Нажмите, чтобы выбрать круги (Ctrl+L)",
    "vs L{n} (previous and best)": "отн. L{n} (предыдущий и лучший)",
    "Corner time": "Время в повороте",
    (
        "Time between the two edges of the numbered band. The time difference graph above "
        "the plots accumulates from the start of the lap."
    ): (
        "Время прохождения выделенного участка с номером поворота. На графике над "
        "диаграммами разница во времени накапливается с начала круга."
    ),
    "Minimum speed": "Мин. скорость",
    "Lowest recorded speed inside this corner.": "Самая низкая скорость, зарегистрированная в этом повороте.",
    "Full throttle after apex": "Полный газ после апекса",
    "Time with at least one wheel spinning inside this corner.": "Время пробуксовки хотя бы одного колеса в этом повороте.",
    "Exit speed": "Скорость на выходе",
    "Speed at the end of the numbered band, at the same distance on both laps.": (
        "Скорость в конце выделенного участка. На обоих кругах берётся одна и та же точка трассы."
    ),
    "Braking before apex": "Торможение до апекса",
    "Entry speed": "Скорость на входе",
    "Speed at the start of the numbered band, at the same distance on both laps.": (
        "Скорость в начале выделенного участка. На обоих кругах берётся одна и та же точка трассы."
    ),
    "Time with at least one wheel locked inside this corner.": "Время блокировки хотя бы одного колеса в этом повороте.",
    (
        "Largest suspension travel of either wheel on this axle in the corner, from the "
        "0.5th to the 99.5th percentile. This does not measure ground clearance."
    ): (
        "Наибольший ход подвески одного из двух колёс оси в повороте, от 0,5-го до 99,5-го "
        "процентиля. Дорожный просвет по этому показателю определить нельзя."
    ),
    "Largest absolute body angle inside the corner, regardless of direction.": "Наибольший по модулю угол наклона кузова в повороте независимо от направления.",
    "Peak roll": "Макс. крен",
    "Peak pitch": "Макс. тангаж",
    "Slip balance": "Баланс увода",
    (
        "Median front minus rear slip angle within this band. Positive means more front "
        "slip, negative means more rear slip."
    ): (
        "Медиана разности углов увода передней и задней осей на этом участке. При "
        "положительной разности больше увод передней оси, при отрицательной — задней."
    ),
    "Largest absolute lateral acceleration recorded in the corner.": "Максимальное по модулю боковое ускорение в повороте.",
    ("Time with either wheel of this axle sliding sideways in this corner. Overlap counts once."): (
        "Время бокового скольжения хотя бы одного колеса оси в повороте. Одновременное "
        "скольжение обоих колёс учитывается один раз."
    ),
    "Largest sector loss": "Наибольшая потеря на секторе",
    "{share} % of the total time lost on this lap": "{share} % всех потерь времени на этом круге",
    "Matches the best in every sector.": "Все секторы пройдены с лучшим временем.",
    "Two flying laps are needed for comparison.": "Для сравнения нужны два круга с хода.",
    "Not a flying lap. Excluded from the comparison.": "Круг не с хода. Исключён из сравнения.",
    "Select a lap in the table.": "Выберите круг в таблице.",
    " (baseline)": " (базовый)",
    " (compared)": " (сравниваемый)",
    "Largest high-speed share difference": "Макс. разница доли быстрых ходов",
    "No difference at this precision": "С этой точностью разницы нет",
    "No wheel has data in both laps": "Нет колеса с данными на обоих кругах",
    "vs best L{n}": "отн. лучшего L{n}",
    "vs previous L{n}": "отн. предыдущего L{n}",
    "2 laps · one interval": "2 круга · один интервал",
    (
        "Choose a lap to compare its time with the fastest eligible lap. The previous lap "
        "is shown only when both laps are consecutive in the same session. A negative gap "
        "means faster."
    ): (
        "Выберите круг для сравнения с лучшим из зачётных кругов. Предыдущий круг "
        "показывается, только если круги идут подряд в одной сессии. Отрицательная разница "
        "означает выигрыш во времени."
    ),
    "Grip and load": "Сцепление и нагрузка",
    "Slip events": "Скольжение колёс",
    "Heat and load": "Нагрев и нагрузка",
    "Turn-in": "Вход в поворот",
    "G-G · full lap": "G-G · весь круг",
    "Pedal response": "Отклик на педали",
    "Bias and lockup": "Баланс тормозов и блокировки",
    "Travel and damping": "Ход и демпфирование",
    "Attitude and camber": "Наклон кузова и развал",
    "Gear shifts": "Переключения передач",
    "Corner exit": "Выход из поворота",
    "All charts": "Все графики",
    "Whole lap": "Весь круг",
    "Corner {n}": "Поворот {n}",
    "Previous corner": "Предыдущий поворот",
    "Next corner": "Следующий поворот",
    "Manual zoom": "Ручной масштаб",
    "Show or hide the time difference graph.": "Показать или скрыть график разницы во времени.",
    "{name} (saved)": "{name} (сохранено)",
    "+ Add": "+ Добавить",
    "Solo chart": "Один график",
    "Actions": "Действия",
    "Assign to X": "По оси X",
    "Assign to Y": "По оси Y",
    "At cursor": "Под курсором",
    "Available ({n})": "Доступно ({n})",
    "Δ time": "Δ времени",
    "Δ speed": "Δ скорости",
    "Cursor readings": "Показания под курсором",
    "Group channels with matching units on one axis.": "Объединить каналы с одинаковыми единицами измерения на одной оси.",
    (
        "Move over a graph or use map playback. Each column shows the nearest sample at "
        "this distance or time. L1 is the reference. Choose a lap to compare without "
        "changing the curves. Values keep their units even on a 0–1 plot. A dash means "
        "there is no sample."
    ): (
        "Наведите курсор на график или запустите воспроизведение на карте. В каждом столбце"
        " показан ближайший замер по дистанции или времени. L1 — эталон. Можно выбрать круг"
        " для сравнения, сохранив все кривые. Даже на графике со шкалой 0–1 значения даны в"
        " исходных единицах. Прочерк означает отсутствие данных."
    ),
    "Name, ID or unit…": "Название, ID или единица измерения…",
    "No matching channels": "Подходящих каналов нет",
    "Selected": "Выбрано",
    "Show or hide the time difference against L1.": "Показать или скрыть разницу во времени относительно L1.",
    "Unavailable in these laps": "Нет данных на этих кругах",
    "Use the last cursor sample instead of the lap mean.": "Использовать последние показания под курсором вместо среднего за круг.",
    (
        "The difference from the reference is in percentage points. For example, 62% "
        "against 64% gives −2 pp."
    ): (
        "Разница с эталоном указана в процентных пунктах. Например, 62 % против 64 % дают −2 п. п."
    ),
    "The signed difference is the selected lap minus the reference.": "Из значения на выбранном круге вычитается значение на эталонном круге.",
    "Recorded lap": "Записанный круг",
    "Theoretical line": "Теоретическая траектория",
    "Theoretical line unavailable for {track}.": "Для {track} нет теоретической траектории.",
    "Draw a geometric estimate of the line through the circuit. It does not account for the car or the driver. Zoom the map to see where it runs on the road.": "Показывает геометрическую оценку траектории по трассе. Она не учитывает машину и пилота. Приблизьте карту, чтобы увидеть, где она проходит по полотну.",
    "Fit": "Вписать",
    "Show the entire track": "Показать всю трассу",
    (
        "Solid lines are the selected laps. In lap colours, the highlighted lap sits on top. "
        "The white dashed line is a geometric estimate for the circuit. It does not account "
        "for the car or the driver. Time colours show the local change per 100 m. Zoom with "
        "the wheel or the + and − buttons. Drag to pan. Double-click to fit the track."
    ): (
        "Сплошные линии соответствуют выбранным кругам. При раскраске по кругам выделенный "
        "круг отображается поверх остальных. Белый пунктир показывает расчётную траекторию по "
        "геометрии трассы без учёта машины и пилота. Раскраска по времени показывает "
        "изменение разрыва на каждые 100 м. Меняйте масштаб колёсиком мыши или кнопками + и "
        "−. Перетаскивайте карту мышью. Двойной щелчок покажет всю трассу."
    ),
    "Select {n} visible": "Выбрать видимые ({n})",
    "Clear selection": "Снять выделение",
    "{n} selected": "Выбрано: {n}",
    ("Click a row to select one capture. Use the boxes or Space to add or remove captures."): (
        "Нажмите на строку для выбора одной записи. Добавляйте или убирайте записи флажками"
        " или клавишей пробела."
    ),
    "Select 1 visible": "Выбрать видимую (1)",
    "1 selected": "Выбрано: 1",
    "best sum − theoretical": "лучшая сумма − теоретическая",
    (
        "The difference between your best sector sum on one lap and the combination of the "
        "fastest sectors across laps. Zero means no time separates them at this precision."
    ): (
        "Разница между лучшей суммой секторов на одном круге и суммой лучших секторов на "
        "всех кругах. Ноль означает, что при данной точности разницы нет."
    ),
    "pp": "п. п.",
    "Yes": "Да",
    "No": "Нет",
    "Go to chart": "К графику",
    "Best sector sum": "Лучшая сумма секторов",
    "Sector sum": "Сумма секторов",
    "equal distances": "равные отрезки",
    "Sector times": "Время по секторам",
    (
        "The smallest sum of sectors from a single flying lap. Sector times use "
        "interpolated crossings, so the sum can differ from the recorded lap time."
    ): (
        "Минимальная сумма секторов на одном круге с хода. Время пересечения отсечек "
        "определяется интерполяцией, поэтому сумма может отличаться от записанного времени "
        "круга."
    ),
    (
        "Each difference is in seconds against the best in its column. Select a heading to "
        "sort. The last column adds the sectors of that lap, while the last row combines "
        "the fastest sectors across laps."
    ): (
        "Разница в секундах относительно лучшего времени в каждом столбце. Нажмите на "
        "заголовок для сортировки. В последнем столбце указана сумма секторов одного круга,"
        " в последней строке — сумма лучших секторов всех кругов."
    ),
    "Gap by sectors {gap} s": "Разница по секторам {gap} с",
    "Change per lap": "Изменение за круг",
    "Read lap": "Данные круга",
    "All laps": "Все круги",
    (
        "Choose a lap to see its values beside each chart title. The vertical line marks "
        "the same lap on all charts."
    ): (
        "Выберите круг, чтобы увидеть его показатели рядом с названиями графиков. "
        "Вертикальная линия отмечает один и тот же круг на всех графиках."
    ),
    (
        "The dashed line is the best recorded lap. Hollow points are excluded from the "
        "average. Sector totals use interpolated crossing times and may differ slightly."
    ): (
        "Пунктир — лучший записанный круг. Точки без заливки исключены из среднего. Суммы "
        "секторов могут немного отличаться из-за интерполяции времени на отсечках."
    ),
    "Front left": "Переднее левое",
    "Front right": "Переднее правое",
    "Rear left": "Заднее левое",
    "Rear right": "Заднее правое",
    "Bars": "Столбцы",
    "Outline": "Контур",
    "Showing the first two selected laps": "Показаны первые два выбранных круга",
    "High speed": "Высокая скорость",
    "Low speed": "Низкая скорость",
    "Excluded at 0 mm/s": "Исключено при 0 мм/с",
    (
        "Bars compare corners and straights on the same scale. Left means time gained, "
        "right means time lost."
    ): (
        "Столбцы показывают повороты и прямые в едином масштабе. Слева — выигрыш, справа — "
        "потеря времени."
    ),
    "Captures": "Записи",
    "Channels": "Каналы",
    "Track map": "Карта трассы",
    "Elevation": "Высотный профиль",
    "Workspace: {path}": "Рабочая папка: {path}",
    "&File": "&Файл",
    "Open Workspace…": "Открыть рабочую папку…",
    "Open folder…": "Открыть папку…",
    "Lap folder": "Папка кругов",
    "Lap folders": "Папки кругов",
    "Lap folders…": "Папки кругов…",
    "See the folders laps are saved in, create others and move laps between them.": (
        "Показывает папки, в которых сохраняются круги. Можно создавать новые и перемещать между ними круги."
    ),
    "Laps are saved here, in folders by circuit, car and stint. Click to see the folders, move laps or choose another place.": (
        "Круги сохраняются здесь, в папках по трассе, машине и стинту. Нажмите, чтобы увидеть папки, переместить круги или выбрать другое место."
    ),
    "Each lap is saved here as soon as it ends, in the folder of its circuit, its car and the start of its stint, for example:": (
        "Каждый круг сохраняется здесь сразу после завершения, в папке своей трассы, машины и начала стинта. Например:"
    ),
    "Change…": "Изменить…",
    "Folder": "Папка",
    "New folder": "Новая папка",
    "New folder…": "Новая папка…",
    "Rename folder": "Переименовать папку",
    "Rename…": "Переименовать…",
    "Name of the folder:": "Имя папки:",
    "A folder cannot have that name. These are not allowed:": (
        "Папку нельзя так назвать. Недопустимые знаки:"
    ),
    "That name is already taken there.": "Это имя там уже занято.",
    "Show its laps": "Показать её круги",
    "Open in Explorer": "Открыть в Проводнике",
    "Move to folder…": "Переместить в папку…",
    "Show only its folder": "Показать только его папку",
    "Open its folder": "Открыть его папку",
    "Move the selected lap here": "Переместить сюда выбранный круг",
    "Move the selected laps here": "Переместить сюда выбранные круги",
    "Move the {n} selected laps here": "Переместить сюда выбранные круги: {n}",
    "Select laps in the lap list first.": "Сначала выберите круги в списке.",
    "Files moved: {n}.": "Перемещено файлов: {n}.",
    "Files not moved: {n}. {why}": "Не перемещено файлов: {n}. {why}",
    "Organise captures": "Упорядочить записи",
    "Organise captures…": "Упорядочить записи…",
    "Organise": "Упорядочить",
    "Captures outside the folder of their circuit and car: {n}.": (
        "Записи вне папки своей трассы и машины: {n}."
    ),
    "Folders without laps left by earlier versions: {n}.": (
        "Папки без кругов, оставшиеся от прежних версий: {n}."
    ),
    "They will be removed.": "Они будут удалены.",
    "Folder now": "Текущая папка",
    "Goes to": "Куда",
    "The marked captures go to the folder of their circuit, their car and the start of their stint. Files keep their names and none is replaced. Folders with a name of your own start unmarked.": (
        "Отмеченные записи попадут в папку своей трассы, машины и начала стинта. Имена файлов сохраняются, ни один файл не заменяется. Папки, которые вы назвали сами, изначально не отмечены."
    ),
    "Captures that do not say their car or circuit, and stay: {n}.": (
        "Записи без указания машины или трассы, которые останутся на месте: {n}."
    ),
    "Find lap CSVs in this folder and its subfolders. New captures go here too.": (
        "Искать CSV-файлы кругов в этой папке и её подпапках. Новые записи сохраняются здесь же."
    ),
    "No laps match the filter.": "Нет кругов, подходящих под фильтр.",
    "No laps found. Open a folder with lap CSVs or start a capture.": "Круги не найдены. Откройте папку с CSV-файлами кругов или начните запись.",
    "Clear Lap Cache": "Очистить кэш кругов",
    "Import RAF…": "Импорт RAF…",
    (
        "Convert an LFS RAF (Replay Analyser File) into per-lap CSVs inside the current "
        "workspace, ready for comparison."
    ): (
        "Преобразовать RAF (Replay Analyser File) из LFS в CSV-файлы отдельных кругов для "
        "сравнения в текущей рабочей папке."
    ),
    "&Quit": "В&ыход",
    "&View": "&Вид",
    "Reset Layout": "Сбросить расположение",
    "&Language": "&Язык",
    "{author} (wuu in LFS, naiqun in CESAV) created LFS Race Engineer, inspired by his experience as a member of the CESAV community and the BRM team.": "{author} (wuu в LFS, naiqun в CESAV) создал LFS Race Engineer благодаря опыту, который он получил в сообществе CESAV и в составе команды BRM.",
    "LFS Race Engineer is free. If you want to support its development, you can send a donation to one of these addresses.": "LFS Race Engineer бесплатен. Если вы хотите поддержать его разработку, можно отправить пожертвование на один из этих адресов.",
    "JaumeAC (BRM) · Test driver and software tester": "JaumeAC (BRM) · Пилот-испытатель и тестировщик приложения",
    # Studio appearance
    "&Personalization": "&Персонализация",
    "Skin": "Тема",
    "Aurora": "Полярное сияние",
    "90s": "90-е",
    "Single-seater": "Формула",
    "Rally": "Ралли",
    "Emerald": "Изумруд",
    "Neon": "Неон",
    "Graphite": "Графит",
    "Carbon": "Карбон",
    "Blueprint": "Чертёж",
    "Voltage": "Высокое напряжение",
    "Dark mode": "Тёмный режим",
    "Light mode": "Светлый режим",
    "Startup sound": "Звук при запуске",
    "Custom image": "Своё изображение",
    "No image": "Без изображения",
    "Choose image…": "Выбрать изображение…",
    "Custom skin": "Своя тема",
    "Edit custom skin…": "Изменить свою тему…",
    "Based on": "На основе",
    "Colours": "Цвета",
    "Typefaces": "Шрифты",
    "Background": "Фон",
    "Panels": "Панели",
    "Menu bar": "Строка меню",
    "Accent": "Акцент",
    "Text": "Текст",
    "Secondary text": "Вторичный текст",
    "Menu text": "Текст меню",
    "Titles": "Заголовки",
    "Figures": "Цифры",
    "Start again from this design": "Начать заново с этой темы",
    "Open skin file…": "Открыть файл темы…",
    "Save skin file…": "Сохранить файл темы…",
    "LFS Race Engineer skin (*.lfsre-skin)": "Тема LFS Race Engineer (*.lfsre-skin)",
    "This file is not a skin of LFS Race Engineer.": "Этот файл не является темой LFS Race Engineer.",
    "The skin could not be saved. Check your storage space and permissions.": "Не удалось сохранить тему. Проверьте свободное место и права доступа.",
    "Low contrast: {first} on {second} ({ratio}:1)": "Низкий контраст: «{first}» на фоне «{second}» ({ratio}:1)",
    "Colours with a meaning, such as faster and slower times or warnings, keep their hue. Studio only adjusts how light they are so that they stay readable. The map is never recoloured.": "Цвета со значением, например более быстрое и более медленное время или предупреждения, сохраняют оттенок. Studio меняет только их яркость, чтобы они оставались читаемыми. Карта никогда не перекрашивается.",
    "Images (*.png *.jpg *.jpeg *.webp)": "Изображения (*.png *.jpg *.jpeg *.webp)",
    "Choose a PNG, JPG or WebP image up to 8 MB and 25 megapixels.": "Выберите изображение PNG, JPG или WebP размером до 8 МБ и разрешением до 25 мегапикселей.",
    "The image could not be saved. Check your storage space and permissions.": "Не удалось сохранить изображение. Проверьте свободное место на диске и права на запись.",
    "Configure LFS…": "Настроить LFS…",
    "Set up OutSim, OutGauge and InSim automatically or follow the manual steps.": (
        "Настройте OutSim, OutGauge и"
        " InSim автоматически или "
        "следуйте инструкциям для "
        "ручной настройки."
    ),
    "&Help": "&Справка",
    "Channel guide…": "Справочник каналов…",
    (
        "Open the telemetry guide: what each channel measures and how to read it, in plain "
        "language."
    ): ("Открыть справочник по телеметрии с простым объяснением каждого канала и его показаний."),
    "User manual…": "Руководство пользователя…",
    "About": "О программе",
    "Choose workspace folder": "Выберите рабочую папку",
    "Capture folder unavailable": "Папка записей недоступна",
    "Could not open the capture folder.\n{path}\n{error}\n\nChoose another folder to continue or cancel to close LFS Race Engineer.": "Не удалось открыть папку записей.\n{path}\n{error}\n\nВыберите другую папку, чтобы продолжить, или нажмите «Отмена», чтобы закрыть LFS Race Engineer.",
    "Lap cache cleared: {n} files, {mb:.0f} MB freed.": "Кэш кругов очищен. Файлов удалено: {n}, освобождено {mb:.0f} МБ.",
    "Import RAF replay-analyser file": "Импорт файла анализа повтора RAF",
    "LFS RAF files (*.raf);;All files (*)": "Файлы LFS RAF (*.raf);;Все файлы (*)",
    (
        "LFS Race Engineer {version}\nNative dockable analyser built on PySide6 + pyqtgraph."
        "\n\nOn Windows, open Configure LFS… to review and apply the changes to cfg.txt with "
        "LFS closed. Manual steps are also available.\nWhen starting LFS manually, type "
        "/insim {port} in the chat."
    ): (
        "LFS Race Engineer {version}\nПриложение для анализа телеметрии с перемещаемыми "
        "панелями на базе PySide6 и pyqtgraph.\n\nВ Windows закройте LFS и откройте «Настроить"
        " LFS…», чтобы проверить и применить изменения в cfg.txt. Там же есть инструкция для"
        " ручной настройки.\nПри ручном запуске LFS введите в чате /insim {port}."
    ),
    "Language": "Язык",
    "Language: {language}. The change takes effect the next time the application starts; until then the interface stays as it is.\n\nRestart now?": "Выбран язык: {language}. Интерфейс изменится при следующем запуске приложения.\n\nПерезапустить сейчас?",
    "Unexpected error": "Непредвиденная ошибка",
    "Something went wrong: {error}\n\nThe application will keep running. Details were written to:\n{path}": "Произошла ошибка: {error}\n\nПриложение продолжит работу. Подробности записаны в файл:\n{path}",
    "Filter (file, car, track)…": "Фильтр по файлу, машине, трассе…",
    "Refresh Captures": "Обновить список записей",
    "Refresh": "Обновить",
    "0 captures": "Записей: 0",
    "{n} captures": "Записей: {n}",
    "reading {n}…": "чтение: {n}…",
    "File": "Файл",
    "Type": "Тип",
    "Car": "Машина",
    "Track": "Трасса",
    "Samples": "Замеры",
    "Lap (s)": "Круг (с)",
    "Dist (m)": "Путь (м)",
    "Size (KB)": "Размер (КБ)",
    "Session": "Сессия",
    "Import": "Импорт",
    "Lap": "Круг",
    "{lap} (partial)": "{lap} (неполный)",
    "{lap} (start)": "{lap} (старт)",
    "Reading this capture…": "Чтение записи…",
    "Session file: everything recorded in one run, not a lap.": "Файл сессии содержит всю запись заезда, а не отдельный круг.",
    "Not a whole lap: left out of averages and trends.": "Неполный круг. Не учитывается в средних значениях и динамике показателей.",
    "Lap time reported by LFS.": "Время круга по данным LFS.",
    "Lap time measured in the file (LFS reported none).": "Время круга по записи. Из LFS время не поступило.",
    "The file has no telemetry samples.": "В файле нет данных телеметрии.",
    "Clear all": "Снять все отметки",
    "Defaults": "По умолчанию",
    "Friction circle": "Круг сцепления",
    (
        "Show the channels needed to read a friction-circle / g-g diagram: long+lat "
        "acceleration and per-wheel μ-use."
    ): (
        "Показать каналы для диаграммы G-G (круга сцепления). Продольное и боковое "
        "ускорения, использование сцепления μ на каждом колесе."
    ),
    "Load transfer": "Перераспределение нагрузки",
    "Show vertical-load per wheel plus longitudinal / lateral transfer.": (
        "Показать вертикальную нагрузку на каждое колесо и перераспределение нагрузки вдоль"
        " и поперёк машины."
    ),
    "Expand": "Развернуть",
    "Collapse": "Свернуть",
    "Saved channel selections. Pick one to apply it.": "Сохранённые наборы каналов. Выберите набор, чтобы применить его.",
    "Save…": "Сохранить…",
    "Save the current channel selection as a named preset.": "Сохранить выбранные каналы как именованный набор.",
    "Delete": "Удалить",
    "Delete the selected preset.": "Удалить выбранный набор.",
    "Preset:": "Набор:",
    "Maximum {n} channels at once — untick one before adding another.": (
        "Одновременно можно выбрать до {n} каналов. Снимите отметку с одного, чтобы "
        "добавить другой."
    ),
    "{n} / {max} channels selected ({hidden} not in this list).": "Выбрано каналов: {n} из {max} (вне этого списка: {hidden}).",
    "{n} / {max} channels selected.": "Выбрано каналов: {n} из {max}.",
    "(no preset)": "(без набора)",
    "Save preset": "Сохранить набор",
    "Tick at least one channel before saving a preset.": "Перед сохранением набора выберите хотя бы один канал.",
    "Save channel preset": "Сохранить набор каналов",
    "Preset name (e.g. Qualifying, Race start, Brake balance):": "Название набора (например, «Квалификация», «Старт», «Баланс тормозов»):",
    "Overwrite preset?": "Перезаписать набор?",
    "A preset named ‘{name}’ already exists. Overwrite it?": "Набор «{name}» уже существует. Перезаписать его?",
    "Delete preset?": "Удалить набор?",
    "Delete preset ‘{name}’?": "Удалить набор «{name}»?",
    "Channel": "Канал",
    "Units": "Ед. изм.",
    "Edit chart": "Изменить график",
    "Remove chart": "Удалить график",
    "Move chart up": "Переместить график вверх",
    "Move chart down": "Переместить график вниз",
    "Edit chart…": "Изменить график…",
    "Use “+ Add” to place a chart on this tab.": "Нажмите «+ Добавить», чтобы поместить график на эту вкладку.",
    "View": "Представление",
    "Save all tabs and charts in this view. The lap files stay separate.": (
        "Сохранить все вкладки и графики этого представления. Файлы кругов хранятся отдельно."
    ),
    "Save this view under another name.": "Сохранить представление под другим именем.",
    "Delete this saved view. Built-in views cannot be deleted.": "Удалить сохранённое представление. Встроенные представления удалить нельзя.",
    "Enlarge the active chart. Press again to restore the tab.": "Увеличить активный график. Нажмите ещё раз, чтобы вернуться к виду всей вкладки.",
    "Zoom and pan all graphs on this tab together.": "Менять масштаб и перемещать все графики на этой вкладке синхронно.",
    ("Show the whole lap on all graphs in this tab. Double-click a graph to reset its zoom."): (
        "Показать весь круг на всех графиках вкладки. Двойной щелчок по графику сбрасывает "
        "его масштаб."
    ),
    "Save an image of the active chart with the car, track, laps and lap times.": (
        "Сохранить изображение активного графика с указанием машины, трассы, кругов и "
        "времени каждого круга."
    ),
    "Active chart…": "Активный график…",
    "Whole tab…": "Вся вкладка…",
    (
        "Save the active chart as a table with lap names, units and column details. Line "
        "graphs include each visible sample."
    ): (
        "Сохранить активный график в виде таблицы с названиями кругов, единицами измерения "
        "и описанием столбцов. Для линейных графиков сохраняются все видимые замеры."
    ),
    "Active chart · all visible samples…": "Активный график · все видимые замеры…",
    "Double-click a tab to rename it. Drag to reorder.": (
        "Дважды нажмите на вкладку, чтобы переименовать её. Перетащите для изменения порядка."
    ),
    "Unsaved view": "Несохранённое представление",
    "Delete view": "Удалить представление",
    "Export chart as PNG": "Экспорт графика в PNG",
    "Export tab as PNG": "Экспорт вкладки в PNG",
    "Export chart data as CSV": "Экспорт данных графика в CSV",
    "New tab": "Новая вкладка",
    "Tab name": "Название вкладки",
    "Rename tab": "Переименовать вкладку",
    "Rename tab…": "Переименовать вкладку…",
    "Close tab": "Закрыть вкладку",
    (
        "Start with the six tabs or choose Blank view. Select a chart and edit it in the "
        "Channels panel. The blue outline marks the active chart for export. Use + Add for "
        "another chart or tab. Save keeps all tabs and charts together so you can reuse "
        "them with other laps."
    ): (
        "Начните с шести вкладок или выберите «Пустое представление». Выберите график и "
        "измените его на панели «Каналы». Синяя рамка отмечает активный график для "
        "экспорта. Нажмите «+ Добавить», чтобы создать график или вкладку. Кнопка "
        "«Сохранить» сохраняет все вкладки и графики вместе для работы с другими кругами."
    ),
    "Save view": "Сохранить представление",
    "View name": "Название представления",
    "Select a chart to export first.": "Сначала выберите график для экспорта.",
    "This tab has nothing to export yet.": "На этой вкладке пока нечего экспортировать.",
    "Load a lap and select channels before exporting.": "Перед экспортом загрузите круг и выберите каналы.",
    "Tab": "Вкладка",
    "A view needs at least one tab.": "В представлении должна быть хотя бы одна вкладка.",
    "This version cannot display charts of type ‘{kind}’.": "Эта версия не поддерживает графики типа «{kind}».",
    "Active chart · one row every {step} m…": "Активный график · строка каждые {step} м…",
    "Whole tab · one row every {step} m…": "Вся вкладка · строка каждые {step} м…",
    "Save changes to ‘{n}’ before switching views?": "Сохранить изменения в «{n}» перед сменой представления?",
    "Saved view ‘{n}’.": "Представление «{n}» сохранено.",
    "Delete the saved view ‘{n}’? This cannot be undone.": "Удалить представление «{n}»? Это действие нельзя отменить.",
    "Deleted view ‘{n}’.": "Представление «{n}» удалено.",
    "Save changes to ‘{n}’ before closing?": "Сохранить изменения в «{n}» перед закрытием?",
    "Remove the tab ‘{n}’ from this view?": "Удалить вкладку «{n}» из этого представления?",
    "Could not update this chart ({error}).": "Не удалось обновить график ({error}).",
    "Could not open ‘{file}’ ({err}). The file is unchanged. Showing the standard view.": (
        "Не удалось открыть «{file}» ({err}). Файл не изменён. Открыто стандартное представление."
    ),
    "Tab {n}": "Вкладка {n}",
    "Choose up to {n} channels per chart.": "На одном графике можно выбрать до {n} каналов.",
    "‘{n}’ is reserved for a built-in view. Choose another name.": "Имя «{n}» зарезервировано для встроенного представления. Выберите другое имя.",
    "A view named ‘{n}’ already exists. Replace it?": "Представление «{n}» уже существует. Заменить его?",
    "Could not delete the view ({err}).": "Не удалось удалить представление ({err}).",
    "Tab 1": "Вкладка 1",
    "Could not open the view ({err}).": "Не удалось открыть представление ({err}).",
    "Could not update chart ‘{title}’ ({error}).": "Не удалось обновить график «{title}» ({error}).",
    "Standard view": "Стандартное представление",
    "Blank view": "Пустое представление",
    "My charts": "Мои графики",
    "Graph 1": "График 1",
    "Pedals": "Педали",
    "Pedal rates": "Скорость хода педалей",
    "Overlap and coasting": "Перекрытие педалей и накат",
    "Braking with steering input": "Торможение с поворотом руля",
    "Contact": "Контакт",
    "Longitudinal slip": "Продольное скольжение",
    "Slip angles": "Углы увода",
    "Tyre power loss": "Потери мощности в шинах",
    "Tyre air temperature": "Температура воздуха в шинах",
    "Loads": "Нагрузки",
    "Load distribution": "Распределение нагрузки",
    "Axle compression": "Сжатие по осям",
    "Compression difference": "Разница сжатия",
    "Front wheel angles": "Углы поворота передних колёс",
    "Steering torque": "Момент на руле",
    "Steering rate": "Скорость изменения угла поворота колёс",
    "Steering reversals": "Частота смены направления руления",
    "Forces": "Силы",
    "Longitudinal forces": "Продольные силы",
    "Lateral forces": "Боковые силы",
    "Drivetrain": "Трансмиссия",
    "Wheel rotation": "Угловая скорость колёс",
    "Indicated and ground speed": "Скорость по спидометру и относительно дороги",
    "Select X first, then Y in Channels.": "На панели «Каналы» выберите сначала X, затем Y.",
    "Tick channels in the side panel or use the pencil to choose them.": "Отметьте каналы на боковой панели или нажмите на карандаш для выбора.",
    "Title": "Заголовок",
    "Graph": "График",
    "Bar": "Столбцы",
    "XY scatter": "Точечная диаграмма XY",
    "Overlay traces": "Наложить кривые",
    "Normalize traces (0–1)": "Нормировать кривые (0–1)",
    "X channel": "Канал X",
    "Y channel": "Канал Y",
    "{n} / {max} selected — over the limit.": "Выбрано {n} из {max} — превышен предел.",
    "{n} / {max} selected.": "Выбрано {n} из {max}.",
    "An XY scatter needs one channel for each axis.": "Для диаграммы XY нужен один канал на каждую ось.",
    "Too many channels": "Слишком много каналов",
    "lap mean": "среднее за круг",
    "value at {where}": "значение в точке {where}",
    "The bars follow the cursor of the graphs: move it over a graph.": "Значения столбцов следуют за курсором. Перемещайте его по графику.",
    "Overlaid": "Наложение",
    "Norm.": "Норм.",
    "(no channels)": "(нет каналов)",
    "{first} (+{rest} more)": "{first} (ещё {rest})",
    "Save": "Сохранить",
    "Save as…": "Сохранить как…",
    "X-axis: ": "Ось X: ",
    "Distance": "Дистанция",
    "Time": "Время",
    "No laps selected": "Круги не выбраны",
    "Link X": "Связать X",
    "Zoom in": "Приблизить",
    "Zoom out": "Отдалить",
    "Reset zoom": "Сбросить масштаб",
    "Export PNG…": "Экспорт PNG…",
    "Export graph as PNG": "Экспортировать график в PNG",
    "Export graph data as CSV": "Экспортировать данные графика в CSV",
    "No data to export in this view.": "В этом представлении нет данных для экспорта.",
    "Export CSV…": "Экспорт CSV…",
    "Export a table by distance as CSV": "Экспортировать таблицу по дистанции в CSV",
    "A table by distance needs the x-axis set to Distance.": "Для таблицы по дистанции выберите «Дистанция» по оси X.",
    "Reference: {lap}": "Эталон: {lap}",
    (
        "The lap the others are compared with. To fix one for this car and track, "
        "right-click a lap in the Captures panel."
    ): (
        "Круг, с которым сравниваются остальные. Чтобы закрепить эталон для этой машины и "
        "трассы, нажмите правой кнопкой на круг на панели «Записи»."
    ),
    "Summary": "Сводка",
    "Analysis": "Анализ",
    "Included in averages": "Учитывается в средних значениях",
    "Counts for the best sectors": "Учитывается при выборе лучших секторов",
    "Corner by corner": "По поворотам",
    "Distances are measured from the apex. Brackets compare with the reference lap.": "Расстояния отсчитываются от апекса. В скобках указана разница с эталонным кругом.",
    (
        "The numbered bands match the corners on the map. Compare entry speed, the lowest "
        "speed and how much speed each lap carries out onto the straight."
    ): (
        "Пронумерованные участки соответствуют поворотам на карте. Сравните скорость на "
        "входе, минимальную скорость и скорость выхода на прямую на каждом круге."
    ),
    "Throttle and brake": "Газ и тормоз",
    (
        "Read the two pedals together. The space between releasing the brake and picking up"
        " the throttle shows where the car rolls freely. Compare that stretch with the "
        "reference."
    ): (
        "Смотрите на обе педали вместе. Отрезок между отпусканием тормоза и нажатием на газ"
        " показывает, где машина идёт накатом. Сравните его с эталонным кругом."
    ),
    (
        "The trace shows the angle of the steered wheels. Changes of direction within the "
        "same corner can reveal corrections. Compare them with speed and pedal use."
    ): (
        "Кривая показывает угол поворота управляемых колёс. Смена направления руления в "
        "одном повороте может говорить о коррекциях. Сопоставьте их со скоростью и работой "
        "педалями."
    ),
    "Corner": "Поворот",
    "In [km/h]": "Вход [км/ч]",
    "Lowest [km/h]": "Мин. [км/ч]",
    "Out [km/h]": "Выход [км/ч]",
    "Brakes [m before]": "Тормоз [м до]",
    "Slows [m before]": "Замедление [м до]",
    "Of another car only its positions are known: no pedals, steering or gear.": (
        "О другой машине известны только её позиции: без педалей, руля и передачи."
    ),
    "Full throttle [m after]": "Полный газ [м после]",
    "same metre": "в той же точке",
    "{n} m earlier": "на {n} м раньше",
    "{n} m later": "на {n} м позже",
    "About {title}": "Пояснение к «{title}»",
    "Corner {n} · Brakes {brake} · Full throttle {throttle}": "Поворот {n} · Тормоз {brake} · Полный газ {throttle}",
    "The apex is where the bend is tightest. Both laps use the same point.": "Апекс — точка наибольшей кривизны поворота. Она одинакова для обоих кругов.",
    "Brakes measures metres before the apex at the first brake input above 2 %.": (
        "Тормоз — расстояние в метрах до апекса при первом нажатии на тормоз более чем на 2 %."
    ),
    (
        "Full throttle measures metres after the apex when the throttle reaches 98 % from "
        "minimum speed onwards. A negative value means before the apex."
    ): (
        "Полный газ — расстояние в метрах после апекса до первого нажатия на газ не менее "
        "чем на 98 % после достижения минимальной скорости. Отрицательное значение "
        "означает, что это произошло до апекса."
    ),
    (
        "Earlier or later in brackets compares your pedal position on the track with the "
        "reference lap. A dash means no point was detected. Speeds show the difference in "
        "km/h."
    ): (
        "«Раньше» или «позже» в скобках показывает смещение точки нажатия педали "
        "относительно эталонного круга. Прочерк означает, что точка не найдена. Для "
        "скоростей указана разница в км/ч."
    ),
    (
        "Past the limit lists seconds of locking, wheelspin and sliding by axle. The two "
        "axles can slide together. Reaching the grip limit alone does not count."
    ): (
        "В столбце «За пределом» указано время блокировок, пробуксовок и бокового "
        "скольжения по осям в секундах. Обе оси могут скользить одновременно. Само "
        "достижение предела сцепления не учитывается."
    ),
    (
        "Time is the duration of this section. Δ shows time lost (+) or gained (−) against "
        "the reference."
    ): (
        "Время — длительность прохождения участка. Δ показывает потерю (+) или выигрыш (−) "
        "относительно эталона."
    ),
    (
        "At this distance, a positive value means time lost to the reference lap. A "
        "negative value means time gained."
    ): (
        "Положительная разница в этой точке означает потерю времени относительно эталонного"
        " круга. Отрицательная — выигрыш."
    ),
    "Past the limit [s]": "За пределом [с]",
    "Δ ref [s]": "Δ к эталону [с]",
    "Straights": "Прямые",
    "lock {seconds}": "блок. {seconds}",
    "spin {seconds}": "букс. {seconds}",
    "front slide {seconds}": "снос {seconds}",
    "rear slide {seconds}": "занос {seconds}",
    ("Click a corner or select it and press Enter or Space to see it on the graphs and map."): (
        "Нажмите на поворот или выберите его и нажмите Enter либо пробел, чтобы увидеть его"
        " на графиках и карте."
    ),
    "Observer": "Наблюдатель",
    "Live timing, driver tracking and map in your browser. Read-only by default.": (
        "Хронометраж, отслеживание пилотов и карта в браузере в реальном времени. По "
        "умолчанию доступен только просмотр."
    ),
    "Browser access": "Доступ из браузера",
    "The observed driver's position and the number of cars in the standings.": "Позиция наблюдаемого пилота и число машин в таблице результатов.",
    "The lap of the observed driver. The leader may be on a different lap.": "Круг наблюдаемого пилота. У лидера номер круга может быть другим.",
    "Last lap and gap to this driver's best lap in this session.": "Последний круг и разница с лучшим кругом этого пилота за сессию.",
    "Personal best and gap to the fastest lap of the session.": "Личный рекорд и разница с лучшим кругом сессии.",
    "Personal best": "Личный рекорд",
    "{gap} s to PB": "{gap} с к личному",
    "{gap} s to fastest": "{gap} с к лучшему",
    "Enable observer page": "Включить страницу наблюдателя",
    "Spectator": "Зритель",
    "Director": "Режиссура",
    "LFS panel": "Панель LFS",
    "Tyres (F9)": "Шины (F9)",
    "Damage (F10)": "Повреждения (F10)",
    "Cycle": "Чередовать",
    "Off": "Выкл.",
    "Choose the driver and view shown in LFS and the shared video.": "Выберите пилота и ракурс для окна LFS и видеотрансляции.",
    "Auto": "Авто",
    "Chase": "Сзади",
    "Cockpit": "Кокпит",
    "Camera control unavailable": "Управление камерой недоступно",
    "Watch": "Смотреть",
    "TV": "ТВ",
    "Shots": "Планы",
    "Front": "Спереди",
    "Side": "Сбоку",
    "Low": "У земли",
    "Choose captions": "Выбрать титры",
    "Battle": "Борьба",
    "Captions": "Титры",
    "Show the standings, the driver on camera and its battle over the picture": "Показывает поверх изображения положение в гонке, пилота в кадре и его борьбу",
    "Trackside": "У трассы",
    "Skip this camera": "Убрать эту камеру",
    "For a camera with something in front of it: it is not used again on this track": "Для камеры, которой что-то мешает: на этой трассе она больше не используется",
    "Use all again": "Вернуть все",
    "Use again the cameras skipped on this track": "Снова использовать камеры, убранные на этой трассе",
    "Aerial": "Сверху",
    "Choose a driver": "Выберите пилота",
    "Driver ahead": "Пилот впереди",
    "Driver behind": "Пилот сзади",
    "On camera": "В кадре",
    "Waiting for LFS": "Ожидание LFS",
    "Click {button} within five minutes and the video connects by itself. In a page that is already open, enter the code in the {view} panel on Session.": (
        "Нажмите «{button}» в течение пяти минут, и видео подключится само. Если страница уже открыта, введите код на панели «{view}» в представлении «Сессия»."
    ),
    "Hide floating controls": "Скрыть плавающую панель",
    "Share over the Internet": "Поделиться через интернет",
    (
        "Share the link privately. You can authorize two browsers, one at a time. Each has "
        "its own code and a 10-minute window to join."
    ): (
        "Отправляйте ссылку в личном сообщении. Можно по очереди разрешить доступ двум "
        "браузерам. У каждого свой код и 10 минут на подключение."
    ),
    "Add device": "Добавить устройство",
    "Device 1": "Устройство 1",
    "Device 2": "Устройство 2",
    "Two devices authorized": "Доступ разрешён двум устройствам",
    "Waiting for browser": "Ожидание браузера",
    "Open the same link on the other device and request a new code.": "Откройте ту же ссылку на другом устройстве и запросите новый код.",
    "Guest code": "Код гостя",
    "Authorize": "Разрешить",
    (
        "Your guest clicks Request access and reads you the code. Enter it here and press "
        "Authorize within two minutes."
    ): (
        "Гость нажимает «Запросить доступ» и сообщает вам код. В течение двух минут введите"
        " его здесь и нажмите «Разрешить»."
    ),
    "Private link for your guest": "Приватная ссылка для гостя",
    "1  ·  Creating your link…": "1  ·  Создание ссылки…",
    "2  ·  Link ready to share": "2  ·  Ссылка готова к отправке",
    "3  ·  Enter the guest’s six digits here": "3  ·  Введите шесть цифр от гостя",
    "3  ·  Access requested. Enter the code here": "3  ·  Запрошен доступ. Введите код здесь",
    "Private connection": "Приватное подключение",
    "Let my guest choose the LFS driver and camera": "Разрешить гостю выбирать пилота и камеру LFS",
    (
        "A guest controls the shared camera. Clear the camera permission on their device to "
        "take back control."
    ): (
        "Общей камерой управляет гость. Чтобы вернуть управление, снимите флажок доступа к "
        "камере у его устройства."
    ),
    "Everyone sees the same view. Only one guest can control the camera at a time.": (
        "Все видят один и тот же ракурс. В каждый момент управлять камерой может только один гость."
    ),
    "Available when LFS allows spectator cameras and capture is off.": "Доступно, когда LFS разрешает зрительские камеры и запись выключена.",
    "Waiting for Cloudflare to publish the address. This can take several minutes.": "Ожидание публикации адреса в Cloudflare. Это может занять несколько минут.",
    "Connecting to Cloudflare…": "Подключение к Cloudflare…",
    "Waiting for your approval": "Ожидается ваше разрешение",
    "The address is still unavailable. Try Create private link again.": "Адрес пока недоступен. Снова нажмите «Создать приватную ссылку».",
    "Invalid or expired code. Check with your guest.": "Код неверен или истёк. Уточните его у гостя.",
    "Include live game video": "Включить прямую трансляцию игры",
    "Up to 1080p at 30 fps, depending on the game window and the connection.": "До 1080p при 30 кадрах/с в зависимости от окна игры и качества соединения.",
    "Video requires the Windows video components.": "Для видео нужны видеокомпоненты Windows.",
    "Create private link": "Создать приватную ссылку",
    "Copy private link": "Скопировать приватную ссылку",
    "Choose cloudflared.exe": "Выберите cloudflared.exe",
    "Cloudflare connector (cloudflared.exe cloudflared-windows-amd64.exe)": "Коннектор Cloudflare (cloudflared.exe cloudflared-windows-amd64.exe)",
    "Get cloudflared": "Скачать cloudflared",
    "Share timing, the map and driver tracking.": (
        "Поделиться хронометражем, картой и карточками пилотов."
    ),
    "Only you direct the camera until you allow it.": (
        "Камерой управляете только вы, пока не дадите разрешение."
    ),
    "The first device you authorize gets this permission as soon as LFS allows it. You can revoke it at any time.": (
        "Первое устройство, которому вы откроете доступ, получит это право, как только позволит LFS. Его можно отозвать в любой момент."
    ),
    "Invite my engineer before driving": "Пригласить инженера до выезда",
    (
        "Your engineer sees fuel, tyres and driver inputs while you drive. Restarting a "
        "race keeps the link active. Closing Studio ends it."
    ): (
        "Во время заезда инженер видит данные о топливе, шинах и действиях пилота. После "
        "перезапуска гонки ссылка продолжает работать, при закрытии Studio отключается."
    ),
    "The guest disconnected. Create a new link to share again.": "Гость отключился. Для повторного подключения создайте новую ссылку.",
    "Disconnect": "Отключиться",
    "Disconnect from Observer? You’ll need the host’s approval to join again.": (
        "Отключиться от наблюдателя? Для повторного подключения понадобится разрешение ведущего."
    ),
    "Waiting for the driver": "Ожидание пилота",
    "Connection lost. Retrying…": "Связь потеряна. Повторное подключение…",
    "Could not disconnect. Try again.": "Не удалось отключиться. Повторите попытку.",
    "You’ve disconnected from Observer.": "Вы отключились от наблюдателя.",
    (
        "Cloudflare carries the Observer page and data. Direct video shares both public IP "
        "addresses and may be blocked by some networks."
    ): (
        "Страница наблюдателя и данные передаются через Cloudflare. При прямой передаче "
        "видео обе стороны видят внешние IP-адреса друг друга. В некоторых сетях такое "
        "соединение блокируется."
    ),
    "Disable local network access before inviting a remote guest.": "Перед приглашением удалённого гостя отключите доступ по локальной сети.",
    "Stop local video sharing first.": "Сначала остановите передачу видео по локальной сети.",
    "Choose the latest official cloudflared executable.": "Выберите последнюю официальную версию исполняемого файла cloudflared.",
    "Creating a temporary link…": "Создание временной ссылки…",
    "Send the link privately via Discord or Telegram": "Отправьте ссылку личным сообщением в Discord или Telegram",
    "This invitation expired. Create a new link.": "Срок приглашения истёк. Создайте новую ссылку.",
    "Waiting for the authorized browser…": "Ожидание авторизованного браузера…",
    "Video with audio": "Видео со звуком",
    "Video without audio": "Видео без звука",
    "Guest connected": "Гость подключён",
    "Link closed. Create a new invitation to share again.": "Ссылка закрыта. Для возобновления доступа создайте новое приглашение.",
    "Could not create a protected link. Check cloudflared and the connection.": "Не удалось создать защищённую ссылку. Проверьте cloudflared и соединение.",
    "Sharing stopped. The session, mode or connection changed.": "Доступ прекращён. Изменилась сессия, режим или подключение.",
    "Waiting for verified driver telemetry.": "Ожидание подтверждённой телеметрии пилота.",
    "Select cloudflared on the game PC. Your guest only needs a browser.": "Выберите cloudflared на игровом ПК. Гостю достаточно браузера.",
    "The guest can see the game window, including LFS menus and chat.": "Гость видит окно игры вместе с меню и чатом LFS.",
    (
        "Watch Live for Speed live. Connecting video shares your public IP address with the"
        " host. Timing works without video."
    ): (
        "Смотрите Live for Speed в прямом эфире. При подключении видео ведущий увидит ваш "
        "внешний IP-адрес. Хронометраж работает и без видео."
    ),
    "Watch live": "Смотреть в прямом эфире",
    (
        "Could not connect directly to the host. Check both networks or try again. Timing "
        "continues."
    ): (
        "Не удалось подключиться напрямую к ведущему. Проверьте обе сети или повторите "
        "попытку. Хронометраж продолжается."
    ),
    "This device is disconnected. Ask the host to invite you again.": "Устройство отключено. Попросите ведущего пригласить вас снова.",
    "Video requires a browser with WebRTC. Timing continues.": "Для видео нужен браузер с поддержкой WebRTC. Хронометраж продолжается.",
    "The host could not check a public IPv4 address for this browser. Turn off any VPN, proxy or WebRTC blocking, or try another browser or network. Timing continues.": "Ведущий не смог проверить внешний IPv4-адрес этого браузера. Отключите VPN, прокси или блокировку WebRTC либо попробуйте другой браузер или другую сеть. Хронометраж продолжается.",
    "The host's PC found no public address for the video. The host should check for a VPN or a firewall that blocks UDP. Timing continues.": "Компьютер ведущего не нашёл внешнего адреса для видео. Ведущему стоит проверить, не блокирует ли UDP VPN или брандмауэр. Хронометраж продолжается.",
    "The host's PC could not capture the Live for Speed window. It must be open and not minimized. Timing continues.": "Компьютер ведущего не смог захватить окно Live for Speed. Оно должно быть открыто и не свёрнуто. Хронометраж продолжается.",
    "Video did not connect: the host's network uses a different public port for each destination, which direct video rarely gets through. Timing continues.": "Видео не подключилось: сеть ведущего использует для каждого адресата свой внешний порт, и прямое видео через неё проходит редко. Хронометраж продолжается.",
    "The video connection was lost. Try again. Timing continues.": "Видеосвязь прервалась. Повторите попытку. Хронометраж продолжается.",
    "The host is not sharing audio.": "Ведущий не передаёт звук.",
    "Follow on map": "Следить на карте",
    "Launch LFS for spectating": "Запустить LFS для просмотра",
    "Choose LFS.exe": "Выберите LFS.exe",
    "Live sessions and replays. Starts LFS with Studio’s InSim port.": "Для прямых трансляций и повторов. Запускает LFS с портом InSim, заданным в Studio.",
    "Show pedals in LFS": "Показывать педали в LFS",
    "Hide chase mirror": "Скрыть зеркало в виде сзади",
    (
        "Studio applies only the selected options available in cfg.txt and restores them "
        "when LFS closes."
    ): (
        "Studio применяет только выбранные параметры, доступные в cfg.txt, и "
        "восстанавливает их при закрытии LFS."
    ),
    "Cockpit and Chase show the pedals. TV and Aerial hide them.": "Педали видны в кокпите и в виде сзади, но скрыты в режимах «ТВ» и «Сверху».",
    "Cockpit mirrors stay unchanged.": "Зеркала в кокпите не изменятся.",
    "Restore the pending setting before choosing another LFS installation.": "Восстановите исходные настройки перед выбором другой установки LFS.",
    "Set the InSim host to this PC first.": "Сначала укажите этот ПК в качестве хоста InSim.",
    "Choose the local LFS.exe file.": "Выберите локальный файл LFS.exe.",
    "Studio could not save the LFS path.": "Studio не удалось сохранить путь к LFS.",
    "Stop capture before launching LFS.": "Остановите запись перед запуском LFS.",
    "Studio could not start the LFS helper.": "Studio не удалось запустить вспомогательную программу для LFS.",
    "Checking for a pending LFS setting restore…": "Проверка настроек LFS, ожидающих восстановления…",
    "Select a live session or a replay in LFS.": "Выберите текущую сессию или повтор в LFS.",
    "The original LFS setting has been restored.": "Исходная настройка LFS восстановлена.",
    "Another Studio helper is already watching LFS.": "Другой процесс Studio уже следит за LFS.",
    "LFS is already open. Close it before using this button.": "LFS уже запущена. Перед нажатием этой кнопки закройте игру.",
    "Studio could not verify that LFS is closed.": "Studio не удалось убедиться, что LFS закрыта.",
    "Check the selected LFS.exe and the InSim port.": "Проверьте выбранный LFS.exe и порт InSim.",
    "LFS could not start. Check the selected LFS.exe.": "Не удалось запустить LFS. Проверьте выбранный LFS.exe.",
    "OutGauge was changed separately. Studio kept the new value.": "Параметр OutGauge изменён отдельно. Studio сохранила новое значение.",
    "Could not restore the LFS setting. Check cfg.txt with LFS closed and retry.": (
        "Не удалось восстановить настройку LFS. Закройте LFS, проверьте cfg.txt и повторите"
        " попытку."
    ),
    "Check the pending setting in cfg.txt before restarting LFS.": "Проверьте в cfg.txt настройку, ожидающую восстановления, перед перезапуском LFS.",
    "Driver inputs": "Действия пилота",
    (
        "Spectator timing only needs InSim. On Windows, Observer → Launch LFS for "
        "spectating enables it automatically."
    ): (
        "Зрителю для хронометража достаточно InSim. В Windows команда «Наблюдатель → "
        "Запустить LFS для просмотра» включает его автоматически."
    ),
    "Fastest lap": "Быстрейший круг",
    "Pole": "Поул",
    "Ahead of personal best at the last split": "Опережает личный рекорд на последней отсечке",
    "Behind personal best at the last split": "Уступает личному рекорду на последней отсечке",
    "Brake": "Тормоз",
    "Angle of the front wheels in degrees, with an arrow to the side they turn to. The drawing turns four times as far, so that you see small corrections.": "Угол передних колёс в градусах со стрелкой в сторону поворота. Рисунок поворачивается вчетверо сильнее, чтобы были видны небольшие поправки.",
    "Monitor": "Монитор",
    "Driver view": "Вид пилота",
    (
        "Select cockpit view in LFS and choose the game window. Watch live at up to 1080p "
        "and 30 fps. Stop video at any time without interrupting telemetry."
    ): (
        "В LFS переключитесь на вид из кокпита и выберите окно игры. Прямая трансляция до "
        "1080p при 30 кадрах/с. Видео можно остановить в любой момент, не прерывая "
        "телеметрию."
    ),
    (
        "For local video, click Studio → Observer → Share LFS video on the PC running LFS. "
        "Enter the six-digit code shown in Studio here."
    ): (
        "Для передачи видео по локальной сети на ПК с LFS выберите «Studio → Наблюдатель → "
        "Передавать видео LFS». Введите здесь шестизначный код из Studio."
    ),
    "Video help": "Справка по видео",
    "Video code": "Код видео",
    "One device per code. You have five minutes to connect.": "Один код на устройство. На подключение есть пять минут.",
    "Check the code in Studio. If it has expired, share again for a new one.": (
        "Проверьте код в Studio. Если срок истёк, запустите передачу снова, чтобы получить "
        "новый код."
    ),
    "Already paired. Stop video in Studio and share again to switch devices.": (
        "Устройство уже подключено. Для смены устройства остановите видео в Studio и "
        "возобновите передачу."
    ),
    "Too many attempts. Wait 30 seconds and check the code in Studio.": "Слишком много попыток. Подождите 30 секунд и проверьте код в Studio.",
    "Ask your engineer": "Спросите своего инженера",
    "Ask your engineer…": "Спросить своего инженера…",
    "Connect your own assistant and ask it about your laps and your races.": "Подключите своего ассистента и спрашивайте его о своих кругах и гонках.",
    "Engineer's button": "Кнопка инженера",
    "Close (Esc)": "Закрыть (Esc)",
    "{name} is asking to read your laps.": "{name} просит доступ к вашим кругам.",
    "Allow": "Разрешить",
    "Not now": "Не сейчас",
    "Or install the plugin": "Или установите плагин",
    "Looking for the assistants on this PC…": "Поиск ассистентов на этом ПК…",
    "Your own assistant answers, with your laps in front of it. Which one do you use?": "Отвечает ваш собственный ассистент, видя ваши круги. Каким вы пользуетесь?",
    "Your own assistant answers, with your laps in front of it. None of these is on this PC yet: {names}. The web page of an assistant cannot read your laps.": "Отвечает ваш собственный ассистент, видя ваши круги. На этом ПК пока нет ни одного из них: {names}. Веб-страница ассистента не может читать ваши круги.",
    "Its app for Windows, or Codex": "Приложение для Windows или Codex",
    "Its app for Windows": "Приложение для Windows",
    "In VS Code or in a terminal": "В VS Code или в терминале",
    "Google's, with Gemini": "От Google, с моделями Gemini",
    "In VS Code, its app or a terminal": "В VS Code, в своём приложении или в терминале",
    "Cursor, with its new name": "Cursor под новым именем",
    "With models that run on this PC": "С моделями, которые работают на этом ПК",
    "Another assistant": "Другой ассистент",
    "See how": "Как это сделать",
    "In use": "Используется",
    "It will be able to read your laps and the live session and to open them in Studio, never to change them. What it reads goes to its provider, like what you write to it.": "Он сможет читать ваши круги и текущую сессию и открывать их в Studio, но не изменять. Всё, что он прочитает, уходит его провайдеру, как и то, что вы ему пишете.",
    "The settings of {name} are not as expected. Nothing was changed in them.": "Настройки {name} выглядят не так, как ожидалось. В них ничего не изменено.",
    "The settings of {name} could not be saved.": "Не удалось сохранить настройки {name}.",
    "{name} could not do it: {detail}": "{name} не может это сделать: {detail}",
    "If your assistant takes MCP servers, add this one in its settings. Then close it and open it again.": "Если ваш ассистент поддерживает серверы MCP, добавьте этот в его настройки. Затем закройте его и откройте снова.",
    "Settings for your assistant": "Настройки для вашего ассистента",
    "Copy": "Копировать",
    "Done": "Готово",
    "One step left: quit {name} completely, also with a right click on its icon next to the clock if it has one, and open it again.": "Остался один шаг: полностью закройте {name}, в том числе правой кнопкой мыши по значку рядом с часами, если он есть, и откройте снова.",
    "One step left: open a chat in {name}, press the hammer and switch on {entry}.": "Остался один шаг: откройте чат в {name}, нажмите на молоток и включите {entry}.",
    "One step left: close your assistant and open it again.": "Остался один шаг: закройте своего ассистента и откройте снова.",
    "{name} no longer has the connection in its settings.": "В настройках {name} больше нет подключения.",
    "Connect again": "Подключить снова",
    "It can read all you have recorded, open or not.": "Он может читать всё, что вы записали, открыто оно или нет.",
    "It can read this session as it goes, and all you have recorded.": "Он может читать эту сессию по ходу дела и всё, что вы записали.",
    "On screen: {lap}": "На экране: {lap}",
    "Lap {n}": "Круг {n}",
    "Write your question…": "Напишите вопрос…",
    "Your question": "Ваш вопрос",
    "Ask": "Спросить",
    "{name} opens with the question typed, and you send it.": "{name} открывается с уже написанным вопросом, а отправляете его вы.",
    "The question is copied for you to paste it in {name}.": "Вопрос копируется, чтобы вы вставили его в {name}.",
    "The question is copied for you to paste it in your assistant.": "Вопрос копируется, чтобы вы вставили его в своём ассистенте.",
    "{name} is opening with your question. Send it there.": "{name} открывается с вашим вопросом. Отправьте его там.",
    "Your question is copied. Paste it in {name}.": "Вопрос скопирован. Вставьте его в {name}.",
    "Your question is copied. Paste it in your assistant.": "Вопрос скопирован. Вставьте его в своём ассистенте.",
    "Last question: {time}.": "Последний вопрос: {time}.",
    "Change assistant": "Сменить ассистента",
    "Where do I lose time?": "Где я теряю время?",
    "I have a lap open in LFS Race Engineer. Where do I lose time in it, and what should I do differently?": "У меня открыт круг в LFS Race Engineer. Где я теряю на нём время и что стоит делать иначе?",
    "Compare it with my best": "Сравни с моим лучшим",
    "Compare the lap I have open in LFS Race Engineer with my best one with the same car and track. What changes between them?": "Сравни круг, открытый у меня в LFS Race Engineer, с моим лучшим кругом на той же машине и трассе. Чем они отличаются?",
    "How is the stint going?": "Как идёт стинт?",
    "Look in LFS Race Engineer at the stint of the lap I have open. How do the pace, the tyres and the fuel hold up?": "Посмотри в LFS Race Engineer стинт, к которому относится открытый круг. Как держатся темп, шины и топливо?",
    "Where can I improve most?": "Где я могу прибавить больше всего?",
    "Go over everything I have recorded in LFS Race Engineer. Where can I improve most as a driver?": "Просмотри всё, что у меня записано в LFS Race Engineer. В чём я как пилот могу прибавить больше всего?",
    "Which corners cost me time?": "В каких поворотах я теряю время?",
    "Look in LFS Race Engineer at the laps of my last stint. In which corners do I keep losing time, and why?": "Посмотри в LFS Race Engineer круги моего последнего стинта. В каких поворотах я раз за разом теряю время и почему?",
    "What should I practise?": "Что мне тренировать?",
    "From what I have recorded in LFS Race Engineer, what should I practise today?": "Судя по тому, что записано у меня в LFS Race Engineer, что мне сегодня тренировать?",
    "How am I doing?": "Как у меня дела?",
    "Look in LFS Race Engineer at the session I am driving. How am I doing, and what are the drivers around me doing?": "Посмотри в LFS Race Engineer сессию, в которой я сейчас еду. Как у меня дела и что делают пилоты рядом со мной?",
    "When should I stop?": "Когда мне на пит-стоп?",
    "With the live data of LFS Race Engineer, when should I make my pit stop, and what should I change in it?": "По данным LFS Race Engineer в реальном времени: когда мне лучше заехать на пит-стоп и что на нём изменить?",
    "How fast are the others?": "Какой темп у других?",
    "Look in LFS Race Engineer at the pace of the cars ahead of me and behind me in this session. How does it compare with mine?": "Посмотри в LFS Race Engineer темп машин впереди и позади меня в этой сессии. Каков он по сравнению с моим?",
    "Connect": "Подключиться",
    "Connected": "Подключено",
    "Connecting…": "Подключение…",
    "Share video": "Передавать видео",
    "Share video and audio": "Передавать видео и звук",
    "Stop sharing": "Прекратить передачу",
    "Enter this code on one trusted device to watch live with any audio you included.": (
        "Введите код на одном доверенном устройстве для просмотра прямой трансляции. Звук "
        "будет доступен, если вы включили его передачу."
    ),
    "Video link unavailable. Check the local network and use a new code.": "Видеосвязь недоступна. Проверьте локальную сеть и введите новый код.",
    (
        "Choose the Live for Speed window. Video stays on this PC until you share it. Live "
        "sessions keep up to three minutes in memory."
    ): (
        "Выберите окно Live for Speed. До включения передачи видео остаётся на этом ПК. Для"
        " прямого эфира в памяти хранится до трёх минут видео."
    ),
    "Show LFS window": "Показать окно LFS",
    "Stop video": "Остановить видео",
    "Share LFS video": "Передавать видео LFS",
    "Stop sharing in the browser before starting another video.": "Перед запуском нового видео остановите передачу в браузере.",
    "Video code  {code}": "Код видео  {code}",
    (
        "Open the address above on one device. In the {view} panel on Session, enter the "
        "code and press Connect within five minutes."
    ): (
        "Откройте указанный выше адрес на одном устройстве. В представлении «Сессия» на панели "
        "«{view}» введите код и нажмите «Подключиться» в течение пяти минут."
    ),
    "One device paired. To switch devices, stop video and share again.": (
        "Подключено одно устройство. Чтобы сменить его, остановите видео и включите передачу снова."
    ),
    "If switching windows silences the game, enable “Sound when window is inactive” in the LFS sound options.": "Если игра замолкает при переключении окон, включите «Sound when window is inactive» в настройках звука LFS.",
    (
        "Choose whether to include audio, then share LFS video to get a one-use code. "
        "Timing works without a code."
    ): (
        "Выберите, передавать ли звук, затем включите передачу видео LFS для получения "
        "одноразового кода. Хронометраж работает без кода."
    ),
    "Back 10 seconds": "Назад на 10 секунд",
    "Forward 10 seconds": "Вперёд на 10 секунд",
    "Resume playback": "Продолжить воспроизведение",
    "Pause playback": "Приостановить воспроизведение",
    "Slow motion": "Замедление",
    "Playback position": "Позиция воспроизведения",
    "Delayed": "С задержкой",
    "Playing earlier footage. Return to live to control the LFS camera.": (
        "Воспроизводится более ранняя запись. Для управления камерой LFS вернитесь к прямому эфиру."
    ),
    "Live": "В эфире",
    "Return to live": "Вернуться в эфир",
    "Replay the lead-up to this event for {driver}": "Посмотреть, что предшествовало этому событию у пилота {driver}",
    "Focus in LFS": "Показать в LFS",
    "Permission needed": "Нужно разрешение",
    "To direct from this PC, choose Spectator in Studio with capture stopped and click {button}.": (
        "Чтобы вести режиссуру с этого ПК, остановите запись, выберите в Studio режим «Зритель» и нажмите «{button}»."
    ),
    "To direct from this device, tick {permission} in Studio, click {copy} and open that link here.": (
        "Чтобы вести режиссуру с этого устройства, установите в Studio флажок «{permission}», нажмите «{copy}» и откройте ссылку здесь."
    ),
    "The host can let this device choose the driver and the camera from Studio.": (
        "Ведущий может разрешить в Studio, чтобы пилота и камеру выбирали на этом устройстве."
    ),
    "Window sharing is unavailable. Try Chrome or Edge on the PC running LFS.": "Передача окна недоступна. Попробуйте Chrome или Edge на ПК с LFS.",
    "No window was shared.": "Передача окна не включена.",
    "Choose the LFS window instead of a screen or browser tab.": "Выберите окно LFS, а не весь экран или вкладку браузера.",
    "Video unavailable. Keep LFS open in windowed mode and try again.": "Видео недоступно. Оставьте LFS открытой в оконном режиме и повторите попытку.",
    "Window sharing ended.": "Передача окна закончена.",
    "Live video only. This browser could not buffer the last three minutes.": "Только прямой эфир. Браузеру не удалось сохранить последние три минуты.",
    "That moment has left the buffer. Back to live.": "Этого момента уже нет в буфере. Возврат в эфир.",
    "LFS did not confirm the change": "LFS не подтвердила изменение",
    "No active alerts": "Нет активных оповещений",
    "Close camera panel": "Закрыть панель камеры",
    "First timed lap": "Первый зачётный круг",
    "Covering the field": "Обзор пелотона",
    "Battle for P{pos}": "Борьба за P{pos}",
    "Pit lane": "Пит-лейн",
    "Allow camera control": "Разрешить управление камерой",
    "Allow next pit stop instructions (F12)": "Разрешить указания на следующий пит-стоп (F12)",
    "Let this engineer manage my pit stops (F12)": "Разрешить инженеру управлять моими пит-стопами (F12)",
    "In a relay race, permission pauses in pit lane and during other drivers' turns.": (
        "В гонках со сменой пилотов разрешение приостанавливается на пит-лейне и во время "
        "смен других пилотов."
    ),
    "Driver swap. Your engineer sees public timing only until you return.": (
        "Смена пилота. До вашего возвращения инженер видит только общедоступный хронометраж."
    ),
    "Driver change": "Смена пилота",
    "Driver swap · Public timing": "Смена пилота · Общий хронометраж",
    "Tick this before you open the page to manage your next stop on this PC. Share the link only with your engineer. Anyone with the link can send instructions to LFS for your next stop.": (
        "Установите флажок до открытия страницы, чтобы управлять следующим пит-стопом на этом ПК. Отправляйте ссылку только своему инженеру. Любой, у кого она есть, может передавать в LFS указания на следующий пит-стоп."
    ),
    "One device at a time. Changes go directly to LFS.": "Только одно устройство одновременно. Изменения передаются прямо в LFS.",
    "Copy pit control link": "Скопировать ссылку управления пит-стопами",
    "Check the full tank capacity before converting percentages to litres.": "Перед пересчётом процентов в литры проверьте ёмкость полного бака.",
    "Full tank for {car}: {litres} L": "Полный бак {car}: {litres} л",
    "Copy control link": "Скопировать ссылку управления",
    "Ticked when you open the page on this PC. To direct from another device, share the control link only with someone you trust. Untick to revoke both.": (
        "Флажок ставится при открытии страницы на этом ПК. Чтобы вести режиссуру с другого устройства, отправьте ссылку управления только тому, кому доверяете. Снимите флажок, чтобы отозвать оба доступа."
    ),
    "To control the camera, enable the Observer page with capture stopped.": (
        "Чтобы управлять камерой, остановите запись и включите страницу наблюдателя."
    ),
    "Ticked when you open the page on this PC. Guests need separate permission.": (
        "Флажок ставится при открытии страницы на этом ПК. Гостям нужно отдельное разрешение."
    ),
    "Cars": "Машины",
    "Object": "Объект",
    "Yellow flag": "Жёлтый флаг",
    "Blue flag": "Синий флаг",
    "Spectate in LFS with InSim enabled and capture stopped.": "Перейдите в режим зрителя в LFS, включите InSim и остановите запись.",
    (
        "Open the interactive camera panel over LFS. Join as a spectator with InSim "
        "enabled. No capture or browser is needed."
    ): (
        "Открыть интерактивную панель камеры поверх LFS. Войдите в сессию как зритель и "
        "включите InSim. Запись и браузер не требуются."
    ),
    "Viewing mode": "Режим наблюдения",
    "LFS launch options": "Параметры запуска LFS",
    "Video and audio": "Видео и звук",
    "Local permissions": "Локальные разрешения",
    (
        "Enable the Observer page to open it on this PC, share it on your network or "
        "create a private Internet link."
    ): (
        "Включите страницу «Наблюдатель», чтобы открыть её на этом ПК, предоставить "
        "доступ по локальной сети или создать приватную ссылку для доступа через интернет."
    ),
    "Available when Studio detects you driving in LFS.": (
        "Доступно, когда Studio определит, что вы за рулём в LFS."
    ),
    "Start capture to enable Race engineer.": (
        "Начните запись, чтобы включить режим «Гоночный инженер»."
    ),
    "Race engineer": "Гоночный инженер",
    (
        "Public timing and tracking for up to four drivers. Works while driving or "
        "spectating in LFS, without starting a capture."
    ): (
        "Общедоступный хронометраж и отслеживание до четырёх пилотов. Работает за рулём и в"
        " режиме зрителя LFS без запуска записи."
    ),
    (
        "Share your telemetry and optional cockpit video. You can invite your engineer "
        "before you drive."
    ): (
        "Делитесь телеметрией и, по желанию, видео из кабины. Инженера можно пригласить до "
        "выезда на трассу."
    ),
    "Join a session in LFS and enable InSim. No capture is required.": "Войдите в сессию LFS и включите InSim. Запись не требуется.",
    "InSim connected": "InSim подключён",
    "Waiting for drivers on track.": "Ожидание выезда пилотов на трассу.",
    "Allow access from my local network": "Разрешить доступ из локальной сети",
    (
        "If enabled, anyone on your network can view the page without a password. Windows "
        "may ask for permission."
    ): (
        "Любой пользователь вашей сети сможет открыть страницу без пароля. Windows может "
        "запросить разрешение."
    ),
    "Open in browser": "Открыть в браузере",
    "Page address": "Адрес страницы",
    "Local network": "Локальная сеть",
    "Copied": "Скопировано",
    "Copy address": "Скопировать адрес",
    "Copy addresses": "Скопировать адреса",
    "No local network address found. The address above works on this computer.": (
        "Адрес в локальной сети не найден. Указанный выше адрес работает на этом компьютере."
    ),
    "Inactive": "Неактивно",
    "Enable the page to follow the session in a browser.": "Включите страницу, чтобы следить за сессией в браузере.",
    "Enable InSim in LFS for public timing. To share your telemetry, also start capture. Overlay-only mode works too.": "Включите InSim в LFS, чтобы видеть общие результаты. Для передачи телеметрии запустите также запись. Подойдёт и режим «Только оверлей».",
    "Data paused": "Данные приостановлены",
    "The browser is showing the last update. Waiting for fresh data.": "Браузер показывает последнее обновление. Ожидание новых данных.",
    "Available": "Доступно",
    "Not served": "Не запущено",
    "Not available: {error}": "Недоступно: {error}",
    "It opens on this computer only.": "Страница открывается только на этом компьютере.",
    "On this computer, use {local}": "На этом компьютере откройте {local}",
    "Live timing · LFS Race Engineer": "Хронометраж · LFS Race Engineer",
    "Classification": "Результаты",
    "Click to locate · Right-click to mark": "Нажмите, чтобы найти · Правая кнопка — отметить",
    "Tap to locate · Hold to mark": "Коснитесь, чтобы найти · Удерживайте, чтобы отметить",
    "Mark as {side}": "Отметить как {side}",
    "Clear {side}": "Снять {side}",
    "Improving laps": "С улучшением",
    ("Cumulative time at the latest split compared with the same point on the reference lap."): (
        "Время с начала круга до последней отсечки в сравнении с той же точкой эталонного круга."
    ),
    "vs pole": "к поулу",
    "vs PB": "к личному",
    "Highlights only": "Только главное",
    "No highlights in recent events": "В последних событиях нет ключевых моментов",
    "No events recorded yet": "Событий пока нет",
    "Actions unavailable": "Лента событий недоступна",
    "sets the fastest race lap in {time}": "показывает быстрейший круг гонки — {time}",
    "takes provisional pole with {time}": "занимает предварительный поул — {time}",
    "sets the fastest practice time with {time}": "показывает лучшее время тренировки — {time}",
    "improves their personal best to {time}": "улучшает личный рекорд до {time}",
    "completes a lap in {time}": "завершает круг за {time}",
    "completes S{sector} in {time} s": "проходит S{sector} за {time} с",
    "takes the race lead": "выходит в лидеры гонки",
    "enters the pit lane": "заезжает на пит-лейн",
    "leaves the pit lane": "выезжает с пит-лейна",
    "records pit stop {number}": "проводит пит-стоп № {number}",
    "receives a penalty ({penalty})": "получает штраф ({penalty})",
    "no longer has a listed penalty ({penalty})": "больше не имеет активного штрафа ({penalty})",
    "makes contact with another car": "касается другой машины",
    "hits an object": "сталкивается с объектом",
    "makes contact with the wall": "касается стены",
    "relative speed {speed} km/h": "относительная скорость {speed} км/ч",
    "starts repairs in the pits": "начинает ремонт в боксах",
    "finishes a pit stop with repairs": "завершает пит-стоп с ремонтом",
    "retires from the session": "выбывает из сессии",
    "goes off course": "выезжает за пределы трассы",
    "receives a blue flag": "получает синий флаг",
    "is no longer shown a blue flag": "больше не видит синий флаг",
    "is marked by a yellow flag": "отмечен жёлтым флагом",
    "is no longer marked by a yellow flag": "больше не отмечен жёлтым флагом",
    "takes the chequered flag": "финиширует",
    "takes the chequered flag in P{pos}": "финиширует на P{pos}",
    "Grid P{pos}": "На старте P{pos}",
    "Driver tracking": "Пилоты",
    "Mark drivers on the map or in {view} to follow them here.": (
        "Отметьте пилотов на карте или в разделе «{view}», чтобы следить за ними здесь."
    ),
    "Map": "Карта",
    "Drive-through penalty": "Проезд по пит-лейну",
    "Stop-go penalty": "Стоп-энд-гоу",
    "Time penalty {time}": "Штраф ко времени {time}",
    "Followed on map": "На карте включено слежение",
    "Car contact": "Контакт машин",
    "Object hit": "Удар об объект",
    "Wall contact": "Касание стены",
    "Light": "Лёгкий",
    "Moderate": "Средний",
    "Strong": "Сильный",
    "Closing speed {speed} km/h": "Скорость сближения {speed} км/ч",
    "Off course": "Вне трассы",
    "Retired": "Сход",
    "front": "спереди",
    "rear": "сзади",
    "front left": "спереди слева",
    "front right": "спереди справа",
    "rear left": "сзади слева",
    "rear right": "сзади справа",
    "minor bodywork": "лёгкие повреждения кузова",
    "major bodywork": "серьёзные повреждения кузова",
    "Engine damage": "Повреждение двигателя",
    "Severe engine damage": "Серьёзное повреждение двигателя",
    "Oil pressure warning": "Давление масла",
    "Battery warning": "Индикатор аккумулятора",
    "Low fuel": "Мало топлива",
    "Full map": "Вся карта",
    "Observed driver": "Наблюдаемый пилот",
    "Gap": "Отст.",
    "Interval": "Интервал",
    "Diff.": "Разн.",
    "Pits": "Питы",
    "laps": "кругов",
    "Qualifying": "Квалификация",
    "Practice": "Тренировка",
    "Lap {lap} of {total}": "Круг {lap} из {total}",
    "Fastest lap {time} · {who}": "Быстрейший круг {time} · {who}",
    "Pole {time} · {who}": "Поул {time} · {who}",
    "Session best {time} · {who}": "Лучшее время {time} · {who}",
    "live": "в эфире",
    "Replay": "Повтор",
    "Paused": "Пауза",
    "Waiting for the session…": "Ожидание сессии…",
    "Waiting for track or car positions…": "Ожидание трассы или координат машин…",
    "No signal from the application": "Нет сигнала от приложения",
    "TRACK CLEAR": "ТРАССА СВОБОДНА",
    "YELLOW FLAG": "ЖЁЛТЫЙ ФЛАГ",
    "CHEQUERED FLAG": "КЛЕТЧАТЫЙ ФЛАГ",
    "Ahead": "Впереди",
    "Behind": "Сзади",
    "Leader": "Лидер",
    "To leader {gap}": "До лидера {gap}",
    "Session best": "Лучшее в сессии",
    "To session best {gap}": "К лучшему в сессии {gap}",
    "Finish ≈ {margin} laps": "На финише ≈ {margin} кр.",
    "Performance": "Темп",
    "3-lap avg.": "Ср. 3 кр.",
    "Front {change}": "Спереди {change}",
    "Rear {change}": "Сзади {change}",
    "Left {change}": "Слева {change}",
    "Right {change}": "Справа {change}",
    "Strategy": "Стратегия",
    "Avg. / lap": "Ср. за круг",
    "Range": "Запас хода",
    "Against the driver's best lap, at this point of the track": "Относительно лучшего круга пилота в этой точке трассы",
    "{change}/lap": "{change}/кр.",
    "Previous best": "Предыдущий рекорд",
    "Sectors (s)": "Секторы (с)",
    "S{n}": "S{n}",
    "Current lap in bright text, previous lap dimmed": "Текущий круг выделен ярко, предыдущий приглушён",
    "This lap": "Этот круг",
    "against the best": "к лучшему",
    "IN THE PITS": "В БОКСАХ",
    "FINISHED": "ФИНИШ",
    "First place": "Первое место",
    "Second place": "Второе место",
    "Third place": "Третье место",
    "Other cars": "Остальные машины",
    "Lapped by leader": "Отстаёт от лидера на круг",
    "Use as the reference lap": "Сделать эталонным кругом",
    "Stop using it as the reference lap": "Снять отметку эталона",
    "Only a whole lap of a known car and track can be one.": "Эталоном может быть только полный круг с известной машиной и трассой.",
    "Reference lap for this car and track.": "Эталонный круг для этой машины и трассы.",
    "Lap:": "Круг:",
    "The lap the figures describe.": "Круг, для которого показаны значения.",
    "Select a lap in the Captures panel.": "Выберите круг на панели «Записи».",
    "ref {value}": "эталон {value}",
    "neutral": "нейтральная",
    "understeer": "недостаточная",
    "oversteer": "избыточная",
    "Handling balance": "Поворачиваемость",
    "At the limit": "На пределе",
    (
        "Studio uses the LFS lap time when valid. Otherwise it measures the lap from the recording."
    ): (
        "Studio использует корректное время круга из LFS. Если его нет, время измеряется по записи."
    ),
    (
        "Highest speed over the ground during the lap. Studio uses the speedometer if "
        "ground speed is unavailable."
    ): (
        "Наибольшая скорость относительно дороги за круг. Если эти данные недоступны, "
        "Studio использует спидометр."
    ),
    "Percentage of lap time with the throttle at 98 % or more.": "Доля времени круга с нажатием на газ не менее чем на 98 %.",
    "Percentage of lap time with the brake pedal pressed beyond 2 %.": "Доля времени круга с нажатием на тормоз более чем на 2 %.",
    (
        "Percentage of lap time when at least 95 % of the contact patch of any tyre is sliding (SlipFraction ≥ 0.95). Lock-up, wheelspin and lateral slide alerts require additional conditions."
    ): (
        "Доля времени круга, когда хотя бы у одной шины скользит не менее 95 % пятна контакта (SlipFraction ≥ 0,95). Для сигналов блокировки, пробуксовки и бокового скольжения нужны дополнительные условия."
    ),
    (
        "Estimated front slip angle minus rear slip angle, using the median from 0.5 g of lateral acceleration in either direction. Studio labels +0.5° and above as understeer, −0.5° and below as oversteer, and the range between them as neutral."
    ): (
        "Медиана оценочной разности углов увода (передняя ось минус задняя) при боковом ускорении от 0,5 g в любую сторону. От +0,5° Studio отмечает недостаточную поворачиваемость, при −0,5° и ниже — избыточную, между ними — нейтральную."
    ),
    (
        "Seconds with at least one wheel turning too slowly for the car’s speed, from 25 "
        "km/h. Even a partial lock-up counts."
    ): (
        "Время в секундах, когда хотя бы одно колесо вращается слишком медленно для "
        "скорости машины. Учитывается с 25 км/ч, включая частичную блокировку."
    ),
    (
        "Seconds with at least one wheel spinning too fast for the car’s speed. If several "
        "wheels spin together, the time counts once."
    ): (
        "Время в секундах, когда хотя бы одно колесо вращается слишком быстро для скорости "
        "машины. Одновременная пробуксовка нескольких колёс учитывается один раз."
    ),
    (
        "Seconds with at least one tyre sliding sideways past its grip limit while the car "
        "is travelling at 10.8 km/h or more."
    ): (
        "Время в секундах, когда хотя бы одна шина скользит вбок за пределом сцепления при "
        "скорости машины от 10,8 км/ч."
    ),
    (
        "The air temperature inside each tyre is averaged over the last two seconds of the "
        "lap. This shows the hottest tyre and its average."
    ): (
        "Температура воздуха в каждой шине усредняется за последние две секунды круга. "
        "Здесь указаны самая горячая шина и её средняя температура."
    ),
    (
        "Seconds with at least one front tyre sliding sideways past its grip limit. If both"
        " slide together, the time counts once."
    ): (
        "Время в секундах, когда хотя бы одна передняя шина скользит вбок за пределом "
        "сцепления. Одновременное скольжение обеих шин учитывается один раз."
    ),
    (
        "Seconds with at least one rear tyre sliding sideways past its grip limit. If both "
        "slide together, the time counts once."
    ): (
        "Время в секундах, когда хотя бы одна задняя шина скользит вбок за пределом "
        "сцепления. Одновременное скольжение обеих шин учитывается один раз."
    ),
    (
        "Lateral acceleration in either direction, in g. The 99th percentile reduces the "
        "effect of isolated spikes."
    ): (
        "Боковое ускорение в обе стороны в единицах g. Для уменьшения влияния случайных "
        "пиков берётся 99-й процентиль."
    ),
    (
        "Percentage of lap time with at least 0.5 g of lateral acceleration in either direction."
    ): "Доля времени круга с боковым ускорением не менее 0,5 g в любую сторону.",
    (
        "Longitudinal deceleration in g. The 99th percentile reduces the effect of isolated spikes."
    ): (
        "Продольное замедление в единицах g. Для уменьшения влияния случайных пиков берётся"
        " 99-й процентиль."
    ),
    (
        "Each time the brake pedal goes above 2 %. Braking already in progress at the start"
        " of the lap counts once."
    ): (
        "Каждое нажатие на тормоз с переходом через порог 2 %. Торможение, начатое до "
        "пересечения стартовой линии, учитывается один раз."
    ),
    (
        "Seconds with at least one front wheel locking up at 25 km/h or more. If both lock "
        "together, the time counts once."
    ): (
        "Время блокировки хотя бы одного переднего колеса при скорости от 25 км/ч в "
        "секундах. Одновременная блокировка двух колёс учитывается один раз."
    ),
    (
        "Seconds with at least one rear wheel locking up at 25 km/h or more. If both lock "
        "together, the time counts once."
    ): (
        "Время блокировки хотя бы одного заднего колеса при скорости от 25 км/ч в секундах."
        " Одновременная блокировка двух колёс учитывается один раз."
    ),
    (
        "Median percentage of the total braking force delivered by the front tyres when the"
        " brake pedal is pressed beyond 30 %."
    ): (
        "Медианная доля общей тормозной силы, приходящаяся на передние шины при нажатии на "
        "тормоз более чем на 30 %."
    ),
    (
        "Suspension travel in mm at the front wheel that moved the most. The lowest and "
        "highest 0.5 % of readings are excluded."
    ): (
        "Ход подвески в мм на переднем колесе с наибольшим перемещением. Отброшено по 0,5 %"
        " наибольших и наименьших значений."
    ),
    (
        "Suspension travel in mm at the rear wheel that moved the most. The lowest and "
        "highest 0.5 % of readings are excluded."
    ): (
        "Ход подвески в мм на заднем колесе с наибольшим перемещением. Отброшено по 0,5 % "
        "наибольших и наименьших значений."
    ),
    (
        "Degrees of body roll per g of lateral acceleration. The median uses corners in "
        "both directions from 0.5 g."
    ): (
        "Крен кузова в градусах на 1 g бокового ускорения. Медиана по поворотам в обе "
        "стороны при ускорении от 0,5 g."
    ),
    "Highest engine speed recorded during the lap, in revolutions per minute.": "Максимальная частота вращения двигателя за круг в оборотах в минуту.",
    "Share of lap time with both throttle and brake at 2 % or less, at any speed. The coasting channel requires both pedals below 5 % and a speed above 3 m/s.": "Доля времени круга при нажатии на газ и тормоз не более чем на 2 % при любой скорости. Канал движения накатом требует менее 5 % на обеих педалях и скорости выше 3 м/с.",
    (
        "Number of changes from one engaged gear to another. Passing through neutral adds "
        "no extra change."
    ): (
        "Число переключений между включёнными передачами. Проход через нейтраль не "
        "считается отдельным переключением."
    ),
    (
        "Fuel level at the start of the lap minus the level at the end, as a percentage of "
        "the full tank."
    ): "Разница между уровнем топлива в начале и конце круга в процентах от ёмкости бака.",
    "Locked": "Блокировка",
    "Wheelspin": "Пробуксовка",
    "Sliding": "Скольжение",
    "Hottest tyre": "Самая горячая шина",
    "Tyre contact patch slip": "Скольжение в пятне контакта",
    (
        "LFS reports the share of the tyre contact patch that is sliding. A reading of 95% "
        "or more counts towards time at the grip limit. Check the three event charts to see"
        " whether a wheel also locked, spun or slid sideways."
    ): (
        "LFS сообщает, какая доля пятна контакта шины скользит. При 95 % и выше шина "
        "считается работающей на пределе сцепления. На трёх графиках ниже проверьте, были "
        "ли при этом блокировка, пробуксовка или боковое скольжение."
    ),
    "Locked under braking": "Блокировка при торможении",
    (
        "Each filled lane marks a wheel braking hard enough to turn too slowly for the "
        "car’s speed. Compare the first affected wheel with the brake pedal trace. "
        "Simultaneous events count once in the lap total."
    ): (
        "Закрашенная полоса означает, что при торможении колесо вращается слишком медленно "
        "для скорости машины. Сопоставьте начало первой блокировки с графиком педали "
        "тормоза. Одновременные блокировки учитываются в итоге за круг один раз."
    ),
    (
        "A filled lane marks a wheel spinning too fast for the car’s speed. Check when it "
        "starts relative to throttle application and how long it lasts on corner exit."
    ): (
        "Закрашенная полоса означает, что колесо вращается слишком быстро для скорости "
        "машины. Сравните начало пробуксовки с моментом нажатия на газ и проверьте её "
        "длительность на выходе из поворота."
    ),
    "Sliding sideways": "Боковое скольжение",
    (
        "A filled lane marks excessive sideways slip. Compare the front and rear lanes at "
        "the same distance to see which axle starts sliding first."
    ): (
        "Закрашенная полоса отмечает чрезмерное боковое скольжение. Сравните полосы "
        "передних и задних колёс в одной точке трассы, чтобы определить, какая ось первой "
        "теряет сцепление."
    ),
    "Tyre temperature": "Температура шин",
    (
        "Air temperature inside the four tyres changes gradually. Compare the left and "
        "right tyres of each axle at the same point. The hottest tyre figure above averages"
        " the last two seconds."
    ): (
        "Температура воздуха в шинах меняется постепенно. Сравнивайте левую и правую шины "
        "каждой оси в одной точке трассы. Выше для самой горячей шины указано среднее за "
        "последние две секунды."
    ),
    "Load on each tyre": "Нагрузка на каждую шину",
    (
        "The four plots share a scale. Watch where load moves from the rear wheels to the "
        "front under braking, or between sides in a corner. Read it alongside the grip and "
        "slip traces."
    ): (
        "Шкала одинакова на всех четырёх графиках. Следите, где нагрузка переходит с задних"
        " колёс на передние при торможении или с одного борта на другой в повороте. "
        "Сопоставьте изменения с графиками сцепления и скольжения."
    ),
    "Balance in corners": "Баланс в поворотах",
    "Front sliding": "Снос передней оси",
    "Rear sliding": "Занос задней оси",
    "Peak lateral": "Макс. боковое",
    "In corners": "В поворотах",
    "Slip angle balance": "Баланс углов увода",
    (
        "Estimated front slip angle minus rear slip angle. Positive values mean more slip "
        "at the front. The lap summary uses the median where lateral acceleration reaches "
        "at least 0.5 g in either direction."
    ): (
        "Для каждой оси Studio усредняет модули тангенсов углов увода. При малых углах это "
        "приближение среднего модуля угла в радианах. Из значения для передней оси "
        "вычитается значение для задней. Положительная разница означает больший увод "
        "спереди. В сводке за круг указана медиана при боковом ускорении от 0,5 g в любую "
        "сторону."
    ),
    "Measured and theoretical rotation": "Измеренная и расчётная скорости рыскания",
    (
        "Compare the measured and theoretical rates of rotation in the same turn. When both"
        " have the same sign, the line farther from zero represents faster rotation. The "
        "theoretical trace is an estimate based on steering and speed."
    ): (
        "Сравните измеренную и расчётную скорости поворота машины вокруг вертикальной оси в"
        " одном повороте. При одинаковом знаке чем дальше линия от нуля, тем быстрее "
        "вращение. Расчёт ведётся по углу поворота колёс и скорости машины."
    ),
    (
        "Compare wheel angle and rotation at the same speed. More steering with little "
        "extra rotation can indicate understeer. Confirm it against front and rear slip."
    ): (
        "Сопоставьте угол поворота колёс и вращение машины при одинаковой скорости. Если вы"
        " сильнее поворачиваете руль, а машина почти не увеличивает скорость вращения, "
        "возможна недостаточная поворачиваемость. Проверьте увод обеих осей."
    ),
    "Sideslip of the car": "Угол скольжения машины",
    (
        "This angle measures how far the direction of travel differs from the direction the"
        " car points. Compare its peaks with steering corrections and rear slip."
    ): (
        "Угол между направлением движения и продольной осью машины. Сопоставьте пики с "
        "коррекциями рулём и уводом задней оси."
    ),
    (
        "Each dot is one sample. Horizontal distance from the centre shows cornering. "
        "Vertical distance shows acceleration or braking. The outline shows the "
        "combinations reached on these laps."
    ): (
        "Каждая точка — один замер. Отклонение от центра по горизонтали показывает боковое "
        "ускорение, по вертикали — разгон или торможение. Контур охватывает сочетания, "
        "достигнутые на этих кругах."
    ),
    "Peak braking": "Макс. замедление",
    "On the brakes": "На тормозе",
    "Brake applications": "Торможения",
    "Front locked": "Блок. спереди",
    "Rear locked": "Блок. сзади",
    "Front share of braking": "Доля передней оси",
    (
        "Compare the speed before braking and the minimum in the corner. Use the pedal "
        "trace to separate lifting off the throttle from applying the brakes."
    ): (
        "Сравните скорость перед торможением и минимальную скорость в повороте. По графику "
        "педалей отличите сброс газа от нажатия на тормоз."
    ),
    (
        "Follow the first rise, peak and release. Compare the release with turn-in and "
        "check whether any wheel locks during the same interval."
    ): (
        "Проследите за началом нажатия, пиком и отпусканием педали. Сопоставьте отпускание "
        "тормоза с началом поворота руля и проверьте, не блокировались ли в этот момент "
        "колёса."
    ),
    "Longitudinal acceleration": "Продольное ускорение",
    (
        "Negative values mean slowing down and positive values mean speeding up. The peak "
        "braking tile shows the magnitude as a positive number. Compare the trace with the "
        "pedal to distinguish braking from lifting off."
    ): (
        "Отрицательное значение означает замедление, положительное — разгон. Максимальное "
        "замедление в сводке показано по модулю. Сравните с графиком педалей, чтобы "
        "отличить торможение от сброса газа."
    ),
    "Front share of the braking force": "Доля тормозной силы спереди",
    (
        "The measured front braking force is shown as a share of the total. Compare the "
        "straight part of braking with turn-in. The summary uses samples above 30% brake "
        "input."
    ): (
        "Измеренная тормозная сила передних колёс в долях от общей. Сравните торможение на "
        "прямой и на входе в поворот. Для сводки берутся замеры при нажатии на тормоз более"
        " чем на 30 %."
    ),
    "Brake power": "Мощность торможения",
    (
        "Estimated braking power in kW, based on tyre force and speed when the brake pedal "
        "exceeds 5%. Compare peak power and duration at similar entry speeds. This does not"
        " measure brake temperature."
    ): (
        "Мощность торможения в кВт оценивается по суммарной продольной тормозной силе шин и"
        " скорости при нажатии на тормоз более чем на 5 %. Сравнивайте пиковую мощность и "
        "длительность торможения при сходной скорости на входе. Температуру тормозов этот "
        "показатель не измеряет."
    ),
    "Front travel used": "Ход спереди",
    "Rear travel used": "Ход сзади",
    "Roll per g": "Крен на 1 g",
    "Suspension travel": "Ход подвески",
    (
        "Compare each wheel’s compression through the same corner. Repeated flat peaks can "
        "indicate restricted travel. Check damper speed and tyre load before drawing "
        "conclusions."
    ): (
        "Сравните сжатие подвески на каждом колесе в одном повороте. Повторяющиеся плоские "
        "вершины могут указывать на ограничение хода. Сначала проверьте скорость штока "
        "амортизатора и нагрузку на шину."
    ),
    "Damper speed": "Скорость штока",
    (
        "Positive values indicate compression and negative values rebound. A short spike at"
        " one wheel may coincide with a kerb. Compare with the travel trace at that "
        "distance."
    ): (
        "Положительные значения соответствуют сжатию, отрицательные — отбою. Краткий пик на"
        " одном колесе может совпасть с наездом на поребрик. Сравните с ходом подвески в "
        "той же точке."
    ),
    "Roll and pitch of the body": "Крен и тангаж кузова",
    (
        "Roll describes side-to-side lean and pitch describes front-to-rear tilt. Compare "
        "roll with changes of direction and pitch with braking and acceleration."
    ): (
        "Крен — поперечный наклон кузова, тангаж — продольный. Сравните крен со сменами "
        "направления движения, а тангаж с торможениями и разгоном."
    ),
    "Camber to the road": "Развал относительно дороги",
    (
        "This is the angle of each wheel relative to the road as the car moves. Compare the"
        " outside wheels under similar load in left and right turns."
    ): (
        "Угол наклона каждого колеса относительно дорожного покрытия в движении. Сравните "
        "внешние колёса при сходной нагрузке в левых и правых поворотах."
    ),
    "Highest revs": "Макс. обороты",
    "At full throttle": "Полный газ",
    "On neither pedal": "Обе педали отпущены",
    "Gear changes": "Переключения",
    "Fuel used": "Расход топлива",
    (
        "Read speed from the exit of a corner to the next braking point. Compare with "
        "throttle, revs and gear to see where the speed difference starts."
    ): (
        "Проследите за скоростью от выхода из поворота до следующей точки торможения. "
        "Сопоставьте её с газом, оборотами и передачей, чтобы понять, где появляется "
        "разница в скорости."
    ),
    "Revs": "Обороты",
    (
        "Compare the revs before and after each shift. Check the gear trace to distinguish "
        "a shift from a lift or a change in wheelspin."
    ): (
        "Сравните обороты до и после каждого переключения. По графику передач отличите "
        "переключение от сброса газа или изменения пробуксовки."
    ),
    (
        "Each step is a gear change. Zero is neutral and −1 is reverse. Compare the shift "
        "positions with speed and revs on both laps."
    ): (
        "Каждая ступенька — переключение передачи. Ноль означает нейтраль, −1 — заднюю "
        "передачу. Сравните места переключений со скоростью и оборотами на обоих кругах."
    ),
    (
        "Compare the first application and the point where you reach full throttle. Check "
        "wheelspin alongside the throttle trace on corner exit."
    ): (
        "Сравните момент первого нажатия на газ и точку выхода на полный газ. На выходе из "
        "поворота сопоставьте пробуксовку с графиком газа."
    ),
    "telemetry export": "экспорт телеметрии",
    "Title: {title}": "Заголовок: {title}",
    "Content: {content}": "Содержимое: {content}",
    "Car: {car}": "Машина: {car}",
    "Track: {track}": "Трасса: {track}",
    "Laps:": "Круги:",
    "Columns:": "Столбцы:",
    "Notes:": "Примечания:",
    "lap": "круг",
    "name of the lap, as listed above": "название круга из списка выше",
    "reference lap": "эталонный круг",
    "lap time {time}": "время круга {time}",
    "starts from the grid": "старт с решётки",
    "not a complete lap": "неполный круг",
    "whole lap": "полный круг",
    "from {lo} to {hi} {unit}": "от {lo} до {hi} {unit}",
    "X axis: distance on the lap in metres, 0 at the finish line": "Ось X — дистанция на круге в метрах, ноль на линии финиша",
    "X axis: time in seconds from the first sample of the file": "Ось X — время в секундах от первого замера в файле",
    "position on the lap, metres from the finish line": "положение на круге в метрах от линии финиша",
    "seconds from the first sample of the file": "секунды от первого замера в файле",
    "where the step of {step} m starts on the lap, metres from the finish line": "начало отрезка длиной {step} м в метрах от линии финиша",
    "Lap clock [s]": "Время с начала круга [с]",
    "seconds since the finish line when the car enters the step": "секунды с пересечения линии финиша к моменту въезда на отрезок",
    (
        "time lost (+) or gained (-) to the reference lap up to this position; where it "
        "rises the lap is losing time, where it falls it is gaining"
    ): (
        "потеря (+) или выигрыш (−) относительно эталонного круга к этой точке. Рост "
        "означает потерю времени, снижение — выигрыш"
    ),
    "1 = yes, 0 = no": "1 = да, 0 = нет",
    "(capture column: {column})": "(столбец записи: {column})",
    "(capture column: {column}, stored in {unit})": "(столбец записи: {column}, единицы хранения: {unit})",
    "every sample of the stretch in view, one row per sample and lap": "все замеры на видимом участке, по строке на каждый замер каждого круга",
    "every sample of the laps as a point, one row per sample and lap": "все замеры на кругах в виде точек, по строке на каждый замер каждого круга",
    "the mean of each channel over the lap, one row per lap": "среднее каждого канала за круг, по строке на круг",
    "the value of each channel at {where}, one row per lap": "значение каждого канала в точке {where}, по строке на круг",
    (
        "one row for every {step} m of each lap: the mean of each channel over the step, "
        "the lap clock and the time lost or gained to the reference lap"
    ): (
        "по строке на каждые {step} м каждого круга. Среднее каждого канала на отрезке, "
        "время с начала круга и потеря или выигрыш относительно эталона"
    ),
    (
        "A yes/no column is 1 when it was on at any moment of the step; a gear is the one "
        "engaged at the end of the step."
    ): (
        "В столбце «да/нет» стоит 1, если состояние было активно в любой момент отрезка. "
        "Для передачи указано значение в конце отрезка."
    ),
    (
        "Values are in the units shown, not in those of the capture file; the capture "
        "column of each is named above."
    ): (
        "Показаны значения в единицах отображения, которые могут отличаться от единиц в "
        "файле записи. Исходные столбцы перечислены выше."
    ),
    "FL, FR, RL, RR: front left, front right, rear left and rear right wheel.": (
        "FL, FR, RL, RR — переднее левое, переднее правое, заднее левое и заднее правое колёса."
    ),
    "An empty cell is a sample without that value.": "Пустая ячейка означает, что в замере нет этого значения.",
    (
        "The reference lap is the first lap of the selection; deltas are measured against it."
    ): "Первый круг в списке сравнения — эталонный. Все отклонения рассчитываются относительно него.",
    (
        "A graph of one channel draws each lap in its colour; a graph shared by several "
        "channels gives each channel a colour and each lap a line style."
    ): (
        "На графике одного канала у каждого круга свой цвет. На общем графике нескольких "
        "каналов цвет обозначает канал, стиль линии — круг."
    ),
    "Dotted vertical lines: the splits of LFS.": "Вертикальный пунктир обозначает отсечки LFS.",
    "Strips: one lane per lap, in the colour of the lap, filled where it is on.": (
        "Полосы окрашены в цвета кругов, по одной на круг. Заливка отмечает время активности."
    ),
    "above zero the lap is behind the reference lap, below zero ahead": "выше нуля — отставание от эталона, ниже нуля — опережение",
    "{n} (copy)": "{n} (копия)",
    "Failed to save: {err}": "Не удалось сохранить: {err}",
    "Telemetry channels": "Каналы телеметрии",
    "Export": "Экспорт",
    "PNG image (*.png)": "Изображение PNG (*.png)",
    "Exported ‘{title}’ to {path}.": "«{title}» экспортировано в {path}.",
    "Could not write {path}.": "Не удалось записать {path}.",
    "CSV file (*.csv)": "Файл CSV (*.csv)",
    "New graph": "Новый график",
    "New bars": "Новая столбчатая диаграмма",
    "Loading {n} of {total} lap(s)…": "Загрузка круга {n} из {total}…",
    "Failed to load {name}: {error}": "Не удалось загрузить {name}: {error}",
    "{n} lap(s)": "Кругов: {n}",
    "{n} of {total} lap(s) loaded": "Загружено кругов: {n} из {total}",
    "Throttle + Brake": "Газ и тормоз",
    "Steering": "Руление",
    "Speed": "Скорость",
    "Clutch": "Сцепление",
    "Tyres": "Шины",
    "Suspension": "Подвеска",
    "Damper velocity (4 wheels)": "Скорость штока (4 колеса)",
    "Brakes": "Тормоза",
    "Brake pedal": "Педаль тормоза",
    "G-G diagram": "Диаграмма G-G",
    "Engine": "Двигатель",
    "RPM": "Об/мин",
    "Gear": "Передача",
    "Throttle": "Газ",
    "normalized 0–1": "нормировано 0–1",
    "(mixed)": "(смешанные)",
    "Δt vs ref [s]": "Δt к эталону [с]",
    "theoretical best (best sectors)": "теоретический лучший круг (лучшие секторы)",
    "Distance [m]": "Дистанция [м]",
    "Time [s]": "Время [с]",
    (
        "Lap colours apply to lanes with a single channel. Lanes shared by several channels"
        " use one colour per channel and the line style shown here for each lap."
    ): (
        "На графике одного канала цвет соответствует кругу. При нескольких каналах цвет "
        "обозначает канал, а круг обозначен показанным здесь стилем линии."
    ),
    " (ref)": " (эталон)",
    "<i>no data</i>": "<i>нет данных</i>",
    "Rebound": "Отбой",
    "Bump": "Сжатие",
    "Mean ({unit})": "Среднее ({unit})",
    "% of samples": "% замеров",
    "damper speed ({unit})": "скорость штока ({unit})",
    "high rebound": "быстрый отбой",
    "low": "медленно",
    "high bump": "быстрое сжатие",
    "Low-speed boundary: ": "Граница низких скоростей: ",
    "No lap loaded.": "Круг не загружен.",
    "Loading {name}…": "Загрузка {name}…",
    "{name} — missing damper data for: {wheels}": "{name} — нет данных амортизаторов: {wheels}",
    "B could not be loaded: {name} ({error})": "Не удалось загрузить B: {name} ({error})",
    "InSim splits": "Отсечки InSim",
    "{secs} sectors ({src})": "Секторов: {secs} ({src})",
    "Not counted for the best sectors (not flying laps): {laps}": "Не учитываются в лучших секторах (круги не с хода): {laps}",
    "Not shown (no complete set of sector times): {laps}": "Не показаны (нет полного набора времён секторов): {laps}",
    "Select two or more laps to see where each one loses time.": "Выберите хотя бы два круга, чтобы увидеть потери времени на каждом из них.",
    "No laps selected.": "Круги не выбраны.",
    "Sectors unavailable (no usable distance/time data).": "Секторы недоступны. Нет пригодных данных о дистанции и времени.",
    "sum of the best sectors": "сумма лучших секторов",
    "Time to find": "Резерв времени",
    "Best S{n}": "Лучший S{n}",
    "Lap time": "Время круга",
    "{name}: not a flying lap, its sectors do not count for the best": "{name}: круг не с хода, секторы не участвуют в выборе лучших",
    "Time lost to the best of each sector ({unit})": "Потеря относительно лучшего времени каждого сектора ({unit})",
    "outline: a lap that does not count for the best": "контур — круг, который не учитывается при выборе лучшего времени",
    "best": "лучший",
    "… and {n} more lap(s) that could not be loaded.": "… ещё не загружено кругов: {n}.",
    "Loading {n} lap(s)…": "Загрузка кругов: {n}…",
    "Laps": "Круги",
    "Mean lap": "Средний круг",
    "over {n} lap(s)": "по кругам: {n}",
    "Theoretical best": "Теоретический лучший круг",
    "Counts all loaded laps, including those left out of the averages.": "Все загруженные круги, в том числе исключённые из расчёта средних.",
    "Your fastest valid lap. The number after L identifies the lap.": "Ваш быстрейший зачётный круг. Число после L обозначает круг.",
    (
        "Average time of your valid flying laps. It excludes standing starts, incomplete "
        "laps and laps into and out of the pits."
    ): (
        "Среднее время зачётных кругов с хода. Не учитываются старты с места, неполные "
        "круги, круги заезда в боксы и выезда из них."
    ),
    (
        "The standard deviation measures how much your lap times vary around the average. A"
        " smaller value means a steadier pace."
    ): (
        "Стандартное отклонение показывает разброс времени кругов относительно среднего. "
        "Чем оно меньше, тем стабильнее темп."
    ),
    "Adds up your fastest valid sectors, even if you set them on different laps.": "Сумма лучших зачётных секторов, даже если они пройдены на разных кругах.",
    (
        "Estimates how your lap time changes each lap. Positive values mean you are getting"
        " slower and negative values mean you are getting faster."
    ): (
        "Оценка изменения времени круга с каждым кругом. Положительные значения означают "
        "замедление, отрицательные — ускорение."
    ),
    (
        "Average percentage of a full tank used per valid lap. Laps with a refuelling stop "
        "are excluded."
    ): (
        "Средний расход топлива за зачётный круг в процентах от ёмкости бака. Круги с "
        "дозаправкой исключены."
    ),
    (
        "Estimates how many more laps you could drive at your average consumption, using "
        "the last fuel reading from a valid lap."
    ): (
        "Оценка числа оставшихся кругов при среднем расходе по последнему замеру уровня "
        "топлива на зачётном круге."
    ),
    (
        "Highest speed recorded across all displayed laps. The number after L identifies the lap."
    ): "Максимальная скорость на всех показанных кругах. Число после L обозначает круг.",
    "Acceleration or braking, whichever is stronger, in g. The 99th percentile reduces the effect of isolated spikes.": "Разгон или замедление в единицах g, смотря что сильнее. Для уменьшения влияния случайных пиков берётся 99-й процентиль.",
    "Fastest valid time in sector {n}. The number after L identifies the lap.": "Лучшее зачётное время сектора {n}. Число после L обозначает круг.",
    "Each point shows the percentage of fuel left in the tank at the end of that lap.": "Каждая точка показывает остаток топлива в баке в процентах в конце круга.",
    (
        "Each bar shows the percentage of a full tank used on that lap. Laps with a "
        "refuelling stop have no bar."
    ): (
        "Каждый столбец показывает расход за круг в процентах от ёмкости бака. Для кругов с"
        " дозаправкой столбца нет."
    ),
    "Each line shows the last recorded air temperature inside one tyre on each lap.": (
        "Каждая линия показывает последнюю измеренную температуру воздуха в одной шине на "
        "каждом круге."
    ),
    (
        "Highest vertical force on each wheel per lap. A peak can coincide with a bump or a"
        " kerb strike."
    ): (
        "Максимальная вертикальная сила на каждом колесе за круг. Пик может совпасть с "
        "проездом неровности или наездом на поребрик."
    ),
    (
        "About 5% of each wheel’s readings exceed this level of grip use on a lap. The line"
        " at 1.0 marks the estimated limit."
    ): (
        "На каждом колесе около 5 % замеров за круг превышают этот уровень использования "
        "сцепления. Линия 1,0 обозначает расчётный предел."
    ),
    "The grip each tyre kept in hand on average over the lap: the share of its contact patch that did not slide, as LFS reports it. A tyre that was worked harder reads lower.": "Запас сцепления каждой шины в среднем за круг: доля пятна контакта, которая не скользила, по данным LFS. Чем сильнее нагружена шина, тем ниже значение.",
    (
        "Shows how fast each damper moves during a lap. The root mean square (RMS) gives "
        "more weight to fast movements."
    ): (
        "Скорость движения каждого амортизатора за круг. Среднеквадратичное значение (RMS) "
        "сильнее зависит от быстрых движений."
    ),
    (
        "Each bar compares a sector time with the fastest valid time for that sector. "
        "Outlines mark laps that cannot set a best time."
    ): (
        "Каждый столбец сравнивает время сектора с лучшим зачётным временем на нём. Контур "
        "обозначает круги, которые не учитываются при выборе лучшего времени."
    ),
    (
        "Bars show the share of moving samples in rebound (left) and compression (right) at"
        " each damper speed. Low speeds fall between the dashed lines and high speeds "
        "outside them."
    ): (
        "Столбцы показывают долю замеров в движении на каждой скорости штока при отбое "
        "(слева) и сжатии (справа). Низкие скорости находятся между пунктирными линиями, "
        "высокие — за ними."
    ),
    "Consistency": "Стабильность",
    "standard deviation": "стандартное отклонение",
    "Pace trend": "Динамика темпа",
    "Fuel per lap": "Расход за круг",
    "{total:.2f} % used in all": "всего израсходовано {total:.2f} %",
    "Fuel left": "Остаток топлива",
    "{laps:.1f} laps": "{laps:.1f} кр.",
    "{pct:.1f} % in the tank": "в баке {pct:.1f} %",
    "Top speed": "Макс. скорость",
    "Peak lateral g": "Макс. боковая перегрузка",
    "Peak longitudinal g": "Макс. продольная перегрузка",
    "Not in the averages (standing start): {laps}": "Исключены из средних значений (старт с места): {laps}",
    "Not in the averages (standing start, pit stop or incomplete lap): {laps}": "Исключены из средних значений (старт с места, пит-стоп или неполный круг): {laps}",
    "Pit stop in: {laps}": "Пит-стоп на кругах: {laps}",
    "Wheels:": "Колёса:",
    "Lap times": "Время кругов",
    "Fuel left at the end of the lap": "Остаток топлива в конце круга",
    "Fuel used per lap": "Расход топлива за круг",
    "Tyre temp end-of-lap": "Температура шин в конце круга",
    "Peak vertical load (suspension)": "Макс. вертикальная нагрузка (подвеска)",
    "Friction use p95 (circle saturation)": "Использование сцепления p95 (круг сцепления)",
    "Grip index (per wheel)": "Индекс сцепления по колёсам",
    "Damper work — RMS shaft speed": "Скорость штока амортизатора (RMS)",
    "Stint build failed: {error}": "Не удалось построить стинт: {error}",
    "PIT": "ПИТ",
    "remaining @ end": "остаток в конце",
    "● CAPTURE": "● ЗАПИСЬ",
    "■ STOP": "■ СТОП",
    (
        "Start a capture with the stored settings. While one runs, the same button stops it."
    ): "Начать запись с сохранёнными настройками. Повторное нажатие останавливает запись.",
    (
        "Link to LFS. Grey: LFS is not running. Amber: something is missing, and the text "
        "says what. Green: connected. Red: a capture is recording."
    ): (
        "Связь с LFS. Серый — LFS не запущена. Оранжевый — см. пояснение рядом. Зелёный — "
        "соединение установлено. Красный — идёт запись."
    ),
    "Settings…": "Настройки…",
    "Capture settings…": "Настройки записи…",
    "Capture settings": "Настройки записи",
    "Capture log": "Журнал записи",
    "Share with other programs": "Передача другим программам",
    (
        "LFS sends its telemetry to one port only. To use another program at the same time,"
        " the capture passes on what it receives while it runs: LFS must send to the two "
        "ports above, not to the other program's."
    ): (
        "LFS отправляет каждый поток телеметрии только на один порт. Во время записи Studio"
        " может пересылать полученные данные другой программе. В LFS укажите два порта "
        "выше, а не порты другой программы."
    ),
    "Crew Chief": "Crew Chief",
    "SimHub": "SimHub",
    "When a capture starts, open Crew Chief with LFS chosen and send it a copy of OutSim. If it is already open, it is left alone. While LFS runs on this PC, no port or cfg.txt change is needed.": "При запуске записи открывает Crew Chief с выбранной игрой LFS и отправляет ему копию OutSim. Если он уже открыт, ничего не меняется. Когда LFS работает на этом ПК, менять порты и cfg.txt не нужно.",
    "Studio will open Crew Chief with LFS chosen when you start a capture. Save these settings and the Crew Chief tab appears: there you choose what it tells you and whether it starts talking by itself.": "Studio откроет Crew Chief с выбранной игрой LFS, когда вы запустите запись. Сохраните эти настройки, и появится вкладка Crew Chief: там вы выберете, о чём он сообщает и начинает ли говорить сам.",
    "Start talking at once": "Говорить сразу после запуска",
    "Open minimized": "Открывать свёрнутым",
    "Cars alongside (spotter)": "Машины рядом (споттер)",
    "Gaps to other cars": "Разрывы с другими машинами",
    "Yellow flags": "Жёлтые флаги",
    "Blue flags": "Синие флаги",
    "Tyre temperatures": "Температура шин",
    "Metric units": "Метрические единицы",
    "Temperatures in Fahrenheit": "Температура по Фаренгейту",
    "Messages with swear words": "Сообщения с бранными словами",
    "Gap to the car ahead": "Разрыв с машиной впереди",
    "Gap to the car behind": "Разрыв с машиной позади",
    "Lap times in the race": "Время круга в гонке",
    "Lap times in practice and qualifying": "Время круга на тренировке и в квалификации",
    "Sector times in the race": "Время секторов в гонке",
    "When you overtake": "Когда вы обгоняете",
    "When you are overtaken": "Когда обгоняют вас",
    "Encouragement": "Слова поддержки",
    "The settings most used with LFS. Volume, voices, buttons and speech recognition are in the window of Crew Chief.": "Настройки, которые чаще всего нужны с LFS. Громкость, голоса, кнопки и распознавание речи — в окне Crew Chief.",
    "Open Crew Chief": "Открыть Crew Chief",
    "Otherwise it waits until you press the start button in its window.": "Иначе он ждёт, пока вы не нажмёте кнопку запуска в его окне.",
    "When it opens": "При открытии",
    "What it tells you": "О чём он сообщает",
    "Units and language": "Единицы и лексика",
    "Discard changes": "Отменить изменения",
    "How often it talks": "Как часто он говорит",
    "0 is never and 10 is as often as possible.": "0 — никогда, 10 — как можно чаще.",
    "Saving…": "Сохранение…",
    "Crew Chief is in the notification area, next to the Windows clock.": "Crew Chief находится в области уведомлений, рядом с часами Windows.",
    "Opening Crew Chief…": "Crew Chief открывается…",
    "Saved. Crew Chief is opening again.": "Сохранено. Crew Chief снова открывается.",
    "Saved. Crew Chief will use the new settings when it opens.": "Сохранено. Crew Chief применит новые настройки при следующем открытии.",
    "The settings were not saved. Close Crew Chief and try again.": "Настройки не сохранены. Закройте Crew Chief и попробуйте ещё раз.",
    "Crew Chief could not be opened.": "Не удалось открыть Crew Chief.",
    "Open Crew Chief once. It creates its settings the first time, and then they appear here.": "Откройте Crew Chief один раз. При первом запуске он создаёт свои настройки, и они появятся здесь.",
    "The settings of Crew Chief cannot be read.": "Не удаётся прочитать настройки Crew Chief.",
    "Crew Chief is closed. It opens when you start a capture.": "Crew Chief закрыт. Он откроется, когда вы запустите запись.",
    "Crew Chief is open. The capture sends it a copy of OutSim.": "Crew Chief открыт. Он получает копию OutSim из текущей записи.",
    "Crew Chief is open. It gets a copy of OutSim while a capture runs.": "Crew Chief открыт. Во время записи он получает копию OutSim.",
    "Show its window": "Показать его окно",
    "Save and restart Crew Chief": "Сохранить и перезапустить Crew Chief",
    "If it restarts in mid-race, Crew Chief loses count of the laps. You can leave it for after the race.": "При перезапуске посреди гонки Crew Chief сбивается в подсчёте кругов. Это можно отложить до конца гонки.",
    "Get Crew Chief": "Скачать Crew Chief",
    "Choose CrewChiefV4.exe": "Выбрать CrewChiefV4.exe",
    "Studio does not find Crew Chief on this PC. Download it or, if you already have it, choose its CrewChiefV4.exe.": "Studio не находит Crew Chief на этом ПК. Скачайте его или, если он уже есть, выберите его файл CrewChiefV4.exe.",
    "Choose the local CrewChiefV4.exe file.": "Выберите локальный файл CrewChiefV4.exe.",
    (
        "Send a copy of OutSim to port {outsim} and of OutGauge to port {outgauge}, where "
        "SimHub listens. Do not let SimHub configure LFS: it would make LFS send to SimHub "
        "alone."
    ): (
        "Пересылать копию OutSim на порт {outsim} и OutGauge на порт {outgauge}, которые "
        "использует SimHub. Не разрешайте SimHub настраивать LFS, иначе данные будут "
        "поступать только в SimHub."
    ),
    "e.g. 4445, 192.168.1.20:30000": "например, 4445, 192.168.1.20:30000",
    "e.g. 4444": "например, 4444",
    "Also send OutSim to:": "Также передавать OutSim на:",
    "Also send OutGauge to:": "Также передавать OutGauge на:",
    (
        "The capture now listens on OutSim port {outsim} and OutGauge port {outgauge}. Save "
        "these settings, then update cfg.txt in Configure LFS… automatically on Windows or "
        "manually."
    ): (
        "Теперь запись принимает OutSim на порту {outsim} и OutGauge на порту {outgauge}. "
        "Сохраните настройки и откройте «Настроить LFS…», чтобы обновить cfg.txt "
        "автоматически в Windows или вручную."
    ),
    (
        '"{text}" is not an address: write a port (30000) or a host and a port '
        "(192.168.1.20:30000), separated by commas."
    ): (
        "Недопустимый адрес «{text}». Укажите порт (30000) или хост и порт "
        "(192.168.1.20:30000). Несколько адресов разделяйте запятыми."
    ),
    "Choose different UDP ports for OutSim and OutGauge.": "Выберите разные порты UDP для OutSim и OutGauge.",
    (
        "{target} is a port of this capture: another program cannot listen on it too. Give "
        "the capture another port."
    ): (
        "Порт {target} используется для записи. Другая программа не сможет принимать на "
        "него данные. Назначьте записи другой порт."
    ),
    "File name, InSim address and the OutSim and OutGauge ports of the capture.": "Имя файла, адрес InSim и порты OutSim и OutGauge для записи.",
    "inside view": "вид из машины",
    "outside view · switch to cockpit for OutSim (press V in LFS)": "внешний вид · для OutSim переключитесь в кокпит (клавиша V в LFS)",
    "LFS is not running": "LFS не запущена",
    "LFS is running, but InSim is closed: type /insim {port} in LFS": "LFS запущена, но InSim выключен. Введите /insim {port} в LFS",
    "Cannot reach LFS InSim on {host}:{port}: type /insim {port} in LFS": "Нет связи с LFS InSim по адресу {host}:{port}. Введите /insim {port} в LFS",
    "{host}:{port} takes the connection but does not answer as LFS InSim": "Адрес {host}:{port} принимает подключение, но не отвечает по протоколу LFS InSim",
    "LFS {version} speaks InSim {insim}; this program needs InSim {needed}": "LFS {version} использует InSim {insim}, приложению нужен InSim {needed}",
    "Looking for LFS…": "Поиск LFS…",
    "{n} samples": "Замеров: {n}",
    "These settings apply to the next capture. You can start capture before leaving the pits. Recording begins above 3 m/s (10.8 km/h). Studio saves each lap in its own file, including partial laps at the start and end, in the folder of its circuit, its car and its stint. Overlay-only mode saves no CSV files.": (
        "Настройки применятся при следующей записи. Её можно запустить до выезда из боксов. Запись данных начинается при скорости выше 3 м/с (10,8 км/ч). Studio сохраняет каждый круг в отдельном файле, включая неполные круги в начале и конце, в папке его трассы, машины и стинта. В режиме «Только оверлей» CSV-файлы не создаются."
    ),
    (
        "TCP port for InSim. Save your changes, then open Configure LFS… to start LFS with "
        "InSim on Windows or copy the /insim command."
    ): (
        "TCP-порт InSim. Сохраните изменения и откройте «Настроить LFS…», чтобы запустить "
        "LFS с InSim в Windows или скопировать команду /insim."
    ),
    "Filename stem:": "Основа имени файла:",
    "InSim host:": "Хост InSim:",
    "InSim port:": "Порт InSim:",
    "OutSim port:": "Порт OutSim:",
    "OutGauge port:": "Порт OutGauge:",
    "Overlay only (no CSV recording)": "Только оверлей (без записи CSV)",
    (
        "When enabled, the connection to LFS still drives the Overlay tab in real time, but"
        " no telemetry is buffered in memory and no per-lap or aggregate CSV is written to "
        "the workspace. Uncheck to record stints as usual."
    ): (
        "При включении этой опции данные LFS по-прежнему поступают на вкладку «Оверлей» в "
        "реальном времени. Телеметрия не накапливается в памяти, CSV-файлы кругов и всей "
        "сессии не создаются. Снимите флажок для обычной записи стинтов."
    ),
    "Capture": "Запись",
    "LFS InSim status: idle": "LFS InSim: ожидание",
    "Idle.": "Ожидание.",
    "Start failed: {error}": "Ошибка запуска: {error}",
    "LFS InSim status: connected": "LFS InSim: подключено",
    "LFS InSim status: connection lost, reconnecting": "LFS InSim: связь потеряна, повторное подключение",
    "LFS InSim status: waiting for connection": "LFS InSim: ожидание подключения",
    " (+ out-lap)": " (+ круг выезда)",
    "Laps recorded: {n}{out_tag}": "Записано кругов: {n}{out_tag}",
    "Stopping…": "Остановка…",
    " — connection to LFS lost, reconnecting": " — связь с LFS потеряна, повторное подключение",
    " — waiting for LFS InSim": " — ожидание LFS InSim",
    " — waiting for car to move": " — ожидание начала движения",
    "● Overlay only, nothing is recorded{state}": "● Только оверлей, запись не ведётся{state}",
    "● Recording → {file}{state}": "● Запись → {file}{state}",
    "✖ Capture error: {error}": "✖ Ошибка записи: {error}",
    "✖ Capture failed (code={code}): {error}": "✖ Не удалось записать (код {code}): {error}",
    "✖ Capture failed (code={code}). See View → Capture log.": "✖ Не удалось записать (код {code}). См. «Вид → Журнал записи».",
    "■ Overlay stopped.": "■ Оверлей остановлен.",
    "■ Finished (code={code}) → {file}": "■ Завершено (код {code}) → {file}",
    "Dampers": "Амортизаторы",
    "Sectors": "Секторы",
    "Stint": "Стинт",
    "Overlay": "Оверлей",
    ("Choose a name to preview and adjust a layer. Tick its box to show it over the game."): (
        "Нажмите на название слоя для просмотра и настройки. Установите флажок, чтобы "
        "показать слой поверх игры."
    ),
    "Show {layer}": "Показать {layer}",
    "Preview with sample data": "Предпросмотр на примере",
    "Background opacity": "Непрозрачность фона",
    "Circuit image unavailable. Click to retry.": "Изображение трассы недоступно. Нажмите для повторной попытки.",
    "Original size": "Исходный размер",
    "Display and VR": "Экран и VR",
    "Lock-up": "Блокировка колеса",
    "Lateral slide": "Боковое скольжение",
    "Green": "Зелёный",
    "Yellow": "Жёлтый",
    "Orange": "Оранжевый",
    "Red": "Красный",
    "Unloaded tyre or no reading": "Колесо разгружено или нет данных",
    (
        "Drag a layer to move it. Drag its lower right corner to resize it. Changes are "
        "saved automatically."
    ): (
        "Перетаскивайте слой для перемещения. Чтобы изменить размер, потяните за правый "
        "нижний угол. Изменения сохраняются автоматически."
    ),
    "Race": "Гонка",
    "Radar": "Радар",
    "Track traffic": "Трафик на трассе",
    "Race circle": "Кольцо гонки",
    "Grip trend": "Динамика зацепа",
    "Air by sector °C": "Воздух по секторам, °C",
    "The grip each tyre kept in hand over your last ten whole laps: the higher, the more. The thick line is the mean of the four tyres and the thin ones are each tyre in its colour. The trend is how much grip you gain or lose with each lap.": "Запас сцепления каждой шины за последние десять полных кругов: чем выше, тем больше запас. Толстая линия — среднее по четырём шинам, тонкие — каждая шина своим цветом. Динамика — сколько сцепления вы набираете или теряете с каждым кругом.",
    "The lap as a circle, with every car where it is on the track, in the colours they have on the map. The finish line is at the top and the cars go round clockwise. A car in the pit lane is inside the circle. Use it to judge where you would rejoin after a pit stop.": "Круг в виде кольца: каждая машина там, где она находится на трассе, тех же цветов, что и на карте. Линия финиша вверху, машины движутся по часовой стрелке. Машина на пит-лейн показана внутри кольца. По нему можно оценить, где вы вернётесь на трассу после пит-стопа.",
    "Change the map zoom": "Изменить масштаб карты",
    (
        "Arrows point where each car is facing. A P marks cars in the pit lane. "
        "To zoom, click the magnifier on the layer over the game. "
        "The closer map follows your car."
    ): (
        "Стрелки показывают направление каждой машины. Буква P отмечает машины на пит-лейне."
        " Чтобы приблизить карту, нажмите на лупу на слое поверх игры. Приближенная карта следует за вашей машиной."
    ),
    "The road turns under your car, with the theoretical line on it. When the line is not under the car, a lamp lights up on the side where it is. The figures are the share of this lap and of the last one that you drove on it. To zoom, click the magnifier on the layer over the game.": "Трасса поворачивается под вашей машиной, на ней нарисована теоретическая траектория. Когда траектория проходит не под машиной, загорается лампа с той стороны, где она находится. Цифры — доля этого и прошлого круга, которую вы проехали по ней. Чтобы приблизить, нажмите на лупу на слое поверх игры.",
    "Your car": "Ваша машина",
    "Has lapped you": "Обогнал вас на круг",
    "You have lapped": "Вы обогнали на круг",
    "Up to three cars ahead and three behind, on a strip of road and in the colors they have on the map. The closest are next to yours. Distances follow the track, including lapped cars.": "До трёх машин впереди и трёх сзади на отрезке трассы, тех же цветов, что и на карте. Ближайшие расположены рядом с вашей. Расстояния считаются вдоль трассы с учётом круговых.",
    "Waiting for InSim": "Ожидание InSim",
    "Track reference unavailable": "Нет данных трассы",
    "Track position unavailable": "Положение на трассе недоступно",
    "Partial data": "Неполные данные",
    "No other cars on track": "Других машин на трассе нет",
    "Speed delta lights": "Индикатор разницы скоростей",
    "Speed delta dial": "Стрелка разницы скоростей",
    "Shift lights": "Индикатор переключения",
    "Rev counter": "Тахометр",
    "Speedometer": "Спидометр",
    "Fuel %": "Топливо %",
    "Laps of fuel": "Запас топлива в кругах",
    "Grip": "Зацеп",
    "Flags": "Флаги",
    "Time gained or lost against your best lap, at this point of the track. From the middle, green lamps light up to the left as you gain and red ones to the right as you lose.": "Выигрыш или потеря времени в этой точке относительно вашего лучшего круга. От середины влево загораются зелёные лампы, если вы выигрываете, и вправо — красные, если теряете.",
    "Time gained or lost against your best lap, at this point of the track. The needle is upright while you are level.": "Выигрыш или потеря времени в этой точке относительно вашего лучшего круга. Стрелка стоит вертикально, когда разницы нет.",
    "Your speed now against your best lap at this point. From the middle, green lamps light up to the right if you are faster and red ones to the left if you are slower.": "Текущая скорость в сравнении с той же точкой вашего лучшего круга. От середины вправо загораются зелёные лампы, если вы едете быстрее, и влево — красные, если медленнее.",
    "Your speed now against your best lap at this point. The needle is upright while you are level.": "Текущая скорость в сравнении с той же точкой вашего лучшего круга. Стрелка стоит вертикально, когда разницы нет.",
    "Position, lap, lap times, gaps and the standings": "Позиция, круг, время кругов, разрывы и таблица результатов",
    "Seconds and metres to the car ahead of you in the standings": "Секунды и метры до машины на позицию выше",
    "Seconds and metres to the car behind you in the standings": "Секунды и метры до машины на позицию ниже",
    "Your last ten whole laps as a line: the higher, the faster. In a race it also shows the car ahead of you in the standings and the one behind. The trend is how much slower or faster you get with each lap.": "Последние десять полных кругов в виде линии: чем выше, тем быстрее круг. В гонке видны и круги машин, идущих в классификации перед вами и за вами. Динамика — сколько вы теряете или выигрываете с каждым кругом.",
    "The gear, as one big digit": "Передача одной крупной цифрой",
    "Lamps light up one by one as the revs rise, as on the wheel of a single-seater. The two orange ones at the end flash close to your rev limit: time to change up.": "Лампы загораются одна за другой с ростом оборотов, как на руле формульной машины. Две оранжевые в конце мигают вблизи предельных оборотов: пора переключаться вверх.",
    "Engine speed on a round dial with a needle, as in the car, and as a figure. Red starts where the orange shift lights begin to flash.": "Обороты двигателя на круглой шкале со стрелкой, как в машине, и цифрами. Красная зона начинается там, где начинают мигать оранжевые лампы индикатора переключения.",
    "Pedals and steering": "Педали и руль",
    "Clutch, brake and throttle fill up as you press them. The steering wheel shows the angle of the front wheels, and its drawing turns four times as far so that you see small corrections.": "Сцепление, тормоз и газ заполняются по мере нажатия. Руль показывает угол передних колёс, а его рисунок поворачивается вчетверо сильнее, чтобы были видны небольшие поправки.",
    "Speed in km/h": "Скорость в км/ч",
    "Speed in km/h on a round dial with a needle, as in the car, and as a figure": "Скорость в км/ч на круглой шкале со стрелкой, как в машине, и цифрами",
    "Fuel left in the tank": "Остаток топлива в баке",
    "Beside the pump, the laps the fuel lasts. In a race, beside the chequered flag, the laps of fuel left over at the finish.": "Рядом с колонкой — на сколько кругов хватит топлива. В гонке рядом с клетчатым флагом — сколько кругов топлива останется на финише.",
    "Each tyre empties as it loses grip. It lights up with a sign when it locks, spins or slides.": "Каждая шина пустеет по мере потери сцепления. При блокировке, пробуксовке или скольжении она загорается со своим значком.",
    "Braking, acceleration and cornering, as a dot on a dial": "Торможение, разгон и прохождение поворотов в виде точки на шкале",
    "Two lamps, blue on the left and yellow on the right. Each one lights up while its flag is out.": "Две контрольные лампы: синяя слева, жёлтая справа. Каждая горит, пока действует её флаг.",
    "An orange lamp is lit while the limiter is on, and flashes while you are too fast. The pit speed limit is always shown. In the pit lane or with the limiter on, so are your speed and the difference.": "Оранжевая лампа горит при включённом ограничителе и мигает, пока вы едете слишком быстро. Ограничение скорости на пит-лейне показано всегда, а на пит-лейне или при включённом ограничителе — ещё ваша скорость и разница.",
    "360° view, with the cars in the colors they have on the map. When one enters the red ring, the lamp on its side lights up.": "Обзор 360°: машины тех же цветов, что и на карте. Когда машина входит в красное кольцо, загорается лампа с её стороны.",
    "Select all": "Выбрать все",
    "Restore selection": "Вернуть выбор",
    "Restore the layers you had selected before selecting or deselecting all.": "Восстанавливает набор слоёв до установки или снятия всех флажков.",
    "Deselect all": "Снять все флажки",
    "Hide every overlay module.": "Скрыть все модули оверлея.",
    (
        "How solid the background of this module is. Its numbers stay solid. Remembered "
        "between sessions."
    ): (
        "Непрозрачность фона этого модуля. Цифры остаются непрозрачными. Настройка "
        "сохраняется между сессиями."
    ),
    "Give this module its original size back.": "Вернуть модулю исходный размер.",
    "Scale:": "Масштаб:",
    "Red:": "Красный:",
    "Yellow:": "Жёлтый:",
    "White:": "Белый:",
    "Full scale (±):": "Предел шкалы (±):",
    "Delta lights": "Индикатор дельты",
    "Delta dial": "Стрелка дельты",
    "Delta": "Дельта",
    "Lower the rev limit in Studio": "Уменьшите предельные обороты в Studio",
    "Rev limit:": "Предельные обороты:",
    "Full scale:": "Предел шкалы:",
    "G-meter": "Индикатор перегрузок",
    (
        "Pit-lane speed limit used by the pit-limiter overlay to compute the speed vs limit"
        " delta. LFS default: 80 km/h."
    ): (
        "Лимит скорости на пит-лейне, относительно которого оверлей ограничителя "
        "рассчитывает разницу скоростей. По умолчанию в LFS — 80 км/ч."
    ),
    "Speed limit:": "Лимит скорости:",
    "Pit limiter": "Ограничитель в боксах",
    "Compact layout": "Компактный режим",
    (
        "Leave the standings out of the session window. A double click on the window "
        "changes the layout too."
    ): ("Скрыть таблицу результатов в окне сессии. Режим также меняется двойным щелчком по окну."),
    "Session info": "Сведения о сессии",
    "Borderless window mode": "Оконный режим без рамки",
    "Use regular top-most windows for overlay modules. Helps visibility when LFS runs in windowed or borderless (Full screen window) mode.\n\nNOTE: Windows cannot draw any overlay over a true DirectX exclusive-fullscreen game. If overlays are invisible in LFS fullscreen, set 'Full screen window 1' in LFS\\cfg.txt or use windowed mode.": "Использовать обычные окна поверх остальных для модулей оверлея. Улучшает видимость в оконном режиме LFS и в полноэкранном окне без рамки (Full screen window).\n\nВНИМАНИЕ. Windows не может показывать оверлеи поверх игры в эксклюзивном полноэкранном режиме DirectX. Если в полноэкранном режиме LFS оверлеи не видны, установите «Full screen window 1» в LFS\\cfg.txt или перейдите в оконный режим.",
    "Lock overlays (clicks go through to the game)": "Заблокировать оверлеи (нажатия передаются в игру)",
    (
        "Locked, the overlay modules ignore the mouse: a click or a drag over a module "
        "reaches the game underneath, and nothing can be moved or resized by accident. "
        "Untick to arrange the modules."
    ): (
        "Заблокированные модули оверлея пропускают нажатия и перемещения мыши в игру, "
        "поэтому их нельзя случайно сдвинуть или растянуть. Для изменения расположения "
        "снимите флажок."
    ),
    (
        "Tip: for overlays over LFS fullscreen, set 'Full screen window 1' in LFS\\cfg.txt "
        "(exclusive fullscreen blocks all overlays system-wide)."
    ): (
        "Для оверлеев поверх полноэкранного окна LFS задайте «Full screen window 1» в "
        "LFS\\cfg.txt. Эксклюзивный полноэкранный режим блокирует все оверлеи в системе."
    ),
    "Display compatibility": "Совместимость экрана",
    "Mirror in SteamVR": "Дублировать в SteamVR",
    (
        "Mirror visible layers in SteamVR. Position and size are saved separately for VR. "
        "Desktop opacity does not affect the headset."
    ): (
        "Дублировать видимые слои в SteamVR. Положение и размер для VR сохраняются "
        "отдельно. Непрозрачность на мониторе не влияет на изображение в шлеме."
    ),
    "VR": "VR",
    "VR layer": "Слой VR",
    "Position in VR…": "Расположить в VR…",
    "Reset layer": "Сбросить слой",
    "Horizontal": "По горизонтали",
    "Vertical": "По вертикали",
    "Width": "Ширина",
    (
        "Drag the marker to position the layer. Distance runs from the eyes to the panel "
        "centre. Only visible layers appear in the headset."
    ): (
        "Перетаскивайте метку, чтобы расположить слой. Расстояние измеряется от глаз до "
        "центра панели. В шлеме появляются только видимые слои."
    ),
    "Anchor here (3 s)": "Закрепить здесь (3 с)",
    "Cancel · {n} s": "Отменить · {n} с",
    "Enable mirroring to set the seat position.": "Включите дублирование, чтобы задать положение за рулём.",
    "Look straight ahead to fix all layers to your driving position.": (
        "Смотрите прямо перед собой, чтобы закрепить все слои относительно посадки за рулём."
    ),
    "Sit in your driving position and look straight ahead.": "Примите обычное положение за рулём и смотрите прямо перед собой.",
    "Seat fixed until mirroring is turned off.": "Посадка зафиксирована до отключения дублирования.",
    "Headset tracking unavailable. Previous position kept.": "Отслеживание шлема недоступно. Сохранено прежнее положение.",
    "unavailable": "недоступно",
    "VR mirror unavailable: ": "Дублирование в VR недоступно: ",
    ("SteamVR closed: the VR mirror was turned off. Tick the box again when SteamVR is running."): (
        "SteamVR закрыт, дублирование в VR отключено. После запуска SteamVR снова "
        "установите флажок."
    ),
    "VR mirroring stopped after repeated errors. {error}": "Дублирование в VR остановлено из-за повторных ошибок. {error}",
    "Retrying VR mirroring. {error}": "Повторная попытка дублирования в VR. {error}",
    "Cannot place layer {layer}.": "Не удалось разместить слой {layer}.",
    "Cannot draw layer {layer}. {error}": "Не удалось отрисовать слой {layer}. {error}",
    "Cannot send layer {layer} to SteamVR.": "Не удалось передать слой {layer} в SteamVR.",
    "VR mirror active (SteamVR overlay).": "Дублирование в VR включено (оверлей SteamVR).",
    "HMD: ": "Шлем: ",
    "HMD connected.": "Шлем подключён.",
    "HMD not connected.": "Шлем не подключён.",
    "LFS scene detected — overlays will composite over your VR view.": "Обнаружена сцена LFS. Оверлеи появятся поверх изображения в VR.",
    "Scene app: ": "Приложение сцены: ",
    "No VR scene focused — start LFS in VR mode to see overlays in your headset.": "Нет активной сцены VR. Чтобы увидеть оверлеи в шлеме, запустите LFS в режиме VR.",
    "Capture running: the layers show live data.": "Идёт запись: слои показывают текущие данные.",
    "Capture stopped: the layers show NO DATA until the next capture.": "Запись остановлена: слои показывают НЕТ ДАННЫХ до следующей записи.",
    "Set up layers at any time. Press Capture above for live data.": "Слои можно настроить в любой момент. Для получения данных нажмите «Запись» вверху.",
    "NO DATA": "НЕТ ДАННЫХ",
    "SPEED": "СКОРОСТЬ",
    "AHEAD": "ВПЕРЕДИ",
    "BEHIND": "СЗАДИ",
    "PIT LIMITER": "ЛИМИТЕР",
    "PIT LIMITER OFF": "ЛИМИТЕР ВЫКЛ.",
    "LIMIT {speed}": "ЛИМИТ {speed}",
    "RACE": "ГОНКА",
    "QUALIFYING": "КВАЛИФИКАЦИЯ",
    "PRACTICE": "ТРЕНИРОВКА",
    "DELTA": "ДЕЛЬТА",
    "LAP": "КРУГ",
    "CUR": "ТЕК.",
    "LAST": "ПОСЛ.",
    "BEST": "ЛУЧШ.",
    "LEADER": "ЛИДЕР",
    "DRIVER": "ПИЛОТ",
    "GAP": "ОТСТ.",
    "INT": "ИНТ.",
    "-- no classification yet --": "-- пока нет результатов --",
    "GRIP": "ЗАЦЕП",
    "no wheel telemetry": "нет телеметрии колёс",
    "Colour by": "Раскраска",
    (
        "What the line of the map is painted by. One lap is painted; the other selected "
        "laps are the thin lines under it."
    ): (
        "Показатель для раскраски траектории на карте. Цветом выделяется один круг. "
        "Остальные выбранные круги отображаются тонкими линиями под ним."
    ),
    "The lap that is painted. The other selected laps are the thin lines under it.": (
        "Круг, выделенный цветом. Остальные выбранные круги отображаются тонкими линиями под ним."
    ),
    "Time gained / lost": "Выигрыш / потеря времени",
    "Throttle / brake": "Газ / тормоз",
    "Tyre state": "Состояние шин",
    "select two laps": "выберите два круга",
    (
        "Select two laps: the first is the reference, and the map shows where the other "
        "gains or loses time against it."
    ): (
        "Выберите два круга. Первый станет эталоном, а карта покажет, где второй выигрывает"
        " или теряет время."
    ),
    "no lap position": "нет положения на круге",
    "One of the two laps has no lap position: they cannot be compared along the track.": (
        "Для одного из кругов нет данных о положении на круге. Сравнение по точкам трассы "
        "невозможно."
    ),
    "not in this capture": "нет в этой записи",
    "This capture does not hold that data.": "В этой записи нет таких данных.",
    "The reference lap: the others are compared with it.": "Эталонный круг, с которым сравниваются остальные.",
    "{lap} (reference)": "{lap} (эталон)",
    "Time gained (−) / lost (+)": "Выигрыш (−) / потеря (+)",
    "Brake (−) / throttle (+)": "Тормоз (−) / газ (+)",
    "Tyres: the worst wheel": "Шины: худшее колесо",
    "grip in hand": "есть запас сцепления",
    "near the limit": "близко к пределу",
    "past the limit": "за пределом",
    "far past the limit": "далеко за пределом",
    "Layers": "Слои",
    "Enlarge": "Увеличить",
    "Back": "Назад",
    "Full screen": "На весь экран",
    "Exit full screen": "Выйти из полноэкранного режима",
    "Full screen for the entire Observer": "Развернуть наблюдатель на весь экран",
    "Show all timing columns": "Показать все столбцы хронометража",
    "Fit timing columns to the panel": "Уместить столбцы хронометража на панели",
    "The browser could not switch full screen mode.": "Браузер не смог переключить полноэкранный режим.",
    "LFS audio": "Звук LFS",
    "No audio": "Без звука",
    "Audio interrupted": "Звук прерван",
    "Waiting for audio to resume. Your mute setting will be kept.": "Ожидание восстановления звука. Ваша настройка звука сохранится.",
    (
        "No audio track. On the LFS PC, restart sharing with LFS audio enabled. If you use the browser’s window picker, also allow the window’s audio."
    ): (
        "Нет звуковой дорожки. На игровом ПК заново запустите трансляцию со звуком LFS. Если выбираете окно в браузере, разрешите также передачу звука этого окна."
    ),
    "Video sharing ended. Use a new code to reconnect.": "Передача видео завершена. Для повторного подключения нужен новый код.",
    "Unmute": "Включить звук",
    "Mute": "Выключить звук",
    (
        "Share only application audio. If you hear an echo, mute the video. The driver will"
        " still hear LFS."
    ): (
        "Передавайте только звук приложения. При появлении эха выключите звук видео. Пилот "
        "по-прежнему будет слышать LFS."
    ),
    "No application audio available. The video will play without sound.": "Звук приложения недоступен. Видео будет воспроизводиться без звука.",
    "Mute video": "Выключить звук видео",
    "Unmute video": "Включить звук видео",
    "What is drawn on the map besides the laps.": "Элементы карты помимо траекторий кругов.",
    "Aerial picture": "Снимок сверху",
    "Track edges": "Края трассы",
    "Corner numbers": "Номера поворотов",
    "Finish line and sectors": "Финиш и секторы",
    "Opacity of the aerial picture": "Непрозрачность снимка сверху",
    "Finish": "Финиш",
    "The capture does not say which track it is.": "В записи не указана трасса.",
    "Cannot draw track edges with an invalid track code.": "Не удалось показать края трассы из-за неверного кода трассы.",
    "Track edges not drawn: there is no {file} in {folder}.": "Края трассы не показаны. Файла {file} нет в папке {folder}.",
    "Track edges not drawn: {error}": "Края трассы не показаны: {error}",
    "Corner numbers not drawn: {reason}.": "Номера поворотов не показаны: {reason}.",
    "no corner was found on this track": "на трассе не найдены повороты",
    "Finish line and sectors not drawn: {reason}.": "Финиш и секторы не показаны: {reason}.",
    "the laps do not reach the finish line": "записи кругов не доходят до линии финиша",
    "this lap has no lap position to place them with": "нет данных о положении на круге для размещения отметок",
    "Opacity": "Непрозрачность",
    "Calibrate map…": "Калибровать карту…",
    (
        "Nudge / scale the track image so it lines up with the racing line. Saved per "
        "environment under your user profile."
    ): (
        "Подгоните положение и масштаб изображения трассы под траекторию. Настройки "
        "сохраняются в профиле пользователя отдельно для каждой локации."
    ),
    "Back to start (keep paused)": "К началу (оставить на паузе)",
    "Slow motion (decrease playback speed)": "Замедлить воспроизведение",
    "Play / Pause animation along the lap": "Воспроизвести проезд по кругу или приостановить",
    "Stop and hide cursor": "Остановить и скрыть курсор",
    "Speed up playback": "Ускорить воспроизведение",
    "Jump to end of lap": "К концу круга",
    "Loop": "Повторять",
    "Restart from t=0 when the end of the lap is reached.": "В конце круга начать заново с t=0.",
    "Scrub through the lap. Drag to seek; the cursor and chart crosshairs follow.": (
        "Перетащите ползунок в нужную точку круга. Курсор и перекрестия графиков "
        "переместятся вслед за ним."
    ),
    "Pause animation": "Приостановить анимацию",
    "Play animation along the lap": "Воспроизвести проезд по кругу",
    "Track picture not shown: {file} could not be read.": "Изображение трассы не показано. Не удалось прочитать {file}.",
    "Calibrate map": "Калибровка карты",
    (
        "Load a lap first so the map dock knows which environment (BL, AS, KY, …) you want "
        "to calibrate."
    ): "Сначала загрузите круг, чтобы определить локацию для калибровки (BL, AS, KY, …).",
    "No track image is bundled for environment '{env}'.": "В комплекте нет изображения трассы для локации «{env}».",
    "Calibrate map · {env}": "Калибровка карты · {env}",
    "Flip image vertically": "Отразить изображение по вертикали",
    "dx (m, +east)": "dx (м, +восток)",
    "dy (m, +north)": "dy (м, +север)",
    "scale ×": "масштаб ×",
    (
        "Track images are auto-aligned at 1 m/px centred on the world origin. These "
        "spinners apply optional residual nudges if a particular environment looks off. "
        "Save writes them to your user profile."
    ): (
        "Изображения трасс автоматически центрируются в начале мировых координат с "
        "масштабом 1 м/пиксель. При необходимости подправьте положение конкретной локации "
        "этими регуляторами. Кнопка «Сохранить» запишет поправки в ваш профиль."
    ),
    "Could not save calibration: {error}": "Не удалось сохранить калибровку: {error}",
    "Saved calibration for {env} to:\n{path}": "Калибровка для {env} сохранена в файле:\n{path}",
    "lap position [m]": "положение на круге [м]",
    "banking [deg]": "поперечный уклон [°]",
    "{name} cannot be drawn: {error}": "Не удалось отобразить {name}: {error}",
    "{name} has no lap position, so it has no place on this axis.": "В записи {name} нет положения на круге, поэтому её нельзя отобразить на этой оси.",
    "{name} has no height data.": "В записи {name} нет данных высоты.",
    "Reading the terrain of {name}…": "Чтение рельефа {name}…",
    "Terrain, surface and banking from {file}.": "Рельеф, покрытие и уклон из {file}.",
    "Terrain off: {file} could not be read ({error}).": "Рельеф отключён. Не удалось прочитать {file} ({error}).",
    "Terrain off: {file} has nothing along {track}.": "Рельеф отключён. В {file} нет данных вдоль {track}.",
    (
        "Terrain off: no SMX mesh of {name} in {folder} (a separate download from lfs.net, "
        "see the manual)."
    ): (
        "Рельеф отключён. В {folder} нет сетки SMX для {name}. Она загружается отдельно с "
        "lfs.net, см. руководство."
    ),
    "blind crest (less than {metres} m of road in sight)": "слепой перегиб (видно менее {metres} м дороги)",
    "ground within 25 m of the track": "рельеф в пределах 25 м от трассы",
    "asphalt": "асфальт",
    "kerb": "поребрик",
    "run-off": "зона вылета",
    "grass": "трава",
    "banking (right-hand axis)": "поперечный уклон (правая ось)",
    "Fuel": "Топливо",
    "No live data. Waiting for the capture…": "Нет текущих данных. Ожидание записи…",
    "race": "гонка",
    "qualifying": "квалификация",
    "Position": "Позиция",
    "Current lap": "Текущий круг",
    "Last lap": "Последний круг",
    "Best lap": "Лучший круг",
    "Predicted": "Прогноз",
    "Δ vs best": "Δ к лучшему",
    "SPB": "SPB",
    "Avg (stint)": "Ср. (стинт)",
    "stint": "стинт",
    "clean": "чистые",
    "total": "всего",
    "Gap ahead": "Разрыв впереди",
    "Gap behind": "Разрыв сзади",
    "Pace": "Темп кругов",
    "Trend": "Динамика",
    "No whole laps yet": "Полных кругов пока нет",
    "Each lap appears here as it ends.": "Каждый круг появляется здесь сразу после завершения.",
    "{laps} left": "осталось {laps}",
    "Stint {n}": "Стинт {n}",
    "Start": "Старт",
    "Follow the newest lap": "Следить за последним кругом",
    "Reference lap": "Эталонный круг",
    "Lap to compare": "Сравниваемый круг",
    "Another whole lap is needed to compare two.": (
        "Чтобы сравнить два круга, нужен ещё один полный круг."
    ),
    "Let this engineer see my laps": "Разрешить инженеру видеть мои круги",
    "The laps of this session as you drive them, to compare two of them. The page cannot save them.": (
        "Круги этой сессии по мере их завершения, чтобы сравнить два из них. Страница не может их сохранить."
    ),
    "Fuel laps left": "Остаток в кругах",
    "Timing": "Хронометраж",
    "Gaps to rivals": "Разрывы с соперниками",
    "Fuel / Drive": "Топливо / управление",
    "Race classification": "Результаты гонки",
    "Avg ({mode})": "Ср. ({mode})",
    "No classification data yet.": "Результатов пока нет.",
    "Qualifying leaderboard": "Результаты квалификации",
    "Session leaderboard": "Результаты сессии",
    "Pos": "Поз.",
    "Driver": "Пилот",
    "Last": "Посл.",
    "Best": "Лучший",
    "practice": "тренировка",
    "weather {value}": "погода {value}",
    "capture {state} · {n} samples": "запись {state} · замеров: {n}",
    "ARMED": "ГОТОВО",
    "off": "выкл.",
    "Choose LFS folder…": "Выбрать папку LFS…",
    "Choose the folder containing LFS.exe and cfg.txt.": (
        "Выберите папку, содержащую LFS.exe и cfg.txt."
    ),
    "Automatic": "Автоматически",
    "Manual": "Вручную",
    (
        "Close LFS and choose its folder to check cfg.txt. Studio only changes OutSim and "
        "OutGauge after you confirm."
    ): (
        "Закройте LFS и выберите папку игры для проверки cfg.txt. После подтверждения Studio"
        " изменит только параметры OutSim и OutGauge."
    ),
    "Checking cfg.txt…": "Проверка cfg.txt…",
    "Apply changes": "Применить",
    "Undo": "Отменить изменения",
    "Changes to review: {keys}": "Проверьте изменения: {keys}",
    (
        "Apply these settings to cfg.txt? Studio will back up the affected entries outside "
        "the game folder."
    ): (
        "Применить настройки к cfg.txt? Studio сохранит резервную копию затронутых записей "
        "вне папки игры."
    ),
    "Undo the last change to OutSim and OutGauge for this installation?": (
        "Отменить последнее изменение OutSim и OutGauge для этой копии LFS?"
    ),
    "Saving settings…": "Сохранение настроек…",
    "Settings saved. You can undo this change with LFS closed.": (
        "Настройки сохранены. Чтобы отменить изменение, сначала закройте LFS."
    ),
    "Settings restored.": "Настройки восстановлены.",
    "OutSim and OutGauge already match Studio.": (
        "Параметры OutSim и OutGauge уже совпадают с настройками Studio."
    ),
    "Check the selected installation. Open LFS once, then close it to create cfg.txt.": (
        "Проверьте выбранную копию "
        "игры. Один раз запустите LFS"
        " и закройте игру, чтобы "
        "создать cfg.txt."
    ),
    "The settings changed or contain conflicting entries. Check cfg.txt and try again.": (
        "Настройки изменились или "
        "содержат противоречивые "
        "записи. Проверьте cfg.txt и "
        "повторите попытку."
    ),
    ("Studio could not access the configuration safely. Close LFS and check file permissions."): (
        "Studio не удалось безопасно получить доступ к настройкам. Закройте LFS и проверьте "
        "права доступа к файлу."
    ),
    "Display mode": "Режим экрана",
    "LFS default": "Как в LFS",
    "Windowed": "В окне",
    "Keep the screen mode saved in LFS.": "Использовать режим экрана, сохранённый в LFS.",
    "Keep Studio and other windows accessible while driving.": (
        "Во время езды остаётся доступ к Studio и другим окнам."
    ),
    "Use the whole screen. Desktop overlays may be hidden in exclusive full screen.": (
        "Использовать весь экран. В "
        "эксклюзивном полноэкранном "
        "режиме оверлеи рабочего "
        "стола могут быть скрыты."
    ),
    "InSim starts automatically. This button does not start capture or sharing.": (
        "InSim запускается автоматически. Эта кнопка не включает запись или общий доступ."
    ),
    "Start LFS with InSim": "Запустить LFS с InSim",
    "Driver / Engineer": "Пилот / Инженер",
    "Once per installation": "Один раз после установки",
    (
        "Close LFS and back up <code>cfg.txt</code> in its folder. Replace only the "
        "<b>OutSim</b> and <b>OutGauge</b> lines with this block, without duplicates. Save "
        "the file."
    ): (
        "Закройте LFS и сделайте резервную копию файла <code>cfg.txt</code> в папке игры. "
        "Замените этим блоком только строки <b>OutSim</b> и <b>OutGauge</b>, не оставляя "
        "дубликатов. Сохраните файл."
    ),
    "Copy cfg.txt lines": "Скопировать строки cfg.txt",
    "Check copied lines": "Проверить скопированные строки",
    (
        "Copy only the OutSim and OutGauge lines from your file, then click here to compare "
        "them with Studio."
    ): (
        "Скопируйте из файла только строки OutSim и OutGauge, затем нажмите здесь, чтобы "
        "сравнить их с настройками Studio."
    ),
    "The copied lines match Studio.": "Скопированные строки совпадают с настройками Studio.",
    "Check these settings for missing, repeated or different values: {keys}": (
        "Некоторые значения "
        "отсутствуют, повторяются или"
        " отличаются. Проверьте эти "
        "параметры: {keys}"
    ),
    "No OutSim or OutGauge lines found. Copy those lines from your file first.": (
        "Строки OutSim и OutGauge не найдены. Сначала скопируйте их из файла."
    ),
    "Each manual start": "При каждом ручном запуске",
    "In LFS, press T, enter this command in the chat and press Enter.": (
        "В LFS нажмите T, введите эту команду в чат и нажмите Enter."
    ),
    "Copy InSim command": "Скопировать команду InSim",
    "Check the connection": "Проверка соединения",
    (
        "With capture running, drive in cockpit view. Check wheel data (OutSim), gear and "
        "fuel (OutGauge)."
    ): (
        "Включите запись и проедьте в режиме вида из кабины. Проверьте данные колёс "
        "(OutSim), передачу и уровень топлива (OutGauge)."
    ),
    "For spectator timing, open Observer and select Spectator. No capture is needed.": (
        "Чтобы следить за временем, "
        "откройте «Наблюдатель» и "
        "выберите режим «Зритель». "
        "Запись запускать не нужно."
    ),
    (
        "If LFS runs on another PC, replace both IP addresses with this PC’s network address."
    ): "Если LFS запущен на другом ПК, замените оба IP-адреса сетевым адресом этого ПК.",
    "These ports apply to the next capture.": (
        "Эти порты будут использоваться при следующей записи."
    ),
    "Close": "Закрыть",
    "Copied to clipboard.": "Скопировано в буфер обмена.",
    "Clipboard unavailable. Select and copy the text manually.": "Буфер обмена недоступен. Выделите текст и скопируйте вручную.",
    "Importing {0}…": "Импорт {0}…",
    "Cancel": "Отмена",
    "Import RAF": "Импорт RAF",
    "Reading {0}…": "Чтение {0}…",
    "Converting {0}…": "Преобразование {0}…",
    "Writing the lap of {0}…": "Запись круга из {0}…",
    "No full lap recovered from this RAF.": "В этом RAF не найден полный круг.",
    "Imported {0} lap(s) into {1}.": "Импортировано кругов: {0}. Папка: {1}.",
    "Failed to read RAF: {0}": "Ошибка чтения RAF: {0}",
    "Unit": "Ед. изм.",
    "What it is &amp; how to read it": "Что измеряется и как читать",
    "Channel &amp; telemetry guide": "Справочник по каналам и телеметрии",
    (
        "This panel explains, in plain language, how to read every plot and what each "
        "channel measures. No telemetry background required."
    ): (
        "Здесь простым языком описано, что измеряет каждый канал и как читать графики. "
        "Предварительные знания телеметрии не нужны."
    ),
    "Key channels and how to read them": "Основные каналы и их показания",
    "Channels by group": "Каналы по группам",
    "Channel & telemetry guide": "Справочник по каналам и телеметрии",
    "User manual": "Руководство пользователя",
    "Could not open user manual: {err}": "Не удалось открыть руководство пользователя: {err}",
    "User manual file not found: reinstalling the application should bring it back.": (
        "Не найден файл руководства пользователя. Переустановите приложение, чтобы "
        "восстановить его."
    ),
    "Driver focus": "Пилоту",
    "Engineer focus": "Инженеру",
    "How to read it": "Как читать",
    "Skins…": "Раскраски…",
    "Request skins": "Запросить раскраски",
    "Pause the replay in LFS first to avoid a jump in playback.": "Сначала приостановите повтор в LFS, чтобы избежать скачка воспроизведения.",
    (
        "LFS will reload the replay at this pause point to request missing skins. Timing "
        "and selections may reset. High-resolution skins may cost LFS credits."
    ): (
        "LFS перезагрузит повтор с точки паузы и запросит недостающие раскраски. "
        "Хронометраж и выбранные пилоты могут сброситься. Раскраски высокого разрешения "
        "могут стоить кредитов LFS."
    ),
    "Skin request sent to LFS.": "Запрос раскрасок отправлен в LFS.",
    "LFS accepted the skin request.": "LFS приняла запрос раскрасок.",
    "Skin request failed.": "Не удалось запросить раскраски.",
    "The camera or alert has changed. Choose again.": "Камера или оповещение изменились. Повторите выбор.",
    (
        "These controls change the view in LFS. The map and tracked drivers stay independent."
    ): "Эти элементы меняют вид в LFS. Карта и отслеживаемые пилоты остаются независимыми.",
}
