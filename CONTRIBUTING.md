# Contributing

Bug reports and corrections are welcome, above all if the server gives a wrong answer. Open an issue with the question you asked and what the official document says.

## Run the checks

You need Node.js 22.13 or later.

```bash
npm ci
npm test
```

The first run downloads the official PDF from the NCSC and checks its fingerprint. The PDF is not in this repository, because the Open Government Licence covers its text but not any logos in it.

For the official MCP suite you also need Python 3. Start the local server in one terminal and run the suite in another:

```bash
npm run start:http
python3 scripts/conformance.py
```

## Rules for changes

- Never edit `data/requirements.json` by hand. Change `scripts/extract.py` and run it again. It needs `pdftotext` from poppler.
- Don't copy IASME's text. Describe the rule in your own words and link to it.
- Don't tune the search on the questions in `eval/questions.json`. Add practice queries to `test/search.test.ts` instead.
- Nothing may tell a user that they will pass.

## Run the comparison again

```bash
npm run build
python3 eval/run.py claude-haiku-5-5
python3 scripts/assets.py
```

This uses your own Claude Code plan: 80 questions for each model. The last command redraws the chart from the saved results.

## When a new version of the requirements comes out

1. Update the PDF address, the version and the date in `scripts/extract.py`.
2. Put the new PDF in `source/` and run the script.
3. Run `npm test` and read the passages that changed.
4. Check the marking rules in `data/marking.json` against IASME's current guidance.
