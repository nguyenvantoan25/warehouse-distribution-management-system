# Realtime web contract — 13/12/2026

## Transport và xác thực

- Ưu tiên `WS /api/v1/realtime/ws` (HTTPS dùng WSS). Cookie HttpOnly web cùng phiên HTTP; không truyền token, mật khẩu hay CSRF vào URL. Origin phải khớp chính xác `REALTIME_ALLOWED_ORIGINS` trong backend (mặc định localhost/127.0.0.1 cổng 5173). Không chấp nhận wildcard, thiếu Origin hoặc Origin `null`.
- Từ chối trước handshake nếu chưa đăng nhập, tài khoản vô hiệu hóa/đã xóa, phiên hết hạn, role không hợp lệ hoặc session purpose `inbound-scanner`. Kết nối đang mở được kiểm tra lại trong mỗi chu kỳ bằng transaction ngắn, không giữ connection DB khi chờ.
- Chỉ đọc: client không gửi command hay subscription ID. Frame gửi lên bị đóng mã 1008; thay đổi nghiệp vụ tiếp tục qua REST + CSRF + version + Idempotency-Key.
- Sau hai lần kết nối WS lỗi trước handshake thành công, web dùng SSE `GET /api/v1/realtime/events` có cookie. `GET /api/v1/realtime/revision` vẫn tương thích, trả SHA-256 theo topic và `pollAfterSeconds: 2`.

## Frame server → client

```json
{"type":"ready","topics":["catalog","inbound"]}
{"type":"change","topics":["inbound"]}
{"type":"heartbeat"}
{"type":"session-ended"}
{"type":"unavailable"}
```

Ví dụ topic chỉ minh họa, không phải topic cố định của mọi role. Admin: catalog/inbound/outbound/inventory/tasks/shippers/accounts; supplier: catalog/inbound; retailer: catalog/outbound/inventory/shippers; shipper: tasks. Chữ ký được tính trên phạm vi bản ghi tương ứng, không phải dữ liệu toàn hệ thống. Không truyền ID, dữ liệu chứng từ, mã kiện hay thông tin tài khoản qua frame.

## Cập nhật và khôi phục

Backend đọc theo lô các trường nghiệp vụ đã commit và băm chữ ký, mặc định kiểm tra mỗi 2 giây **sau khi lần đọc trước hoàn tất**. Không dùng full DTO N+1, không đưa cột mật khẩu vào fingerprint. Đây là polling DB nhẹ + push WS, chưa phải outbox/NOTIFY; độ trễ còn phụ thuộc thời gian đọc và API tải lại. Mỗi connection tính snapshot riêng, không có broker/cache liên worker.

Browser nhận `change` chỉ invalidates topic, tải dữ liệu qua REST phân quyền hiện có. Không reload cả trang. Form bẩn/command đang chạy hoãn refresh; thay đổi được gom và xử lý sau. Handshake sau reconnect tải lại để không mất thay đổi trong khoảng offline. Trạng thái ẩn/offline tạm đóng; backoff 1–30 giây. WS thiếu frame 15 giây được kiểm tra phiên và nối lại. Thu hồi phiên gửi `session-ended`, đóng và trở lại đăng nhập.

Vite `/api` proxy đã bật `ws: true`. Reverse proxy triển khai khác phải chuyển tiếp Upgrade/Connection, cookie và Origin, cho phép timeout heartbeat. Origin HTTPS thực tế cần cấu hình riêng; CORS HTTP cũng phải cấu hình phù hợp khi triển khai khác origin. Không đổi package, database hay APK trong thay đổi này.

```mermaid
sequenceDiagram
    participant A as Trang phát sinh thao tác
    participant API as REST phân quyền
    participant DB as PostgreSQL
    participant RT as Revision theo scope
    participant W as WebSocket / SSE
    participant B as Các trang liên quan
    A->>API: Command + CSRF + version + key
    API->>DB: Commit giao dịch + audit
    RT->>DB: Đọc snapshot nghiệp vụ theo lô
    DB-->>RT: Chỉ trạng thái đã commit
    RT->>W: Topic có chữ ký thay đổi
    W-->>B: change(topics)
    B->>API: GET phần dữ liệu liên quan
    API-->>B: Dữ liệu đúng phạm vi tài khoản
```
