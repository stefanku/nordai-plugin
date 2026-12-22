# NordAI plugin

The NordAI plugin gives your AI assistant EU and Dutch legal sources and a method for researching them. It contains:

- **the NordAI connector**: the remote MCP server at `https://mcp.nordai.eu/mcp`. It returns legislation per provision
  with its versions and legal status, case law of the Court of Justice of the EU and Dutch courts, guidance and decisions
  of supervisory authorities, parliamentary papers and pending proposals, on data protection, artificial intelligence,
  cybersecurity and data. All its tools are read-only;
- **the skill `legal-source-research`**: the research method. The assistant starts from the provision and its legal status,
  then searches guidance, case law and legislative history, cites each source by its exact place with a link to the
  passage and to the official publisher, and says what it did not find.

The plugin works in Claude (chat, Cowork and Claude Code). The same source also builds packages for ChatGPT and
Microsoft 365 Copilot (see [Development](#development)). What the plugin does for a user, with example questions, is in
[nordai/README.md](nordai/README.md). More about NordAI: [nordai.eu](https://nordai.eu/en/).

**NordAI provides legal sources, not legal advice.** An AI assistant can make mistakes even when the source is right:
check the source before you rely on it.

## Before you start

You need a NordAI account. Sign up at [nordai.eu](https://nordai.eu/en/); the [help page](https://nordai.eu/en/help/)
explains signing up and connecting each AI assistant. When you first use the connector, Claude asks you to sign in to
NordAI once.

## Install in Claude

### Claude (web, desktop and mobile apps)

1. **The connector.** Use the *Add NordAI in Claude* button on the Connect page of your NordAI account, or add a custom
   connector yourself under **Customize > Connectors** with the URL `https://mcp.nordai.eu/mcp`. Then select
   **Connect** and sign in to NordAI.
2. **The plugin.** On the [plugins page](https://claude.ai/customize/plugins), select **Add > Add marketplace** and enter
   `stefanku/nordai-plugin`. Then add the plugin **NordAI** from that marketplace.

The plugin points at the same connector URL, so you get one set of NordAI tools, not two.

### Claude Code

```
/plugin marketplace add stefanku/nordai-plugin
/plugin install nordai@nordai
```

Then run `/mcp`, choose `nordai` and sign in. The skill is available as `nordai:legal-source-research`.

### Team and Enterprise: for the whole organization

An Owner sets this up once in **Organization settings**:

1. **The connector.** Under **Connectors**, add NordAI with the URL `https://mcp.nordai.eu/mcp`. Each member then
   connects it with their own NordAI account. Making a plugin available does not add its connector: this step is needed.
2. **The plugin.** Organization sync reads its marketplace only from a *private or internal* repository, so it cannot
   sync this public repository directly. It does accept a public plugin source. Create a private repository in your
   organization's GitHub account with one file, `.claude-plugin/marketplace.json`, that points at the plugin folder of
   this repository:

   ```json
   {
     "name": "nordai",
     "owner": { "name": "NordAI", "url": "https://nordai.eu" },
     "plugins": [
       {
         "name": "nordai",
         "source": { "source": "git-subdir", "url": "https://github.com/stefanku/nordai-plugin.git", "path": "nordai" }
       }
     ]
   }
   ```

   Then, under **Plugins & skills**, select **Add > Sync from GitHub** and choose that repository.
3. **Availability.** Set the plugin to **Installed by default** (members can turn it off) or **Required**.

A sync starts with each push to your repository's default branch and takes the plugin from the default branch of this
repository. To stay on one version, add `"sha"` (a full commit SHA of this repository) to `source`; to update, change it
and push.
Anthropic's documentation: [roll out a plugin to your organization](https://claude.com/docs/plugins/org-rollout.md) and
[sync from a repository](https://claude.com/docs/plugins/org-sync.md).

## Data and privacy

The plugin itself stores nothing and runs no code on your computer: it holds instructions (Markdown) and configuration
(JSON). Through the connector, NordAI receives only what the assistant puts in a tool call: search terms, citations and
the identifiers of the sources it opens. It does not receive your conversation or your files. The skill tells the
assistant to keep names and other personal details out of those calls.

- [Privacy statement](https://nordai.eu/en/privacy/)
- [Terms of use](https://nordai.eu/en/terms/)
- [Help](https://nordai.eu/en/help/) and [contact](https://nordai.eu/en/contact/) (hello@nordai.eu)

## Licence

The files in this repository are licensed under the [MIT License](LICENSE). The licence covers this plugin only. The
NordAI service behind the connector, and the sources it returns, are governed by the
[NordAI terms of use](https://nordai.eu/en/terms/).

## Development

```
nordai/                          the plugin for Claude, and the single source for every package
  .claude-plugin/plugin.json     name, version, description, publisher, links, icon, licence
  .mcp.json                      the connector (type http)
  skills/legal-source-research/  SKILL.md and its reference files
  README.md                      the listing text
  LICENSE                        a copy of the licence (the directory reads it from the plugin folder)
  assets/icon.png                the NordAI icon (512 px)
.claude-plugin/marketplace.json  makes this repository a marketplace (it points at ./nordai)
chatgpt.json                     what the ChatGPT package needs on top of the source
copilot.json, copilot/           what the Microsoft 365 Copilot package needs on top of the source, and its icons
bouw.py                          builds the packages into dist/
tests/test_formaat.py            format, limits, house rules, and that every package comes from the same source
```

Python 3 with the standard library only:

```
python3 -m unittest discover -s tests -v   # with `claude` on the PATH, also `claude plugin validate`
python3 bouw.py                            # dist/: the Claude and ChatGPT packages and skills-over-mcp.json
python3 bouw.py --copilot-auth-id <ID>     # also the Microsoft 365 Copilot package
```

For the Copilot package, `--copilot-auth-id` is the OAuth client registration ID from the Teams Developer Portal. Check
its files with `jsonschema` against Microsoft's schemas:
[app manifest 1.25](https://developer.microsoft.com/json-schemas/teams/v1.25/MicrosoftTeams.schema.json),
[declarative agent 1.9](https://developer.microsoft.com/json-schemas/copilot/declarative-agent/v1.9/schema.json) and
[plugin 2.4](https://developer.microsoft.com/json-schemas/copilot/plugin/v2.4/schema.json).

The packages are reproducible: the same source gives the same bytes. For a release, raise `version` in
`nordai/.claude-plugin/plugin.json` (the only place it is set), run the tests and build. The skill follows the NordAI
server instructions and tool descriptions and must not contradict them. Its frontmatter holds only `name` and
`description`, each on one line without quotes, so that Claude, ChatGPT and an MCP server read the same values. The
packages contain no prices or plans and nothing that tells the assistant to prefer NordAI over other sources; the tests
check this.

The NordAI MCP server also serves this skill itself (`skills/list`, MCP extension `io.modelcontextprotocol/skills`);
`dist/skills-over-mcp.json` lists it in that format. A skill that comes both from the plugin and from the server can show
up twice in Claude.

Questions or problems: hello@nordai.eu.
