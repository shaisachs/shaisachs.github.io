---
name: linkedin-post
description: Use when drafting, editing, or publishing a LinkedIn post for this site, including the LinkedIn-ready body, front matter, image selection and resizing, and `linkedinpost` URL. Applies the voice and structure of the posts in `_posts` that are cross-posted to LinkedIn.
---

# LinkedIn post

Draft a LinkedIn post in the voice of this site's author, using the existing
LinkedIn cross-posts in `_posts` as the model. In this repository, the body of
a post is written to double as the LinkedIn copy, so the same text usually
appears both on the blog and on LinkedIn.

Read `references/style-guide.md` before writing. It is the source of truth for
voice, structure, length, formatting, and front matter. Read
`references/images.md` before choosing an image. It covers dimensions,
licensing, credit, and resizing.

## When to use

- The user asks for a LinkedIn post, a social post, or "something to post on
  LinkedIn."
- The user has a blog draft and wants a LinkedIn-ready version.
- The user wants an existing draft checked against the house style.

## Inputs to gather

Before drafting, collect (or confirm) the following. Ask only for what is
missing and genuinely needed; do not invent details.

- **Topic and thesis** - the one idea the post argues.
- **Personal hook** - what the author tried, built, read, noticed, or is
  wrestling with. First person is required.
- **Concrete specifics** - real tools, models, people, books, posts, and links.
- **The twist** - the counterintuitive or surprising angle, if there is one.
- **Call to action** - usually an invitation for readers to share their own
  experience.
- **Image direction** - an optional concrete noun or scene from the post to
  search for. If the user has no preference, propose one or two directions
  rather than defaulting to generic AI imagery.
- **Slug and publish date** - only needed when writing a file into `_posts`.

If the user gives only a topic, ask a couple of sharp questions about their own
experience and what they want readers to take away. Do not fabricate an
anecdote on their behalf.

## Workflow

1. **Read the style guide.** Open `references/style-guide.md`. Skim two or three
   recent `_posts` that carry a `linkedinpost:` field for calibration.
2. **Write the title.** Short, human, and slightly offbeat. Prefer the
   counterintuitive angle. See "Titles" in the style guide.
3. **Draft the arc.**
   - Hook: a personal anecdote, a provocative claim, or a direct question.
   - Thesis: one core insight, stated plainly, ideally with a twist.
   - Development: three to six short paragraphs with concrete detail, names,
     and inline links. Use a numbered list only when describing a sequence.
   - Reflection: zoom out to the implication for the industry or the craft.
   - Closer: a forward-looking note or a genuine invitation to the reader.
4. **Tighten to length.** Aim for roughly 1,800-3,000 characters in the body.
   Hard cap is 3,000 characters so the post fits LinkedIn. Cut throat-clearing,
   repeated points, and generic hype before cutting specifics.
5. **Choose and prepare an image.** Unless the user wants a text-only post,
   find one concrete image that reinforces the argument. Read
   `references/images.md` and follow it:

   - Search a concrete noun, not an abstract theme. With an Unsplash API key
     you can use the helper:

     ```bash
     UNSPLASH_ACCESS_KEY=... \
       .opencode/skills/linkedin-post/scripts/search-unsplash.sh "printing press"
     ```

     Otherwise browse Unsplash directly and open each photo page.
   - Verify the license on the photo page. Record the photographer and photo
     URL; never invent a credit.
   - Download the image locally, inspect it, then resize to the default
     1200x627 landscape:

     ```bash
     .opencode/skills/linkedin-post/scripts/prepare-linkedin-image.sh \
       path/to/downloaded.jpg img/linkedin/YYYY-MM-DD-slug.jpg
     ```

     Use the optional `square` or `portrait` layout only when the subject
     needs it. The script center-crops, strips metadata, and enforces the 5 MB
     limit.
6. **Run the checker.** From the repository root:

   ```bash
   .opencode/skills/linkedin-post/scripts/check-linkedin-post.sh path/to/post.md
   ```

   It reports the body length, paragraph count, links, questions, and flags
   em dashes, hashtags, emoji, and other departures from house style. When the
   front matter names a `linkedinimage:`, it also checks that the file exists,
   uses an approved size, and stays under 5 MB. Fix what it flags or explain
   why the exception is intentional.
7. **Add front matter** if writing a file into `_posts`. Field order:

   ```yaml
   ---
   title: "Short human title"
   layout: post
   date: YYYY-MM-DD HH:MM
   linkedinpost: <full LinkedIn URL, once published>
   linkedinimage: /img/linkedin/YYYY-MM-DD-slug.jpg
   photographer: Photographer Name
   photographerurl: <photo page or photographer profile URL>
   ---
   ```

   The filename is `YYYY-MM-DD-slug.md`. Omit `linkedinpost` until the post is
   actually live, or leave the existing URL when editing a published post. Omit
   the image fields for a text-only post.
8. **Self-review** against the checklists at the end of the style guide and the
   image reference.

## Rules

- Do not invent experiences, quotes, metrics, or links. If a specific is
  missing, leave a clear placeholder such as `[LINK]` and flag it.
- Match the author's voice: first person, curious, warm, honest about
  setbacks, and never preachy.
- Prefer plain punctuation. Use a spaced hyphen ` - ` for an aside, not an em
  dash. No hashtags, emoji, or @-mentions.
- One big idea per post. Do not try to cover a topic exhaustively.
- Link inline with descriptive anchor text; never paste a bare URL as the
  anchor.
- Use only images whose license you verified on the source page. Unsplash+
  images and "all rights reserved" photos are off limits. Keep photographer
  credit and source URLs accurate.
- Do not use company logos, screenshots of someone else's work, or identifiable
  people in a way that implies endorsement.
- When editing, preserve the author's meaning and phrasing. Improve structure,
  clarity, and style; do not rewrite their argument.

## Output

When asked for a draft only, return the title and the body, ready to paste,
plus either the prepared image path or the recommended image and credit.
When asked to add it to the site, create `_posts/YYYY-MM-DD-slug.md` with the
front matter above, save the image under `img/linkedin/`, and report the post
path, image path and dimensions, and the character count. Do not commit unless
the user asks.
