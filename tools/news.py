#!/usr/bin/env python3
"""Write news.json: the newest AI items from AWS announcement, blog and YouTube feeds."""
import datetime, email.utils, html, json, pathlib, re, sys, urllib.request
import xml.etree.ElementTree as ET

OUT = pathlib.Path(__file__).resolve().parent.parent / 'news.json'
AI = re.compile(r'\b(Bedrock|AgentCore|SageMaker|Kiro|Amazon Q|Amazon Quick|Amazon Nova|Trainium|Inferentia|Strands|AI|GenAI|agentic|generative|machine learning|LLMs?|foundation models?)\b', re.I)
FEEDS = {
    'announcements': [("AWS What's New", 'https://aws.amazon.com/about-aws/whats-new/recent/feed/')],
    'blogs': [('Machine Learning Blog', 'https://aws.amazon.com/blogs/machine-learning/feed/'),
              ('AWS News Blog', 'https://aws.amazon.com/blogs/aws/feed/')],
}
CHANNELS = [('Amazon Web Services', 'amazonwebservices'), ('AWS Events', 'AWSEventsChannel'), ('AWS Developers', 'awsdevelopers')]
LIMIT = {'announcements': 20, 'blogs': 30, 'videos': 15}
ATOM = {'a': 'http://www.w3.org/2005/Atom', 'yt': 'http://www.youtube.com/xml/schemas/2015'}


def fetch(url):
    request = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (news reader)', 'Cookie': 'CONSENT=YES+'})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read()


def plain(text, limit=200):
    text = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', text or ''))).strip()
    return text if len(text) <= limit else text[:limit].rsplit(' ', 1)[0] + '…'


def picture(item):
    body = (item.findtext('{http://purl.org/rss/1.0/modules/content/}encoded') or '') + (item.findtext('description') or '')
    found = re.search(r'<img[^>]+src="(https://[^"]+\.(?:png|jpe?g|webp))"', body, re.I)
    return found[1] if found else None


def rss(source, url):
    for item in ET.fromstring(fetch(url)).iter('item'):
        title = plain(item.findtext('title'), 300)
        summary = plain(item.findtext('description'))
        link = (item.findtext('link') or '').strip()
        if link.startswith('https://aws.amazon.com/') and AI.search(f'{title} {summary}'):
            date = email.utils.parsedate_to_datetime(item.findtext('pubDate')).astimezone(datetime.timezone.utc)
            image = picture(item)
            yield {'title': title, 'summary': summary, 'link': link, 'source': source, 'date': date.isoformat(), **({'image': image} if image else {})}


def channel(source, handle):
    page = fetch(f'https://www.youtube.com/@{handle}').decode('utf-8', 'replace')
    found = re.search(r'<link rel="canonical" href="https://www\.youtube\.com/channel/(UC[\w-]{22})"', page)
    if not found:
        raise ValueError(f'no channel id on the @{handle} page')
    feed = ET.fromstring(fetch(f'https://www.youtube.com/feeds/videos.xml?channel_id={found[1]}'))
    for entry in feed.findall('a:entry', ATOM):
        title = entry.findtext('a:title', namespaces=ATOM)
        video = entry.findtext('yt:videoId', namespaces=ATOM)
        if AI.search(title):
            yield {'id': video, 'title': title, 'source': source, 'date': entry.findtext('a:published', namespaces=ATOM)}


def main():
    old = json.loads(OUT.read_text()) if OUT.exists() else {}
    feeds = {kind: [(rss, s, u) for s, u in rows] for kind, rows in FEEDS.items()}
    feeds['videos'] = [(channel, s, h) for s, h in CHANNELS]
    new, worked = {}, 0
    for kind, rows in feeds.items():
        items = list(old.get(kind, []))  # a feed that fails keeps what it had
        for read, source, where in rows:
            try:
                got = list(read(source, where))
                items = [i for i in items if i['source'] != source] + got
                worked += 1
                print(f'{source}: {len(got)} AI items')
            except Exception as error:
                print(f'::warning::{source}: {error}')
        unique = {(i['title'] if kind == 'videos' else i['link']): i for i in items}
        new[kind] = sorted(unique.values(), key=lambda i: i['date'], reverse=True)[:LIMIT[kind]]
    if not worked:
        sys.exit('No feed could be read.')
    if any(new[k] != old.get(k) for k in new):
        stamp = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')
        OUT.write_text(json.dumps({'updated': stamp, **new}, indent=1, ensure_ascii=False) + '\n')


if __name__ == '__main__':
    main()
