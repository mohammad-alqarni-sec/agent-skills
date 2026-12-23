<div dir="rtl">

# فحص اختراق ويندوز

[مهارة وكيل ذكاء اصطناعي](https://agentskills.io) تفحص جهاز ويندوز البطيء أو المشكوك فيه وتدوّر على البرامج الخبيثة وأي Backdoor أو RAT، وما تشيل شيء إلا بعد موافقتك، وتثبت إنه انشال، وتكتب تقرير حادثة.

تشتغل مع أي وكيل يدعم معيار Agent Skills ويقدر يشغّل PowerShell على ويندوز 10 أو 11.

<p dir="ltr" align="right"><a href="README.md"><img src="../../.github/images/lang-en-off.svg" height="34" alt="English"></a><img src="../../.github/images/lang-ar-on.svg" height="34" alt="العربية (الحالية)"></p>

</div>

![الوكيل ينطلب منه يشغّل المهارة على جهاز بطيء](../../.github/images/windows-incident-triage/ar/01-request.png)

<div dir="rtl">

<sub>كل الصور من محاكاة في بيئة تجريبية: Backdoor وهمي وغير ضار انزرع على جهاز تجربة وانشال بعدها. ما استُخدم أي برنامج خبيث حقيقي.</sub>

## التثبيت

</div>

```bash
npx skills add mohammad-alqarni-sec/agent-skills --skill windows-incident-triage
```

<div dir="rtl">

أو انسخ المستودع، ثم انقل المجلد `skills/windows-incident-triage` إلى مجلد المهارات عند الوكيل، مثلاً `~/.agents/skills/windows-incident-triage`:

</div>

```bash
git clone https://github.com/mohammad-alqarni-sec/agent-skills
```

<div dir="rtl">

## الاستخدام

شغّل الأمر `/windows-incident-triage` أو اوصف المشكلة بكلامك، مثلاً *"جهازي بطيء والمروحة ما توقف، افحصه لو فيه Backdoor"*. الوكيل يمشي على أربع مراحل:

1. **البحث بأوامر قراءة فقط.** العمليات وأوامر تشغيلها، والمنافذ المفتوحة والاتصالات، والمهام المجدولة، والخدمات، ومفاتيح Run، ومجلدات بدء التشغيل، واستثناءات Defender، والحسابات المحلية، والملفات المتبقية. الملفات المشبوهة يقراها كنص وما يشغّلها أبداً.
2. **الشرح والإزالة.** يقسم كل شيء لقاه إلى تهديد مؤكد أو مشبوه أو سليم، ويشرح كل واحد بكلام بسيط، ويستأذنك قبل ما يوقف أو يحذف أو يشيل أي شيء. بعدها يفحص من جديد ويثبت إن كل عنصر انشال.
3. **التحصين.** ينبهك على الثغرات اللي لقاها، مثل استثناءات Defender الواسعة أو الحماية الفورية المطفية، ويفرّق بين البرامج الزايدة والتهديدات الحقيقية.
4. **التقرير.** تقرير حادثة رسمي فيه ملخص، وتسلسل زمني، والسبب، والمؤشرات، والأثر، والإجراءات، وأدلة التحقق، وخطوات الوقاية، ويتحفظ في مجلد عملك.

## الأمان

- يبدأ بأوامر قراءة فقط.
- يستأذن قبل ما يوقف عملية، أو يحذف ملف، أو يشيل مهمة أو خدمة أو مفتاح Run أو استثناء في Defender.
- ما يطفي الحماية الفورية في Microsoft Defender أبداً.
- ما يشغّل ملفات مجهولة ولا سكربتات تنظيف من النت.
- يفحص من جديد بعد كل إزالة بدل ما يفترض إنها نجحت.

## الخطوات بالصور

الوكيل يشتغل عن طريق PowerShell، وTask Manager وRegistry Editor يعرضون نفس الأدلة مثل ما بتشوفها أنت بنفسك.

</div>

![Task Manager وPowerShell يعرضون العملية المخفية والمنفذ المفتوح](../../.github/images/windows-incident-triage/ar/02-discovery.png)

![Registry Editor وPowerShell يعرضون عناصر البقاء في النظام واستثناء Defender](../../.github/images/windows-incident-triage/ar/03-persistence.png)

![الوكيل يعرض اللي بيشيله ويطلب الموافقة](../../.github/images/windows-incident-triage/ar/04-approval.png)

![Task Manager رجع طبيعي وفحوصات PowerShell طلعت فاضية](../../.github/images/windows-incident-triage/ar/05-verify.png)

![تقرير الحادثة جاهز جنب المحادثة](../../.github/images/windows-incident-triage/ar/06-report.png)

<div dir="rtl">

## الرخصة

[MIT](LICENSE)

</div>
