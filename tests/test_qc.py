"""Tests for the Day 23 grading and viewer regressions."""

import csv
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import cham_report as grade
import kiem_cabin as qc
import xem


class GradingTest(unittest.TestCase):
    def setUp(self):
        self.truth = [
            {"ma": "a", "phan": "dms", "doi_tuong": "test", "vi_tri": "12-16",
             "loai": "nhan_mat_sai", "la_loi": "1", "mo_ta": "test"},
            {"ma": "b", "phan": "dms", "doi_tuong": "test", "vi_tri": "13-18",
             "loai": "trung_point_id", "la_loi": "1", "mo_ta": "test"},
        ]

    def flag(self, rule, position="14"):
        return {"phan": "dms", "doi_tuong": "test", "vi_tri": position, "quy_tac": rule}

    def test_overlapping_location_does_not_match_other_type(self):
        result = grade.cham([self.flag("unknown")], self.truth)
        self.assertFalse(result[2])
        self.assertEqual(result[5][grade.BAT_BUOC], 1)
        result = grade.cham([self.flag("ear_vs_nhan")], self.truth)
        self.assertEqual(result[4][grade.BAT_BUOC], 1)

    def test_duplicate_and_clip_warning_do_not_increase_recall(self):
        result = grade.cham([self.flag("ear_vs_nhan"), self.flag("ear_vs_nhan"), self.flag("ear_vs_nhan", "")],
                            self.truth)
        self.assertEqual(result[4][grade.BAT_BUOC], 1)
        self.assertEqual(result[5][grade.BAT_BUOC], 1)
        self.assertEqual(result[-1], 1)

    def test_optional_false_positive_does_not_lower_required_precision(self):
        result = grade.cham([self.flag("ear_vs_nhan"), {"phan": "oms", "doi_tuong": "99", "vi_tri": "ann=99", "quy_tac": "ghe_tre_khong_tre"},
                             self.flag("mar_vs_nhan", "99")], self.truth)
        self.assertEqual(result[5][grade.BAT_BUOC], 0)
        self.assertEqual(result[5][grade.DIEM_CONG], 2)

    def test_csv_bom_and_invalid_position(self):
        with tempfile.TemporaryDirectory() as directory:
            file = Path(directory) / "report.csv"
            with file.open("w", encoding="utf-8-sig", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=sorted(grade.COT_REPORT))
                writer.writeheader()
                writer.writerow(self.flag("ear_vs_nhan"))
            self.assertEqual(grade.doc_bang(file, grade.COT_REPORT), [self.flag("ear_vs_nhan")])
            file.write_text("phan,doi_tuong,vi_tri,quy_tac\ndms,test,bad,ear_vs_nhan\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "khoảng a-b"):
                grade.doc_bang(file, grade.COT_REPORT)

    def test_report_comparison_ignores_order_and_preserves_counts_and_evidence(self):
        a = {**self.flag("ear_vs_nhan"), "muc": "cao", "bai": "Day 23", "chi_tiet": "a"}
        b = {**a, "vi_tri": "16"}
        self.assertEqual(grade.doi_chieu_report([a, b], [b, a]), (0, 0))
        self.assertEqual(grade.doi_chieu_report([a, b], [a, a]), (1, 1))
        self.assertEqual(grade.doi_chieu_report([a], [{**a, "muc": "tb"}]), (1, 1))

    def test_thresholds_are_closed_at_lower_bound(self):
        for recall, precision, points in ((.85, .75, 40), (.7, .6, 28), (.5, .4, 15), (.499, .399, 0)):
            self.assertEqual(grade.diem_script(recall, precision), points)


class StudentToolsTest(unittest.TestCase):
    def test_missing_age_can_be_reported_alongside_duplicate_seat(self):
        with patch.object(qc, "FLAGS", []):
            qc.oms_bai1_co_ban({"ten_lop": {1: "person"}, "anh": {1: [
                {"id": 1, "category_id": 1, "attributes": {"seat": "S1", "belt": "fastened"}},
                {"id": 2, "category_id": 1, "attributes": {"seat": "S1", "age": "adult", "belt": "fastened"}},
            ]}})
            self.assertEqual({flag["quy_tac"] for flag in qc.FLAGS}, {"thieu_thuoc_tinh", "trung_ghe"})

    def test_ffmpeg_no_output_is_an_error(self):
        with patch.dict(sys.modules, {"cv2": None}), patch.object(
            xem.subprocess, "run", return_value=SimpleNamespace(returncode=0, stdout=b"", stderr=b"")
        ):
            with self.assertRaisesRegex(ValueError, "Không đọc được frame 9999"):
                xem.doc_frame("test.mp4", 9999)

    def test_ear_rule_5_fail_and_5_pass(self):
        def make_eye_points(ear_ratio):
            # Left eye: khoe 14(0,0), 18(10,0); vertical pairs (15,21) and (17,19) with distance 10 * ear_ratio
            dy = 10.0 * ear_ratio
            return {
                14: (0.0, 0.0), 18: (10.0, 0.0),
                15: (3.0, -dy / 2), 21: (3.0, dy / 2),
                17: (7.0, -dy / 2), 19: (7.0, dy / 2),
                22: (20.0, 0.0), 26: (30.0, 0.0),
                23: (23.0, -dy / 2), 29: (23.0, dy / 2),
                25: (27.0, -dy / 2), 27: (27.0, dy / 2),
            }

        def build_clip(clip_name, frame_specs):
            frames = [{"frame": str(i), "eye": eye} for i, (eye, _) in enumerate(frame_specs)]
            diem = {(clip_name, i): make_eye_points(ratio) for i, (_, ratio) in enumerate(frame_specs)}
            return frames, diem

        # 5 intentional FAIL clips: >=5 consecutive eye=open frames with EAR < 45% of clip open median
        fail_specs = [( [("open", 0.30)] * 20 + [("open", 0.05)] * 5 ) for _ in range(5)]
        # 5 intentional PASS clips: glasses (low baseline 0.20), short blink (4 frames), eye=closed (valid)
        pass_specs = [
            [("open", 0.20)] * 25,
            [("open", 0.30)] * 20 + [("open", 0.05)] * 4 + [("open", 0.30)] * 5,
            [("open", 0.30)] * 15 + [("closed", 0.05)] * 10,
            [("open", 0.22)] * 20 + [("open", 0.15)] * 6,
            [("open", 0.28)] * 25,
        ]

        all_frames = {}
        all_diem = {}
        for idx, spec in enumerate(fail_specs):
            name = f"fail_{idx}"
            all_frames[name], d = build_clip(name, spec)
            all_diem.update(d)
        for idx, spec in enumerate(pass_specs):
            name = f"pass_{idx}"
            all_frames[name], d = build_clip(name, spec)
            all_diem.update(d)

        L = {"frames": all_frames}
        with patch.object(qc, "FLAGS", []), patch.object(
            qc, "diem_dung_duoc", side_effect=lambda _L, c, f: all_diem[(c, f)]
        ):
            qc.todo4_dms_ear(L)
            flagged_clips = [fl["doi_tuong"] for fl in qc.FLAGS if fl["quy_tac"] == "ear_vs_nhan"]
            self.assertEqual(sorted(flagged_clips), [f"fail_{i}" for i in range(5)])


if __name__ == "__main__":
    unittest.main()
