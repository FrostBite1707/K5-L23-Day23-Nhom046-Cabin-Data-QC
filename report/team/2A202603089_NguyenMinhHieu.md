# Báo cáo cá nhân · Day 23

- MSSV: 2A202603089
- Họ và tên: Nguyễn Minh Hiếu
- Tên nhóm: Nhom046

## Phần việc và bằng chứng

- Phụ trách thiết lập fork public, tích hợp `src/kiem_cabin.py` và rà soát hồ sơ nộp bài (`TEAM.md`, `ket-qua/report_CAB-B01.csv`).
- Hoàn thành `TODO-1` (`todo1_hoso_phieu`), `TODO-2` (`todo2_hoso_chia_tap_ma_tran`) và phần tùy chọn `tuychon_danh_tinh_nang_cao`; bỏ lời gọi `hoso_thieu_phieu_co_ban` trong `main()`.
- Đối chiếu trực tiếp các bảng `hoso/` của lô `CAB-B01` và ghi nhận 11 dòng issue (`I-001` đến `I-011`) trong `ket-qua/issue_list.csv`.

## Điều rút ra

- Cờ `danh_tinh` từ hàm starter trên `cab_2019.mp4` (`"GPS tắt khi thu"`) là cờ nhầm vì chỉ chứa chữ `GPS` chứ không lộ tọa độ; cần đọc trực tiếp cột `ghi_chu` trước khi kết luận (`hop_le`).
- Dữ liệu `synth` trong `manifest.csv` không có người thật nên không cần `consent_id`, nhưng tuyệt đối không được nằm ở tập `test` (`syn_0001.png`–`syn_0003.png`).
