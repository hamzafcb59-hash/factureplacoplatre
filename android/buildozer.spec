[app]

title = Placoplatre BA13
package.name = placoplatreba13
package.domain = org.placo

source.dir = .
source.include_exts = py,png,jpg,kv,atlas,ttf
# يُستبعد ملف قاعدة البيانات المحلي إن وُجد
source.exclude_patterns = .git,__pycache__,*.pyc,*.db,bin,.buildozer

version = 0.1

# ملاحظة: python-bidi يجب تثبيته على 0.4.2 (الإصدارات الأحدث تفشل مع buildozer).
# Pillow غير مطلوب (لا نُدرج صوراً في PDF) — يُتجاوز لتفادي بناء ثقيل على أندرويد.
# مهم: p4a الحالي يبني Python 3.14 افتراضياً وKivy 2.3.x لا يدعمه، لذا نُثبّت
# python3 وhostpython3 على 3.12.9 (Kivy 2.3.x يدعم حتى 3.12/3.13).
requirements = python3==3.12.9,hostpython3==3.12.9,kivy==2.3.0,arabic-reshaper,python-bidi==0.4.2,six,fpdf2,fonttools,defusedxml

orientation = portrait
fullscreen = 0

log_level = 2

# ---------------------------------------------------------------- Android
android.api = 34
android.minapi = 24
android.ndk_api = 24
android.archs = arm64-v8a, armeabi-v7a
android.allow_backup = True
android.accept_sdk_license = True
android.permissions = WRITE_EXTERNAL_STORAGE,READ_EXTERNAL_STORAGE

# يُضمّن مجلد assets (الخطوط Amiri) تلقائياً عبر source.include_exts
android.add_src =

# في حال استعملت مكتبات Java لاحقاً (مشاركة PDF عبر Intent):
# android.add_jars = foo.jar
# android.add_activities = ...

# ---------------------------------------------------------------- الأسطر التالية اختيارية
# p4a.branch = master
# buildozer.spec
