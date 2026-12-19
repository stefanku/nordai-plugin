# What changed in a provision

Read this when the user asks how a provision changed, which version applied on a date, or what is coming (amendments, repeal, proposals).

## Steps

1. **Resolve the provision**: `regelgeving_post_zoek` with the citation. Keep its `kenmerk` (the stable identifier) and read what stands above the hits: `legal_status`, `versies` and `wetten` (with the proposals).
2. **The versions**: `regelgeving_get_eenheid_versies` with the `kenmerk` gives every version with its validity and whether the text changed (`tekst_sha256` differs between two versions). A new version of the act with the same text is not a change to this provision: say so.
3. **Read the versions that differ**: `regelgeving_get_eenheid` with `versie`, or with `op` for "the text as it stood on" a date. Compare them yourself and quote both versions literally where the wording matters.
4. **What is pending**: `legal_status.state` (in force, repealed, not yet in force, amendment or repeal pending, unknown) and `pending`. For proposals, search `documenten_get_bibliotheek_zoek` with `soorten=voorstel` and `bepaling`. Give each proposal's stage and date. A proposal is never law in force, also when it has been adopted by one institution.
5. **Why it changed**, when asked: search the proposal documents and, for Dutch law, the legislative history (`soorten=kamerstuk`). Report only what they say.
6. **Show it**: `show_provision` opens the provision with its versions and what changed.

## Report

- First the state today: in force or not, since when.
- Then a timeline, oldest first: date, what changed in the wording, the amending act as NordAI cites it.
- Last what is pending, each with stage and date, marked as not in force.
- Say where NordAI has no earlier version or no proposal. That means "not in NordAI", not "never changed".
