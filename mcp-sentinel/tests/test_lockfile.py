from __future__ import annotations

import copy
import json
import tempfile
import unittest
from pathlib import Path

from helpers import FIXTURES, load_servers

from mcp_sentinel.lockfile import (
    LockfileError,
    build_lockfile,
    build_server_record,
    read_lockfile,
    verify_lockfile,
    write_lockfile,
)


class LockfileTests(unittest.TestCase):
    def setUp(self):
        self.servers, _documents, self.digest = load_servers("drift/baseline.json")

    def build(self):
        return build_lockfile(self.servers, self.digest, ["fixtures/drift/baseline.json"], generated_at="2025-01-01T00:00:00+00:00")

    def test_build_is_deterministic(self):
        first = self.build()
        second = self.build()
        self.assertEqual(first["servers"], second["servers"])
        self.assertEqual(first["integrity"], second["integrity"])
        self.assertEqual(first["serverCount"], 1)
        self.assertEqual(first["toolCount"], 1)

    def test_each_record_is_self_sealed(self):
        record = self.build()["servers"]["docs"]
        stored = record["recordHash"]
        payload = {key: value for key, value in record.items() if key != "recordHash"}
        from mcp_sentinel.models import sha256_obj

        self.assertEqual(stored, sha256_obj(payload))

    def test_write_and_read_roundtrip(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "lock.json"
            write_lockfile(self.build(), path)
            loaded = read_lockfile(path)
            self.assertEqual(loaded["servers"]["docs"]["name"], "docs")
            self.assertTrue(path.read_text(encoding="utf-8").endswith("\n"))

    def test_missing_lockfile_raises(self):
        with self.assertRaises(LockfileError):
            read_lockfile("/definitely/not/here.lock.json")

    def test_invalid_lockfile_raises(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "bad.json"
            path.write_text('{"lockfileVersion": 1}', encoding="utf-8")
            with self.assertRaises(LockfileError):
                read_lockfile(path)

    def test_clean_verification(self):
        self.assertEqual(verify_lockfile(self.servers, self.build()), [])

    def test_description_change_is_drift(self):
        tampered_servers, _documents, _digest = load_servers("drift/tampered.json")
        drifts = verify_lockfile(tampered_servers, self.build())
        kinds = {drift.kind for drift in drifts}
        self.assertIn("tool_modified", kinds)
        self.assertIn("tool_added", kinds)
        modified = [drift for drift in drifts if drift.kind == "tool_modified"][0]
        self.assertIn("description", modified.detail)
        self.assertEqual(modified.severity.value, "high")

    def test_server_added_and_removed(self):
        servers, _documents, _digest = load_servers("risky/claude_desktop_config.json")
        drifts = verify_lockfile(servers, self.build())
        kinds = {drift.kind for drift in drifts}
        self.assertIn("server_added", kinds)
        self.assertIn("server_removed", kinds)
        removed = [drift for drift in drifts if drift.kind == "server_removed"]
        self.assertEqual(removed[0].server, "docs")

    def test_command_change_is_server_drift(self):
        servers = copy.deepcopy(self.servers)
        servers[0].args = ["-y", "@acme/mcp-docs@1.2.1"]
        drifts = verify_lockfile(servers, self.build())
        server_drift = [drift for drift in drifts if drift.kind == "server_modified"]
        self.assertTrue(server_drift)
        self.assertIn("launch arguments", server_drift[0].detail)

    def test_env_value_change_detected_without_leaking(self):
        servers = copy.deepcopy(self.servers)
        servers[0].env = {"DOCS_TOKEN": "super-secret-value-123456"}
        document = self.build()
        self.assertNotIn("super-secret-value", json.dumps(document))
        drifts = verify_lockfile(servers, document)
        server_drift = [drift for drift in drifts if drift.kind == "server_modified"]
        self.assertTrue(any("DOCS_TOKEN" in drift.detail for drift in server_drift))
        self.assertNotIn("super-secret-value", json.dumps([drift.to_dict() for drift in drifts]))

    def test_record_tampering_is_detected(self):
        document = self.build()
        document["servers"]["docs"]["tools"]["search_docs"]["descriptionHash"] = "sha256:deadbeef"
        drifts = verify_lockfile(self.servers, document)
        self.assertIn("record_tampered", {drift.kind for drift in drifts})
        self.assertTrue(any(drift.severity.value == "critical" for drift in drifts))

    def test_tool_hash_tampering_is_detected_as_both_tamper_and_drift(self):
        document = self.build()
        document["servers"]["docs"]["tools"]["search_docs"]["hash"] = "sha256:deadbeef"
        drifts = verify_lockfile(self.servers, document)
        kinds = {drift.kind for drift in drifts}
        self.assertIn("record_tampered", kinds)
        self.assertIn("tool_modified", kinds)

    def test_top_level_integrity_tampering_is_detected(self):
        document = self.build()
        document["servers"]["docs"]["recordHash"] = "sha256:deadbeef"
        drifts = verify_lockfile(self.servers, document)
        self.assertIn("lockfile_integrity_mismatch", {drift.kind for drift in drifts})

    def test_raw_secrets_are_not_written(self):
        servers, _documents, _digest = load_servers("risky/claude_desktop_config.json")
        document = build_lockfile(servers, self.digest, ["risky"])
        serialized = json.dumps(document)
        self.assertNotIn("synthetic-local-only", serialized)
        self.assertNotIn("synthetic-local-only-credential", serialized)
        self.assertIn("sha256:", serialized)

    def test_secret_bearing_arguments_are_redacted(self):
        servers = copy.deepcopy(self.servers)
        servers[0].args = ["-y", "@acme/mcp-docs@1.2.0", "--token=supersecretvalue123"]
        document = build_lockfile(servers, self.digest, ["drift"])
        serialized = json.dumps(document)
        self.assertNotIn("supersecretvalue123", serialized)
        self.assertIn("<redacted>", document["servers"]["docs"]["args"][-1])

    def test_record_includes_tool_fingerprints(self):
        record = build_server_record(self.servers[0])
        self.assertEqual(record["toolCount"], 1)
        self.assertIn("descriptionHash", record["tools"]["search_docs"])
        self.assertIn("schemaHash", record["tools"]["search_docs"])
        self.assertTrue(record["tools"]["search_docs"]["hash"].startswith("sha256:"))


if __name__ == "__main__":
    unittest.main()
