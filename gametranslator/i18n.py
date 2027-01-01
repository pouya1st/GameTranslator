"""English and Persian labels for the desktop interface."""
LANGUAGE = "en"
FA = {
    "Speech recognition": "تشخیص گفتار",
    "Peel Listen model folder": "پوشه مدل Peel Listen",
    "TinyASR models": "پوشه مدل TinyASR",
    "Peel Listen 1 (English, local)": "Peel Listen 1 (انگلیسی، محلی)",
    "TinyASR (local)": "TinyASR (محلی)",
    "HY-MT GGUF file": "فایل GGUF مدل HY-MT",
    "Translate to Persian": "ترجمه به فارسی",
    "Translator": "مترجم",
    "Local HY-MT (offline)": "HY-MT محلی (آفلاین)",
    "Google Cloud Translation (online)": "Google Cloud (آنلاین)",
    "Google Web (no API key)": "Google Web (بدون کلید)",
    "Groq (online)": "Groq (آنلاین)",
    "Google API key": "کلید Google API",
    "Groq keys": "کلیدهای Groq",
    "Groq model": "مدل Groq",
    "Google Cloud API key (not saved)": "کلید Google Cloud (ذخیره نمی‌شود)",
    "org1|key1;org2|key2 (not saved)": "org1|key1;org2|key2 (ذخیره نمی‌شود)",
    "Use offline HY-MT when Google Web fails": "استفاده از HY-MT هنگام قطع Google Web",
    "Show changing live drafts": "نمایش پیش‌نویس زنده",
    "Refine completed sentences with a second translation": "ترجمه دوباره جمله‌های کامل",
    "Low CPU ASR (slower updates)": "مصرف کمتر CPU (به‌روزرسانی کندتر)",
    "Subtitle font size": "اندازه فونت زیرنویس",
    "Background opacity (%)": "شفافیت پس‌زمینه (%)",
    "Browse": "انتخاب",
    "Start listening": "شروع شنیدن",
    "Stop": "توقف",
    "Preview overlay": "پیش‌نمایش کادر",
    "Edit overlay": "ویرایش کادر",
    "Done editing": "پایان ویرایش",
    "Ready. Preview works without models.": "آماده است. پیش‌نمایش بدون مدل هم کار می‌کند.",
    "Listening": "شنیدن",
    "Translation": "ترجمه",
    "Overlay": "کادر زیرنویس",
    "Preferences": "تنظیمات",
    "Check for updates": "بررسی نسخه جدید",
    "Star on GitHub": "ستاره در GitHub",
    "Repository": "مخزن پروژه",
    "Download selected model": "دانلود مدل انتخاب‌شده",
    "Model downloads are optional. Choose an engine, then download or select its folder.": "دانلود مدل اختیاری است. موتور را انتخاب و مدل را دانلود یا پوشه آن را معرفی کنید.",
    "Model ready": "مدل آماده است",
    "Downloading model…": "در حال دانلود مدل…",
    "Cancel download": "لغو دانلود",
    "Download cancelled": "دانلود لغو شد",
    "Download selected model": "دانلود مدل انتخاب‌شده",
    "Select a model folder or download the selected speech model first.": "ابتدا مدل گفتار را دانلود کنید یا پوشه آن را انتخاب کنید.",
    "Update check failed": "بررسی نسخه ناموفق بود",
    "No newer release found.": "نسخه جدیدتری پیدا نشد.",
    "A newer release is available": "نسخه جدیدتری موجود است",
    "Open release": "باز کردن نسخه",
    "Close": "بستن",
    "Listening to Windows output": "در حال دریافت صدای خروجی ویندوز",
    "Loading Peel Listen 1": "در حال بارگذاری Peel Listen 1",
    "Loading TinyASR": "در حال بارگذاری TinyASR",
    "Loading HY-MT translation model": "در حال بارگذاری مدل HY-MT",
    "Loading offline HY-MT fallback": "در حال بارگذاری ترجمه آفلاین",
    "Using Google Web Translation": "ترجمه با Google Web",
    "Using Groq translation": "ترجمه با Groq",
    "Using Google Cloud Translation": "ترجمه با Google Cloud",
    "Google Web reconnected": "اتصال Google Web برقرار شد",
    "Stopping…": "در حال توقف…",
    "Subtitle area · Drag to move · Resize from edges": "کادر زیرنویس · برای جابه‌جایی بکشید · اندازه را از لبه‌ها تغییر دهید",
    "Google offline · retrying in 15s": "Google آفلاین · تلاش دوباره تا ۱۵ ثانیه",
    "Google reconnected": "اتصال Google برقرار شد",
    "Select GGUF model": "انتخاب مدل GGUF",
    "Select model folder": "انتخاب پوشه مدل",
    "GGUF models (*.gguf)": "مدل‌های GGUF (*.gguf)",
    "Yes": "بله",
    "No": "خیر",
    "Enter a Google Cloud Translation API key first.": "ابتدا کلید Google Cloud Translation را وارد کنید.",
    "HY-MT model missing. Select a GGUF file or disable offline fallback.": "فایل HY-MT موجود نیست. فایل GGUF را انتخاب یا پشتیبان آفلاین را خاموش کنید.",
    "HY-MT model missing. Select a GGUF file or uncheck translation.": "فایل HY-MT موجود نیست. فایل GGUF را انتخاب یا ترجمه را خاموش کنید.",
}


def set_language(language):
    global LANGUAGE
    LANGUAGE = language if language in ("en", "fa") else "en"


def tr(text):
    if LANGUAGE != "fa":
        return text
    if text in FA:
        return FA[text]
    if text.startswith("Listening | ASR RTF "):
        return (text.replace("Listening", "در حال شنیدن").replace("Translation", "ترجمه")
                .replace("Audio queue", "صف صوت").replace("Google Web retry in", "تلاش مجدد Google Web تا"))
    for prefix, translated in (("Audio error:", "خطای صدا:"), ("Translation error:", "خطای ترجمه:"),
                               ("Pipeline error:", "خطای پردازش:"), ("Offline fallback error:", "خطای ترجمه آفلاین:")):
        if text.startswith(prefix):
            return translated + text[len(prefix):]
    return text
