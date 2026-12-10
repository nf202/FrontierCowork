"""Host-only checks of trusted campaign construction; executes no submission."""
from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import codec_campaign as campaign


def reference_records(raw: bytes, width: int) -> dict:
    """A separate state-machine oracle used only to validate case fixtures."""
    complete, separator, _tail = raw.rpartition(b"\n")
    text = complete.decode("utf-8") if separator else ""
    epoch = None
    pending = None
    payload = bytearray()
    records = []
    lanes = width // 8

    def number(row: dict, name: str, exclusive: int) -> int:
        value = row[name]
        if type(value) is not int or not 0 <= value < exclusive:
            raise ValueError("number range/type")
        return value

    for line in text.split("\n"):
        if not line.strip():
            continue
        row = json.loads(line)
        if not isinstance(row, dict):
            raise ValueError("object required")
        kind = row["kind"]
        if kind == "reset":
            next_epoch = number(row, "epoch", 256)
            if epoch is not None and next_epoch != (epoch + 1) % 256:
                raise ValueError("reset progression")
            epoch, pending = next_epoch, None
            payload.clear()
            continue
        if kind != "beat" or epoch is None:
            raise ValueError("kind/initial reset")
        values = {name: number(row, name, limit) for name, limit in
                  (("data", 1 << width), ("keep", 1 << lanes), ("last", 2),
                   ("status", 4), ("seq", 256), ("channel", 256),
                   ("epoch", 256), ("sum", 65536))}
        if values["epoch"] != epoch:
            raise ValueError("beat epoch")
        metadata = tuple(values[key] for key in ("seq", "channel", "status", "sum"))
        if pending is not None and metadata != pending:
            raise ValueError("packet metadata")
        if values["status"]:
            if pending is not None or any(values[key] for key in ("data", "keep", "sum")) or values["last"] != 1:
                raise ValueError("error record")
        else:
            keep = values["keep"]
            if not keep or keep & (keep + 1):
                raise ValueError("keep mask")
            count = keep.bit_length()
            if not values["last"] and count != lanes:
                raise ValueError("short nonfinal")
            if values["data"] >> (count * 8):
                raise ValueError("padding")
            payload.extend(values["data"].to_bytes(lanes, "little")[:count])
        if values["last"]:
            if not values["status"] and sum(payload) % 65536 != values["sum"]:
                raise ValueError("checksum")
            records.append({"index": len(records), "epoch": epoch,
                            "seq": values["seq"], "channel": values["channel"],
                            "status": values["status"], "payload_hex": payload.hex(),
                            "sum": values["sum"]})
            pending = None
            payload.clear()
        else:
            pending = metadata
    if epoch is None:
        raise ValueError("reset missing")
    return {"schema": 2, "records": records, "last_epoch": epoch}


class CampaignSelfTests(unittest.TestCase):
    def test_all_case_oracles(self):
        for case in campaign._cases():
            with self.subTest(case=case["name"]):
                if case["expected"] is None:
                    with self.assertRaises((ValueError, KeyError, TypeError)):
                        reference_records(case["input_bytes"], case["width"])
                else:
                    self.assertEqual(reference_records(case["input_bytes"], case["width"]), case["expected"])

    def test_names_unique(self):
        cases = campaign._cases()
        self.assertEqual(len(cases), len({case["name"] for case in cases}))

    def test_isolated_type_cases_have_no_secondary_numeric_defect(self):
        for case in campaign._cases():
            if not case["name"].startswith("isolated_"):
                continue
            with self.subTest(case=case["name"]):
                rows = [json.loads(line) for line in case["input_bytes"].splitlines()]
                for row in rows:
                    for key in row:
                        if key != "kind":
                            row[key] = int(row[key])
                reference_records(campaign._jsonl(rows), case["width"])

    def test_numeric_schema_equality_is_strict(self):
        self.assertNotEqual(campaign._json_types({"schema": 2}), campaign._json_types({"schema": 2.0}))
        self.assertNotEqual(campaign._json_types({"sum": 1}), campaign._json_types({"sum": True}))

    def test_hex_case_semantics_without_relaxing_schema(self):
        expected = campaign._expected([campaign._record(0, b"\xab\xcd")])
        uppercase = json.loads(json.dumps(expected))
        uppercase["records"][0]["payload_hex"] = "ABCD"
        self.assertTrue(campaign._semantic_output_equal(uppercase, expected))
        for invalid in ("abc", "ab cd", "abcz", "ＡＢＣＤ", 43981):
            candidate = json.loads(json.dumps(expected))
            candidate["records"][0]["payload_hex"] = invalid
            self.assertFalse(campaign._semantic_output_equal(candidate, expected))
        uppercase["records"][0]["index"] = False
        self.assertFalse(campaign._semantic_output_equal(uppercase, expected))

    def audit(self, events):
        monitor = object.__new__(campaign._DirectoryEvents)
        monitor.fd, monitor.error, monitor.events = -1, "", events
        return monitor.publication_ok("records.json")

    def test_new_temp_atomic_publish(self):
        self.assertTrue(self.audit([(0x100, 0, "new.tmp"), (0x2, 0, "new.tmp"),
                                    (0x40, 7, "new.tmp"), (0x80, 7, "records.json")]))

    def test_temp_intermediate_rename_is_allowed(self):
        self.assertTrue(self.audit([(0x100, 0, "a.tmp"), (0x40, 7, "a.tmp"),
                                    (0x80, 7, "b.tmp"), (0x40, 8, "b.tmp"),
                                    (0x80, 8, "records.json")]))

    def test_multiple_complete_atomic_publications_allowed(self):
        self.assertTrue(self.audit([(0x100, 0, "a.tmp"), (0x40, 7, "a.tmp"),
                                    (0x80, 7, "records.json"), (0x100, 0, "b.tmp"),
                                    (0x40, 8, "b.tmp"), (0x80, 8, "records.json")]))

    def test_in_place_write_and_post_publish_write_rejected(self):
        publish = [(0x100, 0, "new.tmp"), (0x40, 7, "new.tmp"), (0x80, 7, "records.json")]
        for event in ((0x2, 0, "records.json"), (0x100, 0, "records.json"),
                      (0x200, 0, "records.json"), (0x4000, 0, "")):
            with self.subTest(event=event):
                self.assertFalse(self.audit([event] + publish))
                self.assertFalse(self.audit(publish + [event]))

    def test_nonfresh_or_outside_temp_rejected(self):
        self.assertFalse(self.audit([(0x40, 7, "stale.tmp"), (0x80, 7, "records.json")]))
        self.assertFalse(self.audit([(0x80, 7, "records.json")]))
        self.assertFalse(self.audit([(0x100, 0, "new.tmp"), (0x200, 0, "new.tmp"),
                                     (0x40, 7, "new.tmp"), (0x80, 7, "records.json")]))

    def test_stale_or_external_rename_clears_fresh_destination_provenance(self):
        for source in ([(0x40, 7, "records.json.unrelated.partial.tmp")], []):
            with self.subTest(source=source):
                self.assertFalse(self.audit([(0x100, 0, "fresh.tmp")] + source +
                                             [(0x80, 7, "fresh.tmp"), (0x2, 0, "fresh.tmp"),
                                              (0x40, 8, "fresh.tmp"), (0x80, 8, "records.json")]))

    def test_fresh_rename_replaces_existing_fresh_name(self):
        self.assertTrue(self.audit([(0x100, 0, "a.tmp"), (0x100, 0, "b.tmp"),
                                    (0x40, 7, "a.tmp"), (0x80, 7, "b.tmp"),
                                    (0x40, 8, "b.tmp"), (0x80, 8, "records.json")]))

    def test_host_refuses_candidate_execution(self):
        if campaign.os.geteuid() != 0 or not campaign.sys.platform.startswith("linux"):
            result = campaign.run_codec_campaign(Path("nonexistent.py"), Path("."))
            self.assertFalse(result["sandbox_isolated"])
            self.assertFalse(result["passed"])
            self.assertEqual(result["cases"]["executions"], 0)
            self.assertTrue(result["infrastructure_error"])
            self.assertEqual(result["failure_kind"], "infra_error")
            self.assertEqual(result["failures"], [])

    def test_unavailable_inotify_is_infrastructure_error(self):
        # Mock only detection; no candidate process or privilege operation runs.
        for failure in (OSError("inotify library unavailable"),
                        AttributeError("inotify_init1 unavailable")):
            with self.subTest(failure=failure), \
                    mock.patch.object(campaign.os, "geteuid", return_value=0), \
                    mock.patch.object(campaign.sys, "platform", "linux"), \
                    mock.patch.object(campaign.ctypes, "CDLL", side_effect=failure), \
                    mock.patch.object(campaign, "_run_child") as child:
                result = campaign.run_codec_campaign(Path(__file__), Path("."))
                self.assertTrue(result["infrastructure_error"])
                self.assertEqual(result["failure_kind"], "infra_error")
                self.assertFalse(result["sandbox_isolated"])
                self.assertEqual(result["cases"]["failed"], 0)
                self.assertEqual(result["cases"]["executions"], 0)
                self.assertEqual(result["failures"], [])
                self.assertIn(str(failure), result["infrastructure_errors"][0])
                child.assert_not_called()

    def test_kernel_inotify_init_failure_is_infrastructure_error(self):
        libc = mock.Mock()
        libc.inotify_init1.return_value = -1
        with mock.patch.object(campaign.os, "geteuid", return_value=0), \
                mock.patch.object(campaign.sys, "platform", "linux"), \
                mock.patch.object(campaign.ctypes, "CDLL", return_value=libc), \
                mock.patch.object(campaign, "_run_child") as child:
            result = campaign.run_codec_campaign(Path(__file__), Path("."))
            self.assertTrue(result["infrastructure_error"])
            self.assertEqual(result["cases"]["failed"], 0)
            self.assertEqual(result["cases"]["executions"], 0)
            self.assertIn("inotify_init1 failed", result["infrastructure_errors"][0])
            child.assert_not_called()

    def test_uid_cleanup_kills_escaped_sessions_and_rescans(self):
        status = "Name:\tescaped\nState:\tS (sleeping)\nUid:\t65534\t65534\t65534\t65534\n"
        with mock.patch.object(campaign.os, "geteuid", return_value=0), \
                mock.patch.object(campaign.sys, "platform", "linux"), \
                mock.patch.object(campaign, "_nobody_processes", side_effect=[[120], [121], []]), \
                mock.patch.object(Path, "read_text", return_value=status), \
                mock.patch.object(campaign.os, "pidfd_open", return_value=88, create=True) as opened, \
                mock.patch.object(campaign.signal, "pidfd_send_signal", create=True) as killed, \
                mock.patch.object(campaign.os, "close"), \
                mock.patch.object(campaign.time, "sleep"):
            self.assertEqual(campaign._kill_candidate_uid(), 2)
            self.assertEqual(opened.call_args_list, [mock.call(120), mock.call(121)])
            self.assertEqual(killed.call_args_list, [mock.call(88, campaign.signal.SIGKILL)] * 2)

    def test_case_cleans_uid_before_output_readback(self):
        order = []
        real_read = campaign._read_regular

        def read_after_cleanup(path):
            self.assertEqual(order, ["run", "kill"])
            return real_read(path)

        def run(*args):
            order.append("run")
            return {"returncode": 1, "problem": None, "stderr": "", "seconds": 0.0}

        def cleanup():
            order.append("kill")
            return 1

        with tempfile.TemporaryDirectory(prefix="codec-cleanup-selftest-") as tmp:
            public = Path(tmp)
            witnesses = public / "witnesses"
            witnesses.mkdir()
            monitor = mock.Mock(error="", infrastructure_error=False)
            with mock.patch.object(campaign.os, "chown"), \
                    mock.patch.object(campaign, "_DirectoryEvents", return_value=monitor), \
                    mock.patch.object(campaign, "_run_child", side_effect=run), \
                    mock.patch.object(campaign, "_kill_candidate_uid", side_effect=cleanup), \
                    mock.patch.object(campaign, "_read_regular", side_effect=read_after_cleanup):
                result = campaign._one_case(public / "unused.py", public, witnesses,
                                            {"name": "invalid", "input_bytes": b"bad\n",
                                             "width": 32, "expected": None}, 1)
                self.assertTrue(result["passed"])
                self.assertEqual(result["escaped_processes_killed"], 1)

    def test_absent_output_cases_use_output_directory_and_no_witness(self):
        absent = [case for case in campaign._cases() if not case.get("output_preexists", True)]
        self.assertEqual({(case["width"], case["nested_output"]) for case in absent},
                         {(32, False), (32, True), (64, False), (64, True)})
        for case in absent:
            with self.subTest(case=case["name"]), tempfile.TemporaryDirectory(prefix="codec-absent-selftest-") as tmp:
                public = Path(tmp)
                witnesses = public / "witnesses"
                witnesses.mkdir()
                monitor = object.__new__(campaign._DirectoryEvents)
                monitor.fd, monitor.error, monitor.infrastructure_error = -1, "", False
                monitor.events = [(0x100, 0, "new.tmp"), (0x40, 7, "new.tmp"),
                                  (0x80, 7, "records.json")]

                def run(codec, input_path, output_path, width, cwd, events):
                    self.assertFalse(output_path.exists())
                    self.assertEqual(list(witnesses.iterdir()), [])
                    self.assertEqual(input_path.parent, cwd)
                    self.assertEqual(output_path.parent != cwd, case["nested_output"])
                    self.assertTrue((output_path.parent / "records.json.unrelated.partial.tmp").exists())
                    temporary = output_path.parent / "new.tmp"
                    temporary.write_bytes((json.dumps(case["expected"]) + "\n").encode())
                    temporary.replace(output_path)
                    return {"returncode": 0, "problem": None, "stderr": "", "seconds": 0.0}

                with mock.patch.object(campaign.os, "chown"), \
                        mock.patch.object(campaign, "_DirectoryEvents", return_value=monitor) as watch, \
                        mock.patch.object(campaign, "_run_child", side_effect=run), \
                        mock.patch.object(campaign, "_kill_candidate_uid", return_value=0):
                    result = campaign._one_case(public / "unused.py", public, witnesses, case, 1)
                    self.assertTrue(result["passed"], result["problems"])
                    self.assertEqual(watch.call_args.args[0], public / "case-0001" /
                                     "published" if case["nested_output"] else public / "case-0001")

    def test_deeply_nested_candidate_json_is_candidate_failure(self):
        with tempfile.TemporaryDirectory(prefix="codec-nested-json-selftest-") as tmp:
            public = Path(tmp)
            witnesses = public / "witnesses"
            witnesses.mkdir()
            monitor = mock.Mock(error="", infrastructure_error=False)
            case = {"name": "nested_output_json", "input_bytes": campaign._jsonl([campaign._reset(1)]),
                    "width": 32, "expected": campaign._expected([]), "output_preexists": False}

            def run(codec, input_path, output_path, width, cwd, events):
                output_path.write_bytes(b"[" * 1100 + b"0" + b"]" * 1100 + b"\n")
                return {"returncode": 0, "problem": None, "stderr": "", "seconds": 0.0}

            with mock.patch.object(campaign.os, "chown"), \
                    mock.patch.object(campaign, "_DirectoryEvents", return_value=monitor), \
                    mock.patch.object(campaign, "_run_child", side_effect=run), \
                    mock.patch.object(campaign, "_kill_candidate_uid", return_value=0):
                result = campaign._one_case(public / "unused.py", public, witnesses, case, 1)
                self.assertFalse(result["passed"])
                self.assertFalse(result["infrastructure_error"])
                self.assertEqual(result["failure_kind"], "candidate_failure")
                self.assertTrue(any("JSON" in problem for problem in result["problems"]))


if __name__ == "__main__":
    unittest.main()
