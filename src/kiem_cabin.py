"""kiem_cabin.py — script QC lô cabin, Day 23 · GĐ2 (bản học viên).

Chạy:   python src/kiem_cabin.py lo/CAB-B01 --out report.csv
Chấm thử trên lô luyện:  python src/kiem_cabin.py luyen/CAB-L01 --out r.csv
                         python src/cham_report.py r.csv luyen/dap_an_CAB-L01.csv

Mỗi dòng report là MỘT CÂU HỎI cho người kiểm, chưa phải kết luận (Day 21).
Cột report: phan, doi_tuong, vi_tri, quy_tac, muc, bai, chi_tiet
  phan      : hoso | dms | oms
  doi_tuong : hoso -> tên file / consent_id / person_id / "ma_tran"
              dms  -> mã clip        oms -> image_id
  vi_tri    : dms  -> "start-end" (frame, tính cả hai đầu), để trống nếu cấp clip
              oms  -> "ann=<id>[;<id>...]"
              hoso -> tên cột liên quan: file | ghi_chu | consent_id | split; ô ma trận: "<phu_kien>|<light>"
  muc       : cao | tb | thap

Đã có sẵn (lấy từ script trong video Day 21, 22, 23):
  hoso_danh_tinh_co_ban, hoso_thieu_phieu_co_ban, dms_bang_su_kien, oms_bai1_co_ban
Phần TODO-1 … TODO-7 là phần bắt buộc của Lab. Phần TUỲ CHỌN (+) có điểm cộng.
Được nhờ trợ lý AI viết code, nhưng: quy tắc lấy từ guideline, không để AI đoán;
chạy thử trên dòng sai cố ý và dòng đúng trước khi tin; không dán ảnh mặt vào AI.
"""
import argparse, csv, json, math, os, re, statistics
from collections import Counter, defaultdict

from cabin_chuan import (GIA_TRI, SU_KIEN, SO_FRAME_TOI_THIEU, SKELETON, EAR_DIEM, GHE,
                         THUOC_TINH_PERSON, CAP_POSE, MOC_DAU, NGUONG_POSE_VISIBLE,
                         doc_csv, ear_mat, mar, runs, doc_coco)

FLAGS = []
def flag(phan, doi_tuong, vi_tri, quy_tac, muc, bai, chi_tiet):
    FLAGS.append(dict(phan=phan, doi_tuong=str(doi_tuong), vi_tri=vi_tri, quy_tac=quy_tac,
                      muc=muc, bai=bai, chi_tiet=chi_tiet))

def gop_frame(frames, gap=1):
    """[3,4,5,9,10] -> [[3,5],[9,10]]: gộp frame liền nhau để báo theo đoạn."""
    out = []
    for f in sorted(set(frames)):
        if out and f - out[-1][1] <= gap: out[-1][1] = f
        else: out.append([f, f])
    return out

# =====================================================================
# Nạp lô — đã viết sẵn, không cần sửa
# =====================================================================
def nap_lo(lo):
    L = {}
    hd, dd, od = (os.path.join(lo, x) for x in ("hoso", "dms", "oms"))
    L["manifest"] = doc_csv(os.path.join(hd, "manifest.csv"))
    L["nguoi"] = {r["person_id"]: r for r in doc_csv(os.path.join(hd, "nguoi_tham_gia.csv"))}
    L["phieu"] = {r["consent_id"]: r for r in doc_csv(os.path.join(hd, "phieu_dong_y.csv"))}
    L["chia_tap"] = {r["file"]: r["split"] for r in doc_csv(os.path.join(hd, "chia_tap.csv"))}
    L["kich_ban"] = {r["scenario"]: r for r in doc_csv(os.path.join(hd, "kich_ban.csv"))}
    L["muc_tieu"] = json.load(open(os.path.join(hd, "muc_tieu.json"), encoding="utf-8"))
    # DMS
    L["frames"] = defaultdict(list)                    # clip -> list dòng frames.csv (đã sắp theo frame)
    for r in doc_csv(os.path.join(dd, "frames.csv")):
        L["frames"][r["clip"]].append(r)
    for c in L["frames"]:
        L["frames"][c].sort(key=lambda r: int(r["frame"]))
    L["events"] = defaultdict(list)                    # clip -> list dòng events.csv
    for r in doc_csv(os.path.join(dd, "events.csv")):
        L["events"][r["clip"]].append(r)
    L["diem"] = defaultdict(list)                      # (clip, frame) -> list dòng face_points.csv
    with open(os.path.join(dd, "face_points.csv"), newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            L["diem"][(r["clip"], int(r["frame"]))].append(r)
    # OMS
    L["coco"], L["ten_lop"] = doc_coco(os.path.join(od, "instances_default.json"))
    L["anh"] = defaultdict(list)                       # image_id -> list annotation
    for a in L["coco"]["annotations"]:
        L["anh"][a["image_id"]].append(a)
    L["pose"] = defaultdict(dict)                      # person_ann_id -> {point: dòng pose_points.csv}
    for r in doc_csv(os.path.join(od, "pose_points.csv")):
        L["pose"][int(r["person_ann_id"])][int(r["point"])] = r
    L["vung_ghe"] = json.load(open(os.path.join(od, "so_do_ghe.json"), encoding="utf-8"))["vung"]
    return L

def diem_dung_duoc(L, clip, frame):
    """dict point_id -> (x, y) cho các điểm có toạ độ và không Outside."""
    return {int(p["point_id"]): (float(p["x"]), float(p["y"]))
            for p in L["diem"][(clip, frame)] if p["x"] != "" and p["outside"] == "0"}

# =====================================================================
# ĐÃ CÓ SẴN — bản cơ bản theo video
# =====================================================================
def hoso_danh_tinh_co_ban(L):
    """Video Day 23 · chặng 2: check_danh_tinh.py. Chỉ bắt dạng Ho_Ten và chữ GPS."""
    bt = re.compile(r"[A-Z][a-z]+_[A-Z][a-z]+|GPS|gps")
    for r in L["manifest"]:
        if bt.search(r["file"] + " " + r["ghi_chu"]):
            flag("hoso", r["file"], "file+ghi_chu", "danh_tinh", "cao", "Ô 2", "DANH TINH")

def hoso_thieu_phieu_co_ban(L):
    """Video: ai chưa có mã phiếu thì in THIEU PHIEU. (Bản này còn ngây thơ — xem TODO-1.)"""
    for r in L["manifest"]:
        if not r["consent_id"]:
            flag("hoso", r["file"], "consent_id", "thieu_phieu", "cao", "Ô 2", "THIEU PHIEU")

def dms_bang_su_kien(L):
    """Video Day 21 · chặng 5: check_events.py (đã sửa: nhắm mắt <= 15 frame là quá ngắn)."""
    for clip, evs in L["events"].items():
        for e in evs:
            s, t, ten = int(e["start"]), int(e["end"]), e["event"]
            if t < s:
                flag("dms", clip, f"{t}-{s}", "end_nho_hon_start", "cao", "DMS", f"dòng {e['row']}: end < start")
                continue
            if t - s + 1 < SO_FRAME_TOI_THIEU.get(ten, 1):
                flag("dms", clip, f"{s}-{t}", "su_kien_qua_ngan", "cao", "DMS", f"dòng {e['row']}: {ten} {t-s+1} frame")

def oms_bai1_co_ban(L):
    """Video Day 22 (kiem_oms.py) + Day 23 (check_oms.py đã sửa: chỉ đếm person, trừ 1 người lớn + 1 trẻ)."""
    ten = L["ten_lop"]
    for img, anns in L["anh"].items():
        ghe = defaultdict(list)
        for a in anns:
            if ten[a["category_id"]] != "person":
                continue
            at = a.get("attributes", {})
            thieu = [k for k in ("seat", "age", "belt") if not at.get(k)]
            if thieu:
                flag("oms", img, f"ann={a['id']}", "thieu_thuoc_tinh", "cao", "Bài 1", "THIEU " + ",".join(thieu))
            if at.get("age") == "child" and at.get("seat") == "S1":
                flag("oms", img, f"ann={a['id']}", "tre_ghe_lai", "cao", "Bài 1", "TRE O GHE LAI")
            if at.get("seat"):
                ghe[at["seat"]].append(a)
        for s, ps in ghe.items():
            tuoi = [p.get("attributes", {}).get("age") or "chua_gan" for p in ps]
            if len(ps) > 1 and not (len(ps) == 2 and {"adult", "child"} == set(tuoi)):
                flag("oms", img, "ann=" + ";".join(str(p["id"]) for p in ps), "trung_ghe", "cao", "Bài 1", f"ghế {s}: {tuoi}")

# =====================================================================
# TODO — BẮT BUỘC
# =====================================================================
def todo1_hoso_phieu(L):
    """TODO-1 (Ô 2). Thay hoso_thieu_phieu_co_ban bằng kiểm phiếu thật sự:
    - chỉ clip source=real mới cần phiếu (synthetic không có người thật);
    - consent_id phải có trong phieu_dong_y.csv và đúng person_id của clip;
    - phiếu hợp lệ: đủ 6 ô tick (muc_dich, du_lieu, thoi_han, rut_lai, lien_he, don_vi),
      nguoi_tick = nguoi_tham_gia (tự nguyện), trang_thai khác da_rut.
    Gợi ý: báo theo từng file của manifest, doi_tuong = tên file.
    """
    required_ticks = ("muc_dich", "du_lieu", "thoi_han", "rut_lai", "lien_he", "don_vi")
    for r in L["manifest"]:
        # Synthetic data has no real participant, so consent is not required
        if r["source"] != "real":
            continue
        cid = r["consent_id"].strip()
        if not cid:
            flag("hoso", r["file"], "consent_id", "thieu_phieu", "cao", "Ô 2", "real clip missing consent_id")
            continue
        phieu = L["phieu"].get(cid)
        if not phieu:
            flag("hoso", r["file"], "consent_id", "phieu_khong_ton_tai", "cao", "Ô 2", f"consent_id {cid} not found")
            continue
        if phieu["person_id"] != r["person_id"]:
            flag("hoso", r["file"], "consent_id", "phieu_sai_nguoi", "cao", "Ô 2",
                 f"{cid} belongs to {phieu['person_id']}, expected {r['person_id']}")
            continue
        missing_ticks = [k for k in required_ticks if phieu.get(k) != "1"]
        if phieu["trang_thai"] == "da_rut" or missing_ticks or phieu["nguoi_tick"] != "nguoi_tham_gia":
            reasons = []
            if phieu["trang_thai"] == "da_rut":
                reasons.append("da_rut")
            if missing_ticks:
                reasons.append("thieu_tick:" + ",".join(missing_ticks))
            if phieu["nguoi_tick"] != "nguoi_tham_gia":
                reasons.append(f"nguoi_tick={phieu['nguoi_tick']}")
            flag("hoso", r["file"], "consent_id", "phieu_khong_hop_le", "cao", "Ô 2", f"{cid}: " + "; ".join(reasons))

def todo2_hoso_chia_tap_ma_tran(L):
    """TODO-2 (Ô 1, Ô 3).
    a) chia_tap.csv: synthetic không được nằm ở test; một person_id không được có clip ở cả train và test
       (báo doi_tuong = person_id).
    b) Ma trận phủ: đếm clip THẬT theo (phu_kien của người, light). Phụ kiện lấy từ nguoi_tham_gia.csv
       qua person_id. Ô nào < muc_tieu.json["muc_tieu_moi_o"] -> flag("hoso", "ma_tran", "kinh|ham", "o_thieu", ...).
    """
    person_splits = defaultdict(set)
    matrix_counts = Counter()

    for r in L["manifest"]:
        fname = r["file"]
        split = L["chia_tap"].get(fname)
        if r["source"] in ("synth", "synthetic") and split == "test":
            flag("hoso", fname, "split", "synth_trong_test", "cao", "Ô 3", "synthetic data in test split")
        if r["source"] == "real":
            pid = r["person_id"]
            if split:
                person_splits[pid].add(split)
            nguoi = L["nguoi"].get(pid)
            if nguoi:
                matrix_counts[(nguoi["phu_kien"], r["light"])] += 1

    # Flag person_id appearing in both train and test splits
    for pid, splits in sorted(person_splits.items()):
        if "train" in splits and "test" in splits:
            flag("hoso", pid, "split", "ro_ri_nguoi", "cao", "Ô 3", f"{pid} appears in both train and test")

    # Flag coverage matrix cells below target
    target = L["muc_tieu"]["muc_tieu_moi_o"]
    for pk in L["muc_tieu"]["hang"]:
        for lg in L["muc_tieu"]["cot"]:
            cnt = matrix_counts[(pk, lg)]
            if cnt < target:
                flag("hoso", "ma_tran", f"{pk}|{lg}", "o_thieu", "tb", "Ô 1", f"{cnt} < {target}")

def todo3_dms_su_kien_vs_frame(L):
    """TODO-3 (DMS). Đối chiếu hai chiều giữa events.csv và nhãn từng frame:
    a) trong một sự kiện eyes_closed không được có frame eye=open; sự kiện yawn/phone phải có
       ít nhất một nửa số frame mouth=yawn / gaze=phone;
    b) đoạn eye=closed liên tục >= 16 frame, mouth=yawn >= 30, gaze=phone >= 30 mà không có
       sự kiện cùng loại phủ ít nhất một nửa -> thiếu sự kiện.
    Hàm runs() trong cabin_chuan trả về các đoạn liên tiếp.
    Sau giờ thực hành, bổ sung nhãn frame ngoài GIA_TRI và hai sự kiện cùng loại chồng nhau.
    Dùng các mã quy tắc trong bảng mã QC để report được chấm đúng loại lỗi.
    """
    for clip, frs in L["frames"].items():
        frame_map = {int(r["frame"]): r for r in frs}

        # Check frame label values against GIA_TRI
        for col, valid_vals in GIA_TRI.items():
            bad_frames = [int(r["frame"]) for r in frs if r[col] not in valid_vals]
            for s, t in gop_frame(bad_frames):
                flag("dms", clip, f"{s}-{t}", "gia_tri_khong_hop_le", "cao", "DMS", f"{col} ngoài GIA_TRI")

        # Check overlapping events of the same type
        evs = L["events"].get(clip, [])
        by_type = defaultdict(list)
        for e in evs:
            s, t = int(e["start"]), int(e["end"])
            if s <= t:
                by_type[e["event"]].append((s, t))

        for ev_type, intervals in by_type.items():
            intervals.sort()
            for i in range(len(intervals) - 1):
                s1, t1 = intervals[i]
                s2, t2 = intervals[i + 1]
                if s2 <= t1:
                    flag("dms", clip, f"{s2}-{min(t1, t2)}", "chong_lan", "cao", "DMS",
                         f"{ev_type} chồng lấn {s1}-{t1} và {s2}-{t2}")

        # (a) Event -> Frame consistency
        for e in evs:
            s, t, ten = int(e["start"]), int(e["end"]), e["event"]
            if t < s:
                continue
            seg = [frame_map[f] for f in range(s, t + 1) if f in frame_map]
            if not seg:
                continue
            if ten == "eyes_closed":
                if any(r["eye"] == "open" for r in seg):
                    flag("dms", clip, f"{s}-{t}", "su_kien_vs_frame", "cao", "DMS",
                         "eyes_closed có frame eye=open")
            elif ten == "yawn":
                cnt = sum(1 for r in seg if r["mouth"] == "yawn")
                if cnt * 2 < len(seg):
                    flag("dms", clip, f"{s}-{t}", "su_kien_vs_frame", "cao", "DMS",
                         f"yawn chỉ có {cnt}/{len(seg)} frame mouth=yawn")
            elif ten == "phone":
                cnt = sum(1 for r in seg if r["gaze"] == "phone")
                if cnt * 2 < len(seg):
                    flag("dms", clip, f"{s}-{t}", "su_kien_vs_frame", "cao", "DMS",
                         f"phone chỉ có {cnt}/{len(seg)} frame gaze=phone")

        # (b) Frame runs -> Event coverage
        run_checks = [
            ("eyes_closed", [r["eye"] == "closed" for r in frs], SO_FRAME_TOI_THIEU["eyes_closed"]),
            ("yawn", [r["mouth"] == "yawn" for r in frs], SO_FRAME_TOI_THIEU["yawn"]),
            ("phone", [r["gaze"] == "phone" for r in frs], SO_FRAME_TOI_THIEU["phone"]),
        ]
        for ev_type, bools, min_len in run_checks:
            intervals = by_type.get(ev_type, [])
            for i_start, i_end in runs(bools):
                fs = int(frs[i_start]["frame"])
                fe = int(frs[i_end]["frame"])
                run_len = fe - fs + 1
                if run_len < min_len:
                    continue
                covered = any(
                    max(0, min(fe, et) - max(fs, es) + 1) * 2 >= run_len
                    for es, et in intervals
                )
                if not covered:
                    flag("dms", clip, f"{fs}-{fe}", "frame_thieu_su_kien", "cao", "DMS",
                         f"{ev_type} {run_len} frame thiếu sự kiện")

def todo4_dms_ear(L):
    """TODO-4 (DMS × Bài 3). EAR đối chiếu nhãn eye — NGƯỠNG THEO TỪNG CLIP.
    - EAR mỗi mắt: ear_mat(diem, "mattrai") / ear_mat(diem, "matphai") (6 trên 8 điểm, xem cabin_chuan).
    - Mức "mắt mở" của clip = trung vị EAR ở các frame eye=open của chính clip đó.
    - Cờ đoạn >= 5 frame: eye=open mà EAR < 45% mức mở (mỗi mắt xét riêng).
    Đừng dùng một ngưỡng chung 0,2 cho mọi người: thử rồi xem clip đeo kính trong lô luyện.
    Mỗi cờ là câu hỏi: nhãn sai (mắt nhắm thật) hay điểm Bài 3 sai (lóa kính)? -> mở video.
    """
    for clip, frs in L["frames"].items():
        ear_by_eye = {"mattrai": {}, "matphai": {}}
        open_ears = {"mattrai": [], "matphai": []}
        for r in frs:
            f = int(r["frame"])
            diem = diem_dung_duoc(L, clip, f)
            for mat in ("mattrai", "matphai"):
                val = ear_mat(diem, mat)
                if val is not None:
                    ear_by_eye[mat][f] = val
                    if r["eye"] == "open":
                        open_ears[mat].append(val)

        bad_frames = set()
        for mat in ("mattrai", "matphai"):
            if not open_ears[mat]:
                continue
            muc_mo = statistics.median(open_ears[mat])
            thresh = 0.45 * muc_mo
            for r in frs:
                f = int(r["frame"])
                if r["eye"] == "open" and f in ear_by_eye[mat] and ear_by_eye[mat][f] < thresh:
                    bad_frames.add(f)

        for s, t in gop_frame(bad_frames):
            if t - s + 1 >= 5:
                flag("dms", clip, f"{s}-{t}", "ear_vs_nhan", "cao", "DMS × Bài 3",
                     f"eye=open nhưng EAR < 45% mức mở ({t - s + 1} frame)")

def todo5_bai3_cau_truc(L):
    """TODO-5 (Bài 3, Facial Landmark 50). Với mỗi (clip, frame):
    - Point ID lặp trong group; skeleton thiếu hẳn (mọi điểm của skeleton không có dòng nào);
    - điểm vừa occluded=1 vừa outside=1;
    - trái/phải THEO ẢNH: trung bình x của mattrai (14–21) phải nhỏ hơn matphai (22–29);
      longmaytrai (0–4) nhỏ hơn longmayphai (5–9).
    Gộp các frame liền nhau bằng gop_frame() để báo theo đoạn.
    """
    for clip, frs in L["frames"].items():
        dup_f, miss_f, occ_out_f, lr_f = [], [], [], []
        for r in frs:
            f = int(r["frame"])
            pts = L["diem"].get((clip, f), [])
            if not pts:
                continue

            # Duplicate point_id within group
            seen_by_grp = defaultdict(set)
            has_dup = False
            present_skels = set()
            has_occ_out = False
            xs_by_skel = defaultdict(list)

            for p in pts:
                grp = p["group"]
                pid = int(p["point_id"])
                if pid in seen_by_grp[grp]:
                    has_dup = True
                seen_by_grp[grp].add(pid)
                present_skels.add(p["skeleton"])
                if p["occluded"] == "1" and p["outside"] == "1":
                    has_occ_out = True
                if p["x"] != "" and p["outside"] == "0":
                    xs_by_skel[p["skeleton"]].append(float(p["x"]))

            if has_dup:
                dup_f.append(f)
            if any(sk not in present_skels for sk in SKELETON):
                miss_f.append(f)
            if has_occ_out:
                occ_out_f.append(f)

            lr_bad = False
            for left_sk, right_sk in (("mattrai", "matphai"), ("longmaytrai", "longmayphai")):
                if xs_by_skel[left_sk] and xs_by_skel[right_sk]:
                    if statistics.mean(xs_by_skel[left_sk]) >= statistics.mean(xs_by_skel[right_sk]):
                        lr_bad = True
            if lr_bad:
                lr_f.append(f)

        for s, t in gop_frame(dup_f):
            flag("dms", clip, f"{s}-{t}", "trung_point_id", "cao", "Bài 3", "trùng point_id trong group")
        for s, t in gop_frame(miss_f):
            flag("dms", clip, f"{s}-{t}", "thieu_skeleton", "cao", "Bài 3", "thiếu hẳn skeleton")
        for s, t in gop_frame(occ_out_f):
            flag("dms", clip, f"{s}-{t}", "occ_va_out", "cao", "Bài 3", "điểm vừa occluded vừa outside")
        for s, t in gop_frame(lr_f):
            flag("dms", clip, f"{s}-{t}", "dao_trai_phai", "cao", "Bài 3", "đảo trái/phải theo ảnh")

def todo6_bai2_mat_na(L):
    """TODO-6 (Bài 2, mặt nạ dây an toàn; category 'seatbelt', attributes part/seat).
    - person belt=fastened mà ghế đó không có mặt nạ part=diagonal;
    - cổ tay (pose 10, 11) Visible nằm trong mặt nạ dây chéo -> mặt nạ phủ tay (chỉ tô pixel nhìn thấy);
    - hai mặt nạ trùng nhau > 30% diện tích mặt nạ nhỏ hơn.
    Gợi ý: vẽ polygon ra ảnh nhị phân bằng PIL.ImageDraw.polygon rồi so pixel (numpy).
    """
    import numpy as np
    from PIL import Image, ImageDraw

    img_size = {img["id"]: (img["width"], img["height"]) for img in L["coco"]["images"]}

    def render_mask(seg_list, w, h):
        m = Image.new("L", (w, h), 0)
        draw = ImageDraw.Draw(m)
        for poly in seg_list:
            if len(poly) >= 6:
                pts = [(poly[i], poly[i + 1]) for i in range(0, len(poly) - 1, 2)]
                draw.polygon(pts, fill=1)
        return np.array(m, dtype=bool)

    ten = L["ten_lop"]
    for img_id, anns in L["anh"].items():
        w, h = img_size.get(img_id, (1280, 800))
        persons = [a for a in anns if ten[a["category_id"]] == "person"]
        seatbelts = [a for a in anns if ten[a["category_id"]] == "seatbelt"]

        sb_masks = []
        diag_by_seat = defaultdict(list)
        for sb in seatbelts:
            at = sb.get("attributes", {})
            mask = render_mask(sb.get("segmentation", []), w, h)
            sb_masks.append((sb, mask))
            if at.get("part") == "diagonal" and at.get("seat"):
                diag_by_seat[at["seat"]].append((sb, mask))

        for p in persons:
            at = p.get("attributes", {})
            seat = at.get("seat")
            if at.get("belt") == "fastened" and seat and not diag_by_seat.get(seat):
                flag("oms", img_id, f"ann={p['id']}", "thieu_mat_na", "cao", "Bài 2",
                     f"ghế {seat} belt=fastened nhưng thiếu mặt nạ diagonal")

            # Check visible wrists (10, 11) inside diagonal mask
            pose = L["pose"].get(p["id"], {})
            for pt_id in (10, 11):
                pt = pose.get(pt_id)
                if pt and pt["x"] != "" and pt["occluded"] == "0" and pt["outside"] == "0":
                    px, py = int(round(float(pt["x"]))), int(round(float(pt["y"])))
                    if 0 <= px < w and 0 <= py < h:
                        for sb, mask in sb_masks:
                            if sb.get("attributes", {}).get("part") == "diagonal" and mask[py, px]:
                                flag("oms", img_id, f"ann={sb['id']};{p['id']}", "mat_na_phu_tay", "cao", "Bài 2",
                                     f"mặt nạ {sb['id']} phủ cổ tay pose {pt_id}")

        # Check overlapping seatbelt masks > 30% of smaller mask
        for i in range(len(sb_masks)):
            sb1, m1 = sb_masks[i]
            a1 = int(m1.sum())
            if a1 == 0:
                continue
            for j in range(i + 1, len(sb_masks)):
                sb2, m2 = sb_masks[j]
                a2 = int(m2.sum())
                if a2 == 0:
                    continue
                inter = int(np.logical_and(m1, m2).sum())
                if inter > 0.30 * min(a1, a2):
                    flag("oms", img_id, f"ann={sb1['id']};{sb2['id']}", "mat_na_trung", "cao", "Bài 2",
                         f"trùng {inter}/{min(a1, a2)} px (>30%)")

def todo7_bai4_pose(L):
    """TODO-7 (Bài 4, pose 17 điểm, L = trái ảnh = số lẻ).
    - person không có skeleton nào;
    - điểm vừa occluded=1 vừa outside=1;
    - dưới 6 điểm Visible mà scope khác UNCERTAIN_SCOPE (khi còn mốc đầu 1–5);
    - L/R theo ảnh: x(7) < x(6) và x(13) < x(12). KHÔNG kiểm cổ tay: khoanh tay là hợp lệ.
    """
    ten = L["ten_lop"]
    for img_id, anns in L["anh"].items():
        for p in anns:
            if ten[p["category_id"]] != "person":
                continue
            pose = L["pose"].get(p["id"])
            if not pose:
                flag("oms", img_id, f"ann={p['id']}", "thieu_pose", "cao", "Bài 4", "person không có pose skeleton")
                continue

            if any(pt["occluded"] == "1" and pt["outside"] == "1" for pt in pose.values()):
                flag("oms", img_id, f"ann={p['id']}", "pose_occ_out", "cao", "Bài 4",
                     "điểm pose vừa occluded vừa outside")

            vis_pts = [
                pid for pid, pt in pose.items()
                if pt["x"] != "" and pt["occluded"] == "0" and pt["outside"] == "0"
            ]
            has_head = any(pid in vis_pts for pid in MOC_DAU)
            has_uncertain = any(pt.get("scope") == "UNCERTAIN_SCOPE" for pt in pose.values())
            if has_head and len(vis_pts) < NGUONG_POSE_VISIBLE and not has_uncertain:
                flag("oms", img_id, f"ann={p['id']}", "pose_thieu_scope", "cao", "Bài 4",
                     f"chỉ {len(vis_pts)} điểm Visible nhưng thiếu UNCERTAIN_SCOPE")

            # Check L/R by image x-coordinates for shoulders (6,7) and hips (12,13)
            lr_bad = False
            for r_id, l_id in ((6, 7), (12, 13)):
                pr, pl = pose.get(r_id), pose.get(l_id)
                if (pr and pl and pr["x"] != "" and pl["x"] != ""
                        and pr["outside"] == "0" and pl["outside"] == "0"):
                    if float(pl["x"]) >= float(pr["x"]):
                        lr_bad = True
            if lr_bad:
                flag("oms", img_id, f"ann={p['id']}", "pose_dao_lr", "cao", "Bài 4",
                     "pose đảo L/R theo ảnh (vai hoặc hông)")

# =====================================================================
# TUỲ CHỌN (+)
# =====================================================================
def tuychon_danh_tinh_nang_cao(L):
    """(+) Bắt cả 'tran.thi.binh_...' (họ phổ biến, chữ thường), toạ độ không có chữ GPS,
    biển số kiểu 30A-512.34. Và đừng cờ 'GPS tắt' — không có toạ độ thì không lộ vị trí."""
    re_ten = re.compile(r"\b(?:nguyen|tran|le|pham|hoang|huynh|phan|vu|vo|dang|bui|do|ho|ngo|duong|ly)[._][a-z]+(?:[._][a-z]+)+\b")
    re_gps = re.compile(r"(?<!\d)-?\d{1,2}\.\d{3,}\s*,\s*-?\d{2,3}\.\d{3,}(?!\d)")
    re_bien_so = re.compile(r"\b\d{2}[A-Z]{1,2}\d?[-.\s]?\d{3,5}(?:\.\d{2})?\b")

    for r in L["manifest"]:
        fname, note = r["file"], r["ghi_chu"]
        if re_ten.search(fname):
            flag("hoso", fname, "file", "danh_tinh_ten_nang_cao", "cao", "Ô 2", "lowercase personal name in filename")
        elif re_ten.search(note):
            flag("hoso", fname, "ghi_chu", "danh_tinh_ten_nang_cao", "cao", "Ô 2", "lowercase personal name in note")

        if re_gps.search(note):
            flag("hoso", fname, "ghi_chu", "danh_tinh_gps_nang_cao", "cao", "Ô 2", "coordinates in note")
        elif re_gps.search(fname):
            flag("hoso", fname, "file", "danh_tinh_gps_nang_cao", "cao", "Ô 2", "coordinates in filename")

        if re_bien_so.search(note):
            flag("hoso", fname, "ghi_chu", "danh_tinh_bien_so", "cao", "Ô 2", "license plate in note")
        elif re_bien_so.search(fname):
            flag("hoso", fname, "file", "danh_tinh_bien_so", "cao", "Ô 2", "license plate in filename")

def tuychon_dms_mar_kich_ban(L):
    """(+) MAR (môi trong 42/46, 44/48) cao >= 10 frame mà mouth không phải yawn; số sự kiện
    theo kich_ban.csv (cột su_kien_ky_vong) khác số sự kiện đã gán -> cờ cấp clip (vi_tri trống)."""
    for clip, frs in L["frames"].items():
        mar_by_f = {}
        closed_mars = []
        for r in frs:
            f = int(r["frame"])
            val = mar(diem_dung_duoc(L, clip, f))
            if val is not None:
                mar_by_f[f] = val
                if r["mouth"] == "closed":
                    closed_mars.append(val)
        thresh = max(0.5, 2.0 * statistics.median(closed_mars)) if closed_mars else 0.5
        bad_f = [
            int(r["frame"]) for r in frs
            if r["mouth"] != "yawn" and int(r["frame"]) in mar_by_f and mar_by_f[int(r["frame"])] > thresh
        ]
        for s, t in gop_frame(bad_f):
            if t - s + 1 >= 10:
                flag("dms", clip, f"{s}-{t}", "mar_vs_nhan", "tb", "DMS × Bài 3",
                     f"MAR cao >= {t - s + 1} frame nhưng mouth != yawn")

    manifest_by_clip = {os.path.splitext(r["file"])[0]: r for r in L["manifest"]}
    for clip, evs in L["events"].items():
        m = manifest_by_clip.get(clip)
        if not m:
            continue
        kb = L["kich_ban"].get(m["scenario"])
        if not kb or not kb.get("su_kien_ky_vong"):
            continue
        expected = {}
        for part in kb["su_kien_ky_vong"].split(";"):
            part = part.strip()
            if "=" in part:
                k, v = part.split("=", 1)
                expected[k.strip()] = int(v.strip())
        actual = Counter(e["event"] for e in evs)
        for k, exp_n in expected.items():
            if actual[k] != exp_n:
                flag("dms", clip, "", "lech_kich_ban", "tb", "DMS × Kịch bản",
                     f"{k}: thực tế {actual[k]} != kỳ vọng {exp_n}")

def tuychon_oms_nang_cao(L):
    """(+) seat theo hông (trung điểm pose 12–13 nằm trong vùng ghế nào, so_do_ghe.json);
    belt=fastened mà hai vai không Visible; person nằm trong box child_seat nhưng khác seat;
    child_seat không có trẻ -> ứng viên 'ghế trống hay thiếu nhãn trẻ' (mức thấp, phải mở ảnh)."""
    ten = L["ten_lop"]
    vung = L["vung_ghe"]

    def seat_of_point(x, y):
        for s, (x1, y1, x2, y2) in vung.items():
            if x1 <= x <= x2 and y1 <= y <= y2:
                return s
        return None

    for img_id, anns in L["anh"].items():
        persons = [a for a in anns if ten[a["category_id"]] == "person"]
        child_seats = [a for a in anns if ten[a["category_id"]] == "child_seat"]

        for p in persons:
            at = p.get("attributes", {})
            pose = L["pose"].get(p["id"], {})
            # Seat by hip midpoint (12, 13)
            p12, p13 = pose.get(12), pose.get(13)
            if (p12 and p13 and p12["x"] != "" and p13["x"] != ""
                    and p12["outside"] == "0" and p13["outside"] == "0"):
                hx = (float(p12["x"]) + float(p13["x"])) / 2.0
                hy = (float(p12["y"]) + float(p13["y"])) / 2.0
                hip_seat = seat_of_point(hx, hy)
                if hip_seat and at.get("seat") and hip_seat != at["seat"]:
                    flag("oms", img_id, f"ann={p['id']}", "seat_theo_hong", "tb", "Bài 1 × Bài 4",
                         f"hông ở {hip_seat} nhưng gán seat={at['seat']}")

            # belt=fastened but neither shoulder (6, 7) is visible
            if at.get("belt") == "fastened" and pose:
                s6, s7 = pose.get(6), pose.get(7)
                vis6 = bool(s6 and s6["x"] != "" and s6["occluded"] == "0" and s6["outside"] == "0")
                vis7 = bool(s7 and s7["x"] != "" and s7["occluded"] == "0" and s7["outside"] == "0")
                if not vis6 and not vis7:
                    flag("oms", img_id, f"ann={p['id']}", "belt_khong_can_cu", "tb", "Bài 1 × Bài 4",
                         "belt=fastened nhưng hai vai không Visible")

        for cs in child_seats:
            cs_seat = cs.get("attributes", {}).get("seat")
            cx, cy, cw, ch = cs["bbox"]
            has_child = False
            for p in persons:
                at = p.get("attributes", {})
                if at.get("age") == "child" and at.get("seat") == cs_seat:
                    has_child = True
                px, py, pw, ph = p["bbox"]
                pcx, pcy = px + pw / 2.0, py + ph / 2.0
                if cx <= pcx <= cx + cw and cy <= pcy <= cy + ch and cs_seat and at.get("seat") != cs_seat:
                    flag("oms", img_id, f"ann={p['id']};{cs['id']}", "ghe_tre_lech", "tb", "Bài 1",
                         f"person trong child_seat {cs_seat} nhưng seat={at.get('seat')}")
            if not has_child:
                flag("oms", img_id, f"ann={cs['id']}", "ghe_tre_khong_tre", "thap", "Bài 1",
                     f"child_seat {cs_seat} không có nhãn child")

def tuychon_bai3_vi_tri(L):
    """(+) điểm ngoài hộp mặt; skeleton nhảy > 10% bề rộng mặt giữa hai frame;
    thứ tự dọc mắt < mũi < miệng (mức thấp: mặt ngửa với camera táp-lô là hợp lệ)."""
    for clip, frs in L["frames"].items():
        out_f, jump_f, order_f = [], [], []
        prev_centers = {}
        for r in frs:
            f = int(r["frame"])
            fx1, fy1, fx2, fy2 = float(r["face_x1"]), float(r["face_y1"]), float(r["face_x2"]), float(r["face_y2"])
            fw = max(1.0, fx2 - fx1)
            diem = diem_dung_duoc(L, clip, f)
            if not diem:
                continue

            if any(x < fx1 or x > fx2 or y < fy1 or y > fy2 for x, y in diem.values()):
                out_f.append(f)

            # Skeleton jump > 10% face width
            cur_centers = {}
            jumped = False
            for sk, pids in SKELETON.items():
                pts = [diem[p] for p in pids if p in diem]
                if pts:
                    cx = statistics.mean(p[0] for p in pts)
                    cy = statistics.mean(p[1] for p in pts)
                    cur_centers[sk] = (cx, cy)
                    if sk in prev_centers and math.hypot(cx - prev_centers[sk][0], cy - prev_centers[sk][1]) > 0.10 * fw:
                        jumped = True
            if jumped:
                jump_f.append(f)
            prev_centers = cur_centers

            # Vertical order: eyes < nose < mouth
            eye_y = [diem[p][1] for p in SKELETON["mattrai"] + SKELETON["matphai"] if p in diem]
            nose_y = [diem[p][1] for p in SKELETON["songmui"] if p in diem]
            mouth_y = [diem[p][1] for p in SKELETON["moingoai"] if p in diem]
            if eye_y and nose_y and mouth_y:
                if not (statistics.mean(eye_y) < statistics.mean(nose_y) < statistics.mean(mouth_y)):
                    order_f.append(f)

        for s, t in gop_frame(out_f):
            flag("dms", clip, f"{s}-{t}", "diem_ngoai_hop", "tb", "Bài 3", "điểm ngoài hộp mặt")
        for s, t in gop_frame(jump_f):
            flag("dms", clip, f"{s}-{t}", "nhay_diem", "tb", "Bài 3", "skeleton nhảy > 10% bề rộng mặt")
        for s, t in gop_frame(order_f):
            flag("dms", clip, f"{s}-{t}", "thu_tu_doc", "thap", "Bài 3", "thứ tự dọc mắt < mũi < miệng")

# =====================================================================
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("lo"); ap.add_argument("--out", default="report.csv")
    a = ap.parse_args()
    L = nap_lo(a.lo)
    for fn in (hoso_danh_tinh_co_ban, dms_bang_su_kien, oms_bai1_co_ban,
               todo1_hoso_phieu, todo2_hoso_chia_tap_ma_tran, todo3_dms_su_kien_vs_frame, todo4_dms_ear,
               todo5_bai3_cau_truc, todo6_bai2_mat_na, todo7_bai4_pose,
               tuychon_danh_tinh_nang_cao, tuychon_dms_mar_kich_ban, tuychon_oms_nang_cao, tuychon_bai3_vi_tri):
        fn(L)
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["phan", "doi_tuong", "vi_tri", "quy_tac", "muc", "bai", "chi_tiet"])
        w.writeheader(); w.writerows(FLAGS)
    c = Counter((x["phan"], x["quy_tac"]) for x in FLAGS)
    print(f"{len(FLAGS)} cờ -> {a.out}")
    for (p, q), n in sorted(c.items()):
        print(f"  {p:5s} {q:22s} {n}")

if __name__ == "__main__":
    main()
