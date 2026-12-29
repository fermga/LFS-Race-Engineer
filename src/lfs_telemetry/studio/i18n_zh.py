"""Simplified Chinese translations for Studio, the overlay and Observer."""

from __future__ import annotations

ZH: dict[str, str] = {
    "Choose laps": "选择圈次",
    "Close the lap list (Esc)": "收起圈次列表（Esc）",
    "Pin": "固定",
    "Keep the list on the left": "将列表固定在左侧",
    "Find a lap (Ctrl+L)": "查找圈次（Ctrl+L）",
    "Click to choose laps (Ctrl+L)": "点击选择圈次（Ctrl+L）",
    "vs L{n} (previous and best)": "对比第 {n} 圈（上一圈及最快圈）",
    "Corner time": "过弯时间",
    (
        "Time between the two edges of the numbered band. The time difference graph above "
        "the plots accumulates from the start of the lap."
    ): "通过编号色带所覆盖路段的用时。图表上方的时间差从本圈起点开始累计。",
    "Minimum speed": "最低速度",
    "Lowest recorded speed inside this corner.": "弯内记录的最低速度。",
    "Full throttle after apex": "弯心后全油门",
    "Time with at least one wheel spinning inside this corner.": "弯内至少一个车轮空转的时间。",
    "Exit speed": "出弯速度",
    "Speed at the end of the numbered band, at the same distance on both laps.": "编号色带终点处的速度，两圈取相同距离处的读数。",
    "Braking before apex": "弯心前制动",
    "Entry speed": "入弯速度",
    "Speed at the start of the numbered band, at the same distance on both laps.": "编号色带起点处的速度，两圈取相同距离处的读数。",
    "Time with at least one wheel locked inside this corner.": "弯内至少一个车轮抱死的时间。",
    (
        "Largest suspension travel of either wheel on this axle in the corner, from the "
        "0.5th to the 99.5th percentile. This does not measure ground clearance."
    ): "取该轴两轮在弯中悬架行程范围的较大值。范围按第 0.5 到第 99.5 百分位数计算，无法据此测出离地间隙。",
    "Largest absolute body angle inside the corner, regardless of direction.": "弯内车身角度的最大绝对值，不区分方向。",
    "Peak roll": "最大侧倾角",
    "Peak pitch": "最大俯仰角",
    "Slip balance": "前后侧偏差",
    (
        "Median front minus rear slip angle within this band. Positive means more front "
        "slip, negative means more rear slip."
    ): "色带范围内前后轴侧偏角差的中位数。正值表示前轮侧偏更大，负值表示后轮侧偏更大。",
    "Largest absolute lateral acceleration recorded in the corner.": "弯内横向加速度的最大绝对值。",
    (
        "Time with either wheel of this axle sliding sideways in this corner. Overlap counts once."
    ): "弯内该轴任一车轮侧滑的时间。两轮同时侧滑只计一次。",
    "Largest sector loss": "损失时间最多的计时段",
    "{share} % of the total time lost on this lap": "占本圈总时间损失的 {share} %",
    "Matches the best in every sector.": "各计时段均追平最佳成绩。",
    "Two flying laps are needed for comparison.": "需要两个飞驰圈才能比较。",
    "Not a flying lap. Excluded from the comparison.": "该圈不是飞驰圈，已排除。",
    "Select a lap in the table.": "请在表中选择一圈。",
    " (baseline)": " （基准）",
    " (compared)": " （对比）",
    "Largest high-speed share difference": "高速阻尼占比最大差值",
    "No difference at this precision": "当前精度下无差异",
    "No wheel has data in both laps": "没有车轮在两圈中都有数据",
    "vs best L{n}": "对比最快的第 {n} 圈",
    "vs previous L{n}": "对比上一圈（第 {n} 圈）",
    "2 laps · one interval": "2 圈 · 1 个间隔",
    (
        "Choose a lap to compare its time with the fastest eligible lap. The previous lap "
        "is shown only when both laps are consecutive in the same session. A negative gap "
        "means faster."
    ): "选择一圈，与符合条件的最快圈比较。仅在同一场次且两圈连续时显示上一圈。负值表示更快。",
    "Grip and load": "抓地力与载荷",
    "Slip events": "滑移事件",
    "Heat and load": "温度与载荷",
    "Turn-in": "转向入弯",
    "G-G · full lap": "G-G 图 · 全圈",
    "Pedal response": "踏板响应",
    "Bias and lockup": "制动力分配与抱死",
    "Travel and damping": "行程与阻尼",
    "Attitude and camber": "车身姿态与外倾角",
    "Gear shifts": "换挡",
    "Corner exit": "出弯",
    "All charts": "全部图表",
    "Whole lap": "全圈",
    "Corner {n}": "第 {n} 弯",
    "Previous corner": "上一弯",
    "Next corner": "下一弯",
    "Manual zoom": "手动缩放",
    "Show or hide the time difference graph.": "显示或隐藏时间差图。",
    "{name} (saved)": "{name}（已保存）",
    "+ Add": "+ 添加",
    "Solo chart": "单独显示此图",
    "Actions": "事件",
    "Assign to X": "设为 X 轴",
    "Assign to Y": "设为 Y 轴",
    "At cursor": "光标位置",
    "Available ({n})": "可用（{n}）",
    "Δ time": "时间差",
    "Δ speed": "速度差",
    "Cursor readings": "光标读数",
    "Group channels with matching units on one axis.": "单位相同的通道共用一条坐标轴。",
    (
        "Move over a graph or use map playback. Each column shows the nearest sample at "
        "this distance or time. L1 is the reference. Choose a lap to compare without "
        "changing the curves. Values keep their units even on a 0–1 plot. A dash means "
        "there is no sample."
    ): (
        "将光标移到图上或在地图中回放。各列显示最接近当前距离或时间的采样值。L1 是参考圈。选择对比圈不会改变曲线。即使图中采用 0–1 "
        "刻度，读数仍保留原单位。短横线表示没有采样值。"
    ),
    "Name, ID or unit…": "名称、ID 或单位…",
    "No matching channels": "没有匹配的通道",
    "Selected": "已选",
    "Show or hide the time difference against L1.": "显示或隐藏相对 L1 的时间差。",
    "Unavailable in these laps": "这些圈次中无数据",
    "Use the last cursor sample instead of the lap mean.": "使用光标处的最新采样值代替单圈平均值。",
    (
        "The difference from the reference is in percentage points. For example, 62% "
        "against 64% gives −2 pp."
    ): "与参考圈的差值以百分点表示。例如 62% 与 64% 相差 −2 个百分点。",
    "The signed difference is the selected lap minus the reference.": "带正负号的差值为所选圈减去参考圈。",
    "Recorded lap": "实测圈",
    "Theoretical line": "理论走线",
    "Theoretical line unavailable for {track}.": "{track} 暂无理论走线。",
    "Draw a geometric estimate of the line through the circuit. It does not account for the car or the driver. Zoom the map to see where it runs on the road.": "绘制赛道走线的几何估算，不考虑车辆和车手。放大地图可看清它在路面上的位置。",
    "Fit": "适应窗口",
    "Show the entire track": "显示完整赛道",
    (
        "Solid lines are the selected laps. In lap colours, the highlighted lap sits on top. "
        "The white dashed line is a geometric estimate for the circuit. It does not account "
        "for the car or the driver. Time colours show the local change per 100 m. Zoom with "
        "the wheel or the + and − buttons. Drag to pan. Double-click to fit the track."
    ): (
        "实线代表所选圈次。按圈次着色时，高亮圈显示在最上层。白色虚线是根据赛道几何形状估算的理论走线，未考虑车辆和车手。按时间着色时，颜色表示每 100 m "
        "的局部变化。滚动鼠标滚轮或点击 + 和 − 按钮缩放。拖动地图平移，双击显示完整赛道。"
    ),
    "Select {n} visible": "全选当前可见的 {n} 项",
    "Clear selection": "清空选择",
    "{n} selected": "已选 {n} 项",
    (
        "Click a row to select one capture. Use the boxes or Space to add or remove captures."
    ): "点击一行选择一条记录。使用复选框或空格键增减所选记录。",
    "Select 1 visible": "选择当前可见的 1 项",
    "1 selected": "已选 1 项",
    "best sum − theoretical": "最佳分段总和 − 理论成绩",
    (
        "The difference between your best sector sum on one lap and the combination of "
        "the fastest sectors across laps. Zero means no time separates them at this "
        "precision."
    ): "同一圈的最佳分段总和与各圈最快计时段组合的差值。零表示在当前精度下两者用时相同。",
    "pp": "百分点",
    "Yes": "是",
    "No": "否",
    "Go to chart": "转到图表",
    "Best sector sum": "最佳分段总和",
    "Sector sum": "分段总和",
    "equal distances": "等距离分段",
    "Sector times": "分段时间",
    (
        "The smallest sum of sectors from a single flying lap. Sector times use "
        "interpolated crossings, so the sum can differ from the recorded lap time."
    ): "同一个飞驰圈内各段用时之和的最小值。过线时间通过插值计算，因此总和可能与记录的圈速不同。",
    (
        "Each difference is in seconds against the best in its column. Select a heading "
        "to sort. The last column adds the sectors of that lap, while the last row "
        "combines the fastest sectors across laps."
    ): "各列差值以秒为单位，相对于本列最佳成绩。点击表头排序。最后一列合计每圈各段用时，最后一行组合所有圈次中各段最快成绩。",
    "Gap by sectors {gap} s": "分段差值 {gap} s",
    "Change per lap": "每圈变化",
    "Read lap": "查看圈次",
    "All laps": "所有圈次",
    (
        "Choose a lap to see its values beside each chart title. The vertical line marks "
        "the same lap on all charts."
    ): "选择一圈，在各图标题旁查看读数。所有图中的竖线均标记同一圈。",
    (
        "The dashed line is the best recorded lap. Hollow points are excluded from the "
        "average. Sector totals use interpolated crossing times and may differ slightly."
    ): "虚线为实测最快圈。空心点不计入平均值。分段总和使用插值得到的过线时间，可能略有差异。",
    "Front left": "左前",
    "Front right": "右前",
    "Rear left": "左后",
    "Rear right": "右后",
    "Bars": "条形图",
    "Outline": "轮廓线",
    "Showing the first two selected laps": "显示最先选中的两圈",
    "High speed": "高速",
    "Low speed": "低速",
    "Excluded at 0 mm/s": "已排除 0 mm/s",
    (
        "Bars compare corners and straights on the same scale. Left means time gained, "
        "right means time lost."
    ): "条形图以同一比例比较弯道和直道。向左表示用时减少，向右表示用时增加。",
    # --- Main window and menus ---------------------------------------------
    "Captures": "采集记录",
    "Channels": "通道",
    "Track map": "赛道地图",
    "Elevation": "海拔",
    "Workspace: {path}": "工作区：{path}",
    "&File": "文件(&F)",
    "Open Workspace…": "打开工作区…",
    "Open folder…": "打开文件夹…",
    "Lap folder": "圈次文件夹",
    "Lap folders": "圈次文件夹",
    "Lap folders…": "圈次文件夹…",
    "See the folders laps are saved in, create others and move laps between them.": (
        "查看保存圈次的文件夹，新建文件夹，并在文件夹之间移动圈次。"
    ),
    "Laps are saved here, in folders by circuit, car and stint. Click to see the folders, move laps or choose another place.": (
        "圈次保存在这里，按赛道、车辆和连续圈分文件夹存放。点击可查看文件夹、移动圈次或选择其他位置。"
    ),
    "Each lap is saved here as soon as it ends, in the folder of its circuit, its car and the start of its stint, for example:": (
        "每圈结束后立即保存在这里，放入其赛道、车辆和连续圈开始时间对应的文件夹。例如:"
    ),
    "Change…": "更改…",
    "Folder": "文件夹",
    "New folder": "新建文件夹",
    "New folder…": "新建文件夹…",
    "Rename folder": "重命名文件夹",
    "Rename…": "重命名…",
    "Name of the folder:": "文件夹名称:",
    "A folder cannot have that name. These are not allowed:": "文件夹不能使用该名称。不允许使用以下字符:",
    "That name is already taken there.": "该位置已有同名项目。",
    "Show its laps": "显示其中的圈次",
    "Open in Explorer": "在资源管理器中打开",
    "Move to folder…": "移到文件夹…",
    "Show only its folder": "只显示其所在文件夹",
    "Open its folder": "打开其所在文件夹",
    "Move the selected lap here": "将所选圈次移到这里",
    "Move the selected laps here": "将所选圈次移到这里",
    "Move the {n} selected laps here": "将所选的 {n} 圈移到这里",
    "Select laps in the lap list first.": "请先在圈次列表中选择圈次。",
    "Files moved: {n}.": "已移动文件：{n}。",
    "Files not moved: {n}. {why}": "未移动文件：{n}。{why}",
    "Organise captures": "整理采集记录",
    "Organise captures…": "整理采集记录…",
    "Organise": "整理",
    "Captures outside the folder of their circuit and car: {n}.": "不在其赛道和车辆文件夹中的采集记录：{n}。",
    "Folders without laps left by earlier versions: {n}.": "早期版本留下的无圈次文件夹：{n}。",
    "They will be removed.": "它们将被删除。",
    "Folder now": "当前文件夹",
    "Goes to": "移动到",
    "The marked captures go to the folder of their circuit, their car and the start of their stint. Files keep their names and none is replaced. Folders with a name of your own start unmarked.": (
        "勾选的采集记录将移到其赛道、车辆和连续圈开始时间对应的文件夹。文件名保持不变，不会替换任何文件。由您命名的文件夹默认不勾选。"
    ),
    "Captures that do not say their car or circuit, and stay: {n}.": "未注明车辆或赛道、将保留在原处的采集记录：{n}。",
    "Find lap CSVs in this folder and its subfolders. New captures go here too.": "在此文件夹及其子文件夹中查找单圈 CSV 文件。新采集的记录也会保存在这里。",
    "No laps match the filter.": "没有符合筛选条件的圈次。",
    "No laps found. Open a folder with lap CSVs or start a capture.": "未找到圈次。请打开含有单圈 CSV 文件的文件夹或开始采集。",
    "Clear Lap Cache": "清空圈次缓存",
    "Import RAF…": "导入 RAF…",
    (
        "Convert an LFS RAF (Replay Analyser File) into per-lap CSVs inside the current "
        "workspace, ready for comparison."
    ): "将 LFS 的 RAF（回放分析文件）转换为每圈一个 CSV 文件，保存在当前工作区以便比较。",
    "&Quit": "退出(&Q)",
    "&View": "视图(&V)",
    "Reset Layout": "重置布局",
    "&Language": "语言(&L)",
    "{author} (wuu in LFS, naiqun in CESAV) created LFS Race Engineer, inspired by his experience as a member of the CESAV community and the BRM team.": "{author} 在 LFS 中使用 wuu，在 CESAV 中使用 naiqun。他在 CESAV 社区和 BRM 车队的经历启发他开发了 LFS Race Engineer。",
    "LFS Race Engineer is free. If you want to support its development, you can send a donation to one of these addresses.": "LFS Race Engineer 是免费软件。如果你愿意支持它的开发，可以向以下任一地址捐款。",
    "JaumeAC (BRM) · Test driver and software tester": "JaumeAC（BRM）· 试车手兼软件测试员",
    # Studio appearance
    "&Personalization": "个性化(&P)",
    "Skin": "主题",
    "Aurora": "极光",
    "90s": "90 年代",
    "Single-seater": "单座赛车",
    "Rally": "拉力赛",
    "Emerald": "翡翠",
    "Neon": "霓虹",
    "Graphite": "石墨",
    "Carbon": "碳纤维",
    "Blueprint": "工程蓝图",
    "Voltage": "电压",
    "Dark mode": "深色模式",
    "Light mode": "浅色模式",
    "Startup sound": "启动音效",
    "Custom image": "自定义图片",
    "No image": "不显示图片",
    "Choose image…": "选择图片…",
    "Custom skin": "自定义主题",
    "Edit custom skin…": "编辑自定义主题…",
    "Based on": "基于",
    "Colours": "颜色",
    "Typefaces": "字体",
    "Background": "背景",
    "Panels": "面板",
    "Menu bar": "菜单栏",
    "Accent": "强调色",
    "Text": "文字",
    "Secondary text": "次要文字",
    "Menu text": "菜单文字",
    "Titles": "标题",
    "Figures": "数字",
    "Start again from this design": "从此主题重新开始",
    "Open skin file…": "打开主题文件…",
    "Save skin file…": "保存主题文件…",
    "LFS Race Engineer skin (*.lfsre-skin)": "LFS Race Engineer 主题 (*.lfsre-skin)",
    "This file is not a skin of LFS Race Engineer.": "此文件不是 LFS Race Engineer 主题。",
    "The skin could not be saved. Check your storage space and permissions.": "无法保存主题。请检查存储空间和权限。",
    "Low contrast: {first} on {second} ({ratio}:1)": "对比度低：{first}与{second}（{ratio}:1）",
    "Colours with a meaning, such as faster and slower times or warnings, keep their hue. Studio only adjusts how light they are so that they stay readable. The map is never recoloured.": "有含义的颜色（如更快或更慢的时间以及警告）保持色相不变，Studio 只调整其明暗以保证清晰可读。地图不会改变颜色。",
    "Images (*.png *.jpg *.jpeg *.webp)": "图片 (*.png *.jpg *.jpeg *.webp)",
    "Choose a PNG, JPG or WebP image up to 8 MB and 25 megapixels.": "请选择 PNG、JPG 或 WebP 图片，文件大小不超过 8 MB，分辨率不超过 2500 万像素。",
    "The image could not be saved. Check your storage space and permissions.": "无法保存图片。请检查可用磁盘空间和写入权限。",
    "Configure LFS…": "配置 LFS…",
    "Set up OutSim, OutGauge and InSim automatically or follow the manual steps.": (
        "自动配置 OutSim、OutGauge 和 InSim，或按步骤手动设置。"
    ),
    "&Help": "帮助(&H)",
    "Channel guide…": "通道指南…",
    (
        "Open the telemetry guide: what each channel measures and how to read it, in "
        "plain language."
    ): "打开遥测指南，了解每个通道的测量内容和读图方法。",
    "User manual…": "用户手册…",
    "About": "关于",
    "Choose workspace folder": "选择工作区文件夹",
    "Capture folder unavailable": "无法使用采集文件夹",
    "Could not open the capture folder.\n{path}\n{error}\n\nChoose another folder to continue or cancel to close LFS Race Engineer.": "无法打开采集文件夹。\n{path}\n{error}\n\n请选择其他文件夹以继续，或取消以关闭 LFS Race Engineer。",
    "Lap cache cleared: {n} files, {mb:.0f} MB freed.": "已清空圈次缓存，共 {n} 个文件，释放 {mb:.0f} MB。",
    "Import RAF replay-analyser file": "导入 RAF 回放分析文件",
    "LFS RAF files (*.raf);;All files (*)": "LFS RAF 文件 (*.raf);;所有文件 (*)",
    (
        "LFS Race Engineer {version}\nNative dockable analyser built on PySide6 + pyqtgraph."
        "\n\nOn Windows, open Configure LFS… to review and apply the changes to cfg.txt with "
        "LFS closed. Manual steps are also available.\nWhen starting LFS manually, type "
        "/insim {port} in the chat."
    ): (
        "LFS Race Engineer {version}\n基于 PySide6 和 pyqtgraph 的原生分析工具，支持面板停靠。\n\n在 Windows 上，关闭 "
        "LFS，打开“配置 LFS…”即可检查并应用对 cfg.txt 的更改。也可以按照说明手动设置。\n手动启动 LFS 时，在聊天框中输入 /insim {port}。"
    ),
    "Language": "语言",
    "Language: {language}. The change takes effect the next time the application starts; until then the interface stays as it is.\n\nRestart now?": "所选语言为{language}。下次启动应用时生效，在此之前界面保持原样。\n\n现在重启吗？",
    "Unexpected error": "意外错误",
    "Something went wrong: {error}\n\nThe application will keep running. Details were written to:\n{path}": "发生错误：{error}\n\n应用将继续运行。详细信息已写入以下文件。\n{path}",
    # --- Captures panel ----------------------------------------------------
    "Filter (file, car, track)…": "筛选（文件、车辆、赛道）…",
    "Refresh Captures": "刷新采集记录",
    "Refresh": "刷新",
    "0 captures": "0 条记录",
    "{n} captures": "{n} 条记录",
    "reading {n}…": "正在读取 {n}…",
    "File": "文件",
    "Type": "类型",
    "Car": "车辆",
    "Track": "赛道",
    "Samples": "采样数",
    "Lap (s)": "圈速 (s)",
    "Dist (m)": "距离 (m)",
    "Size (KB)": "大小 (KB)",
    "Session": "场次",
    "Import": "导入",
    "Lap": "圈次",
    "{lap} (partial)": "{lap}（不完整）",
    "{lap} (start)": "{lap}（起步圈）",
    "Reading this capture…": "正在读取此记录…",
    "Session file: everything recorded in one run, not a lap.": "场次文件包含一次采集的全部数据，并非单圈。",
    "Not a whole lap: left out of averages and trends.": "此圈不完整，已排除在平均值和趋势统计之外。",
    "Lap time reported by LFS.": "LFS 报告的圈速。",
    "Lap time measured in the file (LFS reported none).": "根据文件计算的圈速（LFS 未报告）。",
    "The file has no telemetry samples.": "文件中没有遥测采样。",
    # --- Channels panel ----------------------------------------------------
    "Clear all": "全部清空",
    "Defaults": "默认设置",
    "Friction circle": "摩擦圆",
    (
        "Show the channels needed to read a friction-circle / g-g diagram: long+lat "
        "acceleration and per-wheel μ-use."
    ): "显示摩擦圆或 G-G 图所需的通道，包括纵向、横向加速度和各轮摩擦利用率。",
    "Load transfer": "载荷转移",
    "Show vertical-load per wheel plus longitudinal / lateral transfer.": "显示各轮垂直载荷及纵向、横向载荷转移。",
    "Expand": "展开",
    "Collapse": "折叠",
    "Saved channel selections. Pick one to apply it.": "已保存的通道组合。选择一项即可应用。",
    "Save…": "保存…",
    "Save the current channel selection as a named preset.": "将当前通道组合保存为命名预设。",
    "Delete": "删除",
    "Delete the selected preset.": "删除所选预设。",
    "Preset:": "预设:",
    "Maximum {n} channels at once — untick one before adding another.": "一次最多选择 {n} 个通道。请先取消勾选一个，再添加其他通道。",
    "{n} / {max} channels selected ({hidden} not in this list).": "已选 {n} / {max} 个通道（其中 {hidden} 个不在当前列表中）。",
    "{n} / {max} channels selected.": "已选 {n} / {max} 个通道。",
    "(no preset)": "（无预设）",
    "Save preset": "保存预设",
    "Tick at least one channel before saving a preset.": "保存预设前请至少勾选一个通道。",
    "Save channel preset": "保存通道预设",
    "Preset name (e.g. Qualifying, Race start, Brake balance):": "预设名称（如排位赛、正赛起步、制动力分配）:",
    "Overwrite preset?": "覆盖预设？",
    "A preset named ‘{name}’ already exists. Overwrite it?": "已存在名为“{name}”的预设。要覆盖吗？",
    "Delete preset?": "删除预设？",
    "Delete preset ‘{name}’?": "要删除预设“{name}”吗？",
    "Channel": "通道",
    "Units": "单位",
    "Edit chart": "编辑图表",
    "Remove chart": "移除图表",
    "Move chart up": "上移图表",
    "Move chart down": "下移图表",
    "Edit chart…": "编辑图表…",
    "Use “+ Add” to place a chart on this tab.": "点击“+ 添加”在此标签页放置图表。",
    "View": "视图",
    "Save all tabs and charts in this view. The lap files stay separate.": "保存此视图中的所有标签页和图表。单圈文件单独保存。",
    "Save this view under another name.": "将当前视图另存为其他名称。",
    "Delete this saved view. Built-in views cannot be deleted.": "删除已保存的视图。内置视图无法删除。",
    "Enlarge the active chart. Press again to restore the tab.": "放大当前图表。再次点击可恢复标签页。",
    "Zoom and pan all graphs on this tab together.": "同步缩放和平移当前标签页中的所有图表。",
    (
        "Show the whole lap on all graphs in this tab. Double-click a graph to reset its zoom."
    ): "当前标签页的所有图表显示全圈。双击图表重置缩放。",
    "Save an image of the active chart with the car, track, laps and lap times.": "保存当前图表的图片，包含车辆、赛道、圈次和圈速。",
    "Active chart…": "当前图表…",
    "Whole tab…": "整个标签页…",
    (
        "Save the active chart as a table with lap names, units and column details. Line "
        "graphs include each visible sample."
    ): "将当前图表保存为包含圈次名称、单位和列信息的表格。折线图会包含每个可见采样点。",
    "Active chart · all visible samples…": "当前图表 · 全部可见采样点…",
    "Double-click a tab to rename it. Drag to reorder.": "双击标签页重命名，拖动调整顺序。",
    "Unsaved view": "未保存的视图",
    "Delete view": "删除视图",
    "Export chart as PNG": "导出图表为 PNG",
    "Export tab as PNG": "导出标签页为 PNG",
    "Export chart data as CSV": "导出图表数据为 CSV",
    "New tab": "新建标签页",
    "Tab name": "标签页名称",
    "Rename tab": "重命名标签页",
    "Rename tab…": "重命名标签页…",
    "Close tab": "关闭标签页",
    (
        "Start with the six tabs or choose Blank view. Select a chart and edit it in the "
        "Channels panel. The blue outline marks the active chart for export. Use + Add "
        "for another chart or tab. Save keeps all tabs and charts together so you can "
        "reuse them with other laps."
    ): (
        "从六个标签页开始，或选择“空白视图”。选中图表后，在“通道”面板中编辑。蓝色边框标识当前可导出的图表。点击“+ "
        "添加”插入图表或标签页。保存后可将全部标签页和图表一起用于其他圈次。"
    ),
    "Save view": "保存视图",
    "View name": "视图名称",
    "Select a chart to export first.": "请先选择要导出的图表。",
    "This tab has nothing to export yet.": "此标签页还没有可导出的内容。",
    "Load a lap and select channels before exporting.": "请先载入圈次并选择通道，再导出。",
    "Tab": "标签页",
    "A view needs at least one tab.": "视图至少要有一个标签页。",
    "This version cannot display charts of type ‘{kind}’.": "此版本无法显示“{kind}”类型的图表。",
    "Active chart · one row every {step} m…": "当前图表 · 每 {step} m 一行…",
    "Whole tab · one row every {step} m…": "整个标签页 · 每 {step} m 一行…",
    "Save changes to ‘{n}’ before switching views?": "切换视图前要保存对“{n}”的更改吗？",
    "Saved view ‘{n}’.": "已保存视图“{n}”。",
    "Delete the saved view ‘{n}’? This cannot be undone.": "要删除已保存的视图“{n}”吗？此操作无法撤销。",
    "Deleted view ‘{n}’.": "已删除视图“{n}”。",
    "Save changes to ‘{n}’ before closing?": "关闭前要保存对“{n}”的更改吗？",
    "Remove the tab ‘{n}’ from this view?": "从此视图移除标签页“{n}”吗？",
    "Could not update this chart ({error}).": "无法更新图表（{error}）。",
    (
        "Could not open ‘{file}’ ({err}). The file is unchanged. Showing the standard view."
    ): "无法打开“{file}”（{err}）。原文件未变，已显示标准视图。",
    "Tab {n}": "标签页 {n}",
    "Choose up to {n} channels per chart.": "每张图表最多选择 {n} 个通道。",
    "‘{n}’ is reserved for a built-in view. Choose another name.": "“{n}”为内置视图保留名称。请另取名称。",
    "A view named ‘{n}’ already exists. Replace it?": "已存在名为“{n}”的视图。要替换吗？",
    "Could not delete the view ({err}).": "无法删除视图（{err}）。",
    "Tab 1": "标签页 1",
    "Could not open the view ({err}).": "无法打开视图（{err}）。",
    "Could not update chart ‘{title}’ ({error}).": "无法更新图表“{title}”（{error}）。",
    "Standard view": "标准视图",
    "Blank view": "空白视图",
    "My charts": "我的图表",
    "Graph 1": "图表 1",
    "Pedals": "踏板",
    "Pedal rates": "踏板变化率",
    "Overlap and coasting": "油刹重叠与滑行",
    "Braking with steering input": "制动与转向重叠",
    "Contact": "接地",
    "Longitudinal slip": "纵向滑移",
    "Slip angles": "侧偏角",
    "Tyre power loss": "轮胎功率损失",
    "Tyre air temperature": "胎内气温",
    "Loads": "载荷",
    "Load distribution": "载荷分配",
    "Axle compression": "前后轴压缩量",
    "Compression difference": "压缩量差",
    "Front wheel angles": "前轮转角",
    "Steering torque": "转向力矩",
    "Steering rate": "车轮转角变化率",
    "Steering reversals": "转向操作换向频率",
    "Forces": "作用力",
    "Longitudinal forces": "纵向力",
    "Lateral forces": "横向力",
    "Drivetrain": "传动系统",
    "Wheel rotation": "车轮转速",
    "Indicated and ground speed": "表显速度与对地速度",
    "Select X first, then Y in Channels.": "在“通道”中先选 X 轴，再选 Y 轴。",
    "Tick channels in the side panel or use the pencil to choose them.": "在侧栏勾选通道，或点击铅笔图标选择。",
    # --- Telemetry tab: workbooks, worksheets and components ---------------
    "Title": "标题",
    "Graph": "曲线图",
    "Bar": "条形图",
    "XY scatter": "XY 散点图",
    "Overlay traces": "叠加曲线",
    "Normalize traces (0–1)": "归一化曲线（0–1）",
    "X channel": "X 轴通道",
    "Y channel": "Y 轴通道",
    "{n} / {max} selected — over the limit.": "已选 {n} / {max}，超出上限。",
    "{n} / {max} selected.": "已选 {n} / {max}。",
    "An XY scatter needs one channel for each axis.": "XY 散点图的两个轴各需一个通道。",
    "Too many channels": "通道过多",
    "lap mean": "单圈平均",
    "value at {where}": "{where} 处的值",
    "The bars follow the cursor of the graphs: move it over a graph.": "条形图跟随曲线图的光标。请将光标移到图上。",
    "Overlaid": "叠加",
    "Norm.": "归一化",
    "(no channels)": "（无通道）",
    "{first} (+{rest} more)": "{first}（另有 {rest} 项）",
    "Save": "保存",
    "Save as…": "另存为…",
    "X-axis: ": "X 轴： ",
    "Distance": "距离",
    "Time": "时间",
    "No laps selected": "未选择圈次",
    "Link X": "联动 X 轴",
    "Zoom in": "放大",
    "Zoom out": "缩小",
    "Reset zoom": "重置缩放",
    "Export PNG…": "导出 PNG…",
    "Export graph as PNG": "导出曲线图为 PNG",
    "Export graph data as CSV": "导出曲线数据为 CSV",
    "No data to export in this view.": "此视图没有可导出的数据。",
    "Export CSV…": "导出 CSV…",
    "Export a table by distance as CSV": "按距离导出 CSV 表格",
    "A table by distance needs the x-axis set to Distance.": "按距离导出表格需要将 X 轴设为“距离”。",
    # --- the analysis pages (widgets/question_page.py, question_pages.py) ---
    "Reference: {lap}": "参考圈：{lap}",
    (
        "The lap the others are compared with. To fix one for this car and track, "
        "right-click a lap in the Captures panel."
    ): "其他圈次均与此圈对比。要为当前车辆和赛道固定参考圈，请右键点击“采集记录”面板中的圈次。",
    # --- the summary page and its table of corners (widgets/corner_table.py) ---
    "Summary": "总结",
    "Analysis": "分析",
    "Included in averages": "计入平均值",
    "Counts for the best sectors": "参与最佳分段统计",
    "Corner by corner": "逐弯分析",
    (
        "Distances are measured from the apex. Brackets compare with the reference lap."
    ): "距离以弯心为基准，括号内为与参考圈的对比。",
    (
        "The numbered bands match the corners on the map. Compare entry speed, the lowest "
        "speed and how much speed each lap carries out onto the straight."
    ): "编号色带对应地图上的弯道。比较各圈的入弯速度、最低速度和驶出弯道进入直道时的速度。",
    "Throttle and brake": "油门与制动",
    (
        "Read the two pedals together. The space between releasing the brake and picking "
        "up the throttle shows where the car rolls freely. Compare that stretch with the "
        "reference."
    ): "结合两条踏板曲线查看。松开刹车到踩下油门之间是滑行路段。对照参考圈比较这段距离。",
    (
        "The trace shows the angle of the steered wheels. Changes of direction within the "
        "same corner can reveal corrections. Compare them with speed and pedal use."
    ): "曲线表示车轮转角。在同一弯道反复打方向和回正，可能是车手在修正走线。请结合车速和踏板操作比较。",
    "Corner": "弯道",
    "In [km/h]": "入弯 [km/h]",
    "Lowest [km/h]": "最低 [km/h]",
    "Out [km/h]": "出弯 [km/h]",
    "Brakes [m before]": "制动 [弯心前 m]",
    "Slows [m before]": "减速 [弯心前 m]",
    "Of another car only its positions are known: no pedals, steering or gear.": (
        "其他车辆只有位置数据：没有踏板、转向和挡位。"
    ),
    "Full throttle [m after]": "全油门 [弯心后 m]",
    "same metre": "同一米内",
    "{n} m earlier": "提前 {n} m",
    "{n} m later": "推迟 {n} m",
    "About {title}": "关于{title}",
    "Corner {n} · Brakes {brake} · Full throttle {throttle}": "第 {n} 弯 · 制动 {brake} · 全油门 {throttle}",
    "The apex is where the bend is tightest. Both laps use the same point.": "弯心取弯道半径最小的点，两圈共用同一位置。",
    "Brakes measures metres before the apex at the first brake input above 2 %.": "“制动”表示刹车首次超过 2 % 的位置距弯心还有多少米。",
    (
        "Full throttle measures metres after the apex when the throttle reaches 98 % from "
        "minimum speed onwards. A negative value means before the apex."
    ): "“全油门”从最低速点开始查找首次达到 98 % 油门的位置，按距弯心之后的米数表示。负值表示在弯心之前。",
    (
        "Earlier or later in brackets compares your pedal position on the track with the "
        "reference lap. A dash means no point was detected. Speeds show the difference in "
        "km/h."
    ): "括号中的提前或推迟表示踏板操作位置相对参考圈的变化。短横线表示未检测到相应位置。速度差用 km/h 表示。",
    (
        "Past the limit lists seconds of locking, wheelspin and sliding by axle. The two "
        "axles can slide together. Reaching the grip limit alone does not count."
    ): "“超出极限”以秒计，列出抱死、空转和各轴侧滑的持续时间。前后轴可以同时侧滑。仅达到抓地极限不计入。",
    (
        "Time is the duration of this section. Δ shows time lost (+) or gained (−) "
        "against the reference."
    ): "“时间”为该段用时。Δ 表示相对参考圈损失（+）或节省（−）的时间。",
    (
        "At this distance, a positive value means time lost to the reference lap. A "
        "negative value means time gained."
    ): "在此距离处，正值表示落后参考圈，负值表示领先。",
    "Past the limit [s]": "超出极限 [s]",
    "Δ ref [s]": "Δ 参考圈 [s]",
    "Straights": "直道",
    "lock {seconds}": "抱死 {seconds}",
    "spin {seconds}": "空转 {seconds}",
    "front slide {seconds}": "前轮侧滑 {seconds}",
    "rear slide {seconds}": "后轮侧滑 {seconds}",
    (
        "Click a corner or select it and press Enter or Space to see it on the graphs and map."
    ): "点击弯道，或选中后按回车键或空格键，在曲线图和地图上查看。",
    # --- the Observer tab and the page it serves (widgets/observer_tab.py) ---
    "Observer": "观察台",
    "Live timing, driver tracking and map in your browser. Read-only by default.": "在浏览器中查看实时计时、车手追踪和地图。默认只读。",
    "Browser access": "浏览器访问",
    "The observed driver's position and the number of cars in the standings.": "被观察车手的名次和排名表中的车辆总数。",
    "The lap of the observed driver. The leader may be on a different lap.": "被观察车手当前所在圈次。领跑者可能处在另一圈。",
    "Last lap and gap to this driver's best lap in this session.": "上一圈用时及其与该车手本场最佳圈速的差值。",
    "Personal best and gap to the fastest lap of the session.": "个人最佳圈速及其与本场最快圈的差值。",
    "Personal best": "个人最佳",
    "{gap} s to PB": "距个人最佳 {gap} s",
    "{gap} s to fastest": "距最快圈 {gap} s",
    "Enable observer page": "启用观察台页面",
    "Spectator": "观众",
    "Director": "导播",
    "LFS panel": "LFS 面板",
    "Tyres (F9)": "轮胎 (F9)",
    "Damage (F10)": "损伤 (F10)",
    "Cycle": "轮换",
    "Off": "关闭",
    "Choose the driver and view shown in LFS and the shared video.": "选择在 LFS 和共享视频中显示的车手和视角。",
    "Auto": "自动",
    "Chase": "跟车",
    "Cockpit": "驾驶舱",
    "Camera control unavailable": "镜头控制不可用",
    "Watch": "观看",
    "TV": "电视",
    "Shots": "跟拍",
    "Front": "车头",
    "Side": "侧面",
    "Low": "贴地",
    "Choose captions": "选择图文",
    "Battle": "缠斗",
    "Captions": "图文",
    "Show the standings, the driver on camera and its battle over the picture": "在画面上显示排名、镜头中的车手及其缠斗",
    "Trackside": "场边",
    "Skip this camera": "停用此机位",
    "For a camera with something in front of it: it is not used again on this track": "用于前方有遮挡的机位：在此赛道不再使用",
    "Use all again": "恢复全部",
    "Use again the cameras skipped on this track": "重新使用此赛道已停用的机位",
    "Aerial": "俯视",
    "Choose a driver": "选择车手",
    "Driver ahead": "前一名车手",
    "Driver behind": "后一名车手",
    "On camera": "当前镜头车手",
    "Waiting for LFS": "等待 LFS",
    "Click {button} within five minutes and the video connects by itself. In a page that is already open, enter the code in the {view} panel on Session.": (
        "请在五分钟内点击“{button}”，视频会自动连接。如果页面已经打开，请在“场次”的“{view}”面板中输入验证码。"
    ),
    "Hide floating controls": "隐藏浮动控件",
    "Share over the Internet": "通过互联网共享",
    (
        "Share the link privately. You can authorize two browsers, one at a time. Each "
        "has its own code and a 10-minute window to join."
    ): "请私下发送链接。最多可逐一授权两个浏览器，每个浏览器都有独立的验证码和 10 分钟的接入时限。",
    "Add device": "添加设备",
    "Device 1": "设备 1",
    "Device 2": "设备 2",
    "Two devices authorized": "两台设备已获授权",
    "Waiting for browser": "等待浏览器",
    "Open the same link on the other device and request a new code.": "请在另一台设备上打开相同链接，申请新验证码。",
    "Guest code": "访客验证码",
    "Authorize": "授权",
    (
        "Your guest clicks Request access and reads you the code. Enter it here and press "
        "Authorize within two minutes."
    ): "访客点击“申请访问”后会告诉你验证码。请在两分钟内在此输入并点击“授权”。",
    "Private link for your guest": "访客专用链接",
    "1  ·  Creating your link…": "1  ·  正在创建链接…",
    "2  ·  Link ready to share": "2  ·  链接已就绪，可以分享",
    "3  ·  Enter the guest’s six digits here": "3  ·  在此输入访客的六位验证码",
    "3  ·  Access requested. Enter the code here": "3  ·  已收到申请，请在此输入验证码",
    "Private connection": "私密连接",
    "Let my guest choose the LFS driver and camera": "允许访客选择 LFS 车手和镜头",
    (
        "A guest controls the shared camera. Clear the camera permission on their device to "
        "take back control."
    ): "访客正在控制共享镜头。要收回控制权，请取消勾选该访客设备的镜头控制权限。",
    (
        "Everyone sees the same view. Only one guest can control the camera at a time."
    ): "所有人看到的画面相同。同一时间只能由一名访客控制镜头。",
    "Available when LFS allows spectator cameras and capture is off.": "LFS 允许使用观众镜头且已停止采集时可用。",
    (
        "Waiting for Cloudflare to publish the address. This can take several minutes."
    ): "正在等待 Cloudflare 发布地址，可能需要几分钟。",
    "Connecting to Cloudflare…": "正在连接 Cloudflare…",
    "Waiting for your approval": "等待你批准",
    "The address is still unavailable. Try Create private link again.": "该地址仍不可用。请再次点击“创建私密链接”。",
    "Invalid or expired code. Check with your guest.": "验证码无效或已过期。请与访客核对。",
    "Include live game video": "包含游戏实时画面",
    "Up to 1080p at 30 fps, depending on the game window and the connection.": "最高 1080p、30 帧/秒，取决于游戏窗口和网络连接。",
    "Video requires the Windows video components.": "视频需要 Windows 视频组件。",
    "Create private link": "创建私密链接",
    "Copy private link": "复制私密链接",
    "Choose cloudflared.exe": "选择 cloudflared.exe",
    "Cloudflare connector (cloudflared.exe cloudflared-windows-amd64.exe)": "Cloudflare 连接器 (cloudflared.exe cloudflared-windows-amd64.exe)",
    "Get cloudflared": "获取 cloudflared",
    "Share timing, the map and driver tracking.": "共享计时、地图和车手追踪。",
    "Only you direct the camera until you allow it.": "在你授权之前，只有你能控制镜头。",
    "The first device you authorize gets this permission as soon as LFS allows it. You can revoke it at any time.": (
        "你授权的第一台设备会在 LFS 允许时获得此权限。你可以随时撤销。"
    ),
    "Invite my engineer before driving": "上赛道前邀请我的工程师",
    (
        "Your engineer sees fuel, tyres and driver inputs while you drive. Restarting a "
        "race keeps the link active. Closing Studio ends it."
    ): "驾驶时，工程师可以看到油量、轮胎和驾驶操作。重新开始比赛后链接仍然有效，关闭 Studio 则会断开。",
    "The guest disconnected. Create a new link to share again.": "访客已断开连接。请创建新链接重新共享。",
    "Disconnect": "断开连接",
    "Disconnect from Observer? You’ll need the host’s approval to join again.": "断开与观察台的连接吗？重新加入需要主机再次批准。",
    "Waiting for the driver": "等待车手",
    "Connection lost. Retrying…": "连接中断，正在重试…",
    "Could not disconnect. Try again.": "未能断开连接。请重试。",
    "You’ve disconnected from Observer.": "你已断开与观察台的连接。",
    (
        "Cloudflare carries the Observer page and data. Direct video shares both public "
        "IP addresses and may be blocked by some networks."
    ): "观察台页面和数据经 Cloudflare 传输。视频直连会向双方公开彼此的公网 IP 地址，部分网络可能会阻止直连。",
    "Disable local network access before inviting a remote guest.": "邀请远程访客前请先关闭局域网访问。",
    "Stop local video sharing first.": "请先停止本地视频共享。",
    "Choose the latest official cloudflared executable.": "选择最新官方版 cloudflared 可执行文件。",
    "Creating a temporary link…": "正在创建临时链接…",
    "Send the link privately via Discord or Telegram": "请通过 Discord 或 Telegram 私信发送链接",
    "This invitation expired. Create a new link.": "邀请已过期，请创建新链接。",
    "Waiting for the authorized browser…": "正在等待已授权的浏览器…",
    "Video with audio": "有声视频",
    "Video without audio": "无声视频",
    "Guest connected": "访客已连接",
    "Link closed. Create a new invitation to share again.": "链接已关闭。请创建新邀请重新共享。",
    "Could not create a protected link. Check cloudflared and the connection.": "无法创建受保护的链接。请检查 cloudflared 和网络连接。",
    "Sharing stopped. The session, mode or connection changed.": "共享已停止。场次、模式或连接已变化。",
    "Waiting for verified driver telemetry.": "正在等待验证车手的遥测数据。",
    "Select cloudflared on the game PC. Your guest only needs a browser.": "请在运行游戏的电脑上选择 cloudflared。访客只需使用浏览器。",
    "The guest can see the game window, including LFS menus and chat.": "访客能看到整个游戏窗口，包括 LFS 菜单和聊天内容。",
    (
        "Watch Live for Speed live. Connecting video shares your public IP address with "
        "the host. Timing works without video."
    ): "观看 Live for Speed 直播。连接视频会向主机公开你的公网 IP 地址。无需视频也可查看计时。",
    "Watch live": "观看直播",
    (
        "Could not connect directly to the host. Check both networks or try again. Timing "
        "continues."
    ): "无法直连主机。请检查双方网络或重试，计时不受影响。",
    "This device is disconnected. Ask the host to invite you again.": "此设备已断开连接，请让主机重新邀请。",
    "Video requires a browser with WebRTC. Timing continues.": "视频需要支持 WebRTC 的浏览器。计时不受影响。",
    "The host could not check a public IPv4 address for this browser. Turn off any VPN, proxy or WebRTC blocking, or try another browser or network. Timing continues.": "主机无法核实此浏览器的公网 IPv4 地址。请关闭 VPN、代理或 WebRTC 屏蔽，或换用其他浏览器或网络。计时不受影响。",
    "The host's PC found no public address for the video. The host should check for a VPN or a firewall that blocks UDP. Timing continues.": "主机电脑未找到用于视频的公网地址。请主机检查是否有 VPN 或防火墙拦截 UDP。计时不受影响。",
    "The host's PC could not capture the Live for Speed window. It must be open and not minimized. Timing continues.": "主机电脑无法捕获 Live for Speed 窗口。该窗口必须打开且未最小化。计时不受影响。",
    "Video did not connect: the host's network uses a different public port for each destination, which direct video rarely gets through. Timing continues.": "视频未能连接：主机网络对每个目标使用不同的公网端口，直连视频很难穿透。计时不受影响。",
    "The video connection was lost. Try again. Timing continues.": "视频连接已中断。请重试。计时不受影响。",
    "The host is not sharing audio.": "主机未共享音频。",
    "Follow on map": "在地图上跟随",
    "Launch LFS for spectating": "启动 LFS 观赛",
    "Choose LFS.exe": "选择 LFS.exe",
    "Live sessions and replays. Starts LFS with Studio’s InSim port.": "支持实时场次和回放。使用 Studio 设置的 InSim 端口启动 LFS。",
    "Show pedals in LFS": "在 LFS 中显示踏板",
    "Hide chase mirror": "隐藏跟车视角后视镜",
    (
        "Studio applies only the selected options available in cfg.txt and restores them "
        "when LFS closes."
    ): "Studio 仅应用 cfg.txt 中已有且勾选的选项，并在 LFS 关闭时恢复原值。",
    "Cockpit and Chase show the pedals. TV and Aerial hide them.": "驾驶舱和跟车视角显示踏板，电视和俯视视角隐藏踏板。",
    "Cockpit mirrors stay unchanged.": "驾驶舱后视镜保持不变。",
    "Restore the pending setting before choosing another LFS installation.": "请先恢复待处理的设置，再选择其他 LFS 安装目录。",
    "Set the InSim host to this PC first.": "请先将 InSim 主机设为本机。",
    "Choose the local LFS.exe file.": "请选择本机的 LFS.exe 文件。",
    "Studio could not save the LFS path.": "Studio 无法保存 LFS 路径。",
    "Stop capture before launching LFS.": "启动 LFS 前请停止采集。",
    "Studio could not start the LFS helper.": "Studio 无法启动 LFS 辅助程序。",
    "Checking for a pending LFS setting restore…": "正在检查是否有待恢复的 LFS 设置…",
    "Select a live session or a replay in LFS.": "请在 LFS 中选择实时场次或回放。",
    "The original LFS setting has been restored.": "已恢复 LFS 的原始设置。",
    "Another Studio helper is already watching LFS.": "另一个 Studio 辅助程序已在监控 LFS。",
    "LFS is already open. Close it before using this button.": "LFS 已打开，请先关闭再使用此按钮。",
    "Studio could not verify that LFS is closed.": "Studio 无法确认 LFS 已关闭。",
    "Check the selected LFS.exe and the InSim port.": "请检查所选 LFS.exe 和 InSim 端口。",
    "LFS could not start. Check the selected LFS.exe.": "无法启动 LFS，请检查所选 LFS.exe。",
    "OutGauge was changed separately. Studio kept the new value.": "OutGauge 已在其他地方更改，Studio 保留了新值。",
    "Could not restore the LFS setting. Check cfg.txt with LFS closed and retry.": "无法恢复 LFS 设置。请在关闭 LFS 后检查 cfg.txt 并重试。",
    "Check the pending setting in cfg.txt before restarting LFS.": "重启 LFS 前请检查 cfg.txt 中待恢复的设置。",
    "Driver inputs": "驾驶操作",
    (
        "Spectator timing only needs InSim. On Windows, Observer → Launch LFS for "
        "spectating enables it automatically."
    ): "观赛计时只需 InSim。在 Windows 上，点击“观察台 → 启动 LFS 观赛”即可自动启用。",
    "Fastest lap": "最快圈",
    "Pole": "杆位",
    "Ahead of personal best at the last split": "上个计时点领先个人最佳",
    "Behind personal best at the last split": "上个计时点落后个人最佳",
    "Brake": "制动",
    "Angle of the front wheels in degrees, with an arrow to the side they turn to. The drawing turns four times as far, so that you see small corrections.": "前轮转角，单位为度，箭头指向转动的一侧。图形的转动幅度为其四倍，便于看清细微修正。",
    "Monitor": "视频监看",
    "Driver view": "车手视角",
    (
        "Select cockpit view in LFS and choose the game window. Watch live at up to 1080p "
        "and 30 fps. Stop video at any time without interrupting telemetry."
    ): "在 LFS 中切换到驾驶舱视角并选择游戏窗口。直播最高支持 1080p、30 帧/秒。随时停止视频，不影响遥测。",
    (
        "For local video, click Studio → Observer → Share LFS video on the PC running "
        "LFS. Enter the six-digit code shown in Studio here."
    ): "使用本地视频时，请在运行 LFS 的电脑上点击“Studio → 观察台 → 共享 LFS 视频”，并在此输入 Studio 显示的六位验证码。",
    "Video help": "视频帮助",
    "Video code": "视频验证码",
    "One device per code. You have five minutes to connect.": "每个验证码仅供一台设备使用，请在五分钟内连接。",
    "Check the code in Studio. If it has expired, share again for a new one.": "请核对 Studio 中的验证码。如已过期，重新共享即可生成新码。",
    "Already paired. Stop video in Studio and share again to switch devices.": "已配对。要更换设备，请在 Studio 中停止视频后重新共享。",
    "Too many attempts. Wait 30 seconds and check the code in Studio.": "尝试次数过多。请等待 30 秒并核对 Studio 中的验证码。",
    "Ask your engineer": "问问你的工程师",
    "Ask your engineer…": "问问你的工程师…",
    "Connect your own assistant and ask it about your laps and your races.": "连接你自己的助手，向它询问你的圈次和比赛。",
    "Engineer's button": "工程师按钮",
    "Close (Esc)": "关闭（Esc）",
    "{name} is asking to read your laps.": "{name} 请求读取你的圈次。",
    "Allow": "允许",
    "Not now": "以后再说",
    "Or install the plugin": "或安装插件",
    "Looking for the assistants on this PC…": "正在查找本机上的助手…",
    "Your own assistant answers, with your laps in front of it. Which one do you use?": "由你自己的助手回答，它能看到你的圈次。你用哪一个？",
    "Your own assistant answers, with your laps in front of it. None of these is on this PC yet: {names}. The web page of an assistant cannot read your laps.": "由你自己的助手回答，它能看到你的圈次。本机上还没有以下任何一个：{names}。助手的网页无法读取你的圈次。",
    "Its app for Windows, or Codex": "Windows 应用，或 Codex",
    "Its app for Windows": "Windows 应用",
    "In VS Code or in a terminal": "在 VS Code 或终端中",
    "Google's, with Gemini": "Google 的助手，使用 Gemini",
    "In VS Code, its app or a terminal": "在 VS Code、其应用或终端中",
    "Cursor, with its new name": "Cursor 的新名称",
    "With models that run on this PC": "使用在本机运行的模型",
    "Another assistant": "其他助手",
    "See how": "查看方法",
    "In use": "使用中",
    "It will be able to read your laps and the live session and to open them in Studio, never to change them. What it reads goes to its provider, like what you write to it.": "它可以读取你的圈次和实时场次，并在 Studio 中打开，但绝不会更改。它读取的内容会发送给其服务商，和你写给它的内容一样。",
    "The settings of {name} are not as expected. Nothing was changed in them.": "{name} 的设置与预期不符，未作任何更改。",
    "The settings of {name} could not be saved.": "无法保存 {name} 的设置。",
    "{name} could not do it: {detail}": "{name} 无法完成：{detail}",
    "If your assistant takes MCP servers, add this one in its settings. Then close it and open it again.": "如果你的助手支持 MCP 服务器，请在其设置中添加此项，然后关闭并重新打开它。",
    "Settings for your assistant": "用于你的助手的设置",
    "Copy": "复制",
    "Done": "完成",
    "One step left: quit {name} completely, also with a right click on its icon next to the clock if it has one, and open it again.": "还差一步：完全退出 {name}（如果时钟旁有它的图标，也请右键退出），然后重新打开。",
    "One step left: open a chat in {name}, press the hammer and switch on {entry}.": "还差一步：在 {name} 中打开一个对话，点击锤子图标，然后开启 {entry}。",
    "One step left: close your assistant and open it again.": "还差一步：关闭你的助手，然后重新打开。",
    "{name} no longer has the connection in its settings.": "{name} 的设置中已没有此连接。",
    "Connect again": "重新连接",
    "It can read all you have recorded, open or not.": "它可以读取你记录的全部内容，无论是否打开。",
    "It can read this session as it goes, and all you have recorded.": "它可以实时读取本场次，以及你记录的全部内容。",
    "On screen: {lap}": "当前显示：{lap}",
    "Lap {n}": "第 {n} 圈",
    "Write your question…": "写下你的问题…",
    "Your question": "你的问题",
    "Ask": "提问",
    "{name} opens with the question typed, and you send it.": "{name} 打开时会填好问题，由你来发送。",
    "The question is copied for you to paste it in {name}.": "问题会被复制，供你粘贴到 {name}。",
    "The question is copied for you to paste it in your assistant.": "问题会被复制，供你粘贴到你的助手。",
    "{name} is opening with your question. Send it there.": "{name} 正在打开并带有你的问题，请在那里发送。",
    "Your question is copied. Paste it in {name}.": "问题已复制，请粘贴到 {name}。",
    "Your question is copied. Paste it in your assistant.": "问题已复制，请粘贴到你的助手。",
    "Last question: {time}.": "上次提问：{time}。",
    "Change assistant": "更换助手",
    "Where do I lose time?": "我在哪里损失时间？",
    "I have a lap open in LFS Race Engineer. Where do I lose time in it, and what should I do differently?": "我在 LFS Race Engineer 中打开了一圈。我在哪里损失了时间？应该怎么改进？",
    "Compare it with my best": "和我的最快圈比较",
    "Compare the lap I have open in LFS Race Engineer with my best one with the same car and track. What changes between them?": "把我在 LFS Race Engineer 中打开的这一圈，与我用同一辆车在同一赛道上的最快圈比较。两圈有什么不同？",
    "How is the stint going?": "这段连续圈跑得如何？",
    "Look in LFS Race Engineer at the stint of the lap I have open. How do the pace, the tyres and the fuel hold up?": "查看 LFS Race Engineer 中我打开的这一圈所在的连续圈。节奏、轮胎和燃油保持得怎么样？",
    "Where can I improve most?": "我哪里最有提升空间？",
    "Go over everything I have recorded in LFS Race Engineer. Where can I improve most as a driver?": "查看我在 LFS Race Engineer 中记录的全部内容。作为车手，我哪里最有提升空间？",
    "Which corners cost me time?": "哪些弯让我损失时间？",
    "Look in LFS Race Engineer at the laps of my last stint. In which corners do I keep losing time, and why?": "查看 LFS Race Engineer 中我最近一段连续圈。我在哪些弯反复损失时间？为什么？",
    "What should I practise?": "我该练什么？",
    "From what I have recorded in LFS Race Engineer, what should I practise today?": "根据我在 LFS Race Engineer 中记录的内容，我今天该练什么？",
    "How am I doing?": "我跑得怎么样？",
    "Look in LFS Race Engineer at the session I am driving. How am I doing, and what are the drivers around me doing?": "查看 LFS Race Engineer 中我正在跑的这一场。我跑得怎么样？我周围的车手情况如何？",
    "When should I stop?": "我该什么时候进站？",
    "With the live data of LFS Race Engineer, when should I make my pit stop, and what should I change in it?": "根据 LFS Race Engineer 的实时数据，我该什么时候进站？进站时应该做哪些调整？",
    "How fast are the others?": "其他人有多快？",
    "Look in LFS Race Engineer at the pace of the cars ahead of me and behind me in this session. How does it compare with mine?": "查看 LFS Race Engineer 中本场我前后车辆的节奏。和我的相比怎么样？",
    "Connect": "连接",
    "Connected": "已连接",
    "Connecting…": "正在连接…",
    "Share video": "共享视频",
    "Share video and audio": "共享视频和音频",
    "Stop sharing": "停止共享",
    (
        "Enter this code on one trusted device to watch live with any audio you included."
    ): "在一台可信设备上输入此码，即可观看直播并收听已共享的音频。",
    "Video link unavailable. Check the local network and use a new code.": "视频连接不可用。请检查局域网并使用新验证码。",
    (
        "Choose the Live for Speed window. Video stays on this PC until you share it. "
        "Live sessions keep up to three minutes in memory."
    ): "选择 Live for Speed 窗口。共享前视频仅在本机显示。实时场次可在内存中保留最近三分钟的画面。",
    "Show LFS window": "显示 LFS 窗口",
    "Stop video": "停止视频",
    "Share LFS video": "共享 LFS 视频",
    "Stop sharing in the browser before starting another video.": "开始另一段视频前，请先在浏览器中停止共享。",
    "Video code  {code}": "视频验证码  {code}",
    (
        "Open the address above on one device. In the {view} panel on Session, enter the "
        "code and press Connect within five minutes."
    ): "在一台设备上打开上方地址，在“场次”的“{view}”面板中输入验证码，并在五分钟内点击“连接”。",
    "One device paired. To switch devices, stop video and share again.": "已有一台设备配对。要更换设备，请停止视频后重新共享。",
    "If switching windows silences the game, enable “Sound when window is inactive” in the LFS sound options.": "如果切换窗口时游戏静音，请在 LFS 声音选项中启用“Sound when window is inactive”。",
    (
        "Choose whether to include audio, then share LFS video to get a one-use code. "
        "Timing works without a code."
    ): "选择是否包含音频，然后共享 LFS 视频以获取一次性验证码。查看计时无需验证码。",
    "Back 10 seconds": "后退 10 秒",
    "Forward 10 seconds": "前进 10 秒",
    "Resume playback": "继续播放",
    "Pause playback": "暂停播放",
    "Slow motion": "慢动作",
    "Playback position": "播放位置",
    "Delayed": "延时",
    "Playing earlier footage. Return to live to control the LFS camera.": "正在播放之前的画面。请返回实时画面再控制 LFS 镜头。",
    "Live": "实时",
    "Return to live": "返回实时画面",
    "Replay the lead-up to this event for {driver}": "回看 {driver} 在此事件发生前的画面",
    "Focus in LFS": "在 LFS 中显示",
    "Permission needed": "需要授权",
    "To direct from this PC, choose Spectator in Studio with capture stopped and click {button}.": (
        "要在这台电脑上导播，请停止采集，在 Studio 中选择“观众”，然后点击“{button}”。"
    ),
    "To direct from this device, tick {permission} in Studio, click {copy} and open that link here.": (
        "要在此设备上导播，请在 Studio 中勾选“{permission}”，点击“{copy}”，然后在此打开该链接。"
    ),
    "The host can let this device choose the driver and the camera from Studio.": (
        "主机可以在 Studio 中允许此设备选择车手和镜头。"
    ),
    "Window sharing is unavailable. Try Chrome or Edge on the PC running LFS.": "无法共享窗口。请在运行 LFS 的电脑上尝试使用 Chrome 或 Edge。",
    "No window was shared.": "未共享任何窗口。",
    "Choose the LFS window instead of a screen or browser tab.": "请选择 LFS 窗口，不能选择整个屏幕或浏览器标签页。",
    "Video unavailable. Keep LFS open in windowed mode and try again.": "视频不可用。请保持 LFS 以窗口模式运行并重试。",
    "Window sharing ended.": "窗口共享已结束。",
    "Live video only. This browser could not buffer the last three minutes.": "仅可观看直播。此浏览器无法缓存最近三分钟的画面。",
    "That moment has left the buffer. Back to live.": "该时刻已超出缓存范围，已返回实时画面。",
    "LFS did not confirm the change": "LFS 未确认更改",
    "No active alerts": "暂无提醒",
    "Close camera panel": "关闭镜头面板",
    "First timed lap": "首个计时圈",
    "Covering the field": "巡视全场",
    "Battle for P{pos}": "争夺第 {pos} 名",
    "Pit lane": "维修区通道",
    "Allow camera control": "允许控制镜头",
    "Allow next pit stop instructions (F12)": "允许发送下次进站指令 (F12)",
    "Let this engineer manage my pit stops (F12)": "允许此工程师管理我的进站 (F12)",
    (
        "In a relay race, permission pauses in pit lane and during other drivers' turns."
    ): "接力赛中，车辆进入维修区通道或由其他车手驾驶时，权限会暂停。",
    "Driver swap. Your engineer sees public timing only until you return.": "已换手。你接手前，工程师只能看到公开计时。",
    "Driver change": "更换车手",
    "Driver swap · Public timing": "更换车手 · 公开计时",
    "Tick this before you open the page to manage your next stop on this PC. Share the link only with your engineer. Anyone with the link can send instructions to LFS for your next stop.": (
        "如需在这台电脑上管理下次进站，请先勾选此项再打开页面。链接仅可分享给你的工程师。任何持有链接的人均可向 LFS 发送你的下次进站指令。"
    ),
    "One device at a time. Changes go directly to LFS.": "仅限一台设备。更改会直接发送到 LFS。",
    "Copy pit control link": "复制进站控制链接",
    "Check the full tank capacity before converting percentages to litres.": "将百分比换算为升之前，请确认满油容量。",
    "Full tank for {car}: {litres} L": "{car} 满油容量：{litres} L",
    "Copy control link": "复制控制链接",
    "Ticked when you open the page on this PC. To direct from another device, share the control link only with someone you trust. Untick to revoke both.": (
        "在这台电脑上打开页面时会自动勾选。要从其他设备导播，请只将控制链接分享给你信任的人。取消勾选会同时撤销这两种权限。"
    ),
    "To control the camera, enable the Observer page with capture stopped.": (
        "如需控制镜头，请在停止采集后启用观察台页面。"
    ),
    "Ticked when you open the page on this PC. Guests need separate permission.": (
        "在这台电脑上打开页面时会自动勾选。访客需要单独授权。"
    ),
    "Cars": "车辆",
    "Object": "物体",
    "Yellow flag": "黄旗",
    "Blue flag": "蓝旗",
    "Spectate in LFS with InSim enabled and capture stopped.": "请在 LFS 中以观众身份加入，启用 InSim 并停止采集。",
    (
        "Open the interactive camera panel over LFS. Join as a spectator with InSim "
        "enabled. No capture or browser is needed."
    ): "在 LFS 上方打开交互式镜头面板。启用 InSim 后以观众身份加入，无需采集或打开浏览器。",
    "Viewing mode": "观察模式",
    "LFS launch options": "LFS 启动选项",
    "Video and audio": "视频和音频",
    "Local permissions": "本地权限",
    (
        "Enable the Observer page to open it on this PC, share it on your network or "
        "create a private Internet link."
    ): "启用观察台页面后，可在此电脑上打开页面、在局域网内共享，或创建可通过互联网访问的私密链接。",
    "Available when Studio detects you driving in LFS.": "Studio 检测到你正在 LFS 中驾驶时即可使用。",
    "Start capture to enable Race engineer.": "开始采集即可启用“比赛工程师”模式。",
    "Race engineer": "比赛工程师",
    (
        "Public timing and tracking for up to four drivers. Works while driving or "
        "spectating in LFS, without starting a capture."
    ): "提供公开计时，最多可追踪四名车手。无论在 LFS 中驾驶还是观赛均可使用，无需启动采集。",
    (
        "Share your telemetry and optional cockpit video. You can invite your engineer "
        "before you drive."
    ): "共享你的遥测数据，还可以选择共享驾驶舱视频。你可以在驶上赛道前邀请工程师。",
    "Join a session in LFS and enable InSim. No capture is required.": "请在 LFS 中加入场次并启用 InSim。无需采集。",
    "InSim connected": "InSim 已连接",
    "Waiting for drivers on track.": "等待车手上赛道。",
    "Allow access from my local network": "允许从局域网访问",
    (
        "If enabled, anyone on your network can view the page without a password. Windows "
        "may ask for permission."
    ): "启用后，局域网内任何人都可以免密码查看页面。Windows 可能会请求授权。",
    "Open in browser": "在浏览器中打开",
    "Page address": "页面地址",
    "Local network": "局域网",
    "Copied": "已复制",
    "Copy address": "复制地址",
    "Copy addresses": "复制所有地址",
    "No local network address found. The address above works on this computer.": "未找到局域网地址。上方地址可在本机使用。",
    "Inactive": "未启用",
    "Enable the page to follow the session in a browser.": "启用页面即可在浏览器中跟进当前场次。",
    "Enable InSim in LFS for public timing. To share your telemetry, also start capture. Overlay-only mode works too.": "在 LFS 中启用 InSim 即可查看公开计时。要共享自己的遥测数据，还需启动采集，也可以使用仅叠加层模式。",
    "Data paused": "数据已暂停",
    "The browser is showing the last update. Waiting for fresh data.": "浏览器显示的是上次更新的数据，正在等待新数据。",
    "Available": "可用",
    "Not served": "未提供服务",
    "Not available: {error}": "不可用：{error}",
    "It opens on this computer only.": "仅可在本机打开。",
    "On this computer, use {local}": "本机请使用 {local}",
    "Live timing · LFS Race Engineer": "实时计时 · LFS Race Engineer",
    "Classification": "排名",
    "Click to locate · Right-click to mark": "点击定位 · 右键标记",
    "Tap to locate · Hold to mark": "点按定位 · 长按标记",
    "Mark as {side}": "标记为 {side}",
    "Clear {side}": "清除 {side}",
    "Improving laps": "圈速提升中",
    (
        "Cumulative time at the latest split compared with the same point on the reference lap."
    ): "最近计时点的累计用时与参考圈同一位置的对比。",
    "vs pole": "对比杆位",
    "vs PB": "对比个人最佳",
    "Highlights only": "只看精彩事件",
    "No highlights in recent events": "近期没有精彩事件",
    "No events recorded yet": "尚未记录事件",
    "Actions unavailable": "事件不可用",
    "sets the fastest race lap in {time}": "以 {time} 刷新正赛最快圈",
    "takes provisional pole with {time}": "以 {time} 暂居杆位",
    "sets the fastest practice time with {time}": "以 {time} 刷新练习赛最快圈",
    "improves their personal best to {time}": "将个人最佳刷新至 {time}",
    "completes a lap in {time}": "以 {time} 完成一圈",
    "completes S{sector} in {time} s": "以 {time} s 完成 S{sector}",
    "takes the race lead": "升至正赛首位",
    "enters the pit lane": "驶入维修区通道",
    "leaves the pit lane": "驶出维修区通道",
    "records pit stop {number}": "第 {number} 次进站",
    "receives a penalty ({penalty})": "受到处罚（{penalty}）",
    "no longer has a listed penalty ({penalty})": "处罚记录已移除（{penalty}）",
    "makes contact with another car": "与其他车辆发生接触",
    "hits an object": "撞上物体",
    "makes contact with the wall": "擦碰护墙",
    "relative speed {speed} km/h": "相对速度 {speed} km/h",
    "starts repairs in the pits": "开始在维修区维修",
    "finishes a pit stop with repairs": "完成进站维修",
    "retires from the session": "退出本场比赛",
    "goes off course": "驶出赛道",
    "receives a blue flag": "收到蓝旗",
    "is no longer shown a blue flag": "蓝旗解除",
    "is marked by a yellow flag": "被标记黄旗",
    "is no longer marked by a yellow flag": "黄旗标记解除",
    "takes the chequered flag": "冲过终点",
    "takes the chequered flag in P{pos}": "以第 {pos} 名冲过终点",
    "Grid P{pos}": "发车位 P{pos}",
    "Driver tracking": "车手追踪",
    "Mark drivers on the map or in {view} to follow them here.": "在地图上或“{view}”中标记车手，即可在此追踪。",
    "Map": "地图",
    "Drive-through penalty": "罚通过维修区",
    "Stop-go penalty": "罚进站停车",
    "Time penalty {time}": "加罚时间 {time}",
    "Followed on map": "地图跟随中",
    "Car contact": "车辆接触",
    "Object hit": "撞击物体",
    "Wall contact": "擦碰护墙",
    "Light": "轻微",
    "Moderate": "中等",
    "Strong": "严重",
    "Closing speed {speed} km/h": "接近速度 {speed} km/h",
    "Off course": "驶出赛道",
    "Retired": "退赛",
    "front": "前部",
    "rear": "后部",
    "front left": "左前",
    "front right": "右前",
    "rear left": "左后",
    "rear right": "右后",
    "minor bodywork": "轻微车身损伤",
    "major bodywork": "严重车身损伤",
    "Engine damage": "发动机损伤",
    "Severe engine damage": "发动机严重损伤",
    "Oil pressure warning": "机油压力警告",
    "Battery warning": "蓄电池警告",
    "Low fuel": "燃油不足",
    "Full map": "完整地图",
    "Observed driver": "被观察车手",
    "Gap": "差距",
    "Interval": "间隔",
    "Diff.": "差值",
    "Pits": "进站",
    "laps": "圈",
    "Qualifying": "排位赛",
    "Practice": "练习赛",
    "Lap {lap} of {total}": "第 {lap} 圈，共 {total} 圈",
    "Fastest lap {time} · {who}": "最快圈 {time} · {who}",
    "Pole {time} · {who}": "杆位 {time} · {who}",
    "Session best {time} · {who}": "本场最佳 {time} · {who}",
    "live": "实时",
    "Replay": "回放",
    "Paused": "已暂停",
    "Waiting for the session…": "等待场次数据…",
    "Waiting for track or car positions…": "等待赛道或车辆位置…",
    "No signal from the application": "未收到应用信号",
    "TRACK CLEAR": "赛道畅通",
    "YELLOW FLAG": "黄旗",
    "CHEQUERED FLAG": "方格旗",
    "Ahead": "前方",
    "Behind": "后方",
    "Leader": "领跑者",
    "To leader {gap}": "距领跑者 {gap}",
    "Session best": "本场最佳",
    "To session best {gap}": "距本场最佳 {gap}",
    "Finish ≈ {margin} laps": "冲线余量 ≈ {margin} 圈",
    "Performance": "表现",
    "3-lap avg.": "3 圈均值",
    "Front {change}": "前轮 {change}",
    "Rear {change}": "后轮 {change}",
    "Left {change}": "左侧 {change}",
    "Right {change}": "右侧 {change}",
    "Strategy": "策略",
    "Avg. / lap": "平均每圈",
    "Range": "续航",
    "Against the driver's best lap, at this point of the track": "与该车手最快圈在赛道同一位置相比",
    "{change}/lap": "{change}/圈",
    "Previous best": "此前最佳",
    "Sectors (s)": "分段时间 (s)",
    "S{n}": "S{n}",
    "Current lap in bright text, previous lap dimmed": "本圈高亮，上一圈淡显",
    "This lap": "本圈",
    "against the best": "对比最佳",
    "IN THE PITS": "进站中",
    "FINISHED": "已完赛",
    "First place": "第一名",
    "Second place": "第二名",
    "Third place": "第三名",
    "Other cars": "其他车辆",
    "Lapped by leader": "被领跑者套圈",
    # --- the lap fixed as reference (widgets/captures_dock.py) ---
    "Use as the reference lap": "设为参考圈",
    "Stop using it as the reference lap": "取消参考圈",
    "Only a whole lap of a known car and track can be one.": "只有车辆和赛道已知的完整圈才能设为参考圈。",
    "Reference lap for this car and track.": "此车辆和赛道的参考圈。",
    "Lap:": "圈次:",
    "The lap the figures describe.": "以下数据对应的圈次。",
    "Select a lap in the Captures panel.": "请在“采集记录”面板中选择一圈。",
    "ref {value}": "参考 {value}",
    "neutral": "中性",
    "understeer": "转向不足",
    "oversteer": "转向过度",
    "Handling balance": "操控平衡",
    "At the limit": "处于抓地极限",
    (
        "Studio uses the LFS lap time when valid. Otherwise it measures the lap from the recording."
    ): "Studio 优先采用 LFS 提供的有效圈速，否则按采集记录计算。",
    (
        "Highest speed over the ground during the lap. Studio uses the speedometer if "
        "ground speed is unavailable."
    ): "本圈最高对地速度。如果没有对地速度数据，Studio 会采用表显速度。",
    "Percentage of lap time with the throttle at 98 % or more.": "本圈油门达到 98 % 或以上的时间占比。",
    "Percentage of lap time with the brake pedal pressed beyond 2 %.": "本圈刹车踏板超过 2 % 的时间占比。",
    (
        "Percentage of lap time when at least 95 % of the contact patch of any tyre is sliding (SlipFraction ≥ 0.95). Lock-up, wheelspin and lateral slide alerts require additional conditions."
    ): "一圈内，至少有一个轮胎的接地面积中有 95% 或以上在滑动（SlipFraction ≥ 0.95）的时间占比。触发抱死、空转或侧滑提示还需满足其他条件。",
    (
        "Estimated front slip angle minus rear slip angle, using the median from 0.5 g of lateral acceleration in either direction. Studio labels +0.5° and above as understeer, −0.5° and below as oversteer, and the range between them as neutral."
    ): (
        "横向加速度绝对值达到 0.5 g 时，估算前后轴侧偏角之差（前减后），再取中位数。Studio 将 +0.5° 及以上标为转向不足，−0.5° 及以下标为转向过度，两者之间标为中性。"
    ),
    (
        "Seconds with at least one wheel turning too slowly for the car’s speed, from 25 "
        "km/h. Even a partial lock-up counts."
    ): "车速达到 25 km/h 后，至少一个车轮相对车速转动过慢的秒数。部分抱死也计入。",
    (
        "Seconds with at least one wheel spinning too fast for the car’s speed. If "
        "several wheels spin together, the time counts once."
    ): "至少一个车轮相对车速转动过快的秒数。多轮同时空转只计一次。",
    (
        "Seconds with at least one tyre sliding sideways past its grip limit while the "
        "car is travelling at 10.8 km/h or more."
    ): "车速达到 10.8 km/h 或以上时，至少一条轮胎超出抓地极限并发生侧滑的秒数。",
    (
        "The air temperature inside each tyre is averaged over the last two seconds of "
        "the lap. This shows the hottest tyre and its average."
    ): "对每条轮胎在本圈最后两秒内的胎内气温取平均值。此处显示最热的轮胎及其平均温度。",
    (
        "Seconds with at least one front tyre sliding sideways past its grip limit. If "
        "both slide together, the time counts once."
    ): "至少一条前胎超出抓地极限并侧滑的秒数。两条前胎同时侧滑只计一次。",
    (
        "Seconds with at least one rear tyre sliding sideways past its grip limit. If "
        "both slide together, the time counts once."
    ): "至少一条后胎超出抓地极限并侧滑的秒数。两条后胎同时侧滑只计一次。",
    (
        "Lateral acceleration in either direction, in g. The 99th percentile reduces the "
        "effect of isolated spikes."
    ): "左右两个方向的横向加速度幅值，单位为 g。使用第 99 百分位数减小孤立尖峰的影响。",
    (
        "Percentage of lap time with at least 0.5 g of lateral acceleration in either direction."
    ): "本圈任一方向横向加速度达到 0.5 g 或以上的时间占比。",
    (
        "Longitudinal deceleration in g. The 99th percentile reduces the effect of isolated spikes."
    ): "纵向减速度，单位为 g。使用第 99 百分位数减小孤立尖峰的影响。",
    (
        "Each time the brake pedal goes above 2 %. Braking already in progress at the "
        "start of the lap counts once."
    ): "刹车踏板每次从低位超过 2 % 计一次。本圈开始时已在制动也计一次。",
    (
        "Seconds with at least one front wheel locking up at 25 km/h or more. If both "
        "lock together, the time counts once."
    ): "车速达到 25 km/h 或以上时至少一个前轮抱死的秒数。两轮同时抱死只计一次。",
    (
        "Seconds with at least one rear wheel locking up at 25 km/h or more. If both lock "
        "together, the time counts once."
    ): "车速达到 25 km/h 或以上时至少一个后轮抱死的秒数。两轮同时抱死只计一次。",
    (
        "Median percentage of the total braking force delivered by the front tyres when "
        "the brake pedal is pressed beyond 30 %."
    ): "刹车踏板超过 30 % 时，前轮制动力占总制动力的百分比中位数。",
    (
        "Suspension travel in mm at the front wheel that moved the most. The lowest and "
        "highest 0.5 % of readings are excluded."
    ): "前轮中行程范围较大一侧的悬架行程，单位为 mm。剔除最高和最低各 0.5 % 的读数。",
    (
        "Suspension travel in mm at the rear wheel that moved the most. The lowest and "
        "highest 0.5 % of readings are excluded."
    ): "后轮中行程范围较大一侧的悬架行程，单位为 mm。剔除最高和最低各 0.5 % 的读数。",
    (
        "Degrees of body roll per g of lateral acceleration. The median uses corners in "
        "both directions from 0.5 g."
    ): "每 1 g 横向加速度对应的车身侧倾角度。统计左右弯中横向加速度达到 0.5 g 的数据并取中位数。",
    "Highest engine speed recorded during the lap, in revolutions per minute.": "本圈记录的最高发动机转速，单位为转/分。",
    "Share of lap time with both throttle and brake at 2 % or less, at any speed. The coasting channel requires both pedals below 5 % and a speed above 3 m/s.": "一圈内油门和制动开度都不超过 2% 的时间占比，不限车速。滑行通道则要求两者都低于 5%，且车速超过 3 m/s。",
    (
        "Number of changes from one engaged gear to another. Passing through neutral adds "
        "no extra change."
    ): "从一个已接合挡位换到另一个挡位的次数。中途经过空挡不另计。",
    (
        "Fuel level at the start of the lap minus the level at the end, as a percentage "
        "of the full tank."
    ): "本圈开始和结束时的油量之差，以满箱容量的百分比表示。",
    "Locked": "抱死",
    "Wheelspin": "空转",
    "Sliding": "侧滑",
    "Hottest tyre": "最热轮胎",
    "Tyre contact patch slip": "轮胎接地面滑移比例",
    (
        "LFS reports the share of the tyre contact patch that is sliding. A reading of "
        "95% or more counts towards time at the grip limit. Check the three event charts "
        "to see whether a wheel also locked, spun or slid sideways."
    ): "LFS 报告轮胎接地面中发生滑移的比例。达到 95% 或以上即计入处于抓地极限的时间。查看三张事件图，确认是否还发生了抱死、空转或侧滑。",
    "Locked under braking": "制动抱死",
    (
        "Each filled lane marks a wheel braking hard enough to turn too slowly for the "
        "car’s speed. Compare the first affected wheel with the brake pedal trace. "
        "Simultaneous events count once in the lap total."
    ): "填色表示该轮制动时相对车速转动过慢。将最先抱死的车轮与制动踏板曲线对照。多个车轮同时抱死时，单圈汇总只计一次。",
    (
        "A filled lane marks a wheel spinning too fast for the car’s speed. Check when it "
        "starts relative to throttle application and how long it lasts on corner exit."
    ): "填色表示该轮相对车速转动过快。参照踩下油门的时刻，检查出弯时何时开始空转以及持续多久。",
    "Sliding sideways": "横向侧滑",
    (
        "A filled lane marks excessive sideways slip. Compare the front and rear lanes at "
        "the same distance to see which axle starts sliding first."
    ): "填色表示侧滑过大。在同一距离处对比前后轮的色带，判断哪一轴先开始侧滑。",
    "Tyre temperature": "轮胎温度",
    (
        "Air temperature inside the four tyres changes gradually. Compare the left and "
        "right tyres of each axle at the same point. The hottest tyre figure above "
        "averages the last two seconds."
    ): "四条轮胎的胎内气温变化较慢。请在同一位置比较各轴的左右轮。上方的最热轮胎读数为最后两秒的平均值。",
    "Load on each tyre": "各轮载荷",
    (
        "The four plots share a scale. Watch where load moves from the rear wheels to the "
        "front under braking, or between sides in a corner. Read it alongside the grip "
        "and slip traces."
    ): "四张图共用相同刻度。观察制动时载荷从后轮向前轮转移的位置，或弯中载荷在左右轮间的转移。请结合抓地力和滑移曲线解读。",
    "Balance in corners": "弯中平衡",
    "Front sliding": "前轮侧滑",
    "Rear sliding": "后轮侧滑",
    "Peak lateral": "横向加速度峰值",
    "In corners": "弯中时间",
    "Slip angle balance": "前后轴侧偏角差",
    (
        "Estimated front slip angle minus rear slip angle. Positive values mean more slip "
        "at the front. The lap summary uses the median where lateral acceleration reaches "
        "at least 0.5 g in either direction."
    ): "前轮估算侧偏角减去后轮估算侧偏角。正值表示前轮侧偏更大。单圈总结取左右任一方向横向加速度达到 0.5 g 或以上时的中位数。",
    "Measured and theoretical rotation": "实测与理论横摆角速度",
    (
        "Compare the measured and theoretical rates of rotation in the same turn. When "
        "both have the same sign, the line farther from zero represents faster rotation. "
        "The theoretical trace is an estimate based on steering and speed."
    ): "比较同一弯道中的实测与理论横摆角速度。两者同号时，离零越远表示旋转越快。理论曲线根据转角和车速估算。",
    (
        "Compare wheel angle and rotation at the same speed. More steering with little "
        "extra rotation can indicate understeer. Confirm it against front and rear slip."
    ): "在相同车速下比较车轮转角和横摆响应。如果转角增加但横摆响应变化很小，可能存在转向不足。请结合前后轮侧偏确认。",
    "Sideslip of the car": "车身侧偏角",
    (
        "This angle measures how far the direction of travel differs from the direction "
        "the car points. Compare its peaks with steering corrections and rear slip."
    ): "该角度表示车辆行驶方向与车头朝向的偏差。将峰值与转向修正及后轮侧偏进行对照。",
    (
        "Each dot is one sample. Horizontal distance from the centre shows cornering. "
        "Vertical distance shows acceleration or braking. The outline shows the "
        "combinations reached on these laps."
    ): "每个点代表一次采样。距中心的水平距离表示过弯强度，垂直距离表示加速或制动强度。外轮廓表示这些圈次实际达到的组合。",
    "Peak braking": "制动峰值",
    "On the brakes": "制动时间",
    "Brake applications": "制动次数",
    "Front locked": "前轮抱死",
    "Rear locked": "后轮抱死",
    "Front share of braking": "前轮制动力占比",
    (
        "Compare the speed before braking and the minimum in the corner. Use the pedal "
        "trace to separate lifting off the throttle from applying the brakes."
    ): "比较制动前速度和弯内最低速度。结合踏板曲线区分松油门和踩刹车。",
    (
        "Follow the first rise, peak and release. Compare the release with turn-in and "
        "check whether any wheel locks during the same interval."
    ): "观察初次踩下、达到峰值和松开刹车的过程。对照开始转向的时刻，检查同一时间内是否有车轮抱死。",
    "Longitudinal acceleration": "纵向加速度",
    (
        "Negative values mean slowing down and positive values mean speeding up. The peak "
        "braking tile shows the magnitude as a positive number. Compare the trace with "
        "the pedal to distinguish braking from lifting off."
    ): "负值表示减速，正值表示加速。制动峰值卡片以正数显示减速度幅值。请结合踏板曲线区分制动和松油门。",
    "Front share of the braking force": "前轮制动力比例",
    (
        "The measured front braking force is shown as a share of the total. Compare the "
        "straight part of braking with turn-in. The summary uses samples above 30% brake "
        "input."
    ): "显示实测前轮制动力占总制动力的比例。对比直线制动和转向入弯阶段。汇总只使用刹车踏板超过 30% 的采样。",
    "Brake power": "制动功率",
    (
        "Estimated braking power in kW, based on tyre force and speed when the brake "
        "pedal exceeds 5%. Compare peak power and duration at similar entry speeds. This "
        "does not measure brake temperature."
    ): "刹车踏板超过 5% 时，结合轮胎力和车速估算制动功率，单位为 kW。请在相近入弯速度下比较峰值和持续时间。此项无法测出刹车温度。",
    "Front travel used": "前悬架已用行程",
    "Rear travel used": "后悬架已用行程",
    "Roll per g": "每 g 侧倾角",
    "Suspension travel": "悬架行程",
    (
        "Compare each wheel’s compression through the same corner. Repeated flat peaks "
        "can indicate restricted travel. Check damper speed and tyre load before drawing "
        "conclusions."
    ): "比较各轮在同一弯道中的压缩量。多次出现平顶峰值可能是行程受限。请先核对减振器速度和轮胎载荷再判断。",
    "Damper speed": "减振器速度",
    (
        "Positive values indicate compression and negative values rebound. A short spike "
        "at one wheel may coincide with a kerb. Compare with the travel trace at that "
        "distance."
    ): "正值表示压缩，负值表示回弹。单轮短暂尖峰可能与压路肩有关。请对照同一位置的行程曲线。",
    "Roll and pitch of the body": "车身侧倾与俯仰",
    (
        "Roll describes side-to-side lean and pitch describes front-to-rear tilt. Compare "
        "roll with changes of direction and pitch with braking and acceleration."
    ): "侧倾描述车身左右倾斜，俯仰描述前后倾斜。对照变向查看侧倾，对照制动和加速查看俯仰。",
    "Camber to the road": "相对路面的外倾角",
    (
        "This is the angle of each wheel relative to the road as the car moves. Compare "
        "the outside wheels under similar load in left and right turns."
    ): "车辆行驶时各车轮相对路面的角度。比较左右弯中载荷相近的外侧车轮。",
    "Highest revs": "最高转速",
    "At full throttle": "全油门时间",
    "On neither pedal": "油刹均松开",
    "Gear changes": "换挡次数",
    "Fuel used": "燃油消耗",
    (
        "Read speed from the exit of a corner to the next braking point. Compare with "
        "throttle, revs and gear to see where the speed difference starts."
    ): "查看从出弯到下个制动点的速度变化。结合油门、转速和挡位，找出速度差从何处开始。",
    "Revs": "转速",
    (
        "Compare the revs before and after each shift. Check the gear trace to "
        "distinguish a shift from a lift or a change in wheelspin."
    ): "比较每次换挡前后的转速。请结合挡位曲线区分换挡、松油门与车轮空转程度的变化。",
    (
        "Each step is a gear change. Zero is neutral and −1 is reverse. Compare the shift "
        "positions with speed and revs on both laps."
    ): "每个台阶代表一次换挡。0 是空挡，−1 是倒挡。结合两圈的车速和转速比较换挡位置。",
    (
        "Compare the first application and the point where you reach full throttle. Check "
        "wheelspin alongside the throttle trace on corner exit."
    ): "比较开始给油与达到全油门的位置。出弯时结合油门曲线查看车轮空转。",
    # --- what an export says of itself (studio/export.py) ---
    "telemetry export": "遥测导出",
    "Title: {title}": "标题：{title}",
    "Content: {content}": "内容：{content}",
    "Car: {car}": "车辆：{car}",
    "Track: {track}": "赛道：{track}",
    "Laps:": "圈次:",
    "Columns:": "列:",
    "Notes:": "备注:",
    "lap": "圈",
    "name of the lap, as listed above": "上方列出的圈次名称",
    "reference lap": "参考圈",
    "lap time {time}": "圈速 {time}",
    "starts from the grid": "从发车格起步",
    "not a complete lap": "非完整圈",
    "whole lap": "完整圈",
    "from {lo} to {hi} {unit}": "从 {lo} 到 {hi} {unit}",
    "X axis: distance on the lap in metres, 0 at the finish line": "X 轴：单圈距离，单位为米，终点线处为 0",
    "X axis: time in seconds from the first sample of the file": "X 轴：自文件首个采样点起的秒数",
    "position on the lap, metres from the finish line": "单圈位置，距终点线的米数",
    "seconds from the first sample of the file": "自文件首个采样点起的秒数",
    "where the step of {step} m starts on the lap, metres from the finish line": "本圈每个 {step} m 区间起点到终点线的距离，以米计",
    "Lap clock [s]": "单圈计时 [s]",
    "seconds since the finish line when the car enters the step": "车辆进入区间时距上次通过终点线的秒数",
    (
        "time lost (+) or gained (-) to the reference lap up to this position; where it "
        "rises the lap is losing time, where it falls it is gaining"
    ): "截至当前位置相对参考圈损失（+）或节省（−）的时间。曲线上升表示损失时间，下降表示追回时间",
    "1 = yes, 0 = no": "1 = 是，0 = 否",
    "(capture column: {column})": "（采集列：{column}）",
    "(capture column: {column}, stored in {unit})": "（采集列：{column}，存储单位为 {unit}）",
    "every sample of the stretch in view, one row per sample and lap": "可见路段的所有采样点，每圈每个采样点占一行",
    "every sample of the laps as a point, one row per sample and lap": "将各圈所有采样点显示为散点，每圈每个采样点占一行",
    "the mean of each channel over the lap, one row per lap": "各通道的单圈均值，每圈一行",
    "the value of each channel at {where}, one row per lap": "各通道在 {where} 处的值，每圈一行",
    (
        "one row for every {step} m of each lap: the mean of each channel over the step, "
        "the lap clock and the time lost or gained to the reference lap"
    ): "每圈每 {step} m 一行，包含区间内各通道的平均值、单圈计时以及相对参考圈损失或节省的时间",
    (
        "A yes/no column is 1 when it was on at any moment of the step; a gear is the one "
        "engaged at the end of the step."
    ): "开关量在区间内任意时刻开启过即记为 1，挡位以区间结束时为准。",
    (
        "Values are in the units shown, not in those of the capture file; the capture "
        "column of each is named above."
    ): "数值使用界面所示单位，可能与采集文件中的单位不同。各项对应的采集列名见上方。",
    "FL, FR, RL, RR: front left, front right, rear left and rear right wheel.": "FL、FR、RL、RR 分别代表左前轮、右前轮、左后轮和右后轮。",
    "An empty cell is a sample without that value.": "空白单元格表示该采样点缺少此值。",
    (
        "The reference lap is the first lap of the selection; deltas are measured against it."
    ): "所选第一圈为参考圈，差值均以此圈为基准。",
    (
        "A graph of one channel draws each lap in its colour; a graph shared by several "
        "channels gives each channel a colour and each lap a line style."
    ): "单通道图以颜色区分圈次。多通道图以颜色区分通道，以线型区分圈次。",
    "Dotted vertical lines: the splits of LFS.": "竖向虚线表示 LFS 计时点。",
    "Strips: one lane per lap, in the colour of the lap, filled where it is on.": "色带每圈一条，使用该圈颜色，在状态开启的区间填色。",
    "above zero the lap is behind the reference lap, below zero ahead": "零以上表示落后参考圈，零以下表示领先参考圈",
    "{n} (copy)": "{n}（副本）",
    "Failed to save: {err}": "保存失败：{err}",
    "Telemetry channels": "遥测通道",
    "Export": "导出",
    "PNG image (*.png)": "PNG 图片 (*.png)",
    "Exported ‘{title}’ to {path}.": "已将“{title}”导出至 {path}。",
    "Could not write {path}.": "无法写入 {path}。",
    "CSV file (*.csv)": "CSV 文件 (*.csv)",
    "New graph": "新建曲线图",
    "New bars": "新建条形图",
    "Loading {n} of {total} lap(s)…": "正在载入第 {n} 圈，共 {total} 圈…",
    "Failed to load {name}: {error}": "无法载入 {name}：{error}",
    "{n} lap(s)": "{n} 圈",
    "{n} of {total} lap(s) loaded": "已载入 {n} / {total} 圈",
    "Throttle + Brake": "油门与制动",
    "Steering": "转向",
    "Speed": "速度",
    "Clutch": "离合器",
    "Tyres": "轮胎",
    "Suspension": "悬架",
    "Damper velocity (4 wheels)": "减振器速度（四轮）",
    "Brakes": "刹车",
    "Brake pedal": "刹车踏板",
    "G-G diagram": "G-G 图",
    "Engine": "发动机",
    "RPM": "RPM",
    "Gear": "挡位",
    "Throttle": "油门",
    "normalized 0–1": "归一化 0–1",
    "(mixed)": "（混合）",
    "Δt vs ref [s]": "Δt 对比参考圈 [s]",
    "theoretical best (best sectors)": "理论最佳（最佳分段组合）",
    "Distance [m]": "距离 [m]",
    "Time [s]": "时间 [s]",
    (
        "Lap colours apply to lanes with a single channel. Lanes shared by several "
        "channels use one colour per channel and the line style shown here for each lap."
    ): "单通道图按圈次着色。多通道共用的图按通道着色，并用此处所示的线型区分圈次。",
    " (ref)": " （参考）",
    # --- Dampers tab -------------------------------------------------------
    "<i>no data</i>": "<i>无数据</i>",
    "Rebound": "回弹",
    "Bump": "压缩",
    "Mean ({unit})": "平均值（{unit}）",
    "% of samples": "采样占比 %",
    "damper speed ({unit})": "减振器速度（{unit}）",
    "high rebound": "高速回弹",
    "low": "低速",
    "high bump": "高速压缩",
    "Low-speed boundary: ": "低速分界值： ",
    "No lap loaded.": "未载入圈次。",
    "Loading {name}…": "正在载入 {name}…",
    "{name} — missing damper data for: {wheels}": "{name} 缺少以下车轮的减振器数据：{wheels}",
    "B could not be loaded: {name} ({error})": "无法载入 B：{name}（{error}）",
    # --- Sectors tab -------------------------------------------------------
    "InSim splits": "InSim 计时点",
    "{secs} sectors ({src})": "{secs} 个计时段（{src}）",
    "Not counted for the best sectors (not flying laps): {laps}": "非飞驰圈，不参与最佳分段统计：{laps}",
    "Not shown (no complete set of sector times): {laps}": "未显示的圈次（分段时间不完整）：{laps}",
    "Select two or more laps to see where each one loses time.": "选择至少两圈，查看各圈在何处损失时间。",
    "No laps selected.": "未选择任何圈次。",
    "Sectors unavailable (no usable distance/time data).": "无法分段（缺少可用的距离或时间数据）。",
    "sum of the best sectors": "各段最佳用时之和",
    "Time to find": "可提升时间",
    "Best S{n}": "S{n} 最佳",
    "Lap time": "圈速",
    "{name}: not a flying lap, its sectors do not count for the best": "{name} 不是飞驰圈，其分段成绩不参与最佳统计",
    "Time lost to the best of each sector ({unit})": "相对各段最佳成绩损失的时间（{unit}）",
    "outline: a lap that does not count for the best": "空心轮廓表示该圈不参与最佳统计",
    "best": "最佳",
    # --- Stint tab ---------------------------------------------------------
    "… and {n} more lap(s) that could not be loaded.": "…另有 {n} 圈无法载入。",
    "Loading {n} lap(s)…": "正在载入 {n} 圈…",
    "Laps": "圈数",
    "Mean lap": "平均圈速",
    "over {n} lap(s)": "共 {n} 圈",
    "Theoretical best": "理论最佳",
    "Counts all loaded laps, including those left out of the averages.": "统计全部已载入的圈次，包括不计入平均值的圈次。",
    "Your fastest valid lap. The number after L identifies the lap.": "最快有效圈。L 后的数字表示圈次。",
    (
        "Average time of your valid flying laps. It excludes standing starts, incomplete "
        "laps and laps into and out of the pits."
    ): "有效飞驰圈的平均用时。排除静止起步圈、不完整圈及进出站圈。",
    (
        "The standard deviation measures how much your lap times vary around the average. "
        "A smaller value means a steadier pace."
    ): "标准差衡量圈速偏离平均值的程度。数值越小，节奏越稳定。",
    "Adds up your fastest valid sectors, even if you set them on different laps.": "将各段最快有效时间相加，可来自不同圈次。",
    (
        "Estimates how your lap time changes each lap. Positive values mean you are "
        "getting slower and negative values mean you are getting faster."
    ): "估算圈速每圈的变化。正值表示变慢，负值表示变快。",
    (
        "Average percentage of a full tank used per valid lap. Laps with a refuelling "
        "stop are excluded."
    ): "有效圈每圈平均油耗，占满箱容量的百分比。不计入有进站加油的圈次。",
    (
        "Estimates how many more laps you could drive at your average consumption, using "
        "the last fuel reading from a valid lap."
    ): "根据最后一个有效圈的末次油量读数和平均油耗，估算还能跑多少圈。",
    (
        "Highest speed recorded across all displayed laps. The number after L identifies the lap."
    ): "所有显示圈次中的最高车速。L 后的数字表示圈次。",
    "Acceleration or braking, whichever is stronger, in g. The 99th percentile reduces the effect of isolated spikes.": "加速或制动中较强的一个，单位为 g。使用第 99 百分位数减小孤立尖峰的影响。",
    "Fastest valid time in sector {n}. The number after L identifies the lap.": "第 {n} 计时段的最快有效用时。L 后的数字表示圈次。",
    (
        "Each point shows the percentage of fuel left in the tank at the end of that lap."
    ): "各点表示该圈结束时油箱内的剩余燃油百分比。",
    (
        "Each bar shows the percentage of a full tank used on that lap. Laps with a "
        "refuelling stop have no bar."
    ): "各柱表示该圈油耗占满箱容量的百分比。进站加油圈不显示柱形。",
    (
        "Each line shows the last recorded air temperature inside one tyre on each lap."
    ): "每条线表示一条轮胎在每圈最后一次记录的胎内气温。",
    (
        "Highest vertical force on each wheel per lap. A peak can coincide with a bump or "
        "a kerb strike."
    ): "各轮每圈的最大垂直力。峰值可能出现在颠簸或压路肩时。",
    (
        "About 5% of each wheel’s readings exceed this level of grip use on a lap. The "
        "line at 1.0 marks the estimated limit."
    ): "每圈约有 5% 的车轮采样值高于此抓地力利用率。1.0 处的线表示估算极限。",
    "The grip each tyre kept in hand on average over the lap: the share of its contact patch that did not slide, as LFS reports it. A tyre that was worked harder reads lower.": "每条轮胎在整圈中平均剩余的抓地力：接地面中没有滑动的部分所占的比例，取自 LFS 报告的数据。轮胎负荷越大，数值越低。",
    (
        "Shows how fast each damper moves during a lap. The root mean square (RMS) gives "
        "more weight to fast movements."
    ): "显示每个减振器在一圈内的运动速度。均方根（RMS）对快速运动赋予更大权重。",
    (
        "Each bar compares a sector time with the fastest valid time for that sector. "
        "Outlines mark laps that cannot set a best time."
    ): "各柱将该段用时与本段最快有效成绩对比。空心轮廓表示该圈不能刷新最佳成绩。",
    (
        "Bars show the share of moving samples in rebound (left) and compression (right) "
        "at each damper speed. Low speeds fall between the dashed lines and high speeds "
        "outside them."
    ): "各柱表示减振器在各速度下回弹（左）和压缩（右）的采样占比，仅统计运动中的采样。虚线之间为低速，外侧为高速。",
    "Consistency": "稳定性",
    "standard deviation": "标准差",
    "Pace trend": "节奏趋势",
    "Fuel per lap": "单圈油耗",
    "{total:.2f} % used in all": "共消耗 {total:.2f} %",
    "Fuel left": "剩余燃油",
    "{laps:.1f} laps": "{laps:.1f} 圈",
    "{pct:.1f} % in the tank": "油箱剩余 {pct:.1f} %",
    "Top speed": "最高速度",
    "Peak lateral g": "横向 g 峰值",
    "Peak longitudinal g": "纵向 g 峰值",
    "Not in the averages (standing start): {laps}": "不计入平均值（静止起步）：{laps}",
    "Not in the averages (standing start, pit stop or incomplete lap): {laps}": "不计入平均值（静止起步、进站或不完整圈）：{laps}",
    "Pit stop in: {laps}": "进站圈：{laps}",
    "Wheels:": "车轮:",
    "Lap times": "各圈用时",
    "Fuel left at the end of the lap": "圈末剩余燃油",
    "Fuel used per lap": "每圈燃油消耗",
    "Tyre temp end-of-lap": "圈末胎温",
    "Peak vertical load (suspension)": "垂直载荷峰值（悬架）",
    "Friction use p95 (circle saturation)": "摩擦利用率 P95（摩擦圆饱和度）",
    "Grip index (per wheel)": "抓地力指数（各轮）",
    "Damper work — RMS shaft speed": "减振器工作强度 · 活塞杆速度均方根",
    "Stint build failed: {error}": "无法生成连续圈分析：{error}",
    "PIT": "进站",
    "remaining @ end": "圈末剩余",
    # --- Capture bar, capture settings and capture log ---------------------
    "● CAPTURE": "● 采集",
    "■ STOP": "■ 停止",
    (
        "Start a capture with the stored settings. While one runs, the same button stops it."
    ): "按已保存的设置开始采集。采集中再次点击此按钮即可停止。",
    (
        "Link to LFS. Grey: LFS is not running. Amber: something is missing, and the text "
        "says what. Green: connected. Red: a capture is recording."
    ): "LFS 连接状态。灰色表示 LFS 未运行，琥珀色表示有缺项并附文字说明，绿色表示已连接，红色表示正在记录。",
    "Settings…": "设置…",
    "Capture settings…": "采集设置…",
    "Capture settings": "采集设置",
    "Capture log": "采集日志",
    "Share with other programs": "与其他程序共享",
    (
        "LFS sends its telemetry to one port only. To use another program at the same "
        "time, the capture passes on what it receives while it runs: LFS must send to the "
        "two ports above, not to the other program's."
    ): "LFS 的每路遥测数据只能发往一个端口。要同时使用其他程序，采集期间可转发收到的数据。请让 LFS 发往上方两个端口，不要直接发往其他程序的端口。",
    "Crew Chief": "Crew Chief",
    "SimHub": "SimHub",
    "When a capture starts, open Crew Chief with LFS chosen and send it a copy of OutSim. If it is already open, it is left alone. While LFS runs on this PC, no port or cfg.txt change is needed.": "开始采集时打开 Crew Chief 并选定 LFS，同时向它发送一份 OutSim 数据。如果它已经打开，则保持不变。LFS 在本机运行时，无需更改端口或 cfg.txt。",
    "Studio will open Crew Chief with LFS chosen when you start a capture. Save these settings and the Crew Chief tab appears: there you choose what it tells you and whether it starts talking by itself.": "开始采集时，Studio 会打开 Crew Chief 并选定 LFS。保存这些设置后会出现 Crew Chief 标签页，可在其中选择播报内容以及是否自动开始播报。",
    "Start talking at once": "打开后立即播报",
    "Open minimized": "以最小化方式打开",
    "Cars alongside (spotter)": "旁边的车辆（Spotter）",
    "Gaps to other cars": "与其他车辆的差距",
    "Yellow flags": "黄旗",
    "Blue flags": "蓝旗",
    "Tyre temperatures": "轮胎温度",
    "Metric units": "公制单位",
    "Temperatures in Fahrenheit": "温度使用华氏度",
    "Messages with swear words": "含粗口的播报",
    "Gap to the car ahead": "与前车的差距",
    "Gap to the car behind": "与后车的差距",
    "Lap times in the race": "正赛圈速",
    "Lap times in practice and qualifying": "练习赛和排位赛圈速",
    "Sector times in the race": "正赛分段时间",
    "When you overtake": "超越对手时",
    "When you are overtaken": "被对手超越时",
    "Encouragement": "鼓励",
    "The settings most used with LFS. Volume, voices, buttons and speech recognition are in the window of Crew Chief.": "LFS 最常用的设置。音量、语音、按键和语音识别请在 Crew Chief 窗口中设置。",
    "Open Crew Chief": "打开 Crew Chief",
    "Otherwise it waits until you press the start button in its window.": "否则，需要在其窗口中按下启动按钮后才会播报。",
    "When it opens": "打开时",
    "What it tells you": "播报内容",
    "Units and language": "单位与用语",
    "Discard changes": "放弃更改",
    "How often it talks": "播报频率",
    "0 is never and 10 is as often as possible.": "0 表示从不，10 表示尽可能频繁。",
    "Saving…": "正在保存…",
    "Crew Chief is in the notification area, next to the Windows clock.": "Crew Chief 位于通知区域，在 Windows 时钟旁边。",
    "Opening Crew Chief…": "正在打开 Crew Chief…",
    "Saved. Crew Chief is opening again.": "已保存。正在重新打开 Crew Chief。",
    "Saved. Crew Chief will use the new settings when it opens.": "已保存。Crew Chief 下次打开时将使用新设置。",
    "The settings were not saved. Close Crew Chief and try again.": "设置未保存。请关闭 Crew Chief 后重试。",
    "Crew Chief could not be opened.": "无法打开 Crew Chief。",
    "Open Crew Chief once. It creates its settings the first time, and then they appear here.": "请先打开一次 Crew Chief。它会在首次运行时创建设置，随后这些设置会显示在这里。",
    "The settings of Crew Chief cannot be read.": "无法读取 Crew Chief 的设置。",
    "Crew Chief is closed. It opens when you start a capture.": "Crew Chief 已关闭。开始采集时会打开。",
    "Crew Chief is open. The capture sends it a copy of OutSim.": "Crew Chief 已打开。采集正在向它发送一份 OutSim 数据。",
    "Crew Chief is open. It gets a copy of OutSim while a capture runs.": "Crew Chief 已打开。采集期间它会收到一份 OutSim 数据。",
    "Show its window": "显示其窗口",
    "Save and restart Crew Chief": "保存并重启 Crew Chief",
    "If it restarts in mid-race, Crew Chief loses count of the laps. You can leave it for after the race.": "如果在比赛途中重启，Crew Chief 会数错圈数。你可以等比赛结束后再保存。",
    "Get Crew Chief": "获取 Crew Chief",
    "Choose CrewChiefV4.exe": "选择 CrewChiefV4.exe",
    "Studio does not find Crew Chief on this PC. Download it or, if you already have it, choose its CrewChiefV4.exe.": "Studio 在本机找不到 Crew Chief。请获取它；如果已有，请选择其 CrewChiefV4.exe。",
    "Choose the local CrewChiefV4.exe file.": "请选择本机的 CrewChiefV4.exe 文件。",
    (
        "Send a copy of OutSim to port {outsim} and of OutGauge to port {outgauge}, where "
        "SimHub listens. Do not let SimHub configure LFS: it would make LFS send to "
        "SimHub alone."
    ): (
        "将 OutSim 和 OutGauge 数据副本分别发送至 SimHub 监听的端口 {outsim} 和 {outgauge}。请勿让 SimHub 配置 "
        "LFS，否则 LFS 只会将数据发送到 SimHub。"
    ),
    "e.g. 4445, 192.168.1.20:30000": "例如 4445, 192.168.1.20:30000",
    "e.g. 4444": "例如 4444",
    "Also send OutSim to:": "同时将 OutSim 发送到:",
    "Also send OutGauge to:": "同时将 OutGauge 发送到:",
    (
        "The capture now listens on OutSim port {outsim} and OutGauge port {outgauge}. Save "
        "these settings, then update cfg.txt in Configure LFS… automatically on Windows or "
        "manually."
    ): (
        "采集将监听 OutSim 端口 {outsim} 和 OutGauge 端口 {outgauge}。保存设置后打开“配置 LFS…”，即可在 Windows "
        "上自动更新 cfg.txt，也可以手动更新。"
    ),
    (
        '"{text}" is not an address: write a port (30000) or a host and a port '
        "(192.168.1.20:30000), separated by commas."
    ): "“{text}”不是有效地址。请输入端口（30000）或主机与端口（192.168.1.20:30000）。多个地址用英文逗号分隔。",
    "Choose different UDP ports for OutSim and OutGauge.": "请为 OutSim 和 OutGauge 选择不同的 UDP 端口。",
    (
        "{target} is a port of this capture: another program cannot listen on it too. "
        "Give the capture another port."
    ): "{target} 是本次采集使用的端口，其他程序无法同时监听。请为采集指定其他端口。",
    "File name, InSim address and the OutSim and OutGauge ports of the capture.": "文件名、InSim 地址和采集使用的 OutSim 与 OutGauge 端口。",
    "inside view": "车内视角",
    "outside view · switch to cockpit for OutSim (press V in LFS)": "车外视角 · 使用 OutSim 请切换至驾驶舱（在 LFS 中按 V）",
    "LFS is not running": "LFS 未运行",
    "LFS is running, but InSim is closed: type /insim {port} in LFS": "LFS 正在运行，但未启用 InSim。请在 LFS 中输入 /insim {port}",
    "Cannot reach LFS InSim on {host}:{port}: type /insim {port} in LFS": "无法连接到 {host}:{port} 上的 LFS InSim。请在 LFS 中输入 /insim {port}",
    "{host}:{port} takes the connection but does not answer as LFS InSim": "{host}:{port} 已接受连接，但未按 LFS InSim 协议响应",
    "LFS {version} speaks InSim {insim}; this program needs InSim {needed}": "LFS {version} 使用 InSim {insim}，本程序需要 InSim {needed}",
    "Looking for LFS…": "正在查找 LFS…",
    "{n} samples": "{n} 个采样点",
    "These settings apply to the next capture. You can start capture before leaving the pits. Recording begins above 3 m/s (10.8 km/h). Studio saves each lap in its own file, including partial laps at the start and end, in the folder of its circuit, its car and its stint. Overlay-only mode saves no CSV files.": (
        "这些设置将用于下次采集。可在出站前启动采集，车速超过 3 m/s（10.8 km/h）后开始记录。Studio 将每一圈（包括起止处的不完整圈）保存为单独的文件，放入其赛道、车辆和连续圈对应的文件夹。仅叠加层模式不保存 CSV 文件。"
    ),
    (
        "TCP port for InSim. Save your changes, then open Configure LFS… to start LFS with "
        "InSim on Windows or copy the /insim command."
    ): "InSim 的 TCP 端口。保存更改并打开“配置 LFS…”，即可在 Windows 上启用 InSim 并启动 LFS，也可以复制 /insim 命令。",
    "Filename stem:": "文件名前缀:",
    "InSim host:": "InSim 主机:",
    "InSim port:": "InSim 端口:",
    "OutSim port:": "OutSim 端口:",
    "OutGauge port:": "OutGauge 端口:",
    "Overlay only (no CSV recording)": "仅叠加层（不记录 CSV）",
    (
        "When enabled, the connection to LFS still drives the Overlay tab in real time, "
        "but no telemetry is buffered in memory and no per-lap or aggregate CSV is "
        "written to the workspace. Uncheck to record stints as usual."
    ): "启用后，“叠加层”标签页仍通过 LFS 连接实时更新，但不在内存中缓存遥测数据，也不在工作区写入单圈或汇总 CSV。取消勾选可正常记录连续圈。",
    "Capture": "采集",
    "LFS InSim status: idle": "LFS InSim 状态：空闲",
    "Idle.": "空闲。",
    "Start failed: {error}": "启动失败：{error}",
    "LFS InSim status: connected": "LFS InSim 状态：已连接",
    "LFS InSim status: connection lost, reconnecting": "LFS InSim 状态：连接中断，正在重连",
    "LFS InSim status: waiting for connection": "LFS InSim 状态：等待连接",
    " (+ out-lap)": " （另含出站圈）",
    "Laps recorded: {n}{out_tag}": "已记录圈数：{n}{out_tag}",
    "Stopping…": "正在停止…",
    " — connection to LFS lost, reconnecting": " — LFS 连接中断，正在重连",
    " — waiting for LFS InSim": " — 等待 LFS InSim",
    " — waiting for car to move": " — 等待车辆起步",
    "● Overlay only, nothing is recorded{state}": "● 仅叠加层，不记录数据{state}",
    "● Recording → {file}{state}": "● 正在记录 → {file}{state}",
    "✖ Capture error: {error}": "✖ 采集错误：{error}",
    "✖ Capture failed (code={code}): {error}": "✖ 采集失败（代码={code}）：{error}",
    "✖ Capture failed (code={code}). See View → Capture log.": "✖ 采集失败（代码={code}）。请查看“视图 → 采集日志”。",
    "■ Overlay stopped.": "■ 叠加层已停止。",
    "■ Finished (code={code}) → {file}": "■ 已结束（代码={code}）→ {file}",
    "Dampers": "减振器",
    "Sectors": "计时段",
    "Stint": "连续圈",
    "Overlay": "叠加层",
    # --- Overlay tab -------------------------------------------------------
    (
        "Choose a name to preview and adjust a layer. Tick its box to show it over the game."
    ): "点击名称预览和调整图层。勾选复选框即可显示在游戏上方。",
    "Show {layer}": "显示{layer}",
    "Preview with sample data": "使用示例数据预览",
    "Background opacity": "背景不透明度",
    "Circuit image unavailable. Click to retry.": "赛道底图不可用，点击重试。",
    "Original size": "原始尺寸",
    "Display and VR": "显示与 VR",
    "Lock-up": "抱死",
    "Lateral slide": "侧滑",
    "Green": "绿色",
    "Yellow": "黄色",
    "Orange": "橙色",
    "Red": "红色",
    "Unloaded tyre or no reading": "轮胎无载荷或无读数",
    (
        "Drag a layer to move it. Drag its lower right corner to resize it. Changes are "
        "saved automatically."
    ): "拖动图层调整位置，拖动右下角调整大小。更改会自动保存。",
    "Race": "正赛",
    "Radar": "雷达",
    "Track traffic": "赛道车流",
    "Race circle": "比赛环形图",
    "Grip trend": "抓地力趋势",
    "Air by sector °C": "各计时段胎内气温 °C",
    "The grip each tyre kept in hand over your last ten whole laps: the higher, the more. The thick line is the mean of the four tyres and the thin ones are each tyre in its colour. The trend is how much grip you gain or lose with each lap.": "最近十个完整单圈中每条轮胎剩余的抓地力：越高剩余越多。粗线为四条轮胎的平均值，细线为各条轮胎，各用自己的颜色。趋势表示每圈抓地力增加或减少了多少。",
    "The lap as a circle, with every car where it is on the track, in the colours they have on the map. The finish line is at the top and the cars go round clockwise. A car in the pit lane is inside the circle. Use it to judge where you would rejoin after a pit stop.": "把一圈画成圆环，每辆车都在其赛道位置上，颜色与地图一致。终点线在顶部，车辆顺时针行驶。维修区通道内的车辆画在圆环内侧。可用来估计进站后会从哪里回到赛道。",
    "Change the map zoom": "调整地图缩放",
    (
        "Arrows point where each car is facing. A P marks cars in the pit lane. "
        "To zoom, click the magnifier on the layer over the game. "
        "The closer map follows your car."
    ): (
        "箭头指示车头朝向，P 表示车辆位于维修区通道。"
        "要缩放地图，请点击游戏上方图层中的放大镜。放大后的地图会跟随你的车。"
    ),
    "The road turns under your car, with the theoretical line on it. When the line is not under the car, a lamp lights up on the side where it is. The figures are the share of this lap and of the last one that you drove on it. To zoom, click the magnifier on the layer over the game.": "赛道在你的车下转动，上面画有理论走线。走线不在车下时，走线所在一侧的指示灯点亮。数字是本圈和上一圈行驶在走线上的比例。要缩放，请点击游戏上方图层中的放大镜。",
    "Your car": "你的车",
    "Has lapped you": "已套你圈",
    "You have lapped": "已被你套圈",
    "Up to three cars ahead and three behind, on a strip of road and in the colors they have on the map. The closest are next to yours. Distances follow the track, including lapped cars.": "前后各显示最多三辆车，画在一段赛道上，颜色与地图一致。距离最近的排在你的车旁边。距离沿赛道计算，包含被套圈车辆。",
    "Waiting for InSim": "等待 InSim",
    "Track reference unavailable": "无赛道参考数据",
    "Track position unavailable": "无赛道位置数据",
    "Partial data": "部分数据",
    "No other cars on track": "赛道上没有其他车辆",
    "Speed delta lights": "速度差灯",
    "Speed delta dial": "速度差表",
    "Shift lights": "换挡灯",
    "Rev counter": "转速表",
    "Speedometer": "车速表",
    "Fuel %": "油量 %",
    "Laps of fuel": "燃油续航圈数",
    "Grip": "抓地力",
    "Flags": "旗号",
    "Time gained or lost against your best lap, at this point of the track. From the middle, green lamps light up to the left as you gain and red ones to the right as you lose.": "与个人最快圈在赛道同一位置相比，节省或损失的时间。从中间起，领先时绿灯向左依次点亮，落后时红灯向右依次点亮。",
    "Time gained or lost against your best lap, at this point of the track. The needle is upright while you are level.": "与个人最快圈在赛道同一位置相比，节省或损失的时间。没有差距时指针竖直向上。",
    "Your speed now against your best lap at this point. From the middle, green lamps light up to the right if you are faster and red ones to the left if you are slower.": "当前车速与个人最快圈同一位置车速的对比。从中间起，更快时绿灯向右依次点亮，更慢时红灯向左依次点亮。",
    "Your speed now against your best lap at this point. The needle is upright while you are level.": "当前车速与个人最快圈同一位置车速的对比。没有差距时指针竖直向上。",
    "Position, lap, lap times, gaps and the standings": "名次、圈次、圈速、差距和排名表",
    "Seconds and metres to the car ahead of you in the standings": "与排名前一位车手的时间差和距离（秒、米）",
    "Seconds and metres to the car behind you in the standings": "与排名后一位车手的时间差和距离（秒、米）",
    "Your last ten whole laps as a line: the higher, the faster. In a race it also shows the car ahead of you in the standings and the one behind. The trend is how much slower or faster you get with each lap.": "以折线显示最近十个完整单圈：越高越快。正赛时还会显示排名在你前一位和后一位的车辆。趋势表示每圈慢了或快了多少。",
    "The gear, as one big digit": "以大号数字显示挡位",
    "Lamps light up one by one as the revs rise, as on the wheel of a single-seater. The two orange ones at the end flash close to your rev limit: time to change up.": "随着转速升高，指示灯逐个点亮，如同单座赛车的方向盘。末端两个橙灯在接近转速上限时闪烁，提示升挡。",
    "Engine speed on a round dial with a needle, as in the car, and as a figure. Red starts where the orange shift lights begin to flash.": "用带指针的圆形表盘显示发动机转速，如同车内仪表，并附数字。红色的起点就是橙色换挡灯开始闪烁的位置。",
    "Pedals and steering": "踏板与转向",
    "Clutch, brake and throttle fill up as you press them. The steering wheel shows the angle of the front wheels, and its drawing turns four times as far so that you see small corrections.": "离合器、制动和油门随踩踏深度填充。方向盘显示前轮转角，图形的转动幅度为其四倍，便于看清细微修正。",
    "Speed in km/h": "车速，单位为 km/h",
    "Speed in km/h on a round dial with a needle, as in the car, and as a figure": "用带指针的圆形表盘显示车速（km/h），如同车内仪表，并附数字",
    "Fuel left in the tank": "油箱中的剩余燃油",
    "Beside the pump, the laps the fuel lasts. In a race, beside the chequered flag, the laps of fuel left over at the finish.": "油泵图标旁是剩余燃油可跑的圈数。正赛时，方格旗旁是冲线时剩余燃油可跑的圈数。",
    "Each tyre empties as it loses grip. It lights up with a sign when it locks, spins or slides.": "每条轮胎随抓地力下降而变空；抱死、空转或侧滑时会亮起并显示相应图标。",
    "Braking, acceleration and cornering, as a dot on a dial": "用表盘上的圆点表示制动、加速和转弯",
    "Two lamps, blue on the left and yellow on the right. Each one lights up while its flag is out.": "两个指示灯，左侧为蓝色，右侧为黄色。对应旗号有效期间保持点亮。",
    "An orange lamp is lit while the limiter is on, and flashes while you are too fast. The pit speed limit is always shown. In the pit lane or with the limiter on, so are your speed and the difference.": "限速器开启时橙灯点亮，车速过快时闪烁。始终显示维修区限速。在维修区通道内或开启限速器时，还会显示当前车速和速度差。",
    "360° view, with the cars in the colors they have on the map. When one enters the red ring, the lamp on its side lights up.": "360° 全向视图，车辆颜色与地图一致。有车进入红圈时，其所在一侧的指示灯点亮。",
    "Select all": "全选",
    "Restore selection": "恢复选择",
    "Restore the layers you had selected before selecting or deselecting all.": "恢复全选或取消全选之前勾选的图层。",
    "Deselect all": "取消全选",
    "Hide every overlay module.": "隐藏全部叠加层模块。",
    (
        "How solid the background of this module is. Its numbers stay solid. Remembered "
        "between sessions."
    ): "调整此模块的背景不透明度，数字始终不透明。下次使用时保留设置。",
    "Give this module its original size back.": "恢复此模块的原始尺寸。",
    "Scale:": "刻度:",
    "Red:": "红色:",
    "Yellow:": "黄色:",
    "White:": "白色:",
    "Full scale (±):": "满量程 (±):",
    "Delta lights": "时间差灯",
    "Delta dial": "时间差表",
    "Delta": "时间差",
    "Lower the rev limit in Studio": "请在 Studio 中调低转速上限",
    "Rev limit:": "转速上限:",
    "Full scale:": "满量程:",
    "G-meter": "G 值表",
    (
        "Pit-lane speed limit used by the pit-limiter overlay to compute the speed vs "
        "limit delta. LFS default: 80 km/h."
    ): "维修区限速叠加层按此值计算车速与限速之差。LFS 默认限速为 80 km/h。",
    "Speed limit:": "限速:",
    "Pit limiter": "维修区限速器",
    "Compact layout": "紧凑布局",
    (
        "Leave the standings out of the session window. A double click on the window "
        "changes the layout too."
    ): "场次窗口不显示排名表。双击该窗口也可切换布局。",
    "Session info": "场次信息",
    "Borderless window mode": "无边框窗口模式",
    "Use regular top-most windows for overlay modules. Helps visibility when LFS runs in windowed or borderless (Full screen window) mode.\n\nNOTE: Windows cannot draw any overlay over a true DirectX exclusive-fullscreen game. If overlays are invisible in LFS fullscreen, set 'Full screen window 1' in LFS\\cfg.txt or use windowed mode.": "叠加层模块使用普通置顶窗口。在 LFS 以窗口或无边框（全屏窗口）模式运行时更易显示。\n\n注意，Windows 无法在 DirectX 独占全屏游戏上方绘制任何叠加层。如果 LFS 全屏时看不到叠加层，请在 LFS\\cfg.txt 中设置“Full screen window 1”或改用窗口模式。",
    "Lock overlays (clicks go through to the game)": "锁定叠加层（点击穿透至游戏）",
    (
        "Locked, the overlay modules ignore the mouse: a click or a drag over a module "
        "reaches the game underneath, and nothing can be moved or resized by accident. "
        "Untick to arrange the modules."
    ): "锁定后，叠加层模块忽略鼠标操作。点击和拖动会传给下方的游戏，避免意外移动模块或调整其大小。取消勾选即可重新布局。",
    (
        "Tip: for overlays over LFS fullscreen, set 'Full screen window 1' in LFS\\cfg.txt "
        "(exclusive fullscreen blocks all overlays system-wide)."
    ): "要在全屏 LFS 上方显示叠加层，请在 LFS\\cfg.txt 中设置“Full screen window 1”。独占全屏会阻挡系统中的所有叠加层。",
    "Display compatibility": "显示兼容性",
    "Mirror in SteamVR": "镜像到 SteamVR",
    (
        "Mirror visible layers in SteamVR. Position and size are saved separately for VR. "
        "Desktop opacity does not affect the headset."
    ): "将可见图层镜像到 SteamVR。VR 的位置和大小单独保存。桌面不透明度不影响头显。",
    "VR": "VR",
    "VR layer": "VR 图层",
    "Position in VR…": "在 VR 中定位…",
    "Reset layer": "重置图层",
    "Horizontal": "水平",
    "Vertical": "垂直",
    "Width": "宽度",
    (
        "Drag the marker to position the layer. Distance runs from the eyes to the panel "
        "centre. Only visible layers appear in the headset."
    ): "拖动标记调整图层位置。距离指眼睛到面板中心的距离。头显仅显示已启用的图层。",
    "Anchor here (3 s)": "固定在此处（3 秒）",
    "Cancel · {n} s": "取消 · {n} 秒",
    "Enable mirroring to set the seat position.": "启用镜像后可设置座椅位置。",
    "Look straight ahead to fix all layers to your driving position.": "请直视前方，将所有图层固定到驾驶位置。",
    "Sit in your driving position and look straight ahead.": "请坐在驾驶位置并直视前方。",
    "Seat fixed until mirroring is turned off.": "座椅位置已固定，关闭镜像前保持有效。",
    "Headset tracking unavailable. Previous position kept.": "头显追踪不可用，已保留原位置。",
    "unavailable": "不可用",
    "VR mirror unavailable: ": "VR 镜像不可用： ",
    (
        "SteamVR closed: the VR mirror was turned off. Tick the box again when SteamVR is running."
    ): "SteamVR 已关闭，VR 镜像已停止。请在 SteamVR 运行后重新勾选。",
    "VR mirroring stopped after repeated errors. {error}": "多次出错，已停止 VR 镜像。{error}",
    "Retrying VR mirroring. {error}": "正在重试 VR 镜像。{error}",
    "Cannot place layer {layer}.": "无法放置图层“{layer}”。",
    "Cannot draw layer {layer}. {error}": "无法绘制图层“{layer}”。{error}",
    "Cannot send layer {layer} to SteamVR.": "无法将图层“{layer}”发送到 SteamVR。",
    "VR mirror active (SteamVR overlay).": "VR 镜像已启用（SteamVR 叠加层）。",
    "HMD: ": "头显： ",
    "HMD connected.": "头显已连接。",
    "HMD not connected.": "未连接头显。",
    "LFS scene detected — overlays will composite over your VR view.": "已检测到 LFS 场景，叠加层将显示在 VR 视野中。",
    "Scene app: ": "场景应用： ",
    "No VR scene focused — start LFS in VR mode to see overlays in your headset.": "当前未聚焦 VR 场景。请以 VR 模式启动 LFS 以在头显中查看叠加层。",
    "Capture running: the layers show live data.": "正在采集：图层显示实时数据。",
    "Capture stopped: the layers show NO DATA until the next capture.": "采集已停止：下次采集前，图层显示“无数据”。",
    "Set up layers at any time. Press Capture above for live data.": "可随时设置图层。点击上方的“采集”获取实时数据。",
    # --- Overlay modules (short texts: they are drawn in small windows) ----
    "NO DATA": "无数据",
    "SPEED": "速度",
    "AHEAD": "前方",
    "BEHIND": "后方",
    "PIT LIMITER": "维修区限速",
    "PIT LIMITER OFF": "限速器关闭",
    "LIMIT {speed}": "限速 {speed}",
    "RACE": "正赛",
    "QUALIFYING": "排位赛",
    "PRACTICE": "练习赛",
    "DELTA": "时间差",
    "LAP": "圈",
    "CUR": "本圈",
    "LAST": "上一圈",
    "BEST": "最佳",
    "LEADER": "领跑者",
    "DRIVER": "车手",
    "GAP": "差距",
    "INT": "间隔",
    "-- no classification yet --": "-- 暂无排名 --",
    "GRIP": "抓地力",
    "no wheel telemetry": "无车轮遥测数据",
    # --- Track map panel ---------------------------------------------------
    "Colour by": "着色依据",
    (
        "What the line of the map is painted by. One lap is painted; the other selected "
        "laps are the thin lines under it."
    ): "选择地图走线的着色依据。只给一圈着色，其他所选圈次显示为下方的细线。",
    (
        "The lap that is painted. The other selected laps are the thin lines under it."
    ): "选择要着色的圈次。其他所选圈次显示为下方的细线。",
    "Time gained / lost": "时间得失",
    "Throttle / brake": "油门 / 制动",
    "Tyre state": "轮胎状态",
    "select two laps": "请选择两圈",
    (
        "Select two laps: the first is the reference, and the map shows where the other "
        "gains or loses time against it."
    ): "请选择两圈，第一圈作为参考圈。地图会显示另一圈相较于参考圈在何处节省或损失时间。",
    "no lap position": "无单圈位置数据",
    (
        "One of the two laps has no lap position: they cannot be compared along the track."
    ): "其中一圈缺少单圈位置数据，无法沿赛道比较。",
    "not in this capture": "本次采集没有此数据",
    "This capture does not hold that data.": "本次采集未记录该数据。",
    "The reference lap: the others are compared with it.": "参考圈，其他圈次均与此圈对比。",
    "{lap} (reference)": "{lap}（参考圈）",
    "Time gained (−) / lost (+)": "节省时间（−）/ 损失时间（+）",
    "Brake (−) / throttle (+)": "制动（−）/ 油门（+）",
    "Tyres: the worst wheel": "轮胎：状态最差的车轮",
    "grip in hand": "抓地力有余量",
    "near the limit": "接近极限",
    "past the limit": "超出极限",
    "far past the limit": "大幅超出极限",
    "Layers": "图层",
    "Enlarge": "放大",
    "Back": "返回",
    "Full screen": "全屏",
    "Exit full screen": "退出全屏",
    "Full screen for the entire Observer": "全屏显示整个观察台",
    "Show all timing columns": "显示全部计时列",
    "Fit timing columns to the panel": "按面板宽度调整计时列",
    "The browser could not switch full screen mode.": "浏览器无法切换全屏模式。",
    "LFS audio": "LFS 音频",
    "No audio": "无音频",
    "Audio interrupted": "音频中断",
    "Waiting for audio to resume. Your mute setting will be kept.": "等待音频恢复。将保留静音设置。",
    (
        "No audio track. On the LFS PC, restart sharing with LFS audio enabled. If you use the browser’s window picker, also allow the window’s audio."
    ): "视频没有音轨。请在运行 LFS 的电脑上启用游戏声音后重新共享。如果通过浏览器选择窗口，还要允许共享该窗口的声音。",
    "Video sharing ended. Use a new code to reconnect.": "视频共享已结束。请使用新验证码重新连接。",
    "Unmute": "取消静音",
    "Mute": "静音",
    (
        "Share only application audio. If you hear an echo, mute the video. The driver "
        "will still hear LFS."
    ): "仅共享应用音频。如听到回声，请将视频静音。车手仍可听到 LFS 的声音。",
    "No application audio available. The video will play without sound.": "没有可用的应用音频。视频将静音播放。",
    "Mute video": "视频静音",
    "Unmute video": "取消视频静音",
    "What is drawn on the map besides the laps.": "选择除单圈走线外还要在地图上绘制的内容。",
    "Aerial picture": "航拍底图",
    "Track edges": "赛道边界",
    "Corner numbers": "弯道编号",
    "Finish line and sectors": "终点线与计时段",
    "Opacity of the aerial picture": "航拍底图不透明度",
    "Finish": "终点",
    "The capture does not say which track it is.": "采集记录未注明赛道。",
    "Cannot draw track edges with an invalid track code.": "赛道代码无效，无法绘制赛道边界。",
    "Track edges not drawn: there is no {file} in {folder}.": "未绘制赛道边界，在 {folder} 中未找到 {file}。",
    "Track edges not drawn: {error}": "未绘制赛道边界：{error}",
    "Corner numbers not drawn: {reason}.": "未绘制弯道编号：{reason}。",
    "no corner was found on this track": "此赛道未检测到弯道",
    "Finish line and sectors not drawn: {reason}.": "未绘制终点线与计时段：{reason}。",
    "the laps do not reach the finish line": "所选圈次未到达终点线",
    "this lap has no lap position to place them with": "此圈缺少用于定位的单圈位置数据",
    "Opacity": "不透明度",
    "Calibrate map…": "校准地图…",
    (
        "Nudge / scale the track image so it lines up with the racing line. Saved per "
        "environment under your user profile."
    ): "微调赛道底图的位置和比例，使其与走线对齐。按赛道环境保存在用户配置中。",
    "Back to start (keep paused)": "回到起点（保持暂停）",
    "Slow motion (decrease playback speed)": "慢放（降低播放速度）",
    "Play / Pause animation along the lap": "播放 / 暂停单圈动画",
    "Stop and hide cursor": "停止并隐藏光标",
    "Speed up playback": "加快播放速度",
    "Jump to end of lap": "跳到圈末",
    "Loop": "循环播放",
    "Restart from t=0 when the end of the lap is reached.": "到达圈末时从 t=0 重新开始。",
    "Scrub through the lap. Drag to seek; the cursor and chart crosshairs follow.": "拖动浏览全圈，光标和图表十字线随播放位置移动。",
    "Pause animation": "暂停动画",
    "Play animation along the lap": "播放单圈动画",
    "Track picture not shown: {file} could not be read.": "未显示赛道底图，无法读取 {file}。",
    "Calibrate map": "校准地图",
    (
        "Load a lap first so the map dock knows which environment (BL, AS, KY, …) you "
        "want to calibrate."
    ): "请先载入一圈，让地图面板识别要校准的赛道环境（BL、AS、KY 等）。",
    "No track image is bundled for environment '{env}'.": "未附带赛道环境“{env}”的底图。",
    "Calibrate map · {env}": "校准地图 · {env}",
    "Flip image vertically": "上下翻转底图",
    "dx (m, +east)": "dx（m，向东为正）",
    "dy (m, +north)": "dy（m，向北为正）",
    "scale ×": "比例 ×",
    (
        "Track images are auto-aligned at 1 m/px centred on the world origin. These "
        "spinners apply optional residual nudges if a particular environment looks off. "
        "Save writes them to your user profile."
    ): "赛道底图默认按 1 m/px 自动对齐，中心位于世界坐标原点。若某个赛道环境仍有偏差，可用这些数值框微调。点击保存后写入用户配置。",
    "Could not save calibration: {error}": "无法保存校准：{error}",
    "Saved calibration for {env} to:\n{path}": "{env} 的校准已保存至\n{path}",
    # --- Elevation panel ---------------------------------------------------
    "lap position [m]": "单圈位置 [m]",
    "banking [deg]": "横坡角 [度]",
    "{name} cannot be drawn: {error}": "无法绘制 {name}：{error}",
    "{name} has no lap position, so it has no place on this axis.": "{name} 没有单圈位置数据，无法在此坐标轴上定位。",
    "{name} has no height data.": "{name} 没有高度数据。",
    "Reading the terrain of {name}…": "正在读取 {name} 的地形…",
    "Terrain, surface and banking from {file}.": "地形、路面和横坡角来自 {file}。",
    "Terrain off: {file} could not be read ({error}).": "地形已停用，无法读取 {file}（{error}）。",
    "Terrain off: {file} has nothing along {track}.": "地形已停用，{file} 中没有沿 {track} 的数据。",
    (
        "Terrain off: no SMX mesh of {name} in {folder} (a separate download from "
        "lfs.net, see the manual)."
    ): "地形已停用，{folder} 中没有 {name} 的 SMX 网格（需从 lfs.net 单独下载，详见手册）。",
    "blind crest (less than {metres} m of road in sight)": "盲坡顶（可见路面不足 {metres} m）",
    "ground within 25 m of the track": "赛道 25 m 范围内的地面",
    "asphalt": "沥青",
    "kerb": "路肩",
    "run-off": "缓冲区",
    "grass": "草地",
    "banking (right-hand axis)": "横坡角（右轴）",
    # --- Race dashboard panel ----------------------------------------------
    "Fuel": "燃油",
    "No live data. Waiting for the capture…": "暂无实时数据，正在等待采集…",
    "race": "正赛",
    "qualifying": "排位赛",
    "Position": "名次",
    "Current lap": "当前圈",
    "Last lap": "上一圈",
    "Best lap": "最佳圈速",
    "Predicted": "预测圈速",
    "Δ vs best": "Δ 对比最佳",
    "SPB": "SPB",
    "Avg (stint)": "连续圈均值",
    "stint": "连续圈",
    "clean": "干净圈",
    "total": "总计",
    "Gap ahead": "距前车",
    "Gap behind": "距后车",
    "Pace": "节奏",
    "Trend": "趋势",
    "No whole laps yet": "暂无完整单圈",
    "Each lap appears here as it ends.": "每圈结束后会显示在这里。",
    "{laps} left": "剩余 {laps}",
    "Stint {n}": "连续圈 {n}",
    "Start": "起步",
    "Follow the newest lap": "跟随最新一圈",
    "Reference lap": "参考圈",
    "Lap to compare": "对比圈",
    "Another whole lap is needed to compare two.": "还需要一整圈才能对比两圈。",
    "Let this engineer see my laps": "允许此工程师查看我的各圈",
    "The laps of this session as you drive them, to compare two of them. The page cannot save them.": (
        "本场次各圈完成后即可查看，用于对比其中两圈。页面无法保存这些数据。"
    ),
    "Fuel laps left": "剩余燃油可跑圈数",
    "Timing": "计时",
    "Gaps to rivals": "与对手的差距",
    "Fuel / Drive": "燃油与驾驶",
    "Race classification": "正赛排名",
    "Avg ({mode})": "平均（{mode}）",
    "No classification data yet.": "暂无排名数据。",
    "Qualifying leaderboard": "排位赛成绩榜",
    "Session leaderboard": "本场成绩榜",
    "Pos": "名次",
    "Driver": "车手",
    "Last": "上一圈",
    "Best": "最佳",
    "practice": "练习赛",
    "weather {value}": "天气 {value}",
    "capture {state} · {n} samples": "采集{state} · {n} 个采样点",
    "ARMED": "就绪",
    "off": "关闭",
    # --- Configure LFS dialog ----------------------------------------------
    "Choose LFS folder…": "选择 LFS 文件夹…",
    "Choose the folder containing LFS.exe and cfg.txt.": "请选择包含 LFS.exe 和 cfg.txt 的文件夹。",
    "Automatic": "自动",
    "Manual": "手动",
    (
        "Close LFS and choose its folder to check cfg.txt. Studio only changes OutSim and "
        "OutGauge after you confirm."
    ): "关闭 LFS，选择游戏文件夹以检查 cfg.txt。Studio 仅在您确认后修改 OutSim 和 OutGauge 设置。",
    "Checking cfg.txt…": "正在检查 cfg.txt…",
    "Apply changes": "应用更改",
    "Undo": "撤销",
    "Changes to review: {keys}": "请检查以下更改：{keys}",
    (
        "Apply these settings to cfg.txt? Studio will back up the affected entries outside "
        "the game folder."
    ): "要将这些设置应用到 cfg.txt 吗？Studio 会在游戏目录之外备份受影响的配置项。",
    "Undo the last change to OutSim and OutGauge for this installation?": (
        "要撤销此安装中对 OutSim 和 OutGauge 的上一次更改吗？"
    ),
    "Saving settings…": "正在保存设置…",
    "Settings saved. You can undo this change with LFS closed.": "设置已保存。关闭 LFS 后可以撤销此更改。",
    "Settings restored.": "设置已还原。",
    "OutSim and OutGauge already match Studio.": "OutSim 和 OutGauge 已与 Studio 的设置一致。",
    "Check the selected installation. Open LFS once, then close it to create cfg.txt.": (
        "请检查所选安装。启动一次 LFS 后再将其关闭，即可创建 cfg.txt。"
    ),
    "The settings changed or contain conflicting entries. Check cfg.txt and try again.": (
        "设置已更改或配置项存在冲突。请检查 cfg.txt 并重试。"
    ),
    (
        "Studio could not access the configuration safely. Close LFS and check file permissions."
    ): "Studio 无法安全访问配置。请关闭 LFS 并检查文件权限。",
    "Display mode": "显示模式",
    "LFS default": "LFS 默认",
    "Windowed": "窗口模式",
    "Keep the screen mode saved in LFS.": "沿用 LFS 中保存的显示模式。",
    "Keep Studio and other windows accessible while driving.": "驾驶时仍可访问 Studio 和其他窗口。",
    "Use the whole screen. Desktop overlays may be hidden in exclusive full screen.": "使用整个屏幕。独占全屏模式可能会隐藏桌面叠加层。",
    "InSim starts automatically. This button does not start capture or sharing.": "InSim 会自动启动。此按钮不会启动采集或共享。",
    "Start LFS with InSim": "启用 InSim 并启动 LFS",
    "Driver / Engineer": "车手 / 工程师",
    "Once per installation": "每次安装后设置一次",
    (
        "Close LFS and back up <code>cfg.txt</code> in its folder. Replace only the "
        "<b>OutSim</b> and <b>OutGauge</b> lines with this block, without duplicates. Save "
        "the file."
    ): (
        "关闭 LFS，备份游戏目录中的 <code>cfg.txt</code>。仅用以下内容替换 <b>OutSim</b> 和 <b>OutGauge</b> "
        "配置行，避免重复。保存文件。"
    ),
    "Copy cfg.txt lines": "复制 cfg.txt 配置行",
    "Check copied lines": "检查已复制的配置行",
    (
        "Copy only the OutSim and OutGauge lines from your file, then click here to compare "
        "them with Studio."
    ): "请仅从文件中复制 OutSim 和 OutGauge 配置行，然后单击此处与 Studio 的设置进行比较。",
    "The copied lines match Studio.": "复制的配置行与 Studio 设置一致。",
    "Check these settings for missing, repeated or different values: {keys}": "以下设置的值缺失、重复或不同，请检查：{keys}",
    "No OutSim or OutGauge lines found. Copy those lines from your file first.": (
        "未找到 OutSim 或 OutGauge 配置行。请先从文件中复制这些行。"
    ),
    "Each manual start": "每次手动启动时",
    "In LFS, press T, enter this command in the chat and press Enter.": "在 LFS 中按 T，在聊天框中输入此命令并按回车键。",
    "Copy InSim command": "复制 InSim 命令",
    "Check the connection": "检查连接",
    (
        "With capture running, drive in cockpit view. Check wheel data (OutSim), gear and "
        "fuel (OutGauge)."
    ): "开始采集后，请使用驾驶舱视角行驶。查看车轮数据（OutSim）、挡位和燃油量（OutGauge）。",
    "For spectator timing, open Observer and select Spectator. No capture is needed.": (
        "要以观众身份查看计时，请打开“观察台”并选择“观众”。无需启动采集。"
    ),
    (
        "If LFS runs on another PC, replace both IP addresses with this PC’s network address."
    ): "如果 LFS 在另一台电脑上运行，请把两处 IP 地址都改为本机的局域网 IP 地址。",
    "These ports apply to the next capture.": "这些端口将在下次采集时生效。",
    "Close": "关闭",
    "Copied to clipboard.": "已复制到剪贴板。",
    "Clipboard unavailable. Select and copy the text manually.": "剪贴板不可用。请选择文字手动复制。",
    # --- RAF import --------------------------------------------------------
    "Importing {0}…": "正在导入 {0}…",
    "Cancel": "取消",
    "Import RAF": "导入 RAF",
    "Reading {0}…": "正在读取 {0}…",
    "Converting {0}…": "正在转换 {0}…",
    "Writing the lap of {0}…": "正在写入 {0} 的单圈数据…",
    "No full lap recovered from this RAF.": "未能从此 RAF 中提取完整圈。",
    "Imported {0} lap(s) into {1}.": "已将 {0} 圈导入 {1}。",
    "Failed to read RAF: {0}": "读取 RAF 失败：{0}",
    # --- Channel guide and user manual -------------------------------------
    "Unit": "单位",
    "What it is &amp; how to read it": "含义与解读",
    "Channel &amp; telemetry guide": "通道与遥测指南",
    (
        "This panel explains, in plain language, how to read every plot and what each "
        "channel measures. No telemetry background required."
    ): "此面板用通俗的语言介绍各张图表的读法以及每个通道的测量内容，无需遥测基础。",
    "Key channels and how to read them": "主要通道及其解读",
    "Channels by group": "按组查看通道",
    "Channel & telemetry guide": "通道与遥测指南",
    "User manual": "用户手册",
    "Could not open user manual: {err}": "无法打开用户手册：{err}",
    (
        "User manual file not found: reinstalling the application should bring it back."
    ): "未找到用户手册文件。重新安装应用即可恢复。",
    "Driver focus": "车手视角",
    "Engineer focus": "工程师视角",
    "How to read it": "如何解读",
    "Skins…": "涂装…",
    "Request skins": "请求涂装",
    "Pause the replay in LFS first to avoid a jump in playback.": "请先在 LFS 中暂停回放，避免播放进度跳转。",
    (
        "LFS will reload the replay at this pause point to request missing skins. Timing "
        "and selections may reset. High-resolution skins may cost LFS credits."
    ): "LFS 将在此暂停处重新载入回放以请求缺失的涂装。计时和选择可能重置。高分辨率涂装可能会消耗 LFS 点数。",
    "Skin request sent to LFS.": "已将涂装请求发送到 LFS。",
    "LFS accepted the skin request.": "LFS 已接受涂装请求。",
    "Skin request failed.": "请求涂装失败。",
    "The camera or alert has changed. Choose again.": "镜头或提醒已变化，请重新选择。",
    (
        "These controls change the view in LFS. The map and tracked drivers stay independent."
    ): "这些控件会切换 LFS 视角。地图和追踪的车手不受影响。",
}
