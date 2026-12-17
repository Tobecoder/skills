---
name: chinese-comic-story-cards
description: Create or continue Chinese narrative story-card sets by turning audiobook, podcast, book, or long-form narration into a source-distilled title cover plus concise, ordered 3:4 standalone hand-drawn comic cards with story transitions, key numbers, and a closing quote. Always deliver a matching ordered chapter-copy document beside the images. Include user-supplied cards, filter broadcast boilerplate, and save the cards in numbered order. Not for whiteboard videos, slide decks, or unrelated single illustrations.
---

# Chinese Comic Story Cards

Use this skill when the user wants a Chinese narration, audiobook excerpt, podcast script, or long article turned into a reusable sequence of illustrated text cards, or wants to continue, revise, reorder, or save such a sequence.

## Editorial contract

- Preserve the source's narrative order, named people, years, quantities, causal relationships, and important quotations.
- Compress wording for card readability, but do not invent facts, numbers, motives, or outcomes. If a sentence is a faithful compression rather than a quotation, write it as narration rather than presenting it as a verbatim quote.
- Remove broadcast boilerplate such as “欢迎收听”, “感谢收听”, “第X集播讲完毕”, and similar host sign-offs. Keep substantive narration around those phrases.
- Treat images supplied by the user as real cards in the sequence. Do not regenerate or omit them unless the user asks for a replacement.
- Keep every card as its own 3:4 vertical image. Do not make a contact sheet, collage, or multi-card image unless the user explicitly requests one.
- Treat a dedicated cover as a separate asset from the opening story card unless the user explicitly designates an existing story image as the cover.
- Treat the cover title and subtitle as on-image copy. Preserve the user-approved cover title on the dedicated cover; for the current 金钱心理学第03章 collection, the locked cover title is “永不知足”.
- Treat story-card section headings as metadata, not on-image copy. Headings such as “派对上的对话” or “他永远没有的东西” may appear in filenames, `00_图文顺序.md`, and `00_章节文案.md`, but do not render them on cards 02 and later unless the user explicitly asks.

## Workflow

### 1. Parse and sanitize the source

Extract the actual story from the input before writing prompts. Separate:

- story events and characters;
- comparisons and changes in time or viewpoint;
- key numbers, dates, locations, and quotations;
- the central lesson and possible closing line.

Remove only speech-intro and speech-outro boilerplate. Keep details that establish the story or support its argument.

Also build a copy ledger before image generation: record the final cover copy, the exact intended Chinese text for every card, each card's narrative purpose, and its visual scene. Keep this ledger available while prompts are written.

Completion criterion: there is a short ordered outline containing the facts that must survive compression, plus a one-to-one copy ledger for every planned image.

### 2. Plan the card sequence and audit transitions

Use a natural sequence such as:

1. dedicated title cover;
2. opening story scene;
3. subsequent story beats in source order;
4. a transition whenever the subject, time, setting, or argument changes;
5.人物 or case comparison;
6. core viewpoint;
7. closing quote or takeaway.

### Dedicated cover rule

When the user asks for a cover, generate a separate title-focused card rather than reusing the first narrative scene. First read the complete source and identify its central conflict, contrast, or lesson. By default, distill that meaning into a concise short title plus a one-line subtitle; do not mechanically copy the chapter heading or book title when the source's main idea is more useful. As a readability guideline, keep the title around 6–14 Chinese characters and the subtitle around 8–20 characters, adjusting when the meaning requires it.

Treat user-supplied cover wording as a draft to refine unless the user explicitly locks it with wording such as “直接用这两句”, “文案固定”, or “原样使用”. When wording is not locked, briefly state the distilled cover copy in the progress update before generating it, then use the best source-faithful version without inventing facts. Do not add “第01集”, “金钱心理学”, author names, slogans, or other labels unless the user requests them. If the user explicitly locks two lines, reproduce only those two lines.

If the cover wording is revised after generation, regenerate or edit only the cover; keep the story cards unchanged, and update its filename or the order index only if the cover's subject label changes.

If a collection already starts with a story image, insert the new cover as `01_封面_主题.png`, rename the former first card to `02_故事_主题.png`, shift later filenames, and update `00_图文顺序.md`.

Do not jump directly from one completed case to a new person when the source is using the second person as a contrast. Insert a short bridge card using the source's own transition when available. A bridge should explain why the next person or idea is appearing, not add a new lesson.

Plan one main beat per card. Prefer 3–6 short lines of Chinese copy; split an overloaded beat instead of shrinking the text until it is difficult to read. Preserve high-impact numbers when they are part of the source's point.

Completion criterion: every planned card has a purpose, source position, concise copy, and a visual scene; no subject change is abrupt without a bridge; the copy ledger contains the same order and wording.

### 3. Generate or edit the cards

Use the built-in image-generation workflow for raster cards. The default visual system is:

- 3:4 vertical composition;
- hand-drawn manga/editorial illustration;
- cream or warm-white paper background;
- bold black handwritten Chinese text in the upper area;
- selective pale-yellow marker highlights;
- a single coherent scene below or around the text;
- consistent character appearance and visual language across the set.

For typography, use the user's approved reference card as the single source of
truth when one is provided. In this collection, the approved reference is
`第02集_没有人真的对钱失去理智_上_图文集合/10_研究_经历决定投资选择.png`:
medium-weight, slightly fine handwritten brush lettering, with varied strokes,
comfortable spacing, black text, and pale-yellow emphasis. Keep the cover in
the same typographic character; only its title size may be larger.

Use the collection's established fixed text layout. Keep the text zone,
alignment, hierarchy, margins, line spacing, and highlight treatment stable
across cards; do not switch to scene-driven or free-position text placement
unless the user explicitly requests a layout change. Let the illustration
adapt to the fixed text area, while avoiding faces, hands, and key actions.
The cover keeps its approved title and subtitle; cards 02 and later render
only their body copy, never their chapter headings or filename labels.

For each card, provide the exact intended Chinese copy in the image prompt and state that it must remain legible and free of unrelated text, logos, watermarks, borders, or extra panels. Use supplied or earlier cards as style references when continuity matters, while keeping the new card independent.

For an edit, first inspect the current local target. State the invariants explicitly:

- “remove only the requested words” means preserve the scene and all other copy;
- “keep the画面, re-layout text” means preserve the lower illustration and change only text position, size, spacing, or highlighting;
- “text unchanged” means copy the existing text verbatim, including punctuation.

Save edits non-destructively during generation. Replace the collection's canonical file only when the user has clearly requested the existing card be updated.

Completion criterion: each image is visually checked for the requested subject, correct text, 3:4 shape, readable layout, and continuity with adjacent cards.

### 4. Assemble and save a reusable collection

Choose the delivery directory in this order: the destination explicitly requested for the current task; the series-specific default below; otherwise the workspace `outputs` directory. Create one collection folder named like `<episode>_图文集合` there, preserving an existing collection's folder name when moving or continuing it. Use zero-padded, descriptive filenames in reading order:

- For the 金钱心理学 series, save completed collections under `D:\song\project\金钱心理学`. Put each episode or version in its own folder directly under this directory, including all ordered images, `00_章节文案.md`, `00_图文顺序.md`, and any generated reading page or prompt document. Keep intermediate files in the task's `work/` directory. Deliver the completed collection to this location before reporting completion.
- When moving a completed collection, check the exact source and destination for conflicts, preserve its filenames and relative links, and verify file counts and hashes at the destination. Report the new location. If the user requested a move, remove the source collection only after this verification succeeds.

`01_封面_主题.png`, `02_故事_事件.png`, `03_过渡_人物关系.png`

Include user-supplied images at the positions they occupy in the story. Do not put them in a separate appendix. When inserting a new card, renumber later cards and update the order list.

Add `00_图文顺序.md` containing the final count and ordered filenames. Keep the image files separate; the markdown index is optional support, not a replacement for the images.

Always add `00_章节文案.md` beside the image files and the order index. This is the episode's copy ledger and must contain:

- the source text file or files and the episode/chapter title;
- the distilled chapter theme and cover copy;
- one ordered entry for every image, including the filename, the exact intended on-image Chinese copy, the narrative/transition purpose, and the visual scene;
- explicit notes for bridge cards, quotations, named people, dates, quantities, and any merged-episode boundary.

When an existing collection is revised, update `00_章节文案.md` in the same turn as the image or filename change. Treat the copy ledger and the image set as one deliverable: the exact text in the document must match the text intended for the corresponding image, and every image must appear exactly once.

Completion criterion: the folder contains every requested image exactly once, `00_图文顺序.md`, and `00_章节文案.md`; names sort into the intended reading order; the order index and copy ledger match the files on disk.

## Continuation and revision behavior

- “继续” means continue from the next unhandled narrative beat; do not restart the sequence.
- “一直干吧” means proceed through the planned sequence without asking for confirmation after every card, while still giving concise progress updates during long runs.
- If the user later clarifies that a real cover is needed, create the dedicated, source-distilled cover and renumber the existing story cards instead of silently treating the first story card as the cover.
- If the user adds an attached image, insert it into the sequence and adjust numbering rather than treating it as a mere style reference.
- If the user points out an abrupt transition, diagnose the missing relationship and add a short bridge card before changing unrelated cards.
- If the user requests a single-card text or layout change, touch only that card and update its saved copy in the collection.
- Every subsequent generation, edit, insertion, renumbering, or style revision updates `00_章节文案.md` in the same turn. If a collection lacks the document, backfill it before handing off.
- When the user asks to synchronize existing output collections, scan every collection folder under the requested `outputs` directory, preserve its current images and order, and create or update the matching `00_章节文案.md` from the source text and existing order index.
- For a style-only reset, preserve every card's wording, punctuation, story
  scene, characters, numbers, order, and filenames. Change only the approved
  typography system and its associated spacing/highlight treatment. Archive
  the reset as a separate version unless the user explicitly requests an
  in-place replacement, then compare each regenerated card against the
  original before replacing it.

## Final verification

Before handing off, verify:

- boilerplate has been filtered without deleting story content;
- the first two or otherwise user-designated cards are present;
- a requested dedicated cover is separate from the opening story card and contains only the final source-distilled or explicitly user-locked cover text;
- the dedicated cover includes the approved cover title and subtitle, while cards 02 and later omit chapter headings from the image;
- all story events and key figures/numbers needed for the requested excerpt remain;
- transitions exist between major people, time jumps, and argument changes;
- every card is independent, 3:4, readable, and consistently styled;
- filenames and `00_图文顺序.md` agree;
- `00_章节文案.md` exists, lists every image exactly once, and its exact intended copy matches each corresponding image;
- the final response reports the saved folder and any revised card paths.
