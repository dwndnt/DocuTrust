from flask import request, redirect

SUPPORTED_LOCALES = {
    "id": {"label": "Bahasa Indonesia", "short": "ID"},
    "en": {"label": "English", "short": "EN"},
    "ms": {"label": "Bahasa Melayu", "short": "MS"},
    "zh": {"label": "中文", "short": "中文"},
    "my": {"label": "မြန်မာဘာသာ", "short": "MY"},
    "vi": {"label": "Tiếng Việt", "short": "VI"},
    "km": {"label": "ភាសាខ្មែរ", "short": "KM"},
    "btx": {"label": "Bahasa Karo", "short": "KARO"},
}

T = {
    "id": {
        "eyebrow": "ALAT DOKUMEN TERBUKA", "headline": "Semua urusan dokumen, di satu tempat.",
        "subheadline": "Konversi, kompresi, dan tandatangani PDF dengan aman.",
        "convert": "Konversi dokumen", "convert_desc": "Word, PDF, PowerPoint, dan spreadsheet.",
        "convert_action": "Mulai konversi", "sign": "Tanda tangan PDF", "sign_desc": "Buat, tempatkan, dan tandatangani PDF.",
        "sign_action": "Mulai tanda tangan", "compress": "Kompresi PDF", "compress_desc": "Kecilkan ukuran PDF untuk dibagikan.",
        "compress_action": "Mulai kompresi", "verify": "Periksa PDF", "verify_desc": "Periksa tanda tangan dan perubahan dokumen.",
        "verify_action": "Periksa dokumen", "back": "← Beranda",
        "credit": "Dibuat oleh", "version": "Versi",
    },
    "en": {
        "eyebrow": "OPEN DOCUMENT TOOLKIT", "headline": "All document tasks, in one place.",
        "subheadline": "Convert, compress, and sign PDFs securely.",
        "convert": "Convert document", "convert_desc": "Word, PDF, PowerPoint, and spreadsheets.",
        "convert_action": "Start conversion", "sign": "PDF signature", "sign_desc": "Create, place, and sign PDFs.",
        "sign_action": "Start signing", "compress": "Compress PDF", "compress_desc": "Reduce PDF size for sharing.",
        "compress_action": "Start compression", "verify": "Verify PDF", "verify_desc": "Check signatures and document changes.",
        "verify_action": "Verify document", "back": "← Home",
        "credit": "Created by", "version": "Version",
    },
    "ms": {
        "eyebrow": "KIT ALAT DOKUMEN TERBUKA", "headline": "Semua urusan dokumen, di satu tempat.",
        "subheadline": "Tukar, mampatkan, dan tandatangani PDF dengan selamat.",
        "convert": "Tukar dokumen", "convert_desc": "Word, PDF, PowerPoint, dan hamparan.",
        "convert_action": "Mula penukaran", "sign": "Tandatangan PDF", "sign_desc": "Buat, letakkan, dan tandatangani PDF.",
        "sign_action": "Mula tandatangan", "compress": "Mampatkan PDF", "compress_desc": "Kecilkan PDF untuk perkongsian.",
        "compress_action": "Mula pemampatan", "verify": "Periksa PDF", "verify_desc": "Periksa tandatangan dan perubahan dokumen.",
        "verify_action": "Periksa dokumen", "back": "← Utama",
        "credit": "Dibuat oleh", "version": "Versi",
    },
    "zh": {
        "eyebrow": "开放式文档工具", "headline": "所有文档操作，只在一个地方。",
        "subheadline": "安全地转换、压缩和签署 PDF。",
        "convert": "转换文档", "convert_desc": "Word、PDF、PowerPoint 和电子表格。",
        "convert_action": "开始转换", "sign": "PDF 签名", "sign_desc": "创建、放置并签署 PDF。",
        "sign_action": "开始签名", "compress": "压缩 PDF", "compress_desc": "缩小 PDF 以便分享。",
        "compress_action": "开始压缩", "verify": "验证 PDF", "verify_desc": "检查签名和文档更改。",
        "verify_action": "验证文档", "back": "← 首页",
        "credit": "开发者", "version": "版本",
    },
    "my": {
        "eyebrow": "ပွင့်လင်း စာရွက်စာတမ်းကိရိယာ", "headline": "စာရွက်စာတမ်း လုပ်ငန်းများကို တစ်နေရာတည်းတွင်။",
        "subheadline": "PDF ကို လုံခြုံစွာ ပြောင်းလဲ၊ ချုံ့ပြီး လက်မှတ်ထိုးပါ။",
        "convert": "စာရွက်စာတမ်း ပြောင်းလဲရန်", "convert_desc": "Word၊ PDF၊ PowerPoint နှင့် spreadsheet",
        "convert_action": "ပြောင်းလဲရန်စတင်မည်", "sign": "PDF လက်မှတ်", "sign_desc": "PDF တွင် လက်မှတ်ဖန်တီး၊ ထားရန်၊ နှင့် လက်မှတ်ထိုးပါ။",
        "sign_action": "လက်မှတ်ထိုးရန်", "compress": "PDF ချုံ့ရန်", "compress_desc": "ဝေမျှနိုင်ရန် PDF အရွယ်အစားကို လျှော့ချပါ။",
        "compress_action": "ချုံ့ရန်စတင်မည်", "verify": "PDF စစ်ဆေးရန်", "verify_desc": "လက်မှတ်နှင့် ပြောင်းလဲမှုများကို စစ်ဆေးပါ။",
        "verify_action": "စာရွက်စာတမ်းစစ်ဆေးမည်", "back": "← ပင်မ",
        "credit": "ဖန်တီးသူ", "version": "ဗားရှင်း",
    },
    "vi": {
        "eyebrow": "BỘ CÔNG CỤ TÀI LIỆU MỞ", "headline": "Mọi tác vụ tài liệu, tại một nơi.",
        "subheadline": "Chuyển đổi, nén và ký PDF an toàn.",
        "convert": "Chuyển đổi tài liệu", "convert_desc": "Word, PDF, PowerPoint và bảng tính.",
        "convert_action": "Bắt đầu chuyển đổi", "sign": "Ký PDF", "sign_desc": "Tạo, đặt và ký chữ ký trên PDF.",
        "sign_action": "Bắt đầu ký", "compress": "Nén PDF", "compress_desc": "Giảm dung lượng PDF để chia sẻ.",
        "compress_action": "Bắt đầu nén", "verify": "Kiểm tra PDF", "verify_desc": "Kiểm tra chữ ký và thay đổi tài liệu.",
        "verify_action": "Kiểm tra tài liệu", "back": "← Trang chủ",
        "credit": "Tạo bởi", "version": "Phiên bản",
    },
    "km": {
        "eyebrow": "ឧបករណ៍ឯកសារបើកចំហ", "headline": "ភារកិច្ចឯកសារទាំងអស់ នៅកន្លែងតែមួយ.",
        "subheadline": "បម្លែង បង្រួម និងចុះហត្ថលេខា PDF ដោយសុវត្ថិភាព.",
        "convert": "បម្លែងឯកសារ", "convert_desc": "Word, PDF, PowerPoint និងសៀវភៅបញ្ជី.",
        "convert_action": "ចាប់ផ្តើមបម្លែង", "sign": "ហត្ថលេខា PDF", "sign_desc": "បង្កើត ដាក់ និងចុះហត្ថលេខាលើ PDF.",
        "sign_action": "ចាប់ផ្តើមចុះហត្ថលេខា", "compress": "បង្រួម PDF", "compress_desc": "បង្រួមទំហំ PDF សម្រាប់ចែករំលែក.",
        "compress_action": "ចាប់ផ្តើមបង្រួម", "verify": "ពិនិត្យ PDF", "verify_desc": "ពិនិត្យហត្ថលេខា និងការផ្លាស់ប្តូរឯកសារ.",
        "verify_action": "ពិនិត្យឯកសារ", "back": "← ទំព័រដើម",
        "credit": "បង្កើតដោយ", "version": "កំណែ",
    },
    "btx": {
        "eyebrow": "ALAT DOKUMEN TERBUKA", "headline": "Kerja dokumen janah sada tempat.",
        "subheadline": "Konversi, kompresi, jenda tanda tangan PDF secara aman.",
        "convert": "Konversi dokumen", "convert_desc": "Word, PDF, PowerPoint, jenda spreadsheet.",
        "convert_action": "Mulai konversi", "sign": "Tanda tangan PDF", "sign_desc": "Gambar, atur, jenda tanda tangani PDF.",
        "sign_action": "Mulai tanda tangan", "compress": "Kompresi PDF", "compress_desc": "Uruh ukuranna PDF.",
        "compress_action": "Mulai kompresi", "verify": "Periksa PDF", "verify_desc": "Periksa tanda tangan jenda perubahan dokumen.",
        "verify_action": "Periksa dokumen", "back": "← Jambur",
        "credit": "Gera ibuat i", "version": "Versi",
    },
}

UI_EXTRA = {
    "id": {
        "back":"← Beranda","sign_title":"Posisikan tanda tangan","sign_eyebrow":"TANDA TANGAN DIGITAL",
        "sign_settings":"Dokumen & identitas tanda tangan","pdf_file":"File PDF","ephemeral":"PAdES Ephemeral Key",
        "ephemeral_desc":"Kunci unik dibuat sekali untuk dokumen ini.","signer_name":"Nama penandatangan","page":"Halaman",
        "width":"Lebar kotak","height":"Tinggi kotak","signature":"Tanda tangan","draw":"Gambar","upload":"Unggah",
        "clear":"Hapus","use_signature":"Gunakan tanda tangan","add_position":"+ Tambahkan posisi tanda tangan",
        "text":"Teks pada dokumen","text_content":"Isi teks","text_size":"Ukuran","text_color":"Warna","add_text":"+ Tambahkan teks",
        "sign_button":"Tandatangani PDF","document":"Dokumen","no_document":"Belum ada dokumen","upload_pdf":"Unggah PDF untuk mulai",
        "verify_title":"Periksa PDF bertanda tangan","verify_copy":"Unggah dokumen untuk memeriksa integritas tanda tangan.",
        "select_pdf":"Pilih atau jatuhkan PDF","verify_button":"Periksa keaslian","conversion":"Konversi dokumen","compression":"Kompresi PDF",
    },
    "en": {
        "back":"← Home","sign_title":"Position signature","sign_eyebrow":"DIGITAL SIGNATURE","sign_settings":"Document & signer",
        "pdf_file":"PDF file","ephemeral":"PAdES Ephemeral Key","ephemeral_desc":"A unique key is created once for this document.",
        "signer_name":"Signer name","page":"Page","width":"Box width","height":"Box height","signature":"Signature","draw":"Draw","upload":"Upload",
        "clear":"Clear","use_signature":"Use signature","add_position":"+ Add signature position","text":"Text on document","text_content":"Text",
        "text_size":"Size","text_color":"Color","add_text":"+ Add text","sign_button":"Sign PDF","document":"Document","no_document":"No document",
        "upload_pdf":"Upload a PDF to begin","verify_title":"Verify signed PDF","verify_copy":"Upload a document to check signature integrity.",
        "select_pdf":"Select or drop PDF","verify_button":"Verify authenticity","conversion":"Convert document","compression":"Compress PDF",
    },
    "ms": {"back":"← Utama","sign_title":"Letakkan tandatangan","sign_eyebrow":"TANDATANGAN DIGITAL","sign_settings":"Dokumen & penandatangan","pdf_file":"Fail PDF","ephemeral":"PAdES Ephemeral Key","ephemeral_desc":"Kunci unik dijana untuk dokumen ini.","signer_name":"Nama penandatangan","page":"Halaman","width":"Lebar kotak","height":"Tinggi kotak","signature":"Tandatangan","draw":"Lukis","upload":"Muat naik","clear":"Padam","use_signature":"Gunakan tandatangan","add_position":"+ Tambah posisi tandatangan","text":"Teks pada dokumen","text_content":"Isi teks","text_size":"Saiz","text_color":"Warna","add_text":"+ Tambah teks","sign_button":"Tandatangani PDF","document":"Dokumen","no_document":"Tiada dokumen","upload_pdf":"Muat naik PDF untuk mula","verify_title":"Periksa PDF ditandatangani","verify_copy":"Muat naik dokumen untuk memeriksa integriti tandatangan.","select_pdf":"Pilih atau lepaskan PDF","verify_button":"Periksa kesahihan","conversion":"Tukar dokumen","compression":"Mampatkan PDF"},
    "zh": {"back":"← 首页","sign_title":"放置签名","sign_eyebrow":"数字签名","sign_settings":"文档与签名者","pdf_file":"PDF 文件","ephemeral":"PAdES 临时密钥","ephemeral_desc":"为此文档生成一次性唯一密钥。","signer_name":"签名者姓名","page":"页码","width":"框宽度","height":"框高度","signature":"签名","draw":"手写","upload":"上传","clear":"清除","use_signature":"使用签名","add_position":"+ 添加签名位置","text":"文档文本","text_content":"文本内容","text_size":"大小","text_color":"颜色","add_text":"+ 添加文本","sign_button":"签署 PDF","document":"文档","no_document":"暂无文档","upload_pdf":"上传 PDF 后开始","verify_title":"验证已签名 PDF","verify_copy":"上传文档以检查签名完整性。","select_pdf":"选择或拖放 PDF","verify_button":"验证真实性","conversion":"转换文档","compression":"压缩 PDF"},
    "my": {"back":"← ပင်မ","sign_title":"လက်မှတ်ထားရှိခြင်း","sign_eyebrow":"ဒစ်ဂျစ်တယ်လက်မှတ်","sign_settings":"စာရွက်စာတမ်းနှင့် လက်မှတ်ထိုးသူ","pdf_file":"PDF ဖိုင်","ephemeral":"PAdES ယာယီကီး","ephemeral_desc":"ဤစာရွက်စာတမ်းအတွက် တစ်ကြိမ်သာသုံးသည့်ကီး။","signer_name":"လက်မှတ်ထိုးသူအမည်","page":"စာမျက်နှာ","width":"အလျား","height":"အမြင့်","signature":"လက်မှတ်","draw":"ရေးဆွဲ","upload":"တင်ရန်","clear":"ဖျက်ရန်","use_signature":"လက်မှတ်အသုံးပြုမည်","add_position":"+ လက်မှတ်နေရာထည့်မည်","text":"စာသား","text_content":"စာသားထည့်ရန်","text_size":"အရွယ်အစား","text_color":"အရောင်","add_text":"+ စာသားထည့်မည်","sign_button":"PDF လက်မှတ်ထိုးမည်","document":"စာရွက်စာတမ်း","no_document":"စာရွက်စာတမ်းမရှိသေးပါ","upload_pdf":"စတင်ရန် PDF တင်ပါ","verify_title":"လက်မှတ်ထိုး PDF စစ်ဆေးရန်","verify_copy":"အပြည့်အဝသက်တမ်းရှိမရှိ စစ်ဆေးရန် PDF တင်ပါ။","select_pdf":"PDF ရွေးပါ","verify_button":"သက်တမ်းစစ်မည်","conversion":"စာရွက်စာတမ်းပြောင်းရန်","compression":"PDF ချုံ့ရန်"},
    "vi": {"back":"← Trang chủ","sign_title":"Đặt chữ ký","sign_eyebrow":"CHỮ KÝ SỐ","sign_settings":"Tài liệu và người ký","pdf_file":"Tệp PDF","ephemeral":"Khóa nhất thời PAdES","ephemeral_desc":"Khóa duy nhất được tạo cho tài liệu này.","signer_name":"Tên người ký","page":"Trang","width":"Chiều rộng","height":"Chiều cao","signature":"Chữ ký","draw":"Vẽ","upload":"Tải lên","clear":"Xóa","use_signature":"Sử dụng chữ ký","add_position":"+ Thêm vị trí chữ ký","text":"Văn bản trên tài liệu","text_content":"Nội dung văn bản","text_size":"Cỡ chữ","text_color":"Màu","add_text":"+ Thêm văn bản","sign_button":"Ký PDF","document":"Tài liệu","no_document":"Chưa có tài liệu","upload_pdf":"Tải PDF để bắt đầu","verify_title":"Kiểm tra PDF đã ký","verify_copy":"Tải tài liệu để kiểm tra tính toàn vẹn chữ ký.","select_pdf":"Chọn hoặc thả PDF","verify_button":"Kiểm tra xác thực","conversion":"Chuyển đổi tài liệu","compression":"Nén PDF"},
    "km": {"back":"← ទំព័រដើម","sign_title":"ដាក់ហត្ថលេខា","sign_eyebrow":"ហត្ថលេខាឌីជីថល","sign_settings":"ឯកសារ និងអ្នកចុះហត្ថលេខា","pdf_file":"ឯកសារ PDF","ephemeral":"សោ PAdES ពេលវេលា","ephemeral_desc":"សោតែមួយត្រូវបានបង្កើតសម្រាប់ឯកសារនេះ។","signer_name":"ឈ្មោះអ្នកចុះហត្ថលេខា","page":"ទំព័រ","width":"ទទឹង","height":"កម្ពស់","signature":"ហត្ថលេខា","draw":"គូរ","upload":"បញ្ចូល","clear":"លុប","use_signature":"ប្រើហត្ថលេខា","add_position":"+ បន្ថែមទីតាំងហត្ថលេខា","text":"អត្ថបទលើឯកសារ","text_content":"មាតិកាអត្ថបទ","text_size":"ទំហំ","text_color":"ពណ៌","add_text":"+ បន្ថែមអត្ថបទ","sign_button":"ចុះហត្ថលេខា PDF","document":"ឯកសារ","no_document":"មិនទាន់មានឯកសារ","upload_pdf":"បញ្ចូល PDF ដើម្បីចាប់ផ្តើម","verify_title":"ពិនិត្យ PDF ដែលបានចុះហត្ថលេខា","verify_copy":"បញ្ចូលឯកសារ ដើម្បីពិនិត្យភាពត្រឹមត្រូវ។","select_pdf":"ជ្រើសរើស PDF","verify_button":"ពិនិត្យភាពត្រឹមត្រូវ","conversion":"បម្លែងឯកសារ","compression":"បង្រួម PDF"},
    "btx": {"back":"← Jambur","sign_title":"Atur tanda tangan","sign_eyebrow":"TANDA TANGAN DIGITAL","sign_settings":"Dokumen jenda penandatangan","pdf_file":"Dokumen PDF","ephemeral":"PAdES Kunci Sada Kali","ephemeral_desc":"Kunci khusus ibuat sada kali bagi dokumen na.","signer_name":"Gelarna penandatangan","page":"Halaman","width":"Lepara kotak","height":"Tinggina kotak","signature":"Tanda tangan","draw":"Gambar","upload":"Unggah","clear":"Apus","use_signature":"Gunaken tanda tangan","add_position":"+ Tambah posisi tanda tangan","text":"Teks i dokumen","text_content":"Isi teks","text_size":"Ukuran","text_color":"Rona","add_text":"+ Tambah teks","sign_button":"Tanda tangani PDF","document":"Dokumen","no_document":"Lang dokumen","upload_pdf":"Unggah PDF la mulainya","verify_title":"Periksa PDF tanda tangan","verify_copy":"Unggah dokumen asa ibereng integritasna.","select_pdf":"Pilih/urungken PDF","verify_button":"Periksa keaslian","conversion":"Konversi dokumen","compression":"Kompresi PDF"},
}

def get_locale():
    requested = request.args.get("lang")
    if requested in SUPPORTED_LOCALES:
        return requested
    cookie = request.cookies.get("docutrust_lang")
    if cookie in SUPPORTED_LOCALES:
        return cookie
    return "id"

def translate(locale, key):
    value = UI_EXTRA.get(locale, {}).get(key)
    if value:
        return value
    return T.get(locale, T["id"]).get(key, T["id"].get(key, key))
