# V05 görsel revizyon talimatı (proje sahibinin metni, değiştirilmedi)

KÖR NOKTA — V05 PROFESYONEL GÖRSEL REVİZYON

Mevcut Blender projesini, V01–V04 arasındaki gelişimi, oluşturduğun 25 görseli ve sana daha önce gönderdiğim bütün referans görsellerini yeniden incele.

Mevcut çalışmaların üzerine devam et. Projeyi sıfırlama. V04 sürümünü yedekle ve V05 üzerinde çalış.

Bu aşamada hedefimiz fotogerçekçi, sinematik, profesyonel bir PC psikolojik korku oyunu görsel kalitesine ulaşmak.

Sadece öneri sunma veya yapılacaklar listesi hazırlama. Blender üzerinde gerekli modelleme, materyal, ışıklandırma, animasyon ve sahne düzenlemelerini gerçekten gerçekleştir.

Blender Python API, Geometry Nodes, Shader Nodes, Sculpting, procedural materyaller ve erişebildiğin diğer profesyonel araçlardan yararlan.

Mevcut modellerin iyi çalışan taraflarını koru. Yetersiz olan modelleri gerektiğinde yeniden oluştur.

==================================================
1. MEVCUT SAHNENİN ANALİZİ
==================================================

V04 sürümü V01'e göre önemli ölçüde gelişmiş durumda. Ancak referans görsellerindeki kaliteye ulaşılması için aşağıdaki sorunların çözülmesi gerekiyor.

- Ortamın bazı bölümleri fazla düz aydınlatılmış.
- Materyaller arasında gerçekçilik farkları var.
- Zeminde yapay görünen yansımalar bulunuyor.
- Ay ışığı gölgeleri fazla geometrik.
- Bazı yüzeylerde aşırı procedural doku hissi var.
- Tekerlekli sandalye yeterince detaylı görünmüyor.
- Pencere dışındaki dünya yeterince derin görünmüyor.
- Karakter anatomisi geliştirilmesi gerekiyor.
- Oyuncunun elleri ve mont kolları gerçekçi görünmüyor.
- Tanık'ın damarları yüzeye çizilmiş gibi görünüyor.
- Kumaş simülasyonu ve kıyafet kıvrımları yetersiz.
- Bazı nesneler fazla keskin ve kusursuz geometrilere sahip.
- Yakın çekimlerde detay seviyesi düşüyor.
- Renderlarda gren ve gürültü bulunuyor.

Bütün bu sorunları ayrı ayrı incele ve düzelt.

==================================================
2. KORİDOR MİMARİSİ
==================================================

hospital_corridor_v04 ve hospital_compare_REF1_v04 görsellerini temel al.

- Koridorun gerçek dünya ölçülerini kontrol et.
- Kapı, pencere, radyatör ve tekerlekli sandalye ölçeklerini doğrula.
- Referanstaki kamera yüksekliğini ve perspektifi eşleştir.
- Duvarların kalınlıklarını gerçekçi yap.
- Kapı kasalarını detaylandır.
- Pencere pervazlarına fiziksel derinlik kazandır.
- Tavan ile duvar birleşimlerini detaylandır.
- Süpürgelikler oluştur.
- Duvarın ahşap koruma bantlarına gerçekçi bağlantılar ekle.
- Tavan boyunca elektrik kabloları ve borular oluştur.
- Kablo tutucuları, bağlantı noktaları, vidalar ve küçük metal parçalar ekle.
- Duvar yüzeylerinde küçük geometrik düzensizlikler oluştur.
- Koridorun sonundaki karanlık bölgeye fiziksel derinlik kazandır.

Bütün kenarlarda materyale ve gerçek dünya ölçeğine uygun bevel kullan.

Keskin bilgisayar grafiği görünümünü ortadan kaldır.

==================================================
3. PROFESYONEL IŞIKLANDIRMA
==================================================

Referans görselde bulunan soğuk ay ışığı ve sıcak floresan ışığı arasındaki renk kontrastını yakala.

AY IŞIĞI

- Pencerelerden doğal açıyla giren soğuk ışık.
- Atmosferik saçılma.
- Fiziksel olarak tutarlı gölge yumuşaklığı.
- Mesafeye bağlı gölge değişimleri.
- Pencerelerden gelen ışığın zemin ve duvarlardan sekmesi.
- Tekerlekli sandalyenin metal yüzeylerinde kontrollü parlamalar.
- Hafif mavi ve gri renk dengesi.
- Pencere önlerinde gerçekçi aydınlanma.

FLORESAN

- Gerçek ışık yayılımı.
- Hafif sararmış floresan tüp yüzeyi.
- Armatürün tavanı ve çevresini aydınlatması.
- Metal gövdeden yansıyan ışık.
- Hafif elektriksel titreşim animasyonu.
- Arızalı çalışma durumları.
- Işık kaynaklarının aşırı beyaz patlamasını engelle.

207 NUMARALI ODA

- Odanın içerisindeki sıcak masa lambasının ışığı kapı aralığından koridora ulaşmalı.
- Kapının kenarlarında sıcak ışık yansımaları oluşmalı.
- Kapı açıldığında ışık dağılımı fiziksel olarak değişmeli.

KORİDOR SONU

- Kırmızı acil durum ışığı.
- Hafif atmosferik sis.
- Uzaklaştıkça kontrollü kontrast kaybı.
- Tanık'ın siluetinin belli belirsiz görünmesi.
- Fazla parlak kırmızı ışıkların azaltılması.

Karanlık alanlarda materyal bilgisi tamamen kaybolmamalı.

Sahneyi genel bir parlaklık artışıyla düzeltmeye çalışma. Işık kaynaklarının konumunu, yoğunluğunu, rengini ve dolaylı ışık katkısını düzenle.

==================================================
4. GERÇEKÇİ GÖLGELER
==================================================

- Tekerlekli sandalyenin tellerinin zemine düşen ince gölgeleri.
- Ayaklıkların ve tekerleklerin temas gölgeleri.
- Kapı menteşelerinin küçük gölgeleri.
- Radyatör dilimlerinin birbirlerine düşürdüğü gölgeler.
- Ahşap duvar bantlarının altındaki gölgeler.
- Pencere çerçevelerinin zemine düşen gölgeleri.
- Hareket eden ağaç yapraklarının gölgeleri.
- Kabloların tavan ve duvar üzerindeki gölgeleri.
- Tanık'ın fiziksel gölgesi.
- Oyuncunun vücut gölgesi.

Gölge kenarları bütün yüzeylerde aynı sertlikte olmamalı.

Pencere gölgelerinde doğal ışık kırılmaları ve çevredeki nesnelerin etkileri hissedilmeli.

Işık sızıntılarını, floating shadow, shadow acne, peter-panning ve flickering sorunlarını kontrol et.

==================================================
5. ZEMİN MATERYALİ
==================================================

Mevcut zemin fazla homojen ve bazı açılarda yapay görünüyor.

Gerçekçi eski hastane terrazzo zemini oluştur.

Katmanlar:

- Kirli beton ve taş karışımı.
- Küçük mermer parçacıkları.
- Mikro çatlaklar.
- Aşınmış yürüyüş yolları.
- Temizlik izleri.
- Nemli bölgeler.
- Küçük su birikintileri.
- Kurumuş su lekeleri.
- Çamurlu ayak izleri.
- Tekerlekli sandalye izleri.
- Duvar diplerinde kir birikintileri.
- Köşelerde toz ve küçük parçacıklar.

Her yüzey için uygun PBR kanalları oluştur.

- Base Color
- Roughness
- Normal
- Height
- Ambient Occlusion
- Metallic gerekli yüzeylerde

Roughness değerlerini yüzeye göre değiştir.

Su birikintileri ile kuru zemin arasında fiziksel olarak anlamlı geçişler oluştur.

Zeminin tamamını parlak bir ayna gibi gösterme.

Yansımalar yüzey bozuklukları ve nem seviyesine göre değişsin.

==================================================
6. DUVARLAR VE TAVAN
==================================================

Mevcut duvarlardaki boya dökülmelerini daha doğal hale getir.

En az beş materyal katmanı oluştur:

1. Ana beton yüzey.
2. Eski sıva.
3. Solmuş hastane yeşili boya.
4. Kir, küf ve nem.
5. Aşınma ve boya dökülmeleri.

Ek detaylar:

- Tavandan aşağı akan nem izleri.
- Boyanın kabarması.
- İnce duvar çatlakları.
- Sıva parçalarının kopması.
- Eski vida delikleri.
- Mobilya çarpma izleri.
- Duvar köşelerinde aşınmalar.
- Eski afişlerin sökülme izleri.
- Elektrik prizleri.
- Eski ışık anahtarları.
- Paslanmış bağlantı elemanları.
- Tavanda su hasarı.
- Duvar diplerinde kirlilik.

Doku dağılımı tamamen rastgele olmasın.

Nem su kaynaklarına yakın bölgelerde, aşınmalar temas edilen alanlarda, kir ise mantıklı birikme noktalarında yoğunlaşsın.

==================================================
7. PENCERELER VE DIŞ DÜNYA
==================================================

hero_window ve forest_compare_window_v01 görsellerini yeniden incele.

Referanstaki dış ortamı yakalamak için:

- Kalınlığı bulunan gerçekçi cam geometrisi.
- Kirli cam yüzeyi.
- Düzensiz yağmur damlaları.
- Birleşerek aşağı akan su damlaları.
- Camın kenarlarında yoğunlaşan nem.
- Parmak izleri.
- Hafif çizikler.
- Metal çerçevelerde paslanma.
- Çerçeve bağlantılarında vida detayları.
- Pencere önlerinde küçük su birikintileri.
- Eskimiş silikon ve macun izleri.

Dış dünya:

- Katmanlı Karadeniz ormanları.
- Yakın, orta ve uzak mesafede ağaçlar.
- Rüzgârla hareket eden dallar.
- Bulutların arkasındaki ay.
- Uzak dağ siluetleri.
- Atmosferik perspektif.
- Yağmur.
- Hafif sis.
- Yıldırım animasyonları.

Oyuncu pencereye yaklaştığında dış dünyanın derinliği kamera hareketiyle hissedilmeli.

Yakın çevrede gerçek üç boyutlu modeller kullan.
Uzak manzara için uygun performans tekniklerinden yararlan.

==================================================
8. TEKERLEKLİ SANDALYE
==================================================

hero_wheelchair görselini detaylı incele.

Mevcut modelin özellikle oturma bölümü, tekerlekleri ve bağlantı noktalarını geliştir.

- Gerçekçi metal boru kalınlıkları.
- Yuvarlak boru birleşimleri.
- Kaynak izleri.
- Somunlar ve cıvatalar.
- Tekerlek göbekleri.
- İnce metal teller.
- Tekerlek çevirme halkaları.
- Kauçuk lastikler.
- Aşınmış lastik yüzeyleri.
- Ön küçük tekerleklerin döner mekanizması.
- Hareketli ayaklıklar.
- Fren mekanizması.
- Kauçuk tutma kolları.
- Yumuşak kolçaklar.
- Eskimiş deri oturma yüzeyi.
- Dikiş detayları.
- Kumaş gerilmesi ve doğal sarkma.
- Kenarlarda yırtılma.
- Metal yüzeylerde kontrollü oksitlenme.

Sandalye yeni üretilmiş veya tamamen paslanmış görünmesin. Uzun yıllar kullanılmış ve ardından terk edilmiş hissi versin.

Tekerlekleri, ayaklıkları ve hareketli parçaları ayrı nesneler halinde hazırla.

Pivot noktalarını fiziksel çalışma eksenlerine yerleştir.

==================================================
9. RADYATÖR
==================================================

hero_radiator modelini geliştir.

- Gerçekçi döküm demir geometrisi.
- Dilimler arasında fiziksel boşluk.
- Boya kalıntıları.
- Isıya bağlı renk değişimi.
- Pas ve oksitlenme.
- Bağlantı boruları.
- Vana mekanizması.
- Duvar bağlantı aparatları.
- Civatalar.
- Alt bölgelerde toz birikmesi.
- Boru birleşimlerinde su lekeleri.

Radyatörün yüzeyindeki parlaklığı ve pas dağılımını yeniden düzenle.

==================================================
10. 207 NUMARALI KAPI
==================================================

hero_door207 görselini yeniden incele.

- Kapı kalınlığı.
- Kapı kasası.
- Menteşeler.
- Kilit mekanizması.
- Eskimiş metal kapı kolu.
- Anahtar deliği.
- Kapı altındaki boşluk.
- Tel örgülü eski cam.
- Camın içerisindeki fiziksel tel detayları.
- Eskimiş 207 numara plakası.
- Plakayı tutan vidalar.
- Kapı kenarlarında aşınma.
- El temasından kaynaklanan kir.
- Alt bölgelerde tekme ve sürtünme izleri.
- Ahşap yüzeyde boya altı damar detayları.

Kapıyı gerçek menteşe ekseni üzerinden açılabilir şekilde oluştur.

Kapı kolunun hareketini ayrı animasyon olarak hazırla.

==================================================
11. TANIK KARAKTERİ — ANATOMİ REVİZYONU
==================================================

character_compare_ref5
character_compare_clay
character_witness_face
character_witness_threequarter

görsellerini orijinal karakter referansıyla tekrar karşılaştır.

Mevcut karakterin genel siluetini koru ancak anatomik detaylarını ciddi şekilde geliştir.

Hedef boy yaklaşık 225 cm.

KAFA

- Yüzsüz ve tamamen özgün karakter kimliğini koru.
- Fazla geometrik yumurta görünümünü azalt.
- Kafatasına organik asimetri ekle.
- Çok hafif kemik çıkıntıları oluştur.
- Deri altında doğal gerilim bölgeleri oluştur.
- Göz, ağız ve burun ekleme.
- Deri yüzeyinde mikro detaylar oluştur.
- Gözenekler, ince kırışıklıklar ve renk farklılıkları ekle.

BOYUN

- Boyun ve omuz birleşimini yeniden şekillendir.
- Gerilmiş tendonlar.
- İnce kas dokuları.
- Deri kıvrımları.
- Köprücük kemiği detayları.
- Sırt omurlarının hafif belirginliği.
- Doğal olmayan fakat anatomik olarak anlaşılabilir eğim.

GÖVDE

- Dar omuzlar.
- Asimetrik duruş.
- Belirgin köprücük kemikleri.
- Hafif öne eğilmiş göğüs kafesi.
- Nefes alırken hareket eden gövde.
- Kürek kemiklerinin hareketi.
- Omuz kaslarının doğal deformasyonu.

KOLLAR

- Uzun fakat anatomik bağlantıları doğru kollar.
- Dirsek kemikleri.
- Kas ve tendon detayları.
- Bilekte doğal daralma.
- El ve kol birleşimlerinde düzgün deformasyon.

ELLER

- Her elde beş parmak.
- Uzun ve rahatsız edici parmak oranları.
- Parmak boğumları.
- Tırnak detayları.
- Avuç içi çizgileri.
- İnce damarlar.
- Hareket sırasında doğru eklem deformasyonu.
- Parmakların birbirinin içerisinden geçmesini engelle.

AYAKLAR

- Gerçekçi ayak kemikleri.
- Doğal parmak ayrımları.
- Topuk yapısı.
- Ayak bileği detayları.
- Zemine fiziksel temas.
- Yürürken ağırlık aktarımı.

Karakterin korkutuculuğunu yüzüne gereksiz detaylar ekleyerek oluşturmaya çalışma.

Silueti, hareketleri, duruşu ve rahatsız edici anatomisi temel kimliği olsun.

==================================================
12. TANIK DERİ MATERYALİ
==================================================

Mevcut mavi damarlar fazla belirgin ve yüzeye çizilmiş gibi görünüyor.

Deri materyalini yeniden oluştur.

- Soluk gri ve hafif soğuk cilt tonu.
- Bölgesel renk değişimleri.
- Deri altı damar maskeleri.
- Kontrollü Subsurface Scattering.
- Mikro gözenekler.
- İnce kırışıklıklar.
- Çok hafif nem.
- Bölgesel roughness değişimleri.
- Kemik üzerindeki ince deri etkisi.
- Parmak ve eklemlerde hafif koyulaşma.
- Boyun bölgesinde doğal gerilim.

Damarları yüzeydeki mavi çizgiler gibi gösterme.
Deri altında kalmış, düşük kontrastlı ve farklı kalınlıklarda organik damarlar oluştur.

Plastik, kauçuk, parlak taş ve metal görünümünü ortadan kaldır.

Karakter için yakın çekimlerde kullanılabilecek yüksek kaliteli texture setleri oluştur.

==================================================
13. TANIK KIYAFETLERİ
==================================================

Mevcut kıyafetlerdeki düz ve dikey kıvrımları geliştir.

- Eski hastane kıyafeti.
- Doğal kumaş kalınlığı.
- Omuzlarda gerilme.
- Göğüs bölgesinde sarkma.
- Bel ve kalça çevresinde doğal kıvrımlar.
- Dikişler.
- Lif detayları.
- Yıpranmış kenarlar.
- Düzensiz yırtılmalar.
- Toz ve kir.
- Nemli kumaş bölgeleri.
- Hareket sırasında fiziksel tepki.

Gerekli bölgelerde Cloth Simulation kullan.

Kumaşı karakterin gövdesinden ayrı ve düzenlenebilir tut.

Kumaşın bacakların, omuzların ve kolların içerisinden geçmesini önle.

Unreal Engine'e aktarım için uygun ağırlıklandırma ve cloth maskeleri hazırla.

==================================================
14. OYUNCUNUN ELLERİ VE KOLLARI
==================================================

character_player_arms_fp görseli en fazla geliştirilmesi gereken alanlardan biri.

Mevcut mont kolları aşırı parlak, pürüzlü ve erimiş plastik gibi görünüyor. Parmaklar doğal durmuyor.

Gerekirse bu modelleri tamamen yeniden oluştur.

EL ANATOMİSİ

- Gerçekçi yetişkin erkek eli.
- Doğru avuç içi genişliği.
- Doğal başparmak konumu.
- Doğru parmak uzunlukları.
- Parmak boğumları.
- Tırnaklar ve tırnak yatakları.
- Avuç içi çizgileri.
- El üstü tendonları.
- Hafif damar detayları.
- Doğal eklem kırışıklıkları.
- Gerçekçi bilek kalınlığı.
- Hafif kir ve yağmur damlaları.
- Doğal cilt yüzeyi.

KIYAFET

Aras Demir referansındaki koyu kahverengi deri montu kullan.

- Gerçek deri yüzeyi.
- Kontrollü parlaklık.
- Mikro deri dokusu.
- Dikişler.
- Fermuarlar.
- Manşet.
- Dirsek kıvrımları.
- Bilek çevresinde kumaş sıkışması.
- Bölgesel aşınma.
- Yağmurdan kaynaklanan düzensiz nem.
- İç kısımdaki koyu renk kazak.

Mevcut mont yüzeyindeki aşırı displacement ve normal map etkisini azalt.

Oyuncunun ellerini doğal FPS pozisyonlarında göster.

Eller sürekli havada ve birbirine simetrik şekilde durmasın.

Aşağıdaki animasyonları oluştur:

- Boşta bekleme.
- Yürüme.
- Koşma.
- El feneri tutma.
- El fenerini açma.
- Pil değiştirme.
- Kapı kolunu kavrama.
- Kapıyı itme.
- Çekmece açma.
- Anahtar kullanma.
- Nesne toplama.
- Fotoğraf inceleme.
- Belge okuma.
- Dolaba saklanma.
- Korkuyla geri çekilme.

Her nesne için doğru kavrama pozu ve IK hedefleri oluştur.

==================================================
15. TANIK RIG VE ANİMASYON SİSTEMİ
==================================================

character_witness_anim_sheet görselindeki hareketleri mevcut gerçek animasyon dosyaları üzerinden incele.

Sadece karakterin genel konumunu değiştiren mekanik hareketler kullanma.

Profesyonel bir rig oluştur.

- Root bone.
- Pelvis.
- Çok segmentli omurga.
- Boyun kemikleri.
- Kafa.
- Köprücük kemikleri.
- Omuzlar.
- Üst ve alt kollar.
- El bilekleri.
- Bağımsız parmak kemikleri.
- Kalça.
- Dizler.
- Ayak bilekleri.
- Ayak parmakları.
- IK ve pole target kontrolleri.

Weight painting ve deformasyonları kontrol et.

Aşağıdaki animasyonları ayrı Action olarak hazırla:

1. Idle_Normal
2. Idle_Breathing
3. Idle_Twitch
4. Idle_HeadTilt
5. Walk_Slow
6. Walk_Stalk
7. Walk_Investigate
8. Run_Chase
9. Turn_Left
10. Turn_Right
11. Turn_180
12. Look_Up
13. Look_Down
14. Listen
15. Reach
16. Open_Door
17. Inspect_Locker
18. Search_Under_Bed
19. Crouch
20. Crawl
21. Stand_Up
22. Attack
23. Grab
24. Retreat
25. Disappear

Hareketlerde:

- Ağırlık aktarımı.
- Ayakların zemine basması.
- Ayak kaymasının engellenmesi.
- Omuzların bağımsız hareketi.
- Parmakların hafif gecikmeli hareketi.
- Boynun gövdeden farklı hızda dönmesi.
- Düzensiz nefes.
- Kontrollü eklem hareketleri.
- Doğal hızlanma ve yavaşlama.

Karakterin hareketleri rahatsız edici fakat fiziksel olarak tutarlı olsun.

Her animasyonu mümkünse gerçek zamanlı oynatarak veya video renderı alarak kontrol et.

Tek bir kareye bakarak animasyonu başarılı kabul etme.

==================================================
16. PROFESYONEL MODELLEME STANDARTLARI
==================================================

Bütün ana modelleri aşağıdaki yönden kontrol et:

- Topology.
- Edge flow.
- UV mapping.
- UV stretching.
- Texture density.
- Normal yönleri.
- Bozuk yüzeyler.
- Gereksiz poligonlar.
- Üst üste binen geometriler.
- Z-fighting.
- Non-manifold hataları.
- Ölçek ve rotation.
- Pivot noktaları.
- Collision.
- LOD gereksinimleri.
- Materyal bağlantıları.
- Eksik texture dosyaları.
- Rig deformasyonları.

Organik karakterlerde gerektiğinde yüksek poligonlu sculpt oluştur ve oyun için optimize edilmiş modele retopology uygula.

Gerekli detayları high-poly modelden normal map olarak bake et.

Performans için görsel kaliteyi gereksiz yere düşürme.

==================================================
17. GERÇEKÇİ RENDER VE POST PROCESS
==================================================

Blender Cycles kullanarak karşılaştırma renderları hazırla.

- AgX Color Management.
- Uygun exposure.
- Uygun contrast.
- Adaptive Sampling.
- Denoising.
- Yeterli light bounce.
- Gerçekçi indirect illumination.
- Kontrollü volumetric scattering.
- Fiziksel olarak makul ışık kaynakları.
- Firefly kontrolü.
- Yüksek kaliteli texture filtering.

Test renderları hızlı ayarlarda alınabilir.

Final karşılaştırmalarında donanıma göre 256-1024 sample aralığını değerlendir.

Final görselleri mümkünse 3840x2160 çözünürlükte oluştur.

Aşırı:

- Bloom
- Film grain
- Vignette
- Lens distortion
- Chromatic aberration
- Depth of field

kullanma.

Görsel kusurları post process ile gizleme.

==================================================
18. GERÇEK OYUN PERFORMANSI VE UNREAL ENGINE
==================================================

Blender içerisindeki kaliteli görüntünün Unreal Engine 5 içerisinde de korunabilmesi için gerekli hazırlıkları yap.

- PBR texture baking.
- Unreal uyumlu materyal hazırlığı.
- FBX veya uygun glTF aktarımı.
- Skeletal mesh.
- Animation export.
- Collision mesh.
- LOD seçenekleri.
- Nanite uygunluğu.
- Virtual Shadow Maps.
- Lumen.
- Volumetric Fog.
- Reflection sistemleri.
- Texture streaming.
- Gerçek dünya ölçekleri.

Blender procedural node sistemlerinin doğrudan Unreal Engine'e eksiksiz aktarılacağını varsayma.

Gerekli materyalleri texture olarak bake et veya Unreal Material Editor içerisinde yeniden oluştur.

Blender ve Unreal arasındaki normal map yönlerini, renk uzaylarını ve ölçek farklılıklarını doğrula.

Ana modeller için aşağıdaki kanalları hazırla:

- BaseColor
- Normal
- Roughness
- Metallic
- AmbientOcclusion
- Height gerektiğinde
- Opacity gerektiğinde
- Emissive gerektiğinde

Uygun durumlarda ORM channel packing kullan.

Hareketli karakterlerin ve fiziksel nesnelerin optimizasyonunu ayrı değerlendir.

Unreal Engine kuruluysa sahneyi gerçekten içeri aktar ve oynanabilir şekilde test et.

Unreal Engine erişimi yoksa aktarım dosyalarını, import scriptlerini ve materyal kurulumlarını hazırla. Test edilmemiş aktarımı tamamlanmış olarak bildirme.

==================================================
19. YENİ KONTROL GÖRSELLERİ
==================================================

V05 tamamlandığında aşağıdaki renderları ayrı ayrı oluştur.

KORİDOR

01. Referans kamera açısı.
02. Koridorun karşı tarafından görünüm.
03. Koridorun ortasından görünüm.
04. Pencere yakın çekimi.
05. Zeminin yakın çekimi.
06. Duvar ve boya detayları.
07. Tavana doğru görünüm.
08. El feneri açık görünüm.
09. El feneri kapalı görünüm.
10. Elektrik kesintisi.
11. Yıldırım anı.
12. Tanık koridorun sonunda.
13. Tanık oyuncuya yaklaşırken.
14. Koridorun üstten kesit görünümü.

NESNELER

15. Tekerlekli sandalye.
16. Tekerlek ve bağlantı mekanizmaları.
17. Radyatör.
18. Pencere ve yağmur damlaları.
19. 207 numaralı kapı.
20. Kapı kolu.
21. Floresan lamba.
22. Dışarıdaki orman.

TANIK

23. Önden.
24. Arkadan.
25. Sağ profil.
26. Sol profil.
27. Üstten.
28. Alttan.
29. Kafa yakın çekimi.
30. Boyun ve omuzlar.
31. Eller ve parmaklar.
32. Ayaklar.
33. Kıyafet detayları.
34. Wireframe.
35. Clay render.
36. Rig görünümü.
37. Yürüme animasyonu.
38. Koşma animasyonu.
39. Saldırı animasyonu.
40. Karanlıkta siluet.

OYUNCU

41. Sağ el yakın çekimi.
42. Sol el yakın çekimi.
43. Mont ve dikiş detayları.
44. El feneri tutuşu.
45. Kapı açma.
46. Nesne inceleme.
47. Gerçek FPS kamera görünümü.

KARŞILAŞTIRMA

48. Orijinal referans ve V05.
49. V01, V02, V03, V04 ve V05 karşılaştırması.
50. Blender ve Unreal Engine karşılaştırması, iki ortam da gerçekten çalıştırılabiliyorsa.

Bütün görseller gerçek proje içerisindeki modellerden render edilmeli.

Harici yapay zekâ görsellerini proje renderı olarak sunma.

==================================================
20. OTOMATİK KALİTE KONTROL DÖNGÜSÜ
==================================================

Her geliştirme aşamasında şu döngüyü uygula:

1. Mevcut modeli incele.
2. Referans görseli incele.
3. Aradaki farkları belirle.
4. Modeli veya materyali düzelt.
5. Yeni render al.
6. Renderı görsel olarak incele.
7. Referansla yan yana karşılaştır.
8. Kalan sorunları belirle.
9. Gerekli düzeltmeleri gerçekleştir.
10. Tekrar render al.

Her önemli değişiklikten sonra sahneyi farklı kamera açılarından kontrol et.

Tek bir açı için hazırlanmış sahte geometriler veya yalnızca belirli kamerada çalışan ışık hileleri kullanma.

Kamera hareket ettiğinde de bütün modeller aynı kaliteyi korusun.

Sadece dosyaların oluşturulmuş olmasını başarı kriteri olarak kabul etme.

==================================================
21. DOSYA DÜZENİ VE TESLİM
==================================================

Mevcut V04 sürümünü koru.

Aşağıdaki klasör yapısını oluştur:

KorNokta/
    Blender/
        V04_Backup/
        V05/
        Characters/
        Environment/
        Props/
        Materials/
        Animations/
    Textures/
        Characters/
        Environment/
        Props/
        Baked/
    Unreal_Export/
        StaticMeshes/
        SkeletalMeshes/
        Animations/
        Textures/
        Collisions/
    Renders/
        V05_Corridor/
        V05_Props/
        V05_Characters/
        V05_Animations/
        Comparisons/
    Scripts/
    Documentation/

Düzenlenebilir Blender dosyalarını ve gerekli texture dosyalarını koru.

Eksik harici dosya bağlantısı kalmadığını kontrol et.

Projeyi kaydettikten sonra Blender içerisinde yeniden aç ve dosyaların düzgün yüklendiğini doğrula.

V05 renderlarını ayrı bir ZIP dosyasında topla.

==================================================
22. ÇALIŞMA ÖNCELİĞİ
==================================================

Öncelik sırası:

1. Oyuncunun elleri ve montu.
2. Tanık'ın anatomisi ve deri materyali.
3. Tanık'ın kıyafetleri.
4. Tanık'ın rig ve animasyonları.
5. Koridor ışıklandırması.
6. Gerçekçi gölgeler.
7. Zemin materyali.
8. Pencereler ve dış dünya.
9. Tekerlekli sandalye.
10. Duvarlar ve tavan.
11. Kapılar ve küçük detaylar.
12. Unreal Engine aktarımı.
13. Performans testleri.
14. Final renderları ve karşılaştırmalar.

Bütün işlemleri bağımsız şekilde yürüt.
Her küçük işlem için benden onay isteme.

Gerekli durumlarda ücretsiz ve ticari kullanıma uygun profesyonel modeller, materyaller ve dokulardan yararlan.

- Poly Haven
- ambientCG
- Fab
- Quixel Megascans
- BlenderKit
- Mixamo

Kullanılan varlıkların lisanslarını doğrula.
Ücretli satın alma gerçekleştirme.

Bir yöntem yetersiz kaldığında farklı modelleme veya materyal oluşturma yöntemlerini değerlendir.

Özellikle organik modellerde basit geometrileri birleştirmekle yetinme. Profesyonel anatomik temel modellerden, sculpting ve retopology yöntemlerinden yararlan.

Yeni odalara geçmeden önce mevcut koridorun ve ana karakterlerin görsel kalitesini mümkün olduğunca yükselt.

PROGRESS.md, CLAUDE.md ve KNOWN_ISSUES.md dosyalarını güncel tut.

Bağlam sınırına yaklaştığında mevcut çalışmaları kaydet ve sonraki oturumda kaldığın yerden devam edilebilecek şekilde belgele.

Şimdi mevcut Blender dosyalarını ve referans görsellerini açarak V05 revizyonuna başla.

Bana yalnızca yapılacakları anlatma. Uygula, render al, incele, karşılaştır ve geliştir.

Sonuçta gerçekleştirilen işlemleri, gerçek renderları, kalan eksikleri ve test edilemeyen özellikleri dürüstçe raporla.
