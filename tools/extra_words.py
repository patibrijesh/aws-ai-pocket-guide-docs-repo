#!/usr/bin/env python3
"""Keeps extra_words.json: translations of the news and of lesson sentences added since
the language files were made.

  missing          print {language: [English text, ...]} still to be translated
  add LANG FILE    add {"English": "translation", ...} from FILE
  baseline         record the lesson sentences that exist now as already dealt with
"""
import datetime, hashlib, json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / 'extra_words.json'
BASE = ROOT / 'tools' / 'lessons_baseline.txt'
LANGS = ['hi', 'or', 'te', 'ta', 'nl']
SKIP = {'id', 'source', 'sources', 'evidence', 'links', 'answer', 'checked', 'home'}
key = lambda t: hashlib.sha1(t.encode()).hexdigest()[:12]


def strings(value):
    if isinstance(value, str):
        # "- " lines are drawn as steps and "> " lines as quotes, without the mark.
        text = value[2:] if value.startswith(('- ', '> ')) else value
        if re.search(r'[A-Za-z]', text) and not text.startswith('https://'):
            yield text
    elif isinstance(value, list):
        for v in value:
            yield from strings(v)
    elif isinstance(value, dict):
        for k, v in value.items():
            # Inside a question, "claims" lists ids rather than sentences.
            if k not in SKIP and not (k == 'claims' and v and isinstance(v[0], str)):
                yield from strings(v)


def lessons():
    for path in sorted(ROOT.glob('*.json')):
        data = json.loads(path.read_text())
        if isinstance(data, dict) and isinstance(data.get('topics'), list):
            yield from strings(data['topics'])


def news():
    data = json.loads((ROOT / 'news.json').read_text())
    for item in data['announcements'] + data['blogs'] + data['videos']:
        for k in ('title', 'summary'):
            if item.get(k):
                yield item[k]


def wanted():
    done = set(BASE.read_text().split())
    current = list(dict.fromkeys(lessons()))
    new = [t for t in current if key(t) not in done]
    old = json.loads(OUT.read_text())['words'] if OUT.exists() else {}
    result = {}
    for code in LANGS:
        table = json.loads((ROOT / 'packs' / 'strings' / f'{code}.json').read_text())
        fresh = [t for t in new if t not in table and re.sub(r'\d+', '{0}', t) not in table]
        texts = list(dict.fromkeys(list(news()) + fresh))
        # News that has gone and sentences no longer in any lesson are dropped.
        live = set(texts) | set(new)
        have = {t: v for t, v in old.get(code, {}).items() if t in live}
        result[code] = (texts, have)
    return result


def main():
    args = sys.argv[1:]
    if args == ['baseline']:
        BASE.write_text('\n'.join(sorted({key(t) for t in lessons()})) + '\n')
        return
    result = wanted()
    if args == ['missing']:
        print(json.dumps({c: [t for t in texts if t not in have] for c, (texts, have) in result.items()}, ensure_ascii=False, indent=1))
        return
    if len(args) != 3 or args[0] != 'add' or args[1] not in LANGS:
        sys.exit(__doc__)
    new = json.loads(pathlib.Path(args[2]).read_text())
    texts, have = result[args[1]]
    bad = [t for t, v in new.items() if t not in texts or not isinstance(v, str) or not v.strip()]
    if bad:
        sys.exit(f'Not added. {len(bad)} entries are empty or are not waiting, for example: {bad[0]}')
    have.update(new)
    words = {c: h for c, (_, h) in result.items()}
    now = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')
    OUT.write_text(json.dumps({'updated': now, 'words': words}, ensure_ascii=False, separators=(',\n', ': ')) + '\n')
    print(f'{args[1]}: added {len(new)}, still missing {sum(t not in have for t in texts)}')


main()
