# LinkedIn Post Style Guide

This guide describes the style of the posts in `_posts` that are cross-posted
to LinkedIn. In this repository a post's body is written to serve as both the
blog copy and the LinkedIn copy, and the front matter records the published
LinkedIn URL in a `linkedinpost:` field. Use this guide when drafting a new
post or rewriting an existing one for LinkedIn.

The observations below come from the LinkedIn-tagged posts in `_posts`
(roughly the 2025-2026 AI and software-engineering posts), which are the best
model for the current voice.

## What a post is

One post makes one argument. It is a first-person account of something the
author tried, built, read, or noticed, tied to a single insight about software
or AI-assisted development. It is short enough to read on a phone, concrete
enough to be useful, and honest enough to admit what is still unresolved.

## Voice and persona

- **First person, always.** Write as "I". Anchor the post in lived experience:
  "Lately I've been wrestling with the developer experience for headless
  coding", "I've recently started ditching Lucidchart diagrams", "My software
  printing press project reached a nice milestone this week."
- **Learned out loud.** Show the process, not just the conclusion. Share what
  worked, what did not, and what is still uncertain: "I haven't gotten there
  but it seems like an obvious tweak", "I'm not really sure!", "I admit I only
  have pretty thin thoughts right now."
- **Honest about limits.** Call out catches and failures rather than sanding
  them down. Credibility comes from naming the tradeoff.
- **Curious, not preachy.** Favor "I think", "I suspect", "I hope", "I'd love
  to see" over confident declarations. Reserve certainty for the thesis.
- **Warm and informal, but crisp.** Colloquial energy is welcome ("Rinse and
  repeat!", "Holy geez it is so much fun!"), while the prose stays grammatical
  and technical underneath.
- **Contractions everywhere.** "It's", "we're", "don't", "I've" - the voice is
  conversational.
- **Self-aware, lightly funny.** A dry aside or a self-deprecating line is on
  brand: "agents don't get annoyed! Or if they do they don't mention it."
  Avoid jokes that undercut the argument.

## Structure

Most posts run 1,300-3,000 characters (hard cap 3,000) and follow a five-beat
arc:

1. **Hook.** Open with a personal anecdote, a provocative claim, or a direct
   question that a busy reader cannot scroll past. The first sentence often
   *is* the thesis: "The next crisis in software will be alienation." "It's not
   the size of the context window, it's the cohesion of what's inside."
2. **Thesis.** State one core insight plainly, ideally with a twist:
   "the disruptive technology isn't agentic coding. It's the software no one
   cares about." "You could (greatly) simplify software engineering into two
   acts."
3. **Development.** Build the argument with concrete examples, sources, and
   lived detail. Short paragraphs, one to three sentences each. Use a numbered
   list only when walking through a sequence or framework.
4. **Reflection.** Zoom out to the broader implication for the industry, for
   engineers, or for the author's own practice.
5. **Closer.** End with a forward-looking note, an open question, or a direct
   invitation: "I'd love to hear what you're doing and finding useful!", "I'd
   be curious to hear from you - are you thinking through this challenge?"

Not every post needs all five beats explicitly, but every post has a hook, a
thesis, and a closing that invites the reader in.

## Openings

The strongest openings in the current posts do one of these:

- **Lead with the thesis.** "The next crisis in software will be alienation."
- **Ask a question.** "What is your product's red line? What are the things it
  must never, never do?" "Will generative AI be for software what the printing
  press was for writing?"
- **Open on a scene.** "Lately I've been wrestling with..." "My software
  printing press project reached a nice milestone this week..."
- **Quote the discourse, then react.** "Everyone is talking about Ankit Jain's
  great piece... and with good reason!"

Avoid throat-clearing ("In today's fast-moving world..."), dictionary
definitions, and long wind-ups before the point.

## Closings

Roughly half the posts end with an exclamation point, and about a third end
with a direct invitation to the reader. Common closers:

- **Invite a reply.** "I'd love to hear yours!", "please share if you have
  any!", "I'd be curious to hear from you - are you thinking through this
  challenge?"
- **Look forward.** "I hope you'll join me for the adventure!", "Should be
  interesting to see how the developer experience changes over time."
- **Land the point.** "All the best tooling in the world is useless if no
  one's using it!"

Do not end on a generic "thoughts?" or a salesy call to action.

## Length and formatting

- **Length:** aim for 1,800-3,000 characters of body text. The current
  LinkedIn-tagged posts mostly fall between 1,800 and 3,000; a few shorter
  link/announcement posts run 1,300-1,800. Never exceed 3,000 characters; that
  is the practical LinkedIn limit here and the guide's hard cap. A few older
  posts run over (the Mermaid post is the longest at roughly 4,900), but treat
  those as outliers rather than the target.
- **Paragraphs:** short. One to three sentences. Leave a blank line between
  paragraphs for readability.
- **Punctuation:** use a spaced hyphen ` - ` for an aside, as the existing
  posts do. Do not use em dashes (`—`) or en dashes (`–`). Use semicolons and
  parentheses sparingly.
- **Emphasis:** the prose carries the post. Avoid headings, bold, and italics
  in the body. Reserve them for the title or for an occasional quoted line.
- **Lists:** numbered lists for a sequence or framework (a canonical example is
  the six-step headless-devex rollout); bullet lists for a set of items. Use
  them rarely.
- **Questions:** rhetorical questions are common and effective - about two
  thirds of posts contain at least one. Use them to create momentum, not to
  pad.
- **Links:** link inline with descriptive anchor text, e.g. "[Code
  Mode](https://blog.cloudflare.com/code-mode/)". Most posts include at least
  one link. Never use a bare URL as the anchor text.
- **No hashtags, no emoji, no @-mentions.** The posts use none of these,
  with one historical exception: an early "AI CodeGen Productivity Primer" used
  a few emoji as section bullets. Treat that as the exception, not the model;
  new posts should use plain prose.

## Titles

- Short, human, and slightly offbeat. Single evocative words work well
  ("Alienation", "Mermaid", "Lovable"), as do compound titles ("Software
  printing press: tool calls", "Agentic code review framework").
- Prefer the counterintuitive or arresting angle over the descriptive one.
- Title case is common but not rigid; sentence case is fine.
- In front matter, quote the title when it contains a colon or other YAML
  punctuation.

## Front matter

Jekyll-style, in this order where present:

```yaml
---
title: "Short human title"
layout: post
date: 2026-07-14 18:00
linkedinpost: https://www.linkedin.com/posts/...
---
```

- `title:` - quoted, short, punchy.
- `layout: post` - always.
- `date:` - `YYYY-MM-DD HH:MM` in 24-hour time, roughly the publish time.
- `linkedinpost:` - the full LinkedIn post URL once published. Omit it on an
  unpublished draft, or keep the existing value when editing a published post.
- `linkedinimage:` - optional path to the resized image to attach in the
  LinkedIn composer, e.g. `/img/linkedin/2026-07-14-slug.jpg`. See
  `references/images.md` for dimensions and licensing.
- Optional banner fields, when a header image is used:
  `bannerimg:`, `photographer:`, `photographerurl:`.
- The `photographer:` and `photographerurl:` fields credit the image whether it
  is used as a blog banner, a LinkedIn image, or both. Use the photo's own page
  as the URL when one exists.

Filenames are `YYYY-MM-DD-slug.md`, with a short kebab-case slug.

## Content and topics

- **Recurring themes:** agentic coding, AI developer enablement, headless
  coding, developer experience, skills / `SKILL.md` design, evaluation (lead
  time to change versus token spend), context engineering, spec-driven
  development, and the "software printing press."
- **Concrete over abstract.** Name the real tools, models, services, and people
  used: Codex, Jenkins, Ollama, Hetzner, Linear, Spotify API, Lovable, GitHub,
  Mermaid, Cloudflare Code Mode, GitHub Spec Kit.
- **Ground ideas in sources.** Cite the people, books, and posts that shaped
  the thinking, with inline links: Paul Graham, Clayton Christensen, Ankit
  Jain, Mo Bitar, Laura Tacho, Simon Willison, Ken Segall, Sean Grove.
- **One big idea per post.** Earn a single claim; do not survey a field.

## Opening and closing examples

Openings:

> The next crisis in software will be alienation.

> It's not the size of the context window, it's the cohesion of what's inside.

> What is your product's red line? What are the things it must never, never
> do?

> Lately I've been wrestling with the developer experience for headless
> coding. This paradigm offers a lot of advantages to IDE-based coding - but
> it's not easy to adopt!

Closings:

> I'd love to hear what you're doing and finding useful!

> I'd be curious to hear from you - are you thinking through this challenge?
> What's your game plan?

> All the best tooling in the world is useless if no one's using it!

> I hope you'll join me for the adventure!

## Guardrails

- Do not invent details, stories, quotes, metrics, or links. If a specific is
  missing, leave a `[LINK]` or `[DETAIL]` placeholder and flag it.
- Do not use dangling modifiers; put a noun after the word "this".
- Avoid repetition unless it is deliberate and used for effect.
- Avoid hype language and buzzword salad ("game-changer", "revolutionary",
  "unlock the power of"). The posts are enthusiastic but plain-spoken.
- Do not sand down the author's uncertainty. Hedges are part of the voice.
- Stay under 3,000 characters; trim before you add.
- Keep the author's meaning when editing. Improve structure and clarity; do not
  substitute a different argument.

## Checklist before publishing

- [ ] Does it open with a hook that stops a busy reader?
- [ ] Is there one clear thesis, ideally with a twist?
- [ ] Is it genuinely first person and honest about setbacks?
- [ ] Are real tools, people, or sources named and linked inline?
- [ ] Does it end with a forward-looking note or a real invitation?
- [ ] Is the body 1,800-3,000 characters (never over 3,000)?
- [ ] Are paragraphs short, and is the punctuation plain (spaced hyphen, no em
      dash)?
- [ ] Are there no hashtags, emoji, or @-mentions?
- [ ] Is the front matter complete and consistent, with the filename
      `YYYY-MM-DD-slug.md`?
