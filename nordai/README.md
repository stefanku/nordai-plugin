# NordAI

Research EU and Dutch law with your assistant, from the sources themselves. NordAI returns legislation per provision,
case law of the Court of Justice of the EU and Dutch courts, guidance and decisions of supervisory authorities,
parliamentary papers and pending proposals, on data protection, artificial intelligence, cybersecurity and data. Every
source comes with its exact place, its version and its legal status. NordAI provides sources, not legal advice.

## What is in the plugin

- **The NordAI connector**: the remote MCP server at `https://mcp.nordai.eu/mcp`. All its tools are read-only. Sign in
  with your NordAI account when you connect it.
- **The skill `legal-source-research`**: the research method. The assistant starts from the provision and its legal
  status, then searches guidance, case law and, where relevant, legislative history and pending proposals; it cites
  each source by its exact place with a link to the passage and to the official publisher, reports what is not in
  force, and says what NordAI did not find instead of filling the gap from memory.

## Use it

Connect NordAI on the plugin's page, then ask a question, for example:

- "What does Art. 6(1)(f) GDPR require, and how do the EDPB and the Court of Justice read it?"
- "Wat zegt de Autoriteit Persoonsgegevens over het gerechtvaardigd belang?"
- "Is Article 50 of the AI Act in force yet, and are changes pending?"
- "Check the citations in this memo."
- "Show paragraph 49 of the KNLTB judgment (C-621/22)."

Ask to see a source and the assistant opens the passage in the NordAI viewer, in the conversation where the app
supports it.

## Data

The plugin itself stores nothing. Through the connector, NordAI receives only what the assistant puts in a tool call:
search terms, citations and the identifiers of the sources it opens. The skill tells the assistant to keep names and
other personal details out of those calls. NordAI does not receive your conversation or your files. See the
[privacy statement](https://nordai.eu/en/privacy/) and the [terms](https://nordai.eu/en/terms/).

## Help

[Help](https://nordai.eu/en/help/) · [Contact](https://nordai.eu/en/contact/)
