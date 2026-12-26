# Kelfont

Font families by Kelly Dornhaus Games LLC.

Kelblok and Kelblop by Rida Bargoute, Kelly Dornhaus are released under the [CC0 1.0 Universal public domain dedication](https://creativecommons.org/publicdomain/zero/1.0/).
Copies previously distributed under the SIL Open Font License remain valid under that license.

Keldom, Keldal, Kellegg and Kelfi use the [SIL Open Font License 1.1](ofl/keldom/OFL.txt).
The `ofl/` paths are kept for existing links.

## Families

- **Kellegg** — Warm, rounded letters shaped like eggs, in five weights. [Build every file](sources/kellegg/README.md)
- **Kelfi** — Wide, smooth and very readable science fiction letters, in six weights. [Build every file](sources/kelfi/README.md)
- **Kelblok** — Chiselled block letters with cut corners, in five weights. [Build every file](sources/blocks/README.md)
- **Kelblop** — The same build with round, friendly forms, in five weights. [Build every file](sources/blocks/README.md)
- **Keldom** — Broad capitals with a band of jewels, for display and text, in six weights each. [Build every file](sources/keldom/README.md)
- **Keldal** — Tall capitals with pointed windows, for display and text, in five weights each. [Build every file](sources/keldal/README.md)

## Repository Structure

```
ofl/
  <familyname>/
    METADATA.pb
    DESCRIPTION.en_us.html
    LICENSE.txt or OFL.txt
    <FontName>-<Weight>.ttf
sources/
  <familyname>/
    <source files>
```

To add a new family, create a new directory under `ofl/` and `sources/` following the same pattern.

## Building

Check Kelblok and Kelblop using [Google Fonts tools](https://github.com/googlefonts/gftools):

```
pip install gftools fontbakery
fontbakery check-googlefonts ofl/kelblok/Kelblok-Regular.ttf
fontbakery check-googlefonts ofl/kelblop/Kelblop-Regular.ttf
```
