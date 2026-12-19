# Citing NordAI sources

Read this when you write the citations of an answer.

## Links

Each result carries up to two links:

- `link.url`: the passage in the NordAI viewer. It opens for users with a NordAI account.
- `source_link.url`: the official source at the publisher named in `source_link.publisher` (EUR-Lex, wetten.overheid.nl, the authority's site).

Cite every source you rely on by its title and exact place as a markdown link to `link.url`, followed by the official source as a second link, for example "official text: [EUR-Lex](...)".

- `cite_markdown` is that citation ready to paste. Paste it unchanged: do not translate, shorten or reorder it, and do not touch its links.
- No `link`: cite with `source_link`. Neither: cite without a link.
- Never build a link yourself and never adapt one from another result.
- `precision` is `landing_page` or `download`: tell the user that the link does not open the passage itself.

## Form

Follow the language of the answer.

| Answer in | Form | Examples |
|---|---|---|
| Dutch | Leidraad voor juridische auteurs | art. 6 lid 1 sub f AVG; HvJ EU 4 oktober 2024, C-621/22, ECLI:EU:C:2024:857 (KNLTB), punt 40 |
| English | the usual European form | Art. 6(1)(f) GDPR |

For every other kind of source (a district court ruling, a Kamerstuk, a judgment cited in English, a guideline) take the form from `citation` and `cite_markdown` of the result. Do not compose it yourself.

## Versions and dates

- Law in force: no version or date, unless it matters: the user asked about another date or the history, the act is not in force, or it was amended recently.
- Documents and case law keep their date.
- A guideline's version number only when it is not the latest version, or when the user asks.
- A draft: cite it as a draft with its date and say that it may change. When a final version exists, use that one and mention the draft only if asked or to show a difference.

## Quotes

Quote only text that is literally in a tool result, between quotation marks, with the citation of the unit it comes from. A search fragment marked `fragment_shortened` is not the whole unit: fetch the unit first.
