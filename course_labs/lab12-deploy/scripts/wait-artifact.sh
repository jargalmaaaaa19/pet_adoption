#!/usr/bin/env bash
# GitHub Actions artifact-ийг бүртгэж дуустал хүлээнэ.
# deploy-pages нь artifact-ийг жагсаалтаас хайдаг бөгөөд дөнгөж upload хийсэн artifact
# жагсаалтад хэдэн секундын дараа гарч ирдэг тул шууд хайвал "No artifacts named ..." алдаа гарна.
#
#   wait-artifact.sh <owner/repo> <run_id> <artifact-нэр> [хүлээх-секунд]
# GH_TOKEN орчны хувьсагч шаардлагатай (actions: read эрхтэй).
set -euo pipefail

repo="${1:?owner/repo өгнө үү}"
run_id="${2:?run_id өгнө үү}"
name="${3:?artifact-ийн нэр өгнө үү}"
timeout="${4:-120}"

deadline=$(( $(date +%s) + timeout ))
while :; do
  count="$(gh api "repos/${repo}/actions/runs/${run_id}/artifacts?name=${name}&per_page=100" \
    --jq "[.artifacts[] | select(.name == \"${name}\" and .expired == false)] | length" 2>/dev/null || echo 0)"
  if [[ "$count" -ge 1 ]]; then
    echo "✓ ${name} artifact бэлэн (${count})"
    exit 0
  fi
  if (( $(date +%s) > deadline )); then
    echo "::error::${name} artifact ${timeout} секундэд олдсонгүй"
    exit 1
  fi
  echo "… ${name} хүлээж байна"
  sleep 5
done
