# Tồn kho không lặp lịch sử chứng từ — 13/12/2026

Theo yêu cầu trực tiếp của người dùng, bỏ tab và bảng lịch sử nhập/xuất khỏi InventoryPage, bỏ lời gọi getMovements cùng state/phân trang không còn dùng. Tồn kho vẫn giữ số dư, tìm kiếm, phân trang, khóa/mở hàng, bản đồ và realtime. Không thay API backend, quyền, ghi sổ, audit hay các trang Nhập kho/Xuất kho; không xóa dữ liệu. Hồi quy bằng E2E xác nhận không gọi movements ngay cả khi tải lại, số dư và bản đồ vẫn dùng được.
