# Bilinen sorunlar

## Doğrulanmamış
- Proje Unreal Engine 5.8 ile hiç derlenmedi ve açılmadı. İlk derlemede hata beklenir. Kuşkulu noktalar: `Tools/UEStubs/findings.md`.
- Windows scriptleri gerçek Windows'ta çalıştırılmadı.
- Pozlama aralığı (EV100 4.7-5.2) ve fenerin buna göre ölçeklenmesi yalnızca hesaplandı.
- Sesler dinlenerek kontrol edilmedi.

## Eksik
- `L_MainMenu` ve `L_Forest` haritaları yok. `L_Hospital` içinde görev nesnelerinin çoğu yok.
- 18 eşya modeli (`SM_Item_*`), yazı tipleri ve `T_UI_Paper` yok.
- `SK_PlayerArms`, `SK_PlayerBody`, `SK_PlayerHead`, `SK_Elif` yok.
- Niagara efektleri scriptle üretilemiyor; tarifleri kurulum raporunda.

## Görsel (V04)
- Oyuncunun mont kolları folyo gibi. Tanık'ın damarları yüzeye çizilmiş gibi, boynu doğal değil.
- Zemin fazla düzgün parlıyor. Sandalyenin gölgesi zayıf. Pencere kenarları bazı açılarda patlıyor.
- V04 ve öncesindeki renderlara film greni ve vinyet ekleniyordu; V05'te kapatıldı.
