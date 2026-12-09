#!/usr/bin/env bash
# GitHub Pages нэг репод нэг л сайттай тул хоёр орчныг нэг artifact-д угсарна:
#   /           ← production (баталгаажсан хувилбар)
#   /staging/   ← staging (main-ийн сүүлийн commit)
#
#   assemble-pages.sh <production-ref|""> <staging-ref> <гаралтын-хавтас>
#
# production-ref хоосон бол (анхны байршуулалт) production-д түр хуудас тавина.
set -euo pipefail

prod_ref="${1-}"
staging_ref="${2:?staging ref өгнө үү}"
out="${3:?гаралтын хавтас өгнө үү}"
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

rm -rf "$out"
mkdir -p "$out"

if [[ -n "$prod_ref" ]]; then
  bash "$here/build-site.sh" "$prod_ref" "$out" production
else
  cat > "$out/index.html" <<'HTML'
<!DOCTYPE html>
<html lang="mn">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Үрчилье — удахгүй</title>
  <style>
    body { margin: 0; min-height: 100vh; display: grid; place-items: center; padding: 24px;
      font-family: "Segoe UI", system-ui, sans-serif; background: #fffaf3; color: #1f2f27; text-align: center; }
    .box { max-width: 440px; }
    .mark { font-size: 3rem; }
    h1 { color: #1e5039; margin: 8px 0; }
    a { color: #2f7a55; font-weight: 700; }
  </style>
</head>
<body>
  <div class="box">
    <div class="mark">🐾</div>
    <h1>Үрчилье удахгүй нээгдэнэ</h1>
    <p>Production хувилбар хараахан батлагдаагүй байна. Туршилтын хувилбарыг <a href="./staging/">staging</a> орчинд үзэж болно.</p>
  </div>
</body>
</html>
HTML
  printf '{\n  "environment": "production",\n  "commit": "",\n  "account": false,\n  "placeholder": true\n}\n' > "$out/version.json"
  echo "✓ production: түр хуудас (батлагдсан хувилбар алга)"
fi

bash "$here/build-site.sh" "$staging_ref" "$out/staging" staging

# GitHub Pages-ийн Jekyll боловсруулалтыг унтраана
touch "$out/.nojekyll"
