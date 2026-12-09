#!/usr/bin/env bash
# Үрчилье — нэг git хувилбараас (commit, tag, branch) байршуулах статик сайт угсарна.
#
#   build-site.sh <git-ref> <гаралтын-хавтас> <staging|production>
#
# Гаралтын бүтэц:
#   <out>/index.html, *.js   ← app/catalog (амьтдын зарлалын каталог)
#   <out>/account/           ← course_labs/lab11-ui (нэвтрэх, бүртгүүлэх)
#   <out>/version.json       ← аль commit байршсаныг smoke test шалгана
set -euo pipefail

ref="${1:?git ref өгнө үү}"
out="${2:?гаралтын хавтас өгнө үү}"
env_name="${3:?staging эсвэл production}"

case "$env_name" in
  staging|production) ;;
  *) echo "Орчны нэр staging эсвэл production байна: $env_name" >&2; exit 2 ;;
esac

sha="$(git rev-parse --verify "${ref}^{commit}")"
short="${sha:0:7}"
src="$(mktemp -d)"
trap 'rm -rf "$src"' EXIT

# Тухайн хувилбарын файлуудыг ажлын хавтсанд хүрэлгүйгээр гаргаж авна
git archive "$sha" app/catalog course_labs | tar -x -C "$src" 2>/dev/null \
  || git archive "$sha" app/catalog | tar -x -C "$src"

mkdir -p "$out"
for f in index.html demoPetListings.js petFilters.js petListingPrice.js; do
  cp "$src/app/catalog/$f" "$out/$f"
done

has_account=false
if [[ -f "$src/course_labs/lab11-ui/index.html" ]]; then
  has_account=true
  mkdir -p "$out/account"
  cp -R "$src/course_labs/lab11-ui/index.html" "$src/course_labs/lab11-ui/css" "$src/course_labs/lab11-ui/js" "$out/account/"
  # Репо доторх зам (../../app/catalog/index.html) → байршсан сайтын зам (../)
  sed -i 's#\.\./\.\./app/catalog/index\.html#../#g' "$out/account/index.html"
  # Каталогийн дээд цэсэнд нэвтрэх холбоос нэмнэ
  sed -i 's#<a href="\#listings-title">Амьтдын зарлал</a>#&\n          <a href="./account/">Нэвтрэх</a>#' "$out/index.html"
fi

if [[ "$env_name" == "staging" ]]; then
  # Staging-ийг хайлтын системд бүртгүүлэхгүй, дэлгэц дээр ялгаатай харагдуулна
  for page in "$out/index.html" "$out/account/index.html"; do
    [[ -f "$page" ]] || continue
    sed -i 's#<meta charset="UTF-8">#&\n    <meta name="robots" content="noindex">#' "$page"
  done
  sed -i "s#<span class=\"demo-label\">[^<]*</span>#<span class=\"demo-label\" style=\"background:\#fff4d6;border-color:\#f0d48a;color:\#7a5300\">Staging · ${short}</span>#" "$out/index.html"
fi

cat > "$out/version.json" <<JSON
{
  "environment": "${env_name}",
  "commit": "${sha}",
  "shortCommit": "${short}",
  "ref": "${ref}",
  "account": ${has_account},
  "builtAt": "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
}
JSON

echo "✓ ${env_name}: ${short} → ${out} (account: ${has_account})"
