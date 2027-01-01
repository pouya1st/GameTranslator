from pathlib import Path

from gametranslator.updates import VERSION

ROOT = Path(__file__).resolve().parent.parent


def test_version_matches_readmes_and_installer_default():
    assert VERSION in (ROOT / "README.md").read_text(encoding="utf-8")
    assert VERSION in (ROOT / "README.fa.md").read_text(encoding="utf-8")
    installer = (ROOT / "packaging" / "GameTranslator.iss").read_text(encoding="utf-8")
    assert f'#define AppVersion "{VERSION}"' in installer
