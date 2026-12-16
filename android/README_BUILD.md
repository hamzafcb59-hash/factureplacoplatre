# بناء نسخة أندرويد (APK) — Placoplatre BA13

هذا الدليل يشرح الأوامر النهائية لتوليد ملف `*.apk` داخل مجلد `android/bin/`.

---

## 1) المحتوى الجاهز للبناء

| الملف | الدور |
|---|---|
| `main.py` | واجهة Kivy: 7 تبويبات (المواد، سقف غرفة، سقف ممر، جدار فاصل، الفاتورة، المحفوظة، الإعدادات) مع تعديل مباشر داخل جدول الفاتورة |
| `placo_core.py` | المحرّك الحسابي + قاعدة البيانات SQLite + توليد PDF (مشترك مع نسخة سطح المكتب) |
| `buildozer.spec` | إعدادات البناء (API 34 / minapi 24 / NDK 25b / تراخيص مقبولة) |
| `build_android.bat` | سكربت بناء على ويندوز عبر WSL |
| `assets/` | خطوط Amiri للعربية (تُضمَّن تلقائياً في الحزمة) |

المعايير الهندسية محفوظة كما هي:

- سقف غرفة (Faux plafond): تباعد Fourrure = **0.60 م**، نقاط التعليق كل **1.10 م**.
- سقف ممر (Couloir): نظام **Ray 48 + Montant 48**.
- جدار فاصل (Cloison): وجه واحد أو **Double parement** مع حساب Rails/Montants 48 وألواح BA13.
- الأسعار والبيانات تُحفظ محلياً في `SQLite` داخل مسار التطبيق الآمن
  (`user_data_dir` → `/data/user/0/org.placo.placoplatreba13/files/placoplatre.db`).

---

## 2) الأوامر النهائية (بناء محلي على ويندوز عبر WSL)

### أول مرة فقط — تهيئة البيئة

```bat
wsl --install -d Ubuntu
```

بعد اكتمال التثبيت وفتح Ubuntu:

```bash
sudo apt update && sudo apt install -y git zip unzip openjdk-17-jdk \
    python3-pip python3-venv autoconf libtool pkg-config \
    zlib1g-dev libncurses5-dev libncursesw5-dev libtinfo5 cmake \
    libffi-dev libssl-dev

pip install --user "buildozer==1.5.0" "cython==0.29.36"
export PATH="$HOME/.local/bin:$PATH"
```

### ربط Android SDK الموجود على الجهاز (اختياري)

buildozer **لا يقرأ `ANDROID_HOME` مباشرة**؛ يقرأ مفتاح `android.sdk_path`
من `buildozer.spec`، ومتغيّر البيئة **`APP_ANDROID_SDK_PATH`** يتجاوزه تلقائياً
(وهو ما يفعله `build_android.bat`):

```bash
# من داخل WSL:
export APP_ANDROID_SDK_PATH=/mnt/c/Users/Hamza/AppData/Local/Android/Sdk
export ANDROID_HOME=$APP_ANDROID_SDK_PATH
export ANDROID_SDK_ROOT=$APP_ANDROID_SDK_PATH
```

> ملاحظة: الربط يعمل فقط إذا كان الـ SDK مكتملاً (يحتوي `tools/bin/sdkmanager`
> و`platforms;android-34`). وإلا اترك المتغيّرات غير معرّفة وسيُنزّل buildozer
> SDKه الخاص في `~/.buildozer/android-sdk` ويثبّت الناقص تلقائياً
> (`android.accept_sdk_license = True` مفعّل في Spec).

### البناء (كل مرة)

**الطريقة الأسهل (ويندوز):**

```bat
android\build_android.bat
```

**أو يدوياً من داخل WSL:**

```bash
cd "/mnt/c/Users/Hamza/Documents/factur BIA13/android"
buildozer -v android debug
```

**الناتج:**

```
android/bin/placoplatreba13-0.2-arm64-v8a-debug.apk
android/bin/placoplatreba13-0.2-armeabi-v7a-debug.apk
```

انقل الملف إلى الهاتف وثبّته (فعّل «المصادر غير المعروفة»).

> أول بناء يستغرق 30–60 دقيقة (تحميل NDK وترجمة Kivy/Python).
> لإعادة بناء نظيفة: `buildozer -v android clean` ثم كرر الأمر أعلاه.

---

## 3) البناء عبر GitHub Actions (بلا أي تثبيت محلي)

المشروع يحتوي على `.github/workflows/build_apk.yml` يبني الـ APK تلقائياً
على كل دفع إلى `main`:

```bash
git add -A
git commit -m "Build Android APK"
git push
```

ثم من صفحة المستودع: **Actions → Build Android APK → Artifacts →
`placoplatre-ba13-apk`** يحتوي ملفات `android/bin/*.apk`.

أو يدوياً من: **Actions → Build Android APK → Run workflow**.

---

## 4) أخطاء شائعة

| الخطأ | الحل |
|---|---|
| `wsl: شكل غير معروف` أو لا يوجد توزيع | `wsl --install -d Ubuntu` |
| `buildozer: command not found` | `export PATH="$HOME/.local/bin:$PATH"` |
| `Android SDK not found` / `sdkmanager path ... does not exist` | اترك `APP_ANDROID_SDK_PATH` غير معرّف ليدفع buildozer تنزيل SDKه، أو أكمل تثبيت `cmdline-tools` + `platforms;android-34` في SDKك |
| `JDK ... not supported` | ثبّت `openjdk-17-jdk` داخل WSL (ليس Java 8) |
| `Recipe does not exist` | تأكد أن `p4a.branch = v2024.01.21` موجود في `buildozer.spec` |
| نقص قرص | احذف المجلدات المؤقتة داخل WSL أو استخدم بناء CI |

---

## 5) بعد التثبيت على الهاتف

- **المواد**: تعديل الأسماء والوحدات والأسعار مباشرة + إضافة/حذف مادة (SQLite).
- **الفاتورة**: تعديل مباشر للكميات والأسعار والتسميات داخل الجدول، إضافة بند
  يدوي، حذف بند (✕)، وتحديث المجموع العام فورياً مع الهيار.
- **تصدير PDF**: يُحفظ في `Download/Placoplatre/` (أندرويد 10+) أو في مجلد
  التطبيق، ويظهر المسار في نافذة منبثقة.
- **المحفوظة**: فتح فاتورة محفوظة للتعديل، تصدير PDF، أو حذفها.
