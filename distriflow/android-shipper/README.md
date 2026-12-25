# DistriFlow Shipper — Android native

Ứng dụng **chỉ quét nhập kho** là app khác: [android-inbound-scanner](../android-inbound-scanner/README.md).
Module `:inbound-scanner` dùng chung wrapper/toolchain ở đây nhưng có APK, session,
màn hình và quyền riêng; không thêm quét nhập vào vai trò shipper.

Ứng dụng Android riêng cho vai trò **SHIPPER**, dùng Java/native Android Views. Không phải WebView và không đóng gói các màn hình quản trị của website.

## APK cài thử

[DistriFlow-Shipper-debug.apk](../artifacts/DistriFlow-Shipper-debug.apk) — Android 8.0/API 26 trở lên. Đây là bản **debug ký bằng debug certificate**, không phải bản phát hành production/Google Play. App ID: `com.distriflow.shipper.debug`.

Mật khẩu/tài khoản không nằm trong APK. App không tự tạo nhiệm vụ hoặc dữ liệu nghiệp vụ. Đăng nhập bằng tài khoản shipper trên cùng backend PostgreSQL của website.

## Chức năng

- Cấu hình địa chỉ máy chủ trước đăng nhập.
- Đăng nhập shipper bằng endpoint riêng; admin/dispatch/supplier/retailer bị từ chối trước khi tạo session.
- Bốn tab riêng: **Nhiệm vụ | Quét mã | Lịch sử | Tài khoản**. Chuông tải lại việc cần làm từ API, không giả lập push hoặc số chưa đọc.
- Danh sách nhiệm vụ được phân cho chính tài khoản; nhận nhiệm vụ có xác nhận, báo đến kho (tự khai báo, không phải GPS).
- Quét QR/mã vạch bằng camera qua Google Code Scanner, nhập mã/đầu đọc bàn phím dự phòng. Chọn nhiệm vụ đã nhận và đã đến kho trước khi mở quét.
- Xem tiến độ từ máy chủ, mã sai/trùng không tăng tiến độ; xác nhận nhận hàng chỉ khi đủ kiện và có quyền.
- Chờ kho ghi xuất, sau đó xác nhận đến đại lý và xác nhận đã giao; chỉ khi đại lý xác nhận nhận hàng thì đơn hoàn thành trong Lịch sử và **biên nhận chính thức** qua API: mã biên nhận, hai xác nhận, danh sách kiện, SKU/số lượng đã ghi xuất.
- Gửi version, CSRF và Idempotency-Key; lỗi mạng/5xx giữ nguyên body và key của lệnh để thử lại. Không tự báo thành công khi mất kết nối.

Camera cần Google Play services và mô-đun scanner; lần đầu có thể cần mạng để tải mô-đun. Thiết bị không hỗ trợ/camera lỗi có thể nhập mã thủ công. Mã quét không tự mở URL hoặc cấp quyền; vẫn gửi mã và phiên lên API để kiểm tra. Tích hợp theo [hướng dẫn chính thức Google](https://developers.google.com/ml-kit/vision/barcode-scanning/code-scanner), dependency pin `16.1.0`.

Chưa có push notification, GPS hoặc hàng đợi offline bền vững. API hiện chưa hỗ trợ đầy đủ **từ chối nhiệm vụ có lý do, báo sự cố/ảnh, xử lý sai lệch**; ứng dụng không đặt nút báo thành công giả. Khi thiếu/sai/hỏng kiện phải dừng và liên hệ kho, không xác nhận nhận đủ.

Mất mạng khóa thao tác mới; cần tải lại dữ liệu hoặc thử lại lệnh đang chờ. Retry đọc trạng thái máy chủ trước, rồi gửi nguyên body/version/Idempotency-Key. Không xác nhận offline. Đóng app có thể mất phiên/lệnh chờ trong RAM: đăng nhập lại và tải trạng thái máy chủ trước khi tiếp tục. Chỉ đọc biên nhận sau khi server chốt, không suy diễn đã giao tới đại lý.

## Cài lên điện thoại qua USB

Máy hiện tại có thể dùng script tự tìm platform-tools, không cần adb nằm trong PATH:

```powershell
.\distriflow\android-shipper\install-usb.ps1
# Nhiều thiết bị: thêm -Serial SERIAL_CUA_DIEN_THOAI
```

Script chỉ cài khi chọn được đúng một thiết bị đã cho phép USB debugging; không tự chọn trong nhiều thiết bị. Nếu muốn thực hiện thủ công, làm các bước dưới đây.

1. Bật Developer options và USB debugging trên điện thoại, kết nối USB và chấp thuận khóa máy tính.
2. Backend phải đang chạy và đã có endpoint `/api/v1/auth/shipper-login` mới.
3. Dùng Android platform-tools/adb:

```powershell
adb devices
# Nếu có nhiều thiết bị, thêm -s SERIAL vào từng lệnh
adb install -r distriflow/artifacts/DistriFlow-Shipper-debug.apk
adb reverse tcp:8000 tcp:8000
```

Mở **DistriFlow Shipper (Test)**, nhập máy chủ `http://127.0.0.1:8000` rồi đăng nhập shipper. USB reverse chuyển kết nối trên điện thoại về backend localhost của máy tính, không cần mở cổng database/API ra Internet. Sau khi rút/cắm USB có thể phải chạy lại reverse.

Chuyển APK sang điện thoại để cài thủ công cũng được, nhưng cài APK riêng **không** tạo đường kết nối tới backend. Nếu không dùng USB, cần API HTTPS thực sự truy cập được hoặc backend/Wi-Fi nội bộ được cấu hình phù hợp. Không nhập localhost của máy tính khi điện thoại không có USB reverse.

Kết thúc thử nghiệm có thể gỡ đường reverse bằng `adb reverse --remove tcp:8000` (thêm serial nếu cần). App có thể phải gỡ phiên bản debug cũ trước khi cài nếu debug certificate của máy build khác nhau; gỡ app sẽ xóa cấu hình cục bộ.

## Kết nối và bảo mật

- Bản debug chấp nhận HTTP **chỉ** localhost, emulator/IPv4 nội bộ. Bản release chỉ chấp nhận HTTPS.
- Android Emulator chuẩn có thể dùng `http://10.0.2.2:8000` để truy cập localhost máy phát triển theo [tài liệu Android](https://developer.android.com/studio/run/emulator-networking-address).
- Native HTTP có cookie jar riêng trong RAM, gửi HttpOnly session cookie và CSRF; không phụ thuộc CORS của browser.
- Không lưu password/session/CSRF trong SharedPreferences hoặc file. Chỉ lưu URL server. Tắt backup app.
- Không bỏ qua TLS certificate; không tự theo HTTP redirect; không log thông tin đăng nhập.
- API không cho shipper đọc nhiệm vụ người khác; app không truy cập PostgreSQL trực tiếp.

## Cấu trúc

```text
android-shipper/
  app/src/main/java/com/distriflow/shipper/
    config/ServerAddress.java          Kiểm tra URL/TLS/IP test
    api/ApiClient.java                 HTTP/cookie/CSRF/timeout
    api/ApiException.java              Lỗi có HTTP status
    data/ShipperRepository.java        Đăng nhập, tasks, lệnh, retry
    data/TaskRules.java                Điều kiện đối chiếu/xác nhận
    ui/MainActivity.java               Màn hình native và thao tác nền
    ui/PackageScanner.java             Camera QR/barcode và fallback lỗi
    ui/ReceiptDialog.java              Chứng từ chính thức chỉ đọc
  app/src/test/                       Kiểm thử URL và rule kiện
  app/src/androidTest/                Kiểm thử native HTTP với API fixture riêng
  app/src/debug/AndroidManifest.xml    HTTP nội bộ cho bản test
  app/src/main/AndroidManifest.xml     Release mặc định chặn cleartext
  gradle/wrapper/                      Gradle wrapper
  build.ps1                           Build, test và chép APK bàn giao
```

## Build lại

Cần JDK 17 trở lên, Android SDK Platform 35 và SDK build-tools. Dùng AGP 9.2.1 / Gradle 9.4.1 theo [ma trận tương thích Android](https://developer.android.com/build/releases/agp-9-2-0-release-notes). Máy hiện tại dùng JDK 21.

Mở folder này bằng Android Studio hoặc cấu hình `local.properties` với `sdk.dir` của máy. File này đã loại khỏi Git.

```powershell
cd distriflow/android-shipper
.\build.ps1
# Hoặc:
.\gradlew.bat assembleDebug testDebugUnitTest lintDebug assembleDebugAndroidTest
```

APK gốc: `app/build/outputs/apk/debug/app-debug.apk`. Script chép sang `distriflow/artifacts/DistriFlow-Shipper-debug.apk` và in SHA-256. Bản release cần keystore/chữ ký do chủ dự án quản lý; không tự tạo hoặc nhúng khóa release.

Thông tin file/checksum bản đã build: [shipper-build.json](../artifacts/shipper-build.json). APK là build artifact và đã loại khỏi Git; source Android/Gradle wrapper vẫn nằm trong project để build lại.

Nếu PowerShell chặn script, chạy `powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1` cho tiến trình build này; không đổi execution policy toàn máy.

## Kiểm thử native API trên thiết bị riêng

Không chạy test này trên API PostgreSQL sử dụng. Khởi động fixture SQLite riêng (mỗi lần là database kiểm thử mới):

```powershell
cd distriflow/backend
python -m tests.serve_android_e2e
# API kiểm thử: http://127.0.0.1:8002
```

Ở terminal khác, chọn đúng thiết bị giả lập/thiết bị dành cho kiểm thử:

```powershell
adb -s SERIAL_TEST reverse tcp:8002 tcp:8002
cd distriflow/android-shipper
.\gradlew.bat connectedDebugAndroidTest
```

Test `ShipperApiDeviceTest` chỉ dùng tài khoản/ID fixture `e2e-*`, kiểm tra nhận việc → đến kho → mã sai/đúng → chờ kho → kho xác nhận → xem biên nhận; không dùng mật khẩu tài khoản local thật. Chạy một thiết bị mỗi lần và khởi động lại fixture trước mỗi lượt test.

## Cập nhật 02/12/2026 — 0.2.0-debug

Đã chuẩn hóa màu theo đặc tả `Agents`, tab quét chọn nhiệm vụ hợp lệ, nhãn trạng thái không suy diễn unknown thành sẵn sàng; kiểm tra quyền từng nút theo profile API, khóa thay đổi khi chưa rõ kết quả/lỗi dữ liệu. Có xác nhận trước nhận việc/đóng app, camera và biên nhận tách file.

Mức kiểm chứng bản mới được ghi trong báo cáo gốc mục 27 và metadata artifact. **Chưa kiểm chứng camera/UI trên điện thoại thật**; có test native API để chạy khi kết nối thiết bị kiểm thử. Không coi việc build APK là bằng chứng đã nghiệm thu UI/camera trên thiết bị.

### Nhận diện TTH Logistics — 0.2.1-debug

Logo người dùng cung cấp đã được sao chép nguyên bản vào `app/src/main/res/drawable-nodpi/logo_tth.png`, dùng cho header và icon ứng dụng. Tên hiển thị mới là **TTH Logistics Shipper (Test)**; package ID và đường dẫn APK giữ nguyên để cập nhật bằng `adb install -r`. VersionCode tăng lên 3. Build, Android lint và 23 JVM tests đạt; chưa kiểm chứng hiển thị launcher/icon trên điện thoại thật.

### Rút gọn giao diện — 0.2.2-debug

Đã thay logo không có dòng tên cá nhân; bỏ lời giới thiệu và mô tả kỹ thuật dư thừa. Tên hiển thị là **TTH Logistics Shipper**, versionCode 4; đây vẫn là APK debug dùng nội bộ, không phải bản release production. Cảnh báo chưa đồng bộ, phiên đăng nhập và điều kiện xác nhận vẫn giữ. Chưa nghiệm thu UI trên điện thoại thật.

## Mức kiểm chứng ngày 26/11/2026

- `assembleDebug` thành công; APK có chữ ký APK Signature Scheme v2 hợp lệ.
- 15 JVM unit tests đạt (URL và quy tắc kiện).
- 23 backend tests đạt, bao gồm 3 test dành cho đăng nhập Android, CSRF và own-task scope.
- Đã thử khởi động giả lập riêng, nhưng ADB còn offline; đã dừng giả lập và API test. **Chưa xác nhận luồng UI end-to-end trên Android, chưa kiểm thử điện thoại thật.**
- API dành cho fixture Android dùng SQLite riêng (`tests/serve_android_e2e.py`), không ghi dữ liệu test vào PostgreSQL sử dụng.

## Phân trang và phản hồi — 0.3.0-debug

VersionCode 5 bổ sung phân trang nhiệm vụ/lịch sử 10/20/50 dòng, giữ trang theo tab,
tự lùi trang nếu dữ liệu giảm. Thành công có Toast; lỗi có dialog và vẫn giữ nội dung
chưa đồng bộ. Không thêm push hoặc ghi dữ liệu test vào kho. `PageWindow` có 6 unit test
biên, nâng tổng JVM tests lên 29. Build/app test APK/lint đạt ngày 02/12/2026; chưa kiểm
tra UI/camera trên thiết bị Android. APK và checksum ở `../artifacts/`.

## Đồng bộ foreground — 0.4.0-debug

VersionCode 6 tự đọc nhiệm vụ mỗi 5 giây khi Activity đang mở. Chỉ vẽ lại khi dữ liệu
đổi; giữ trang/lựa chọn hợp lệ, không cập nhật dưới EditText/popup/camera, khi đang gửi
lệnh hoặc còn POST chưa rõ kết quả. Dừng timer khi Activity pause. Khi mất kết nối,
`dataFresh=false` chặn thao tác và tự đọc lại; phiên bị thu hồi trả về đăng nhập.

Đây là polling foreground, **không phải FCM/push khi đóng app**. Build/lint và 29 JVM
tests đạt; chưa chạy UI/polling/camera trên thiết bị. Tài liệu API và phạm vi realtime
web ở mục 32 README gốc; không cần migration database.


## Giao hàng đến đại lý - bản 0.5.0

- Kho xác nhận bàn giao chỉ ghi xuất, đơn còn đang giao.
- Shipper mở nhiệm vụ, bấm **Tôi đã đến đại lý** rồi **Xác nhận đã giao hàng**; cả hai có popup và gửi version/CSRF/Idempotency-Key. Mốc đến nơi là tự khai báo, không xác minh GPS.
- `delivered` là chờ đại lý xác nhận; chỉ `completed` vào danh sách lịch sử hoàn thành. Shipper không được xác nhận thay đại lý.
- Backend cần migration `20261203_08` và ba endpoint giao nhận mới. Giữ biên nhận tại kho tách biệt với hoàn thành đơn; các bước này không trừ tồn thêm.
- APK versionCode 7; build/lint và 32 JVM tests đã đạt. UI trên thiết bị thật chưa được xác minh.
