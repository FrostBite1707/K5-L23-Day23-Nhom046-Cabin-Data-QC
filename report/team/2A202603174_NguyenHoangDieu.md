# Báo cáo cá nhân · Day 23

- MSSV: 2A202603174
- Họ và tên: Nguyễn Hoàng Diệu
- Tên nhóm: Nhom046

## Phần việc và bằng chứng

- Viết bộ kiểm thử bổ sung trong `tests/test_qc.py` (gồm 5 ca sai cố ý và 5 ca đúng cho quy tắc `ear_vs_nhan` nhờ AI hỗ trợ).
- Hoàn thiện `ket-qua/prompt_ai.md` và tổng hợp Ô 4 tại `report/team/group_report.md` khớp số liệu `ket-qua/report_CAB-B01.csv` (79 cờ, 56 cờ mức cao, 32 issue đã xác nhận).

## Điều rút ra

- Code do AI sinh ra ban đầu thường dùng ngưỡng EAR cố định (`0.2`) và quên lọc độ dài đoạn `>= 5` frame; việc chạy thử trên 5 ca sai và 5 ca đúng giúp phát hiện ngay lỗi này trước khi đưa vào pipeline chính.
- Script tự động không bắt được lỗi box vẽ lỏng/chặt hoặc thiếu hẳn nhãn không có đối chứng, nên vẫn cần kiểm tay mẫu ngẫu nhiên ngoài danh sách cờ.
