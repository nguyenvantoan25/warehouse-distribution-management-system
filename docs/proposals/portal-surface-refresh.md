# Làm mới nền các cổng web — 12/12/2026

Thay đổi trình bày dùng chung cho admin, supplier, retailer, shipper web và đăng nhập.
Giữ nguyên route, quyền, API, nội dung nghiệp vụ và các trạng thái tồn/phiếu/quét.

- CSS nền riêng, nhập sau theme hiện có; SVG nội bộ trang trí, không chứa dữ liệu.
- Navy/teal theo thương hiệu; xanh lá đại lý và cam shipper được giữ lại.
- Bảng, form, popup vẫn surface trắng, không đặt họa tiết phía sau dữ liệu.
- Header các trang danh sách có nền kho vận, sidebar tối tăng phân cấp.
- Không dùng animation nền, không tải ảnh/font ngoài, không thêm thư viện.
- Kiểm tra 1440/1024/390/360, focus, tương phản và overflow; print bỏ nền trang trí.
- Đây là UI website, không thay giao diện hoặc build APK Android trong lượt này.
