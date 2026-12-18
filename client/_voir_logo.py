import pathlib
for f in pathlib.Path('.').rglob('*.py'):
    if 'venv' in str(f):
        continue
    t = f.read_text(encoding='utf-8', errors='ignore')
    lignes = t.splitlines()
    for i, l in enumerate(lignes, 1):
        low = l.lower()
        if ('logo' in low or 'enoumeco' in low) and (
            'qpixmap' in low or 'qicon' in low
            or 'setpixmap' in low or 'seticon' in low
            or '.png' in low or '.jpg' in low
            or '.ico' in low
        ):
            print(f'{f}:{i}: {repr(l)}')
