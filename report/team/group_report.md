# Hồ sơ gói dữ liệu cabin GĐ2 — Ô 4: QC tự động (lô CAB-B01)

Người lập: Nhóm Nhom046 (Nguyễn Hoàng Diệu tổng hợp)   Ngày: 2026-12-09   Guideline: Day21-DMS Gán nhãn và kiểm tra · Day22-OMS và kiểm tra

## 1. Máy quét gì
| Phần | Số mục quét | Số cờ | Cờ mức cao |
|---|---|---|---|
| Hồ sơ (manifest, phiếu, chia tập, ma trận) | 354 dòng manifest | 30 | 27 |
| DMS (frame, sự kiện, Bài 3) | 8 clip / 2880 frame | 26 | 17 |
| OMS (Bài 1, 2, 4) | 40 ảnh / 264 nhãn COCO | 23 | 12 |

## 2. Người xem gì
- Đã mở ảnh/video/bảng: **32 cờ** (toàn bộ 12 cờ OMS mức `cao` + 9 cờ DMS + 11 cờ Hồ sơ; ghi nhận tại `ket-qua/issue_list.csv`, ảnh bằng chứng tại `ket-qua/issue/`).
- Trong số đã mở: **30 lỗi thật**, **2 hợp lệ** (`I-001`: `"GPS tắt khi thu"`, `I-030`: người đeo kính lóa mắt trái) -> precision ước lượng = **93.8%**.
- Mẫu kiểm tay ngoài cờ (ảnh/clip KHÔNG bị cờ): **6 mục** (3 ảnh OMS, 2 đoạn clip DMS, 1 bảng `nguoi_tham_gia.csv`), thấy **0 lỗi nghiêm trọng** (có 1 box hơi lỏng nhẹ không ảnh hưởng nhãn) -> ước lượng lỗi lọt thấp (< 5%).

## 3. Rủi ro đã biết (nói thật phần còn lọt)
- Loại lỗi script không thấy được: box người/vật thể bị vẽ lỏng hoặc chặt quá mức; thiếu hoàn toàn nhãn `person`/`item` khi không có `child_seat` đối chứng; gán nhầm nguyên nhân biểu cảm (ví dụ nói chuyện vs ngáp nhẹ) nếu MAR không vượt ngưỡng.
- Quy tắc còn báo nhầm nhiều: `hoso_danh_tinh_co_ban` (hàm starter) còn bắt nhầm từ `"GPS"` trong `"GPS tắt khi thu"` (`I-001`); `ghe_tre_khong_tre` (mức thấp) báo cả ghế trẻ em trống thật; `nhay_diem` báo khi người quay đầu nhanh hợp lệ -> cần giữ mức `tb`/`thap` để người kiểm mở ảnh quyết định.

## 4. Quyết định lô: Release / Hold / Rework
- Quyết định: **Hold & Rework** (tạm giữ lô, trả sửa trước khi huấn luyện/giao khách).
- Lý do (dẫn mã issue):
  - **Vi phạm bảo mật & pháp lý (Ô 2):** lộ tên thật (`I-002`), tọa độ GPS (`I-003`), biển số xe (`I-004`), thiếu phiếu đồng ý (`I-005`), sai người trên phiếu (`I-006`), phiếu đã rút (`I-007`), nhân viên tick thay (`I-008`).
  - **Lỗi chia tập & thiếu dữ liệu (Ô 1, Ô 3):** ảnh `synth` lọt vào tập `test` (`I-009`), rò rỉ `P002` giữa `train` và `test` (`I-010`), thiếu dữ liệu ma trận phủ `khau_trang|nang_gat` (`I-011`).
  - **Lỗi nhãn DMS & OMS mức cao:** trùng ghế (`I-012`), trẻ ở ghế lái (`I-013`), thiếu mặt nạ dây chéo (`I-015`, `I-022`, `I-023`), mặt nạ phủ tay (`I-017`), đảo L/R pose & landmark (`I-018`, `I-031`), thiếu pose/skeleton (`I-021`, `I-032`), lệch sự kiện và nhãn frame (`I-024`, `I-029`).
- Việc phải xong trước khi gửi khách:
  1. Xóa clip/nhãn thuộc phiếu đã rút (`C021`), tạm giữ các clip thiếu phiếu hoặc tick sai (`C045`, `C026`) và ẩn danh hóa toàn bộ tên/GPS/biển số trong `manifest.csv`.
  2. Chuyển toàn bộ ảnh `synth` về `train` và gom `P002` về một tập duy nhất; bổ sung clip thật cho các ô ma trận phủ còn thiếu.
  3. Sửa toàn bộ lỗi nhãn DMS/OMS mức `cao` đã ghi trong `ket-qua/issue_list.csv`, sau đó chạy lại `src/kiem_cabin.py` để xác nhận sạch cờ `cao`.
