# Gộp mặt hàng cung ứng vào chi tiết tài khoản supplier

- Popup supplier có hai tab thông tin và mặt hàng cung ứng; bỏ khối quan hệ riêng ở cuối danh sách tài khoản.
- Dùng organizationId đã liên kết của tài khoản, không chọn lại hoặc đoán nhà cung cấp. Chỉ tải/lọc quan hệ của tổ chức đó trước khi phân trang; tài khoản thiếu/nhiều tổ chức phải sửa liên kết trước.
- Giữ bảng quan hệ nhiều-nhiều và API ghi hiện tại, không di chuyển SKU vào User, không xóa dữ liệu, không thay phân quyền hay cách supplier gửi phiếu nhập.
- Mở rộng BaseDialog tùy chọn rộng cho bảng sản phẩm, không đổi kích thước popup khác. Chặn đổi tab/đóng khi đang lưu; đổi tab unmount phần xem mật khẩu.
- Kiểm thử hai supplier độc lập, cấp SKU/thủ công/đơn vị khóa, pagination, supplier nhận đúng mã, lỗi API và hồi quy popup tài khoản.
