import json, os, sys, time, threading, subprocess, shutil, ipaddress, datetime, collections, re
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
import urllib.parse, urllib.request
try:
    import arabic_reshaper
    from bidi.algorithm import get_display as _bidi_display
except ImportError:
    arabic_reshaper = None
    _bidi_display = None

def _ui_text(value):
    value = _ar(value)
    if isinstance(value, str) and arabic_reshaper is not None and _bidi_display is not None:
        try:
            return _bidi_display(arabic_reshaper.reshape(value))
        except Exception:
            return value
    return value



# Arabic-first interface localization. Internal FFmpeg values and saved config keys
# remain unchanged; only user-facing captions are translated.
_AR = {
'AMIR SAT  |  PROFESSIONAL BROADCAST CONTROL  |  UDP MPEG-TS':'أمير سات | لوحة التحكم الاحترافية للبث | بث UDP MPEG-TS',
'AMIR SAT | PROFESSIONAL BROADCAST CONTROL | UDP MPEG-TS':'أمير سات | لوحة التحكم الاحترافية للبث | بث UDP MPEG-TS',
'CHANNELS':'القنوات', 'Channel Name':'اسم القناة', 'Source':'المصدر', 'Status':'الحالة',
'UDP Output':'خرج UDP', 'Now Playing':'يعمل الآن', 'Elapsed':'المدة', 'Bitrate':'معدل البث',
'#':'م', 'LIVE PREVIEW / SELECTED CHANNEL':'معاينة البث المباشر / القناة المحددة',
'VLC STREAM PREVIEW\\nSelect a channel, then click Start VLC Preview':'معاينة البث عبر VLC\\nحدد قناة ثم اضغط بدء المعاينة',
'Start VLC Preview':'▶ بدء المعاينة', 'Stop':'■ إيقاف', 'CHANNEL CONTROL':'التحكم في القناة',
'Select a channel from the list, then open its own settings page.':'حدد قناة من القائمة لفتح صفحة إعداداتها المستقلة.',
'⚙  OPEN CHANNEL SETTINGS':'⚙ فتح إعدادات القناة',
'Each channel has independent Video, Audio, Logo / OSD, Playlist, Playback and Recovery settings.':'لكل قناة إعدادات مستقلة للفيديو والصوت والشعار والكتابة وقائمة التشغيل والاستعادة.',
'+ Add Channel':'➕ إضافة قناة', 'Delete Channel':'🗑 حذف القناة',
'Channel Settings':'الإعدادات العامة', 'Playlist':'قائمة التشغيل', 'ON-SCREEN GRAPHICS':'الشعارات والإعلانات',
'Logo / Text':'الشعار والكتابة', 'Advertising':'الإعلانات', 'Schedule':'الجدولة', 'Advanced':'إعدادات متقدمة',
'ON-SCREEN GRAPHICS CONTROL':'التحكم في عناصر الشاشة',
'Each element is controlled independently for the selected channel.':'يمكن التحكم في كل عنصر بشكل مستقل للقناة المحددة.',
'Channel Logo':'شعار القناة', 'Automatic Movie Filename':'اسم ملف الفيديو تلقائيًا',
'Custom Text Overlay':'كتابة مخصصة على الشاشة', 'Advertisement Breaks':'فواصل إعلانية',
'Moving News / Promo Ticker':'شريط الأخبار والإعلانات المتحرك', 'Clock':'الساعة',
'ON / OFF':'تشغيل / إيقاف', 'Ticker text':'نص الشريط المتحرك',
'Ticker speed (pixels / second)':'سرعة الشريط (بكسل / ثانية)', 'Clock color':'لون الساعة',
'Note: Any active overlay requires video re-encoding. Keep switches OFF to preserve Copy mode and minimize CPU usage.':'تنبيه: تشغيل أي عنصر على الصورة يتطلب إعادة ترميز الفيديو. اترك العناصر مغلقة للحفاظ على وضع النسخ وتقليل استهلاك المعالج.',
'Channel Name':'اسم القناة', 'UDP multicast IP':'عنوان البث الجماعي UDP', 'UDP Port':'منفذ UDP',
'Video Encoding':'ترميز الفيديو', 'Processing Device':'وحدة المعالجة', 'Resolution':'الدقة',
'Frame Rate':'معدل الإطارات', 'Video Bitrate (Kbps)':'معدل بت الفيديو (Kbps)',
'Bitrate Mode':'نمط معدل البت', 'Audio Encoding':'ترميز الصوت', 'Audio Bitrate (Kbps)':'معدل بت الصوت (Kbps)',
'Bitrate: select a preset or type any positive Kbps value.':'معدل البت: اختر قيمة جاهزة أو أدخل أي قيمة موجبة بالكيلوبت.',
'Logo Image (PNG/JPG)':'صورة الشعار (PNG/JPG)', 'Logo Position':'موضع الشعار', 'Logo Width (pixels)':'عرض الشعار (بكسل)',
'Overlay Text':'الكتابة على الشاشة', 'Browse Logo Image':'📁 اختيار صورة الشعار',
'Show current movie filename on screen':'إظهار اسم الفيديو الحالي على الشاشة', 'Title Color':'لون العنوان',
'Title Font Size':'حجم خط العنوان', 'Title Style':'نمط العنوان', 'Underline / Accent':'لون الخط السفلي',
'Horizontal Position (0.00–0.95)':'الموضع الأفقي (0.00–0.95)', 'Vertical Position (0.00–0.95)':'الموضع الرأسي (0.00–0.95)',
'Logo and text overlays require video re-encoding.\\nUse PNG with transparency for best results.':'إظهار الشعار والكتابة يتطلب إعادة ترميز الفيديو.\\nاستخدم صورة PNG بخلفية شفافة للحصول على أفضل نتيجة.',
'Loop playlist automatically':'تكرار قائمة التشغيل تلقائيًا',
'Resume saved file and playback position after power loss':'استكمال آخر ملف وموضع تشغيل بعد انقطاع الكهرباء',
'LOW CPU/RAM: use copy + Original resolution/FPS/bitrate and disable overlays when possible. CPU re-encoding is limited to one video thread per channel; GPU uses NVIDIA NVENC when supported. GPU selection does not change stream-copy mode.':'لتقليل استهلاك المعالج والذاكرة: استخدم النسخ الأصلي والدقة ومعدل الإطارات ومعدل البت الأصلي، وأوقف عناصر الشاشة عند عدم الحاجة. إعادة الترميز محدودة بخيط معالجة واحد لكل قناة، وتُستخدم بطاقة NVIDIA عند دعم NVENC.',
'Add Ads':'➕ إضافة إعلانات', 'Remove Selected':'🗑 حذف المحدد',
'Enable advertisement breaks for this channel':'تفعيل الفواصل الإعلانية لهذه القناة',
'Play ad break after every N movies:':'تشغيل فاصل إعلاني بعد كل عدد من الأفلام:',
'Playback order: Movie ends → advertisement playlist → next movie. Ads are not preloaded.':'ترتيب التشغيل: نهاية الفيلم ← قائمة الإعلانات ← الفيلم التالي. لا يتم تحميل الإعلانات مسبقًا.',
'＋ Add Folder':'📁 إضافة مجلد', '＋ Add Files':'🎞 إضافة ملفات', '⚙ Channel Settings':'⚙ إعدادات القناة',
'▶ Preview':'▶ معاينة', 'Overlay Editor':'🎨 محرر مواضع العناصر', 'Movie Promo':'🎬 ملصق الفيلم',
'▶ Start Channel':'▶ تشغيل القناة', '■ Stop Channel':'■ إيقاف القناة',
'Start All':'▶ تشغيل الكل', 'Stop All':'■ إيقاف الكل', 'Save All':'💾 حفظ الكل',
'Global Settings':'⚙ الإعدادات العامة', 'Defender Optimization':'🛡 إعدادات الحماية',
'Test NVIDIA':'اختبار بطاقات الرسومات', 'Exit':'خروج', '◀ Previous':'◀ السابق', '▶ Play Selected':'▶ تشغيل المحدد', 'Next ▶':'التالي ▶',
'Channel':'القناة', 'Media file':'ملف الوسائط', 'Browse':'استعراض',
'Date (YYYY-MM-DD)':'التاريخ (سنة-شهر-يوم)', 'Time (24-hour HH:MM)':'الوقت (24 ساعة)', 'Repeat':'التكرار',
'Add Schedule':'➕ إضافة موعد', 'Remove Selected':'🗑 حذف المحدد',
'At the scheduled time, playback on that channel is interrupted immediately. The scheduled video starts from the beginning; when it ends, the channel continues through its normal playlist. Other channels are not affected.':'في الموعد المحدد يتوقف تشغيل القناة مؤقتًا ويبدأ الفيديو المجدول من بدايته. بعد انتهائه تعود القناة إلى قائمة التشغيل المعتادة، دون التأثير على القنوات الأخرى.',
'FFmpeg executable path (optional when bundled):':'مسار ملف FFmpeg (اختياري إذا كان مرفقًا مع البرنامج):',
'Automatically start configured channels when the app opens':'تشغيل القنوات التي تحتوي على ملفات تلقائيًا عند فتح البرنامج',
'Start AMIR SAT automatically when Windows starts':'تشغيل أمير سات تلقائيًا عند بدء ويندوز',
'Enable Smart Broadcast Watchdog (up to 3 worker recovery attempts)':'تفعيل مراقبة البث وإعادة تشغيل القناة عند التعطل (حتى 3 محاولات)',
'Enable optional black-frame / audio-silence spot checks (higher CPU use)':'تفعيل فحص اختياري للشاشة السوداء وصمت الصوت (يستهلك معالجًا إضافيًا)',
'Signal checks are diagnostic only. Black/silence warnings never trigger automatic restarts.':'الفحوصات للتشخيص فقط، ولا تؤدي تحذيرات الشاشة السوداء أو صمت الصوت إلى إعادة تشغيل تلقائية.',
'Save FFmpeg Path':'💾 حفظ مسار FFmpeg', 'Test FFmpeg + NVIDIA NVENC':'اختبار FFmpeg و NVIDIA NVENC',
'Channel Settings Backup & Restore':'النسخ الاحتياطي واستعادة إعدادات القنوات',
'Auto-save and two local backup copies are enabled. Export a separate copy too.':'الحفظ التلقائي مع الاحتفاظ بنسختين احتياطيتين محليتين مفعل. يمكنك أيضًا تصدير نسخة خارجية.',
'Promo title:':'عنوان الإعلان:', 'Caption:':'النص الظاهر:', 'Position:':'الموضع:', 'Poster width (pixels):':'عرض الملصق (بكسل):',
'Search Posters by Title':'بحث عن ملصق بالعنوان', 'Use Selected Poster':'استخدام الملصق المحدد', 'Browse Poster…':'استعراض الملصقات…',
'Save Promo':'💾 حفظ الإعلان', '16:9 layout editor. Use Video Preview to extract a real frame, then position the logo and title.':'محرر تخطيط بنسبة 16:9. استخرج لقطة من معاينة الفيديو ثم حدد موضع الشعار والعنوان.',
'CHANNEL LOGO':'شعار القناة', 'Movie Title':'عنوان الفيلم', '− Size':'− تصغير', '+ Size':'+ تكبير', 'Save Layout':'💾 حفظ التخطيط',
'PROCESSOR LOAD':'استهلاك المعالج', 'SYSTEM MEMORY':'استهلاك الذاكرة', 'FFMPEG PROGRESS RATE':'معدل تدفق FFmpeg', 'CHANNEL STATUS':'حالة القنوات',
'PROCESSOR':'المعالج', 'SYSTEM MEMORY':'ذاكرة النظام', 'CHANNELS':'القنوات',
'READY  |  SYSTEM STANDBY':'جاهز | النظام في وضع الاستعداد',
'READY':'جاهز', 'RUNNING':'يعمل', 'STOPPED':'متوقف', 'ERROR':'خطأ', 'STARTING':'جارٍ التشغيل',
'No video selected':'لا يوجد فيديو محدد', 'VLC preview stopped':'معاينة VLC متوقفة',
'Add a video first':'أضف فيديو أولًا', 'Choose channel logo':'اختر شعار القناة', 'Choose video folder':'اختر مجلد الفيديوهات',
'Choose scheduled video':'اختر الفيديو المجدول', 'Select video files':'حدد ملفات الفيديو',
'Extracting preview frame…':'جارٍ استخراج لقطة المعاينة…', 'Could not display preview: ':'تعذر عرض المعاينة: ', 'Preview failed: ':'فشلت المعاينة: ',
'Invalid setting':'إعداد غير صالح', 'Invalid channel settings':'إعدادات القناة غير صالحة', 'Saved':'تم الحفظ', 'Restored':'تمت الاستعادة',
'Keep at least one channel. You can clear its playlist instead.':'يجب الاحتفاظ بقناة واحدة على الأقل. يمكنك حذف ملفات قائمة التشغيل بدلًا من حذف القناة.',
'Stop all channels before deleting a channel. This protects channel-to-process assignments.':'أوقف جميع القنوات قبل حذف قناة، للحفاظ على ارتباط القنوات بعمليات البث.',
'Delete %s and its settings?':'هل تريد حذف القناة %s وإعداداتها؟',
'Ad interval must be a positive whole number':'يجب أن يكون الفاصل الإعلاني رقمًا صحيحًا موجبًا',
'Ticker speed must be between 20 and 300':'يجب أن تكون سرعة الشريط بين 20 و300',
'Logo width must be positive':'يجب أن يكون عرض الشعار رقمًا موجبًا',
'UDP port must be 1-65535':'يجب أن يكون منفذ UDP بين 1 و65535',
'Video bitrate must be positive':'يجب أن يكون معدل بت الفيديو رقمًا موجبًا',
'Audio bitrate must be positive':'يجب أن يكون معدل بت الصوت رقمًا موجبًا',
'CH':'قناة', 'VLC':'معاينة VLC', 'Preview':'المعاينة', 'Save':'حفظ', 'Cancel':'إلغاء',
'Channel Manager':'إدارة القنوات', 'Delete Channel':'حذف القناة', 'Channel running':'القناة تعمل',
'Preview failed':'فشلت المعاينة', 'Overlay Editor':'محرر مواضع العناصر', 'Layout saved for this channel.':'تم حفظ التخطيط لهذه القناة.',
'All channel settings saved successfully':'تم حفظ إعدادات جميع القنوات بنجاح',
}


_AR.update({
    'Add Files':'🎞 إضافة ملفات', 'Add Folder':'📁 إضافة مجلد', 'Remove':'🗑 حذف',
    '⚙ Channel Settings':'⚙ إعدادات القناة', '▶ Preview':'▶ معاينة الفيديو',
    '▶ Start Channel':'▶ تشغيل القناة', '■ Stop Channel':'■ إيقاف القناة',
    'Start All':'▶ تشغيل الكل', 'Stop All':'■ إيقاف الكل', 'Save All':'💾 حفظ الكل',
    'Global Settings':'⚙ الإعدادات العامة', 'Defender Optimization':'🛡 إعدادات الحماية',
    'Test NVIDIA':'اختبار NVIDIA', 'Exit':'خروج',
    'Add Channel':'➕ إضافة قناة', 'Delete Channel':'🗑 حذف القناة', 'Save Settings':'💾 حفظ الإعدادات',
    'Backup Settings':'🗄 إنشاء نسخة احتياطية', 'Restore Settings':'♻ استعادة نسخة',
    'Save':'💾 حفظ', 'Cancel':'إلغاء', 'Browse':'📁 استعراض', 'Choose':'اختيار',
    'Video Preview':'معاينة الفيديو', 'Global Settings / FFmpeg':'الإعدادات العامة / FFmpeg',
    'Movie Promo':'ملصق الفيلم', 'Overlay Layout Editor':'محرر مواضع عناصر الشاشة',
    'Select Video':'اختيار فيديو', 'Folder':'المجلد', 'Schedule':'الجدولة', 'Backup':'نسخة احتياطية',
    'Restore':'استعادة', 'Poster Search':'البحث عن ملصق', 'Poster Selected':'تم اختيار الملصق',
    'Poster Download':'تحميل الملصق', 'Poster Downloaded':'تم تحميل الملصق',
    'Search failed:':'فشل البحث:', 'Searching online…':'جارٍ البحث عبر الإنترنت…',
    'No poster results found.':'لم يتم العثور على ملصقات.', 'No supported videos found':'لم يتم العثور على فيديوهات مدعومة',
    'Choose a video from the playlist first.':'اختر فيديو من قائمة التشغيل أولًا.',
    'Stop channel before editing playlist':'أوقف القناة قبل تعديل قائمة التشغيل',
    'Start VLC Preview':'▶ بدء معاينة البث', 'VLC preview unavailable':'معاينة VLC غير متاحة',
    'VLC Preview':'معاينة VLC', 'FFmpeg Diagnostics':'تشخيص FFmpeg', 'Preview':'المعاينة',
    'Save Settings':'💾 حفظ الإعدادات', 'Backup':'نسخ احتياطي', 'Restore':'استعادة',
    'Add Schedule':'➕ إضافة موعد', 'Remove Selected':'🗑 حذف المحدد',
    'Select a video first':'اختر فيديو أولًا', 'Enabled':'مفعل', 'Disabled':'متوقف',
    'Add a channel first.':'أضف قناة أولًا.', 'Choose an existing video file.':'اختر ملف فيديو موجودًا.',
    'Choose a future date and time.':'اختر تاريخًا ووقتًا في المستقبل.',
    'Scheduled':'تمت الجدولة', 'Scheduled playback started: ':'بدأ تشغيل الفيديو المجدول: ',
    'Scheduled media missing: ':'ملف الوسائط المجدول غير موجود: ',
    'Select a channel':'حدد قناة', 'Channel Settings':'إعدادات القناة',
    'No video selected':'لا يوجد فيديو محدد', 'VLC preview stopped':'معاينة البث متوقفة',
    'VLC preview unavailable':'معاينة البث غير متاحة', 'READY  |  SYSTEM STANDBY':'جاهز | النظام في وضع الاستعداد',
    'Save Layout':'💾 حفظ التخطيط', 'Save Promo':'💾 حفظ الإعلان',
    'Automatic backup folder: ':'مجلد النسخ الاحتياطية التلقائية: ',
    'Poster width (pixels):':'عرض الملصق (بكسل):',
})


_AR.update({
    'Images':'صور', 'All':'كل الملفات', 'All files':'كل الملفات', 'Video files':'ملفات الفيديو',
    'Supported video files':'ملفات الفيديو المدعومة', 'JSON backup':'نسخة احتياطية JSON',
    'Choose channel logo':'اختر شعار القناة', 'Select video files':'حدد ملفات الفيديو',
    'Add advertisement videos':'إضافة ملفات الفيديو الإعلانية', 'Choose video folder':'اختر مجلد الفيديوهات',
    'Choose scheduled video':'اختر الفيديو المجدول', 'FFmpeg executable path (optional when bundled):':'مسار ملف FFmpeg (اختياري إذا كان مرفقًا مع البرنامج):',
    'Poster width must be between 80 and 900 pixels.':'يجب أن يكون عرض الملصق بين 80 و900 بكسل.',
    'Select and review a valid poster before enabling the promo.':'اختر ملصقًا صالحًا وراجعه قبل تفعيل الإعلان.',
    'Enter a movie title or add a movie file.':'أدخل اسم الفيلم أو أضف ملف فيديو.',
    'Choose a search result first.':'اختر نتيجة بحث أولًا.', 'This result has no artwork.':'هذه النتيجة لا تحتوي على صورة ملصق.',
    'Poster downloaded. Review the title and poster before enabling it.':'تم تحميل الملصق. راجع العنوان والصورة قبل تفعيلها.',
    'No poster results found.':'لم يتم العثور على ملصقات.', 'Search failed:':'فشل البحث:',
    'Backup exported successfully.':'تم تصدير النسخة الاحتياطية بنجاح.',
    'Replace current channel settings with this backup? Running channels will be stopped.':'هل تريد استبدال إعدادات القنوات الحالية بهذه النسخة الاحتياطية؟ سيتم إيقاف القنوات العاملة.',
    'Not an AMIR SAT backup file':'هذا الملف ليس نسخة احتياطية لبرنامج أمير سات.',
    'Invalid channel data':'بيانات القنوات غير صالحة', 'Invalid global settings':'الإعدادات العامة غير صالحة',
    'Settings restored. Restart channels when ready.':'تمت استعادة الإعدادات. أعد تشغيل القنوات عندما تكون جاهزًا.',
    'Choose a video from the playlist first.':'اختر فيديو من قائمة التشغيل أولًا.',
    'VLC runtime could not be loaded: ':'تعذر تحميل مكتبات VLC: ',
    'Install VLC 3.x 64-bit and restart AMIR SAT.':'ثبت VLC إصدار 64 بت ثم أعد تشغيل أمير سات.',
    'Set a valid UDP output IP and port for this channel.':'أدخل عنوان IP ومنفذ UDP صالحين لهذه القناة.',
    'VLC could not start playback. Check the UDP stream and VLC installation.':'تعذر بدء المعاينة. تحقق من بث UDP وتثبيت VLC.',
    'FFmpeg was not found. Set ffmpeg.exe in Global Settings.':'لم يتم العثور على FFmpeg. حدد ملف ffmpeg.exe من الإعدادات العامة.',
    'Add a video first':'أضف فيديو أولًا', 'Choose an existing video file.':'اختر ملف فيديو موجودًا.',
    'Choose a future date and time.':'اختر تاريخًا ووقتًا في المستقبل.',
})

_AR.update({
    'AMIR SAT  |  PROFESSIONAL BROADCAST CONTROL  |  UDP MPEG-TS':'أمير سات | لوحة التحكم الاحترافية للبث | بث UDP MPEG-TS',
    'CHANNELS':'القنوات', 'LIVE PREVIEW / SELECTED CHANNEL':'معاينة البث المباشر / القناة المحددة',
    'VLC STREAM PREVIEW\\nSelect a channel, then click Start VLC Preview':'معاينة البث عبر VLC\\nحدد قناة ثم اضغط بدء المعاينة',
    'Start VLC Preview':'▶ بدء المعاينة', 'Stop':'■ إيقاف',
    '+ Add Channel':'➕ إضافة قناة', 'Delete Channel':'🗑 حذف القناة',
    'Channel Settings':'إعدادات القناة', 'Playlist':'قائمة التشغيل',
    'ON-SCREEN GRAPHICS':'الشعارات والإعلانات', 'Logo / Text':'الشعار والكتابة',
    'Advertising':'الإعلانات', 'Schedule':'الجدولة', 'Advanced':'إعدادات متقدمة',
    'ON-SCREEN GRAPHICS CONTROL':'التحكم في عناصر الشاشة',
    'Each element is controlled independently for the selected channel.':'يمكن التحكم في كل عنصر بشكل مستقل للقناة المحددة.',
    'ON / OFF':'تشغيل / إيقاف', 'Ticker text':'نص الشريط المتحرك',
    'Ticker speed (pixels / second)':'سرعة الشريط (بكسل / ثانية)', 'Clock color':'لون الساعة',
    'Note: Any active overlay requires video re-encoding. Keep switches OFF to preserve Copy mode and minimize CPU usage.':'تنبيه: تشغيل أي عنصر على الصورة يتطلب إعادة ترميز الفيديو. اترك العناصر مغلقة للحفاظ على وضع النسخ وتقليل استهلاك المعالج.',
    'Choose channel logo':'اختر شعار القناة', 'Browse Logo Image':'📁 اختيار صورة الشعار',
    'Logo Image (PNG/JPG)':'صورة الشعار (PNG/JPG)', 'Logo Position':'موضع الشعار',
    'Logo Width (pixels)':'عرض الشعار (بكسل)', 'Overlay Text':'الكتابة على الشاشة',
    'Logo and text overlays require video re-encoding.\\nUse PNG with transparency for best results.':'إظهار الشعار والكتابة يتطلب إعادة ترميز الفيديو.\\nاستخدم صورة PNG بخلفية شفافة للحصول على أفضل نتيجة.',
    'Loop playlist automatically':'تكرار قائمة التشغيل تلقائيًا',
    'Resume saved file and playback position after power loss':'استكمال آخر ملف وموضع تشغيل بعد انقطاع الكهرباء',
    'Add Ads':'➕ إضافة إعلانات', 'Remove Selected':'🗑 حذف المحدد',
    'Enable advertisement breaks for this channel':'تفعيل الفواصل الإعلانية لهذه القناة',
    'Play ad break after every N movies:':'تشغيل فاصل إعلاني بعد كل عدد من الأفلام:',
    'Playback order: Movie ends → advertisement playlist → next movie. Ads are not preloaded.':'ترتيب التشغيل: نهاية الفيلم ← قائمة الإعلانات ← الفيلم التالي. لا يتم تحميل الإعلانات مسبقًا.',
    '＋ Add Folder':'📁 إضافة مجلد', '＋ Add Files':'🎞 إضافة ملفات',
    '⚙ Channel Settings':'⚙ إعدادات القناة', '▶ Preview':'▶ معاينة',
    'Overlay Editor':'🎨 محرر مواضع العناصر', 'Movie Promo':'🎬 ملصق الفيلم',
    '▶ Start Channel':'▶ تشغيل القناة', '■ Stop Channel':'■ إيقاف القناة',
    'Start All':'▶ تشغيل الكل', 'Stop All':'■ إيقاف الكل', 'Save All':'💾 حفظ الكل',
    'Global Settings':'⚙ الإعدادات العامة', 'Defender Optimization':'🛡 إعدادات الحماية',
    'Test NVIDIA':'اختبار بطاقات الرسومات', 'Exit':'خروج',
    '◀ Previous':'◀ السابق', '▶ Play Selected':'▶ تشغيل المحدد', 'Next ▶':'التالي ▶',
    'Channel':'القناة', 'Media file':'ملف الوسائط', 'Browse':'استعراض',
    'Date (YYYY-MM-DD)':'التاريخ (سنة-شهر-يوم)', 'Time (24-hour HH:MM)':'الوقت (24 ساعة)',
    'Repeat':'التكرار', 'Add Schedule':'➕ إضافة موعد',
    'Extracting preview frame…':'جارٍ استخراج لقطة المعاينة…',
    'Could not display preview: ':'تعذر عرض المعاينة: ', 'Preview failed: ':'فشلت المعاينة: ',
    'FFmpeg executable path (optional when bundled):':'مسار ملف FFmpeg (اختياري إذا كان مرفقًا مع البرنامج):',
    'Automatically start configured channels when the app opens':'تشغيل القنوات المجهزة تلقائيًا عند فتح البرنامج',
    'Start AMIR SAT automatically when Windows starts':'تشغيل أمير سات تلقائيًا عند بدء ويندوز',
    'Enable Smart Broadcast Watchdog (up to 3 worker recovery attempts)':'تفعيل مراقبة البث وإعادة تشغيل القناة عند التعطل (حتى 3 محاولات)',
    'Enable optional black-frame / audio-silence spot checks (higher CPU use)':'تفعيل فحص اختياري للشاشة السوداء وصمت الصوت (يستهلك معالجًا إضافيًا)',
    'Signal checks are diagnostic only. Black/silence warnings never trigger automatic restarts.':'الفحوصات للتشخيص فقط، ولا تؤدي تحذيرات الشاشة السوداء أو صمت الصوت إلى إعادة تشغيل تلقائية.',
    'Save FFmpeg Path':'💾 حفظ مسار FFmpeg', 'Test FFmpeg + NVIDIA NVENC':'اختبار FFmpeg وترميز NVIDIA NVENC',
    'Channel Settings Backup & Restore':'النسخ الاحتياطي واستعادة إعدادات القنوات',
    'Auto-save and two local backup copies are enabled. Export a separate copy too.':'الحفظ التلقائي مع الاحتفاظ بنسختين احتياطيتين محليتين مفعل. يمكنك أيضًا تصدير نسخة خارجية.',
    'Promo title:':'عنوان الإعلان:', 'Caption:':'النص الظاهر:', 'Position:':'الموضع:',
    'Poster width (pixels):':'عرض الملصق (بكسل):', 'Search Posters by Title':'بحث عن ملصق بالعنوان',
    'Use Selected Poster':'استخدام الملصق المحدد', 'Browse Poster…':'استعراض الملصقات…',
    'Save Promo':'💾 حفظ الإعلان',
    '16:9 layout editor. Use Video Preview to extract a real frame, then position the logo and title.':'محرر تخطيط بنسبة 16:9. استخرج لقطة من معاينة الفيديو ثم حدد موضع الشعار والعنوان.',
    'CHANNEL LOGO':'شعار القناة', 'Save Layout':'💾 حفظ التخطيط',
    'Automatic backup folder: ':'مجلد النسخ الاحتياطية التلقائية: ',
    'Enable movie promo poster on this channel':'تفعيل ملصق الفيلم لهذه القناة',
    'Select video files':'حدد ملفات الفيديو', 'Choose video folder':'اختر مجلد الفيديوهات',
    'Choose scheduled video':'اختر الفيديو المجدول', 'Add advertisement videos':'إضافة ملفات الفيديو الإعلانية',
    'All files':'كل الملفات', 'Supported video files':'ملفات الفيديو المدعومة',
    'VLC Preview':'معاينة البث', 'VLC Preview':'معاينة البث',
    'Channel Manager':'إدارة القنوات', 'Delete %s and its settings?':'هل تريد حذف القناة %s وإعداداتها؟',
    'Keep at least one channel. You can clear its playlist instead.':'يجب الاحتفاظ بقناة واحدة على الأقل. يمكنك حذف ملفات قائمة التشغيل بدلًا من حذف القناة.',
    'Stop all channels before deleting a channel. This protects channel-to-process assignments.':'أوقف جميع القنوات قبل حذف قناة، للحفاظ على ارتباط القنوات بعمليات البث.',
})

_ENUM_AR = {
    'Original':'الأصلي', 'copy':'نسخ دون تحويل', 'libx264':'ترميز H.264', 'libx265':'ترميز H.265',
    'CPU':'المعالج', 'GPU':'بطاقة الرسومات', 'Top Left':'أعلى اليسار', 'Top Right':'أعلى اليمين',
    'Bottom Left':'أسفل اليسار', 'Bottom Right':'أسفل اليمين', 'Center':'المنتصف',
    'white':'أبيض', 'yellow':'أصفر', 'gold':'ذهبي', 'cyan':'سماوي', 'red':'أحمر', 'lime':'أخضر', 'orange':'برتقالي',
    'Bold':'عريض', 'Bold + Shadow':'عريض مع ظل', 'Outline':'محدد بإطار', '3D Shadow':'ظل ثلاثي الأبعاد',
    'None':'بدون', 'Purple':'بنفسجي', 'Silver':'فضي', 'Blue':'أزرق',
    'Once':'مرة واحدة', 'Daily':'يوميًا', 'Weekly':'أسبوعيًا',
    '1080p':'1080p', '720p':'720p', '480p':'480p', '24':'24', '25':'25', '30':'30', '50':'50', '60':'60',
    'VBR':'معدل بت متغير', 'CBR':'معدل بت ثابت', 'aac':'ترميز AAC', 'mp2':'ترميز MP2',
    '64':'64', '96':'96', '128':'128', '160':'160', '192':'192', '256':'256', '320':'320',
    '500':'500', '800':'800', '1000':'1000', '1500':'1500', '2000':'2000', '2500':'2500', '3000':'3000', '4000':'4000', '5000':'5000', '6000':'6000', '8000':'8000',
}
_ENUM_BACK = {v:k for k,v in _ENUM_AR.items()}

def _display_enum(value):
    shown = _ENUM_AR.get(str(value), str(value))
    return _ui_text(shown) if str(value) in _ENUM_AR else shown
def _internal_enum(value):
    if str(value) in _ENUM_BACK: return _ENUM_BACK[str(value)]
    # Tk receives shaped Arabic labels; map those back to the unchanged config values.
    for shown, original in _ENUM_BACK.items():
        if str(value) == _ui_text(shown): return original
    return str(value)

def _ar(value):
    if not isinstance(value, str):
        return value
    if value in _AR:
        return _AR[value]
    if value in _ENUM_AR:
        return _ENUM_AR[value]
    # Translate common dynamic status fragments while leaving paths, filenames,
    # codec names, IP addresses and user-entered values intact.
    replacements = [
        ('Running:', 'القنوات العاملة:'), ('Channels:', 'عدد القنوات:'), ('Selected:', 'المحدد:'),
        ('ERROR:', 'خطأ:'), ('RUNNING', 'يعمل'), ('STOPPED', 'متوقف'), ('STARTING', 'جارٍ التشغيل'),
        ('CPU', 'المعالج'), ('RAM', 'الذاكرة'), ('OUTPUT', 'الخرج'), ('CHANNELS', 'القنوات'),
        ('Configured', 'المجهزة'), ('Disk: OK', 'حالة القرص: جيدة'), ('LOW DISK', 'مساحة القرص منخفضة'),
        ('Channel ', 'قناة '), ('CH ', 'قناة '), ('VLC preview stopped', 'معاينة VLC متوقفة'),
        ('No video selected', 'لا يوجد فيديو محدد'), ('Save Layout', 'حفظ التخطيط'),
    ]
    out=value
    for a,b in replacements:
        out=out.replace(a,b)
    return out

# Translate captions at widget creation so dynamically generated forms are covered too.
def _wrap_text_constructor(cls):
    original=cls
    def factory(*args, **kwargs):
        if isinstance(kwargs.get('text'), str): kwargs['text']=_ui_text(kwargs['text'])
        return original(*args, **kwargs)
    return factory

tk.Label=_wrap_text_constructor(tk.Label)
tk.Button=_wrap_text_constructor(tk.Button)
ttk.Label=_wrap_text_constructor(ttk.Label)
ttk.Button=_wrap_text_constructor(ttk.Button)
ttk.Checkbutton=_wrap_text_constructor(ttk.Checkbutton)
ttk.Radiobutton=_wrap_text_constructor(ttk.Radiobutton)
_original_combobox=ttk.Combobox
def _arabic_combobox(*args, **kwargs):
    if isinstance(kwargs.get('values'), (list, tuple)):
        kwargs['values']=tuple(_display_enum(v) for v in kwargs['values'])
    return _original_combobox(*args, **kwargs)
ttk.Combobox=_arabic_combobox

_original_heading=ttk.Treeview.heading
def _arabic_heading(self, column, option=None, **kwargs):
    if isinstance(kwargs.get('text'), str): kwargs['text']=_ui_text(kwargs['text'])
    return _original_heading(self, column, option, **kwargs)
ttk.Treeview.heading=_arabic_heading
_original_tree_item=ttk.Treeview.item
def _arabic_tree_item(self, item, option=None, **kwargs):
    if isinstance(kwargs.get('values'), (list, tuple)):
        kwargs['values']=tuple(_ui_text(v) if isinstance(v,str) else v for v in kwargs['values'])
    return _original_tree_item(self, item, option, **kwargs)
ttk.Treeview.item=_arabic_tree_item
_original_listbox_insert=tk.Listbox.insert
def _arabic_listbox_insert(self, index, *elements):
    elements=tuple(_ui_text(v) if isinstance(v,str) else v for v in elements)
    return _original_listbox_insert(self,index,*elements)
tk.Listbox.insert=_arabic_listbox_insert
_original_notebook_add=ttk.Notebook.add
def _arabic_notebook_add(self, child, **kwargs):
    if isinstance(kwargs.get('text'), str): kwargs['text']=_ui_text(kwargs['text'])
    return _original_notebook_add(self, child, **kwargs)
ttk.Notebook.add=_arabic_notebook_add


for _dialog_name in ('askopenfilename','askopenfilenames','askdirectory','asksaveasfilename'):
    if hasattr(filedialog, _dialog_name):
        _old_dialog=getattr(filedialog, _dialog_name)
        def _make_dialog(old):
            def _dialog(*args, **kwargs):
                if isinstance(kwargs.get('title'), str): kwargs['title']=_ui_text(kwargs['title'])
                if isinstance(kwargs.get('filetypes'), (list, tuple)):
                    kwargs['filetypes']=[(_ui_text(label), pattern) for label,pattern in kwargs['filetypes']]
                return old(*args, **kwargs)
            return _dialog
        setattr(filedialog, _dialog_name, _make_dialog(_old_dialog))

for _cls in (tk.Tk, tk.Toplevel):
    _original_title=_cls.title
    def _make_title(original):
        def _title(self, string=None):
            return original(self, _ui_text(string)) if string is not None else original(self)
        return _title
    _cls.title=_make_title(_original_title)

# Arabic message boxes, including validation and confirmation dialogs.
for _method in ('showinfo','showwarning','showerror','askyesno','askokcancel'):
    if hasattr(messagebox, _method):
        _old=getattr(messagebox, _method)
        def _make_msg(old):
            def _msg(*args, **kwargs):
                args=list(args)
                if len(args)>0: args[0]=_ui_text(args[0])
                if len(args)>1: args[1]=_ui_text(args[1])
                if isinstance(kwargs.get('title'),str): kwargs['title']=_ui_text(kwargs['title'])
                if isinstance(kwargs.get('message'),str): kwargs['message']=_ui_text(kwargs['message'])
                return old(*args, **kwargs)
            return _msg
        setattr(messagebox, _method, _make_msg(_old))


APP = 'AMIR SAT TV Playout'
HOME = Path(os.environ.get('LOCALAPPDATA') or str(Path.home())) / 'ZYADGroupPlayout'
HOME.mkdir(parents=True, exist_ok=True)
CONFIG = HOME / 'channels.json'
lock = threading.RLock()
processes, workers, states, errors = {}, {}, {}, {}
telemetry = {}
stop_flags = set()
switch_requests = {}  # channel -> requested playlist index
# Smart Watchdog: restart only unexpectedly exited workers that were explicitly started.
desired_running = set()
watchdog_restarts = {}
watchdog_last_attempt = {}
WATCHDOG_INTERVAL_MS = 5000
WATCHDOG_RETRY_SECONDS = 10
WATCHDOG_MAX_RESTARTS = 3
# Optional diagnostic sampling is off by default to protect CPU on older PCs.
quality_warnings = {}
quality_probe_busy = False
quality_probe_next = 0
quality_probe_last = {}
RESTART_DELAY = 3
MAX_CONSECUTIVE_FAILURES = 3
STALL_TIMEOUT = 35  # seconds without FFmpeg output progress
STARTUP_GRACE = 45  # seconds before monitoring begins
MAX_ERROR_LOG_LINES = 5000
LOG_FILE = HOME / 'stream_errors.log'

def log_stream(i, message):
    try:
        with lock:
            # Rotate the stream log at 5 MB and retain one previous copy.
            try:
                if LOG_FILE.exists() and LOG_FILE.stat().st_size > 5 * 1024 * 1024:
                    rotated = LOG_FILE.with_suffix('.log.1')
                    if rotated.exists():
                        rotated.unlink()
                    LOG_FILE.replace(rotated)
            except OSError:
                pass
            with LOG_FILE.open('a', encoding='utf-8') as f:
                f.write('%s | Channel %02d | %s\n' %
                        (datetime.datetime.now().isoformat(timespec='seconds'), i + 1,
                         str(message).replace('\n', ' ')[:1200]))
    except OSError:
        pass



def defaults(i):
    return dict(name='قناة %02d' % (i+1), files=[], ip='239.1.1.%d' % (i+1), port=1234+i,
                mode='copy', processor='CPU', gpu_device='تلقائي', resolution='Original', fps='Original', video_kbps='Original',
                audio_codec='copy', audio_kbps='Original', text='', logo='', logo_position='Top Right', logo_width=140, bitrate_mode='Original', loop=True, resume=True,
                index=0, position=0.0, ad_files=[], ad_enabled=False, ad_interval=3, movies_since_ad=0, ad_index=0, movie_title_enabled=False, movie_title_color='white', movie_title_size=34, movie_title_style='Bold + Shadow', movie_title_bar='Gold', movie_title_x=0.05, movie_title_y=0.82, logo_enabled=False, free_text_enabled=False, ticker_enabled=False, ticker_text='', ticker_speed=80, clock_enabled=False, clock_color='white', overlay_layout={'logo': [0.88, 0.08, 0.12], 'text': [0.04, 0.06]}, overlay_font_size=26, promo_enabled=False, promo_poster='', promo_title='', promo_label='Coming Soon', promo_position='Bottom Right', promo_width=260)


BACKUP = HOME / 'channels.backup.json'
BACKUP2 = HOME / 'channels.backup2.json'
SETTINGS = HOME / 'settings.json'
SETTINGS_BACKUP = HOME / 'settings.backup.json'

def read_channels(path):
    data = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(data, list) or not all(isinstance(c, dict) for c in data):
        raise ValueError('Invalid channel list')
    if not data:
        return [defaults(0)]
    return [{**defaults(i), **item} for i, item in enumerate(data)]

def atomic_json(path, value):
    tmp = path.with_name(path.name + '.tmp')
    try:
        with tmp.open('w', encoding='utf-8') as f:
            json.dump(value, f, ensure_ascii=False, indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(str(tmp), str(path))
    finally:
        if tmp.exists():
            try: tmp.unlink()
            except OSError: pass

def load():
    for path in (CONFIG, BACKUP, BACKUP2):
        try:
            data = read_channels(path)
            if path != CONFIG:
                atomic_json(CONFIG, data)
            return data
        except (OSError, ValueError, TypeError):
            continue
    # Preserve corrupted files for investigation instead of silently overwriting them.
    if any(p.exists() for p in (CONFIG, BACKUP, BACKUP2)):
        raise RuntimeError('Saved channel data is unreadable. Files preserved in: ' + str(HOME))
    return [defaults(0)]

channels = load()

def save():
    with lock:
        # Keep a rolling second backup, and write the primary file last.
        if BACKUP.exists():
            try:
                read_channels(BACKUP)
                shutil.copy2(str(BACKUP), str(BACKUP2))
            except (OSError, ValueError, TypeError):
                pass
        atomic_json(BACKUP, channels)
        atomic_json(CONFIG, channels)


def ffmpeg_path():
    candidates = []
    if getattr(sys, 'frozen', False):
        candidates.append(Path(sys.executable).resolve().parent / 'ffmpeg.exe')
        if hasattr(sys, '_MEIPASS'):
            candidates.append(Path(sys._MEIPASS) / 'ffmpeg.exe')
    candidates.append(Path(__file__).resolve().parent / 'ffmpeg.exe')
    stored = settings.get('ffmpeg_path', '')
    if stored:
        candidates.append(Path(stored))
    for p in candidates:
        if p.is_file():
            return str(p)
    return shutil.which('ffmpeg')


def detect_gpu_adapters():
    """Detect display adapters and the hardware encoders available in this FFmpeg build."""
    adapters = []
    try:
        ps = (
            "Get-WmiObject Win32_VideoController | ForEach-Object { "
            "\"$($_.Name)|$($_.PNPDeviceID)\" }"
        )
        result = subprocess.run(
            ['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', ps],
            capture_output=True, text=True, timeout=10
        )
        for line in (result.stdout or '').splitlines():
            if '|' not in line:
                continue
            name, pnp = [part.strip() for part in line.split('|', 1)]
            if not name:
                continue
            pnp_upper = pnp.upper()
            name_upper = name.upper()
            if 'VEN_10DE' in pnp_upper or 'NVIDIA' in name_upper:
                vendor, encoder = 'NVIDIA', 'nvenc'
            elif 'VEN_8086' in pnp_upper or 'INTEL' in name_upper:
                vendor, encoder = 'INTEL', 'qsv'
            elif 'VEN_1002' in pnp_upper or 'VEN_1022' in pnp_upper or 'AMD' in name_upper or 'RADEON' in name_upper:
                vendor, encoder = 'AMD', 'amf'
            else:
                vendor, encoder = 'OTHER', ''
            adapters.append({'name': name, 'vendor': vendor, 'encoder': encoder, 'pnp': pnp})
    except Exception:
        pass

    # Fallback detection for non-Windows test environments or systems without PowerShell.
    if not adapters:
        for command_name, vendor, encoder in (
            ('nvidia-smi', 'NVIDIA', 'nvenc'),
        ):
            exe = shutil.which(command_name)
            if exe:
                try:
                    r = subprocess.run([exe, '--query-gpu=name', '--format=csv,noheader'],
                                       capture_output=True, text=True, timeout=5)
                    for name in (r.stdout or '').splitlines():
                        if name.strip():
                            adapters.append({'name': name.strip(), 'vendor': vendor,
                                             'encoder': encoder, 'pnp': ''})
                except Exception:
                    pass

    ff = ffmpeg_path()
    encoder_text = ''
    if ff:
        try:
            r = subprocess.run([ff, '-hide_banner', '-encoders'], capture_output=True,
                               text=True, timeout=20)
            encoder_text = (r.stdout or '') + (r.stderr or '')
        except Exception:
            pass

    for index, adapter in enumerate(adapters):
        suffix = adapter['encoder']
        adapter['index'] = sum(1 for previous in adapters[:index]
                               if previous['vendor'] == adapter['vendor'])
        adapter['h264_supported'] = bool(suffix and re.search(r'\bh264_' + suffix + r'\b', encoder_text))
        adapter['hevc_supported'] = bool(suffix and re.search(r'\bhevc_' + suffix + r'\b', encoder_text))
        if adapter['vendor'] == 'OTHER':
            adapter['reason'] = 'لا يوجد ترميز عتادي معروف لهذا النوع في إعدادات البرنامج'
        elif not adapter['h264_supported']:
            adapter['reason'] = 'إصدار FFmpeg الحالي لا يعرض مشفر ' + suffix.upper()
        else:
            adapter['reason'] = ''
    return adapters


def gpu_adapter_choices():
    choices = ['تلقائي (أفضل بطاقة مدعومة)']
    for adapter in GPU_ADAPTERS:
        vendor = adapter['vendor']
        label = '%s — %s' % (adapter['name'], {'NVIDIA':'NVENC', 'INTEL':'QSV', 'AMD':'AMF'}.get(vendor, 'غير معروف'))
        if not adapter.get('h264_supported'):
            label += ' (غير مدعوم في FFmpeg الحالي)'
        choices.append(label)
    return choices


def selected_gpu_adapter(selection, mode='libx264'):
    """Return the chosen detected adapter, or the first adapter supporting the requested codec."""
    def supported(adapter):
        return adapter.get('h264_supported' if mode != 'libx265' else 'hevc_supported', False)
    if selection and selection != 'تلقائي (أفضل بطاقة مدعومة)':
        for adapter in GPU_ADAPTERS:
            label = '%s — %s' % (adapter['name'], {'NVIDIA':'NVENC', 'INTEL':'QSV', 'AMD':'AMF'}.get(adapter['vendor'], 'غير معروف'))
            if selection.startswith(label):
                return adapter if supported(adapter) else None
    for adapter in GPU_ADAPTERS:
        if supported(adapter):
            return adapter
    return None


def validate(c):
    ipaddress.ip_address(c['ip'])
    if not 1 <= int(c['port']) <= 65535:
        raise ValueError('UDP port must be 1-65535')
    if c['mode'] != 'copy' and str(c['video_kbps']) != 'Original' and int(c['video_kbps']) <= 0:
        raise ValueError('Video bitrate must be positive')
    if c['audio_codec'] != 'copy' and str(c['audio_kbps']) != 'Original' and int(c['audio_kbps']) <= 0:
        raise ValueError('Audio bitrate must be positive')


def command(i, video, ff, resume_position=True):
    c = channels[i]
    validate(c)
    a = [ff, '-hide_banner', '-loglevel', 'error', '-nostdin', '-nostats',
         '-progress', 'pipe:2', '-re']
    if resume_position and c['resume'] and float(c['position']) > 0:
        a += ['-ss', str(c['position'])]
    a += ['-i', video]

    image_inputs = []
    logo = c.get('logo', '').strip() if c.get('logo_enabled', False) else ''
    promo = c.get('promo_poster', '').strip() if c.get('promo_enabled') else ''
    for image_path in (logo, promo):
        if image_path:
            if not Path(image_path).is_file():
                raise ValueError('Overlay image not found: ' + image_path)
            image_inputs.append(image_path)
            a += ['-loop', '1', '-i', image_path]

    filters = []
    if c['resolution'] != 'Original':
        filters.append('scale=-2:%s' % c['resolution'].replace('p', ''))
    if c['fps'] != 'Original':
        filters.append('fps=%s' % c['fps'])
    if c.get('movie_title_enabled') and Path(video).suffix.lower() not in ('.jpg', '.jpeg', '.png', '.webp'):
        title = Path(video).stem.replace('_', ' ').replace('.', ' ')
        title = ' '.join(title.split()).strip(' -_')
        title_file = HOME / ('movie_title_%02d.txt' % (i+1))
        title_file.write_text(title, encoding='utf-8')
        title_path = str(title_file).replace('\\', '/').replace(':', '\\:').replace("'", "\\'")
        color = str(c.get('movie_title_color', 'white')).lower()
        if color not in ('white', 'yellow', 'gold', 'cyan', 'red', 'lime', 'orange'):
            color = 'white'
        size = max(16, min(80, int(c.get('movie_title_size', 34))))
        tx = max(0.0, min(0.95, float(c.get('movie_title_x', 0.05))))
        ty = max(0.0, min(0.95, float(c.get('movie_title_y', 0.82))))
        style = c.get('movie_title_style', 'Bold + Shadow')
        shadow = ':shadowcolor=black@0.85:shadowx=2:shadowy=2' if style in ('Bold + Shadow', '3D Shadow') else ''
        border = ':borderw=2:bordercolor=black@0.8' if style in ('Outline', '3D Shadow') else ''
        filters.append("drawtext=textfile='%s':fontcolor=%s:fontsize=%d:x=w*%.5f:y=h*%.5f%s%s" %
                       (title_path, color, size, tx, ty, shadow, border))
        bar_colors = {'None': None, 'Gold': '0xD6A84B@0.90', 'Purple': '0x7040A0@0.90',
                      'Silver': '0xC0C0C0@0.90', 'Blue': '0x2460A8@0.90'}
        bar_color = bar_colors.get(c.get('movie_title_bar', 'Gold'))
        if bar_color:
            filters.append("drawbox=x=w*%.5f:y=h*%.5f+%d:w=w*0.34:h=4:color=%s:t=fill" %
                           (tx, ty, size + 10, bar_color))
    if c.get('free_text_enabled', False) and c.get('text', '').strip():
        txt = HOME / ('overlay_%02d.txt' % (i+1))
        txt.write_text(c['text'], encoding='utf-8')
        escaped = str(txt).replace('\\', '/').replace(':', '\\:').replace("'", "\\'")
        layout = c.get('overlay_layout', {})
        tx, ty = layout.get('text', [0.04, 0.06])
        font_size = max(12, min(96, int(c.get('overlay_font_size', 26))))
        filters.append("drawtext=textfile='%s':fontcolor=white:fontsize=%d:x=w*%.5f:y=h*%.5f" %
                       (escaped, font_size, float(tx), float(ty)))

    if c.get('ticker_enabled') and c.get('ticker_text','').strip():
        ticker_file = HOME / ('ticker_%02d.txt' % (i+1))
        ticker_file.write_text(c.get('ticker_text',''), encoding='utf-8')
        ticker_path = str(ticker_file).replace('\\', '/').replace(':', '\\:').replace("'", "\\'")
        speed = max(20, min(300, int(c.get('ticker_speed',80))))
        filters.append("drawtext=textfile='%s':fontcolor=white:fontsize=24:box=1:boxcolor=black@0.55:x=w-mod(t*%d\\,w+tw):y=h-th-18" % (ticker_path,speed))
    if c.get('clock_enabled'):
        clock_color = c.get('clock_color','white')
        if clock_color not in ('white','yellow','gold','cyan','red','lime'): clock_color='white'
        filters.append("drawtext=text='%%{localtime\\:%%H\\:%%M\\:%%S}':fontcolor=%s:fontsize=26:box=1:boxcolor=black@0.45:x=w-tw-24:y=24" % clock_color)

    transcode = c['mode'] != 'copy' or bool(filters) or bool(image_inputs)
    if image_inputs:
        graph = []
        base_filters = ','.join(filters) if filters else 'null'
        graph.append('[0:v]%s[base0]' % base_filters)
        current = 'base0'
        input_index = 1
        if logo:
            width = max(32, min(1024, int(c.get('logo_width', 140))))
            layout = c.get('overlay_layout', {})
            if 'logo' in layout:
                lx, ly, _lw = layout['logo']
                xy = 'W*%.5f-w/2:H*%.5f-h/2' % (float(lx), float(ly))
            else:
                coords = {'Top Left':'20:20', 'Top Right':'W-w-20:20',
                          'Bottom Left':'20:H-h-20', 'Bottom Right':'W-w-20:H-h-20',
                          'Center':'(W-w)/2:(H-h)/2'}
                xy = coords.get(c.get('logo_position'), 'W-w-20:20')
            graph.append('[%d:v]scale=%d:-1[logoimg]' % (input_index, width))
            graph.append('[%s][logoimg]overlay=%s:shortest=1[vlogo]' % (current, xy))
            current = 'vlogo'
            input_index += 1
        if promo:
            width = max(80, min(900, int(c.get('promo_width', 260))))
            positions = {'Top Left':'20:20', 'Top Right':'W-w-20:20',
                         'Bottom Left':'20:H-h-20', 'Bottom Right':'W-w-20:H-h-20'}
            xy = positions.get(c.get('promo_position', 'Bottom Right'), 'W-w-20:H-h-20')
            graph.append('[%d:v]scale=%d:-1[promoimg]' % (input_index, width))
            graph.append('[%s][promoimg]overlay=%s:shortest=1[vpromo]' % (current, xy))
            current = 'vpromo'
            promo_title = (c.get('promo_label') or 'Coming Soon') + ' ' + (c.get('promo_title') or '')
            safe_title = promo_title.replace('\\', '\\\\').replace(':', '\\:').replace("'", "\\'")
            graph.append('[%s]drawtext=text=%s:fontcolor=white:fontsize=24:box=1:boxcolor=black@0.55:x=20:y=H-th-20[vout]' %
                         (current, "'" + safe_title + "'"))
            current = 'vout'
        a += ['-filter_complex', ';'.join(graph), '-map', '[%s]' % current, '-map', '0:a:0?']
    else:
        if filters:
            a += ['-vf', ','.join(filters)]
        a += ['-map', '0:v:0', '-map', '0:a:0?']

    if transcode:
        # Keep filter/encoder worker counts bounded on older multi-channel PCs.
        # Stream-copy mode never enters this block and therefore uses almost no CPU encoding.
        a += ['-filter_threads', '1', '-filter_complex_threads', '1']
        if c.get('processor', 'CPU').upper() == 'GPU':
            adapter = selected_gpu_adapter(c.get('gpu_device', 'تلقائي (أفضل بطاقة مدعومة)'), c.get('mode', 'libx264'))
            if adapter:
                suffix = adapter['encoder']
                codec = ('hevc_' if c['mode'] == 'libx265' else 'h264_') + suffix
                a += ['-c:v', codec]
                if suffix == 'nvenc':
                    a += ['-preset', 'p4', '-gpu', str(adapter['index'])]
                elif suffix == 'qsv':
                    a += ['-preset', 'medium']
                elif suffix == 'amf':
                    a += ['-quality', 'balanced']
            else:
                # Safe fallback: do not request a hardware encoder that this FFmpeg build
                # or the selected adapter does not support.
                log_stream(i, 'بطاقة الرسومات المختارة لا تدعم الترميز المطلوب في FFmpeg الحالي؛ سيتم استخدام المعالج المركزي.')
                codec = 'libx264' if c['mode'] == 'copy' else c['mode']
                a += ['-c:v', codec, '-preset', 'veryfast', '-threads:v', '1']
        else:
            codec = 'libx264' if c['mode'] == 'copy' else c['mode']
            a += ['-c:v', codec, '-preset', 'veryfast', '-threads:v', '1']
        if str(c['video_kbps']) != 'Original':
            a += ['-b:v', '%sk' % int(c['video_kbps'])]
        if c.get('bitrate_mode', 'Original') == 'CBR' and str(c['video_kbps']) != 'Original':
            kbps = int(c['video_kbps'])
            a += ['-minrate', '%sk' % kbps, '-maxrate', '%sk' % kbps,
                  '-bufsize', '%sk' % (kbps * 2)]
    else:
        a += ['-c:v', 'copy']
    if c['audio_codec'] == 'copy':
        a += ['-c:a', 'copy']
    else:
        a += ['-c:a', c['audio_codec']]
        if str(c['audio_kbps']) != 'Original':
            a += ['-b:a', '%sk' % int(c['audio_kbps'])]
    a += ['-f', 'mpegts', 'udp://%s:%s?pkt_size=1316' % (c['ip'], int(c['port']))]
    return a


def set_state(i, state, err=''):
    with lock:
        states[i] = state
        errors[i] = err


def wait_for_retry(i, seconds):
    for _ in range(int(seconds * 5)):
        if i in stop_flags:
            return False
        time.sleep(0.2)
    return i not in stop_flags


def monitor_ffmpeg(i, p, started, initial_position, track_position=True):
    """Drain FFmpeg stderr continuously; detect stalled mux/output progress.

    -progress is written to stderr and reports out_time for successful output.
    This detects process hangs, but cannot prove that the remote UDP receiver
    has received packets (UDP does not acknowledge delivery).
    """
    last_progress = time.monotonic()
    last_out = -1.0
    recent_errors = collections.deque(maxlen=24)
    progress_seen = False
    stalled = False
    def drain():
        nonlocal last_progress, last_out, progress_seen
        try:
            for raw in iter(p.stderr.readline, b''):
                line = raw.decode('utf-8', 'replace').strip()
                if line.startswith('out_time_us=') or line.startswith('out_time_ms='):
                    try:
                        seconds = int(line.split('=', 1)[1]) / 1000000.0
                        if seconds > last_out + 0.01:
                            last_out = seconds
                            last_progress = time.monotonic()
                            progress_seen = True
                            if track_position:
                                with lock:
                                    # Use output timestamps as a checkpoint when available.
                                    channels[i]['position'] = max(float(channels[i].get('position', 0)), initial_position + seconds)
                    except (ValueError, OverflowError):
                        pass
                elif line.startswith('bitrate='):
                    with lock:
                        telemetry[i] = line.split('=', 1)[1].strip()
                elif line.startswith('speed='):
                    with lock:
                        telemetry.setdefault(i, 'N/A')
                elif line and not line.startswith(('frame=', 'fps=', 'stream_', 'total_size=', 'out_time=', 'dup_frames=', 'drop_frames=', 'progress=')):
                    recent_errors.append(line[:250])
        except (OSError, ValueError) as exc:
            recent_errors.append(str(exc))
    reader = threading.Thread(target=drain, daemon=True)
    reader.start()
    while p.poll() is None:
        if i in stop_flags or i in switch_requests:
            try: p.terminate()
            except OSError: pass
            break
        now = time.monotonic()
        if now - started > STARTUP_GRACE and now - last_progress > STALL_TIMEOUT:
            stalled = True
            log_stream(i, 'Watchdog: no FFmpeg output progress for %ds (progress_seen=%s)' % (STALL_TIMEOUT, progress_seen))
            try: p.terminate()
            except OSError: pass
            break
        time.sleep(0.5)
    try:
        p.wait(timeout=8)
    except subprocess.TimeoutExpired:
        log_stream(i, 'FFmpeg ignored terminate; forcing kill')
        try: p.kill()
        except OSError: pass
        p.wait()
    reader.join(timeout=3)
    return stalled, ' | '.join(recent_errors)[-700:]


def work(i):
    consecutive_failures = 0
    pending_ads = False
    ad_cursor = 0
    while i not in stop_flags:
        with lock:
            c = channels[i]
            if pending_ads:
                ad_files = list(c.get('ad_files', []))
                if not ad_files:
                    pending_ads = False
                    ad_cursor = 0
                else:
                    video = ad_files[ad_cursor % len(ad_files)]
                    is_ad = True
            if not pending_ads:
                files = list(c['files'])
                if not files:
                    break
                idx = int(c['index']) % len(files)
                video = files[idx]
                is_ad = False
        if not Path(video).is_file():
            log_stream(i, 'Missing %s: %s' % ('advertisement' if is_ad else 'video', video))
            set_state(i, 'ERROR', 'Missing media file: ' + video)
            break
        ff = ffmpeg_path()
        if not ff:
            set_state(i, 'ERROR', 'ffmpeg.exe not found. Open Global Settings.')
            break
        try:
            cmd = command(i, video, ff, resume_position=not is_ad)
            flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
            p = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                 stderr=subprocess.PIPE, creationflags=flags)
            with lock:
                processes[i] = p
                initial_position = float(c.get('position', 0)) if (c['resume'] and not is_ad) else 0.0
                run_base[i] = initial_position
                run_start[i] = time.monotonic()
            set_state(i, 'RUNNING')
            started = time.monotonic()
            stalled, detail = monitor_ffmpeg(i, p, started, initial_position, track_position=not is_ad)
            elapsed = time.monotonic() - started
            with lock:
                if processes.get(i) is p:
                    processes.pop(i, None)
                requested = switch_requests.pop(i, None)
            if i in stop_flags:
                break
            if requested is not None:
                with lock:
                    c['index'] = requested % len(c['files'])
                    c['position'] = 0.0
                    save()
                pending_ads = False
                ad_cursor = 0
                continue
            if stalled or p.returncode != 0:
                detail = detail or ('No output progress' if stalled else 'Unknown FFmpeg error')
                log_stream(i, 'FFmpeg exit %s; stalled=%s; %s' % (p.returncode, stalled, detail))
                if elapsed >= 60 and not stalled:
                    consecutive_failures = 0
                consecutive_failures += 1
                if consecutive_failures >= MAX_CONSECUTIVE_FAILURES:
                    log_stream(i, 'Skipping media after 3 retries: ' + video)
                    consecutive_failures = 0
                    if is_ad:
                        ad_cursor += 1
                        if ad_cursor >= len(ad_files):
                            pending_ads = False
                            ad_cursor = 0
                            with lock:
                                channels[i]['movies_since_ad'] = 0
                                channels[i]['ad_index'] = 0
                                save()
                    else:
                        with lock:
                            if channels[i].get('files'):
                                channels[i]['index'] = (idx + 1) % len(channels[i]['files'])
                            channels[i]['position'] = 0.0
                            save()
                    set_state(i, 'RUNNING', 'Skipped failed media after 3 retries')
                    continue
                set_state(i, 'RESTARTING', detail)
                with lock: save()
                if not wait_for_retry(i, RESTART_DELAY * min(consecutive_failures, 5)):
                    break
                continue
            consecutive_failures = 0
            if is_ad:
                ad_cursor += 1
                with lock:
                    channels[i]['ad_index'] = ad_cursor
                if ad_cursor >= len(ad_files):
                    pending_ads = False
                    ad_cursor = 0
                    with lock:
                        channels[i]['movies_since_ad'] = 0
                        channels[i]['ad_index'] = 0
                        save()
                continue
            with lock:
                c['index'] = idx + 1
                c['position'] = 0.0
                c['movies_since_ad'] = int(c.get('movies_since_ad', 0)) + 1
                if c['index'] >= len(files):
                    if c['loop']:
                        c['index'] = 0
                    else:
                        desired_running.discard(i)
                        save()
                        break
                interval = max(1, int(c.get('ad_interval', 3)))
                pending_ads = bool(c.get('ad_enabled') and c.get('ad_files') and c['movies_since_ad'] >= interval)
                save()
        except (OSError, ValueError, TypeError) as exc:
            log_stream(i, str(exc))
            set_state(i, 'ERROR', str(exc))
            break
    with lock:
        processes.pop(i, None)
        run_start.pop(i, None)
        run_base.pop(i, None)
        workers.pop(i, None)
        stop_flags.discard(i)
        switch_requests.pop(i, None)
        if states.get(i) != 'ERROR':
            states[i] = 'STOPPED'
    save()


def start_channel(i):
    with lock:
        if i in workers:
            return
        desired_running.add(i)
        watchdog_restarts.pop(i, None)
        watchdog_last_attempt.pop(i, None)
        if not channels[i]['files']:
            desired_running.discard(i)
            set_state(i, 'ERROR', 'Add a video or folder first')
            return
        stop_flags.discard(i)
        switch_requests.pop(i, None)
        set_state(i, 'STARTING')
        t = threading.Thread(target=work, args=(i,), daemon=True)
        workers[i] = t
        t.start()


def stop_channel(i):
    with lock:
        desired_running.discard(i)
        watchdog_restarts.pop(i, None)
        watchdog_last_attempt.pop(i, None)
        stop_flags.add(i)
        switch_requests.pop(i, None)
        p = processes.get(i)
        if p and p.poll() is None:
            try:
                p.terminate()
            except OSError:
                pass
        states[i] = 'STOPPED'


def switch_video(i, index):
    """Switch a single running channel without disturbing other channels."""
    with lock:
        c = channels[i]
        if not c['files']:
            return
        target = int(index) % len(c['files'])
        c['index'] = target
        c['position'] = 0.0
        if i in workers:
            switch_requests[i] = target
            p = processes.get(i)
            if p and p.poll() is None:
                try:
                    p.terminate()
                except OSError:
                    pass
        else:
            start_channel(i)
        save()



def smart_watchdog_tick():
    if settings.get('smart_watchdog', True):
        now = time.monotonic()
        with lock:
            targets = list(desired_running)
        for i in targets:
            with lock:
                if i not in desired_running or i >= len(channels) or not channels[i].get('files'):
                    continue
                worker = workers.get(i)
                alive = worker is not None and worker.is_alive()
                state = states.get(i, 'STOPPED')
                attempts = watchdog_restarts.get(i, 0)
                last_attempt = watchdog_last_attempt.get(i, 0.0)
            if alive or state in ('RUNNING', 'STARTING', 'RESTARTING', 'SKIPPING'):
                continue
            if now - last_attempt < WATCHDOG_RETRY_SECONDS:
                continue
            if attempts >= WATCHDOG_MAX_RESTARTS:
                with lock:
                    desired_running.discard(i)
                set_state(i, 'ERROR', 'Smart Watchdog: recovery limit reached; check FFmpeg and channel settings')
                log_stream(i, 'Smart Watchdog stopped after %d unsuccessful worker restarts' % attempts)
                continue
            with lock:
                watchdog_restarts[i] = attempts + 1
                watchdog_last_attempt[i] = now
            log_stream(i, 'Smart Watchdog: restarting channel worker (attempt %d/%d)' %
                       (attempts + 1, WATCHDOG_MAX_RESTARTS))
            start_channel(i)
            with lock:
                watchdog_restarts[i] = attempts + 1
                watchdog_last_attempt[i] = now
    root.after(WATCHDOG_INTERVAL_MS, smart_watchdog_tick)


def quality_probe_worker(i, video, position, ff):
    global quality_probe_busy
    warning = ''
    try:
        args = [ff, '-hide_banner', '-nostdin', '-loglevel', 'info', '-threads', '1',
                '-ss', str(max(0.0, float(position))), '-i', video, '-t', '1',
                '-vf', 'blackdetect=d=0.8:pix_th=0.10',
                '-af', 'silencedetect=n=-50dB:d=0.8', '-f', 'null', '-']
        flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
        proc = subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                stderr=subprocess.PIPE, creationflags=flags)
        try:
            _, output = proc.communicate(timeout=12)
        except subprocess.TimeoutExpired:
            proc.kill()
            _, output = proc.communicate()
            log_stream(i, 'Signal diagnostic timed out; sample skipped')
            return
        output_text = output.decode('utf-8', 'replace') if output else ''
        if 'black_start:' in output_text and 'black_duration:' in output_text:
            warning = 'BLACK VIDEO SAMPLE'
        if 'silence_start:' in output_text:
            warning = (warning + ' | ' if warning else '') + 'AUDIO SILENCE SAMPLE'
        with lock:
            if warning:
                quality_warnings[i] = warning
            else:
                quality_warnings.pop(i, None)
        if warning:
            log_stream(i, 'Signal diagnostic: ' + warning + ' (sample only; no automatic restart)')
        elif proc.returncode not in (0, None):
            log_stream(i, 'Signal diagnostic unavailable for source: ' + output_text[-250:])
    except (OSError, ValueError, TypeError) as exc:
        log_stream(i, 'Signal diagnostic failed: ' + str(exc))
    finally:
        quality_probe_busy = False


def quality_probe_tick():
    global quality_probe_busy, quality_probe_next
    if settings.get('signal_diagnostics', False) and not quality_probe_busy:
        now = time.monotonic()
        with lock:
            active = [i for i in range(len(channels))
                      if states.get(i) == 'RUNNING' and i in processes
                      and now - quality_probe_last.get(i, 0.0) >= 300]
            if active:
                candidates = [i for i in active if i >= quality_probe_next]
                i = candidates[0] if candidates else active[0]
                quality_probe_next = (i + 1) % max(1, len(channels))
                channel = channels[i]
                if channel.get('files'):
                    video = channel['files'][int(channel.get('index', 0)) % len(channel['files'])]
                    position = float(channel.get('position', 0.0))
                    quality_probe_last[i] = now
                    quality_probe_busy = True
                else:
                    i = None
            else:
                i = None
        if i is not None:
            ff = ffmpeg_path()
            if ff:
                threading.Thread(target=quality_probe_worker, args=(i, video, position, ff), daemon=True).start()
            else:
                quality_probe_busy = False
    root.after(10000, quality_probe_tick)


def checkpoint():
    # Save elapsed time based on each process's own start marker, not wall clock downtime.
    with lock:
        for i, p in list(processes.items()):
            if p.poll() is None and i in run_start and i not in switch_requests:
                elapsed = max(0, time.monotonic() - run_start[i])
                # FFmpeg progress reader updates the position from output timestamps.
                # Do not advance position using wall time during an output stall.
        save()
    root.after(3000, checkpoint)


settings = {}
for settings_path in (SETTINGS, SETTINGS_BACKUP):
    try:
        candidate = json.loads(settings_path.read_text(encoding='utf-8'))
        if isinstance(candidate, dict):
            settings = candidate
            break
    except (OSError, ValueError):
        continue

def save_settings():
    atomic_json(SETTINGS_BACKUP, settings)
    atomic_json(SETTINGS, settings)

run_start, run_base = {}, {}

# Windows per-user startup: no Administrator rights required.
def configure_windows_startup(enabled):
    if os.name != 'nt' or not getattr(sys, 'frozen', False):
        return
    try:
        import winreg
        key_path = r'Software\Microsoft\Windows\CurrentVersion\Run'
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, key_path) as key:
            if enabled:
                winreg.SetValueEx(key, 'AMIR_SAT_TV_Playout', 0, winreg.REG_SZ, '"%s"' % sys.executable)
            else:
                try: winreg.DeleteValue(key, 'AMIR_SAT_TV_Playout')
                except FileNotFoundError: pass
    except OSError:
        pass

settings.setdefault('auto_start_channels', True)
settings.setdefault('start_with_windows', True)

# Detect graphics adapters only after persisted settings have been loaded.
GPU_ADAPTERS = detect_gpu_adapters()


# AMIR SAT desktop interface (Tkinter / Windows 8 compatible)
root = tk.Tk()
root.title('أمير سات | نظام تشغيل القنوات التلفزيونية والبث الرقمي')
root.geometry('1200x680')
root.minsize(1100, 620)
root.resizable(True, True)
# Start centered on the desktop instead of opening maximized/full-screen.
root.update_idletasks()
screen_w, screen_h = root.winfo_screenwidth(), root.winfo_screenheight()
start_w, start_h = min(1200, max(1100, screen_w-80)), min(680, max(620, screen_h-100))
root.geometry('%dx%d+%d+%d' % (start_w, start_h, max(0, (screen_w-start_w)//2), max(0, (screen_h-start_h)//2)))
BG, NAVY, BLUE = '#0b0912', '#171126', '#9b63ff'
PANEL, PANEL_EDGE, PURPLE_HI = '#171322', '#493568', '#b78cff'
root.configure(bg=BG)
root.option_add('*Font', ('Segoe UI', 9))
style = ttk.Style()
try: style.theme_use('clam')
except tk.TclError: pass
# Layered bevel colors create a restrained 3D / machined-panel appearance
# while remaining compatible with the existing Tkinter controls.
style.configure('Treeview', rowheight=34, font=('Segoe UI', 9), background='#171321', fieldbackground='#171321', foreground='#f5f0ff', borderwidth=2, relief='sunken')
style.configure('Treeview.Heading', font=('Segoe UI', 9, 'bold'), background='#392650', foreground='#f4eaff', padding=(8, 8), relief='raised', borderwidth=2)
style.map('Treeview', background=[('selected','#7544b8')], foreground=[('selected','white')])
style.configure('TFrame', background=BG)
style.configure('TLabel', background=BG, foreground='#eee7fa')
style.configure('TButton', font=('Segoe UI', 9, 'bold'), padding=(10, 7), background='#392750', foreground='#fffaff', borderwidth=2, relief='raised', lightcolor='#76549c', darkcolor='#090610', focuscolor=PURPLE_HI)
style.map('TButton',
          background=[('pressed','#21172f'),('active','#573878'),('disabled','#25202d')],
          foreground=[('disabled','#777080')],
          relief=[('pressed','sunken'),('active','raised')])
style.configure('TNotebook', background=BG, borderwidth=2, tabmargins=(4, 5, 4, 0))
style.configure('TNotebook.Tab', background='#292039', foreground='#eee7ff', padding=(14, 9), borderwidth=2, relief='raised')
style.map('TNotebook.Tab', background=[('selected','#563777'),('active','#3d2b55')], foreground=[('selected','#ffffff')], relief=[('selected','sunken')])
style.configure('TEntry', fieldbackground='#211a2d', foreground='#fffaff', insertcolor='white', borderwidth=2, relief='sunken')
style.configure('TCombobox', fieldbackground='#211a2d', foreground='#fffaff', borderwidth=2, relief='sunken', arrowsize=15)
style.configure('TCheckbutton', background=BG, foreground='#eee7fa')
style.configure('Vertical.TScrollbar', background='#392750', troughcolor='#100c18', borderwidth=2, arrowsize=13)
selected = 0
banner = tk.Frame(root, bg=NAVY, height=96, bd=3, relief='ridge',
                  highlightthickness=1, highlightbackground='#6e4a99')
banner.pack(fill='x', padx=7, pady=(7, 3)); banner.pack_propagate(False)
try:
    from PIL import Image, ImageTk
    image_file = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parent)) / 'amir_sat_banner.png'
    banner_img = Image.open(str(image_file))
    banner_photo = None
    banner_label = tk.Label(banner, bg=NAVY)
    banner_label.pack(fill='both', expand=True)
    def resize_banner(event):
        global banner_photo
        if event.width > 10 and event.height > 10:
            banner_photo = ImageTk.PhotoImage(banner_img.resize((event.width, event.height), Image.LANCZOS))
            banner_label.configure(image=banner_photo)
    banner.bind('<Configure>', resize_banner)
except Exception:
    tk.Label(banner, text='◉ AMIR SAT      أمير سات – الدش المركزي والبث الرقمي      الدعم الفني 01008566858',
             font=('Segoe UI', 20, 'bold'), fg='#ffcc55', bg=NAVY).pack(expand=True)

top = tk.Frame(root, bg='#211a32', pady=7, bd=2, relief='raised',
               highlightthickness=1, highlightbackground='#493568')
top.pack(fill='x', padx=7, pady=(2, 7))
tk.Label(top, text='AMIR SAT  |  PROFESSIONAL BROADCAST CONTROL  |  UDP MPEG-TS', bg='#211a32',
         fg='#c4a7ff', font=('Segoe UI', 11, 'bold')).pack(side='left', padx=14)
status_var = tk.StringVar(value='جاهز | النظام في وضع الاستعداد')
tk.Label(top, textvariable=status_var, bg='#211a32', fg='#c4a7ff', font=('Segoe UI', 9)).pack(side='right', padx=12)

pane = ttk.PanedWindow(root, orient='horizontal'); pane.pack(fill='both', expand=True, padx=9, pady=6)
left = tk.Frame(pane, bg=PANEL, bd=3, relief='ridge', highlightthickness=1, highlightbackground=PANEL_EDGE)
right = tk.Frame(pane, bg=PANEL, bd=3, relief='ridge', highlightthickness=1, highlightbackground=PANEL_EDGE)
pane.add(left, weight=3); pane.add(right, weight=2)
header = tk.Frame(left, bg='#21182f', bd=2, relief='raised', padx=7, pady=3)
header.pack(fill='x', padx=6, pady=(6, 4))
tk.Label(header, text='CHANNELS', bg=BG, fg='#c4a7ff', font=('Segoe UI', 11, 'bold')).pack(side='left', pady=5)
def add_channel():
    global selected
    with lock:
        channels.append(defaults(len(channels)))
        selected = len(channels)-1
        save()
    rebuild_channel_rows()
    refresh_schedule_channels()
    tree.selection_set(str(selected))
    tree.see(str(selected))
    populate()

def delete_channel():
    global selected
    if len(channels) <= 1:
        messagebox.showwarning('Channel Manager','Keep at least one channel. You can clear its playlist instead.')
        return
    idx = selected
    if workers:
        messagebox.showwarning('Channel Manager','Stop all channels before deleting a channel. This protects channel-to-process assignments.')
        return
    if not messagebox.askyesno('Delete Channel','Delete %s and its settings?' % channels[idx]['name']):
        return
    with lock:
        channels.pop(idx)
        # Re-key runtime state dictionaries after removing a channel.
        for mapping in (states, errors):
            remapped = {}
            for old, value in list(mapping.items()):
                if old < idx: remapped[old] = value
                elif old > idx: remapped[old-1] = value
            mapping.clear(); mapping.update(remapped)
        selected = min(idx, len(channels)-1)
        for n, ch in enumerate(channels):
            if ch.get('name','').startswith('Channel '):
                ch['name'] = 'Channel %02d' % (n+1)
        save()
    rebuild_channel_rows()
    refresh_schedule_channels()
    tree.selection_set(str(selected))
    populate()
channel_actions=ttk.Frame(header); channel_actions.pack(side='right')
ttk.Button(channel_actions,text='+ Add Channel',command=add_channel).pack(side='left',padx=3)
ttk.Button(channel_actions,text='Delete Channel',command=delete_channel).pack(side='left',padx=3)

cols = ('number','name','source','status','udp','playing','elapsed','bitrate')
tree_frame = tk.Frame(left, bg='#100d17', bd=3, relief='sunken', padx=3, pady=3)
tree_frame.pack(fill='both', expand=True, padx=6, pady=(0, 6))
tree = ttk.Treeview(tree_frame, columns=cols, show='headings', selectmode='browse')
for key,title,width in [('number','#',32),('name','Channel Name',118),('source','Source',90),
                        ('status','Status',65),('udp','UDP Output',108),('playing','Now Playing',112),('elapsed','Elapsed',60),('bitrate','Bitrate',72)]:
    tree.heading(key,text=title); tree.column(key,width=width,minwidth=35,stretch=(key!='number'))
for name,color in [('running','#07843c'),('error','#bd2525'),('stopped','#697787'),('starting','#b57a00')]:
    tree.tag_configure(name,foreground=color)

tree.pack(side='left',fill='both',expand=True)
def rebuild_channel_rows():
    existing = set(tree.get_children(''))
    wanted = {str(i) for i in range(len(channels))}
    for iid in existing - wanted:
        tree.delete(iid)
    for i, channel in enumerate(channels):
        iid = str(i)
        if not tree.exists(iid):
            tree.insert('', 'end', iid=iid, values=(i+1, channel.get('name',''), '', 'متوقفة', '', '', '', ''))

scroll = ttk.Scrollbar(tree_frame,orient='vertical',command=tree.yview)
scroll.pack(side='right',fill='y'); tree.configure(yscrollcommand=scroll.set)


right_header = tk.Frame(right, bg='#21182f', bd=2, relief='raised', padx=7, pady=3)
right_header.pack(fill='x', padx=6, pady=(6, 4))
tk.Label(right_header,text='LIVE PREVIEW / SELECTED CHANNEL',bg=BG,fg='#c4a7ff',font=('Segoe UI',10,'bold')).pack(anchor='w',pady=4)
preview = tk.Frame(right,bg='#05070c',height=250,bd=3,relief='ridge',
                    highlightthickness=1,highlightbackground='#76549c')
preview.pack(fill='x',padx=6,pady=(0,5))
preview.pack_propagate(False)
preview_title=tk.StringVar(value='قناة 01  •  معاينة البث متوقفة')
preview_video = tk.Frame(preview, bg='black', width=640, height=210)
preview_video.pack(fill='both', expand=True, padx=3, pady=(3,0))
preview_video.pack_propagate(False)
preview_hint = tk.Label(preview_video, text='VLC STREAM PREVIEW\\nSelect a channel, then click Start VLC Preview',
                        fg='#bda6e8', bg='black', font=('Segoe UI',12,'bold'), justify='center')
preview_hint.place(relx=0.5,rely=0.5,anchor='center')
preview_controls = tk.Frame(preview,bg='#21182f',height=38,bd=2,relief='raised')
preview_controls.pack(fill='x')


def windows_runtime_report():
    import platform, struct
    return {
        'windows': platform.platform(),
        'python_bits': struct.calcsize('P') * 8,
        'machine': platform.machine(),
    }

def locate_vlc_install():
    candidates = []
    if os.name == 'nt':
        for env_name in ('PROGRAMFILES', 'PROGRAMFILES(X86)'):
            base = os.environ.get(env_name)
            if base:
                candidates.append(Path(base) / 'VideoLAN' / 'VLC')
        local = os.environ.get('LOCALAPPDATA')
        if local:
            candidates.append(Path(local) / 'Programs' / 'VideoLAN' / 'VLC')
    for folder in candidates:
        if (folder / 'libvlc.dll').is_file():
            return folder
    return None

def configure_vlc_runtime():
    folder = locate_vlc_install()
    if folder is None:
        raise RuntimeError('VLC 64-bit installation was not found. Install VLC 3.x 64-bit.')
    plugin_dir = folder / 'plugins'
    os.environ['VLC_PLUGIN_PATH'] = str(plugin_dir)
    # Python 3.8+ on Windows requires DLL search paths to be registered explicitly.
    if hasattr(os, 'add_dll_directory'):
        os.add_dll_directory(str(folder))
    else:
        os.environ['PATH'] = str(folder) + os.pathsep + os.environ.get('PATH', '')
    return folder

# Embedded VLC preview: reads the selected channel's actual UDP MPEG-TS output.
vlc_instance = None
vlc_player = None
vlc_media = None
vlc_preview_channel = None

def stop_vlc_preview(show_status=True):
    global vlc_player, vlc_media, vlc_preview_channel
    try:
        if vlc_player is not None:
            vlc_player.stop()
            vlc_player.release()
    except Exception:
        pass
    try:
        if vlc_media is not None:
            vlc_media.release()
    except Exception:
        pass
    vlc_player = None
    vlc_media = None
    vlc_preview_channel = None
    if show_status:
        preview_hint.place(relx=0.5,rely=0.5,anchor='center')
        preview_title.set(_ui_text('قناة %02d  •  معاينة البث متوقفة' % (selected+1)))

def start_vlc_preview():
    global vlc_instance, vlc_player, vlc_media, vlc_preview_channel
    c = channels[selected]
    try:
        vlc_folder = configure_vlc_runtime()
        import vlc
    except Exception as runtime_error:
        messagebox.showerror(
            'VLC Preview',
            'VLC runtime could not be loaded: %s\\n\\nInstall VLC 3.x 64-bit and restart AMIR SAT.' % runtime_error
        )
        return
    if not c.get('ip') or not c.get('port'):
        messagebox.showerror('VLC Preview','Set a valid UDP output IP and port for this channel.')
        return
    try:
        stop_vlc_preview(False)
        preview.update_idletasks()
        vlc_instance = vlc.Instance('--no-video-title-show', '--quiet')
        if vlc_instance is None:
            raise RuntimeError('Could not initialize libVLC. Check that 64-bit VLC is installed.')
        vlc_player = vlc_instance.media_player_new()
        # On Windows, set_hwnd embeds VLC video directly in this Tkinter frame.
        vlc_player.set_hwnd(preview_video.winfo_id())
        stream_url = 'udp://@%s:%d' % (c['ip'], int(c['port']))
        vlc_media = vlc_instance.media_new(stream_url)
        vlc_player.set_media(vlc_media)
        result = vlc_player.play()
        if result == -1:
            raise RuntimeError('VLC could not start playback. Check the UDP stream and VLC installation.')
        vlc_preview_channel = selected
        preview_hint.place_forget()
        preview_title.set(_ui_text('قناة %02d  •  بث VLC: %s' % (selected+1, stream_url)))
    except Exception as exc:
        stop_vlc_preview(False)
        preview_hint.place(relx=0.5,rely=0.5,anchor='center')
        preview_title.set(_ui_text('معاينة البث غير متاحة'))
        messagebox.showerror('VLC Preview', str(exc) +
                             '\\\\n\\\\nMake sure VLC Media Player 64-bit is installed and this channel is transmitting UDP MPEG-TS.')


tk.Label(preview_controls,textvariable=preview_title,fg='white',bg='#11101a',
         font=('Segoe UI',9)).pack(side='left',padx=8)

ttk.Button(preview_controls,text='Start VLC Preview',command=start_vlc_preview).pack(side='right',padx=4,pady=2)
ttk.Button(preview_controls,text='Stop',command=stop_vlc_preview).pack(side='right',padx=4,pady=2)

# The preview area stays dedicated to live video; channel settings are opened
# from the selected row, never displayed in a side panel.
preview_status_card = tk.Frame(right, bg='#21182f', bd=3, relief='ridge',
                               highlightthickness=1, highlightbackground='#76549c')
preview_status_card.pack(fill='both', expand=True, padx=7, pady=7)
tk.Label(preview_status_card, text='📡 حالة البث المباشر', bg='#21182f', fg='#c4a7ff',
         font=('Segoe UI', 12, 'bold')).pack(anchor='w', padx=12, pady=(12, 8))
tk.Label(preview_status_card, text='حدد أي قناة من الجدول لفتح إعداداتها في نافذة مستقلة.',
         bg='#21182f', fg='#eee7fa', wraplength=300, justify='right',
         font=('Segoe UI', 10)).pack(anchor='w', padx=12, pady=6)
tk.Label(preview_status_card, text='🎬 معاينة الفيديو الفعلية تظهر بالأعلى.\n📊 مؤشرات المعالج والذاكرة ومعدل البث تظهر بالأسفل.',
         bg='#21182f', fg='#bda6e8', wraplength=300, justify='right',
         font=('Segoe UI', 10)).pack(anchor='w', padx=12, pady=8)

# Per-channel settings live in their own window, not beside the channel list.
settings_window = tk.Toplevel(root)
settings_window.title('أمير سات | إعدادات القناة')
settings_window.geometry('900x610')
settings_window.minsize(760, 520)
settings_window.resizable(True, True)
settings_window.configure(bg=BG)
settings_window.withdraw()
notebook=ttk.Notebook(settings_window); notebook.pack(fill='both',expand=True,padx=8,pady=8)

def open_channel_settings(event=None):
    # Save the currently displayed channel before opening the selected channel.
    if not apply():
        return
    populate()
    settings_window.title('إعدادات القناة - %s' % channels[selected].get('name', 'قناة'))
    settings_window.deiconify()
    settings_window.lift()
    try:
        settings_window.focus_force()
    except tk.TclError:
        pass

def hide_channel_settings():
    if apply():
        settings_window.withdraw()

settings_window.protocol('WM_DELETE_WINDOW', hide_channel_settings)

settings_tab=ttk.Frame(notebook,padding=10); playlist_tab=ttk.Frame(notebook,padding=10)
logo_tab=ttk.Frame(notebook,padding=10); graphics_tab=ttk.Frame(notebook,padding=10); advanced_tab=ttk.Frame(notebook,padding=10); ad_tab=ttk.Frame(notebook,padding=10); schedule_tab=ttk.Frame(notebook,padding=10)
notebook.add(settings_tab,text='Channel Settings'); notebook.add(playlist_tab,text='Playlist')
notebook.add(graphics_tab,text='ON-SCREEN GRAPHICS'); notebook.add(logo_tab,text='Logo / Text'); notebook.add(ad_tab,text='Advertising'); notebook.add(schedule_tab,text='Schedule'); notebook.add(advanced_tab,text='Advanced')
# Centralized per-channel on-screen graphics switches.
graphics_vars={}
graphics_text_vars={}
graphics_controls=[
    ('logo_enabled','Channel Logo'),
    ('movie_title_enabled','Automatic Movie Filename'),
    ('free_text_enabled','Custom Text Overlay'),
    ('ad_enabled','Advertisement Breaks'),
    ('ticker_enabled','Moving News / Promo Ticker'),
    ('clock_enabled','Clock'),
]
ttk.Label(graphics_tab,text='ON-SCREEN GRAPHICS CONTROL',font=('Segoe UI',14,'bold')).pack(anchor='w',pady=(0,8))
ttk.Label(graphics_tab,text='Each element is controlled independently for the selected channel.',foreground='#a99aba').pack(anchor='w',pady=(0,10))
for key,label in graphics_controls:
    var=tk.BooleanVar(value=False); graphics_vars[key]=var
    row=ttk.Frame(graphics_tab); row.pack(fill='x',pady=4)
    ttk.Label(row,text=label,font=('Segoe UI',10,'bold')).pack(side='left')
    ttk.Checkbutton(row,text='ON / OFF',variable=var).pack(side='right')
ttk.Label(graphics_tab,text='Ticker text').pack(anchor='w',pady=(10,2))
ticker_text_var=tk.StringVar()
ttk.Entry(graphics_tab,textvariable=ticker_text_var).pack(fill='x')
ttk.Label(graphics_tab,text='Ticker speed (pixels / second)').pack(anchor='w',pady=(8,2))
ticker_speed_var=tk.StringVar(value='80')
ttk.Entry(graphics_tab,textvariable=ticker_speed_var,width=10).pack(anchor='w')
ttk.Label(graphics_tab,text='Clock color').pack(anchor='w',pady=(8,2))
clock_color_var=tk.StringVar(value='white')
ttk.Combobox(graphics_tab,textvariable=clock_color_var,values=['white','yellow','gold','cyan','red','lime'],state='readonly',width=12).pack(anchor='w')
ttk.Label(graphics_tab,text='Note: Any active overlay requires video re-encoding. Keep switches OFF to preserve Copy mode and minimize CPU usage.',wraplength=420,foreground='#d5b66b').pack(anchor='w',pady=12)

fields={}
entries=[('name','اسم القناة'),('ip','عنوان البث الشبكي UDP'),('port','منفذ UDP'),
         ('mode','ترميز الفيديو'),('processor','جهاز المعالجة'),('gpu_device','بطاقة الرسومات المستخدمة'),
         ('resolution','الدقة'),('fps','معدل الإطارات'),
         ('video_kbps','معدل بت الفيديو (Kbps)'),('bitrate_mode','نمط معدل البت'),
         ('audio_codec','ترميز الصوت'),('audio_kbps','معدل بت الصوت (Kbps)')]
options={'mode':['copy','libx264','libx265'],'processor':['CPU','GPU'],
         'gpu_device':gpu_adapter_choices(),'resolution':['Original','1080p','720p','480p'],
         'fps':['Original','24','25','30','50','60'],
         'video_kbps':['Original','500','800','1000','1500','2000','2500','3000','4000','5000','6000','8000'],
         'bitrate_mode':['Original','VBR','CBR'],'audio_codec':['copy','aac','mp2'],'audio_kbps':['Original','64','96','128','160','192','256','320']}
gpu_widget=None
for n,(key,label) in enumerate(entries):
    ttk.Label(settings_tab,text=label).grid(row=n,column=0,sticky='w',pady=4)
    v=tk.StringVar(); fields[key]=v
    if key in options:
        widget=ttk.Combobox(settings_tab,textvariable=v,values=options[key],
                            state='normal' if key in ('video_kbps','audio_kbps') else 'readonly')
        if key == 'gpu_device':
            gpu_widget=widget
    else: widget=ttk.Entry(settings_tab,textvariable=v)
    widget.grid(row=n,column=1,sticky='ew',padx=7,pady=3)
settings_tab.columnconfigure(1,weight=1)

gpu_status_var=tk.StringVar(value='')
def refresh_gpu_list():
    global GPU_ADAPTERS
    previous = fields['gpu_device'].get()
    GPU_ADAPTERS = detect_gpu_adapters()
    choices = gpu_adapter_choices()
    gpu_widget.configure(values=choices)
    if previous in choices:
        fields['gpu_device'].set(previous)
    else:
        fields['gpu_device'].set(choices[0])
    supported = sum(1 for item in GPU_ADAPTERS if item.get('h264_supported'))
    gpu_status_var.set('تم اكتشاف %d بطاقة رسومات؛ %d منها تدعم ترميز H.264 في إصدار FFmpeg الحالي.' %
                       (len(GPU_ADAPTERS), supported))

ttk.Button(settings_tab,text='🔄 إعادة اكتشاف كروت الشاشة',command=refresh_gpu_list).grid(
    row=len(entries),column=0,columnspan=2,sticky='ew',pady=(8,3))
ttk.Label(settings_tab,textvariable=gpu_status_var,foreground='#566879',
          wraplength=350).grid(row=len(entries)+1,column=0,columnspan=2,sticky='w',pady=4)
ttk.Label(settings_tab,text='اختر بطاقة الرسومات من القائمة. تظهر البطاقات التي اكتشفها ويندوز، ويستخدم البرنامج NVENC أو QSV أو AMF حسب البطاقة ودعم FFmpeg. إذا لم يتوفر الترميز المطلوب يعود تلقائيًا إلى المعالج.',
          foreground='#566879',wraplength=350).grid(row=len(entries)+2,column=0,columnspan=2,sticky='w',pady=6)

playlist=tk.Listbox(playlist_tab,selectmode='extended',height=13,font=('Segoe UI',9))
playlist.pack(fill='both',expand=True)
logo_fields={}
for n,(key,label) in enumerate([('logo','Logo Image (PNG/JPG)'),('logo_position','Logo Position'),
                                 ('logo_width','Logo Width (pixels)'),('text','Overlay Text')]):
    ttk.Label(logo_tab,text=label).grid(row=n,column=0,sticky='w',pady=8)
    v=tk.StringVar();logo_fields[key]=v
    if key=='logo_position':
        w=ttk.Combobox(logo_tab,textvariable=v,state='readonly',values=['Top Left','Top Right','Bottom Left','Bottom Right','Center'])
    else: w=ttk.Entry(logo_tab,textvariable=v)
    w.grid(row=n,column=1,sticky='ew',padx=7,pady=5)
logo_tab.columnconfigure(1,weight=1)
def browse_logo():
    path=filedialog.askopenfilename(title='Choose channel logo',filetypes=[('Images','*.png *.jpg *.jpeg'),('All','*.*')])
    if path:logo_fields['logo'].set(path)
ttk.Button(logo_tab,text='Browse Logo Image',command=browse_logo).grid(row=4,column=1,sticky='w',pady=8)
movie_title_vars={}
title_options=[
    ('movie_title_enabled','Show current movie filename on screen','bool'),
    ('movie_title_color','Title Color',['white','yellow','gold','cyan','red','lime','orange']),
    ('movie_title_size','Title Font Size','entry'),
    ('movie_title_style','Title Style',['Bold','Bold + Shadow','Outline','3D Shadow']),
    ('movie_title_bar','Underline / Accent',['None','Gold','Purple','Silver','Blue']),
    ('movie_title_x','Horizontal Position (0.00–0.95)','entry'),
    ('movie_title_y','Vertical Position (0.00–0.95)','entry'),
]
title_base_row=6
for offset,(key,label,kind) in enumerate(title_options):
    ttk.Label(logo_tab,text=label).grid(row=title_base_row+offset,column=0,sticky='w',pady=3)
    if kind=='bool':
        var=tk.BooleanVar(value=False); widget=ttk.Checkbutton(logo_tab,variable=var)
    else:
        var=tk.StringVar()
        widget=ttk.Combobox(logo_tab,textvariable=var,values=kind,state='readonly') if isinstance(kind,list) else ttk.Entry(logo_tab,textvariable=var)
    movie_title_vars[key]=var
    widget.grid(row=title_base_row+offset,column=1,sticky='ew',padx=7,pady=3)
ttk.Label(logo_tab,text='Logo and text overlays require video re-encoding.\nUse PNG with transparency for best results.',
          wraplength=380,foreground='#566879').grid(row=5,column=0,columnspan=2,sticky='w',pady=12)
loop=tk.BooleanVar();resume=tk.BooleanVar()
ttk.Checkbutton(advanced_tab,text='Loop playlist automatically',variable=loop).pack(anchor='w',pady=10)
ttk.Checkbutton(advanced_tab,text='Resume saved file and playback position after power loss',variable=resume).pack(anchor='w',pady=10)
ttk.Label(advanced_tab,text='LOW CPU/RAM: use copy + Original resolution/FPS/bitrate and disable overlays when possible. CPU re-encoding is limited to one video thread per channel; GPU uses NVIDIA NVENC when supported. GPU selection does not change stream-copy mode.',
          wraplength=390,foreground='#566879').pack(anchor='w',pady=12)

ad_enabled_var = tk.BooleanVar(value=False)
ad_interval_var = tk.StringVar(value='3')
ad_list = tk.Listbox(ad_tab, selectmode='extended', height=9, font=('Segoe UI', 9))
ad_list.pack(fill='both', expand=True, pady=6)
ad_controls = ttk.Frame(ad_tab); ad_controls.pack(fill='x', pady=4)
def add_ad_files():
    paths = filedialog.askopenfilenames(title='Add advertisement videos', filetypes=[('Video files', VIDEO_FILE_PATTERNS), ('All files', '*.*')])
    if paths:
        channels[selected].setdefault('ad_files', []).extend(paths)
        channels[selected]['ad_files'] = list(dict.fromkeys(channels[selected]['ad_files']))
        save(); populate_ads()
def remove_ad_files():
    items = channels[selected].setdefault('ad_files', [])
    for n in reversed(ad_list.curselection()):
        if n < len(items): items.pop(n)
    save(); populate_ads()
def populate_ads():
    ad_list.delete(0, 'end')
    for path in channels[selected].get('ad_files', []): ad_list.insert('end', Path(path).name)
    ad_enabled_var.set(bool(channels[selected].get('ad_enabled', False)))
    ad_interval_var.set(str(channels[selected].get('ad_interval', 3)))
ttk.Button(ad_controls, text='Add Ads', command=add_ad_files).pack(side='left', padx=3)
ttk.Button(ad_controls, text='Remove Selected', command=remove_ad_files).pack(side='left', padx=3)
ttk.Checkbutton(ad_tab, text='Enable advertisement breaks for this channel', variable=ad_enabled_var).pack(anchor='w', pady=6)
interval_row=ttk.Frame(ad_tab); interval_row.pack(fill='x', pady=4)
ttk.Label(interval_row, text='Play ad break after every N movies:').pack(side='left')
ttk.Entry(interval_row, textvariable=ad_interval_var, width=8).pack(side='left', padx=8)
ttk.Label(ad_tab, text='Playback order: Movie ends → advertisement playlist → next movie. Ads are not preloaded.', wraplength=380, foreground='#566879').pack(anchor='w', pady=8)

def apply():
    c=channels[selected]
    proposal=dict(c)
    for k,v in list(fields.items())+list(logo_fields.items()):proposal[k]=_internal_enum(v.get().strip())
    for k,v in movie_title_vars.items():
        proposal[k]=_internal_enum(v.get()) if isinstance(v, tk.StringVar) else v.get()
    for k,v in graphics_vars.items():
        proposal[k]=v.get()
    proposal['ticker_text']=ticker_text_var.get()
    proposal['ticker_speed']=int(ticker_speed_var.get() or 80)
    proposal['clock_color']=_internal_enum(clock_color_var.get())
    proposal['movie_title_size']=int(proposal.get('movie_title_size',34))
    proposal['movie_title_x']=float(proposal.get('movie_title_x',0.05))
    proposal['movie_title_y']=float(proposal.get('movie_title_y',0.82))
    if not 20 <= int(proposal['ticker_speed']) <= 300: raise ValueError('Ticker speed must be between 20 and 300')
    proposal['loop']=loop.get();proposal['resume']=resume.get()
    proposal['ad_enabled']=ad_enabled_var.get()
    try: proposal['ad_interval']=max(1,int(ad_interval_var.get()))
    except ValueError: messagebox.showerror('Invalid setting','Ad interval must be a positive whole number'); return False
    try:
        validate(proposal)
        if proposal['logo_width'] and int(proposal['logo_width']) <= 0:raise ValueError('Logo width must be positive')
    except (ValueError,TypeError) as e:
        messagebox.showerror('Invalid channel settings',str(e));return False
    with lock:c.update(proposal)
    save();return True

def populate():
    c=channels[selected]
    for k,v in list(fields.items())+list(logo_fields.items()):v.set(_display_enum(c.get(k,'')))
    for k,v in movie_title_vars.items():
        default_value = False if k=='movie_title_enabled' else defaults(selected).get(k,'')
        value = c.get(k,default_value)
        v.set(bool(value) if k=='movie_title_enabled' else _display_enum(value))
    for k,v in graphics_vars.items():
        v.set(bool(c.get(k,False)))
    ticker_text_var.set(c.get('ticker_text',''))
    ticker_speed_var.set(str(c.get('ticker_speed',80)))
    clock_color_var.set(_display_enum(c.get('clock_color','white')))
    loop.set(bool(c['loop']));resume.set(bool(c['resume']))
    populate_ads()
    playlist.delete(0,'end')
    for p in c['files']:playlist.insert('end',Path(p).name)
    preview_title.set(_ui_text('قناة %02d   •   %s'%(selected+1,Path(c['files'][int(c['index'])%len(c['files'])]).name if c['files'] else 'لا يوجد فيديو محدد')))

def choose(event=None):
    global selected
    sel=tree.selection()
    if not sel:return
    n=int(sel[0])
    if n!=selected:
        if not apply():tree.selection_set(str(selected));return
        stop_vlc_preview(False);selected=n;populate()
tree.bind('<<TreeviewSelect>>',choose)
def open_settings_from_row(event):
    row_id = tree.identify_row(event.y)
    if row_id:
        # Let TreeviewSelect update the active channel before showing its settings.
        root.after(120, open_channel_settings)
tree.bind('<ButtonRelease-1>', open_settings_from_row)
tree.bind('<Double-1>', lambda event: open_channel_settings())

# Common video containers. Stream-copy keeps the original audio/video codecs;
# container/codec compatibility with MPEG-TS output still applies.
VIDEO_EXTENSIONS = {
    '.mp4', '.m4v', '.mkv', '.ts', '.m2ts', '.mts', '.mov', '.avi',
    '.mpg', '.mpeg', '.mpe', '.vob', '.wmv', '.flv', '.f4v', '.webm',
    '.3gp', '.3g2', '.ogv', '.ogg', '.asf', '.divx', '.mxf', '.nut'
}
VIDEO_FILE_PATTERNS = ' '.join('*' + ext for ext in sorted(VIDEO_EXTENSIONS))
def natural_sort_key(value):
    return tuple((0, int(part)) if part.isdigit() else (1, part.casefold())
                 for part in re.split(r'(\d+)', str(value)))

def add_videos():
    if not apply():return
    paths=filedialog.askopenfilenames(title='Select video files',filetypes=[('Supported video files',VIDEO_FILE_PATTERNS),('All files','*.*')])
    if paths:
        with lock:
            old=set(channels[selected]['files'])
            channels[selected]['files'].extend(p for p in paths if p not in old)
        save();populate()

def add_folder():
    if not apply():return
    folder=filedialog.askdirectory(title='Choose video folder')
    if not folder:return
    # Recursive scan includes all nested folders and keeps a stable filename order.
    paths=sorted((p for p in Path(folder).rglob('*') if p.is_file() and p.suffix.lower() in VIDEO_EXTENSIONS),
                 key=lambda p: natural_sort_key(str(p.relative_to(folder))))
    with lock:
        old=set(channels[selected]['files']);channels[selected]['files'].extend(str(p) for p in paths if str(p) not in old)
    save();populate()
    if not paths:messagebox.showinfo('Folder','No supported videos found')

def remove_videos():
    if selected in workers:messagebox.showwarning('Channel running','Stop channel before editing playlist');return
    with lock:
        for n in reversed(playlist.curselection()):channels[selected]['files'].pop(n)
        channels[selected]['index']=0;channels[selected]['position']=0
    save();populate()

def move_video(delta):
    if selected in workers:return
    idx=playlist.curselection()
    if len(idx)!=1:return
    a=idx[0];b=a+delta;c=channels[selected]
    if not 0<=b<len(c['files']):return
    c['files'][a],c['files'][b]=c['files'][b],c['files'][a]
    save();populate();playlist.selection_set(b)
pbuttons=ttk.Frame(playlist_tab);pbuttons.pack(fill='x',pady=7)
for label,fn in [('Add Files',add_videos),('Add Folder',add_folder),('Remove',remove_videos),
                 ('↑',lambda:move_video(-1)),('↓',lambda:move_video(1))]:
    ttk.Button(pbuttons,text=label,command=fn).pack(side='left',padx=2)

def switch_relative(delta):
    with lock:
        c = channels[selected]
        if not c['files']:
            return
        current = int(switch_requests.get(selected, c['index']))
    switch_video(selected, current + delta)
    populate()


def play_playlist_selection(event=None):
    chosen = playlist.curselection()
    if not chosen:
        messagebox.showinfo('Select Video', 'Choose a video from the playlist first.')
        return
    switch_video(selected, chosen[0])
    populate()


navigation = ttk.Frame(playlist_tab)
navigation.pack(fill='x', pady=5)
ttk.Button(navigation, text='◀ Previous', command=lambda: switch_relative(-1)).pack(side='left', padx=3)
ttk.Button(navigation, text='▶ Play Selected', command=play_playlist_selection).pack(side='left', padx=3)
ttk.Button(navigation, text='Next ▶', command=lambda: switch_relative(1)).pack(side='left', padx=3)
playlist.bind('<Double-Button-1>', play_playlist_selection)

def start_selected():
    if apply():start_channel(selected)
def stop_selected():stop_channel(selected);save()
def start_all():
    if not apply():return
    for i in range(len(channels)):
        if channels[i]['files']:start_channel(i)
def stop_all():
    for i in range(len(channels)):stop_channel(i)
    save()

# Scheduled playback: interrupt the current item at the chosen time, play the
# selected media from the beginning, then continue with the channel playlist.
settings.setdefault('playback_schedules', [])
schedule_file_var = tk.StringVar()
schedule_date_var = tk.StringVar(value=datetime.date.today().strftime('%Y-%m-%d'))
schedule_time_var = tk.StringVar(value='20:00')
schedule_repeat_var = tk.StringVar(value=_display_enum('Once'))
schedule_channel_var = tk.StringVar(value='قناة 1')
sched_top = ttk.Frame(schedule_tab); sched_top.pack(fill='x', pady=5)
ttk.Label(sched_top, text='Channel').grid(row=0,column=0,sticky='w',padx=4,pady=4)
schedule_channel_box = ttk.Combobox(sched_top,textvariable=schedule_channel_var,state='readonly',width=24)
schedule_channel_box.grid(row=0,column=1,sticky='ew',padx=4,pady=4)
ttk.Label(sched_top, text='Media file').grid(row=1,column=0,sticky='w',padx=4,pady=4)
ttk.Entry(sched_top,textvariable=schedule_file_var).grid(row=1,column=1,sticky='ew',padx=4,pady=4)
def browse_schedule_media():
    p=filedialog.askopenfilename(title='Choose scheduled video',filetypes=[('Video files',VIDEO_FILE_PATTERNS),('All files','*.*')])
    if p: schedule_file_var.set(p)
ttk.Button(sched_top,text='Browse',command=browse_schedule_media).grid(row=1,column=2,padx=4)
ttk.Label(sched_top,text='Date (YYYY-MM-DD)').grid(row=2,column=0,sticky='w',padx=4,pady=4)
tk.Entry(sched_top,textvariable=schedule_date_var,width=18).grid(row=2,column=1,sticky='w',padx=4,pady=4)
ttk.Label(sched_top,text='Time (24-hour HH:MM)').grid(row=3,column=0,sticky='w',padx=4,pady=4)
tk.Entry(sched_top,textvariable=schedule_time_var,width=18).grid(row=3,column=1,sticky='w',padx=4,pady=4)
ttk.Label(sched_top,text='Repeat').grid(row=4,column=0,sticky='w',padx=4,pady=4)
ttk.Combobox(sched_top,textvariable=schedule_repeat_var,state='readonly',values=['Once','Daily','Weekly'],width=16).grid(row=4,column=1,sticky='w',padx=4,pady=4)
sched_top.columnconfigure(1,weight=1)
schedule_list=tk.Listbox(schedule_tab,height=8,font=('Segoe UI',9)); schedule_list.pack(fill='both',expand=True,pady=8)
def refresh_schedule_channels():
    vals=['%s — قناة %d'%(c.get('name','قناة %02d'%(i+1)),i+1) for i,c in enumerate(channels)]
    schedule_channel_box['values']=vals
    if vals and schedule_channel_var.get() not in vals: schedule_channel_var.set(vals[min(selected,len(vals)-1)])
def refresh_schedule_list():
    schedule_list.delete(0,'end')
    for item in settings.get('playback_schedules',[]):
        schedule_list.insert('end','قناة %d | %s | %s | %s | %s' % (int(item.get('channel',0))+1,Path(item.get('media','')).name,item.get('run_at',''),_display_enum(item.get('repeat','Once')),'مفعل' if item.get('enabled',True) else 'متوقف'))
def add_playback_schedule():
    try:
        vals=list(schedule_channel_box['values'])
        if not vals: raise ValueError('Add a channel first.')
        ch=vals.index(schedule_channel_var.get()); media=schedule_file_var.get().strip()
        if not media or not Path(media).is_file(): raise ValueError('Choose an existing video file.')
        dt=datetime.datetime.strptime(schedule_date_var.get().strip()+' '+schedule_time_var.get().strip(),'%Y-%m-%d %H:%M')
        if dt <= datetime.datetime.now(): raise ValueError('Choose a future date and time.')
        if media not in channels[ch]['files']: channels[ch]['files'].append(media)
        settings.setdefault('playback_schedules',[]).append({'id':str(time.time_ns()),'channel':ch,'media':media,'run_at':dt.isoformat(timespec='minutes'),'repeat':_internal_enum(schedule_repeat_var.get()),'enabled':True})
        save(); save_settings(); populate(); refresh_schedule_list()
        messagebox.showinfo('Schedule','Scheduled. At the selected time, this channel will be interrupted and the chosen video will start.')
    except Exception as exc: messagebox.showerror('Schedule',str(exc))
def remove_playback_schedule():
    chosen=schedule_list.curselection()
    if chosen:
        items=settings.setdefault('playback_schedules',[])
        if chosen[0] < len(items): items.pop(chosen[0]); save_settings(); refresh_schedule_list()
sched_buttons=ttk.Frame(schedule_tab); sched_buttons.pack(fill='x')
ttk.Button(sched_buttons,text='Add Schedule',command=add_playback_schedule).pack(side='left',padx=4)
ttk.Button(sched_buttons,text='Remove Selected',command=remove_playback_schedule).pack(side='left',padx=4)
ttk.Label(schedule_tab,text='At the scheduled time, playback on that channel is interrupted immediately. The scheduled video starts from the beginning; when it ends, the channel continues through its normal playlist. Other channels are not affected.',wraplength=520,foreground='#566879').pack(anchor='w',pady=6)
def schedule_tick():
    now=datetime.datetime.now(); items=settings.setdefault('playback_schedules',[]); changed=False
    for item in list(items):
        if not item.get('enabled',True): continue
        try: due=datetime.datetime.fromisoformat(item['run_at'])
        except (KeyError,ValueError,TypeError): item['enabled']=False; changed=True; continue
        if now < due: continue
        ch=int(item.get('channel',-1)); media=item.get('media','')
        if 0 <= ch < len(channels) and Path(media).is_file():
            with lock:
                if media not in channels[ch]['files']: channels[ch]['files'].append(media)
                target=channels[ch]['files'].index(media); save()
            switch_video(ch,target); log_stream(ch,'Scheduled playback started: '+media)
        elif 0 <= ch < len(channels): log_stream(ch,'Scheduled media missing: '+media)
        repeat=item.get('repeat','Once')
        if repeat in ('Daily','Weekly'):
            step=datetime.timedelta(days=1 if repeat=='Daily' else 7); nxt=due+step
            while nxt <= now: nxt += step
            item['run_at']=nxt.isoformat(timespec='minutes')
        else: items.remove(item)
        changed=True
    if changed: save_settings(); refresh_schedule_list()
    root.after(1000,schedule_tick)
refresh_schedule_channels(); refresh_schedule_list()

def extract_preview_frame(video, destination, ff):
    cmd = [ff, '-hide_banner', '-loglevel', 'error', '-ss', '5', '-i', video,
           '-frames:v', '1', '-vf', 'scale=854:480:force_original_aspect_ratio=decrease,pad=854:480:(ow-iw)/2:(oh-ih)/2',
           '-y', str(destination)]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=25)

def preview_selected():
    if not apply(): return
    c = channels[selected]
    if not c['files']:
        messagebox.showinfo('Preview', 'Add a video first'); return
    video = c['files'][int(c['index']) % len(c['files'])]
    if not Path(video).is_file():
        messagebox.showerror('Preview', 'Video not found: ' + video); return
    ff = ffmpeg_path()
    if not ff:
        messagebox.showerror('Preview', 'FFmpeg was not found. Set ffmpeg.exe in Global Settings.'); return
    win = tk.Toplevel(root); win.title('معاينة الفيديو - قناة %02d' % (selected+1)); win.geometry('900x560')
    label = ttk.Label(win, text='Extracting preview frame…'); label.pack(pady=8)
    image_path = HOME / ('preview_ch_%02d.png' % (selected+1))
    def task():
        try:
            extract_preview_frame(video, image_path, ff)
            def show():
                try:
                    photo = tk.PhotoImage(file=str(image_path))
                    label.configure(image=photo, text='')
                    label.image = photo
                    ttk.Label(win, text=Path(video).name).pack(pady=6)
                except Exception as exc:
                    label.configure(text='Could not display preview: ' + str(exc))
            win.after(0, show)
        except Exception as exc:
            win.after(0, lambda: label.configure(text='Preview failed: ' + str(exc)))
    threading.Thread(target=task, daemon=True).start()



def ffmpeg_diagnostics(parent=None):
    ff = ffmpeg_path()
    if not ff:
        messagebox.showerror('FFmpeg Diagnostics', 'FFmpeg was not found. Select ffmpeg.exe in Global Settings.', parent=parent)
        return
    runtime = windows_runtime_report()
    lines = ['FFmpeg: ' + ff,
             'Windows: ' + runtime['windows'],
             'Python architecture: %s-bit (%s)' % (runtime['python_bits'], runtime['machine'])]
    try:
        enc = subprocess.run([ff, '-hide_banner', '-encoders'], capture_output=True, text=True, timeout=20)
        hw = subprocess.run([ff, '-hide_banner', '-hwaccels'], capture_output=True, text=True, timeout=20)
        enc_text = (enc.stdout or '') + (enc.stderr or '')
        hw_text = (hw.stdout or '') + (hw.stderr or '')
        has_nvenc = 'h264_nvenc' in enc_text
        has_hevc = 'hevc_nvenc' in enc_text
        has_cuda = 'cuda' in hw_text.lower()
        lines += ['', 'NVENC h264 encoder listed: ' + ('YES' if has_nvenc else 'NO'),
                  'NVENC HEVC encoder listed: ' + ('YES' if has_hevc else 'NO'),
                  'CUDA hwaccel listed: ' + ('YES' if has_cuda else 'NO')]
        if has_nvenc:
            lines += ['', 'Running a short H.264 NVENC test…']
            test = subprocess.run(
                [ff, '-hide_banner', '-loglevel', 'error', '-f', 'lavfi', '-i',
                 'color=c=black:s=640x360:d=1:r=25', '-frames:v', '25',
                 '-an', '-c:v', 'h264_nvenc', '-f', 'null', '-'],
                capture_output=True, text=True, timeout=35)
            if test.returncode == 0:
                lines.append('NVENC smoke test: PASS')
            else:
                lines.append('NVENC smoke test: FAIL')
                lines.append((test.stderr or 'No FFmpeg error text returned')[-1800:])
        else:
            lines.append('NVENC smoke test: NOT RUN (encoder missing)')
        lines += ['', 'Note: this checks FFmpeg build support and a short encode test; it does not prove multi-channel stability or receiver-side UDP delivery.']
        messagebox.showinfo('FFmpeg / NVIDIA Diagnostics', '\n'.join(lines), parent=parent)
    except subprocess.TimeoutExpired:
        messagebox.showerror('FFmpeg Diagnostics', 'FFmpeg test timed out. Check the executable and system load.', parent=parent)
    except Exception as exc:
        messagebox.showerror('FFmpeg Diagnostics', str(exc), parent=parent)


def defender_optimization():
    """Offer Defender exclusions only for exact media folders configured by the user."""
    if os.name != 'nt':
        messagebox.showinfo('Defender Optimization', 'This feature is available on Windows only.')
        return
    folders = set()
    with lock:
        configured = list(channels)
    for channel in configured:
        for key in ('files', 'ad_files'):
            for media_path in channel.get(key, []):
                try:
                    media = Path(media_path).expanduser()
                    parent = media if media.is_dir() else media.parent
                    if parent.exists() and parent.is_dir():
                        folders.add(str(parent.resolve()))
                except (OSError, ValueError):
                    continue
    folders = sorted(folders, key=lambda x: x.lower())
    if not folders:
        messagebox.showinfo('Defender Optimization',
                            'No existing media folders found. Add video or advertisement files first.')
        return
    preview = '\\n'.join(folders[:30])
    if len(folders) > 30:
        preview += '\\n… and %d more folders' % (len(folders)-30)
    approved = messagebox.askyesno(
        'Defender Optimization - Review Exclusions',
        'The following exact media folders will be added to Microsoft Defender exclusions. '
        'This reduces repeated scanning but also means files in these folders receive less antivirus scanning. '
        'Do not add folders containing downloads or unknown files.\\n\\n%s\\n\\nContinue?' % preview
    )
    if not approved:
        return
    # Run an elevated PowerShell command. The user must approve the UAC prompt.
    ps_paths = ','.join("'" + p.replace("'", "''") + "'" for p in folders)
    script = (
        "$paths=@(" + ps_paths + "); "
        "foreach($p in $paths){ Add-MpPreference -ExclusionPath $p -ErrorAction Stop }; "
        "Get-MpPreference | Select-Object -ExpandProperty ExclusionPath | ConvertTo-Json -Compress"
    )
    try:
        completed = subprocess.run(
            ['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'RemoteSigned',
             '-Command', 'Start-Process PowerShell -Verb RunAs -Wait -ArgumentList ' +
             "'-NoProfile -ExecutionPolicy RemoteSigned -Command " +
             script.replace("'", "''") + "'"],
            capture_output=True, text=True, timeout=90
        )
        if completed.returncode == 0:
            messagebox.showinfo('Defender Optimization',
                                'The elevation request was sent. Check Windows Security to confirm the exclusions.')
        else:
            messagebox.showwarning('Defender Optimization',
                                   'Could not apply exclusions automatically. Run AMIR SAT as Administrator and try again.')
    except subprocess.TimeoutExpired:
        messagebox.showwarning('Defender Optimization', 'The request timed out or the UAC prompt was not completed.')
    except OSError as exc:
        messagebox.showerror('Defender Optimization', str(exc))

def global_settings():
    w=tk.Toplevel(root);w.title('الإعدادات العامة / FFmpeg');w.geometry('650x420');w.transient(root)
    ttk.Label(w,text='FFmpeg executable path (optional when bundled):').pack(anchor='w',padx=12,pady=8)
    v=tk.StringVar(value=settings.get('ffmpeg_path',''))
    line=ttk.Frame(w);line.pack(fill='x',padx=12)
    ttk.Entry(line,textvariable=v).pack(side='left',fill='x',expand=True)
    def browse():
        path=filedialog.askopenfilename(filetypes=[('FFmpeg','ffmpeg.exe'),('Executable','*.exe')])
        if path:v.set(path)
    ttk.Button(line,text='Browse',command=browse).pack(side='left',padx=5)
    auto_channels=tk.BooleanVar(value=settings.get('auto_start_channels',True))
    auto_windows=tk.BooleanVar(value=settings.get('start_with_windows',True))
    watchdog_enabled=tk.BooleanVar(value=settings.get('smart_watchdog',True))
    signal_enabled=tk.BooleanVar(value=settings.get('signal_diagnostics',False))
    ttk.Checkbutton(w,text='Automatically start configured channels when the app opens',variable=auto_channels).pack(anchor='w',padx=12,pady=5)
    ttk.Checkbutton(w,text='Start AMIR SAT automatically when Windows starts',variable=auto_windows).pack(anchor='w',padx=12,pady=5)
    ttk.Checkbutton(w,text='Enable Smart Broadcast Watchdog (up to 3 worker recovery attempts)',variable=watchdog_enabled).pack(anchor='w',padx=12,pady=5)
    ttk.Checkbutton(w,text='Enable optional black-frame / audio-silence spot checks (higher CPU use)',variable=signal_enabled).pack(anchor='w',padx=12,pady=5)
    ttk.Label(w,text='Signal checks are diagnostic only. Black/silence warnings never trigger automatic restarts.',wraplength=600).pack(anchor='w',padx=12,pady=4)
    def accept():
        settings['auto_start_channels']=auto_channels.get()
        settings['start_with_windows']=auto_windows.get()
        settings['smart_watchdog']=watchdog_enabled.get()
        settings['signal_diagnostics']=signal_enabled.get()
        save_settings()
        configure_windows_startup(auto_windows.get())
        settings['ffmpeg_path']=v.get().strip();save_settings()
        w.destroy();messagebox.showinfo('FFmpeg','Detected: '+str(ffmpeg_path() or 'NOT FOUND'))
    ttk.Button(w,text='Save FFmpeg Path',command=accept).pack(pady=5)
    ttk.Button(w,text='Test FFmpeg + NVIDIA NVENC',command=lambda:ffmpeg_diagnostics(w)).pack(pady=5)
    ttk.Separator(w,orient='horizontal').pack(fill='x',padx=12,pady=7)
    ttk.Label(w,text='Channel Settings Backup & Restore',font=('Segoe UI',11,'bold')).pack(anchor='w',padx=12)
    ttk.Label(w,text='Auto-save and two local backup copies are enabled. Export a separate copy too.').pack(anchor='w',padx=12,pady=5)
    actions=ttk.Frame(w);actions.pack(fill='x',padx=12,pady=8)
    def manual_save():
        if apply():
            save_settings()
            messagebox.showinfo('Saved','All channel settings and global settings saved.',parent=w)
    def export_backup():
        if not apply():return
        path=filedialog.asksaveasfilename(parent=w,defaultextension='.json',initialfile='AMIR_SAT_backup.json',filetypes=[('JSON backup','*.json')])
        if not path:return
        try:
            atomic_json(Path(path),{'format':'AMIR_SAT_BACKUP_V1','channels':channels,'settings':settings})
            messagebox.showinfo('Backup','Backup exported successfully.',parent=w)
        except OSError as exc:messagebox.showerror('Backup failed',str(exc),parent=w)
    def import_backup():
        path=filedialog.askopenfilename(parent=w,filetypes=[('JSON backup','*.json')])
        if not path:return
        try:
            data=json.loads(Path(path).read_text(encoding='utf-8'))
            if not isinstance(data,dict) or data.get('format')!='AMIR_SAT_BACKUP_V1':raise ValueError('Not an AMIR SAT backup file')
            incoming=data.get('channels')
            if not isinstance(incoming,list) or not incoming or not all(isinstance(x,dict) for x in incoming):raise ValueError('Invalid channel data')
            incoming_settings=data.get('settings')
            if not isinstance(incoming_settings,dict):raise ValueError('Invalid global settings')
            if not messagebox.askyesno('Restore','Replace current channel settings with this backup? Running channels will be stopped.',parent=w):return
            stop_all()
            with lock:
                channels[:]=[{**defaults(i),**item} for i,item in enumerate(incoming)]
                settings.clear();settings.update(incoming_settings)
                save();save_settings()
            populate();refresh()
            messagebox.showinfo('Restored','Settings restored. Restart channels when ready.',parent=w)
        except (OSError,ValueError,TypeError) as exc:messagebox.showerror('Restore failed',str(exc),parent=w)
    for title,action in [('Save Settings',manual_save),('Backup Settings',export_backup),('Restore Settings',import_backup)]:
        ttk.Button(actions,text=title,command=action).pack(side='left',padx=5)
    ttk.Label(w,text='Automatic backup folder: '+str(HOME),wraplength=620).pack(anchor='w',padx=12,pady=8)

def promo_manager():
    if not apply(): return
    c = channels[selected]
    w = tk.Toplevel(root); w.title('ملصق الفيلم - قناة %02d' % (selected+1)); w.geometry('760x520')
    enabled = tk.BooleanVar(value=bool(c.get('promo_enabled')))
    title = tk.StringVar(value=c.get('promo_title',''))
    label = tk.StringVar(value=c.get('promo_label','Coming Soon'))
    position = tk.StringVar(value=_display_enum(c.get('promo_position','Bottom Right')))
    width = tk.StringVar(value=str(c.get('promo_width',260)))
    poster = tk.StringVar(value=c.get('promo_poster',''))
    ttk.Checkbutton(w,text='Enable movie promo poster on this channel',variable=enabled).pack(anchor='w',padx=12,pady=8)
    form = ttk.Frame(w); form.pack(fill='x',padx=12)
    ttk.Label(form,text='Promo title:').grid(row=0,column=0,sticky='w',pady=4)
    ttk.Entry(form,textvariable=title,width=55).grid(row=0,column=1,sticky='ew',pady=4)
    ttk.Label(form,text='Caption:').grid(row=1,column=0,sticky='w',pady=4)
    ttk.Entry(form,textvariable=label,width=30).grid(row=1,column=1,sticky='w',pady=4)
    ttk.Label(form,text='Position:').grid(row=2,column=0,sticky='w',pady=4)
    ttk.Combobox(form,textvariable=position,values=['Top Left','Top Right','Bottom Left','Bottom Right'],state='readonly').grid(row=2,column=1,sticky='w',pady=4)
    ttk.Label(form,text='Poster width (pixels):').grid(row=3,column=0,sticky='w',pady=4)
    ttk.Entry(form,textvariable=width,width=10).grid(row=3,column=1,sticky='w',pady=4)
    ttk.Label(w,textvariable=poster,wraplength=700).pack(anchor='w',padx=12,pady=6)
    results = tk.Listbox(w,height=8); results.pack(fill='both',expand=True,padx=12,pady=6)
    found = []
    def search():
        query = title.get().strip()
        if not query and c.get('files'):
            query = Path(c['files'][int(c.get('index',0)) % len(c['files'])]).stem
        if not query:
            messagebox.showinfo('Poster Search','Enter a movie title or add a movie file.',parent=w); return
        results.delete(0,'end'); found.clear()
        results.insert('end','Searching online…')
        def task():
            try:
                url = 'https://itunes.apple.com/search?' + urllib.parse.urlencode({'term':query,'entity':'movie','limit':20})
                req = urllib.request.Request(url,headers={'User-Agent':'AMIR-SAT/1.0'})
                with urllib.request.urlopen(req,timeout=15) as response: data=json.loads(response.read().decode('utf-8'))
                items=data.get('results',[])
                def update():
                    results.delete(0,'end')
                    for item in items:
                        found.append(item)
                        results.insert('end','%s  |  %s' % (item.get('trackName','Unknown'),item.get('releaseDate','')[:4]))
                    if not items: results.insert('end','No poster results found.')
                w.after(0,update)
            except Exception as exc:
                w.after(0,lambda: (results.delete(0,'end'),results.insert('end','Search failed: '+str(exc))))
        threading.Thread(target=task,daemon=True).start()
    def choose_poster():
        sel=results.curselection()
        if not sel or sel[0]>=len(found):
            messagebox.showinfo('Poster Search','Choose a search result first.',parent=w);return
        item=found[sel[0]]
        artwork=item.get('artworkUrl100','').replace('100x100bb','600x900bb')
        if not artwork:
            messagebox.showerror('Poster Search','This result has no artwork.',parent=w);return
        dest=HOME / ('promo_ch_%02d.jpg' % (selected+1))
        def task():
            try:
                req=urllib.request.Request(artwork,headers={'User-Agent':'AMIR-SAT/1.0'})
                with urllib.request.urlopen(req,timeout=20) as response: dest.write_bytes(response.read())
                def done():
                    poster.set(str(dest)); title.set(item.get('trackName',title.get()))
                    messagebox.showinfo('Poster Selected','Poster downloaded. Review the title and poster before enabling it.',parent=w)
                w.after(0,done)
            except Exception as exc:w.after(0,lambda:messagebox.showerror('Poster Download',str(exc),parent=w))
        threading.Thread(target=task,daemon=True).start()
    buttons=ttk.Frame(w);buttons.pack(fill='x',padx=12,pady=6)
    ttk.Button(buttons,text='Search Posters by Title',command=search).pack(side='left',padx=3)
    ttk.Button(buttons,text='Use Selected Poster',command=choose_poster).pack(side='left',padx=3)
    ttk.Button(buttons,text='Browse Poster…',command=lambda:poster.set(filedialog.askopenfilename(filetypes=[('Images','*.jpg *.jpeg *.png')]) or poster.get())).pack(side='left',padx=3)
    def save_promo():
        try:
            px=int(width.get())
            if not 80<=px<=900: raise ValueError('Poster width must be between 80 and 900 pixels.')
            if enabled.get() and (not poster.get() or not Path(poster.get()).is_file()):
                raise ValueError('Select and review a valid poster before enabling the promo.')
            c.update(promo_enabled=enabled.get(),promo_title=title.get().strip(),promo_label=label.get().strip(),
                     promo_position=_internal_enum(position.get()),promo_width=px,promo_poster=poster.get())
            save();w.destroy()
        except (ValueError,OSError) as exc:messagebox.showerror('Movie Promo',str(exc),parent=w)
    ttk.Button(buttons,text='Save Promo',command=save_promo).pack(side='right',padx=3)


def overlay_editor():
    if not apply(): return
    c = channels[selected]
    win = tk.Toplevel(root); win.title('محرر مواضع العناصر - قناة %02d' % (selected+1)); win.geometry('920x620')
    ttk.Label(win, text='16:9 layout editor. Use Video Preview to extract a real frame, then position the logo and title.').pack(anchor='w', padx=12, pady=8)
    canvas = tk.Canvas(win, width=854, height=480, bg='#101827', highlightthickness=1, highlightbackground='#8065ad')
    canvas.pack(padx=12, pady=8)
    layout = json.loads(json.dumps(c.get('overlay_layout', {'logo':[0.88,0.08,0.12], 'text':[0.04,0.06]})))
    font_size = int(c.get('overlay_font_size',26)); selected_item={'name':None}; drag={'name':None}
    def draw():
        canvas.delete('overlay')
        lx,ly,lw=layout.get('logo',[0.88,0.08,0.12]); x,y=lx*854,ly*480; width=max(60,lw*854)
        canvas.create_rectangle(x-width/2,y-24,x+width/2,y+24,fill='#34264d',outline='#c4a7ff',width=2,tags=('overlay','logo'))
        canvas.create_text(x,y,text='CHANNEL LOGO',fill='white',font=('Segoe UI',11,'bold'),tags=('overlay','logo'))
        tx,ty=layout.get('text',[0.04,0.06]); canvas.create_text(tx*854,ty*480,anchor='nw',text=c.get('text') or 'Movie Title',fill='white',font=('Segoe UI',font_size,'bold'),tags=('overlay','text'))
    def hit(e):
        for item in reversed(canvas.find_overlapping(e.x-5,e.y-5,e.x+5,e.y+5)):
            tags=canvas.gettags(item)
            if 'logo' in tags:return 'logo'
            if 'text' in tags:return 'text'
    def down(e): drag['name']=hit(e); selected_item['name']=drag['name']
    def move(e):
        n=drag['name']
        if not n:return
        x=max(0,min(854,e.x))/854; y=max(0,min(480,e.y))/480
        if n=='logo': layout['logo']=[x,y,layout.get('logo',[0,0,0.12])[2]]
        else: layout['text']=[x,y]
        draw()
    canvas.bind('<Button-1>',down); canvas.bind('<B1-Motion>',move); canvas.bind('<ButtonRelease-1>',lambda e:drag.update(name=None))
    bar=ttk.Frame(win); bar.pack(fill='x',padx=12,pady=6)
    def resize(d):
        nonlocal font_size
        n=selected_item['name']
        if n=='logo':
            v=layout.get('logo',[.88,.08,.12]); v[2]=max(.05,min(.4,v[2]+d)); layout['logo']=v
        elif n=='text': font_size=max(12,min(80,font_size+int(d*100)))
        draw()
    ttk.Button(bar,text='− Size',command=lambda:resize(-.02)).pack(side='left',padx=3)
    ttk.Button(bar,text='+ Size',command=lambda:resize(.02)).pack(side='left',padx=3)
    def save_layout():
        c['overlay_layout']=layout; c['overlay_font_size']=font_size; save(); win.destroy()
        messagebox.showinfo('Overlay Editor','Layout saved for this channel.')
    ttk.Button(bar,text='Save Layout',command=save_layout).pack(side='right')
    draw()

def save_all():
    if apply():messagebox.showinfo('Saved','All channel settings saved successfully')

controls=tk.Frame(root,bg='#211a32',pady=4);controls.pack(fill='x',padx=7,pady=2)
control_rows = [
    [('＋ Add Folder',add_folder),('＋ Add Files',add_videos),('⚙ Channel Settings',open_channel_settings),('▶ Preview',preview_selected),('Overlay Editor',overlay_editor),('Movie Promo',promo_manager),('▶ Start Channel',start_selected),('■ Stop Channel',stop_selected)],
    [('Start All',start_all),('Stop All',stop_all),('Save All',save_all),('Global Settings',global_settings),('Defender Optimization',defender_optimization),('Test NVIDIA',lambda:ffmpeg_diagnostics(root)),('Exit',lambda:close())]
]
_button_palette = {
    'Add Folder':'#315b8a', 'Add Files':'#315b8a', 'Channel Settings':'#7140a8',
    'Preview':'#286c91', 'Overlay Editor':'#775b25', 'Movie Promo':'#775b25',
    'Start Channel':'#187a43', 'Stop Channel':'#a52d3b', 'Start All':'#187a43',
    'Stop All':'#a52d3b', 'Save All':'#7140a8', 'Global Settings':'#51406e',
    'Defender Optimization':'#51406e', 'Test NVIDIA':'#286c91', 'Exit':'#8d2634'
}
for row_items in control_rows:
    row_frame=tk.Frame(controls,bg='#211a32')
    row_frame.pack(fill='x',pady=2)
    for label,fn in row_items:
        key = label.replace('＋ ','').replace('⚙ ','').replace('▶ ','').replace('■ ','')
        color = next((v for k,v in _button_palette.items() if k in key), '#392750')
        button = tk.Button(row_frame,text=_ui_text(label),command=fn,
            bg=color,fg='#ffffff',activebackground='#8b55c7',activeforeground='white',
            font=('Segoe UI',9,'bold'),relief='raised',bd=3,highlightthickness=1,
            highlightbackground='#8b68b5',highlightcolor='#d7b7ff',
            padx=7,pady=6,cursor='hand2',wraplength=135,justify='center')
        button.pack(side='left',padx=3,pady=1,fill='x',expand=True,ipady=2)
# Toolbar sits between the title strip and the channel dashboard, like the approved reference.
controls.pack_configure(before=pane)
# Performance HUD: separate raised tiles for a control-room dashboard look.
footer=tk.Frame(root,bg='#0b0912',pady=5)
footer.pack(fill='x',padx=7,pady=(0,7))
footer_var=tk.StringVar(value='يعمل 0  |  متوقف 1  |  مُجهز 0')
resource_var=tk.StringVar(value='المعالج --%   |   الذاكرة --%   |   الخرج -- kbit/s')
cpu_hud=tk.StringVar(value='المعالج  --%')
ram_hud=tk.StringVar(value='الذاكرة  --%')
rate_hud=tk.StringVar(value='معدل الخرج  -- kbit/s')
channels_hud=tk.StringVar(value='القنوات  0 / 0')
def hud_tile(parent, variable, title, accent):
    tile=tk.Frame(parent,bg='#21182f',bd=3,relief='ridge',
                  highlightthickness=1,highlightbackground=accent)
    tk.Label(tile,text=title,bg='#21182f',fg='#bfa4e8',
             font=('Segoe UI',8,'bold')).pack(anchor='w',padx=9,pady=(4,0))
    tk.Label(tile,textvariable=variable,bg='#21182f',fg='#ffffff',
             font=('Segoe UI',11,'bold')).pack(anchor='w',padx=9,pady=(0,5))
    return tile
hud_tile(footer,cpu_hud,'استهلاك المعالج','#8c5ac5').pack(side='left',fill='x',expand=True,padx=3)
hud_tile(footer,ram_hud,'استهلاك الذاكرة','#8c5ac5').pack(side='left',fill='x',expand=True,padx=3)
hud_tile(footer,rate_hud,'معدل تدفق FFmpeg','#8c5ac5').pack(side='left',fill='x',expand=True,padx=3)
hud_tile(footer,channels_hud,'حالة القنوات','#8c5ac5').pack(side='left',fill='x',expand=True,padx=3)
try:
    import psutil
    psutil.cpu_percent(interval=None)
except ImportError:
    psutil=None

disk_status = 'جارٍ فحص القرص'
last_disk_check = 0.0
disk_warning_keys = set()

def disk_space_tick():
    global disk_status, last_disk_check
    now = time.monotonic()
    if now - last_disk_check >= 60:
        last_disk_check = now
        checked = set()
        warnings = []
        candidates = [HOME]
        for channel in channels:
            for media in channel.get('files', []):
                try:
                    candidates.append(Path(media).resolve().parent)
                except (OSError, RuntimeError):
                    pass
        for candidate in candidates:
            try:
                root_path = candidate if candidate.is_dir() else candidate.parent
                anchor = Path(root_path.anchor)
                key = str(anchor).casefold()
                if key in checked:
                    continue
                checked.add(key)
                free_gb = shutil.disk_usage(str(anchor)).free / (1024 ** 3)
                if free_gb < 10:
                    warnings.append('LOW DISK %s: %.1f GB free' % (anchor, free_gb))
            except (OSError, ValueError):
                continue
        disk_status = ' | '.join(warnings) if warnings else 'حالة القرص: جيدة'
        for warning in warnings:
            if warning not in disk_warning_keys:
                disk_warning_keys.add(warning)
                try:
                    log_stream(0, warning)
                except Exception:
                    pass
        if not warnings:
            disk_warning_keys.clear()
    root.after(60000, disk_space_tick)


def refresh():
    rebuild_channel_rows()
    with lock:
        running=0;stopped=0
        for i,c in enumerate(channels):
            st=states.get(i,'STOPPED')
            if st=='RUNNING':running+=1
            if st=='STOPPED':stopped+=1
            icon={'RUNNING':'🟢 تعمل','ERROR':'🔴 خطأ','STARTING':'🟡 تبدأ','STOPPED':'⚫ متوقفة'}.get(st,st)
            idx=int(c.get('index',0))
            playing=Path(c['files'][idx%len(c['files'])]).name if c['files'] else '-'
            source=str(Path(c['files'][0]).parent) if c['files'] else '-'
            elapsed=int(float(c.get('position',0)))
            clock='%02d:%02d:%02d'%(elapsed//3600,(elapsed//60)%60,elapsed%60)
            tree.item(str(i),values=(i+1,c['name'],source,icon,'%s:%s'%(c['ip'],c['port']),playing,clock,telemetry.get(i,'--')),tags=(st.lower(),))
        status='القنوات العاملة: %d   |   عدد القنوات: %d   |   المحددة: قناة %02d'%(running,len(channels),selected+1)
        if states.get(selected)=='ERROR':status+='  |  ERROR: '+errors.get(selected,'')[:130]
        status_var.set(_ui_text(status + '   |   ' + disk_status))
        cpu_value = psutil.cpu_percent(interval=None) if psutil is not None else None
        ram_value = psutil.virtual_memory().percent if psutil is not None else None
        total_kbps = 0.0
        for value in telemetry.values():
            m = re.search(r'([0-9.]+)\s*kbits/s', str(value))
            if m: total_kbps += float(m.group(1))
        cpu_hud.set(_ui_text('المعالج  %s' % ('--%' if cpu_value is None else '%.0f%%' % cpu_value)))
        ram_hud.set(_ui_text('الذاكرة  %s' % ('--%' if ram_value is None else '%.0f%%' % ram_value)))
        rate_hud.set(_ui_text('معدل الخرج  %.0f kbit/s' % total_kbps))
        configured = sum(bool(c['files']) for c in channels)
        channels_hud.set(_ui_text('القنوات  %d / %d' % (running, len(channels))))
        footer_var.set(_ui_text('يعمل %d   |   متوقف %d   |   مجهز %d / %d' % (running,stopped,configured,len(channels))))
        resource_var.set(_ui_text('المعالج %s  |  الذاكرة %s  |  تدفق FFmpeg %.0f kbit/s' % (
            '--' if cpu_value is None else '%.0f%%' % cpu_value,
            '--' if ram_value is None else '%.0f%%' % ram_value,total_kbps)))
    # A 3-second refresh is sufficient for the HUD and avoids rebuilding the
    # channel table every second while many channels are active.
    root.after(3000,refresh)

def close():
    if not apply():return
    stop_vlc_preview(False);stop_all();save();root.destroy()
root.protocol('WM_DELETE_WINDOW',close)
rebuild_channel_rows();tree.selection_set('0');populate();refresh();root.after(3000,checkpoint);root.after(1000,schedule_tick);root.after(1500,disk_space_tick)
root.after(WATCHDOG_INTERVAL_MS, smart_watchdog_tick)
root.after(10000, quality_probe_tick)
# Register startup on the installed executable, and begin only configured channels.
configure_windows_startup(settings.get('start_with_windows', True))
def auto_start_configured_channels():
    if settings.get('auto_start_channels', True):
        for i, channel in enumerate(channels):
            if channel.get('files'):
                start_channel(i)
root.after(1200, auto_start_configured_channels)
root.mainloop()
