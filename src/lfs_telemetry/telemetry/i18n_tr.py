"""Turkish channel labels, descriptions, interpretations and coaching notes."""

from .channel_catalogue import ChannelCatalogue, ChannelHelp

TR = ChannelCatalogue(
    groups={
        "Driver": "Pilot",
        "Vehicle": "Araç",
        "Engine": "Motor",
        "Chassis": "Şasi",
        "Suspension": "Süspansiyon",
        "Tyre": "Lastikler",
        "Derived": "Türetilmiş",
        "Track": "Pist",
        "Aids": "Sürüş yardımcıları",
        "Context": "Bağlam",
        "Lap": "Tur",
        "Other": "Diğer",
    },
    labels={
        "Time": "Zaman",
        "Lap distance (driven)": "Tur mesafesi (kat edilen)",
        "Track position": "Pist konumu",
        "Speed": "Hız",
        "Ground speed": "Yer hızı",
        "RPM": "Devir",
        "Gear": "Vites",
        "Gear (raw)": "Vites (ham)",
        "Gear label": "Vites (metin)",
        "Fuel": "Yakıt",
        "Turbo": "Turbo",
        "Engine temp": "Motor sıcaklığı",
        "Oil temp": "Yağ sıcaklığı",
        "Oil pressure": "Yağ basıncı",
        "Engine speed (OutSim)": "Motor devri (OutSim)",
        "Max torque at revs": "Mevcut devirde maks. tork",
        "Throttle": "Gaz",
        "Brake": "Fren",
        "Clutch": "Debriyaj",
        "Throttle (OutSim)": "Gaz (OutSim)",
        "Brake (OutSim)": "Fren (OutSim)",
        "Clutch (OutSim)": "Debriyaj (OutSim)",
        "Steer (raw)": "Direksiyon (ham)",
        "Handbrake": "El freni",
        "Steer Torque": "Direksiyon torku",
        "Ang. vel. X (world)": "Açısal hız X (dünya)",
        "Ang. vel. Y (world)": "Açısal hız Y (dünya)",
        "Roll rate": "Yalpa hızı",
        "Pitch rate": "Yunuslama hızı",
        "Yaw rate": "Savrulma hızı",
        "Heading": "Yön açısı",
        "Pitch": "Yunuslama",
        "Roll": "Yalpa",
        "Accel. X (world)": "İvme X (dünya)",
        "Accel. Y (world)": "İvme Y (dünya)",
        "Long. accel": "Boyuna ivme",
        "Lat. accel": "Yanal ivme",
        "Vert. accel": "Dikey ivme",
        "Vel. X (world)": "Hız X (dünya)",
        "Vel. Y (world)": "Hız Y (dünya)",
        "Vel. Z": "Hız Z",
        "Long. velocity": "Boyuna hız",
        "Lat. velocity": "Yanal hız",
        "Pos. X": "Konum X",
        "Pos. Y": "Konum Y",
        "Pos. Z": "Konum Z",
        "Yaw rate (th)": "Savrulma hızı (teorik)",
        "Understeer idx": "Önden kayma endeksi",
        "Sideslip β": "Yan kayma β",
        "Sideslip β (rad)": "Yan kayma β (rad)",
        "Long. transfer": "Boyuna yük transferi",
        "Lat. transfer": "Yanal yük transferi",
        "Long. transfer (th)": "Boyuna yük transferi (teorik)",
        "Lat. transfer (th)": "Yanal yük transferi (teorik)",
        "Total load": "Toplam yük",
        "Front load frac": "Ön yük payı",
        "Left load frac": "Sol yük payı",
        "Diag FL/RR frac": "FL/RR çapraz yük payı",
        "Brake bias front": "Fren dengesi (ön)",
        "FFB load": "FFB yükü",
        "Steer rate": "Direksiyon hızı",
        "Steer reversals": "Direksiyon yön değişimleri",
        "Throttle rate": "Gaz pedalı hızı",
        "Brake rate": "Fren pedalı hızı",
        "Brake/throttle overlap": "Fren/gaz çakışması",
        "g-force total": "Toplam g kuvveti",
        "Front compression": "Ön sıkışma",
        "Rear compression": "Arka sıkışma",
        "Rake (Δ compression)": "Rake (Δ sıkışma)",
        "Slip balance (F−R)": "Kayma dengesi (Ö−A)",
        "Brake power": "Frenleme gücü",
        "Throttle reversals": "Gaz yön değişimleri",
        "Coasting": "Süzülme",
        "Trail-brake intensity": "Trail braking şiddeti",
        "Roll compliance": "g başına yalpa",
        "Pitch compliance": "g başına yunuslama",
        "Long. accel (road)": "Boyuna ivme (yol)",
        "Course": "Hareket yönü",
        "Course vs track": "Hareket yönü (piste göre)",
        "Track node": "Pist düğümü",
        "Track s": "Pist mesafesi",
        "Track elevation": "Pist yükseltisi",
        "Track heading": "Pist yönü",
        "Track curvature": "Pist eğriliği",
        "Track radius": "Pist yarıçapı",
        "Track slope": "Pist eğimi",
        "Track width": "Pist genişliği",
        "Lateral offset": "Yanal ofset",
        "Segment id": "Segment ID",
        "Segment kind": "Segment türü",
        "Dash lights (fitted)": "Gösterge ışıkları (mevcut)",
        "Dash lights (lit)": "Gösterge ışıkları (yanan)",
        "TC lamp": "TC lambası",
        "ABS lamp": "ABS lambası",
        "Handbrake on": "El freni çekili",
        "Pit limiter": "Pit hız sınırlayıcı",
        "Oil warning": "Yağ uyarısı",
        "Battery warn": "Akü uyarısı",
        "Indicator L": "Sol sinyal",
        "Indicator R": "Sağ sinyal",
        "Full beam": "Uzun far",
        "Shift light": "Vites ışığı",
        "Car": "Araç",
        "OutGauge flags": "OutGauge bayrakları",
        "OutGauge PLID": "OutGauge PLID değeri",
        "Track": "Pist",
        "Weather": "Hava durumu",
        "Wind": "Rüzgâr",
        "Viewed PLID": "İzlenen PLID",
        "Viewed car": "İzlenen araç",
        "Session type": "Seans türü",
        "Race laps (code)": "Yarış turları (kod)",
        "Qualifying length": "Sıralama turları süresi",
        "LFS version": "LFS sürümü",
        "Laps completed": "Tamamlanan turlar",
        "Last lap time": "Son tur zamanı",
        "Last split 1": "Son ara zaman 1",
        "Last split 2": "Son ara zaman 2",
        "Last split 3": "Son ara zaman 3",
        "Last HLVC code": "Son HLVC kodu",
        "Last HLVC": "Son HLVC",
        "Last HLVC speed": "Son HLVC hızı",
        "Handicap mass": "Handikap ağırlığı",
        "Intake restriction": "Emme kısıtlaması",
        "Tyre compounds": "Lastik hamurları",
        "Object hits": "Nesne çarpmaları",
        "Pit stops": "Pit stoplar",
        "Session number": "Seans numarası",
        "Susp. travel": "Süspansiyon hareketi",
        "Vert. load": "Dikey yük",
        "Slip ratio": "Kayma oranı",
        "tan(α)": "tan(α)",
        "Force X (car)": "Kuvvet X (araç)",
        "Force Y (car)": "Kuvvet Y (araç)",
        "Tyre long. force": "Lastik boyuna kuvveti",
        "Tyre lat. force": "Lastik yanal kuvveti",
        "Wheel ω": "Tekerlek ω",
        "Camber rel.": "Yola göre kamber",
        "Tyre air temp": "Lastik hava sıcaklığı",
        "Slip frac": "Kayan yüzey payı",
        "Touching": "Yerle temas",
        "Wheel steer": "Tekerlek açısı",
        "Friction use": "Sürtünme kullanımı",
        "Tyre work": "Lastik işi",
        "Susp. speed": "Süspansiyon hızı",
        "Lockup": "Kilitlenme",
        "Wheelspin": "Patinaj",
        "Sliding": "Kayma",
    },
    descriptions={
        "LFS clock of the sample": "LFS saatine göre örnek zamanı",
        "Distance the car has travelled since the start/finish line": (
            "Aracın başlangıç/bitiş çizgisinden itibaren kat ettiği mesafe"
        ),
        "Position on the track ruler; wraps to 0 once per lap": (
            "Pist cetveli üzerindeki konum; her turda bir kez 0’a döner"
        ),
        "Speedometer (from wheel rotation): drops under lock-up, overshoots under wheelspin": (
            "Hız göstergesi (tekerlek dönüşünden): kilitlenmede düşer, patinajda fazla gösterir"
        ),
        "Speed over the ground: magnitude of the OutSim velocity vector": (
            "Yere göre hız: OutSim hız vektörünün büyüklüğü"
        ),
        "Engine speed": "Motor devri",
        "Canonical LFS gear (-1=R, 0=N, 1..N=forward)": (
            "LFS’nin standart vites kodu (-1=R, 0=N, 1..N=ileri)"
        ),
        "OutGauge gear byte: 0=R, 1=N, 2=1st (see gear_lfs)": (
            "OutGauge vites baytı: 0=R, 1=N, 2=1. vites (bkz. gear_lfs)"
        ),
        "Gear as text: R, N, 1, 2, ...": "Metin olarak vites: R, N, 1, 2, ...",
        "Fuel level (0..1)": "Yakıt seviyesi (0..1)",
        "Turbo boost": "Turbo basıncı",
        "Always 0 in LFS. No usable OutGauge reading": (
            "LFS’de her zaman 0. OutGauge kullanılabilir bir değer vermez"
        ),
        "Engine angular velocity (rpm × 2π/60)": "Motorun açısal hızı (rpm × 2π/60)",
        "Engine torque available at full throttle at the current revs": (
            "Mevcut devirde tam gazda kullanılabilen motor torku"
        ),
        "Throttle pedal (0..1)": "Gaz pedalı (0..1)",
        "Brake pedal (0..1)": "Fren pedalı (0..1)",
        "Clutch pedal (0..1)": "Debriyaj pedalı (0..1)",
        "Throttle input from OutSim (0..1)": "OutSim’den gelen gaz girdisi (0..1)",
        "Brake input from OutSim (0..1)": "OutSim’den gelen fren girdisi (0..1)",
        "Clutch input from OutSim (0..1)": "OutSim’den gelen debriyaj girdisi (0..1)",
        "Steering input as road-wheel angle (+ = left); not the steering-wheel angle": (
            "Tekerlek açısı olarak direksiyon girdisi (+ = sol); direksiyon simidinin açısı "
            "değildir"
        ),
        "Handbrake input (0..1)": "El freni girdisi (0..1)",
        "Steering torque on the front wheels (LFS force feedback is proportional to it)": (
            "Ön tekerleklerdeki direksiyon torku (LFS force feedback’i bununla orantılıdır)"
        ),
        "World X (east) component of the angular velocity; not a roll or pitch rate": (
            "Açısal hızın dünya X (doğu) bileşeni; yalpa veya yunuslama hızı değildir"
        ),
        "World Y (north) component of the angular velocity; not a roll or pitch rate": (
            "Açısal hızın dünya Y (kuzey) bileşeni; yalpa veya yunuslama hızı değildir"
        ),
        "+ = anticlockwise from above (turning left)": (
            "+ = yukarıdan bakıldığında saat yönünün tersine (sola dönüş)"
        ),
        "Car frame: rotation about the car's nose (+ = right side going down)": (
            "Araç eksenleri: aracın boyuna ekseni etrafında dönme (+ = sağ taraf alçalır)"
        ),
        "Car frame: rotation about the car's lateral axis (+ = nose going up)": (
            "Araç eksenleri: aracın enine ekseni etrafında dönme (+ = burun yükselir)"
        ),
        "Anticlockwise from above; 0 = nose along world +Y": (
            "Yukarıdan bakıldığında saat yönünün tersine; 0 = burun dünya +Y yönünde"
        ),
        "+ = nose up; includes the road gradient": "+ = burun yukarıda; yol eğimini içerir",
        "+ = right side down; includes the road banking": (
            "+ = sağ taraf aşağıda; yolun yanal eğimini içerir"
        ),
        "World X (east) component; not the car's longitudinal axis": (
            "Dünya X (doğu) bileşeni; aracın boyuna ekseni değildir"
        ),
        "World Y (north) component; not the car's lateral axis": (
            "Dünya Y (kuzey) bileşeni; aracın enine ekseni değildir"
        ),
        "World Z, + = up (gravity not included)": "Dünya Z ekseni, + = yukarı (yer çekimi hariç)",
        "Longitudinal acceleration, positive towards the front of the car": (
            "Boyuna ivme, aracın önüne doğru pozitif"
        ),
        "Car frame: +right": "Araç eksenleri: +sağ",
        "World X (east) velocity": "Dünya X (doğu) yönündeki hız",
        "World Y (north) velocity": "Dünya Y (kuzey) yönündeki hız",
        "World Z (up) velocity": "Dünya Z (yukarı) yönündeki hız",
        "Car frame: +forward": "Araç eksenleri: +ileri",
        "Car frame: +right (sideways motion)": "Araç eksenleri: +sağ (yana doğru hareket)",
        "World X (east) position": "Dünya X (doğu) eksenindeki konum",
        "World Y (north) position": "Dünya Y (kuzey) eksenindeki konum",
        "World Z (up) position": "Dünya Z (yukarı) eksenindeki konum",
        "Body yaw rate (z)": "Gövdenin savrulma hızı (z)",
        "Neutral-steer yaw rate from steered angle": (
            "Tekerlek açısına göre nötr bir aracın savrulma hızı"
        ),
        "Missing share of the neutral-steer yaw rate: + understeer, − oversteer": (
            "Nötr savrulma hızının eksik kalan payı: + önden kayma, − arkadan kayma"
        ),
        "atan2(v_lat, v_long); + = moving towards the car's right; NaN below 2 m/s": (
            "atan2(v_lat, v_long); + = araç kendi sağına doğru hareket ediyor; 2 m/s’nin altında "
            "NaN"
        ),
        "Load moved front → rear, from the wheel loads (+accel, −brake)": (
            "Tekerlek yüklerine göre önden arkaya aktarılan yük (+hızlanma, −frenleme)"
        ),
        "Load moved right → left, from the wheel loads (+ in right-handers)": (
            "Tekerlek yüklerine göre sağdan sola aktarılan yük (sağ virajlarda +)"
        ),
        "Load moved front → rear, rigid-body estimate m·a_long·h/L": (
            "Önden arkaya aktarılan yük, rijit cisim tahmini m·a_long·h/L"
        ),
        "Load moved right → left, rigid-body estimate m·a_lat·h/track": (
            "Sağdan sola aktarılan yük, rijit cisim tahmini m·a_lat·h/iz genişliği"
        ),
        "Sum of vertical loads": "Dikey yüklerin toplamı",
        "Front axle share of the total load": "Ön aksın toplam yükteki payı",
        "Left side share of the total load": "Sol tarafın toplam yükteki payı",
        "FL + RR share of the total load (cross weight)": (
            "FL + RR’nin toplam yükteki payı (çapraz ağırlık)"
        ),
        "Front share of net longitudinal tyre force with brake input above 5 %": (
            "Fren girdisi %5’in üzerindeyken net boyuna lastik kuvvetinde ön aksın payı"
        ),
        "Absolute steering torque divided by the reference torque": (
            "Direksiyon torkunun mutlak değerinin referans torka bölümü"
        ),
        "d(input_steer)/dt": "d(input_steer)/dt: direksiyon girdisinin zamana göre türevi",
        "Steering direction changes of at least 0.5° (road wheels) per second": (
            "Saniye başına en az 0,5°’lik (tekerleklerde) direksiyon yön değişimi sayısı"
        ),
        "d(throttle)/dt": "d(throttle)/dt: gaz girdisinin zamana göre türevi",
        "d(brake)/dt": "d(brake)/dt: fren girdisinin zamana göre türevi",
        "throttle>0.05 ∧ brake>0.05 at the same time": "Aynı anda throttle>0,05 ∧ brake>0,05",
        "sqrt(a_long²+a_lat²)/g; friction-circle headline magnitude": (
            "sqrt(a_long²+a_lat²)/g; sürtünme çemberindeki bileşke büyüklük"
        ),
        "Mean front-axle suspension compression": "Ön aks süspansiyonunun ortalama sıkışması",
        "Mean rear-axle suspension compression": "Arka aks süspansiyonunun ortalama sıkışması",
        "Mean front suspension compression minus mean rear compression": (
            "Ortalama ön süspansiyon sıkışması eksi ortalama arka sıkışma"
        ),
        "Mean |tan(α)| at the front minus the rear. Small-angle approximation": (
            "Öndeki ortalama |tan(α)| eksi arkadaki. Küçük açı yaklaşımı"
        ),
        "Estimated braking power from net longitudinal tyre force and speed": (
            "Net boyuna lastik kuvveti ve hızdan tahmin edilen frenleme gücü"
        ),
        "Throttle direction changes of at least 2 % of travel per second": (
            "Saniye başına, pedal hareket mesafesinin en az %2’si kadar olan gaz yön değişimi "
            "sayısı"
        ),
        "throttle<0.05 ∧ brake<0.05 ∧ ground speed>3 m/s": (
            "throttle<0,05 ∧ brake<0,05 ∧ yer hızı>3 m/s"
        ),
        "brake × |input_steer| combines brake and steering inputs": (
            "brake × |input_steer|; fren ve direksiyon girdilerini birleştirir"
        ),
        "Suspension roll per g of lateral acceleration (+ = rolls away from the corner)": (
            "Yanal ivmenin her g’si başına süspansiyon yalpası (+ = virajın dışına doğru yatar)"
        ),
        "Suspension pitch per g of longitudinal acceleration (+ = dive / squat)": (
            "Boyuna ivmenin her g’si başına süspansiyon yunuslaması (+ = frenlemede öne dalma / "
            "hızlanmada arkaya çökme)"
        ),
        "Longitudinal acceleration corrected for the slope of the track": (
            "Pist eğimine göre düzeltilmiş boyuna ivme"
        ),
        "Direction of travel, atan2(vel_y, vel_x): anticlockwise from world +X": (
            "Hareket yönü, atan2(vel_y, vel_x): dünya +X ekseninden saat yönünün tersine"
        ),
        "Direction of travel minus track direction (+ = heading to the track's left)": (
            "Hareket yönü eksi pist yönü (+ = pistin soluna doğru)"
        ),
        "Nearest row of the track table (0 = finish node)": (
            "Pist tablosundaki en yakın satır (0 = bitiş düğümü)"
        ),
        "Distance along the track line from the finish node": (
            "Bitiş düğümünden itibaren pist çizgisi boyunca mesafe"
        ),
        "Height of the track line, interpolated": (
            "Pist çizgisinin enterpolasyonla hesaplanan yüksekliği"
        ),
        "Direction of the track line, interpolated": (
            "Pist çizgisinin enterpolasyonla hesaplanan yönü"
        ),
        "+left, -right": "+sol, -sağ",
        "1/|curvature|, capped at 1e6 m": "1/|eğrilik|, 1e6 m ile sınırlı",
        "100 · rise / horizontal run": "100 · yükselme / yatay mesafe",
        "Width of the drive corridor, interpolated": (
            "Sürüş koridorunun enterpolasyonla hesaplanan genişliği"
        ),
        "Signed distance to the track line, + = right": "Pist çizgisine işaretli uzaklık, + = sağ",
        "Geometry segment index": "Geometri segmentinin endeksi",
        "straight, left or right": "düzlük, sol veya sağ (straight / left / right)",
        "OutGauge DashLights: lamps this dashboard has (DL_x bit mask)": (
            "OutGauge DashLights: bu gösterge panelinde bulunan lambalar (DL_x bit maskesi)"
        ),
        "OutGauge ShowLights: lamps currently on (DL_x bit mask)": (
            "OutGauge ShowLights: şu anda yanan lambalar (DL_x bit maskesi)"
        ),
        "Lit while traction control intervenes, and all the time when it is switched off": (
            "Çekiş kontrolü müdahale ederken yanar; sistem kapalıyken sürekli yanar"
        ),
        "Lit while ABS intervenes, and all the time when it is switched off": (
            "ABS müdahale ederken yanar; sistem kapalıyken sürekli yanar"
        ),
        "Handbrake lamp lit": "El freni lambası yanıyor",
        "Pit speed limiter lamp lit": "Pit hız sınırlayıcı lambası yanıyor",
        "Oil pressure warning lamp lit": "Yağ basıncı uyarı lambası yanıyor",
        "Battery warning lamp lit": "Akü uyarı lambası yanıyor",
        "Left turn signal lit": "Sol sinyal yanıyor",
        "Right turn signal lit": "Sağ sinyal yanıyor",
        "Full beam lamp lit": "Uzun far lambası yanıyor",
        "Shift light lit": "Vites ışığı yanıyor",
        "Car code from OutGauge (e.g. XFG, or a mod's id)": (
            "OutGauge’den gelen araç kodu (örn. XFG veya bir modun ID’si)"
        ),
        "OG_x bits: keys held, display units": (
            "OG_x bitleri: basılı tutulan tuşlar, gösterge birimleri"
        ),
        "Player id of the car OutGauge reports": "OutGauge’in bildirdiği aracın oyuncu ID’si",
        "Track code from InSim (e.g. BL1)": "InSim’den gelen pist kodu (örn. BL1)",
        "InSim weather index of the track (0, 1, 2...)": (
            "Pistin InSim hava durumu endeksi (0, 1, 2...)"
        ),
        "InSim wind setting: 0 = off, 1 = weak, 2 = strong": (
            "InSim rüzgâr ayarı: 0 = kapalı, 1 = zayıf, 2 = kuvvetli"
        ),
        "InSim player id of the viewed car": "İzlenen aracın InSim oyuncu ID’si",
        "Car of the viewed player": "İzlenen oyuncunun aracı",
        "InSim RaceInProg: 0 = no race, 1 = race, 2 = qualifying": (
            "InSim RaceInProg: 0 = yarış yok, 1 = yarış, 2 = sıralama turları"
        ),
        (
            "InSim RaceLaps codes. 0 = practice, 1–99 = lap count, 100–190 = 100–1000 laps in "
            "steps of 10, 191–238 = 1–48 hours, 255 = timing off"
        ): (
            "InSim RaceLaps kodları. 0 = antrenman, 1–99 = tur sayısı, 100–190 = 10’ar 10’ar artan "
            "100–1000 tur, 191–238 = 1–48 saat, 255 = zamanlama kapalı"
        ),
        "InSim QualMins (0 in a race)": "InSim QualMins (yarışta 0)",
        "LFS version reported by InSim": "InSim’in bildirdiği LFS sürümü",
        "Laps completed by the viewed car": "İzlenen aracın tamamladığı turlar",
        "Last lap time from InSim": "InSim’den gelen son tur zamanı",
        "Last split 1 time from InSim": "InSim’den gelen son 1. ara zaman",
        "Last split 2 time from InSim": "InSim’den gelen son 2. ara zaman",
        "Last split 3 time from InSim": "InSim’den gelen son 3. ara zaman",
        "Last hot-lap violation: 0 ground, 1 wall, 4 speeding, 5 out of bounds": (
            "Son hotlap ihlali (HLVC): 0 zemin, 1 duvar, 4 hız ihlali, 5 sınır dışı"
        ),
        "Last hot-lap violation, as text": "Son hotlap ihlali (HLVC), metin olarak",
        "Car speed at the last hot-lap violation": "Son hotlap ihlali (HLVC) sırasındaki araç hızı",
        "Added mass handicap": "Ek kütle handikabı",
        "Intake restriction handicap": "Emme kısıtlaması handikabı",
        "InSim compound codes, rear-left|rear-right|front-left|front-right": (
            "InSim lastik hamuru kodları, sol arka|sağ arka|sol ön|sağ ön"
        ),
        "Object hits counted so far in the capture": (
            "Kayıtta şu ana kadar sayılan nesne çarpmaları"
        ),
        "Pit stops counted so far in the capture": "Kayıtta şu ana kadar sayılan pit stoplar",
        "Session counter. A race restart or InSim reconnection starts a new lap sequence": (
            "Seans sayacı. Yarışın yeniden başlatılması veya InSim’in yeniden bağlanması yeni bir "
            "tur dizisi başlatır"
        ),
        "Compression from unloaded": "Yüksüz konuma göre sıkışma",
        "Load perpendicular to the surface": "Yüzeye dik yük",
        "Longitudinal slip (+drive, -brake)": "Boyuna kayma (+çekiş, -frenleme)",
        "Tangent of the tyre slip angle": "Lastik kayma açısının tanjantı",
        "Wheel force towards the car's right (car axes)": (
            "Aracın sağına doğru tekerlek kuvveti (araç eksenleri)"
        ),
        "Wheel force forwards (car axes)": "İleri yönde tekerlek kuvveti (araç eksenleri)",
        "Wheel angular velocity": "Tekerleğin açısal hızı",
        "Wheel lean relative to the road": "Tekerleğin yola göre eğikliği",
        "Temperature of the air inside the tyre": "Lastiğin içindeki havanın sıcaklığı",
        "Sliding contact fraction": "Temas yüzeyinin kayan payı",
        "1 = the tyre touches the ground": "1 = lastik yere değiyor",
        "Steer angle incl. Ackermann and toe (+ left)": (
            "Ackermann ve toe’yu içeren direksiyon açısı (+ sol)"
        ),
        "Force along the tyre's rolling direction (+drive, -brake)": (
            "Lastiğin yuvarlanma yönündeki kuvvet (+çekiş, -frenleme)"
        ),
        "Force across the tyre (+ = towards its right)": (
            "Lastiğin enine yönündeki kuvvet (+ = lastiğin sağına doğru)"
        ),
        "Share of the tyre's friction ellipse in use (tyre μ × measured load); NaN when unloaded": (
            "Lastiğin sürtünme elipsinin kullanılan payı (lastik μ’sü × ölçülen yük); yüksüzken NaN"
        ),
        "Estimated power loss from tyre slip": "Lastik kaymasından kaynaklanan tahmini güç kaybı",
        "Damper velocity (>0 bump, <0 rebound)": "Amortisör hızı (>0 sıkışma, <0 geri dönüş)",
        "Lock-up detected from negative slip and sliding contact": (
            "Negatif kayma ve kayan temas yüzeyinden algılanan kilitlenme"
        ),
        "Wheelspin detected from positive slip and sliding contact": (
            "Pozitif kayma ve kayan temas yüzeyinden algılanan patinaj"
        ),
        "Lateral slide detected from slip angle and sliding contact": (
            "Kayma açısı ve kayan temas yüzeyinden algılanan yanal kayma"
        ),
    },
    headings={
        "Engineer focus": "Mühendis gözüyle",
        "Driver focus": "Pilot gözüyle",
        "How to read it": "Nasıl okunur",
    },
    explanations=ChannelHelp(
        columns={
            "speed_ms": (
                "OutGauge’den gelen, m/s cinsinden hız göstergesi değeri. Tekerlek dönüşünü izler; "
                "kilitlenmede yer hızının altına düşebilir, patinajda üzerine çıkabilir. Turları "
                "karşılaştırırken, mevcutsa ground_speed_ms kanalını kullanın."
            ),
            "ground_speed_ms": (
                "OutSim hız vektöründen hesaplanan hız; varsa dikey bileşeni de içerir. En düşük "
                "hızı ve çıkışta sabit bir noktadaki hızı karşılaştırın. Apekste daha yüksek hız, "
                "çıkışta zaman kaybettirebilir. Değer speed_ms kanalından farklıysa tekerlek "
                "kaymasını kontrol edin."
            ),
            "rpm": (
                "OutGauge’den gelen motor devri (devir/dakika). Devir limitinde düzleşen bir eğri, "
                "devir kesicide geçen süreye işaret edebilir. Her vites yükseltmeden sonraki devir "
                "düşüşünü, aynı düzlükte yeniden hızlanmaya geçmek için gereken süreyle "
                "karşılaştırın."
            ),
            "gear_lfs": (
                "OutGauge vites değeri şöyle dönüştürülür: geri vites −1, boş vites 0, ileri "
                "vitesler 1 ve üzeri. Vites küçültme anlarını freni bırakma, devir ve tahrik "
                "tekerleklerinin kaymasıyla karşılaştırın."
            ),
            "fuel": (
                "OutGauge, depoda kalan yakıtın oranını 0 ile 1 arasında bildirir. Tüketimi tahmin "
                "etmek için aralarında tam bir tur bulunan iki değeri karşılaştırın. Pit stop "
                "sırasındaki ani bir artış yakıt ikmaline işaret eder. O turu ortalamaya katmayın."
            ),
            "eng_temp_c": (
                "LFS, OutGauge’in EngTemp alanında her zaman 0 gönderir. Bu kanal motor sıcaklığı "
                "veya aşırı ısınma hakkında bilgi vermez."
            ),
            "oil_temp_c": (
                "LFS, OutGauge’in OilTemp alanında her zaman 0 gönderir. Yağ sıcaklığı verisi "
                "yoktur."
            ),
            "oil_pressure_bar": (
                "LFS, OutGauge’in OilPressure alanında her zaman 0 gönderir. Gösterge panelindeki "
                "uyarı için dl_oil_warn kanalına bakın. Burada basınç ölçümü yoktur."
            ),
            "gear": (
                "OutGauge’in gönderdiği ham vites baytı: 0 = geri vites, 1 = boş vites, 2 = "
                "birinci vites vb. Grafikler ve karşılaştırmalar için gear_lfs kanalını kullanın "
                "(−1 = R, 0 = N, 1 = birinci vites)."
            ),
            "engine_ang_vel_rads": (
                "OutSim’den gelen, rad/s cinsinden motor açısal hızı. Devirden dönüştürmek için "
                "rpm × 2π / 60 kullanılır. OutGauge ve OutSim farklı hızlarda "
                "güncellenebildiğinden sinyalleri aynı an için karşılaştırın."
            ),
            "max_torque_at_vel_nm": (
                "OutSim’e göre mevcut motor devrinde tam gazda kullanılabilen tork (N·m). "
                "Kullanılabilir gücü watt cinsinden bulmak için engine_ang_vel_rads ile çarpın. "
                "Kısmi gazda pilot daha azını talep ediyor olabilir."
            ),
            "turbo_bar": (
                "Atmosfer basıncının üzerindeki turbo basıncı (bar). Benzer devir, vites ve gaz "
                "konumunda basıncın yükselişini karşılaştırın. Bir düşüş, gazı bırakmaya veya "
                "vites değişimine denk gelebilir. Eğri tek başına nedeni göstermez."
            ),
            "throttle": (
                "OutGauge’den gelen, 0 ile 1 arasındaki gaz girdisi. Çıkışta gaza ilk bastığınız "
                "anı, tam gazı koruyabildiğiniz noktayla karşılaştırın. Bu iki nokta arasında gazı "
                "tekrar tekrar bırakıyorsanız tahrik tekerleklerinin kaymasını kontrol edin."
            ),
            "brake": (
                "OutGauge’den gelen, 0 ile 1 arasındaki fren girdisi. Frene ilk basışı ve viraja "
                "girerken pedalı bırakışı karşılaştırın. Pedala sonuna kadar basılması tek başına "
                "kilitlenmeyi veya ABS müdahalesini doğrulamaz. Tekerlek kaymasını ve ABS "
                "lambasını kontrol edin."
            ),
            "clutch": (
                "OutGauge’den gelen, 0 ile 1 arasındaki debriyaj pedalı konumu. Kalkışta ve vites "
                "değişimlerinde pedalı bırakışı devir ve tahrik tekerleklerinin hızıyla "
                "karşılaştırın. Pedal konumu tek başına debriyajın ne kadar kaçırdığını göstermez."
            ),
            "input_steer": (
                "Tekerleklerden istenen direksiyon açısı (radyan), sola doğru pozitif. Elinizdeki "
                "direksiyon simidi daha büyük bir açıyla dönebilir. Benzer hızlarda input_steer "
                "değerini her bir ön tekerleğin açısı ve savrulma hızıyla karşılaştırın."
            ),
            "steer_torque_nm": (
                "Ön tekerleklerin direksiyon eksenleri etrafındaki tork (N·m). LFS bunu force "
                "feedback için kullanır. Direksiyon simidinizdeki tork donanıma ve ayarlara "
                "bağlıdır. Direksiyonu çevirdikçe eğri düşüyorsa ön lastiklerin yükünü, kaymasını "
                "ve yanal kuvvetini karşılaştırın."
            ),
            "input_handbrake": (
                "0 ile 1 arasındaki el freni girdisi. Özellikle keskin virajlarda el freninin her "
                "kullanımını arka tekerlek hızları ve savrulma hızıyla karşılaştırın."
            ),
            "accel_x": (
                "İvmenin dünya eksenlerindeki X bileşeni (m/s²), OutSim’in gönderdiği şekliyle: "
                "araç ne yöne bakarsa baksın X haritada doğuyu gösterir. Yön açısına bağlı olarak "
                "frenlemeyi ve viraj almayı birbirine karıştırır; bu nedenle boyuna ivme değildir. "
                "Bunun yerine accel_long_mps2 ve accel_lat_mps2 kanallarını kullanın."
            ),
            "accel_y": (
                "İvmenin dünya eksenlerindeki Y bileşeni (m/s²), OutSim’in gönderdiği şekliyle: "
                "araç ne yöne bakarsa baksın Y haritada kuzeyi gösterir. Yanal ivme değildir; "
                "bunun yerine accel_lat_mps2 ve accel_long_mps2 kanallarını kullanın."
            ),
            "accel_long_mps2": (
                "Aracın baktığı yöndeki yatay ivme (m/s²). Pozitif değer ileriyi gösterir. Negatif "
                "değerler frenlemeden, gazı bırakmaktan, hava direncinden veya yokuştan "
                "kaynaklanabilir. Pedal eğrileri, hız ve pist eğimiyle karşılaştırın."
            ),
            "accel_lat_mps2": (
                "Aracın enine yönündeki yatay ivme (m/s²); sağa doğru pozitif, sola doğru "
                "negatiftir. Frenleme ile viraj almanın nasıl örtüştüğünü görmek için "
                "accel_long_mps2 değerine karşı çizin. Tepe değerleri hıza, yarış çizgisine ve "
                "pistin yanal eğimine bağlıdır. Tek başlarına kalan tutuşu göstermezler."
            ),
            "vel_long_mps": (
                "Aracın baktığı yöndeki yatay hız (m/s); geri giderken negatiftir. Yana doğru veya "
                "dikey hareket varsa büyüklüğü yer hızından küçük olabilir."
            ),
            "vel_lat_mps": (
                "Aracın enine yönündeki yatay hız (m/s), sağa doğru pozitif. Yan kayma açısındaki "
                "değişimi hız değişiminden ayırt etmek için beta_deg kanalına ve ileri hıza bakın."
            ),
            "accel_z": (
                "Dikey ivme (m/s²), yukarı doğru pozitif. Düz ve pürüzsüz zeminde sıfıra yakın "
                "kalır. Tümseklerdeki, kerblerdeki ve tepelerdeki sıçramaları süspansiyon hareketi "
                "ve tekerlek yükleriyle karşılaştırın."
            ),
            "ang_vel_z": (
                "OutSim’den gelen, dikey eksen etrafındaki açısal hız (rad/s); yukarıdan "
                "bakıldığında saat yönünün tersine pozitiftir. Sola dönüş pozitif savrulma hızı "
                "verir. Geometrik referansla karşılaştırmak için understeer_index kanalını "
                "kullanın."
            ),
            "ang_vel_x": (
                "Açısal hız vektörünün dünya eksenlerindeki X bileşeni (rad/s), OutSim’in "
                "gönderdiği şekliyle. Araç ne yöne bakarsa baksın X haritada doğuyu gösterir; "
                "dolayısıyla bu değer ne yalpa hızı ne de yunuslama hızıdır, ikisinin yön açısına "
                "bağlı bir karışımıdır. Bunun yerine roll_rate_rads ve pitch_rate_rads kanallarını "
                "kullanın."
            ),
            "ang_vel_y": (
                "Açısal hız vektörünün dünya eksenlerindeki Y bileşeni (rad/s), OutSim’in "
                "gönderdiği şekliyle. Araç ne yöne bakarsa baksın Y haritada kuzeyi gösterir; "
                "dolayısıyla bu değer ne yalpa hızı ne de yunuslama hızıdır. Bunun yerine "
                "roll_rate_rads ve pitch_rate_rads kanallarını kullanın."
            ),
            "roll_rate_rads": (
                "Aracın boyuna ekseni etrafındaki yalpa hızı (rad/s); OutSim açısal hızının aracın "
                "burnuna doğru uzanan eksene izdüşümüdür. Pozitif = sağ taraf alçalıyor; sol "
                "viraja girişte olduğu gibi. Bir şikanda yalpa hızının tepe değerlerini direksiyon "
                "yön değişimleriyle ve yükün bir yandan diğerine transferiyle karşılaştırın."
            ),
            "pitch_rate_rads": (
                "Aracın enine ekseni etrafındaki yunuslama hızı (rad/s); OutSim açısal hızının "
                "aracın enine eksenine izdüşümüdür. Pozitif = burun yükseliyor. Frenlemede "
                "negatif, gaz verirken pozitif darbeler arayın. Yoldaki tepeler ve çukurlar da "
                "yunuslama hızını etkiler. Pedal eğrileriyle ve her aksın süspansiyon hareketiyle "
                "karşılaştırın."
            ),
            "pitch": (
                "Şasinin yunuslama açısı (radyan); burun yukarıdayken pozitiftir. Değer yol "
                "eğimini de içerir. Yunuslamayı süspansiyon hareketinden incelemek için "
                "chassis_pitch_per_long_g_rad_per_g kanalını kullanın."
            ),
            "roll": (
                "Şasinin yalpa açısı (radyan); sağ taraf aşağıdayken pozitiftir. Değer yolun yanal "
                "eğimini de içerir. Gövde yalpasını incelemek için sol ve sağ süspansiyon "
                "hareketini karşılaştırın veya chassis_roll_per_lat_g_rad_per_g kanalını kullanın."
            ),
            "heading": (
                "Aracın burnunun dünya eksenlerinde baktığı yön (rad): yukarıdan bakıldığında saat "
                "yönünün tersine ölçülür, 0 = dünya +Y yönü (LFS haritasında kuzey), ±π’de başa "
                "sarar. En çok pist haritasının üzerine bindirildiğinde işe yarar; tek başına bir "
                "zaman eğrisi olarak pek bilgi vermez."
            ),
            "current_lap_dist_m": (
                "OutSim’den gelen, aracın başlangıç/bitiş çizgisini geçtikten sonra kat ettiği "
                "mesafe (m). İzlenen yarış çizgisine bağlıdır (geniş bir çizgi turu uzatır) ve "
                "gridden başlanan bir yarışın ilk turu boyunca 0’da kalır. Virajları turlar "
                "arasında hizalamak için indexed_distance_m kanalını tercih edin."
            ),
            "indexed_distance_m": (
                "OutSim’den gelen, aracın pistin kendi cetveli üzerindeki konumu (m): hangi yarış "
                "çizgisi izlenirse izlensin pistin aynı noktası her zaman aynı değeri verir. Her "
                "turda bir kez, başlangıç/bitiş çizgisinin yakınında 0’a döner ve ilk turdan "
                "itibaren geçerlidir. Turları karşılaştırmak için tercih edilen X eksenidir."
            ),
            "yaw_rate_rads": (
                "Dikey eksen etrafındaki savrulma hızı (rad/s); sola dönüşte pozitiftir. Benzer "
                "hız ve direksiyon açılarında yaw_rate_theoretical_rads ve understeer_index ile "
                "karşılaştırın."
            ),
            "yaw_rate_theoretical_rads": (
                "Geometrik referans (rad/s): v × tan(δ) / dingil mesafesi. δ, tekerleklerden "
                "istenen direksiyon açısıdır. Studio varsa yer hızını, yoksa hız göstergesini "
                "kullanır. Dingil mesafesindeki hatalar ve hız göstergesi kullanılırken oluşan "
                "tekerlek kayması bu tahmini saptırabilir."
            ),
            "beta_deg": (
                "Gövdenin yan kayma açısı (derece), atan2(v_lat, v_long). Pozitif değer aracın "
                "burnuna göre sağına, negatif değer soluna doğru hareket ettiğini gösterir. Aynı "
                "virajda ve aynı hızda karşılaştırın. Hızlı bir değişim kaymaya işaret edebilir. "
                "Yatay hız 2 m/s’nin altındayken değer gösterilmez."
            ),
            "beta_rad": (
                "Gövdenin yan kayma açısı (radyan): araç eksenlerindeki hızla atan2(v_lat, "
                "v_long); araç sağına doğru hareket ederken pozitiftir. Bu kanal beta_deg ile "
                "aynıdır; nasıl okunacağı orada açıklanır."
            ),
            "understeer_index": (
                "d × (yaw_theoretical − yaw_measured) / |yaw_theoretical|. d, ölçülen savrulma "
                "hızının işaretidir; büyüklüğü 0,02 rad/s’nin altındaysa teorik savrulma hızının "
                "işareti kullanılır. Her iki yönde de 0, aracın referansı izlediği anlamına gelir. "
                "Pozitif değer önden kaymaya, negatif değer arkadan kaymaya işaret eder. +1, "
                "aracın hiç dönmediğini gösterir. −1’in altında araç direksiyonun tersine döner. 5 "
                "m/s’nin altında veya 0,02 rad’dan küçük direksiyon açısında değer gösterilmez."
            ),
            "transfer_long_n_real": (
                "Boyuna yük transferi (N). Studio, dört tekerleğin o andaki toplam yükünü statik "
                "ön ağırlık oranıyla çarpar ve ön aksın o andaki yükünü çıkarır. Pozitif değer "
                "yükün arkaya, negatif değer öne kaydığını gösterir. Birkaç turun benzer "
                "noktalarında, ivmeyi ve araç geometrisini kullanan transfer_long_n_theoretical "
                "ile karşılaştırın. Aradaki fark tek başına nedeni göstermez."
            ),
            "transfer_long_n_theoretical": (
                "Rijit bir aracın sahip olacağı boyuna yük transferi (N): m · a_long · h_cg / "
                "dingil mesafesi; hızlanmada pozitif (yük arkaya), frenlemede negatiftir. İşareti "
                "ve tanımı transfer_long_n_real ile aynıdır; böylece ikisi üst üste "
                "bindirilebilir."
            ),
            "transfer_lat_n_theoretical": (
                "Rijit bir aracın sahip olacağı yanal yük transferi (N): m · a_lat · h_cg / "
                "ortalama iz genişliği; sağ virajlarda pozitiftir (yük sol tekerleklere). İşareti "
                "ve tanımı transfer_lat_n_real ile aynıdır; böylece ikisi üst üste bindirilebilir."
            ),
            "transfer_lat_n_real": (
                "Ölçülen yanal yük transferi (N): sağ tekerleklerden sol tekerleklere aktarılan "
                "yük, (sol − sağ) / 2. Sağ virajlarda pozitif (sol taraf dış taraftır), sol "
                "virajlarda negatiftir. Üst üste bindirmek için transfer_lat_n_theoretical (m · "
                "a_lat · h_cg / iz genişliği) kanalını kullanın. Her aksın toplama ne kadar katkı "
                "yaptığını görmek için akslardaki sol ve sağ tekerlek yüklerini karşılaştırın."
            ),
            "load_total_n": (
                "Dört tekerleğin dikey yüklerinin toplamı (N). Yoldaki tepe ve çukurlarda oluşan "
                "değişimlere bakın. Bir tekerleğin yerden kesilip kesilmediğini görmek için her "
                "tekerleğin yükünü ve temas göstergesini kontrol edin."
            ),
            "load_front_frac": (
                "Ön aks yükünün toplam dikey yüke bölümü. Düzlükte sabit hızdaki değeri, benzer "
                "hızdaki frenlemede ulaşılan tepe değeriyle karşılaştırın. Yere basma kuvveti ve "
                "ağırlık dağılımı referans değeri etkiler."
            ),
            "load_left_frac": (
                "Toplam yükün aracın sol tarafındaki payı (0..1). Sağ virajlar sol tarafı yükler; "
                "büyüklük yanal g’ye ve ağırlık merkezi yüksekliğine bağlıdır."
            ),
            "load_diag_fl_rr_frac": (
                "(FL + RR) / toplam dikey yük. Bu çaprazı pürüzsüz bir düzlükteki değeriyle "
                "karşılaştırın. Viraj alma, kerbler ve bozuk zemin bu oranı değiştirebilir. "
                "0,5’ten sapma tek başına şasinin burulduğunu kanıtlamaz."
            ),
            "brake_bias_front_real": (
                "Ön lastiklerin boyuna kuvvetleri toplamının dört lastiğin toplamına bölümü. Fren "
                "girdisi %5’in üzerindeyken ve toplam sıfırdan farklıyken gösterilir. Aksların zıt "
                "yönlü kuvvetleri oranı 0–1 aralığının dışına çıkarabilir. Bu, lastiklerde ölçülen "
                "kuvvettir; fren dengesi ayarı değildir."
            ),
            "ffb_load_ratio": (
                "Direksiyon torkunun mutlak değeri bir referansa bölünür: verilmişse sabit "
                "referans, yoksa aracın steer_torque_ref_nm değeri, o da yoksa ölçülen "
                "büyüklüklerin genellikle bir tur üzerinden alınan 99,5. yüzdelik dilimi "
                "kullanılır. Turlar arasındaki seviyeleri yalnızca ortak bir referansla "
                "karşılaştırın. Değerin 1’i aşması tek başına FFB’nin kırpıldığını (clipping) "
                "kanıtlamaz."
            ),
            "steer_rate_rads": (
                "Tekerleklerden istenen direksiyon açısının değişim hızı (rad/s). Pozitif değer "
                "direksiyonun sola, negatif değer sağa çevrildiğini gösterir. Ani değişimleri "
                "savrulma hızı ve virajdaki yarış çizgisiyle karşılaştırın."
            ),
            "throttle_rate_per_s": (
                "Gaz girdisinin saniyedeki değişim hızı. Basarken pozitif, bırakırken negatiftir. "
                "Bir saniye boyunca korunan 1/s’lik hız, pedalın tüm hareket mesafesine karşılık "
                "gelir. Tepe değerlerini tahrik tekerleklerinin kaymasıyla karşılaştırın."
            ),
            "brake_rate_per_s": (
                "Fren girdisinin saniyedeki değişim hızı. Basarken pozitif, bırakırken negatiftir. "
                "Frenlemenin viraja girişle ne kadar örtüştüğünü görmek için pedalı bırakışı "
                "direksiyon açısı ve ön tekerlek yükleriyle karşılaştırın."
            ),
            "overlap_brake_throttle": (
                "Gaz ve fren aynı anda %5’i aştığında etkindir. Her çakışmanın süresini ve yerini "
                "kontrol edin. Vites küçültürken verilen kısa bir ara gaz, viraj boyunca süren "
                "çakışmadan farklıdır."
            ),
            "steer_reversal_rate_hz": (
                "Saniyedeki direksiyon yön değişimi sayısı; varsayılan olarak bir saniyelik "
                "pencerede ölçülür. Tekerleklerden istenen açı dönüm noktasından önce en az 0,5°, "
                "sonrasında ters yönde en az 0,5° değişmelidir. Direksiyon merkezin aynı tarafında "
                "kalabilir. Aynı virajdaki düzeltmeleri turlar arasında karşılaştırın."
            ),
            "g_total_g": (
                "Bileşke yatay ivme (g), √(a_long² + a_lat²) / g. Frenleme, hızlanma ve viraj "
                "almanın toplam büyüklüğünü gösterir. Benzer hızları ve yarış çizgilerini "
                "karşılaştırın. Her lastiğin ne kadar tutuş kullandığını tahmin etmek için o "
                "lastiğin kuvvetlerine ve yüküne bakın."
            ),
            "susp_compression_front_avg_m": (
                "İki ön süspansiyonun ortalama sıkışması (metre). Frenlemeden önceki ve frenleme "
                "sırasındaki değeri karşılaştırın. Daha fazla sıkışma yerden yüksekliği "
                "azaltabilir; ancak bu değer tek başına tabanın yere değip değmediğini göstermez."
            ),
            "susp_compression_rear_avg_m": (
                "İki arka süspansiyonun ortalama sıkışması (metre). Viraj çıkışında hızlanırken "
                "oluşan değişimi ön aksla ve arka tekerlek yükleriyle karşılaştırın. Mutlak yerden "
                "yükseklik aracın geometrisine de bağlıdır."
            ),
            "rake_compression_m": (
                "Ortalama ön sıkışma eksi ortalama arka sıkışma (metre). Pozitif değer ön "
                "süspansiyonun daha fazla sıkıştığını gösterir. Aracın nasıl yunusladığını görmek "
                "için kararlı bir referans duruma göre değişimleri karşılaştırın. Durağan "
                "durumdaki sıkışma akslar arasında farklı olabilir."
            ),
            "slip_angle_balance_rad": (
                "Öndeki ortalama |tan(α)| eksi arkadaki aynı ortalama. Küçük kayma açılarında "
                "tan(α) ≈ α (radyan) olur. Pozitif değer kayma açısının önde, negatif değer arkada "
                "daha büyük olduğunu gösterir. Dengeyi değerlendirmeden önce tekerlek yüklerini ve "
                "savrulmayı kontrol edin."
            ),
            "brake_power_w": (
                "Fren girdisi %5’in üzerindeyken watt cinsinden güç max(0, −ΣF_long) × v olur. "
                "F_long, her lastiğin boyuna kuvvetidir. Studio yer hızını, yoksa hız göstergesini "
                "kullanır. Fren girdisi %5 veya altındayken güç sıfırdır. Frenleme enerjisini "
                "joule cinsinden karşılaştırmak için zamana göre integralini alın. Bu değer disk "
                "sıcaklığını ölçmez."
            ),
            "throttle_reversal_rate_hz": (
                "Saniyedeki gaz yön değişimi sayısı; varsayılan olarak bir saniyelik pencerede "
                "ölçülür. Pedal bir yönde hareket mesafesinin en az %2’si kadar, ardından ters "
                "yönde yine en az %2 kadar hareket etmelidir. Tek başına bir duraksama sayılmaz. "
                "Gazı tekrar tekrar bırakmaları tahrik tekerleklerinin kaymasıyla karşılaştırın."
            ),
            "coasting": (
                "İki pedal da %5’in altındadır ve hız 3 m/s’yi aşar. Studio yer hızını, yoksa hız "
                "göstergesini kullanır. Freni bırakmanızla gaza dönmeniz arasında ne kadar "
                "beklediğinizi karşılaştırın. Araç motor freni ve hava direnci nedeniyle yine de "
                "yavaşlayabilir."
            ),
            "trail_brake_intensity": (
                "Fren girdisinin, tekerleklerden istenen direksiyon açısının mutlak değeriyle "
                "çarpımı. Sıfırdan farklı bir değer, hangi yönde olursa olsun aynı anda fren "
                "yapıldığını ve direksiyon çevrildiğini gösterir. Aracın nasıl tepki verdiğini "
                "görmek için bu anları ön lastiklerin yükü ve kaymasıyla karşılaştırın."
            ),
            "chassis_roll_per_lat_g_rad_per_g": (
                "Sol ve sağ süspansiyon hareketinden, düşük ivmeli bir referans duruma göre tahmin "
                "edilen yalpa (rad/g). Gövde, dönüş yönü ne olursa olsun virajın dışına doğru "
                "yattığında pozitiftir. Yalnızca yanal ivmenin büyüklüğü 2 m/s²’yi aştığında "
                "gösterilir. Kerblerden uzak, kararlı bölümleri karşılaştırın."
            ),
            "chassis_pitch_per_long_g_rad_per_g": (
                "Ön ve arka süspansiyon hareketinden, düşük ivmeli bir referans duruma göre tahmin "
                "edilen yunuslama (rad/g). Frenlemede burnun dalması veya hızlanmada arkanın "
                "çökmesi durumunda pozitiftir. Yalnızca boyuna ivmenin büyüklüğü 2 m/s²’yi "
                "aştığında gösterilir."
            ),
            "accel_x_road_mps2": (
                "Studio, yol eğimini telafi etmek için accel_long_mps2 değerine g × sin(eğim "
                "açısı) ekler. Yokuş yukarı ve yokuş aşağı ivmeyi karşılaştırmak için kullanın. "
                "Hava direnci ve yuvarlanma direnci sonucu yine de etkiler."
            ),
            "velocity_heading_rad": (
                "Hareket yönü (radyan), atan2(vel_y, vel_x); dünya +X ekseninden saat yönünün "
                "tersine ölçülür. Aracın yön açısı ise +Y eksenini kullanır. Yalnızca yatay hız 1 "
                "m/s’nin üzerindeyken hesaplanır. Pist yönüyle (track_heading_rad) karşılaştırmak "
                "için yaw_misalign_rad kanalını kullanın."
            ),
            "yaw_misalign_rad": (
                "Hareket yönü eksi pist yönü (radyan), ±π aralığına sarılır. Pozitif değer "
                "referans çizgisine göre sola, negatif değer sağa doğru hareketi gösterir. Sıfır, "
                "yanal ofsetten bağımsız olarak çizgiye paralel ve aynı yönde hareket anlamına "
                "gelir. Gövdenin yan kayması için beta_deg kanalına bakın."
            ),
            "track_node": (
                "Pist tablosunda, bitiş düğümünden (satır 0) itibaren sayılan en yakın satır; "
                "LFS’nin kendi dosyalarında kullandığı düğüm ID’si değildir. Ayrık bir tam "
                "sayıdır; birleştirme anahtarı olarak kullanışlıdır, Y ekseni olarak değil."
            ),
            "track_s_m": (
                "Bitiş düğümünden itibaren pistin referans çizgisi boyunca mesafe (metre). Studio "
                "aracın konumunun bu çizgi üzerindeki izdüşümünü alır. Mesafe bitiş düğümünde "
                "sıfırlanır. Bu izdüşüm indexed_distance_m değerinden farklı olabileceği için her "
                "iki turda da aynı mesafe kaynağını kullanın."
            ),
            "track_z_m": (
                "Aracın bulunduğu konumda pist çizgisinin yüksekliği (m); çevresindeki iki düğüm "
                "arasında enterpolasyonla hesaplanır."
            ),
            "track_heading_rad": (
                "Aracın bulunduğu konumda pist çizgisinin yönü (rad); düğümler arasında "
                "enterpolasyonla hesaplanır ve velocity_heading_rad gibi dünya +X ekseninden saat "
                "yönünün tersine ölçülür (aracın heading kanalı ise +Y ekseninden ölçülür). "
                "Hareket yönünün buna göre farkını yaw_misalign_rad verir."
            ),
            "track_curvature_1_per_m": (
                "Referans çizgisinin işaretli eğriliği κ (1/m). Sol virajlarda pozitif, sağ "
                "virajlarda negatif, düzlüklerde sıfıra yakındır. Yarıçap 1/|κ| değerine eşittir."
            ),
            "track_radius_m": (
                "Pistin referans çizgisinin yarıçapı (metre), 1/|κ|; 1000 km ile sınırlıdır. "
                "Yarıçap küçüldükçe viraj keskinleşir. Kendi yarış çizginizin yarıçapı farklı "
                "olabilir; bu nedenle bu kanal tek başına viraj hızınızı öngöremez."
            ),
            "track_slope_pct": (
                "Aracın bulunduğu konumdaki pist eğimi (%): pist çizgisi boyunca yükselmenin yatay "
                "mesafeye oranı. Pozitif = yokuş yukarı. Eğimin etkisini gidermek için "
                "accel_long_mps2 ile birlikte kullanılır."
            ),
            "track_width_m": (
                "Sürüş koridorunun genişliği (metre); pist düğümleri arasında enterpolasyonla "
                "hesaplanır. Koridor, görünen asfalttan veya LFS’nin uyguladığı pist sınırlarından "
                "farklı olabilir."
            ),
            "track_offset_m": (
                "Aracın yanal konumu (m): pist çizgisine dik uzaklık; hareket yönünün sağında "
                "pozitif, solunda negatiftir. Pisti nerede daha fazla kullandığınızı görmek için "
                "turlar arasında karşılaştırın; koridorun genişliği track_width_m kadardır, ancak "
                "pist çizgisi her zaman koridorun ortasından geçmez."
            ),
            "segment_kind": (
                "Geçerli pist segmentinin kategorik etiketi: straight | left | right (düzlük | sol "
                "| sağ). İstatistikleri segment türüne göre gruplamak için kullanışlıdır."
            ),
            "segment_id": (
                "Geçerli segmentin (düzlük veya viraj) tam sayı ID’si. Segment 0 bitiş çizgisini "
                "içerir; bu nedenle turun iki ucunu da kapsar. Metrikleri turlar ve stintler "
                "boyunca viraj bazında toplamanızı sağlar."
            ),
            "dl_tc_active": (
                "Gösterge panelindeki çekiş kontrolü lambası. LFS, TC gücü keserken bu lambayı "
                "yakar ve sistem kapalıyken de yanık bırakır; dolayısıyla hiç sönmeyen bir lamba "
                "“TC kapalı” anlamına gelir. Kısa yanıp sönmeler müdahaleleri gösterir. Çıkışta "
                "tekrarlanıyorlarsa gaza basarken tahrik tekerleklerinin kaymasını kontrol edin ve "
                "gazı daha kademeli vermeyi deneyin. Bu lambanın bulunmadığı araçlarda her zaman "
                "0’dır."
            ),
            "dl_abs_active": (
                "Gösterge panelindeki ABS lambası. LFS, ABS fren basıncını azaltırken bu lambayı "
                "yakar ve sistem kapalıyken de yanık bırakır; dolayısıyla hiç sönmeyen bir lamba "
                "“ABS kapalı” anlamına gelir. Kısa yanıp sönmeler müdahaleleri gösterir. Düz "
                "çizgide mi yoksa viraja girerken mi oluştuklarını görmek için fren girdisini ve "
                "tekerlek kaymasını karşılaştırın. Bu lambanın bulunmadığı araçlarda her zaman "
                "0’dır."
            ),
            "dl_pit_limiter": "Pit hız sınırlayıcı devrede.",
            "dl_handbrake": "El freni çekili uyarısı.",
            "dl_shift_light": (
                "LFS’nin bildirdiği vites ışığı. Yandığı anı devir, vites değişimi ve değişimden "
                "sonraki hızlanmayla karşılaştırın. Lamba tek başına en hızlı vites değiştirme "
                "noktasını belirlemez."
            ),
            "dash_lights": (
                "OutGauge DashLights bit maskesi: bu aracın gösterge panelinde bulunan lambalar. "
                "Bir araç için sabittir ve tur hakkında bilgi vermez; dl_* kanalları show_lights "
                "değerinden çözülür."
            ),
            "show_lights": (
                "OutGauge ShowLights bit maskesi: şu anda yanan lambalar (dash_lights ile aynı "
                "DL_x bitleri). Maskenin tek tek bitleri dl_* kanallarıdır."
            ),
            "ctx_wind": (
                "InSim’den gelen seans rüzgâr ayarı: 0 = kapalı, 1 = zayıf, 2 = kuvvetli. Bu bir "
                "ayardır, ölçülen rüzgâr hızı değildir; LFS rüzgârın hızını veya yönünü bildirmez."
            ),
            "dl_oil_warn": (
                "OutGauge ShowLights’tan gelen yağ basıncı uyarı lambası. Bu bit lambanın yanıp "
                "yanmadığını bildirir. LFS bu kanallarda kullanılabilir bir yağ basıncı veya yağ "
                "sıcaklığı değeri vermez."
            ),
            "dl_battery_warn": "Akü / alternatör uyarısı.",
            "dl_fullbeam": "Uzun farlar açık.",
            "dl_signal_l": "Sol dönüş sinyali.",
            "dl_signal_r": "Sağ dönüş sinyali.",
        },
        suffixes=(
            (
                "_susp_deflect_m",
                (
                    "Bu tekerlekteki süspansiyonun yüksüz konuma göre sıkışması (metre). "
                    "Frenlemenin, viraj almanın ve kerblerin süspansiyonu nasıl etkilediğini "
                    "görmek için dört eğriyi de karşılaştırın. Yalnızca bir taraftaki sıçrama bir "
                    "tümseğe veya kerbe işaret edebilir."
                ),
            ),
            (
                "_vertical_load_n",
                (
                    "Yola dik yük (newton). Sıfıra yakın bir değer lastiğin çok az yük taşıdığını "
                    "gösterir. Yerle temas için tekerleğin touching göstergesini kontrol edin. "
                    "Yükün nasıl yer değiştirdiğini görmek için her aksta sol ve sağı "
                    "karşılaştırın."
                ),
            ),
            (
                "_slip_ratio",
                (
                    "Boyuna kayma oranı. Sıfır, kaymasız yuvarlanma demektir. Pozitif değer "
                    "tekerleğin yuvarlanma için gerekenden hızlı, negatif değer daha yavaş "
                    "döndüğünü gösterir. Kaymadaki artışın hangi noktadan sonra daha fazla kuvvet "
                    "üretmediğini görmek için benzer tekerlek yüklerinde boyuna kuvveti "
                    "karşılaştırın."
                ),
            ),
            (
                "_tan_slip_angle",
                (
                    "Tekerleğin baktığı yön ile hareket yönü arasındaki açının tanjantı. Açıyı "
                    "radyan olarak elde etmek için atan kullanın. Benzer tekerlek yüklerinde yanal "
                    "kuvveti karşılaştırın. En yüksek kuvvetin oluştuğu kayma açısı lastiğe ve "
                    "koşullara göre değişebilir."
                ),
            ),
            (
                "_x_force_n",
                (
                    "Aracın X ekseni yönündeki tekerlek kuvveti (newton), sağa doğru pozitif. "
                    "Tekerlek direksiyonla çevrilmişken bu değer yanal ve boyuna lastik "
                    "kuvvetlerini birbirine karıştırır. Tekerleğe göre kuvvetler için "
                    "tyre_lat_force ve tyre_long_force kanallarını kullanın."
                ),
            ),
            (
                "_y_force_n",
                (
                    "Bu tekerleğin araca ileri yönde uyguladığı kuvvet (N); araç eksenlerinde, "
                    "OutSim’in gönderdiği şekliyle. Direksiyonla çevrilmiş bir tekerlekte viraj "
                    "kuvvetinin bir bölümü (F_lat·sin(direksiyon açısı)) burada görünür ve "
                    "frenleme gibi durur: çekiş ve fren kuvvetlerini okumak için tyre_long_force "
                    "kanalını kullanın."
                ),
            ),
            (
                "_tyre_lat_force_n",
                (
                    "Lastiğe etki eden yanal kuvvet (newton), lastiğin sağına doğru pozitif. "
                    "Studio, araç eksenlerindeki kuvveti bu tekerleğin direksiyon açısı kadar "
                    "döndürür. Eğrideki bir düzleşmeyi tutuş limiti saymadan önce benzer yük ve "
                    "frenleme seviyelerinde kuvveti kayma açısıyla karşılaştırın."
                ),
            ),
            (
                "_tyre_long_force_n",
                (
                    "Temas yüzeyindeki boyuna kuvvet (N), lastiğin yuvarlanma yönünde: ileri "
                    "çekişte pozitif, frenlemede negatiftir; serbest dönen bir tekerlekte virajda "
                    "bile sıfıra yakındır. Sürtünme elipsine göre, büyük bir yanal kuvvet üretmek "
                    "aynı anda ekleyebileceğiniz en yüksek boyuna kuvveti azaltır."
                ),
            ),
            (
                "_ang_vel_rads",
                (
                    "Tekerleğin açısal hızı (rad/s). Etkin yuvarlanma yarıçapıyla çarpıldığında "
                    "lastik sırtının yaklaşık hızını verir. Dört tekerlek virajda farklı hızlarda "
                    "ilerleyebildiğinden boyuna kayma için bu tekerleğin kayma oranını kullanın."
                ),
            ),
            (
                "_lean_rel_road_rad",
                (
                    "Tekerleğin yola göre kamberi (radyan). Virajın aynı bölümünde lastik yükü ve "
                    "yanal kuvvetle karşılaştırın. Süspansiyon hareket ettikçe açı değişir."
                ),
            ),
            (
                "_air_temp_c",
                (
                    "Lastiğin içindeki havanın sıcaklığı (°C). Aynı tekerleği birkaç tur boyunca "
                    "aynı pist konumunda karşılaştırın. Sıcaklık yükseliyorsa kaymayı ve yükü de "
                    "kontrol edin. OutSim ve OutGauge, sırt ve karkas sıcaklıklarını ayrı ayrı "
                    "vermez."
                ),
            ),
            (
                "_slip_fraction",
                (
                    "Lastiğin temas yüzeyinin kayan payı, 0 ile 1 arasında. 1’e yakın değerlerde "
                    "yüzeyin neredeyse tamamı kayar. Kaymanın boyuna mı, yanal mı yoksa ikisi "
                    "birden mi olduğunu anlamak için kayma oranına ve kayma açısına bakın."
                ),
            ),
            (
                "_touching",
                (
                    "Lastik bir yüzeyle temas ederken 1, havadayken 0. Havada anlamını yitiren "
                    "diğer lastik kanallarını maskelemek için kullanın."
                ),
            ),
            (
                "_steer_rad",
                (
                    "Bu tekerleğin direksiyon açısı (radyan), sola doğru pozitif. Toe ve "
                    "direksiyon geometrisi tekerlekler arasında açı farkı yaratabilir. İki ön "
                    "tekerleği de aynı an için input_steer ile karşılaştırın."
                ),
            ),
            (
                "_lockup",
                (
                    "Studio, 25 km/h ve üzerindeki hızlarda, yerle temas eden yüklü bir lastiğin "
                    "temas yüzeyinin en az %95’i kayıyorsa ve yeterli negatif boyuna kayma varsa "
                    "bunu kilitlenme olarak işaretler; buna yanal kayma da eşlik edebilir. "
                    "Tekerlek yine de dönüyor olabilir."
                ),
            ),
            (
                "_wheelspin",
                (
                    "Studio, yerle temas eden yüklü bir lastiğin temas yüzeyinin en az %95’i "
                    "kayıyorsa ve yeterli pozitif boyuna kayma varsa bunu patinaj olarak "
                    "işaretler. Tekerlek aynı anda hem patinaj yapabilir hem de yana kayabilir. "
                    "Gazı ve tekerlek yükünü kontrol edin."
                ),
            ),
            (
                "_sliding",
                (
                    "Studio, 3 m/s ve üzerindeki hızlarda, yerle temas eden yüklü bir lastiğin "
                    "temas yüzeyinin en az %95’i kayıyorsa ve kayma açısı yeterince büyükse bunu "
                    "yanal kayma olarak işaretler; buna boyuna kayma da eşlik edebilir. Ön ve arka "
                    "tekerlekleri aynı an için karşılaştırın."
                ),
            ),
            (
                "_susp_speed_mps",
                (
                    "Süspansiyon sıkışmasının değişim hızı (m/s); sıkışmada pozitif, geri dönüşte "
                    "negatiftir. Amortisör histogramındaki yüksek ve düşük hız, süspansiyonun "
                    "hareketini ifade eder. Tepe değerlerini kerblere veya gövde hareketine "
                    "bağlamadan önce pistin neresinde oluştuklarını kontrol edin."
                ),
            ),
        ),
        prefixes=(
            (
                "friction_use_",
                (
                    "Lastiğin sürtünme elipsinin tahmini kullanımı, √((F_long / (μ_long × Fz))² + "
                    "(F_lat / (μ_lat × Fz))²). Fz, yere basma kuvvetini de içeren ölçülen yüktür. "
                    "Lastik katsayılarını araç profili sağlar. Modelin limiti 1’dir. Değer bunu "
                    "aşarsa kaymayı, yük değişimlerini ve varsayılan katsayıları kontrol edin. "
                    "Yerle temas yokken, 50 N altında veya tekerleğin statik yükünün %10’unun "
                    "altında değer gösterilmez."
                ),
            ),
            (
                "tyre_work_w_",
                (
                    "Bu lastikte kaymayla harcanan tahmini güç (watt), v × (|F_long × slip_ratio| "
                    "+ |F_lat × tan(α)|). Studio yer hızını, yoksa hız göstergesini kullanır. "
                    "Joule cinsinden bir enerji tahmini için her tekerleğin zamana göre "
                    "integralini ayrı ayrı alın. Bu kanal aşınmayı ölçemez, basıncı da öngöremez."
                ),
            ),
        ),
        groups={
            "Vehicle": (
                "Aracın temel durumu: OutGauge’den gelen hız göstergesi değeri ve OutSim’den gelen "
                "gerçek yer hızı."
            ),
            "Engine": (
                "Güç aktarma organlarına ait kanallar: OutGauge’den devir (RPM), vites, yakıt ve "
                "turbo; OutSim’den motor devri ve kullanılabilir tork. Motor sıcaklığı, yağ "
                "sıcaklığı ve yağ basıncı alanları mevcuttur ancak LFS bunları 0’da bırakır."
            ),
            "Driver": (
                "Pedallar, el freni, istenen direksiyon açısı ve direksiyon torku. Girdilerin "
                "zamanlamasını, farklı turlarda aynı noktada aracın verdiği tepkiyle "
                "karşılaştırın."
            ),
            "Chassis": (
                "OutSim’den gelen ivme, hız, açısal hız ve yönelim. Harita eksenleri doğuyu (X), "
                "kuzeyi (Y) ve yukarıyı (Z) gösterir. Studio, yatay bileşenleri aracın boyuna ve "
                "enine yönlerinde ifade etmek için yön açısını kullanır."
            ),
            "Suspension": (
                "Her tekerlek için süspansiyon hareketi, dikey yük, amortisör hızı ve direksiyon "
                "açısı."
            ),
            "Tyre": (
                "Her lastik için kayma oranı, kayma açısının tanjantı, kuvvetler, hava sıcaklığı "
                "ve yerle temas."
            ),
            "Aids": (
                "OutGauge’in bildirdiği gösterge paneli lambaları. DashLights araçta bulunan "
                "lambaları listeler. ShowLights bunların o andaki durumunu verir. Sürekli yanan "
                "bir TC veya ABS lambası, ilgili sürüş yardımcısının devre dışı olduğu anlamına "
                "gelebilir."
            ),
            "Derived": (
                "Studio’nun ham OutSim/OutGauge kanallarından hesapladığı büyüklükler: önden kayma "
                "endeksi, yük transferleri, sürtünme kullanımı vb."
            ),
            "Lap": (
                "Zaman ve tura göre mesafeler; X ekseni olarak ve eğrileri turlar arasında "
                "hizalamak için kullanılır."
            ),
            "Track": (
                "Aracın izdüşüm konumundaki pist geometrisi: eğrilik, yarıçap, eğim, koridor "
                "genişliği ve aracın referans çizgisine göre yanal ofseti."
            ),
            "Context": (
                "Her örnekle birlikte kaydedilen seans bilgileri: araç, pist, hava durumu ve "
                "rüzgâr ayarları ile izlenen araç için InSim’den gelen son tur ve ara zaman "
                "verileri. Kayıtları gruplamak ve seans değişikliklerini belirlemek için bu "
                "alanları kullanın."
            ),
        },
        default="",
    ),
    focus=ChannelHelp(
        columns={
            "speed_ms": (
                (
                    "Bu kanalı ground_speed_ms ile karşılaştırın; iki hız birbirinden ayrıldığında "
                    "her tekerleğin kayma oranını kontrol edin."
                ),
                (
                    "Frenlemede hız göstergesinin düşük göstermesi kilitlenmeye, çıkışta yüksek "
                    "göstermesi patinaja işaret edebilir."
                ),
            ),
            "ground_speed_ms": (
                (
                    "En düşük hızı ve çıkışta sabit bir noktadaki hızı karşılaştırın. Bir sonraki "
                    "frenleme noktasındaki zaman farkını kontrol edin."
                ),
                (
                    "Daha hızlı bir giriş tam gaza geçişi geciktiriyorsa sonraki düzlükteki "
                    "hızınızı karşılaştırın."
                ),
            ),
            "throttle": (
                (
                    "Gaza basışı, tahrik tekerleklerinin kayması ve tam gazda geçen süreyle "
                    "karşılaştırın."
                ),
                (
                    "Çıkışta tekerlekler patinaj yapıyorsa direksiyonu açtıkça gazı kademeli "
                    "olarak vermeyi deneyin."
                ),
            ),
            "brake": (
                (
                    "Her turda frenlemenin nerede başladığını, pedalın ne kadar hızlı "
                    "bırakıldığını ve aracın viraja ne kadar hız taşıdığını karşılaştırın."
                ),
                (
                    "Ön tekerlekler viraja girişte kilitleniyorsa freni bırakışınızı, "
                    "tekerleklerin dönmeye devam ettiği bir turla karşılaştırın."
                ),
            ),
            "input_steer": (
                (
                    "Aracın art arda turlarda aynı noktada nasıl tepki verdiğini görmek için "
                    "direksiyon düzeltmelerini savrulma hızıyla karşılaştırın."
                ),
                (
                    "Tekrar tekrar düzeltme yapıyorsanız daha kararlı bir tura göre viraja daha "
                    "erken mi girdiğinizi yoksa daha fazla hız mı taşıdığınızı kontrol edin."
                ),
            ),
            "steer_torque_nm": (
                (
                    "Direksiyon açısı arttıkça direksiyon torkunu ön kayma açısı, tekerlek yükü ve "
                    "savrulma tepkisiyle karşılaştırın."
                ),
                (
                    "Direksiyon viraj ortasında hafifliyorsa direksiyonu daha fazla çevirmenin "
                    "yarış çizginizi gerçekten daraltıp daraltmadığını kontrol edin."
                ),
            ),
            "accel_long_mps2": (
                (
                    "Aynı hızdaki yavaşlamayı karşılaştırın ve frenin ne zaman bırakılmaya "
                    "başlandığını kontrol edin."
                ),
                (
                    "Direksiyonu çevirirken freni nasıl bıraktığınızı ve aracın kararlı kalıp "
                    "kalmadığını kontrol edin."
                ),
            ),
            "accel_lat_mps2": (
                (
                    "Benzer hızlardaki yanal ivmeyi karşılaştırın; yarış çizgisini, pistin yanal "
                    "eğimini ve lastik yüklerini kontrol edin."
                ),
                (
                    "Bir turda tepe değeri daha yüksekse çıkışta da daha fazla hız koruyup "
                    "korumadığınızı kontrol edin."
                ),
            ),
            "understeer_index": (
                (
                    "Giriş, apeks ve çıkıştaki tepe değerlerini freni bırakma ve gaza basma "
                    "anlarıyla karşılaştırın."
                ),
                (
                    "Araç dışarı açılıyorsa giriş hızınızı kontrol edin. Çıkışta arka kaçıyorsa "
                    "gaza daha kademeli basmayı deneyin."
                ),
            ),
            "brake_bias_front_real": (
                (
                    "Pilot freni bırakırken frenleme kuvvetinin ön payını aks yükleri ve tekerlek "
                    "kaymasıyla karşılaştırın."
                ),
                (
                    "Araç girişte kararlılığını kaybediyorsa freni bıraktığınız ve dönmeye "
                    "başladığınız anı daha kararlı bir turla karşılaştırın."
                ),
            ),
        },
        suffixes=(
            (
                "_slip_ratio",
                (
                    (
                        "Frenlemede veya hızlanmada, benzer tekerlek yükünde daha fazla kaymanın "
                        "daha fazla boyuna kuvvet üretip üretmediğini kontrol edin."
                    ),
                    (
                        "Freni bırakırken veya gaza basarken daha yumuşak davranmanın kaymadaki "
                        "ani değişimleri azaltıp azaltmadığını kontrol edin."
                    ),
                ),
            ),
            (
                "_tan_slip_angle",
                (
                    (
                        "Giriş, apeks ve çıkışta ön ve arka kayma açılarını lastik kuvvetleriyle "
                        "karşılaştırın."
                    ),
                    (
                        "Ön lastikler kayıyorsa direksiyonu daha fazla çevirmenin yarış çizginizi "
                        "mi değiştirdiğini yoksa yalnızca kaymayı mı artırdığını kontrol edin."
                    ),
                ),
            ),
            (
                "_vertical_load_n",
                (
                    (
                        "Araç viraja girerken ve düzelirken her aksta iç ve dış tekerlek yüklerini "
                        "karşılaştırın."
                    ),
                    (
                        "Freni bırakıp direksiyonu çevirirken iç tekerlek yükünün nasıl "
                        "değiştiğini kontrol edin."
                    ),
                ),
            ),
            (
                "_susp_speed_mps",
                (
                    (
                        "Kerblerdeki sıkışma ve geri dönüş hızlarını kararlı virajlardaki hızlarla "
                        "karşılaştırın."
                    ),
                    (
                        "Araç kerbden sonra zıplıyorsa farklı yarış çizgilerinde gaza ne kadar "
                        "erken dönebildiğinizi karşılaştırın."
                    ),
                ),
            ),
        ),
        prefixes=(
            (
                "friction_use_",
                (
                    (
                        "Hangi tekerleğin en yüksek tahmini kullanıma ulaştığını kontrol edin; "
                        "yükünü ve kaymasını turlar arasında karşılaştırın."
                    ),
                    (
                        "Çıkışta bir tekerlek patinaj yapıyorsa tam gaza geçmeden önce direksiyonu "
                        "daha fazla açmayı deneyin."
                    ),
                ),
            ),
            (
                "tyre_work_w_",
                (
                    (
                        "Tekerlek bazında tahmini enerji kaybını kayma olayları ve lastik hava "
                        "sıcaklığındaki değişimlerle karşılaştırın."
                    ),
                    (
                        "Art arda turlarda hangi virajların uzun süren patinaja veya kaymaya yol "
                        "açtığını kontrol edin."
                    ),
                ),
            ),
        ),
        groups={
            "Driver": (
                "Pedal ve direksiyon girdilerini farklı turlarda aynı noktada karşılaştırın.",
                (
                    "Aynı düzeltmenin sürekli tekrarlandığı bir viraj bulun ve giriş hızınızı "
                    "karşılaştırın."
                ),
            ),
            "Engine": (
                (
                    "Stint boyunca devri, vites değiştirme noktalarını ve yakıt tüketimini "
                    "karşılaştırın. Yalnızca geçerli sinyali olan kanalları kullanın."
                ),
                (
                    "Farklı turlarda aynı düzlükte vites değişiminden sonraki hızlanmayı "
                    "karşılaştırın."
                ),
            ),
            "Chassis": (
                (
                    "Aracın ne kadar hızlı tepki verdiğini görmek için savrulma hızını ve yanal "
                    "ivmeyi direksiyon girdisiyle karşılaştırın."
                ),
                (
                    "Aracın nerede dönmeye başladığını veya dışarı açıldığını kontrol edin; "
                    "ardından giriş hızınızı ve freni bıraktığınız anı gözden geçirin."
                ),
            ),
            "Suspension": (
                (
                    "Kerbe çarpmadan önce, çarpma sırasında ve sonrasında süspansiyon hareketini "
                    "ve tekerlek yükünü karşılaştırın."
                ),
                (
                    "Kerb üzerindeki yarış çizgilerini karşılaştırın ve hangisinin daha az "
                    "direksiyon düzeltmesiyle yeniden hızlanmanıza izin verdiğini kontrol edin."
                ),
            ),
            "Tyre": (
                (
                    "Art arda turlarda aynı noktadaki lastik kuvvetini, kaymasını ve yükünü "
                    "karşılaştırın."
                ),
                (
                    "Tekrarlanan kaymaların fren yaparken mi, dönerken mi yoksa gaz verirken mi "
                    "başladığını kontrol edin."
                ),
            ),
            "Track": (
                (
                    "Frenleme noktalarında ve çıkış hızında turlar arasında tekrarlanan farkları "
                    "bulmak için eğriliği ve eğimi kullanın."
                ),
                (
                    "Viraja giriş, apeks ve çıkış için tutarlı referanslar belirlemek üzere "
                    "geometri kanallarını kullanın."
                ),
            ),
        },
        default=(
            (
                "Tekrarlanan farkları belirlemek için bu kanalı turlar arasında aynı sektörde "
                "karşılaştırın."
            ),
            (
                "Eğrinin referans turdan ayrıldığı yerde direksiyon ve pedal girdilerinizi kontrol "
                "edin."
            ),
        ),
    ),
)
