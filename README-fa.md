<p align="center"><img src="screens/cover.svg" width="100%" alt="FileDrop · اشتراک موقت فایل"></p>

<p align="center">
  <a href="README-fa.md"><strong>راهنمای فارسی</strong></a>　·　<a href="README.md">English</a>　·　<a href="https://github.com/MohmRzw/FileDrop/releases/tag/v1.0.3">v1.0.3</a>　·　<a href="SECURITY.md">Security</a>
</p>

<p align="center" dir="rtl"><strong>فایل را روی سرور خودت آپلود کن و یک لینک مستقیم با تاریخ انقضا بفرست.</strong><br>
رابط فارسی　·　تا ۵۱۲ مگابایت برای هر فایل　·　از یک ساعت تا هفت روز</p>

<p align="center" dir="rtl"><a href="#نصب">نصب</a>　/　<a href="#اولین-ارسال">اولین ارسال</a>　/　<a href="#مدیریت">مدیریت</a>　/　<a href="#دموی-محلی">دموی محلی</a></p>

<p align="center">
  <a href="https://github.com/MohmRzw/FileDrop/actions/workflows/check.yml"><img alt="Tests" src="https://github.com/MohmRzw/FileDrop/actions/workflows/check.yml/badge.svg?branch=main"></a>
  <a href="Dockerfile"><img alt="Docker" src="https://img.shields.io/badge/Docker-2563EB?logo=docker&amp;logoColor=white"></a>
  <a href="LICENSE"><img alt="Community License" src="https://img.shields.io/badge/License-Community-4338CA"></a>
</p>

<table>
  <tr>
    <th width="50%" align="center">ارسال فایل</th>
    <th width="50%" align="center">لینک یک‌بارمصرف</th>
  </tr>
  <tr>
    <td width="50%"><a href="screens/send.png"><img width="100%" src="screens/send.png" alt="ارسال فایل"></a></td>
    <td width="50%"><a href="screens/link.png"><img width="100%" src="screens/link.png" alt="لینک یک‌بارمصرف"></a></td>
  </tr>
  <tr>
    <th width="50%" align="center">داشبورد مدیر</th>
    <th width="50%" align="center">مدیریت فایل‌ها</th>
  </tr>
  <tr>
    <td width="50%"><a href="screens/dash.png"><img width="100%" src="screens/dash.png" alt="داشبورد مدیر"></a></td>
    <td width="50%"><a href="screens/files.png"><img width="100%" src="screens/files.png" alt="مدیریت فایل‌ها"></a></td>
  </tr>
</table>

<div dir="rtl">

[نمای موبایل](screens/upload390.png) · [حالت تاریک](screens/dark.png) · [تغییرات نسخه‌ها](CHANGELOG.md)

## نصب

برای نصب روی Debian یا Ubuntu به systemd، Bash و curl و ترمینال تعاملی نیاز داری. نصاب با تأیید تو پیش‌نیازهای نصب‌نشده از جمله Docker را از طریق APT نصب می‌کند. نصب Docker ممکن است قوانین فایروال را تغییر دهد. در سایر توزیع‌ها Docker Engine، Python 3، tar، ss و flock را از قبل آماده کن. یک IPv4 عمومی یا دامنه متصل به سرور لازم است.

> **پورت ۸۰ را قبل از نصب بررسی کن.** برای صدور و تمدید گواهی باید پورت TCP 80 آزاد و از اینترنت در دسترس باشد. حتی اگر پورت HTTPS را تغییر بدهی این شرط پابرجاست. اگر وب‌سرور دیگری روی پورت ۸۰ فعال است، از سرور جداگانه استفاده کن.

[اسکریپت نصب](install.sh) با دسترسی ریشه اجرا می‌شود. ابتدا کد آن را بررسی کن. نصب کامل روی توزیع‌های لینوکس هنوز تأیید نشده، پس بار اول از سرور آزمایشی استفاده کن.

</div>

```bash
curl -fsSL https://raw.githubusercontent.com/MohmRzw/FileDrop/v1.0.3/install.sh | sudo bash
```

<div dir="rtl">

۱. برای هر رمز Enter بزن تا ساخته شود یا حداقل ۱۲ نویسه وارد و تأیید کن. رمز مدیر و آپلود باید متفاوت باشند. قبل از نمایش رمزهای ساخته‌شده ضبط را متوقف کن. اگر نصب نسخهٔ ۱.۰.۲ قبل از ذخیرهٔ هر دو رمز متوقف شده، دستور جدید همان نصب را با تصویر داکر قبلی ادامه می‌دهد.

۲. نشانی IPv4 عمومی یا دامنه را با حروف کوچک انگلیسی وارد کن. پورت پیش‌فرض HTTPS برابر ۴۴۳ است. اگر اشغال است یک پورت آزاد انتخاب کن.

۳. آدرس HTTPS خروجی نصب را باز کن. اگر پورت را عوض کردی، شمارهٔ پورت را هم در آدرس بنویس.

Docker پورت انتخابی را روی همهٔ رابط‌های شبکه منتشر می‌کند. دسترسی از بیرون سرور را بررسی کن.

## اولین ارسال

| مرحله | کاری که انجام می‌دهی |
| --- | --- |
| ارسال | در صفحهٔ اصلی با رمز آپلود وارد شو. یک فایل آزمایشی انتخاب کن و زمان نگهداری را روی یک ساعت بگذار. |
| دریافت | لینک مستقیم را کپی کن و در پنجرهٔ ناشناس مرورگر باز کن. هرکس لینک فعال را داشته باشد می‌تواند فایل را بگیرد. |
| توقف | در مسیر `/admin` تعداد دانلودها را ببین، لینک را متوقف کن و دوباره امتحانش کن. |

پاک‌سازی فایل‌های منقضی هر ۳۰ ثانیه انجام می‌شود. سهمیهٔ کلی فضا و اسکن بدافزار وجود ندارد. رمز آپلود را فقط به افراد مورد اعتماد بده.

<details>
<summary><strong>چطور لینک یک‌بارمصرف بسازم؟</strong></summary>

در تنظیمات دسترسی، تعداد دانلود را روی ۱ بگذار. اگر برای فایل رمز گذاشتی، آن را جدا از لینک بفرست. بعد از اولین دانلود، درخواست بعدی با خطای ۴۰۴ روبه‌رو می‌شود. برای تست، از یک فایل نمونه استفاده کن تا لینک اصلی مصرف نشود.

</details>

## مدیریت

برای باز کردن منو روی سرور دستور زیر را اجرا کن. اجرای دوبارهٔ نصب‌کننده هم همین منو را باز می‌کند.

</div>

```bash
sudo filedrop
```

<div dir="rtl">

| گزینه | کاربرد |
| --- | --- |
| ۱ و ۲ | تغییر آدرس یا پورت و بازنشانی رمزها. پس از تغییر میزبان لینک‌ها را دوباره کپی کن. |
| ۳، ۵ و ۸ | وضعیت سرویس، بررسی تمدید گواهی و مشاهدهٔ گزارش‌ها |
| ۹ و ۱۰ | پشتیبان‌گیری در حالت توقف و بازیابی اطلاعات |

**پشتیبان گزینهٔ ۹ شامل فایل‌ها و اطلاعات ورود است.** گواهی‌ها را جداگانه ذخیره کن و یک نسخهٔ محافظت‌شده خارج از سرور نگه دار.

<details>
<summary>تمدید گواهی، مسیر داده‌ها و رفع خطای نصب</summary>

گواهی IP شش‌روزه است. تایمر هر شش ساعت تمدید را بررسی می‌کند. تمدید موفق با راه‌اندازی مجدد کانتینر همراه است و انتقال جاری و نشست‌ها قطع می‌شوند. وضعیت را با `journalctl -u filedrop-renew.service` بررسی کنید.

- فایل‌ها، هش رمزها و SQLite در /opt/filedrop/data و کلیدها در /opt/filedrop/acme و /opt/filedrop/tls هستند. این مسیرها را منتشر نکنید. پیش از تغییرات مهم در زمان توقف کانتینر از آن‌ها نسخه پشتیبان بگیرید.
- اگر صدور اولیه شکست خورد، پس از رفع مشکل گزینه ۱ منو را اجرا کنید. اگر ساخت تصویر قبل از ایجاد منو متوقف شد مسیر /opt/filedrop را بررسی و پیش از نصب مجدد به مسیر پشتیبان منتقل کنید.

</details>

## دموی محلی

روی سیستم شخصی، در پوشهٔ پروژه و در محیط مجازی Python 3.12 این دو دستور را اجرا کن.

</div>

```bash
python -m pip install -r requirements.txt
python demo.py
```

<div dir="rtl">

[پنل آزمایشی](http://127.0.0.1:5179/admin) را با رمز `Preview-2026!` باز کن. داده‌ها موقت‌اند. این نسخهٔ آزمایشی را در اینترنت منتشر نکن.

<details>
<summary>توسعه و آزمایش مرورگر</summary>

Python 3.12 و Flask 3.1 لازم است. با python app.py رمزها را مقداردهی کنید. برای اجرا از HTTPS و یک worker مانند Dockerfile استفاده کنید. تست مرورگر با python test_flow.py در محیط موقت با Flask و Playwright و Chromium اجرا می‌شود. گردش‌کار GitHub ساخت تصویر و نحو Bash را هم بررسی می‌کند. صدور و تمدید واقعی را پیش از استفاده عمومی روی یک VPS آزمایشی بررسی کنید.

</details>

فونت Vazirmatn با مجوز [OFL](static/OFL.txt) ارائه می‌شود.

## مجوز استفاده

از نسخهٔ ۱.۰.۱ سورس پروژه با [مجوز اختصاصی FileDrop Community License v1.0](LICENSE) در دسترس است. نصب شخصی غیرتجاری، تغییرات شخصی، فورک در GitHub و ارسال Pull Request مجاز است. نام سازنده، اعتبار پنل مدیریت و متن مجوز باید حفظ شوند. تغییر نام نمایشی سرویس شخصی با حفظ این موارد مجاز است.

انتشار مستقل کد یا نسخهٔ تغییرنام‌یافته، فروش و ارائهٔ خدمات تجاری به [اجازهٔ کتبی قبلی](https://t.me/mohmrzw) نیاز دارد. این خلاصه است و متن انگلیسی مجوز ملاک است.

[نسخهٔ ۱.۰.۰](https://github.com/MohmRzw/FileDrop/blob/v1.0.0/LICENSE) همچنان تحت MIT است. این تغییر حقوق قبلی نسبت به آن کد را محدود نمی‌کند. فونت‌ها و سایر اجزای شخص ثالث مجوز خودشان را دارند.

</div>

---

**[MohmRzw](https://github.com/MohmRzw)**　·　[YouTube](https://www.youtube.com/@Mohmrzw)　·　[Telegram](https://t.me/mohmrzw)　·　[Instagram](https://instagram.com/mohmrzw)
