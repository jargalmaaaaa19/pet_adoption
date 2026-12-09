#!/usr/bin/env bash
# Байршуулсан сайт ажиллаж байгааг шалгана (smoke test).
#
#   smoke-test.sh <сайтын-url> <хүлээгдэж-буй-commit-sha> [хүлээх-секунд]
#
# GitHub Pages шинэ хувилбарыг түгээхэд хэдэн минут шаардагдаж болох тул
# version.json дахь commit таарах хүртэл давтан шалгана.
set -euo pipefail

base="${1:?url өгнө үү}"
base="${base%/}"
expected="${2:?commit sha өгнө үү}"
timeout="${3:-300}"

fetch() { curl -fsSL --max-time 20 -H 'Cache-Control: no-cache' "$1?nocache=$(date +%s%N)"; }

echo "→ ${base}/version.json дээр ${expected:0:7} хүлээж байна (${timeout}с хүртэл)"
deadline=$(( $(date +%s) + timeout ))
while :; do
  version="$(fetch "${base}/version.json" || true)"
  actual="$(printf '%s' "$version" | python3 -c 'import json,sys
try: print(json.load(sys.stdin)["commit"])
except Exception: print("")')"
  [[ "$actual" == "$expected" ]] && break
  if (( $(date +%s) > deadline )); then
    echo "✗ Хугацаа дууслаа. Байршсан commit: '${actual:-байхгүй}', хүлээгдсэн: ${expected}" >&2
    exit 1
  fi
  sleep 10
done
echo "✓ version.json: ${expected:0:7}"

fail=0
check() {
  local path="$1" needle="$2" body
  if body="$(fetch "${base}/${path}")" && grep -qF -- "$needle" <<<"$body"; then
    echo "✓ /${path} — «${needle}»"
  else
    echo "✗ /${path} — «${needle}» олдсонгүй" >&2
    fail=1
  fi
}

check "" "Үрчилье"
check "demoPetListings.js" "function"
check "petFilters.js" "function"

if printf '%s' "$version" | grep -q '"account": true'; then
  check "account/" 'id="login-form"'
  check "account/js/auth-core.js" "createStore"
  check "account/js/app.js" "UrchilyeAuth"
  check "account/css/styles.css" ":root"
fi

exit "$fail"
