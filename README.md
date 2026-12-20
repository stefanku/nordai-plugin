# nordai-plugin

De plugin van NordAI voor Claude, ChatGPT/Codex en Microsoft 365 Copilot: de connector (de MCP-server
`https://mcp.nordai.eu/mcp`) met één skill die de onderzoekswerkwijze leert. Eén bron, drie pakketten. (English: see
[below](#english).)

**Stand 20-12-2026: privé-repo op GitHub (`stefanku/nordai-plugin`), niets gepubliceerd.** Publiceren vraagt het akkoord
van Stefan; zie [Publiceren](#publiceren). De poort van NordAI levert de skill ook zelf mee ([Skills via de
MCP-server](#skills-via-de-mcp-server)).

## Opbouw

```
nordai/                        de bron, en tegelijk de plugin voor Claude
  .claude-plugin/plugin.json   naam, versie, beschrijving, uitgever, adressen, icoon
  .mcp.json                    de connector (type http)
  skills/legal-source-research/
    SKILL.md                   de werkwijze
    references/                citeren, rechtspraak, verwijzingen nalopen, wat is er gewijzigd
  README.md                    de tekst van de vermelding (Engels)
  LICENSE                      TODO: licentie kiezen
  assets/icon.png              het icoon van nordai.eu (512 px)
.claude-plugin/marketplace.json  maakt van deze repo een marketplace (wijst naar ./nordai)
chatgpt.json                   alleen wat ChatGPT erbij nodig heeft: listingtekst, categorie, voorbeeldvragen, inlogwijze
copilot.json                   alleen wat Microsoft 365 Copilot erbij nodig heeft: app-id, korte teksten, instructies,
                               voorbeeldvragen, disclaimer
copilot/color.png, outline.png de iconen voor Microsoft 365 (192 px kleur, 32 px wit op transparant), gemaakt door
                               nordai-landing brand.py (icoon-192.png, icoon-omtrek-32.png): daar wijzigen, dan kopiëren
bouw.py                        maakt de pakketten in dist/
tests/test_formaat.py          formaat, grenzen, huisregels, en dat beide pakketten uit dezelfde bron komen
```

De map `nordai/` is de bron en is zelf de Claude-plugin: zo dient de repo zonder bouwstap als marketplace en staat geen
tekst dubbel. `bouw.py` leidt het pakket voor ChatGPT eruit af: `plugin.json` en `mcp.json` in het draagbare formaat van
OpenAI (Agent Plugins), met dezelfde `skills/`, README, LICENSE en hetzelfde icoon.

## Bouwen en testen

```bash
python3 -m unittest discover -s tests -v   # met `claude` op het pad ook `claude plugin validate`
python3 bouw.py                            # dist/nordai-claude-<versie>.zip, dist/nordai-chatgpt-<versie>.zip, dist/skills-over-mcp.json
```

Alleen Python 3 (standaardbibliotheek). De ZIP's zijn reproduceerbaar. Een nieuwe uitgave: `version` ophogen in
`nordai/.claude-plugin/plugin.json` (de enige plek), testen, bouwen.

## Microsoft 365 Copilot

`python3 bouw.py --copilot-auth-id <ID>` maakt `dist/nordai-copilot-<versie>.zip`: een declaratieve agent "NordAI"
(`declarativeAgent.json`, schema 1.9) met de MCP-server als actie (`ai-plugin.json`, plugin 2.4, `RemoteMCPServer` met
dynamische tooldetectie) en dezelfde map `skills/` als agent-skill. Het ID is het *OAuth client registration ID* uit de
Teams Developer Portal (Tools → OAuth client registration), waar de client van NordAI staat: base URL
`https://mcp.nordai.eu/mcp`, "Any Teams app", PKCE aan, terugkeeradres bij NordAI
`https://teams.microsoft.com/api/platform/v1.0/oAuthRedirect` (staat in `dcr.bekend` van nordai-toegang). Zonder ID geen
pakket: de agent kan dan niet inloggen. Uploaden: Teams → Apps → Manage your apps → Upload an app (de tenant moet
"Upload custom apps" toestaan); de agent staat daarna in Copilot Chat onder Agents. Plan en stappen: nordai-roadmap
`COPILOT.md`.

Schemacontrole (met `jsonschema`; de schema's van Microsoft, niet in deze repo):

- https://developer.microsoft.com/json-schemas/teams/v1.25/MicrosoftTeams.schema.json (manifest.json)
- https://developer.microsoft.com/json-schemas/copilot/declarative-agent/v1.9/schema.json (declarativeAgent.json)
- https://developer.microsoft.com/json-schemas/copilot/plugin/v2.4/schema.json (ai-plugin.json)

Valideer elk bestand met de validator die bij het schema hoort (`jsonschema.validators.validator_for`); 20-12-2026: 0
fouten, en een onbekend veld wordt afgekeurd.

De tests (`tests/test_formaat.py`, klasse `Copilot`) toetsen de grenzen uit de documentatie, dat de skills byte voor byte
uit de bron komen en dat de iconen gelijk zijn aan die van brand.py.

## De skill wijzigen

- De regels komen uit de serverinstructies van de poort (`nordai-toegang/src/poort/aanbod.ts`) en de beschrijvingen van
  de tools. De skill spreekt ze niet tegen en herhaalt ze in eigen woorden; verandert daar een regel, loop dan
  `SKILL.md` en `references/` na.
- Frontmatter: alleen `name` en `description`, elk op één regel zonder aanhalingstekens (dan lezen Claude, ChatGPT en
  een MCP-server hetzelfde). Beschrijving hooguit 1.024 tekens.
- Niet in de plugin: prijzen, abonnementen of tegoed; tekst die NordAI boven andere bronnen stelt. De test bewaakt dat.

## Lokaal proberen

- **Claude Code:** `claude --plugin-dir ./nordai` (of de ZIP uit `dist/`); de skill heet `nordai:legal-source-research`,
  `/mcp` toont de connector.
- **claude.ai en Cowork:** Plugins > Add > Upload plugin, met `dist/nordai-claude-<versie>.zip`; daarna de connector
  verbinden op de pagina van de plugin.
- **ChatGPT:** `dist/nordai-chatgpt-<versie>.zip` uploaden op platform.openai.com/plugins geeft een concept (niet
  openbaar); dat vraagt een geverifieerde ontwikkelaarsidentiteit en is nog niet geprobeerd.

## Skills via de MCP-server

Claude kan skills ook van de MCP-server zelf krijgen (`skills/list`, `skills/get`; extensie
`io.modelcontextprotocol/skills`, MCP-revisie 2026-07-28). `dist/skills-over-mcp.json` is de lijst in dat formaat (uri,
frontmatter, per bestand `sha256:`-digest en grootte); de poort kan dezelfde bestanden uit `nordai/skills/` serveren. De
test houdt de bron daarvoor geschikt (namen, paden, frontmatter, grenzen). Let op: een skill die zowel in de plugin als
op de server staat, kan in Claude twee keer verschijnen.

## Publiceren

Niets hiervan is gedaan. Elke stap vraagt akkoord van Stefan.

1. **Licentie kiezen** (`nordai/LICENSE`, en `license` in `plugin.json`).
2. **Openbare GitHub-repo** aanmaken en pushen. Daarna `repository` in `plugin.json` zetten en in `nordai/README.md` de
   installatieregel (`/plugin install nordai --marketplace <eigenaar>/<repo>`).
3. **Marketplace:** met de openbare repo werkt `claude plugin marketplace add <eigenaar>/<repo>` en in claude.ai
   Plugins > Add > Add marketplace.
4. **Directory van Claude** (claude.ai/directory/manage): eerst de server als *MCP connector*, dan deze map als *Plugin
   bundle* (repo + pad `nordai`), en de twee koppelen.
5. **ChatGPT** (platform.openai.com/plugins): de ZIP uploaden, de server verbinden (domeincontrole op
   `mcp.nordai.eu/.well-known/openai-apps-challenge`), testgevallen, demovideo en een demo-account; dan indienen.

Wat per directory nog nodig is, staat in `nordai-roadmap/INDIENEN-DIRECTORIES.md`.

## Bronnen

Gelezen op 19-12-2026; de hosts veranderen snel, lees ze opnieuw vóór het indienen.

- Claude: [what to build](https://claude.com/docs/connectors/building/what-to-build),
  [plugin structure](https://claude.com/docs/plugins/build), [platform support](https://claude.com/docs/plugins/platform-support),
  [pre-submission checklist](https://claude.com/docs/plugins/pre-submission-checklist),
  [publish](https://claude.com/docs/directory/publish), [skills over MCP](https://claude.com/docs/connectors/building/skills);
  Claude Code: [manifest](https://code.claude.com/docs/en/plugins/manifest-reference),
  [marketplace](https://code.claude.com/docs/en/plugins/marketplace-reference), [skills](https://code.claude.com/docs/en/skills).
- OpenAI: [package your plugin](https://developers.openai.com/plugins/build/plugins),
  [build skills](https://developers.openai.com/plugins/build/skills),
  [guidelines](https://developers.openai.com/plugins/plugin-guidelines),
  [submission](https://developers.openai.com/plugins/deploy/submission).
- Voorbeeld: [anthropics/claude-for-legal](https://github.com/anthropics/claude-for-legal).

## English

The NordAI plugin for Claude and for ChatGPT/Codex: the connector (the remote MCP server at `https://mcp.nordai.eu/mcp`)
plus one skill, `legal-source-research`, that teaches the research method: the provision and its legal status first,
then guidance, case law and legislative history; exact citations; and saying what was not found. The folder `nordai/` is
the single source and is itself the Claude plugin; `python3 bouw.py` derives the ChatGPT package from it and writes both
ZIPs to `dist/`. Run the tests with `python3 -m unittest discover -s tests -v`. What the plugin does for a user is in
[nordai/README.md](nordai/README.md). Not published yet; the licence is still to be chosen.
