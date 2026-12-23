"""Toetst het formaat van de bron en van de twee pakketten, en dat beide uit dezelfde bron komen.

    python3 -m unittest discover -s tests -v

De grenzen komen uit de documentatie van Anthropic, OpenAI en Microsoft (19 en 20-12-2026; 22-12 voor de directory).
Alleen de standaardbibliotheek; met PyYAML erbij ook de vergelijking van de frontmatter met een echte YAML-lezer, met
`claude` op het pad ook `claude plugin validate`.
"""
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
import bouw  # noqa: E402

BRON = bouw.BRON
PLUGIN = bouw.lees_json(BRON / ".claude-plugin" / "plugin.json")
MCP = bouw.lees_json(BRON / ".mcp.json")
MARKT = bouw.lees_json(REPO / ".claude-plugin" / "marketplace.json")
EXTRA = bouw.lees_json(REPO / "chatgpt.json")
COPILOT = bouw.lees_json(REPO / "copilot.json")
AUTH_ID = "proef-auth-id"  # in een echt pakket: het OAuth client registration ID uit de Teams Developer Portal
LANDING = REPO.parent / "nordai-landing" / "static"  # de bron van de iconen (brand.py), als de checkout ernaast staat

NAAM = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")  # kleine letters, cijfers, losse streepjes (plugin en skill; ≤ 64)
HTTPS = re.compile(r"^https://[^\s@#]+$")
# De velden van plugin.json die de manifest-referentie van Claude Code noemt en die deze plugin gebruikt of mag gebruiken.
PLUGIN_VELDEN = {"name", "displayName", "version", "description", "author", "homepage", "repository", "license", "keywords",
                 "icon", "documentationUrl", "supportUrl", "privacyPolicyUrl", "termsOfServiceUrl"}
# De velden van de Agent Skills-specificatie: wat buiten Claude Code overal geldt (upload in claude.ai, ChatGPT, MCP).
SKILL_VELDEN = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
# Huisregels van NordAI voor wat in de pakketten staat: geen prijzen, abonnementen of tegoed (richtlijn 1.3 en 5.1 van
# OpenAI), geen aansporing om NordAI boven andere bronnen te kiezen (3.4), en niet wat NordAI nergens noemt.
VERBODEN = re.compile(r"\b(credits?|tegoed|subscriptions?|abonnement\w*|pricing|prices?|prijs|prijzen|free trial|discounts?|"
                      r"upgrade\w*|€|\$\d|boek\w*|books?|"
                      r"(prefer|always use|use only|instead of|rather than|better than) (nordai|other (sources|tools|plugins|connectors)))\b",
                      re.IGNORECASE)


def tekstbestanden(inhoud: dict) -> dict:
    return {n: b.decode("utf-8") for n, b in inhoud.items() if not n.startswith("assets/")}


class Bron(unittest.TestCase):
    def test_manifest_claude(self):
        self.assertFalse(set(PLUGIN) - PLUGIN_VELDEN, "onbekend veld in plugin.json")
        self.assertRegex(PLUGIN["name"], NAAM)
        self.assertLessEqual(len(PLUGIN["name"]), 64)
        self.assertRegex(PLUGIN["version"], r"^\d+\.\d+\.\d+$")
        for veld in ("displayName", "description"):
            self.assertTrue(PLUGIN[veld].strip(), veld)
        self.assertTrue(PLUGIN["author"]["name"].strip())
        for veld in ("homepage", "documentationUrl", "supportUrl", "privacyPolicyUrl", "termsOfServiceUrl"):
            self.assertRegex(PLUGIN[veld], HTTPS, veld)
        self.assertRegex(PLUGIN["author"]["url"], HTTPS)
        self.assertTrue(PLUGIN["icon"].startswith("./"))
        self.assertTrue((BRON / PLUGIN["icon"]).is_file(), "het icoon ontbreekt")
        self.assertLessEqual(len(PLUGIN["keywords"]), 25)  # OpenAI: hooguit 25 bij indienen

    def test_readme_en_licentie(self):
        readme = (BRON / "README.md").read_text(encoding="utf-8")
        zonder_code = re.sub(r"```.*?```", "", readme, flags=re.S)
        self.assertGreaterEqual(len(zonder_code.split()), 40, "de directory van Claude wil een README van 40 woorden")
        # De directory leest de licentie in de map van de plugin, GitHub in de wortel: twee gelijke bestanden, één licentie.
        self.assertEqual(PLUGIN["license"], "MIT")
        licentie = (REPO / "LICENSE").read_text(encoding="utf-8")
        self.assertEqual((BRON / "LICENSE").read_text(encoding="utf-8"), licentie, "nordai/LICENSE is een kopie van LICENSE")
        self.assertTrue(licentie.startswith("MIT License\n\nCopyright (c) 2026 NordAI\n"), "MIT, houder NordAI")

    def test_readme_organisatie(self):
        """De marketplace die een Team/Enterprise-organisatie volgens de README aanmaakt, wijst naar deze repo en map."""
        blokken = re.findall(r"```json\n(.*?)```", (REPO / "README.md").read_text(encoding="utf-8"), flags=re.S)
        self.assertEqual(len(blokken), 1)
        markt = json.loads(re.sub(r"^ {3}", "", blokken[0], flags=re.M))
        self.assertEqual(markt["owner"], MARKT["owner"])
        [plugin] = markt["plugins"]
        self.assertEqual(plugin["name"], PLUGIN["name"])
        self.assertEqual(plugin["source"], {"source": "git-subdir", "url": PLUGIN["repository"] + ".git",
                                            "path": BRON.relative_to(REPO).as_posix()})

    def test_connector_claude(self):
        self.assertEqual(list(MCP), ["mcpServers"])
        self.assertTrue(MCP["mcpServers"])
        for naam, server in MCP["mcpServers"].items():
            self.assertEqual(set(server), {"type", "url"}, f"{naam}: alleen type en url (geen headers, geen geheimen)")
            self.assertIn(server["type"], bouw.TRANSPORT)
            self.assertRegex(server["url"], HTTPS)

    def test_marketplace(self):
        self.assertTrue({"name", "owner", "plugins"} <= set(MARKT))
        self.assertTrue(MARKT["owner"]["name"].strip())
        self.assertEqual(len(MARKT["plugins"]), 1)
        ingang = MARKT["plugins"][0]
        self.assertEqual(ingang["name"], PLUGIN["name"], "de naam in de marketplace is de naam in plugin.json")
        self.assertEqual((REPO / ingang["source"]).resolve(), BRON, "de marketplace wijst naar de bron zelf")
        # naam, beschrijving en versie staan alleen in plugin.json (bij een relatief pad leest Claude ze daar)
        self.assertFalse(set(ingang) - {"name", "source"}, "geen dubbele gegevens in de marketplace-ingang")

    def test_skills(self):
        mappen = bouw.skills()
        self.assertTrue(mappen, "geen skill")
        self.assertEqual({p.name for p in (BRON / "skills").iterdir()}, {m.name for m in mappen}, "elke map onder skills/ is een skill")
        for map_ in mappen:
            with self.subTest(skill=map_.name):
                tekst = (map_ / "SKILL.md").read_text(encoding="utf-8")
                velden = bouw.frontmatter(tekst)
                self.assertFalse(set(velden) - SKILL_VELDEN, "veld buiten de Agent Skills-specificatie")
                self.assertTrue({"name", "description"} <= set(velden))
                self.assertEqual(velden["name"], map_.name, "name is de naam van de map")
                self.assertRegex(velden["name"], NAAM)
                self.assertLessEqual(len(velden["name"]), 64)
                self.assertNotEqual(velden["name"], "anthropic-skills")
                self.assertLessEqual(len(velden["description"]), 1024)
                self.assertNotRegex(velden["description"], r"[<>]|---", "geen punthaken of --- in de beschrijving")
                self.assertLess(len(tekst.split("\n")), 500, "SKILL.md onder de 500 regels")
                self.assertNotRegex(tekst, r"\$\d|\$ARGUMENTS|\$\{", "geen plaatshouders: die vult niet elke host in")
                # elk verwijsbestand wordt in SKILL.md genoemd, en elk genoemd bestand bestaat
                genoemd = set(re.findall(r"`(references/[A-Za-z0-9._-]+)`", tekst))
                aanwezig = {p.relative_to(map_).as_posix() for p in bouw.bestanden(map_)} - {"SKILL.md"}
                self.assertEqual(genoemd, aanwezig)

    def test_frontmatter_is_gewone_yaml(self):
        try:
            import yaml
        except ImportError:
            self.skipTest("PyYAML ontbreekt")
        for map_ in bouw.skills():
            tekst = (map_ / "SKILL.md").read_text(encoding="utf-8")
            echt = yaml.safe_load(tekst.split("\n---\n", 1)[0].removeprefix("---\n"))
            self.assertEqual(bouw.frontmatter(tekst), echt, "de strenge lezer en YAML lezen hetzelfde")

    def test_bestanden(self):
        for p in bouw.bestanden(BRON):
            rel = p.relative_to(BRON).as_posix()
            with self.subTest(bestand=rel):
                self.assertRegex(rel, r"^[A-Za-z0-9._/-]+$", "alleen letters, cijfers, punt, streepje, onderstreping")
                self.assertLessEqual(len(rel.split("/")), 10)
                self.assertLessEqual(len(rel.encode()), 400)
                if rel.startswith("assets/"):
                    self.assertLess(p.stat().st_size, 5 * 1024 * 1024)
                    continue
                self.assertLess(p.stat().st_size, 256 * 1024, "boven 256 KiB houdt de directory van Claude het bestand aan")
                tekst = p.read_bytes().decode("utf-8")
                self.assertTrue(tekst.endswith("\n") and "\r" not in tekst, "eindigt op een regeleinde, zonder CR")

    def test_huisregels(self):
        for naam, tekst in tekstbestanden({p.relative_to(BRON).as_posix(): p.read_bytes() for p in bouw.bestanden(BRON)}).items():
            if naam == "LICENSE":
                continue
            with self.subTest(bestand=naam):
                self.assertIsNone(VERBODEN.search(tekst), f"{VERBODEN.search(tekst)}")
        for tekst in (EXTRA["interface"]["shortDescription"], EXTRA["interface"]["longDescription"], *EXTRA["interface"]["defaultPrompt"]):
            self.assertIsNone(VERBODEN.search(tekst), tekst)
        for tekst in (COPILOT["name_full"], COPILOT["description_short"], COPILOT["description_for_human"], COPILOT["instructions"],
                      COPILOT["disclaimer"], *(s[k] for s in COPILOT["conversation_starters"] for k in ("title", "text"))):
            self.assertIsNone(VERBODEN.search(tekst), tekst)


class Openbaar(unittest.TestCase):
    """De repo is openbaar: geen e-mailadres behalve dat van NordAI, geen IP-adres, geen open werkpunt (zoals de licentie die
    nog gekozen moest worden), geen verwijzing naar een besloten repo van NordAI en niet het woord dat NordAI nergens noemt,
    in elk bestand dat git bijhoudt (ook de toetsen en de beheernotities, niet alleen de pakketten)."""

    ADRES = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")
    IP = re.compile(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])")
    # Besloten repo's waar een lezer van deze repo niet bij kan. nordai-landing blijft: de icoontoets leest die checkout
    # als hij ernaast staat.
    BESLOTEN = re.compile(r"\bnordai-(?:roadmap|toegang|kennislaag|infra|wacht)\b", re.IGNORECASE)
    NIET_NOEMEN = re.compile(r"weg" r"wijzer", re.IGNORECASE)  # in twee delen, anders vindt de toets zichzelf

    def test_geen_interne_gegevens(self):
        try:
            namen = subprocess.run(["git", "ls-files", "-z"], cwd=REPO, capture_output=True, check=True).stdout.decode().split("\0")
        except (OSError, subprocess.CalledProcessError):
            self.skipTest("geen git-checkout")
        for naam in filter(None, namen):
            try:
                tekst = (REPO / naam).read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue  # beeldbestanden
            with self.subTest(bestand=naam):
                self.assertEqual(set(self.ADRES.findall(tekst)) - {"hello@nordai.eu"}, set())
                self.assertEqual(self.IP.findall(tekst), [])
                self.assertNotIn("TO" "DO", tekst)  # in twee delen, anders vindt de toets zichzelf
                self.assertEqual(self.BESLOTEN.findall(tekst), [])
                self.assertIsNone(self.NIET_NOEMEN.search(tekst))


class NoAdviceLine(unittest.TestCase):
    """Nergens de zin dat NordAI geen (juridisch) advies geeft, in welke taal ook (besluit Stefan 22-12-2026: "helemaal
    weghalen gewoon, overal"), net als NoAdviceLine in nordai-landing: niet in de skill, de README's, de manifesten of de
    toetsen. Het patroon staat in delen, anders vindt de toets zichzelf."""

    WOORDGROEP = re.compile(r"juridisch\w* " r"advies|legal " r"advice|geen " r"advies|(?:not|no) " r"advice", re.IGNORECASE)

    def test_nergens(self):
        try:
            namen = subprocess.run(["git", "ls-files", "-z"], cwd=REPO, capture_output=True, check=True).stdout.decode().split("\0")
        except (OSError, subprocess.CalledProcessError):
            namen = [p.relative_to(REPO).as_posix() for p in REPO.rglob("*") if p.is_file() and ".git" not in p.parts]
        for naam in filter(None, namen):
            try:
                tekst = (REPO / naam).read_text(encoding="utf-8")
            except (UnicodeDecodeError, FileNotFoundError):
                continue  # beeldbestanden
            with self.subTest(bestand=naam):
                self.assertIsNone(self.WOORDGROEP.search(tekst))

    def test_niet_in_de_pakketten(self):
        """Ook niet in wat bouw.py uit de manifesten samenstelt (de velden staan in JSON, met escapes)."""
        for tekst in (PLUGIN["description"], EXTRA["interface"]["longDescription"], COPILOT["disclaimer"]):
            self.assertIsNone(self.WOORDGROEP.search(tekst), tekst)


class Pakketten(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.map = Path(tempfile.mkdtemp(prefix="nordai-plugin-"))
        cls.uit = bouw.bouw(cls.map, AUTH_ID)
        cls.claude = cls.lees(cls.uit["claude"])
        cls.chatgpt = cls.lees(cls.uit["chatgpt"])
        cls.copilot = cls.lees(cls.uit["copilot"])
        cls.bron = {p.relative_to(BRON).as_posix(): p.read_bytes() for p in bouw.bestanden(BRON)}

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.map)

    @staticmethod
    def lees(pad):
        with zipfile.ZipFile(pad) as z:
            return {n: z.read(n) for n in z.namelist()}

    def test_claude_is_de_bron(self):
        self.assertEqual(self.claude, self.bron, "het pakket voor Claude is de map nordai/, byte voor byte")
        self.assertIn(".claude-plugin/plugin.json", self.claude, "het manifest in de wortel van de ZIP")

    def test_dezelfde_bron(self):
        gedeeld = {n: b for n, b in self.bron.items() if n not in {".claude-plugin/plugin.json", ".mcp.json"}}
        self.assertEqual({n: b for n, b in self.chatgpt.items() if n not in {"plugin.json", "mcp.json"}}, gedeeld,
                         "skills, README, LICENSE en icoon zijn in beide pakketten dezelfde bytes")
        self.assertTrue(any(n.startswith("skills/") and n.endswith("/SKILL.md") for n in gedeeld))
        manifest = json.loads(self.chatgpt["plugin.json"])
        for veld in ("name", "version", "description", "author", "homepage", "keywords"):
            self.assertEqual(manifest[veld], PLUGIN[veld], veld)
        servers = json.loads(self.chatgpt["mcp.json"])["mcpServers"]
        self.assertEqual({n: s["url"] for n, s in servers.items()}, {n: s["url"] for n, s in MCP["mcpServers"].items()},
                         "beide pakketten wijzen naar dezelfde MCP-server")

    def test_manifest_chatgpt(self):
        manifest = json.loads(self.chatgpt["plugin.json"])
        self.assertEqual(manifest["$schema"], bouw.PLUGIN_SCHEMA)
        self.assertFalse({"skills", "mcpServers", "apps", "hooks"} & set(manifest), "draagbaar: skills/ en mcp.json vindt de host zelf")
        self.assertLessEqual(len(manifest["description"]), 4000)
        openai = manifest["extensions"]["com.openai"]
        self.assertFalse({"apps", "hooks"} & set(openai), "een ZIP met apps of hooks kan niet ingediend worden")
        i = openai["interface"]
        self.assertTrue({"displayName", "shortDescription", "longDescription", "developerName", "category"} <= set(i))
        self.assertLessEqual(len(i["displayName"]), 30)
        self.assertLessEqual(len(i["shortDescription"]), 30)
        self.assertLessEqual(len(i["longDescription"]), 4000)
        self.assertLessEqual(len(i["developerName"]), 80)
        self.assertNotRegex(i["displayName"], r"(?i)\b(mcp|plugin)\b")
        for veld in ("websiteURL", "supportURL", "privacyPolicyURL", "termsOfServiceURL"):  # alle vier nodig bij een MCP-server
            self.assertRegex(i[veld], HTTPS, veld)
            self.assertLessEqual(len(i[veld]), 1024)
        prompts = i["defaultPrompt"]
        self.assertLessEqual(len(prompts), 3)
        self.assertEqual(len(set(prompts)), len(prompts))
        for p in prompts:
            self.assertLessEqual(len(p), 128, p)
            self.assertNotIn("@", p)
        self.assertLessEqual(len(i["capabilities"]), 20)
        for veld in ("logo", "composerIcon"):
            self.assertTrue(i[veld].startswith("./"))
            self.assertIn(i[veld][2:], self.chatgpt, f"{veld} zit in de ZIP")

    def test_connector_chatgpt(self):
        mcp = json.loads(self.chatgpt["mcp.json"])
        self.assertEqual(mcp["$schema"], bouw.MCP_SCHEMA)
        self.assertEqual(len(mcp["mcpServers"]), 1, "per plugin is één MCP-server te verbinden")
        for server in mcp["mcpServers"].values():
            self.assertEqual(server["type"], "streamable-http")
            self.assertRegex(server["url"], HTTPS)
            self.assertNotIn("headers", server)
            auth = server["extensions"]["com.openai"]["auth"]
            self.assertEqual(auth["type"], "oauth")
            self.assertEqual(auth["client"], {"mode": "cimd"}, "bij cimd alleen mode in client")
            for veld in ("authorizationUrl", "tokenUrl"):
                self.assertRegex(auth[veld], HTTPS, veld)
            self.assertNotRegex(json.dumps(auth), r"(?i)secret|password|bearer|api_key")

    def test_skills_over_mcp(self):
        lijst = json.loads(self.uit["skills"].read_text(encoding="utf-8"))["skills"]
        self.assertEqual(len(lijst), len(bouw.skills()))
        self.assertLess(len(json.dumps(lijst).encode()), 512 * 1024, "de lijst blijft onder 512 KiB")
        for skill in lijst:
            naam = skill["frontmatter"]["name"]
            self.assertEqual(skill["uri"], f"skill://{naam}/SKILL.md")
            self.assertLess(len(json.dumps(skill["frontmatter"]).encode()), 32 * 1024)
            uris = [r["uri"] for r in skill["resources"]]
            self.assertIn(skill["uri"], uris)
            self.assertEqual(len(uris), len(set(uris)))
            for r in skill["resources"]:
                pad = r["uri"].removeprefix("skill://")
                inhoud = self.bron[f"skills/{pad}"]  # dezelfde bytes als in beide pakketten
                self.assertEqual(r["digest"], "sha256:" + hashlib.sha256(inhoud).hexdigest())
                self.assertEqual(r["size"], len(inhoud))

    def test_reproduceerbaar(self):
        with tempfile.TemporaryDirectory() as tweede:
            opnieuw = bouw.bouw(Path(tweede), AUTH_ID)
            for soort in self.uit:
                self.assertEqual(self.uit[soort].read_bytes(), opnieuw[soort].read_bytes(), soort)


class Copilot(unittest.TestCase):
    """Het app-pakket voor Microsoft 365 Copilot (schema's: app manifest 1.25, declaratieve agent 1.9, plugin 2.4; grenzen
    uit de documentatie van 20-12-2026). De volledige schemacontrole staat in de README."""

    @classmethod
    def setUpClass(cls):
        cls.map = Path(tempfile.mkdtemp(prefix="nordai-copilot-"))
        cls.pakket = Pakketten.lees(bouw.bouw(cls.map, AUTH_ID)["copilot"])
        cls.manifest = json.loads(cls.pakket["manifest.json"])
        cls.agent = json.loads(cls.pakket["declarativeAgent.json"])
        cls.actie = json.loads(cls.pakket["ai-plugin.json"])

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.map)

    def test_zonder_inlog_id_geen_pakket(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertNotIn("copilot", bouw.bouw(Path(d)))

    def test_inhoud_en_dezelfde_skills(self):
        bron = {p.relative_to(BRON).as_posix(): p.read_bytes() for p in bouw.bestanden(BRON)}
        skills = {n: b for n, b in bron.items() if n.startswith("skills/")}
        self.assertEqual({n: b for n, b in self.pakket.items() if n.startswith("skills/")}, skills, "de skills byte voor byte uit de bron")
        self.assertEqual(set(self.pakket) - set(skills), {"manifest.json", "declarativeAgent.json", "ai-plugin.json", "color.png", "outline.png"})
        self.assertEqual(self.agent["agent_skills"], [{"folder": f"skills/{p.name}"} for p in bouw.skills()])
        self.assertLessEqual(len(self.agent["agent_skills"]), 8)
        self.assertLessEqual(len(skills), 350)
        self.assertLessEqual(sum(len(b) for b in self.pakket.values()), 10 * 1024 * 1024)
        for naam, b in skills.items():
            if naam.endswith("/SKILL.md"):
                self.assertLess(len(b.decode("utf-8")), 20000, naam)

    def test_manifest(self):
        m = self.manifest
        self.assertRegex(m["id"], r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
        self.assertEqual(m["version"], PLUGIN["version"])
        self.assertLessEqual(len(m["name"]["short"]), 30)
        self.assertLessEqual(len(m["name"]["full"]), 100)
        self.assertLessEqual(len(m["description"]["short"]), 80)
        self.assertLessEqual(len(m["description"]["full"]), 4000)
        for veld in ("websiteUrl", "privacyUrl", "termsOfUseUrl"):
            self.assertRegex(m["developer"][veld], HTTPS, veld)
        self.assertEqual(m["copilotAgents"]["declarativeAgents"], [{"id": "nordai", "file": "declarativeAgent.json"}])
        self.assertRegex(m["accentColor"], r"^#[0-9A-F]{6}$")

    def test_iconen(self):
        for naam, maat in (("color.png", 192), ("outline.png", 32)):
            data = self.pakket[naam]
            self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n", naam)
            self.assertEqual(int.from_bytes(data[16:20], "big"), maat, naam)
            self.assertEqual(int.from_bytes(data[20:24], "big"), maat, naam)
        self.assertEqual(self.manifest["accentColor"], bouw.accent(self.pakket["color.png"]), "het accent is het vlak van het icoon")
        self.assertEqual(self.manifest["accentColor"], "#1F4F8F", "linksonder: het blauw van het merk (--logo-field), geen mengkleur")

    @unittest.skipUnless(LANDING.is_dir(), "nordai-landing staat niet naast deze repo")
    def test_iconen_uit_de_merkbron(self):
        self.assertEqual(self.pakket["color.png"], (LANDING / "icoon-192.png").read_bytes(), "copilot/color.png = brand.py icoon-192.png")
        self.assertEqual(self.pakket["outline.png"], (LANDING / "icoon-omtrek-32.png").read_bytes(), "copilot/outline.png = brand.py icoon-omtrek-32.png")
        self.assertEqual((REPO / "nordai" / "assets" / "icon.png").read_bytes(), (LANDING / "icoon.png").read_bytes(), "nordai/assets/icon.png = brand.py icoon.png")

    def test_agent(self):
        a = self.agent
        self.assertEqual(a["version"], "v1.9")
        self.assertLessEqual(len(a["name"]), 100)
        self.assertLessEqual(len(a["description"]), 1000)
        self.assertLessEqual(len(a["instructions"]), 8000)
        self.assertLessEqual(len(a["conversation_starters"]), 12)
        self.assertLessEqual(len(a["disclaimer"]["text"]), 500)
        self.assertEqual(a["actions"], [{"id": "nordai", "file": "ai-plugin.json"}])
        self.assertIs(a["behavior_overrides"]["special_instructions"]["discourage_model_knowledge"], True)
        self.assertIn("legal-source-research", a["instructions"], "de instructies wijzen naar de skill")

    def test_actie(self):
        (runtime,) = self.actie["runtimes"]
        self.assertEqual(runtime["type"], "RemoteMCPServer")
        self.assertEqual(runtime["spec"]["url"], MCP["mcpServers"]["nordai"]["url"])
        self.assertEqual(runtime["auth"], {"type": "OAuthPluginVault", "reference_id": AUTH_ID})
        self.assertEqual((self.actie["functions"], runtime["run_for_functions"]), ([], ["*"]), "dynamische tooldetectie")
        self.assertEqual(self.actie["privacy_policy_url"], PLUGIN["privacyPolicyUrl"])


@unittest.skipUnless(shutil.which("claude"), "claude staat niet op het pad")
class ClaudeValidate(unittest.TestCase):
    def valideer(self, pad, *opties):
        r = subprocess.run(["claude", "plugin", "validate", "--strict", *opties, str(pad)], capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_plugin(self):
        self.valideer(BRON, "--profile", "directory")  # ook wat de directory van Anthropic zou weigeren (een deel ervan)

    def test_marketplace(self):
        self.valideer(REPO)


if __name__ == "__main__":
    unittest.main()
