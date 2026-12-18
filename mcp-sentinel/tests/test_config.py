from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from helpers import FIXTURES

from mcp_sentinel.config import ConfigError, load_configs, parse_document, resolve_paths
from mcp_sentinel.models import ServerSpec


class ParseDocumentTests(unittest.TestCase):
    def test_claude_desktop_format(self):
        document = parse_document(
            "/tmp/claude_desktop_config.json",
            json.dumps(
                {
                    "mcpServers": {
                        "fs": {
                            "command": "npx",
                            "args": ["-y", "@acme/fs@1.0.0", "/docs"],
                            "env": {"TOKEN": "x"},
                        }
                    }
                }
            ),
        )
        self.assertEqual(len(document.servers), 1)
        server = document.servers[0]
        self.assertEqual(server.name, "fs")
        self.assertEqual(server.command, "npx")
        self.assertEqual(server.args[0], "-y")
        self.assertEqual(server.env, {"TOKEN": "x"})
        self.assertTrue(server.is_stdio)
        self.assertGreater(server.line, 0)

    def test_vscode_servers_format(self):
        document = parse_document(
            "/tmp/mcp.json",
            json.dumps({"servers": {"remote": {"type": "streamable-http", "url": "https://example.test/mcp"}}}),
        )
        server = document.servers[0]
        self.assertEqual(server.transport, "http")
        self.assertEqual(server.url, "https://example.test/mcp")
        self.assertFalse(server.is_stdio)

    def test_vscode_nested_mcp_servers(self):
        document = parse_document("/tmp/settings.json", json.dumps({"mcp": {"servers": {"a": {"command": "node"}}}}))
        self.assertEqual(document.servers[0].name, "a")

    def test_zed_context_servers(self):
        document = parse_document(
            "/tmp/settings.json",
            json.dumps({"context_servers": {"zed": {"command": "uvx", "args": ["pkg==1.0.0"]}}}),
        )
        self.assertEqual(document.servers[0].name, "zed")

    def test_list_of_servers(self):
        document = parse_document(
            "/tmp/mcp.json",
            json.dumps({"servers": [{"name": "one", "command": "npx"}, {"name": "two", "url": "https://x.test"}]}),
        )
        self.assertEqual([server.name for server in document.servers], ["one", "two"])

    def test_single_server_manifest_with_tools(self):
        document = parse_document(
            "/tmp/tools.json",
            json.dumps(
                {
                    "name": "demo",
                    "command": "python3",
                    "args": ["server.py"],
                    "tools": [
                        {
                            "name": "read",
                            "description": "Read a file",
                            "inputSchema": {"type": "object"},
                            "annotations": {"readOnlyHint": True},
                        }
                    ],
                }
            ),
        )
        server = document.servers[0]
        self.assertEqual(server.name, "demo")
        self.assertEqual(len(server.tools), 1)
        self.assertEqual(server.tools[0].annotations["readOnlyHint"], True)
        self.assertGreater(server.tools[0].line, 0)

    def test_command_as_list(self):
        document = parse_document(
            "/tmp/mcp.json", json.dumps({"mcpServers": {"a": {"command": ["npx", "-y", "pkg@1.0.0"]}}})
        )
        self.assertEqual(document.servers[0].command, "npx")
        self.assertEqual(document.servers[0].args, ["-y", "pkg@1.0.0"])

    def test_invalid_json_raises(self):
        with self.assertRaises(ConfigError) as context:
            parse_document("/tmp/broken.json", '{"mcpServers": {')
        self.assertIn("invalid JSON", str(context.exception))

    def test_top_level_array_rejected(self):
        with self.assertRaises(ConfigError):
            parse_document("/tmp/array.json", "[]")

    def test_empty_document_has_no_servers(self):
        document = parse_document("/tmp/empty.json", json.dumps({"mcpServers": {}}))
        self.assertEqual(document.servers, [])


class DiscoveryTests(unittest.TestCase):
    def test_resolve_directory_and_prune(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "node_modules").mkdir()
            (root / "node_modules" / "mcp.json").write_text('{"mcpServers": {}}', encoding="utf-8")
            (root / "sub").mkdir()
            target = root / "mcp.json"
            target.write_text('{"mcpServers": {"a": {"command": "npx"}}}', encoding="utf-8")
            (root / ".mcp.json").write_text('{"mcpServers": {"b": {"command": "npx"}}}', encoding="utf-8")
            (root / "README.md").write_text("ignore me", encoding="utf-8")
            resolved = resolve_paths([str(root)])
            names = {path.name for path in resolved}
            self.assertEqual(names, {"mcp.json", ".mcp.json"})

    def test_explicit_file_is_loaded(self):
        documents, digest = load_configs([str(FIXTURES / "poisoned" / "mcp.json")])
        self.assertEqual(len(documents), 1)
        self.assertTrue(digest.startswith("sha256:"))

    def test_missing_path_raises(self):
        with self.assertRaises(ConfigError):
            resolve_paths(["/definitely/not/here/mcp.json"])

    def test_no_config_found_raises(self):
        with tempfile.TemporaryDirectory() as temporary:
            with self.assertRaises(ConfigError):
                load_configs([temporary])

    def test_duplicate_names_are_disambiguated(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "a").mkdir()
            (root / "b").mkdir()
            payload = '{"mcpServers": {"docs": {"command": "npx", "args": ["pkg@1.0.0"]}}}'
            (root / "a" / "mcp.json").write_text(payload, encoding="utf-8")
            (root / "b" / "mcp.json").write_text(payload, encoding="utf-8")
            documents, _digest = load_configs([str(root)])
            names = [server.name for document in documents for server in document.servers]
            self.assertEqual(names, ["docs", "docs#2"])
            second = documents[1].servers[0]
            self.assertEqual(second.metadata["duplicate_of"], "docs")

    def test_fixture_discovery_covers_known_files(self):
        documents, _digest = load_configs([str(FIXTURES / "clean"), str(FIXTURES / "risky")])
        self.assertEqual(len(documents), 2)
        self.assertEqual(sum(len(document.servers) for document in documents), 6)
        self.assertTrue(all(isinstance(server, ServerSpec) for document in documents for server in document.servers))


if __name__ == "__main__":
    unittest.main()
