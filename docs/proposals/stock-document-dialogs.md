# Đề xuất UX nhập / xuất kho

- Phạm vi: InboundPage, OutboundPage và DocumentList dùng chung; không thay API, DB, RBAC hoặc trạng thái nghiệp vụ.
- Actor: admin duyệt/kiểm nhận/xếp vị trí và soạn/đóng kiện; supplier gửi nhập; retailer gửi xuất/nhận hàng theo quyền hiện có.
- Danh sách toàn chiều rộng, tìm kiếm/lọc trạng thái và phân trang. Không tự mở phiếu đầu tiên. Mã phiếu mở BaseDialog, giữ vị trí danh sách khi đóng.
- Popup có chi tiết, tiến trình và vùng thao tác sticky. Chặn đóng khi đang ghi/quét; xác nhận bỏ ghi chú chưa lưu. Deep link request vẫn mở đúng phiếu.
- Quét nhập chỉ đọc trên web; quét không tăng/giảm tồn. Giữ nguyên lệnh, version, idempotency và điều kiện duyệt/kiểm nhận/bàn giao.
- Lỗi tải hiển thị rõ; không coi danh sách lỗi là dữ liệu trống. Kiểm thử responsive, bàn phím, xác nhận lồng popup và nghiệp vụ hiện có.

## Sửa thanh bộ lọc sau phản hồi UI

- Giới hạn thay đổi trong CSS DocumentList: input toàn cục `width:100%` làm flex wrap xuống hàng. Dùng grid có kích thước cột rõ ràng, reset margin/chiều cao input và select; desktop cùng hàng, tablet tiêu đề riêng, mobile xếp dọc. Thêm kiểm thử tọa độ và ảnh thanh công cụ; không đổi dữ liệu hoặc nghiệp vụ.
