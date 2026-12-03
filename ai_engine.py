import os
import json
from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

MODELS_TO_TRY = [
    "gemini-3.5-flash-lite"
]

# Yönetici (Elif Sude) referans profili — Sadece gizli uyum analizinde kullanılır
ADMIN_PROFILE = """
- İsim: Elif Sude Çiftçi
- Cinsiyet: Kadın
- Doğum Bilgileri: 19 Mart 2007, Saat 17:20, Elazığ Merkez
- Temel Yapı: Analitik zekâsı yüksek, hedef ve sistem odaklı, dışarıdan kontrollü ve güçlü görünürken iç dünyasında derin hassasiyetler taşıyan, sadakate ve netliğe önem veren, belirsizliğe ve saygısızlığa tahammülü olmayan karakter.
"""

def _call_gemini_with_fallback(prompt: str, config: types.GenerateContentConfig) -> str:
    last_error = None
    for model_name in MODELS_TO_TRY:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=config
            )
            if response and response.text:
                return response.text.strip()
        except Exception as e:
            last_error = e
            continue
    raise last_error


def generate_custom_questions(full_name: str, gender: str, astro_summary_json: str) -> str:
    prompt = f"""
    Sen ileri düzey klinik psikometri, karar teorisi ve derinlik psikolojisi uzmanısın.
    Aşağıdaki profildeki katılımcı için 3 BÖLÜMDEN oluşan, her bölümde 6 soru yer alan (TOPLAM 18 SORU) üst seviye bir karakter ve tepki analizi testi hazırla.

    KATILIMCI PROFİLİ:
    - Cinsiyet: {gender}
    - Doğum Haritası Özeti: {astro_summary_json}

    BÖLÜM YAPISI (Her bölümde 6 soru olmalı):
    - Bölüm 1 (section: 1, section_title: "Bölüm I — İrade ve Strateji"): Güç dengesi, kontrol alanı, belirsizlik yönetimi ve karar alma refleksi.
    - Bölüm 2 (section: 2, section_title: "Bölüm II — Yakınlık ve Sınır"): Güven eşiği, duygusal yatırım, bağlanma biçimi ve sınır ihlallerine tepki.
    - Bölüm 3 (section: 3, section_title: "Bölüm III — Baskı ve Gölge"): Hayal kırıklığı, gurur, öfke kontrolü, kriz anındaki gerçek yüz ve bastırılan dürtüler.

    ÜST SEVİYE SORU YAZIM KURALLARI:
    1. YÜZEYSEL SORULARDAN KAÇIN: "Arkadaşın geç kalırsa ne yaparsın?" gibi basit sorular YAZMA. İnsanın gerçek karakterini, ego savunmalarını, değer yargılarını ve duygusal olgunluğunu ortaya çıkaran derin, keskin ve zekice kurgulanmış durumlar yaz.
    2. İKİLEM VE DİRENÇ YARAT: 4 şıkkın (A, B, C, D) hiçbiri bariz şekilde "doğru/iyi" veya "yanlış/kötü" görünmemeli. Her seçenek kendi içinde tutarlı, yüksek standartlı bir savunma veya strateji barındırmalı; kişi seçerken gerçek eğilimiyle yüzleşmek zorunda kalsın.
    3. TEKRARDAN KAÇIN: 18 sorunun her biri farklı bir psikolojik katmanı yoklasın; benzer senaryoları veya aynı cümle kalıplarını tekrarlama.
    4. CİNSİYET VE HARİTA ENTEGRASYONU: Katılımcının cinsiyetine ({gender}) ve doğum haritasındaki baskın dinamiklere uygun kör noktaları hedef al (soru metninde burç adı geçirme!).
    5. Yanıtı SADECE aşağıdaki geçerli JSON formatında ver:

    {{
      "questions": [
        {{
          "id": 1,
          "section": 1,
          "section_title": "Bölüm I — İrade ve Strateji",
          "dimension": "Ölçülen psikolojik katman",
          "scenario": "Üst seviye, net ve derin ikilem senaryosu...",
          "options": {{
            "A": "Seçenek A",
            "B": "Seçenek B",
            "C": "Seçenek C",
            "D": "Seçenek D"
          }}
        }}
      ]
    }}
    """

    config = types.GenerateContentConfig(
        response_mime_type="application/json",
        temperature=0.85
    )
    return _call_gemini_with_fallback(prompt, config)


def generate_deep_analysis(full_name: str, gender: str, birth_date: str, birth_place: str,
                           astro_summary_json: str, questions_json: str, answers_json: str) -> str:
    prompt = f"""
    Sen üst düzey bir psikolojik analist ve karakter stratejistisin. Aşağıdaki 18 soruluk test seçimlerini ve doğum haritası verilerini arka planda sentezleyerek
    katılımcıya doğrudan hitap eden rafine, keskin ve yüksek entelektüel seviyede bir karakter analizi hazırla.

    KATILIMCI BİLGİLERİ:
    - Ad Soyad: {full_name}
    - Cinsiyet: {gender}
    - Doğum Tarihi ve Yeri: {birth_date} / {birth_place}
    - Doğum Haritası Verileri: {astro_summary_json}

    ARKA PLAN VERİLERİ (Sadece sentez için kullan, metinde asla doğrudan bahsetme):
    Sorular: {questions_json}
    Yanıtlar: {answers_json}

    KESİN KURALLAR:
    1. SORULARA VEYA ŞIKLARA SIFIR ATIF: "(Soru 16)", "3. soruda", "verdiğin yanıtlara göre", "seçtiğin şıklarda" gibi test sürecine dair TEK BİR KELİME BİLE YAZMA. Doğrudan bu insanın ruhsal ve zihinsel yapısını analiz et.
    2. TEKRAR EDEN KALIP CÜMLELER KULLANMA: Her başlıkta farklı bir derinlik aç; aynı sıfatları ve aynı cümle yapılarını başlıklar arasında tekrarlama.
    3. ÜST SEVİYE VE KARARLI ÜSLUP: Yuvarlak, kaçamak veya falcı ağzı ifadeler kullanma. Keskin, olgun, gerçekçi ve tespit gücü yüksek bir dil kullan.
    4. Her başlığın altında 2-3 yoğun, vurucu ve net cümle olsun.
    5. Raporu tam olarak şu 5 başlık altında sun:
      - **1. Zihinsel Mimari ve Karar Duruşu**
      - **2. Yakınlık Eşiği, Güven ve Sınır Dinamiği**
      - **3. Baskı Altındaki Refleks ve Bastırılan Gölge**
      - **4. İçsel Çelişkiler ve Kör Noktalar**
      - **5. Karakterine Dair 3 Keskin Tespit**
    """

    config = types.GenerateContentConfig(
        temperature=0.65
    )
    return _call_gemini_with_fallback(prompt, config)


def generate_admin_compatibility_analysis(
    full_name: str,
    gender: str,
    birth_date: str,
    birth_place: str,
    astro_summary_json: str,
    questions_json: str,
    answers_json: str
) -> str:
    """
    Sadece yönetici (Elif Sude Çiftçi) için görünür.
    Cinsiyete göre %0-%100 arası spesifik bir uyum oranı hesaplar ve bu orana özel,
    derinlemesine, uzun cümlelerle örneklendirilmiş psikolojik/astrolojik gerekçe üretir.
    """
    is_female = any(k in (gender or "").lower() for k in ["kadın", "kadin", "female"])

    try:
        q_list = json.loads(questions_json).get("questions", []) if questions_json else []
    except Exception:
        q_list = []

    try:
        ans_map = json.loads(answers_json) if answers_json else {}
    except Exception:
        ans_map = {}

    qa_summary_lines = []
    for q in q_list:
        qid = q.get("id")
        chosen_key = ans_map.get(f"q_{qid}", "")
        options = q.get("options", {})
        chosen_text = options.get(chosen_key, chosen_key)
        qa_summary_lines.append(
            f"- [{q.get('dimension', 'Genel')}] {q.get('scenario', '')} -> Seçim: ({chosen_key}) {chosen_text}"
        )

    qa_summary = "\n".join(qa_summary_lines) if qa_summary_lines else "Yanıt detayı bulunamadı."

    reference_profile = f"""
    Referans Yönetici Profili:
    {ADMIN_PROFILE}
    - Ek Astrolojik ve Karakter Dinamiği: Güneş Balık, Ay Koç, Yükselen Başak/Terazi hattı; yüksek sezgisellik, olayların arka planını hızlı okuma becerisi, duygusal derinlik ile hızlı ve net karar alma refleksi.
    """

    if is_female:
        relation_type = "Yakın Arkadaşlık ve Dostluk Uyumu"
        scale_guide = """
        Yüzdelik Oran Yorumlama Skalası (Orana göre derin ve özgün paragraflar kur):
        - %0 - %29: Enerji, hayata bakış ve değer yargıları taban tabana zıttır; yüzeysel selamlaşma ötesine geçildiğinde gizli rekabet, samimiyetsizlik hissi veya iletişim yorgunluğu kaçınılmaz olur.
        - %30 - %49: Mesafeli ve kontrollü bir arkadaşlık zemini vardır; belirli sosyal ortamlarda keyifli vakit geçirilir ancak derin sırdaşlık, kriz dayanışması ve duygusal sadakat noktalarında ciddi tempo ve güven farkı ortaya çıkar.
        - %50 - %69: Koşullu ve dengeli bir arkadaşlık kurulabilir; sohbet, fikir alışverişi ve ortak ilgi alanları besleyicidir fakat sınırlar net çizilmezse alınganlık, beklenti uyumsuzluğu veya zamanla kendiliğinden soğuma yaşanabilir.
        - %70 - %84: Güçlü ve besleyici bir dostluk potansiyeli taşır; birbirini tamamlayan bakış açıları, yüksek empati ve zor zamanlarda sırt yaslanabilecek güvenilir bir duruş öne çıkar.
        - %85 - %100: Nadir rastlanan yüksek frekanslı bir dostluk ve ruh yakınlığıdır; konuşmadan anlaşabilme, krizlerde birbirini yargılamadan dengeleme ve uzun yıllara yayılan sarsılmaz bir bağ kurma potansiyeli vardır.
        """
    else:
        relation_type = "Evlilik ve Karı-Koca Hayatı Uyumu"
        scale_guide = """
        Yüzdelik Oran Yorumlama Skalası (Orana göre derin ve özgün paragraflar kur):
        - %0 - %29: Temel karakter yapısı, sorumluluk anlayışı ve kriz çözme refleksleri uyumsuzdur; evlilik çatısı altında kronik anlaşmazlık, anlaşılmama hissi ve duygusal yıpranma üretir.
        - %30 - %49: İlk etapta çekim veya mantık zemini oluşsa bile aynı evi paylaşma, ortak karar alma, öfke yönetimi ve duygusal ihtiyaçları karşılama biçimleri yüksek sabır ve sürekli taviz gerektirir.
        - %50 - %69: Orta-iyi düzeyde bir evlilik ve ortak yaşam potansiyeli bulunur; temel değerlerde ve gelecek hedeflerinde buluşulabilir ancak ego çatışmaları, karar alma hızı veya duygusal ifade farkları bilinçli biçimde yönetilmelidir.
        - %70 - %84: Sağlam, huzurlu ve tamamlayıcı bir karı-koca uyumu vardır; hem zihinsel ortaklık hem ev içi güven, sadakat ve sorumluluk paylaşımı güçlü bir zemin oluşturur.
        - %85 - %100: Çok yüksek evlilik ve hayat arkadaşlığı uyumudur; zorluklar karşısında birbirine kenetlenen, birbirinin potansiyelini büyüten ve hem akıl hem kalp düzeyinde derin bir denge kuran nadir bir birlikteliktir.
        """

    prompt = f"""
    Sen derinlemesine psikometrik analiz ve sinastri (ilişki uyumu) uzmanısın. Aşağıdaki katılımcı ile Referans Yönetici Profili arasındaki **{relation_type}** seviyesini kapsamlı, edebi ama keskin bir psikolojik gerçekçilikle değerlendir.

    {reference_profile}

    Katılımcı Bilgileri:
    - Ad Soyad: {full_name}
    - Cinsiyet: {gender}
    - Doğum: {birth_date} / {birth_place}
    - Astrolojik Özet: {astro_summary_json}
    - 18 Psikometrik Senaryoya Verdiği Yanıtlar:
    {qa_summary}

    {scale_guide}

    KESİN YAZIM VE ÜSLUP KURALLARI:
    1. Katılımcının 18 soruda verdiği gerçek psikolojik refleksler (kriz anı tutumu, güven eşiği, empati biçimi, kontrol ihtiyacı, sorumluluk ve sadakat refleksi) ile doğum haritası element/burç dinamiklerini çaprazla ve **tam sayı bir yüzdelik oran** hesapla (Örn: %56, %73, %41, %84 gibi analize dayalı gerçekçi bir oran).
    2. KISA VE ÖZET CÜMLELER YAZMA. Her başlığın altında en az 4-6 uzun, akıcı, neden-sonuç ilişkisi kuran, günlük hayattan ve somut ilişki dinamiklerinden örnekler veren doyurucu paragraflar yaz.
    3. Her yüzde dilimi için birbirinin aynısı kalıplar kullanma; doğrudan bu kişinin seçimlerinin Sude'nin karakterinde yaratacağı somut etkiyi derinlemesine anlat.
    4. Raporu tam olarak şu Markdown yapısında ve Türkçe olarak üret:

    ### 🎯 {relation_type} Oranı: %XX — [Bu orana ve kişiye özel etkileyici durum başlığı]

    **Bu Oranın Neden Tam Olarak %XX Çıktığının Derin Analizi:**
    (Çıkan %XX oranının arkasındaki temel psikolojik ve astrolojik mekanizmayı; bu kişinin stres altındaki tepkilerini, insanlara yaklaşım mesafesini, karar verme biçimini ve Sude'nin analitik, sezgisel ve netlik arayan doğasıyla nasıl etkileşime girdiğini en az iki uzun, kapsamlı paragraf halinde detaylıca açıkla.)

    **Sizi Bir Arada Tutan ve Besleyen Güçlü Yönler:**
    (Birlikte vakit geçirirken, ortak bir konuyu konuşurken veya zor bir durumla karşılaştığınızda hangi ortak noktaların ve tamamlayıcı özelliklerin bu ilişkiyi ayakta tutacağını uzun, açıklayıcı paragraflar halinde anlat.)

    **Zamanla Ortaya Çıkacak Somut Sorunlar ve Kırılma Noktaları:**
    (İlişki derinleştikçe veya aynı ortamda/hayatta daha fazla sorumluluk paylaşıldıkça hangi karakter farklarının sürtünme yaratacağını, Sude'yi tam olarak hangi davranışların yoracağını veya soğutacağını somut senaryolar üzerinden uzun cümlelerle detaylandır.)

    **Bu Kişiyle İlişkiyi Sağlıklı Yönetme Stratejisi:**
    (Çıkan %XX oranını göz önünde bulundurarak Sude'nin bu kişiyle iletişim kurarken sınırlarını, beklenti düzeyini ve paylaşım dozunu nasıl ayarlaması gerektiğini açıklayan uzun ve yol gösterici bir değerlendirme paragrafı yaz.)
    """

    config = types.GenerateContentConfig(
        temperature=0.7
    )

    try:
        return _call_gemini_with_fallback(prompt, config)
    except Exception as e:
        return f"Uyum analizi üretilirken geçici bir API hatası oluştu: {str(e)}"