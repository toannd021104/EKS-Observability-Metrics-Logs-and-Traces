#!/usr/bin/env python3
"""Check built Hugo HTML, local resource links and linked CSS font/image URLs.

Supports GitHub Pages subpaths. Does not establish browser behavior, cloud lab
correctness, or external-link availability. Uses only the Python standard library.
"""
import argparse
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit


class Document(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attributes):
        attributes = dict(attributes)
        for name in ('href', 'src', 'data-search-index'):
            if attributes.get(name):
                self.links.append(attributes[name])


def check(root, base_url):
    root = root.resolve()
    base = urlsplit(base_url)
    prefix = '/' + base.path.strip('/') + '/' if base.path.strip('/') else '/'
    errors = []
    stylesheets = set()

    def resolve(value, source):
        parsed = urlsplit(value)
        if parsed.scheme and parsed.scheme not in ('http', 'https'):
            return None
        if parsed.netloc and parsed.netloc != base.netloc:
            return None
        if not parsed.path:
            return None
        path = unquote(parsed.path)
        if path.startswith('/'):
            if not path.startswith(prefix):
                errors.append(f'{source.relative_to(root)}: URL outside base path: {value}')
                return None
            target = root / path[len(prefix):]
        else:
            target = source.parent / path
        target = target.resolve()
        if not target.is_relative_to(root):
            errors.append(f'{source.relative_to(root)}: URL leaves output directory: {value}')
            return None
        if target.is_dir():
            target = target / 'index.html'
        if not target.is_file():
            errors.append(f'{source.relative_to(root)}: missing target: {value}')
            return None
        return target

    documents = sorted(root.rglob('*.html'))
    if not documents:
        errors.append('No built HTML documents found')
    for path in documents:
        document = Document()
        document.feed(path.read_text(encoding='utf-8'))
        for value in document.links:
            target = resolve(value, path)
            if target and target.suffix == '.css':
                stylesheets.add(target)
    for path in stylesheets:
        for match in re.finditer(r'url\(\s*[\'\"]?([^\'\"\s)]+)', path.read_text(encoding='utf-8')):
            resolve(match.group(1), path)
    return len(documents), errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('site', type=Path)
    parser.add_argument('--base-url', required=True)
    args = parser.parse_args()
    if not args.site.is_dir():
        parser.error('site must be a built output directory')
    count, errors = check(args.site, args.base_url)
    for error in errors:
        print(error)
    print(f'Checked {count} HTML files; {len(errors)} local URL issue(s).')
    return int(bool(errors))


if __name__ == '__main__':
    raise SystemExit(main())
