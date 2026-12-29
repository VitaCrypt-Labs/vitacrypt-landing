#!/usr/bin/env bash
# Deploy static site + functions/ to Cloudflare Pages project vitacrypt-landing.
# Usage: CLOUDFLARE_API_TOKEN=... ./deploy-pages.sh [branch]   (branch=main → production)
set -euo pipefail
cd "$(dirname "$0")"
OUT=$(mktemp -d)
trap 'rm -rf "$OUT"' EXIT
# Same file set Vercel served: repo minus .vercelignore entries, functions, configs.
rsync -a --exclude-from=.vercelignore --exclude='.*' --exclude=api --exclude=functions \
  --exclude=vercel.json --exclude=deploy-pages.sh "./" "$OUT/"
CLOUDFLARE_ACCOUNT_ID=a7e9c308efff0b6c92c2b4a3fff30cf3 \
  npx --yes wrangler@4.144.0 pages deploy "$OUT" --project-name vitacrypt-landing --branch "${1:-preview}" --commit-dirty=true

# Tell Bing, DuckDuckGo and Yandex about the new version (IndexNow; the key is public by design).
if [ "${1:-preview}" = main ]; then
  python3 - "6ac948782717ab42f90a84dbe32672a6" <<'PY' | curl -sS -m 30 -o /dev/null -w 'IndexNow: HTTP %{http_code} (200 or 202 = accepted)\n' \
    -H 'Content-Type: application/json; charset=utf-8' --data-binary @- https://api.indexnow.org/indexnow || echo 'IndexNow: not sent'
import json, re, sys
urls = re.findall(r"<loc>([^<]+)</loc>", open("sitemap.xml", encoding="utf-8").read())
key = sys.argv[1]
print(json.dumps({"host": "vitacrypt.xyz", "key": key, "keyLocation": f"https://vitacrypt.xyz/{key}.txt", "urlList": urls}))
PY
fi
