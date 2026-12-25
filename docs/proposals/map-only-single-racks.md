# Vị trí kho chỉ dùng sơ đồ kệ đơn

- Theo yêu cầu mới: bỏ chế độ danh sách, form thêm vị trí rời, bộ lọc legacy và phân trang vị trí tại Catalog. Sản phẩm vẫn giữ bảng/tìm kiếm/phân trang.
- Mở tab Vị trí kho đi thẳng vào RackMap dùng chung, giữ guard inventory.manage. Không xóa endpoint, vị trí cũ hoặc dữ liệu; vẫn cảnh báo địa chỉ/tồn nằm ngoài sơ đồ.
- RackFloorPlan có lối đi giữa mọi hai kệ đơn liền nhau: 20 kệ, 19 lối, không còn ghép cặp. Không đổi 5 tầng × 100 ô/kệ, cấp lưu kho, mã QR, chọn ô, search/segment hoặc logic putaway.
- Reuse mặt bằng/mặt đứng và tải dữ liệu thực từ API. Kiểm thử số lối đi/thứ tự DOM, 400 ô/phân đoạn, tìm ô cuối kho, trạng thái, lỗi và bố cục 1440/1024/390/360px. Không thay DB/schema/ERD.
