# Affiliate site (no API needed)

A static AliExpress affiliate site. You edit **products.csv**; GitHub rebuilds and publishes the site automatically.

## How the automation works

1. You add or edit a row in `products.csv` (you can do this from the GitHub website or app).
2. GitHub Actions runs `build.py`, which creates every page (home, categories, product pages, disclosure, privacy, sitemap).
3. The site is deployed to GitHub Pages. This also runs every Monday and when you press "Run workflow".

## One-time setup

1. Create a GitHub repository (public) and upload all files from this folder, keeping the `.github/workflows/deploy.yml` path.
2. Go to **Settings > Pages** and set **Source** to **GitHub Actions**.
3. Go to the **Actions** tab, open "Build and deploy site" and press **Run workflow**.
4. Your site appears at `https://YOUR-USERNAME.github.io/YOUR-REPO/`.

## Adding a product

1. In AliExpress Portals open **Link Generator** (Tracking ID: Abycliq), paste the product link and copy the tracking link.
2. Open `products.csv` on GitHub and press the pencil icon to edit.
3. Add a line:

```
"Product title","https://image-url.jpg","approx. $10","https://s.click.aliexpress.com/e/_yourlink","Category","One or two sentences."
```

Rules:
- Wrap each field in double quotes.
- The image URL is optional (leave it empty). To get one, open the product on AliExpress, long-press the main photo and copy the image address.
- Use a short, consistent category name. Each category gets its own page.
- Delete the sample rows (they contain `REPLACE_ME`).
- Commit the change. The site updates in about a minute.

## Customising

Edit `config.json` for the site name, tagline and contact email.

## Good to know

- Prices are not fetched automatically (that needs the API), so use "approx." and the button says "Check price on AliExpress".
- Keep the disclosure notice on the site. It is required by affiliate rules.
- When your Open Platform API access is approved, `build.py` can be extended to fetch product data automatically.
