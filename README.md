# 🤖 ربات اخبار الکترونیک I-Connect007

ربات تلگرام خودکاری که اخبار الکترونیک، PCB، SMT و مهندسی سخت‌افزار رو از منابع معتبر جهانی جمع‌آوری، به فارسی ترجمه و روزانه در گروه تلگرام ارسال می‌کنه.

---

## ✨ امکانات

- 📰 **جمع‌آوری خودکار** از ۴۰+ منبع انگلیسی (RSS، HTML scraping، سایت I-Connect007)
- 🔄 **ترجمه حرفه‌ای** اخبار به فارسی با هوش مصنوعی (OpenRouter)
- 📅 **ارسال روزانه** ساعت ۸ صبح به وقت ایران
- 🛡️ **جلوگیری از تکرار** با فیلتر ۲۴ ساعته
- 🗞️ **اطلاع‌رسانی مجله** انتشار شماره جدید مجلات الکترونیک به همراه لینک PDF
- ⚡ **چرخش کلید API** — خودکار سوئیچ بین کلیدهای OpenRouter در صورت محدودیت نرخ

---

## 📡 منابع خبری

### وب‌سایت I-Connect007
| وب‌سایت | دسته‌بندی |
|---------|----------|
| PCB007 | طراحی و ساخت برد |
| SMT007 | تکنولوژی SMT |
| EIN007 | صنعت الکترونیک |
| FLEX007 | بردهای انعطاف‌پذیر |
| MilAero007 | هوافضا و نظامی |
| AEP007 | الکترونیک پیشرفته |

### مجلات الکترونیک
| مجله | لینک |
|------|------|
| I-Connect007 Magazine | magazines/i-connect007-magazine |
| SMT Magazine | magazines/smt-magazine |
| PCB Magazine | magazines/pcb-magazine |
| Design Magazine | magazines/design-magazine |

### RSS Feeds (۲۹ منبع)
Hackaday, EEVBlog, Embedded.com, EE Journal, Adafruit, RTL-SDR, Electronics Weekly, All About Circuits, CNX Software, EDN, SpaceNews, NASASpaceFlight, SemiEngineering, EE Times, Arduino Blog و...

### HTML Scraping (۱۱ منبع)
DeepBlueMbedded, Memfault, Random Nerd Tutorials, Hackster.io, Altium Blog, Cadence Blog, PCBWay, EverythingRF, SEGGER, Analog Devices و...

---

## 🏗️ ساختار پروژه



---

## 🚀 راه‌اندازی

### ۱. تنظیم GitHub Secrets

به مسیر  برو و این متغیرها رو اضافه کن:

| Secret | توضیح |
|--------|-------|
|  | توکن ربات تلگرام |
|  | آیدی گروه تلگرام (مثل ) |
|  | کلید(های) API از [OpenRouter](https://openrouter.ai) |

#### چرخش کلید API
اگه چند کلید داری، با کاما جداشون کن:


### ۲. اجرای خودکار
ورک‌فلو GitHub Actions به صورت خودکار هر روز ساعت **۰۴:۳۰ UTC** (برابر با **۰۸:۰۰ به وقت ایران**) اجرا میشه.

### ۳. اجرای دستی
از صفحه Actions ریپازیتوری روی دکمه **Run workflow** کلیک کن.

---

## ⚙️ تنظیمات

| متغیر | مقدار پیش‌فرض | توضیح |
|--------|--------------|-------|
|  |  | مدل هوش مصنوعی برای ترجمه |
|  |  | حداکثر تعداد اخبار در هر اجرا |
|  |  | فایل دیتابیس اخبار ارسال‌شده |

---

## 📨 فرمت پیام ارسالی



---

## 📋 وابستگی‌ها



---

## 📄 مجوز

MIT License
