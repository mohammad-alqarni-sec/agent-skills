<div dir="rtl">

# مرشد لابات السايبر

[مهارة وكيل ذكاء اصطناعي](https://agentskills.io) تمشي معك في لابات السايبر وتحديات CTF بتلميحات بسيطة بدل الإجابات، وتخليك على التحليل الساكن بس، وفي الأخير تحفظ الطريقة كجدول مختصر ترجع له في اللاب الجاي.

تشتغل مع أي وكيل يدعم معيار Agent Skills، وعلى أي منصة: TryHackMe وHack The Box وLetsDefend وOffSec وCyberDefenders وINE وغيرها.

<p dir="ltr" align="right"><a href="README.md"><img src="../../.github/images/lang-en-off.svg" height="34" alt="English"></a><img src="../../.github/images/lang-ar-on.svg" height="34" alt="العربية (الحالية)"></p>

</div>

![مرشد واحد لأي لاب سايبر](../../.github/images/cyber-lab-mentor/ar/01-any-platform.png)

<div dir="rtl">

<sub>الصور من غرفة Masquerade في TryHackMe. كل الإجابات والمفاتيح والعناوين والـ Flag مخفية، والحساب اللي يطلع في الصور وهمي. أسماء المنصات وشعاراتها ملك لأصحابها.</sub>

## التثبيت

</div>

```bash
npx skills add mohammad-alqarni-sec/agent-skills --skill cyber-lab-mentor
```

<div dir="rtl">

أو انسخ المستودع، ثم انقل المجلد `skills/cyber-lab-mentor` إلى مجلد المهارات عند الوكيل، مثلاً `~/.agents/skills/cyber-lab-mentor`:

</div>

```bash
git clone https://github.com/mohammad-alqarni-sec/agent-skills
```

<div dir="rtl">

## الاستخدام

شغّل الأمر `/cyber-lab-mentor`، وبعدها قله المنصة واسم اللاب ورقم السؤال اللي واقف عنده ووش جربت. لو نسيت شي، بيسألك عنه.

1. **تلميح برقم السؤال.** كل تلميح عليه رقم، مثلاً *السؤال 4، تلميح 1*. أول تلميح يدلك على الاتجاه بس، ويصير أدق لو للحين واقف.
2. **يرجع للحلول المنشورة.** يقرا الشروحات المنشورة عشان يرتب تلميحاته، بدون ما يعطيك إجاباتها.
3. **يتأكد من شغلك.** ارسل له النص أو الـ Hash أو المفتاح أو الـ Hex اللي طلع لك، ويقولك إذا صح أو وين الغلطة.
4. **ملاحظة في الأخير.** لما تخلص، يكتب لك ملاحظة Markdown فيها خريطة الهجوم، وجدول "إذا شفت هذا، سو هذا"، والنتائج. ولو عندك ملاحظات في Obsidian أو أي مجلد Markdown، يمشي على نفس تنسيقك.

## الأمان

- تحليل ساكن بس. ما يشغّل أي Script أو Payload أو ملف بعد فك التشفير حتى لو طلبت، ويعطيك طريقة ساكنة توصلك لنفس الإجابة.
- ما يعطيك الـ Flag ولا المفاتيح ولا الإجابات إلا إذا طلبت الحل كامل.
- يبدأ بفلاتر عامة تدوّر فيها بنفسك، مب فلاتر توديك للإجابة على طول.

## الخطوات بالصور

</div>

![جيب اسم اللاب ورقم السؤال](../../.github/images/cyber-lab-mentor/ar/02-the-room.png)

![تاخذ تلميح، مب الإجابة](../../.github/images/cyber-lab-mentor/ar/03-ask-for-a-hint.png)

![البحث تسويه أنت بنفسك](../../.github/images/cyber-lab-mentor/ar/04-wireshark.png)

![تعرف شكل النتيجة الصح](../../.github/images/cyber-lab-mentor/ar/05-cyberchef.png)

![ما يشغّل الملف حتى لو طلبت](../../.github/images/cyber-lab-mentor/ar/06-never-run-it.png)

![وفي الأخير ملاحظة تنفعك في اللاب الجاي](../../.github/images/cyber-lab-mentor/ar/07-playbook-note.png)

<div dir="rtl">

## الرخصة

[MIT](LICENSE)

</div>
