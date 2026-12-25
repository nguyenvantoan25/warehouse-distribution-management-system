# Bỏ kho khỏi dữ liệu tài khoản

Yêu cầu mới thay thế phương án chỉ ẩn UI và tự gán kho ở mục 47 của báo cáo.

- Drop `users.warehouse_scope` bằng migration 14; không thay thế bằng cột kho khác trên User.
- Kho vận hành được xác định ở cấp hệ thống: duy nhất một Warehouse, hoặc `CENTRAL_WAREHOUSE_ID` do người vận hành cấu hình khi giữ nhiều bản ghi lịch sử. Không suy đoán khi thiếu/nhiều kho.
- Các domain dùng `core/warehouse.py` để lấy kho hệ thống; không có thuộc tính kho trên User, không nhận input và không serialize kho ra API tài khoản.
- Bỏ API gán phạm vi (410), trường tên kho trong API tài khoản và UI. Giữ tổ chức đối tác, assigned shipper, role/access và các FK kho trên tồn/chứng từ/vị trí.
- Migration từ chối cấu hình không đơn nhất hoặc tài khoản thuộc kho khác; không gộp dữ liệu khác kho âm thầm. Không sửa/xóa lịch sử audit.
- Kiểm tra PostgreSQL trước/sau, API truy cập chéo tổ chức/nhiệm vụ, scanner session và E2E nhập/xuất.
