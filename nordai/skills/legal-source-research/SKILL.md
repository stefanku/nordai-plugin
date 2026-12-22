---
name: legal-source-research
description: Method for researching a legal question with the NordAI connector, which returns EU and Dutch legislation per provision, case law, guidance of supervisory authorities, parliamentary papers and pending proposals with exact citations. Use when the user asks what a provision says or means, how a regulator or court reads it, whether a rule is in force or about to change, or wants the citations in a text checked, for example on the GDPR (AVG, UAVG), the AI Act (AI-verordening), NIS2, the Data Act, guidelines of the EDPB or the Autoriteit Persoonsgegevens, or rulings of the CJEU and Dutch courts. Dutch requests it covers include wat zegt artikel, uitleg van de toezichthouder, richtsnoeren, rechtspraak, arrest, wetsgeschiedenis, Kamerstukken, wetsvoorstel, geldt dit nog, wat is er gewijzigd and controleer de verwijzingen.
---

# Legal source research with NordAI

NordAI returns legal sources with their text, version and exact place. This skill is the method. The law itself comes from the tool results, never from memory.

What the user asks for comes first, then the NordAI server instructions and tool descriptions, then this skill. The tool names below are the current ones; if the server lists other tools for the same job, use those. This skill covers only how to work with NordAI: when the user brings their own documents or asks for another source, use it too and keep apart what came from where.

## Before searching

- **No NordAI tools in this conversation**: say so and ask the user to connect NordAI. Do not answer as if the answer were sourced, and do not name rulings or guidance from memory as what a search would find.
- **Unclear question** (which act, which country, which date): ask once. Otherwise start; do not ask permission to search.
- **No persons in tool arguments**: tools need legal concepts, not people. Leave out names, ID numbers and contact details, also when the user's message contains them, and search in abstract terms.

## Workflow

1. **The provision first.** Resolve every provision the question turns on: `regelgeving_post_zoek` with `vindplaats` (a citation) or `woorden` (a topic), and `op` for another date than today. Several citations at once: `regelgeving_post_zoek_veel`. Read the provision in its context (its paragraphs and points, the recitals that go with it, defined terms) and read its `legal_status`.
2. **Then how it is read, in parallel.** Send the searches for the kinds of source the question needs in one turn with `documenten_get_bibliotheek_zoek`, one call per kind (`soorten`):
   - `document`: guidance, opinions and decisions of supervisory authorities and EU bodies;
   - `uitspraak`: case law. It comes only when you ask for it by name;
   - `kamerstuk`: legislative history, when the meaning or purpose of a Dutch rule is in issue;
   - `voorstel`: pending proposals, when the question is about what is coming.

   `bepaling` limits a search to sources that explain one provision. The provision result already lists the main linked sources (`uitleg`): start there.
3. **Read before relying.** A hit marked `fragment_shortened` or `compact` is a part of a text. Fetch the whole unit (`documenten_get_bibliotheek_unit`, with `context` for the paragraphs around it) before you cite or quote it.
4. **Go on until the answer is complete.** Every part of the question has a source or an explicit "not found", every kind of source the question needs has been searched, and what a source points to has been followed (a guideline that rests on a judgment: read that paragraph). Stop when new searches bring nothing new.
5. **Answer in this order**: the rule (the provision and its status), how authorities read it, how courts read it, history and pending change where relevant, and what NordAI did not find.
6. **Show the source** (see below).

## Rules for the answer

- **Citing.** Paste `cite_markdown` unchanged. The link to the passage in the NordAI viewer comes first, the official source second; never build or alter a link. Dutch answers follow the Leidraad voor juridische auteurs, English answers the European form. Details and examples: `references/citing.md`.
- **Legal status.** Read `legal_status.state` of every act you cite. Report anything other than "in force" before the substance: repealed or not yet in force (since or from when, and by what), a pending change (stage and date), or unknown (unconfirmed). A proposal is never law in force. No status in the result is not "in force".
- **Quotes.** Quotation marks only around literal text from a tool result.
- **Not found.** Say what NordAI did not find, or reports as non-existent (`outcome`), and what you searched for. An empty kind of source means "not in NordAI", not "does not exist". Never fill the gap from memory. If the user asks for your general knowledge anyway, label it as not from NordAI and unverified.
- **Weight.** Weigh a ruling by `precedent` and a paragraph by `role`. A draft without a final version is usable guidance, cited as a draft with its date. More in `references/case-law.md`.
- **The user's own case.** Report what the sources say and how they bear on the question, each with its exact place. Do not give your own verdict on how they apply to the user's own situation: that judgement is for the user or their lawyer; say so when the question asks for one.
- **Limits.** When a tool reports a usage limit, tell the user what it says and do not retry before the time it names.

## Long rulings

Do not read a long judgment from top to bottom. `show_work` returns its outline in `structure`: the paragraph ranges, the headings with their paragraphs, and for each point of the operative part the question it answers and the paragraph where the court answers it. Pick the paragraphs you need and fetch each by its `anchor`; for the answer to a question referred, pass `question` where the tool offers it. Steps and pitfalls: `references/case-law.md`.

## Showing sources

When the user wants to read along, see, open or check a source, call the viewer tool instead of only giving a link. When you answer from sources, also show them, unasked: one source with its own tool, two or more only with `show_sources` (some apps show just one), so each source opens within the conversation.

- `show_provision`: a provision in its official text, with its versions and linked sources.
- `show_source`: a passage in a document, highlighted.
- `show_work`: a ruling or parliamentary paper at a paragraph.
- `show_sources`: one strip of source cards under an answer that relies on two or more sources, in the order cited; each card opens its source in the viewer.

Clients that cannot show the viewer get the link and the text from the same tools; keep citing with links in the text.

## Two related tasks

- **Check the citations in a text** (does each reference exist, is it in force, does the quote match): `references/check-citations.md`.
- **What changed in a provision** (versions, amendments, pending proposals): `references/what-changed.md`.
