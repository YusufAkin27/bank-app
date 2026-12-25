# KÖR NOKTA (BLIND SPOT) – Oyun Tasarımı

Görünüşün kaynağı `ART_DIRECTION.md`, kod sözleşmesinin kaynağı `TECHNICAL_DESIGN.md`'dir. Bu belge hikâyeyi, bölümleri, kuralları ve bulmacaları tanımlar.
Kapsam: **1. ve 2. bölüm demodur.** 3–8. bölümler tasarımdır; haritaları henüz yoktur ve menüde kilitli görünür. Bölüm adları bu belgede seçilmiştir.

## 1. Çekirdek
Birinci şahıs, tek oyunculu psikolojik korku. Oyuncu araştırır, saklanır, dinler ve hatırlar; silahı yoktur.
Tek cümle: *Bina, Aras'ın hatırladığı biçimi alır; bir şey de onun hatırlamadığı yerlerde yaşar.*

Üç dayanak:
1. **Bakmadığın yer değişir.** Değişiklik hiçbir zaman ekranda olurken gerçekleşmez.
2. **Belgeler yalan söylemez, eksik söyler.** Her resmî kâğıdın altında onu çürüten bir el yazısı vardır.
3. **Elif var mıydı?** Oyun bu soruyu yanıtlamaz. Her kanıt iki okumayı da taşır.

## 2. Hikâye
### Gerçekte olan (oyuncunun parçalardan kurduğu)
| Tarih | Olay |
|---|---|
| Yaz 1984 | Sahilde çekilmiş bir fotoğraf. Bir nüshada iki çocuk vardır, diğerinde bir. |
| 14.11.1984 | Aras Demir (8) hastaneye yatırılır: oda 207, dosya 3487. "Refakatçi: Elif Demir, 5" hastanın beyanıdır, gören olmamıştır. |
| 1984–1991 | *Kör Nokta* çalışması. Prof. Dr. Nejat Sarpkaya çocuğu karanlıkta oturtup odayı anlattırır; ışık açılınca anlatılan ile bulunan arasındaki fark sayılır. İkinci yatak böyle kalır. Sonra yataktaki kız. |
| 1991'e kadar | Aras taburcu edilir ve unutur. Elif'in taburcu edildiği hiçbir kayıtta yoktur. Büyümeye devam eder. |
| 14.11.1998, 22.09 | Aras telefonda Elif'le konuşurken hat kesilir. Binadaki bütün saatler, pilli olanlar dâhil, durur. 47 hasta ve 13 personel "tahliye edilir". İki otobüs boş çıkar. |
| 2006 | Kapalı hastanede 3487 numaralı dosya yeniden açılır. Ad hanesi boştur. |
| Kasım 2008 | Aras'a paket gelir: kaset, 207 etiketli paslı anahtar, fotoğraf, koordinatlar, not. |

### İki okuma
- **Elif gerçekti:** Hastane onu denek olarak alıkoydu, kaydını sildi, ağabeyine hiç var olmamış gibi davranmayı öğretti.
- **Elif, Aras'ın tamamladığı kör noktadır:** Yalnız bir çocuk karanlıkta bir kardeş anlattı; ışık açıldığında kardeş oradaydı.

Hiçbir metin, sahne veya son bu ikisinden birini kesinleştirmez. Yeni içerik yazılırken bu kural bozulmaz.

### Yinelenen ipuçları
- **207:** Aras'ın çocukken yattığı oda. Paketteki anahtar oraya aittir ("İçeriden kilitlenmez"). Dolabın içindeki çizikler çocuk eli yüksekliğindedir ve Aras'ın parmaklarına uyar. Oyuncu ilk kez orada saklanır: Aras çocukken yaptığını tekrarlar.
- **3487 ve 2006:** Hastane 1998'de kapandı, dosya 2006 tarihli. Aras'ın buraya daha önce de geldiğinin izidir. Hoparlör "bu sefer de" der; beşinci makaradaki yetişkin ses Aras'ındır; paketteki notta `r` harfleri onunkine benzer.
- **Saat 10.09:** Lobideki dev saat 10.09'da durmuştur; telefonun kesildiği akşam dakikasıdır (22.09). Kulübenin defteri ve tahliye tutanağı aynı dakikayı yazar. Daha sonra tuş takımının kodudur: `1009`.
- **Yeşil hırka:** Duvarların petrol yeşiline karışır. Elif uzakta göründüğünde ilk bakışta duvar sanılmalıdır. Kasetteki kadın ile binadaki kadın aynı giysidedir.
- **Pirinç madalyon:** Elif'in boynundadır; içinde Aras'ın çocukluk fotoğrafı vardır. Envantere girmez, 8. bölümde görülür.
- **VHS kaset:** 14.11.1998 tarihli, ama kadın otuz yaşındadır. O tarihte on dokuzundaydı.

### Kişiler
- **Aras Demir (32):** Gazeteci. Kısa, kuru cümleler kurar; korktuğunu söylemez, fark ettiğini söyler.
- **Elif Demir:** Uzakta, arkası dönük, cam ardında veya ekranda. Yüzü yakından gösterilmez.
- **Tanık:** Uzun, yüzsüz, çıplak ayaklı. Binanın unuttuğu altmış kişinin tek bedeni. Avlanır, ama öldürmek için değil: hatırlanmak ister. Bir dolabın önünde durup beklemesi bu yüzdendir.
- **Prof. Dr. Nejat Sarpkaya, Başhekim Dr. Cevdet Ilgaz, hemşire Şükran, hemşire Gülten, elektrikçi R. Usta, kapı bekçisi:** Yalnızca kâğıt ve ses.

## 3. Döngü ve kurallar
Keşfet → oku/bul → bir engeli çöz → bina değişir → kaç veya saklan → nefes al.

### Gerilim (0–100)
| Aralık | Bant | Oyuncunun yaşadığı |
|---|---|---|
| 0–20 | Sessizlik | Yağmur, bina sesleri. Hiçbir şey olmaz ve bu bilinçlidir. |
| 20–40 | Belirsizlik | Uzak adım, kapı, damla. Açıklanabilir sesler. |
| 40–60 | Şüphe | Yakın ses, kıpırdayan nesne, sönen lamba. |
| 60–80 | Belirme | Siluet, gölge, camda yüz. |
| 80–100 | Tehlike | Tanık sahnede, takip. |

- Gerilim bölgeye, karanlığa, koşmaya, geriye bakmaya, saklanmaya ve son karşılaşmaya bağlıdır.
- Her zirveden sonra **rahatlama zorunludur** (35–90 sn); bu sürede yeni korku olayı başlamaz.
- Aynı olay art arda gelmez; her olayın bekleme süresi ve tekrar sınırı vardır, geçmişi kayda yazılır.
- Menü, belge ve inceleme açıkken olay tetiklenmez. Bir bulmaca kovalamaca sırasında asla zorunlu değildir.

### Gerçeklik (0–100)
| Aralık | Durum | Etki |
|---|---|---|
| 75–100 | Sağlam | Etki yok. |
| 50–75 | Kayan | Seyrek sahte sesler, hafif renk kayması. |
| 25–50 | Güvenilmez | Bakılmayan mekânlar değişebilir; haritada bir odanın adı yanlış yazılır (35'in altında). |
| 0–25 | Kırık | Sık sahte sesler, güçlü bozulma. |

- Düşüren: belgelerin ilk okunuşu, Tanık'ı görmek, karanlık (tek başına 30'un altına indirmez), senaryo anları.
- Yükselten: güvenli alan, aydınlık ve sakinlik, yatıştırıcı.
- **Gerçeklik asla ilerlemeyi engellemez.** Değişen yer yolu kapatamaz, ipucunu silemez, nesneyi yok edemez. Yanlış oda adı yalnızca haritadadır; kapı levhası her zaman doğrudur.
- Oyun sonundaki değer sonları etkiler (≤ 20 → Döngü).

### Tanık
Duyar (adım, kapı, çarpan nesne), görür, son bilinen yeri arar, dolapları denetleyebilir. Kapıları açar. Oyuncuyu görmeden arkasında belirmez; kayıttan dönüşte 25 m'den yakın başlamaz ve ilk 8–12 saniye avlanmaz.
İkinci davranış (gizli son için): Oyuncu durur, feneri söndürür ve kaçmazsa Tanık yaklaşır, bekler ve çekilir. Bunun ipucu 207'deki dolap sahnesidir.

### Kayıt
Kontrol noktalarında otomatik; elle yalnızca güvenli alanlarda ve peşinde kimse yokken. Kayıt bozulursa yedeği açılır.

## 4. Bölümler
Her bölümün bir **sorusu**, bir **bulmacası** ve binaya kalıcı bir **değişikliği** vardır.

### Bölüm 1 – Davet (demo, `L_Forest`)
**Soru:** Paketi kim gönderdi?
- **Araç:** Yağmur, silecek, radyoda kapanan dağ yolları. Kilometre 142763. Şimşekte tepedeki hastane, tek ışıklı pencere.
- **Devrilen ladin:** Yol kapanır. Fener bagajdadır.
- **Orman yolu:** Direkleri izleyen patika. Arkadan adımlar; durunca bir adım geç dururlar. Işığın kenarında ağaç sanılan bir şey.
- **Bahçe:** Paslı kapı, kırmızı şeritli ambulans, içi sıcak ışıklı kulübe. Dördüncü pencerede bir siluet, ışıkla birlikte söner.
- **Kulübe:** `Doc_GuardLog` ve yan giriş anahtarı. Çevre hikâyesi: iki bardak çay, biri hiç içilmemiş; sayaç defterinde altmış çizgi ve silinmiş ikisi.
- **Değişiklik:** Yan kapı Aras'ın arkasından kilitlenir. Anahtar ondadır.

### Bölüm 2 – 207 (demo, `L_Hospital`)
**Soru:** Adım neden bu defterde?
- **Lobi:** Mermer merdiven, sahanlıkta 10.09'da durmuş dev saat, bankoda çevirmeli krem telefon ve yeşil camlı lamba, kafesli asansör, beyin şeması. Üst kat görünür, kapalıdır. Kabul defteri bankodadır: `207 — Aras Demir, 8. Çıkış —`. Çevre hikâyesi: saksılar sulanmıştır.
- **Güvenlik odası:** CRT, KAMERA 1–4, SIRALI. Masada kapağında ad olmayan 3487 numaralı dosya, yıl 2006. Dördüncü görüntüde Aras kendini arkadan görür, hemen arkasında Tanık. Döndüğünde kimse yoktur. Elektrik koridor boyunca lamba lamba söner.
- **Koridor:** Sigorta hemşire arabasındadır; yanında `Doc_NurseNote`. Pencere gölgeleri yolu gösterir.
- **Elektrik odası:** `Doc_FuseDiagram`, 16 A tuzağı, pano. Işık döner; koridorun sonunda biri vardır.
- **207:** İki kapaklı ahşap gardırop; karyola altı ikinci saklanma yeridir. Kapak aralığından Tanık görünür, durur, bekler, gider. Yatak bir çocuğa göre küçüktür. Kaybolan dakikalar.
- **Değişen koridor:** Pencereler yoktur, tek lamba yanar. Altında `ChildPhoto`: aynı sahil, aynı çocuk, yanı boş. "Tek çocuk." Hoparlör: *"Aras, bu sefer de kaçacağını mı sanıyorsun?"*
- **Değişiklik:** Koridor bir daha eski hâline dönmez. Demo burada biter.

### Bölüm 3 – Arşiv
**Soru:** Altmış kişi nereye gitti?
- Zemin altındaki kayıt arşivi ve klinik odaları: raylı dolaplar, daktilo masası, yeşil fosforlu terminal.
- Olay: Dolaplar Aras uzaklaşınca kayar ve arkasındaki yolu daraltır; öndeki yol her zaman açıktır.
- **Bulmaca – Terminal:** Dosya numarası istenir; yanıt 2. bölümde görülen kapaktadır (`3487`). Çıktı: yatış 14.11.1984, çıkış yok, son işlem 2006.
- **Bulmaca – Devre kutusu:** Işıklı ucu izleyerek arşiv asansörüne akım verilir.
- Belgeler: `Doc_EvacuationOrder` ("Sevk listesi ektedir. Ek: Yoktur.").
- **Değişiklik:** Asansör üst kata çıkar, dönüş düğmesi yoktur.

### Bölüm 4 – Üst Kat
**Soru:** Elif burada mı çalıştı?
- Lobi galerisi, personel yatakhanesi, telsiz odası, lavabolar. Sarmaşık içeri girmiştir. Aşağıdaki lobi buradan bakınca 1984'teki gibi parlaktır, inince değildir.
- Yatakhanede on üç yatak yapılmış, on dördüncünün üstünde yeşil yün yumakları. Aynada Elif'in sırtı; dönünce boş duvar.
- **Bulmaca – Radyo:** 1071 kHz. Cızırtı istasyona yaklaştıkça incelir, kadran lambası parlar. Yayın: karanlıkta odayı anlatan bir çocuk.
- **Bulmaca – Ayna yazısı:** Duvarda ters yazılmış ad, harf kilidini açar (`ELİF`). Lavabonun aynası yazıyı düzeltir.
- **Bulmaca – Yırtık fotoğraf:** Dokuz parça. Tamamlanınca ortadaki çocuğun yanında yalnızca bir kol görünür.
- **Değişiklik:** Çocuk servisinin duvarla örülmüş kapısı artık bir kapıdır.

### Bölüm 5 – Oyun Odası
**Soru:** Bu resimleri kim yaptı?
- Oyun odası: çocuk işi dağ, çam ve turuncu güneş resmi; kırık camdan içeri savrulan dantel perdeler; tavanda karton yıldızlar; örgü kilim, kırmızı sallanan at; **kırmızı mantar gece lambası** odanın tek sıcak ışığı.
- Çevre hikâyesi: iki sandalye çekilidir, birinin minderi eskimiş, diğeri yepyeni. Raftaki trenin vagonlarına çocuk yazısıyla hasta adları yazılmış; kırk yedi vagon.
- Olay: At, bakılmadığında durur; bakılınca zaten sallanmaktadır. Mantar lamba sönerse Tanık odaya girer; yakmak mümkündür ve tek güvenli alan onun ışığıdır.
- **Bulmaca – Semboller:** `Doc_ChildDrawing` yolu söyler: dağ, kırmızı mantar, yıldızlar, kapı. Oyuncak dolabının silindirleri bu sıraya getirilir. Duvar resmi, lamba, tavan ve alçak kapı aynı sırayı odanın içinde de gösterir; belgeyi bulmayan da çözebilir.
- Çözülünce dağ resminin altındaki kare açıklık açılır; eğilerek girilir. "Uzun amca sığmıyor": geçit, Tanık'ın giremediği tek yoldur.
- **Değişiklik:** Geçitten çıkan Aras'ın gölgesi bir süre çocuk boyundadır.

### Bölüm 6 – Ameliyathane
**Soru:** Deney neydi?
- Çapraz duran ameliyat masası, kayışlar, yanan büyük cerrahi lamba ve duvara düşen mercek biçimli ışık lekeleri. Osiloskop, bağlı kimse olmadan çizer.
- Tanık burada ilk kez **yalnızca bir kol gölgesi** olarak görünür: yırtık kumaş paravanın arkasında uzun kol, masaya uzanan parmaklar. Paravan çekildiğinde arkası boştur, gölge durur. Sonra o da gider.
- Belgeler: `Doc_TrialProtocol`. Ses kayıtlarının içeriği ve sırası buradan öğrenilir.
- **Bulmaca – Tuş takımı:** Hasta asansörünün kilidi. Kod lobideki saattir: `1009`. Odadaki duvar saati de aynı dakikada durmuştur.
- Sahne: Lamba söner. Aras masada yatmaktadır. Işık gelince ayaktadır, bileğinde kayış izi vardır.
- **Değişiklik:** Asansör yalnızca aşağı iner.

### Bölüm 7 – Su Seviyesi
**Soru:** Tahliye edilenler nerede?
- **Su basmış jeneratör salonu (ilk alan):** Merdiven siyah suya iner (40–60 cm). Kırmızı çarklı vana, kaide üstünde yeşil jeneratör, kafesli tek amber lamba, buhar. Suda yürümek yavaşlatır ve ses çıkarır; Tanık sağdaki kolonun arkasındadır, suyun halkaları yerini ele verir.
- **Bulmaca – Vanalar:** Çarklar fareyle çevrilir. Plaka sırayı yazar: dönüş, besleme, tahliye. Doğru çark döndükçe su gözle görülür biçimde alçalır; yanlış çark sıkışır ve kendi kendine kapanır. Hiçbir deneme ilerlemeyi geri almaz.
- **Bulmaca – Jeneratör:** Su çekilince ulaşılır: yakıt vanası, jikle, üç basış, kontak, kol. Boğulursa jikle itilip boşa çevrilir. Çalışınca salonun gürültüsü Aras'ın adımlarını örter.
- **Morg:** On iki çekmece, alt sırada üçüncüsü açık. Beyaz altıgen fayans, diz altı soğuk sis, camgöbeği tek ışık; sıcak renk yoktur. Etiketlerde ad yerine oda numarası vardır. 207'nin çekmecesi boştur, içinde çocuk pijaması katlıdır.
- **Gizli – Adlar:** Beş bölüme dağılmış adlar (kabul defteri, tren vagonları, yatakhane, etiketler, bekçinin çizgileri) ile boş sevk listesi doldurulabilir. Yazılan her adda bir çekmecenin ışığı söner. Zorunlu değildir; `Story.NamesRestored`.
- **Değişiklik:** Yukarı çıkan merdiven laboratuvara iner.

### Bölüm 8 – Kör Nokta
**Soru:** Kimi hatırlıyorsun?
- Gizli laboratuvar: ses yalıtımlı duvarlar, üç basamak inen dairesel çukur, bordo deri kayışlı koltuk, elektrotlu halka, tepeden tek soğuk ışık. Camın arkasında amber ışıklı kayıt odası, makaralı teypler.
- Belge: `Doc_ElifFile`.
- **Bulmaca – Makaralar:** Beş makara teyplere kayıt sırasıyla takılır: tek yatak → iki yatak → iki çocuk → genç bir kadın → Aras'ın kendi sesi. Numaralar yanıltır; sırayı 6. bölümdeki protokol verir. Doğru dizide kayıtlar tek bir konuşma olarak çalar.
- **Son sahne:** Işık söner. Aras odayı anlatmaya başlar; oyuncu baktığı yönlerle neyin orada olacağını seçer. Işık açıldığında koltukta, sırtı dönük, yeşil hırkalı biri oturur. Madalyonu avucundadır.
- **Son seçim:** Çık / Kanıtları yanına al / Kal.

## 5. Sonlar
Kurallar `Core/Logic/EndingResolver.h` ile aynıdır ve yukarıdan aşağıya denenir.

| Son | Koşul | Görülen |
|---|---|---|
| **Tanık** (gizli) | Bütün anahtar belgeler okundu, `Doc_ElifFile` bulundu, makaralar çözüldü, Tanık'la kaçmadan yüzleşildi, adlar geri verildi ve seçim *Çık* değil | Tanık çömelir. Altmış ad okunur. Kapıdan altmış kişi çıkar; bekçi sayar. Sonuncusu yeşil hırkalıdır ve arkasına bakmaz. |
| **Döngü** | *Kal* seçildi **veya** gerçeklik ≤ 20 | 207'de iki yatak da doludur. Biri bir paketin üstüne koordinat yazar; `r` harfleri tanıdıktır. |
| **Gerçek** | *Kanıtları yanına al*, `Doc_ElifFile` ve anahtar belgelerin en az %70'i | Haber yayımlanır. Altmış ad vardır. Elif'in adı için gazete düzeltme ister: nüfusta kaydı yoktur. |
| **Unutuş** | Diğer her durum (*Çık* veya kanıtsız suçlama) | Sabah, araba, boş bir yolcu koltuğu. Radyo. Aras fotoğrafa bakar: neden sakladığını bilmediği, tek çocuklu bir fotoğraf. |

Anahtar belgeler: `Doc_GuardLog`, `Doc_PatientRegister`, `Doc_EvacuationOrder`, `Doc_TrialProtocol`, `Doc_ElifFile`. Beşinden dördü "Gerçek" için yeterlidir.
Oyun hangi sonun neden geldiğini söylemez; Ekstralar'da yalnızca görülen sonların adı yazar.

## 6. Bulmacalar
| Sınıf | Bölüm | Çözüm | Dünyadaki ipucu |
|---|---|---|---|
| `ABSFusePanelPuzzle` | 2 | 10 A, sonra şalter | Panonun yanındaki şema |
| `ABSComputerPuzzle` | 3 | `3487` | Dosyanın kapağı |
| `ABSCircuitPuzzle` | 3 | Kaynaktan uca kesintisiz tel | Canlı teller parlar |
| `ABSRadioTuningPuzzle` | 4 | 1071 kHz'te üç saniye | Cızırtı ve kadran lambası |
| `ABSMirrorTextPuzzle` | 4 | `ELİF` | Duvar yazısı ve ayna |
| `ABSPhotoAssemblyPuzzle` | 4 | Dokuz parça, dört yön | Düz kenarlar |
| `ABSSymbolMatchPuzzle` | 5 | Dağ, mantar, yıldız, kapı | Çizim ve odanın kendisi |
| `ABSKeypadPuzzle` | 6 | `1009` | Duran saatler |
| `ABSValvePuzzle` | 7 | Dönüş, besleme, tahliye | Boru plakası |
| `ABSGeneratorPuzzle` | 7 | Vana, jikle, 3 basış, kontak, kol | Kapağın içi; her başarısız deneme eksik olanı söyler |
| `ABSTapeOrderPuzzle` | 8 | Kayıt sırası | Protokol ve makaralardaki sesler |

Kurallar:
- Çözümsüz durum olamaz: yanlış sigorta geri alınır, kaybolan sigortanın yerine panonun içinde yedek vardır, tuş takımı kalıcı kilitlenmez, yanlış vana kendiliğinden kapanır.
- Birkaç başarısız denemeden sonra Aras ipucunun **yerini** düşünür, çözümü söylemez. (Sigorta ve vanada yazılı bilgiyi hatırlar.)
- Hiçbir çözüm renge veya yalnızca sese bağlı değildir. Radyonun ışığı, vananın adı, sembolün adı yazıyla da görünür.
- Durum her an kaydedilir.

## 7. Demo akışı (hedef 15–20 dakika)
| Dakika | An | Hedef | Bant |
|---|---|---|---|
| 0–2 | Araç, şimşek, ladin | – | Sessizlik |
| 2–3 | Bagaj, fener | `Obj_LeaveCar`, `Obj_GetFlashlight` | Sessizlik |
| 3–5 | Orman yolu, adımlar, figür | `Obj_FollowPath` | Belirsizlik → Şüphe |
| 5–7 | Bahçe, pencere, kulübe | `Obj_FindWayIn`, `Obj_SearchBooth`, `Obj_EnterHospital` | Belirsizlik |
| 7–9 | Lobi, kabul defteri | `Obj_ExploreLobby`, `Obj_ReachSecurity` | Belirsizlik |
| 9–11 | Güvenlik, kameralar, karanlık | `Obj_CheckCameras` | Belirme |
| 11–14 | Karanlık koridor, sigorta, pano | `Obj_FindFuse`, `Obj_RestorePower` | Şüphe |
| 14–16 | Kovalamaca, 207, dolap | `Obj_Hide` | Tehlike |
| 16–18 | Odadan çıkış, değişen koridor | `Obj_LeaveRoom`, `Obj_FollowPhoto` | Rahatlama → Belirme |
| 18–19 | Fotoğraf, hoparlör, başlık | – | Tehlike → siyah |

Adımlar atlanabilir; sonraki bir olgu öncekileri tamamlanmış sayar (`Story/BSDemoFlow.h`).

## 8. Eşyalar, belgeler, arayüz
- **Çanta:** Aras'ın haki kanvas postacı çantası. Eşya listesi, üç boyutlu önizleme, çevirip arkasını okuma.
- **Defter:** O anki hedef ve okunan her belge için Aras'ın el yazısı notu. Notlar kesinlik değil, kuşku taşır.
- **Harita:** Aras'ın kurşun kalem çizimi. Gezilen odalar çizilir; kat planı parçası gezilmeyenleri soluk gösterir.
- **HUD:** Yalnızca gerektiğinde: nokta, eylem, tutma halkası, azalan pil, kısa hedef, altyazı.
- Eşya verisi `Content/BlindSpot/Data/Tables/DT_Items.csv`, belge verisi `DT_Documents.csv`, bütün metinler `Content/BlindSpot/Localization/BS_tr.csv` ve `BS_en.csv`.

## 9. Yazım kuralları
- Resmî evrak kuru, kısa ve tarihlidir (gün.ay.yıl, saat noktayla). El yazısı aynı sayfayı çürütür.
- Ünlem yalnızca damgadadır. Kan, çığlık ve lanet sözcüğü yoktur; rahatsız eden şey düzgün bir cümlenin içindeki yanlış ayrıntıdır.
- Kurumun resmî adı Kuzeytepe Nörolojik Araştırma Hastanesi; eski basılı evrakta Kuzeytepe Devlet Hastanesi. Gerçek kurum amblemi kullanılmaz.
- Kişi, kurum ve olaylar kurgudur.
