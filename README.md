# celiaburch.studio

Portfolio for Celia Burch. Plain HTML, CSS and a little JavaScript. No framework, no build step.

## Preview locally

```bash
python3 -m http.server 8080 --directory public
```

Then open http://localhost:8080

## Structure

```
public/                 Everything Netlify publishes
  index.html            Home: hero, filterable project grid, about teaser
  work/<project>/       One folder per project page
  about/  contact/      About and contact pages
  css/style.css         All styles. Colors and type sizes are tokens at the top.
  js/main.js            Scroll reveal and the discipline filter (optional)
  fonts/                Schibsted Grotesk and Libre Caslon Text (SIL Open Font License)
  img/work/<project>/   Exported WebP images
scripts/export.py       Crops the case study boards into WebP images
source-pdfs/            Your original PDFs (ignored by git, never published)
netlify.toml            Deploy settings
```

## Edit copy

Open the page in `public/` and change the text. Search for `[TODO` to find every placeholder.

## Add a project

1. Put the PDF board in `source-pdfs/<project-slug>.pdf`.
2. Add crop boxes for it to `CROPS` in `scripts/export.py`. Boxes are in PDF points: (left, top, right, bottom). Add blur boxes for anything private, like broker contact details. Add a 4:5 cover box to `COVERS` for the grid.
3. Run `python3 scripts/export.py --only <project-slug>`. You need `pdftoppm` (poppler) and Pillow.
4. Copy an existing project folder in `public/work/`, rename it, and swap the text and image paths. Keep the `width` and `height` on each image so the page does not jump while loading.
5. Add a card for it to the grid in `public/index.html`, with `data-tags` set to one or more of: `branding campaigns email environmental`.

## Images

The XD PDFs are flattened to 1920px wide, so that is the most detail they hold. The export script never upscales them.

For sharper images, export each board from Adobe XD as a PNG at 2x or 3x (File, Export, PNG, choose the scale) and save it as `source-pdfs/<project-slug>.png`. The script picks the PNG over the PDF automatically and scales every crop to match. Then run `python3 scripts/export.py` and update the `width` and `height` on any image whose size changed.

Each panel is saved as WebP at up to 2400px on the long edge, plus a 1200px version for phones when it is bigger than that. Each project also gets a 4:5 grid cover, set in `COVERS`. Everything below the fold uses `loading="lazy"`.

## Project page template

Every project page uses the same pieces, in this order: title and facts, a full width lead image, a statement (`.statement`), then numbered chapters. Inside a chapter, use `.full` for photos and full compositions, and `.plate` (with `.two` or `.three` for columns) for deliverables like emails, posters, ads and logos. Each page sets its accent color on `<article class="project" style="--accent:...">`.

## Deploy

Netlify builds from the `main` branch using `netlify.toml`. It publishes `public/` with no build command.
