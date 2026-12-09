# Nhờ trợ lý AI viết một quy tắc kiểm — mẫu 4 phần (Day 23 · chặng 4)

## Prompt 4 phần đã dùng

1. **Dữ liệu vào**:
   - `dms/frames.csv` (cột `clip`, `frame`, `eye`, `mouth`, `head`, `gaze`; 30 fps)
   - `dms/face_points.csv` (cột `clip`, `frame`, `point_id`, `x`, `y`, `occluded`, `outside`)
2. **Quy tắc** (theo guideline Day 21 & Day 23):
   - Bài 3: mắt trái (`mattrai`) là các điểm `14–21` theo ảnh, trong đó 2 khóe `(14, 18)` và 2 cặp đứng `(15, 21)`, `(17, 19)`; mắt phải (`matphai`) là `22–29` với khóe `(22, 26)` và cặp đứng `(23, 29)`, `(25, 27)`.
   - Mức mở mắt chuẩn của từng clip = trung vị (`median`) EAR ở các frame có `eye=open` của chính clip đó (tính riêng từng mắt, chỉ dùng điểm có tọa độ và `outside=0`).
   - Cờ đoạn liên tiếp `>= 5` frame có `eye=open` nhưng `EAR < 0.45 * mức_mở` (mỗi mắt xét riêng) với mã quy tắc `ear_vs_nhan`.
3. **Kết quả ra**: ghi cờ `phan="dms"`, `doi_tuong=clip`, `vi_tri="start-end"`, `quy_tac="ear_vs_nhan"`, `muc="cao"`, `bai="DMS × Bài 3"`.
4. **Ràng buộc**: chỉ dùng thư viện chuẩn (`csv`, `math`, `statistics`), viết gọn dễ đọc, không đọc ảnh/video.

> Đã tuân thủ quy định bảo mật: chỉ cung cấp schema cột và tọa độ giả danh hóa, không dán ảnh mặt hay video vào AI.

---

## Thử trước khi tin

- **Bộ thử 5 ca SAI cố ý** (5 đoạn `>= 5` frame `eye=open` nhưng mắt nhắm thật với EAR ~0.04–0.08 so với mức mở ~0.28): **5/5 cờ** (`ear_vs_nhan`).
- **Bộ thử 5 ca ĐÚNG** (5 clip gồm cả người đeo kính có EAR mở thấp ~0.20, nháy mắt ngắn `< 5` frame, và frame `eye=closed` có EAR thấp): **0/5 cờ** (không báo nhầm).
- **Chỗ phải sửa code AI viết:**
  1. Ban đầu AI dùng một ngưỡng cố định `EAR < 0.2` cho mọi clip nên cờ nhầm người đeo kính (`cab_9002`); đã sửa sang tính `0.45 * statistics.median(open_ears)` riêng cho từng clip và từng mắt.
  2. AI gộp nhầm các frame đơn lẻ không liên tiếp (`< 5` frame nháy mắt); đã dùng `gop_frame()` và lọc `t - s + 1 >= 5`.
  3. Kiểm thử tự động đã được thêm vào `tests/test_qc.py` (`test_ear_rule_5_fail_and_5_pass`).
