AMIR SAT - Development Build v4
================================

Includes the existing Windows Tkinter playout source plus these development updates:
- Per-channel advertising playlists and configurable ad interval. Ads run after a completed movie and before the next movie; no ad preloading is used.
- Per-channel overlay layout coordinates are persisted and applied to FFmpeg logo/text filters.
- Overlay layout editor canvas with drag positioning and size controls.
- FFmpeg progress bitrate text is shown per channel where FFmpeg reports it; aggregate is a sum of reported channel values.
- Previous dynamic channel, playlist, backup, CPU/GPU encoder selection and dark purple styling changes are retained.

Limitations / validation:
- This is source code, not a verified production build. No Windows hardware or UDP receiver test was performed here.
- The overlay editor is a layout canvas, not a live decoded video preview.
- GPU encoding requires compatible NVIDIA driver and FFmpeg NVENC support; Quadro P1000 hardware test is still required.
- Copy mode cannot burn overlays; overlays require video re-encoding.
- Automatic poster lookup is not enabled: a reliable movie-poster provider requires a configured API key and internet access.
- Bitrate is FFmpeg-reported output telemetry, not receiver-side confirmed UDP delivery.

Build via the included GitHub Actions workflow on Windows x64. Test on a non-production PC before broadcast.


Additional development build v5:
- In-app still-frame preview extracted by FFmpeg (not live playback).
- Movie Promo manager with online iTunes movie poster search, manual review/selection, download and per-channel display settings.
- Promo poster is composited into the outgoing video stream and therefore requires video re-encoding.
- Poster lookup requires internet access. Search results may not match similarly named films; user confirmation is required.


Development Build v6:
- Added FFmpeg/NVIDIA diagnostics in the UI.
- The diagnostic checks whether the selected FFmpeg build lists h264_nvenc, hevc_nvenc and CUDA, then runs a short H.264 NVENC encode smoke test when available.
- Corrected the retry counter so media is skipped after exactly three failed attempts.
- The displayed aggregate is explicitly labeled FFmpeg Progress Bitrate; it is not a receiver-side measurement of UDP network throughput.
Important: successful NVENC smoke test does not establish multi-channel stability. Test the actual target PC, driver, FFmpeg build, channel count and receiver.


Development Build v7 - Embedded VLC Preview:
- The preview panel now embeds VLC video in the application window using libVLC.
- Click Start VLC Preview to view the selected channel's UDP MPEG-TS output inside the preview panel; Stop closes it.
- The preview is a receiver of the channel's UDP output. Start the selected channel first; VLC cannot show a stream that is not being transmitted.
- Windows requirement: install 64-bit VLC Media Player on the target PC. The build includes the python-vlc binding, but VLC's native libVLC runtime and plugins must be installed and available.
- The embedded preview uses the selected channel's configured multicast/unicast IP and UDP port. Multicast routing/firewall settings can affect reception.
- This version does not bundle VLC itself and does not claim VLC runtime availability until tested on the target Windows PC.


Development Build v8 - Windows compatibility checks:
- Intended target: Windows 8.1 64-bit and Windows 10 64-bit. Windows 8 (non-8.1) is not guaranteed.
- Added VLC runtime discovery in common 64-bit installation folders and explicit VLC plugin/DLL path setup before initializing libVLC.
- Added Windows/Python architecture details to the FFmpeg diagnostics.
- VLC 64-bit 3.x must be installed on the target PC. python-vlc is only the Python binding; it does not bundle libvlc.dll or VLC plugins.
- FFmpeg compatibility depends on the exact ffmpeg.exe build shipped. The current CI workflow downloads a rolling release build, so this package is NOT certified for Windows 8/8.1 until that exact binary is tested there. Use Windows 10 for the current CI build; a separately pinned legacy FFmpeg binary is required for Windows 8.1.
- No claim of Windows 8/10 runtime validation is made by syntax/ZIP checks alone.


Development Build v9 - Defender Optimization:
- Added an optional Windows-only Defender Optimization action.
- It collects only parent folders of configured channel video and ad media files; it does not exclude entire drives.
- It displays the exact folders and asks for confirmation before requesting elevated PowerShell permissions.
- Defender real-time protection is NOT disabled. Excluded folders receive less antivirus scanning; use only trusted, dedicated media folders.
- If Windows blocks PowerShell or Defender management, apply exclusions manually from Windows Security or run AMIR SAT as Administrator.
Compatibility status:
- The package is still a development build. Syntax and archive checks do not certify Windows 8.1/10 runtime compatibility.
- The current CI workflow downloads a rolling FFmpeg build. A pinned Windows 8.1-compatible FFmpeg binary and real Windows 8.1 test are still required before claiming Windows 8.1 support.


إضافات v14 من ملف المراقبة:
- تدوير سجل stream_errors.log عند تجاوز 5MB مع الاحتفاظ بنسخة سابقة واحدة.
- فحص مساحة الأقراص كل 60 ثانية، وإظهار تحذير عند أقل من 10GB وتسجيله.
- فحص التخزين لا يشغّل FFmpeg ولا يفحص ملفات الفيديو، لتقليل حمل المعالج.
ملاحظة: هذه دفعة دمج أولى. لم يتم بعد دمج Smart Watchdog أو فحص الصورة السوداء/الصمت في هذه النسخة، ولم يتم اختبار بث UDP فعلي أو اختبار Windows.


إضافات v15:
- Smart Broadcast Watchdog: يراقب القنوات التي بدأها المشغل فقط، ويعيد تشغيل عامل القناة إذا خرج بشكل غير متوقع، حتى 3 محاولات بفاصل 10 ثوانٍ.
- الإيقاف اليدوي وإكمال قائمة غير متكررة يزيلان القناة من قائمة التشغيل المقصودة، حتى لا يعيدها Watchdog.
- فحص تشخيصي اختياري لعينة سوداء/صمت صوتي، مع خيط واحد وفحص واحد في كل مرة، ومغلق افتراضياً. التحذير لا يعيد تشغيل القناة.
- حدود الفحص: لا يمكن إثبات استلام UDP على الرسيفر من جهة الإرسال وحدها.
- يلزم اختبار Windows فعلي، وفصل عامل قناة عمداً، وتجربة بث متزامن قبل اعتماد الإنتاج.


إضافات v16:
- استخراج عنوان الفيلم تلقائياً من اسم ملف الفيديو الجاري تشغيله (إزالة الامتداد واستبدال _ والنقاط بمسافات).
- إعدادات مستقلة لكل قناة: تشغيل/إيقاف، لون، حجم، نمط ظل/حدود، خط سفلي ملون، وموقع X/Y.
- الميزة مغلقة افتراضياً حتى لا تجبر وضع Copy على إعادة الترميز وتزيد حمل CPU. عند تشغيلها تحتاج إعادة ترميز الفيديو.
- لا يتم تعديل شريط الإعلانات أو اسم القناة.


إضافات v17:
- صفحة مستقلة ON-SCREEN GRAPHICS لكل قناة.
- مفاتيح مستقلة لتشغيل/إيقاف الشعار واسم الفيلم والكتابة الحرة والإعلانات والشريط المتحرك والساعة.
- إعداد نص الشريط وسرعته ولون الساعة.
- مفاتيح الشعار والكتابة الحرة تتحكم فعلياً في إدخالهما إلى البث.
- الشريط المتحرك والساعة يعملان عبر FFmpeg drawtext ويتطلبان إعادة ترميز.
- الإعلانات تستخدم نظام الإعلانات الموجود مسبقاً وتتحكم بها خانة مستقلة من صفحة الرسوم.
- جميع عناصر الرسوم مغلقة افتراضياً للمحافظة على وضع Copy وتقليل حمل CPU.
- لم يتم اختبار بث UDP أو تجربة الواجهة على Windows؛ يلزم اختبار التوافق مع إصدار FFmpeg المرفق، خصوصاً صياغة drawtext.

فحوصات النسخة وتجهيز البناء
--------------------------
- تم الحفاظ على صفحات وميزات التطبيق الأصلية؛ التعديلات البرمجية في هذه المراجعة تقتصر على تصحيح تهريب مسارات شريط النص وتنسيق فلتر الساعة عند تفعيلهما.
- لا يعتمد هذا الإصدار على مجلد ui_icons أو ui_ic؛ ملفات الأيقونات المنفصلة ليست ضمن ملفات المصدر الأصلية لهذه النسخة.
- أضيف اختبار مصدر للتحقق من وضع Stream Copy، وصياغة الساعة وشريط النص، وترتيب أسماء الملفات الطبيعي.
- اختبار المصدر لا يغني عن تجربة EXE على Windows 64-bit واختبار بث UDP على جهاز الاستقبال الفعلي.
- VLC Preview يحتاج تثبيت VLC 64-bit على جهاز التشغيل؛ مكتبة python-vlc وحدها لا تحتوي على libVLC.


تحديث v18 - نافذة البرنامج وإعدادات القنوات
----------------------------------------
- يبدأ البرنامج في نافذة عادية بحجم 1200x680 بدلاً من نافذة كبيرة جداً/ملء الشاشة.
- الحد الأدنى لحجم النافذة 1100x620، مع إمكانية تغيير الحجم والتكبير/التصغير.
- تم نقل إعدادات القناة من اللوحة الجانبية إلى نافذة مستقلة.
- الضغط على صف القناة يفتح صفحة إعداداتها، كما يوجد زر مستقل لفتح الإعدادات.
- صفحات Video وAudio وLogo/OSD وPlaylist وPlayback وRecovery وغيرها تبقى داخل صفحة إعدادات القناة.
- تم تقسيم أزرار التحكم إلى صفين لتقليل تزاحمها على الشاشات الأصغر.
- تم فحص صياغة Python فقط؛ لم يتم تشغيل الواجهة على Windows أو اختبار بث UDP بعد.

تحديث v19 - الواجهة العربية والتصميم البنفسجي
---------------------------------------------
- تعريب عناوين الواجهة الرئيسية وأزرار التشغيل والجدول وصفحات إعدادات القناة والجدولة والإعلانات والنسخ الاحتياطي.
- تعريب الخيارات الظاهرة مثل وضع النسخ الأصلي، وحدة المعالجة، مواضع الشعار، ألوانه، ونمط العنوان؛ وتُحفظ القيم الداخلية القديمة كما هي حتى لا تتأثر أوامر FFmpeg أو ملفات الإعدادات السابقة.
- إضافة دعم تشكيل الحروف العربية واتجاه الكتابة من اليمين إلى اليسار باستخدام arabic-reshaper وpython-bidi، ويقوم بناء Windows بتثبيت هاتين المكتبتين.
- إعادة تلوين بانر أمير سات إلى البنفسجي مع الحفاظ على الشعار والكتابة الأصلية.
- إزالة بطاقة إعدادات القناة من اللوحة الجانبية؛ تبقى المعاينة في هذه المنطقة، وفتح الإعدادات يتم من صف القناة في نافذة مستقلة.
- إضافة رموز مرئية للأزرار مع الحفاظ على مظهر الأزرار البارز والألوان البنفسجية والسوداء.
- حجم الفتح الافتراضي 1180x660، والحد الأدنى 1000x600 مع السماح بتغيير الحجم. يجب اختبار وضوح العناصر على شاشة 1366x768 في Windows.
- تقليل عرض أعمدة جدول القنوات لتناسب مساحة النافذة.
- تم فحص صياغة Python وتشغيل الواجهة كتجربة إقلاع قصيرة داخل بيئة Linux افتراضية. لم يتم بناء EXE على Windows، ولم يتم اختبار بث UDP أو VLC أو NVENC على جهاز فعلي.
- ملف البناء يثبت مكتبات تشكيل العربية تلقائياً. يجب تشغيل GitHub Actions على Windows x64 لإنشاء حزمة EXE.


تحديث v20 - اختيار بطاقة الرسومات:
- يكتشف البرنامج أسماء بطاقات العرض المثبتة في ويندوز عبر WMI.
- يعرض بطاقات NVIDIA وIntel وAMD في إعدادات كل قناة.
- يختار المشفر المناسب حسب دعم نسخة FFmpeg: NVENC أو QSV أو AMF.
- مع بطاقات NVIDIA يمرر رقم البطاقة إلى NVENC لاختيار البطاقة المحددة.
- إذا لم يدعم FFmpeg الترميز المطلوب للبطاقة المحددة، يستخدم البرنامج المعالج المركزي بدل فشل تشغيل القناة.
- وضع النسخ الأصلي (copy) لا يستخدم كرت الشاشة لأنه لا يعيد ترميز الفيديو.


تحديث v21 - إعادة اكتشاف بطاقات الرسومات:
- إضافة زر «إعادة اكتشاف كروت الشاشة» داخل إعدادات القناة لتحديث قائمة البطاقات بعد تثبيت/تغيير الكارت أو تعريفه دون الحاجة لإعادة تشغيل البرنامج.
- يعرض البرنامج عدد البطاقات المكتشفة وعدد البطاقات التي يعلن إصدار FFmpeg الحالي دعم ترميز H.264 لها.
- يحتفظ بالبطاقة المختارة إذا ظلت موجودة بعد إعادة الفحص، وإلا يعيد الاختيار إلى الوضع التلقائي.
- يظل اختيار المعالج أو بطاقة الرسومات لكل قناة مستقلاً.
- الفحص البرمجي لصياغة Python ناجح. لم يمكن اختبار تعداد WMI أو الترميز الفعلي لبطاقات NVIDIA/Intel/AMD دون تشغيل الملف على جهاز Windows مزود بهذه البطاقات وتعريفاتها ونسخة FFmpeg المناسبة.


تحديث v22 - تحسين واجهة غرفة التحكم العربية
-------------------------------------------
- إعادة ترتيب شريط التحكم ليظهر أسفل العنوان مباشرة وفوق جدول القنوات ومعاينة البث.
- استخدام أزرار بارزة بألوان وظيفية مميزة للتشغيل والإيقاف والإعدادات والمعاينة.
- استكمال ترجمة عناوين التبويبات والأزرار والرسائل المباشرة في صفحات إعدادات القناة.
- ضبط نافذة البرنامج على 1200×680 والحد الأدنى 1100×620، مع بقاء إمكانية تغيير الحجم.
- زيادة وضوح صفوف جدول القنوات وتوسيع نافذة إعدادات القناة.
- الحفاظ على محرك FFmpeg وملفات الإعدادات واختيار بطاقة الرسومات لكل قناة.
- تم فحص صياغة Python وإنشاء الحزمة؛ لم يتم اختبار الواجهة على Windows فعلي أو اختبار بث UDP بعد هذه التغييرات.
