# plakatanima

**Araç kamerası görüntüsünden Türk plakası okuyan bir hat.** Tanıyıcı önce üretecin çizdiği sentetik plakalarla, sonra elle etiketlenmiş gerçek plakalarla eğitiliyor. C++ ile yazılmış bir çözümleyici plaka biçimine uymayan okumaları eliyor, birkaç karenin okuması oylanıyor.

*Turkish licence plate recognition, measured end to end on 272 real plates. [English summary](#english) below.*

## Sonuç

272 plakanın **155 tanesi (%57)** hiç yardım almadan doğru okunuyor. Her plakayı, onu eğitimde hiç görmemiş modeller okudu.

| adım | doğru okunan plaka | %95 aralığı |
|---|---|---|
| sadece sentetik plakalarla eğitim | 25 / 272 | %6 ile %13 |
| + gerçek plakalarla ince ayar | 151 / 272 | %50 ile %61 |
| + plaka biçimini bilen çözümleyici (C++) | 184 / 272 | %62 ile %73 |
| **+ köşeleri insan yerine model buluyor** | **155 / 272** | **%51 ile %63** |

İlk üç satırda plakanın dört köşesini bir insan işaretledi. Yolda o insan yok. Sistemin sayısı son satır, üstündekiler tanıyıcının kendi başına ne yapabildiğini gösteriyor.

### Nerede kaybediyor

**Okuma.** Köşeler elle işaretlendiğinde bile 88 plaka yanlış okunuyor. En büyük kayıp burada.

**Köşeler.** Köşeleri model bulunca bunun üstüne 41 plaka kaybediliyor, 12 plaka kazanılıyor (McNemar p < 0,001). Köşeler kaydıkça okuma düşüyor, kayma plaka genişliğinin %5'ini geçince çöküyor:

| köşe hatası (plaka genişliğine oranı) | kırpma | doğru okunan |
|---|---|---|
| %0 ile %3 | 447 | %76 |
| %3 ile %5 | 230 | %57 |
| %5 ile %10 | 81 | %23 |
| %10 üstü | 53 | %4 |

**Tek kare.** Beş ve daha çok karesi olan 30 plakanın 27 tanesi (%90) okunuyor, tek karesi olan 194 plakanın 95 tanesi (%49). Kaybedilen 41 plakanın 33 tanesinin tek karesi vardı, yani oylamanın düzeltebileceği bir şey yoktu.

**Işık.** Gündüz 189 plakanın 103 tanesi (%54), yağmurda 49 plakanın 33 tanesi (%67), gece 34 plakanın 19 tanesi (%56). Gündüzün geride kalması ışıktan gelmek zorunda değil. Gündüz plakalarının %80'i tek kareli, yağmurdakilerin %49'u.

## Sürüm 2'de ne değişti

**Sayı artık 272 plakadan geliyor.** İlk sürüm 34 plakada ölçmüş ve 18 tanesini okumuştu. O sayının %95 aralığı %37 ile %69 arasıydı. Köşe modelinin bedeli de 22'ye 18 görünüyordu ama McNemar p = 0,34 veriyordu, yani fark şanstan ayrılamıyordu. Şimdi aynı tarif sekiz kez baştan koşuluyor ve her seferinde başka 34 plaka teste ayrılıyor. Oran aşağı yukarı yerinde kaldı (%53 yerine %57), aralık %51 ile %63 arasına indi. Köşe modelinin bedeli de gerçekmiş: 272 plakada 184 ile 155, p < 0,001.

**Köşe modelinin betiği yanlış modeli eğitiyordu.** Depodaki `train_corners.py`, denenip bırakılmış olan ortak gövdeli modeli kuruyordu. Onu çalıştıran biri, köşe hatası %5'i aşan kırpmaların payı %8 yerine %63 olan bir model elde ederdi. Betik düzeltildi ve ilk sürümün 22/34 ile 18/34'ünü yeniden üretiyor.

**Sayılar sınanıyor.** Kırpma ve plaka başına doğru/yanlış tablosu artık depoda (`results/`), içinde plaka metni yok. Yukarıdaki sayıların hepsi oradan yeniden hesaplanıyor ve her değişiklikte test ediliyor.

Ayrıntısı [ölçüm günlüğünün 26. bölümünde](docs/veri-olcumleri.md).

## Bu sayı neyi kapsamıyor

- **Ayarlar baştan seçilmedi.** Epoch sayısı, öğrenme hızı ve oylama yöntemi ilk sürümde 34 plakalık bir seçim kümesine bakılarak konmuştu. O plakalar şimdi sekiz turun birinde test kümesinde.
- **Hangi kırpmaların aynı plaka olduğu elden veriliyor.** Takip hatası bu ölçünün dışında.
- **Kümede yalnızca bir insanın okuyabildiği plakalar var.** Gözden geçirilen 2.119 araç kırpmasının %38'i öyleydi. Kalanında ya plaka görünmüyordu (706) ya da okunmuyordu (602).
- **Yalnızca üç kayıt var:** gündüz, yağmur, gece. Başka bir kamera başka bir sayı verir.

## Hız

| | |
|---|---|
| bu makinenin işlemcisinde, kare başına | 115,4 ms (8,7 FPS) |
| kiralık T4'te, GPU'ya düşen iş | kare başına 8,93 ms |
| TensorRT FP16 ile hızlanma | araç bulucu 24,7 kat, tanıyıcı 5,4 kat |

FP16 cevapları değiştirmiyor. 157 kırpmanın hepsi aynı plakaya çözülüyor, araç kutuları ortalama 0,022 piksel oynuyor. Kayıt saniyede 60 kare ve hat o hıza yetişmiyor. Bir araç kadrajda saniyelerce kaldığı ve oylama birkaç kare istediği için yetişmesi de gerekmiyor.

Plan Jetson Orin Nano, global shutter kamera ve kızılötesi aydınlatma varsayıyordu. Hiçbiri yoktu, uç cihazda ölçüm yapılmadı. Neyin neden düştüğü [ön raporda](docs/on-rapor.md).

## Günlükten

[Ölçüm günlüğü](docs/veri-olcumleri.md) 26 bölüm. Yanlış çıkanlar silinmedi, düzeltmeleriyle birlikte duruyor.

- Plan 35° yatay açı varsayıyordu, 272 gerçek plakada 7° çıktı. Genişlik ortancası da 167 piksel değil 105'ti. Üreteç ikisine göre yeniden ayarlandı (bölüm 8-11).
- Üreteç üç harfli ve üç rakamlı plakaları hiç çizmiyordu, oysa gerçek plakaların %54'ü öyle. Çözümleyiciye plaka biçimi öğretilirken ortaya çıktı (bölüm 14).
- Hat bir ara okunacak hiçbir şey olmayan kırpmalarda tam güvenle plaka uyduruyordu. Artık "okuyamadım" diyebiliyor (bölüm 20-21).
- Bir GPU tablosunun dört satırı da işlemcide koşmuştu. Hızlanma 1,02 kat çıkmış ve "modeller küçük" diye makul görünmüştü (bölüm 24).
- Üç olumsuz sonuç: ortak gövdeli eğitim iki işi birden bozdu, C++ hattı Python'dan yavaş çıktı, TensorRT FP32 küçük modellere bir şey kazandırmadı (bölüm 21, 23, 24).

## Veri neden depoda yok

Plaka Türkiye'de kişisel veri. Kırpmanın dosya adı videoyu ve saniyeyi, etiket dosyası da metni tutuyor. Birlikte plaka, yer ve zaman ediyorlar. Eğitilmiş ağırlıklar da aynı sebeple dışarıda.

Depoda kod, sentetik üreteç ve plaka metni içermeyen sonuç tabloları var. Üreteç kimsenin verisine ihtiyaç duymuyor:

```bash
python scripts/generate_plates.py --adet 200 --sheet    # örnek tabakası
python scripts/generate_plates.py --adet 100000         # yaklaşık 29 dakika
```

## Çalıştırma

**Sonuçları yeniden hesaplamak** (görüntü ve model gerekmez)

```bash
pip install numpy opencv-python-headless pillow pytest
g++ -O2 -std=c++17 -o cpp/decode.exe cpp/decode.cpp
python scripts/capraz.py --ozet
pytest
```

**Veri**

```bash
python scripts/harvest_plates.py <video>        # araç kırpmalarını çıkarır
python scripts/build_queue.py --kaynak <kayit>  # keskinliğe göre sıralar
python scripts/label_plates.py --only <kuyruk>  # dört köşe ve metin
python scripts/export_plates.py                 # dikleştirir ve ölçer
```

**Eğitim ve ölçüm**

```bash
python scripts/train_recognizer.py --cihaz cuda --epoch 20   # sentetik plakalarla, bulutta
python scripts/capraz.py                        # sekiz tur: ince ayar, köşe modeli, ölçüm
python scripts/finetune.py                      # tek bölme, ilk sürümdeki gibi
python scripts/train_corners.py
python scripts/train_presence.py                # "okunur plaka var mı" kapısı
python scripts/end_to_end.py                    # köşe hatasının bedeli
python scripts/track_pipeline.py                # videoda ByteTrack ile
```

`capraz.py` işlemcide tur başına 6 ile 8 saat arası sürüyor. Turlar `--turlar 1 2 --cekirdek 1` ile ayrı süreçlere bölünebiliyor, yarım kalan koşu kaldığı turdan devam ediyor.

**Dağıtım**

```bash
python scripts/export_onnx.py                   # ONNX ve sayısal karşılaştırma
g++ -O2 -std=c++17 -o cpp/pipeline.exe cpp/pipeline.cpp -Icpp/dis
python scripts/compare_cpp.py                   # C++ ile Python aynı şeyi mi söylüyor
python scripts/trt_paket.py                     # TensorRT ölçümü için bulut paketi
```

Betiklerin varsayılan cihazı işlemci. Bu makinedeki GTX 1080 ağır yük altında dört kez düştü, o yüzden GPU açıkça istenmeden kullanılmıyor.

## Lisans

Kod MIT. Araç bulucu Ultralytics YOLOv8n ve kendi lisansına (AGPL-3.0) bağlı.

---

## English

A pipeline that reads Turkish licence plates in dashcam footage. The recogniser learns first from synthetic plates, drawn by a generator in this repository, and then from real ones, 272 of them labelled by hand. A decoder in C++ rules out strings that no Turkish plate can have, and the readings of several frames vote.

**155 of 272 plates (57%) are read with no help.** Every plate was read by models that had never seen it in training.

| step | plates read | 95% interval |
|---|---|---|
| synthetic plates only | 25 / 272 | 6 to 13% |
| + fine-tuned on real plates | 151 / 272 | 50 to 61% |
| + decoder that knows the plate format (C++) | 184 / 272 | 62 to 73% |
| **+ a model finds the corners, not a person** | **155 / 272** | **51 to 63%** |

In the first three rows a person marked the four corners of each plate. There is no such person on the road, so the last row is the one that counts.

**Where it loses.** Even with corners marked by a person 88 plates are misread, and that is the largest loss. On top of it, with its own corners the pipeline loses 41 plates and gains 12 (McNemar p < 0.001). Reading drops as the corners drift, and collapses once they are off by more than 5% of the plate width. Plates seen in five or more frames are read 90% of the time, plates seen in a single frame 49%.

**What version 2 changed.** The first version was measured on 34 plates and read 18. Its 95% interval ran from 37% to 69%, too wide to say what the corner model costs. Now the same recipe is trained eight times from the start, each time with a different 34 plates kept aside. The share stays about where it was, the interval shrinks to 51 to 63%, and the cost of the corner model can now be told apart from chance. The published script for the corner model turned out to train a design that had been tried and dropped. It is fixed and reproduces the first version's numbers.

**What the number leaves out.** Epochs, learning rate and the voting rule were chosen in the first version, on plates that are now test plates in one of the eight rounds. Which crops show the same plate is given, so tracking errors are not counted. The set only holds plates that a person could read, 38% of the vehicle crops that were looked at. There are only three recordings, one by day, one in rain and one at night.

**Speed.** 115.4 ms per frame on this laptop's CPU. On a rented T4 the GPU part takes 8.93 ms per frame, where TensorRT FP16 runs the detector 24.7 times and the recogniser 5.4 times faster than that machine's own CPU, and all 157 crops still decode to the same plates. Nothing was measured on an edge device, because there was none.

**Real plates are not in this repository.** A plate is personal data in Türkiye, and the file names hold the video and the second. What is here is the code, the generator, and result tables without any plate text, from which `pytest` recomputes every number above.
