[English](README.md) · [Türkçe](README.tr.md) · [Deutsch](README.de.md) · [العربية](README.ar.md) · [Kurmancî](README.ku.md) · [Español](README.es.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

# NextSupport


NextSupport هي وحدة الدعم الحالية في NextLife وتستخدم Java 25 LTS / Spring Boot 4.2 وAngular 22 / NextDesign. تمت إزالة خدمة Python وقاعدة بيانات التذاكر وعامل الإشعارات.

افتح /nextsupport?help=new. تختار روابط التذييل الوحدة الحالية تلقائيًا. يجيب وكيل NextAI الحالي support-ai اعتمادًا على الأدلة المعتمدة والمصرح بها مع ذكر المصادر. يوضح نقص الأدلة وتظل الأدلة قابلة للقراءة عند تعطل النموذج.

أُوقف نظام التذاكر السابق بموافقة المالك. تعيد مسارات API القديمة الحالة 410 Gone بعد التحقق من الصلاحيات. لا توجد تبعية تشغيلية لـ PostgreSQL أو تخزين للمحادثات، وتبقى النسخ الاحتياطية غير المتصلة محفوظة.

[Build and API](README.md)
