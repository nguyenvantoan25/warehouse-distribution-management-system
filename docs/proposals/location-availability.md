# Tách quản lý vị trí khỏi tồn kho và khóa ô thực sự

- Danh mục dùng component/API riêng, chỉ hai trạng thái hoạt động: Đang dùng / Khóa. Không lấy hàng, mã Thùng, tồn, cấp chứa hoặc chủ hàng để hiển thị. Tồn kho vẫn dùng RackMap cũ.
- Sơ đồ minh họa 20 kệ đơn x5 tầng x100 ô; mặc định 3 kệ ngang/hàng, đổi 2/3/4 kệ/hàng chỉ là cách trình bày. Có lối đi ngang và dọc, phân đoạn 10 cột, chỉ render 200 ô trên tầng. Không thay tọa độ hay di chuyển hàng.
- Thêm storage_locations.is_blocked (false) và version (1), migration additive 15. Vị trí cũ mặc định đang dùng, không backfill dấu quét/tồn.
- Chính sách thông báo cho người dùng: khóa ngăn nhập/xếp hàng mới, không giữ tồn và không ngăn xuất hàng đã có. Cả auto putaway một Thùng và legacy/manual phải từ chối/bỏ qua vị trí khóa. Không chuyển trạng thái các Thùng hiện có.
- Admin catalog.manage đọc projection chỉ vị trí và đổi khóa/mở theo version + reason + CSRF/idempotency. Khóa warehouse rồi location theo cùng thứ tự putaway; rollback khi xung đột; ghi audit. Realtime digest catalog bao gồm trạng thái mới.
- Test quyền chéo role, CSRF/key/version/replay, lock/unlock occupied không sửa stock, blocked skip auto/manual, rollback hết chỗ, UI hai trạng thái, không lộ inventory, lối đi/đa kệ ngang, resize và tìm vị trí legacy. Cập nhật OpenAPI, metadata/ERD/báo cáo từ PostgreSQL sau migrate. Sao lưu trước khi migrate.
