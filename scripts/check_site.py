"""Verify bilingual outputs, local resources, and preserved blog routes after build."""
import argparse
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
from translate_docs import ROOT


class Page(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.urls = []
        self.language = None
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'html':
            self.language = attrs.get('lang')
        for key in ('href', 'src'):
            if key in attrs:
                self.urls.append(attrs[key])


def check(site=None):
    site = Path(site) if site is not None else ROOT / 'site'
    errors = []
    paths = []
    for source in (ROOT / 'docs/enterprise-app').glob('*.md'):
        if source.name.endswith('.en.md'):
            continue
        for locale in ('', 'en'):
            paths.append((site / locale / 'enterprise-app' / source.stem / 'index.html', locale or 'zh'))
    for locale in ('', 'en'):
        for route in ('blog', 'blog/page/2', 'blog/archive/2024', 'blog/category/diy', 'blog/2024/11/11/make-a-lamp'):
            paths.append((site / locale / route / 'index.html', locale or 'zh'))
    for path, language in paths:
        if not path.exists():
            errors.append(f'Missing {path.relative_to(site)}')
            continue
        page = Page(path.read_text())
        if page.language != language:
            errors.append(f'Wrong language on {path.relative_to(site)}: {page.language}')
        for url in page.urls:
            parsed = urlsplit(url)
            if parsed.scheme or parsed.netloc or not parsed.path:
                continue
            target = site / unquote(parsed.path).lstrip('/') if parsed.path.startswith('/') else path.parent / unquote(parsed.path)
            if not target.exists():
                errors.append(f'{path.relative_to(site)}: missing local target {url}')
    if errors:
        raise SystemExit('\n'.join(sorted(set(errors))))
    print(f'Validated {len(paths)} bilingual article/blog routes and their local links/resources.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--site-dir', type=Path, default=ROOT / 'site')
    check(parser.parse_args().site_dir)
