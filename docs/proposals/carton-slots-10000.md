# Quy cách ô Thùng — 11/12/2026

Thực hiện theo yêu cầu mới của người dùng, tích hợp catalog/inventory/inbound và frontend.

- M02.03 / UI12: admin khai báo 20 kệ × 5 tầng × 100 ô, một Thùng/ô; cấu hình không tạo tồn.
- M03.05: phiếu đã kiểm nhận, đủ mã quét; lập toàn bộ kế hoạch trước khi ghi tăng tồn. Thiếu ô đúng tầng trả 409, không ghi một phần. Cấp 5→tầng 1, 4→2, 3→3, 2→4, 1→5; giữ thùng to thấp, nhỏ cao.
- M04.01: API thật, đúng phạm vi kho; mặt bằng phân đoạn 20 ô, tìm toàn kho, cập nhật realtime.
- M06.02 / M08.03: vẫn quét từng Thùng, chỉ trừ tồn khi đủ hai xác nhận; ô chỉ tái sử dụng sau xuất kho.
- Vị trí mới có layout_version=2, mã K01-T01-C001. Vị trí layout 1 và tồn cũ giữ nguyên ngoài sơ đồ mới, không tự tách, đổi địa chỉ hoặc backfill QR.
- Carton.slot_id là liên kết chiếm ô hiện tại, unique; location_id giữ địa chỉ lịch sử sau xuất. Khóa warehouse chống tranh chấp và unique DB là chốt cuối.
- Bản đồ giới hạn tối đa 400 ô mặt bằng / 100 ô mặt đứng mỗi đoạn, không render 10.000 nút cùng lúc.

Đây là quyết định thay thế quy tắc một SKU/một ô và sức chứa 500–900 Thùng trước đây; không thay đổi quy tắc phân quyền hoặc lịch sử chứng từ.
