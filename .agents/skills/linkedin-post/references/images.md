# Images for LinkedIn posts

A single, strong image helps a post travel. Use one when it adds a concrete
metaphor or a moment of visual relief, not as decoration. The image should feel
like the post: plain-spoken, specific, and a little offbeat.

## Dimensions

LinkedIn renders feed images differently depending on placement and device.
The documented recommendation for a link or feed image is **1200x627**
(1.91:1). Photo uploads accept aspect ratios from 3:1 to 4:5 and cap each file
at 5 MB. Prepare one image per post and upload it directly in the LinkedIn
composer.

| Layout   | Pixels    | Aspect ratio | Use when |
|----------|-----------|--------------|----------|
| Landscape | 1200x627 | 1.91:1 | Default. Best for link and standard in-feed display. |
| Square    | 1200x1200 | 1:1 | A single object or portrait that reads small. |
| Portrait  | 1080x1350 | 4:5 | Tall scenes, or a photo-first post that should fill more mobile feed space. |

Rules of thumb:

- **Default to 1200x627.** It is the safest feed size and leaves room for
  LinkedIn's chrome. Switch to portrait when the subject genuinely benefits
  from the extra vertical space.
- Export **JPG**, sRGB, quality 80-85. Keep the file **under 5 MB**.
- Avoid text in the image. It shrinks and looks like an ad.
- Keep the subject near the center and leave breathing room; LinkedIn crops
  previews on some clients.
- The site's blog banner is a separate, narrower image (roughly 950x300). Do not
  reuse the LinkedIn image as `bannerimg:` unless it also looks right at that
  size.

## Finding an image

Start with a concrete noun from the post, not an abstract feeling. For a post
about agentic coding, search for "printing press", "workshop", "loom", or
"assembly line" before "artificial intelligence". Concrete images date better
and avoid generic robot-and-circuit-board stock.

Good sources, in order of preference:

1. **Unsplash** - free under the Unsplash License, large library, and the
   existing posts already credit Unsplash photographers.
2. **Pexels** and **Pixabay** - free licenses, good fallbacks.
3. **Wikimedia Commons** - use only CC0 or CC BY images, and follow the
   attribution terms exactly.

When searching Unsplash:

- Open the individual photo page. Confirm it says **"Free to use under the
  Unsplash License"**. Unsplash+ results are paid and use a different license.
- Prefer photos that are at least 1600 px wide so the resize has pixels to
  work with.
- Skip images with prominent logos, trademarks, or identifiable people who
  could be read as endorsing the post.
- Check the photo page URL, photographer name, and username. Record them.

If `UNSPLASH_ACCESS_KEY` is set, the skill can search the official API:

```bash
.opencode/skills/linkedin-post/scripts/search-unsplash.sh "printing press"
```

Otherwise browse [unsplash.com](https://unsplash.com) directly. Do not scrape
search results.

## Licenses and credit

- **Unsplash License:** free for commercial and noncommercial use, no
  permission needed. Attribution is not required, but this site credits the
  photographer. You may not sell unmodified copies of a photo or build a
  competing image service from it.
- **Pexels / Pixabay:** similar free-use terms; check the current license page.
- **Wikimedia Commons:** CC0 needs no credit; CC BY requires the photographer,
  license name, and a link to the license. Do not use "non-commercial" or
  "no-derivatives" images.
- **Never** use an image whose license you have not verified, a screenshot of
  someone else's work, or a company logo without permission.

Record the credit in the post front matter:

```yaml
linkedinimage: /img/linkedin/2026-07-14-slug.jpg
photographer: Jane Doe
photographerurl: https://unsplash.com/@janedoe
```

When the photographer is unknown or the image is not from a stock library,
still add a source URL in the body or a `sourceurl:` field. Do not invent a
credit.

## Preparing the file

Save LinkedIn images under `img/linkedin/` as
`YYYY-MM-DD-slug.jpg`. Run the resize script from the repository root:

```bash
.opencode/skills/linkedin-post/scripts/prepare-linkedin-image.sh \
  /path/to/downloaded-photo.jpg \
  img/linkedin/2026-07-14-slug.jpg
```

It center-crops to 1200x627, strips metadata, converts to sRGB JPG, and checks
the 5 MB limit. Choose another layout when needed:

```bash
# square
... prepare-linkedin-image.sh source.jpg img/linkedin/slug-square.jpg square

# portrait
... prepare-linkedin-image.sh source.jpg img/linkedin/slug-portrait.jpg portrait
```

The script accepts an `https://` URL as well as a local path. Prefer a local
download so you can inspect the image before publishing.

## Checklist

- [ ] The image is concrete and tied to the post's argument.
- [ ] The license is verified on the photo's own page.
- [ ] Photographer and source URL are recorded in front matter.
- [ ] The image is 1200x627 (or a deliberate square/portrait alternative).
- [ ] The file is a JPG under 5 MB with no embedded metadata.
- [ ] No logos, text overlays, or implied endorsements.
- [ ] The same image works if LinkedIn crops the edges.
