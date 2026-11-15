"""Phase 8 - Verify Dockerfile, .dockerignore, docker-compose.yml configuration files."""

from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


def test_dockerfile_structure():
    dockerfile = ROOT / "Dockerfile"
    assert dockerfile.exists()
    content = dockerfile.read_text(encoding="utf-8")
    assert "FROM python:3.12-slim" in content
    assert "COPY requirements.txt" in content
    assert "pip install" in content
    assert "EXPOSE 8000" in content
    assert "uvicorn" in content


def test_dockerignore_structure():
    dockerignore = ROOT / ".dockerignore"
    assert dockerignore.exists()
    content = dockerignore.read_text(encoding="utf-8")
    assert "__pycache__" in content
    assert ".venv" in content
    assert ".git" in content


def test_docker_compose_valid_yaml():
    compose = ROOT / "docker-compose.yml"
    assert compose.exists()
    data = yaml.safe_load(compose.read_text(encoding="utf-8"))
    assert "services" in data
    services = data["services"]
    assert "autotestopt-workbench" in services
    assert "sut-orderbooker" in services
    assert "8000:8000" in services["autotestopt-workbench"]["ports"]
    assert "8080:8080" in services["sut-orderbooker"]["ports"]
