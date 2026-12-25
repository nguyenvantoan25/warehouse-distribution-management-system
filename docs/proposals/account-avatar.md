# Ảnh đại diện của tài khoản đang đăng nhập

- Actor: tài khoản web đang hoạt động; mở menu góc phải → thông tin tài khoản → chọn ảnh/xem trước/lưu hoặc bỏ ảnh. Không thay mật khẩu, role, tổ chức, tồn kho.
- Backend chỉ xử lý chính current_user, không nhận user_id. CSRF và Idempotency-Key theo cơ chế chung; phiên inbound-scanner bị chặn. Ảnh chỉ đọc sau xác thực, không có URL công khai.
- Trình duyệt giải mã PNG/JPEG/WebP, cắt giữa thành 256×256 và gửi pixel RGBA cố định. Backend kiểm tra base64/độ dài chính xác, tự tạo PNG từ pixel bằng thư viện chuẩn (không nhận SVG, URL, tên file hoặc dữ liệu ảnh chủ động). File gốc tối đa 3 MiB, giới hạn kích thước nguồn, không lưu EXIF.
- Thêm bảng user_avatars (FK/PK user_id, PNG, digest, updated_at), migration 16; giữ ảnh ngoài users để xác thực và realtime không tải blob. Public profile chỉ thêm displayName/avatarUrl của chính tài khoản. Audit/receipt chỉ ghi digest/URL, không ghi pixel/ảnh.
- Giao diện reusable AccountProfileDialog gắn vào menu admin hiện có, không thay bố cục portal khác. Chặn đóng/thay ảnh trong khi gửi hoặc kết quả chưa rõ; retry đúng body/key. Thất bại không thay avatar hiện tại.
- Kiểm thử backend phân quyền/CSRF/validation/retry/lưu và xóa; E2E chọn ảnh, xem trước, lưu/reload và xóa, responsive. Backup và migration PostgreSQL trước kiểm tra live; không đọc/đổi thông tin đăng nhập thật.
