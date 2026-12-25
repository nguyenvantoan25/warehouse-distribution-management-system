# Ảnh đại diện cá nhân

- `POST /api/v1/auth/avatar`: web session + CSRF + Idempotency-Key. JSON `{ "pixels": "base64 RGBA" }`; `pixels: null` xóa ảnh. Không nhận ID tài khoản, URL, đường dẫn file hoặc quyền mới.
- Chuẩn pixel: 256 × 256, mỗi pixel bốn byte R/G/B/A theo hàng, đúng 262144 byte; base64 chuẩn dài 349528 ký tự. FE nhận PNG/JPEG/WebP tối đa 3 MiB, cắt vuông chính giữa rồi resize; không gửi file gốc/EXIF. Server chỉ nhận pixel kích thước cố định, tự sinh PNG một frame bằng thư viện chuẩn. Không cần thêm thư viện giải mã ảnh phía server.
- Kết quả `{ "id": "current user", "avatarUrl": "/api/v1/auth/avatar?v=<sha256>" }`; null khi đã xóa. URL digest không phải token hoặc quyền truy cập.
- `GET /api/v1/auth/avatar`: chỉ trả PNG của tài khoản trong cookie hiện hành; 404 nếu chưa có. `private, no-store`, `nosniff`; không có endpoint đọc ảnh người khác. Phiên inbound-scanner bị chặn cả hai API.
- `/auth/me` và đăng nhập bổ sung `displayName`, `avatarUrl` của chính người dùng. Không trả dữ liệu ảnh trong danh sách tài khoản hoặc WebSocket. Chức năng hiện gắn vào menu admin; component có thể tái sử dụng khi bổ sung giao diện portal khác.
- Bảng `user_avatars`: PK/FK `user_id` → users.id (ON DELETE CASCADE), `png` BYTEA, `digest` VARCHAR(64), `updated_at` timestamp. Không sửa password, account version, membership hoặc stock. Migration `20261213_16`; không tự tạo ảnh mẫu.
- Audit và receipt chỉ lưu ID/URL/digest, không lưu raw pixel. Khi mất phản hồi, FE giữ nguyên pixel/body/key; không chọn ảnh mới cho tới khi đã xác minh hoặc đóng popup và mở lại để đọc profile mới.
