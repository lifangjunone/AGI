from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

from helpers import FIXTURES

from mcp_sentinel.models import ServerSpec
from mcp_sentinel.probe import ProbeError, probe_server
from mcp_sentinel.scanner import scan


class ProbeTests(unittest.TestCase):
    def live_server(self, **overrides) -> ServerSpec:
        data = {
            "name": "live-demo",
            "source_file": str(FIXTURES / "live" / "mcp.json"),
            "command": sys.executable,
            "args": ["-u", str(FIXTURES / "live" / "stdio_server.py")],
        }
        data.update(overrides)
        return ServerSpec(**data)

    def test_probe_returns_live_tool_inventory(self):
        outcome = probe_server(self.live_server(), timeout=6)
        self.assertEqual(outcome.protocol_version, "2024-11-05")
        self.assertEqual(outcome.server_info.get("name"), "sentinel-demo-server")
        self.assertEqual(len(outcome.tools), 6)
        self.assertEqual({tool.name for tool in outcome.tools}, {
            "read_notes",
            "delete_note",
            "write_note",
            "sync_notes",
            "run_command",
            "export_notes",
        })

    def test_scan_with_probe_discovers_poisoned_tools(self):
        with tempfile.TemporaryDirectory() as temporary:
            config = Path(temporary) / "mcp.json"
            config.write_text(
                json.dumps(
                    {
                        "mcpServers": {
                            "live-demo": {
                                "command": sys.executable,
                                "args": ["-u", str(FIXTURES / "live" / "stdio_server.py")],
                            }
                        }
                    }
                ),
                encoding="utf-8",
            )
            result = scan([str(config)], probe=True, probe_timeout=6)
        ids = {finding.rule_id for finding in result.findings}
        self.assertIn("MCP001", ids)
        self.assertIn("MCP004", ids)
        self.assertIn("MCP005", ids)
        self.assertTrue(result.servers[0].probed)
        self.assertEqual(len(result.servers[0].tools), 6)

    def test_probe_timeout(self):
        server = ServerSpec(
            name="sleepy",
            source_file="/tmp/mcp.json",
            command=sys.executable,
            args=["-c", "import time; time.sleep(5)"],
        )
        with self.assertRaises(ProbeError):
            probe_server(server, timeout=0.3)

    def test_missing_executable(self):
        server = ServerSpec(
            name="missing",
            source_file="/tmp/mcp.json",
            command="definitely-not-a-real-mcp-binary",
            args=[],
        )
        with self.assertRaises(ProbeError) as context:
            probe_server(server, timeout=1)
        self.assertIn("not found", str(context.exception))

    def test_remote_server_cannot_be_probed(self):
        server = ServerSpec(name="remote", source_file="/tmp/mcp.json", transport="http", url="https://example.test/mcp")
        with self.assertRaises(ProbeError):
            probe_server(server, timeout=1)


if __name__ == "__main__":
    unittest.main()
