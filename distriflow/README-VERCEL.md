# DistriFlow — gói test trên Vercel

Gói nguồn cho Vercel Services: Vue/Vite + FastAPI cùng một domain, dùng PostgreSQL online riêng. Giải nén ZIP trước khi triển khai; không upload ZIP như một trang HTML tĩnh.

## 1. Chuẩn bị database test

Tạo **database PostgreSQL online mới**. Lấy connection string riêng tư, có TLS theo hướng dẫn nhà cung cấp. `localhost`, cổng Docker 55432 và file database trên máy bạn không truy cập được từ Vercel.

Trên máy quản trị, vào thư mục `backend`, cài Python **3.12** và chạy:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Copy `backend/.env.vercel.example` thành `backend/.env` **trên máy riêng**. Điền DATABASE_URL của database test mới; tuyệt đối không gửi file `.env` cho người khác hoặc đưa lên Git. Dạng URL dùng được:

```text
postgresql+psycopg://USER:PASSWORD@HOST:5432/TEST_DATABASE?sslmode=require
```

Nếu tên/mật khẩu chứa ký tự đặc biệt, dùng URL đã được provider encode, không tự nối chuỗi. Migrate và tạo tài khoản đầu tiên:

```powershell
python -m app.setup.migrate
python -m app.setup.cloud_bootstrap --confirm-empty-database --username admin-test --warehouse-name "Kho kiểm thử"
```

Lệnh thứ hai yêu cầu nhập mật khẩu mới 12–128 ký tự, nhập kín hai lần; không có mật khẩu mặc định. Chỉ tạo một admin, một kho và tổ chức sở hữu kho. **Từ chối nếu database đã có dữ liệu**, không sửa/xóa dữ liệu cũ. Không có hàng/phiếu/QR mẫu được chèn tự động.

Nếu bạn chủ động dùng database test đã chuẩn bị từ trước, bỏ lệnh bootstrap; sao lưu và kiểm tra migration riêng trước khi nâng cấp. Không dùng database đang vận hành để chia sẻ test.

## 2. Tạo project Vercel

1. Đưa **nội dung thư mục `DistriFlow-Vercel` đã giải nén** vào một Git repository riêng tư, hoặc mở terminal ngay thư mục này để dùng Vercel CLI.
2. Import repository vào Vercel. Root Directory phải là thư mục chứa `vercel.json`, **không chọn riêng frontend hoặc backend**. Cấu hình dùng `services`, với `frontend/` và `backend/` là hai service của cùng project.
3. Trong Settings → Environment Variables, đặt cho **Preview và Production của project test** (lần triển khai đầu có thể được Vercel gắn nhãn Production, nhưng vẫn phải dùng database test riêng):

| Biến server | Giá trị |
| --- | --- |
| `DATABASE_URL` | Connection string database test online; không đặt tiền tố VITE_ |
| `COOKIE_SECURE` | `true` |
| `REALTIME_ALLOWED_ORIGINS` | Để trống với domain Vercel tự cấp; domain deployment/production/branch từ Vercel được thêm chính xác. Với custom domain, nhập origin HTTPS đầy đủ, nhiều origin cách bằng dấu phẩy, không wildcard |
| `CENTRAL_WAREHOUSE_ID` | Để trống khi chỉ có một kho |
| `ACCOUNT_PASSWORD_KEY` | Không bắt buộc. Chỉ cần nếu muốn dùng tính năng xem lại mật khẩu tài khoản; tạo khóa mới riêng cho test, không sao chép khóa local |

Không đặt `VITE_API_URL` sang domain khác. Frontend mặc định gọi `/api/v1`, cookie/CSRF/ảnh đại diện và WebSocket sử dụng cùng origin. Không đưa DATABASE_URL hoặc khóa mã hóa vào bất kỳ biến `VITE_*` nào.

4. Deploy. Nếu dùng CLI, từ thư mục chứa `vercel.json`:

```powershell
npx vercel@latest
```

Lệnh yêu cầu bạn đăng nhập/chọn project trên tài khoản của bạn; không có token Vercel trong gói. Cần CLI hỗ trợ Vercel Services hiện hành. Khi dùng domain riêng, cập nhật origin rồi redeploy. Nếu Vercel đang bảo vệ deployment bằng đăng nhập, cấp quyền hoặc tạo link chia sẻ theo cài đặt Vercel của bạn; đừng tắt bảo vệ ngoài ý muốn.

## 3. Kiểm tra và gửi bạn bè

- Mở `https://TEN-PROJECT.vercel.app/health/ready`: cần trả `status=ok`, `database=postgresql`.
- Mở `/login`, đăng nhập tài khoản vừa tạo. Dùng trang Tài khoản & đối tác tạo tài khoản **test riêng** cho supplier/retailer/shipper rồi gửi thông tin cho từng người qua kênh riêng. Không gửi tài khoản admin thật hoặc file tài khoản local.
- Tạo quan hệ cung ứng/SKU ở admin; supplier gửi phiếu nhập; kiểm tra tiến trình mobile quét, kiểm nhận và tự xếp vị trí; đại lý gửi phiếu xuất; thử phân bổ và bàn giao đúng quy trình. Gói không tự bỏ qua quét hoặc tự tăng tồn.
- Tải lại các đường dẫn sâu như `/admin/inbounds` phải vẫn mở được (SPA fallback).
- Kiểm tra ảnh đại diện, thông báo và cập nhật giữa hai trình duyệt. WebSocket/SSE có thể ngắt theo giới hạn thời lượng Function; client đã có reconnect/resync. Nền tảng/gói dịch vụ và kết nối PostgreSQL thực tế vẫn cần kiểm tra trên cloud.
- Camera web cần quyền camera và HTTPS. Android/APK không nằm trong ZIP; muốn app Android gọi cloud phải cấu hình/build URL API HTTPS riêng, không dùng địa chỉ localhost của điện thoại.

Bạn bè chỉ cần **link website đã deploy và tài khoản test**. Không cần gửi toàn bộ mã nguồn nếu họ chỉ test chức năng.

## Giới hạn và bảo mật

- Đây là **gói sẵn cấu hình**, không phải website đã được publish. Chưa tạo database cloud, chưa đăng nhập hoặc deploy lên Vercel thay bạn. Không có cách biến file cấu hình thành database online tự động khi chưa có tài khoản/kết nối.
- Không kèm `.env` thật, tài khoản local, token, backup database, ảnh đại diện người dùng, log, Git, node_modules, bộ công cụ cục bộ hoặc APK. `MANIFEST.sha256` kiểm tra nội dung nguồn được đóng gói; không chứa credential.
- Vercel dùng Python 3.12, Node 22 và pnpm 9.15.4 theo project. Không chạy migration/seed trong build hoặc trong request: tránh nhiều instance tự thay dữ liệu.
- Database và Vercel có thể phát sinh phí hoặc bị giới hạn; kiểm tra hạn mức tài khoản trước khi chia sẻ rộng. Dùng ít tài khoản test đồng thời và database connection pooler nếu provider yêu cầu; không công khai link rộng rãi khi chưa đánh giá bảo mật/tải.
- Nguồn tham khảo đã đối chiếu ngày 25/12/2026: [Services](https://vercel.com/docs/services), [cấu hình Services](https://vercel.com/docs/services/config-reference), [FastAPI](https://vercel.com/docs/frameworks/backend/fastapi), [WebSocket/giới hạn reconnect](https://vercel.com/docs/functions/websockets).
