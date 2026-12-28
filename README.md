# vitacrypt.xyz

Source of the [VitaCrypt](https://vitacrypt.xyz) website. VitaCrypt reads eight kinds of health data as one profile, and its Lab Agent follows up on blood tests. The app itself is in a private repository; you can try it in the [demo](https://app.vitacrypt.xyz/demo) (fictional person, synthetic data, no sign-up).

## Pages

| File | Address | What it covers |
|---|---|---|
| `index.html` | [/](https://vitacrypt.xyz) | Home page |
| `agent.html` | [/agent](https://vitacrypt.xyz/agent) | The Lab Agent, step by step, with a video |
| `platform.html` | [/platform](https://vitacrypt.xyz/platform) | Data sources and how research is checked |
| `data.html` | [/data](https://vitacrypt.xyz/data) | What the app stores, what it sends and to whom |
| `invite.html` | [/invite](https://vitacrypt.xyz/invite) | Request form for an invitation |
| `pricing.html` | [/pricing](https://vitacrypt.xyz/pricing) | Free plan and subscription |
| `terms.html`, `privacy.html`, `refund.html` | [/terms](https://vitacrypt.xyz/terms), [/privacy](https://vitacrypt.xyz/privacy), [/refund](https://vitacrypt.xyz/refund) | Legal pages, generated: see below |
| `investor.html` | [/investor](https://vitacrypt.xyz/investor) | For investors |
| `blog.html`, `blog/` | [/blog](https://vitacrypt.xyz/blog) | Articles, generated from `blog-src/` |
| `press.html` | [/press](https://vitacrypt.xyz/press) | Descriptions, screenshots and logos |

## Stack

Static HTML with one stylesheet (`assets/site.css`) and one script (`assets/site.js`), no build step except the blog. The site runs on Cloudflare Pages. Forms and a few page routes are Pages Functions in `functions/`.

## Blog

Each article is one Markdown file in `blog-src/`. One command (Python 3.8+, no packages) writes `blog.html`, `blog/<slug>.html` and the blog parts of `sitemap.xml` and `llms.txt`. Never edit those by hand. The "Subscribe by email" link on `/blog` and under every article comes from `SUBSCRIBE` in `build.py`.

To add an article:

1. Put its pictures in `img/blog/<name>/`. The cover is a PNG, JPEG or WebP, 1200x630.
2. Create `blog-src/<slug>.md`; the file name becomes the address `/blog/<slug>`:

   ```
   ---
   title: Title of the article
   date: 2027-01-31
   description: One or two sentences for search and link previews, up to 160 characters.
   cover: /img/blog/<name>/cover.png
   original: https://example.com/article
   note: A remark shown above the text.
   updated: 2027-02-01
   ---
   ## An opening line that starts with ## becomes the lead under the title

   ### Section heading

   Text with **bold**, *italic*, `code` and [links](https://vitacrypt.xyz/agent).

   ![What the picture shows](/img/blog/<name>/picture.webp)

   *Caption: an italic line right after the picture.*
   ```

   `original`, `note` and `updated` are optional; leave the line out when not needed. Without `original` the article belongs to this site and its canonical points to itself. With `original` the page says where it was first published and the canonical points there; add `canonical: self` when this site is the main version.
3. Run `python3 blog-src/build.py`. It stops with a message if a field, a picture or a kind of formatting is wrong. Supported: headings, paragraphs, pictures, lists that start with `- ` or `1. `, quotes (`> `), and `@video /media/<file>-demo-<name>.mp4` with its `.en.vtt` and `-poster-` files. No tables and no raw HTML.
4. Commit the source together with the generated files, deploy a preview, check it on a phone and a desktop width, merge, deploy production.

There is no scheduling: a merged article goes live with the next production deploy, so merge on the publication day.

The blog takes its header and footer from `press.html`. After changing those there, or bumping a version of `site.css`, run the command again. When `assets/blog.css` changes, raise its `?v=` in `blog-src/build.py`.

## Deploy

```bash
./deploy-pages.sh        # preview
./deploy-pages.sh main   # production
```

Both need `CLOUDFLARE_API_TOKEN` in the environment.
