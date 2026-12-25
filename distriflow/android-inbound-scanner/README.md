# TTH Quét nhập kho — Android riêng

Ứng dụng native chỉ quét mã kiện cho phiếu nhập, không phải trang admin hoặc app shipper.

## APK

[TTH-Inbound-Scanner-debug.apk](../artifacts/TTH-Inbound-Scanner-debug.apk)

- Android 8.0/API 26 trở lên, app ID `com.distriflow.inboundscanner.debug`.
- Bản debug cài thử, không phải bản Google Play/production. Metadata/hash tại
  [inbound-scanner-build.json](../artifacts/inbound-scanner-build.json).
- Không chứa tài khoản, mật khẩu hoặc dữ liệu tồn mẫu.

## Cách sử dụng

1. Supplier gửi phiếu có QR từng Thùng, admin duyệt phiếu trên web.
2. Mở **TTH Quét nhập kho**, nhập địa chỉ backend, đăng nhập bằng tài khoản admin của kho.
3. Chọn phiếu đã duyệt. Phiếu 100 kiện bắt đầu **0/100**.
4. Bấm **Quét mã kiện**, quét QR từng kiện. Mỗi mã đúng lần đầu tăng một: **1/100**,
   **2/100**… Mã sai phiếu/trùng không tăng. Có **Quét liên tiếp** và ô nhận mã từ
   đầu đọc bàn phím/nhập tay dự phòng; không có nút tự điền toàn bộ số kế hoạch.
5. Đủ **100/100** chỉ báo **Chờ admin kiểm nhận**. Admin xem tiến trình trong
   **Nhập kho** và thực hiện kiểm nhận/xếp vị trí trên website. Quét không tự ghi tồn.

Danh sách phiếu và kiện đã quét chia trang 20 dòng ở server. App cập nhật tiến trình
từ phản hồi mỗi lần quét và đồng bộ khoảng 5 giây khi đang mở/không nhập liệu.
Web admin dùng realtime hiện có, thông thường khoảng 3 giây cộng thời gian tải API.
Khi đã giữ một lệnh chưa rõ kết quả, app khóa mã mới và giữ nguyên body/version/key
cho **Thử lại lần quét**. Không xác nhận offline. Đóng app làm mất phiên trong RAM:
đăng nhập và tải tiến trình server trước khi tiếp tục; quét lại mã đã nhận không tăng trùng.

## Kết nối điện thoại tới backend

Cài APK không tự tạo kết nối tới máy tính. Cách thử qua USB, không mở database/API ra Internet:

```powershell
.\start.cmd
# Bật USB debugging, cắm điện thoại và chấp thuận máy tính, sau đó:
.\distriflow\android-inbound-scanner\install-usb.ps1
```

Script chỉ cài khi có đúng một thiết bị đã cho phép, hoặc chỉ rõ `-Serial` khi có
nhiều thiết bị. Script cài riêng APK scanner, tạo `adb reverse tcp:8000 tcp:8000`
và mở app. Dùng địa chỉ `http://127.0.0.1:8000` trong app.

Nếu cài APK thủ công và không dùng USB reverse, cần địa chỉ backend thực sự truy cập
được từ điện thoại. Bản debug chỉ chấp nhận HTTP cho localhost/IP nội bộ; bản release
chỉ HTTPS. Không mặc định mở firewall hoặc đổi cấu hình mạng của máy người dùng.
Camera dùng Google Play services/mô-đun scanner hiện có, có thể cần mạng lần đầu;
không có dịch vụ đó thì dùng ô mã/đầu đọc bàn phím.

## Quyền và bảo mật

- `/auth/inbound-scanner-login` xác thực tài khoản kho và tạo session purpose
  `inbound-scanner`, chỉ trả quyền `inbound.scan`.
- Backend chặn session này trên mọi API ngoài `/inbound-scanner`, `/auth/me`,
  `/auth/logout`. Không chỉ ẩn nút. Không cấp phiên quản trị đầy đủ cho app.
- Xác thực cookie/CSRF, mã hợp lệ, trạng thái approved, version, quyền kho và
  idempotency/audit đều ở backend. Không lưu password/cookie/CSRF xuống file.
- Chỉ lưu URL máy chủ; tắt backup/transfer dữ liệu app. Không bỏ kiểm tra TLS,
  không theo redirect và không log thông tin đăng nhập.
- Cùng tài khoản admin đồng nghĩa lịch sử ghi nhận cùng người dùng đó; không tự tạo
  danh tính nhân viên hoặc một role mới.

## Cấu trúc và build

```text
android-inbound-scanner/
  app/src/main/java/com/distriflow/inboundscanner/
    ui/MainActivity.java          # Đăng nhập, phiếu, quét, tiến trình
    data/ScannerRepository.java  # Chỉ các API quét nhập
    data/ScanProgress.java       # Kiểm tra bộ đếm server
    data/PendingScan.java        # Lệnh retry bất biến
  app/src/test/                 # JVM tests
  build.ps1
  install-usb.ps1
```

Module Gradle `:inbound-scanner` sử dụng wrapper/toolchain đã pin của
`android-shipper`, biên dịch lại đúng bốn helper HTTP/URL/camera sẵn có; không đưa
màn hình hoặc chức năng shipper vào APK. Không thêm thư viện quét trùng lặp.

```powershell
.\distriflow\android-inbound-scanner\build.ps1
```

Máy cần Android SDK 35 và JDK phù hợp với toolchain hiện có. Script dùng `JAVA_HOME`,
`ANDROID_HOME` đã cấu hình; trên máy phát triển hiện tại tự nhận JDK 21/SDK local
nếu chưa đặt biến. Chạy build, 6 JVM tests, Android lint và xuất APK/metadata.

## Giới hạn kiểm chứng

Đã build debug, JVM tests/lint Android và kiểm thử API/realtime với database test
riêng. **Chưa chạy app/camera trên điện thoại hoặc emulator**: máy không có thiết bị
ADB kết nối hoặc AVD đã cấu hình lúc kiểm tra. Vì vậy không coi build thành công là
bằng chứng camera vật lý hoạt động. Không tự cài lên điện thoại người dùng.

Chỉ Android; chưa có iOS, push nền, quét offline bền vững hoặc phát hành store.
