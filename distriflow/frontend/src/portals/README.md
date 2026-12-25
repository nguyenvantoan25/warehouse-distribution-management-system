# Các cổng giao diện

Một ứng dụng Vue, một bản build/deploy; các cổng có route riêng và tải trang qua dynamic import.

| Thư mục | Vai trò | Đường dẫn |
| --- | --- | --- |
| operations | WAREHOUSE_ADMIN | /admin |
| supplier | SUPPLIER | /supplier |
| retailer | RETAILER_OWNER | /retailer |
| shipper | SHIPPER, bản web dự phòng | /shipper/tasks |

`app/portals.ts` xác định role thuộc cổng và trang chủ. `router/index.ts` ghép route,
kiểm tra cả cổng lẫn permission trên mọi route cha/con. Backend vẫn là nơi quyết định
quyền thao tác và phạm vi dữ liệu; lazy loading không phải cơ chế bảo mật.

Role điều phối riêng đã gộp vào `WAREHOUSE_ADMIN` ngày 03/12/2026; màn hình
`/admin/dispatch` vẫn là module điều phối của admin, không phải một role khác.

Nhà cung cấp dùng `shared/layouts/PartnerShell.vue`. Đại lý dùng `RetailerLayout.vue`
riêng theo mẫu `Agents/src/App.tsx`: header ngang, banner kho, danh mục dạng thẻ và
navigation dưới trên điện thoại. Sau đăng nhập mở `/retailer/inventory`; các trang
`/retailer/outbounds` và `/retailer/tracking` dùng chứng từ thật, chỉ trong quyền của đại lý.
`/retailer/outbounds` là **Quản lý phiếu xuất**, gồm phiếu đang soạn và phiếu đã gửi.
Bấm sản phẩm mở `ProductOutboundDialog.vue` để nhập số Thùng; `outboundDraft.ts` gom
nhiều SKU, `RetailerExportDraft.vue` chỉnh/gửi một phiếu. Draft lưu trong bộ nhớ theo
tài khoản, không phải số dư hoặc chứng từ đã lưu; chỉ nút gửi mới gọi API tạo phiếu.
Chuyển tab giữ hàng và phương án nhận; tải lại/đăng xuất xóa draft chưa gửi.
`/retailer/cart` chỉ còn redirect tương thích sang `/retailer/outbounds?tab=draft`.
Các trang nghiệp vụ/API client dùng lại từ `features/`; không sao chép logic tồn kho,
nhập kho hoặc xuất kho vào từng cổng. Operations tiếp tục dùng layout vận hành hiện có.

`/partner/inbounds`, `/partner/outbounds`, `/partner/inventory` là redirect tương thích
bookmark cũ; không còn layout đối tác trộn role. Đường dẫn đích vẫn bị kiểm tra quyền.

Shipper native nằm tại `../../../android-shipper`, dùng chung backend nhưng build APK riêng.
Nếu sau này cần domain hoặc chu kỳ phát hành riêng, có thể tách entrypoint/build theo
cổng; hiện chưa tạo ba ứng dụng frontend độc lập hoặc ba backend trùng nghiệp vụ.

## Phản hồi và phân trang dùng chung

`shared/feedback/notifications.ts` quản lý popup/lịch sử RAM; `NotificationHost` nằm ở
`App.vue`, `NotificationBell` được gắn vào layout của mỗi cổng. Đổi tài khoản xóa lịch sử.
API client báo lỗi tập trung; `command` chỉ thông báo thành công sau kết quả hợp lệ.
`useNotice` nối phản hồi/validation tại form vào popup, không quan sát hoặc quét DOM.
`confirmAction` + `ConfirmDialog` trả boolean; Hủy/Escape/đổi route không chạy lệnh.

`usePagination` và `PaginationBar` dùng cho các danh sách, mặc định 10, chọn 20/50,
reset theo bộ lọc và clamp trang khi dữ liệu giảm. API vẫn trả mảng trong quyền hiện có,
chưa phải server pagination. Không chia trang dòng phiếu đang soạn hoặc sơ đồ kệ.
Chi tiết phạm vi, kiểm thử và giới hạn ở mục 30 báo cáo README ngoài thư mục code.

## Đồng bộ dữ liệu

`App.vue` mở/đóng SSE theo phiên qua `shared/realtime/client.ts`; các feature đăng ký
topic bằng `useLiveRefresh`. Không reload toàn trang hoặc remount form để nhận thay đổi.
Các loader nhận `true` để tải nền; MouseEvent từ nút Làm mới không được coi là cờ nền.
Có coalescing/defer khi đang gửi lệnh, xác nhận hoặc nhập kiểm nhận; dừng listener khi
component unmount. SSE chỉ báo invalidation, dữ liệu tiếp tục lấy từ API đã kiểm tra quyền.
Handshake sau reconnect luôn yêu cầu tải lại, không bỏ qua thay đổi trong lúc offline.
Giới hạn SSE/foreground và kiểm chứng tại mục 32 báo cáo gốc.
