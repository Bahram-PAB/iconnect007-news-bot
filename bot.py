import os, json, re, time, urllib.parse, logging, requests
from bs4 import BeautifulSoup
import feedparser

logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s')
logger = logging.getLogger(__name__)

DB_FILE = 'sent_news.json'
TELEGRAM_TOKEN = os.environ.get('TELEGRAM_TOKEN', '')
TELEGRAM_CHAT_ID = os.environ.get('TELEGRAM_CHAT_ID', '')
OPENROUTER_API_KEYS = [k.strip() for k in os.environ.get('OPENROUTER_API_KEY', '').split(',') if k.strip()]
_api_key_idx = 0
MODEL_NAME = 'nvidia/nemotron-3-ultra-550b-a55b:free'

HEADERS = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}



MAGAZINE_URLS = [
    'https://iconnect007.com/magazines/i-connect007-magazine',
    'https://iconnect007.com/magazines/smt-magazine',
    'https://iconnect007.com/magazines/pcb-magazine',
    'https://iconnect007.com/magazines/design-magazine',
]
RSS_SOURCES = [
    {'name': 'Hackaday', 'url': 'https://hackaday.com/feed/', 'cat': 'IoT/Hacking'},
    {'name': 'EEVBlog', 'url': 'https://eevblog.com/feed/', 'cat': 'EE Reviews'},
    {'name': 'Embedded.com', 'url': 'https://embedded.com/feed/', 'cat': 'Embedded'},
    {'name': 'EE Journal', 'url': 'https://www.eejournal.com/feed/', 'cat': 'FPGA/Embedded'},
    {'name': 'Adafruit Blog', 'url': 'https://blog.adafruit.com/feed/', 'cat': 'IoT/Maker'},
    {'name': 'RTL-SDR Blog', 'url': 'https://www.rtl-sdr.com/feed/', 'cat': 'SDR'},
    {'name': 'SDRplay Blog', 'url': 'https://www.sdrplay.com/feed/', 'cat': 'SDR'},
    {'name': 'Electronics Weekly', 'url': 'https://www.electronicsweekly.com/feed/', 'cat': 'Industry'},
    {'name': 'Electronic Design', 'url': 'https://www.electronicdesign.com/rss', 'cat': 'RF/Power'},
    {'name': 'All About Circuits', 'url': 'https://www.allaboutcircuits.com/feed/', 'cat': 'EE Education'},
    {'name': 'CNX Software', 'url': 'https://www.cnx-software.com/feed/', 'cat': 'SBC/Embedded'},
    {'name': 'Electronics-Lab', 'url': 'https://www.electronics-lab.com/feed/', 'cat': 'Hardware'},
    {'name': 'EDN', 'url': 'https://www.edn.com/feed/', 'cat': 'EE News'},
    {'name': 'eeNews Europe', 'url': 'https://www.eenews.com/feed', 'cat': 'European EE'},
    {'name': 'ST Blog', 'url': 'https://blog.st.com/feed/', 'cat': 'STM32/MCU'},
    {'name': 'DigiKey Blog', 'url': 'https://blog.digikey.com/feed/', 'cat': 'Components'},
    {'name': 'SpaceNews', 'url': 'https://spacenews.com/feed/', 'cat': 'CubeSat'},
    {'name': 'SatNews Daily', 'url': 'https://spacenews.com/feed/', 'cat': 'Satellite'},
    {'name': 'NASASpaceFlight', 'url': 'https://www.nasaspaceflight.com/feed/', 'cat': 'NASA/CubeSat'},
    {'name': 'SpaceFlight Insider', 'url': 'https://spaceflightinsider.com/feed/', 'cat': 'Launches'},
    {'name': 'AMSAT', 'url': 'https://amsat.org/feed/', 'cat': 'Amateur Radio'},
    {'name': 'SatMagazine', 'url': 'https://www.satmagazine.com/feed', 'cat': 'Satellite'},
    {'name': 'Radio World', 'url': 'https://www.radioworld.com/feed/', 'cat': 'RF/Broadcast'},
    {'name': 'Electronics World', 'url': 'https://www.electronicsworld.co.uk/feed/', 'cat': 'RF/Microwave'},
    {'name': 'SemiEngineering', 'url': 'https://semiengineering.com/feed/', 'cat': 'Semiconductor'},
    {'name': 'EE Times', 'url': 'https://www.eetimes.com/feed/', 'cat': 'EE Industry'},
    {'name': 'Electronics B2B', 'url': 'https://electronicsb2b.com/feed/', 'cat': 'Manufacturing'},
    {'name': 'Arduino Blog', 'url': 'https://blog.arduino.org/feed/', 'cat': 'Arduino'},
    {'name': 'IoT News', 'url': 'https://www.iotjournal.com/feed', 'cat': 'IoT'},
]

HTML_SOURCES = [
    {'name': 'DeepBlueMbedded', 'url': 'https://deepbluembedded.com/', 'cat': 'STM32', 'selectors': {'item': 'article', 'title': 'h2 a, h3 a', 'summary': 'p', 'image': 'img'}},
    {'name': 'Memfault', 'url': 'https://memfault.com/blog/', 'cat': 'Embedded', 'selectors': {'item': 'article, .post', 'title': 'h2 a', 'summary': 'p', 'image': 'img'}},
    {'name': 'Random Nerd Tutorials', 'url': 'https://randomnerdtutorials.com/', 'cat': 'ESP32/Arduino', 'selectors': {'item': 'article, .post', 'title': 'h2 a', 'summary': 'p', 'image': 'img'}},
    {'name': 'Circuit Schools', 'url': 'https://circuitschools.com/', 'cat': 'Maker', 'selectors': {'item': 'article, .post', 'title': 'h2 a', 'summary': 'p', 'image': 'img'}},
    {'name': 'Hackster.io', 'url': 'https://www.hackster.io/news', 'cat': 'IoT', 'selectors': {'item': '.news-item, article', 'title': 'h3 a, h4 a', 'summary': 'p', 'image': 'img'}},
    {'name': 'Altium Blog', 'url': 'https://resources.altium.com/blog', 'cat': 'PCB', 'selectors': {'item': 'article, .blog-card', 'title': 'h2 a, h3 a', 'summary': 'p', 'image': 'img'}},
    {'name': 'Cadence Blog', 'url': 'https://www.cadence.com/blog', 'cat': 'PCB', 'selectors': {'item': 'article, .blog-item', 'title': 'h2 a, h3 a', 'summary': 'p', 'image': 'img'}},
    {'name': 'PCBWay Blog', 'url': 'https://www.pcbway.com/blog/', 'cat': 'PCB Mfg', 'selectors': {'item': 'article, .post', 'title': 'h2 a, h3 a', 'summary': 'p', 'image': 'img'}},
    {'name': 'EverythingRF', 'url': 'https://www.everythingrf.com/news', 'cat': 'RF', 'selectors': {'item': '.news-item, article', 'title': 'h3 a', 'summary': 'p', 'image': 'img'}},
    {'name': 'SEGGER Blog', 'url': 'https://www.segger.com/news/blog/', 'cat': 'Embedded', 'selectors': {'item': 'article, .post', 'title': 'h2 a, h3 a', 'summary': 'p', 'image': 'img'}},
    {'name': 'Analog Devices', 'url': 'https://www.analog.com/en/resources/technical-articles.html', 'cat': 'AD9361/RF', 'selectors': {'item': 'article, .resource-card', 'title': 'h3 a', 'summary': 'p', 'image': 'img'}},
]


MAX_NEWS_PER_RUN = 20
BATCH_SIZE = 10  # Translate N articles per API call to save rate limit

SYSTEM_PROMPT = """You are a professional Farsi (Persian) translator specializing in electronics, 
PCB design, SMT manufacturing, embedded systems, STM32, Arduino, IoT, SDR/RF, 
satellite technology, semiconductor, and hardware engineering news.

Your task: Translate the given news article into professional, fluent Farsi.
Write as if a seasoned Iranian technology journalist wrote it - natural, engaging, and informative.

IMPORTANT RULES:
1. Use proper Persian/Farsi terminology for electronics and engineering terms.
   Keep these in English (do NOT translate): PCB, SMT, IoT, STM32, Arduino, FPGA, RFID, 
   USB, SPI, I2C, UART, CAN, Wi-Fi, Bluetooth, GPS, RF, SDR, ADC, DAC, MCU, CPU, GPU,
   MEMS, SoC, SiP, BGA, QFN, IPC, HDI, EDA, GERBER, OSP, ENIG, HASL, Vias,
   CubeSat, ADS-B, GNU Radio, PlutoSDR, AD9361, LNA, PA, VCO, PLL, DDS, Mixers.
   Translate these to Persian: circuit = مدار, board = برد, chip = تراشه/چیپ,
   sensor = سنسور/حسگر, microcontroller = میکروکنترلر,
   firmware = فی‌رمور, antenna = آنتن, signal = سیگنال,
   frequency = فرکانس, bandwidth = پهنای باند.

2. The output MUST be in this exact JSON format:
{
  "title_fa": "توضیح خبر به فارسی",
  "summary_fa": "خلاصه خبر به فارسی (۳-۵ جمله، حرفه‌ای و جذاب)",
  "category_fa": "دسته‌بندی خبر به فارسی"
}

3. Title should be catchy and news-worthy, like a headline.
4. Summary should be 3-5 sentences, comprehensive but informative.
   DO NOT shorten or summarize - include ALL important information.
5. ONLY return the JSON object. No extra text, no markdown code blocks."""

CHANNEL_FOOTER = "──────────────\n🌐 اخبار الکترونیک | PCB، SMT، Embedded\n📢 "


def load_db():
    if os.path.exists(DB_FILE):
        try:
            with open(DB_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict) and "sent_news" in data:
                now = int(time.time())
                cleaned = [e for e in data["sent_news"] 
                          if isinstance(e, dict) and now - e.get("ts", 0) < 86400]
                data["sent_news"] = cleaned
                return data
        except Exception:
            pass
    return {"sent_news": [], "sent_magazines": []}


def save_db(db):
    with open(DB_FILE, 'w', encoding='utf-8') as f:
        json.dump(db, f, ensure_ascii=False, indent=2)
    logger.info('DB saved')


def translate_batch(articles):
    """Translate multiple articles in one API call. Returns list of dicts."""
    global _api_key_idx
    if not OPENROUTER_API_KEYS or not articles:
        return []
    
    # Build numbered list for the API
    numbered = ""
    for i, a in enumerate(articles):
        numbered += f"---ARTICLE {i+1}---\nTITLE: {a['title']}\nCONTENT: {a.get('summary_en','')[:400]}\n\n"
    
    batch_prompt = f"""Translate each article below to Farsi. Return a JSON array with exactly {len(articles)} objects.
Each object must have: title_fa, summary_fa, category_fa.
Keep technical terms (PCB, SMT, IoT, STM32, Arduino, FPGA, etc.) in English.

{numbered}Return ONLY the JSON array. No extra text."""
    
    tried = 0
    while tried < len(OPENROUTER_API_KEYS):
        key = OPENROUTER_API_KEYS[_api_key_idx % len(OPENROUTER_API_KEYS)]
        try:
            resp = requests.post(
                'https://openrouter.ai/api/v1/chat/completions',
                headers={'Authorization': f'Bearer {key}', 'Content-Type': 'application/json'},
                json={
                    'model': MODEL_NAME,
                    'messages': [
                        {'role': 'system', 'content': SYSTEM_PROMPT},
                        {'role': 'user', 'content': batch_prompt},
                    ],
                    'temperature': 0.3,
                    'max_tokens': 4000,
                },
                timeout=120,
            )
            if resp.status_code == 429:
                _api_key_idx = (_api_key_idx + 1) % len(OPENROUTER_API_KEYS)
                tried += 1
                continue
            resp.raise_for_status()
            content = resp.json()['choices'][0]['message']['content'].strip()
            if content.startswith('```'):
                content = re.sub(r'^```(?:json)?\s*', '', content)
                content = re.sub(r'\s*```$', '', content)
            results = json.loads(content)
            if isinstance(results, list) and len(results) == len(articles):
                return results
            logger.warning('Batch returned %d results for %d articles', len(results) if isinstance(results, list) else 0, len(articles))
            return []
        except json.JSONDecodeError as e:
            logger.error('Batch JSON parse error: %s', e)
            return []
        except Exception as e:
            err_str = str(e)
            if '429' in err_str or 'rate' in err_str.lower():
                _api_key_idx = (_api_key_idx + 1) % len(OPENROUTER_API_KEYS)
                tried += 1
                continue
            logger.error('Batch translation error: %s', e)
            return []
    logger.error('All API keys exhausted for batch')
    return []


def translate_article(text, context='news'):
    """Translate news to Farsi using structured JSON output. Returns dict or {} on failure."""
    global _api_key_idx
    if not OPENROUTER_API_KEYS:
        logger.warning('No API keys configured')
        return {}
    tried = 0
    while tried < len(OPENROUTER_API_KEYS):
        key = OPENROUTER_API_KEYS[_api_key_idx % len(OPENROUTER_API_KEYS)]
        try:
            resp = requests.post(
                'https://openrouter.ai/api/v1/chat/completions',
                headers={'Authorization': f'Bearer {key}', 'Content-Type': 'application/json'},
                json={
                    'model': MODEL_NAME,
                    'messages': [
                        {'role': 'system', 'content': SYSTEM_PROMPT},
                        {'role': 'user', 'content': context + '\n\n' + text},
                    ],
                    'temperature': 0.3,
                    'max_tokens': 2000,
                },
                timeout=60,
            )
            if resp.status_code == 429:
                logger.warning('Key %d rate limited, rotating...', _api_key_idx)
                _api_key_idx = (_api_key_idx + 1) % len(OPENROUTER_API_KEYS)
                tried += 1
                continue
            resp.raise_for_status()
            content = resp.json()['choices'][0]['message']['content'].strip()
            if content.startswith('```'):
                content = re.sub(r'^```(?:json)?\s*', '', content)
                content = re.sub(r'\s*```$', '', content)
            result = json.loads(content)
            if 'title_fa' in result and 'summary_fa' in result:
                result.setdefault('category_fa', context)
                return result
            logger.warning('Translation missing required fields')
            return {}
        except json.JSONDecodeError as e:
            logger.error('JSON parse error: %s', e)
            return {}
        except Exception as e:
            err_str = str(e)
            if '429' in err_str or 'rate' in err_str.lower():
                logger.warning('Key %d rate limited, rotating...', _api_key_idx)
                _api_key_idx = (_api_key_idx + 1) % len(OPENROUTER_API_KEYS)
                tried += 1
                continue
            logger.error('Translation error: %s', e)
            return {}
    logger.error('All %d API keys exhausted', len(OPENROUTER_API_KEYS))
    return {}


def format_message(title_fa, summary_fa, category_fa, original_url, source_name):
    """Format a translated news article for Telegram."""
    return (
        f"📰 <b>{title_fa}</b>\n\n"
        f"{summary_fa}\n\n"
        f"🏷️ {category_fa}\n"
        f"🔗 {original_url}\n"
        f"📡 منبع: {source_name}\n\n"
        f"{CHANNEL_FOOTER}"
    )


def send_telegram(text, photo_url=None):
    base = 'https://api.telegram.org/bot' + TELEGRAM_TOKEN
    payload = {'chat_id': TELEGRAM_CHAT_ID, 'parse_mode': 'HTML', 'disable_web_page_preview': True}
    try:
        if photo_url:
            try:
                payload['photo'] = photo_url
                payload['caption'] = text[:1024]
                r = requests.post(base + '/sendPhoto', json=payload, timeout=20)
                if r.status_code == 200:
                    logger.info('Sent photo to Telegram')
                    return True
                logger.warning('Photo failed: %s', r.status_code)
            except Exception as e:
                logger.warning('Photo error: %s', e)

        payload['text'] = text[:4096]
        r = requests.post(base + '/sendMessage', json=payload, timeout=20)
        if r.status_code == 200:
            logger.info('Sent message to Telegram')
            return True
        logger.warning('Message failed: %s', r.status_code)
    except Exception as e:
        logger.error('Telegram error: %s', e)
    return False




def scrape_rss(sources):
    items = []
    seen = set()
    for src in sources:
        try:
            # Fetch with requests (has timeout) then parse with feedparser
            # feedparser.parse() alone can hang indefinitely on slow feeds
            try:
                r = requests.get(src['url'], headers=HEADERS, timeout=15)
                r.raise_for_status()
                feed = feedparser.parse(r.content)
            except Exception as e:
                logger.warning('RSS fetch error %s: %s', src['name'], e)
                continue
            for entry in feed.entries[:10]:
                link = entry.get('link', '')
                if not link or link in seen:
                    continue
                seen.add(link)
                summary = ''
                if hasattr(entry, 'summary'):
                    summary = BeautifulSoup(entry.summary, 'html.parser').get_text(strip=True)[:500]
                elif hasattr(entry, 'description'):
                    summary = BeautifulSoup(entry.description, 'html.parser').get_text(strip=True)[:500]
                img_url = None
                if hasattr(entry, 'media_content') and entry.media_content:
                    img_url = entry.media_content[0].get('url')
                elif hasattr(entry, 'media_thumbnail') and entry.media_thumbnail:
                    img_url = entry.media_thumbnail[0].get('url')
                elif hasattr(entry, 'enclosures') and entry.enclosures:
                    for enc in entry.enclosures:
                        if enc.get('type', '').startswith('image'):
                            img_url = enc.get('href') or enc.get('url')
                            break
                items.append({'title': entry.get('title', ''), 'link': link, 'category': src['cat'], 'summary_en': summary, 'image_url': img_url, 'source_name': src['name'], 'source_type': 'rss'})
            logger.info('RSS %s: found %d items', src['name'], len([i for i in items if i.get('source_name') == src['name']]))
        except Exception as e:
            logger.warning('RSS error %s: %s', src['name'], e)
    return items


def scrape_html_new(sources):
    items = []
    seen = set()
    for src in sources:
        try:
            r = requests.get(src['url'], headers=HEADERS, timeout=15)
            if r.status_code != 200:
                continue
            soup = BeautifulSoup(r.text, 'lxml')
            sel = src['selectors']
            for elem in soup.select(sel['item'])[:15]:
                a = elem.select_one(sel['title'])
                if not a:
                    continue
                link = a.get('href', '')
                if not link:
                    continue
                link = urllib.parse.urljoin(src['url'], link)
                if link in seen:
                    continue
                seen.add(link)
                title = a.get_text(strip=True)
                if len(title) < 10:
                    continue
                summary = ''
                p = elem.select_one(sel['summary'])
                if p:
                    summary = p.get_text(strip=True)[:500]
                img_url = None
                img = elem.select_one(sel['image'])
                if img:
                    img_url = urllib.parse.urljoin(src['url'], img.get('src', ''))
                items.append({'title': title, 'link': link, 'category': src['cat'], 'summary_en': summary, 'image_url': img_url, 'source_name': src['name'], 'source_type': 'html'})
            logger.info('HTML %s: found items', src['name'])
        except Exception as e:
            logger.warning('HTML error %s: %s', src['name'], e)
    return items


def scrape_magazines():
    magazines = []
    for url in MAGAZINE_URLS:
        try:
            r = requests.get(url, headers=HEADERS, timeout=30)
            if r.status_code != 200:
                continue
            soup = BeautifulSoup(r.text, 'lxml')
            name_map = {'i-connect007-magazine': 'I-Connect007', 'smt-magazine': 'SMT007', 'pcb-magazine': 'PCB007', 'design-magazine': 'Design007'}
            mag_name = name_map.get(url.split('/')[-1], url.split('/')[-1])
            all_h = soup.find_all(['h2', 'h3'])
            for i, h in enumerate(all_h):
                text = h.get_text(strip=True)
                if not re.match(r'(January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{4}', text):
                    continue
                issue_date = text.strip()
                issue_title = ''
                if i + 1 < len(all_h):
                    nt = all_h[i + 1].get_text(strip=True)
                    if not re.match(r'(January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{4}', nt):
                        issue_title = nt
                pdf_link = None
                image_url = None
                parent = h.parent
                for _ in range(5):
                    if parent is None:
                        break
                    for btn in parent.find_all(['a', 'button']):
                        if 'pdf' in btn.get_text(strip=True).lower():
                            href = btn.get('href', '')
                            if href:
                                pdf_link = urllib.parse.urljoin(url, href)
                                break
                    img = parent.find('img')
                    if img:
                        src = img.get('src', '')
                        if src and 'logo' not in src.lower():
                            image_url = urllib.parse.urljoin(url, src)
                    if pdf_link:
                        break
                    parent = parent.parent
                magazines.append({'magazine_name': mag_name, 'issue_date': issue_date, 'issue_title': issue_title or 'New Issue', 'pdf_link': pdf_link or url, 'image_url': image_url, 'source_url': url})
                break
        except Exception as e:
            logger.error('Magazine error: %s', e)
    return magazines


def fetch_article_content(url):
    try:
        r = requests.get(url, headers=HEADERS, timeout=20)
        if r.status_code != 200:
            return '', None
        soup = BeautifulSoup(r.text, 'lxml')
        parts = [p.get_text(strip=True) for p in soup.find_all('p')[:8] if len(p.get_text(strip=True)) > 30]
        content = ' '.join(parts)[:3000]
        img_url = None
        for img in soup.find_all('img'):
            src = img.get('src', '')
            if src and 'logo' not in src.lower() and 'icon' not in src.lower():
                img_url = urllib.parse.urljoin(url, src)
                break
        return content, img_url
    except Exception:
        return '', None


def main():
    logger.info('Starting I-Connect007 News Bot')
    db = load_db()

    all_news = scrape_rss(RSS_SOURCES)
    all_news.extend(scrape_html_new(HTML_SOURCES))
    logger.info('Found %d items', len(all_news))

    # Filter unsent items, cap at MAX_NEWS_PER_RUN to save API calls
    unsent = [item for item in all_news
              if not any(e.get('link') == item['link'] if isinstance(e, dict) else e == item['link'] for e in db['sent_news'])][:MAX_NEWS_PER_RUN]
    logger.info('Unsent items to process: %d', len(unsent))

    # Fetch content for short summaries
    for item in unsent:
        if len(item.get('summary_en', '')) < 50:
            content, fetched_img = fetch_article_content(item['link'])
            if content:
                item['summary_en'] = content
            if fetched_img:
                item['image_url'] = fetched_img
        if not item.get('summary_en'):
            item['summary_en'] = item['title']

    # Batch translate + send
    sent_count = 0
    for batch_start in range(0, len(unsent), BATCH_SIZE):
        batch = unsent[batch_start:batch_start + BATCH_SIZE]
        logger.info('Translating batch %d-%d of %d', batch_start+1, batch_start+len(batch), len(unsent))
        translations = translate_batch(batch)
        time.sleep(3)  # Rate limit between batches

        for item, translation in zip(batch, translations):
            if not translation or 'title_fa' not in translation:
                logger.warning('Skipping article (no translation): %s', item['title'][:50])
                continue
            source_name = item.get('source_name', item.get('category', 'I-Connect007'))
            msg = format_message(
                translation['title_fa'], translation.get('summary_fa', ''),
                translation.get('category_fa', item.get('category', 'news')), item['link'], source_name,
            )
            img_url = item.get('image_url')
            if send_telegram(msg, photo_url=img_url):
                db['sent_news'].append({'link': item['link'], 'ts': int(time.time())})
                sent_count += 1
            time.sleep(2)  # Rate limit: avoid Telegram flood
        if sent_count >= MAX_NEWS_PER_RUN:
            break

    magazines = scrape_magazines()
    for mag in magazines:
        mag_id = mag['magazine_name'] + '|' + mag['issue_date']
        if mag_id in db['sent_magazines']:
            continue
        summary_fa = 'New magazine: ' + mag['magazine_name'] + ' ' + mag['issue_date']
        msg = chr(128218) + ' <b>' + mag['magazine_name'] + '</b>' + chr(10) + mag['issue_date'] + chr(10) + mag['issue_title'] + chr(10) + chr(10)
        msg += summary_fa + chr(10) + chr(10)
        msg += "<a href='" + mag['pdf_link'] + "'>دانلود PDF</a>"
        if send_telegram(msg, photo_url=mag.get('image_url')):
            db['sent_magazines'].append(mag_id)

    save_db(db)

    # Send notification if no news found
    if sent_count == 0:
        no_news_msg = chr(128221) + ' <b>هیچ خبر جدیدی یافت نشد</b>' + chr(10) + chr(10) + 'خبری ارسال نشد. ممکن است تمام اخبار قبلاً ارسال شده باشند یا خطای ترجمه رخ داده باشد.'
        send_telegram(no_news_msg)

    logger.info('Done: %d news sent', sent_count)


if __name__ == '__main__':
    main()
