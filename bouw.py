#!/usr/bin/env python3
"""Bouwt uit één bron (de map `nordai/`) de pakketten voor Claude, voor ChatGPT/Codex en voor Microsoft 365 Copilot.

De bron is zelf de Claude-plugin: `.claude-plugin/plugin.json`, `.mcp.json`, `skills/`, README en LICENSE. Zo kan de repo
zonder bouwstap als marketplace dienen (`.claude-plugin/marketplace.json` wijst naar `./nordai`) en staat geen tekst dubbel.

    python3 bouw.py            # schrijft naar dist/
    python3 bouw.py --uit DIR  # naar een andere map (de test)

Uitvoer:
- nordai-claude-<versie>.zip    de map nordai/ zoals ze is (uploaden in claude.ai: Plugins > Add > Upload plugin)
- nordai-chatgpt-<versie>.zip   het draagbare formaat van OpenAI (Agent Plugins): plugin.json en mcp.json in de wortel,
                                dezelfde skills/, assets/, README en LICENSE
- nordai-copilot-<versie>.zip   alleen met --copilot-auth-id: het app-pakket voor Microsoft 365 Copilot (declaratieve
                                agent NordAI, de MCP-server als actie, dezelfde skills/ als agent-skill, iconen uit copilot/)
- skills-over-mcp.json          de skills zoals een MCP-server ze opsomt (`skills/list`, extensie
                                io.modelcontextprotocol/skills): uri, frontmatter, en per bestand digest en grootte

Alleen de standaardbibliotheek. De ZIP's zijn reproduceerbaar (vaste volgorde en tijd): dezelfde bron geeft dezelfde bytes.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
import sys
import zipfile
import zlib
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


COPILOT = HIER / "copilot"
TEAMS_SCHEMA = "https://developer.microsoft.com/json-schemas/teams/v{v}/MicrosoftTeams.schema.json"
AGENT_SCHEMA = "https://developer.microsoft.com/json-schemas/copilot/declarative-agent/v1.9/schema.json"
ACTIE_SCHEMA = "https://developer.microsoft.com/json-schemas/copilot/plugin/v2.4/schema.json"


def accent(png: bytes) -> str:
    """Het accent van de app: de kleur van de pixel linksonder van een PNG uit nordai-landing brand.py (8 bits RGBA,
    filter 0), als #rrggbb. Het vlak van het icoon loopt van linksonder (blauw: --logo-field, de effen kleur van het merk)
    naar rechtsboven (violet); linksonder is dus het accent, niet een mengkleur uit het verloop."""
    pos, idat, maat = 8, b"", 0
    while pos < len(png):
        (lengte,) = struct.unpack(">I", png[pos : pos + 4])
        soort, inhoud = png[pos + 4 : pos + 8], png[pos + 8 : pos + 8 + lengte]
        if soort == b"IHDR":
            maat = struct.unpack(">I", inhoud[:4])[0]
        elif soort == b"IDAT":
            idat += inhoud
        pos += 12 + lengte
    ruw = zlib.decompress(idat)
    rij = (maat - 1) * (maat * 4 + 1)
    if not maat or ruw[rij] != 0:
        raise ValueError("color.png: niet geschreven door brand.py (filter in de onderste rij)")
    return "#" + ruw[rij + 1 : rij + 4].hex().upper()


def copilot_pakket(plugin: dict, mcp: dict, extra: dict, skills_bron: dict[str, bytes], auth_id: str) -> dict[str, bytes]:
    """Het app-pakket voor Microsoft 365 Copilot: manifest.json, de declaratieve agent, de actie (de MCP-server, met
    dynamische tooldetectie en het inlog-ID uit de Teams Developer Portal), de iconen en de skill (dezelfde map)."""
    (naam, server), = mcp["mcpServers"].items()
    kleur = (COPILOT / "color.png").read_bytes()
    manifest = {
        "$schema": TEAMS_SCHEMA.format(v=extra["manifest_version"]),
        "manifestVersion": extra["manifest_version"],
        "version": plugin["version"],
        "id": extra["app_id"],
        "developer": {"name": plugin["author"]["name"], "websiteUrl": plugin["homepage"],
                      "privacyUrl": plugin["privacyPolicyUrl"], "termsOfUseUrl": plugin["termsOfServiceUrl"]},
        "icons": {"color": "color.png", "outline": "outline.png"},
        "name": {"short": plugin["displayName"], "full": extra["name_full"]},
        "description": {"short": extra["description_short"], "full": plugin["description"]},
        "accentColor": accent(kleur),
        "copilotAgents": {"declarativeAgents": [{"id": naam, "file": "declarativeAgent.json"}]},
        "validDomains": [],
    }
    agent = {
        "$schema": AGENT_SCHEMA,
        "version": "v1.9",
        "name": plugin["displayName"],
        "description": plugin["description"],
        "instructions": extra["instructions"],
        "conversation_starters": extra["conversation_starters"],
        "actions": [{"id": naam, "file": "ai-plugin.json"}],
        "agent_skills": [{"folder": map_} for map_ in sorted({n.rsplit("/", 1)[0] for n in skills_bron if n.endswith("/SKILL.md")})],
        "behavior_overrides": {"special_instructions": {"discourage_model_knowledge": True}},
        "disclaimer": {"text": extra["disclaimer"]},
    }
    actie = {
        "$schema": ACTIE_SCHEMA,
        "schema_version": "v2.4",
        "name_for_human": plugin["displayName"],
        "namespace": naam,
        "description_for_human": extra["description_for_human"],
        "description_for_model": plugin["description"],
        "contact_email": extra["contact_email"],
        "legal_info_url": plugin["termsOfServiceUrl"],
        "privacy_policy_url": plugin["privacyPolicyUrl"],
        "functions": [],
        "runtimes": [{"type": "RemoteMCPServer", "auth": {"type": "OAuthPluginVault", "reference_id": auth_id},
                      "spec": {"url": server["url"]}, "run_for_functions": ["*"]}],
    }
    return {"manifest.json": json_bytes(manifest), "declarativeAgent.json": json_bytes(agent), "ai-plugin.json": json_bytes(actie),
            "color.png": kleur, "outline.png": (COPILOT / "outline.png").read_bytes(), **skills_bron}


def json_bytes(gegevens: dict) -> bytes:
    return (json.dumps(gegevens, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def schrijf_zip(pad: Path, inhoud: dict[str, bytes]) -> None:
    with zipfile.ZipFile(pad, "w", zipfile.ZIP_DEFLATED) as z:
        for naam in sorted(inhoud):
            info = zipfile.ZipInfo(naam, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, inhoud[naam])


def bouw(uit: Path, copilot_auth_id: str | None = None) -> dict[str, Path]:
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
    paden = {"claude": claude, "chatgpt": chatgpt, "skills": lijst}

    # Microsoft 365 Copilot: alleen met het inlog-ID uit de Teams Developer Portal (zonder kan de agent niet inloggen)
    if copilot_auth_id:
        copilot = uit / f"nordai-copilot-{versie}.zip"
        skills_bron = {n: b for n, b in bron.items() if n.startswith("skills/")}
        schrijf_zip(copilot, copilot_pakket(plugin, mcp, lees_json(HIER / "copilot.json"), skills_bron, copilot_auth_id))
        paden["copilot"] = copilot
    return paden


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--uit", type=Path, default=HIER / "dist", help="de map voor de pakketten (standaard dist/)")
    parser.add_argument("--copilot-auth-id", help="het OAuth client registration ID uit de Teams Developer Portal; "
                        "alleen dan komt er een pakket voor Microsoft 365 Copilot")
    args = parser.parse_args()
    for soort, pad in bouw(args.uit, args.copilot_auth_id).items():
        print(f"{soort}: {pad} ({pad.stat().st_size} bytes)", file=sys.stdout)
