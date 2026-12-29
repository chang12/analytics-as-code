from pathlib import Path

import pytest
from packaging.version import Version

PATCHED = {
    'anyio': '4.14.2',
    'certifi': '2026.10.18',
    'grpcio': '1.53.2',
    'h11': '0.16.0',
    'idna': '3.15',
    'jinja2': '3.1.6',
    'protobuf': '5.29.6',
    'pyarrow': '14.0.1',
    'pyasn1': '0.6.4',
    'pydantic': '1.10.13',
    'requests': '2.33.0',
    'starlette': '1.3.1',
    'urllib3': '2.8.0',
}


@pytest.mark.parametrize('package', PATCHED)
def test_requirements_pin_a_version_without_the_known_vulnerabilities(package):
    lines = (Path(__file__).parent / 'requirements.txt').read_text().splitlines()
    pinned = dict(line.lower().split('==') for line in lines if '==' in line)

    assert package in pinned, f'{package} 의 version 이 requirements.txt 에 없어, 취약한 version 이 install 될 수 있다'
    assert Version(pinned[package]) >= Version(PATCHED[package]), (
        f'{package} {pinned[package]} 에는 {PATCHED[package]} 에서 고친 취약점이 남아 있다'
    )
