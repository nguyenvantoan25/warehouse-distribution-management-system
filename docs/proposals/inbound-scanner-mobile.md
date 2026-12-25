# Mobile chỉ quét nhập — 12/12/2026

Theo yêu cầu người dùng: app Android riêng, không gộp với admin hoặc shipper.
Tái sử dụng tài khoản admin nhưng tạo session `inbound-scanner` chỉ có quyền quét.
Không tạo role hoặc mật khẩu mới, không thay tài khoản hiện có.

- M03.04/M03.05: chỉ phiếu đã duyệt, có QR từng Thùng, đúng kho mới được quét.
- Phiếu 100 kiện hiển thị 0/100, mỗi mã hợp lệ mới tăng một. Sai/trùng không tăng.
- Quét không ghi tồn, không duyệt/kiểm nhận/xếp vị trí. Đủ mã chỉ chờ admin kiểm nhận.
- API session mobile chỉ chấp nhận `/inbound-scanner`, `/auth/me`, `/auth/logout`.
  Các endpoint quản trị, nhập/xuất khác bị chặn ở server dù tài khoản gốc là admin.
- Danh sách phiếu và lịch sử quét phân trang SQL. Retry giữ body/version/key;
  không tăng bộ đếm từ client và không báo thành công offline.
- Admin web xem tiến trình readonly và danh sách mã/tem, không hiện form/camera quét nhập.
- Android module riêng `:inbound-scanner`, APK riêng; dùng lại HTTP/TLS/cookie,
  kiểm tra URL và camera scanner hiện có, không copy toàn bộ ứng dụng shipper.
- Kiểm thử: 100 lần quét, sai/trùng, sai phiếu/kho, quyền session, CSRF, idempotency,
  phiên hết hạn, song song; build Android/JVM/lint và FE build/unit/E2E tiến trình.

Tích hợp auth, inbound, API, FE dùng chung có chủ đích trong thay đổi này. Không seed
dữ liệu thật, không cài APK hoặc chỉnh điện thoại nếu chưa được người dùng yêu cầu.
