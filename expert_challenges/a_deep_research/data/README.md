# The saved articles

`articles/` holds English Wikipedia articles, saved so the agent can run offline and the evals give the same results every time. Each file starts with the article's title, its web address, and the day it was saved.

They were saved with the kit, from the challenge's folder:

```bash
uv run starter/kit.py "Tacoma Narrows Bridge (1940)" "Aeroelastic flutter" "Mechanical resonance" "Tay Bridge disaster" "Thomas Bouch" "Hyatt Regency walkway collapse" "Great Fire of London" "Quebec Bridge" "Millennium Bridge, London" "Ronan Point" "Silver Bridge" "Structural integrity and failure"
```

Run the same command with your own titles to research something else offline.

## Licence

The articles' text is from Wikipedia, by its contributors, under the [Creative Commons Attribution-ShareAlike 4.0 licence](https://creativecommons.org/licenses/by-sa/4.0/). Each file links to its source page, where the full list of authors is in the page history. The text is unchanged, except that Wikipedia's plain-text export leaves out tables, images and references.

`eval_questions.json` lists the questions the evals ask, the points a good answer makes, and statements that would be wrong.
