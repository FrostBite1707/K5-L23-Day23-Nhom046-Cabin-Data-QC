# Báo cáo cá nhân · Day 23

- MSSV: 2A202603099
- Họ và tên: Nguyễn Trọng Bình
- Tên nhóm: Nhom046

## Phần việc và bằng chứng

- Hoàn thành `TODO-6` (`todo6_bai2_mat_na`), `TODO-7` (`todo7_bai4_pose`) và `tuychon_oms_nang_cao` trong `src/kiem_cabin.py`.
- Dùng `src/xem.py oms` xuất ảnh bằng chứng cho toàn bộ 12 cờ OMS mức `cao` (`ket-qua/issue/xem_oms_*.png`) và điền đầy đủ vào `ket-qua/issue_list.csv` (`I-012` đến `I-023`).

## Điều rút ra

- Camera trần của lô `CAB-B01` nhìn về phía sau nên `S1` (ghế lái) nằm bên phải ảnh, khác với góc nhìn Day 22; luôn lấy vùng ghế từ `so_do_ghe.json` và tính L/R pose theo ảnh (`L` = số lẻ = bên trái ảnh).
- Cờ `ghe_tre_khong_tre` (mức `thap`) có thể báo cả ghế trẻ em trống thật; phải mở ảnh xác nhận trước khi quyết định.
