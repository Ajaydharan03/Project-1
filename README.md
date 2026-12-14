# FullCa — Curated Menswear Studio & AI Virtual Try-On

FullCa is a luxury menswear e-commerce single-page web application with an integrated **Create My Look** AI Virtual Fitting Studio powered by Cloudflare Workers AI (`@cf/black-forest-labs/flux-2-dev`).

## Highlights
- **Storefront & PWA**: Home editorial hero carousel, 3D occasion wheel, Explore catalog & ready-made 5-piece outfits, Build Your Own Outfit studio, My Wardrobe physics hanger rail, Premium Atelier showcase, Myntra-style login/account/bag/checkout flows, and mobile PWA support (`manifest.json`, `sw.js`).
- **AI Virtual Fitting (`#create`)**:
  - Upload a photo (`#fi` / `#mimg`) and select Shirt, Pant, Footwear, Watch, and Chain pieces.
  - Client-side `<= 512×512` PNG conversion, live loading indicator, Before/After comparison toggle, and watermarked PNG export (`fullca-outfit.png` with `FullCa · AI Studio` corner badge).
  - Dual-layer 3-try freemium gate (browser `localStorage` + deterministic `X-Device-Id` fingerprint + server-side `tryon_usage.json` persistence by device ID & IP) with FullCa Pro modal.

## Local Development (`serve_fullca.py`)

Set your Cloudflare credentials as environment variables (never hardcode them), then start the local server:

```powershell
$env:CF_ACCOUNT_ID = "your-cloudflare-account-id"
$env:CF_API_TOKEN  = "your-cloudflare-api-token"
python serve_fullca.py
```

Open `http://localhost:8000/` in your browser.
- Static files are served from the repository root (`/` serves `FullCa — Men’s Edit.html`).
- `POST /api/tryon` forwards multipart requests to Cloudflare Workers AI (`@cf/black-forest-labs/flux-2-dev`) and persists free-tier usage counts in `tryon_usage.json`.
- `GET /api/tryon/usage` returns remaining tries; `POST /api/tryon/reset` resets local demo tries on localhost/LAN.

## Production Deployment (Cloudflare Workers AI)

The `fullca-tryon/` folder contains a production-ready Cloudflare Worker using the native `AI` binding (`wrangler.jsonc`):

```bash
cd fullca-tryon
npx wrangler login
npx wrangler deploy
```

Then update `TRYON_API_URL` at the top of the `<script>` tag in `FullCa — Men’s Edit.html`:

```js
const TRYON_API_URL = 'https://fullca-tryon.<your-subdomain>.workers.dev/api/tryon';
```
