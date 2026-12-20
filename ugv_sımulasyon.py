import random
import simpy
import numpy as np
import matplotlib.pyplot as plt

RANDOM_SEED = 42

def siparis_uretec(env, ugv_filo, sonuc, ariza_olasiligi, spoofing_olasiligi, log_aktif=False):
    siparis_id = 0
    while True:
        # Isparta ölçeğinde ortalama her 9 dakikada bir sipariş
        yield env.timeout(random.expovariate(1.0 / 9.0))
        siparis_id += 1
        siparis_turu = "ilac" if random.random() < 0.35 else "market"
        env.process(
            teslimat_sureci(
                env, siparis_id, siparis_turu, ugv_filo,
                sonuc, ariza_olasiligi, spoofing_olasiligi, log_aktif
            )
        )

def teslimat_sureci(env, siparis_id, tur, ugv_filo, sonuc, ariza_olasiligi, spoofing_olasiligi, log_aktif):
    baslangic = env.now
    oncelik = 0 if tur == "ilac" else 1
    tur_etiket = "İlaç" if tur == "ilac" else "Market"

    # İlk 5 siparişi veya ilk arıza/saldırı olaylarını terminale yazdır
    log_tut = log_aktif and siparis_id <= 5
    if log_tut:
        print(f"  [dk {env.now:5.1f}] Sipariş #{siparis_id} ({tur_etiket}) alındı, araç bekleniyor.")

    with ugv_filo.request(priority=oncelik) as istek:
        yield istek

        # 1. Yükleme süresi (3 - 6 dk)
        yukleme_suresi = random.uniform(3.0, 6.0)
        if log_tut:
            print(f"  [dk {env.now:5.1f}] Sipariş #{siparis_id} araca yükleniyor ({yukleme_suresi:.1f} dk).")
        yield env.timeout(yukleme_suresi)

        # 2. Otonom seyir (10 - 19 dk)
        seyir_suresi = random.uniform(10.0, 19.0)
        olay_ek_sure = 0.0

        # R8 Testi: Sensör arızası
        ariza_oldu = random.random() < ariza_olasiligi
        if ariza_oldu:
            sonuc["r8_ariza_sayisi"] += 1
            ek = random.uniform(8.0, 14.0)
            olay_ek_sure += ek
            if log_aktif and sonuc["r8_log"] < 2:
                sonuc["r8_log"] += 1
                print(f"  [dk {env.now:5.1f}] UYARI (R8) - Sipariş #{siparis_id}: Sensör arızası! Güvenli mod (+{ek:.1f} dk).")

        # R11 Testi: GPS Spoofing / rota sapması
        spoofing_oldu = random.random() < spoofing_olasiligi
        if spoofing_oldu:
            sonuc["r11_spoofing_sayisi"] += 1
            ek = random.uniform(10.0, 18.0)
            olay_ek_sure += ek
            if log_aktif and sonuc["r11_log"] < 2:
                sonuc["r11_log"] += 1
                print(f"  [dk {env.now:5.1f}] ALARM (R11) - Sipariş #{siparis_id}: GPS spoofing tespit edildi! Alternatif rota (+{ek:.1f} dk).")

        yield env.timeout(seyir_suresi + olay_ek_sure)

        # 3. Kapıda doğrulama (R3: 2 - 4 dk)
        dogrulama_suresi = random.uniform(2.0, 4.0)
        yield env.timeout(dogrulama_suresi)

        toplam_sure = env.now - baslangic
        hedef_limit = 30.0 if tur == "ilac" else 45.0

        if tur == "ilac":
            sonuc["ilac_sureleri"].append(toplam_sure)
        else:
            sonuc["market_sureleri"].append(toplam_sure)

        durum = "ZAMANINDA" if toplam_sure <= hedef_limit else "GECİKTİ"
        if toplam_sure <= hedef_limit:
            sonuc["zamaninda"] += 1
        sonuc["toplam_teslimat"] += 1

        if log_tut:
            print(f"  [dk {env.now:5.1f}] Sipariş #{siparis_id} ({tur_etiket}) teslim edildi | Süre: {toplam_sure:.1f} dk ({durum})")

        # Merkeze dönüş süresi
        yield env.timeout(random.uniform(8.0, 12.0))

def senaryo_calistir(senaryo_adi, ariza_olasiligi, spoofing_olasiligi, filo_kapasitesi=5, sure=480, log_aktif=False, yazdir=True):
    random.seed(RANDOM_SEED)
    env = simpy.Environment()
    ugv_filo = simpy.PriorityResource(env, capacity=filo_kapasitesi)

    sonuc = {
        "ad": senaryo_adi,
        "ilac_sureleri": [],
        "market_sureleri": [],
        "zamaninda": 0,
        "toplam_teslimat": 0,
        "r8_ariza_sayisi": 0,
        "r11_spoofing_sayisi": 0,
        "r8_log": 0,
        "r11_log": 0,
    }

    if log_aktif:
        print(f"\n--- ÖRNEK OLAY GÜNLÜĞÜ ({senaryo_adi}) ---")

    env.process(siparis_uretec(env, ugv_filo, sonuc, ariza_olasiligi, spoofing_olasiligi, log_aktif))
    env.run(until=sure)

    ort_ilac = np.mean(sonuc["ilac_sureleri"])
    ort_market = np.mean(sonuc["market_sureleri"])
    zamaninda_oran = (sonuc["zamaninda"] / sonuc["toplam_teslimat"]) * 100

    if yazdir:
        print(f"\n=== {senaryo_adi} (Filo: {filo_kapasitesi} UGV) ===")
        print(f"Toplam Teslimat        : {sonuc['toplam_teslimat']}")
        print(f"İlaç Ort. Süre (R5<=30): {ort_ilac:.2f} dk")
        print(f"Market Ort. (R5<=45)   : {ort_market:.2f} dk")
        print(f"Zamanında Oran (R6>=95): %{zamaninda_oran:.2f}")
        print(f"R8 Sensör Arızası Modu : {sonuc['r8_ariza_sayisi']} kez")
        print(f"R11 GPS Spoofing Modu  : {sonuc['r11_spoofing_sayisi']} kez")

    return {
        "ort_ilac": ort_ilac,
        "ort_market": ort_market,
        "zamaninda_oran": zamaninda_oran,
        "r8": sonuc["r8_ariza_sayisi"],
        "r11": sonuc["r11_spoofing_sayisi"],
    }

# 1. Ana Karşılaştırma (5 UGV) + Olay Günlüğü
normal = senaryo_calistir("Normal Operasyon", ariza_olasiligi=0.01, spoofing_olasiligi=0.01, filo_kapasitesi=5, log_aktif=False)
saldiri = senaryo_calistir("Siber Saldırı ve Arıza (Stres)", ariza_olasiligi=0.10, spoofing_olasiligi=0.15, filo_kapasitesi=5, log_aktif=True)

# 2. Filo Büyüklüğü Duyarlılık Analizi (3 - 7 UGV)
filo_sayilari = [3, 4, 5, 6, 7]
normal_oranlar = []
saldiri_oranlar = []

print("\n=== FİLO BÜYÜKLÜĞÜ ANALİZİ (R6: Zamanında Teslimat %) ===")
print("UGV | Normal (%) | Saldırı/Arıza (%)")
print("----+------------+------------------")
for n in filo_sayilari:
    res_n = senaryo_calistir("Normal", 0.01, 0.01, filo_kapasitesi=n, log_aktif=False, yazdir=False)
    res_s = senaryo_calistir("Saldırı", 0.10, 0.15, filo_kapasitesi=n, log_aktif=False, yazdir=False)
    normal_oranlar.append(res_n["zamaninda_oran"])
    saldiri_oranlar.append(res_s["zamaninda_oran"])
    print(f" {n}  |   %{res_n['zamaninda_oran']:5.2f}   |      %{res_s['zamaninda_oran']:5.2f}")

# GRAFİK 1: R5 ve R6 Ana Karşılaştırma (5 UGV)
fig1, axes = plt.subplots(1, 2, figsize=(12, 5))

kategoriler = ["İlaç Teslimatı", "Market Teslimatı"]
x = np.arange(len(kategoriler))
genislik = 0.35

axes[0].bar(x - genislik/2, [normal["ort_ilac"], normal["ort_market"]], genislik, label="Normal Operasyon", color="#2b6cb0")
axes[0].bar(x + genislik/2, [saldiri["ort_ilac"], saldiri["ort_market"]], genislik, label="Saldırı / Arıza (R8+R11)", color="#dd6b20")
axes[0].axhline(30, color="#2f855a", linestyle="--", linewidth=1.2, label="R5 İlaç Limiti (30 dk)")
axes[0].axhline(45, color="#c53030", linestyle="--", linewidth=1.2, label="R5 Market Limiti (45 dk)")
axes[0].set_xticks(x)
axes[0].set_xticklabels(kategoriler)
axes[0].set_ylabel("Ortalama Teslimat Süresi (dk)")
axes[0].set_title("R5 Testi: Ortalama Teslimat Süreleri (5 UGV)")
axes[0].legend(fontsize=8)
axes[0].grid(axis="y", alpha=0.3)

bars = axes[1].bar(["Normal\nOperasyon", "Saldırı / Arıza\n(R8 + R11)"],
                   [normal["zamaninda_oran"], saldiri["zamaninda_oran"]],
                   color=["#2b6cb0", "#dd6b20"], width=0.5)
axes[1].axhline(95, color="#c53030", linestyle="--", linewidth=1.5, label="R6 Hedef Eşiği (%95)")
axes[1].set_ylim(0, 110)
axes[1].set_ylabel("Zamanında Teslimat Oranı (%)")
axes[1].set_title("R6 Testi: Zaman Penceresi Başarısı (5 UGV)")
axes[1].legend(fontsize=9)
axes[1].grid(axis="y", alpha=0.3)

for bar in bars:
    h = bar.get_height()
    axes[1].text(bar.get_x() + bar.get_width()/2, h + 2, f"%{h:.1f}", ha="center", fontweight="bold")

plt.tight_layout()
plt.savefig("ugv_simulasyon_sonuclari.png", dpi=300)

# GRAFİK 2: Filo Büyüklüğü Analizi (3 - 7 UGV)
fig2, ax = plt.subplots(figsize=(8, 5))
ax.plot(filo_sayilari, normal_oranlar, marker="o", linewidth=2, color="#2b6cb0", label="Normal Operasyon")
ax.plot(filo_sayilari, saldiri_oranlar, marker="s", linewidth=2, color="#dd6b20", label="Saldırı / Arıza (R8 + R11)")
ax.axhline(95, color="#c53030", linestyle="--", linewidth=1.5, label="R6 Hedef Eşiği (%95)")

for i, n in enumerate(filo_sayilari):
    ax.text(n, normal_oranlar[i] + 1.8, f"%{normal_oranlar[i]:.1f}", ha="center", fontsize=8, color="#2b6cb0")
    ax.text(n, saldiri_oranlar[i] - 4.2, f"%{saldiri_oranlar[i]:.1f}", ha="center", fontsize=8, color="#c05621")

ax.set_xticks(filo_sayilari)
ax.set_ylim(0, 110)
ax.set_xlabel("Aktif UGV Araç Sayısı")
ax.set_ylabel("Zamanında Teslimat Oranı (%)")
ax.set_title("Filo Büyüklüğüne Göre R6 Performans Analizi")
ax.legend()
ax.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig("ugv_filo_analizi.png", dpi=300)
plt.show()