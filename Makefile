.PHONY: help setup install-dev lint format test coverage pipeline dashboard clean

PYTHON ?= python
PIP ?= pip

help:
	@echo "Available targets:"
	@echo "  setup        Install runtime dependencies"
	@echo "  install-dev  Install runtime + development dependencies"
	@echo "  lint         Run Ruff lint checks"
	@echo "  format       Run Ruff format"
	@echo "  test         Execute pytest suite"
	@echo "  coverage     Run tests with coverage"
	@echo "  pipeline     Execute full data pipeline"
	@echo "  dashboard    Regenerate comercial dashboard"
	@echo "  clean        Remove cache and build artifacts"

setup:
	$(PIP) install -r requirements.txt

install-dev:
	$(PIP) install -e .[dev]

lint:
	$(PYTHON) -m ruff check src tests

format:
	$(PYTHON) -m ruff format src tests

test:
	$(PYTHON) -m pytest

coverage:
	$(PYTHON) -m coverage run -m pytest
	$(PYTHON) -m coverage report

pipeline:
	$(PYTHON) scripts/run_pipeline.py

dashboard:
	$(PYTHON) scripts/generate_dashboard.py

clean:
	$(PYTHON) -c "import shutil, pathlib; [shutil.rmtree(path, ignore_errors=True) for path in ['.pytest_cache', '.ruff_cache', '.mypy_cache', 'build', 'dist', 'htmlcov']]"
