# DistriFlow

Quy tắc lưu kho mới: cấp 5 → tầng 1–2 / 500 Thùng, cấp 4 → tầng 3–4 / 600,
cấp 3 → tầng 5–6 / 700, cấp 2 → tầng 7–8 / 800, cấp 1 → tầng 9–10 / 900.
Khai báo cấp tại Quan hệ cung ứng theo SKU. SKU cũ chưa phân cấp cần chọn cấp trước
khi xác nhận nhập mới; hệ thống chia số lượng vào nhiều vị trí trống đúng tầng và
không tăng tồn nếu thiếu chỗ. Xem [mục 22 báo cáo](../README.md#22-phân-cấp-sản-phẩm-và-tự-xếp-đúng-tầng-đúng-sức-chứa).

Báo cáo, sơ đồ hệ thống và ma trận access: [README ở thư mục gốc](../README.md).

- API: `backend/start.ps1` → http://127.0.0.1:8000/docs
- Frontend: `frontend/start.ps1` → http://127.0.0.1:5173/login
- PostgreSQL: `docker compose --env-file infra/.env -f infra/compose.yaml up -d db`, cổng localhost:55432.
- Tài khoản local: `backend/accounts.local.json`; database mới chỉ chuyển tài khoản/hash hiện có, không chuyển demo.
- Startup migrate bằng Alembic, không seed dữ liệu nghiệp vụ. Khai báo kho thật tại Thiết lập kho (`/admin/warehouses`), rồi dùng nút Gán phạm vi ở Tài khoản & đối tác. Danh mục & vị trí chỉ gồm Sản phẩm và Vị trí kho.
- OpenAPI: `contracts/openapi.json`, sinh từ FastAPI.
- Cổng giao diện: `/admin` (vận hành), `/supplier` (nhà cung cấp), `/retailer` (nhà bán lẻ); đăng nhập chung và tự chuyển đúng role. [Cấu trúc cổng](frontend/src/portals/README.md).
- Backend dùng chung, ghép module tại `backend/app/api/router.py`; không tách API/database theo role. Shipper có Android riêng và web dự phòng `/shipper/tasks`.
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
Hệ thống phân bổ mỗi dòng SKU vào một vị trí trống đúng kho và hiển thị mã đã xếp;
thiếu chỗ thì không ghi nhập một phần. Phải khai báo/khởi tạo vị trí trước. Quy tắc,
kiểm thử và giới hạn sức chứa ở mục 21 báo cáo gốc.
