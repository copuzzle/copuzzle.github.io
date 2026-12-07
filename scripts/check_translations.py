"""Check coverage and Markdown structures without calling the model."""
from collections import Counter
from pathlib import Path
import re
from translate_docs import protect, HAN, ROOT


def check():
    errors = []
    files = [p for p in (ROOT / 'docs/enterprise-app').glob('*.md') if not p.name.endswith('.en.md')]
    for source in sorted(files):
        target = source.with_suffix('.en.md')
        if not target.exists():
            errors.append(f'{source.name}: missing English file')
            continue
        original, original_saved = protect(source.read_text())
        english, english_saved = protect(target.read_text())
        if Counter(original_saved) != Counter(english_saved):
            errors.append(f'{source.name}: metadata/code/links differ')
        if HAN.search(english):
            errors.append(f'{source.name}: untranslated Chinese outside protected regions')
        if Counter(re.findall(r'^#{1,6}(?=\s)', original, re.M)) != Counter(re.findall(r'^#{1,6}(?=\s)', english, re.M)):
            errors.append(f'{source.name}: heading levels/count differ')
        tables = lambda text: [line.count('|') for line in text.splitlines() if line.strip().startswith('|')]
        if tables(original) != tables(english):
            errors.append(f'{source.name}: table structure differs')
        for marker in ('[', ']'):
            if original.count(marker) != english.count(marker):
                errors.append(f'{source.name}: Markdown link/image bracket count differs')
        if re.search(r'ZXQ\d{4}QXZ', target.read_text()):
            errors.append(f'{source.name}: unresolved placeholder')
    if errors:
        raise SystemExit('\n'.join(errors))
    print(f'Validated {len(files)} English translations: protected content, headings, tables, coverage.')


if __name__ == '__main__':
    check()
