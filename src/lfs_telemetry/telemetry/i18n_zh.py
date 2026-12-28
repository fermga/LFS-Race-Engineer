"""Simplified Chinese channel labels, descriptions, interpretations and coaching notes."""

from .channel_catalogue import ChannelCatalogue, ChannelHelp

ZH = ChannelCatalogue(
    groups={
        "Driver": "车手",
        "Vehicle": "车辆",
        "Engine": "发动机",
        "Chassis": "底盘",
        "Suspension": "悬架",
        "Tyre": "轮胎",
        "Derived": "派生通道",
        "Track": "赛道",
        "Aids": "驾驶辅助",
        "Context": "场次信息",
        "Lap": "圈次",
        "Other": "其他",
    },
    labels={
        "Time": "时间",
        "Lap distance (driven)": "单圈实驶距离",
        "Track position": "赛道位置",
        "Speed": "速度",
        "Ground speed": "对地速度",
        "RPM": "RPM",
        "Gear": "挡位",
        "Gear (raw)": "挡位（原始值）",
        "Gear label": "挡位文本",
        "Fuel": "燃油",
        "Turbo": "增压压力",
        "Engine temp": "发动机温度",
        "Oil temp": "机油温度",
        "Oil pressure": "机油压力",
        "Engine speed (OutSim)": "发动机角速度 (OutSim)",
        "Max torque at revs": "当前转速最大扭矩",
        "Throttle": "油门",
        "Brake": "制动",
        "Clutch": "离合器",
        "Throttle (OutSim)": "油门 (OutSim)",
        "Brake (OutSim)": "制动 (OutSim)",
        "Clutch (OutSim)": "离合器 (OutSim)",
        "Steer (raw)": "转向（原始值）",
        "Handbrake": "手刹",
        "Steer Torque": "转向力矩",
        "Ang. vel. X (world)": "世界 X 轴角速度",
        "Ang. vel. Y (world)": "世界 Y 轴角速度",
        "Roll rate": "侧倾角速度",
        "Pitch rate": "俯仰角速度",
        "Yaw rate": "横摆角速度",
        "Heading": "车头朝向",
        "Pitch": "俯仰角",
        "Roll": "侧倾角",
        "Accel. X (world)": "世界 X 轴加速度",
        "Accel. Y (world)": "世界 Y 轴加速度",
        "Long. accel": "纵向加速度",
        "Lat. accel": "横向加速度",
        "Vert. accel": "垂向加速度",
        "Vel. X (world)": "世界 X 轴速度",
        "Vel. Y (world)": "世界 Y 轴速度",
        "Vel. Z": "Z 轴速度",
        "Long. velocity": "纵向速度",
        "Lat. velocity": "横向速度",
        "Pos. X": "X 坐标",
        "Pos. Y": "Y 坐标",
        "Pos. Z": "Z 坐标",
        "Yaw rate (th)": "理论横摆角速度",
        "Understeer idx": "转向不足指数",
        "Sideslip β": "车身侧偏角 β",
        "Sideslip β (rad)": "车身侧偏角 β (rad)",
        "Long. transfer": "纵向载荷转移",
        "Lat. transfer": "横向载荷转移",
        "Long. transfer (th)": "理论纵向载荷转移",
        "Lat. transfer (th)": "理论横向载荷转移",
        "Total load": "总载荷",
        "Front load frac": "前轴载荷占比",
        "Left load frac": "左侧载荷占比",
        "Diag FL/RR frac": "左前/右后对角载荷占比",
        "Brake bias front": "前轮制动力占比",
        "FFB load": "力反馈负荷比",
        "Steer rate": "车轮转角变化率",
        "Steer reversals": "转向操作换向频率",
        "Throttle rate": "油门变化率",
        "Brake rate": "制动变化率",
        "Brake/throttle overlap": "油刹重叠",
        "g-force total": "水平合加速度",
        "Front compression": "前悬架压缩量",
        "Rear compression": "后悬架压缩量",
        "Rake (Δ compression)": "悬架压缩量差（前减后）",
        "Slip balance (F−R)": "前后侧偏差（前减后）",
        "Brake power": "制动功率",
        "Throttle reversals": "油门踏板换向频率",
        "Coasting": "滑行",
        "Trail-brake intensity": "循迹制动强度",
        "Roll compliance": "侧倾梯度",
        "Pitch compliance": "俯仰梯度",
        "Long. accel (road)": "坡度修正纵向加速度",
        "Course": "行驶方向",
        "Course vs track": "行驶方向与赛道夹角",
        "Track node": "赛道节点",
        "Track s": "赛道里程 s",
        "Track elevation": "赛道海拔",
        "Track heading": "赛道方向",
        "Track curvature": "赛道曲率",
        "Track radius": "弯道半径",
        "Track slope": "赛道纵坡",
        "Track width": "赛道宽度",
        "Lateral offset": "横向偏移",
        "Segment id": "路段编号",
        "Segment kind": "路段类型",
        "Dash lights (fitted)": "仪表灯（已配备）",
        "Dash lights (lit)": "仪表灯（已点亮）",
        "TC lamp": "TC 指示灯",
        "ABS lamp": "ABS 指示灯",
        "Handbrake on": "手刹已拉起",
        "Pit limiter": "维修区限速器",
        "Oil warning": "机油警告",
        "Battery warn": "蓄电池警告",
        "Indicator L": "左转向灯",
        "Indicator R": "右转向灯",
        "Full beam": "远光灯",
        "Shift light": "换挡灯",
        "Car": "车辆",
        "OutGauge flags": "OutGauge 标志位",
        "OutGauge PLID": "OutGauge 车辆编号",
        "Track": "赛道",
        "Weather": "天气",
        "Wind": "风力",
        "Viewed PLID": "当前镜头车辆编号",
        "Viewed car": "当前镜头车辆",
        "Session type": "场次类型",
        "Race laps (code)": "比赛圈数（代码）",
        "Qualifying length": "排位赛时长",
        "LFS version": "LFS 版本",
        "Laps completed": "已完成圈数",
        "Last lap time": "上一圈用时",
        "Last split 1": "最近第 1 计时点",
        "Last split 2": "最近第 2 计时点",
        "Last split 3": "最近第 3 计时点",
        "Last HLVC code": "上次 HLVC 代码",
        "Last HLVC": "上次 HLVC 事件",
        "Last HLVC speed": "上次 HLVC 车速",
        "Handicap mass": "附加配重",
        "Intake restriction": "进气限制",
        "Tyre compounds": "轮胎配方",
        "Object hits": "物体碰撞次数",
        "Pit stops": "进站次数",
        "Session number": "场次编号",
        "Susp. travel": "悬架行程",
        "Vert. load": "垂直载荷",
        "Slip ratio": "纵向滑移率",
        "tan(α)": "tan(α)",
        "Force X (car)": "X 向力（车身）",
        "Force Y (car)": "Y 向力（车身）",
        "Tyre long. force": "轮胎纵向力",
        "Tyre lat. force": "轮胎横向力",
        "Wheel ω": "车轮角速度 ω",
        "Camber rel.": "相对外倾角",
        "Tyre air temp": "胎内气温",
        "Slip frac": "滑移面积占比",
        "Touching": "接地",
        "Wheel steer": "车轮转角",
        "Friction use": "摩擦利用率",
        "Tyre work": "轮胎功率损失",
        "Susp. speed": "减振器速度",
        "Lockup": "抱死",
        "Wheelspin": "空转",
        "Sliding": "侧滑",
    },
    descriptions={
        "LFS clock of the sample": "采样时的 LFS 时钟读数",
        "Distance the car has travelled since the start/finish line": "从起终点线开始计算的实驶距离",
        "Position on the track ruler; wraps to 0 once per lap": "沿赛道标尺的位置，每圈归零一次",
        "Speedometer (from wheel rotation): drops under lock-up, overshoots under wheelspin": "根据车轮转速计算的表显速度，抱死时偏低，空转时偏高",
        "Speed over the ground: magnitude of the OutSim velocity vector": "对地速度，取 OutSim 速度向量的模",
        "Engine speed": "发动机转速",
        "Canonical LFS gear (-1=R, 0=N, 1..N=forward)": "LFS 标准挡位（−1 为倒挡，0 为空挡，1 起为前进挡）",
        "OutGauge gear byte: 0=R, 1=N, 2=1st (see gear_lfs)": "OutGauge 挡位字节（0 为倒挡，1 为空挡，2 为一挡，参见 gear_lfs）",
        "Gear as text: R, N, 1, 2, ...": "以文本显示的挡位，如 R、N、1、2 等",
        "Fuel level (0..1)": "剩余燃油比例（0–1）",
        "Turbo boost": "涡轮增压压力",
        "Always 0 in LFS. No usable OutGauge reading": "LFS 始终发送 0，OutGauge 没有有效读数",
        "Engine angular velocity (rpm × 2π/60)": "发动机角速度（rpm × 2π/60）",
        "Engine torque available at full throttle at the current revs": "当前转速下全油门可用的发动机扭矩",
        "Throttle pedal (0..1)": "油门踏板（0–1）",
        "Brake pedal (0..1)": "刹车踏板（0–1）",
        "Clutch pedal (0..1)": "离合器踏板（0–1）",
        "Throttle input from OutSim (0..1)": "OutSim 油门输入（0–1）",
        "Brake input from OutSim (0..1)": "OutSim 制动输入（0–1）",
        "Clutch input from OutSim (0..1)": "OutSim 离合器输入（0–1）",
        "Steering input as road-wheel angle (+ = left); not the steering-wheel angle": "以车轮转角表示的转向指令（向左为正），与方向盘转角不同",
        "Handbrake input (0..1)": "手刹输入（0–1）",
        "Steering torque on the front wheels (LFS force feedback is proportional to it)": "前轮转向力矩，LFS 的力反馈与之成正比",
        "World X (east) component of the angular velocity; not a roll or pitch rate": "角速度在世界 X 轴（向东）的分量，与侧倾或俯仰角速度不同",
        "World Y (north) component of the angular velocity; not a roll or pitch rate": "角速度在世界 Y 轴（向北）的分量，与侧倾或俯仰角速度不同",
        "+ = anticlockwise from above (turning left)": "俯视时逆时针旋转为正（左转）",
        "Car frame: rotation about the car's nose (+ = right side going down)": "绕车身纵轴旋转，右侧下沉为正",
        "Car frame: rotation about the car's lateral axis (+ = nose going up)": "绕车身横轴旋转，车头上抬为正",
        "Anticlockwise from above; 0 = nose along world +Y": "俯视时逆时针为正，车头朝世界 +Y 方向时为 0",
        "+ = nose up; includes the road gradient": "车头上抬为正，包含路面纵坡的影响",
        "+ = right side down; includes the road banking": "车身右侧下沉为正，包含路面横坡的影响",
        "World X (east) component; not the car's longitudinal axis": "世界 X 轴（向东）的分量，与车身纵向分量不同",
        "World Y (north) component; not the car's lateral axis": "世界 Y 轴（向北）的分量，与车身横向分量不同",
        "World Z, + = up (gravity not included)": "世界 Z 轴，向上为正（不含重力）",
        "Longitudinal acceleration, positive towards the front of the car": "纵向加速度，朝车头方向为正",
        "Car frame: +right": "车身坐标系中向右为正",
        "World X (east) velocity": "世界 X 轴（向东）的速度",
        "World Y (north) velocity": "世界 Y 轴（向北）的速度",
        "World Z (up) velocity": "世界 Z 轴（向上）的速度",
        "Car frame: +forward": "车身坐标系中向前为正",
        "Car frame: +right (sideways motion)": "车身横向速度，向右为正",
        "World X (east) position": "世界 X 轴（向东）的坐标",
        "World Y (north) position": "世界 Y 轴（向北）的坐标",
        "World Z (up) position": "世界 Z 轴（向上）的坐标",
        "Body yaw rate (z)": "车身横摆角速度（Z 轴）",
        "Neutral-steer yaw rate from steered angle": "按车轮转角计算的中性转向横摆角速度",
        "Missing share of the neutral-steer yaw rate: + understeer, − oversteer": "相对中性转向的横摆响应缺口，正值表示转向不足，负值表示转向过度",
        "atan2(v_lat, v_long); + = moving towards the car's right; NaN below 2 m/s": "atan2(v_lat, v_long)，相对车身向右运动为正，低于 2 m/s 时为 NaN",
        "Load moved front → rear, from the wheel loads (+accel, −brake)": "按车轮载荷计算的前轴向后轴载荷转移，加速时为正，制动时为负",
        "Load moved right → left, from the wheel loads (+ in right-handers)": "按车轮载荷计算的右侧向左侧载荷转移，右弯为正",
        "Load moved front → rear, rigid-body estimate m·a_long·h/L": "用刚体模型估算从前轴向后轴转移的载荷 m·a_long·h/L",
        "Load moved right → left, rigid-body estimate m·a_lat·h/track": "刚体模型估算的右侧向左侧载荷转移 m·a_lat·h/轮距",
        "Sum of vertical loads": "各轮垂直载荷之和",
        "Front axle share of the total load": "前轴载荷占总载荷的比例",
        "Left side share of the total load": "左侧载荷占总载荷的比例",
        "FL + RR share of the total load (cross weight)": "左前轮与右后轮载荷之和占总载荷的比例（对角配重）",
        "Front share of net longitudinal tyre force with brake input above 5 %": "刹车踏板超过 5 % 时，前轮纵向合力占全部轮胎纵向合力的比例",
        "Absolute steering torque divided by the reference torque": "转向力矩绝对值除以参考力矩",
        "d(input_steer)/dt": "d(input_steer)/dt",
        "Steering direction changes of at least 0.5° (road wheels) per second": "每秒改变转向操作方向的次数，换向前后车轮目标转角的变化量均须达到 0.5°",
        "d(throttle)/dt": "d(throttle)/dt",
        "d(brake)/dt": "d(brake)/dt",
        "throttle>0.05 ∧ brake>0.05 at the same time": "油门和制动同时满足 throttle>0.05 ∧ brake>0.05",
        "sqrt(a_long²+a_lat²)/g; friction-circle headline magnitude": "摩擦圆图中的合加速度幅值 sqrt(a_long²+a_lat²)/g",
        "Mean front-axle suspension compression": "前轴悬架平均压缩量",
        "Mean rear-axle suspension compression": "后轴悬架平均压缩量",
        "Mean front suspension compression minus mean rear compression": "前轴悬架平均压缩量减去后轴平均压缩量",
        "Mean |tan(α)| at the front minus the rear. Small-angle approximation": "前轴 |tan(α)| 均值减去后轴均值，采用小角度近似",
        "Estimated braking power from net longitudinal tyre force and speed": "根据轮胎纵向合力与车速估算的制动功率",
        "Throttle direction changes of at least 2 % of travel per second": "每秒改变油门踏板运动方向的次数，换向前后的移动量均须达到全行程的 2 %",
        "throttle<0.05 ∧ brake<0.05 ∧ ground speed>3 m/s": "油门<0.05 ∧ 制动<0.05 ∧ 对地速度>3 m/s",
        "brake × |input_steer| combines brake and steering inputs": "brake × |input_steer|，同时考虑制动与转向输入",
        "Suspension roll per g of lateral acceleration (+ = rolls away from the corner)": "每 g 横向加速度下的悬架侧倾角，向弯外侧倾为正",
        "Suspension pitch per g of longitudinal acceleration (+ = dive / squat)": "每 g 纵向加速度下的悬架俯仰角，制动点头或加速后坐为正",
        "Longitudinal acceleration corrected for the slope of the track": "按赛道纵坡修正的纵向加速度",
        "Direction of travel, atan2(vel_y, vel_x): anticlockwise from world +X": "行驶方向 atan2(vel_y, vel_x)，从世界 +X 轴逆时针计量",
        "Direction of travel minus track direction (+ = heading to the track's left)": "行驶方向减去赛道方向，向赛道左侧偏为正",
        "Nearest row of the track table (0 = finish node)": "赛道表中的最近行号（0 为终点节点）",
        "Distance along the track line from the finish node": "从终点节点起沿赛道参考线计算的距离",
        "Height of the track line, interpolated": "赛道参考线的插值高度",
        "Direction of the track line, interpolated": "赛道参考线的插值方向",
        "+left, -right": "左弯为正，右弯为负",
        "1/|curvature|, capped at 1e6 m": "1/|曲率|，上限为 1e6 m",
        "100 · rise / horizontal run": "100 × 高度差 / 水平距离",
        "Width of the drive corridor, interpolated": "插值得到的行驶通道宽度",
        "Signed distance to the track line, + = right": "到赛道参考线的带符号距离，右侧为正",
        "Geometry segment index": "赛道几何路段索引",
        "straight, left or right": "直道、左弯或右弯",
        "OutGauge DashLights: lamps this dashboard has (DL_x bit mask)": "OutGauge DashLights，仪表盘配备的指示灯（DL_x 位掩码）",
        "OutGauge ShowLights: lamps currently on (DL_x bit mask)": "OutGauge ShowLights，当前亮起的指示灯（DL_x 位掩码）",
        "Lit while traction control intervenes, and all the time when it is switched off": "牵引力控制介入时亮起，关闭该功能后常亮",
        "Lit while ABS intervenes, and all the time when it is switched off": "ABS 介入时亮起，关闭 ABS 后常亮",
        "Handbrake lamp lit": "手刹指示灯亮起",
        "Pit speed limiter lamp lit": "维修区限速器指示灯亮起",
        "Oil pressure warning lamp lit": "机油压力警告灯亮起",
        "Battery warning lamp lit": "蓄电池警告灯亮起",
        "Left turn signal lit": "左转向灯亮起",
        "Right turn signal lit": "右转向灯亮起",
        "Full beam lamp lit": "远光灯指示灯亮起",
        "Shift light lit": "换挡灯亮起",
        "Car code from OutGauge (e.g. XFG, or a mod's id)": "OutGauge 车辆代码，如 XFG 或模组 ID",
        "OG_x bits: keys held, display units": "OG_x 标志位，表示按住的按键和显示单位",
        "Player id of the car OutGauge reports": "OutGauge 所报告车辆的玩家 ID",
        "Track code from InSim (e.g. BL1)": "InSim 赛道代码，如 BL1",
        "InSim weather index of the track (0, 1, 2...)": "InSim 赛道天气索引（0、1、2 等）",
        "InSim wind setting: 0 = off, 1 = weak, 2 = strong": "InSim 风力设置，0 为无风，1 为弱风，2 为强风",
        "InSim player id of the viewed car": "当前镜头车辆的 InSim 玩家 ID",
        "Car of the viewed player": "当前镜头玩家驾驶的车辆",
        "InSim RaceInProg: 0 = no race, 1 = race, 2 = qualifying": "InSim RaceInProg，0 为无比赛，1 为正赛，2 为排位赛",
        "InSim RaceLaps codes. 0 = practice, 1–99 = lap count, 100–190 = 100–1000 laps in steps of 10, 191–238 = 1–48 hours, 255 = timing off": (
            "InSim RaceLaps 编码。0 为练习赛，1–99 为圈数，100–190 表示 100–1000 圈（每级 10 圈），191–238 表示 "
            "1–48 小时，255 表示关闭计时"
        ),
        "InSim QualMins (0 in a race)": "InSim QualMins（正赛为 0）",
        "LFS version reported by InSim": "InSim 报告的 LFS 版本",
        "Laps completed by the viewed car": "当前镜头车辆已完成的圈数",
        "Last lap time from InSim": "InSim 报告的上一圈用时",
        "Last split 1 time from InSim": "InSim 最近一次第 1 计时点用时",
        "Last split 2 time from InSim": "InSim 最近一次第 2 计时点用时",
        "Last split 3 time from InSim": "InSim 最近一次第 3 计时点用时",
        "Last hot-lap violation: 0 ground, 1 wall, 4 speeding, 5 out of bounds": "上次单圈违规代码，0 为驶出赛道，1 为撞墙，4 为超速，5 为越界",
        "Last hot-lap violation, as text": "上次单圈违规的文字说明",
        "Car speed at the last hot-lap violation": "上次发生单圈违规时的车速",
        "Added mass handicap": "额外配重限制",
        "Intake restriction handicap": "发动机进气限制",
        "InSim compound codes, rear-left|rear-right|front-left|front-right": "InSim 轮胎配方代码，顺序为左后|右后|左前|右前",
        "Object hits counted so far in the capture": "本次采集至今撞击物体的次数",
        "Pit stops counted so far in the capture": "本次采集至今的进站次数",
        "Session counter. A race restart or InSim reconnection starts a new lap sequence": "场次计数器。重新开始比赛或重新连接 InSim 都会开启新的圈次序列",
        "Compression from unloaded": "相对无载状态的压缩量",
        "Load perpendicular to the surface": "垂直于路面的载荷",
        "Longitudinal slip (+drive, -brake)": "纵向滑移，驱动为正，制动为负",
        "Tangent of the tyre slip angle": "轮胎侧偏角的正切值",
        "Wheel force towards the car's right (car axes)": "车轮向车辆右侧施加的力（车身坐标系）",
        "Wheel force forwards (car axes)": "车轮向车辆前方施加的力（车身坐标系）",
        "Wheel angular velocity": "车轮角速度",
        "Wheel lean relative to the road": "车轮相对路面的倾角",
        "Temperature of the air inside the tyre": "轮胎内部空气温度",
        "Sliding contact fraction": "接地面发生滑移的面积占比",
        "1 = the tyre touches the ground": "1 表示轮胎接触地面",
        "Steer angle incl. Ackermann and toe (+ left)": "计入阿克曼转向几何和前束的车轮转角（向左为正）",
        "Force along the tyre's rolling direction (+drive, -brake)": "沿轮胎滚动方向的力，驱动为正，制动为负",
        "Force across the tyre (+ = towards its right)": "轮胎横向力，相对轮胎向右为正",
        "Share of the tyre's friction ellipse in use (tyre μ × measured load); NaN when unloaded": "已利用的轮胎摩擦椭圆比例（轮胎 μ × 实测载荷），卸载时为 NaN",
        "Estimated power loss from tyre slip": "轮胎滑移造成的估算功率损失",
        "Damper velocity (>0 bump, <0 rebound)": "减振器速度（>0 压缩，<0 回弹）",
        "Lock-up detected from negative slip and sliding contact": "根据负纵向滑移率和接地面滑移检测到的抱死",
        "Wheelspin detected from positive slip and sliding contact": "根据正纵向滑移率和接地面滑移检测到的空转",
        "Lateral slide detected from slip angle and sliding contact": "根据侧偏角和接地面滑移检测到的侧滑",
    },
    headings={
        "Engineer focus": "工程师视角",
        "Driver focus": "车手视角",
        "How to read it": "如何解读",
    },
    explanations=ChannelHelp(
        columns={
            "speed_ms": "OutGauge 的表显车速，单位为 m/s。它随车轮转速变化。抱死时可能低于对地速度，空转时可能高于对地速度。对比圈次时优先使用 ground_speed_ms。",
            "ground_speed_ms": "根据 OutSim 速度向量计算车速。若有垂向速度，也计入其中。比较最低速度和固定出弯点的速度。弯心速度更高可能损失出弯时间。如果与 speed_ms 有差异，请检查车轮滑移。",
            "rpm": "OutGauge 提供的发动机转速（转/分）。转速曲线在上限处变平，可能表示触发了断油限转。对比同一直道上每次升挡后的转速降幅和恢复加速所需的时间。",
            "gear_lfs": "将 OutGauge 挡位转换为 −1 表示倒挡，0 表示空挡，1 及以上表示前进挡。结合松刹车的时机、转速和驱动轮滑移查看降挡过程。",
            "fuel": "OutGauge 以 0 到 1 表示剩余燃油占油箱容量的比例。比较相隔完整一圈的两次读数可估算油耗。进站期间油量突然上升可能表示加油。计算平均油耗时请排除该圈。",
            "eng_temp_c": "LFS 在 OutGauge 的 EngTemp 字段始终发送 0。无法通过该通道判断发动机温度或是否过热。",
            "oil_temp_c": "LFS 在 OutGauge 的 OilTemp 字段始终发送 0，无法获取机油温度。",
            "oil_pressure_bar": "LFS 在 OutGauge 的 OilPressure 字段始终发送 0，无法获取压力读数。请查看 dl_oil_warn 了解仪表盘警告。",
            "gear": "OutGauge 发送的原始挡位字节。0 为倒挡，1 为空挡，2 为一挡，依此类推。绘图和对比使用 gear_lfs（−1 为 R，0 为 N，1 为一挡）。",
            "engine_ang_vel_rads": "OutSim 的发动机角速度，单位为 rad/s。可按 rpm × 2π / 60 换算。OutGauge 与 OutSim 的更新频率可能不同，请对比同一时刻的读数。",
            "max_torque_at_vel_nm": "OutSim 提供的当前转速下全油门可用扭矩，单位为 N·m。乘以 engine_ang_vel_rads 可得可用功率（W）。部分油门时，车手实际请求的扭矩可能更低。",
            "turbo_bar": "高于大气压力的增压值，单位为 bar。请在转速、挡位和油门相近时比较升压过程。压力下降可能伴随松油门或换挡，仅凭此曲线无法确定原因。",
            "throttle": "OutGauge 油门输入，范围为 0 到 1。对比出弯时首次给油和能够保持全油门的位置。若两点间反复松油门，请检查驱动轮是否打滑。",
            "brake": "OutGauge 制动输入，范围为 0 到 1。比较制动初段和转向入弯时松刹车的过程。踏板踩到底不一定表示车轮抱死或 ABS 介入，需结合车轮滑移和 ABS 指示灯确认。",
            "clutch": "OutGauge 离合器踏板位置，范围为 0 到 1。起步和换挡时，对照发动机转速和驱动轮转速查看松离合的过程。仅凭踏板位置无法判断离合器打滑程度。",
            "input_steer": "车轮目标转角，以弧度表示，向左为正。手中的方向盘可能转过更大的角度。请在相近车速下对比 input_steer、各前轮转角和横摆角速度。",
            "steer_torque_nm": "前轮绕转向轴的力矩，单位为 N·m。LFS 用它计算力反馈。方向盘上的实际力矩取决于硬件和设置。增加转向时若力矩下降，请比较前轮载荷、侧偏和横向力。",
            "input_handbrake": "手刹输入，范围为 0 到 1。结合后轮转速和横摆角速度查看使用手刹的时机，尤其是在急弯中。",
            "accel_x": (
                "OutSim 加速度向量在世界 X 轴的分量（m/s²）。无论车头朝向如何，X 轴始终指向地图东方。此分量按车头朝向混合了制动和转弯的影响。"
                "查看车身纵横向加速度请使用 accel_long_mps2 和 accel_lat_mps2。"
            ),
            "accel_y": (
                "OutSim 加速度向量在世界 Y 轴的分量（m/s²）。无论车头朝向如何，Y 轴始终指向地图北方。要查看车身横向和纵向加速度，请使用 "
                "accel_lat_mps2 和 accel_long_mps2。"
            ),
            "accel_long_mps2": "沿车头朝向的水平加速度，单位为 m/s²，向前为正。负值可能来自制动、松油门、阻力或上坡。请对照踏板曲线、车速和坡度判断。",
            "accel_lat_mps2": "车身横向的水平加速度，单位为 m/s²，向右为正，向左为负。与 accel_long_mps2 作图可查看转弯与制动的重叠。峰值受车速、走线和横坡影响，无法单独反映剩余抓地力。",
            "vel_long_mps": "沿车头朝向的水平速度，单位为 m/s，倒车时为负。车辆发生横向或垂向运动时，该值的绝对值可能小于对地速度。",
            "vel_lat_mps": "车身横向的水平速度，单位为 m/s，向右为正。结合 beta_deg 与纵向速度，区分侧偏角变化和车速变化。",
            "accel_z": "垂向加速度，单位为 m/s²，向上为正。在平直光滑的路面上接近零。经过颠簸、路肩或坡顶时，将峰值与悬架行程和车轮载荷对照。",
            "ang_vel_z": "OutSim 绕垂直轴的角速度，单位为 rad/s，俯视时逆时针为正。左转时横摆角速度为正。用 understeer_index 与几何模型的参考值比较。",
            "ang_vel_x": (
                "OutSim 角速度向量在世界 X 轴的分量（rad/s）。X 轴始终指向地图东方，因此该值混合了侧倾和俯仰，比例随车头朝向变化。请使用 "
                "roll_rate_rads 和 pitch_rate_rads 查看两者。"
            ),
            "ang_vel_y": (
                "OutSim 角速度向量在世界 Y 轴的分量（rad/s）。Y 轴始终指向地图北方，无法直接表示侧倾或俯仰角速度。请使用 roll_rate_rads 和 "
                "pitch_rate_rads。"
            ),
            "roll_rate_rads": (
                "绕车身纵轴的侧倾角速度（rad/s），由 OutSim 角速度向量沿车头方向投影得到。右侧下沉时为正，例如进入左弯时。通过连续变向弯时，"
                "对照侧倾角速度峰值、改变转向操作方向的时机和左右载荷转移。"
            ),
            "pitch_rate_rads": (
                "绕车身横轴的俯仰角速度（rad/s），由 OutSim 角速度向量沿车身横向投影得到。车头抬升为正。制动时注意负脉冲，加速时注意正脉冲。"
                "坡顶和低洼也会影响俯仰，请结合踏板和各轴悬架行程判断。"
            ),
            "pitch": "底盘俯仰角，以弧度表示，车头上抬为正。该值包含路面坡度。若要从悬架行程研究俯仰，请查看 chassis_pitch_per_long_g_rad_per_g。",
            "roll": "底盘侧倾角，以弧度表示，右侧下沉为正。该值包含路面横坡。请通过对比左右悬架行程或查看 chassis_roll_per_lat_g_rad_per_g 研究车身侧倾。",
            "heading": "车头在世界坐标系中的朝向，以弧度表示。俯视时逆时针为正，0 为世界 +Y 方向（LFS 地图正北），角度在 ±π 处回绕。结合赛道地图比单看时间曲线更直观。",
            "current_lap_dist_m": (
                "OutSim 从车经过起终点线开始累计的实驶距离（m）。走线越宽，实驶距离可能越长。从发车格起步的正赛首圈全程数值不变。对齐不同圈次的弯道时，优先使用 "
                "indexed_distance_m。"
            ),
            "indexed_distance_m": "OutSim 沿赛道自身标尺给出的车辆位置（m）。同一赛道位置的读数不受走线长短影响。每圈在起终点线附近归零，第一圈起即有效，适合作为多圈对比的 X 轴。",
            "yaw_rate_rads": "绕垂直轴的横摆角速度，单位为 rad/s，左转为正。请在车速和转角相近时与 yaw_rate_theoretical_rads 和 understeer_index 比较。",
            "yaw_rate_theoretical_rads": (
                "几何参考值 v × tan(δ) / 轴距，单位为 rad/s。δ 是车轮目标转角。Studio 优先采用对地速度，缺失时使用表显车速。"
                "轴距不准确或使用表显速度时车轮打滑都会造成估算偏差。"
            ),
            "beta_deg": (
                "车身侧偏角 atan2(v_lat, v_long)，单位为度。相对车头向右运动为正，向左为负。请在同一弯道、相同车速下比较。快速变化可能表示侧滑。"
                "水平速度低于 2 m/s 时留空。"
            ),
            "beta_rad": "以弧度表示的车身侧偏角。按车身坐标系速度计算 atan2(v_lat, v_long)，相对车身向右运动为正。与 beta_deg 表示同一角度，解读方法见该通道。",
            "understeer_index": (
                "d × (yaw_theoretical − yaw_measured) / |yaw_theoretical|。d 为实测横摆角速度的符号。"
                "当实测值的绝对值小于 0.02 rad/s 时，使用理论值的符号。无论左右弯，0 都表示符合参考值。正值提示转向不足，负值提示转向过度。+1 表示未旋转，"
                "低于 −1 表示旋转方向与转向相反。车速低于 5 m/s 或转角小于 0.02 rad 时留空。"
            ),
            "transfer_long_n_real": (
                "纵向载荷转移量（N）。Studio "
                "将四个车轮当前的总载荷乘以静止时前轴的重量占比，再减去前轴当前载荷。正值表示载荷后移，负值表示前移。请在多圈的同一路段与 "
                "transfer_long_n_theoretical 对比。后者由加速度和车辆参数估算。仅凭两条曲线的差异无法确定原因。"
            ),
            "transfer_lat_n_real": (
                "从右轮转移到左轮的实测载荷（N），等于（左侧载荷 − 右侧载荷）/ 2。右弯为正，此时左侧为外侧。左弯为负。与 "
                "transfer_lat_n_theoretical（m · a_lat · h_cg / 轮距）叠加比较。对照各轴左右轮载荷即可了解各轴的贡献。"
            ),
            "transfer_long_n_theoretical": (
                "刚体模型估算的纵向载荷转移（N），按 m · a_long · h_cg / 轴距计算。加速时向后转移为正，制动时为负。与 "
                "transfer_long_n_real 定义和正负方向一致，可叠加比较。"
            ),
            "transfer_lat_n_theoretical": (
                "刚体模型估算的横向载荷转移（N），按 m · a_lat · h_cg / 平均轮距计算。右弯时载荷转向左轮，为正值。与 "
                "transfer_lat_n_real 定义和正负方向一致，可叠加比较。"
            ),
            "load_total_n": "四轮垂直载荷之和，单位为 N。注意坡顶和低洼处的变化。结合各轮载荷和接地标志判断车轮是否离地。",
            "load_front_frac": "前轴载荷除以总垂直载荷。对比直道匀速时的读数与相近车速下的制动峰值。下压力和配重都会影响基准值。",
            "load_left_frac": "左侧载荷占总载荷的比例（0–1）。右弯时左侧载荷增加，增幅受横向加速度和重心高度影响。",
            "load_diag_fl_rr_frac": "(FL + RR) / 总垂直载荷。与平坦直道上的同一对角载荷占比对照。转弯、路肩和不平路面均会改变此值，仅凭与 0.5 的偏差无法判断底盘扭曲。",
            "brake_bias_front_real": "前轮纵向力之和除以四轮纵向力之和。刹车踏板超过 5 % 且总和非零时显示。两轴施力方向相反时，比例可能超出 0–1。此项反映轮胎的实际受力分配，可能与制动力分配设置不同。",
            "ffb_load_ratio": (
                "转向力矩绝对值除以参考力矩。优先使用指定的固定值，其次使用车辆的 steer_torque_ref_nm，最后使用实测绝对值的第 99.5 "
                "百分位数（通常按一圈统计）。跨圈对比须使用相同参考值。超过 1 并不能证明力反馈已削波。"
            ),
            "steer_rate_rads": "车轮目标转角的变化率，单位为 rad/s。向左转为正，向右转为负。结合横摆角速度和弯中走线查看突变。",
            "throttle_rate_per_s": "油门输入每秒的变化率。踩下时为正，松开时为负。以 1/s 的速率持续变化一秒，相当于踏板走完全行程。比较峰值和驱动轮滑移。",
            "brake_rate_per_s": "制动输入每秒的变化率。踩下时为正，松开时为负。对照转角和前轮载荷查看松刹车的过程，了解转向入弯时制动仍持续多久。",
            "overlap_brake_throttle": "油门和制动同时超过 5 % 时触发。检查重叠发生的位置及持续时间，区分降挡时短暂补油和弯中长时间同时踩下两块踏板。",
            "steer_reversal_rate_hz": "每秒改变转向操作方向的次数，默认统计最近一秒。换向前后，车轮目标转角朝两个方向的变化量都要达到 0.5° 才计一次。向左打方向后往回收也算换向，无需越过中位。对比同一弯道的多圈数据，区分反复修正和主动变向。",
            "g_total_g": (
                "水平合加速度，以 g 表示，计算式为 √(a_long² + a_lat²) / g。它反映制动、加速和转弯的综合强度。请在速度和走线相近时比较。"
                "要估算各轮胎用了多少抓地力，还要查看其受力与载荷。"
            ),
            "susp_compression_front_avg_m": "前轴左右悬架的平均压缩量，单位为米。对比制动前和制动时的数值。压缩量增大可能使离地间隙减小，但仅凭这个值无法判断底盘是否触地。",
            "susp_compression_rear_avg_m": "后轴左右悬架的平均压缩量，单位为米。出弯加速时，结合前轴压缩量和后轮载荷观察其变化。绝对离地间隙还取决于车辆几何结构。",
            "rake_compression_m": "前轴平均压缩量减去后轴平均压缩量，单位为米。正值表示前悬架压缩更多。两轴的静态偏移量可能不同，请对照稳定状态下的基准值观察俯仰变化。",
            "slip_angle_balance_rad": (
                "前轮 |tan(α)| 的平均值减去后轮相应的平均值。侧偏角较小时，tan(α) ≈ α（弧度）。正值表示前轮侧偏角更大，负值表示后轮更大。"
                "判断车辆平衡前请结合车轮载荷和横摆情况。"
            ),
            "brake_power_w": (
                "制动输入超过 5 % 时，功率为 max(0, −ΣF_long) × v，单位为瓦。F_long 为各轮胎的纵向力。车速优先使用对地速度，"
                "缺失时使用车速表读数。其他情况下功率为零。对时间积分可比较制动能量（焦耳）。此通道无法测量制动盘温度。"
            ),
            "throttle_reversal_rate_hz": "每秒改变油门踏板运动方向的次数，默认统计窗口为一秒。换向前后，踏板朝两个方向的移动量都要达到全行程的 2 % 才计一次。只分几次加深油门而没有回收不计数。对照驱动轮滑移查看反复松油门的时机。",
            "coasting": "油门和制动输入均低于 5 % 且车速超过 3 m/s。车速优先使用对地速度，缺失时使用车速表读数。对比松刹车到开始给油的间隔。发动机制动和空气阻力仍会令车辆减速。",
            "trail_brake_intensity": "制动输入乘以车轮目标转角的绝对值。无论向哪边打方向，非零值都表示同时制动和转向。对照前轮载荷和滑移出现的时机查看车辆反应。",
            "chassis_roll_per_lat_g_rad_per_g": "根据左右悬架行程相对低加速度基准的变化估算侧倾，单位为 rad/g。向弯外侧倾为正，与弯向无关。仅在横向加速度绝对值超过 2 m/s² 时显示。请在远离路肩的稳定路段比较。",
            "chassis_pitch_per_long_g_rad_per_g": "根据前后悬架行程相对低加速度基准的变化估算俯仰，单位为 rad/g。制动时车头下沉或加速时车尾下沉为正。仅在纵向加速度绝对值超过 2 m/s² 时显示。",
            "accel_x_road_mps2": "Studio 在 accel_long_mps2 上加上 g × sin(坡度角)，以补偿道路坡度。可用来对比上下坡加速表现。空气阻力和滚动阻力仍会影响结果。",
            "velocity_heading_rad": (
                "行进方向角为 atan2(vel_y, vel_x)，从世界坐标 +X 轴逆时针量起，以弧度表示。车头朝向则从 +Y 轴量起。仅在水平速度超过 1 m/s "
                "时提供。用 yaw_misalign_rad 比较行进方向和 track_heading_rad。"
            ),
            "yaw_misalign_rad": "行进方向减去赛道方向，以弧度表示，归一到 ±π 范围内。正值表示相对参考线向左行驶，负值表示向右。零表示与参考线平行同向，与横向偏移无关。车身侧偏角见 beta_deg。",
            "track_node": "赛道表中距车辆最近的行号，从终点节点（第 0 行）开始计数，与 LFS 文件中的节点编号不同。这是离散整数，适合作为关联数据的键，不宜用作纵轴。",
            "track_s_m": (
                "沿赛道参考线从终点节点起算的距离，单位为米。Studio 将车辆位置投影到参考线上，每次经过终点节点距离归零。投影值可能与 "
                "indexed_distance_m 不同，对比两圈时请使用同一距离来源。"
            ),
            "track_z_m": "车辆所在位置的赛道参考线高度（m），由前后两个节点插值得出。",
            "track_heading_rad": (
                "车辆所在位置的赛道参考线方向（弧度），在节点间插值得出。与 velocity_heading_rad 一样，从世界坐标 +X 轴逆时针量起，车头朝向则从 "
                "+Y 轴量起。yaw_misalign_rad 表示相对此方向的行进角度。"
            ),
            "track_curvature_1_per_m": "赛道参考线的有符号曲率 κ，单位为 1/m。左弯为正，右弯为负，直道接近零。半径为 1/|κ|。",
            "track_radius_m": "赛道参考线半径，单位为米，计算式为 1/|κ|，上限为 1,000 km。半径越小，弯道越急。实际走线半径可能不同，仅凭此通道无法预测过弯速度。",
            "track_slope_pct": "车辆所在位置的赛道坡度（%），即沿参考线的高度变化与水平距离之比。上坡为正。结合 accel_long_mps2 可消除坡度影响。",
            "track_width_m": "可行驶区域的宽度，单位为米，在赛道节点之间插值得出。此区域与目视可见的沥青路面或 LFS 判定的赛道界限可能不同。",
            "track_offset_m": "车辆横向位置（m），即到赛道参考线的垂直距离。沿行进方向向右为正，向左为负。对比不同圈可看出在哪里用了更多路面。可行驶区域的宽度为 track_width_m，参考线不一定居中。",
            "segment_kind": "当前路段的类别标签为直道（straight）、左弯（left）或右弯（right）。可按路段类型分组统计。",
            "segment_id": "当前路段（直道或弯道）的整数编号。第 0 段包含终点线，因此横跨一圈的开头和结尾。可用来按弯道汇总多圈或多组连续圈的指标。",
            "dl_tc_active": (
                "仪表盘上的牵引力控制灯。TC 限制动力时亮起，关闭 TC 后会常亮。短暂闪烁表示系统介入。若出弯时反复闪烁，请查看给油时驱动轮的滑移，并尝试更平缓地加油。"
                "没有此灯的车型始终为 0。"
            ),
            "dl_abs_active": (
                "仪表盘上的 ABS 灯。ABS 释放制动压力时亮起，关闭 ABS 后会常亮。短暂闪烁表示系统介入。对照制动输入和车轮滑移，"
                "判断它在直线制动时还是转向入弯时介入。没有此灯的车型始终为 0。"
            ),
            "dl_pit_limiter": "维修区限速器已开启。",
            "dl_handbrake": "手刹已拉起的警示灯。",
            "dl_shift_light": "LFS 报告的换挡提示灯。结合转速、实际换挡时机和换挡后的加速度查看亮灯时机。仅凭此灯无法确定最快的换挡点。",
            "dash_lights": "OutGauge 的 DashLights 位掩码，表示该车仪表盘装有哪些指示灯。同一辆车的此值固定，无法反映单圈情况。dl_* 通道由 show_lights 解码得到。",
            "show_lights": "OutGauge 的 ShowLights 位掩码，表示当前亮着的指示灯。各个 DL_x 位与 dash_lights 相同。dl_* 通道对应各个独立位。",
            "ctx_wind": "InSim 提供的场次风力设置。0 为无风，1 为弱风，2 为强风。此值仅代表设置，LFS 不提供实际风速和风向。",
            "dl_oil_warn": "OutGauge 的 ShowLights 中的机油压力警告灯。此位仅表示灯是否亮起。LFS 在相关通道中没有提供可用的机油压力或油温读数。",
            "dl_battery_warn": "蓄电池或发电机警告灯。",
            "dl_fullbeam": "远光灯已开启。",
            "dl_signal_l": "左转向灯。",
            "dl_signal_r": "右转向灯。",
        },
        suffixes=(
            (
                "_susp_deflect_m",
                "该轮悬架相对于无载位置的压缩量，单位为米。对照四条曲线，查看制动、转弯和路肩对悬架的影响。单侧出现尖峰可能是因为颠簸或压上了路肩。",
            ),
            (
                "_vertical_load_n",
                "垂直于路面的载荷，单位为牛顿。接近零表示轮胎承载很少。请用该轮的 touching 标志确认是否接地。对照各轴左右轮载荷查看载荷转移。",
            ),
            (
                "_slip_ratio",
                "纵向滑移率。零表示纯滚动。正值表示车轮转速高于纯滚动所需的转速，负值表示低于该转速。在车轮载荷相近时比较纵向力，观察滑移增加到何种程度后纵向力不再增加。",
            ),
            (
                "_tan_slip_angle",
                "车轮指向与实际行进方向夹角的正切值。用 atan 可还原为弧度。在车轮载荷相近时比较横向力。横向力达到峰值时的侧偏角随轮胎和工况而变。",
            ),
            (
                "_x_force_n",
                (
                    "该轮沿车身 X 轴的力，单位为牛顿，向右为正。车轮转向时，它包含轮胎横向力和纵向力的分量。查看车轮坐标系下的力，请使用 tyre_lat_force 和 "
                    "tyre_long_force 通道。"
                ),
            ),
            (
                "_y_force_n",
                (
                    "OutSim 提供的该轮沿车身前向作用于车辆的力（N）。车轮转向时，部分转弯力（F_lat·sin(steer)）会计入此项，看起来像制动。请用 "
                    "tyre_long_force 通道查看驱动力和制动力。"
                ),
            ),
            (
                "_tyre_lat_force_n",
                "轮胎横向力，单位为牛顿，相对轮胎向右为正。Studio 按该轮转角旋转车身坐标系中的力。在把曲线平台视为抓地力极限前，请在载荷和制动程度相近时对照横向力与侧偏角。",
            ),
            (
                "_tyre_long_force_n",
                "接地印迹处沿轮胎滚动方向的纵向力（N）。向前驱动为正，制动为负。自由滚动的车轮即使转弯时也接近零。按摩擦椭圆模型，横向力较大时，可同时施加的最大纵向力会降低。",
            ),
            (
                "_ang_vel_rads",
                "车轮角速度，单位为 rad/s。乘以有效滚动半径可估算胎面线速度。转弯时四轮的行进速度可能不同，判断纵向滑移请使用该轮的滑移率。",
            ),
            (
                "_lean_rel_road_rad",
                "车轮相对于路面的外倾角，以弧度表示。请在弯道同一位置与轮胎载荷和横向力对照。悬架运动时角度会变化。",
            ),
            (
                "_air_temp_c",
                "轮胎内部空气温度，单位为 °C。在多圈中比较同一车轮在赛道同一位置的温度。温度上升时一并检查滑移和载荷。OutSim 和 OutGauge 不单独提供胎面或胎体温度。",
            ),
            (
                "_slip_fraction",
                "轮胎接地印迹中发生滑动的比例，范围为 0 到 1。接近 1 表示几乎整个接地印迹都在滑动。结合滑移率和侧偏角，判断是纵向滑移、横向滑移还是两者同时发生。",
            ),
            (
                "_touching",
                "轮胎接触表面时为 1，离地时为 0。可据此过滤车轮腾空时其他已失去意义的轮胎通道数据。",
            ),
            (
                "_steer_rad",
                "单个车轮的转角，以弧度表示，向左为正。前束和转向几何会使各轮转角不同。请对照同一时刻两个前轮的转角和 input_steer。",
            ),
            (
                "_lockup",
                "车速达到 25 km/h 后，若承载且接地的轮胎至少有 95 % 的接地印迹在滑动，且纵向负滑移足够大，Studio 就会标记抱死。此时可能同时发生横向滑移，车轮也可能仍在转动。",
            ),
            (
                "_wheelspin",
                "承载且接地的轮胎至少有 95 % 的接地印迹在滑动，且纵向正滑移足够大时，Studio 会标记空转。空转和侧滑可能同时发生。请查看油门和车轮载荷。",
            ),
            (
                "_sliding",
                "车速达到 3 m/s 后，若承载且接地的轮胎至少有 95 % 的接地印迹在滑动，且横向滑移足够大，Studio 就会标记侧滑。此时可能同时发生纵向滑移。请对照同一时刻的前后轮。",
            ),
            (
                "_susp_speed_mps",
                "悬架压缩量的变化率，单位为 m/s，压缩为正，回弹为负。减振器直方图中的高低速指悬架运动速度。将峰值归因于路肩或车身运动之前，请先检查峰值出现的赛道位置。",
            ),
        ),
        prefixes=(
            (
                "friction_use_",
                (
                    "轮胎摩擦椭圆利用率估算值，计算式为 √((F_long / (μ_long × Fz))² + (F_lat / (μ_lat × Fz))²)。Fz "
                    "为包含下压力在内的实测载荷。轮胎系数来自车辆配置。1 代表模型极限，超过 1 时请检查滑移、载荷变化和假定系数。车轮离地、载荷低于 50 N "
                    "或低于该轮静载荷的 10 % 时留空。"
                ),
            ),
            (
                "tyre_work_w_",
                (
                    "该轮胎的滑移功率估算值，单位为瓦，计算式为 v × (|F_long × slip_ratio| + |F_lat × tan(α)|)。"
                    "车速优先使用对地速度，缺失时使用车速表读数。对各轮分别按时间积分可估算能量（焦耳）。此通道无法测量磨损或预测胎压。"
                ),
            ),
        ),
        groups={
            "Vehicle": "车辆基本状态，包括 OutGauge 的车速表读数和 OutSim 的实际对地速度。",
            "Engine": "动力系统通道。OutGauge 提供转速、挡位、燃油和增压值，OutSim 提供发动机角速度和可用扭矩。LFS 将发动机温度、机油温度和机油压力字段保留为 0。",
            "Driver": "踏板、手刹、车轮目标转角和转向力矩。对比不同圈在同一位置的操作时机和车辆反应。",
            "Chassis": "OutSim 的加速度、速度、角速度和姿态。地图坐标轴分别指向东（X）、北（Y）和上（Z）。Studio 根据车头朝向将水平分量转换为车身纵向和横向分量。",
            "Suspension": "各轮的悬架行程、垂直载荷、减振器速度和转角。",
            "Tyre": "各轮胎的滑移率、侧偏角正切值、受力、胎内气温和接地状态。",
            "Aids": "OutGauge 报告的仪表指示灯。DashLights 列出该车装有的灯，ShowLights 给出当前状态。TC 或 ABS 指示灯常亮可能表示该辅助功能已关闭。",
            "Derived": "Studio 从 OutSim 和 OutGauge 原始通道计算出的指标，包括转向不足指数、载荷转移和摩擦利用率等。",
            "Lap": "时间和圈内相对距离，用作横轴并对齐不同圈的曲线。",
            "Track": "车辆投影位置的赛道几何数据，包括曲率、半径、坡度、可行驶区域宽度及车辆相对参考线的横向偏移。",
            "Context": "每个采样点随附的场次信息，包括车辆、赛道、天气和风力设置，以及 InSim 提供的当前画面中车辆的最新单圈和分段数据。用这些字段对采集数据分组，并识别场次变化。",
        },
        default="",
    ),
    focus=ChannelHelp(
        columns={
            "speed_ms": (
                "与 ground_speed_ms 比较。两种速度出现偏差时，检查各轮的滑移率。",
                "制动时车速表读数偏低可能意味着抱死。出弯时读数偏高可能意味着空转。",
            ),
            "ground_speed_ms": (
                "比较最低车速和出弯后固定位置的车速，检查下一个制动点的时间差。",
                "若更快入弯让你更晚才能全油门，请比较随后直道上的车速。",
            ),
            "throttle": (
                "对照给油过程、驱动轮滑移和全油门持续时间。",
                "若出弯时车轮空转，尝试在回正方向的同时逐渐给油。",
            ),
            "brake": (
                "逐圈比较制动起点、松刹车的速度和入弯时的车速。",
                "若转向入弯时前轮抱死，请与前轮保持滚动的一圈比较松刹车的过程。",
            ),
            "input_steer": (
                "对照方向修正和横摆角速度，观察连续几圈在同一位置的车辆反应。",
                "若反复修正方向，请检查是否比更稳定的一圈更早转向或入弯速度更高。",
            ),
            "steer_torque_nm": (
                "加大转角时，对照转向力矩、前轮侧偏角、车轮载荷和横摆反应。",
                "若弯中方向盘变轻，请检查加大转角能否让走线收紧。",
            ),
            "accel_long_mps2": (
                "比较相同车速下的减速度，查看开始松刹车的时机。",
                "检查转向时如何松刹车，以及车辆是否保持稳定。",
            ),
            "accel_lat_mps2": (
                "比较相近车速下的横向加速度，同时检查走线、路面横坡和轮胎载荷。",
                "若某一圈的峰值更高，请检查出弯时是否也保持了更高的速度。",
            ),
            "understeer_index": (
                "对照入弯、弯心和出弯时的峰值与松刹车、给油的时机。",
                "若走线偏外，请检查入弯速度。若出弯时甩尾，请尝试更平缓地给油。",
            ),
            "brake_bias_front_real": (
                "车手松刹车时，对照前轴制动力占比、各轴载荷和车轮滑移。",
                "若入弯时车辆失稳，请与更稳定的一圈比较松刹车和开始转向的时机。",
            ),
        },
        suffixes=(
            (
                "_slip_ratio",
                (
                    "加速或制动时，在车轮载荷相近的情况下，检查滑移增大能否产生更大的纵向力。",
                    "检查更平缓地松刹车或给油能否减少滑移突变。",
                ),
            ),
            (
                "_tan_slip_angle",
                (
                    "在入弯、弯心和出弯时，对照前后轮侧偏角与轮胎受力。",
                    "若前轮滑动，请看加大转角能否改变走线，还是只会增加滑移。",
                ),
            ),
            (
                "_vertical_load_n",
                (
                    "在转向入弯和回正方向时，比较各轴内外侧车轮的载荷。",
                    "查看松刹车并转向时内侧车轮载荷的变化。",
                ),
            ),
            (
                "_susp_speed_mps",
                (
                    "比较压过路肩和稳定过弯时的悬架压缩与回弹速度。",
                    "若压上路肩后车辆弹跳，请比较不同走线上能多早重新给油。",
                ),
            ),
        ),
        prefixes=(
            (
                "friction_use_",
                (
                    "查看哪个车轮的估算利用率最高，并跨圈比较它的载荷和滑移。",
                    "若出弯时车轮空转，尝试再回正一些方向后才踩到全油门。",
                ),
            ),
            (
                "tyre_work_w_",
                (
                    "将各轮的估算能量损失与滑移事件和胎内气温变化对照。",
                    "查看连续几圈中哪些弯道会导致持续空转或滑动。",
                ),
            ),
        ),
        groups={
            "Driver": (
                "对比不同圈在同一位置的踏板和转向输入。",
                "找到总要做同一种修正的弯道，并比较入弯速度。",
            ),
            "Engine": (
                "比较一组连续圈中的转速、换挡点和油耗。仅使用信号有效的通道。",
                "比较不同圈在同一直道换挡后的加速度。",
            ),
            "Chassis": (
                "对照横摆角速度、横向加速度和转向输入，查看车辆的响应速度。",
                "查看车辆从哪里开始转向或走线偏外，再检查入弯速度和松刹车的时机。",
            ),
            "Suspension": (
                "比较压上路肩之前、期间和之后的悬架行程和车轮载荷。",
                "比较压过路肩的不同走线，查看哪条走线能让你用更少的方向修正重新加速。",
            ),
            "Tyre": (
                "比较连续几圈在同一位置的轮胎受力、滑移和载荷。",
                "检查反复出现的滑动是在制动、转向还是给油时开始的。",
            ),
            "Track": (
                "结合曲率和坡度，找出多圈中反复出现的制动点和出弯速度差异。",
                "利用几何数据为开始转向、弯心和出弯选定一致的参照点。",
            ),
        },
        default=(
            "对比不同圈在同一计时段的此通道数据，找出反复出现的差异。",
            "在曲线偏离参考圈的位置检查你的转向和踏板输入。",
        ),
    ),
)
