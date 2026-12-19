# Checking the citations in a text

Read this when the user wants the references in a text (a memo, an advice, a policy, an AI-written answer) verified against NordAI. The result is a verdict per citation, not a rewritten text.

## Steps

1. **List the citations yourself**: provisions, rulings (with their paragraph numbers) and documents, each with the claim or quote it supports. Send only the citations to the tools, not the text around them: a text often contains names or other personal details, and those never go into tool arguments. Only for a text without persons, `regelgeving_post_vindplaats` can list the references to legislation in it.
2. **Provisions**: `regelgeving_post_zoek_veel` with all of them in one call (`op`: the date the text is about, if it says so). For each one check:
   - does it resolve, and to the provision the text means;
   - `legal_status.state`: in force on that date;
   - does the text of the provision say what it is cited for. Read it; a correct number with the wrong content is the common error.
3. **Rulings and documents**: `documenten_get_bibliotheek_unit` with `work` (ECLI, case number, CELEX) and `anchor` (the paragraph). Read `outcome`:
   - `found`: compare the paragraph with the claim, and a quote word for word with `text`;
   - `anchor_not_in_work`: the ruling exists but has no such paragraph;
   - `unknown_reference`: NordAI knows no such ruling or document;
   - `source_not_covered`: outside what NordAI holds. That is no verdict on the citation.
4. **Weight**: note where a text presents an Advocate General's opinion, an order, a draft or a proposal as settled law.

## Report

One row per citation, in the order of the text:

| Citation as written | Verdict | What NordAI has | Note |
|---|---|---|---|

Verdicts: confirmed; differs (say how: other content, other paragraph, quote not literal); not in force (since or from when); not found in NordAI; not covered by NordAI.

Under "What NordAI has", paste `cite_markdown` of the source found. Do not correct a citation from memory and do not guess what the author meant: if two provisions could be meant, name both. Change the user's text only when asked.
