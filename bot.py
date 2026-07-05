import os, json, re, urllib.parse, logging, requests
from bs4 import BeautifulSoup
from openai import OpenAI

logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s')
logger = logging.getLogger(__name__)

DB_FILE = 'sent_news.json'
TELEGRAM_TOKEN = os.environ.get('TELEGRAM_TOKEN', '')
TELEGRAM_CHAT_ID = os.environ.get('TELEGRAM_CHAT_ID', '')
OPENROUTER_API_KEY = os.environ.get('OPENROUTER_API_KEY', '')
MODEL_NAME = 'openrouter/free'

HEADERS = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}

LANDING_URLS = [
    ('https://iconnect007.com/landing/pcb', 'PCB007'),
    ('https://iconnect007.com/landing/smt', 'SMT007'),
    ('https://iconnect007.com/landing/ein', 'EIN007'),
    ('https://iconnect007.com/landing/flex', 'FLEX007'),
    ('https://iconnect007.com/landing/milaero', 'MilAero007'),
    ('https://iconnect007.com/landing/aep', 'AEP007'),
]

NEWSLETTER_URLS = [
    'https://www.iconnect007mail.com/nview.php?ide=1',
    'https://www.iconnect007mail.com/nview.php?ide=37',
    'https://www.iconnect007mail.com/nview.php?ide=31',
    'https://www.iconnect007mail.com/nview.php?ide=126',
    'https://www.iconnect007mail.com/nview.php?ide=149',
]

MAGAZINE_URLS = [
    'https://iconnect007.com/magazines/i-connect007-magazine',
    'https://iconnect007.com/magazines/smt-magazine',
    'https://iconnect007.com/magazines/pcb-magazine',
    'https://iconnect007.com/magazines/design-magazine',
]

MAX_NEWS_PER_RUN = 5


def load_db():
    if os.path.exists(DB_FILE):
        try:
            with open(DB_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            pass
    return {'sent_news': [], 'sent_magazines': []}


def save_db(db):
    with open(DB_FILE, 'w', encoding='utf-8') as f:
        json.dump(db, f, ensure_ascii=False, indent=2)
    logger.info('DB saved')


def translate(text, context='news'):
    if not OPENROUTER_API_KEY:
        return text
    try:
        client = OpenAI(base_url='https://openrouter.ai/api/v1', api_key=OPENROUTER_API_KEY)
        r = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {'role': 'system', 'content': 'Just translate to fluent Persian. Keep PCB, SMT, AI, IPC in English.'},
                {'role': 'user', 'content': context + chr(10) + chr(10) + text},
            ],
            max_tokens=600,
        )
        content = r.choices[0].message.content
        return content.strip() if content else text
    except Exception as e:
        logger.error('Translation error: %s', e)
        return text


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


def scrape_landing_pages():
    items = []
    seen = set()
    for url, category in LANDING_URLS:
        try:
            r = requests.get(url, headers=HEADERS, timeout=20)
            if r.status_code != 200:
                continue
            soup = BeautifulSoup(r.text, 'lxml')
            for h1 in soup.find_all('h1'):
                a_tag = h1.find_parent('a') or h1.find('a')
                if not a_tag:
                    continue
                href = a_tag.get('href', '')
                if '/article/' not in href:
                    continue
                title = h1.get_text(strip=True)
                if len(title) < 15:
                    continue
                full_url = urllib.parse.urljoin(url, href)
                if full_url in seen:
                    continue
                seen.add(full_url)
                img_url = None
                next_a = a_tag.find_next_sibling('a')
                if next_a:
                    img = next_a.find('img')
                    if img:
                        img_url = urllib.parse.urljoin(url, img.get('src', ''))
                summary = ''
                next_h4 = h1.find_next('h4')
                if next_h4:
                    summary = next_h4.get_text(strip=True)
                items.append({'title': title, 'link': full_url, 'category': category, 'summary_en': summary, 'image_url': img_url})
        except Exception as e:
            logger.error('Scrape error %s: %s', category, e)
    return items


def scrape_newsletters():
    items = []
    seen = set()
    for url in NEWSLETTER_URLS:
        try:
            r = requests.get(url, headers=HEADERS, timeout=20)
            if r.status_code != 200:
                continue
            soup = BeautifulSoup(r.text, 'lxml')
            for li in soup.find_all('li'):
                a = li.find('a', href=True)
                if not a:
                    continue
                title = a.get_text(strip=True)
                if len(title) < 15:
                    continue
                full_url = urllib.parse.urljoin(url, a['href'])
                if full_url in seen:
                    continue
                seen.add(full_url)
                items.append({'title': title, 'link': full_url, 'category': 'Newsletter', 'summary_en': '', 'image_url': None})
        except Exception as e:
            logger.error('Newsletter error: %s', e)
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

    all_news = scrape_landing_pages() + scrape_newsletters()
    logger.info('Found %d items', len(all_news))

    sent_count = 0
    for item in all_news:
        if item['link'] in db['sent_news']:
            continue
        content = item.get('summary_en', '')
        img_url = item.get('image_url')
        if len(content) < 50:
            content, fetched_img = fetch_article_content(item['link'])
            if fetched_img:
                img_url = fetched_img
        if not content:
            content = item['title']

        title_fa = translate(item['title'], 'Translate title to Persian')
        summary_fa = translate(content[:800], 'Summarize this news in Persian')

        cat = item.get('category', '')
        msg = chr(128240) + ' <b>' + cat + '</b>' + chr(10) + chr(10) + '<b>' + title_fa + '</b>' + chr(10) + chr(10) + summary_fa + chr(10) + chr(10)
        msg += "<a href='" + item['link'] + "'>مشاهده خبر</a>"

        if send_telegram(msg, photo_url=img_url):
            db['sent_news'].append(item['link'])
            sent_count += 1
        if sent_count >= MAX_NEWS_PER_RUN:
            break

    magazines = scrape_magazines()
    for mag in magazines:
        mag_id = mag['magazine_name'] + '|' + mag['issue_date']
        if mag_id in db['sent_magazines']:
            continue
        summary_fa = translate('New magazine: ' + mag['magazine_name'] + ' ' + mag['issue_date'], 'Summarize topics')
        msg = chr(128218) + ' <b>' + mag['magazine_name'] + '</b>' + chr(10) + mag['issue_date'] + chr(10) + mag['issue_title'] + chr(10) + chr(10)
        msg += summary_fa + chr(10) + chr(10)
        msg += "<a href='" + mag['pdf_link'] + "'>دانلود PDF</a>"
        if send_telegram(msg, photo_url=mag.get('image_url')):
            db['sent_magazines'].append(mag_id)

    save_db(db)

    # Send notification if no news found
    if sent_count == 0 and len(all_news) == 0:
        no_news_msg = chr(128221) + ' <b>هیچ خبر جدیدی یافت نشد</b>' + chr(10) + chr(10) + 'امروز خبر جدیدی در سایت‌های I-Connect007 منتشر نشده است.'
        send_telegram(no_news_msg)

    logger.info('Done: %d news sent', sent_count)


if __name__ == '__main__':
    main()
