ABB_PRODUCTS = [
    {
        "id": "digideposit",
        "name": "DigiDeposit",
        "category": "Fərdi",
        "segment": "Yığım və əmanət edən müştərilər",
        "signals": ["əmanət", "depozit", "faiz", "inflyasiya", "yığım", "manat", "dollar"],
        "summary": "Onlayn açılan rəqəmsal əmanət, AZN/USD, 1–36 ay, cəriməsiz vaxtından əvvəl çıxarış imkanı."
    },
    {
        "id": "classic_deposit",
        "name": "Klassik Əmanət",
        "category": "Fərdi",
        "segment": "Uzunmüddətli və stabil gəlir axtaran əmanətçilər",
        "signals": ["depozit", "faiz dərəcəsi", "sabit gəlir", "yığım"],
        "summary": "Aylıq və ya müddətin sonunda faiz ödənişi ilə klassik depozit."
    },
    {
        "id": "abb_home_mortgage",
        "name": "ABB Home İpoteka / Dövlət və MİDA İpotekası",
        "category": "Fərdi",
        "segment": "Mənzil və fərdi ev almaq istəyənlər",
        "signals": ["ipoteka", "daşınmaz əmlak", "mənzil", "tikinti", "MİDA", "İKZF", "ev qiymətləri"],
        "summary": "Daxili, dövlət, MİDA və partnyor tikinti layihələri üzrə ipoteka həlləri."
    },
    {
        "id": "tamkart_credit",
        "name": "TamKart Kredit / Taksit Kartı",
        "category": "Fərdi",
        "segment": "Taksit və güzəşt müddəti ilə alış-veriş edən fərdi müştərilər",
        "signals": ["taksit", "kredit limiti", "pərakəndə", "mağaza", "elektronika", "mehsul"],
        "summary": "Partnyor şəbəkəsində 24 ayadək faizsiz taksit və güzəşt müddəti imkanı."
    },
    {
        "id": "tamkart_debit_cashback",
        "name": "TamKart Debet və Faydalı Keşbek",
        "category": "Fərdi",
        "segment": "Gündəlik xərcləyən və keşbek qazanmaq istəyən fərdi müştərilər",
        "signals": ["keşbek", "cashback", "gündəlik xərc", "yanacaq", "ərzaq", "kommunal", "QR"],
        "summary": "Gündəlik ödənişlər, seçilmiş kateqoriya/partnyorlarda keşbek və qalığa gəlir."
    },
    {
        "id": "online_cash_loan",
        "name": "Onlayn Nağd Kredit",
        "category": "Fərdi",
        "segment": "Şəxsi və ya təcili maliyyə ehtiyacı olan fərdi müştərilər",
        "signals": ["nağd kredit", "istehlak krediti", "təmir", "təhsil", "səyahət", "xərc"],
        "summary": "70 000 AZN-dək, 60 ayadək müddətə zaminsiz və onlayn rəsmiləşdirilən kredit."
    },
    {
        "id": "abb_prime",
        "name": "ABB Prime",
        "category": "Fərdi",
        "segment": "Yüksək gəlirli / premium fərdi müştərilər",
        "signals": ["premium", "fərdi bankçılıq", "investisiya", "yüksək gəlir", "seyf"],
        "summary": "Fərdi menecer, xüsusi xidmət zonaları və premium bankçılıq imkanları."
    },
    {
        "id": "abb_biz_micro_loan",
        "name": "ABB Biz — VÖEN ilə Onlayn Mikro Kredit",
        "category": "Biznes",
        "segment": "Mikro və fərdi sahibkarlar",
        "signals": ["mikro kredit", "VÖEN", "sahibkar", "dövlət dəstəyi", "SİF", "dövriyyə"],
        "summary": "100 000 AZN-dək, 48 ayadək, 0% komissiyalı onlayn biznes krediti."
    },
    {
        "id": "tender_guarantee",
        "name": "Təcili Tender Qarantiyası və Bank Qarantiyaları",
        "category": "Biznes",
        "segment": "Dövlət/özəl tender iştirakçıları və KOB/Korporativ şirkətlər",
        "signals": ["tender", "dövlət satınalmaları", "qarantiya", "zəmanət", "müqavilə"],
        "summary": "Tender, avans və müqavilə icrası təminatı üçün bank qarantiyaları."
    },
    {
        "id": "pos_nfc_ecommerce_bizkart",
        "name": "NFC POS (Tap-to-Phone), E-commerce Ekvayrinq və Bizkart",
        "category": "Biznes",
        "segment": "Pərakəndə ticarət, xidmət və onlayn satış biznesləri",
        "signals": ["POS", "nağdsız ödəniş", "e-ticarət", "onlayn ödəniş", "kassa", "biznes xərci"],
        "summary": "Smartfonda NFC POS, onlayn satış ekvayrinqi və Bizkart ilə biznes xərclərinin idarəsi."
    },
    {
        "id": "lc_factoring",
        "name": "Akkreditiv, İnkasso və Faktoring",
        "category": "Biznes",
        "segment": "İdxal-ixrac, logistika və korporativ ticarət şirkətləri",
        "signals": ["idxal", "ixrac", "gömrük", "ticarət", "logistika", "faktoring", "valyuta"],
        "summary": "Xarici və daxili ticarətdə hesablaşma təhlükəsizliyi və dövriyyə maliyyələşdirməsi."
    }
]


def format_products_for_prompt(products: list[dict] = ABB_PRODUCTS) -> str:
    lines = []
    for item in products:
        lines.append(
            f"- Məhsul: {item['name']} | Kateqoriya: {item['category']} | "
            f"Seqment: {item['segment']} | Açar mövzular: {', '.join(item['signals'])} | "
            f"Üstünlük: {item['summary']}"
        )
    return "\n".join(lines)