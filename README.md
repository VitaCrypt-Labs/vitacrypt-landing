# vitacrypt.xyz

Source of the [VitaCrypt](https://vitacrypt.xyz) website. VitaCrypt reads eight kinds of health data as one profile, and its Lab Agent follows up on blood tests. The app itself is in a private repository; you can try it in the [demo](https://app.vitacrypt.xyz/demo) (fictional person, synthetic data, no sign-up).

## Pages

| File | Address | What it covers |
|---|---|---|
| `index.html` | [/](https://vitacrypt.xyz) | Home page |
| `agent.html` | [/agent](https://vitacrypt.xyz/agent) | The Lab Agent, step by step, with a video |
| `platform.html` | [/platform](https://vitacrypt.xyz/platform) | Data sources and how research is checked |
| `data.html` | [/data](https://vitacrypt.xyz/data) | What the app stores, what it sends and to whom |
| `beta.html` | [/beta](https://vitacrypt.xyz/beta) | Beta conditions and application form |
| `investor.html` | [/investor](https://vitacrypt.xyz/investor) | For investors |
| `press.html` | [/press](https://vitacrypt.xyz/press) | Descriptions, screenshots and logos |

## Stack

Static HTML with one stylesheet (`assets/site.css`) and one script (`assets/site.js`), no build step. The site runs on Cloudflare Pages. Forms and a few page routes are Pages Functions in `functions/`.

## Deploy

```bash
./deploy-pages.sh        # preview
./deploy-pages.sh main   # production
```

Both need `CLOUDFLARE_API_TOKEN` in the environment.
