# Porag Codes — developer tasks
# make run | lint | test | gui-test | icons | deb | install | uninstall | clean | release

PY ?= python3
PKG := porag-codes
VERSION := $(shell grep -m1 '^APP_VERSION = ' src/poragcodes.py | cut -d'"' -f2)
DEB := $(PKG)_$(VERSION)_all.deb

.PHONY: help run lint test gui-test icons deb install uninstall clean release

help:
	@echo "Porag Codes $(VERSION)"
	@echo "  make run        run the editor from source"
	@echo "  make lint       byte-compile + pyflakes (if installed)"
	@echo "  make test       headless unit tests (no display needed)"
	@echo "  make gui-test   GUI smoke test under xvfb-run"
	@echo "  make icons      regenerate the icon set"
	@echo "  make deb        build $(DEB)"
	@echo "  make install    install the built .deb with apt"
	@echo "  make uninstall  remove the installed package"
	@echo "  make clean      remove build/ and *.deb"
	@echo "  make release    build the .deb and print the git tag/push commands"

run:
	$(PY) src/poragcodes.py

lint:
	$(PY) -m py_compile src/poragcodes.py tools/make_icon.py
	@$(PY) -m pyflakes src/poragcodes.py 2>/dev/null || \
	  echo "pyflakes not installed (pip install pyflakes) - skipped"
	@bash -n build_deb.sh && bash -n install.sh && echo "shell syntax OK"

test:
	$(PY) -m unittest discover -s tests -p 'test_headless.py' -v 2>&1 | tail -n 25

gui-test:
	xvfb-run -a $(PY) -m unittest discover -s tests -p 'test_gui.py' -v

icons:
	$(PY) tools/make_icon.py

deb:
	./build_deb.sh

install: deb
	sudo apt install -y ./$(DEB)

uninstall:
	sudo apt remove -y $(PKG)

clean:
	rm -rf build dist *.deb *.tar.gz
	find . -name '__pycache__' -type d -exec rm -rf {} + 2>/dev/null || true

release: deb
	@echo "Built $(DEB). Publish it with:"
	@echo "  git add -A && git commit -m 'release: v$(VERSION)'"
	@echo "  git tag -a v$(VERSION) -m 'Porag Codes $(VERSION)'"
	@echo "  git push origin main --tags"
	@echo "The CI workflow then attaches $(DEB) to the GitHub release."
