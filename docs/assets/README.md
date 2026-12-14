# Showcase assets

These are original static HTML/CSS renderings of the editable examples in [examples/showcase](../../examples/showcase/README.md). WeasyPrint and PyMuPDF produce the PNGs with exact text; no browser session is captured. They illustrate intended kinds of improvement; they are not recorded model comparisons or evidence of measured prompt effectiveness. Every PNG includes that distinction in its visible caption.

| Asset | Content |
| --- | --- |
| [before-after-website.png](before-after-website.png) | A fictional workshop page with a clearer offer, practical details, and action |
| [before-after-writing.png](before-after-writing.png) | A fictional feature announcement edited to preserve facts and remove unsupported promises |
| [before-after-code.png](before-after-code.png) | An original Python function repaired to satisfy an explicit empty-list requirement |

All copy, source code, layouts, and resulting images are original project material under the [MIT license](../../LICENSE). No stock photography, downloaded icons, external font assets, customer data, or third-party screenshots are included. Text uses locally available system fonts.

The [manifest](showcase-manifest.json) records source and PNG SHA-256 hashes, dimensions, file sizes, renderer settings, and the limited checks performed during rendering. It is an integrity record, not a quality score or proof of efficacy.

Validate the committed assets without optional packages:

```sh
python scripts/render_showcase.py --check
```

See the [source README](../../examples/showcase/README.md#reproduce-the-assets) for optional rendering dependencies, exact fictional briefs, complete before/after copy, executable code fixtures, and reproduction instructions.
