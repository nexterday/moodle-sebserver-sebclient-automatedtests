#!/usr/bin/env bash
# SEB Exam Journey E2E kit - one entry point.  Run './run.sh help'.
# Copyright (c) 2026 nexterday (https://github.com/nexterday) - MIT License.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
ROOT="$PWD"
COMPOSE=(docker compose -f docker/compose.yml --env-file .env)
UP="docker/sebserver/upstream"
say(){ printf '\n\033[1;36m==> %s\033[0m\n' "$*"; }
die(){ printf '\033[1;31mERROR: %s\033[0m\n' "$*" >&2; exit 1; }

need_docker(){ command -v docker >/dev/null || die "Docker is not installed. See docs/01-quickstart.md step 1."
  docker info >/dev/null 2>&1 || die "Docker is installed but not running. Start Docker Desktop and retry."; }
envval(){ grep -E "^$1=" .env | tail -1 | cut -d= -f2- ; }

prepare_files(){
  [ -f .env ] || { cp .env.example .env; echo "created .env"; }
  [ -f config/settings.yaml ] || { cp config/settings.example.yaml config/settings.yaml; echo "created config/settings.yaml"; }
  mkdir -p state reports/service-logs
  python3 scripts/make_course_json.py >/dev/null 2>&1 || docker run --rm -v "$ROOT":/w -w /w python:3.12-slim sh -c "pip -q install pyyaml && python scripts/make_course_json.py"
}

get_sebserver_setup(){
  local ref; ref="$(envval SEBSERVER_SETUP_REF)"; ref="${ref:-v2.2-latest}"
  if [ ! -d "$UP/.git" ] && [ ! -d "$UP/docker" ]; then
    say "Downloading the official SEB Server setup (SafeExamBrowser/seb-server-setup)"
    mkdir -p "$UP"
    if command -v git >/dev/null; then git clone --depth 1 --branch "$ref" https://github.com/SafeExamBrowser/seb-server-setup "$UP"
    else curl -fsSL https://github.com/SafeExamBrowser/seb-server-setup/archive/$ref.tar.gz | tar xz --strip-components=1 -C "$UP"; fi
  fi
  python3 scripts/make_override.py "$UP" "$(envval PUBLIC_HOST)" "$(envval SEBSERVER_PWD)" "$(envval SEBSERVER_VERSION)"
}
seb_compose(){ local d; d="$(dirname "$(ls "$UP"/docker/demo/docker-compose.yml "$UP"/docker/demo/compose.yml 2>/dev/null | head -1)")"
  ( cd "$d" && docker compose -f "$(ls docker-compose.yml compose.yml 2>/dev/null | head -1)" -f docker-compose.e2e.override.yml "$@" ); }

wait_http(){ local url=$1 secs=$2 i; for ((i=0;i<secs;i+=5)); do curl -fsS -o /dev/null -k "$url" && return 0; sleep 5; done; return 1; }

# The container of SEB Server's web service has another name in each main version.
seb_container(){ docker ps -a --format '{{.Names}} {{.Image}}' | awk '$2 ~ /\/seb-server:/ {print $1; exit}'; }

save_logs(){ docker logs --tail 400 sebe2e-moodle-moodle-1 >reports/service-logs/moodle.log 2>&1 || true
  docker logs --tail 400 "$(seb_container)" >reports/service-logs/sebserver.log 2>&1 || true; }

cmd_setup(){ need_docker; prepare_files; get_sebserver_setup
  say "Starting Moodle (first start downloads and installs Moodle: 10-25 minutes)"
  "${COMPOSE[@]}" up -d --build moodle moodle-https
  say "Starting SEB Server"; seb_compose up -d
  say "Waiting for Moodle (progress: ./run.sh logs moodle)"
  for ((i=0;i<2400;i+=10)); do [ -f state/moodle-ready ] || docker exec sebe2e-moodle-moodle-1 test -f /state/moodle-ready 2>/dev/null && break
    [ "$(docker inspect -f '{{.State.Status}}' sebe2e-moodle-moodle-1 2>/dev/null)" = exited ] && die "The setup of Moodle stopped with an error. Last lines: ./run.sh logs moodle"; sleep 10; done
  wait_http "http://localhost:$(envval MOODLE_PORT)/login/index.php" 600 || die "Moodle did not come up. Run: ./run.sh logs moodle"
  wait_http "http://localhost:$(envval SEBSERVER_PORT)/gui" 600 || die "SEB Server did not come up. Run: ./run.sh logs sebserver"
  cmd_provision_seb
  say "Done. Next: ./run.sh test   (then open reports/latest.html)"; }

cmd_provision(){ need_docker; docker exec sebe2e-moodle-moodle-1 php /opt/provision.php; }
cmd_provision_seb(){ need_docker; "${COMPOSE[@]}" --profile test run --rm runner provision-seb; }
cmd_up(){ need_docker; "${COMPOSE[@]}" up -d moodle moodle-https; seb_compose up -d; }
cmd_down(){ need_docker; "${COMPOSE[@]}" down || true; seb_compose down || true; }
cmd_reset(){ need_docker; read -r -p "This DELETES Moodle, SEB Server and all test data. Type yes: " a; [ "$a" = yes ] || exit 1
  "${COMPOSE[@]}" down -v || true; seb_compose down -v || true; rm -rf state/* ; echo "reset done. Run ./run.sh setup"; }
cmd_test(){ need_docker; prepare_files; save_logs; set +e
  "${COMPOSE[@]}" --profile test run --rm runner test "$@"; rc=$?; set -e; save_logs
  "${COMPOSE[@]}" --profile test run --rm runner report >/dev/null 2>&1 || true
  echo; echo "Report: reports/latest.html"; exit $rc; }
cmd_selftest(){ say "Self-test against a built-in FAKE Moodle/SEB Server (no Docker needed; needs python + playwright)"
  python3 -m selftest.run_selftest "$@"; }
cmd_status(){ need_docker; "${COMPOSE[@]}" ps; seb_compose ps 2>/dev/null || true; }
cmd_logs(){ need_docker; case "${1:-moodle}" in moodle) docker logs -f --tail 100 sebe2e-moodle-moodle-1;; sebserver) docker logs -f --tail 100 "$(seb_container)";; *) die "logs moodle|sebserver";; esac; }
cmd_runner(){ need_docker; "${COMPOSE[@]}" --profile test run --rm runner "$@"; }

case "${1:-help}" in
  setup) cmd_setup;; up) cmd_up;; down) cmd_down;; reset) cmd_reset;; status) cmd_status;;
  logs) shift; cmd_logs "$@";; test) shift; cmd_test "$@";; selftest) shift; cmd_selftest "$@";;
  provision) cmd_provision;; provision-seb) cmd_provision_seb;; doctor|discover|report|demo-report) cmd_runner "$@";;
  *) cat <<H
SEB Exam Journey E2E kit   (by nexterday)
  ./run.sh setup           first time: download, start and prepare everything
  ./run.sh test [args]     run the exam journey, then open reports/latest.html
                           ./run.sh test --until S42    (only up to this stage)
  ./run.sh doctor          check that the prerequisites are in place
  ./run.sh status | logs moodle|sebserver | up | down | reset
  ./run.sh selftest        prove the kit works using a built-in fake stack (no Docker)
  ./run.sh demo-report     create sample reports to look at
Docs: README.md and docs/
H
;; esac
