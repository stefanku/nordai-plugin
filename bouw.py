#!/usr/bin/env python3
"""Bouwt uit één bron (de map `nordai/`) de pakketten voor Claude en voor ChatGPT/Codex.

De bron is zelf de Claude-plugin: `.claude-plugin/plugin.json`, `.mcp.json`, `skills/`, README en LICENSE. Zo kan de repo
zonder bouwstap als marketplace dienen (`.claude-plugin/marketplace.json` wijst naar `./nordai`) en staat geen tekst dubbel.

    python3 bouw.py            # schrijft naar dist/
    python3 bouw.py --uit DIR  # naar een andere map (de test)

Uitvoer:
- nordai-claude-<versie>.zip    de map nordai/ zoals ze is (uploaden in claude.ai: Plugins > Add > Upload plugin)
- nordai-chatgpt-<versie>.zip   het draagbare formaat van OpenAI (Agent Plugins): plugin.json en mcp.json in de wortel,
                                dezelfde skills/, assets/, README en LICENSE
- skills-over-mcp.json          de skills zoals een MCP-server ze opsomt (`skills/list`, extensie
                                io.modelcontextprotocol/skills): uri, frontmatter, en per bestand digest en grootte

Alleen de standaardbibliotheek. De ZIP's zijn reproduceerbaar (vaste volgorde en tijd): dezelfde bron geeft dezelfde bytes.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import zipfile
from pathlib import Path

HIER = Path(__file__).resolve().parent
BRON = HIER / "nordai"
SYSTEEMBESTANDEN = {".DS_Store", "Thumbs.db", "desktop.ini", "__MACOSX"}  # beide directories weigeren ze

PLUGIN_SCHEMA = "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
MCP_SCHEMA = "https://agent-plugins.org/schemas/1.0.0/mcp.schema.json"
# Claude noemt het transport `http`, het draagbare formaat `streamable-http`.
TRANSPORT = {"http": "streamable-http"}


def lees_json(pad: Path) -> dict:
    return json.loads(pad.read_text(encoding="utf-8"))


def bestanden(map_: Path) -> list[Path]:
    """Alle bestanden onder een map, gesorteerd; een systeembestand of een koppeling is een fout."""
    uit = []
    for p in sorted(map_.rglob("*")):
        if SYSTEEMBESTANDEN & set(p.relative_to(map_).parts):
            raise SystemExit(f"systeembestand in de bron: {p}")
        if p.is_symlink():
            raise SystemExit(f"koppeling in de bron (de directory van Claude wil gewone bestanden): {p}")
        if p.is_file():
            uit.append(p)
    return uit


def frontmatter(tekst: str) -> dict[str, str]:
    """De frontmatter van een SKILL.md, in de strenge vorm die deze repo zichzelf oplegt: `sleutel: waarde` op één regel,
    zonder aanhalingstekens. Dan leest elke host hetzelfde, en kan een MCP-server de velden opsommen zonder YAML-bibliotheek
    (de test vergelijkt met een echte YAML-lezer)."""
    regels = tekst.split("\n")
    if regels[0] != "---":
        raise ValueError("SKILL.md begint niet met ---")
    einde = regels.index("---", 1)
    velden: dict[str, str] = {}
    for regel in regels[1:einde]:
        sleutel, scheiding, waarde = regel.partition(": ")
        if not scheiding or not sleutel or sleutel != sleutel.strip() or not waarde.strip():
            raise ValueError(f"frontmatter: geen `sleutel: waarde` op één regel: {regel[:60]!r}")
        if sleutel in velden:
            raise ValueError(f"frontmatter: {sleutel} staat er twee keer")
        velden[sleutel] = waarde.strip()
    return velden


def skills() -> list[Path]:
    return sorted(p.parent for p in (BRON / "skills").glob("*/SKILL.md"))


def skills_over_mcp() -> dict:
    """De invoer voor `skills/list` en `skills/get`: per skill het adres van SKILL.md, de frontmatter en elk bestand met
    `sha256:<hex>` en het aantal bytes. De server zet er zelf `resultType`, `ttlMs` en `cacheScope` bij."""
    lijst = []
    for map_ in skills():
        naam = map_.name
        uri = lambda p: f"skill://{naam}/{p.relative_to(map_).as_posix()}"  # noqa: E731
        lijst.append({
            "uri": f"skill://{naam}/SKILL.md",
            "frontmatter": frontmatter((map_ / "SKILL.md").read_text(encoding="utf-8")),
            "resources": [{"uri": uri(p), "digest": "sha256:" + hashlib.sha256(p.read_bytes()).hexdigest(), "size": p.stat().st_size}
                          for p in bestanden(map_)],
        })
    return {"skills": lijst}


def chatgpt_manifest(plugin: dict, extra: dict) -> dict:
    """`plugin.json` in het draagbare formaat, met de gegevens voor OpenAI onder `extensions.com.openai`."""
    uit = {"$schema": PLUGIN_SCHEMA, **{k: plugin[k] for k in ("name", "version", "description", "author", "homepage",
                                                                "repository", "license", "keywords") if k in plugin}}
    interface = {
        "displayName": plugin["displayName"],
        "developerName": plugin["author"]["name"],
        "websiteURL": plugin["homepage"],
        "supportURL": plugin["supportUrl"],
        "privacyPolicyURL": plugin["privacyPolicyUrl"],
        "termsOfServiceURL": plugin["termsOfServiceUrl"],
        "composerIcon": plugin["icon"],
        "logo": plugin["icon"],
        **extra["interface"],
    }
    uit["extensions"] = {"com.openai": {"interface": interface}}
    return uit


def chatgpt_mcp(mcp: dict, extra: dict) -> dict:
    """`mcp.json` in het draagbare formaat: dezelfde servers, met het transport bij naam en de inlogwijze voor OpenAI."""
    servers = {}
    for naam, s in mcp["mcpServers"].items():
        servers[naam] = {"type": TRANSPORT[s["type"]], "url": s["url"], "extensions": {"com.openai": {"auth": extra["auth"]}}}
    return {"$schema": MCP_SCHEMA, "mcpServers": servers}


def json_bytes(gegevens: dict) -> bytes:
    return (json.dumps(gegevens, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def schrijf_zip(pad: Path, inhoud: dict[str, bytes]) -> None:
    with zipfile.ZipFile(pad, "w", zipfile.ZIP_DEFLATED) as z:
        for naam in sorted(inhoud):
            info = zipfile.ZipInfo(naam, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, inhoud[naam])


def bouw(uit: Path) -> dict[str, Path]:
    plugin = lees_json(BRON / ".claude-plugin" / "plugin.json")
    mcp = lees_json(BRON / ".mcp.json")
    extra = lees_json(HIER / "chatgpt.json")
    bron = {p.relative_to(BRON).as_posix(): p.read_bytes() for p in bestanden(BRON)}
    uit.mkdir(parents=True, exist_ok=True)
    versie = plugin["version"]

    claude = uit / f"nordai-claude-{versie}.zip"
    schrijf_zip(claude, bron)

    # ChatGPT: alles uit de bron behalve de twee bestanden die alleen Claude leest; daarvoor in de plaats de draagbare.
    alleen_claude = {".claude-plugin/plugin.json", ".mcp.json"}
    chatgpt = uit / f"nordai-chatgpt-{versie}.zip"
    schrijf_zip(chatgpt, {**{n: b for n, b in bron.items() if n not in alleen_claude},
                          "plugin.json": json_bytes(chatgpt_manifest(plugin, extra)),
                          "mcp.json": json_bytes(chatgpt_mcp(mcp, extra))})

    lijst = uit / "skills-over-mcp.json"
    lijst.write_bytes(json_bytes(skills_over_mcp()))
    return {"claude": claude, "chatgpt": chatgpt, "skills": lijst}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--uit", type=Path, default=HIER / "dist", help="de map voor de pakketten (standaard dist/)")
    for soort, pad in bouw(parser.parse_args().uit).items():
        print(f"{soort}: {pad} ({pad.stat().st_size} bytes)", file=sys.stdout)
