# Kellegg

A warm, rounded family with letters shaped like eggs. Regular, Medium, SemiBold, Bold and Black, plus one variable font from 400 to 900.

Run these commands here with Python 3.13 to draw every file in `fonts/`.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install fonttools brotli skia-pathops uharfbuzz numpy scipy
.venv/bin/python files.py
```

Special letters for large titles stay off until you turn them on:

- `ss02` cracks C D E G O Q and most figures. `ss03` and `ss04` crack some letters in other places.
- `ss05` puts a yolk in O.
- `dlig` joins OO, TT and LL.
- `tnum` gives every figure the same width.

The special letters also have their own codes, for programs without font features: U+E100 to U+E117 cracked, U+E120 yolk O, U+E121 OO, U+E122 TT, U+E123 LL.

See the [SIL Open Font License 1.1](../../ofl/kellegg/OFL.txt).
