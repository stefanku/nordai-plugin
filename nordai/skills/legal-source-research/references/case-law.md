# Case law: finding, weighing and reading long rulings

Read this when the answer relies on a ruling.

## Finding

- Case law comes only when `soorten` names `uitspraak`. Searched together with other kinds, a ruling appears only when it is very close to the question, so run a separate case-law search.
- Narrow with `instantie` (the court) and `stuksoort` (judgment, opinion, order). `bepaling` gives the rulings that explain one provision.
- "The latest ruling on X": `sorteer=nieuwste` with only the topic in `q`, not the word "latest".

## Weighing

- A ruling: by `precedent` (how it binds). A paragraph: by `role` (the court's own reasoning, a party's argument, the facts, the law quoted). `cited_by` says who relies on a paragraph.
- Never present as settled case law: an opinion of an Advocate General (also when it is folded under its judgment, `gevouwen`), an order, or a first-instance ruling.
- Never present the application to the facts of one case as a general rule. Say which paragraph states the rule and which applies it.

## Reading a long ruling

1. Call `show_work` with the ruling (`work`: ECLI, case number or CELEX). The result for you is short: the citation, the links and `structure`:
   - `points`: the paragraph numbers, as ranges;
   - `outline`: a line per heading with its paragraphs, and under a question referred where its answer is;
   - `operative_part`: for each point of the operative part, the question it answers and the paragraph where the court answers it.
2. From the outline, choose the paragraphs that carry the answer: usually the court's reasoning under the relevant question and the matching point of the operative part, not the summary of the parties' arguments.
3. Fetch each paragraph by its anchor: `show_work` with the same `work` and `anchor` (its text is in `place.text`), or `documenten_get_bibliotheek_unit` with `work`, `anchor` and `context` to read it with the paragraphs around it. An anchor is the paragraph number (`47`), or `decision.1` for point 1 of the operative part.
4. For "what did the court answer to question N", pass `question` with the number where the tool offers it. Do not take point N of the operative part instead: its order is not that of the questions.
5. Cite the paragraph you read, not the ruling as a whole.

Watch for:

- `shortened`: the view was cut to fit the conversation. Nothing is missing from the ruling; read any paragraph by its anchor.
- An operative part marked as not recognised with certainty: do not quote it; point the user to the official source.
- `text_available` false: NordAI has the details and the link but not the text. Say so and do not describe the content.
- `outcome` other than found (`unknown_reference`, `anchor_not_in_work`, `source_not_covered`): report it as NordAI gives it.
