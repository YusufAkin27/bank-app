# Varlık lisansları

Bu dosya `python3 Tools/Editor/make_licenses.py` ile üretilir; elle düzenlemeyin.

## Üçüncü taraf varlıklar

Ham dosyalar `SourceArt/ThirdParty/` altındadır ve oyuna doğrudan girmez; yalnızca işlenmiş `SM_` ve `T_` dosyaları Unreal'a aktarılır.

| Varlık | Tür | Yazar | Lisans | Kaynak | Üretim betiklerinde geçiyor |
|---|---|---|---|---|---|
| Blue Plaster Weathered | texture | Amal Kumar | CC0-1.0 | https://polyhaven.com/a/blue_plaster_weathered | hayır |
| Brown Leather | texture | Rob Tuytel | CC0-1.0 | https://polyhaven.com/a/brown_leather | hayır |
| Ceiling Interior | texture | Dimitrios Savva | CC0-1.0 | https://polyhaven.com/a/ceiling_interior | hayır |
| Damaged Plaster | texture | Amal Kumar | CC0-1.0 | https://polyhaven.com/a/damaged_plaster | hayır |
| Dark Wood | texture | Dario Barresi, Dimitrios Savva, Rico Cilliers | CC0-1.0 | https://polyhaven.com/a/dark_wood | hayır |
| Desk Lamp Arm 01 | model | Kuutti Siitonen, Yann Kervran | CC0-1.0 | https://polyhaven.com/a/desk_lamp_arm_01 | hayır |
| Dirty Concrete | texture | Rob Tuytel | CC0-1.0 | https://polyhaven.com/a/dirty_concrete | hayır |
| Fabric Leather 02 | texture | Rob Tuytel | CC0-1.0 | https://polyhaven.com/a/fabric_leather_02 | evet |
| Fir Sapling | model | Rico Cilliers, Rob Tuytel | CC0-1.0 | https://polyhaven.com/a/fir_sapling | hayır |
| Granite Tile | texture | Charlotte Baglioni | CC0-1.0 | https://polyhaven.com/a/granite_tile | hayır |
| Green Metal Rust | texture | Rob Tuytel | CC0-1.0 | https://polyhaven.com/a/green_metal_rust | hayır |
| Kloppenheim 02 (Pure Sky) | hdri | Greg Zaal, Jarod Guest | CC0-1.0 | https://polyhaven.com/a/kloppenheim_02_puresky | hayır |
| Kloppenheim 07 (Pure Sky) | hdri | Greg Zaal, Jarod Guest | CC0-1.0 | https://polyhaven.com/a/kloppenheim_07_puresky | evet |
| Mounted Fluorescent Lights | model | Ulan Cabanilla | CC0-1.0 | https://polyhaven.com/a/mounted_fluorescent_lights | hayır |
| Old Bed Frame | model | Luca B | CC0-1.0 | https://polyhaven.com/a/old_bed_frame | hayır |
| Painted Concrete 02 | texture | Rob Tuytel | CC0-1.0 | https://polyhaven.com/a/painted_concrete_02 | hayır |
| Painted Plaster Wall | texture | Amal Kumar | CC0-1.0 | https://polyhaven.com/a/painted_plaster_wall | hayır |
| Peeling Painted Wall | texture | Dimitrios Savva | CC0-1.0 | https://polyhaven.com/a/peeling_painted_wall | evet |
| Qwantani Moonrise (Pure Sky) | hdri | Greg Zaal, Jarod Guest | CC0-1.0 | https://polyhaven.com/a/qwantani_moonrise_puresky | hayır |
| Rough Plaster Broken | texture | Rob Tuytel | CC0-1.0 | https://polyhaven.com/a/rough_plaster_broken | evet |
| Rusty Metal 04 | texture | Amal Kumar | CC0-1.0 | https://polyhaven.com/a/rusty_metal_04 | evet |
| Rusty Painted Metal | texture | Amal Kumar | CC0-1.0 | https://polyhaven.com/a/rusty_painted_metal | hayır |
| Searsia Lucida | model | James Ray Cock, Jenelle van Heerden | CC0-1.0 | https://polyhaven.com/a/searsia_lucida | hayır |
| Security Camera 01 | model | Alexander Otterbeck, Yann Kervran | CC0-1.0 | https://polyhaven.com/a/security_camera_01 | hayır |
| Shrub 02 | model | Rico Cilliers | CC0-1.0 | https://polyhaven.com/a/shrub_02 | hayır |
| Shrub 03 | model | Rico Cilliers | CC0-1.0 | https://polyhaven.com/a/shrub_03 | hayır |
| Shrub 04 | model | Rico Cilliers | CC0-1.0 | https://polyhaven.com/a/shrub_04 | hayır |
| Terrazzo Tiles | texture | Amal Kumar | CC0-1.0 | https://polyhaven.com/a/terrazzo_tiles | hayır |
| Wheelchair 01 | model | Garreth Dean | CC0-1.0 | https://polyhaven.com/a/wheelchair_01 | evet |
| Wood Cabinet Worn Long | texture | Dimitrios Savva, Rico Cilliers | CC0-1.0 | https://polyhaven.com/a/wood_cabinet_worn_long | hayır |
| Worn Cracked Plaster | texture | Amal Kumar | CC0-1.0 | https://polyhaven.com/a/worn_cracked_plaster | hayır |
| Worn Mossy Plasterwall | texture | Amal Kumar | CC0-1.0 | https://polyhaven.com/a/worn_mossy_plasterwall | evet |
| Worn Plaster Wall | texture | Dimitrios Savva | CC0-1.0 | https://polyhaven.com/a/worn_plaster_wall | evet |

- CC0-1.0: CC0 1.0 (kamu malı, ticari kullanım serbest, atıf gerekmez)

## Proje için üretilenler

- **Modeller:** 197 adet, `Tools/Blender` betikleriyle; bir bölümü yukarıdaki CC0 varlıklardan türetilmiş olabilir.
- **Dokular:** 208 adet, betiklerle üretilmiş ya da yukarıdaki CC0 taramalardan türetilmiş.
- **Sesler:** 130 dosya, `Tools/Audio` içindeki sentez betikleriyle; kayıt veya hazır örnek kullanılmadı.
- **El feneri ışık profili:** `Tools/Editor/data/flashlight.ies`, projeye özgü sentetik veri.

## Üretimde kullanılan araçlar

- **espeak-ng** (GPL-3.0): `Vo_*` geçici seslendirmeleri. Program dağıtılmaz, yalnızca ses çıktısı kullanılır. Yayından önce gerçek seslendirmeyle değiştirilmelidir.
- **Liberation yazı tipleri** (SIL OFL 1.1): tabela ve evrak dokularına işlenmiş yazılar. Yazı tipi dosyası oyunla dağıtılmaz.
- **Blender** (GPL), **NumPy**, **SciPy**, **Pillow**: yalnızca üretim aracıdır, dağıtılmaz.
- **Unreal Engine**: Epic Games EULA. Toz parçacıkları motorun `BasicShapes/Plane` modelini kullanır.

## Geçici (placeholder) varlıklar: 26

`Breath_Calm`, `Breath_Fear`, `Breath_Run`, `Child_Laugh`, `MI_Env_NightSky`, `MI_Env_Rain`, `MI_Env_RidgeFar`, `MI_Env_RidgeNear`, `MI_Standin_Dark`, `Mus_Chase`, `Mus_Dread`, `Mus_End`, `Mus_Menu`, `SM_Env_NightBackdrop`, `SM_Env_RainCard`, `SM_Env_RidgeFar`, `SM_Env_RidgeNear`, `SM_Standin_Witness`, `Vo_Announcement_Aras`, `Vo_CallName`, `Vo_RadioNews`, `Wit_Alert`, `Wit_Attack`, `Wit_Breath`, `Wit_Step`, `Wit_Whisper`
