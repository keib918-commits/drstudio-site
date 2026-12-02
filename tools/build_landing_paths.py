"""Build the short landing addresses (for example https://drstudio.site/academy) from start/index.html.

Each address is a folder with its own index.html: the same page as /start/, with the industry and the campaign
mark preset in the page (window.DRS_PRESET, read by assets/js/common.js and doctor.js), and with its own link-preview
text (og:title / og:description) taken from that industry's headline and sub-headline in assets/data/industries.json.
/start/?i=<industry>&src=<campaign> keeps working unchanged, and a value in the address still wins over the preset.

The built pages are copies: never edit <folder>/index.html by hand. Edit start/index.html (or industries.json),
then run   python tools/version_assets.py   (it stamps the asset versions and then calls this tool),
or         python tools/build_landing_paths.py   to rebuild the copies alone.
Add an address: one line in LANDINGS, run the tool, commit the new folder.
"""
import html
import io
import json
import os
import re
import sys

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORIGIN = 'https://drstudio.site'
SOURCE = 'start/index.html'

# folder (the address), industry key in assets/data/industries.json, campaign mark stored with a request (source_ref)
LANDINGS = [
    {'path': 'academy', 'i': 'academy', 'src': 'ok'},
]

RESERVED = {'assets', 'cs', 'desk', 'preview', 'pricing', 'request', 'src', 'start', 'terms', 'tools'}
MARK = '<!-- Built by tools/build_landing_paths.py from start/index.html - do not edit this copy. -->'


def _sub_once(pattern, repl, text, what):
    new, n = re.subn(pattern, lambda m: repl, text, count=2)
    if n != 1:
        raise SystemExit('build_landing_paths: expected exactly one %s in %s, found %d' % (what, SOURCE, n))
    return new


def build_one(entry, src_html, industries):
    path, key, mark = entry['path'], entry['i'], entry.get('src', '')
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{1,31}', path) or path in RESERVED:
        raise SystemExit('build_landing_paths: bad or reserved folder name: %r' % path)
    if not re.fullmatch(r'[a-z0-9_-]{1,32}', key) or key == 'default' or not isinstance(industries.get(key), dict):
        raise SystemExit('build_landing_paths: no such industry in industries.json: %r' % key)
    if not re.fullmatch(r'[A-Za-z0-9_.\-]{0,64}', mark):
        raise SystemExit('build_landing_paths: bad campaign mark: %r' % mark)
    ind = industries[key]
    title = html.escape(ind['headline_ko'], quote=True)
    desc = html.escape(ind['sub_ko'], quote=True)
    url = '%s/%s/' % (ORIGIN, path)
    preset = {'i': key}
    if mark:
        preset['src'] = mark

    out = src_html
    out = _sub_once(r'<link rel="canonical" href="[^"]*">', '<link rel="canonical" href="%s">' % url, out, 'canonical link')
    out = _sub_once(r'<meta property="og:url" content="[^"]*">', '<meta property="og:url" content="%s">' % url, out, 'og:url')
    out = _sub_once(r'<meta property="og:title" content="[^"]*">', '<meta property="og:title" content="%s">' % title, out, 'og:title')
    out = _sub_once(r'<meta property="og:description" content="[^"]*">',
                    '<meta property="og:description" content="%s">' % desc, out, 'og:description')
    out = _sub_once(r'<meta name="description" content="[^"]*">', '<meta name="description" content="%s">' % desc, out, 'meta description')
    script = '<script>window.DRS_PRESET=%s;</script>' % json.dumps(preset, ensure_ascii=True, separators=(',', ':'))
    out = _sub_once(r'</head>', script + '\n</head>', out, '</head>')
    out = _sub_once(r'<!DOCTYPE html>\n', '<!DOCTYPE html>\n' + MARK + '\n', out, 'doctype line')

    folder = os.path.join(SITE, path)
    os.makedirs(folder, exist_ok=True)
    target = os.path.join(folder, 'index.html')
    old = io.open(target, encoding='utf-8', newline='').read() if os.path.exists(target) else None
    if old is not None and MARK not in old:
        raise SystemExit('build_landing_paths: %s/index.html exists and was not built by this tool - not overwritten' % path)
    if old != out:
        io.open(target, 'w', encoding='utf-8', newline='').write(out)
    return old != out


def build_all(verbose=True):
    src_html = io.open(os.path.join(SITE, *SOURCE.split('/')), encoding='utf-8', newline='').read()
    industries = json.load(io.open(os.path.join(SITE, 'assets', 'data', 'industries.json'), encoding='utf-8'))
    seen = set()
    for entry in LANDINGS:
        if entry['path'] in seen:
            raise SystemExit('build_landing_paths: folder listed twice: %r' % entry['path'])
        seen.add(entry['path'])
        changed = build_one(entry, src_html, industries)
        if verbose:
            print('%-20s landing copy of %s (i=%s src=%s)%s' % (entry['path'] + '/index.html', SOURCE, entry['i'],
                                                                 entry.get('src', '') or '-', '' if changed else ' (unchanged)'))


if __name__ == '__main__':
    sys.exit(build_all())
