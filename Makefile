BINARY := local-assistant
PREFIX := $(HOME)/.local/bin
PYTHON := python

PY_SRCS := $(wildcard *.py actions/*.py)
DATA_SRCS := ui.tcss settings.example.toml

.PHONY: all build install run clean

all: build

build: $(BINARY)

$(BINARY): $(PY_SRCS) $(DATA_SRCS)
	$(PYTHON) -m nuitka \
		--onefile \
		--output-filename=$(BINARY) \
		--include-data-files=ui.tcss=ui.tcss \
		--include-data-files=settings.example.toml=settings.example.toml \
		--include-package=actions \
		--include-package=ollama \
		--include-package=textual \
		--include-package=rich \
		--include-package=kokoro_onnx \
		--include-package=onnxruntime \
		--include-package=espeakng_loader \
		--include-package=language_tags \
		--include-package=phonemizer \
		--include-package=sounddevice \
		--include-package=numpy \
		--include-package-data=kokoro_onnx \
		--include-package-data=espeakng_loader \
		--include-package-data=language_tags \
		--include-package-data=phonemizer \
		--include-package-data=textual \
		--include-package-data=rich \
		main.py

install: build
	chmod +x run.sh scripts/*.sh
	mkdir -p $(PREFIX)
	install -m 755 $(BINARY) $(PREFIX)/$(BINARY)


run: install
	./run.sh

clean:
	rm -rf $(BINARY)
