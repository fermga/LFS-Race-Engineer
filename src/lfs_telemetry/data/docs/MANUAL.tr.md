# LFS Race Engineer · Kullanım kılavuzu

Studio’yu kaydedilmiş turları incelemek, bir seansı kaydetmek veya bir pilotu
canlı takip etmek için kullanın. Bu kılavuzu ana pencerenin yanında açık
tutabilirsiniz. Kılavuzu açmak için <kbd>Shift</kbd>+<kbd>F1</kbd> tuşlarına,
kanal rehberi için <kbd>F1</kbd> tuşuna basın. Kalın yazılmış adlar,
uygulamadaki kontrollerin adlarıyla aynıdır.

F. Martinez Gamo (LFS’de wuu, CESAV’da naiqun),
[CESAV](https://www.cesav.es/) topluluğunun ve
[BRM](https://www.cesav.es/index.php?pid=6&team=46) takımının bir üyesi olarak
edindiği deneyimden ilham alarak LFS Race Engineer uygulamasını geliştirdi.

[JaumeAC](https://www.cesav.es/index.php?pid=37&piloto=2859) (BRM) · Test pilotu ve yazılım test uzmanı

## Bölümler

| Görev | Bölümler |
| --- | --- |
| Başlangıç | [1. Kurulum](#1-kurulum-ve-güncellemeler) · [2. LFS’ye bağlanma](#2-lfsye-bağlanma) · [3. Pencere ve tuşlar](#3-studioda-gezinme) · [4. Tur seçme](#4-tur-seçme-ve-referans-belirleme) |
| Karşılaştırma | [5. Analiz ve kanallar](#5-analiz-ve-telemetri-kanalları) · [6. Amortisörler](#6-amortisörler) · [7. Sektörler](#7-sektörler) · [8. Stint](#8-stint) |
| Canlı | [9. Kayıt](#9-seans-kaydetme) · [10. Overlay](#10-overlay-sekmesi) · [11. VR](#11-vr-yansıtması) · [12. Gözlemci](#12-gözlemci-sekmesi) |
| Pistte | [Trafik ve radar](#107-rakipleri-trafikten-ayırt-etme) · [Canlı harita ve renkler](#108-canlı-harita-ve-renkler) · [Pilot paneli](#123-gözlemlenen-pilot-paneli) · [Sektörleri karşılaştırma](#124-sektörleri-canlı-karşılaştırma) · [Seansın turları](#126-seansın-turları) |
| Başvuru | [13. Harita ve yükselti](#13-pist-haritası-ve-yükselti) · [14. Menüler ve RAF](#14-menüler-ve-tekrarları-içe-aktarma) · [15. Araç verileri](#15-araç-verileri) · [16. Dosyalar ve yedekler](#16-dosyalar-ve-yedekler) |
| Paylaşım | [Sayfayı paylaşma](#sayfayı-paylaşma) · [Canlı videoyu paylaşma](#canlı-video-paylaşma) · [İnternet üzerinden paylaşma](#sayfayı-internet-üzerinden-paylaşma) · [Kamera kontrolünü paylaşma](#kamera-kontrolünü-paylaşma) · [Sonraki pit stop (F12)](#sonraki-pit-stop-f12) · [Monitör, Reji ve grafikler](#1210-monitör-reji-ve-grafikler) · [Reji](#109-reji) |
| Asistan | [20. Kendi asistanınız](#20-kendi-asistanınız) |
| Yardım | [17. Örnekler](#17-üç-pratik-iş-akışı) · [18. Sorun giderme](#18-sorun-giderme) · [19. Sınırlar](#19-sonuçları-yorumlama) |

## 1. Kurulum ve güncellemeler

Kurulum programı, uygulamayı ve bağımlılıklarını içerir. 64 bit Windows 10
sürüm 1809 veya sonrasını gerektirir. Kayıtlı turları LFS kapalıyken analiz
edebilirsiniz. Canlı telemetri için LFS 0.8B veya sonraki bir sürümü kullanın.

1. En son sürümü [web sitesindeki](https://fermga.github.io/LFS-Race-Engineer/tr/)
   düğmeyle indirin. `lfs-race-engineer-setup-x.y.z.exe` dosyası ve ona ait
   `.sha256` dosyası, önceki sürümlerle birlikte
   [proje sürümleri](https://github.com/fermga/LFS-Race-Engineer/releases)
   sayfasında da bulunur. Yerel bir derlemenin adında kısa bir commit kimliği
   bulunabilir. Aynı sürüm numarasını taşıyan iki derlemeyi karşılaştırırken
   **Yardım → Hakkında** bölümüne bakın.
2. Kurulum programı imzasızdır. Açmadan önce kaynağını kontrol edin.
   PowerShell’de, gerçek dosya adını kullanarak
   `Get-FileHash .\file.exe -Algorithm SHA256` komutunu çalıştırın. Sonucu, o
   derleme için verilen sağlama toplamıyla karşılaştırın. Değerler farklıysa
   devam etmeyin ve yeni bir kopya edinin.
3. Kurulum programını kendi hesabınız için veya tüm kullanıcılar için
   çalıştırın. İkinci seçenek yönetici hakları gerektirir. Yalnızca kendi
   hesabınıza kuruyorsanız turlarınızın klasörünü de seçin. Kurulum
   programı, turların bu klasörde nasıl düzenlendiğini gösterir. Masaüstü
   kısayolu ekleyebilir ve Studio’yu CSV dosyalarını açabilecek
   uygulamalardan biri olarak sunabilirsiniz. Bundan sonra Gezgin’den bir
   tur dosyası açmak Studio’yu o tur seçili olarak başlatır; çalışma alanı
   yalnızca dosya kullanılanın dışındaysa değişir.
4. *LFS Race Engineer* uygulamasını Başlat menüsünden veya masaüstü
   kısayolundan açın. Mevcut turlara bakmak için doğrudan
   [Tur seçme](#4-tur-seçme-ve-referans-belirleme) bölümüne gidin. Kayıt
   yapmak veya canlı verileri kullanmak için
   [LFS’ye bağlanma](#2-lfsye-bağlanma) bölümündeki adımları izleyin.

Güncellemeden önce kaydı durdurun ve Studio’yu kapatın. Yeni kurulum
programını çalıştırıp aynı konuma kurun. Panellerin üst üste dizildiği eski
düzenden yükseltme yapıyorsanız harita ve yükselti sağda açılır. Ana pencere
boyutunu ve konumunu, kayıt günlüğü de görünürlük durumunu korur. Kurulum
programının tur klasörü sayfası, halihazırda kullandığınız klasörü önerir.

Kurulum programı klasörde başka dosyalar bulunduğunu bildirirse boş bir klasör
veya önceki LFS Race Engineer kurulumunu seçin. Uygulamayı kaldırdığınızda
kayıtlarınız, profiliniz, kayıtlı görünümleriniz ve araç kalibrasyonlarınız
korunur. [Dosyalar ve yedekler](#16-dosyalar-ve-yedekler) bölümüne bakın.

[Bölümlere dön](#bölümler)

## 2. LFS’ye bağlanma

Araç sürmek veya yarış mühendisliği yapmak için OutSim ve OutGauge ayarlarını
bir kez yapın. LFS’yi her başlattığınızda InSim’in de etkin olması gerekir.
Yalnızca seyirci olarak zamanlamayı izlemek için doğrudan
[InSim](#22-lfs-içinde-insim) bölümüne gidin. Windows’ta ayrıca
[LFS’yi seyirci olarak başlatabilirsiniz](#windowsta-seyirci-olarak-başlatma).

### 2.1. OutSim ve OutGauge

Kaydı durdurun ve LFS’yi kapatın. Gerekirse `cfg.txt` dosyasının oluşması için
LFS’yi bir kez çalıştırıp kapatın. Studio’nun menü çubuğunda
**LFS’yi yapılandır… → Pilot / Mühendis** bölümünü açın. **Kayıt ayarları…**
penceresinde OutSim ve OutGauge için farklı UDP portları kullanın.

Windows’ta LFS bu bilgisayardaysa varsayılan olarak **Otomatik** seçilidir.

1. **LFS klasörünü seç…** düğmesine tıklayın ve `LFS.exe` ile `cfg.txt`
   dosyalarını içeren klasörü seçin. Studio dosyayı siz istediğinizde kontrol
   eder. Açılışta kurulum aramaz.
2. Vurgulanan farkları inceleyin. **Değişiklikleri uygula** düğmesine tıklayın
   ve onaylayın. Yalnızca OutSim ve OutGauge ayarları değişir. Studio geçerli
   portları kullanır ve bir çakışma algılarsa yazma işlemini engeller.
3. Ayarlar eşleştiğinde **LFS’yi InSim ile başlat** düğmesine tıklayın. Bu
   yöntem, seyirci görüntüleme seçeneklerini ve sohbet komutunu atlar.

Başlatmadan önce **Ekran modu** seçeneğinde **LFS varsayılanı** ayarını koruyun
veya **Pencereli** ya da **Tam ekran** seçeneğini belirleyin. Oyunu başlatmak
ne kaydı ne de paylaşımı başlatır.

Studio, kontrol edilen klasörü yerel profilinizde hatırlar. Portlar aynıysa
`cfg.txt` dosyası yeniden okunmadan başlatma düğmesini tekrar
kullanabilirsiniz. Yeniden kontrol etmek için veya bir değişikliği geri almadan
önce, LFS kapalıyken **Yenile** düğmesini kullanın.

Değişiklikler kalıcıdır. Studio, kurulum başına bir geri alma için yalnızca
etkilenen ayarları yerel profilinizde saklar. Eski duruma dönmek için LFS’yi
kapatın, aynı klasörü seçin, **Geri al** düğmesine tıklayın ve onaylayın.

Dosyayı kendiniz düzenlemek için **Manuel** seçeneğini belirleyin. InSim ana
bilgisayarı uzaktaysa veya Windows dışında bir sistem kullanıyorsanız manuel
adımlar doğrudan görünür. `cfg.txt` dosyasını yedekleyin, ardından
**cfg.txt satırlarını kopyala** düğmesine tıklayın. Bir metin düzenleyicide
yalnızca OutSim ve OutGauge girdilerini değiştirin, her ayar için tek bir satır
bırakın ve kaydedin. İki bilgisayar kullanıyorsanız her iki IP adresini de
bölüm 2.3’te açıklandığı gibi ayarlayın. `OutSim Opts 1ff` ayarı tekerlek
kanallarını, pilot girdilerini ve tur mesafesini etkinleştirir.

Bu bilgisayarda isteğe bağlı kontrol. Kaydettiğiniz `cfg.txt` dosyasından
yalnızca OutSim ve OutGauge satırlarını kopyalayın ve
**Kopyalanan satırları kontrol et** öğesini seçin. Studio bunları `127.0.0.1`
için geçerli ayarlarla karşılaştırır; eksik veya yinelenen girdileri ve farklı
değerleri bildirir. Metni saklamaz.

### 2.2. LFS içinde InSim

**LFS’yi InSim ile başlat** düğmesini veya
[seyirci olarak başlatmayı](#windowsta-seyirci-olarak-başlatma) kullandıysanız InSim
zaten etkindir. LFS’yi elle başlattığınız her seferde **LFS’yi yapılandır…**
penceresini açın ve **InSim komutunu kopyala** öğesini seçin. LFS’de
<kbd>T</kbd> tuşuna basın, komutu yapıştırın (varsayılan olarak
`/insim 29999`) ve Enter tuşuna basın. Studio bağlandığında kayıt çubuğundaki
ışık yeşile döner. Komutu `cfg.txt` dosyasına eklemeyin.

Overlay’i kontrol etmek için **Kayıt ayarları…** penceresinde
**Yalnızca overlay (CSV kaydı yok)** seçeneğini işaretleyin, **● KAYIT**
düğmesine basın ve kokpit görünümünde sürün. **Overlay** sekmesinde vites ve hız
göstergelerini açın.

### 2.3. Portlar

| Hizmet | Port | Taşıdığı veriler |
| --- | --- | --- |
| OutSim | 30000 (UDP) | Konum, hız, ivme ve her tekerlek için ayrı ayrı yük, kayma, süspansiyon ve lastik hava sıcaklığı |
| OutGauge | 30001 (UDP) | Devir, vites, yakıt, ışıklar ve pedal konumları |
| InSim | 29999 (TCP) | Turlar, ara zamanlar, sıralama, bayraklar, pit stoplar, diğer araçlar |

LFS varsayılan olarak bu bilgisayardaki `127.0.0.1` adresine gönderir.
**Kayıt ayarları…** penceresinde değişiklikleri kaydettiğinizde
**LFS’yi yapılandır…** penceresinde gösterilen portlar güncellenir. OutSim veya
OutGauge ayarlarını değiştirdiyseniz bölüm 2.1’i yeni satırlarla tekrarlayın.
InSim için bölüm 2.2’deki yeni komutu kullanın.

LFS başka bir bilgisayarda çalışıyorsa **Kayıt ayarları…** penceresindeki
**InSim ana bilgisayarı** alanına LFS’nin çalıştığı bilgisayarın adresini yazın.
O bilgisayarın `cfg.txt` dosyasında `OutSim IP` ve `OutGauge IP` değerlerini
Studio’nun çalıştığı bilgisayarın adresi olarak ayarlayın.

### 2.4. Bağlantıyı doğrulama

Önce InSim’i kontrol edin, ardından kayıt sürerken birkaç metre sürün. Vites
değişiyor ama tekerlek grafikleri boş kalıyorsa OutSim ayarlarını kontrol edin.
Hareket verisi var ama yakıt ve vites eksikse OutGauge ayarlarını kontrol edin.
Tur kaydetmeden önce testi durdurun ve **Yalnızca overlay (CSV kaydı yok)**
seçeneğinin işaretini kaldırın.
[Kayıt ışığı ve sayaçları](#9-seans-kaydetme), bağlantı ile kaydı
birbirinden ayırt etmenizi sağlar.

[Bölümlere dön](#bölümler)

## 3. Studio’da gezinme

Üst çubuk uygulamanın her yerinde görünür kalır. Tur listesini açmak için
soldaki **Tur seç** düğmesine tıklayın. Pencerenin ortası, çubukta seçtiğiniz
alana göre değişir.

| Alan | Ne için kullanılır |
| --- | --- |
| **Analiz** | Tur zamanlarını **Özet**, **Sektörler** ve **Stint** sekmelerinde gözden geçirin. Tutuşu **Lastikler** sekmesinde, pilot girdilerini **Frenler** ve **Motor** sekmelerinde kontrol edin. Aracın tepkisini **Süspansiyon**, **Amortisörler** ve **Yol tutuş dengesi** sekmelerinde inceleyin. Buraya döndüğünüzde son baktığınız konu yeniden açılır. |
| **Overlay** | Oyunun üzerinde görmek istediğiniz göstergeleri seçin ve her katmanı ayarlayın. |
| **Gözlemci** | Bir pilotu takip edin ve canlı seansı bir tarayıcıda paylaşın. |
| **Crew Chief** | Crew Chief’in neleri ne sıklıkta söyleyeceğini seçin. [Kayıtları onunla paylaştığınızda](#93-kayıt-ayarları) görünür. |
| **Telemetri kanalları** | Sinyalleri tek tek seçin ve özel grafikler düzenleyin. Soldaki **Kanallar** paneli etkin grafik için geçerlidir. |

**Pist haritası** ve **Yükselti** sağdaki paneli paylaşır. Panelin alt
kenarından ikisi arasında geçiş yapın. Bir paneli başka bir yere yerleştirmek
veya yüzen pencereye dönüştürmek için başlığından sürükleyin. **Kayıt günlüğü**
dahil kapalı panelleri göstermek için **Görünüm** menüsünü kullanın.
**Görünüm → Düzeni sıfırla** komutu panelleri varsayılan konumlarına döndürür.

Sağ alttaki yuvarlak mühendis düğmesi, turlarınızı sizinle birlikte
inceleyebilen [kendi asistanınıza](#20-kendi-asistanınız) ulaşmanızı sağlar.

Durum çubuğunda yükleme ilerlemesi, imlecin metre veya saniye cinsinden
konumu ve sağda çalışma alanınız görünür.
[Klasörlerini](#44-turları-klasörlere-ayırma) görmek için çalışma alanına
tıklayın. Bir ölçümün nasıl okunacağını görmek için yanındaki bilgi simgesine
tıklayın. Kanal tanımları için **Yardım → Kanal rehberi…** komutunu kullanın.

### Uygulamanın hatırladıkları

Studio; çalışma alanını, o klasörde hâlâ bulunan seçili dosyaları, araca ve
piste göre sabit referansları, özel görünümleri, kayıt ayarlarını ve overlay
konumlarını hatırlar. Pencere düzeni, Studio’yu normal şekilde kapattığınızda
kaydedilir. Bir düzen güncellemesi, panelleri varsayılan taraflarına geri
taşıyabilir.

### Dil

**Görünüm → Dil** menüsünü açın ve **English**, **Español**, **Français**,
**Deutsch**, **Italiano**, **Português**, **Русский**, **简体中文** veya **Türkçe**
seçeneğini belirleyin. Studio ilk açılışta, destekleniyorsa sistem dilini, aksi
halde İngilizceyi kullanır. Seçiminiz Studio bir sonraki kez başlatıldığında
geçerli olur. Hemen veya daha sonra yeniden başlatabilirsiniz.

Studio, overlay, Gözlemci sayfası ve her iki yardım penceresi bu dili kullanır.
Konuklar internet erişim sayfasında bir dil seçebilir. Bağlandıktan sonra
sayfayı ev sahibinin dilinde görürler.

### Klavye kısayolları

| Tuş | İşlem |
| --- | --- |
| <kbd>Ctrl</kbd>+<kbd>O</kbd> | **Dosya → Çalışma alanı aç…** |
| <kbd>Ctrl</kbd>+<kbd>L</kbd> | Tur listesini açar ve arama alanına odaklanır |
| <kbd>Boşluk</kbd> | Liste odaktayken geçerli turu işaretler veya işaretini kaldırır |
| <kbd>Esc</kbd> | Yüzen listeyi kapatır |
| <kbd>F11</kbd> | **Görünüm → Tam ekran** · Tam ekran ile önceki pencere durumu arasında geçiş yapar. Bir menü, panel veya iletişim kutusu kullanmıyorsa <kbd>Esc</kbd> tuşu da tam ekrandan çıkar. |
| <kbd>F5</kbd> | **Dosya → Kayıtları yenile** |
| <kbd>Ctrl</kbd>+<kbd>Q</kbd> | **Dosya → Çıkış** |
| <kbd>F1</kbd> | **Yardım → Kanal rehberi…** |
| <kbd>Shift</kbd>+<kbd>F1</kbd> | **Yardım → Kullanım kılavuzu…** |

[Bölümlere dön](#bölümler)

## 4. Tur seçme ve referans belirleme

### 4.1. Klasör açma

Sol üstteki **Tur seç** düğmesine tıklayın. Dosya seçtiğinizde düğmenin
üzerinde **Turlar** yazar ve seçili dosya sayısı görünür. İşaretçiyi düğmenin
üzerine getirdiğinizde liste kapalı kalır. Filtre yazmaya başlamak için
<kbd>Ctrl</kbd>+<kbd>L</kbd> tuşlarına basın. Harita sağda görünür kalır.

**Kayıtlar** panelinde **Klasör aç…** öğesini seçin veya
<kbd>Ctrl</kbd>+<kbd>O</kbd> tuşlarına basın. Kayıt CSV dosyalarını içeren
klasörü seçin. Studio alt klasörlerini de tarar. Düğmenin yanındaki yolu
kontrol edin. Klasör değiştirmek filtreyi ve önceki seçimi temizler.

Yeni kayıtlar, çalışma alanı adı verilen bu klasöre yazılır. Studio burada
[turları klasörlere ayırır](#44-turları-klasörlere-ayırma). Varsayılan konum
`Documents\LFS Race Engineer` klasörüdür. Oyun klasörünün dışında,
yazılabilir bir konum seçin. **Sabitle** düğmesiyle listeyi açık
bırakabilirsiniz. Yüzen listeye geri dönmek için sabitlenmiş paneli × ile
kapatın. Yüzen liste; ikinci bir tıklamayla, dışına tıklandığında veya
<kbd>Esc</kbd> tuşuyla kapanır. Arama yapmaya devam etmiyorsanız işaretçiyi
uzaklaştırdığınızda da kapanır.

### 4.2. Tek bir tur veya bir stint seçme

| Sütun | Ne gösterir |
| --- | --- |
| **Dosya** | Dosya adı |
| **Tur (s)** | LFS’nin bildirdiği tur zamanı veya bu yoksa dosyada ölçülen zaman. Seans için boştur |
| **Tip** | Bir sürüşün tamamını içeren dosya için **Seans**. Tek bir tur için **Tur** ve numarası. LFS’den içe aktarılan bir tur için **İçe aktarılan**. **(kısmi)** tamamlanmamış bir turu, **(kalkış)** ise gridden başlayan bir turu belirtir |
| **Araç**, **Pist** | LFS’nin kullandığı kodlar; örneğin `XFG` ve `BL1` |
| **Örnek sayısı** | Dosyadaki örnek sayısı |
| **Mesafe (m)** | Katedilen mesafe |
| **Boyut (KB)** | Dosyanın boyutu |
| **Klasör** | Çalışma alanı içindeki klasör. Dosya doğrudan çalışma alanındaysa boştur |

1. Dosya adına, araca, piste veya klasöre göre filtreleyin. Sıralamak için
   sütun başlıklarını kullanın. Listeyi sıraladığınızda da ilk seçtiğiniz tur
   ilk tur olarak kalır.
2. Yalnızca o dosyayı analiz etmek için bir satıra tıklayın. Başka turları
   birer birer eklemek için yanlarındaki kutuları işaretleyin. Bir turu
   çıkarmak için işaretini kaldırın. Ctrl ve Shift tuşları isteğe bağlıdır.
3. Bir sürüşün tamamı için listeyi filtreleyin ve görünen kaç kaydı seçeceğini
   gösteren düğmeyi kullanın. Aralarında seans dosyası, kısmi tur ve duran
   start olup olmadığına bakın. **Seçimi temizle** düğmesi işaretleri kaldırır.
4. **Yenile** (<kbd>F5</kbd>) klasörü yeniden tarar. Studio, boyutu veya
   değiştirilme zamanı değişen seçili dosyaları yeniden yükler. Kayıt sırasında
   yeni yazılan turlar otomatik olarak görünür. Daha eski CSV dosyalarının
   görünmesi, Studio bunları tanımlarken biraz zaman alabilir.

Karşılaştırma, ayrı bir sabit referansı da dosya toplamına dahil eder. En fazla
üç dosyada sonuçlar dosyalar yüklendikçe görünür. Dört veya daha fazla dosyada
durum çubuğunu izleyin. Karşılaştırma grafikleri, tüm dosyalar yüklendikten
veya hata bildirdikten sonra birlikte güncellenir. Harita, çizgileri daha erken
gösterebilir. Yükleme sırasında seçimi değiştirirseniz yeni istek öncekinin
yerini alır. Dışa aktarmadan önce hangi turların gösterildiğini kontrol edin.

### 4.3. Hep aynı turla karşılaştırma

Seçtiğiniz ilk tur varsayılan referanstır **(ref.)**. Örneğin önce 3. tura
tıklayın, ardından 5. turu işaretleyin. Karşılaştırma, 5. turun 3. tura göre
farklarını gösterir. Zamana göre sıralasanız da 3. tur referans olarak kalır.

- Karşılaştırmayı hep 3. turla yapmak için tura sağ tıklayın ve
  **Referans tur olarak kullan** komutunu seçin. Aracı ve pisti bilinen, tam
  bir tur seçin. Sabit referans bir yıldızla (★) işaretlenir.
- Studio, her araç ve pist için bir sabit referans hatırlar. Hangisinin
  geçerli olacağını ilk seçilen dosya belirler. Dosya hâlâ duruyorsa Studio,
  kutusu işaretli olmasa bile onu karşılaştırmalara dahil eder.
- İlk seçilen tura geri dönmek için aynı menüden
  **Referans tur olarak kullanmayı bırak** komutunu seçin.

**Sektörler** ve **Stint** sekmeleri, açıkça seçtiğiniz dosyaları kullanır.
**Amortisörler** sekmesi, seçtiğiniz ilk iki dosyayı karşılaştırır. Referansın
da bu sekmelerde yer almasını istiyorsanız onu da işaretleyin. Seans dosyası,
sürüşün tamamını incelemenizi sağlar. Ortalamalar, eğilimler ve teorik en iyi
için tek tek, tamamlanmış uçan turları kullanın. Seans dosyaları, kısmi turlar
ve duran startlar bu değerlere dahil edilmez.

### 4.4. Turları klasörlere ayırma

Studio her turu biter bitmez pistinin, aracının ve stint başlangıcının
klasörüne kaydeder. Örneğin XFG ile Blackwood GP pistinde yapılan bir stintin
turları `BL1\XFG\2026-12-26 10-15-30` klasörüne gider. Stint kayıtla birlikte
başlar. Seans yeniden başlarsa ya da araç veya pist değişirse yeni bir stint
başlar.

Klasörleri ve her birinde kaç kayıt olduğunu görmek için durum çubuğundaki
çalışma alanına, **Kayıtlar** panelinde yolun yanındaki klasör simgesine veya
**Dosya → Tur klasörleri…** komutuna tıklayın. Birini seçin ve sağdaki
düğmeleri kullanın.

- **Yeni klasör…** ve **Yeniden adlandır…** ile kendi klasörlerinizi
  ekleyebilirsiniz; örneğin bir lig için.
- **Seçili turları buraya taşı**, listede işaretlediğiniz turları o klasöre
  taşır. **Geri al** onları yerlerine döndürür. Bir tura sağ tıklayıp
  **Klasöre taşı…** seçeneğini de kullanabilirsiniz. Aynı menüde
  **Yalnızca klasörünü göster** ve **Klasörünü aç** da vardır.
- **Turlarını göster**, listede yalnızca o klasörün turlarını bırakır. Tümünü
  yeniden görmek için filtreyi temizleyin.
- **Dosya Gezgini’nde aç**, dosya kopyalamak veya silmek için klasörü
  Windows’ta açar.
- **Değiştir…** başka bir çalışma alanı seçer. Mevcut turlarınız yerinde
  kalır.
- **Kayıtları düzenle…**, önceki sürümlerin kayıtlarını pistlerinin ve
  araçlarının klasörüne taşır. Önce neyin nereye gideceğini gösterir ve siz
  onaylamadan hiçbir şeyi taşımaz. Sizin ad verdiğiniz klasörler başlangıçta
  işaretsizdir. Ayrıca önceki sürümlerden kalan tursuz klasörleri kaldırır;
  aracını veya pistini belirtmeyen kayıtları ise yerinde bırakır.

Studio turları taşırken hiçbir dosyanın üzerine yazmaz. Seçim ve sabitlenen
referans, burada taşıdığınız turları izler. Turları Dosya Gezgini’nde
taşırsanız yeniden seçin.

[Bölümlere dön](#bölümler)

## 5. Analiz ve Telemetri kanalları

**Kayıtlar** panelinde aynı araca ve piste ait turları işaretleyin. Yapacağınız
karşılaştırmaya uygun olanı dokuz **Analiz** sekmesi arasından seçin.

| Sekme | Neleri karşılaştırabilirsiniz |
| --- | --- |
| **Özet** | Viraj başına kazanılan veya kaybedilen süre, hız, pedallar ve direksiyon. |
| **Sektörler** | İşaretli turların ara zamanları ve bunların mümkün olan en iyi birleşimi. |
| **Stint** | Bir stint boyunca tempo, istikrar, yakıt ve her tekerlekteki değişimler. |
| **Lastikler** | Her tekerlekteki kayma, sıcaklık ve yük. |
| **Frenler** | Frenleme noktası, pedal, yavaşlama, kilitlenmeler ve aksa göre frenleme kuvveti. |
| **Motor** | Vitesler, devir, gaz, patinaj ve çıkış hızı. |
| **Süspansiyon** | Süspansiyon hareketi, amortisör hızı, yalpa, yunuslama ve kamber. |
| **Amortisörler** | İşaretlenen ilk iki turda mil hızlarının dağılımı. |
| **Yol tutuş dengesi** | Her akstaki kayma, direksiyon tepkisi ve bileşik ivme. |

**Özet**, **Lastikler**, **Frenler**, **Motor**, **Süspansiyon** ve
**Yol tutuş dengesi** sekmelerinde karşılaştırmadaki ilk tur (L1) referanstır.
Bu, yıldızla sabitlediğiniz tur olabilir. İki veya daha fazla tur varsa başlık
bölümü başlangıçta L2’nin değerlerini gösterir. Başka bir tur seçmek için
**Tur** seçicisini kullanın. Altı sekmenin tümü bu seçimi paylaşır ve bütün
turların eğrilerini korur. L1’i seçerseniz onun değerlerini farklar olmadan
görürsünüz.

**Sektörler**, **Stint** ve **Amortisörler** yalnızca işaretli turları kullanır.
Sabitlenmiş bir referansı bu üç sekmeye dahil etmek için onun kutusunu da
işaretleyin. Bu sekmelerin nasıl çalıştığı 6 ile 8 arasındaki bölümlerde
açıklanır.

**Grafiğe git** sizi doğrudan sayfanın bir kısmına götürür. Beş teknik
sekmede, ilgili grafikleri bir araya getirmek için bir grup seçin.
**Tüm grafikler** tam listeyi geri getirir. Açıklamasını görmek için bir
değerin veya grafiğin yanındaki ⓘ simgesine tıklayın. Kutuyu kapatmak için
<kbd>Esc</kbd> tuşuna basın veya kutunun dışına tıklayın.

### 5.1. Bir virajı referansla karşılaştırma

**Özet** sekmesinde **Tur zamanı**, geçerli LFS zamanını, resmi zaman mevcut
değilse kayıttan ölçülen zamanı kullanır. **En yüksek hız**, mevcutsa yer
hızını, değilse hız göstergesini kullanır. **Tam gazda** ve **Frende**
değerleri sürenin yüzdesi olarak verilir.

**Mesafe** eksenini seçin ve **Viraj viraj** tablosunda bir satıra tıklayın.
Numaralı bantlar haritadaki virajları işaretler. İmleç apekse, yani virajın en
keskin noktasına gider. Pilotlar en düşük hıza farklı noktalarda ulaşsa bile
her iki tur aynı apeksi kullanır. Pist geometrisi mevcut değilse uygulama
virajları aracın kaydedilen güzergâhından algılamaya çalışır. Bu durumda
numaralandırma turdan tura değişebilir.

| Sütun | Nasıl okunur |
| --- | --- |
| **Giriş [km/h]**, **En düşük [km/h]**, **Çıkış [km/h]** | Bandın her iki kenarındaki hız ve bant içindeki en düşük hız. Parantez içindeki değerler referansla farkı km/h olarak verir. |
| **Frenleme [m önce]** | En düşük hız noktasına kadar olan bölümde %2’nin üzerindeki ilk fren girdisi. `146 (16 m daha erken)`, apeksten 146 m önce frenlediğiniz, referansın ise 130 m önce frenlediği anlamına gelir. |
| **Tam gaz [m sonra]** | En düşük hız noktasından itibaren gazın %98 veya üzerinde olduğu ilk nokta. `89 (19 m daha geç)` değerinde referans, apeksten 70 m sonra tam gazdaydı. Negatif değer, apeksten önce demektir. |
| **Limit aşımı [s]** | Bant içindeki kilitlenme, patinaj ve ön veya arka kayma süreleri, saniye cinsinden. Burada 0,05 s ve üzerindeki süreler görünür. Bu süreler çakışabilir. |
| **Zaman [s]** ve **Δ ref. [s]** | Bu bölümü geçme süresi ve referansa göre kazanılan (−) veya kaybedilen (+) saniyeler. Sola uzanan çubuklar kazancı, sağa uzanan çubuklar kaybı gösterir. |

Frenleme araması bandın en fazla 250 m öncesinden başlar ve önceki virajın
sonuyla sınırlıdır. Tam gaz araması bandın en fazla 250 m ötesine kadar uzanır.
Pedal sütunlarındaki bir tire, nokta algılanmadığını gösterir. Karşılaştırma
için her iki turda da bir nokta gerekir. **Düzlükler**, virajlar arasındaki
bölümleri bir araya getirir; **Tur** ise toplamı verir.

Aynı virajı incelemek için **Frenler** veya **Motor** sekmesine geçin.
Virajlar arasında tek tek ilerlemek için seçicinin yanındaki okları kullanın.
Grafikler, yaklaşmayı ve çıkışı göstermek için her iki yanda en fazla 100 m
daha içerir. **Viraj süresi** yalnızca bandın kendisini kapsar. **Δ zaman**
seçeneği, başlangıç çizgisinden itibaren biriken farkı gösterir veya gizler.
Viraja +0,30 s ile girip +0,10 s ile çıkarsanız virajda 0,20 s kazanmış
olursunuz ve hâlâ 0,10 s geridesinizdir.

**Tüm tur** seçeneği genel değerleri ve haritanın tamamını geri getirir.
Manuel bir yakınlaştırmadan sonra değerler yeniden turun tamamını yansıtır.
Sayısal farklar, seçili değer eksi referans olarak hesaplanır. %64’ten %62’ye
bir değişim −2 yüzde puandır (arayüzde “puan”).

### 5.2. Frenleme ve viraj çıkışı

**Frenler** sekmesinde **Pedal tepkisi** ile başlayın. Hızı, fren girdisini ve
boyuna ivmeyi karşılaştırın. Negatif ivme yavaşlama anlamına gelir.
**En yüksek frenleme**, yavaşlamanın büyüklüğünü g cinsinden verir ve
sıçramaların etkisini azaltmak için 99. yüzdelik dilimi kullanır.
**Frenleme sayısı**, pedal girdisinin %2’nin üzerine her çıkışını sayar;
başlangıç çizgisinde zaten sürmekte olan frenleme de buna dahildir.

**Fren dengesi ve kilitlenme** grubunda ilk kilitlenen tekerleği bulun ve o
noktadaki pedal girdisini kontrol edin. **Ön frenleme payı**, frenleme
kuvvetinin ön lastiklerce sağlanan oranını verir. Fren girdisinin %30’un
üzerinde olduğu örneklerin medyanını kullanır.

**Frenleme gücü**, lastiklerdeki enerji kaybı hızını kW cinsinden tahmin eder.
Fren girdisi %5’in üzerindeyken Studio, harekete karşı koyan net boyuna lastik
kuvvetini aracın hızıyla çarpar. Aksi takdirde grafik sıfır gösterir. Frenleme
bölgelerini benzer giriş hızlarında karşılaştırın. Bu tahmin size frenlerin
sıcaklığını söyleyemez.

**Motor** sekmesinde hızı, devri ve vitesi izlemek için **Vites değişimleri**
grubunu açın. İmleç boş vites (0) için N, geri vites (−1) için R gösterir. İki
vites arasında boş vitesten geçmek tek bir değişim sayılır. **Harcanan yakıt**,
tur boyunca yakıt seviyesindeki düşüşü deponun yüzdesi olarak ölçer. Yakıt
alınan bir turda tire görünür.

**Pedallara basılmadan**, hız ne olursa olsun gazın ve frenin her ikisinin de
%2 veya altında olduğu sürenin payını ölçer. `coasting` kanalı farklı bir kural
kullanır: her iki pedal da %5’in altında olmalı ve hız 3 m/s’nin (10,8 km/h)
üzerinde olmalıdır. Örneğin araç dururken ve iki pedal da bırakılmışken bu
süreyi yalnızca Motor sekmesindeki gösterge sayar.

**Viraj çıkışı** grubunda gaza ilk bastığınız anı, tam gaza ulaştığınız anı ve
bir tekerleğin patinaj yapıp yapmadığını karşılaştırın. Gaza daha erken
bastığınız halde virajdan daha yavaş çıkıyorsanız, farkı vites seçimine
bağlamadan önce patinajı ve en düşük hızı kontrol edin.

### 5.3. Denge ve her tekerlekteki tutuş

**Yol tutuş dengesi** sekmesinde **Viraja giriş** grubu direksiyonu, dönüşü ve
kaymayı bir araya getirir. Ölçülen dönüş hızını, hız ve direksiyondan
hesaplanan tahminle karşılaştırın. İkisinin işareti aynıysa sıfırdan daha uzak
olan çizgi daha hızlı dönüşü gösterir. Benzer bir hızda direksiyonu daha fazla
çevirmenin daha fazla dönüş sağlayıp sağlamadığını kontrol edin.

**Virajlarda denge**, hangi aksın daha fazla kaydığını tahmin eder. Studio
her örnekte, her aksın iki tekerleğindeki kayma açısı tanjantının mutlak
değerinin ortalamasını alır, ardından ön ortalamadan arka ortalamayı
çıkarır. Bu, küçük kayma açılarında açı farkına yaklaşık olarak eşittir. Tur
değeri, yanal ivmenin herhangi bir yönde en az 0,5 g olduğu örneklerin
medyanıdır. Studio +0,5° ve üzerini önden kayma, −0,5° ve altını arkadan
kayma, ikisinin arasını ise nötr olarak etiketler. Bir viraj seçtiğinizde
**Kayma dengesi**, bant içindeki örnekleri kullanır. Bu değeri her aksın
kayarak geçirdiği süreyle karşılaştırın. Sıfıra yakın bir medyan, giriş ile
çıkış arasındaki denge değişimini gizleyebilir. **Kayma açıları**,
**Kayma açısı dengesi** ile **Aracın yan kayması** grafiklerini yan yana
gösterir.

**G-G · tüm tur** grafiğinde her nokta, yatay eksendeki yanal ivme ile dikey
eksendeki boyuna ivmeyi birleştirir. Çizilen en büyük değere kadar her 0,5 g
için bir çember vardır. Diyagram, bir viraj seçili olsa bile tüm tur boyunca
ulaşılan kombinasyonları gösterir.

**Lastikler** sekmesinde iki değer, tutuşun farklı yönlerini açıklar.

- **Limitte**, herhangi bir lastiğin temas yüzeyinin en az %95’inin kaydığı
  sürenin yüzdesini verir (`SlipFraction` ≥ 0,95). Bu durum; kilitlenme,
  patinaj veya kayma olayı tetiklenmeden de gerçekleşebilir.
- **Kayma olayları**, bu üç olayın her tekerlekte nerede gerçekleştiğini
  gösterir. Kilitlenme, 25 km/h ve üzerindeki hızlarda fazla yavaş dönen
  tekerlekleri de kapsar. Patinaj, aşırı dönüşü işaretler. Yanal kayma,
  hız 10,8 km/h ve üzerindeyken sayılır. Aynı olayı aynı anda yaşayan birden
  fazla tekerlek o toplamda bir kez sayılır. Bir tekerlek aynı anda hem
  patinaj yapabilir hem de kayabilir.

**Tutuş ve yük** ile **Sıcaklık ve yük** gruplarını aynı noktada karşılaştırın.
Sıcaklık, lastiğin içindeki havanın sıcaklığıdır. **En sıcak lastik**, her
tekerlek için son iki saniyenin ortalamalarını karşılaştırır. **Stint** sekmesi
ise her tekerlek için son değeri kullanır.

### 5.4. Süspansiyon hareketi

**Süspansiyon** sekmesinde, amortisör mil hızındaki ani değişimleri bulmak için
**Süspansiyon hareketi ve sönümleme** grubunu kullanın. Pozitif değerler
sıkışma, negatif değerler geri dönüş anlamına gelir. Tekil bir sıçrama
gördüğünüzde haritadaki aynı yerde o tekerleğin süspansiyon hareketini ve
yükünü kontrol edin.

Her aksın süspansiyon hareketi değeri, en çok hareket eden tekerlekten alınır.
Hesaplama, tekil değerlerin etkisini azaltmak için aralığın her iki ucunda en
dıştaki %0,5’lik kısmı atar. Bu değer süspansiyon hareketini ölçer. Tek başına
size yerden yüksekliği söyleyemez ve aracın dibe vurduğunu doğrulayamaz.

**Gövde açıları ve kamber** grubunda yön değişimlerindeki gövde yalpasını,
frenleme veya hızlanma sırasındaki yunuslamayı ve her tekerleğin yola göre
kamberini izleyin. **g başına yalpa**, 0,5 g ve üzerindeki yanal ivmede g
başına gövde yalpasını özetler. Bir viraj seçtiğinizde o virajdaki en büyük
mutlak yalpa ve yunuslama açıları verilir.

### 5.5. Telemetri kanalları ve kayıtlı görünümler

Belirli bir sinyali incelemek için üst çubukta **Telemetri kanalları**
sekmesini seçin. Örneğin bir viraj çıkışını analiz etmek için Aktarma organları
sekmesinde tekerlek dönüşünü gösterge hızı ve yer hızıyla karşılaştırın.

Bir görünüm; sekmeleri, grafikleri ve sinyalleri bir arada tutar. Onu başka
turlarla yeniden kullanabilirsiniz. **Kayıtlar** panelinde seçtiğiniz dosyalar
ayrı olarak saklanır.

Üstteki seçici önce iki yerleşik görünümü, ardından sizin görünümlerinizi
listeler. Tek bir boş grafikle başlamak için **Boş görünüm** öğesini seçin,
ardından karşılaştırmak istediğiniz sinyalleri **Kanallar** panelinde
işaretleyin.

**Standart görünüm**, grafikleri altı sekmede düzenler.

| Sekme | Neleri karşılaştırabilirsiniz |
| --- | --- |
| Pedallar | Gaz ve fren konumu, her pedalı ne kadar hızlı hareket ettirdiğiniz, pedal çakışması (ikisi de %5’in üzerinde), süzülme (3 m/s’nin üzerindeki hızlarda ikisi de %5’in altında) ve direksiyon girdisiyle frenleme. **Motor** sekmesindeki **Pedallara basılmadan** değeri farklı bir eşik kullanır (bölüm 5.2). |
| Temas | Her lastikte boyuna kayma, kayma açısı ve güç kaybı; lastik hava sıcaklıkları çubuklarla gösterilir. |
| Yükler | Boyuna ve yanal yük transferi, yük dağılımı ve ön ve arka süspansiyon sıkışması. |
| Direksiyon | Her iki ön tekerleğin direksiyon açıları, direksiyon torku, direksiyon hareketi ve düzeltmeler. |
| Kuvvetler | Boyuna ve yanal lastik kuvvetleri ile G-G diyagramında aracın ivmeleri. |
| Aktarma organları | Motor devri, tekerlek dönüşü, gösterge hızı, yer hızı ve debriyaj kullanımı. |

**Kaydet** düğmesi görünümdeki tüm sekmeleri, bunların grafiklerini ve her
grafikteki kanalları saklar. Yerleşik bir görünümden başladıysanız kopyanız
için bir ad seçin. Kopya aynı seçicide görünür. Düğmedeki nokta, kaydedilmemiş
değişiklikler olduğunu gösterir.

**Kaydet** düğmesinin yanındaki ok, yeni bir adla kopya oluşturmak için
**Farklı kaydet…** ve kaydettiğiniz açık görünümü kaldırmak için **Sil**
komutlarını sunar. Her iki yerleşik görünüm de kullanılabilir kalır.
Kaydedilmemiş değişiklikler varken görünüm değiştirir veya uygulamayı
kapatırsanız çıkmadan önce bunları kaydedebilirsiniz.

### 5.6. Sekmeleri ve grafikleri düzenleme

- Sekme oluşturmak için **+ Ekle** menüsünden **Sekme** öğesini seçin. Yeniden
  adlandırmak için adına çift tıklayın, taşımak için sekmeyi sürükleyin.
  **Sekmeyi yeniden adlandır…** ve **Sekmeyi kapat** komutları için sağ
  tıklayın. Her görünümde en az bir sekme kalır.
- Geçerli sekmeye grafik eklemek için **+ Ekle** menüsünü açın ve
  **Çizgi grafik**, **Çubuk** veya **XY dağılım** öğesini seçin.
- Bir grafiğe veya başlığına tıklayın. Mavi çerçeve, düzenleyeceğiniz veya dışa
  aktaracağınız grafiği gösterir. Grafiğin sinyalleri **Kanallar** yan
  panelinde görünür. **Tek grafik** düğmesi etkin grafiği büyütür.
  Yakınlaştırmayı kaybetmeden diğer grafikleri geri getirmek için düğmeye
  tekrar basın.
- Başlık çubuğundaki oklar grafiği yukarı veya aşağı taşır, çarpı işareti ise
  grafiği kaldırır. Yüksekliklerini ayarlamak için iki grafik arasındaki
  çizgiyi sürükleyin. Kalem simgesi, başlığı, tipi ve kanalları değiştirmek
  için **Grafiği düzenle** penceresini açar.

Her grafik tipi, sinyalleri karşılaştırmak için farklı bir yol sunar.

- Bir **Çizgi grafik** en fazla sekiz kanal içerir. **Üst üste** seçeneği
  uyumlu kanalları ölçeğe ve birime göre gruplar. Her birini kendi satırında
  görmek için işaretini kaldırın. **Norm.** seçeneği, farklı birimlerdeki
  sinyallerin biçimlerini karşılaştırabilmeniz için her eğriyi 0 ile 1
  arasında ölçekler.
- **Çubuk** grafiği çubukları kanala göre gruplar; her tur için bir çubuk
  bulunur. **İmleçte** seçeneği, tur ortalaması ile imlecin altındaki son örnek
  arasında geçiş yapar. İlk imleç konumu gelene kadar çubuklar tur
  ortalamalarını gösterir.
- **XY dağılım** grafiği bir kanalı diğerine karşı çizer. Önce X’i, sonra Y’yi
  işaretleyin. Düzenleyicide arama yapıp **X eksenine ata** veya
  **Y eksenine ata** düğmesini de kullanabilirsiniz. Kuvvetler sekmesindeki
  G-G diyagramı, yanal ivmeyi boyuna ivmeye karşı çizer.

### 5.7. Yan panelde kanal seçme

Etkin grafiğe bir sinyal eklemek için kutusunu işaretleyin, sinyali kaldırmak
için işareti kaldırın. Paneli kapatırsanız **Telemetri kanalları**
sekmesindeyken **Görünüm → Kanallar** komutuyla yeniden açın.

| Grup | Neler içerir |
| --- | --- |
| **Pilot** | gaz, fren, debriyaj, el freni, direksiyon, direksiyon torku |
| **Araç** | hız göstergesindeki hız ve yere göre gerçek hız |
| **Motor** | devir, vites, yakıt, turbo |
| **Şasi** | aracın ivmesi, hızı, dönüşü ve gövde açıları |
| **Süspansiyon** | süspansiyon hareketi, yük, amortisör hızı, direksiyon açısı |
| **Lastikler** | kayma, kuvvetler, sıcaklık, yerle temas |
| **Türetilmiş** | önden kayma, yük transferi, sürtünme kullanımı ve daha fazlası |
| **Pist** | eğrilik, eğim, genişlik, referans çizgisine uzaklık |
| **Sürüş yardımcıları** | çekiş kontrolü, ABS, pit hız sınırlayıcı ve sinyaller için gösterge ışıkları |
| **Tur** | turdaki zaman ve konum |
| **Bağlam** | araç, pist, hava durumu, tur zamanları ve ara zamanlar |

Ada, gruba, CSV tanımlayıcısına veya birime göre arama yapın. Arama birden çok
sözcüğü kabul eder ve aksan işaretlerini yok sayar. İngilizce adlar dokuz dilin
hepsinde çalışır. Örneğin `wheel_FL`, sol ön tekerleğin sinyallerini bulur.
Filtrelerden *Kullanılabilir*, referans turdaki sayısal kanalları gösterir.
**Seçili** ise etkin grafiğin kanallarını gösterir. Seçimi veya sırasını
değiştirmeden iki filtreyi birlikte kullanabilirsiniz. Eksik kanallar soluk
görünür. Farklı bir tur yüklediğinizde grafik yapılandırmanız korunur.

Bir ön ayar, tek bir grafiğin kanallarını saklar. Etkin grafiğin kanallarını
değiştirmek için **Varsayılanlar**, **Sürtünme çemberi**, **Yük transferi**
veya kayıtlı bir ön ayar seçin. **Eylemler** menüsünde ön ayarları yönetmek
için **Kaydet…** ve **Sil**, tüm kanalların işaretini kaldırmak için
**Tümünü temizle**, grupları göstermek veya gizlemek için de **Genişlet** ve
**Daralt** komutlarını kullanın.

**Yardım → Kanal rehberi…** (<kbd>F1</kbd>), her kanalın neyi ölçtüğünü,
birimini ve nasıl okunacağını açıklar.

### 5.8. Grafikleri okuma ve imleci senkronize etme

**Mesafe**, bitiş çizgisinden itibaren metre cinsinden aynı konumu
karşılaştırır. Gridden çizginin ilk geçilişine kadar olan mesafeler negatiftir.
**Zaman**, her dosyadaki ilk örnekten itibaren geçen saniyeleri karşılaştırır.
Bir duruşu veya pist konumu içermeyen bir kaydı incelemek için bu ekseni
kullanın. Harita ve yükselti, seçilen ekseni izler.

- İmleci bir grafiğin üzerinde gezdirin veya turu haritada oynatın. Analiz
  sayfalarında en yakın değerler ile referans turun değerleri grafik başlığının
  yanında görünür. Tek bir sürekli sinyalde, gösterilen değerler farklıysa
  farkı da görürsünüz.
- **Telemetri kanalları** sekmesinde **Kanallar** panelinin alt kısmına bakın.
  Tablo, grafikten ayrıldıktan sonra da son konumu korur. Üç veya daha fazla
  tur varsa eğrileri değiştirmeden L1’in yanında hangisinin okunacağını seçin.
  Tire, değer olmadığı anlamına gelir.
- Fare tekerleği tur boyunca yakınlaştırır. Kaydırmak için sürükleyin, turun
  tamamını sığdırmak için çift tıklayın. **Yakınlaştırmayı sıfırla** düğmesi
  bunu sekmedeki tüm grafikler için yapar. **Analiz** sekmesinde, bir sayfada
  tur eksenini paylaşan grafikler birlikte hareket eder.
  **Telemetri kanalları** sekmesinde ise bunları senkronize etmek için
  **X’i bağla** seçeneğini işaretleyin.

Lejant, hangi turun hangisi olduğunu gösterir. Bir satır tek bir sinyal
gösteriyorsa her turun kendi rengi vardır. Birkaç sinyal aynı satırı
paylaşıyorsa renk sinyali, çizgi stili ise turu belirtir. Kilitlenme gibi
evet/hayır bantlarında her tur için bir şerit bulunur; şerit, sinyalin etkin
olduğu yerlerde doludur.

Aynı büyüklüğe ait dört grafik aynı ölçeği paylaşır. Dört tekerleğin
gösterildiği düzende ön tekerlekler üstte, arka tekerlekler altta yer alır. FL
ve FR sol ön ve sağ ön, RL ve RR ise sol arka ve sağ arka anlamına gelir. Pedal
%0 ile %100 arasında değişir, ivme sıfır çevresinde ortalanır ve hız sıfırdan
başlar. Bazı eksenler, turun geri kalanı okunaklı kalsın diye tekil sıçramaları
grafiğin dışında bırakır. Tur boyunca yakınlaştırdığınızda dikey ölçek sabit
kalır.

Mesafeye göre karşılaştırılabilir en az iki tur olduğunda **Δ zaman** bandı,
L1’e göre farkı saniye cinsinden gösterir. Sıfırın üzerindeyse geridesiniz,
sıfırın altındaysa öndesiniz. Referansta InSim ara zamanları varsa noktalı
çizgiler bunları işaretler. Mevcut olduğunda sarı kesikli çizgi, en iyi
sektörlerin birleşimine göre biriken farkı gösterir. Bu çizgi her sektörün
sonunda güncellenir. Haritadaki teorik çizgi ise ayrı bir geometrik tahmindir.

### 5.9. Görüntüleri ve verileri dışa aktarma

Turların yüklenmesini bekleyin ve lejantı kontrol edin. Yakınlaştırılmış bir
grafikten turun tamamını dışa aktarmak için kaydetmeden önce
**Yakınlaştırmayı sıfırla** düğmesine tıklayın.

**Analiz** sekmesinde, bir grafiğin görüntüsünü kaydetmek için yanındaki
**PNG** düğmesine, verilerini kaydetmek için **CSV** düğmesine tıklayın. Mesafe
ve zaman grafikleri görünen bölümü dışa aktarır. Dört tekerlek grafiği birlikte
kaydedilir. G-G grafiği her noktanın iki koordinatını da içerir. Delta bandının
kendi düğmeleri vardır; bunlar tur lejantının yanındadır.

**Telemetri kanalları** sekmesinde dışa aktarılacak grafiğe tıklayın. Yer dar
olduğunda düğmeler **PNG** ve **CSV** olarak kısalır, menüleri ise yerinde
kalır.

- **PNG dışa aktar…** düğmesi etkin grafiğin görüntüsünü kaydeder.
  Yanındaki ok, **Etkin grafik…** ve **Tüm sekme…** seçeneklerini sunar.
  İkincisi, **Tek grafik** modunda bile sekmedeki tüm grafikleri ve
  görünüyorsa deltayı da içerir. Başlık ve lejant aracı, pisti, turları,
  zamanları ve renkleri belirtir. Mesafe ve zaman grafiklerinde eksen ve aralık
  da gösterilir.
- **CSV dışa aktar…** düğmesi etkin grafiği kaydeder. Çizgi grafik,
  görünen her örnek ve her tur için bir satır verir. Çubuk grafik, tur başına
  ortalamayı veya imleç değerini içeren bir satır verir. XY dağılım grafiği her
  değer çiftini kaydeder. Eğrileri ekranda normalleştirseniz bile birimler
  korunur.
- **Mesafe** ekseni seçiliyken **CSV dışa aktar…** düğmesinin yanındaki
  ok, tek bir çizgi grafiği veya bir sekmedeki tüm çizgi grafikleri 5 m’lik
  dilimler halinde gruplamanızı sağlar. Her satır konumu, tur kronometresini,
  referansa göre farkı ve her kanalın ortalamasını içerir. Bir olay, dilimin
  herhangi bir yerinde gerçekleştiyse 1 değerini alır. Vites, dilimdeki son
  kullanılabilir değerdir. Boş hücre, örneklerde o kanal için değer
  bulunmadığı anlamına gelir. Bir dilimin tamamında hiç örnek yoksa sürekli
  değerler mümkün olduğunda enterpolasyonla hesaplanır, önceki vites korunur
  ve olaylar 0 olarak ayarlanır. Eksenler bağlı değilse tüm sekmenin dışa
  aktarımında ilk çizgi grafiğin aralığı kullanılır.

`#` ile başlayan satırlar CSV’nin içeriğini açıklar. Dosyayı bir elektronik
tablo programında açın veya Python’da
`pandas.read_csv(path, comment="#")` ile okuyun.

Grafik CSV’leri gösterilen birimleri ve yuvarlanmış değerleri kullanır.
Hassas analiz için veya turu Studio’da yeniden açmak için orijinal
[kayıt dosyasını](#9-seans-kaydetme) saklayın.

[Bölümlere dön](#bölümler)

## 6. Amortisörler

**Kayıtlar** panelinde bir veya iki tur işaretleyin. Birincisi A’dır ve dolu
çubuklarla gösterilir. İkincisi B’dir ve A’nın üzerine kontur olarak çizilir.
Daha fazla tur işaretlerseniz yalnızca ilk ikisi karşılaştırılır. Adlarını
lejantta kontrol edin.

Her histogram, o tekerlekteki amortisör milinin farklı hızlarda ne sıklıkta
hareket ettiğini gösterir. Geri dönüş solda, sıkışma sağdadır. Her çubuk,
hareketli örneklerin yüzde kaçının o hız aralığına düştüğünü gösterir. Milin
hareket etmediği örnekler (0 mm/s), araç hareket halindeyken bile hariç
tutulur. Bu örnekler iki turdan herhangi birinin en az %0,05’ini
oluşturuyorsa payları o tekerlek için ayrıca gösterilir. Dört tekerleğin
tümü ve her iki tur aynı ölçeği kullanır.

**Düşük hız eşiği**, iki kesikli çizginin yerini belirler.
Başlangıç değeri 25 mm/s’dir; 5 ile 100 mm/s arasındaki değerler kabul edilir.
Orta bölge çoğunlukla gövdenin yalpa ve yunuslama hareketlerini yansıtır.
Çizgilerin dışındaki hızlı hareketler tümseklere veya kerblere denk gelebilir.
Uçlardaki taralı çubuklar, çizilen aralığın dışında kalan örnekleri gösterir;
bunlar varsayılan olarak her iki yönde 200 mm/s’nin üzerindeki örneklerdir.
Diğer çubukların ölçeğini korumak için ayrı çizilirler.

Tek tur işaretliyken tablo, her yöndeki ortalama hız ile düşük ve yüksek hız
paylarını verir. İki tur işaretliyken ortalamaları ve yüksek hız paylarını
karşılaştırır. Başlık, yüksek hızdaki en büyük değişimi (B − A) ilgili
tekerlek, yön ve yüzde puan cinsinden farkla birlikte öne çıkarır. Sürüşleri
karşılaştırırken aynı eşiği koruyun. Hızlı bir hareketin turdaki yerini bulmak
için **Süspansiyon** sekmesindeki amortisör hızı grafiğine bakın.

**PNG** düğmesi dört histogramı kaydeder. **CSV** dosyası hızı, eşiği ve her
tekerlek ile tur için örnek yüzdesini içerir.

[Bölümlere dön](#bölümler)

## 7. Sektörler

En çok süre kazanılabilecek pist bölümünü bulmak için bu sekmeyi kullanın.
İşaretli turların yarısından fazlasında aynı sayıda InSim ara zamanı varsa her
ara zamanın medyan konumu sektör sınırını belirler ve başlıkta
**InSim ara zamanları** yazar. Aksi takdirde uygulama mesafeyi üç eşit parçaya
böler.

- **En iyi sektör toplamı**, geçerli tek bir uçan turdaki en küçük toplamdır.
  Sektör sınırlarındaki geçiş zamanları, örnekler arasında enterpolasyonla
  hesaplanır. Bu toplam, **Özet** ve **Stint** sekmelerinde gösterilen tur
  zamanından birkaç milisaniye farklı olabilir.
- **Teorik en iyi**, farklı turlardan olsalar bile en iyi sektörleri toplar.
  Her sektörde, o zamanın hangi turda yapıldığı belirtilir.
- **Kazanılabilir süre**, en iyi sektör toplamından teorik en iyiyi çıkarır.
  Örneğin 90,40 s eksi 90,10 s, 0,30 s’lik bir fark verir.

Tabloyu sıralamak için bir sütun başlığına tıklayın. Her hücre kendi zamanını
sütunun en iyisiyle karşılaştırır; en iyi zaman yeşille vurgulanır. Son sütunda
**Sektör toplamı**, son satırda ise teorik en iyi gösterilir. Bir uçan tur
seçerek o turdaki en büyük kaybı ve ilgili sektörün, o turda kaybedilen toplam
süre içindeki payını görün. Bir sektörde 0,20 s, toplamda 0,50 s kaybederseniz
o sektörün payı %40 olur.

Çubuklar, saniye cinsinden farkları tura göre gruplar; her sektörün kendi
rengi vardır. Duran start, soluk ve çerçeveli çubuklarla gösterilir. En iyi
sektörleri yalnızca tamamlanmış uçan turlar belirleyebilir. Tüm sektörleri
kapsamayan bir kayıt tabloya alınmaz. Sonucu yorumlamadan önce hariç
tutulanlarla ilgili notları kontrol edin.

**PNG** düğmesi grafiği kaydeder. **CSV** dosyası her turu, o turun en iyi
sektörleri belirleyip belirleyemeyeceğini ve her sektörde en iyi zamana olan
farkı listeler.

[Bölümlere dön](#bölümler)

## 8. Stint

Tek bir seansa ait tur dosyalarını tek tek işaretleyin. Uygulama bunları
sürüldükleri sıraya göre dizer. Tur sayısına yüklenen tüm turlar dahildir.
Ortalamalar ve eğilimler ise seans dosyalarını, kısmi turları, duran startları,
pit giriş ve çıkış turlarını kapsamaz. Rakamların altındaki notlar, hariç
tutulan turları ve pit stopları belirtir.

Bir turu her grafikte dikey bir çizgiyle işaretlemek ve değerlerini her grafik
başlığının yanında görmek için **Okunacak tur** seçeneğini kullanın. Aynı araca
ve piste ait en az iki geçerli tur varsa en iyi tura olan farkı
okuyabilirsiniz. Önceki tura olan fark için aynı seansta art arda gelen turlar
gerekir. **Tüm turlar** seçeneği genel görünümü geri getirir.

### 8.1. Tempo ve yakıt menzili

- **Ortalama tur**, ortalamaya kaç turun katıldığını gösterir. **İstikrar**,
  bu turların saniye cinsinden standart sapmasını verir. Daha küçük değerler
  daha istikrarlı zamanlar demektir. **Teorik en iyi** ve ona olan fark
  sektörlere göre hesaplanır.
- **Tempo eğilimi**, zamanlara bir doğru uydurarak tur başına saniye cinsinden
  değişimi tahmin eder. Pozitif değer yavaşladığınızı, negatif değer
  hızlandığınızı gösterir. İki tur yalnızca tek bir aralık verir. Bir eğilimi
  lastik aşınmasına bağlamadan önce turları tek tek inceleyin.
- **Tur başına yakıt**, ortalama tüketimi deponun yüzdesi olarak verir. Yakıt
  ikmali yapılan turlar tüketim değeri vermez. **Kalan yakıt**, geçerli bir
  turdan elde edilen en son tur sonu yakıt seviyesini ortalama tüketime böler.
  İki turun altında turuncuya, bir turun altında kırmızıya döner.

En yüksek hız ve en yüksek ivme değerlerinde, her tepe değerin yapıldığı tur
belirtilir. Boyuna tepe değer, hızlanmayı ve frenlemeyi mutlak değer olarak
kapsar. Bir turun analizinde olduğu gibi, iki tepe değer de tekil
sıçramaların etkisini azaltmak için 99. yüzdelik dilimi kullanır.

### 8.2. Tur tur grafikler

1. **Tur zamanları** grafiği en iyi turu kesikli bir çizgiyle işaretler. İçi
   boş noktalar ortalamaya dahil edilmez. Kenardaki bir ok, ölçeğin dışında
   kalan bir zamanı gösterir.
2. **Tur sonunda kalan yakıt** grafiği, depoda kalan yakıtın yüzdesini verir.
3. **Tur başına harcanan yakıt** grafiğinin kendi ölçeği vardır. Yakıt ikmali
   yapılan turun çubuğu yoktur.
4. **Tur sonu lastik sıcaklığı** grafiği, her lastiğin içindeki havanın
   kaydedilen son sıcaklığını kullanır.
5. **En yüksek dikey yük (süspansiyon)** grafiği her tekerleğin tepe değerini
   gösterir. Ani bir sıçrama, bir kerbe çarpma anına denk gelebilir.
6. **Sürtünme kullanımı p95 (çember doygunluğu)** grafiği, her tekerleğin
   okumalarının yaklaşık %5’inin aştığı düzeyi gösterir. 1,0 değerindeki çizgi
   tahmini sınırı işaretler.
7. **Tutuş endeksi (tekerlek başına)** grafiği, her lastikte tur boyunca
   ortalama olarak kalan tutuşu 0 ile 100 arasında gösterir. LFS, temas
   yüzeyinin kayan bölümünü bildirir; geri kalanı eldeki tutuştur, yani
   overlay’in canlı gösterdiği yüzde. Daha çok zorlanan veya sınıra daha
   uzun süre yakın çalışan lastik daha düşük değer gösterir.
8. **Amortisör çalışması — RMS mil hızı** grafiği, mil hızının karesel
   ortalamasını gösterir. Hızlı hareketler daha fazla ağırlık taşır.

**Tekerlekler** lejantı, siz sayfayı kaydırırken de görünür kalır. Verisi
olmayan grafikler gizlenir. Kaydetmek istediğiniz grafikte **PNG** veya **CSV**
düğmesini kullanın. Örneğin artan lastik sıcaklığını düşen tempoyla
karşılaştırmak için aynı turlardaki yakıtı ve kayma olaylarını kontrol edin.

[Bölümlere dön](#bölümler)

## 9. Seans kaydetme

Kayıt çubuğu, siz turları analiz ederken veya bir pilotu takip ederken de
kullanılabilir durumda kalır. InSim bağlantısını örnek sayısından ayrı olarak
bildirir.

### 9.1. Başlatma ve durdurma

1. Garajdan çıkmadan önce çalışma alanını ve kayıt ayarlarını kontrol edin.
   Dosyaların saklanması için **Yalnızca overlay (CSV kaydı yok)** seçeneğinin
   işaretini kaldırın.
2. **● KAYIT** düğmesine basın. Kaydı bir menüde, garajda veya pistte
   başlatabilirsiniz. Kaydedici başlatılırken düğme kısa bir süre devre dışı
   kalır. Işığın altındaki metin neyin beklendiğini gösterir.
3. Kokpit görünümünde veya özel görünümde sürün. Gerekirse kamerayı
   değiştirmek için LFS’de V tuşunu kullanın. Örnek sayısının arttığını
   kontrol edin. **Kaydedilen turlar** sayacı, siz bitiş çizgisini geçtikçe
   yazılan tam turları sayar. İlk geçişe kadarki bölüm ve **■ DURDUR** ile
   yarıda kesilen tur, tur sayılmaz: sayaç bunlar için “(+ çıkış turu)”
   ekler.
4. **■ DURDUR** düğmesine basın ve Studio’nun yazmayı bitirmesini bekleyin. Yeni
   dosyaları **Kayıtlar** panelinde kontrol edin. Bir hata görünürse yeniden
   başlamadan önce okuyun.

İşlem başlar başlamaz düğme **■ DURDUR** olarak değişir. Örneklerin kaydı,
hızınız 3 m/s (10,8 km/h) değerini aştığında başlar. Dış kamera, OutGauge
hâlâ etkin olsa bile OutSim’i kesintiye uğratabilir. Studio’nun eksiksiz
örnekler oluşturabilmesi için ikisi de gerekir. Yalnızca overlay modu kayıt
sayaçlarını gizler ve çalışma alanına hiçbir şey kaydetmez.

### 9.2. Bağlantı ışığı

Studio, kayıt durdurulmuşken bile iki saniyede bir LFS’yi arar. Durum bilgisini
istemek için `RaceEngineer UI` adlı ayrı bir InSim bağlantısı kullanır.
Kaydedici, onu başlattığınızda kendi bağlantısını kurar.

| Işık | Nasıl okunur |
| --- | --- |
| Gri | LFS hâlâ aranıyor veya yerel bir oyun algılanmadı. |
| Turuncu | Bekliyor, yeniden deniyor veya InSim’i kullanamıyor. Işığın yanındaki metni ve portu kontrol edin. LFS başka bir bilgisayardaysa Studio, oyunun açık olup olmadığını bilemez. |
| Yeşil | InSim bağlı. Metin; LFS sürümünü, pisti, aracı ve kamerayı gösterebilir. **Yalnızca overlay (CSV kaydı yok)** işaretliyken ışık kayıt sırasında yeşil kalır. |
| Kırmızı | Kaydedici CSV modunda bağlı. Aracın veri gönderdiğini doğrulamak için örnek sayısının arttığını kontrol edin. |

Yeşil ışık tek başına yalnızca InSim bağlantısını doğrular. Tekerlek verileri
ve gösterge paneli değerleri, OutSim ve OutGauge üzerinden ayrı ayrı gelir. İki
gruptan biri eksikse [LFS’ye bağlanma](#2-lfsye-bağlanma) bölümündeki
adımları izleyin.

### 9.3. Kayıt ayarları

Kayıt çubuğundaki **Ayarlar…** düğmesine tıklayın veya
**LFS’yi yapılandır… → Kayıt ayarları…** komutunu seçin. Studio, değerleri bir
sonraki kayıt için hatırlar.

| Alan | Ne girilir |
| --- | --- |
| **Temel dosya adı** | dosya adlarının başlangıcı (siz değiştirmedikçe `stint`) |
| **InSim ana bilgisayarı** | LFS bu bilgisayarda çalışıyorsa `127.0.0.1` |
| **InSim portu** | `/insim` komutunda başka bir numara kullanmadıysanız 29999 |
| **OutSim portu**, **OutGauge portu** | LFS’de değiştirmediyseniz 30000 ve 30001 |
| **Yalnızca overlay (CSV kaydı yok)** | overlay’i CSV kaydetmeden kullanmak için işaretleyin |

**Diğer programlarla paylaş** özelliği, kayıt sürerken gelen paketleri iletir.
Her akış için ayrı bir giriş portu kullanın ve kopyalarını diğer uygulamalara
gönderin. Yalnızca overlay modu da iletmeyi destekler.

| Alan | Ne yapar |
| --- | --- |
| **Crew Chief** | Kayıt başladığında Crew Chief’i LFS seçili olarak açar ve ona OutSim verisinin bir kopyasını gönderir |
| **SimHub** | OutSim verisinin bir kopyasını 63393, OutGauge verisinin bir kopyasını 63392 numaralı porta gönderir; SimHub bu portları dinler |
| **OutSim verisini şuraya da gönder:**, **OutGauge verisini şuraya da gönder:** | Bir port (`4445`) veya başka bir bilgisayar için bir ana bilgisayar ve bir port (`192.168.1.20:30000`); birden fazlası virgülle ayrılır |

Crew Chief, kendi yükleyicisi olan ayrı bir programdır. Kutusunu işaretleyip bir
kayıt başlatın: Studio onu LFS seçili olarak açar. Studio onu bu bilgisayarda
bulamazsa **Crew Chief’i indir** yükleyiciyi
[thecrewchief.org](https://thecrewchief.org/) adresinden indirir,
**CrewChiefV4.exe dosyasını seç** ise zaten sahip olduğunuz bir kopyayı
göstermenizi sağlar. LFS bu bilgisayarda çalışırken `cfg.txt` dosyasında
değişiklik gerekmez, çünkü kayıt ve Crew Chief 30000 numaralı portu birlikte
kullanır. Crew Chief zaten açıksa Studio onu olduğu gibi bırakır.

Başka bir program kaydın bir portuna ihtiyaç duyuyorsa veya LFS başka bir
bilgisayarda çalışıyorsa Studio, OutSim için 30002’den, OutGauge için
30003’ten başlayarak boş bir port önerir. Ayarları kaydedin. LFS kapalıyken
bölüm 2.1’deki adımları yeni değerlerle tekrarlayın. Örneğin yeni satır
`OutSim Port 30002` şeklinde olabilir.

Bu düzeni kullanırken SimHub’ın otomatik LFS yapılandırmasını kapalı tutun.
Sürüşten önce hedefleri kontrol edin. İletilen bir akış canlı telemetrinizi
içerir.

#### Crew Chief’in söyleyeceklerini seçme

Kutusu işaretliyken ve program yüklüyken **Crew Chief**, **Gözlemci** sekmesinin
yanında görünür. Hemen konuşmaya başlayıp başlamayacağını, neleri, ne sıklıkta
ve hangi birimlerle söyleyeceğini orada seçersiniz. Ses düzeyi, sesler, düğmeler
ve konuşma tanıma kendi penceresindedir: **Crew Chief’i aç** programı başlatır,
**Penceresini göster** ise pencereyi öne getirir.

Crew Chief ayarlarını açılırken okur. Kapalıysa **Kaydet** bunları bir sonraki
açılışa hazırlar. Açıksa düğmede **Kaydet ve Crew Chief’i yeniden başlat**
yazar, çünkü Studio’nun onu kapatıp yeniden açması gerekir. Bunu yarışın
ortasında yapmaktan kaçının: o sırada yeniden başlarsa Crew Chief tur sayısını
şaşırır. Kayıt sürerken sekme bunu düğmenin üstünde hatırlatır.

Studio yalnızca sizin seçtiklerinizi, Crew Chief’in kullandığı profilde
değiştirir. Tek bir istisna vardır. Crew Chief sunduğu oyunların bir listesini
tutar ve yeni kurulumda LFS bu listede yoktur. Bu yüzden Studio, programı
açmadan önce LFS’yi listeye ekler.

### 9.4. Kayıt günlüğü

**Görünüm → Kayıt günlüğü** komutu, kayıt işleminin mesajlarını açar. Örnek
sayısı sıfırda kalıyorsa en son mesajlarda port çakışması, ulaşılamayan bir
adres veya yazma hatası olup olmadığına bakın. Uygulama ayrıca
[tanılama günlükleri](#16-dosyalar-ve-yedekler) de yazar.

### 9.5. Dosyalar ve kurtarma

Studio, çalışma alanında her tur için bir CSV dosyasını
[pistinin, aracının ve stintinin klasörüne](#44-turları-klasörlere-ayırma)
kaydeder. Dosya tur bittiğinde görünür. Kayıt yarıda kesilirse o sırada
sürmekte olan tur kısmi tur olarak saklanır. Studio da kapandıysa bu tur bir
sonraki kayıtta görünür. Önceki sürümlerle yapılan kayıtlarda ayrıca tüm
sürüşü içeren bir seans dosyası bulunur.

- Her tur dosyasının adında araç, pist ve tur numarası bulunur. Tur 00,
  kaydın başlangıcından bitiş çizgisinin ilk geçilişine kadar sürer. Bu bir
  çıkış turu veya duran start olabilir. **■ DURDUR** düğmesine bastığınızda
  sürmekte olan tur da saklanır. **Kayıtlar** paneli bu durumları, hangisi
  uygunsa **(kısmi)** veya **(kalkış)** olarak işaretler. Bir ad şöyle
  görünür: `stint_20260705-105953_XFG_BL1_lap01.csv`; sırasıyla stintin
  başladığı an, araç, pist ve tur.

Studio siz sürerken yazar ve mümkün olduğunda LFS’nin bildirdiği tur zamanını
kullanır. Kayıt çubuğu bir yazma hatası bildirirse kaydı durdurun, boş alanı ve
klasör izinlerini kontrol edin, ardından yeni bir kayıt başlatın. Bir
`.csv.part` dosyası bir turun yalnızca bir bölümünü içerebilir. Bu dosyayı
karşılaştırmalara dahil etmeyin. Bir kesintiden sonra, son turu
karşılaştırmadan önce kontrol edin. LFS kayıt sırasında yeniden başlatılırsa
Studio bağlantıyı yeniden dener. LFS’de InSim’i yeniden etkinleştirin ve örnek
sayısının yeniden artmaya başladığını kontrol edin.

[Bölümlere dön](#bölümler)

## 10. Overlay sekmesi

LFS’nin üzerinde hangi pencerelerin görüneceğini seçmek için **Overlay**
sekmesini açın. Piste çıkmadan önce kontrolleri deneyebilirsiniz.

Seyirci olarak izliyorsanız [LFS kamerasını kontrol etmek](#109-reji) için
**Reji** kutusunu işaretleyin. Bu ayrı masaüstü paneli kayıt olmadan çalışır.
Aşağıdaki adımlar 26 sürüş katmanını kapsar.

1. **Katmanlar** altında bir ad seçerek açıklamasını okuyun ve ayarları
   **Örnek verilerle önizleme** alanında deneyin. Bir ad seçmek canlı
   pencereyi değiştirmez.
2. Bir katmanı göstermek için kutusunu işaretleyin. **Tümünü seç** düğmesi
   26 sürüş katmanını etkinleştirir. **Tümünün seçimini kaldır** düğmesi
   pencereleri gizler ve **Reji** kutusunun işaretini kaldırır. Önceki
   seçiminizi, Studio’yu yeniden başlattıktan sonra bile,
   **Seçimi geri yükle** düğmesiyle geri getirebilirsiniz.
3. Canlı veri almak için üst çubuktaki **● KAYIT** düğmesine basın. Turları
   kaydetmeden sürmek için önce **Kayıt ayarları…** penceresinde
   **Yalnızca overlay (CSV kaydı yok)** kutusunu işaretleyin.

Antrenman için sade bir düzen olarak **Delta ışıkları** ve **Tutuş**
katmanlarını deneyin. Yarışta bunlara **Radar**, **Bayraklar** ve
**Tur cinsinden yakıt** katmanlarını ekleyebilirsiniz. Studio; işaretli
katmanları ve bunların konumunu, boyutunu ve opaklığını hatırlar.

### 10.1. 26 katman

**Zamanlama**

| Katman | Nasıl okunur |
| --- | --- |
| **Delta ışıkları** | Pistin bu noktasındaki zamanınızı kayıttaki en iyi turunuzla karşılaştırır. Öndeyseniz ortadan sola doğru yeşil ışıklar (`−0.024 s`, 24 milisaniye), gerideyseniz sağa doğru kırmızı ışıklar yanar (`+0.054 s`, 54 milisaniye). |
| **Delta kadranı** | Aynı değeri ibreli bir yarım kadranda gösterir. Fark olmadığında ibre dik durur. Zaman kazandığınızda sola, yeşile, kaybettiğinizde sağa, kırmızıya yatar. |
| **Hız deltası ışıkları** | Aynı noktadaki hızınızı karşılaştırır. Burada kazanç daha yüksek hız anlamına gelir ve sağa doğru yeşil renkte gösterilir. Daha düşük hızda sola doğru kırmızı ışıklar yanar. Ölçek ±20 km/h aralığını kapsar. |
| **Hız deltası kadranı** | Aynı hız karşılaştırmasını ibreli bir yarım kadranda gösterir. |
| **Seans bilgisi** | Seans türü, sıra, pilotun turu, mevcut, son ve en iyi tur zamanları, delta, farklar ve sıralama. Tur sayısı sabit bir yarışta `9/20`, pilotun yirmi turluk yarışın dokuzuncu turunda olduğunu gösterir. Kompakt görünümde uyarı olarak yalnızca [etkin cezanız](#122-seansı-takip-etme), iki farkın arasında turuncu renkte görünür. Genişletilmiş sıralama her pilotun etkin cezasını gösterir ve yarış dışı kalanları gri bir çarpıyla işaretler. |
| **Öndekiyle fark**, **Arkadakiyle fark** | Rakibin sırası, mesafesi ve saniye cinsinden fark. Bu katmanlar sıralamadaki düzene öncelik verir. Sıralamadaki komşu araç yoksa pistteki fiziksel yakınlığı esas alabilirler. |
| **Tempo** | Son on tam turunuzu bir çizgiyle gösterir. Tur ne kadar hızlıysa o kadar yukarıda yer alır ve beyaz nokta en iyisini işaretler. Yarışta bir sıra önünüzdeki ve bir sıra arkanızdaki aracın da haritadaki renkleriyle kendi çizgisi vardır. **Eğilim**, zamanınızın her turda ne kadar değiştiğini gösterir: hızlandığınız sürece yeşil ve negatiftir. |

Dört delta katmanı için kayıtta, iki bitiş çizgisi geçişi arasında tamamlanmış
bir tur gerekir. Duran start bu referans için sayılmaz. Tire işareti, henüz
karşılaştırma olmadığını gösterir. `+0.000`, milisaniyesine kadar eşitlik
demektir. Dosya analizi için sabitlediğiniz tur ise ayrı bir seçimdir. Ölçeğin
dışında o taraftaki tüm ışıklar yanar, ibre uçta bekler ve sayı değişmeye devam
eder. Frenlemede daha fazla süre kaybettiyseniz bir viraj çıkışında daha hızlı
olsanız bile turda geride olabilirsiniz.

**Tempo** yalnızca tam turları çizer. Alttaki **P** harfi bir pit ziyaretini
işaretler ve ardından yeni bir çizgi başlar. Eğilim, son duruşunuzdan bu yana
tamamladığınız son beş turla hesaplanır. Bunların en iyisinden %3’ten fazla
yavaş olan turlar sayılmaz ve en az dört tur gerekir. Antrenmanda ve sıralama
turlarında katman yalnızca kendi turlarınızı gösterir.

Sıralamada açık mavi satırınızı bulun. Yarışta devam eden turu, son tur
zamanını, liderle farkı, öndeki araçla aralığı ve pit stopları karşılaştırın.
Antrenmanda ve sıralama turlarında en iyi turlar karşılaştırılır.
[Sıra ve tur renkleri](#122-seansı-takip-etme) Gözlemci’dekilerle
aynıdır. Fark katmanlarındaki ve yarış sıralamasındaki saniyeler, öndeki
aracın, arkadakinin şu anda bulunduğu yerden ne kadar önce geçtiğini gösterir.
Bu yüzden sabit bir fark düzlükte de yavaş bir virajda da aynı görünür.
Öndeki araç durursa diğeri yaklaştıkça saniyeler azalır. Duran starttan
sonra, bağlantı kurulduğunda ve tekrarda başka bir ana geçildiğinde saniyeler,
arkadaki araç öndekinin o anda bulunduğu yere varınca görünür. O zamana kadar
fark katmanları yalnızca mesafeyi gösterir.

**Araç**

| Katman | Nasıl okunur |
| --- | --- |
| **Vites** | İleri vitesler beyaz, boş vites (`N`) açık mavi ve geri vites (`R`) sarı renkte gösterilir. |
| **Vites ışıkları** | Tek koltuklu yarış araçlarının direksiyonundaki gibi yan yana on beş ışık ve altında sayı. Ayarlanan devir sınırının %60’ından itibaren birer birer yanarlar: beş yeşil, beş kırmızı ve %84’ten itibaren beş mavi. %95’te sıranın sonundaki iki turuncu ışık yanıp sönmeye başlar: vites büyütme zamanı. Devir sınırında on beş ışığın tümü maviye döner. LFS bir aracın devir sınırını bildirmez, ama aracın kendi vites lambasını yakar. Bu lamba yandığında sıradaki ışıkların hiçbiri yanmıyorsa devir sınırı o araç için fazla yüksektir ve sıra, siz değiştirene kadar **Studio’da devir sınırını düşürün** yazısını gösterir. |
| **Devir saati** | Bin rpm cinsinden numaralandırılmış, ibreli yuvarlak kadran ve altında tam değer. Sarı ve kırmızı, ayarlanan devir sınırının %84’ünde ve %95’inde, **Vites ışıkları** katmanındaki mavi ve turuncu ışıkların yandığı yerde başlar. |
| **Hız** | Hız, km/h cinsinden. Duran bir araç geçerli bir `0` okuması verebilir. |
| **Hız göstergesi** | km/h cinsinden, ibreli yuvarlak kadran ve altında tam değer. Ölçeğin sonu aşılırsa ibre orada kalır, sayı artmaya devam eder. |
| **Pedallar ve direksiyon** | Debriyaj, fren ve gaz, araçtaki sırasıyla yer alır ve siz bastıkça dolar. Direksiyon, küçük düzeltmeleri görebilmeniz için ön tekerleklerin dört katı döner. Sayı tekerleklerin gerçek açısıdır; yanındaki ok, döndükleri yönü gösterir. Direksiyon için genişletilmiş OutSim (`OutSim Opts 1ff`) gerekir. Bu veri yoksa sayının yerinde tire görünür ve direksiyon soluklaşır. |
| **Yakıt %** | Pompa simgesinin yanında yakıt seviyesi, altında çeyrek depo işaretli bir şerit. %15’in altında sarı, %5’in altında kırmızıdır. |
| **Tur cinsinden yakıt** | Pompa simgesinin yanında, son tüketim hızınıza göre menzil. Bitiş tahmini mevcutsa bitişteki yakıt payı altta, damalı bayrağın yanında görünür ve rengi uyarı görevi görür. Bu pay pit yolunda kaybolur. |
| **Tutuş** | Dört lastiğin üstten görünümü; her biri aracın çevresinde kendi yerindedir. Bir lastik tutuş kaybettikçe boşalır; kilitlendiğinde, patinaj yaptığında veya kaydığında bir simgeyle bütünüyle yanar. Renkler ve simgeler bölüm 10.5’te açıklanır. |
| **Tutuş eğilimi** | Bu tutuşun turdan tura nasıl değiştiğini çizgilerle gösterir. Son on tam turunuzun her biri, her lastiğin o turdaki ortalama düzeyini taşır: lastiklerde ne kadar çok tutuş kaldıysa tur o kadar yukarıdadır. Her turda bir nokta bulunan kalın sarı çizgi, dört lastiğin ortalamasıdır. İnce çizgiler lastiklerdir; her biri, tekerleğinin **Analiz** bölümündeki rengindedir. Çizimin yanında her birinin son değeri yüzde olarak yazar. **Eğilim**, ortalamanın her turda ne kadar değiştiğidir: daha az tutuş kaldıkça kırmızı ve negatiftir. |
| **G ölçer** | Nokta, lastiklerin aracı ittiği yöne gider: hızlanırken yukarı, frenlerken aşağı ve döndüğünüz tarafa doğru. Halkalar yarım g aralıklıdır, ölçek 3 g’yi aşarsa aralık 1 g olur. Nokta 0,5 g’nin altında yeşil, 0,5 g’den itibaren sarı ve 1 g’den itibaren turuncudur. Kenara ulaşsa bile sayı toplamı göstermeye devam eder. |

**Yarış**

| Katman | Nasıl okunur |
| --- | --- |
| **Bayraklar** | Kutu işaretli olduğu sürece yerinde kalan iki ikaz lambası. Soldaki mavi lamba, gözlemlenen pilota mavi bayrak gösterildiğinde yanar. Sağdaki sarı lamba, LFS yavaş veya duran bir araç için uyarı verdiğinde yanar. İkisi birlikte yanabilir. |
| **Pit hız sınırlayıcı** | Kutusu işaretli olduğu sürece görünür kalır. Turuncu ikaz lambası sınırlayıcı açıkken yanar ve hızınız sınıra inene kadar yanıp söner. Pistte, sınırlayıcı kapalıyken yalnızca **SINIRLAYICI KAPALI** yazısını ve ayarlanan pit hız sınırını gösterir. Pit yolunda veya sınırlayıcı açıkken hızınızı, sınırla aradaki farkı ve fazla hızlıysanız bir uyarıyı da gösterir. |
| **Radar** | Yakındaki araçların yuvarlak bir gösterge üzerinde 360° görünümü. Yeşil okunuz ortada kalır ve yukarı bakar. Diğer araçlar, [haritadaki](#108-canlı-harita-ve-renkler) renkleriyle ve baktıkları yöne dönük oklar olarak görünür. Bir taraftan bir araç kırmızı halkaya girdiğinde o tarafın ikaz lambası yanar. |
| **Pist trafiği** | Yeşil okunuz bir pist parçasının ortasında kalır. Öndeki en fazla üç araç üstünüzde, arkadaki en fazla üç araç altınızda, haritadaki renkleriyle görünür. En yakın olanlar hemen yanınızda yer alır. Sol sütun pist boyunca mesafeyi metre olarak gösterir. Yarışta sağ sütun sırayı gösterir. |
| **Yarış çemberi** | Turun tamamını yuvarlak bir gösterge üzerinde çember olarak gösterir; bitiş çizgisi üsttedir. Her araç, harita renklerinde bir oktur ve turun tamamladığı kısmında durur; hepsi saat yönünde döner. Sizin okunuz en büyüğüdür. Pit yolundaki araç daha küçüktür ve pistin iç tarafında yer alır. Pisti kesen işaretler sektör sonlarıdır, kenardakiler ise turu on ikiye böler. |
| **Pist haritası** | Tanınan bir pistte InSim konumlarını kullanarak tüm araçları takip edin. Her ok, aracın baktığı yönü gösterir. Yönü olmayan bir işaret, yön bilgisinin eksik olduğu anlamına gelir. |
| **Teorik çizgi** | Pist, üzerindeki teorik çizgiyle birlikte aracınızın altında döner. Çizgi aracın altından geçmiyorsa çizginin bulunduğu taraftaki ikaz lambası yanar. Sayılar, bu turun ve önceki turun ne kadarını çizgi üzerinde sürdüğünüzü gösterir. Bkz. [aracınızın altındaki çizgi](#aracınızın-altındaki-çizgi). |

**Tutuş eğilimi**, **Tempo** ile aynı tam turları çizer. Alttaki **P** harfi
bir pit ziyaretini işaretler ve ardından yeni bir çizgi başlar. Aynı sürüşte
lastikler daha az tutuş verdiğinde düzey düşer; onlardan daha fazlasını
istediğinizde de düşer. Bu yüzden onu **Tempo** ile birlikte okuyun. Daha az
tutuş payıyla daha yavaş turlar lastiklere işaret eder. Daha az tutuş payıyla
daha hızlı turlar ise daha sert sürdüğünüzü gösterir. Eğilim, son duruşunuzdan
bu yana tamamladığınız son beş turla hesaplanır ve en az dört tur gerekir.

Fark gösterildiğinde; hızınız sınırın en az 1 km/h altındaysa yeşil,
sınırın 1 km/h üstünü aşıyorsa kırmızı, ikisinin arasındaysa sarı renktedir.
Rakam hâlâ sarı olsa bile gerçek sınıra uyun. Sinyal kesildiğinde
**Bayraklar** lambaları söner ve VR dahil tüm paneller soluklaşır.

### 10.2. Pencereleri yerleştirme

- Sıralama, farklar, tempo ve tutuş eğilimi solda, aracın göstergeleri alt
  kenar boyunca, yarış çemberi bunların üstünde ortada, uyarılar, trafik ve
  radar ise sağda görünür. Harita geniş ekranlarda sağda,
  daha dar ekranlarda solda açılır. İlk kez etkinleştirildiğinde, yerini başka
  bir katman kaplıyorsa karşı tarafı dener. Studio, daha önce kaydettiğiniz
  konumları ve boyutları korur.
- Bir pencereyi taşımak için sürükleyin. Yeniden boyutlandırmak için sağ alt
  köşesini sürükleyin. İçerik pencereye sığacak şekilde ölçeklenir.
- **Bayraklar** dahil her katmanı kayda başlamadan önce yerleştirebilirsiniz.
  Overlay kilidini açın ve pencereyi sürükleyin. Veri gelene kadar pencere
  soluk görünür ve **VERİ YOK** yazısını gösterir.
- **Overlay** sekmesinin en altındaki
  **Overlay’i kilitle (tıklamalar oyuna geçer)** kutusunu işaretleyin;
  böylece tıklamalar LFS’ye ulaşır. Pencereleri taşımak veya yeniden
  boyutlandırmak için işaretini kaldırın. Klavye kontrolü LFS’de kalır.

Veri yaklaşık 1,5 s boyunca gelmezse pencereler soluklaşır ve **VERİ YOK**
yazısını gösterir. Kaydın çalıştığını ve LFS’nin telemetri gönderdiğini
kontrol edin.

Pencereler, LFS’nin sürüş sırasında gösterdiği harflerin tarzında bu uygulama
için çizilmiş harfler kullanır. **Seans bilgisi** katmanındaki üç tur zamanınız,
fark katmanlarındaki saniyeler, tur cinsinden yakıt ile hız göstergesi ve devir
saatindeki sayılar kronometre rakamlarıyla yazılır. Çince karakterler gibi bu
yazı tiplerinde bulunmayan karakterler bir sistem yazı tipiyle gösterilir.

### 10.3. Bir katmanı ayarlama

Katmanı adından seçin. **Arka plan opaklığı** altında kaydırıcıyı hareket
ettirin veya %0 ile %100 arasında bir değer girin. Sayılar opak kalır ve
soluk bir arka planda koyu bir dış çizgi kazanır. **Orijinal boyut** düğmesi,
katman gizliyken bile başlangıçtaki boyutu geri yükler.

| Katman | Ayar | Varsayılan değer ve ayar aralığı |
| --- | --- | --- |
| **Delta ışıkları**, **Delta kadranı** | **Tam ölçek (±)** | Her iki yanda 2000 ms. 200 ile 10 000 ms arasında ayarlanabilir. İki katman için ortaktır. |
| **Vites ışıkları**, **Devir saati** | **Devir sınırı** | 8000 rpm. 2000 ile 20 000 rpm arasında ayarlanabilir. İki katman için ortaktır. Işıkların nerede yanacağını ve yanıp sönmeye başlayacağını, kadran ölçeğinin nerede biteceğini ve sarı ile kırmızının nerede başlayacağını belirler. |
| **Hız göstergesi** | **Tam ölçek** | 300 km/h. 100 ile 500 km/h arasında ayarlanabilir. Kadrandaki son değerdir. |
| **G ölçer** | **Tam ölçek** | Kenarda 2 g. 0,5 ile 4 g arasında ayarlanabilir. |
| **Pit hız sınırlayıcı** | **Hız sınırı** | 80 km/h. 20 ile 200 km/h arasında ayarlanabilir. Seansın hız sınırıyla eşleştirin. Bu ayar yalnızca göstergeyi değiştirir. |
| **Radar** | **Ölçek** | 30 m. 5 ile 200 m arasında ayarlanabilir. |
| **Radar** | **Kırmızı**, **Sarı**, **Beyaz** | 2, 5 ve 12 m mesafedeki halkalar. Ayar aralıkları sırasıyla 0,5 ile 50 m, 1 ile 80 m ve 2 ile 200 m arasındadır. Mesafeleri artan sırada tutun. |
| **Seans bilgisi** | **Kompakt düzen** | Sıralamayı gizler; pilotun verilerini ve liderin adını bırakır. Düzenler arasında geçiş yapmak için kilidi açık pencereye çift tıklamanız da yeterlidir. |
| **Pist haritası** | **Teorik çizgi** | Kapalı. Haritaya pistin teorik çizgisini çizmek için işaretleyin. |

Gözlemci’nin **Pilot** görünümündeki kadranlar, radar ve sınırlayıcı lambası
da aynı ayarları kullanır.

### 10.4. Tam ekranda LFS

Katman listesinin altındaki **Ekran ve VR** öğesini seçin.
**Ekran uyumluluğu** altındaki **Kenarlıksız pencere modu** seçeneği,
overlay’i diğer pencerelerin üstünde tutar. Varsayılan olarak etkindir.

Özel tam ekranda Windows, bu pencerelerin oyunun üzerinde görünmesini
engeller. LFS’yi pencerede çalıştırın veya LFS kapalıyken `cfg.txt`
dosyasında `Full screen window 1` ayarını yapın. Bu masaüstü kısıtlaması VR
başlığını etkilemez. **LFS’yi yapılandır…**, **Ekran modu** **Pencereli**
olarak ayarlandığında bunu sizin yerinize yapar.

### 10.5. Her tekerlekteki tutuşu okuma

Dört lastik üstten görünür ve her biri aracın çevresinde kendi yerindedir.
Üstteki ikisi ön (`FL` ve `FR`), alttaki ikisi arka lastiklerdir (`RL` ve
`RR`). Sol ve sağ, aracın kendi taraflarıyla aynıdır. Bir lastik, temas
yüzeyinin yola hâlâ tutunan payı kadar doludur. Bu pay, LFS’nin kayan olarak
bildirdiği orana dayanır. Düzey, okunabilirlik için yumuşatılır. Boş bir
lastik bile hatırı sayılır bir kuvvet üretebilir.

Renk, düzeye göre belirlenir: %31–100 aralığında yeşil, %16–30 aralığında
sarı, %1–15 aralığında turuncu ve %0 olduğunda kırmızıdır. Gri ve boş bir
lastik yüksüzdür veya okuması yoktur. Bir lastik kilitlendiğinde, patinaj
yaptığında veya kaydığında simgesinin renginde bütünüyle yanar.

| Simge ve renk | Anlamı |
| --- | --- |
| Koyu kırmızı üzerinde asma kilit | Kilitlenme. Tekerlek, aracın hızına göre fazla yavaş dönüyor. |
| Beyaz üzerinde dairesel ok | Patinaj. Tekerlek fazla hızlı dönüyor. |
| Açık mavi üzerinde çift yönlü ok | Yanal kayma. Tekerlek, baktığı yöne göre yana doğru hareket ediyor. |

Bir lastikte aynı anda birkaç olay varsa simgeler onu paylaşır. Kısa olayların
daha kolay görülmesi için en az yarım saniye yanık kalırlar; kenar çizgisi ise
düzeyin rengini korur. Tek başına sarı renk, iyi alınmış bir virajda normal
olabilir. Katmanda **tekerlek telemetrisi yok** yazısını görürseniz bölüm
2’deki OutSim ayarlarını kontrol edin.

### 10.6. Bitişteki yakıtı tahmin etme

Menzil, araçtaki yakıtın son tamamlanan en fazla üç turdaki ortalama
tüketime bölünmesiyle bulunur. Bunun için iki bitiş çizgisi geçişi arasında,
geçerli okumalara sahip en az bir tam tur gerekir. Yakıt ikmali yapılan,
seviyenin aniden değiştiği veya okumaların eksik olduğu turlar hesaba
katılmaz. Yalnızca menzil gösterilirken iki turun altında sarı, bir turun
altında kırmızı renk uyarır.

Tur sayısı sabit bir yarışta damalı bayrağın yanındaki değer, bu tüketim
hızıyla yarış sonunda artacak veya eksik kalacak yakıtı tahmin eder. Son
bitiş çizgisi geçişindeki yakıtı kullandığından, menzil düşerken bu pay
sabit kalabilir. `+0.9` değerindeki bir pay, neredeyse bir turluk yakıtın
artacağı anlamına gelir. Sıfır ile yarım turdan az arasındaki pay sarı,
`−0.4` gibi bir eksik ise kırmızı görünür. Size tur bindirildiğinde, yarışı
bitirdiğinizde veya güvenilir veri olmadığında pay kaybolur.

### 10.7. Rakipleri trafikten ayırt etme

Yanınızdaki boşluğu kontrol etmek için **Radar** katmanını kullanın. Göstergenin
her iki yanında kırmızı bir ikaz lambası vardır. O taraftan bir araç kırmızı
halkaya girdiğinde lamba yanar. Mesafe, aracın gövdesine kadar ölçülür. Halkanın
içindeki araç tam önünüzde veya tam arkanızdaysa ikisi birden yanar. Sarı ve
beyaz halkalar yalnızca mesafe için kılavuzdur.

Camın üzerindeki sayı, kenara kadar olan mesafedir. Başka bir araç yaklaştıkça
radar görüntüyü iki kademede yakınlaştırır. Varsayılan ayarlarda menzil 30 m’den
15 m’ye, ardından 10 m’ye iner. Fark katmanlarının izlediği bir rakip kenarın
dışındaysa camın üstündeki veya altındaki küçük ok, ne kadar önde veya geride
olduğunu gösterir.

Pistte boş bir bölüm aramak için **Pist trafiği** katmanını kullanın. Bu katman
araçları, bitiş çizgisinin öte yanındakiler dahil, pist boyunca mesafeye göre
sıralar. Pist parçası ölçekli değildir: sonraki araç her zaman bir satır
ötededir. Tur bindirilmiş araçlar sayılır, pitteki araçlar ise hariç tutulur.
Örneğin tur bindirilmiş bir araç 12 m uzaktayken sıra mücadelesi verdiğiniz
rakip birkaç saniye uzakta olabilir. Her iki okuma da doğru olabilir. Bu katman,
tanınan bir pist ve InSim konum verisi gerektirir. **Kısmi veri** uyarısı, eksik
veya yaklaşık konumları bildirir. Pit yoluna girdiğinizde listenin yerini
**PİTTE** yazısı alır.

Bir pit stopu değerlendirmek için **Yarış çemberi** katmanını kullanın. Turun
tamamını bir bakışta gösterir: bitiş çizgisi üsttedir ve araçlar saat yönünde
döner; yani pistte önünüzdeki araç, o yöndeki bir sonraki oktur. Katman hiçbir
şey hesaplamaz. Bir duruş size çeyrek tura mal oluyorsa okunuzun çeyrek çember
gerisine bakın: oradaki araçlar, aralarına döneceğiniz araçlardır. Pit
yolundaki araç, pistin iç tarafında ve bulunduğu noktanın hizasında çizilir.
Çember zamanı değil, tur boyunca mesafeyi gösterir; bu yüzden araçlar yavaş
bölümlerde birbirine yaklaşır. Bu katman, kendi üzerine kapanan tanınan bir
pist ve InSim konum verisi gerektirir. Bir şey eksikse camda ne olduğu yazar.

### 10.8. Canlı harita ve renkler

**Overlay** sekmesinde **Yarış** grubunu bulun ve **Pist haritası** katmanını
seçin; böylece lejantı görür ve katmanı örnek verilerle deneyebilirsiniz.
LFS’nin üzerinde göstermek için kutusunu işaretleyin. Varsayılan olarak
kapalıdır. Antrenmanda, sıralama turlarında ve yarışlarda, Gözlemci
sayfasından bağımsız olarak çalışır. Kaydedilen turların çizgilerini görmek
için [analiz haritasını](#131-pist-haritası) açın.

LFS bu konumları saniyede yaklaşık on kez gönderir. Overlay, akıcı bir hareket
için her oku son konumundan itibaren aracın hızına ve dönüşüne göre ilerletir.
Gözlemci ise okları daha önce aldığı konumlar arasında hareket ettirir.

Katman, siz yakınlaştırana kadar pistin tamamını gösterir:

1. LFS’nin üzerindeki katmanın sol alt köşesindeki büyütece tıklayın.
2. Fare tekerleğini çevirin veya − ve + düğmelerini kullanın.
   Yakınlaştırılmış harita gözlemlenen aracı takip eder ve kuzey yukarıda
   kalır; etiketi, haritanın kaç metreyi kapsadığını gösterir.
3. Çerçeve düğmesi veya çift tıklama pistin tamamını geri getirir.
4. İşiniz bitince büyütece yeniden tıklayın. O zamana kadar düğmeler görünür
   kalır; sonrasında tekerlek ve yanlışlıkla yapılan tıklamalar hiçbir şeyi
   değiştirmez.

Studio yakınlaştırmayı hatırlar. Overlay kilitliyken katman fareyi yok
sayar.

Teorik çizgiyi yolun üzerinde görmek için katman listesinde **Pist haritası**
katmanını seçin ve **Teorik çizgi** kutusunu işaretleyin. Bu, Analiz
haritasındaki çizginin aynısıdır: aracın tamamını yolun içinde tutan en yumuşak
çizgi. Kullandığınız aracı veya pilotu hesaba katmaz. Yakınlaştırılmış harita,
çizginin yolun neresinden geçtiğini gösterir.

Tüm haritalarda yolu enine kesen, yanında metin bulunmayan kısa çizgiler
kullanılır. Bitiş çizgisi beyazdır; yanındaki beyaz ok sürüş yönünü gösterir.
Tüm ara zaman çizgileri açık gridir. İki canlı haritada ara zaman işaretleri
için standart zamanlama ve uygulamayla birlikte gelen pist düzeniyle eşleşen
geçerli düğümler gerekir. İşaret pist düğümünün üzerinde durur; bu düğüm,
gerçek zamanlama çizgisinden birkaç metre uzakta olabilir. Sektör zamanları
doğrudan LFS’den gelir.

Overlay’de pist sabit kalır, oklar ise döner. Kare, yön bilgisinin eksik olduğu
anlamına gelir. Her araç, tüm katmanlarda ve Gözlemci’de aynı oktur, yalnızca
rengi değişir. Gözlemlenen araç her zaman parlak yeşildir. **P** harfi pit
yolundaki araçları belirtir. Daha hızlı bir zaman yapmak harita renklerini
değiştirmez. Mavi ve sarı bayrak uyarıları için ayrı **Bayraklar** katmanını
etkinleştirin.

Yarışta diğer araçlar için “önde” ve “arkada”, sıralamadaki yerleri ifade
eder. Yapay zekâ pilotları dahil tüm pilotlar aynı renkleri kullanır. Oyun
içi renklerinizi değiştirmek bu paleti değiştirmez.

| Diğer araç | Önünüzde | Arkanızda |
| --- | --- | --- |
| Aradaki fark bir turdan az | Koyu yeşil | Kırmızı |
| Aradaki fark bir tam tur veya daha fazla | Soluk sarı | Pembe |

Tur farkı, tur sayaçlarından okunmaz; pist boyunca ölçülür. Aynı turda
çizgiyi bir saniye arayla geçen iki aracın tur sayaçları farklı olsa bile
aralarındaki fark bir turdan az kalır. Antrenmanda ve sıralama turlarında
veya yarıştaki sıralama bilinmiyorsa diğer araçlar nötr bir renk kullanır.

Doygun renkler doğrudan rakipleri, soluk renkler ise bir tam tur uzaktaki
araçları belirtir. Renkler açıklık bakımından da birbirinden ayrılır; bu
sayede kırmızı ile yeşili karıştıran pilotlar da onları ayırt edebilir.

Yarışta ilk üç sıra, tur farkı ne olursa olsun, bunların yerine altın, gümüş
ve bronz renktedir. Kendi aracınız ise istisnadır: podyumda da yeşil
kalır.

Analiz sekmesinde veya Gözlemci’de havadan görüntüyü etkinleştirseniz bile
overlay düz bir arka planı korur. Katman, tanınan bir pist ve InSim konumları
gerektirir. Pistin dış hatları eksikse
[Gözlemci](#122-seansı-takip-etme), araçların göreli konumlarını boş bir
arka plan üzerinde yine de gösterebilir.

#### Aracınızın altındaki çizgi

**Teorik çizgi** ile kendinizi haritada aramadan çizgiyi izleyebilirsiniz.
Aracınız sabit durur, pist ise ona doğru gelir ve döner. Üzerinde analiz
haritasındaki çizgi bulunur. Katman, tanınan bir pist ve InSim konum verisi
gerektirir.

- Çizgi aracın altından geçmiyorsa çizginin bulunduğu taraftaki ikaz lambası
  yanar. Çizgiye dönmek için yanan lambaya doğru ilerleyin.
- Büyük sayı, bu turun çizgi üzerinde sürdüğünüz kısmıdır. Altındaki küçük sayı
  önceki tura aittir. LFS araçların genişliğini bildirmediği için hesap tüm
  araçlarda 1,8 m kullanır.
- Damalı bant bitiş çizgisidir. Açık gri çizgiler, haritalardaki gibi her
  sektörün sonunu işaretler.
- Pit yolu, pit güzergâhı bilinen 83 pist düzeninde pistin yanında daha koyu gri
  renkte görünür. Siz oradayken lamba sönük kalır ve mesafe sayılmaz.
- Önünüzde daha fazla veya daha az pist görmek için büyütece tıklayın. Ardından
  fare tekerleği ile − ve + düğmeleri haritadaki gibi çalışır ve Studio mesafeyi
  hatırlar.

### 10.9. Reji

Studio’nun çalıştığı bilgisayarda canlı bir LFS seansına seyirci olarak
katılın veya LFS’de çok oyunculu bir tekrar (`.mpr`) açın.
[Yerel InSim’i etkinleştirin](#22-lfs-içinde-insim) (`127.0.0.1`), varsa
çalışan kaydı durdurun ve **Overlay** sekmesinde **Reji** kutusunu
işaretleyin. Studio, oyun dosyalarını okumadan ve tarayıcı açmadan doğrudan
LFS’ye bağlanır. Paneli başlığından tutup sürükleyin. Panel, sürüş katmanları
kilitliyken de tıklanabilir kalır.

Kamera kontrolleri kullanılamıyorsa seyirci olduğunuzu veya çok oyunculu bir
tekrar oynattığınızı kontrol edin. Serbest görünümden çıkın (Shift+U), oyun
içi iletişim kutularını kapatın, seansı devam ettirin ve InSim’in pilotları
onaylamasını bekleyin.

[Gözlemci sayfasında](#121-sayfayı-açma) pilot kartları ve
**Haritada takip et** seçeneği, **Reji** panelinden bağımsız çalışır. Aynı
pilotu veya farklı pilotları seçebilirsiniz. LFS kamerasının kontrolünü
paylaşmak için [yerel ağ operatör bağlantısını](#kamera-kontrolünü-paylaşma)
kullanın veya Studio’da
[konuğa kamera izni](#sayfayı-internet-üzerinden-paylaşma) verin.

#### Görünümler ve çekimler

- Yüzen panel varsayılan olarak **TV** görünümüyle başlar. Pilotu
  değiştirmeden **TV**, **Kokpit**, **Takip** ve **Havadan** arasında geçiş
  yapın. Pilot değiştirdiğinizde Studio seçtiğiniz görünümü korur.
- LFS görünümlerinin altında **Çekimler**, Studio’ya ait ve araçla birlikte
  giden üç çekim sunar. **Önden** araca önden bakar; takip edenler de karede
  kalır. **Yandan** aracın yanında gider. **Alçak** onu zemine yakın izler.
  LFS’in serbest görünümünü kullanırlar; Studio onu aracın her konumuyla,
  saniyede on kez yeniden yerleştirir: görüntünün üzerine hiçbir şey
  çizilmez. Bir LFS görünümü çekimi bitirir. Oyunda ESC bitirmez: LFS,
  kamerası hareket ettirilirken bu tuşu yok sayar. **Otomatik** modu başka
  bir pilota geçerken çekimi korur. LFS son çekimin görüş alanını kendi
  serbest görünümü (SHIFT+U) için saklar.
- Sıranın dördüncüsü **Pist kenarı** araçla gitmez: pistin yanında, yaklaşık
  altı metre yüksekte duran kameralardır. Her biri araçla birlikte döner ve
  araç uzaklaştıkça yakınlaştırır; tur boyunca sıradaki kamera görevi
  devralır. Studio yerlerini pistin çizgisinden hesaplar: yaklaşık her 275
  m’de bir ve virajların dışında. Bu yüzden açık konfigürasyonlarda
  bulunmazlar. Studio pistin kenarında ne olduğunu bilemez: ara sıra bir
  kameranın önünde tel örgü, duvar veya ağaç olur. Bunlardan biri
  yayındayken **Bu kamerayı atla** o pistte artık onu kullanmaz ve bölümünü
  komşuları kapatır; **Tümünü geri al** atladıklarınızı geri getirir. Studio
  bunu her pist için hatırlar.

#### LFS paneli

- **LFS paneli** seçimi görüntüyü herkes için değiştirir. **Lastikler** F9
  panelini, **Hasar** ise F10 panelini ekranda tutar. **Dönüşümlü** seçeneği
  lastikleri 12 saniye, hasarı 6 saniye gösterir. **Kapalı** bu panelleri
  kapatır. Panel değiştirmek **Otomatik** modunu ve geçerli pilotu korur.
  Pedal göstergesi, LFS’yi başlatmadan önce seçtiğiniz ayrı bir ayardır.

#### Pilotu seçme

- Bir pilot seçin veya **Lider** düğmesine tıklayın. Görünümü koruyarak
  sıralamada kullanılabilir bir sonraki sıraya geçmek için
  ↑ **Öndeki pilot** veya ↓ **Arkadaki pilot** düğmesini kullanın. Bu
  düğmeler, pistte fiziksel olarak başka bir araç daha yakın olsa bile
  yarıştaki sıralamayı esas alır.
- **Kamerada** etiketi LFS’nin onayladığı pilotu belirtir.
  **LFS bekleniyor** ise elle yapılan bir değişikliğin beklemede olduğu
  anlamına gelir. LFS değişikliği onaylamazsa panel bunu size bildirir.

#### Uyarılar

- Panel, etkin tüm uyarıları pilotların sırasına göre listeler. Gerekirse
  daha fazla uyarı için listeyi kaydırın. İlgili pilota geçmek için **İzle**
  düğmesine tıklayın. Açık mavi bir mücadeleyi belirtir ve takip eden pilota
  geçmenizi sağlar. Mercan rengi uyarılar bir araca, duvara veya nesneye
  teması belirtir; LFS yaklaşma hızını bildirdiğinde çarpmanın şiddetini de
  gösterir. Turuncu pite girişleri, sarı ise pist uyarılarını belirtir. Pit
  uyarıları en fazla altı saniye, hafif temaslar en fazla üç saniye, diğer
  olaylar ve pist uyarıları ise en fazla beş saniye sürer. Durum sona ererse
  daha erken kaybolurlar.
- Antrenmanda ve sıralama turlarında, bir pilot son ara zamanda kişisel en
  iyisinden daha hızlıysa bir uyarı gösterilir. Sıralama turlarında bu ara
  zaman, geçici pole temposuyla da karşılaştırılır.

#### Otomatik

- **Otomatik** modu, bu paneli açtığınızda veya Studio’dan seyirci videosu
  paylaştığınızda başlar. Yalnızca zamanlamayı açmak kamerayı değiştirmez.
  Otomatik mod seçtiğiniz görünümü korur ve her çekimi pistteki aksiyona
  göre uyarlar. Starta, bitişe, birbirine yakın gruplara ve farkı kapatan
  pilotlara öncelik verir. Bir sollamanın ardından çekimi kısa bir süre
  koruyabilir. Antrenmanda kişisel en iyisini yapma yolundaki pilotları
  takip eder. Sıralama turlarında, özellikle son sektörde, pole
  getirebilecek turlara öncelik verir. Sert çarpmalar önceliklidir. Hafif
  temaslar için **İzle** düğmesine tıklayın. Daha sakin anlarda Otomatik mod
  pistteki pilotlar arasında geçiş yapabilir. Pilotu veya görünümü elle
  değiştirmek **Otomatik** modunu kapatır. Yarış yeniden başlatılırsa
  **Otomatik** açık kalır.
- **Otomatik** modu, ekrandaki aracı neden gösterdiğini uyarıların altında
  söyler: bir mücadele, iyileşen bir tur, bir temas, lider. Bir mücadele
  sürdükçe onu altışar saniyelik sıralarla seçtiğiniz görünümden ve bir
  başkasından gösterir: önce arkadaki aracın **Alçak** çekimi (rakibi karede
  önünde), sonra kokpiti. Bir yarışın startı, liderin **Önden** çekimiyle,
  grup arkasında görülür. Mücadele veya start bitince görünümünüze döner.
  Seçtiğiniz görünüm çekimlerden biriyse **Otomatik** modu onu korur.

#### Tekrarlar ve kaplamalar

Çok oyunculu bir tekrarda Gözlemci *Tekrar* veya *Duraklatıldı* ifadesini
gösterir. Duraklatmak, araç konumlarını haritada tutar ve **Otomatik** modunu
durdurur. Geri sarmak, zamanlama referanslarını ve seçimleri temizler. Studio
zamanlamayı o noktadan itibaren yeniden oluştururken pilotları yeniden seçin.

Eksik kaplamaları istemek için LFS’de tekrarı duraklatın ve masaüstü
panelindeki **Kaplamalar…** düğmesine tıklayın. Onayladığınızda LFS giriş
ekranına döner ve aynı tekrarı duraklatma noktasında yeniden yükler.
Zamanlama ve seçimler sıfırlanabilir. Onaylamadan önce LFS ayarlarınızı
kontrol edin. Yüksek çözünürlüklü kaplamalar LFS kredisi harcayabilir.
Kaplamalar mevcut olmasa bile LFS isteği aldığını bildirebilir.

[Bölümlere dön](#bölümler)

## 11. VR yansıtması

Windows’ta VR başlığınızı bağlayın, SteamVR’ı başlatın ve
**Overlay → Ekran ve VR → SteamVR’a yansıt** kutusunu işaretleyin. Windows
kurulum programı OpenVR’ı içerir. Studio’yu kaynak koddan çalıştırıyorsanız
`vr` ek paketini kurun. Görünür paneller VR başlığında belirir. Bir katmanın
işaretini kaldırmak onu her iki yerde de gizler.

### 11.1. Panelleri koltuğunuza göre hizalama

Studio, SteamVR’daki oturma konumu başlangıç noktasını esas alır. Yansıtma
açıkken tüm panelleri birlikte ayarlamak için **Buraya sabitle (3 s)**
düğmesine tıklayın. Sürüş konumunuza yerleşmek ve başınızı düz tutarak tam
karşıya bakmak için üç saniyeniz vardır. İptal etmek için geri sayım
sırasında yeniden tıklayın.

Geri sayım bittiğinde Studio, VR başlığınızın konumunu ve yatay yönünü
SteamVR’ın ayakta kullanım uzayında bir kez okur. Bu referans, siz
yansıtmayı kapatana veya yeni bir sabitleme noktası belirleyene kadar sabit
kalır. Başınızı çevirdiğinizde paneller yerinde kalır. LFS’deki sanal
gösterge paneliyle hiçbir bağlantıları yoktur. Görüşünüzü yeniden
ortaladıktan veya kokpit değiştirdikten sonra hizalamayı tekrarlayın.

### 11.2. Bir katmanı konumlandırma

**Ekran ve VR** bölümündeki listeden bir katman seçin veya katmanın kendi
üzerindeki **VR konumunu ayarla…** düğmesini kullanın. Şemadaki işaretçiyi
sürükleyin veya hassas ayar için kontrolleri kullanın.

- **Mesafe** ayarı, referans konumdaki gözlerinizden panelin merkezine kadar
  olan düz çizgi mesafesini 40 ile 400 cm arasında belirler. Öne veya arkaya
  eğilmek panele olan gerçek mesafenizi değiştirir.
- **Yatay** ayarı −75° ile +75° arasında değişir. Pozitif değerler paneli
  sağa taşır.
- **Dikey** ayarı −60° ile +60° arasında değişir. Pozitif değerler paneli
  yukarı taşır.
- **Genişlik** ayarı, panel genişliğini 5 ile 120 cm arasında belirler.

Studio, SteamVR kapalıyken bile her katmanı otomatik olarak kaydeder.
**Katmanı sıfırla** düğmesi yalnızca o katmanın VR konumunu ve genişliğini
geri yükler. Masaüstü düzeni ayrı kalır. VR arka planları, monitör
ayarınızdan bağımsız olarak %90 opaklık kullanır.

### 11.3. Bağlantıyı kontrol etme

- Onay kutusunun altındaki metin bağlantı durumunu, hangi VR başlığının bağlı
  olduğunu ve SteamVR’ın LFS’yi gösterip göstermediğini belirtir.
- Hizalama sırasında VR başlığı takibi başarısız olursa Studio önceki
  referansı korur. Takip yeniden başladığında tekrar deneyin.
- SteamVR kullanılamıyorsa kutunun işareti kendiliğinden kalkar ve bir mesaj
  nedenini açıklar. SteamVR’ı kapatırsanız yeniden başlattıktan sonra kutuyu
  tekrar işaretleyin.

VR başlığında **VERİ YOK** yazısı görünüyorsa bir kaydın çalıştığını ve
LFS’den veri aldığını kontrol edin.

[Bölümlere dön](#bölümler)

## 12. Gözlemci sekmesi

Antrenmanı, sıralama turlarını veya yarışı bir tarayıcıdan takip etmek için
**Gözlemci** sekmesini kullanın. Her tarayıcının kendi pilot kartları ve
haritası vardır. Yayını izleyen herkes aynı LFS kamerasını görür.

| Görev | Nereden başlamalı | Gerekenler |
| --- | --- | --- |
| Canlı bir seansı veya çok oyunculu bir tekrarı takip etmek | [Seyirci](#seyirci) | InSim. Bu bilgisayarda herkese açık zamanlama için kayıt, video veya kod gerekmez. |
| Yerel pilotun telemetrisini görmek | [Yarış mühendisi](#yarış-mühendisi) | Pilotun bilgisayarında kaydı başlatın. Pilot, canlı bir seansta direksiyon başında olmalıdır. Yalnızca overlay modu da yeterlidir. |
| Aynı ağdaki bir telefondan izlemek | [Sayfayı paylaşma](#sayfayı-paylaşma) · [Canlı video paylaşma](#canlı-video-paylaşma) | Yerel ağ adresini telefonda açın. Video için Studio’da gösterilen kodu telefondaki oynatıcıya girin. Kod beş dakika geçerlidir. |
| Ağınızın dışındaki bir konuğu davet etmek | [Sayfayı internet üzerinden paylaşma](#sayfayı-internet-üzerinden-paylaşma) | Konuk kendi tarayıcısından erişim ister. Ev sahibi, konuğun kodunu iki dakika içinde Studio’ya girer. Her tarayıcıyı ayrı ayrı yetkilendirin. |
| Herkesin gördüğü görüntüyü seçmek | [Kamera kontrolünü paylaşma](#kamera-kontrolünü-paylaşma) | **Seyirci** modunda **Tarayıcıda aç** düğmesine tıkladığınızda bu bilgisayar izin almış olur. Diğer cihazlara izni siz verirsiniz. Haritada bir pilot seçmek yalnızca sizin haritanızı değiştirir. |
| Bir pit stop hazırlamak | [Sonraki pit stop (F12)](#sonraki-pit-stop-f12) | Pilot bu izni ayrıca verir. Talimatı göndermeden önce inceleyin. Pite ne zaman girileceğine pilot karar verir. |
| Bir yarışı grafikleriyle yayınlama | [Monitör, Reji ve grafikler](#1210-monitör-reji-ve-grafikler) | **Seyirci** modu ve oyunun videosu. |
| Pilotunuzun turlarını inceleme | [Seansın turları](#126-seansın-turları) | **Yarış mühendisi** modu. İnternet üzerinden pilotun izni. |

Normal yerel ağ bağlantısı salt okunurdur. İnternet üzerinden bağlanan konuklar
salt okunur erişimle başlar. Video her iki modda da isteğe bağlıdır.

### 12.1. Sayfayı açma

Studio’da **Gözlem modu** bölümü, **Yarış mühendisi** modunu etkinleştirmek
için gerekenleri gösterir. **Tarayıcı erişimi** altında, **Seyirci** modunda
kamera kontrolü veya **Yarış mühendisi** modunda pit talimatları için
**Yerel izinler** bölümünü kullanın. İnternet üzerinden bağlanan konuklar
için izinleri her cihaza ayrı ayrı verin. İlk konuğun iznini bağlantıyı
oluşturmadan önce işaretleyebilirsiniz. Studio,
**Gözlemci sayfasını etkinleştir** seçimini yeniden başlatmadan sonra da
hatırlar.

#### Windows’ta seyirci olarak başlatma

1. Kaydı durdurun ve LFS’yi kapatın. **LFS’yi yapılandır… → Kayıt ayarları…**
   içinde **InSim ana bilgisayarı** alanını bu bilgisayar (`127.0.0.1`) olarak
   ayarlayın.
2. Oyun bilgisayarında, Studio’da **Gözlemci** → **Seyirci** seçeneğini
   belirleyin. Sekmenin alt kısmındaki **LFS başlatma seçenekleri** bölümünde
   iki seçeneği de gözden geçirin ve **LFS’yi seyirci olarak başlat** düğmesine
   tıklayın. İlk seferde bu bilgisayardaki `LFS.exe` dosyasını seçin. Studio bu
   yolu hatırlar. Daha sonra değiştirmek için **LFS.exe dosyasını seç** düğmesine
   tıklayın. Tarayıcıda başlatma kontrolü yoktur.
3. Studio, LFS’yi **Kayıt ayarları…** içindeki InSim portuyla başlatır
   (örneğin `/insim=29999`). Sohbet komutunu atlayabilirsiniz. LFS’de bir seansa
   seyirci olarak katılın veya çok oyunculu bir tekrar açın. Seansı siz
   seçersiniz. Kayıt ve video ayrı kontroller olarak kalır.

Zamanlama için yalnızca InSim gerekir. OutSim veya OutGauge ayarlarını yapmadan
seyirci olarak izleyebilirsiniz.

Her iki kutu da başlangıçta işaretlidir. Studio her seçimi hatırlar.

- **LFS’de pedalları göster** seçeneği, LFS’nin `Screen Flags` ayarındaki kendi
  göstergelerini etkinleştirir. Çok oyunculu bir tekrarda bunlar Kokpit ve Takip
  görünümlerinde görünür. TV ve Havadan görünümleri onları gizler.
- **Takip kamerasında aynayı gizle** seçeneği, yalnızca Takip görünümündeki
  sanal aynayı gizler (`Mirror Follow`). Kokpit aynaları değişmez.

`cfg.txt` dosyasını okumadan ve dosyaya yazmadan başlatmak için ikisinin de
işaretini kaldırın. Başlatıcı, seçili bir seçeneği yalnızca değiştirilmesi
gereken tek bir geçerli girdi varsa uygular. Eksik bir dosyayı asla oluşturmaz.
LFS kapandığında başlatıcı, Studio’dan daha önce çıkmış olsanız bile yalnızca
kendi değiştirdiği ayarları geri yükler. Diğer değişiklikleriniz korunur.

Geri yükleme yarıda kesilirse LFS’yi kapatın ve Studio’yu yeniden açın. Kurtarma
işlemi, önceki bir sürümden kalıp bekleyen bir `OutGauge Mode` geri yüklemesini
de tamamlayabilir, ancak yalnızca değer hâlâ 2 ise. Kurtarma işlemi LFS’yi asla
başlatmaz. İşlem bittiğinde başlatma düğmesine yeniden tıklayın.

#### Seyirci

1. [Seyirci olarak başlatma](#windowsta-seyirci-olarak-başlatma) özelliğini kullanın
   veya LFS’yi kendiniz açıp [InSim’i etkinleştirin](#22-lfs-içinde-insim). Bu
   bilgisayarda bir seansa katılın veya çok oyunculu bir tekrar açın.
2. Studio’nun **Gözlemci** sekmesinde **Gözlemci sayfasını etkinleştir** kutusunu
   işaretleyin veya **Seyirci** seçeneğine tıklayın. Siz sürüyor olsanız bile
   sayfa yalnızca herkese açık verilerle başlar. Seyirci daveti yalnızca herkese
   açık zamanlama verilerini paylaşır.
3. Sayfa **Kullanılabilir** durumundayken **Tarayıcıda aç** düğmesine
   tıklayın. Sıralamayı, haritayı, ara zamanları ve **Eylemler** günlüğünü
   takip edebilirsiniz. Kayıt durdurulmuşsa sayfada **Reji** paneli kullanıma
   hazırdır ve kamerayı da seçebilirsiniz. Bir pilotu
   [kartında takip etmek](#125-pilot-takibi) için pilota sağ tıklayın.

Studio, varsa canlı bir InSim kaydının herkese açık verilerini kullanır. Yoksa
CSV kaydetmeden doğrudan InSim üzerinden bağlanır. LFS kamerasının gösterdiği
araç, sıradan bir araç olarak görünür. Kamera değiştirmek kartları ve harita
hedefini değiştirmez. Yarışın ortasında katılırsanız kalkış sıralaması
bilinmeyebilir. Tempo ve geçmiş, Studio turları ve olayları aldıkça oluşur.

#### Yarış mühendisi

1. Telemetrinizi paylaşmak için
   [OutSim ve OutGauge ayarlarını yapılandırın](#21-outsim-ve-outgauge). Bu
   bilgisayarda canlı bir seansta sürün ve **● KAYIT** düğmesine basın.
   **Yalnızca overlay (CSV kaydı yok)** seçeneği de yeterlidir.
2. Studio, kaydın yerel insan pilottan veri aldığını doğruladığında **Gözlemci**
   sekmesinde **Yarış mühendisi** modunu seçin. Bu seçenek seyirciler, yapay
   zekâ araçları ve tekrarlar için ya da LFS kamerası uzaktaki bir pilotu takip
   ederken kullanılamaz.
3. Pilotun telemetrisini [isteğe bağlı videoyla](#lfsnin-çalıştığı-bilgisayarda-yayın)
   birlikte görmek için tarayıcıda **Pilot** sekmesini açın. Video
   başlangıçta kapalıdır. Videoyu
   [başka tek bir cihazla paylaşabilirsiniz](#canlı-video-paylaşma).

Kaydı durdurmadan telemetrinizi paylaşmayı bırakmak için **Seyirci** modunu
seçin. İnternet daveti yoksa Studio; doğrulanmış verileri kaybederse, pilot veya
seans değişirse, sayfayı devre dışı bırakırsanız ya da Studio’yu yeniden
başlatırsanız **Seyirci** moduna döner. Paylaşımı sürdürmek için
**Yarış mühendisi** modunu yeniden seçin. Mühendisinizin yarışlar arasında
bağlı kalması için [Sayfayı internet üzerinden paylaşma](#sayfayı-internet-üzerinden-paylaşma)
bölümündeki yöntemi kullanın.

### 12.2. Seansı takip etme

**Kullanılabilir** ifadesi, sayfanın açılabileceği anlamına gelir. Seyirci
modunda **InSim bekleniyor** ifadesi, Studio’nun bağlanmaya çalıştığını
gösterir. **InSim bağlı** ifadesi, Studio’nun pilotların piste çıkmasını
beklediği anlamına gelir. Kayıt sürerken **Seans bekleniyor…** ifadesi, seans
verilerinin henüz ulaşmadığını gösterir. Sinyal kesilirse
**Veriler duraklatıldı** ifadesi, tarayıcının son sıralamayı ekranda tuttuğunu
ve güncellemeler yeniden başlayana kadar canlı uyarıları gizlediğini belirtir.
Pilot doğrulaması kaybolursa uzaktaki mühendisin gördüğü özel değerler
temizlenir. Pilot değişimi sırasında herkese açık zamanlama kullanılabilir
kalır.

Bu sözcükler Studio’daki sekmeye aittir. Sayfanın, başlığında kendi
sözcükleri vardır: **canlı**, **Tekrar**, **Duraklatıldı**, **Monitör**
videosunda geriye baktığınız sürece **Gecikmeli**, pilot değişimi sırasında
**Pilot değişimi · Herkese açık zamanlama** ve ilk veriler gelene kadar
**Seans bekleniyor…**. Studio’dan dört saniye yanıt gelmezse
**Uygulamadan sinyal gelmiyor** yazar.

Tarayıcı, güncellemeleri her 100 ms’de bir (10 Hz) kontrol eder. Yarış
sıralaması, sıra değişiklikleri, yarıştaki farklar (saniyenin onda birine
kadar), hız, vites, pilot girdileri, en iyi turla karşılaştırma, tur
kronometresi, lastik sıcaklıkları, bayraklar ve uyarılar canlı kalır. Haritalar
ve **Pilot** görünümündeki göstergeler, güncellemeler düzensiz gelse bile
aralarında akıcı biçimde, genellikle saniyede 60 kareyle hareket eder.
Gördüğünüz görüntü bir saniyeden kısa bir gecikmeyle gelir. Bunun için Studio’ya
ek istek gönderilmez.

Eğilimler, yakıt ve **Performans** bölümündeki fark, ilk kez elde edildiklerinde
görünür. Ardından o araç bir sonraki ara zamana veya bitiş çizgisine ulaşana
kadar sabit kalır. Ara zamanı olmayan pistlerde her turda bir kez güncellenir.
Rakibin veya durumun değişmesi, pite giriş ya da yakıt ikmali, etkilenen
değerleri hemen yeniler.

Sekmede **Sıra** alanı, gözlemlenen pilotun sıralamadaki yerini ve yarışta
liderle farkını gösterir. **Tur** alanı, pilotun turunu liderin turundan ayrı
gösterir; pilot pitteyse veya yarışı bitirdiyse bunu da belirtir.
**Son tur** değeri, pilotun kişisel en iyisiyle karşılaştırılır.
**En iyi tur** değeri ise seansın en hızlı turuyla karşılaştırılır.

**Seans** herkes için aynı sayfadır. **Yarış mühendisi** modu buna iki
görünüm daha ekler: **Pilot** ve **Turlar**. Görünüm değiştirdiğinizde
seçiminiz ve haritada takip ettiğiniz araç korunur.

| Görünüm | Yapabilecekleriniz |
| --- | --- |
| **Seans** | Sıralamayı, işaretlediğiniz pilotları, videoyu, haritayı ve **Eylemler** panelini tek bir sayfada takip edin. İki modda da aynıdır. |
| **Pilot** | Yalnızca **Yarış mühendisi** modunda. [Telemetrinizi](#123-gözlemlenen-pilot-paneli), çevrenizdeki araçları ve takip ettiğiniz pilotları ayrıntılı olarak izleyin. Masaüstünde harita ve **Eylemler** paneli yan tarafta yer alır. |
| **Turlar** | Yalnızca **Yarış mühendisi** modunda. [Seansın turlarını](#126-seansın-turları) her biri biter bitmez gözden geçirin ve ikisini haritada, grafiklerde ve viraj viraj karşılaştırın. |
| **Harita** | Yalnızca telefonlarda ve aynı anda tek bir şey gösteren diğer dar ekranlarda. Pisti ve [Eylemler](#olay-günlüğünü-okuma) panelini bir araya getirir. |

Sayfa başlığındaki dört köşe simgeli düğme, Gözlemci’nin tamamını tam ekrana
alır. Çıkmak için düğmeye yeniden basın. Bu düğme, tarayıcı bir sayfanın tam
ekran olmasını destekliyorsa görünür. Oynatıcının düğmesi ise yalnızca videoyu
büyütür.

**Seans** görünümünde, işaretlediğiniz pilotların
[kartları](#125-pilot-takibi) sıralamanın altında yer alır. Masaüstünde
harita başlığındaki **Büyüt** düğmesi sayfanın büyük bölümünü piste ayırır,
**Geri** düğmesi önceki görünüme döndürür. **Sıralama** paneli dar olduğunda,
tüm zamanlama sütunlarını göstermek için sütunlar düğmesini kullanın. Adlar
yerinde kalırken yana doğru kaydırın; kompakt görünüme dönmek için düğmeye
yeniden basın.

Telefonda her görünümde tek bir işe odaklanın. Pist ve **Eylemler** paneli
için **Harita** görünümünü açın, ardından sıralama için **Seans**
görünümüne dönün.

| Tarayıcıda | Gösterdiği bilgiler |
| --- | --- |
| Sayfa başlığı | Pist, seans türü, liderin turu, toplam biliniyorsa ilerleme, en hızlı tur ve bu turu atan pilot. LFS yavaş veya duran bir araç için uyarı verdiğinde sarı ikaz lambası yanar ve yanında ilgili pilotların adları görünür. Yarış kazanıldığında damalı bayrak belirir. Studio’nun menü çubuğundaki görseli de taşır ([Kişiselleştirme](#143-kişiselleştirme)). |
| **Sıralama** | Yarışta araçlar; liderle fark, öndeki araçla aralık, tur zamanları ve pit stoplarla birlikte sıraya göre listelenir. Antrenman ve sıralama turlarında araçlar en iyi tura göre listelenir. |
| **Gözlemlenen pilot** | Sıra, tur, farklar ve aracın [göstergeleri](#123-gözlemlenen-pilot-paneli). İki yarım kadran, pilotu kayıttaki en iyi turunun aynı noktasıyla karşılaştırır. |
| **Pist** | Numarasız oklar her aracın baktığı yönü gösterir. **P** harfi pit yolundaki araçları belirtir. Haritanın yanındaki açıklama, kullanılan her rengi adlandırır. |

#### Haritayı okuma

- Her iki modda da seçili bir pilotun oku, kartıyla aynı renktedir.
  A elektrik mavisi, B fuşya, C camgöbeği, D ise lila rengindedir.
  **Yarış mühendisi** modunda bir kart kendi aracınızı asla renklendirmez.
  Pilotun olağan rengini geri getirmek için kartı boşaltın. Atamalar overlay
  haritasını değiştirmez.
- Geri kalan pilotlar için yarışın ilk üç sırası her iki modda da altın,
  gümüş ve bronz rengindedir. **Yarış mühendisi** modunda kendi aracınız
  podyumda da yeşil kalır. **Seyirci**
  modu diğerlerini beyaz gösterir. Antrenman ve sıralama turlarında ilk üçü,
  zamanlı turu olan pilotlar arasından belirler. **Yarış mühendisi** modu ise
  diğerleri için [overlay renklerini](#108-canlı-harita-ve-renkler) kullanır.
- Yarışlarda Gözlemci’nin iki modu da sıralamadaki farkın aynısını kullanır.
  Liderin en az bir tam tur gerisindeki araç içi boş bir okla, yön bilgisi
  yoksa içi boş bir kareyle gösterilir. İşaretçi rengini, pit yolundaki
  **P** harfini ve varsa beyaz halesini korur.
- Gri bir kılavuz çizgi, 83 pist düzeninde pit güzergâhını gösterir; bunların
  içinde iki ayrı yolu olan 16 düzen de vardır. Çizginin uç noktaları hız
  sınırı bölgesini göstermez. **P** harfi, pit geçiş cezası dahil, pit
  girişinden pit çıkışına kadar aracın yanında görünür. Araç doğrudan garaja
  geçerse geri dönene kadar haritadan kaldırılır. Küçük bir kare, yön
  bilgisinin olmadığı anlamına gelir.

#### Sıralamayı okuma

- Mor bir sıra numarası, en iyi zaman gizli olsa bile yarışın en hızlı
  turunu, pole pozisyonunu veya antrenmanın en iyi turunu belirtir. Sıralama
  turlarında eşitlik olursa pole pozisyonunu yalnızca sıralamadaki ilk pilot
  alır. Son tur; seans rekoruysa mor, kişisel en iyiyse yeşil, daha yavaş bir
  tursa kırmızıdır. Sıralama, pilot kartları ve masaüstündeki
  **Seans bilgisi** overlay katmanı aynı renkleri kullanır.
- Sıra numarasının yanındaki ince çizgi, son ara zamana kadar geçen süreyi
  pilotun tamamladığı en iyi turdaki aynı noktayla karşılaştırır. Yeşil,
  pilotun önde; kırmızı ise geride olduğu anlamına gelir. Karşılaştırılabilir
  bir ara zaman yoksa veya süreler eşitse çizgi görünmez.
- Gözlemci’nin yarış sıralamasında liderle farkın veya öndeki araçla aralığın
  rengi, son iki resmi zamanlama çizgisini karşılaştırır. Yeşil azaldığını,
  kırmızı arttığını gösterir. Bunun için rakibin iki çizgide de aynı olması
  gerekir.
- Sıralamada yeşil ok sıra kazanıldığını, kırmızı ok ise sıra kaybedildiğini
  gösterir. Oklar yaklaşık 12 s boyunca görünür kalır. Yarışta sıra
  numarasının yanındaki artı veya eksi işaretli sayı, starttan bu yana net
  değişimi gösterir. Örneğin P5’in yanındaki `+3`, pilotun yarışa sekizinci
  sırada başladığı anlamına gelir. Bunun için araçlar hareket etmeden önce
  eksiksiz bir kalkış sıralamasının kaydedilmiş olması gerekir.
- **Sıralama** paneli, A–D kartları ve **Pilot** başlığı aynı uyarıları
  gösterir. Yalnızca etkin cezaları ve yarış dışı kalmayı belirten gri bir
  çarpıyı görürsünüz. Sıralamada A–D etiketleri ve harita takip göstergesi,
  seçtiğiniz araçları belirtir. **Pit** sütunu pit stop sayısını gösterir.
- `DT` pit geçiş cezası, `SG` dur-kalk cezası, `+30 s` veya `+45 s` ise zaman
  cezası anlamına gelir. LFS cezayı kaldırdığında etiket kaybolur. Studio,
  cezayı kendisi uygulamadan LFS’nin bildirdiği sıralamayı korur.
- Bayraklar, pit giriş ve çıkışları, onarımlar, pist olayları ve pilot
  değişimleri için [Eylemler](#olay-günlüğünü-okuma) paneline bakın.
  **Pilot** görünümündeki araç şeması
  [gösterge paneli ışıklarınızı](#123-gözlemlenen-pilot-paneli) gösterir.
- [Sektör zamanları](#124-sektörleri-canlı-karşılaştırma) her InSim ara
  zamanında ve bitiş çizgisinde güncellenir. Mor, seansın en iyi sektörünü
  belirtir. Yeşil, kişisel en iyi sektör veya pilotun en iyi turundakinden
  daha hızlı bir sektör anlamına gelir. Kırmızı, o turdakinden daha yavaş bir
  sektör anlamına gelir. Renkler tur bitene kadar geçicidir. Önceki
  sektörler, yenileriyle değiştirilene kadar soluk kalır. İki ara zaman
  çizgisi üç sektör oluşturur. Ara zaman çizgisi yoksa, dar ekranlarda olduğu
  gibi, tabloda bu sütunlar yer almaz. Bir pilotun sektörlerini kartında
  görmek için pilotu işaretleyin.

#### Pistteki aksiyonu bulma

- Yarışlarda **Sıralama** panelindeki küçük farklara bakın. **Aralık**
  sütununun rengi, takip eden pilotun zaman kazandığını mı yoksa kaybettiğini
  mi gösterir. **Seyirci** modunda [reji paneli](#109-reji) de mücadeleleri
  listeler. Art arda sıralardaki iki pilot arasındaki fark en az iki saniye
  boyunca bir saniyeyi aşmazsa bu bir mücadele sayılır.
- Antrenman ve sıralama turlarında **İyileşen turlar** şeridi, son ara zamana
  kadar geçen süreyi pilotun tamamladığı en iyi turdaki aynı noktayla
  karşılaştırır. Sıralama turlarında öncelik, o ara zamanda geçici pole
  turunun önünde olan pilotlara verilir. Sıralamanın üzerindeki şerit en fazla
  üç pilot gösterir. Şeridi daraltmak için başlığına tıklayın.

#### Olay günlüğünü okuma

Haritanın altındaki veya [Monitör](#monitör) görünümünde videonun altındaki
**Eylemler** panelini kaydırarak inceleyin. Her satır, Gözlemci’ye ulaşan,
doğrulanmış ve herkese açık tek bir olayı gösterir. En yenisi en üstte yer
alır. Studio bellekte en fazla 40 giriş tutar. Tarayıcı, değişiklikleri
harita görünür olduğunda veya yayın için olay günlüğü gerektiğinde alır. Ara
zamanları ve sıradan tur zamanlarını gizleyip kişisel en iyileri, seans
rekorlarını ve uyarıları görünür tutmak için **Yalnızca öne çıkanlar**
seçeneğini etkinleştirin.

Gözlemci ile seans, trafik ve kamera overlay katmanları, LFS’nin sağladığı ad
renklerini ve simgelerini gösterir. Günlükteki her giriş, pilot adını sonradan
değiştirse veya bağlantısı kesilse bile o anda kullanılan adı korur. Ad
renklerinin harita işaretçileri üzerinde bir etkisi yoktur.

- Kişisel en iyilere, yarışın veya antrenmanın en hızlı turuna ve sıralama
  turlarındaki geçici pole pozisyonuna bakın. Üç seans türünde de ara zamanlar
  ve zamanlı turlar gösterilir. Yarışlarda ayrıca lider değişiklikleri, yarış
  dışı kalmalar ve yarışı bitirenler gösterilir. Bitiş sırası geçicidir ve
  yalnızca sıralama netleştiğinde görünür.
- Pit girişini ve çıkışını, pit stop numarasını, süren veya tamamlanan
  onarımları takip edin. Onarım girişleri, biliniyorsa etkilenen bölgeleri
  listeler.
- Doğrulanmış bir pilot değişimi, aracı bırakan ve devralan pilotları ve
  biliniyorsa turu gösterir. Ad değişikliği tek başına asla pilot değişimi
  sayılmaz.
- Pist olayları; pist dışına çıkan araçları, duvar temaslarını, araç
  temaslarını ve nesnelere çarpmaları kapsar. Araç ve nesne çarpmalarında
  günlük, şiddeti ve km/h cinsinden yaklaşma hızını gösterebilir.
  Çarpmalar 5 km/h altında hafif, 5 km/h ile 20 km/h arasında orta, 20 km/h
  ve üzerinde sert sayılır. Yaklaşma hızı hasarı ölçmez. Pist dışına çıkma
  bildirimi tek başına kestirmeden gidildiğini doğrulamaz.
- Mavi ve sarı bayraklarda uyarının başlangıcı ve bitişi için ayrı girişler
  bulunur. Cezalar bildirildiklerinde görünür. Bir ceza sonradan kaybolursa
  günlük, neden sona erdiği konusunda çıkarım yapmadan bunu belirtir.

#### Haritada bir aracı takip etme

Bir pilotu bulmak için sıralamadaki satırına, haritadaki okuna, kartına veya
**İyileşen turlar** şeridindeki adına tıklayın ya da dokunun. Satır
vurgulanır ve pilotun okunu beyaz bir hale çevreler. Haritayı
yakınlaştırdıysanız ve araç görüntünün dışındaysa haritanın kenarındaki bir
işaret yönünü gösterir. Vurguyu kaldırmak için aynı pilota yeniden tıklayın
veya <kbd>Esc</kbd> tuşuna basın. Kartlar, harita takibi ve LFS kamerası
değişmez.

Pilot menüsünü açmak için sıralamadaki bir satıra, haritadaki bir oka veya
bir karta sağ tıklayın. Dokunmatik ekranda parmağınızı üzerinde basılı tutun.

- Bir [kart](#125-pilot-takibi) atamak için A ile D arasındaki bir harfle
  birlikte **olarak işaretle** komutunu seçin. Pilot zaten atanmışsa menü, o
  kart için **işaretini kaldır** komutunu sunar ve diğer harfleri devre dışı
  bırakır.
- Nişangâh simgesiyle gösterilen **Haritada takip et** komutu, haritayı o
  aracın üzerinde ortalar. Aracı zaten takip ediyorsanız menü **Tam harita**
  komutunu sunar.
- **LFS’de göster** komutu o pilotu kameraya alır ve görünümü korur. Yalnızca
  [reji izni olan](#kamera-kontrolünü-paylaşma) bir tarayıcıda görünür.

Harita, pistin tamamını göstererek açılır. Altında, %35 opaklıkla,
Studio’nun her LFS ortamı için içerdiği kalibre edilmiş havadan görüntü yer
alır. Bir aracı takip ettiğinizde, kavşaklarda yakındaki asfaltı
görebilmeniz için opaklık %68’e çıkar. Gözlemci yalnızca geçerli ortam için
Studio ile birlikte gelen görüntüyü sunar. Kendi pist görüntüleriniz
bilgisayarınızda kalır.

BL1X gibi açık bir düzenin kendine ait bir pist çizgisi yoktur. Harita bu
durumda ortamındaki yolları gösterecek şekilde açılır ve havadan görüntüyü
araçların altında %68 opaklıkla gösterir; pist kenarları, sektörler ve
viraj numaraları çizilmez. Bu yolların dışına çıkan bir araç haritada
kalır. Layout Square’de (LA) yol yoktur: orada harita, araçları ve
geçtikleri yerleri gösterecek şekilde açılır. **Turlar** haritası aynı
görüntüyü turların altında gösterir.

Kendine ait bir pist çizgisi olmayan bir pistte harita, araçların
nereden geçtiğini öğrenir. Geçtikleri yerde açık renkli bir bant belirir
ve ilk turlarda tamamlanır: böylece açık bir düzenin veya konilerle
kurulan bir parkurun güzergâhı pist haritası olmadan da görünür.
**Pist kenarları** katmanına bağlıdır. Sayfa onu ekrandaki oturum için
saklar, başka hiçbir yerde saklamaz: daha sonra açılan bir sayfa sıfırdan
başlar, yeni bir oturum da yeniden başlar.

Haritanın pistten neleri çizeceğini harita başlığındaki **Katmanlar** ile
seçin. Bunlar
[Analiz haritasının katmanlarıdır](#1312-katmanlar-ve-kalibrasyon):
**Havadan görüntü**, **Pist kenarları**, **Viraj numaraları**,
**Bitiş çizgisi ve sektörler** ve **Teorik çizgi**. Sonuncusu dışındakiler
başlangıçta işaretlidir, pistte bulunmayan bir katman ise gri görünür.
Tarayıcı seçiminizi hatırlar ve sayfadaki bütün haritalar bu seçimi paylaşır.
Görüntü yüklenemezse **Havadan görüntü** işaretini kaldırıp yeniden
işaretleyerek tekrar deneyin.

Harita başlığındaki **Haritada takip et** listesinden herhangi bir pilotu
sırasına ve adına göre seçin. Harita, kuzey yukarıda olacak şekilde o aracı
ortalar. Ara zaman işaretleri görünür kalır. Aynı nişangâh simgesi sıralamada
pilotun adının yanında da görünür. Bu seçim LFS kamerasını değiştirmez.

**Teorik çizgi** yalnızca **Yarış mühendisi** modunda sunulur. Analiz
haritasındaki çizgiyi beyaz kesikli olarak çizer.

Yakınlaştırmak veya uzaklaştırmak için + ve − düğmelerini ya da fare
tekerleğini kullanın. Kaydırmak için sürükleyin; dokunmatik ekranda haritayı
yakınlaştırmak ve taşımak için iki parmağınızı kullanın.
**Yakınlaştırmayı sıfırla** düğmesi veya okların dışındaki bir yere çift
tıklamak, başlangıç görünümünü geri getirir ve aynı pilotu takip etmeyi
sürdürür.

Tek tıklamayla geri dönmek için listeden **Tam harita** öğesini seçin veya
**Tam harita** düğmesini kullanın. Aracın konumu kaybolursa da pistin tamamı
geri gelir. Herhangi bir pilot kartının değiştirilmesi veya kaldırılması
harita hedefini değiştirmez. Her tarayıcı kendi haritasını telemetriden ve
overlay’den bağımsız olarak kontrol eder.

### 12.3. Gözlemlenen pilot paneli

**Yarış mühendisi** modunda, gözlemlenen pilotun telemetrisi, gösterge paneli
ışıkları ve **Son pit stop** bölümü için **Pilot** görünümünü açın. Pilot,
Studio’da pit talimatlarına izin verdiğinde panel başlığının yanında
**Sonraki pit stop** kısayolu belirir. Bu kısayolla
[pit stopu planlayabilirsiniz](#sonraki-pit-stop-f12).

**Gözlemlenen pilot** paneli, başka pilotları işaretlediğinizde değerlerini
ve otomatik sektör referanslarını korur. Tire, bir değerin eksik olduğu
anlamına gelir. Pilot değişimi, iki pilot aynı aracı paylaşsa bile yeni bir
tempo ve lastik geçmişi başlatır.

Bu panel, gözlemlenen aracın gösterge panelidir. Kadranlar, ikaz lambaları ve
ekranlar [overlay’dekilerin](#101-26-katman) aynısıdır. Pilotun orada ayarladığı
ölçekleri ve sınırları kullanırlar. Her araç, haritadaki okun aynısıdır ve aynı
renktedir. Sinyal yokken göstergeler yerinde boş olarak kalır.

Yarışta panelin başlığı, öndeki ve arkadaki araçla aradaki farkı saniye olarak
ve her birinin son turda ne kadar değiştiğini de gösterir. Yeşil, gözlemlenen
pilot için iyi haberdir: öndeki araca yaklaşıyor veya arkadakinden
uzaklaşıyordur. Overlay’in üç ikaz lambası bunların yanında her zaman görünür.
Mavi lamba, gözlemlenen pilota mavi bayrak gösterildiğinde yanar. Sarı lamba,
LFS yavaş veya duran bir araç için uyarı verdiğinde yanar. Turuncu lamba, pit
hız sınırlayıcı açıkken yanar ve araç hız sınırını aştığında yanıp söner.

- **Δ zaman** ve **Δ hız**, overlay’in delta kadranlarıdır. Pilot, pistin aynı
  noktasında kayıttaki en iyi turuyla başa baş olduğunda ibre dik durur. Yeşil
  kazanç, kırmızı kayıp demektir. Zaman canlıdır ve bir bakışta okuyabilmeniz
  için tek ondalık basamakla gösterilir.
- **Performans** bölümü, süren turun kronometresini gösterir. Kişisel delta,
  son ara zamana kadar geçen süreyi en iyi turdaki aynı noktayla karşılaştırır.
  Bitiş çizgisinde ise tamamlanan turu önceki en iyiyle karşılaştırır.
  **3 tur ort.** değeri için pite girmeden art arda tamamlanmış üç zamanlı tur
  gerekir.
  [Canlı sektör zamanları](#124-sektörleri-canlı-karşılaştırma) bunun altında görünür.
- **Pilot girdileri** bölümünde hız göstergesi ve devir saati bulunur. Devir
  saatinin sarı ve kırmızı bölgeleri, pilotun ayarladığı sınıra göredir.
  İkisinin arasında vites ile **Pedallar ve direksiyon** katmanının direksiyonu
  ve pedalları yer alır. Her pedal, OutGauge’den canlı gelen ve üzerinde yazan
  yüzdeye göre dolar. Direksiyon, küçük düzeltmeleri görebilmeniz için ön
  tekerleklerin dört katı döner. Sayı, tekerleklerin derece cinsinden gerçek
  açısıdır; yanındaki ok, döndükleri yönü gösterir. Bu değer için genişletilmiş
  OutSim (`OutSim Opts 1ff`) gerekir. Pilotun elindeki direksiyon simidi farklı
  bir açıyla dönebilir. Bu değerler yalnızca yerel pilotun telemetrisini
  kullanır ve video kapalıyken de çalışır. Tire (—), değer olmadığı anlamına
  gelir. %0 gösteren bir pedal tamamen bırakılmıştır.
- **Tutuş** bölümü, dört lastiği yukarıdan gösterir. Ön lastikler (FL, FR) arka
  lastiklerin (RL, RR) üzerinde yer alır; sol ve sağ, pilotun gördüğü gibidir.
  Bunlar, overlay’in **Tutuş** katmanındaki lastiklerdir. Her lastik tutuş
  kaybettikçe boşalır; kilitlendiğinde, patinaj yaptığında veya kaydığında ise
  tamamen yanar. [Renkler ve simgeler](#105-her-tekerlekteki-tutuşu-okuma)
  aynıdır. Bu sayfada bir simge, son algılamadan sonra yaklaşık bir saniye yanık
  kalır.

  Lastiklerin yanındaki ekran, tutuşlarının turdan tura nasıl değiştiğini
  overlay’in **Tutuş eğilimi** [katmanı](#101-26-katman) gibi gösterir. Kalın
  sarı çizgi, son on tam turun her birinde dört lastiğin ortalamasıdır; ince
  çizgiler ise lastiklerdir. Yanlarındaki sayılar son tura aittir ve
  **Eğilim**, ortalamanın her turda ne kadar değiştiğidir. Tur sayısı, başlığın
  yanında yazar. Lastikler daha az tutuş verdiğinde düzey düşer; pilot onlardan
  daha fazlasını istediğinde de düşer. Bu yüzden onu **Tempo** ile birlikte
  okuyun.

  Lastiklerin arasındaki uyarı ışıkları, pitte bile gözlemlenen aracın OutGauge
  `ShowLights` verisini yansıtır. Turuncu motor simgesi hasar, `!` işaretli
  kırmızı motor simgesi ise ağır hasar anlamına gelir. Yağ basıncı ve akü
  ışıkları kırmızıdır. Düşük yakıt ışığı turuncudur. Birkaç ışık aynı anda
  görünebilir. Adını görmek için imleci herhangi bir simgenin üzerine getirin.
  Ekran okuyucular da etiketleri okuyabilir.

  Işıkların ne zaman söneceğini LFS belirler. Veri eksikse ışıklar kaybolur.
  Pit stop, durmuş bir motor veya kesilen sinyal asla bir onarımı doğrulamaz.
  Gözlemci, diğer araçlardaki hasar hakkında çıkarım yapmaz.
- **Strateji** bölümünde overlay’in iki yakıt ekranı bulunur. Üstteki, depoda
  kalan yakıtı gösterir. Alttaki ise menzili ve yanında
  [ortalama tüketimi](#106-bitişteki-yakıtı-tahmin-etme) gösterir. Tur sayısı
  sabit bir yarışta, liderle aynı turdaki pilotlar için damalı bayrağın yanında
  tur ve depo oranı olarak bir bitiş tahmini de verilir. Örneğin tur başına
  deponun %2’si harcanıyorsa `−0.5` tur, deponun %1’i kadar yakıtın eksik
  kalacağı anlamına gelir. Bitiş tahmini pitte, yarışı bitirdikten sonra veya
  sinyal kesildiğinde kaybolur, **Δ hız** ise tire gösterir.
- **Pist trafiği** bölümü, aynı adlı
  [overlay katmanı](#107-rakipleri-trafikten-ayırt-etme) gibi pistte
  çevrenizdeki araçları gösterir. Satırınız ortada kalır. Öndeki en fazla üç
  araç üstte, arkadaki en fazla üç araç altta, metre cinsinden mesafeleriyle
  yer alır. Tur bindirilmiş araçlar sayılır, pitteki araçlar ise hariç
  tutulur.
- **Yarış çemberi** bölümü, tur boyunca bütün araçları overlay’in aynı adlı
  [katmanı](#107-rakipleri-trafikten-ayırt-etme) gibi gösterir. Bitiş çizgisi
  üsttedir ve araçlar saat yönünde döner; her biri haritadaki okuyla çizilir.
  Pit yolundaki araç daha küçüktür ve pistin iç tarafında yer alır. Bir pit
  stopun pilotu hangi araçların arasına bırakacağını değerlendirmek için
  kullanın. Sayfa hiçbir şey hesaplamaz.
- **Radar** bölümü, aracın burnu yukarı bakacak şekilde gözlemlenen pilotun
  çevresini 360° gösterir. Overlay ile aynı menzili, halkaları, otomatik
  yakınlaştırmayı ve lambaları kullanır: bir taraftan bir araç kırmızı halkaya
  girdiğinde o tarafın kırmızı lambası yanar. Menzil, başlığın yanında yazar.
  Radar, video ve overlay kapalıyken de çalışır. Kartları veya harita hedefini
  değiştirdiğinizde gözlemlenen aracın üzerinde ortalanmış kalır. Bu aracın
  konumu kaybolduğunda boş kalır.
- **Teorik çizgi** bölümü, pisti ve
  [aracın altındaki çizgiyi](#aracınızın-altındaki-çizgi) bitiş çizgisi, her
  sektörün sonu ve pit yoluyla birlikte gösterir. Sayılar, pilotun bu turun ve
  önceki turun ne kadarını çizgi üzerinde sürdüğünü gösterir.
- **Tempo** bölümü, gözlemlenen pilotun son on tam turunu, yarışta ise
  sıralamada önündeki ve arkasındaki araçların turlarını da overlay’in aynı adlı
  [katmanı](#101-26-katman) gibi çizer. Tur sayısı, başlığın yanında yazar.
- **Lastikler** bölümü, son on tam turda her lastiğin içindeki hava
  sıcaklığını sektör sektör çizer. Başlıkta **Sektöre göre hava °C** yazar.
  Her lastik, tekerleğinin **Analiz** bölümündeki rengindedir ve çizgisinin
  yanında şu anki okuma yer alır. Çizimin altında aracın hangi aksının ve
  hangi tarafının daha sıcak olduğunu ve aradaki farkı görürsünüz. Baştaki
  `Ø` işareti, son tam turların (en fazla üç) ortalamalarının
  karşılaştırıldığını belirtir. İlk tam tura kadar ve pit ziyaretinden sonra
  şu anki okumalar karşılaştırılır.

  Hava sıcaklığı bir tur boyunca birkaç derece değişir; bu yüzden her
  sektörün kendi noktası vardır. LFS yalnızca hava sıcaklığını gönderir. Bu
  nedenle Gözlemci, bir lastiğin en iyi aralığında olup olmadığı konusunda
  yorum yapmaz. Sıcaklıklar yalnızca pilot panelinde görünür, pist haritasında
  asla görünmez.
- **Pilot takibi** bölümü, A, B, C veya D olarak işaretlediğiniz pilotlar
  için **Seans** görünümündeki [kartların](#125-pilot-takibi) aynısını
  gösterir. **Pilot** görünümünden çıkmadan bir pilotu işaretlemek için
  haritadaki okuna sağ tıklayın.

### 12.4. Sektörleri canlı karşılaştırma

**Performans** başlığı altındaki **Sektörler (s)** bölümü, her sektörde geçen
süreyi gösterir. Sıralama, pilot kartları ve gözlemlenen pilot paneli her ara
zamanda güncellenir. Üç sektörlü bir pistte ilk ara zaman S1’i güncellerken
S2 ve S3, önceki turun zamanlarını soluk metinle göstermeyi sürdürür. Tire
(—), zamanın olmadığı anlamına gelir. Bitiş çizgisinden geçildiğinde son
sektör doğrulanır ve kısa süreliğine vurgulanır; diğerleri ise soluklaşır.

**Yarış mühendisi** modunda her fark, iki zaman karşılaştırılabilir olur olmaz
görünür. Panel, otomatik referansı sektör zamanınızdan çıkarır. Yeşil negatif
değer süre kazandığınız, kırmızı pozitif değer ise süre kaybettiğiniz anlamına
gelir.

| Seans | Otomatik referans | Karşılaştırma ne zaman kullanılabilir |
| --- | --- | --- |
| Antrenman | **Önceki en iyi** | Her tur, başladığı anda pilotun kayıtlı en iyi turunu kullanır. Soluk zamanlar önceki turun referansını korur. |
| Sıralama turları | **Önceki en iyi** ve P1’in en iyi turu; gözlemlenen pilot liderse P2’nin en iyi turu | Kişisel en iyi için aynı kural geçerlidir. Her referans için o sektörde kaydedilmiş bir zaman gerekir. |
| Yarış | Sıralamadaki **Önde** ve **Arkada** | Her iki araç da aynı numaralı turda aynı sektörü tamamlamış olmalıdır. Her taraf bağımsız olarak güncellenir. |

P5 ve P6’nın ikisinin de turu tamamladığını varsayalım. P5 için
`Arkada · P6` satırı S1’de `−0.292`, S2’de `+0.230` ve S3’te `−0.174`
gösterir. Takip eden pilot S2’de 0,230 s kazanmıştır, ancak gözlemlenen pilot
turun tamamında 0,236 s daha hızlıdır.
Yararlı bir telsiz mesajı şöyle olabilir: “Arkadaki pilot ikinci sektörde onda
iki kazanıyor. Diğer iki sektörde sen daha hızlısın.”

Farkın açılıp açılmadığını kontrol etmek için **Seans** görünümündeki
sıralamada **Aralık** sütununa bakın. Kendi satırınızda yeşil, öndeki araca
yaklaştığınızı, kırmızı ise onun uzaklaştığını gösterir. Alttaki satırda yeşil,
takip eden pilotun size yaklaştığını gösterir.

### 12.5. Pilot takibi

Performanslarını yakından izlemek için en fazla dört pilotu işaretleyin: bir
pilotun [menüsünü](#haritada-bir-aracı-takip-etme) açın ve A ile D
arasındaki bir harfle birlikte **olarak işaretle** komutunu seçin. Her
pilotun yalnızca bir harfi olabilir. Harfi kaldırmak için aynı menüden
**işaretini kaldır** komutunu seçin.

Kartlar iki modda da aynıdır. **Seans** görünümünde sıralamanın
altında, **Monitör** görünümünde görüntünün altında ve **Pilot**
görünümünde yer alır. Bir kartın pilotunu sıralamada ve haritada bulmak için
karta tıklayın.

Her kart pilotun sırasını, adını ve hızını, bulunduğu turu, liderle
arasındaki farkı, öndeki araçla aralığını, son turunu, üç turluk
ortalamasını, en iyi turunu ve tüm sektörlerini gösterir. Zamanlar ve renkler
sıralamadakilerle aynıdır. Uyarılar yalnızca etkin cezalar ve yarış dışı
kalmayı belirten gri çarpıdır.

Antrenman ve sıralama turlarında fark, seansın en iyi turuna göre hesaplanır.
Aralık yerine `Δ S1`, `Δ S2` veya `Δ S3`, o turun ara zamanları mevcutsa
devam eden turu bu noktaya kadar pilotun kendi en iyi turuyla karşılaştırır.

Hız km/h cinsinden gösterilir; LFS bildirdiğinde pitteki hız da buna
dahildir. Duran bir araç `0` gösterir. Tire, yakın zamanda alınmış bir InSim
okuması olmadığı anlamına gelir.

Kartlar, beyaz hale ve harita takibi, pilot değişimi sırasında araçta kalır.
Ad ve renkleri yeni pilota göre güncellenir.
Aracı bırakan ve devralan pilotlar ile biliniyorsa tur için
[Eylemler](#olay-günlüğünü-okuma) paneline bakın.
Aracın yerine gelen başka bir araç, seçimi devralamaz.

**3 tur ort.** değeri, siz sayfayı açmadan önce kaydedilen turları da kapsar.
Gözlemlenen pilot için [pilot panelindeki](#123-gözlemlenen-pilot-paneli) değerle
aynıdır. Diğer pilotlarda başlangıç noktasını, InSim bağlandıktan veya seri
kesintiye uğradıktan sonraki ilk bitiş çizgisi geçişi belirler. Ardından aynı
pilotun pite girmeden art arda üç zamanlı tur tamamlaması gerekir. Ortalama
güvenilir hale gelene kadar tire (—) görünür.

**Yarış mühendisi** modunda yeşil bir nokta, sıralamada gözlemlenen pilotu
belirtir. Bu pilotu önündeki ve arkasındaki araçlarla karşılaştırmak için
[otomatik referansları](#124-sektörleri-canlı-karşılaştırma) kullanın.

### 12.6. Seansın turları

**Yarış mühendisi** modunda **Turlar** görünümünü açarak seansın turlarını
pilot tamamladıkça gözden geçirin ve ikisini karşılaştırın. Görünüm, kaydın
sakladığı tam ve zamanlı turları listeler. Bu nedenle
**Yalnızca overlay (CSV kaydı yok)** seçiliyken boş kalır. Başka bir araç,
başka bir pist veya başka bir pilot listeyi baştan başlatır.

Sayfa turları yalnızca gösterir. Onları kaydetmenin bir yolu yoktur ve
mühendisin cihazında hiçbir şey bırakmaz: sayfa kapatıldığında unutulurlar.
Dosyalar pilotun bilgisayarında kalır.

Bu bilgisayarda ve yerel ağınızda **Turlar**, sayfa pilotun telemetrisini
gösterdiği sürece görünür. İnternet üzerinden bağlanan bir konuk bu görünümü
yalnızca o cihaz için
[**Bu mühendisin turlarımı görmesine izin ver**](#sayfayı-internet-üzerinden-paylaşma)
kutusunu işaretli tuttuğunuz sürece görür.

İlk bölüm, sürmekte olan stinti ele alır.

- Dört değer stinti özetler: **En iyi tur**, sayılan tur sayısıyla birlikte
  **Ortalama tur**, en iyi sektörlerin toplamı olan **Teorik en iyi** ve
  kalan yakıtın yeteceği tur sayısıyla birlikte **Tur başına yakıt**.
  Ortalama; duran startı, pite giriş turunu ve çıkış turunu saymaz.
- Listede en yeni tur en üsttedir; zamanı, sektörleri ve deponun yüzdesi
  olarak harcadığı yakıt görünür. Yeşil, en iyi turu ve her sektörün en
  iyisini belirtir. **Start** ve **Pit** etiketleri, duran startı ve pit stop
  yapılan turu işaretler. Birden fazla stint olduğunda her birinin kendi
  başlığı vardır.
- **Tempo**, stintin tur zamanlarını çizer; en iyi turda yeşil, sayılmayan
  turlarda gri bir nokta bulunur. Başlığın yanında tur başına saniye
  cinsinden eğilim ve zamanların dağılımını veren **İstikrar** yer alır.
- **En yüksek hız**, stintin her turunda ulaşılan en yüksek hızı çizer; en iyi
  değere ulaşan turlarda yeşil bir nokta bulunur ve bu değer başlığın yanında
  yazar. Rüzgâr gölgesi, rüzgâr veya hasarlı bir araç burada kendini gösterir.

İkinci bölüm iki turu karşılaştırır. **En yeni turu izle** işaretli olduğu
sürece baktığınız tur, yani `L` ile işaretlenen tur, en yeni turdur. Başka
bir tura bakmak için listede o tura tıklayın veya ilk açılır listeden seçin.
`R` ile işaretlenen referans, ikinci açılır listeden başka bir tur
seçmediğiniz sürece diğer turların en iyisidir. Yanlarındaki büyük sayı iki
tur zamanı arasındaki farktır. Tek bir tur varsa yalnız gösterilir.

Harita, diğer görünümlerdeki haritanın aynısıdır: aynı **Katmanlar**, aynı
yakınlaştırma ve aynı hareketler. İki turu da çizer ve bir araç, grafiklerde
baktığınız yeri işaretler. **Katmanlar** düğmesinin yanındaki liste turun
neye göre boyanacağını belirler; seçenekler
[Analiz haritasındakilerle](#1311-turları-renklendirme) aynıdır: **Tur**,
**Kazanılan / kaybedilen süre**, **Hız**, **Gaz / fren** veya
**Lastik durumu**. Siz seçim yapana kadar iki tur kazanılan ve kaybedilen
süreye göre boyanır, tek bir tur ise kendi rengini korur. Kayıtta verisi
bulunmayan bir seçenek gri görünür. Ölçek haritanın altındadır ve tarayıcı
seçiminizi hatırlar.

**Viraj viraj** tablosu, [Studio’daki
tablonun](#51-bir-virajı-referansla-karşılaştırma) aynısıdır ve sütunları da
aynıdır. Parantez içindeki sayı referansa göre değişimi, pedallarda ise
pistte kaç metre erken veya geç olduğunu gösterir. **Düzlükler** ve **Tur**
satırları toplamı tamamlar: satırların toplamı iki tur arasındaki farkı
verir. Bir viraja tıkladığınızda harita o viraja yaklaşır, grafikler virajı
her iki yanında 100 m ile gösterir ve araç apekse gider. Turun tamamını
yeniden görmek için **Tur** satırına tıklayın.

**Limit aşımı [s]** sütununda lastiklerin yaptığı her şey, lastiklerdeki
lambasının renginde küçük bir işaretle ve saniyesiyle gösterilir:
kilitlenme kırmızı, patinaj beyaz, kayma mavidir. Kayma, hangi aksın
kaydığını da söyler: **Ön** veya **Arka**, ikisi birden kaydıysa iki
satırda. Her tür tüm satırlarda aynı yerde durur ve bir işaretin üzerine
gelince ne olduğu yazar.

Grafikler tur boyunca **Δ zaman**, **Hız**, **Gaz ve fren**, **Direksiyon**
ve **Vites** değerlerini çizer; referans kesikli çizgidir. Arka plandaki
numaralı bantlar virajlardır. İki turu o noktada okumak ve aracı haritada
orada görmek için işaretçiyi grafiklerin üzerine getirin veya grafiklere
dokunun. İşaretçi ayrıldığında nokta işaretli kalır. Fare tekerleğiyle, iki
parmakla veya + ve − düğmeleriyle yakınlaştırın. Yakınlaştırdıktan sonra tur
boyunca ilerlemek için fareyle sürükleyin. **Yakınlaştırmayı sıfırla** düğmesi veya
çift tıklama turun tamamını yeniden gösterir.

İkinci açılır liste ayrıca **Diğer araçlar** bölümünü sunar: süren
oturumdaki diğer her aracın en iyi turu, en hızlısı başta, turu kimin
attığıyla birlikte. Pilotunuzun turunu yanına koymak için birini seçin.
LFS her aracın nerede olduğunu saniyede on kez bildirir, pedallarıyla
ilgili hiçbir şey bildirmez. Bu yüzden o turda tur boyunca zaman, hız ve
haritadaki çizgi vardır; **Gaz ve fren**, **Direksiyon** ve **Vites**
yalnızca pilotunuzu gösterir. **Viraj viraj** tablosunda
**Yavaşlama [m önce]**, **Frenleme [m önce]** sütununun yerini alır:
ikisinden her birinin apeksten önce hız kaybetmeye başladığı yer, yani bir
pilotun frenden önce gazı bıraktığı nokta. Tur süreleri LFS’nin verdiği
sürelerdir; her virajın süresi saniyenin yüzde biri hassasiyetle verilir.

Başka bir aracın turu, LFS onu ölçtüğünde ve yalnızca araç turu çizgiden
çizgiye pite girmeden, sıfırlanmadan ve konumlarında boşluk olmadan
attıysa sayılır. Turlar bu oturuma aittir: yeniden başlatma onları unutur.
Uygulamanın tablosu bulunan pistlerde, pilotunuzun karşılaştırılacak bir
turu olur olmaz sunulurlar. Çevrimiçi oyunda gecikmeli bir aracın konumu
daha az kesindir; turu da öyle.

### 12.7. Pit stoplar

Pilotun izniyle yarış mühendisi bir sonraki pit stopu sayfadan hazırlar ve
son pit stopta ne yapıldığını okur.

#### Sonraki pit stop (F12)

Pilot, güvendiği bir mühendisin sonraki pit stopu hazırlamasına izin verebilir.
Pite ne zaman girileceğini pilot belirler. Studio ve LFS’nin çalıştığı
bilgisayarda InSim bağlantılı canlı bir kayıt kullanın. Video isteğe bağlıdır.

1. **Gözlemci → Yarış mühendisi** modunda yerel pilotun pistte tanınmasını
   bekleyin. Normal zamanlama bağlantısı salt okunur kalır. Bu bilgisayarda
   **Sonraki pit stop için talimatlara izin ver (F12)** kutusunu işaretleyin,
   ardından **Tarayıcıda aç** düğmesine tıklayın. Güvenilir bir yerel ağdaki
   başka bir cihaz için **Pit kontrol bağlantısını kopyala** düğmesini
   kullanın. Bu bağlantıyı gizli tutun. Bağlantıya sahip olan herkes o pit
   stopa ait talimatları değiştirebilir. Her pit stop için kutuyu yeniden
   işaretleyin ve yeni bir bağlantı kullanın.
2. İnternet üzerinden paylaşımda, bağlı cihazın satırındaki
   **Bu mühendisin pit stoplarımı yönetmesine izin ver (F12)** kutusunu
   işaretleyin. Başka bir cihaz seçmek kontrolü o cihaza devreder. Yarışta
   pit girişi veya pilot değişimi bu izni askıya alır. Aynı yarışta aynı
   araçla piste döndüğünüzde, o cihaz hâlâ yetkiliyse izin yeni bir kod
   gerekmeden yeniden devreye girer. İzni askıdayken bile geri almak için
   işareti kaldırın. Yarış dışında her pit stop için erişimi yeniden verin.
   Kutuyu
   [bağlantıyı oluşturmadan önce](#sayfayı-internet-üzerinden-paylaşma) de
   işaretleyebilirsiniz.
3. Tarayıcıda **Pilot** sekmesini açın ve **Gözlemlenen pilot** başlığının
   yanındaki **Sonraki pit stop** kısayolunu seçin. Bu kısayol, izniniz olduğunda
   ve araç talimat kabul edebildiğinde görünür. Paneli açmak hiçbir talimat
   göndermez. **Hedef menzil (tur)** alanına, şimdi pit stop yaparsanız pitten
   çıkarken sahip olmak istediğiniz toplam menzili girin. En fazla bir ondalık
   basamak kullanın. Depoda 3 turluk yakıtınız varsa ve `8.5` girerseniz 5,5 tur
   daha yetecek yakıta ihtiyacınız olur. Mevcut F12 yakıt talimatını korumak
   için alanı boş bırakın. Yakıt ikmalini atlamak için `0` girin. Yakıtınız
   zaten yeterliyse önizleme **Yakıt ikmali yok** ifadesini gösterir ve
   onayladığınızda sıfır gönderilir.
4. Pozitif bir hedef için ölçülmüş yakıt tüketimi gerekir. Gözlemci, hedefi
   deponun %100’üyle sınırlı bir yakıt seviyesine dönüştürür. Mevcut seviyeyi
   çıkarır ve eklenecek miktarı bir üst tam yüzde puanına yuvarlar. Örneğin tur
   başına %3 tüketimle 5,5 ek tur için deponun %16,5’i gerekir, dolayısıyla
   talimat %17 olur. Onaylamadan önce tahmini menzili kontrol edin. Yuvarlama
   size istediğinizden biraz fazlasını verebilir, ancak tahmin yalnızca depoya
   sığan yakıtı hesaba katar. Tur sayısı sabit bir yarışta bitiş payı, bu
   menzili mevcut turun kalanı da dahil damalı bayrağa kalan mesafeyle
   karşılaştırır. Her iki değer de tur cinsindendir. Kırmızı yakıtın
   yetmeyeceğini, sarı yarım turdan az yedek kaldığını, yeşil ise en az yarım
   turluk yedek kaldığını gösterir. Geçerli bir referans yoksa veya araca tur
   bindirilmişse pay gizli kalır.
5. Eklenecek yakıtı tur tahmininin yanında litre olarak da görmek için
   pilot, Studio profilindeki eşleşen bir `CAR_info.bin` dosyasından depo
   kapasitesini onaylayabilir. Yalnızca değer bu aracın dolu deposu için
   doğruysa onaylayın. Bir mod için dışa aktarılan dosyayı modun altı haneli
   kimliğiyle adlandırın; örneğin `012abc_CAR_info.bin`. Kutu Studio’da
   **Yerel izinler** altındadır; aracı ve litreyi “için dolu depo”
   ifadesiyle gösterir.
6. Hasarın onarılıp onarılmayacağını seçin. **Lastik değişimi** altında
   **Her zaman**, **Asla** veya bir yüzde eşiğiyle birlikte **Aşınmaya göre**
   seçeneğini belirleyin. **Ön lastik hamuru** ve **Arka lastik hamuru** alanları
   her aksın lastik tipini belirler. Bar cinsinden basınç ve derece cinsinden
   kamber her zaman görünür; başlangıçta **Tekerleğe göre** seçilidir. İki
   tarafı birlikte ayarlamak için **Aksa göre** seçeneğini belirleyin. Bu,
   soldaki ayarları sağa kopyalayabilir. Seçiciye ve bu alanlara dokunmazsanız
   F12 simetrisi korunur. Kanat açıları için ayarlanabilir bir kanat gerekir.
7. **Değişiklikleri incele** düğmesi özeti açar. Düzenlemek için **Geri**
   düğmesini kullanın. Talimatı LFS’ye yalnızca **Onayla ve gönder** düğmesi
   gönderir. Bunu pit girişinden önce yapın. Yeni bir yakıt okuması talimatı
   değiştirirse güncellenen tahmini inceleyin. Gönderildikten sonra yakıt
   talimatı, siz yakıt harcasanız da sabit kalır. LFS aracın sınırlarını uygular
   ve değerin yerine başka bir değer koyabilir. Basınç yanıtları da formdaki
   gibi bar cinsindendir. Yanıt gelmezse o ayar doğrulanmamış kalır. Yeniden
   denemeden önce F12’yi kontrol edin. Gelen yanıt, LFS’nin kabul ettiği ayarı
   doğrular. Yapılan işlemler için **Son pit stop** bölümüne bakın. Her yeni
   talimatı inceleyip onaylayın. Yeniden bağlanmak eski bir talimatı asla
   yeniden göndermez.

**Taslağı temizle** düğmesi, bu tarayıcıdaki gönderilmemiş düzenlemeleri siler.
LFS’de bekleyen araç ayarı değişikliklerini geri çekmek için önce
**Araç ayarı değişikliklerini iptal et**, ardından **İptali onayla** düğmesini
seçin. Bu işlem pilotun yaptığı değişiklikleri de iptal eder. Simetriyi
sıfırlar; yakıt ve lastik aşınması talimatları ise yerinde kalır. Onarım
seçimini F12’de kontrol edin. Erişim kaldırılsa da daha önce gönderilen
talimatlar oyunda kalır.

**Son pit stop** bölümü, F12 kontrolü olmadan da **Pilot** sekmesinde
kullanılabilir. LFS tamamlanan bir pit stopu bildirdiğinde duruş süresini
gösterir. İşlem ayrıntıları varsa pit stop numarasını, tamamlanan turları, her
tekerlekte takılan veya değiştirilmeyen lastikleri, yakıt ikmalini, onarımları
ve araç ayarı değişikliklerini de gösterir. Tire, lastiğin bilinmediği anlamına
gelir. Gözlemci pit çıkışını görürse çıkıştaki tahmini menzili ve öngörülen
bitiş payını kaydedebilir. Yakıt ikmalinden sonra pay için bitiş çizgisinden
bir kez daha geçilmesi gerekebilir.

### 12.8. Diğer cihazlarla paylaşma

Sayfa bu bilgisayarda açılır. Diğer cihazlar onu yerel ağınız üzerinden veya
özel bir bağlantıyla İnternet üzerinden açar.

#### Sayfayı paylaşma

Diğer cihazlardan erişim başlangıçta kapalıdır. Ağınızın dışındaki bir konuk
için [Sayfayı internet üzerinden paylaşma](#sayfayı-internet-üzerinden-paylaşma)
bölümündeki yöntemi kullanın. Yerel ağınızdaki başka bir cihaz için aşağıdaki
adımları izleyin. Studio, yerel ağ ayarını yeniden başlatıldıktan sonra da
hatırlar.

1. Cihazları aynı güvenilir ağa bağlayın ve **Yerel ağımdan erişime izin ver**
   kutusunu işaretleyin. Windows izin isteyebilir.
2. **Adresi kopyala** düğmesine tıklayın ve bağlantıyı diğer cihazda açın.
   Birden fazla adres varsa **Adresleri kopyala** düğmesi her satıra bir adres
   kopyalar. İki cihazın da bağlı olduğu ağdaki adresi seçin. `127.0.0.1`
   adresi yalnızca sayfayı sunan bilgisayarda çalışır.

Yerel sayfa HTTP kullanır ve parola gerektirmez. Yerel ağ erişimi açıkken adrese
ve porta ulaşabilen her cihaz, **Yarış mühendisi** modundaki pilot telemetrisi
ve turları da dahil olmak üzere seansı görüntüleyebilir. Video kodu yalnızca
yayına erişimi korur. Studio önce 8765 numaralı portu dener. Bu port
meşgulse boş bir port seçer ve onu adrese ekler. Bağlantı değişirse yeniden
kopyalayın.

Sayfayı yalnızca bu bilgisayarda tutmak için yerel ağ erişiminin işaretini
kaldırın ve varsa internet davetini sonlandırın. Sayfanın herkese sunulmasını
durdurmak için **Gözlemci sayfasını etkinleştir** kutusunun işaretini kaldırın.

#### Sayfayı internet üzerinden paylaşma

**Seyirci** veya **Yarış mühendisi** modunda tek bir özel bağlantıyı aynı
anda en fazla iki tarayıcıda kullanın. Her tarayıcı ev sahibinin onayını
gerektirir ve salt okunur başlar. Her izleyici, LFS kamerasından bağımsız
olarak en fazla dört pilotu işaretleyebilir ve haritada bir aracı takip
edebilir.

1. Windows yüklü oyun bilgisayarında **Gözlemci** sekmesini açın ve
   **Gözlemci sayfasını etkinleştir** kutusunu işaretleyin.
   **Yerel ağımdan erişime izin ver** kutusunu işaretsiz bırakın. Zaten yerel
   video paylaşıyorsanız önce **Videoyu durdur** düğmesine tıklayın.
2. Herkese açık zamanlama için **Seyirci** modunu seçin. Seyirci bağlantısı, siz
   sürmeye başlasanız bile özel telemetriye asla erişemez. Yakıtı, lastikleri ve
   pilot girdilerini dahil etmek için kaydı başlatın ve Studio yerel pilotu
   doğruladığında [**Yarış mühendisi**](#yarış-mühendisi) modunu seçin. Henüz
   piste çıkmadıysanız 4. adımdaki seçeneği kullanın.
3. **İnternet üzerinden paylaş** bölümünü açın. Oyun bilgisayarında `cloudflared`
   programının en son kararlı resmi Windows sürümünü kullanın. Studio onu
   bulamazsa **cloudflared indir** düğmesi indirme sayfasını açar. Dosyayı yerel
   bir sürücüye kaydedin. **cloudflared.exe dosyasını seç** düğmesine tıklayın ve
   `cloudflared.exe` veya `cloudflared-windows-amd64.exe` dosyasını seçin.
4. Garajdan çıkmadan önce eşleşmek için
   **Sürüşten önce mühendisimi davet et** kutusunu işaretleyin. Bu seçenek,
   kayıt çalışırken ve InSim bağlıyken, ancak LFS sizi henüz yerel pilot
   olarak tanımamışken görünür. Pistte başka araçlar olsa bile mühendisiniz
   bekleyebilir. İsteğe bağlı video için **Canlı oyun videosunu ekle**
   kutusunu işaretleyin. Oyunun sesini eklemek için **LFS sesi** kutusunu
   işaretleyin. Konuk, menüler ve sohbet dahil oyun penceresindeki her şeyi
   görür. Konuğunuzun neler yapabileceğine şimdiden karar vermek için
   **Konuğum LFS pilotunu ve kamerasını seçebilsin** kutusunu, mühendis davet
   ediyorsanız **Bu mühendisin pit stoplarımı yönetmesine izin ver (F12)**
   kutusunu işaretleyin. Yetki verdiğiniz ilk cihaz bu izni LFS olanak
   tanıdığı anda alır.
5. **Özel bağlantı oluştur** düğmesine tıklayın. *1. adım* geçen süreyi
   gösterir. Studio, bağlanmak için en fazla iki dakika, Cloudflare’in adresi
   DNS’te yayımlaması için de en fazla on beş dakika bekler. Beklemeyi iptal
   edebilirsiniz. Adres hazır olduğunda *2. adımda* gösterilir.
   **Özel bağlantıyı kopyala** düğmesine tıklayın ve bağlantıyı özel mesajla,
   örneğin Discord veya Telegram üzerinden gönderin. Eşleştirilmemiş bir
   bağlantının süresi 10 dakika sonra dolar.
6. Konuğunuz bağlantıyı açar ve *Erişim iste* düğmesine tıklar. Tarayıcısında
   altı haneli bir kod görüntülenir. Konuğunuzdan sayfayı açık tutmasını ve
   rakamları size sesli görüşmede okumasını veya güvenilir bir sohbet üzerinden
   göndermesini isteyin.
7. Oyun bilgisayarında altı rakamı *3. adımdaki* kutuya girin ve geri sayım
   bitmeden **Yetkilendir** düğmesine tıklayın. Kod iki dakika boyunca veya
   bağlantının süresi dolana kadar, hangisi önce gerçekleşirse, geçerlidir.
   Bağlantı etkin olduğu sürece konuğunuz *Yeni kod iste* düğmesine
   tıklayabilir. Erişimi bağlantı kopmasından hemen önce onayladıysanız tarayıcı
   önce izninin zaten olup olmadığını kontrol eder. Yalnızca davet etmek
   istediğiniz konuktan aldığınız kodu onaylayın. Studio’nun yerel video kodu
   bundan ayrıdır.
8. İkinci bir tarayıcı eklemek için (örneğin bilgisayarın yanında bir telefonda)
   ilk tarayıcının bağlanmasını bekleyin. Studio’da **Cihaz ekle** düğmesine
   tıklayın. Aynı özel bağlantı artık 10 dakika boyunca ikinci bir tarayıcıyı
   kabul eder. Sayfayı erken açtıysanız yenileyin. İkisi aynı IP adresini
   paylaşsa bile 6. ve 7. adımları ikinci tarayıcının kendi koduyla tekrarlayın.
   Studio, **Cihaz 1** ve **Cihaz 2** öğelerini onay sırasına göre listeler.
9. Videoyu eklediyseniz her izleyici **Seans** sekmesinde
   **Canlı izle** düğmesine basabilir. Studio, ilk izleyici bağlandığında
   oyun penceresini yakalamaya başlar. Oynatıcı sesi kapalı olarak başlar.
   Oyun sesi varsa **Sesi aç** düğmesine tıklayın. Uzaktan video yalnızca
   canlıdır; duraklatma veya geri sarma yoktur.

İnternet üzerinden paylaşımda her iki mod da 30 fps hızında en fazla 1920 × 1080
çözünürlüğü hedefler. Studio pencerenin en-boy oranını korur ve daha küçük
pencereleri büyütmez.
[Alınan görüntüyü oynatıcıda kontrol edebilirsiniz](#oynatıcıyı-kullanma).

Her tarayıcı kendi oturum çerezini saklar. Hesap gerekmez. Bir sekme kapatılsa
veya yeniden yüklense de izni korunur. Tarayıcıda çerez hâlâ dururken bağlantıyı
aynı tarayıcıda yeniden açın. Canlı video izlerken aynı sekmeyi hızlıca yeniden
yüklerseniz Gözlemci, tarayıcı hâlâ yetkiliyse sesi kapalı olarak yeniden
bağlanmayı dener. Gerekirse **Canlı izle** düğmesine yeniden basın.

*Bir mühendisin turlarınızı görmesine izin verme.* **Yarış mühendisi**
modunda, Studio’da yetkili cihazın satırındaki
**Bu mühendisin turlarımı görmesine izin ver** kutusunu işaretleyin. O
tarayıcıda [Turlar](#126-seansın-turları) görünümü açılır. Her cihazın kendi
kutusu vardır. Turları geri almak için işareti kaldırın.

*Yarışlar arasında.* Mühendisiniz pit ziyaretleri, yarışın yeniden başlatılması
ve seans değişiklikleri boyunca eşleşmiş kalır. Kayıt yerel pilotu
doğrulayamazsa özel değerlerin yerini **Pilot bekleniyor** ifadesi alır. LFS
sizi yeniden doğruladığında güncel veriler otomatik olarak geri gelir.

*Pilot değişimleri.* Aracınızı başka bir pilot sürerken uzaktaki mühendis
yalnızca herkese açık zamanlamayı görür. Kontroller devre dışı kalır ve video
duraklar. Yayın yapıyorduysanız tarayıcı, siz döndüğünüzde videoyu sürdürmeyi
dener. [Pit kontrolünün](#sonraki-pit-stop-f12) kendi izni vardır.

*Erişimi sonlandırma.* Bir tarayıcıyı kaldırmak için Studio’da o cihazın
satırındaki **Bağlantıyı kes** düğmesine tıklayın. Konuk da kendi tarayıcısında
**Bağlantıyı kes** düğmesine tıklayıp onaylayabilir. Diğer tarayıcı bağlı kalır.
Son cihazın bağlantısı kesildiğinde paylaşım sona erer. Studio’daki
**Paylaşımı durdur** düğmesi herkesin erişimini sonlandırır. Modu veya ağ
erişimini elle değiştirmek, Gözlemci sayfasını devre dışı bırakmak, Studio’dan
çıkmak ya da tüneli kaybetmek de paylaşımı sonlandırır. Video izinlerini
değiştirmek için yeni bir bağlantı oluşturun.

Sayfa, sayfa başlığındaki görüntü, pist görüntüsü, seans verileri, paylaşılan
pilot telemetrisi ve turları, izin verilen kamera seçimleri ve videoyu
başlatmak için karşılıklı gönderilen bağlantı bilgileri Cloudflare üzerinden
iletilir. Geçici Quick Tunnel hizmeti
test amaçlıdır ve kullanılabilirlik garantisi sunmaz. Yalnızca bu hizmet
üzerinden göndermeye razı olduğunuz verileri paylaşın.

İki izleyici tek bir Windows pencere yakalamasını paylaşır. Oyun bilgisayarı,
bağlı her izleyici için ayrı bir WebRTC yayını kodlayıp gönderir; bu nedenle
ikisine de yetecek yükleme kapasitesi bırakın. Video ve isteğe bağlı ses
doğrudan her izleyiciye gider. Tünelden geçmezler. Cloudflare’in STUN
sunucusu her cihazın kendi genel adresini bulmasına yardımcı olur. Ev sahibi
ve her izleyici birbirinin genel IP adresini görebilir. Medya aktarma
sunucusu yoktur. Her izleyicinin genel IPv4 adresi, sayfayı açarken
kullanılan adresle aynı olmalıdır. IPv6, VPN, kısıtlayıcı NAT veya
engellenmiş UDP videoyu engelleyebilir. Yalnızca video başarısız olursa
zamanlama, harita, pilot kartları ve paylaşılan telemetri çalışmaya devam
eder.

Video başarısız olduğunda sayfa nedenin nerede olduğunu söyler: konuğun
tarayıcısı ev sahibinin doğrulayabileceği genel bir IPv4 adresi vermemiştir;
ev sahibinin bilgisayarı genel bir adres bulamamış veya LFS penceresini
yakalayamamıştır; ev sahibinin ağı her hedef için farklı bir genel bağlantı
noktası kullanır; iki ağ arasında doğrudan bir yol kurulamamıştır; ya da
bağlantı başladıktan sonra kesilmiştir. Studio aynı nedeni, adres içermeden
günlüğüne yazar.

### 12.9. Video

Sayfa oyunun görüntüsünü gösterebilir. LFS penceresini Studio yakalar veya
LFS bilgisayarındaki tarayıcı paylaşır.

#### LFS’nin çalıştığı bilgisayarda yayın

Windows’ta canlı görüntü için Studio’da **LFS videosunu paylaş** düğmesini
kullanın. Windows yükleyicisi video bileşenlerini içerir. Uygulamayı
Windows’ta kaynak koddan çalıştırıyorsanız bunları
`pip install -e ".[studio,video]"` komutuyla ekleyin. Canlı bir seansta az
önce yaşananları yerel olarak yeniden izlemek için
[tarayıcının pencere seçicisini](#pencereyi-tarayıcıda-seçme)
kullanın.

Tek bir LFS penceresini açık tutun; pencere simge durumuna küçültülmemiş
olmalı ve görüntü oluşturmayı sürdürmelidir. Tam ekran için kenarlıksız modu
kullanın. Özel tam ekran boş bir görüntü verebilir. Araç sürerken LFS’de
kokpit görünümünü seçin. Studio’dan seyirci videosu paylaşmak **Otomatik**
modunu başlatır. **Yarış mühendisi** modu pilotun kendi görünümünü korur.

#### Canlı video paylaşma

Bu adımlarda yerel video kodu kullanılır. Özel bir internet daveti için
[internet üzerinden paylaşma](#sayfayı-internet-üzerinden-paylaşma) bölümündeki
adımları izleyin.

1. Gözlemci sayfasını etkinleştirin. Telefonda, tablette veya ikinci bir
   bilgisayarda izlemek istiyorsanız önce güvenilir bir ağda
   [yerel ağ erişimini etkinleştirin](#sayfayı-paylaşma). Sayfa ve bağlantı
   istekleri şifrelenmemiş HTTP kullanır. LFS’nin çalıştığı bilgisayarda
   izleyecekseniz ağ erişimini kapalı bırakın.
2. LFS’nin çalıştığı bilgisayarda, Studio’daki **Gözlemci** →
   **Video ve ses** bölümünü açın. Video ve ses başlangıçta kapalıdır.
   İsterseniz **LFS sesi** kutusunu işaretleyin, ardından
   **LFS videosunu paylaş** düğmesine tıklayın. Paylaşımı yalnızca bu
   bilgisayarın başındaki biri başlatabilir. Studio, tek kullanımlık altı
   haneli bir kod gösterir.
3. WebRTC destekleyen tek bir tarayıcı seçin. Bu bilgisayarda `127.0.0.1`
   adresini kullanmak için **Tarayıcıda aç** düğmesine tıklayın. Yerel ağ
   erişimi kapalıysa video kendiliğinden bağlanır. Başka bir cihazda,
   Studio’nun gösterdiği normal ağ adresini açın.
4. Oynatıcıyı **Seans** görünümünde bulun. Henüz bağlı değilse kodu
   girin ve **Bağlan** düğmesine dokunun. Bağlanmak için beş dakikanız var.
   Bu süre sınırı yalnızca katılmak için geçerlidir. Oynatıcı, sesi kapalı
   olarak başlar. Oyunu duymak isterseniz **Sesi aç** düğmesine dokunun.

Aynı izleyici sekmesi 15 saniye içinde yeniden yüklenirse Gözlemci, Studio’ya
yeniden bağlanmayı dener. Kısa bir duraksama olabilir. Oynatıcı yine sesi
kapalı olarak başlar. Bu yalnızca daha önce bağlanmış bir izleyici için
geçerlidir. Kod yine tek kullanımlıktır. **Videoyu durdur** düğmesi ve mod
değişiklikleri bu kurtarma işlemini iptal eder.

Zamanlama durur ama video gelmeye devam ederse oynatma sürer. Tarayıcı Studio
ile bağlantısını kısa süreliğine kaybederse, yeniden bağlanmayı denerken
sekmeyi açık bırakın.

Zamanlama için kod gerekmez. Başka bir sekmede veya başka bir cihazda
izlemek için ya da kodun süresi dolarsa veya yeniden bağlanma başarısız
olursa yeni bir kod gerekir. Studio’da, paylaşım hâlâ etkinse
**Videoyu durdur** düğmesine, ardından **LFS videosunu paylaş** düğmesine
tıklayın. Beş yanlış koddan sonra oynatıcı 30 saniye beklemenizi ister.

Studio, Windows Graphics Capture özelliğini yalnızca izleyici bağlandığında
başlatır. `LFS.exe` uygulamasına ait oyun penceresini yakalar. Masaüstü,
diğer pencereler, mikrofon ve web kamerası gizli kalır. Alıcı tarayıcının
ekran paylaşımı iznine ihtiyacı yoktur. Kod, kamera kontrolü vermez. Bu
yerel bağlantıda WebRTC, canlı görüntüyü doğrudan tek bir izleyiciye iletir.
Her iki mod da 30 fps hızında en fazla 1920 × 1080 çözünürlüğü hedefler.
Studio pencerenin en boy oranını korur ve daha küçük pencereleri büyütmez.
Bilgisayarın kareleri kodlaması tekrar tekrar fazla uzun sürerse Studio 720p
çözünürlüğe inebilir ve kapasite geri geldiğinde orijinal çözünürlüğü
yeniden dener. LFS’nin çalıştığı bilgisayarda bile yeniden oynatma
arabelleği yoktur.

**LFS sesi** seçeneği, Windows’un 20348 veya sonraki derlemelerinde oyunun
kendi sesini yakalar. Ses izi kullanılamıyorsa oynatıcı **Ses yok** mesajını
gösterir ve video sessiz devam eder. Başladıktan sonra ses eklemek için
videoyu durdurun, Studio’da **LFS sesi** kutusunu işaretleyin ve yeni bir
kod oluşturun. **Ses kesildi** mesajını görürseniz videoyu açık bırakın.
Ses izi geri gelir gelmez oynatıcı kaldığı yerden devam eder ve sesi kapatma
ayarınızı hatırlar. **Sesi kapat** ve **Sesi aç** düğmeleri yalnızca
oynatıcıyı etkiler. Pilot LFS’yi duymaya devam eder. Pencere
değiştirdiğinizde oyunun sesi kesiliyorsa LFS ses seçeneklerinde
*Sound when window is inactive* ayarını etkinleştirin. Gözlemci, Windows ses
karıştırıcısına dokunmaz ve diske video veya ses kaydetmez.

Performans düşerse Studio’da **Videoyu durdur** düğmesine tıklayın. Bu işlem
bekleyen kodu iptal eder veya etkin yayını sonlandırır ve oyun penceresini
serbest bırakır. Zamanlama ve telemetri devam eder. **Yarış mühendisi** ile
**Seyirci** arasında geçiş yapmak da videoyu sonlandırır. Zamanlama
çalışıyor ama video bağlanamıyorsa WebRTC desteğini ve ağın cihazların
birbiriyle iletişim kurmasına izin verip vermediğini kontrol edin, ardından
yeni bir kod deneyin.

#### Pencereyi tarayıcıda seçme

1. Studio’daki videoyu kapalı bırakın. Başka bir cihaz için, tarayıcıyı
   açmadan önce yerel ağ erişimini etkinleştirin. LFS’nin çalıştığı
   bilgisayarda, Studio’nun gösterdiği `http://127.0.0.1` adresini portuyla
   birlikte Chrome veya Edge tarayıcısında açın.
2. [Oynatıcıda](#oynatıcıyı-kullanma) isterseniz **LFS sesi** kutusunu
   işaretleyin, ardından **LFS penceresini göster** düğmesine tıklayın. Oyun
   penceresini her seferinde yeniden seçin; ev sahibinin sayfası yeniden
   yüklendikten sonra da. Oynatıcı, ekranları ve tarayıcı sekmelerini
   reddeder. Seçenek sunulursa yalnızca uygulama sesine izin verin.
   **Ses yok** mesajını görürseniz pencereyi yeniden seçin ve tarayıcınızın
   pencerenin sesini sunup sunmadığını kontrol edin. Gözlemci, sistem sesini
   ve tanımlanamayan ses izlerini atar.
3. Önizlemede doğru pencerenin göründüğünü kontrol edin. Canlı görüntüyü
   bir başka cihaza göndermek için **Videoyu paylaş** veya
   **Videoyu ve sesi paylaş** düğmesine tıklayın. Diğer cihazda normal ağ
   adresini açın, yeni kodu aynı sekmede girin ve **Bağlan** düğmesine
   dokunun. Video, sesi kapalı olarak başlar ve yerel gecikmeli oynatma
   sırasında bile canlı pencereyi takip eder.
4. Uzak yayını sonlandırıp önizlemeyi korumak için **Paylaşımı durdur**
   düğmesine tıklayın. İkisini de sonlandırmak için ev sahibinin
   tarayıcısında **Videoyu durdur** düğmesine tıklayın.

Tarayıcının pencere seçicisi her iki modda da 30 fps hızında
en fazla 1920 × 1080 çözünürlük ister. **Yarış mühendisi** modu canlı kalır;
yeniden oynatma arabelleği ve kamera kontrolleri yoktur. Bir takım
arkadaşınız için ses ekleseniz bile yerel oynatıcı, sesi kapalı olarak
başlar. **Monitör** görünümünde ses, gecikmeli oynatmayı takip eder. Yankı
duyarsanız LFS’nin çalıştığı bilgisayardaki tarayıcıda **Sesi kapat**
düğmesine tıklayın. Her oynatıcı kendi sesini kontrol eder.

#### Oynatıcıyı kullanma

Ev sahibi videoyu internet üzerinden paylaşıyorsa **Canlı izle** düğmesine
basın. Gözlemci içinde görünüm değiştirdiğinizde aynı bağlantı ve yayın
korunur. Dokunmatik ekranlarda, bunu destekleyen tarayıcılar sayfanın
tamamında yanlışlıkla aşağı çekerek yenilemeyi engeller. Sayfayı tarayıcı
menüsünden yine de yeniden yükleyebilirsiniz.

Yerel ağınız veya internet üzerinden alıcı cihazdaki video kalitesini
kontrol etmek için **Seyirci** modunda **Büyüt** düğmesine tıklayın veya
**Yarış mühendisi** modunda **Pilot** görünümünü açın. Oynatıcı, aldığınız
çözünürlüğü gösterir. Desteklendiği yerlerde yaklaşık kare hızı birkaç
saniye sonra görünür. Kaynak pencere, bilgisayar, tarayıcı, kodlayıcı ve ağ
yayını sınırlayabilir. Oyun penceresi Full HD olsa bile daha düşük bir
çözünürlük veya kare hızı mümkündür.

**Yarış mühendisi** modunda oynatıcı **Seans** ve **Pilot** görünümlerinde
kullanılabilir; **Turlar** görünümünde yoktur.
[Pilot panelinin](#123-gözlemlenen-pilot-paneli) yanında büyük bir canlı
görüntü için **Pilot** görünümünü açın. Pilotun LFS penceresini kamera
kontrolleri olmadan görürsünüz. Bir kart veya harita için pilot seçmek
görüntüyü değiştirmez. Bu iki görünümden doğrudan **Tam ekran** moduna
geçebilirsiniz. Orada panelinin başlığı **Pilot görünümü**, seyirci için ise
**Monitör** olur.

Oynatıcıda **Tam ekran** düğmesine tıklayın veya görüntüye çift tıklayın.
Tarayıcı kendi tam ekran modunu kullanamıyorsa oynatıcı tarayıcı penceresini
doldurur. Kontrolleri göstermek için görüntüye dokunun veya fare imlecini
hareket ettirin. Geri dönmek için **Tam ekrandan çık** düğmesini seçin veya
Esc tuşuna basın. Kamera araçları yalnızca kamera izni olan bir tarayıcıda
kullanılabilir.

Gözlemci, oyun alanını tanıdığında pencere çerçevesini kırpar. Pilotun
Race Engineer overlay’i ayrı pencereler kullanır ve gizli kalır. LFS’nin
kendi penceresinin içine çizdiği her şey, örneğin F9 paneli, görünür kalır.

### 12.10. Monitör, Reji ve grafikler

Seyirci modunda görüntü bir yayının monitörüdür. **Reji**, LFS’in herkese
gösterdiği aracı ve görünümü seçer; **Grafikler** ise grafikleri görüntünün
üzerine yerleştirir.

#### Monitör

**Seyirci** modunda videoyu **Seans** görünümünde başlatıp izleyin.
Kompakt oynatıcıdaki **Büyüt** düğmesine tıklayarak **Monitör** görünümünü,
kullanabildiğiniz oynatma kontrolleriyle birlikte açın. İşaretlediğiniz
pilotlar görüntünün altında kalır. Aynı yayında kalarak önceki görünümünüze
dönmek için **Geri** düğmesine tıklayın. Büyütülmüş oynatıcı aynı kamera ve
tekrar izinlerini kullanır.

**Monitör** görünümünde [sıralama](#122-seansı-takip-etme) videonun
yanında veya altında görünür. Kamera kontrolleri açıksa tabloya dönmek için
**Sıralama** öğesini seçin.

Görüntü, tam ekranda kaybolan düz bir monitörün içinde yer alır. Çerçeve,
oyunun en boy oranını korur.

#### Grafikler

**Monitör** içinde **Grafikler** düğmesine basmadığınız sürece Gözlemci, LFS
görüntüsünün üzerine hiçbir şey çizmez; grafikler bir spor
yayınınınkilerdir. Yanındaki **Grafikleri seç** düğmesinde üçünün her biri
için bir kutu vardır; işaretini kaldırdığınız grafik, yeniden işaretleyene
kadar gösterilmez:

- **Sıralama**: sıralama sol üsttedir; yarışta lidere olan farkla, antrenman
  ve sıralamada en iyi turla. On satırdır ve daha geride olan kameradaki
  araç iki komşusunun arasında gösterilir.
- **Kamerada**: kameradaki pilot sol altta sırası ve en iyi turuyla yer
  alır; başka bir araca bir saniyeden yakın olduğunda mücadele ve fark da
  gösterilir.
- **Mücadele**: mücadele ve fark sağ altta iki isimle birlikte bir kez daha
  gösterilir.

Grafikler tarayıcınıza aittir ve tarayıcı seçimi hatırlar; gecikmeli
izlemede de görüntünün zamanlamasını izler ve okunamayacak kadar küçük bir
görüntüde ya da mühendis videosunda çizilmez.

#### Reji

**Reji** panelinde LFS’in dört görünümü ve bunların altında **Çekimler**
sırası bulunur: **Önden**, **Yandan**, **Alçak** ve **Pist kenarı**.
**Otomatik**, aracı ve görünümü kendisi seçer ve nedenini söyler.
[Reji](#109-reji) her kontrolü açıklar.

*Görüntüyü Studio’dan seçme.* **Gözlemci → Seyirci** modunda sayfayı
etkinleştirin ve kaydı durdurun. InSim, seyirci olduğunuzu veya çok oyunculu
bir tekrar izlediğinizi doğruladığında Studio’daki **Reji** seçicisini
kullanarak bir pilot ve **TV**, **Kokpit**, **Takip** veya **Havadan**
görünümlerinden birini ya da **Çekimler** satırındaki çekimlerden birini
seçin. Gözlemci sayfasını açmak mevcut görünümü değiştirmez. Bu seçiciyi,
yüzen overlay’i açmadan ve iki tarayıcıdan hiçbirine kamera kontrolü
vermeden, internet üzerinden paylaşım sırasında da kullanabilirsiniz. Oyun
ve her iki video yayını aynı görünümü gösterir. Kartlar ve
**Haritada takip et** seçeneği bağımsız kalır. **Yarış mühendisi** modunda
kamera kontrolü kullanılamaz.

**Reji** düğmesi sayfanın üst kısmındadır. Kontrolleri, o sırada
kullandığınız sayfanın üzerinde bir panel olarak açar. Panel, her geçişi
görebilmeniz için görüntünün altında durur. Paneli başlığından tutup
sürükleyin; yeniden açıldığında bıraktığınız yerde belirir. Sayfayı Studio
açtığında, siz kapalı bırakmadıysanız panel zaten açıktır. Telefonda alt
kenar boyunca açılır. **Monitör** görünümü, aynı paneli kendi düğmesiyle
yerine sabitlenmiş olarak açar. Düğmedeki kilit, bu tarayıcının izni
olmadığını gösterir. İzni nasıl alacağınızı görmek için düğmeye tıklayın.

Studio, doğrudan paylaştığı **Seyirci** videosunu birinin aldığını
doğruladığında LFS’de F9 ile F10 arasında dönüşümlü geçiş yapmaya başlar.
Bunun için oyunda seyirci olmanız veya çok oyunculu bir tekrar oynatıyor
olmanız gerekir. Kullanılmamış bir eşleştirme kodu, tarayıcıda elle seçilen
bir pencere ve **Yarış mühendisi** modu panellere dokunmaz. LFS kendi ad, zaman ve
sıra bilgilerini korur.

**LFS paneli** seçeneğini [Reji panelinde](#109-reji), Studio’da veya yerel
ya da yerel ağ kamera izni olan tarayıcıda kullanın. İnternet üzerinden
bağlanan konuklar sonucu görür. Oyunda panel değiştirirseniz kontrol
Studio’dan oyuna geçer. Studio’nun devam etmesi için bir düğme seçin. Yayın
sona erdiğinde Studio, LFS değişikliği aynı seansta doğrularsa önceki paneli
geri yüklemeye çalışır. Baştaki panel bilinmiyorsa kendi açtığı paneli
kapatır.

#### Kamera kontrolünü paylaşma

Bu adımlar, bu bilgisayardaki veya yerel ağınızdaki bir operatör için
geçerlidir. İnternet üzerinden bağlanan bir konuk için
[Studio’daki ayrı izni](#sayfayı-internet-üzerinden-paylaşma) kullanın.

1. Kaydı durdurun ve sayfayı **Seyirci** modunda etkinleştirin. Yüzen
   [reji paneli](#109-reji) isteğe bağlıdır. Başka bir cihaz için önce yerel
   ağ erişimini etkinleştirin.
2. Bu bilgisayarda **Tarayıcıda aç** düğmesine tıklayın. Sayfa, kontroller
   hazır olarak açılır ve Studio **Kamera kontrolüne izin ver** kutusunu
   işaretler. Yerel ağınızdaki bir kamera operatörü için bu kutuyu kendiniz
   işaretleyin, **Kontrol bağlantısını kopyala** düğmesini kullanın ve
   bağlantıyı gizli tutun.

Kontrol bağlantısına sahip olan herkes tarayıcıda **Reji** panelini açabilir
ve görünümler, **Çekimler**, sıralamada ↑ ve ↓ ile geçiş, **İzle**,
**Otomatik** ve **LFS paneli** dahil [panelin kontrollerini](#109-reji)
kullanabilir. Bir MPR’de bu bağlantı, operatörün LFS’deki tekrarı
duraklatmasına veya tekrarda gezinmesine de olanak tanır. Doğrudan bir
pilota geçmek için o pilotun [menüsünü](#haritada-bir-aracı-takip-etme) açın
ve **LFS’de göster** komutunu seçin. Kaplama istekleri yalnızca masaüstü
panelinden yapılabilir. Sayfa şifrelenmemiş HTTP kullanır. Güvenilir bir ağ
kullanın ve bağlantıyı gizli tutun. Bağlantıyı iptal etmek için
**Kamera kontrolüne izin ver** kutusunun işaretini kaldırın, sayfayı devre
dışı bırakın, açıksa yüzen paneli kapatın veya Studio’dan çıkın. Kaydı
başlattığınızda ya da internet üzerinden paylaşımı başlattığınızda veya
durdurduğunuzda önceki bağlantıların da süresi dolar. Paylaşım sürerken, LFS
kamera değişikliklerine izin verdiğinde bu bilgisayardan reji yapmak için
**Tarayıcıda aç** düğmesine tıklayın. Kontrolü internet üzerinden bağlanan
bir konuğa verdiğinizde o tarayıcı bağlantısı iptal edilir. Kontrolü geri
almak için konuğun iznini iptal edin ve **Tarayıcıda aç** düğmesine yeniden
tıklayın.

Yüzen kamera panelini de açtıysanız, kontrolü verdikten sonra Studio’da
**Yüzen kontrolleri gizle** kutusunu işaretleyebilirsiniz. Erişimi iptal
ettiğinizde panel önceki görünürlük durumuna döner.

*Görüntüyü bir konuğun seçmesine izin verme.* Bu isteğe bağlı izin yalnızca
mevcut **Seyirci** daveti için geçerlidir.

1. InSim kamera değişikliklerine izin verdiğinde, Studio’da yetkili cihazın
   satırındaki **Konuğum LFS pilotunu ve kamerasını seçebilsin** kutusunu
   işaretleyin. Bunu bağlantıyı oluşturmadan önce yaptıysanız ilk cihazın
   izni zaten vardır. Ayrı bir kontrol bağlantısı gerekmez.
2. Konuğun sayfasında **Reji** düğmesindeki kilit kaybolur. Konuk paneli açar
   ve bir pilot ile bir görünüm seçer. Paylaşılan videoyu izleyen herkes
   değişikliği görür.
3. Kamerayı aynı anda yalnızca bir konuk kontrol edebilir. Diğer cihazın
   kutusunu işaretlemek kontrolü o cihaza devreder. Kutunun işaretini kaldırmak
   veya InSim iznini kaybetmek kontrolleri hemen kaldırır. Her iki tarayıcı da
   sayfayı ve varsa bağlı videoyu izlemeye devam edebilir.

İnternet üzerinden bağlanan bir konuk **Otomatik** modunu kullanamaz, bir
LFS tekrarını duraklatamaz, geri veya ileri saramaz ve kaplama indirme
isteğinde bulunamaz. Bu konuk görünümleri ve dört **Çekimler** seçeneğini
kullanabilir; **LFS paneli**, **Bu kamerayı atla** ve **Tümünü geri al** ise
onda yoktur.

#### Aksiyonu yeniden izleme

*Seyirci modunda canlı seans.* Tarayıcının pencere seçicisini LFS’nin
çalıştığı bilgisayarda desteklenen bir tarayıcıyla kullanırsanız, bellekte
tutulan en fazla üç dakikalık videoyu yeniden izleyebilirsiniz. Kalite,
yakalanan görüntüye ve tarayıcının kayıt yeteneklerine bağlıdır.
Duraklatabilir, sürdürebilir, −10 veya +10 saniye atlayabilir ya da zaman
çizelgesini sürükleyebilirsiniz. Bu düğmelerin yanındaki **Ağır çekim**, hızı
1×, ½× ve ¼× arasında sırayla değiştirir. Canlı izlerken en yeni andan başlar
ve geride kalır. 1× hıza dönene kadar ses yoktur. Harita, sıralama ve
**Eylemler** yerel videonuzu takip eder. LFS ve diğer izleyiciler canlıda
kalır. Canlı zamanlamaya dönmek ve kamera kontrolünü geri almak için
**Canlı** veya **Geri** düğmesine basın. Duraklattığınız an arabellekten
çıkarsa tarayıcı otomatik olarak canlıya döner. Yeni bir seans yeni bir
arabellek başlatır. Arabelleğe alma desteği olmasa da canlı izleyebilirsiniz.

*Çok oyunculu tekrar (MPR).* Normal bağlantı, LFS’de hiçbir şeyi
değiştirmeden izlemenizi sağlar.
[Yerel operatör erişimiyle](#kamera-kontrolünü-paylaşma) zaman çizelgesi,
duraklatma düğmesi ve **Ağır çekim** LFS’de oynatılan tekrarı kontrol eder.
Bu, yerel ağdaki operatörün **Reji** paneli için de geçerlidir. İzleyen
herkes bu hızı görür ve düğme LFS’nin bildirdiği hızı gösterir. Bu erişimi
kaldırırsanız veya Studio’yu kapatırsanız tekrar normal hızına döner.
Tekrarlar için ayrı bir üç dakikalık arabellek yoktur.

**Monitör** görünümünde, **Eylemler** listesindeki bir olayın zaman
damgasına (↶) tıklayarak olayı yaklaşık beş saniye öncesinden veya mevcut en
erken noktadan itibaren izleyin. Bir MPR’de LFS o noktaya atlar ve ilgili
pilotu pistte belirleyebilirse kamerayı o pilota çevirir. Harita hedefi ve
A–D seçimleriniz değişmez. Canlı bir yayını geri sardığınızda yalnızca o
anda kaydedilmiş kamera görünümü gösterilir.

[Bölümlere dön](#bölümler)

## 13. Pist haritası ve yükselti

### 13.1. Pist haritası

**Pist haritası** panelinde kesintisiz çizgiler, araçların kaydedilen turlarda
gerçekten izlediği yolları gösterir. Pist geometrisinden türetilen beyaz
kesikli kılavuz çizgiyi görmek için **Teorik çizgi** seçeneğini etkinleştirin.
Lejant ve renk ölçeği haritanın altında yer alır. Haritanın içindeki ölçek
çubuğu mesafeyi gösterir.

Referans tur bir kayıttır. O araç ve pist için bir referans sabitlediyseniz
bu tur, kutusu işaretli olmasa bile karşılaştırmada ilk sırada yer alır. Aksi
halde seçtiğiniz ilk tur referans olur. `L1`, `L2` ve benzeri etiketler
karşılaştırma sırasını gösterir. Birden fazla tur varken, referansı
değiştirmeden bir turu vurgulamak için **Kaydedilen tur** listesinden o turu
seçin. Harita, Analiz sekmesinde seçtiğiniz turu da izler.

Yakınlaştırmak veya uzaklaştırmak için + ve − düğmelerini ya da fare
tekerleğini kullanın. Kaydırmak için sürükleyin. Bir nokta, grafik imlecini
takip eder. Haritayı o bölüme yakınlaştırmak için mesafe ekseni etkinken
**Özet** sekmesinde bir viraj seçin. Pistin tamamını yeniden görmek için çift
tıklayın veya **Sığdır** düğmesine basın.

#### 13.1.1. Turları renklendirme

**Renk ölçütü** altında bir değer seçin. Siz bir seçim yapana kadar harita,
tek bir turu kendi renginde gösterir. Pist konumu verisi içeren iki tur
olduğunda ise nerede süre kazandığınızı veya kaybettiğinizi vurgular. Harita
seçiminizi hatırlar; dosyalarda gerekli veriler yoksa **Tur** moduna geri
döner.

| Mod | Yorum |
| --- | --- |
| **Tur** | Her çizgi, grafikteki rengini taşır. Üst üste binen çizgileri ayırt etmek için bir viraja yakınlaştırın. |
| **Kazanılan / kaybedilen süre** | Yeşil yerel bir kazancı, kırmızı bir kaybı, gri ise benzer tempoyu gösterir. Referansla karşılaştırmak için başka bir tur seçin. Her iki turda da pist konumu verisi bulunmalıdır. |
| **Hız** | Koyu mavi daha düşük hızı, daha açık tonlar daha yüksek hızı gösterir. Ölçeği km/h cinsinden okuyun. |
| **Gaz / fren** | Gazda yeşil, frende kırmızı, süzülmede gri kullanılır. Renk yoğunluğu, pedala ne kadar bastığınızı gösterir. İkisine birden basıldığında o bölümde daha güçlü olan girdi gösterilir. |
| **Lastik durumu** | Her bölüm, dört tekerlek içindeki en kötü lastik durumunun rengini alır. Yeşil tutuş payı olduğunu, sarı sınıra yakın, turuncu sınırın ötesinde, kırmızı ise sınırın çok ötesinde olunduğunu gösterir. [Canlı tutuş göstergesi](#105-her-tekerlekteki-tutuşu-okuma) ise rengini her lastiğin düzeyine göre seçer; bu nedenle aynı bölüm farklı görünebilir. |

Veri modlarında vurgulanan tur renkli, diğerleri ince gri çizgilerle
gösterilir. Zaman farkındaki değişim yaklaşık 40 m’lik bir mesafede
yumuşatılır ve 100 m başına saniye olarak gösterilir. Değer 50 m boyunca
`+0.30 s/100 m` düzeyinde kalırsa o bölümde yaklaşık 0,15 s kaybedersiniz.
Kümülatif deltada hâlâ gerideyken de yeşil görebilirsiniz.

#### 13.1.2. Katmanlar ve kalibrasyon

Studio, **Katmanlar** altında haritaya eklemek istediğiniz öğeleri hatırlar.
Kullanılamayan seçenekler gri görünür. Studio, isteğe bağlı dosyaları
uygulamanın veri klasöründe arar (bölüm 16).

- **Havadan görüntü** seçeneği, kalibre edilmiş görüntüyü turlarınızın
  altında, varsayılan olarak %35 opaklıkla gösterir. Studio her LFS ortamı
  için bir görüntü içerir. Görüntünün belirginliğini **Opaklık** ayarıyla
  değiştirin. Görüntü hizalı değilse **Haritayı kalibre et…** penceresini
  açın. Görüntüyü metre cinsinden kaydırabilir, ölçeği değiştirebilir ve
  **Görüntüyü dikey çevir** kutusunu işaretleyebilirsiniz. Siz düzenledikçe
  önizleme güncellenir. Kaydettiğinizde kalibrasyon o ortama uygulanır.
  Kaydedilen turların koordinatları değişmez.
- **Pist kenarları** seçeneği, yolun her iki kenarını ve varsa pit yollarını
  gösterir. Analiz, Gözlemci ve overlay, 95 pist düzeni için aynı yol
  geometrisini kullanır. Genişlik tur boyunca değişebilir. Referans yol, bir
  kenara diğerinden daha yakın olabilir. Bu sınırları bir kılavuz olarak
  değerlendirin. Kerblerin veya çarpışma sınırlarının tam yerini
  göstermezler.
  Analiz sekmesinde, eşleşen yerel bir yol dosyası uygulamayla birlikte gelen
  kenarlara göre önceliklidir. Örneğin Blackwood GP için `BL1.pth` dosyasının
  bir kopyasını veri klasörünüzün `smx` alt klasörüne koyun.
- **Viraj numaraları** seçeneği, virajları bitiş çizgisinden başlayarak
  sayar. Numaralar virajların dış tarafında ve **Yükselti** panelinde
  görünür. Hafif yön değişiklikleri numarasız kalabilir.
- **Bitiş çizgisi ve sektörler** seçeneği, bitiş çizgisini ve sürüş yönünü
  beyaz, mevcut tüm ara zaman çizgilerini açık gri renkte gösterir.
  Bir kayıtta ara zamanlar yoksa harita, tur zamanlarını değiştirmeden
  eşleşen bir pist düzeninin kontrol noktalarını kullanabilir. Canlı
  haritalar, seansın InSim tarafından bildirilen kontrol noktalarını kullanır.
- **Teorik çizgi** seçeneği başlangıçta kapalıdır. O pist düzeni için
  uygulamayla birlikte gelen tabloları kullanır. Yol gösterici niteliktedir;
  aracınız için en hızlı turu öngöremez. Etkinleştirilmesi, kaydedilen
  turlar arasındaki zaman karşılaştırmasını değiştirmez.

#### 13.1.3. Bir karşılaştırmayı oynatma

Haritanın altındaki çubuk referans turu oynatır. Diğer turların üzerindeki
noktalar, her kaydın kendi zamanlamasını izler. Tüm turların ortak bir pist
konumu varsa turlar, paylaştıkları ilk konumda senkronize edilir. Aksi halde
her biri kendi dosyasının başından başlar.

- Bir noktayı incelemek için oynatın, duraklatın veya kaydırıcıyı sürükleyin.
  Grafik imleci, etkin eksene göre referansı izler.
- Hız kontrolleri 0,25× ile 8× arasında seçim yapmanızı sağlar. Tur sonunda
  baştan başlaması için **Döngü** kutusunu işaretleyin.
- Başa veya sona atlamak oynatmayı duraklatır. Durdurmak imleci gizler.
  Seçimi değiştirmek oynatmayı sıfırlar.

### 13.2. Yükselti

**Yükselti** paneli, metre cinsinden yüksekliği tur içi konuma göre çizer.
Pistin tek bir profilini çizer. Pist geometrisi eksikse, yükseklik ve konum
verisi içeren bir tur varsa onu kullanır. Bir nokta, grafik imlecinin
konumunu gösterir.

- Üstteki numaralar, haritadaki virajlara karşılık gelir. Kesikli çizgiler
  bitiş çizgisini, noktalı çizgiler ara zamanları gösterir.
- Turuncu üçgenler, profile göre yolun 60 m’den azının görüldüğü kör
  tepeleri işaretler. Bu, pist geometrisine dayalı bir tahmindir.
- Fare tekerleğiyle yakınlaştırın, kaydırmak için sürükleyin. Profilin
  tamamına dönmek için çift tıklayın.

Araziyi eklemek için ortamın `.smx` modelini veri klasörünüzün `smx` alt
klasörüne koyun (bölüm 16). Geometri ve model eşleştiğinde gri bir bant,
pistten en fazla 25 m uzaktaki zemin yüksekliklerini gösterir. Renkli şerit
asfaltı, kerbi, kaçış alanını ve çimi birbirinden ayırır. Sağ eksen, yanal
eğimi derece cinsinden gösterir. Yükseklik profilini model olmadan da
kullanabilirsiniz.

[Bölümlere dön](#bölümler)

## 14. Menüler ve tekrarları içe aktarma

### 14.1. Dosya

- **Çalışma alanı aç…** (<kbd>Ctrl</kbd>+<kbd>O</kbd>), turların okunduğu ve
  kaydedildiği klasörü değiştirir.
- **Tur klasörleri…**,
  [turların kaydedildiği klasörleri](#44-turları-klasörlere-ayırma) gösterir.
- **Kayıtları yenile** (<kbd>F5</kbd>), dosyaları yeniden tarar.
- **Tur önbelleğini temizle** komutu, önbelleğe alınmış hesaplamaları siler
  ve ne kadar yer açıldığını bildirir. Orijinal CSV dosyalarına dokunulmaz.
  Studio kanalları yeniden hesaplarken her turun ilk açılışı daha uzun
  sürebilir.
- **RAF içe aktar…** komutu, bir tekrardaki tek bir turu dönüştürür.
- **Çıkış** (<kbd>Ctrl</kbd>+<kbd>Q</kbd>), Studio’yu kapatır.

Bir LFS tekrarından tur içe aktarmak için şu adımları izleyin.

1. Tekrarı oynatın. İstediğiniz turdan bir önceki tur sırasında LFS’de
   <kbd>Esc</kbd> tuşuna basın ve “Output lap data” seçeneğini belirleyin.
   Sonraki turun bitiş çizgisinden bitiş çizgisine kadar oynamasını bekleyin.
2. RAF dosyasını `data\raf` klasöründen LFS dışındaki bir klasöre kopyalayın.
   Orijinal dosyayı saklayın.
3. **Dosya → RAF içe aktar…** komutuyla kopyanızı seçin. Dönüştürmeyi
   **İptal** düğmesiyle durdurabilirsiniz. Studio, turu pistinin ve aracının
   klasörüne kaydeder ve **İçe aktarılan** olarak işaretler.

RAF turlarında yakıt, sıcaklıklar, gösterge paneli ışıkları, direksiyon
torku ve lastik kayması gibi sinyaller bulunmaz. Bir grafik bunlara bağlıysa
eksik bir değeri dosyanın bir sınırlaması olarak değerlendirin. Boşluk, sıfır
anlamına gelmez.

### 14.2. Görünüm

**Tam ekran** (<kbd>F11</kbd>) Studio’nun tüm ekranı kaplamasını sağlar; aynı
tuş pencereyi geri getirir. **Tur seç**, üst çubuktaki düğme gibi tur
listesini açar. Panelleri tek tek göstermek veya gizlemek için menüdeki panel
girişlerini kullanın. **Düzeni sıfırla** komutu orijinal yerleşimi geri
yükler. **Dil** menüsü dili değiştirir; değişiklik yeniden başlatmada geçerli
olur. **Mühendis düğmesi**, [kendi asistanınıza](#20-kendi-asistanınız) giden
düğmeyi gösterir veya gizler.

### 14.3. Kişiselleştirme

**Kişiselleştirme → Tema** menüsünde on üç tasarım arasından seçim yapın.
Studio, **LFS Race Engineer** temasıyla başlar. Ayrıca **Aurora**,
**90’lar**, **Tek koltuklu**, **Ralli**, **Zümrüt**, **Neon**, **Grafit**,
**Karbon**, **Teknik çizim**, **Voltaj**, **CESAV** veya **LFS** temalarından
birini de seçebilirsiniz. **LFS** teması, oyunun logosundaki siyah, mavi ve
altın renklerini ve overlay harflerini kullanır. Her tema **Koyu mod** ve
**Açık mod** seçeneklerini destekler. Studio değişiklikleri hemen uygular ve
seçimlerinizi hatırlar.

Gözlemci sayfası, Studio’nun temasını ve açık veya koyu modunu sayfayı
yenilemeye gerek kalmadan izler ve menü çubuğundaki görüntüyü kendi
başlığında gösterir. Haritalara ve videoya filtre uygulanmaz.

**Özel tema** ile kendi renklerinizi ve yazı tiplerinizi seçersiniz.
**Kişiselleştirme → Tema** menüsünde **Özel temayı düzenle…** öğesini seçin,
**Temel alınan tema** altında başlangıç noktası olacak tasarımı belirleyin,
ardından arka planı, panelleri, menü çubuğunu, vurguyu ve üç metin rengini,
ayrıca başlıklar, metin ve rakamlar için yazı tiplerini ayarlayın. Studio her
değişikliği anında gösterir ve bir metin renginin kontrastı düşük olduğunda
sizi uyarır. Daha hızlı ve daha yavaş zamanlar ya da uyarılar gibi bir anlam
taşıyan renkler renk tonunu korur; yalnızca açıklıkları ayarlanır.
**Bu tasarımdan yeniden başla** düğmesi, seçilen tasarımın renklerini ve yazı
tiplerini geri yükler. Bir temayı paylaşmak için **Tema dosyasını kaydet…**
ve **Tema dosyası aç…** seçeneklerini kullanın. Dosya yalnızca renkleri ve
yazı tipi adlarını içerir. On üç yerleşik tema kullanılabilir olmaya devam
eder. Bunlardan birini ya da **Koyu mod** veya **Açık mod** seçeneğini
seçtiğinizde özel temanız daha sonra kullanılmak üzere kayıtlı kalır.
Gözlemci sayfası özel temanızı da izler.

Menü çubuğuna kendi görüntünüzü yerleştirmek için **Özel görüntü** altında
**Görüntü seç…** öğesini seçin. En fazla 8 MB ve 25 megapiksel boyutunda bir
PNG, JPG veya WebP dosyası kullanın. Studio, yerel profilinizde küçük bir
kopya saklar. Temayı değiştirdiğinizde görüntü korunur. Görüntüyü gizlemek
için **Görüntü yok** öğesini, varsayılan logoyu geri yüklemek için
**Live for Speed** öğesini seçin. Gözlemci sayfasının başlığı da aynı
görüntüyü gösterir. Sayfayı açabilen herkes, İnternet üzerinden bağlanan
konuklar dahil, bu görüntüyü görür.

Windows’ta Studio, açılışta kısa bir ses çalar. Bunu kapatmak için
**Kişiselleştirme → Başlangıç sesi** seçeneğinin işaretini kaldırın.

### 14.4. LFS’yi yapılandır…

InSim bağlantısını kontrol etmek ve sohbet komutunu kopyalamak için
**Kişiselleştirme** menüsünün yanındaki **LFS’yi yapılandır…** öğesini seçin.
`cfg.txt` ayarları için **Pilot / Mühendis** seçeneğini, yalnızca zamanlama
için **Seyirci** seçeneğini belirleyin.
[LFS’ye bağlanma](#2-lfsye-bağlanma) bölümüne bakın.

**Kayıt ayarları…** öğesi,
[kayıt ve iletme seçeneklerini](#9-seans-kaydetme) açar.

### 14.5. Yardım

- **Kanal rehberi…** (<kbd>F1</kbd>), sinyalleri, birimlerini ve nasıl
  yorumlanacaklarını açıklar.
- **Kullanım kılavuzu…** (<kbd>Shift</kbd>+<kbd>F1</kbd>), bu kılavuzu açar.
- **Mühendisinize sorun…**, [kendi asistanınızın](#20-kendi-asistanınız)
  kartını açar.
- **Hakkında** öğesi, sürümü ve varsa derleme ayrıntılarını, ayrıca projeyi
  desteklemek için Bitcoin ve Ethereum adreslerini gösterir.

[Bölümlere dön](#bölümler)

## 15. Araç verileri

Bazı kanallar (yük transferi, sürtünme kullanımı, denge) araçla ilgili birkaç
sayıya ihtiyaç duyar; pilot dahil kütle, dingil mesafesi, iz genişlikleri,
ağırlık merkezinin yüksekliği, ağırlık dağılımı, tahrik tekerlekleri ve
lastiklerin tutuşu bunlar arasındadır. LFS’nin gönderdiği verilerin
grafikleri, tur karşılaştırması ve sektörler bu sayılara bağlı değildir.

Bu sayılar şu sırayla dört yerden gelir. Her kaynak yalnızca kendi sağladığı
alanları değiştirir. Diğer tüm alanlar önceki değerlerini korur.

1. Uygulamanın içindeki, LFS’nin 20 aracını içeren tablo. Kütle, lfs.net’te
   yayımlanan değere 70 kg’lık bir pilotun eklenmesiyle elde edilir. Geometri
   ve tutuş değerleri tahmindir.
2. `CAR_info.bin` dosyasının bir kopyası. Araç verilerini dışa aktarmak için
   LFS garajında <kbd>O</kbd> tuşuna basın. Dosyayı oyunun `data` klasöründen
   `%LOCALAPPDATA%\LFS Race Engineer\car_info` klasörüne kopyalayın. Gerekirse
   hedef klasörü oluşturun ve orijinal dosya adını koruyun.
3. Kendi dosyanız: veri klasöründeki (bölüm 16) `cars.json`. Bir araç için
   geçerli olmasını istediğiniz değerleri buraya yazarsınız.
4. Araç pistte hareketsiz dururken kütleyi ve ağırlık dağılımını ölçen bir
   kalibrasyon. Komut satırından çalıştırılır (`lfs-telemetry calibrate`) ve
   projenin README dosyasında açıklanır. Bu komut kaynaktan kurulumla gelir,
   Windows yükleyicisiyle gelmez.

Bunların hiçbirinin tanımadığı bir araç, örneğin bir mod, siz onu `cars.json`
dosyasına ekleyene, dışa aktarılan verisini `car_info` klasörüne kopyalayana
veya aracı kalibre edene kadar genel bir tek koltuklu aracın değerlerini alır.

Tanınmayan bir aracı karşılaştırırken önce hız ve fren girdisi gibi ölçülen
kanallara bakın. Araç verilerini kontrol edene kadar yük transferini ve
sürtünme kullanımını tahmin olarak değerlendirin.

[Bölümlere dön](#bölümler)

## 16. Dosyalar ve yedekler

Kayıtlar, çalışma alanında
[pist, araç ve stint klasörlerine](#44-turları-klasörlere-ayırma) kaydedilir.
Varsayılan çalışma alanı `Documents\LFS Race Engineer` klasörüdür. Grafik PNG
ve CSV dosyaları, dışa aktarırken seçtiğiniz konuma kaydedilir. Bir turun
tamamını yeniden analiz etmek veya paylaşmak için kayıt CSV dosyalarını
saklayın.

Windows’ta ayarlarınızı bulmak için Dosya Gezgini’nin adres çubuğuna
`%LOCALAPPDATA%\LFS Race Engineer` yolunu yapıştırın.

| Ne | O klasördeki yeri |
| --- | --- |
| pencere, dil, görünüm, kayıt ve overlay ayarları | `settings.ini` |
| seçtiyseniz, menü çubuğundaki özel görüntünüzün küçük resmi | `studio-header.png` |
| geri alınabilmesi için, her kurulumdaki son OutSim ve OutGauge değişikliği | `telemetry-*.json` |
| Studio’nun değiştirdiği her Crew Chief profilinin son beş sürümü | `crew-chief` |
| kaydettiğiniz telemetri görünümleri | `workbooks` |
| araç verileriniz ve kalibrasyonlarınız | `cars.json` |
| LFS’nin dışa aktardığı araç verilerinin kopyaları | `car_info` |
| isteğe bağlı yol dosyaları ve arazi modelleri | `smx` |
| eski veri klasörü, harita tarafından kullanılmaz | `knw` |
| bir pist görüntüsü için ayarladığınız konum | `track_overlays.json` |
| tur önbelleği (güvenle silinebilir) | `cache` |
| Studio’nun [asistanınızla](#203-akılda-tutulması-gerekenler) paylaştıkları, son seanslar dahil | `assistant` |
| günlük | `logs\studio.log` |
| varsa, beklenmeyen kapanmalara ilişkin tanılama bilgileri | `logs\studio-crash.log` |
| asistanınızın bağlantısının günlüğü | `logs\assistant.log` |
| isteğe bağlı özel pist görüntüleri ve yarış çizgisi tabloları | `tracks` ve `racing_lines` |

Çalışmalarınızı taşımak için kaydı durdurun, Studio’yu kapatın ve hem çalışma
alanını hem de veri klasörünü kopyalayın. Başka bir yere kaydettiğiniz dışa
aktarımları da ekleyin. Kayıtlarınızın yolunu değiştirirseniz yeni klasörü
açın ve eski yolu gösteren referansları yeniden seçin.

Bir sorun bildirirken **Hakkında** penceresindeki sürümü, yaklaşık saati ve
soruna yol açan adımları ekleyin. Günlüğün yalnızca ilgili bölümünü paylaşın.
Paylaşmadan önce günlükte adlar, kişisel yollar ve ağ adresleri olup
olmadığını kontrol edin.

[Bölümlere dön](#bölümler)

## 17. Üç pratik iş akışı

### 17.1. Bir virajda iki turu karşılaştırma

1. **Kayıtlar** panelini araca ve piste göre filtreleyin. Temiz bir uçan
   tura tıklayın, ardından karşılaştırılacak turu işaretleyin. Hangi turun
   **(ref.)** işaretini taşıdığını kontrol edin.
2. **Özet** sekmesini açın. Farkın değiştiği bir viraj seçin ve pistteki
   yerini bulmak için [haritayı](#13-pist-haritası-ve-yükselti) kullanın.
   Frenleme noktasını, apeks yakınındaki hızı ve tam gaza dönüşü
   karşılaştırın.
3. Viraj boyunca farktaki değişimi okuyun. Viraja 0,30 s geride girip
   virajdan 0,10 s geride çıkıyorsanız o bölümde 0,20 s kazanmışsınızdır.
   Çıkış hızınızın etkisini görmek için ardından gelen düzlüğe bakın.
4. Seçili viraj için **Frenler**, **Motor** veya **Yol tutuş dengesi**
   sekmesini açın. Aynı durumun tekrarlanıp tekrarlanmadığını görmek için
   başka bir temiz turla karşılaştırın. Bunu göstermek için bir PNG,
   gösterilen değerler için bir CSV dışa aktarın.

### 17.2. Uzun bir sürüşü inceleme

1. Tek bir sürüşe ait ayrı tur dosyalarını seçin. Seans dosyasını dışarıda
   bırakın ve duruşlardan, trafikten veya kesintilerden etkilenen turları
   belirleyin.
2. Tur zamanlarını yakıt ve lastik eğilimleriyle birlikte izlemek için
   **Stint** sekmesini kullanın. Mümkünse benzer yakıt seviyelerindeki
   turları karşılaştırın. İstikrarın nerede değiştiğini görmek için
   **Sektörler** sekmesine geçin.
3. Tekerlekler arasındaki farklar için **Lastikler**, **Süspansiyon** ve
   **Amortisörler** sekmelerine bakın. **Amortisörler** sekmesinde belirli
   iki turu karşılaştırmak için önce o ikisini seçin.
4. Analiz sayfalarında bulunmayan bir sinyal için **Telemetri kanalları**
   sekmesini açın, **Boş görünüm** seçeneğini belirleyin, grafiği seçin ve
   ihtiyacınız olan kanalları işaretleyin. Bir sonraki sürüşte kullanmak için
   görünümü kaydedin.

### 17.3. Canlı göstergelerle sürüş

1. **Overlay** sekmesinde bir katmanı önizleyin, işaretleyin, ardından
   yerleştirip kilitleyin. **Gözlemci** paylaşımını yalnızca sayfasını
   kullanmayı düşünüyorsanız etkinleştirin.
2. CSV kaydetmeden canlı veri almak için **● KAYIT** düğmesine basmadan önce
   **Yalnızca overlay (CSV kaydı yok)** seçeneğini işaretleyin. Sürün ve hız
   ile vitesin tepki verdiğini kontrol edin. Seansı kaydetmek istiyorsanız bu
   seçeneğin işaretini kaldırın.
3. Sürüşten sonra **■ DURDUR** düğmesine basın. Gözlemci sayfasını
   paylaştıysanız **Gözlemci** sekmesinde paylaşımı durdurun. Bir sonraki
   sürüşten önce kayıt modunuzu kontrol edin.

[Bölümlere dön](#bölümler)

## 18. Sorun giderme

| Gördüğünüz durum | Nedeni | Yapılması gereken |
| --- | --- | --- |
| Işık turuncu kalıyor | Studio, InSim’i bekliyor veya yeniden bağlanıyor | Işığın yanındaki mesajı okuyun. **Kayıt ayarları…** penceresinde **InSim portu** değerini kontrol edin. InSim kapalıysa LFS’de <kbd>T</kbd> tuşuna basın ve Studio’da gösterilen komutu girin (varsayılan olarak `/insim 29999`). |
| LFS açıkken ışık gri kalıyor | Studio, LFS’yi algılamadı | LFS’de <kbd>T</kbd> tuşuna basın ve **LFS’yi yapılandır…** penceresinde gösterilen komutu girin. |
| Işık kırmızı ama hiçbir şey kaydedilmiyor | Araç henüz hareket etmedi, aracı dış görünümden izliyorsunuz veya LFS, OutSim ve OutGauge verisi göndermiyor | Kokpit görünümünde yola çıkın. Yine de hiçbir şey kaydedilmiyorsa **Kayıt günlüğü** panelini okuyun ve LFS kapalıyken `cfg.txt` dosyasındaki girişleri kontrol edin (bölüm 2.1). |
| Kayıt, bir portla ilgili hata vererek hemen sona eriyor | Portu başka bir kayıt veya başka bir program kullanıyor | Diğer programı kapatın veya portu **Kayıt ayarları…** penceresinde ve LFS’de değiştirin. |
| Bir turda tekerlek kanalları yok ve tur mesafeye göre çizilemiyor | LFS, temel OutSim paketini gönderiyor | LFS’yi kapatın, `cfg.txt` dosyasında `OutSim Opts 1ff` satırının bulunduğunu kontrol edin ve yeni bir tur kaydedin. |
| `cfg.txt` dosyasındaki değişiklikler kayboldu | LFS, kapanırken dosyayı yeniden yazdı | Düzenlemeden önce LFS’yi kapatın, ardından bölüm 2.1’deki adımları yineleyin. |
| Önceki OutSim ve OutGauge ayarlarını geri yüklemek istiyorsunuz | Bir yapılandırma değişikliğinin geri alınması gerekiyor | LFS’yi kapatın. Otomatik kurulumda aynı klasörü seçin ve **Geri al** işlemini onaylayın. Elle yapılan düzenlemelerde yedeğinizi geri yükleyin. |
| **● KAYIT** hemen başarısız oluyor | Çalışma alanı, yazma izninizin olmadığı bir klasör | **Dosya → Çalışma alanı aç…** komutuyla başka bir klasör seçin. |
| Overlay pencereleri LFS’nin üzerinde görünmüyor | LFS, özel tam ekranda çalışıyor | [Bölüm 10.4’e](#104-tam-ekranda-lfs) bakın. |
| Overlay **VERİ YOK** yazısını gösteriyor | Kayıt durdu veya örnekler artık gelmiyor | [Bağlantı ışığını](#92-bağlantı-ışığı) ve günlüğü kontrol edin. Kayıt durmuşsa **● KAYIT** düğmesine basın. |
| Harita veya trafik katmanı **Pist referansı kullanılamıyor** mesajını gösteriyor | Studio bu pist düzenini tanımıyor | Pist kodunu kontrol edin. Hem [canlı harita](#108-canlı-harita-ve-renkler) hem de trafik katmanı o pist düzeni için bir referansa ihtiyaç duyar. |
| **Pist konumu kullanılamıyor** mesajı görünüyor | Pist tanınıyor ancak geçerli konumlar eksik | InSim’i kontrol edin ve pilotun pistte olduğundan emin olun. Trafikteki **Kısmi veri** ifadesi, bazı konumların eksik veya yaklaşık olduğu anlamına gelir. |
| Analiz haritasında görüntü veya teorik çizgi yok | Katman kapalıdır veya pistte bu veriler yoktur: BL1X gibi açık bir düzenin teorik çizgisi yoktur | **Katmanlar** menüsünü açıp işaretleyin. Turlar yine de çizilir. |
| Yükselti paneli arazinin kapalı olduğunu bildiriyor | Model eksik veya okunamıyor | Veri klasörünüzdeki `.smx` dosyasını kontrol edin (bölüm 13.2). Yükseklik profili yine de çalışır. |
| Bir modda yük transferi veya sürtünme kullanımı yanlış görünüyor | Uygulama aracı tanımıyor | Bölüm 15’e bakın. |
| Studio bir güncellemeden sonra açılışta kapanıyor | Kaydedilmiş panel düzeni uyumsuz olabilir | Sürümü ve [günlükleri](#16-dosyalar-ve-yedekler) kontrol edin. `settings.ini` dosyasını ve kayıtlarınızı saklayın. |
| Windows açılışta ağ erişimi için izin istiyor | Gözlemci, paylaşımda bıraktığınız bir sayfayı sürdürüyor olabilir | [Gözlemci](#12-gözlemci-sekmesi) modunu kontrol edin. Kayıtlı turları incelerken paylaşımı kapatabilirsiniz. |
| Klasör boş görünüyor | Bir filtre dosyaları gizliyor, tarama hâlâ sürüyor veya yanlış klasör açık | Filtreyi temizleyin, **Kayıtlar** panelindeki yolu kontrol edin ve <kbd>F5</kbd> tuşuna basın. Grafik dışa aktarımlarının değil, kayıt dosyalarının bulunduğu bir klasör seçin. |
| Karşılaştırma farklı bir tur kullanıyor | Bu araç ve pist için bir referans sabitlenmiş | Listede yıldızı arayın ve [referansı](#4-tur-seçme-ve-referans-belirleme) kontrol edin. |
| Tur sayısı sayfalar arasında farklı | Bir referans seçimin dışında olabilir ve bazı turlar en iyi zamanı belirleyemez | Kutuları, dosya türlerini ve yükleme ilerlemesini kontrol edin. |
| Canlı veriler görünüyor ama CSV kaydedilmiyor | Yalnızca overlay modu etkinleştirilmiş | Durdurun, **Yalnızca overlay (CSV kaydı yok)** seçeneğinin işaretini kaldırın ve yeniden başlatın. Önceki turlar kaydedilmedi. |
| **Bayraklar** lambaları yanmıyor | O anda gösterilen bir bayrak yok veya InSim bağlantısı kesilmiş | Önizlemede iki lambayı da yanarken görmek için katmanı seçin, ardından [bağlantı ışığını](#92-bağlantı-ışığı) kontrol edin. |
| Gözlemci açılıyor ama veriler güncellenmiyor | Sayfa kullanılabilir durumda ancak yeni zamanlama verisi yok | InSim bağlantısını kontrol edin. Bir kayıt sürüyorsa gelen örnekleri de kontrol edin. Başka bir ekranda izliyorsanız gösterilen adresi ve portu da kontrol edin. |
| Sektör farkları eksik | Bir sektör zamanı eksik veya turlar eşleşmiyor | [Seans referansını](#124-sektörleri-canlı-karşılaştırma) kontrol edin. Yarışta, iki aracın da aynı turda aynı ara zaman noktasını geçmesini bekleyin. |
| Tempo ortalaması ve tutuş eğilimi kayboldu | Pite giriş, pilot değişimi veya veri boşluğu seriyi kesintiye uğrattı | [Pilot panelini](#123-gözlemlenen-pilot-paneli) kontrol edin. Ortalama için art arda üç zamanlı tur, eğilim için art arda dört tam tur gerekir. Pilot değişiminden sonra lastiklerin çizgileri yeniden başlar. |
| Zamanlama çalışıyor ama video yok | Videonun kendi bağlantısı vardır | Yerel ağda, Studio’nun [video kodunu](#canlı-video-paylaşma) oynatıcıya girin. Videolu bir [internet daveti](#sayfayı-internet-üzerinden-paylaşma) için **Canlı izle** seçeneğini belirleyin. LFS penceresini açık ve görünür tutun. |
| Kod reddediliyor | Kodun süresi doldu veya kod diğer bağlantı yöntemine ait | Yerel video kodu oynatıcıya girilir. İnternet erişimi için ev sahibi, konuğun kodunu Studio’ya girer. Geri sayım bittiyse yeni bir kod isteyin. |
| Harita, videodakinden farklı bir aracı takip ediyor | Haritanın hedefi ve LFS kamerası birbirinden bağımsızdır | Kendi haritanız için **Haritada takip et** seçeneğini kullanın. **Reji** panelinde başka bir pilot seçmek, yayını izleyen herkesi etkiler. |
| **Sonraki pit stop** bölümü görünmüyor | Pit kontrolü kullanılamıyor veya izin verilmemiş | Studio’da [pilot ve pit izinlerini](#sonraki-pit-stop-f12) kontrol edin. Pilot değişimi sırasında, yerel pilotun pistte aynı araca dönmesini bekleyin. |
| **Pist kenarı** bir duvar, tel örgü veya ağaç gösteriyor | Studio bu kameraları pistin çizgisine göre yerleştirir ve pistin kenarında ne olduğunu bilemez | O kamera yayındayken **Bu kamerayı atla** düğmesine basın. Bölümünü komşuları kapatır; **Tümünü geri al** onu geri getirir. |
| **Pist kenarı** soluk görünüyor | Pistin çizgi tablosu yok: açık konfigürasyon veya çok kısa tur | Pist çizgisine ihtiyaç duymayan **Önden**, **Yandan** veya **Alçak** çekimlerini kullanın. |
| **Monitör** içinde **Grafikler** düğmesi yok | Grafikler videonun üzerine çizilir ve mühendis sayfasında bulunmaz | Videoyu izleyici modunda başlatın; düğme görüntüyle birlikte görünür. |
| Asistanınız turlarınızı görmüyor | Ayarlarını yeniden okumamış veya izin almamış | Onu tamamen kapatın, yeniden açın ve yeni bir konuşma başlatın. [Mühendis kartı](#201-bağlama) neyin eksik olduğunu söyler. |

[Bölümlere dön](#bölümler)

## 19. Sonuçları yorumlama

- Delta, belirli bir tura göre kazanılan veya kaybedilen süreyi ölçer. Lastik
  durumu, yakıt, trafik ve sürüş çizgisi sonucu değiştirebilir. Bir sonuca
  varmadan önce birden fazla temiz turu kontrol edin.
- Teorik en iyi tur, geçerli en hızlı sektörleri toplar. Bu sektörler farklı
  turlardan gelebilir; bu nedenle toplamı, olası kazançların yerini bulmak
  için kullanın. Çıkışları ve girişleri birbirine bağlayıp bağlayamadığınızı
  kontrol edin.
- Otomatik bağlantı ve VR testleri, LFS’yi ve SteamVR’ı simüle eder.
  Bilgisayarınızdaki sonuçlar VR başlığına, sürücü yazılımına ve ekran moduna
  da bağlıdır. [VR yansıtması](#11-vr-yansıtması) bölümüne bakın.
- Araç verisi okuyucusu, doğrudan LFS’den dışa aktarılmış bir dosyayla henüz
  doğrulanmadı.
- Kesikli teorik çizgi, aracın tamamı yolun içinde kalacak biçimde en yumuşak
  yayları izler. Onu kesintisiz kayıt çizgileriyle karşılaştırın. Belirli bir
  araç için en iyi çizgi lastiklere, trafiğe ve bir sonraki viraja da bağlıdır.
- Pist görüntüleri, LFS geliştiricilerinin kendi forumlarında yayımladığı
  görüntülerdir. Onlara aittir ve bu uygulamanın lisansı dışındadır.

[Bölümlere dön](#bölümler)

## 20. Kendi asistanınız

Bu bilgisayarda ChatGPT veya Claude gibi bir asistan kullanıyorsanız
turlarınızı ve yarışlarınızı okuyabilir, onları bir pist mühendisi gibi
sizinle birlikte gözden geçirebilir. Soruyu onun kendi penceresinde yazarak
veya sesle sorarsınız; yanıtı da orada, sizin verilerinizle verir. Yalnızca
siz bir şey sorduğunuzda okur.

### 20.1. Bağlama

1. Pencerenin sağ altındaki yuvarlak mühendis düğmesine basın veya **Yardım →
   Mühendisinize sorun…** seçeneğini kullanın.
2. Kart, bu bilgisayardaki asistanları listeler. Sizinkinin yanındaki
   **Bağlan** düğmesine basın. Studio kendini o asistanın ayarlarına ekler,
   öncekilerin bir kopyasını yanına bırakır ve başka hiçbir şeyi değiştirmez.
3. Kartın hâlâ istediği adımı yapın. Asistanların çoğu ayarlarını yalnızca
   açılırken okur: sizinkini tamamen kapatın, saatin yanında simgesi varsa
   ona da sağ tıklayıp çıkın ve yeniden açın.

Studio şunları bağlar: ChatGPT, Claude, Claude Code, Antigravity, GitHub
Copilot, Grok Build, LM Studio Bionic ve LM Studio. Son ikisi,
bilgisayarınızda çalışan modellerle yanıt verir.

Yerel MCP sunucularını kullanabilen diğer asistanlar için **Başka bir
asistan** satırındaki **Nasıl yapılır** düğmesine basın ve ayarları oradan
kopyalayın. Bazıları aynı işi yapan
[eklentiyi](https://github.com/fermga/LFS-Race-Engineer/tree/main/plugin) de
kabul eder. Bu iki yoldan biriyle gelen bir asistan önce sizden izin istemek
zorundadır. Düğme turuncu yanar ve kart kimin istediğini söyler: **İzin ver**
veya **Şimdi değil** düğmesine basın.

Tarayıcıda açtığınız bir asistan bilgisayarınızdakileri okuyamaz. Yerel
sunucu kabul etmeyen Windows uygulamaları da okuyamaz; Gemini ve Microsoft
Copilot uygulamaları bunlardandır.

### 20.2. Soru sorma

Kart, asistanın o anda neyi okuyabildiğini söyler: ekrandaki tur ve viraj,
süren seans veya kaydettiğiniz her şey. O an için üç yaygın soru sunar; kendi
sorunuzu yazıp **Sor** düğmesine de basabilirsiniz. Asistan soru yazılmış
olarak açılır, siz gönderirsiniz. Bu şekilde açılamıyorsa soru, yapıştırmanız
için kopyalanır.

Kart yalnızca bir kısayoldur. Asistana gidip doğrudan da sorabilirsiniz;
Studio kapalıyken de olur. Sürerken, varsa uygulamasının sesli özelliğini
kullanın.

| Ne sorabilirsiniz | Neyi okur |
| --- | --- |
| Bir tur | Başka bir tura göre nerede zaman kazanıp kaybettiği, her viraj, lastikler, frenler, amortisörler, denge ve istediğiniz kanal |
| Bir stint | Tempo ve ne kadar istikrarlı olduğu, yakıt, lastikler ve sürekli zaman kaybettiğiniz virajlar |
| Bütün sürüşünüz | Açık olsun olmasın, tur klasörünüzdeki her şey: pistler, araçlar, en iyi turlar ve ilerlemeniz |
| Süren seans | Studio açık ve LFS’ye bağlıyken sıralama, farklar, yakıt, lastikler, pit stoplar ve her pilotun başına gelenler |
| Önceki seanslar | Son seansların sıralaması, turları ve olanlar |
| Studio | Bir şeyin nasıl yapıldığı, bu kılavuza göre. Size bir turu veya virajı göstermesini isteyin; onu Studio’da açar |

İlk okuyuşlarında asistan sizden izin isteyebilir. Sürerken onunla
konuşacaksanız orada bir daha sorulmamasını seçin.

### 20.3. Akılda tutulması gerekenler

- Okur ve değiştirebileceği tek şey Studio’nun ekranda gösterdikleridir. Bir
  araç ayarına, tura veya uygulama ayarına dokunamaz, pit stop isteyemez,
  araç süremez.
- Okudukları, onunla yaptığınız konuşmanın geri kalanı gibi o asistanın
  şirketine gider. Başka pilotların da olduğu bir seansta buna adları da
  dahildir. Bilgisayarınızda çalışan bir modelle her şey orada kalır.
- Bir asistan bağlıyken Studio, kaydettiğiniz seanslarda olanları pilotlarının
  adlarıyla birlikte bu bilgisayarda tutar; böylece sonradan onlar hakkında soru
  sorabilirsiniz. Son dokuz seansı saklar ve **Bağlantıyı kes** bunları siler.
- Yanılabilir. Bir yanıtın dayandığı sayıları isteyin ve sürüşünüzü veya araç
  ayarınızı değiştirmeden önce bunları grafiklerde kontrol edin.
- **Bağlantıyı kes** iznini hemen geri alır ve Studio’yu ayarlarından siler.
  **Asistanı değiştir** başka birine geçer.
- LFS Race Engineer’ı güncellerken kurulum programı, dosyaları değiştirmek
  için bağlantıyı keser. Ardından asistanı yeniden açın.
- Düğmeyi ekranda istemiyorsanız **Görünüm → Mühendis düğmesi** seçeneğinin
  işaretini kaldırın. **Yardım → Mühendisinize sorun…** kartı yine açar.

[Bölümlere dön](#bölümler)
