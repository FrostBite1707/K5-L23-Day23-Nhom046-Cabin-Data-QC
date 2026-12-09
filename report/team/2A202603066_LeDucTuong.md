# Báo cáo cá nhân · Day 23

- MSSV: 2A202603066
- Họ và tên: Lê Đức Tường
- Tên nhóm: Nhom046

## Phần việc và bằng chứng

- Hoàn thành `TODO-4` (`todo4_dms_ear`), `TODO-5` (`todo5_bai3_cau_truc`) và `tuychon_bai3_vi_tri` trong `src/kiem_cabin.py`.
- Dùng `src/xem.py dms` xuất ảnh kiểm tra `ket-qua/issue/xem_cab_1002_f45.png`, `xem_cab_1003_f160.png`, `xem_cab_1004_f100.png` và xác nhận các issue `I-029` đến `I-032` trong `ket-qua/issue_list.csv`.

## Điều rút ra

- Ngưỡng EAR phải tính theo trung vị lúc mắt mở của từng clip và từng mắt; người đeo kính như `cab_1003` (`I-030`) có thể bị lóa một bên mắt dẫn đến EAR thấp cục bộ dù mắt vẫn mở (`hop_le`).
- Quy tắc `nhay_diem` dễ báo nhầm khi người quay đầu nhanh; cần giữ ở mức `tb` để người kiểm mở frame đối chiếu trước khi sửa.
