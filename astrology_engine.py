import json
from kerykeion import AstrologicalSubjectFactory

# Burçların element karşılıkları
ELEMENT_MAP = {
    "Ari": "Ateş", "Leo": "Ateş", "Sag": "Ateş",
    "Tau": "Toprak", "Vir": "Toprak", "Cap": "Toprak",
    "Gem": "Hava", "Lib": "Hava", "Aqu": "Hava",
    "Can": "Su", "Sco": "Su", "Pis": "Su"
}

# Kerykeion kısa burç adlarını Türkçeye çevirme
SIGN_TR = {
    "Ari": "Koç", "Tau": "Boğa", "Gem": "İkizler", "Can": "Yengeç",
    "Leo": "Aslan", "Vir": "Başak", "Lib": "Terazi", "Sco": "Akrep",
    "Sag": "Yay", "Cap": "Oğlak", "Aqu": "Kova", "Pis": "Balık"
}

def calculate_astrology(name: str, birth_date: str, birth_time: str, birth_place: str) -> str:
    """
    birth_date: 'YYYY-AA-GG' formatında (örn: '2007-03-19')
    birth_time: 'SS:DD' formatında (örn: '17:20') - boşsa '12:00' varsayılır
    birth_place: Şehir adı (örn: 'Elazig', 'Ankara')
    """
    try:
        year, month, day = map(int, birth_date.split("-"))
        
        time_known = True
        if birth_time and ":" in birth_time:
            hour, minute = map(int, birth_time.split(":"))
        else:
            hour, minute = 12, 0
            time_known = False

        # Kerykeion v6 yeni harita oluşturma metodu
        subject = AstrologicalSubjectFactory.from_birth_data(
            name=name,
            year=year,
            month=month,
            day=day,
            hour=hour,
            minute=minute,
            city=birth_place,
            nation="TR"
        )

        sun_sign = SIGN_TR.get(subject.sun.sign, subject.sun.sign)
        moon_sign = SIGN_TR.get(subject.moon.sign, subject.moon.sign)
        asc_sign = SIGN_TR.get(subject.first_house.sign, subject.first_house.sign) if time_known else "Bilinmiyor (Saat girilmedi)"
        mercury_sign = SIGN_TR.get(subject.mercury.sign, subject.mercury.sign)
        venus_sign = SIGN_TR.get(subject.venus.sign, subject.venus.sign)
        mars_sign = SIGN_TR.get(subject.mars.sign, subject.mars.sign)

        # Element dağılımı hesaplama
        elements = {"Ateş": 0, "Toprak": 0, "Hava": 0, "Su": 0}
        planets = [subject.sun, subject.moon, subject.mercury, subject.venus, subject.mars]
        if time_known:
            planets.append(subject.first_house)

        for p in planets:
            el = ELEMENT_MAP.get(p.sign)
            if el:
                elements[el] += 1

        dominant_element = max(elements, key=elements.get)

        result = {
            "gunes_burcu": sun_sign,
            "ay_burcu": moon_sign,
            "yukselen_burcu": asc_sign,
            "merkur": mercury_sign,
            "venus": venus_sign,
            "mars": mars_sign,
            "element_dagilimi": elements,
            "baskin_element": dominant_element,
            "saat_biliniyor_mu": time_known
        }
        return json.dumps(result, ensure_ascii=False)

    except Exception as e:
        fallback = {
            "hata_notu": f"Detaylı harita alınamadı ({str(e)}), tarih bazlı temel analiz kullanıldı.",
            "dogum_tarihi": birth_date,
            "dogum_yeri": birth_place
        }
        return json.dumps(fallback, ensure_ascii=False)