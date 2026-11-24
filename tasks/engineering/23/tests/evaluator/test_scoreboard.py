"""Small host-only tests for the trusted scoreboard, independent of any RTL.

Rows below are explicit protocol examples, not a behavioral DUT substitute. The
large native campaign remains the authority for submitted RTL behavior.
"""
from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

from native_campaign import INPUT_FIELDS, OUTPUT_FIELDS, ProtocolFailure, score_rows


def offer(data=1, keep=1, last=1, **fields):
    return dict(s_valid=1, s_data=data, s_keep=keep, s_last=last, **fields)


def output(data=1, keep=1, last=1, checksum=1, status=0, **fields):
    return dict(m_valid=1, m_data=data, m_keep=keep, m_last=last,
                m_sum=checksum, m_status=status, **fields)


class ScoreboardTests(unittest.TestCase):
    def score(self, cycles, *, width=32, maximum=32, api=2, mutate=None):
        """Serialize trusted-style pre-edge rows, with one initial reset edge."""
        rows, stimulus = [], []
        consumed = True
        epoch, held = 0, False
        for cycle, fields in enumerate([{"rst": 1}] + list(cycles)):
            row = dict.fromkeys(INPUT_FIELDS + OUTPUT_FIELDS, 0)
            row.update(s_ready=1, m_ready=1, m_valid=0)
            row.update(fields)
            if row["rst"] and not held:
                epoch = (epoch + 1) % 256
            held = bool(row["rst"])
            row["epoch"] = epoch
            row.setdefault("m_epoch", epoch)
            if "m_epoch" not in fields:
                row["m_epoch"] = epoch
            inputs = {key: row[key] for key in INPUT_FIELDS}
            if consumed:
                stimulus.append(inputs)
            else:
                self.assertEqual(stimulus[-1], inputs, "test source violated held-offer rule")
            row.update(cycle=cycle, stimulus_index=len(stimulus) - 1,
                       s_fire=int(not row["rst"] and row["s_valid"] and row["s_ready"]),
                       m_fire=int(not row["rst"] and row["m_valid"] and row["m_ready"]))
            consumed = bool(row["rst"] or not row["s_valid"] or row["s_ready"])
            rows.append(row)
        if mutate:
            mutate(rows, stimulus)
        with tempfile.TemporaryDirectory(prefix="capture26-scoreboard-test-") as temporary:
            path = Path(temporary) / "rows.jsonl"
            path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
            return score_rows(path, width, maximum, api, stimulus,
                              ready_pattern=[], enforce_coverage=False)

    def test_single_packet_and_zero_padding(self):
        result = self.score([offer(0xFF030201, 7), output(0x030201, 7, checksum=6)])
        self.assertEqual(result["expected_codec"], {"schema": 2, "last_epoch": 1, "records": [
            {"index": 0, "epoch": 1, "seq": 0, "channel": 0, "status": 0,
             "payload_hex": "010203", "sum": 6}]})

    def test_packet_scoped_reverse_sparse_and_first_metadata(self):
        result = self.score([
            offer(0x44332211, 10, 0, s_reverse=1, s_seq=254, s_channel=8),
            offer(0x88776655, 1, s_reverse=0, s_seq=1, s_channel=99),
            output(0x552244, 7, checksum=187, m_seq=254, m_channel=8),
        ])
        self.assertEqual(result["expected_codec"]["records"][0]["payload_hex"], "442255")

    def test_api1_ignores_abort_and_reverse(self):
        self.score([
            offer(0x030201, 7, 0, s_abort=1, s_reverse=1),
            offer(4, 1, s_abort=1, s_reverse=1, s_seq=91, s_channel=12),
            output(0x04030201, 15, checksum=10),
        ], api=1)

    def test_width_64_unsigned_and_partial_final(self):
        data = 0xFFEEDDCCBBAA9988
        checksum = sum(data.to_bytes(8, "little")) + 7
        result = self.score([
            offer(data, 255, 0), offer(7, 1),
            output(data, 255, 0, checksum), output(7, 1, checksum=checksum),
        ], width=64, maximum=47)
        self.assertEqual(result["expected_codec"]["records"][0]["payload_hex"], "8899aabbccddeeff07")

    def test_rejection_status_priority_and_no_payload(self):
        cases = [(offer(0x0201, 3), 1),
                 (offer(0x0201, 3, s_abort=1), 2),
                 (offer(0, 0), 3)]
        for source, status in cases:
            with self.subTest(status=status):
                result = self.score([source, output(0, 0, checksum=0, status=status)], maximum=1)
                self.assertEqual(result["expected_codec"]["records"][0]["status"], status)
                self.assertEqual(result["expected_codec"]["records"][0]["payload_hex"], "")

    def test_overflow_receive_stays_ready_and_abort_wins_late(self):
        self.score([
            offer(0x0201, 3, 0), offer(0x0403, 3, 0),
            offer(5, 1, 0, s_abort=1), output(0, 0, checksum=0, status=2),
        ], maximum=1)

    def test_stalled_output_holds_until_handshake(self):
        result = self.score([offer(), output(m_ready=0), output(m_ready=0), output()])
        self.assertEqual(result["coverage"]["stall_cycles"], 2)

    def test_valid_may_wait_for_ready(self):
        self.score([offer(), {"m_ready": 0}, {"m_ready": 0}, output()])

    def test_reset_cancels_partial_input_and_output(self):
        result = self.score([
            offer(0x04030201, 15, 0), offer(5, 1),
            output(0x04030201, 15, 0, 15),
            {"rst": 1, "s_valid": 1, "s_data": 99, "s_keep": 1, "s_last": 1},
            {"rst": 1},
            offer(9, 1, 0), {"rst": 1},
            offer(7), output(7, checksum=7, m_epoch=3),
        ])
        self.assertEqual(result["last_epoch"], 3)
        self.assertEqual(len(result["expected_codec"]["records"]), 1)
        self.assertEqual(result["expected_codec"]["records"][0]["epoch"], 3)

    def test_completed_records_survive_reset_and_tokens_repeat(self):
        result = self.score([offer(), output(), {"rst": 1}, offer(), output()])
        records = result["expected_codec"]["records"]
        self.assertEqual([r["index"] for r in records], [0, 1])
        self.assertEqual([r["epoch"] for r in records], [1, 2])
        self.assertEqual([r["seq"] for r in records], [0, 0])

    def test_publication_on_third_ready_cycle_is_allowed(self):
        self.score([offer(), {}, {}, output()])

    def test_publication_after_third_ready_cycle_is_rejected(self):
        with self.assertRaisesRegex(ProtocolFailure, "three-cycle"):
            self.score([offer(), {}, {}, {}, output()])

    def test_resumed_drain_has_three_cycle_progress_limit(self):
        prefix = [offer(0x04030201, 15, 0), offer(5),
                  output(0x04030201, 15, 0, 15), {"m_ready": 0}]
        self.score(prefix + [{}, {}, output(5, checksum=15)])
        with self.assertRaisesRegex(ProtocolFailure, "three-cycle"):
            self.score(prefix + [{}, {}, {}, output(5, checksum=15)])

    def test_continuously_ready_drain_cannot_insert_bubble(self):
        with self.assertRaisesRegex(ProtocolFailure, "bubble"):
            self.score([offer(0x04030201, 15, 0), offer(5),
                        output(0x04030201, 15, 0, 15), {}, output(5, checksum=15)])

    def test_slot_release_and_receive_can_overlap(self):
        result = self.score([offer(1), offer(2), dict(offer(3), **output(1)),
                             output(2, checksum=2), output(3, checksum=3)])
        self.assertEqual(result["coverage"]["overlap_handshakes"], 1)

    def test_cannot_accept_third_packet_without_slot_release(self):
        with self.assertRaisesRegex(ProtocolFailure, "third packet"):
            self.score([offer(1), offer(2), offer(3)])

    def test_one_ready_recovery_cycle_allowed_but_not_two(self):
        self.score([{"s_ready": 0}, {}, offer(), output()])
        with self.assertRaisesRegex(ProtocolFailure, "more than one cycle"):
            self.score([{"s_ready": 0}, {"s_ready": 0}])

    def test_partial_receive_must_stay_ready(self):
        with self.assertRaisesRegex(ProtocolFailure, "partial receive"):
            self.score([offer(last=0), {"s_ready": 0}])

    def test_same_edge_publication_is_rejected(self):
        with self.assertRaisesRegex(ProtocolFailure, "same edge"):
            self.score([dict(offer(), **output())])

    def test_unfinished_or_unsolicited_output_is_rejected(self):
        for cycles in ([output()], [dict(offer(last=0), **output())]):
            with self.subTest(cycles=cycles), self.assertRaisesRegex(ProtocolFailure, "unfinished|unsolicited"):
                self.score(cycles)

    def test_every_output_field_is_checked(self):
        for field, bad in (("m_data", 2), ("m_keep", 3), ("m_last", 0),
                           ("m_status", 1), ("m_seq", 1), ("m_channel", 1),
                           ("m_epoch", 2), ("m_sum", 2)):
            with self.subTest(field=field), self.assertRaisesRegex(ProtocolFailure, field):
                wrong = output()
                wrong[field] = bad
                self.score([offer(), wrong])

    def test_stalled_output_change_or_valid_drop_is_rejected(self):
        for changed in (output(2, checksum=2), {}):
            with self.subTest(changed=changed), self.assertRaisesRegex(ProtocolFailure, "while stalled"):
                self.score([offer(), output(m_ready=0), changed])

    def test_harness_inconsistencies_are_infrastructure_errors(self):
        for key, value in (("cycle", 99), ("stimulus_index", 99),
                           ("s_data", 17), ("s_fire", 0), ("epoch", 99)):
            def corrupt(rows, stimulus, key=key, value=value):
                rows[1][key] = value
            with self.subTest(field=key), self.assertRaises(RuntimeError):
                self.score([offer(), output()], mutate=corrupt)

    def test_undrained_input_is_candidate_failure(self):
        with self.assertRaisesRegex(ProtocolFailure, "undrained"):
            self.score([offer(last=0)])


if __name__ == "__main__":
    unittest.main()
