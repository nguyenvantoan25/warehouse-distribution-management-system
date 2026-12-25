# Phân trang gọn dùng chung

- Actor: các role hiện có, chỉ trên danh sách đã được API phân quyền. Điều kiện: danh sách tải thành công. Không sửa trạng thái chứng từ, quyền, stock hoặc schema.
- Sửa PaginationBar và helper tính dải số trang; giữ nguyên props/events để mọi trang sử dụng nhận cùng giao diện. Không thay API hoặc nguồn dữ liệu, không render toàn bộ số trang khi có 10.000 vị trí.
- Desktop: kết quả bên trái, số dòng và nút số trang/mũi tên bên phải. Container hẹp (popup/cột hẹp) và mobile dùng Trang x/y thay dải số, không dựa riêng chiều rộng màn hình.
- Tổng 0 ẩn thanh; một trang ẩn điều hướng, giữ tổng kết quả và chọn số dòng để có thể giảm lại sau khi tăng. Nhiều trang hiển thị trang đầu/cuối/lân cận và dấu lược.
- Giữ nhập nhảy trang vị trí hiện có. Nút disabled, aria-current, nhãn theo danh sách và focus bàn phím; không dùng màu làm dấu hiệu duy nhất.
- Kiểm tra helper, hồi quy filter/page size/deletion, quyền các role, popup, 1440/1024/390/360px. Không ghi fixture vào dữ liệu vận hành.
