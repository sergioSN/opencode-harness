# ai-dev-harness for Codex, Claude Code, OpenCode and OpenChamber.
SHELL := /bin/bash
.DEFAULT_GOAL := help

# Run new entry points from the checkout (use make -C from another directory).
override export REPO := $(value CURDIR)
ifneq ($(MAKEFILE_LIST),Makefile)
override export REPO := $(dir $(abspath $(lastword $(MAKEFILE_LIST))))
endif
override export HARNESS_FILE := $(MAKEFILE_LIST)
ifneq ($(words $(MAKEFILE_LIST)),1)
$(error Use make -C for a checkout path containing spaces)
endif
OC_DIR      ?= $(HOME)/.config/opencode
NPM_PREFIX  ?= $(HOME)/.local

# Pin the npm prefix to avoid installing a second global copy outside the user PATH.
export NPM_PREFIX
NPM := npm --prefix "$$NPM_PREFIX"

# Non-interactive WSL shells may omit the user binaries, including gh.
export PATH := $(HOME)/.opencode/bin:$(NPM_PREFIX)/bin:/usr/local/bin:/usr/bin:/bin

# Export literal arguments once. Never splice user paths into shell source.
override APPLY_SOURCE := $(origin APPLY)
override CATALOG_SOURCE := $(origin CATALOG_CHECKED)
override REVISION_SOURCE := $(origin REVISION)
override export PROJECT := $(value PROJECT)
override export REVISION := $(value REVISION)
override export PROFILE := $(value PROFILE)
CLIENT ?= codex
override export CLIENT := $(value CLIENT)
override export APPLY := $(value APPLY)
override export BUNDLE := $(value BUNDLE)
override export SKILL := $(value SKILL)
override export DIGEST := $(value DIGEST)
override export RUNTIME := $(value RUNTIME)
override export CATALOG_CHECKED := $(value CATALOG_CHECKED)
override export MERGE_CONTRACT := $(value MERGE_CONTRACT)
override export MERGE_CONTRACT_SHA256 := $(value MERGE_CONTRACT_SHA256)
override export MERGE_EVIDENCE := $(value MERGE_EVIDENCE)

# Use distinct ports to avoid EADDRINUSE when both servers run.
OPENCHAMBER_PORT ?= 3001
OPENCODE_PORT    ?= 4096

# Set SKIP_UPGRADE=1 to disable automatic upgrades.
UPGRADE_SH = bash "$$REPO/scripts/upgrade.sh"

ifneq ($(SKIP_UPGRADE),1)
DO_UPGRADE = @$(UPGRADE_SH)
else
DO_UPGRADE = @:
endif

# Shared launcher guard. $@ names the calling target.
CHECK_PROJECT = @test -n "$$PROJECT" && [[ "$$PROJECT" != -* ]] || { \
	echo "❌ Falta PROJECT. Uso: make $@ PROJECT=/ruta/al/proyecto"; \
	exit 1; \
}; \
	test -d "$$PROJECT" || { \
	echo "❌ El proyecto no existe: $$PROJECT"; \
	exit 1; \
}

.PHONY: help link unlink check setup doctor compat \
        context7 context7-cli codegraph codegraph-snippet \
        opencode opencode-web \
        openchamber-desktop openchamber-web desktop web \
        stop status upgrade clean sync-sessions

# Offline front ends. Only the existing installers decide what may be written.
.PHONY: docs quickstart preview install verify profile-doctor catalog catalog-check bundle bundle-verify
.PHONY: guard quality-gate merge-ready thread-watch thread-watch-demo
help:
	@printf '%s\n' 'ai-dev-harness  |  make help for commands  |  make docs for guides' \
	  'Codex local / Cloud and Claude Code (local)' \
	  '  quickstart   disposable profile with verification and diagnosis' \
	  '  preview / install APPLY=1 / verify / profile-doctor' \
	  '    PROFILE=existing-directory and PROJECT=locked-project or REVISION=full-SHA' \
	  '    CLIENT=codex (default) or claude' \
	  'Offline skill catalog' \
	  '  catalog      export JSON for HEAD without installing skills' \
	  '  catalog-check REVISION=reviewed-full-SHA < snapshot.json' \
	  'Offline workflow decision and evidence checks (never execute effects)' \
	  '  guard / quality-gate / thread-watch  read a JSON document from stdin' \
	  '  thread-watch-demo  synthetic recovery and reservation demonstration' \
	  '  merge-ready  PROJECT=dir MERGE_CONTRACT=file MERGE_CONTRACT_SHA256=sha MERGE_EVIDENCE=file-or--' \
	  'Optional offline skills' \
	  '  bundle / bundle-verify   PROJECT= BUNDLE= SKILL= DIGEST= RUNTIME=codex|opencode' \
	  '    Preview first. Writing requires APPLY=1 CATALOG_CHECKED=1.' \
	  'OpenCode / OpenChamber (uses OpenCode)' \
	  '  opencode / opencode-web / openchamber-desktop / openchamber-web PROJECT=dir' \
	  '  setup changes global links and installs tools. Launchers may upgrade.' \
	  '  check and doctor inspect a live service and may reload or restart it.'
	@awk -F ':.*## ' '/^[a-zA-Z0-9_-]+:.*## / {printf "  %-22s %s\n", $$1, $$2}' "$$HARNESS_FILE"

docs:
	@printf '%s\n' 'README.md / README.es.md' 'docs/codex.md / docs/codex.es.md' \
	  'docs/claude.md / docs/claude.es.md' \
	  'NOTES.md / NOTAS.md' 'docs/skill-bundle.md / docs/skill-bundle.es.md' \
	  'docs/skill-catalog.md / docs/skill-catalog.es.md' \
	  'docs/guard-qa.md / docs/guard-qa.es.md' 'docs/merge-ready.md / docs/merge-ready.es.md' \
	  'docs/thread-watch.md / docs/thread-watch.es.md' \
	  'CONTRIBUTING.md / CONTRIBUTING.es.md'

# These targets consume evidence, not arbitrary shell commands or destinations.
# No target opens a PR, calls an external service or starts/resumes a live session.
guard quality-gate thread-watch thread-watch-demo:
	@set -eu; test "$$HARNESS_FILE" -ef Makefile || { echo "Run make -C from outside the checkout" >&2; exit 2; }; \
	case "$@" in \
	  guard) exec python3 -I -B scripts/guard.py ;; \
	  quality-gate) exec python3 -I -B scripts/quality_gate.py ;; \
	  thread-watch) exec python3 -I -B scripts/thread_watch.py ;; \
	  thread-watch-demo) exec python3 -I -B scripts/thread_watch_demo.py ;; \
	esac

merge-ready:
	@set -eu; test "$$HARNESS_FILE" -ef Makefile || { echo "Run make -C from outside the checkout" >&2; exit 2; }; \
	test -n "$$PROJECT" && test -n "$$MERGE_CONTRACT" && test -n "$$MERGE_CONTRACT_SHA256" && test -n "$$MERGE_EVIDENCE" || { echo 'Set PROJECT, MERGE_CONTRACT, MERGE_CONTRACT_SHA256 and MERGE_EVIDENCE' >&2; exit 2; }; \
	exec python3 -I -B scripts/merge_ready.py --project="$$PROJECT" --contract="$$MERGE_CONTRACT" --contract-sha256="$$MERGE_CONTRACT_SHA256" --evidence="$$MERGE_EVIDENCE"

catalog catalog-check:
	@set -eu; test "$$HARNESS_FILE" -ef Makefile || { echo "Run make -C from outside the checkout" >&2; exit 2; }; \
	args=(); \
	if [[ "$@" == catalog-check ]]; then \
	  [[ "$(REVISION_SOURCE)" == "command line" ]] || { echo 'Pass REVISION=reviewed-full-SHA' >&2; exit 2; }; \
	  args+=(--check); \
	fi; \
	if [[ "$(REVISION_SOURCE)" != undefined ]]; then args+=(--revision="$$REVISION"); fi; \
	exec python3 -B scripts/skill_catalog.py "$${args[@]}"

quickstart:
	@set -eu; test "$$HARNESS_FILE" -ef Makefile || { echo "Run make -C from outside the checkout" >&2; exit 2; }; \
	profile=$$(mktemp -d /tmp/ai-dev-harness.XXXXXXXX); \
	trap 'rm -rf -- "$$profile"' EXIT; \
	rev=$$(git rev-parse HEAD); \
	python3 -B scripts/install-codex.py --client="$$CLIENT" --revision "$$rev" --home "$$profile" --apply; \
	python3 -B scripts/install-codex.py --client="$$CLIENT" --revision "$$rev" --home "$$profile" --verify; \
	python3 -B scripts/harness.py doctor --client="$$CLIENT" --revision "$$rev" --home "$$profile"

preview install verify profile-doctor:
	@set -eu; test "$$HARNESS_FILE" -ef Makefile || { echo "Run make -C from outside the checkout" >&2; exit 2; }; \
	test -d "$$PROFILE" || { echo 'Set PROFILE to an existing directory' >&2; exit 2; }; \
	args=(--home="$$PROFILE" --client="$$CLIENT"); \
	if [[ -n "$$PROJECT" ]]; then args+=(--project="$$PROJECT"); fi; \
	if [[ -n "$$REVISION" ]]; then args+=(--revision="$$REVISION"); fi; \
	case "$@" in \
	  profile-doctor) exec python3 -B scripts/harness.py doctor "$${args[@]}" ;; \
	  verify) args+=(--verify) ;; \
	  install) [[ "$$APPLY" == 1 && "$(APPLY_SOURCE)" == "command line" ]] || { echo "Review make preview first, then specify APPLY=1" >&2; exit 2; }; args+=(--apply) ;; \
	esac; \
	python3 -B scripts/install-codex.py "$${args[@]}"

bundle bundle-verify:
	@set -eu; test "$$HARNESS_FILE" -ef Makefile || { echo "Run make -C from outside the checkout" >&2; exit 2; }; \
	args=(--project="$$PROJECT" --runtime="$$RUNTIME"); \
	[[ "$$PROJECT" = /* && "$$BUNDLE" = /* ]] || exit 2; \
	if [[ "$@" == bundle-verify ]]; then args+=(--verify); \
	elif [[ "$$APPLY" == 1 && "$(APPLY_SOURCE)" == "command line" ]]; then \
	  [[ "$$CATALOG_CHECKED" == 1 && "$(CATALOG_SOURCE)" == "command line" ]] || exit 2; \
	  args+=(--apply --catalog-checked); \
	fi; \
	python3 -B scripts/skill_bundle.py "$${args[@]}" -- "$$BUNDLE" "$$SKILL" "$$DIGEST"

# Links
link: ## Enlaza opencode.jsonc, AGENTS.md, agents/, skills/ y commands/
	@bash "$$REPO"/scripts/link.sh

unlink: ## Quita los enlaces (solo los que apunten a este repo)
	@bash "$$REPO"/scripts/link.sh --unlink

check: ## Estado real de todo, verificado con el propio opencode
	@OPENCODE_DISABLE_AUTOUPDATE=1 npm_config_offline=true bash "$$REPO"/scripts/check.sh

# Older project Makefiles locate the launcher by path.
#   OPENCHAMBER_COMMON ?= $(HOME)/projects/_openchamber
#   OPENCHAMBER_LAUNCHER = $(OPENCHAMBER_COMMON)/scripts/openchamber-desktop-wsl.sh
# Keep a compatibility symlink until each project updates OPENCHAMBER_COMMON.
compat: ## Symlink en la ruta vieja, para los Makefiles que aun no han migrado
	@old="$$HOME/projects/_openchamber"; \
	if [ -e "$$old" ] && [ ! -L "$$old" ]; then \
		echo "  $$old existe y no es un symlink."; \
		echo "  probably es el repo viejo clonado. Muevelo o borralo antes."; \
		exit 1; \
	fi; \
	if [ -L "$$old" ]; then \
		echo "  ya apunta a $$(readlink "$$old")"; \
	elif [ -e "$$old" ]; then \
		echo "  ya existe"; \
	else \
		ln -s "$$REPO" "$$old" && echo "  $$old -> $$REPO"; \
	fi
	@echo ""
	@echo "  Tus proyectos con OPENCHAMBER_COMMON siguen funcionando."
	@echo "  Para dejarlo bien: cambia esa variable por $$REPO"
	@echo "  y luego borra este symlink."

context7: ## Context7: MCP remoto, no hay nada que instalar. Opcional: la CLI
	@echo "==> context7"
	@echo "    El MCP es remoto (https://mcp.context7.com/mcp) y ya está"
	@echo "    declarado en mcp.servers.context7. No requiere instalación:"
	@echo "    opencode se encarga del OAuth."
	@echo ""
	@echo "    Estado:"
	@opencode mcp list 2>&1 | sed 's/^/      /' | head -10
	@echo ""
	@echo "    La CLI (npm \`context7\`) es para ti en la shell, no para el agente."
	@echo "    Si la quieres:  make context7-cli"
	@echo ""
	@echo "    El binario ~/.local/bin/context7-mcp es la vía antigua, sin usar."

.PHONY: context7-cli
context7-cli: ## Instala la CLI de context7 para usarla en la terminal
	@$(NPM) i -g --no-fund --no-audit context7
	@echo "    lista: context7 --help"

codegraph: ## Instala el CLI de codegraph (colbymchenry/codegraph)
	@echo "==> codegraph"
	@$(NPM) i -g --no-fund --no-audit @colbymchenry/codegraph
	@echo ""
	@command -v codegraph >/dev/null 2>&1 \
	  && echo "    instalado: $$(command -v codegraph)" \
	  || echo "   AVISO: no aparece en el PATH ($$PATH)"
	@echo ""
	@echo "    El MCP ya está declarado a mano en mcp.servers.codegraph."
	@echo "    NO se ejecuta \`codegraph install\` a propósito: escribe en"
	@echo "    ~/.config/opencode/opencode.jsonc, que es un symlink a este repo,"
	@echo "    y podría sustituirlo por un fichero normal dejando la config"
	@echo "    fuera de git sin avisar."
	@echo ""
	@echo "    Por proyecto hace falta indexarlo:  codegraph init"

codegraph-snippet: ## Imprime el config que codegraph escribiría, sin escribir nada
	@command -v codegraph >/dev/null 2>&1 \
	  || { echo "codegraph no está instalado: make codegraph"; exit 1; }
	@codegraph install --print-config opencode

# OpenCode takes the project directory as a positional argument for its TUI.
# The mini and serve subcommands start the minimal UI and server respectively.
opencode: opencode-tui ## Abre el TUI de opencode sobre PROJECT

# A separate recipe keeps the terminal attached to the TUI.
# Omit the help marker because this target is internal.
.PHONY: opencode-tui
opencode-tui:
	$(CHECK_PROJECT)
	@opencode "$$PROJECT"

opencode-web: ## Sirve la web de opencode sobre PROJECT (pide contraseña)
	$(CHECK_PROJECT)
	$(DO_UPGRADE)
	@bash "$$REPO"/scripts/opencode-serve.sh start \
		"$$PROJECT" "$(OPENCODE_PORT)"

# OpenChamber launchers
openchamber-desktop: ## Abre OpenChamber Desktop (ventana nativa) sobre PROJECT
	$(CHECK_PROJECT)
	@echo "⚡ OpenChamber Desktop sobre $$PROJECT"
	@OPENCHAMBER_PROJECT_DIR="$$PROJECT" \
		bash "$$REPO/scripts/openchamber-desktop-wsl.sh"

openchamber-web: ## Sirve la UI web de OpenChamber sobre PROJECT
	$(CHECK_PROJECT)
	$(DO_UPGRADE)
	@echo "⚡ OpenChamber web sobre $$PROJECT"
	@echo "   Abre http://localhost:$(OPENCHAMBER_PORT) en el navegador"
	@echo ""
	@PATH="$$NPM_PREFIX/bin:$$PATH" OPENCODE_BINARY="$$HOME/.opencode/bin/opencode" \
		OPENCHAMBER_OPENCODE_CWD="$$PROJECT" \
		openchamber serve --host 127.0.0.1 --port $(OPENCHAMBER_PORT)

# Keep the desktop and web aliases for existing callers.
desktop: openchamber-desktop ## Alias de openchamber-desktop
web: openchamber-web ## Alias de openchamber-web

# Maintenance
setup: link compat codegraph ## Enlaza e instala lo necesario
	@$(MAKE) --no-print-directory check

doctor: ## check + lo que ve opencode por su cuenta
	@$(MAKE) --no-print-directory check
	@echo ""
	@echo "--- opencode debug paths ---"
	@opencode debug paths
	@echo ""
	@echo "--- opencode mcp list ---"
	@opencode mcp list
	@echo ""
	@echo "--- instancias de opencode serve ---"
	@bash "$$REPO"/scripts/opencode-serve.sh status

stop: ## Detiene los servidores de opencode y de OpenChamber
	@bash "$$REPO"/scripts/opencode-serve.sh stop
	@PATH="$$NPM_PREFIX/bin:$$PATH" openchamber stop --port $(OPENCHAMBER_PORT) || true

status: ## Lista los servidores de opencode y de OpenChamber en marcha
	@bash "$$REPO"/scripts/opencode-serve.sh status
	@PATH="$$NPM_PREFIX/bin:$$PATH" openchamber status || true

sync-sessions: ## Previsualiza la sincronización bidireccional (APPLY=1 crea copias nuevas)
	@python3 "$$REPO/scripts/sync-sessions.py" $(if $(filter 1,$(APPLY)),--apply,) $(if $(DIRECTION),--direction $(DIRECTION),)

upgrade: ## Actualiza plugins, opencode y openchamber
	@opencode plugin update 2>&1 | sed 's/^/   /'
	@$(UPGRADE_SH) $(UPGRADE_FLAGS)

clean: ## Borra los temporales de este repo
	@test "$$HARNESS_FILE" -ef "$$REPO/Makefile" && rm -f -- "$$REPO"/scripts/tmp-*.sh
	@echo "   temporales borrados"
