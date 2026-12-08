"""Repository execution harness. Always uses the invoking Python environment."""
import argparse
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def run(*args):
    print('+ ' + ' '.join(map(str, args)), flush=True)
    subprocess.run([str(arg) for arg in args], cwd=ROOT, check=True)


def doctor():
    if sys.version_info[:2] != (3, 13):
        raise RuntimeError(f'Python 3.13 required; running {sys.version.split()[0]} ({sys.executable})')
    for line in (ROOT / 'requirements.txt').read_text().splitlines():
        if not line.strip() or line.startswith('#'):
            continue
        package, expected = line.strip().split('==')
        try:
            actual = version(package)
        except PackageNotFoundError:
            raise RuntimeError(f'Missing {package}; install requirements.txt') from None
        if actual != expected:
            raise RuntimeError(f'{package}: expected {expected}, found {actual}')
    run(sys.executable, '-m', 'pip', 'check')
    print(f'Environment ready: {sys.executable}', flush=True)


def check():
    doctor()
    run(sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-v')
    run(sys.executable, ROOT / 'scripts/check_translations.py')
    # A fresh directory prevents stale routes/assets from hiding regressions.
    with tempfile.TemporaryDirectory(prefix='copuzzle-harness-') as output:
        run(sys.executable, '-m', 'mkdocs', 'build', '--site-dir', output)
        run(sys.executable, ROOT / 'scripts/check_site.py', '--site-dir', output)
    print('PASS: harness checks completed.', flush=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('doctor', 'check', 'build', 'serve'))
    args = parser.parse_args(argv)
    try:
        if args.command == 'check':
            check()
        else:
            doctor()
            if args.command in ('build', 'serve'):
                run(sys.executable, '-m', 'mkdocs', args.command)
    except (RuntimeError, subprocess.CalledProcessError) as error:
        print(f'FAIL: {error}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
