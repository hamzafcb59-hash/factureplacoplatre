[app]

title = Placoplatre BA13
package.name = placoplatreba13
package.domain = org.placo

source.dir = .
source.include_exts = py,png,jpg,kv,atlas,ttf
# يُستبعد كل ما لا يخص الحزمة (قاعدة البيانات المحلية، bin، .buildozer...)
source.exclude_patterns = .git,__pycache__,*.pyc,*.db,bin,.buildozer

version = 0.2

# ------------------------------------------------------------------ المتطلبات
# ملاحظات بناء مهمة:
#  * p4a يثبّت المتطلبات غير المزودة بـ recipe عبر pip --no-deps، لذا يجب
#    إدراج كل التبعيات يدوياً (fonttools و defusedxml تبعياتا fpdf2).
#  * python-bidi مثبّت على 0.4.2 (الإصدارات الأحدث مبنية بـ Rust وتفشل).
#  * fpdf2 مثبّت على 2.7.9: يستورد Pillow اختيارياً، ولا نحتاجه (لا صور
#    في PDF) — تجنّباً لبناء Pillow الثقيل على أندرويد.
#  * Kivy 2.3.0 مطابق لوصفة p4a v2024.01.21 (Python 3.11.5 + NDK r25b).
requirements = python3,kivy==2.3.0,arabic-reshaper==3.1.0,python-bidi==0.4.2,six,fpdf2==2.7.9,fonttools==4.53.0,defusedxml

orientation = portrait
fullscreen = 0

log_level = 2

# ------------------------------------------------------------------ أندرويد
# توافق مُتحقَّق منه: android.api=34 مع minapi=24 و ndk_api=24 (متسقة).
android.api = 34
android.minapi = 24
android.ndk_api = 24
# NDK r25b مطلوب حرفياً بواسطة p4a v2024.01.21 (تجنّباً لفشل ترجمة Python).
android.ndk = 25b
android.archs = arm64-v8a, armeabi-v7a
android.allow_backup = True
# قبول تراخيص SDK تلقائياً (مطلوب عند تنزيل المكوّنات الناقصة أوّل مرة).
android.accept_sdk_license = True
android.permissions = WRITE_EXTERNAL_STORAGE,READ_EXTERNAL_STORAGE

# الخطوط (Amiri) والأيقونات تُضمَّن تلقائياً عبر source.include_exts.
#android.add_src =

# ------------------------------------------------------------------ مسار Android SDK
# IMPORTANT: buildozer لا يقرأ ANDROID_HOME بنفسه، بل يقرأ هذا المفتاح،
# ومتغيّر البيئة APP_ANDROID_SDK_PATH يتجاوزه تلقائياً (السطر يجب أن
# يبقى غير معلَّق كي يعمل التطبيق عبر البيئة).
#
# - بناء محلي على الجهاز (ويندوز/WSL) مع ربط الـ SDK الموجود لديك:
#       Windows : set APP_ANDROID_SDK_PATH=C:\Users\Hamza\AppData\Local\Android\Sdk
#       WSL     : export APP_ANDROID_SDK_PATH=/mnt/c/Users/Hamza/AppData/Local/Android/Sdk
#   (يُفضَّل أن يحوي الـ SDK على cmdline-tools/platform 34، وإلا اتركه فارغاً)
# - ربط نفس المسار للأدوات الأخرى (gradle...) عبر ANDROID_HOME:
#       export ANDROID_HOME="$APP_ANDROID_SDK_PATH"
# - حين يبقى فارغاً (وضع CI على GitHub Actions) يُنزِّل buildozer SDKه
#   الخاص في ~/.buildozer/android-sdk ويثبّت ما ينقصه تلقائياً.
android.sdk_path =

# إصدار python-for-android ثابت: Python 3.11.5 + NDK r25b (متوافق مع Kivy 2.3.0)
p4a.branch = v2024.01.21
