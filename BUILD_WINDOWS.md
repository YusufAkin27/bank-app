# Windows'ta kurulum ve çalıştırma

> Bu betikler Windows'ta ve Unreal Engine içinde henüz hiç çalıştırılmadı. İlk denemede hata çıkması olağandır.
> Bir sorun olursa `Saved\BlindSpot\report_for_claude.zip` dosyasını sohbete ekleyin; nedeni o dosyadan bulunur.

Üç ayrı yol var:

| Amaç | Dosya | Visual Studio gerekir mi? |
|---|---|---|
| Yalnızca 207 koridorunu Unreal'da görmek ve içinde yürümek | `Tools\CORRIDOR_PREVIEW.bat` | Hayır |
| Oyunun tamamını kurmak | `Tools\ONE_CLICK_SETUP.bat` | Evet |
| Blender sahnelerinden 4K görsel üretmek (Unreal gerekmez) | `KorNokta\Scripts\RENDER_4K.bat` | Hayır |

**Önce koridor ön izlemesini çalıştırın.**

## 1. Hazırlık

1. **Unreal Engine 5.8:** Epic Games Launcher > Unreal Engine > Library > Engine Versions (+) > 5.8 > Install. Daha eski bir 5.x kuruluysa betik onu kullanır ve uyarır; 5.6 öncesi önerilmez.
2. **Projeyi indirin:** GitHub sayfasında yeşil **Code** düğmesi > **Download ZIP**. ZIP'i `C:\BlindSpot` gibi **kısa** bir klasöre **tamamen çıkarın**. ZIP penceresinin içinden çalıştırmayın.
   Git kullanıyorsanız: `git clone <depo adresi> C:\BlindSpot`
3. Diskte en az 40 GB boş yer bırakın. Ekran kartı sürücünüz güncel olsun.

## 2. Koridor ön izlemesi

1. `Tools\CORRIDOR_PREVIEW.bat` dosyasına çift tıklayın. "Windows kişisel bilgisayarınızı korudu" uyarısı çıkarsa: **Ek bilgi > Yine de çalıştır**.
2. Unreal penceresi açılır, dokular ve modeller içeri aktarılır, ekran görüntüleri alınır, pencere kendiliğinden kapanır. **Bu sırada pencereye dokunmayın.** İlk çalıştırmada gölgelendiriciler derlendiği için uzun sürer.
3. Sonunda harita editörde açılır. Üstteki yeşil **Play** düğmesine (`Alt+P`) basın.
   `W A S D` yürü, fare ile bak, `Shift+F1` fareyi serbest bırak, `Esc` çık.
   `F` el feneri, `P` elektriği kes / geri ver, `L` şimşek. Tuşlar yalnızca bu ön izlemede ve editörün Play kipinde çalışır.
4. Sohbete şunu gönderin: `Saved\BlindSpot\report_for_claude.zip`
   Referansla yan yana görseller: `Saved\BlindSpot\Screenshots\Compare`
   `Screenshots` klasöründe ana kameranın el feneri, elektrik kesintisi ve şimşek halleri de bulunur.

Ön izlemede bilerek eksik olanlar: kapılar açılmaz (doğru açıda durur), lambalar titremez, yaratık ve ses yoktur. Bunlar C++ kodunu gerektirir. `F` ve `P` tuşları basit bir gösterimdir; oyundaki pil ve sigorta sistemi değildir. Yürüyüş sabit göz yüksekliğindedir.

Editörde denenebilecek ayarlar (alttaki **Cmd** satırına yazılır):

| Komut | Etkisi |
|---|---|
| `r.VolumetricFog.GridPixelSize 4` | Daha ince ışık huzmeleri, daha düşük FPS |
| `stat unit` | Kare süresini gösterir |
| `r.ScreenPercentage 67` | Daha yüksek FPS, TSR ile yükseltme |

Pencere gölgelerinin yumuşaklığı: haritada **Moon** ışığını seçin > Details > **Source Angle**. Büyük değer daha yumuşak kenar verir.

## 3. Oyunun tamamı

### 3.1 Visual Studio

Ücretsiz **Visual Studio 2022 Community**: <https://visualstudio.microsoft.com/tr/downloads/>

Visual Studio Installer > Değiştir (Modify) > İş yükleri:

- [x] C++ ile oyun geliştirme (Game development with C++)
- [x] C++ ile masaüstü geliştirme (Desktop development with C++)

Sağdaki listede: **MSVC v143 x64/x86 build tools (en yeni)** ve **Windows 11 SDK (10.0.22621 veya üstü)**.

### 3.2 Kurulum

1. `Tools\ONE_CLICK_SETUP.bat` dosyasına çift tıklayın. Sırayla: denetim, C++ derleme, varlıkların ve haritaların oluşturulması, ekran görüntüleri, rapor.
2. Yarıda kalırsa aynı dosyayı yeniden çalıştırın; tamamlanmış işler atlanır.
3. Oyunu başlatmak için: `Tools\play.bat`

### 3.3 Diğer dosyalar

| Dosya | Görevi |
|---|---|
| `Tools\collect_report.bat` | Son günlükleri `report_for_claude.zip` içinde toplar |
| `Tools\check_env.ps1` | Bilgisayarı denetler, hiçbir şeyi değiştirmez |
| `Tools\setup.ps1` | Ayrıntılı kurulum: `-Steps`, `-Maps`, `-SkipCompile`, `-Force` |
| `Tools\build.ps1 -Config Shipping` | Dağıtılabilir oyunu `Builds\` altına paketler |
| `Tools\run_tests.ps1` | Oyun mantığı testleri |

`.ps1` dosyalarını çalıştırmak için klasörde PowerShell açın:

```powershell
powershell -ExecutionPolicy Bypass -File Tools\build.ps1 -Config Development
```

Unreal başka bir klasördeyse, önce aynı pencerede:

```bat
set BS_ENGINE_DIR=D:\Epic Games\UE_5.8
Tools\CORRIDOR_PREVIEW.bat
```

## 4. Elle yapılacaklar

Kumaş maskesi ve gerekirse karakter LOD'ları için adımlar `setup_report.json` içindeki `characters > manual` bölümüne yazılır. Python'da kumaş verisi oluşturan bir işlev yoktur; bu adım yapılmasa da kumaşı iskeletteki etek kemikleri hareket ettirir.

Python ile Niagara parçacık sistemi kurulamaz. Oyun bunlar olmadan da çalışır; tarifleri `Saved\BlindSpot\setup_report.json` içindeki `fx > manual` bölümündedir:

- `NS_Rain`: oyuncunun çevresindeki yağmur. Pencere dışındaki yağmur ve camdaki damlalar materyalle yapılır, ayrıca iş gerektirmez.
- `NS_WaterRipple`: suya basınca sıçrama. Halkalar su materyalindedir.
- `NS_Dust`: tavandan dökülen toz. Havadaki ince toz ayrıdır ve betikle yerleştirilir.

## 5. Sık karşılaşılan sorunlar

| Belirti | Çözüm |
|---|---|
| "Unreal Engine 5 bulunamadı" | Motoru Epic Games Launcher ile kurun ya da `BS_ENGINE_DIR` ile klasörünü gösterin |
| "Visual Studio 2022 bulunamadı" veya "C++ derleyicisi eksik" | Bölüm 3.1. Yalnızca koridoru görmek için gerekmez |
| "dosya indirilmemiş (Git LFS işaretçisi)" | Depo klasöründe `git lfs install` ve `git lfs pull` |
| "The following modules are missing or built with a different engine version" | **No** deyin ve `ONE_CLICK_SETUP.bat` çalıştırın |
| Derlemede `C1060`, `C3859` veya "out of heap space" | Diğer programları kapatın, yeniden çalıştırın |
| "Out of video memory" ya da çökme | Tarayıcıyı ve oyunları kapatın. Editörde Settings > Engine Scalability Settings > **High** |
| Her şey gri ya da kareli görünüyor | Gölgelendiriciler hâlâ derleniyor; sağ alttaki sayacın bitmesini bekleyin |
| "Path too long" / dosya kaydedilemedi | Projeyi `C:\BlindSpot` gibi kısa bir yola taşıyın |
| Ekran görüntüsü siyah | `report_for_claude.zip` gönderin; pozlama ve ışık değerleri rapordadır |

## 6. 4K Blender görselleri

1. Blender'ı kurun: <https://www.blender.org/download/> (ücretsiz, 5.3 veya üstü, varsayılan ayarlar). Steam sürümü de olur.
2. `KorNokta\Scripts\RENDER_4K.bat` dosyasına çift tıklayın ve ne üretileceğini seçin. Önce **D** (hızlı deneme) önerilir.
3. Görseller `KorNokta\Renders\4K` klasörüne yazılır. İşlem yarıda kalırsa dosyayı yeniden çalıştırın; bitmiş görseller atlanır.

- Unreal ve oyunlar kapalı olsun: 8 GB ekran belleği paylaşılır. Bellek yetmezse betik dokuları kendisi küçültüp yeniden dener ve hangi görsellerde yaptığını sonunda yazar.
- Sıra: OptiX, olmazsa CUDA, olmazsa işlemci. İşlemciyle üretim çok daha uzun sürer.
- Blender bulunamazsa: `setx BS_BLENDER "D:\Klasor\blender.exe"`, sonra dosyayı yeniden çalıştırın.
- Komut satırı: `RENDER_4K.bat --only 1,19 --samples 1024`, `--force` (yeniden üret), `--sequences` (animasyon kareleri), `--list`.
- Sorun olursa `KorNokta\Renders\4K\render_log.txt` dosyasını sohbete ekleyin. Kullanıcı klasörünüzün adı dosyaya yazılmaz.

## 7. Raporda ne var?

Motor sürümü, ekran kartı, bellek, derleme ve editör günlüklerinin ilgili bölümleri, `setup_report.json` / `preview_report.json` ve ekran görüntüleri. Betik kullanıcı adını, bilgisayar adını, profil yolunu ve e-posta adreslerini metinlerden siler. Dosya kendiliğinden hiçbir yere gönderilmez; göndermeden önce açıp bakabilirsiniz.
