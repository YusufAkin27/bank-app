# KÖR NOKTA / BLIND SPOT: çalışma rehberi

Unreal Engine 5.8, C++ ve Blueprint, Windows x64, Türkçe ve İngilizce, tek oyunculu, birinci şahıs psikolojik korku.
Proje sahibi Türkçe konuşur; bilgisayarında Unreal ve RTX 5060 var, projeyi kendisi çalıştırır.

## Önce oku
1. `V05_BRIEF.md`: şu anki bağlayıcı görsel talimat (sahibinin metni).
2. `ART_DIRECTION.md`: referanslar REF1-REF15 ve sanat kararları.
3. `TECHNICAL_DESIGN.md`: modül sözleşmesi, ölçüler, adlar. `GAME_DESIGN.md`: hikâye ve bölümler.
4. `PROGRESS.md`: nerede kaldık. `KNOWN_ISSUES.md`: bilinen sorunlar.

## Mimari
- `Source/BlindSpot/`: Core, Player, Interaction, Inventory, Environment, AI, Horror, Story, Audio, UI, Save, Puzzles.
  Saf oyun mantığı `Core/Logic` içinde, Unreal'dan bağımsız; testleri `Tools/Tests`.
- `SourceArt/`: tek sanat kaynağı (FBX, PNG, WAV). `Manifests/` varlık listeleri, `Layouts/` harita yerleşimleri (JSON).
- `Tools/Blender/`: modelleri ve dokuları üreten Python scriptleri. `Tools/Editor/`: Unreal içinde içe aktarma ve harita kurma.
- `Preview/`: yalnızca koridoru açan, C++ gerektirmeyen deneme projesi (`Tools/CORRIDOR_PREVIEW.bat`).
- `KorNokta/`: V05 teslim klasörü (.blend dosyaları, renderlar). `Textures/` ve `Unreal_Export/` scriptle doldurulur.

## Kurallar
- `.uasset` ve `.umap` elle üretilmez; yalnızca Unreal Editor içindeki scriptler üretir.
- Test edilmemiş şey "çalışıyor" diye yazılmaz. Blender renderı Unreal görüntüsü diye sunulmaz.
- Referans görseller doku ya da arka plan olarak kullanılmaz.
- Yalnızca ücretsiz ve ticari kullanıma açık varlıklar; lisans `ASSET_LICENSES.md` içine yazılır.
- Koridor ve ana karakterler istenen kaliteye gelmeden yeni odaya geçilmez.
- Kızılay hilali ve resmî devlet amblemi kullanılmaz.
- Işık değerleri haritanın pozlama aralığına uyar (`post.exposure_min/max`, EV100).
- Ağır işler (render, bake) `Tools/slot.sh <komut>` ile çalıştırılır.

## Kontroller
- `python3 Tools/check_cpp.py`: taklit başlıklarla tür denetimi (gerçek derleme değildir).
- `g++ -std=c++20 -ISource/BlindSpot Tools/Tests/test_*_logic.cpp`: her dosya ayrı derlenir ve çalıştırılır.
- `python3 Tools/Editor/bs_setup.py --dry-run [--maps L_Test_Corridor --only-map-assets]`: varlık ve harita denetimi.

## Devam ederken
`PROGRESS.md` içindeki "Sıradaki adım" bölümünden başla.
