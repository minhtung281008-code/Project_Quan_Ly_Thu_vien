# Sơ Đồ Kiến Trúc & Vòng Đời

## 1. Kiến trúc phân tầng

```mermaid
flowchart TD
    main["main.py"] --> auth["auth.py: đăng nhập"]
    main --> menus["menus/: nhập và in"]
    menus --> ui["ui.py: hàm nhập/in chung"]
    menus --> services["services/: nghiệp vụ"]
    menus --> storage["storage/: đọc, ghi file"]
    services --> models["models.py"]
    storage --> models
    storage --> data[("data/: .txt và .dat")]
    web["Giao diện web Flask - tùy chọn, tuần 4"] -.-> services
    web -.-> storage
```

Quy tắc: `services/` không gọi `input()` hay `print()`, nên giao diện web (nếu làm) dùng lại đúng các hàm này.

## 2. Vòng đời phiếu mượn

```mermaid
stateDiagram-v2
    [*] --> DangMuon: borrow_book
    DangMuon --> DaTra: return_book
    DangMuon --> QuaHan: qua due_date
    QuaHan --> DaTra: return_book kem tien phat
    DaTra --> [*]
```

`QuaHan` không được lưu: tính ra khi `return_date` trống và `due_date` nhỏ hơn ngày hôm nay.

## 3. Vòng đời bản ghi sách và bạn đọc

```mermaid
stateDiagram-v2
    [*] --> HoatDong: add
    HoatDong --> DaXoaMem: soft_delete, is_deleted thanh 1
    DaXoaMem --> HoatDong: restore, is_deleted thanh 0
```
