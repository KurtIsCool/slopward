# Before and after showcase

These three comparisons demonstrate the kinds of changes Slopward asks an AI to make: clarify the offer, preserve useful facts, and repair a real behavior. They are **original edited demonstrations**, not recorded outputs from a controlled model experiment. Neither side is attributed to a particular model or to a human author. The images do not measure the protocol's effectiveness.

The PNGs are exact text and layout renderings of the editable HTML and CSS in this directory. WeasyPrint lays out each board as an in-memory PDF, and PyMuPDF exports it to PNG. These are static HTML/CSS renderings, not captured browser sessions. Every image carries the same illustrative-example disclosure. All examples, copy, code, layouts, and images are supplied under the repository's [MIT license](../../LICENSE); they use no downloaded imagery or external font files.

| Comparison | Editable source | PNG |
| --- | --- | --- |
| Website | [website.html](website.html) | [before-after-website.png](../../docs/assets/before-after-website.png) |
| Writing | [writing.html](writing.html) | [before-after-writing.png](../../docs/assets/before-after-writing.png) |
| Code | [code.html](code.html) | [before-after-code.png](../../docs/assets/before-after-code.png) |

All three use [showcase.css](showcase.css). The columns have equal width; the explanatory labels and disclosure belong to the comparison board, not the fictional product.

## 1. Website: make the next step obvious

### Fictional brief and facts

Create a landing page for **Open Bench**, a fictional workshop organizer, promoting a beginner birdhouse workshop. A reader should be able to identify the activity, its practical details, and the next action. These are the complete supplied facts:

- The workshop is for beginners; no experience is required.
- It takes place on Saturday from 10:00 to 12:00.
- Its address is 24 Willow Lane.
- The price is $25 per person.
- Tools and materials are included.

There is no supplied attendance count, testimonial, discount, capacity limit, conversion metric, or business result. “Saturday” is part of the fictional brief, not an invitation to an actual scheduled event.

### Before

The page uses a broad headline, a generic description, and three feature cards. It includes the necessary workshop details, but places them after the promotional content.

**Headline:** Make something amazing.

**Description:** Discover a creative experience that brings people and ideas together. Explore new possibilities and let your imagination lead the way.

**Action:** Get started

**Cards:** Create — Find your inspiration; Connect — Share the experience; Explore — Try something new.

**Details:** Beginner birdhouse workshop. Saturday, 10:00–12:00 · 24 Willow Lane. $25 per person · Tools and materials included. No experience required.

The “Get started” link points to those details. The navigation labels are noninteractive presentation text in the illustration.

### After

**Activity label:** Beginner birdhouse workshop

**Headline:** Build your first birdhouse.

**Description:** A two-hour workshop for first-time makers. We provide the tools and materials.

**Details:** When — Saturday, 10:00–12:00. Where — 24 Willow Lane. $25 per person. Tools + materials included. No experience required.

**Action:** Reserve a workshop seat →

The changes serve three concrete purposes:

1. Name the activity in the opening section, so a reader can recognize whether it is relevant.
2. Group time, place, price, and materials where a reader can compare the practical requirements.
3. Use an action label that describes the intended next step.

The editable HTML includes a reservation button wired to a local dialog saying this is a fictional example; it does not collect information or submit a reservation. The static renderer does not execute JavaScript, so that interaction is not verified by the image build. The comparison makes no claim about measured usability, accessibility conformance, or conversion improvement. Its color and typography choices are one editorial interpretation of this brief, not a universal template or a ban on gradients and rounded corners.

## 2. Writing: say what changes

### Fictional brief and facts

Write a feature announcement for existing customers. From 14 May, customers can assign notes to teammates and set due dates. The feature is included in their existing plan. To start, open a note and choose **Assign**. No productivity evidence or customer research was supplied.

### Before: exact copy

**Subject: A powerful new way to collaborate**

> We’re excited to introduce a powerful new way to take collaboration to the next level. Starting 14 May, our innovative Assign feature empowers teams to unlock greater productivity by assigning notes to teammates and setting due dates.
>
> It’s included in your current plan. Open a note and choose Assign to start transforming the way you work.

### After: exact copy

**Subject: Assign notes to teammates from 14 May**

> Open a note and choose Assign. Pick a teammate and add a due date.
>
> The feature is included in your current plan.

The edit makes three deliberate changes: the subject states the change and date; the body gives a concrete action; and the copy drops the unmeasured productivity promise. It preserves the feature, timing, instructions, and plan inclusion. This short announcement benefits from brevity; other briefs may need more explanation or a more expressive voice. The highlighted passages illustrate editorial judgments, not an AI-authorship detector or a prohibited-word list.

## 3. Code: repair a failed requirement

### Brief

Implement `mean(values)` for a finite list of numeric values. Return the arithmetic mean for a nonempty list and `None` for an empty list. Use no external dependencies. The example focuses on the empty-list requirement; it does not promise stable summation for extreme floating-point magnitudes or support arbitrary iterators, nonnumeric data, or nonfinite values.

### Before: exact function

```python
def mean(values):
    return sum(values) / len(values)
```

### After: exact function

```python
def mean(values):
    if not values:
        return None
    return sum(values) / len(values)
```

The original correctly calculates the ordinary nonempty example but raises `ZeroDivisionError` for an empty list. The repair handles the empty list while retaining the existing calculation. The displayed code must match [mean_before.py](mean_before.py) and [mean_after.py](mean_after.py); the renderer verifies their function text before producing the image.

| Input | Before | After | Purpose |
| --- | --- | --- | --- |
| `[2, 4, 6]` | `4.0` | `4.0` | Displayed ordinary case |
| `[]` | `ZeroDivisionError` | `None` | Displayed repaired requirement |
| `[0]` | `0.0` | `0.0` | Preservation control |
| `[-4, -2]` | `-3.0` | `-3.0` | Preservation control |

These cases are executed by the original local [check_code_example.py](check_code_example.py). The check does not execute imported user content. Passing these cases is limited evidence for this small repair, not proof of correctness for every possible input or a prompt benchmark.

## Reproduce the assets

The regular repository checks and committed PNGs need no graphics or browser dependency. From the repository root, validate the asset bytes and source hashes using only the Python standard library:

```sh
python scripts/render_showcase.py --check
```

To edit and rerender, install optional contributor tools in your preferred Python environment:

```sh
python -m pip install weasyprint==70.0 PyMuPDF
python scripts/render_showcase.py
```

WeasyPrint also needs its normal operating-system text-layout libraries, including Pango. Follow its installation documentation if your system lacks them. The tested versions are recorded in the generated manifest. None of these packages or libraries is required to use Slopward or run the asset integrity check.

To put generated files elsewhere:

```sh
python scripts/render_showcase.py --output-dir /tmp/slopward-showcase
python scripts/render_showcase.py --check --output-dir /tmp/slopward-showcase
```

Rendering uses a 1,200 CSS-pixel-wide layout at two output pixels per CSS pixel, producing 2,400-pixel-wide PNGs. A restricted resource fetcher accepts files only from this showcase directory. The PDF stays in memory and is not included in the repository. The script checks that the layout occupies one PDF page, that its title and disclosure appear in extracted text, that text bounds fit inside the exported image, and that displayed Python functions match their source. It also executes the four documented input cases. Review the actual PNGs after changing layout or copy; these automated checks do not identify every possible overlap, clipped element, or aesthetic defect.

The output directory includes `showcase-manifest.json`, containing PNG hashes, dimensions, source hashes, and renderer information. `--check` verifies that committed files match that manifest; it does not rerender, execute examples, or independently assess the claims in an image. Rendering can vary with library versions, operating systems, and available system fonts, so byte-identical output across different machines is not promised. Browser interaction and responsive behavior are outside these static rendering checks.

To browse the editable sources locally, open an HTML file directly or run:

```sh
python -m http.server 8000 --bind 127.0.0.1 --directory examples/showcase
```

Then visit `http://127.0.0.1:8000/website.html`, `writing.html`, or `code.html`. These are fixed-width documentation boards, not a production responsive website.
