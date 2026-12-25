# Một kho tổng mặc định

Theo yêu cầu người dùng: bỏ thao tác thiết lập/gán phạm vi kho trên portal; không bỏ vị trí vật lý.

- Giữ Warehouse, warehouse_scope, FK, kiểm tra quyền tổ chức/nhiệm vụ và toàn bộ lịch sử.
- Tài khoản mới kế thừa kho admin như hiện tại. Tài khoản cũ chưa có phạm vi chỉ tự liên kết khi DB có đúng một kho, sau xác thực thành công, có audit; không ghi đè phạm vi cũ hoặc đoán khi có nhiều kho.
- Form tự lấy đúng một kho trong phạm vi API; thiếu/nhiều kho chặn gửi, không chọn phần tử đầu tùy ý.
- Bookmark thiết lập/gán kho chuyển về danh mục/tài khoản. API cũ giữ để tương thích công cụ vận hành; không xóa bản ghi hoặc thay đổi tồn.
- Kiểm thử login, phạm vi chéo, tài khoản mới, form vị trí và xuất kho không còn bước chọn kho.
