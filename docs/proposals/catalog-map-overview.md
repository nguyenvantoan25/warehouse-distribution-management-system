# Bỏ tổng quan thống kê khỏi Danh mục vị trí

- RackMap dùng chung, thêm tùy chọn showOverview mặc định true; Catalog truyền false. Không xóa overview tại Tồn kho.
- Ẩn khối tiêu đề/tên kho/mô tả, 4 thẻ tổng hợp và banner đếm tồn ngoài sơ đồ trong Catalog. Giữ sơ đồ 20 kệ đơn/19 lối, chọn tầng/đoạn, tìm kiếm, trạng thái và lỗi dữ liệu. Có nút icon tải lại trong thanh công cụ khi bỏ header.
- Không xóa hay giấu lỗi API, không đổi dữ liệu legacy, tồn kho hoặc schema. Nguồn API hiện chưa có trạng thái khóa độc lập cho StorageLocation; không dựng nút khóa giả hoặc dùng hold-stock thay cho khóa vị trí. Tính năng khóa vị trí riêng cần triển khai nghiệp vụ/DB riêng, ngoài thay đổi hiển thị thống kê này.
