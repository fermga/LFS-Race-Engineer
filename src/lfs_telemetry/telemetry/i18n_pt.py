"""Portuguese channel labels, explanations and reading tips."""

from .channel_catalogue import ChannelCatalogue, ChannelHelp

PT = ChannelCatalogue(
    groups={
        "Driver": "Piloto",
        "Vehicle": "Veículo",
        "Engine": "Motor",
        "Chassis": "Chassis",
        "Suspension": "Suspensão",
        "Tyre": "Pneus",
        "Derived": "Calculados",
        "Track": "Circuito",
        "Aids": "Ajudas",
        "Context": "Contexto",
        "Lap": "Volta",
        "Other": "Outros",
    },
    labels={
        "Time": "Tempo",
        "Lap distance (driven)": "Distância percorrida na volta",
        "Track position": "Posição na pista",
        "Speed": "Velocidade",
        "Ground speed": "Velocidade no solo",
        "RPM": "RPM",
        "Gear": "Mudança",
        "Gear (raw)": "Mudança (bruta)",
        "Gear label": "Mudança (texto)",
        "Fuel": "Combustível",
        "Turbo": "Turbo",
        "Engine temp": "Temp. do motor",
        "Oil temp": "Temp. do óleo",
        "Oil pressure": "Pressão do óleo",
        "Engine speed (OutSim)": "Regime do motor (OutSim)",
        "Max torque at revs": "Binário máx. ao regime atual",
        "Throttle": "Acelerador",
        "Brake": "Travão",
        "Clutch": "Embraiagem",
        "Throttle (OutSim)": "Acelerador (OutSim)",
        "Brake (OutSim)": "Travão (OutSim)",
        "Clutch (OutSim)": "Embraiagem (OutSim)",
        "Steer (raw)": "Direção (bruta)",
        "Handbrake": "Travão de mão",
        "Steer Torque": "Binário de direção",
        "Ang. vel. X (world)": "Vel. ang. X (global)",
        "Ang. vel. Y (world)": "Vel. ang. Y (global)",
        "Roll rate": "Vel. de rolamento",
        "Pitch rate": "Vel. de cabeceio",
        "Yaw rate": "Vel. de guinada",
        "Heading": "Orientação",
        "Pitch": "Cabeceio",
        "Roll": "Rolamento",
        "Accel. X (world)": "Acel. X (global)",
        "Accel. Y (world)": "Acel. Y (global)",
        "Long. accel": "Acel. longitudinal",
        "Lat. accel": "Acel. lateral",
        "Vert. accel": "Acel. vertical",
        "Vel. X (world)": "Vel. X (global)",
        "Vel. Y (world)": "Vel. Y (global)",
        "Vel. Z": "Vel. Z",
        "Long. velocity": "Vel. longitudinal",
        "Lat. velocity": "Vel. lateral",
        "Pos. X": "Pos. X",
        "Pos. Y": "Pos. Y",
        "Pos. Z": "Pos. Z",
        "Yaw rate (th)": "Vel. de guinada teórica",
        "Understeer idx": "Índice de subviragem",
        "Sideslip β": "Deriva β",
        "Sideslip β (rad)": "Deriva β (rad)",
        "Long. transfer": "Transf. longitudinal",
        "Lat. transfer": "Transf. lateral",
        "Long. transfer (th)": "Transf. long. teórica",
        "Lat. transfer (th)": "Transf. lat. teórica",
        "Total load": "Carga total",
        "Front load frac": "Fração dianteira",
        "Left load frac": "Fração esquerda",
        "Diag FL/RR frac": "Fração diagonal FL/RR",
        "Brake bias front": "Travagem dianteira",
        "FFB load": "Carga do FFB",
        "Steer rate": "Velocidade da direção",
        "Steer reversals": "Inversões da direção",
        "Throttle rate": "Vel. do acelerador",
        "Brake rate": "Vel. do travão",
        "Brake/throttle overlap": "Sobreposição travão/acelerador",
        "g-force total": "Aceleração total em g",
        "Front compression": "Compressão dianteira",
        "Rear compression": "Compressão traseira",
        "Rake (Δ compression)": "Inclinação (Δ compressão)",
        "Slip balance (F−R)": "Deriva (dianteira − traseira)",
        "Brake power": "Potência de travagem",
        "Throttle reversals": "Inversões do acelerador",
        "Coasting": "Avanço por inércia",
        "Trail-brake intensity": "Travagem em curva",
        "Roll compliance": "Rolamento por g",
        "Pitch compliance": "Cabeceio por g",
        "Long. accel (road)": "Acel. longitudinal na pista",
        "Course": "Rumo",
        "Course vs track": "Rumo face à pista",
        "Track node": "Nó da pista",
        "Track s": "Distância na pista",
        "Track elevation": "Altitude da pista",
        "Track heading": "Orientação da pista",
        "Track curvature": "Curvatura da pista",
        "Track radius": "Raio da pista",
        "Track slope": "Declive da pista",
        "Track width": "Largura da pista",
        "Lateral offset": "Desvio lateral",
        "Segment id": "ID do trecho",
        "Segment kind": "Tipo de trecho",
        "Dash lights (fitted)": "Luzes instaladas",
        "Dash lights (lit)": "Luzes acesas",
        "TC lamp": "Luz do TC",
        "ABS lamp": "Luz do ABS",
        "Handbrake on": "Travão de mão ativo",
        "Pit limiter": "Limitador das boxes",
        "Oil warning": "Aviso de óleo",
        "Battery warn": "Aviso de bateria",
        "Indicator L": "Pisca esquerdo",
        "Indicator R": "Pisca direito",
        "Full beam": "Máximos",
        "Shift light": "Luz de mudança",
        "Car": "Carro",
        "OutGauge flags": "Indicadores OutGauge",
        "OutGauge PLID": "PLID do OutGauge",
        "Track": "Circuito",
        "Weather": "Meteorologia",
        "Wind": "Vento",
        "Viewed PLID": "PLID em imagem",
        "Viewed car": "Carro em imagem",
        "Session type": "Tipo de sessão",
        "Race laps (code)": "Voltas de corrida (código)",
        "Qualifying length": "Duração da qualificação",
        "LFS version": "Versão do LFS",
        "Laps completed": "Voltas concluídas",
        "Last lap time": "Tempo da última volta",
        "Last split 1": "Último parcial 1",
        "Last split 2": "Último parcial 2",
        "Last split 3": "Último parcial 3",
        "Last HLVC code": "Último código HLVC",
        "Last HLVC": "Última infração HLVC",
        "Last HLVC speed": "Vel. na última infração HLVC",
        "Handicap mass": "Lastro",
        "Intake restriction": "Restrição de admissão",
        "Tyre compounds": "Compostos dos pneus",
        "Object hits": "Impactos com objetos",
        "Pit stops": "Paragens nas boxes",
        "Session number": "Número da sessão",
        "Susp. travel": "Curso da suspensão",
        "Vert. load": "Carga vertical",
        "Slip ratio": "Deslizamento longitudinal",
        "tan(α)": "tan(α)",
        "Force X (car)": "Força X (carro)",
        "Force Y (car)": "Força Y (carro)",
        "Tyre long. force": "Força long. no pneu",
        "Tyre lat. force": "Força lat. no pneu",
        "Wheel ω": "ω da roda",
        "Camber rel.": "Cambagem relativa",
        "Tyre air temp": "Temp. do ar no pneu",
        "Slip frac": "Fração em deslizamento",
        "Touching": "Em contacto",
        "Wheel steer": "Ângulo da roda",
        "Friction use": "Uso de aderência",
        "Tyre work": "Potência dissipada no pneu",
        "Susp. speed": "Vel. do amortecedor",
        "Lockup": "Bloqueio",
        "Wheelspin": "Patinagem",
        "Sliding": "Deslizamento lateral",
    },
    descriptions={
        "LFS clock of the sample": "Instante da amostra no relógio do LFS",
        "Distance the car has travelled since the start/finish line": "Distância percorrida pelo "
        "carro desde a linha de meta",
        "Position on the track ruler; wraps to 0 once per lap": "Posição na referência de distância "
        "da pista, volta a zero em cada "
        "volta",
        "Speedometer (from wheel rotation): drops under lock-up, overshoots under wheelspin": "Velocímetro "
        "calculado "
        "pela "
        "rotação "
        "das "
        "rodas. "
        "Marca "
        "menos "
        "em "
        "bloqueio "
        "e "
        "mais "
        "em "
        "patinagem",
        "Speed over the ground: magnitude of the OutSim velocity vector": "Velocidade em relação ao "
        "solo, módulo do vetor de "
        "velocidade do OutSim",
        "Engine speed": "Regime do motor",
        "Canonical LFS gear (-1=R, 0=N, 1..N=forward)": "Mudança no formato do LFS (−1 = "
        "marcha-atrás, 0 = ponto morto, 1 a N = "
        "avanço)",
        "OutGauge gear byte: 0=R, 1=N, 2=1st (see gear_lfs)": "Byte de mudança do OutGauge (0 = "
        "marcha-atrás, 1 = ponto morto, 2 = "
        "primeira, ver gear_lfs)",
        "Gear as text: R, N, 1, 2, ...": "Mudança em texto (R, N, 1, 2, …)",
        "Fuel level (0..1)": "Nível de combustível (0 a 1)",
        "Turbo boost": "Pressão de sobrealimentação",
        "Always 0 in LFS. No usable OutGauge reading": "Sempre 0 no LFS. Sem leitura útil no "
        "OutGauge",
        "Engine angular velocity (rpm × 2π/60)": "Velocidade angular do motor (RPM × 2π/60)",
        "Engine torque available at full throttle at the current revs": "Binário disponível a fundo "
        "ao regime atual",
        "Throttle pedal (0..1)": "Pedal do acelerador (0 a 1)",
        "Brake pedal (0..1)": "Pedal do travão (0 a 1)",
        "Clutch pedal (0..1)": "Pedal da embraiagem (0 a 1)",
        "Throttle input from OutSim (0..1)": "Comando do acelerador no OutSim (0 a 1)",
        "Brake input from OutSim (0..1)": "Comando do travão no OutSim (0 a 1)",
        "Clutch input from OutSim (0..1)": "Comando da embraiagem no OutSim (0 a 1)",
        "Steering input as road-wheel angle (+ = left); not the steering-wheel angle": "Comando de "
        "direção "
        "expresso no "
        "ângulo das "
        "rodas (+ à "
        "esquerda), "
        "distinto do "
        "ângulo do "
        "volante",
        "Handbrake input (0..1)": "Travão de mão (0 a 1)",
        "Steering torque on the front wheels (LFS force feedback is proportional to it)": "Binário "
        "de "
        "direção "
        "nas rodas "
        "dianteiras, "
        "proporcional "
        "à "
        "resposta "
        "de força "
        "do LFS",
        "World X (east) component of the angular velocity; not a roll or pitch rate": "Componente X "
        "global (este) "
        "da velocidade "
        "angular, "
        "distinta do "
        "rolamento e "
        "do cabeceio",
        "World Y (north) component of the angular velocity; not a roll or pitch rate": "Componente Y "
        "global "
        "(norte) da "
        "velocidade "
        "angular, "
        "distinta do "
        "rolamento e "
        "do cabeceio",
        "+ = anticlockwise from above (turning left)": "Positivo no sentido contrário ao dos "
        "ponteiros do relógio visto de cima (virar à "
        "esquerda)",
        "Car frame: rotation about the car's nose (+ = right side going down)": "Rotação em torno do "
        "eixo longitudinal "
        "do carro (+ lado "
        "direito desce)",
        "Car frame: rotation about the car's lateral axis (+ = nose going up)": "Rotação em torno do "
        "eixo transversal do "
        "carro (+ frente "
        "sobe)",
        "Anticlockwise from above; 0 = nose along world +Y": "Sentido contrário ao dos ponteiros do "
        "relógio visto de cima. Zero quando a "
        "frente aponta para +Y global",
        "+ = nose up; includes the road gradient": "Positivo quando a frente sobe. Inclui o declive "
        "da pista",
        "+ = right side down; includes the road banking": "Positivo quando o lado direito desce. "
        "Inclui a inclinação transversal do piso",
        "World X (east) component; not the car's longitudinal axis": "Componente X global (este), "
        "distinta do eixo longitudinal "
        "do carro",
        "World Y (north) component; not the car's lateral axis": "Componente Y global (norte), "
        "distinta do eixo lateral do carro",
        "World Z, + = up (gravity not included)": "Eixo Z global, positivo para cima, sem gravidade",
        "Longitudinal acceleration, positive towards the front of the car": "Aceleração "
        "longitudinal, positiva "
        "para a frente do carro",
        "Car frame: +right": "Eixos do carro, positivo para a direita",
        "World X (east) velocity": "Velocidade no eixo X global (este)",
        "World Y (north) velocity": "Velocidade no eixo Y global (norte)",
        "World Z (up) velocity": "Velocidade no eixo Z global (cima)",
        "Car frame: +forward": "Eixos do carro, positivo para a frente",
        "Car frame: +right (sideways motion)": "Eixos do carro, movimento lateral positivo para a "
        "direita",
        "World X (east) position": "Posição no eixo X global (este)",
        "World Y (north) position": "Posição no eixo Y global (norte)",
        "World Z (up) position": "Posição no eixo Z global (cima)",
        "Body yaw rate (z)": "Velocidade de guinada da carroçaria (z)",
        "Neutral-steer yaw rate from steered angle": "Guinada teórica neutra a partir do ângulo de "
        "direção",
        "Missing share of the neutral-steer yaw rate: + understeer, − oversteer": "Fração em falta "
        "da guinada neutra "
        "(+ subviragem, − "
        "sobreviragem)",
        "atan2(v_lat, v_long); + = moving towards the car's right; NaN below 2 m/s": "atan2(v_lat, "
        "v_long), "
        "positivo para "
        "a direita do "
        "carro. NaN "
        "abaixo de 2 "
        "m/s",
        "Load moved front → rear, from the wheel loads (+accel, −brake)": "Transferência da frente "
        "para trás a partir da "
        "carga nas rodas (+ "
        "aceleração, − travagem)",
        "Load moved right → left, from the wheel loads (+ in right-handers)": "Transferência da "
        "direita para a "
        "esquerda a partir da "
        "carga nas rodas (+ em "
        "curvas à direita)",
        "Load moved front → rear, rigid-body estimate m·a_long·h/L": "Transferência da frente para "
        "trás estimada por corpo "
        "rígido, m·a_long·h/L",
        "Load moved right → left, rigid-body estimate m·a_lat·h/track": (
            "Transferência da direita para a esquerda estimada pelo modelo de corpo rígido, "
            "m·a_lat·h/largura da via"
        ),
        "Sum of vertical loads": "Soma das cargas verticais",
        "Front axle share of the total load": "Fração da carga total no eixo dianteiro",
        "Left side share of the total load": "Fração da carga total no lado esquerdo",
        "FL + RR share of the total load (cross weight)": "Fração da carga total em FL + RR (peso "
        "cruzado)",
        "Front share of net longitudinal tyre force with brake input above 5 %": "Fração dianteira "
        "da força "
        "longitudinal "
        "resultante dos "
        "pneus com mais de "
        "5 % de travão",
        "Absolute steering torque divided by the reference torque": "Valor absoluto do binário da "
        "direção dividido pelo binário "
        "de referência",
        "d(input_steer)/dt": "Derivada d(input_steer)/dt",
        "Steering direction changes of at least 0.5° (road wheels) per second": "Inversões de "
        "direção de pelo "
        "menos 0,5° nas "
        "rodas por segundo",
        "d(throttle)/dt": "Derivada d(throttle)/dt",
        "d(brake)/dt": "Derivada d(brake)/dt",
        "throttle>0.05 ∧ brake>0.05 at the same time": "Acelerador e travão acima de 0,05 em "
        "simultâneo",
        "sqrt(a_long²+a_lat²)/g; friction-circle headline magnitude": "Módulo no círculo de "
        "aderência, "
        "sqrt(a_long²+a_lat²)/g",
        "Mean front-axle suspension compression": "Compressão média da suspensão dianteira",
        "Mean rear-axle suspension compression": "Compressão média da suspensão traseira",
        "Mean front suspension compression minus mean rear compression": "Compressão média dianteira "
        "menos a traseira",
        "Mean |tan(α)| at the front minus the rear. Small-angle approximation": (
            "Média de |tan(α)| das rodas dianteiras menos a das traseiras. Aproximação para "
            "ângulos pequenos"
        ),
        "Estimated braking power from net longitudinal tyre force and speed": "Potência de travagem "
        "estimada pela força "
        "longitudinal "
        "resultante nos pneus "
        "e pela velocidade",
        "Throttle direction changes of at least 2 % of travel per second": "Inversões do acelerador "
        "de pelo menos 2 % do "
        "curso por segundo",
        "throttle<0.05 ∧ brake<0.05 ∧ ground speed>3 m/s": "Acelerador < 0,05 ∧ travão < 0,05 ∧ "
        "velocidade no solo > 3 m/s",
        "brake × |input_steer| combines brake and steering inputs": "Produto do travão pelo valor "
        "absoluto do comando de direção",
        "Suspension roll per g of lateral acceleration (+ = rolls away from the corner)": "Rolamento "
        "da "
        "suspensão "
        "por g "
        "lateral "
        "(+ para o "
        "exterior "
        "da curva)",
        "Suspension pitch per g of longitudinal acceleration (+ = dive / squat)": "Cabeceio da "
        "suspensão por g "
        "longitudinal (+ "
        "compressão "
        "dianteira ao "
        "travar ou "
        "traseira ao "
        "acelerar)",
        "Longitudinal acceleration corrected for the slope of the track": "Aceleração longitudinal "
        "corrigida pelo declive da "
        "pista",
        "Direction of travel, atan2(vel_y, vel_x): anticlockwise from world +X": "Rumo, atan2(vel_y, "
        "vel_x), no sentido "
        "contrário ao dos "
        "ponteiros do "
        "relógio a partir "
        "de +X global",
        "Direction of travel minus track direction (+ = heading to the track's left)": "Rumo menos a "
        "orientação "
        "da pista (+ "
        "para a "
        "esquerda da "
        "pista)",
        "Nearest row of the track table (0 = finish node)": "Linha mais próxima na tabela da pista "
        "(0 = nó da meta)",
        "Distance along the track line from the finish node": "Distância ao longo do traçado desde o "
        "nó da meta",
        "Height of the track line, interpolated": "Altitude interpolada do traçado",
        "Direction of the track line, interpolated": "Orientação interpolada do traçado",
        "+left, -right": "Positivo à esquerda e negativo à direita",
        "1/|curvature|, capped at 1e6 m": "Inverso do módulo da curvatura, limitado a 1e6 m",
        "100 · rise / horizontal run": "100 × desnível / distância horizontal",
        "Width of the drive corridor, interpolated": "Largura interpolada da faixa de condução",
        "Signed distance to the track line, + = right": "Distância com sinal à linha do traçado (+ à "
        "direita)",
        "Geometry segment index": "Índice do trecho geométrico",
        "straight, left or right": "Reta, curva à esquerda ou à direita",
        "OutGauge DashLights: lamps this dashboard has (DL_x bit mask)": "Luzes disponíveis no "
        "painel segundo DashLights "
        "do OutGauge (máscara DL_x)",
        "OutGauge ShowLights: lamps currently on (DL_x bit mask)": "Luzes acesas segundo ShowLights "
        "do OutGauge (máscara DL_x)",
        "Lit while traction control intervenes, and all the time when it is switched off": "Acesa "
        "durante "
        "a "
        "intervenção "
        "do "
        "controlo "
        "de "
        "tração e "
        "continuamente "
        "se "
        "estiver "
        "desativado",
        "Lit while ABS intervenes, and all the time when it is switched off": "Acesa durante a "
        "intervenção do ABS e "
        "continuamente se "
        "estiver desativado",
        "Handbrake lamp lit": "Luz do travão de mão acesa",
        "Pit speed limiter lamp lit": "Luz do limitador das boxes acesa",
        "Oil pressure warning lamp lit": "Luz de pressão do óleo acesa",
        "Battery warning lamp lit": "Luz da bateria acesa",
        "Left turn signal lit": "Indicador esquerdo aceso",
        "Right turn signal lit": "Indicador direito aceso",
        "Full beam lamp lit": "Luz de máximos acesa",
        "Shift light lit": "Luz de mudança acesa",
        "Car code from OutGauge (e.g. XFG, or a mod's id)": "Código do carro no OutGauge (ex. XFG ou "
        "ID de um mod)",
        "OG_x bits: keys held, display units": "Bits OG_x para teclas premidas e unidades "
        "apresentadas",
        "Player id of the car OutGauge reports": "ID do piloto do carro indicado pelo OutGauge",
        "Track code from InSim (e.g. BL1)": "Código do circuito no InSim (ex. BL1)",
        "InSim weather index of the track (0, 1, 2...)": "Índice meteorológico do circuito no InSim "
        "(0, 1, 2…)",
        "InSim wind setting: 0 = off, 1 = weak, 2 = strong": "Vento no InSim (0 = sem vento, 1 = "
        "fraco, 2 = forte)",
        "InSim player id of the viewed car": "ID InSim do piloto do carro observado",
        "Car of the viewed player": "Carro do piloto em imagem",
        "InSim RaceInProg: 0 = no race, 1 = race, 2 = qualifying": "RaceInProg do InSim (0 = sem "
        "corrida, 1 = corrida, 2 = "
        "qualificação)",
        "InSim RaceLaps codes. 0 = practice, 1–99 = lap count, 100–190 = 100–1000 laps in steps of 10, 191–238 = 1–48 hours, 255 = timing off": "Códigos "
        "RaceLaps "
        "do "
        "InSim. "
        "0 "
        "= "
        "treinos, "
        "1–99 "
        "= "
        "número "
        "de "
        "voltas, "
        "100–190 "
        "= "
        "100 "
        "a "
        "1000 "
        "voltas "
        "em "
        "passos "
        "de "
        "10, "
        "191–238 "
        "= "
        "1 "
        "a "
        "48 "
        "horas, "
        "255 "
        "= "
        "sem "
        "cronometragem",
        "InSim QualMins (0 in a race)": "QualMins do InSim (0 em corrida)",
        "LFS version reported by InSim": "Versão do LFS indicada pelo InSim",
        "Laps completed by the viewed car": "Voltas concluídas pelo carro em imagem",
        "Last lap time from InSim": "Tempo da última volta no InSim",
        "Last split 1 time from InSim": "Último tempo do parcial 1 no InSim",
        "Last split 2 time from InSim": "Último tempo do parcial 2 no InSim",
        "Last split 3 time from InSim": "Último tempo do parcial 3 no InSim",
        "Last hot-lap violation: 0 ground, 1 wall, 4 speeding, 5 out of bounds": "Última infração em "
        "volta rápida (0 = "
        "piso, 1 = muro, 4 "
        "= excesso de "
        "velocidade, 5 = "
        "fora dos limites)",
        "Last hot-lap violation, as text": "Última infração em volta rápida em texto",
        "Car speed at the last hot-lap violation": "Velocidade do carro na última infração em volta "
        "rápida",
        "Added mass handicap": "Massa adicional de lastro",
        "Intake restriction handicap": "Restrição de admissão imposta ao motor",
        "InSim compound codes, rear-left|rear-right|front-left|front-right": "Códigos de composto "
        "InSim na ordem "
        "traseira esquerda, "
        "traseira direita, "
        "dianteira esquerda, "
        "dianteira direita",
        "Object hits counted so far in the capture": "Impactos com objetos contabilizados na captura "
        "até agora",
        "Pit stops counted so far in the capture": "Paragens nas boxes contabilizadas na captura até "
        "agora",
        "Session counter. A race restart or InSim reconnection starts a new lap sequence": "Contador "
        "de "
        "sessões. "
        "Reiniciar "
        "a "
        "corrida "
        "ou "
        "restabelecer "
        "o InSim "
        "inicia "
        "nova "
        "sequência "
        "de "
        "voltas",
        "Compression from unloaded": "Compressão em relação à posição sem carga",
        "Load perpendicular to the surface": "Carga perpendicular à superfície",
        "Longitudinal slip (+drive, -brake)": "Deslizamento longitudinal (+ tração, − travagem)",
        "Tangent of the tyre slip angle": "Tangente do ângulo de deriva do pneu",
        "Wheel force towards the car's right (car axes)": "Componente da força da roda no eixo lateral do carro, positiva para a direita",
        "Wheel force forwards (car axes)": "Componente da força da roda no eixo longitudinal do carro, positiva para a frente",
        "Wheel angular velocity": "Velocidade angular da roda",
        "Wheel lean relative to the road": "Inclinação da roda face à pista",
        "Temperature of the air inside the tyre": "Temperatura do ar no interior do pneu",
        "Sliding contact fraction": "Fração da zona de contacto em deslizamento",
        "1 = the tyre touches the ground": "1 quando o pneu toca no solo",
        "Steer angle incl. Ackermann and toe (+ left)": "Ângulo de direção com Ackermann e "
        "convergência (+ esquerda)",
        "Force along the tyre's rolling direction (+drive, -brake)": "Força no sentido de rolamento "
        "do pneu (+ tração, − travagem)",
        "Force across the tyre (+ = towards its right)": "Força transversal ao pneu (+ para a "
        "direita do pneu)",
        "Share of the tyre's friction ellipse in use (tyre μ × measured load); NaN when unloaded": "Fração "
        "utilizada "
        "da "
        "elipse "
        "de "
        "atrito "
        "(μ "
        "do "
        "pneu "
        "× "
        "carga "
        "medida). "
        "NaN "
        "sem "
        "carga",
        "Estimated power loss from tyre slip": "Potência dissipada estimada pelo deslizamento do "
        "pneu",
        "Damper velocity (>0 bump, <0 rebound)": "Velocidade do amortecedor (>0 compressão, <0 "
        "extensão)",
        "Lock-up detected from negative slip and sliding contact": "Bloqueio detetado pelo "
        "deslizamento negativo e a fração "
        "de contacto a deslizar",
        "Wheelspin detected from positive slip and sliding contact": "Patinagem detetada pelo "
        "deslizamento positivo e a "
        "fração de contacto a deslizar",
        "Lateral slide detected from slip angle and sliding contact": "Deslizamento lateral detetado "
        "pelo ângulo de deriva e a "
        "fração de contacto a deslizar",
    },
    headings={
        "Engineer focus": "Para o engenheiro",
        "Driver focus": "Para o piloto",
        "How to read it": "Como interpretar",
    },
    explanations=ChannelHelp(
        columns={
            "speed_ms": "Velocímetro do OutGauge em m/s. A rotação das rodas pode indicar menos "
            "velocidade em bloqueio e mais em patinagem. Use ground_speed_ms para comparar "
            "voltas quando disponível.",
            "ground_speed_ms": (
                "Velocidade em relação ao solo em m/s, calculada a partir das componentes do "
                "vetor velocidade do OutSim, incluindo a vertical quando disponível. Não "
                "depende da rotação das rodas. Compare com speed_ms para localizar diferenças "
                "na travagem e na aceleração."
            ),
            "rpm": "Regime do motor em rotações por minuto. Compare o regime antes e depois de cada "
            "passagem de caixa à mesma velocidade e com o mesmo acelerador.",
            "gear_lfs": "Mudança normalizada. −1 indica marcha-atrás, 0 é ponto morto e 1 em diante são "
            "mudanças de avanço. Compare as reduções com o travão, o regime e a patinagem "
            "das rodas motrizes.",
            "fuel": "Fração do depósito entre 0 e 1. Para estimar o consumo compare passagens "
            "consecutivas na meta e exclua as voltas de reabastecimento.",
            "eng_temp_c": "O LFS envia sempre 0 em EngTemp no OutGauge. Não é possível avaliar a "
            "temperatura do motor nem detetar sobreaquecimento neste canal.",
            "oil_temp_c": "O LFS envia 0 na temperatura do óleo. Não interprete este valor como uma "
            "temperatura medida.",
            "oil_pressure_bar": "O LFS envia 0 na pressão do óleo. Verifique a luz dl_oil_warn do painel "
            "para saber se há um aviso.",
            "gear": "Byte da mudança no OutGauge. 0 corresponde a marcha-atrás, 1 a ponto morto e 2 à "
            "primeira. Use gear_lfs para comparar voltas.",
            "engine_ang_vel_rads": "Velocidade angular do motor em rad/s no OutSim. Multiplique por "
            "60/(2π) para comparar com as RPM do OutGauge.",
            "max_torque_at_vel_nm": "Binário disponível a fundo ao regime atual. Não representa o "
            "binário efetivo nas rodas. Compare o valor antes e depois de mudar "
            "de relação.",
            "turbo_bar": "Pressão de sobrealimentação em bar no OutGauge. Observe a resposta do turbo ao "
            "voltar a acelerar. Verifique se o carro tem turbo antes de interpretar o zero.",
            "throttle": (
                "Posição do acelerador indicada pelo OutGauge, de 0 a 1. Compare o momento em "
                "que começa a acelerar à saída da curva com o ponto a partir do qual mantém o "
                "pedal a fundo. Se tiver de aliviar várias vezes, verifique a patinagem das "
                "rodas motrizes."
            ),
            "brake": (
                "Posição do pedal do travão indicada pelo OutGauge, de 0 a 1. Compare o início "
                "e o fim da travagem com a entrada em curva. Carregar a fundo não prova que uma "
                "roda tenha bloqueado ou que o ABS tenha atuado. Confirme com o deslizamento "
                "das rodas e a luz do ABS."
            ),
            "clutch": (
                "Posição do pedal da embraiagem indicada pelo OutGauge, de 0 a 1. Compare o "
                "momento em que solta o pedal com o regime do motor e a velocidade das rodas "
                "motrizes no arranque e nas passagens de caixa. O pedal, por si só, não mede a "
                "patinagem da embraiagem."
            ),
            "input_steer": "Ângulo de direção pedido nas rodas em radianos, positivo à esquerda. O "
            "volante pode rodar mais. Compare com o ângulo de cada roda dianteira e a "
            "guinada à mesma velocidade.",
            "steer_torque_nm": "Binário em N·m nos eixos de direção das rodas dianteiras. O LFS usa-o na "
            "resposta de força. O que sente no volante depende do equipamento e da "
            "configuração. Se o binário baixar ao virar mais, compare carga, deriva e "
            "força lateral à frente.",
            "input_handbrake": "Comando do travão de mão de 0 a 1. Compare com o deslizamento "
            "longitudinal e a rotação do carro. A luz do painel é um sinal distinto.",
            "accel_x": "Aceleração no eixo global X, positivo para este. Para estudar a aceleração no "
            "sentido do carro, use accel_long_mps2.",
            "accel_y": "Aceleração no eixo global Y, positivo para norte. Use accel_lat_mps2 para "
            "estudar o apoio lateral.",
            "accel_long_mps2": "Aceleração longitudinal em m/s² no referencial do carro. Positiva para a "
            "frente e negativa ao desacelerar. Compare com a posição dos pedais e o "
            "declive.",
            "accel_lat_mps2": "Aceleração lateral em m/s², positiva para a direita do carro. Compare as "
            "cargas interiores e exteriores. Para comparar curvas em sentidos opostos, "
            "use o valor absoluto.",
            "vel_long_mps": "Projeção da velocidade no eixo longitudinal do carro em m/s, positiva para "
            "a frente. Compare com a velocidade no solo se o carro estiver de lado.",
            "vel_lat_mps": "Velocidade lateral do carro em m/s, positiva para a direita. Juntamente com "
            "a velocidade longitudinal permite calcular o ângulo de deriva.",
            "accel_z": "Aceleração vertical em m/s², positiva para cima. Num piso plano e regular tende "
            "para zero. Compare os picos em ressaltos, corretores e cristas com o curso e a "
            "carga de cada roda.",
            "ang_vel_z": "Velocidade angular do OutSim em torno do eixo vertical, em rad/s. É positiva "
            "para a esquerda, no sentido contrário ao dos ponteiros do relógio, vista de "
            "cima. Compare com understeer_index.",
            "ang_vel_x": "Componente da velocidade angular em torno do eixo X global. Use roll_rate_rads "
            "e pitch_rate_rads para analisar a carroçaria independentemente da orientação "
            "do carro.",
            "ang_vel_y": "Componente da velocidade angular em torno do eixo Y global. Use roll_rate_rads "
            "e pitch_rate_rads para distinguir rolamento de cabeceio.",
            "roll_rate_rads": "Velocidade de rolamento em rad/s, projeção da velocidade angular do "
            "OutSim no eixo longitudinal do carro. É positiva quando o lado direito "
            "desce, por exemplo na entrada de uma curva à esquerda.",
            "pitch_rate_rads": "Velocidade de cabeceio em rad/s, projeção da velocidade angular no eixo "
            "transversal do carro. A frente sobe com valores positivos. Procure "
            "impulsos negativos na travagem e positivos na aceleração.",
            "pitch": "Inclinação longitudinal em radianos, positiva quando a frente sobe. Inclui o "
            "declive da pista. Compare voltas no mesmo local para isolar o efeito da travagem.",
            "roll": "Inclinação lateral da carroçaria em radianos. Positiva quando o lado direito desce. "
            "A inclinação do piso também afeta o valor.",
            "heading": "Orientação em radianos a partir do eixo global +Y, positiva no sentido contrário "
            "ao dos ponteiros do relógio vista de cima. Tenha em conta a passagem entre "
            "extremos ao comparar ângulos.",
            "current_lap_dist_m": "Distância percorrida desde a meta, em metros, segundo o OutSim. "
            "Depende da trajetória e não se altera durante a primeira volta com "
            "partida da grelha. Prefira indexed_distance_m para alinhar curvas.",
            "indexed_distance_m": "Posição na referência de distância da pista, em metros. O mesmo ponto "
            "tem a mesma distância independentemente da trajetória. Volta a zero "
            "perto da meta e está disponível desde a primeira volta.",
            "yaw_rate_rads": "Velocidade de guinada em rad/s, positiva quando o carro vira à esquerda. "
            "Compare com yaw_rate_theoretical_rads e understeer_index a velocidades e "
            "ângulos de direção semelhantes.",
            "yaw_rate_theoretical_rads": "Referência geométrica em rad/s, v × tan(δ) / distância entre "
            "eixos. δ é o ângulo pedido nas rodas. O Studio usa a "
            "velocidade no solo ou, na sua ausência, o velocímetro. "
            "Verifique a distância entre eixos e o deslizamento das rodas.",
            "beta_deg": "Deriva do carro em graus, calculada com atan2(v_lat, v_long). Positiva quando o "
            "carro se desloca para a direita em relação à sua orientação. Sem valor abaixo "
            "de 2 m/s.",
            "beta_rad": "Deriva do carro em radianos, atan2(v_lat, v_long). Positiva para a direita. Use "
            "beta_deg para a ler em graus. Abaixo de 2 m/s o canal não fornece um valor.",
            "understeer_index": "d × (yaw_theoretical − yaw_measured) / abs(yaw_theoretical). d é o "
            "sinal da guinada medida ou da teórica se a medida for inferior a 0,02 "
            "rad/s em módulo. Zero significa que a guinada segue a referência, "
            "positivo sugere subviragem e negativo sobreviragem. +1 indica ausência "
            "de rotação. Abaixo de −1 o carro roda contra a direção. Sem valor "
            "abaixo de 5 m/s ou de 0,02 rad de direção.",
            "transfer_long_n_real": (
                "Transferência longitudinal de carga em N. O Studio multiplica a carga "
                "total das quatro rodas pela fração do peso que assenta no eixo dianteiro "
                "com o carro parado e subtrai a carga atual desse eixo. Um valor positivo "
                "indica transferência para trás e um valor negativo, para a frente. Compare "
                "os mesmos troços em várias voltas com transfer_long_n_theoretical, "
                "calculado a partir da aceleração e dos dados do carro. A diferença, por si "
                "só, não identifica a causa."
            ),
            "transfer_long_n_theoretical": "Transferência longitudinal de um corpo rígido em N, m · "
            "a_long · h_cg / distância entre eixos. Positiva quando a "
            "carga passa para trás e negativa em travagem. Compare com "
            "transfer_long_n_real.",
            "transfer_lat_n_theoretical": "Transferência lateral teórica em N, m · a_lat · h_cg / via "
            "média. Positiva em curvas à direita. Compare com "
            "transfer_lat_n_real.",
            "transfer_lat_n_real": "Transferência lateral medida em N, (carga esquerda − carga direita) "
            "/ 2. Positiva em curvas à direita, negativa à esquerda. Compare com "
            "transfer_lat_n_theoretical e observe a contribuição de cada eixo.",
            "load_total_n": "Soma das cargas verticais nas quatro rodas em N. Observe as variações em "
            "cristas e compressões. Confirme se a roda levanta através da carga e do "
            "contacto com o solo.",
            "load_front_frac": "Carga dianteira dividida pela carga vertical total. Compare a travagem "
            "em reta com a entrada em curva à mesma velocidade.",
            "load_left_frac": "Fração da carga vertical total no lado esquerdo. Compare com uma reta "
            "plana e com curvas de sentido oposto para ver a transferência lateral.",
            "load_diag_fl_rr_frac": "(FL + RR) / carga vertical total. Compare com o valor numa reta "
            "lisa. Curvas, corretores e ressaltos alteram esta proporção. Um "
            "desvio face a 0,5 não demonstra por si só torção do chassis.",
            "brake_bias_front_real": (
                "Soma das forças longitudinais dos pneus dianteiros dividida pela soma das "
                "forças longitudinais dos quatro pneus. Requer mais de 5 % de travão e força "
                "total diferente de zero. Forças opostas nos eixos podem dar um valor fora do "
                "intervalo 0–1. A repartição medida nos pneus pode diferir da configurada nos "
                "travões."
            ),
            "ffb_load_ratio": "Módulo do binário de direção dividido pela referência. Usa a referência "
            "indicada, depois steer_torque_ref_nm do carro ou, se faltar, o percentil "
            "99,5 dos valores absolutos medidos. Compare voltas com a mesma "
            "referência. Exceder 1 não comprova saturação do FFB.",
            "steer_rate_rads": "Variação do ângulo pedido nas rodas em rad/s. Compare o início da curva "
            "e as correções com a guinada e a velocidade.",
            "throttle_rate_per_s": "Variação da posição do acelerador por segundo. Positiva ao carregar "
            "e negativa ao aliviar. Compare com a patinagem à saída.",
            "brake_rate_per_s": "Variação do pedal do travão por segundo. Identifique a velocidade de "
            "aplicação e de libertação ao entrar na curva.",
            "overlap_brake_throttle": "Ativo quando o acelerador e o travão ultrapassam 5 % em "
            "simultâneo. Compare a duração e o local em várias voltas.",
            "steer_reversal_rate_hz": "Inversões de direção por segundo numa janela de um segundo por "
            "predefinição. Cada inversão exige pelo menos 0,5° no novo sentido "
            "nas rodas. Compare a mesma curva em várias voltas para distinguir "
            "correções de mudanças de direção previstas.",
            "g_total_g": "Aceleração horizontal combinada em g, √(a_long² + a_lat²) / g. Combina "
            "travagem, aceleração e curva. Compare trajetórias e velocidades semelhantes. "
            "Para avaliar a aderência por pneu, consulte as forças e a carga de cada roda.",
            "susp_compression_front_avg_m": "Compressão média das duas suspensões dianteiras em metros. "
            "Observe a subida na travagem e compare com a traseira.",
            "susp_compression_rear_avg_m": "Compressão média das duas suspensões traseiras em metros. "
            "Observe o efeito da aceleração e compare com a dianteira.",
            "rake_compression_m": "Compressão média dianteira menos a traseira em metros. Um valor "
            "positivo indica maior compressão à frente. Não mede diretamente a "
            "distância do chassis ao solo.",
            "slip_angle_balance_rad": (
                "Média de |tan(α)| das rodas dianteiras menos a das traseiras. Para ângulos de "
                "deriva pequenos, tan(α) ≈ α em radianos. Um valor positivo indica maior deriva "
                "à frente e um valor negativo, atrás. Verifique a carga das rodas e a guinada "
                "antes de avaliar o equilíbrio do carro."
            ),
            "brake_power_w": "Com mais de 5 % de travão, a potência em watts é max(0, −ΣF_long) × v. "
            "F_long é a força longitudinal por pneu. Usa-se a velocidade no solo ou, na "
            "sua ausência, o velocímetro. Até 5 % de travão inclusive, o resultado é "
            "zero. Integre no tempo para obter energia em joules. Não mede a "
            "temperatura dos discos.",
            "throttle_reversal_rate_hz": "Inversões do movimento do acelerador por segundo numa janela "
            "de um segundo por predefinição. Uma inversão exige pelo menos "
            "2 % de curso no sentido contrário. Acelerar por etapas não "
            "soma inversões. Compare com o deslizamento das rodas motrizes.",
            "coasting": (
                "O acelerador e o travão estão ambos abaixo de 5 % e a velocidade é superior a "
                "3 m/s. O Studio usa a velocidade em relação ao solo ou, se esta faltar, a do "
                "velocímetro. Compare o intervalo entre soltar o travão e voltar a acelerar. O "
                "travão motor e a resistência do ar podem abrandar o carro."
            ),
            "trail_brake_intensity": (
                "Posição do pedal do travão multiplicada pelo valor absoluto do ângulo de "
                "direção pedido nas rodas. Um valor diferente de zero indica que o piloto está "
                "a travar e a virar ao mesmo tempo. Compare com a carga e a deriva de cada eixo."
            ),
            "chassis_roll_per_lat_g_rad_per_g": "Rolamento em rad/g estimado pelo curso da suspensão em "
            "ambos os lados face a uma referência de baixa "
            "aceleração. Positivo quando o carro inclina para o "
            "exterior da curva. Requer aceleração lateral superior a "
            "2 m/s² em módulo. Compare trechos estáveis fora dos "
            "corretores.",
            "chassis_pitch_per_long_g_rad_per_g": "Cabeceio em rad/g estimado pelo curso dos dois eixos "
            "face a uma referência de baixa aceleração. Positivo "
            "quando a frente baixa na travagem ou a traseira baixa "
            "em aceleração. Requer aceleração longitudinal "
            "superior a 2 m/s² em módulo.",
            "accel_x_road_mps2": "O Studio soma g × sen(ângulo do declive) a accel_long_mps2 para "
            "compensar a inclinação da pista. Compare subidas e descidas. Continuam "
            "presentes a resistência do ar e a resistência ao rolamento.",
            "velocity_heading_rad": "Rumo dado por atan2(vel_y, vel_x) em radianos, a partir de +X "
            "global no sentido contrário ao dos ponteiros do relógio. A origem "
            "angular difere da de heading.",
            "yaw_misalign_rad": "Rumo menos orientação da pista em radianos, entre −π e +π. Positivo "
            "para a esquerda da linha de referência, negativo para a direita. Zero "
            "indica avanço paralelo no mesmo sentido, independentemente do desvio "
            "lateral. Para a deriva, use beta_deg.",
            "track_node": "Índice do nó mais próximo na tabela da pista. Zero identifica a meta. Use "
            "track_s_m para comparar posições em metros.",
            "track_s_m": "Distância projetada em metros ao longo da referência do circuito a partir do "
            "nó da meta. Volta a zero nesse nó. Use a mesma referência nas duas voltas.",
            "track_z_m": "Altura interpolada da linha de referência em metros. Compare com a posição "
            "vertical do carro e o curso da suspensão no mesmo ponto.",
            "track_heading_rad": "Orientação interpolada da linha de referência em radianos. Compare com "
            "o rumo do carro para estudar a direção da trajetória.",
            "track_curvature_1_per_m": "Curvatura em m⁻¹, positiva à esquerda e negativa à direita. "
            "Quanto maior o módulo, mais fechada a curva.",
            "track_radius_m": "Inverso do módulo da curvatura em metros. Nas retas o valor fica limitado "
            "a 1 000 000 m.",
            "track_slope_pct": "Declive em percentagem, 100 × desnível / distância horizontal. Valores "
            "positivos indicam subida.",
            "track_width_m": "Largura interpolada da faixa de condução em metros. Pode diferir dos "
            "limites do asfalto e dos limites aplicados pelo LFS.",
            "track_offset_m": "Distância lateral à referência da pista em metros. Positiva à direita. "
            "Compare as trajetórias no mesmo ponto.",
            "segment_kind": "Tipo de trecho atual, reta, esquerda ou direita. Use para separar "
            "estatísticas por tipo de curva.",
            "segment_id": "Índice geométrico do trecho da pista. Compare os dados do mesmo trecho em "
            "várias voltas.",
            "dl_tc_active": "A luz acende quando o controlo de tração corta potência. Fica acesa se "
            "estiver desativado. Compare os sinais breves com a patinagem das rodas "
            "motrizes ao acelerar. Sem indicador no painel, o valor é sempre zero.",
            "dl_abs_active": "A luz acende quando o ABS reduz a pressão e fica acesa quando o sistema "
            "está desativado. Compare os sinais breves com o travão e o deslizamento "
            "das rodas para localizar as intervenções. Sem indicador, o valor é zero.",
            "dl_pit_limiter": "Luz do limitador das boxes. Indica o estado do limitador, não a "
            "velocidade permitida nem a posição na via das boxes.",
            "dl_handbrake": "Luz do travão de mão. Compare com input_handbrake para ver a intensidade do "
            "comando.",
            "dl_shift_light": "Luz de mudança do painel. Compare o aviso com o regime a que muda de "
            "relação.",
            "dash_lights": "Máscara DashLights do OutGauge. Indica que luzes existem no painel. Veja "
            "show_lights para saber quais estão acesas.",
            "show_lights": "Máscara ShowLights do OutGauge. Indica as luzes acesas no instante da "
            "amostra. Confirme a disponibilidade de cada luz em dash_lights.",
            "ctx_wind": "Intensidade do vento comunicada pelo InSim. 0 indica ausência de vento, 1 vento "
            "fraco e 2 vento forte. Compare sessões com condições semelhantes.",
            "dl_oil_warn": "Luz de pressão do óleo em ShowLights do OutGauge. É um aviso, sem medição "
            "útil de pressão ou temperatura do óleo no LFS.",
            "dl_battery_warn": "Luz de aviso da bateria ou alternador.",
            "dl_fullbeam": "Luz dos máximos acesa no painel.",
            "dl_signal_l": "Indicador de mudança de direção à esquerda aceso.",
            "dl_signal_r": "Indicador de mudança de direção à direita aceso.",
        },
        suffixes=(
            (
                "_susp_deflect_m",
                "Compressão da suspensão em metros relativamente à posição sem carga. Um valor maior indica "
                "maior compressão. Compare com a carga na roda. O curso não determina sozinho a altura do "
                "chassis ao solo.",
            ),
            (
                "_vertical_load_n",
                "Carga perpendicular ao piso em N. Um valor próximo de zero indica que o pneu está quase "
                "sem carga. Confirme se perdeu o contacto e verifique a suspensão e as restantes rodas.",
            ),
            (
                "_slip_ratio",
                "O deslizamento longitudinal é positivo em tração e negativo em travagem. Zero corresponde "
                "a rolamento sem deslizamento. Compare com a força longitudinal à mesma carga.",
            ),
            (
                "_tan_slip_angle",
                "Tangente do ângulo entre a orientação da roda e a direção em que avança. Aplique atan para "
                "obter radianos. Compare a força lateral sob cargas semelhantes. O ângulo de maior força "
                "varia com o pneu e as condições.",
            ),
            (
                "_x_force_n",
                "Força desta roda no eixo X do carro em N, positiva para a direita. Quando a roda vira, "
                "difere da força lateral no referencial do pneu.",
            ),
            (
                "_y_force_n",
                "Força desta roda no eixo longitudinal do carro em N, positiva para a frente. Compare com a "
                "força longitudinal do pneu quando há ângulo de direção.",
            ),
            (
                "_tyre_lat_force_n",
                "Força lateral no referencial do pneu em N, positiva para a direita do pneu. O Studio "
                "transforma os eixos do carro segundo o ângulo da roda. Compare com a deriva sob cargas "
                "semelhantes.",
            ),
            (
                "_tyre_long_force_n",
                "Força na zona de contacto na direção de rolamento do pneu em N. Positiva em tração, "
                "negativa em travagem. Compare o deslizamento a cargas semelhantes.",
            ),
            (
                "_ang_vel_rads",
                "Velocidade angular da roda em rad/s. Multiplique pelo raio efetivo de rolamento para "
                "estimar a velocidade periférica. Compare com a velocidade no solo.",
            ),
            (
                "_lean_rel_road_rad",
                "Cambagem em relação à pista em radianos. Compare com a carga e a força lateral na mesma "
                "fase da curva. O ângulo varia com o movimento da suspensão.",
            ),
            (
                "_air_temp_c",
                "Temperatura do ar no interior do pneu em °C. Compare a mesma roda no mesmo ponto de várias "
                "voltas. Se subir, reveja o deslizamento e a carga. OutSim e OutGauge não separam "
                "temperaturas da banda de rodagem e da carcaça.",
            ),
            (
                "_slip_fraction",
                "Fração da zona de contacto em deslizamento, de 0 a 1. Perto de 1 quase toda a área "
                "desliza. Verifique os indicadores de bloqueio, patinagem e deslizamento lateral para "
                "distinguir os casos.",
            ),
            (
                "_touching",
                "1 quando o pneu está em contacto com uma superfície e 0 quando está no ar. A carga pode "
                "ser pequena mesmo em contacto.",
            ),
            (
                "_steer_rad",
                "Ângulo da roda em radianos, positivo à esquerda. A convergência e a geometria de Ackermann "
                "podem dar ângulos diferentes nas rodas dianteiras.",
            ),
            (
                "_lockup",
                "O Studio assinala bloqueio a partir de 25 km/h se a roda estiver apoiada e com carga, pelo "
                "menos 95 % da zona de contacto deslizar e houver deslizamento longitudinal negativo "
                "suficiente, por vezes com deriva. A roda pode continuar a girar.",
            ),
            (
                "_wheelspin",
                "O Studio assinala patinagem se a roda estiver apoiada e com carga, pelo menos 95 % da zona "
                "de contacto deslizar e houver deslizamento longitudinal positivo suficiente. Pode haver "
                "deslizamento lateral em simultâneo. Compare acelerador e carga.",
            ),
            (
                "_sliding",
                "O Studio assinala deslizamento lateral a partir de 3 m/s se a roda estiver apoiada e com "
                "carga, pelo menos 95 % da zona de contacto deslizar e houver deriva suficiente, por vezes "
                "com deslizamento longitudinal. Compare os eixos no mesmo instante.",
            ),
            (
                "_susp_speed_mps",
                "Variação da compressão em m/s, positiva em compressão e negativa em extensão. As "
                "velocidades no histograma referem-se ao movimento da suspensão. Localize os picos antes de "
                "os atribuir a corretores ou à carroçaria.",
            ),
        ),
        prefixes=(
            (
                "friction_use_",
                "Utilização estimada da elipse de atrito, √((F_long / (μ_long × Fz))² + (F_lat / (μ_lat × "
                "Fz))²). Fz inclui a carga aerodinâmica medida. O perfil do carro fornece os coeficientes "
                "do pneu. Se exceder o limite teórico de 1, verifique deslizamento, carga e coeficientes. "
                "Sem valor quando não há contacto ou a carga é inferior a 50 N ou a 10 % da carga estática "
                "da roda.",
            ),
            (
                "tyre_work_w_",
                "Potência dissipada por deslizamento neste pneu em watts, v × (abs(F_long × slip_ratio) + "
                "abs(F_lat × tan(α))). O Studio usa a velocidade no solo ou, na sua ausência, o "
                "velocímetro. Integre cada roda no tempo para estimar energia em joules. Não mede o "
                "desgaste nem prevê a pressão.",
            ),
        ),
        groups={
            "Vehicle": "Velocidade indicada pelo OutGauge e velocidade real em relação ao solo medida "
            "pelo OutSim. Compare as duas em aceleração e travagem.",
            "Engine": "Regime, mudança, combustível e sobrealimentação. Confirme quais as leituras "
            "disponíveis no carro antes de interpretar valores nulos.",
            "Driver": "Comandos do piloto, direção, pedais e travão de mão. Compare o início e a "
            "libertação de cada comando à mesma distância.",
            "Chassis": "Movimento e orientação do carro. Distinga eixos globais de componentes "
            "longitudinais e laterais no referencial do carro.",
            "Suspension": "Curso, velocidade do amortecedor e carga em cada roda. Compare a compressão "
            "entre lados e eixos no mesmo ponto.",
            "Tyre": "Forças, ângulos, temperatura do ar e contacto por pneu. Compare deslizamento com "
            "carga e força na mesma roda.",
            "Aids": "Luzes do painel comunicadas pelo OutGauge. Confirme que o carro tem o indicador "
            "antes de interpretar o valor.",
            "Derived": "Grandezas calculadas pelo Studio a partir de OutSim e OutGauge, incluindo "
            "equilíbrio, transferência de carga e uso de aderência.",
            "Lap": "Tempo e distância relativos à volta, usados para alinhar gráficos e escolher a "
            "posição no eixo X.",
            "Track": "Geometria da pista na posição projetada do carro, incluindo curvatura, raio, "
            "declive, largura e desvio lateral.",
            "Context": "Informação da sessão associada a cada amostra, incluindo carro, circuito, "
            "meteorologia, vento, volta e últimos parciais recebidos.",
        },
        default="",
    ),
    focus=ChannelHelp(
        columns={
            "speed_ms": (
                "Compare com ground_speed_ms e verifique o deslizamento de cada roda quando as "
                "velocidades divergirem.",
                "Se a velocidade indicada cair em travagem, procure bloqueios. Se subir à "
                "saída, verifique a patinagem.",
            ),
            "ground_speed_ms": (
                "Compare a velocidade mínima e a velocidade num ponto fixo à saída. "
                "Consulte o tempo na travagem seguinte.",
                "Se entrar mais depressa atrasar a aceleração a fundo, compare a "
                "velocidade na reta seguinte.",
            ),
            "throttle": (
                "Compare o momento em que acelera com a carga e o deslizamento nas rodas motrizes.",
                "Acelere à medida que endireita a direção e verifique se ganha velocidade sem "
                "patinar.",
            ),
            "brake": (
                "Compare início, pico e libertação do travão com os bloqueios por roda.",
                "Observe o ponto onde começa a aliviar o travão e a velocidade mínima que consegue "
                "manter.",
            ),
            "input_steer": (
                "Compare o ângulo pedido, o ângulo das rodas e a guinada à mesma velocidade.",
                "Observe se precisa de virar mais sem conseguir fechar a trajetória.",
            ),
            "steer_torque_nm": (
                "Verifique o binário em conjunto com a carga e a força lateral no eixo dianteiro.",
                "Se perder força no volante, compare a direção e a resposta do carro "
                "nesse instante.",
            ),
            "accel_long_mps2": (
                "Compare aceleração, pedais e declive da pista à mesma velocidade.",
                "Veja onde começa a ganhar velocidade depois do vértice.",
            ),
            "accel_lat_mps2": (
                "Compare a aceleração lateral em curvas de raio e velocidade semelhantes.",
                "Uma curva de aceleração lateral mais regular pode ajudar a identificar "
                "correções evitáveis.",
            ),
            "understeer_index": (
                "Compare a guinada medida e a teórica com a deriva nos dois eixos antes "
                "de concluir que há desequilíbrio.",
                "Se aumentar a direção e o carro não virar mais, compare a entrada com "
                "outra volta.",
            ),
            "brake_bias_front_real": (
                "Verifique a força longitudinal em cada pneu e os bloqueios. A "
                "repartição medida pode diferir da configurada.",
                "Compare a forma como alivia o travão ao começar a virar.",
            ),
        },
        suffixes=(
            (
                "_slip_ratio",
                (
                    "Com a mesma carga por roda, verifique se mais deslizamento ainda gera força longitudinal.",
                    "Se a roda patinar à saída ou bloquear à entrada, reveja a progressividade do pedal.",
                ),
            ),
            (
                "_tan_slip_angle",
                (
                    "Compare o ângulo de deriva com a força lateral sob cargas semelhantes.",
                    "Compare a direção que usou com a resposta do carro no meio da curva.",
                ),
            ),
            (
                "_vertical_load_n",
                (
                    "Procure descargas de roda e confronte-as com o contacto e o curso da suspensão.",
                    "Veja se o carro perde apoio ao passar por um corretor ou por uma crista.",
                ),
            ),
            (
                "_susp_speed_mps",
                (
                    "Relacione picos de velocidade com o curso e a posição em pista.",
                    "Compare duas passagens pela mesma curva com e sem tocar no corretor.",
                ),
            ),
        ),
        prefixes=(
            (
                "friction_use_",
                (
                    "Identifique a roda com maior utilização estimada de aderência. Confira a carga e os "
                    "coeficientes do perfil do carro.",
                    "Compare a fase de travagem com o momento em que começa a virar.",
                ),
            ),
            (
                "tyre_work_w_",
                (
                    "Integre a potência no tempo por roda e compare com a temperatura do ar no pneu.",
                    "Localize as saídas em que patina sem ganhar velocidade.",
                ),
            ),
        ),
        groups={
            "Driver": (
                "Compare os pedais e a direção no mesmo ponto de voltas diferentes.",
                "Procure diferenças repetidas na entrada em curva e na aceleração à saída.",
            ),
            "Engine": (
                "Compare regime, mudança, velocidade e acelerador no mesmo trecho.",
                "Veja se mudar de relação mais cedo melhora a velocidade no fim da reta.",
            ),
            "Chassis": (
                "Observe os eixos do carro e compare rotação, aceleração e atitude.",
                "Localize a primeira correção de direção e observe a resposta do carro.",
            ),
            "Suspension": (
                "Compare carga, curso e velocidade de cada roda sob condições semelhantes.",
                "Observe se a perda de estabilidade coincide com uma passagem sobre um corretor.",
            ),
            "Tyre": (
                "Compare as quatro rodas em carga, deslizamento e força. Distinga a temperatura do "
                "ar da temperatura da superfície.",
                "Reveja o uso dos pedais onde a primeira roda atinge o limite.",
            ),
            "Track": (
                "Compare trajetórias à mesma distância ao longo da referência do circuito.",
                "Observe onde começa a diferença de trajetória face à referência.",
            ),
        },
        default=(
            "Compare este canal no mesmo setor de várias voltas para identificar diferenças recorrentes.",
            "Reveja a direção e os pedais no ponto em que a curva se afasta da referência.",
        ),
    ),
)
