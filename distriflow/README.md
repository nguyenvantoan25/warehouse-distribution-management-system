# DistriFlow

## Mobile chỉ quét nhập kho

[APK Android và hướng dẫn](android-inbound-scanner/README.md): app riêng dùng phiên
chỉ quét của tài khoản admin. 100 kiện hiển thị 0/100 → 1/100 → 100/100; đủ mã chỉ
chờ admin kiểm nhận, không tự tăng tồn. Admin web theo dõi readonly, không còn form
quét nhập. Build/cài qua USB: `android-inbound-scanner/build.ps1` và
`android-inbound-scanner/install-usb.ps1`. Xem mục 45 [báo cáo](../README.md).

## Quy trình mới: mỗi Thùng một QR

Nhà cung cấp tạo phiếu → in tem từng Thùng → kho duyệt và quét đủ từng mã → kiểm nhận
→ tự xếp vào **một vị trí riêng cho SKU**. Khi xuất: duyệt giữ Thùng → quét từng mã →
soạn xong → mỗi Thùng thành một kiện dùng cùng mã cho shipper. Không dùng pallet.
Thùng to cấp 5/4 ở tầng thấp, nhỏ cấp 2/1 ở tầng cao; giữ sức chứa đã cấu hình.

Migration `20261211_11` đã áp dụng tại máy hiện tại. Tồn/phiếu cũ không tự sinh mã hoặc
dấu quét; tồn cũ chưa định danh không tính vào lượng đại lý được chọn cho phiếu mới.
Không xóa tồn cũ. Xem quy trình, ERD, phạm vi dữ liệu cũ và kiểm thử ở mục 43 của
[báo cáo ngoài folder code](../README.md). Các mục chia nhiều ô bên dưới là mô tả lịch sử.

Bản đồ tồn kho 2D mới: **Tồn kho → Bản đồ 800 vị trí**. Chọn tầng để xem mặt bằng,
bấm ô xem mức chứa/SKU, bấm tên dãy hoặc nút trong chi tiết để chuyển mặt đứng.
Giữ nguyên 800 vị trí và quy tắc cấp hàng; lối đi chỉ minh họa cho demo, không theo
bản vẽ thực tế. Báo cáo/ảnh/kiểm thử ở mục 42 của [README gốc](../README.md).

## Mở website bằng một lệnh (Windows)

Trong terminal tại `E:\Code\Class`, chạy:

```powershell
.\start.cmd
```

Lệnh tự bật Docker Desktop nếu cần, chờ PostgreSQL, chạy backend/frontend ở nền và mở
http://127.0.0.1:5173/login. Có thể đóng terminal sau khi báo `Ready`. Chạy lại sẽ dùng
lại dịch vụ khỏe đang chạy, không tự tắt chương trình chiếm cổng. Không cần build mỗi lần.
Nếu đang ở thư mục `distriflow`, dùng `..\start.cmd`.

Điều kiện: Docker Desktop, Python/dependencies backend, Node/dependencies frontend và
hai file cấu hình `backend/.env`, `infra/.env` đã được thiết lập như máy hiện tại.
Nếu Docker yêu cầu bật WSL/chấp nhận điều khoản thì hoàn tất trên Docker rồi chạy lại.
Không tự cài dependencies, reset database, seed dữ liệu hoặc nhập lại mật khẩu tài khoản.
Backend chỉ chạy migration hiện có khi khởi động mới. Nếu backend đã chạy nhưng vừa
thêm migration, cần khởi động lại backend theo hướng dẫn phát triển.

Log ở `distriflow/.runtime/launcher/`: `backend.log`, `backend.error.log`, `frontend.log`,
`frontend.error.log`. Không chia sẻ log chứa thông tin nhạy cảm. Để chạy mà không mở
trình duyệt: `.\start.cmd -NoBrowser`. Nếu báo lỗi chiếm cổng 8000/5173, kiểm tra ứng
dụng đang chạy; launcher không tự kill tiến trình hoặc đổi cổng.

Quy tắc lưu kho mới: cấp 5 → tầng 1–2 / 500 Thùng, cấp 4 → tầng 3–4 / 600,
cấp 3 → tầng 5–6 / 700, cấp 2 → tầng 7–8 / 800, cấp 1 → tầng 9–10 / 900.
Khai báo cấp tại Quan hệ cung ứng theo SKU. SKU cũ chưa phân cấp cần chọn cấp trước
khi xác nhận nhập mới; mỗi SKU giữ một vị trí riêng đúng tầng và không tăng tồn nếu
thiếu sức chứa. Quy định hiện hành tại mục 43 báo cáo; mục 22 lưu mô tả lịch sử.

Báo cáo, sơ đồ hệ thống và ma trận access: [README ở thư mục gốc](../README.md).

Shipper có **Quét mã → Mở camera quét QR** sau khi nhận nhiệm vụ và xác nhận đến kho.
Kho in tem tại **Chi tiết phiếu bàn giao → Tem QR kiện hàng**. Camera web trên điện thoại
cần HTTPS và quyền camera; vẫn có ô nhập tay. Xem [mục 39 báo cáo](../README.md#39-quét-qr-bằng-camera-cho-shipper-08122026).

Hiện còn **4 role**: admin (`WAREHOUSE_ADMIN`, gồm cả điều phối), nhà cung cấp (`SUPPLIER`),
đại lý (`RETAILER_OWNER`) và shipper (`SHIPPER`). Migration `20261203_07` chuyển tài khoản
`DISPATCH_MANAGER` cũ sang admin, giữ nguyên tên đăng nhập/mật khẩu/phạm vi kho và thu hồi
phiên cũ. Tên đăng nhập `dispatch` nếu đã tồn tại vẫn dùng được nhưng mang role admin;
không tạo tài khoản điều phối riêng khi khởi tạo mới. Xem mục 31 báo cáo gốc.

Theo yêu cầu ngày 02/12/2026, đã nạp **6 SKU mẫu `MAU-*`, 4.950 Thùng** vào kho hiện
có cho tài khoản `retailer` thử chọn hàng. Mẫu có tên/ghi chú rõ ràng, không phải tồn
thực tế. Không tự seed khi startup; script opt-in `python -m app.setup.sample_inventory`
mặc định chỉ xem mẫu. Xem danh sách trường, bút toán và cách chạy lại an toàn ở mục 24 báo cáo.

Giao diện đại lý theo mẫu trong `Agents`: [Danh mục sản phẩm](http://127.0.0.1:5173/retailer/inventory),
header ngang, banner và thẻ sản phẩm; đăng nhập role RETAILER_OWNER để xem. Bấm sản phẩm
để nhập số Thùng và thêm vào phiếu đang soạn. Phiếu xuất và theo dõi dùng API thật;
không có giỏ mua hàng, giá bán hoặc thanh toán. Chi tiết ở mục 26 báo cáo gốc.

Cập nhật luồng chọn hàng: **Bấm sản phẩm → nhập số Thùng → Thêm vào phiếu xuất → Quản lý phiếu xuất → Gửi phiếu xuất lên kho**.
[Quản lý phiếu xuất](http://127.0.0.1:5173/retailer/outbounds) có hai tab **Phiếu đang soạn**
và **Phiếu đã gửi**. Nhiều SKU được gom thành một phiếu; thêm hàng chưa gửi và chưa giữ tồn.
Phiếu đang soạn giữ khi chuyển trang/tab, xóa khi tải lại/đăng xuất. Chi tiết ở mục 26 báo cáo gốc.

- API: `backend/start.ps1` → http://127.0.0.1:8000/docs
- Frontend: `frontend/start.ps1` → http://127.0.0.1:5173/login
- PostgreSQL: `docker compose --env-file infra/.env -f infra/compose.yaml up -d db`, cổng localhost:55432.
- Tài khoản local: `backend/accounts.local.json`; database mới chỉ chuyển tài khoản/hash hiện có, không chuyển demo.
- Startup migrate bằng Alembic, không seed dữ liệu nghiệp vụ. Khai báo kho thật tại Thiết lập kho (`/admin/warehouses`), rồi dùng nút Gán phạm vi ở Tài khoản & đối tác. Danh mục & vị trí chỉ gồm Sản phẩm và Vị trí kho.
- OpenAPI: `contracts/openapi.json`, sinh từ FastAPI.
- Cổng giao diện: `/admin` (vận hành), `/supplier` (nhà cung cấp), `/retailer` (nhà bán lẻ); đăng nhập chung và tự chuyển đúng role. [Cấu trúc cổng](frontend/src/portals/README.md).
- Backend dùng chung, ghép module tại `backend/app/api/router.py`; không tách API/database theo role. Shipper có Android riêng và web dự phòng `/shipper/tasks`.
- Android shipper: [APK cài thử](artifacts/DistriFlow-Shipper-debug.apk), [hướng dẫn cài USB/API và kiểm thử](android-shipper/README.md). Bản 0.2.0 thêm camera QR/mã vạch, nhập tay dự phòng, quản lý nhiệm vụ và biên nhận từ API. Chưa nghiệm thu camera/UI trên điện thoại thật; giới hạn nghiệp vụ ở mục 27 báo cáo gốc.
- Tồn kho → Bản đồ 800 vị trí: kệ đơn cho kho thủ công, 8 hàng × 10 tầng × 10 cột. Admin khai báo kho thật rồi xác nhận tạo vị trí; không tự tạo hàng tồn. Migration kệ đơn `20261126_03`, hướng dẫn/ERD ở mục 14 báo cáo gốc.
- Tài khoản & đối tác (`/admin/accounts`): ba nhóm Shipper/Nhà cung cấp/Đại lý, thêm/sửa/xóa mềm; supplier có loại hàng cung cấp. Đường dẫn Đối tác cũ chuyển về nhóm Nhà cung cấp. Hướng dẫn, bảo mật và ERD migration `20261126_04` ở mục 16 báo cáo gốc.
- Mô hình mới (28/11/2026): **nhà cung cấp → kho admin sở hữu hàng → đại lý nhận hàng xuất**. Thiết lập kho trước, rồi khai báo nhà cung cấp + mã SKU + tên nhập tay + đơn vị khóa Thùng trong phần cung ứng; sản phẩm tự xuất hiện ở Danh mục. Nhà cung cấp chỉ gửi phiếu nhập theo mã được cấp. Đại lý xem Sản phẩm từ kho và gửi yêu cầu xuất; kho duyệt theo tồn khả dụng. Migration `20261128_05` không chuyển quyền sở hữu dữ liệu cũ. Xem mục 18 báo cáo gốc.

Dependencies: Python 3.12 (`backend/requirements.txt`), Node 22 và pnpm 9 (`frontend/pnpm-lock.yaml`).

Nhà cung cấp gửi phiếu nhập tại http://127.0.0.1:5173/supplier/inbounds (đăng nhập
tài khoản SUPPLIER). Chỉ chọn mã hàng được cấp, số lượng theo Thùng. Admin không tạo
phiếu nhập, chỉ nhận/duyệt/kiểm nhận ở `/admin/inbounds`; nhấn Làm mới để thấy phiếu
mới. Cần thiết lập kho, gán phạm vi và khai báo hàng cung ứng trước. Xem mục 19 báo cáo gốc.

Form supplier hiện chỉ có mã SKU/tên hàng và số lượng Thùng. Kho nhận, supplier và
chủ sở hữu tự lấy từ cấu hình admin; nếu chưa gán kho trực tiếp thì quan hệ cung ứng
phải xác định duy nhất một kho nhận. Không phải chọn lại Kho/Chủ hàng/Nhà cung cấp.
Hướng dẫn và API rút gọn ở mục 20 báo cáo gốc.

Admin sau kiểm nhận dùng **Xác nhận nhập kho & tự xếp vị trí**, không chọn vị trí tay.
Hệ thống phân bổ mỗi Thùng vào một ô trống đúng tầng và hiển thị mã đã xếp;
thiếu chỗ thì không ghi nhập một phần. Phải khai báo/khởi tạo vị trí trước. Quy tắc,
kiểm thử và quy cách hiện hành ở mục 44 báo cáo gốc. Sơ đồ mới gồm 20 kệ × 5 tầng ×
100 ô = 10.000 ô, mỗi ô 1 Thùng; địa chỉ/tồn cũ giữ nguyên ngoài sơ đồ mới.

### Popup và phân trang

Các cổng web có popup kết quả/lỗi, chuông lịch sử thao tác trong phiên và hộp xác nhận
cho thao tác nhạy cảm. Danh sách dùng 10/20/50 dòng, tự điều chỉnh trang sau khi lọc/xóa.
Đây là phân trang client trên dữ liệu API đã giới hạn theo quyền; chưa có pagination SQL
hoặc thông báo đẩy nền. Xem ma trận chức năng và giới hạn tại mục 30 [báo cáo](../README.md).

Kiểm thử: `cd frontend`, rồi `pnpm run test:unit`, `pnpm run test:feedback`,
`pnpm run build`. Suite feedback chạy cả luồng nghiệp vụ và responsive trên dữ liệu test
riêng, dùng cổng 8004/5176; cần hai cổng này trống. Không dùng suite để seed kho thật.

### Đồng bộ trực tiếp

Web đã có SSE `/api/v1/realtime/events`: các màn hình đang mở tự nhận thay đổi trong
quyền của tài khoản, thông thường khoảng 3 giây cộng thời gian tải API. Tab ẩn/mất mạng
tạm ngưng; mở lại tự đồng bộ. Form đang sửa hoặc lệnh đang gửi được giữ nguyên.
Chuông hiển thị trạng thái kết nối; đây chưa phải Web Push khi đóng trình duyệt.

Android shipper **0.4.0-debug** kiểm tra nhiệm vụ mỗi 5 giây khi mở app và không nhập
liệu/xác nhận; chưa có FCM nền. Chi tiết, ma trận phạm vi và giới hạn tại mục 32
[báo cáo](../README.md). Không cần migration DB hoặc seed để dùng tính năng này.


## Giao hàng và hoàn tất phiếu xuất

`handed_over` là đã xuất kho/đang giao, không phải hoàn thành đơn. Shipper xác nhận đến đại lý rồi đã giao; đại lý mở Quản lý phiếu xuất → Phiếu đã gửi → chọn phiếu → Xác nhận đã nhận hàng. Chỉ bước cuối chuyển `completed`. Các bước sau xuất kho không trừ tồn thêm.

Backend cần `python -m alembic upgrade head` (revision `20261203_08`). Shipper Android dùng APK `0.5.0-debug`, versionCode 7; đăng nhập lại để nhận quyền `delivery.update`. Đại lý đăng nhập lại để nhận quyền `delivery.receive` nếu phiên frontend chưa cập nhật. Chi tiết, sơ đồ và kiểm thử: mục 33 của [báo cáo ngoài folder code](../README.md).


## Xem mật khẩu trong quản lý tài khoản

Admin vào Tài khoản & đối tác → Sửa → Xem mật khẩu hiện tại, nhập lại mật khẩu admin để xem trong 30 giây. Cần migration `20261203_09` và khóa Fernet `ACCOUNT_PASSWORD_KEY` bí mật trên backend; không dùng khóa mẫu trong production. Chỉ mật khẩu đã lưu bản mã hóa mới xem được. Chi tiết, rủi ro, chuyển đổi local và kiểm thử ở mục 34 của [báo cáo](../README.md). Mật khẩu cũ không có bản khớp cần đặt lại một lần; để trống ô Mật khẩu mới không làm đổi mật khẩu.
