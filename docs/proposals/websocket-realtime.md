# WebSocket và revision nhẹ — 13/12/2026

Yêu cầu trực tiếp: liên kết các trang mượt hơn bằng WebSocket, giữ PostgreSQL là nguồn sự thật. Phạm vi shared FE, platform BE và proxy; không sửa giao dịch nhập/xuất hay số lượng tồn.

- Thêm `/api/v1/realtime/ws`, cookie web, kiểm tra Origin theo allowlist, từ chối phiên scanner; kiểm tra lại phiên/tài khoản trong mỗi chu kỳ. Kênh chỉ phát topic, không nhận lệnh nghiệp vụ/ID tùy ý.
- Thay dựng DTO N+1 của revision bằng chữ ký từ các truy vấn theo lô, cùng record scope. Chỉ đọc dữ liệu đã commit, rollback không phát tín hiệu; giữ `/revision` và SSE tương thích.
- WS ưu tiên, SSE dự phòng; reconnect/backoff, heartbeat timeout, pause khi ẩn/offline, refresh khi nối lại; giữ form bẩn và command idempotency hiện có.
- Không thêm bảng/migration/broker. Đây vẫn là phát hiện thay đổi bằng polling DB nhẹ rồi đẩy qua WS, không tuyên bố là transactional outbox/NOTIFY tức thời.
- Kiểm thử auth/origin/thu hồi/scanner, phạm vi shipper/đối tác/kho, scan/khóa vị trí/giao nhận, reconnect/fallback và rollback. Đo lại SQL/time, cập nhật README sơ đồ và giới hạn. Dùng các fixture cô lập, không seed hay thay tài khoản thật.
