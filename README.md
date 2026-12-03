# DistriFlow — báo cáo triển khai PostgreSQL

Mã nguồn: [distriflow](./distriflow). Báo cáo nằm ngoài folder code. Cập nhật ngày 02/12/2026.

**Trạng thái mới:** theo yêu cầu sau đó của người dùng, database sử dụng đã được bổ sung
bộ dữ liệu mẫu có đánh dấu `MAU-*` để thử đại lý (mục 24). Các ảnh chụp số đếm và mô tả
database trống bên dưới là lịch sử; không coi hàng mẫu là tồn hoặc nguồn cung thực tế.

**Mô hình hiện tại theo xác nhận mới của người dùng:** nhà cung cấp cấp hàng cho kho
admin sở hữu; kho phân phối cho nhiều đại lý. Danh mục được khai báo từ phần hàng
cung ứng, không yêu cầu tạo sản phẩm cho đại lý trước. Xem **mục 18** cho thiết kế
mới; các mục trước mô tả lịch sử triển khai/luồng legacy và được thay thế khi có khác biệt.

## 1. Trạng thái thực tế và nguồn dữ liệu

Theo lựa chọn của bạn: **PostgreSQL trống để tự nhập dữ liệu qua giao diện**, không chuyển dữ liệu demo và không dựng số liệu kinh doanh.

- PostgreSQL đã chạy bằng container riêng, chỉ bind localhost cổng **55432**.
- Phiên bản quan sát: **PostgreSQL 16.15**, schema Alembic **20261128_06**.
- Chỉ chuyển **5 tài khoản và password hash hiện có** từ SQLite, giữ mật khẩu bạn đã cập nhật. Không chuyển session hoặc phạm vi kho/đối tác demo.
- Ảnh chụp kiểm tra 28/11/2026: 5 tài khoản, 1 tổ chức đối tác, 1 membership; kho,
  SKU, vị trí, cung ứng, tồn, nhập, xuất, nhiệm vụ, kiện và biên nhận vẫn **0 bản ghi**.
  Không tạo dữ liệu kinh doanh để minh họa; xem timestamp và số đếm đầy đủ bên dưới.
- SQLite cũ và các backup vẫn giữ nguyên; chưa xóa hoặc sửa dữ liệu nghiệp vụ cũ.
- Dashboard đọc database; không có dữ liệu thì hiển thị 0/trống. KPI là toàn bộ phiếu trong kho; biểu đồ là 30 ngày gần nhất. Giao diện ghi rõ nguồn database và thời điểm tải.

Bằng chứng số lượng từng bảng: [database-status.json](./docs/database-status.json). Đây là ảnh chụp trạng thái có timestamp, không phải dữ liệu live sau khi bạn bắt đầu nhập. Đọc lại bất kỳ lúc nào:

~~~powershell
cd distriflow/backend
python -m app.setup.status
~~~

**Chưa có dữ liệu nghiệp vụ thật được cung cấp.** Không gọi dữ liệu test/demo là dữ liệu thật.
Fixture kiểm thử vẫn ở database riêng. Riêng bộ mẫu có chủ ý ở mục 24 đã được người dùng
cho phép đưa vào database sử dụng để chọn hàng và thử yêu cầu xuất.

## 2. Những gì đã sửa

- Chuyển cấu hình runtime sang PostgreSQL qua psycopg; bỏ fallback tự động về SQLite.
- Thêm Alembic với revision DDL cố định; startup chỉ nâng schema, không tự seed.
- Thêm foreign key thật cho chủ hàng/SKU/kho của inventory_balances.
- Tách seed demo thành app/demo_seed.py, chỉ cho phép chạy khi chỉ định SQLite và xác nhận demo. app/seed.py nay chỉ tương thích lệnh cũ bằng cách migrate schema, không chèn dữ liệu.
- Thêm bootstrap chỉ chuyển tài khoản/hash; từ chối target đã có dữ liệu, không copy chứng từ/tồn.
- Thêm khai báo kho đầu tiên trên giao diện và quản lý phạm vi tài khoản/membership, để bạn tự cấu hình từ database trống.
- Tách frontend admin thành dashboard, dispatch, handover; admin chỉ giữ layout.
- Tách schema khỏi router của auth/catalog/inventory; tách session service, tồn kho service, dashboard và audit thành file riêng.
- Giữ luồng nhập → giữ hàng → soạn/đóng kiện → shipper → xác nhận kho; xuất tồn theo số lượng SKU, không theo số kiện.
- Giữ CSRF, access policy, scope, version, idempotency và audit transaction.

Hướng dẫn Sites được áp dụng ở chế độ local cho phần giao diện: giữ Vue/thiết kế hiện có, bổ sung trạng thái trống và kiểm thử responsive. Không publish lên hosting ngoài.

## 3. Cách chạy

Docker Desktop cần đang chạy. Từ thư mục gốc:

~~~powershell
# Bật PostgreSQL riêng của dự án
docker compose --env-file distriflow/infra/.env -f distriflow/infra/compose.yaml up -d db

# Terminal backend: migrate rồi chạy, KHÔNG seed demo
.\distriflow\backend\start.ps1

# Terminal frontend
.\distriflow\frontend\start.ps1
~~~

- Giao diện: http://127.0.0.1:5173/login
- API: http://127.0.0.1:8000/docs
- Liveness: http://127.0.0.1:8000/health
- Database readiness: http://127.0.0.1:8000/health/ready
- Không chạy thêm tiến trình cùng cổng nếu đã có ứng dụng đang chạy.

### Cấu hình

- backend/.env chứa DATABASE_URL tới PostgreSQL localhost:55432 và COOKIE_SECURE.
- infra/.env chứa mật khẩu PostgreSQL riêng; cả hai file đã loại khỏi Git.
- Ví dụ cấu hình: [backend/.env.example](./distriflow/backend/.env.example), [infra/.env.example](./distriflow/infra/.env.example).
- Biến môi trường shell có độ ưu tiên cao hơn .env. Không chia sẻ URL có mật khẩu.
- Dùng COOKIE_SECURE=true khi có HTTPS.
- Tài khoản local: [accounts.local.json](./distriflow/backend/accounts.local.json), không đưa vào Git.

Sửa password trong JSON **không tự đổi password hash trong PostgreSQL**. Đổi mật khẩu tương tác:

~~~powershell
cd distriflow/backend
python -m app.manage password admin
~~~

Lệnh thu hồi session cũ; không tự sửa file JSON. Các mật khẩu bạn đã yêu cầu đồng bộ trước đó được giữ khi chuyển tài khoản.

### Cài máy mới

Python 3.12+, Node 22/pnpm 9, Docker Desktop:

~~~powershell
cd distriflow/backend
python -m pip install -r requirements.txt
# Cấu hình backend/.env, infra/.env và bật PostgreSQL trước
python -m app.setup.migrate
cd ../frontend
corepack pnpm install --frozen-lockfile
~~~

Bootstrap tài khoản chỉ cần khi tạo database mới có sẵn SQLite nguồn và chủ đích giữ tài khoản:

~~~powershell
cd distriflow/backend
python -m app.setup.bootstrap --accounts-from-sqlite distriflow.db
~~~

**Không chạy lại bootstrap trên database đang dùng.** Nó từ chối nếu target đã có bất kỳ record nào; không xóa hoặc ghi đè để ép nhập.

## 4. Nhập dữ liệu thật lần đầu

1. Đăng nhập admin, vào **Danh mục & vị trí → Kho**, nhập tên kho thực tế. Tài khoản admin được gán kho vừa khai báo; chưa hỗ trợ admin tạo thêm nhiều kho ngoài scope.
2. Vào **Đối tác**, nhập supplier và chủ hàng/retailer thật.
3. Trong Danh mục, nhập **SKU + tên hàng + đơn vị cơ sở**, **vị trí kho**, **quan hệ supplier/chủ hàng/SKU**.
4. Vào **Tài khoản & phạm vi**, gán kho cho dispatch/shipper; gán kho và đúng tổ chức cho supplier/retailer. Tài khoản được thay đổi cần đăng nhập lại.
5. Supplier hoặc admin tạo yêu cầu nhập; admin duyệt, kiểm nhận hàng tốt/cách ly và xác nhận vị trí cất. Chỉ bước cất hàng mới tăng tồn.
6. Retailer hoặc admin tạo yêu cầu xuất; admin duyệt giữ hàng, soạn và đóng kiện.
7. Điều phối gán shipper nếu chọn DistriFlow. Shipper nhận, báo đến kho, đối chiếu đủ mã và xác nhận.
8. Admin xác nhận tại kho: xuất đúng lượng SKU và tạo một biên nhận trong cùng transaction.

Không có nút tự sinh tồn đầu kỳ giả. Nếu cần tồn đầu kỳ, cần chứng từ nhập phản ánh số lượng kiểm đếm thật. Hiện không có import Excel/CSV tự động.

## 5. Cấu trúc file theo module

~~~text
Class/
  README.md
  docs/
    database-status.json             Bằng chứng metadata/số lượng thực tế
    screenshots/
  distriflow/
    backend/
      app/
        main.py                      Bootstrap API, routers, error/health
        models.py                    Registry SQLAlchemy
        core/
          config.py                  .env và cấu hình
          database.py                Engine/session, pool pre-ping
          commands.py                Transaction, replay và audit
          schemas.py                 Version và dòng hàng dùng chung
        setup/
          migrate.py                 Alembic upgrade
          bootstrap.py               Chuyển account hash, không nghiệp vụ
          status.py                  Đọc metadata/số lượng, không secrets
          schema_report.py           Đọc schema PostgreSQL vật lý
          schema_render.py           Sinh từ điển/ERD từ metadata
        modules/
          auth/
            models.py access.py schemas.py service.py router.py scopes.py
          catalog/
            models.py schemas.py service.py router.py
          inbound/
            models.py schemas.py service.py router.py
          outbound/
            models.py schemas.py service.py router.py
          inventory/
            models.py schemas.py service.py router.py
          dispatch/
            models.py schemas.py projections.py service.py commands.py router.py
          handover/
            models.py schemas.py service.py router.py
          platform/
            dashboard.py audit.py router.py
        manage.py                    Đổi mật khẩu tương tác
        seed.py                      Migrate-only, không chèn demo
        demo_seed.py                 Demo SQLite có chốt xác nhận
      migrations/
        env.py script.py.mako
        versions/20261123_01_initial_schema.py
      alembic.ini
      tests/
        test_access.py test_workflow.py test_onboarding.py
        run_postgres.py              Database kiểm thử riêng
        test_schema_report.py        Kiểm tra ERD/từ điển không bịa FK
        serve_e2e.py                 API E2E với SQLite cô lập
      start.ps1 requirements.txt
    frontend/src/
      app/access.ts                  Session và can(permission)
      router/index.ts                Guard tất cả matched routes
      features/
        admin/AdminLayout.vue        Shell quản trị
        dashboard/                   DashboardPage, FlowChart
        dispatch/                    Điều phối
        handover/                    List, detail, TaskTable, useOperations
        auth/                        Login, forbidden
        accounts/                    Gán kho và tổ chức tài khoản
        catalog/                     Danh mục, kho và đối tác
        inbound/ outbound/           Chứng từ nhập/xuất
        inventory/                   Tồn và lịch sử
        shipper/                    Giao diện shipper web dự phòng
      portals/                       Routes riêng operations/supplier/retailer/shipper
      shared/layouts/                Shell dùng chung cho layout supplier/retailer
      shared/api/                    HTTP/CSRF/idempotency
      shared/components/             Form/bảng/trạng thái
      shared/types/                  DTO
    contracts/
      openapi.json
      schema.postgresql.sql          SQL sinh từ revision Alembic
    infra/
      compose.yaml .env.example
~~~

### Kiến trúc hệ thống

~~~mermaid
flowchart TB
    U[Admin / Điều phối / Supplier / Retailer / Shipper] --> FE[Vue 3 / TypeScript]
    FE --> RG[Route guard / access]
    FE --> HTTP[HTTP / cookie / CSRF / command key]
    HTTP -->|/api/v1| API[FastAPI routers + schemas]
    API --> AUTH[Auth / quyền / kho / membership]
    AUTH --> CAT[Catalog]
    AUTH --> IN[Inbound]
    AUTH --> OUT[Outbound]
    AUTH --> DIS[Dispatch]
    AUTH --> HAN[Handover]
    AUTH --> PL[Dashboard / Audit]
    OUT --> DIS
    IN --> INV[Inventory service]
    OUT --> INV
    HAN --> INV
    CAT --> CMD[Transaction / replay / audit]
    IN --> CMD
    OUT --> CMD
    DIS --> CMD
    HAN --> CMD
    CMD --> PG[(PostgreSQL 16 / dữ liệu sử dụng)]
    INV --> PG
    PL --> PG
    MIG[Alembic / frozen revisions] -->|DDL| PG
    TEST[API tests] --> TPG[(distriflow_module_tests)]
    E2E[Browser workflow fixtures] --> TS[(SQLite E2E riêng)]
~~~

Test không dùng database nghiệp vụ để ghi chứng từ. Kiểm thử live PostgreSQL chỉ đăng nhập, đọc trạng thái trống rồi logout.

## 6. Các bảng PostgreSQL và ERD đã đối chiếu

Đối chiếu trực tiếp ngày **28/11/2026** trên schema `public`: **30 bảng vật lý**, **155 cột**, **41 FOREIGN KEY**. Trong đó có 29 bảng ứng dụng (bao gồm bảng hạ tầng/legacy) và 1 bảng `alembic_version`. Migration `20261128_06` đang ở `head`; Alembic check không phát hiện lệch model/schema. Không chèn dữ liệu mẫu khi kiểm tra.

Nguồn kiểm chứng: [metadata database-schema.json](./docs/database-schema.json), [DDL đang tồn tại trong PostgreSQL](./distriflow/contracts/schema.postgresql.live.sql), [migration SQL để khởi tạo](./distriflow/contracts/schema.postgresql.sql). Toàn bộ cột và ràng buộc được mô tả ở **mục 11** cuối báo cáo.

### Cách đọc sơ đồ

- PK: khóa chính; FK: khóa ngoại; UK: UNIQUE một cột. Các khóa ghép được ghi riêng trong từ điển dữ liệu, không hiểu nhầm từng cột là duy nhất.
- Mũi tên đi từ bảng được tham chiếu tới bảng chứa FK, nhãn `1 : 0..N` hoặc `1 : 0..1` theo ràng buộc vật lý. Chưa có record con không có nghĩa database sai.
- Bảng xanh thuộc nhóm đang xem; bảng xám là bảng tham chiếu được rút gọn PK/UK để nối giữa các nhóm. Cùng tên bảng ở các ảnh là cùng một bảng trong database.
- SVG là vector: bấm ảnh hoặc mở liên kết ảnh để phóng to, không mất nét. Không cần plugin Mermaid để xem ảnh.
- Mã [Mermaid ERD đầy đủ](./distriflow/contracts/database.erd.mmd) dùng ký pháp theo [tài liệu Mermaid](https://mermaid.js.org/syntax/entityRelationshipDiagram.html). Ảnh được render tại máy bằng Graphviz/WASM, không gửi schema lên dịch vụ ngoài.

### Tài khoản và danh mục

[![ERD Tài khoản và danh mục](./docs/diagrams/erd-catalog.svg)](./docs/diagrams/erd-catalog.svg)

| Bảng có thật trong PostgreSQL | Mục đích | Khóa chính |
| --- | --- | --- |
| `users` | Tài khoản, hash mật khẩu, vai trò và phạm vi kho. | `id` |
| `access_sessions` | Phiên đăng nhập và CSRF. | `token_hash` |
| `organizations` | Tổ chức supplier/retailer. | `id` |
| `partner_memberships` | Tài khoản thuộc tổ chức nào. | `user_id, organization_id` |
| `warehouses` | Kho. | `id` |
| `storage_locations` | Vị trí lưu hàng. | `id` |
| `skus` | Danh mục mã hàng và đơn vị cơ sở. | `id` |
| `supply_relationships` | SKU được supplier cung cấp cho chủ hàng. | `id` |

### Nhập kho và số dư

[![ERD Nhập kho và số dư](./docs/diagrams/erd-inbound.svg)](./docs/diagrams/erd-inbound.svg)

| Bảng có thật trong PostgreSQL | Mục đích | Khóa chính |
| --- | --- | --- |
| `inbound_requests` | Phiếu yêu cầu nhập. | `id` |
| `inbound_lines` | Dòng hàng và số lượng kiểm nhận. | `id` |
| `inbound_postings` | Bút toán tăng tồn. | `id` |
| `inventory_balances` | Số dư tồn, lượng giữ, không khả dụng. | `id` |
| `balance_locations` | Vị trí của dòng số dư. | `balance_id` |

### Xuất kho và đóng kiện

[![ERD Xuất kho và đóng kiện](./docs/diagrams/erd-outbound.svg)](./docs/diagrams/erd-outbound.svg)

| Bảng có thật trong PostgreSQL | Mục đích | Khóa chính |
| --- | --- | --- |
| `outbound_requests` | Phiếu yêu cầu xuất. | `id` |
| `outbound_lines` | Dòng hàng xuất. | `id` |
| `outbound_allocations` | Phân bổ giữ hàng. | `id` |
| `outbound_tasks` | Nối phiếu xuất với nhiệm vụ. | `request_id` |
| `packages` | Kiện hàng. | `id` |
| `package_items` | Nội dung/số lượng hàng trong kiện. | `id` |

### Bàn giao và ghi xuất

[![ERD Bàn giao và ghi xuất](./docs/diagrams/erd-handover.svg)](./docs/diagrams/erd-handover.svg)

| Bảng có thật trong PostgreSQL | Mục đích | Khóa chính |
| --- | --- | --- |
| `pickup_tasks` | Nhiệm vụ giao nhận. | `id` |
| `stock_reservations` | Reservation theo nhiệm vụ. | `id` |
| `inventory_postings` | Bút toán xuất tồn. | `id` |
| `package_scans` | Đối chiếu mã kiện. | `id` |
| `handover_confirmations` | Xác nhận shipper/kho cùng version. | `id` |
| `handover_receipts` | Biên nhận bàn giao. | `id` |

### Hạ tầng và legacy

[![ERD Hạ tầng và legacy](./docs/diagrams/erd-infrastructure.svg)](./docs/diagrams/erd-infrastructure.svg)

| Bảng có thật trong PostgreSQL | Mục đích | Khóa chính |
| --- | --- | --- |
| `audit_logs` | Nhật ký trước/sau thao tác. | `id` |
| `command_receipts` | Chống lặp lệnh và replay kết quả. | `id` |
| `stock_movements` | Lịch sử tồn legacy. | `id` |
| `idempotency_requests` | Chống lặp legacy. | `id` |
| `alembic_version` | Phiên bản schema. | `version_num` |

### ERD tổng thể và giới hạn được ghi đúng thực tế

[Mở ERD toàn bộ 30 bảng](./docs/diagrams/erd-full.svg). Các file [DOT](./docs/diagrams/erd-full.dot) và [Mermaid](./distriflow/contracts/database.erd.mmd) có thể chỉnh sửa/tái xuất.

`users.warehouse_scope`, `pickup_tasks.warehouse_name`, `pickup_tasks.shipper_id`, `outbound_requests.shipper_id` và các actor/object ID dạng chuỗi **chưa có FK vật lý** nếu không được liệt kê trong metadata. ERD không tự nối chúng như đã có ràng buộc. `status`, `kind`, `side` là cột chuỗi, không phải PostgreSQL ENUM. Hai bảng legacy được giữ lại, không xóa lịch sử.

`inventory_balances` có CHECK không âm và đủ lượng giữ; reservation phải dương. Biên nhận duy nhất theo nhiệm vụ, ghi xuất duy nhất theo reservation và nhập duy nhất theo dòng nhập. Mục 11 liệt kê chính xác CHECK/UNIQUE/FK/index thực tế, không suy diễn thêm ràng buộc chưa triển khai.

## 7. Class và luồng transaction

~~~mermaid
classDiagram
    class InboundRequest {
        status: string
        version: int
    }
    class OutboundRequest {
        status: string
        version: int
        shipper_mode: string
    }
    class PickupTask {
        shipper_id: string
        status: string
        version: int
    }
    class InventoryBalance {
        on_hand: int
        reserved: int
        unavailable: int
    }
    class StockReservation {
        quantity: int
        state: string
    }
    class Receipt {
        number: string
        issued_at: datetime
    }
    class InboundService {
        <<module>>
        create()
        review()
        receive()
        putaway()
    }
    class OutboundService {
        <<module>>
        create()
        approve()
        pick()
        pack()
        cancel()
    }
    class HandoverService {
        <<module>>
        scan()
        shipper_confirm()
        warehouse_confirm()
    }
    class InventoryService {
        <<module>>
        issue_reserved_stock()
        hold_stock()
    }
    class Commands {
        <<module>>
        execute()
    }
    InboundService ..> InboundRequest
    InboundService ..> InventoryBalance
    OutboundService ..> OutboundRequest
    OutboundService ..> PickupTask
    OutboundService ..> StockReservation
    PickupTask "1" --> "*" StockReservation
    StockReservation "*" --> "1" InventoryBalance
    HandoverService ..> PickupTask
    HandoverService ..> InventoryService
    HandoverService ..> Receipt
    Commands ..> InboundService
    Commands ..> OutboundService
    Commands ..> HandoverService
~~~

Model là lớp SQLAlchemy thật. Hộp stereotype module biểu diễn file service viết bằng hàm, không phải class Python giả.

~~~mermaid
sequenceDiagram
    actor Kho
    participant Router
    participant Commands
    participant Handover
    participant Inventory
    participant PG as PostgreSQL
    Kho->>Router: Xác nhận kho + version + key + CSRF
    Router->>PG: Kiểm tra quyền và task trong kho
    Router->>Commands: execute
    Commands->>PG: Tìm command receipt actor/key
    alt Cùng lệnh đã hoàn tất
        PG-->>Commands: Response đã lưu
    else Lệnh mới
        Commands->>Handover: warehouse_confirm
        Handover->>PG: Kiểm tra version và xác nhận shipper
        Handover->>Inventory: issue_reserved_stock
        Inventory->>PG: Khóa reservation/số dư; UPDATE có điều kiện
        Handover->>PG: Xác nhận kho + biên nhận + trạng thái
        Commands->>PG: Audit + command receipt + COMMIT
        Note over Commands,PG: Lỗi bất kỳ: ROLLBACK, không xuất một phần
    end
    Commands-->>Kho: Kết quả
~~~

## 8. Chức năng và phân quyền

| Module | Chức năng | Người dùng/phạm vi |
| --- | --- | --- |
| Auth | Login/logout, cookie HttpOnly, CSRF, hồ sơ access | User active, session còn hạn |
| Tài khoản | Gán kho và đúng tổ chức, thu hồi phiên tài khoản đổi scope | Admin; chỉ tài khoản chưa gán hoặc cùng kho |
| Catalog | Tạo/xem kho đầu tiên, đối tác, SKU, vị trí, cung ứng | Admin tạo; đối tác đọc phần liên quan |
| Inbound | Gửi, duyệt/từ chối, kiểm nhận tốt/cách ly, cất tăng tồn | Supplier của mình; admin trong kho |
| Outbound | Gửi, duyệt giữ hàng, soạn, đóng kiện, hủy trước packing | Retailer của mình; admin xử lý |
| Inventory | Số dư theo owner/SKU/vị trí, lịch sử, khóa/mở lượng hàng | Admin quản lý; retailer chỉ tồn của mình |
| Dispatch | Phân công shipper cùng kho, nhận và báo đến kho | Dispatch/admin; shipper đúng nhiệm vụ |
| Handover | Quét đủ kiện, xác nhận hai bên, ghi xuất, biên nhận JSON/in chi tiết | Shipper được phân và admin kho |
| Platform | Dashboard 30 ngày, audit API | Admin/dispatch xem dashboard; admin xem audit |

Nguồn quyền: auth/access.py. Frontend dùng can(permission), router kiểm tra mọi matched route; backend kiểm tra độc lập. Sai quyền/phạm vi trả 403/404; version cũ/sai bước/xung đột trả 409.

Luồng trạng thái: nhập submitted → approved → received → stocked; từ chối từ submitted. Xuất submitted → approved → picked → packed → handed_over; chỉ hủy ở submitted/approved và giải phóng phần đã giữ. Task ready_for_handover → pending_confirmations → handed_over.

API đầy đủ: [openapi.json](./distriflow/contracts/openapi.json). POST nghiệp vụ cần Idempotency-Key và CSRF; chuyển bước cần version. Account scope là cấu hình quản trị, chưa dùng version riêng.

## 9. Kiểm chứng và bảo trì schema

Kiểm chứng bổ sung ngày **26/11/2026**: bộ kiểm thử PostgreSQL đạt **20/20** (17 kiểm thử nghiệp vụ và 3 kiểm thử ERD/từ điển dữ liệu); bộ nhanh cũng đạt **20/20**. Các SVG đã được kiểm tra XML và đối chiếu: ERD tổng thể có đúng **30 nút bảng, 40 đường FK**. Đây không phải kết quả kiểm thử tải cao.

Đã kiểm tra đợt này:

- 17 backend tests đạt trên **PostgreSQL thật** trong database distriflow_module_tests, schema cô lập từng test rồi dọn.
- 17 backend tests nhanh đạt trên SQLite in-memory, không phải bằng chứng thay thế PostgreSQL.
- 3 E2E module đạt: danh mục lưu reload, khởi tạo kho/gán scope, full nhập → xuất → bàn giao.
- 6 E2E live/giao diện đạt: xác nhận PostgreSQL trống, desktop/mobile và tab shipper.
- TypeScript/Vite build đạt; Alembic check không có khác biệt model/schema.
- Có cảnh báo deprecation thư viện/UTC legacy, không phải lỗi test. Chưa kiểm thử tải cao hoặc production.

~~~powershell
cd distriflow/backend
python -m alembic current
python -m alembic check
python -m pytest -q
python -m tests.run_postgres
cd ../frontend
corepack pnpm run build
corepack pnpm run test:modules
corepack pnpm run test:e2e
~~~

Trước lần chạy PostgreSQL tests đầu tiên, tạo database kiểm thử riêng:

~~~powershell
docker compose --env-file distriflow/infra/.env -f distriflow/infra/compose.yaml exec -T db createdb -U distriflow distriflow_module_tests
~~~

Không chạy test ghi nghiệp vụ trên database sử dụng. Test postgres-empty chỉ phù hợp **trước khi nhập dữ liệu thật**; sau đó chạy bộ responsive riêng bằng Playwright reference-layout.spec.ts. Các ảnh trong screenshots/modules là fixture kiểm thử, không phải số liệu vận hành.

Alembic quản lý revision và nâng schema bằng upgrade head theo [tài liệu chính thức](https://alembic.sqlalchemy.org/en/latest/tutorial.html). Container dùng volume bền vững và healthcheck theo [PostgreSQL Official Image](https://hub.docker.com/_/postgres). Không dùng docker compose down -v hoặc downgrade trên dữ liệu thật khi chưa có backup/được phê duyệt.

## 10. Giới hạn còn lại

- Một role/một kho theo tên cho mỗi user; chưa nhiều-kho. Đã thêm/sửa/xóa mềm shipper, nhà cung cấp, đại lý; chưa đổi role hoặc CRUD admin/điều phối qua UI.
- Danh mục chủ yếu tạo/xem; chưa sửa/xóa/nhập Excel hàng loạt.
- Lượng hàng nguyên theo đơn vị cơ sở, chưa số lẻ/quy đổi/lot/serial/hạn dùng.
- Đóng kiện tự chia lượng nguyên, chưa packing tương tác; biên nhận JSON và in trình duyệt, chưa PDF/ký số.
- Chưa chuyển kho, hoàn/đảo sau đóng gói/bàn giao, kiểm kê, báo cáo chuyên sâu, cấu hình nghiệp vụ hoặc tích hợp hãng vận chuyển.
- Cần rate limit login, giám sát, backup/restore theo lịch, HTTPS và tải đồng thời quy mô lớn trước production.
- Docker DB đã kiểm chứng; profile full api/web có sẵn nhưng chưa được kiểm chứng triển khai toàn bộ bằng container.

## 11. Từ điển dữ liệu PostgreSQL thực tế

Sinh từ metadata schema public tại thời điểm kiểm tra. PK nhiều cột là khóa ghép; UNIQUE nhiều cột là duy nhất theo tổ hợp, không phải từng cột riêng. NULL là khả năng lưu NULL trong PostgreSQL.

DEFAULT dưới đây là DEFAULT ở database, không phải giá trị mặc định của Python/ORM. Dấu — nghĩa là PostgreSQL chưa khai báo DEFAULT; ứng dụng cần truyền hoặc tự gán giá trị.

### `access_sessions`

Phiên đăng nhập, CSRF token và hạn sử dụng.

| Cột | Kiểu PostgreSQL | NULL | Khóa | DEFAULT tại DB |
| --- | --- | --- | --- | --- |
| `token_hash` | `VARCHAR` | Không | PK | — |
| `user_id` | `VARCHAR` | Không | FK | — |
| `csrf_token` | `VARCHAR` | Không | — | — |
| `expires_at` | `TIMESTAMP` | Không | — | — |

Ràng buộc đã kiểm tra:

- PRIMARY KEY: `token_hash`.
- FOREIGN KEY `user_id` → `users(id)`.
- INDEX `ix_access_sessions_user_id`: `user_id`.

### `alembic_version`

Phiên bản schema do Alembic quản lý.

| Cột | Kiểu PostgreSQL | NULL | Khóa | DEFAULT tại DB |
| --- | --- | --- | --- | --- |
| `version_num` | `VARCHAR(32)` | Không | PK | — |

Ràng buộc đã kiểm tra:

- PRIMARY KEY: `version_num`.

### `audit_logs`

Nhật ký thao tác và trạng thái trước/sau.

| Cột | Kiểu PostgreSQL | NULL | Khóa | DEFAULT tại DB |
| --- | --- | --- | --- | --- |
| `id` | `VARCHAR` | Không | PK | — |
| `actor_id` | `VARCHAR` | Không | — | — |
| `object_id` | `VARCHAR` | Không | — | — |
| `action` | `VARCHAR` | Không | — | — |
| `before` | `JSON` | Không | — | — |
| `after` | `JSON` | Không | — | — |
| `at` | `TIMESTAMP` | Không | — | — |

Ràng buộc đã kiểm tra:

- PRIMARY KEY: `id`.
- INDEX `ix_audit_logs_actor_id`: `actor_id`.
- INDEX `ix_audit_logs_object_id`: `object_id`.

### `balance_locations`

Vị trí lưu của một dòng số dư.

| Cột | Kiểu PostgreSQL | NULL | Khóa | DEFAULT tại DB |
| --- | --- | --- | --- | --- |
| `balance_id` | `VARCHAR` | Không | PK, FK | — |
| `location_id` | `VARCHAR` | Không | FK | — |

Ràng buộc đã kiểm tra:

- PRIMARY KEY: `balance_id`.
- FOREIGN KEY `balance_id` → `inventory_balances(id)`.
- FOREIGN KEY `location_id` → `storage_locations(id)`.

### `command_receipts`

Kết quả lệnh và fingerprint phục vụ idempotency/replay.

| Cột | Kiểu PostgreSQL | NULL | Khóa | DEFAULT tại DB |
| --- | --- | --- | --- | --- |
| `id` | `VARCHAR` | Không | PK | — |
| `actor_id` | `VARCHAR` | Không | — | — |
| `key` | `VARCHAR` | Không | — | — |
| `fingerprint` | `VARCHAR` | Không | — | — |
| `response` | `JSON` | Không | — | — |
| `at` | `TIMESTAMP` | Không | — | — |

Ràng buộc đã kiểm tra:

- PRIMARY KEY: `id`.
- UNIQUE: `actor_id, key`.
- INDEX `ix_command_receipts_actor_id`: `actor_id`.

### `handover_confirmations`

Xác nhận từng bên, người thực hiện và version bàn giao.

| Cột | Kiểu PostgreSQL | NULL | Khóa | DEFAULT tại DB |
| --- | --- | --- | --- | --- |
| `id` | `VARCHAR` | Không | PK | — |
| `task_id` | `VARCHAR` | Không | FK | — |
| `side` | `VARCHAR` | Không | — | — |
| `version` | `INTEGER` | Không | — | — |
| `actor_id` | `VARCHAR` | Không | — | — |
| `at` | `TIMESTAMP` | Không | — | — |

Ràng buộc đã kiểm tra:

- PRIMARY KEY: `id`.
- FOREIGN KEY `task_id` → `pickup_tasks(id)`.
- UNIQUE: `task_id, side, version`.

### `handover_receipts`

Biên nhận đã phát hành cho nhiệm vụ.

| Cột | Kiểu PostgreSQL | NULL | Khóa | DEFAULT tại DB |
| --- | --- | --- | --- | --- |
| `id` | `VARCHAR` | Không | PK | — |
| `task_id` | `VARCHAR` | Không | FK, UK | — |
| `number` | `VARCHAR` | Không | UK | — |
| `issued_at` | `TIMESTAMP` | Không | — | — |

Ràng buộc đã kiểm tra:

- PRIMARY KEY: `id`.
- FOREIGN KEY `task_id` → `pickup_tasks(id)`.
- UNIQUE: `number`.
- UNIQUE: `task_id`.

### `idempotency_requests`

Bảng chống lặp legacy; không dùng ghi giao dịch mới.

| Cột | Kiểu PostgreSQL | NULL | Khóa | DEFAULT tại DB |
| --- | --- | --- | --- | --- |
| `id` | `VARCHAR` | Không | PK | — |
| `actor_id` | `VARCHAR` | Không | — | — |
| `key` | `VARCHAR` | Không | — | — |
| `task_id` | `VARCHAR` | Không | — | — |
| `response_status` | `VARCHAR` | Không | — | — |

Ràng buộc đã kiểm tra:

- PRIMARY KEY: `id`.
- UNIQUE: `actor_id, key`.

### `inbound_lines`

Chi tiết hàng kế hoạch và lượng kiểm nhận tốt/cách ly.

| Cột | Kiểu PostgreSQL | NULL | Khóa | DEFAULT tại DB |
| --- | --- | --- | --- | --- |
| `id` | `VARCHAR` | Không | PK | — |
| `request_id` | `VARCHAR` | Không | FK | — |
| `sku_id` | `VARCHAR` | Không | FK | — |
| `quantity` | `INTEGER` | Không | — | — |
| `good` | `INTEGER` | Không | — | — |
| `quarantined` | `INTEGER` | Không | — | — |

Ràng buộc đã kiểm tra:

- PRIMARY KEY: `id`.
- FOREIGN KEY `request_id` → `inbound_requests(id)`.
- FOREIGN KEY `sku_id` → `skus(id)`.
- INDEX `ix_inbound_lines_request_id`: `request_id`.

### `inbound_postings`

Bút toán tăng tồn theo vị trí; một dòng nhập có thể chia nhiều số dư. UNIQUE theo cặp line_id, balance_id.

| Cột | Kiểu PostgreSQL | NULL | Khóa | DEFAULT tại DB |
| --- | --- | --- | --- | --- |
| `id` | `VARCHAR` | Không | PK | — |
| `line_id` | `VARCHAR` | Không | FK | — |
| `balance_id` | `VARCHAR` | Không | FK | — |
| `quantity` | `INTEGER` | Không | — | — |
| `quarantined` | `INTEGER` | Không | — | — |
| `at` | `TIMESTAMP` | Không | — | — |

Ràng buộc đã kiểm tra:

- PRIMARY KEY: `id`.
- FOREIGN KEY `balance_id` → `inventory_balances(id)`.
- FOREIGN KEY `line_id` → `inbound_lines(id)`.
- UNIQUE: `line_id, balance_id`.

### `inbound_requests`

Phiếu yêu cầu nhập, kho nhận, chủ hàng, supplier, trạng thái/version.

| Cột | Kiểu PostgreSQL | NULL | Khóa | DEFAULT tại DB |
| --- | --- | --- | --- | --- |
| `id` | `VARCHAR` | Không | PK | — |
| `code` | `VARCHAR` | Không | UK | — |
| `supplier_id` | `VARCHAR` | Không | FK | — |
| `owner_id` | `VARCHAR` | Không | FK | — |
| `warehouse_id` | `VARCHAR` | Không | FK | — |
| `status` | `VARCHAR` | Không | — | — |
| `version` | `INTEGER` | Không | — | — |
| `note` | `TEXT` | Không | — | — |
| `created_at` | `TIMESTAMP` | Không | — | — |

Ràng buộc đã kiểm tra:

- PRIMARY KEY: `id`.
- FOREIGN KEY `owner_id` → `organizations(id)`.
- FOREIGN KEY `supplier_id` → `organizations(id)`.
- FOREIGN KEY `warehouse_id` → `warehouses(id)`.
- UNIQUE: `code`.
- INDEX `ix_inbound_requests_owner_id`: `owner_id`.
- INDEX `ix_inbound_requests_supplier_id`: `supplier_id`.

### `inventory_balances`

Số dư thực tế, đã giữ và không khả dụng theo owner/SKU/kho.

| Cột | Kiểu PostgreSQL | NULL | Khóa | DEFAULT tại DB |
| --- | --- | --- | --- | --- |
| `id` | `VARCHAR` | Không | PK | — |
| `owner_id` | `VARCHAR` | Không | FK | — |
| `sku_code` | `VARCHAR` | Không | FK | — |
| `warehouse_id` | `VARCHAR` | Không | FK | — |
| `on_hand` | `INTEGER` | Không | — | — |
| `reserved` | `INTEGER` | Không | — | — |
| `unavailable` | `INTEGER` | Không | — | — |

Ràng buộc đã kiểm tra:

- PRIMARY KEY: `id`.
- FOREIGN KEY `owner_id` → `organizations(id)`.
- FOREIGN KEY `sku_code` → `skus(code)`.
- FOREIGN KEY `warehouse_id` → `warehouses(id)`.
- CHECK `ck_stock_nonnegative`: `on_hand >= (reserved + unavailable) AND reserved >= 0 AND unavailable >= 0`.
- INDEX `ix_inventory_balances_owner_id`: `owner_id`.

### `inventory_postings`

Bút toán xuất kho từ reservation khi hoàn tất bàn giao.

| Cột | Kiểu PostgreSQL | NULL | Khóa | DEFAULT tại DB |
| --- | --- | --- | --- | --- |
| `id` | `VARCHAR` | Không | PK | — |
| `reservation_id` | `VARCHAR` | Không | FK, UK | — |
| `balance_id` | `VARCHAR` | Không | FK | — |
| `task_id` | `VARCHAR` | Không | FK | — |
| `quantity` | `INTEGER` | Không | — | — |
| `kind` | `VARCHAR` | Không | — | — |
| `at` | `TIMESTAMP` | Không | — | — |

Ràng buộc đã kiểm tra:

- PRIMARY KEY: `id`.
- FOREIGN KEY `balance_id` → `inventory_balances(id)`.
- FOREIGN KEY `reservation_id` → `stock_reservations(id)`.
- FOREIGN KEY `task_id` → `pickup_tasks(id)`.
- UNIQUE: `reservation_id`.
- INDEX `ix_inventory_postings_balance_id`: `balance_id`.
- INDEX `ix_inventory_postings_task_id`: `task_id`.

### `organizations`

Tổ chức nhà cung cấp, đại lý hoặc chủ sở hữu kho (WAREHOUSE).

| Cột | Kiểu PostgreSQL | NULL | Khóa | DEFAULT tại DB |
| --- | --- | --- | --- | --- |
| `id` | `VARCHAR` | Không | PK | — |
| `name` | `VARCHAR` | Không | — | — |
| `kind` | `VARCHAR` | Không | — | — |
| `active` | `BOOLEAN` | Không | — | — |
| `supplied_goods` | `VARCHAR(1000)` | Có | — | — |

Ràng buộc đã kiểm tra:

- PRIMARY KEY: `id`.

### `outbound_allocations`

Phân bổ lượng giữ từ số dư cho dòng xuất.

| Cột | Kiểu PostgreSQL | NULL | Khóa | DEFAULT tại DB |
| --- | --- | --- | --- | --- |
| `id` | `VARCHAR` | Không | PK | — |
| `line_id` | `VARCHAR` | Không | FK | — |
| `balance_id` | `VARCHAR` | Không | FK | — |
| `quantity` | `INTEGER` | Không | — | — |
| `state` | `VARCHAR` | Không | — | — |

Ràng buộc đã kiểm tra:

- PRIMARY KEY: `id`.
- FOREIGN KEY `balance_id` → `inventory_balances(id)`.
- FOREIGN KEY `line_id` → `outbound_lines(id)`.
- INDEX `ix_outbound_allocations_line_id`: `line_id`.

### `outbound_lines`

Các SKU và số lượng yêu cầu xuất.

| Cột | Kiểu PostgreSQL | NULL | Khóa | DEFAULT tại DB |
| --- | --- | --- | --- | --- |
| `id` | `VARCHAR` | Không | PK | — |
| `request_id` | `VARCHAR` | Không | FK | — |
| `sku_id` | `VARCHAR` | Không | FK | — |
| `quantity` | `INTEGER` | Không | — | — |

Ràng buộc đã kiểm tra:

- PRIMARY KEY: `id`.
- FOREIGN KEY `request_id` → `outbound_requests(id)`.
- FOREIGN KEY `sku_id` → `skus(id)`.
- INDEX `ix_outbound_lines_request_id`: `request_id`.

### `outbound_requests`

Phiếu xuất cho đại lý (owner_id là bên nhận), phương án shipper, trạng thái/version.

| Cột | Kiểu PostgreSQL | NULL | Khóa | DEFAULT tại DB |
| --- | --- | --- | --- | --- |
| `id` | `VARCHAR` | Không | PK | — |
| `code` | `VARCHAR` | Không | UK | — |
| `owner_id` | `VARCHAR` | Không | FK | — |
| `warehouse_id` | `VARCHAR` | Không | FK | — |
| `shipper_mode` | `VARCHAR` | Không | — | — |
| `shipper_id` | `VARCHAR` | Không | — | — |
| `status` | `VARCHAR` | Không | — | — |
| `version` | `INTEGER` | Không | — | — |
| `created_at` | `TIMESTAMP` | Không | — | — |

Ràng buộc đã kiểm tra:

- PRIMARY KEY: `id`.
- FOREIGN KEY `owner_id` → `organizations(id)`.
- FOREIGN KEY `warehouse_id` → `warehouses(id)`.
- UNIQUE: `code`.
- INDEX `ix_outbound_requests_owner_id`: `owner_id`.

### `outbound_tasks`

Liên kết phiếu xuất với nhiệm vụ bàn giao.

| Cột | Kiểu PostgreSQL | NULL | Khóa | DEFAULT tại DB |
| --- | --- | --- | --- | --- |
| `request_id` | `VARCHAR` | Không | PK, FK | — |
| `task_id` | `VARCHAR` | Không | FK, UK | — |

Ràng buộc đã kiểm tra:

- PRIMARY KEY: `request_id`.
- FOREIGN KEY `request_id` → `outbound_requests(id)`.
- FOREIGN KEY `task_id` → `pickup_tasks(id)`.
- UNIQUE: `task_id`.

### `package_items`

Lượng hàng của dòng xuất nằm trong từng kiện.

| Cột | Kiểu PostgreSQL | NULL | Khóa | DEFAULT tại DB |
| --- | --- | --- | --- | --- |
| `id` | `VARCHAR` | Không | PK | — |
| `package_id` | `VARCHAR` | Không | FK | — |
| `line_id` | `VARCHAR` | Không | FK | — |
| `quantity` | `INTEGER` | Không | — | — |

Ràng buộc đã kiểm tra:

- PRIMARY KEY: `id`.
- FOREIGN KEY `line_id` → `outbound_lines(id)`.
- FOREIGN KEY `package_id` → `packages(id)`.
- UNIQUE: `package_id, line_id`.
- INDEX `ix_package_items_package_id`: `package_id`.

### `package_scans`

Kết quả đối chiếu kiện trong nhiệm vụ.

| Cột | Kiểu PostgreSQL | NULL | Khóa | DEFAULT tại DB |
| --- | --- | --- | --- | --- |
| `id` | `VARCHAR` | Không | PK | — |
| `task_id` | `VARCHAR` | Không | FK | — |
| `package_id` | `VARCHAR` | Không | FK | — |
| `at` | `TIMESTAMP` | Không | — | — |

Ràng buộc đã kiểm tra:

- PRIMARY KEY: `id`.
- FOREIGN KEY `package_id` → `packages(id)`.
- FOREIGN KEY `task_id` → `pickup_tasks(id)`.
- UNIQUE: `task_id, package_id`.

### `packages`

Các kiện thuộc nhiệm vụ.

| Cột | Kiểu PostgreSQL | NULL | Khóa | DEFAULT tại DB |
| --- | --- | --- | --- | --- |
| `id` | `VARCHAR` | Không | PK | — |
| `task_id` | `VARCHAR` | Không | FK | — |
| `code` | `VARCHAR` | Không | UK | — |

Ràng buộc đã kiểm tra:

- PRIMARY KEY: `id`.
- FOREIGN KEY `task_id` → `pickup_tasks(id)`.
- UNIQUE: `code`.
- INDEX `ix_packages_task_id`: `task_id`.

### `partner_memberships`

Liên kết tài khoản với tổ chức đối tác.

| Cột | Kiểu PostgreSQL | NULL | Khóa | DEFAULT tại DB |
| --- | --- | --- | --- | --- |
| `user_id` | `VARCHAR` | Không | PK, FK | — |
| `organization_id` | `VARCHAR` | Không | PK, FK | — |

Ràng buộc đã kiểm tra:

- PRIMARY KEY: `user_id, organization_id`.
- FOREIGN KEY `organization_id` → `organizations(id)`.
- FOREIGN KEY `user_id` → `users(id)`.

### `pickup_tasks`

Nhiệm vụ giao nhận tại kho, shipper và trạng thái/version.

| Cột | Kiểu PostgreSQL | NULL | Khóa | DEFAULT tại DB |
| --- | --- | --- | --- | --- |
| `id` | `VARCHAR` | Không | PK | — |
| `code` | `VARCHAR` | Không | UK | — |
| `warehouse_name` | `VARCHAR` | Không | — | — |
| `shipper_id` | `VARCHAR` | Không | — | — |
| `status` | `VARCHAR` | Không | — | — |
| `version` | `INTEGER` | Không | — | — |
| `shipper_accepted` | `BOOLEAN` | Không | — | — |
| `arrived_at_warehouse` | `BOOLEAN` | Không | — | — |

Ràng buộc đã kiểm tra:

- PRIMARY KEY: `id`.
- UNIQUE: `code`.
- INDEX `ix_pickup_tasks_shipper_id`: `shipper_id`.

### `skus`

Mã hàng, tên, đơn vị cơ sở, cấp lưu kho 1–5 (nullable) và chủ hàng.

| Cột | Kiểu PostgreSQL | NULL | Khóa | DEFAULT tại DB |
| --- | --- | --- | --- | --- |
| `id` | `VARCHAR` | Không | PK | — |
| `code` | `VARCHAR` | Không | UK | — |
| `name` | `VARCHAR` | Không | — | — |
| `base_unit` | `VARCHAR` | Không | — | — |
| `owner_id` | `VARCHAR` | Không | FK | — |
| `storage_grade` | `INTEGER` | Có | — | — |

Ràng buộc đã kiểm tra:

- PRIMARY KEY: `id`.
- FOREIGN KEY `owner_id` → `organizations(id)`.
- UNIQUE: `code`.
- CHECK `ck_sku_storage_grade`: `storage_grade >= 1 AND storage_grade <= 5`.
- INDEX `ix_skus_owner_id`: `owner_id`.

### `stock_movements`

Bảng chuyển động tồn legacy; không dùng ghi giao dịch mới.

| Cột | Kiểu PostgreSQL | NULL | Khóa | DEFAULT tại DB |
| --- | --- | --- | --- | --- |
| `id` | `VARCHAR` | Không | PK | — |
| `source_task_id` | `VARCHAR` | Không | — | — |
| `kind` | `VARCHAR` | Không | — | — |
| `quantity` | `INTEGER` | Không | — | — |
| `at` | `TIMESTAMP` | Không | — | — |

Ràng buộc đã kiểm tra:

- PRIMARY KEY: `id`.
- UNIQUE: `source_task_id, kind`.

### `stock_reservations`

Lượng giữ theo nhiệm vụ và dòng số dư.

| Cột | Kiểu PostgreSQL | NULL | Khóa | DEFAULT tại DB |
| --- | --- | --- | --- | --- |
| `id` | `VARCHAR` | Không | PK | — |
| `task_id` | `VARCHAR` | Không | FK | — |
| `balance_id` | `VARCHAR` | Không | FK | — |
| `quantity` | `INTEGER` | Không | — | — |
| `state` | `VARCHAR` | Không | — | — |

Ràng buộc đã kiểm tra:

- PRIMARY KEY: `id`.
- FOREIGN KEY `balance_id` → `inventory_balances(id)`.
- FOREIGN KEY `task_id` → `pickup_tasks(id)`.
- UNIQUE: `task_id, balance_id`.
- CHECK `ck_reservation_positive`: `quantity > 0`.
- INDEX `ix_stock_reservations_task_id`: `task_id`.

### `storage_locations`

Vị trí lưu hàng trong kho.

| Cột | Kiểu PostgreSQL | NULL | Khóa | DEFAULT tại DB |
| --- | --- | --- | --- | --- |
| `id` | `VARCHAR` | Không | PK | — |
| `warehouse_id` | `VARCHAR` | Không | FK | — |
| `code` | `VARCHAR` | Không | — | — |
| `rack_row` | `INTEGER` | Có | — | — |
| `rack_level` | `INTEGER` | Có | — | — |
| `rack_bay` | `INTEGER` | Có | — | — |
| `rack_depth` | `INTEGER` | Có | — | — |

Ràng buộc đã kiểm tra:

- PRIMARY KEY: `id`.
- FOREIGN KEY `warehouse_id` → `warehouses(id)`.
- UNIQUE: `warehouse_id, code`.
- UNIQUE: `warehouse_id, rack_row, rack_level, rack_bay, rack_depth`.
- CHECK `ck_storage_rack_coordinate`: `rack_row IS NULL AND rack_level IS NULL AND rack_bay IS NULL AND rack_depth IS NULL OR rack_row IS NOT NULL AND rack_level IS NOT NULL AND rack_bay IS NOT NULL AND rack_depth IS NOT NULL AND rack_row >= 1 AND rack_row <= 8 AND rack_level >= 1 AND rack_level <= 10 AND rack_bay >= 1 AND rack_bay <= 10 AND rack_depth = 1`.

### `supply_relationships`

Quan hệ nhà cung cấp–chủ hàng–SKU được phép cung ứng.

| Cột | Kiểu PostgreSQL | NULL | Khóa | DEFAULT tại DB |
| --- | --- | --- | --- | --- |
| `id` | `VARCHAR` | Không | PK | — |
| `supplier_id` | `VARCHAR` | Không | FK | — |
| `owner_id` | `VARCHAR` | Không | FK | — |
| `sku_id` | `VARCHAR` | Không | FK | — |

Ràng buộc đã kiểm tra:

- PRIMARY KEY: `id`.
- FOREIGN KEY `owner_id` → `organizations(id)`.
- FOREIGN KEY `sku_id` → `skus(id)`.
- FOREIGN KEY `supplier_id` → `organizations(id)`.
- UNIQUE: `supplier_id, owner_id, sku_id`.

### `users`

Tài khoản, hash mật khẩu, vai trò và phạm vi kho.

| Cột | Kiểu PostgreSQL | NULL | Khóa | DEFAULT tại DB |
| --- | --- | --- | --- | --- |
| `id` | `VARCHAR` | Không | PK | — |
| `username` | `VARCHAR` | Không | UK | — |
| `password_hash` | `VARCHAR` | Không | — | — |
| `role` | `VARCHAR` | Không | — | — |
| `warehouse_scope` | `VARCHAR` | Không | — | — |
| `active` | `BOOLEAN` | Không | — | — |
| `display_name` | `VARCHAR` | Có | — | — |
| `deleted_at` | `TIMESTAMP` | Có | — | — |
| `version` | `INTEGER` | Không | — | 1 |

Ràng buộc đã kiểm tra:

- PRIMARY KEY: `id`.
- UNIQUE: `username`.

### `warehouses`

Kho và tổ chức sở hữu tồn kho; owner_id nullable để bảo toàn dữ liệu cũ.

| Cột | Kiểu PostgreSQL | NULL | Khóa | DEFAULT tại DB |
| --- | --- | --- | --- | --- |
| `id` | `VARCHAR` | Không | PK | — |
| `name` | `VARCHAR` | Không | UK | — |
| `owner_id` | `VARCHAR` | Có | FK, UK | — |

Ràng buộc đã kiểm tra:

- PRIMARY KEY: `id`.
- FOREIGN KEY `owner_id` → `organizations(id)`.
- UNIQUE: `owner_id`.
- UNIQUE: `name`.

## 12. Ứng dụng Android cho shipper

Đã bổ sung project [android-shipper](./distriflow/android-shipper/README.md), ứng dụng Android native Java riêng cho vai trò SHIPPER, không phải WebView. APK cài thử: [DistriFlow-Shipper-debug.apk](./distriflow/artifacts/DistriFlow-Shipper-debug.apk).

Các chức năng bản đầu: đăng nhập shipper, tải nhiệm vụ được phân, nhận nhiệm vụ, báo đến kho, nhập/đối chiếu mã kiện, xác nhận nhận hàng, lịch sử và tài khoản/đăng xuất. Không nhúng dữ liệu demo hay mật khẩu. **Bản cập nhật mobile/camera ngày 02/12/2026 xem mục 27**; phần này giữ thông tin nghiệm thu bản đầu.

~~~mermaid
flowchart LR
    UI[Android native UI] --> URL[Kiểm tra URL / HTTPS]
    UI --> REPO[ShipperRepository / version / retry cùng key]
    REPO --> HTTP[Native HTTP / cookie RAM / CSRF]
    HTTP --> AUTH[POST auth/shipper-login / chỉ SHIPPER]
    HTTP --> TASK[Dispatch + Handover API / own-task scope]
    AUTH --> PG[(PostgreSQL dùng chung website)]
    TASK --> PG
~~~

Endpoint mới: `POST /api/v1/auth/shipper-login`, kiểm tra role trước khi tạo session; login website giữ nguyên. Không thay đổi schema database. Mật khẩu/session không lưu trên điện thoại, chỉ cấu hình server URL được lưu.

Kết quả ngày 26/11/2026: APK debug build thành công, chữ ký v2 hợp lệ, 15 Android JVM unit tests đạt, 23 backend tests đạt. Chưa kiểm thử UI Android end-to-end hoặc điện thoại thật vì giả lập còn offline. Đây là APK test, chưa phải bản release có keystore production.

Cách nối điện thoại với backend qua USB, cấu hình HTTPS và build lại được ghi trong [hướng dẫn Android](./distriflow/android-shipper/README.md).

## 13. Tách cổng giao diện theo vai trò

Triển khai theo hướng một backend modular, một PostgreSQL và các cổng giao diện riêng.
Không tạo backend admin/supplier/retailer trùng nghiệp vụ, không sao chép database.
Frontend web vẫn một bản build/deploy; Android shipper là ứng dụng native độc lập.

```mermaid
flowchart TB
    Login[Đăng nhập web / session chung] --> Guard[Router: role của cổng + access của từng trang]
    Guard --> Ops[Operations /admin: admin và điều phối]
    Guard --> Supplier[Supplier /supplier: nhập kho]
    Guard --> Retailer[Retailer /retailer: xuất kho và tồn của mình]
    Guard --> WebShipper[Web shipper dự phòng]
    Android[Android shipper / APK riêng] --> API
    Ops --> API[FastAPI /api/v1: app/api/router.py]
    Supplier --> API
    Retailer --> API
    WebShipper --> API
    API --> Auth[Auth: session / CSRF / access / scope]
    Auth --> Domains[Catalog · Inbound · Outbound · Inventory · Dispatch · Handover · Platform]
    Domains --> PG[(PostgreSQL dùng chung)]
```

| Vai trò | Trang chủ sau đăng nhập | Chức năng trong cổng |
| --- | --- | --- |
| WAREHOUSE_ADMIN | `/admin/dashboard` | Danh mục, đối tác, tài khoản/phạm vi, nhập/xuất/tồn kho, điều phối, bàn giao |
| DISPATCH_MANAGER | `/admin/dashboard` | Tổng quan, phiếu bàn giao, điều phối; không được quản lý danh mục/tài khoản |
| SUPPLIER | `/supplier/inbounds` | Tạo và theo dõi yêu cầu nhập trong phạm vi quan hệ cung ứng |
| RETAILER_OWNER | `/retailer/outbounds` | Tạo/theo dõi/hủy yêu cầu xuất hợp lệ, xem tồn và giao dịch của mình |
| SHIPPER | `/shipper/tasks` hoặc Android | Nhiệm vụ được phân, nhận nhiệm vụ, đến kho, đối chiếu và xác nhận bàn giao |

Cấu trúc code sau thay đổi:

```text
distriflow/
├── frontend/src/
│   ├── app/portals.ts            # Role thuộc cổng và trang chủ
│   ├── router/                  # Ghép route, guard cổng + access
│   ├── portals/
│   │   ├── operations/routes.ts # Layout vận hành hiện có
│   │   ├── supplier/            # Routes + SupplierLayout
│   │   ├── retailer/            # Routes + RetailerLayout
│   │   └── shipper/routes.ts    # Web dự phòng
│   ├── features/               # Trang và API theo nghiệp vụ, tái sử dụng
│   └── shared/layouts/PartnerShell.vue
├── backend/app/
│   ├── main.py                 # Khởi tạo app, middleware, health, error handler
│   ├── api/router.py           # Composition root /api/v1
│   ├── modules/                # Auth/catalog/inbound/outbound/... theo nghiệp vụ
│   └── core/                   # Database, cấu hình, command giao dịch
└── android-shipper/            # Ứng dụng và build Android riêng
```

Những gì sửa: tách route khỏi router tổng; thêm layout/menu riêng cho supplier/retailer;
bỏ layout đối tác trộn role; tải trang bằng lazy import; kiểm tra role của cổng bên cạnh
permission từng route; giữ redirect `/partner/...` cho bookmark cũ; gom đăng ký domain
router backend về một file. Không đổi URL API, schema PostgreSQL, mật khẩu, dữ liệu nghiệp vụ
hoặc cách xử lý giao dịch. Menu chỉ là trình bày; backend tiếp tục kiểm tra access và
warehouse/organization/own-task scope cho từng request.

Kiểm tra bằng `pnpm run build`, `pnpm run test:unit`, `pnpm run test:modules` trong frontend
và `python -m pytest -q` trong backend. Browser test dùng SQLite cô lập ở cổng 8001/5174,
không seed vào PostgreSQL thật. Các ca kiểm tra gồm trang chủ của 5 role, tải lại phiên,
chặn truy cập chéo cổng/API, bookmark cũ, menu mobile và luồng nhập–xuất–bàn giao xuyên role.

Kết quả xác minh: build/type-check thành công; 8 frontend unit tests, 9 browser tests và
23 backend tests đạt. Backend tests lần này dùng SQLite cô lập, không phải một lần chạy
lại trên PostgreSQL. CSS menu đối tác đã được cô lập khỏi thanh điều hướng shipper;
ảnh mobile được kiểm tra ở kích thước 390 × 844. Chưa tách domain hoặc triển khai web
thành các bản build độc lập. Các thay đổi được thực hiện local, chưa commit/push.

## 14. Bản đồ 800 vị trí kệ đơn cho kho thủ công

Cấu hình hiện tại là **kệ đơn: 8 hàng × 10 tầng × 10 cột = 800 vị trí**, mỗi hàng 100 ô.
Mỗi ô độc lập, không còn cặp trước/sau, F/B hoặc cảnh báo chắn ô sâu. Đây là sơ đồ logic,
không tự khẳng định mặt bằng, kích thước/lối đi hoặc khả năng thao tác thực tế ở 10 tầng.

### Cách sử dụng

1. Admin vào **Tồn kho → Bản đồ 800 vị trí**.
2. Nếu chưa có kho, chọn **Khai báo kho trước** và nhập tên kho thật ở **Thiết lập kho**.
3. Chọn **Khai báo đủ 800 vị trí** và xác nhận. Chỉ tạo danh mục vị trí, không tạo hàng tồn.
4. Chọn hàng 01–08; tầng 10 trên cùng, tầng 01 dưới cùng, cột 01–10 từ trái sang phải.
   Mã mới `H01-T01-C01` nghĩa là hàng 1, tầng 1, cột 1.
5. Chọn ô để xem SKU/chủ hàng và tồn ghi sổ, khả dụng, đã giữ, không khả dụng theo đơn vị
   thật của SKU. Cất hàng vào ID vị trí này qua luồng nhập kho; số dư cập nhật trên bản đồ.
6. Tìm theo mã vị trí/SKU/chủ hàng, lọc trạng thái, tải lại khi cần. Mobile cuộn ngang trong
   lưới, không làm tràn toàn trang.

Ô nét đứt là **chưa khai báo**, không giả thành ID database. Ô đã khai báo nhưng không có
số dư dương là **chưa ghi nhận hàng**, không thay cho kiểm kê thực tế. Màu ưu tiên hàng
không khả dụng → hàng đã giữ → có hàng. Không cộng số lượng khác đơn vị thành số pallet.
Không có tự động hóa lấy/cất, quản lý tải trọng, chuyển vị trí hoặc kiểm kê trong thay đổi này.

### Chuyển đổi dữ liệu và ERD

Migration `20261126_03_single_racks.py` chuyển cấu hình double-deep trước đây sang cột đơn:
`cột mới = (cặp cũ - 1) × 2 + độ sâu cũ`. Giữ nguyên ID, mã vị trí cũ, số dư và liên kết
`balance_locations`; không xóa/tạo lại vị trí đã lưu và không tự in lại mã nhãn cũ.
Tạm gỡ UNIQUE tọa độ trong giao dịch để tránh xung đột trung gian rồi tạo lại cùng CHECK mới.

| Cột DB | Ý nghĩa hiện tại | Giới hạn |
| --- | --- | --- |
| rack_row | Hàng kệ | 1–8 |
| rack_level | Tầng | 1–10 |
| rack_bay | Cột đơn, không còn là cặp kệ | 1–10 |
| rack_depth | Cột tương thích nội bộ, không hiển thị trước/sau | Luôn 1 khi có tọa độ |

Bốn cột cùng NULL cho vị trí ngoài sơ đồ, hoặc cùng có tọa độ hợp lệ. Giữ UNIQUE
`(warehouse_id, rack_row, rack_level, rack_bay, rack_depth)` và UNIQUE mã vị trí trong kho.
Không suy tọa độ từ mã vị trí thủ công; mã dự kiến trùng vị trí cũ chưa ánh xạ trả 409,
rollback toàn bộ, không ghi đè.

~~~mermaid
erDiagram
    warehouses ||--o{ storage_locations : warehouse_id
    storage_locations ||--o{ balance_locations : location_id
    inventory_balances ||--o| balance_locations : balance_id
    storage_locations {
        string id PK
        string warehouse_id FK
        string code
        int rack_row "1-8"
        int rack_level "1-10"
        int rack_bay "cot 1-10"
        int rack_depth "tuong thich: 1"
    }
~~~

Schema PostgreSQL hiện tại: **30 bảng / 153 cột / 40 foreign key**, revision
**20261126_04**, Alembic check không lệch. Metadata, từ điển mục 11 và DDL được cập nhật
từ database thực tế. ERD vẫn cùng cấu trúc bảng/FK; không thêm quan hệ giả.

### API và tổ chức code

- `GET /api/v1/inventory/rack-map`: layout `rackType: single`, 8 rows/10 levels/10 columns,
  danh sách vị trí với `row/level/column` và các dòng tồn thật; không trả depth/cảnh báo F/B.
- `POST /api/v1/inventory/rack-map/initialize`: warehouse_id, total_positions 800; yêu cầu
  session/CSRF/Idempotency-Key, khóa kho và bổ sung ô thiếu. Audit action
  `rack.initialize.single`, không replay nhầm command setup double-deep cũ.
- Cả hai yêu cầu `inventory.manage` và đúng warehouse scope; đối tác/shipper/dispatch không
  đọc toàn bộ phân bố hàng của kho. Dữ liệu tồn riêng của retailer không thay đổi.
- Backend: `inventory/rack_router.py`, `rack_schemas.py`, `rack_service.py`.
  Frontend: `inventory/RackMap.vue`, `rack-api.ts`, `rack-map.ts`.

### Kiểm chứng

Build/type-check và 11 frontend unit tests đạt; 12 browser tests đạt, gồm đúng 800 ID,
100 ô/hàng, 10 cột, desktop/mobile, lọc/chọn ô và nhập–xuất–bàn giao tại vị trí đơn.
40 backend tests đạt trên PostgreSQL kiểm thử riêng, bao gồm migration với tọa độ cũ
có khả năng trùng trung gian và giữ nguyên liên kết tồn/số lượng.
Trên SQLite: 39 tests đạt, 1 test migration dành riêng PostgreSQL được bỏ qua.

PostgreSQL sử dụng lúc đối chiếu vẫn **5 tài khoản, 0 kho, 0 vị trí, 0 dòng tồn**. Không
tạo tên kho giả hoặc nhập fixture test vào DB này. Admin cần khai báo tên kho thật rồi
xác nhận tạo vị trí. Website local: `http://127.0.0.1:5173/admin/inventory`.

## 15. Thu gọn Danh mục & vị trí

`/admin/catalog` chỉ còn hai phần **Sản phẩm** (SKU, tên hàng, đơn vị cơ sở, chủ hàng)
và **Vị trí kho** (mã vị trí, kho). Không còn tab Kho, Đối tác hoặc Quan hệ cung ứng tại đây.
`/admin/partners` chỉ chứa Đối tác và Quan hệ cung ứng, không trộn các biểu mẫu sản phẩm/vị trí.

Khai báo kho đầu tiên chuyển sang `/admin/warehouses` — **Thiết lập kho**, có liên kết
từ Tài khoản & phạm vi, cảnh báo chưa có kho trong Danh mục và bản đồ double-deep.
Trang này dùng cùng API/phân quyền `catalog.manage`, không đổi database hoặc dữ liệu.
Các luồng tạo sản phẩm, vị trí, đối tác, quan hệ cung ứng và gán phạm vi vẫn giữ nguyên.

Đã kiểm tra build/type-check, 11 frontend unit tests và 11 browser tests thành công.
Test xác minh đúng hai tab ở mỗi trang, lưu/tải lại sản phẩm và vị trí, khai báo kho qua
trang mới, cùng luồng nhập–xuất–bàn giao. Không thay đổi API, schema hoặc dữ liệu PostgreSQL.

Form sản phẩm gồm mã SKU, tên hàng, đơn vị tính và chủ hàng. Đơn vị tính trên form được
khóa cố định **Thùng** (chỉ đọc); sản phẩm mới tạo từ form luôn gửi `base_unit: "Thùng"`. Chủ hàng
lấy từ danh mục Đối tác loại **Chủ hàng / bán lẻ (RETAILER) đang hoạt động**, lưu ID tổ chức
thật vào `skus.owner_id`, không nhập tên tự do hoặc tự tạo đối tác. Nhà cung cấp chưa được
chọn làm chủ sở hữu SKU theo quy tắc backend hiện tại. Không sửa đơn vị của sản phẩm cũ.

Sau cập nhật form sản phẩm: build/type-check, 11 unit tests và 12 browser tests đạt,
bao gồm kiểm tra đơn vị Thùng chỉ đọc, lưu/tải lại đúng đơn vị và đối chiếu ID chủ hàng với
danh sách đối tác. Đây là khóa trên form website, không thay đổi quy tắc đơn vị của API
chung hoặc cập nhật hàng loạt sản phẩm hiện có.

Lần khóa đơn vị: build/type-check và 2 browser tests liên quan sản phẩm/đối tác đạt;
không chạy lại toàn bộ bộ test trong lần chỉnh nhỏ này.

## 16. Gộp Tài khoản & đối tác — Shipper, Nhà cung cấp, Đại lý

Sidebar chỉ còn **Tài khoản & đối tác** tại `/admin/accounts`. Đường dẫn cũ
`/admin/partners` chuyển về nhóm Nhà cung cấp; không còn hai màn hình quản lý trùng nhau.
Danh mục chỉ quản lý sản phẩm/vị trí. Tài khoản đăng nhập và tổ chức đối tác vẫn là các
bảng riêng, liên kết chuẩn hóa; gộp giao diện không có nghĩa là nhân bản mật khẩu vào bảng đối tác.

| Nhóm chính | Role backend giữ nguyên | Thông tin thêm/sửa |
| --- | --- | --- |
| Shipper | SHIPPER | Tên, tài khoản, mật khẩu |
| Nhà cung cấp | SUPPLIER | Tên, tài khoản, mật khẩu, **loại hàng cung cấp** bắt buộc |
| Đại lý | RETAILER_OWNER | Tên, tài khoản, mật khẩu; đồng thời là đối tác chủ hàng/bán lẻ |

### Chức năng

- **Thêm:** chọn nhóm, nhập thông tin và lưu. Supplier/đại lý tạo User + Organization +
  PartnerMembership trong cùng giao dịch. Shipper chỉ tạo User. Tài khoản mới thuộc kho
  của admin; nếu admin chưa có kho, tài khoản ở trạng thái chưa gán và phải thiết lập/gán
  phạm vi trước khi chạy nghiệp vụ. Không tự tạo kho hoặc quan hệ cung ứng.
- **Đối tác cũ:** form có lựa chọn liên kết tổ chức đang hoạt động chưa có tài khoản.
  Không tự gộp/tách dữ liệu cũ. Tổ chức đã có tài khoản hoặc đang dùng chung không bị
  ghi đè/chuyển quyền sở hữu âm thầm.
- **Sửa:** sửa tên/tên đăng nhập; mật khẩu để trống giữ nguyên, nhập mới để đổi. Phiên
  của tài khoản được sửa bị thu hồi. Supplier/đại lý cập nhật tên đối tác liên kết nếu
  liên kết đơn nhất; trường hợp legacy nhiều tổ chức/dùng chung cần kiểm tra thay vì tự sửa hàng loạt.
- **Xóa:** xác nhận rồi xóa mềm (`active=false`, `deleted_at` có giá trị), thu hồi phiên,
  ẩn khỏi danh sách dùng. Đối tác liên kết không còn tài khoản sử dụng được ngừng hoạt động.
  Giữ ID/mã, SKU, quan hệ cung ứng, nhiệm vụ, số dư và chứng từ; không cascade xóa nghiệp vụ.
  Username đã xóa không được tái sử dụng. Chưa có nút phục hồi/xóa vĩnh viễn.
- **Loại hàng cung cấp:** mô tả do người dùng nhập, tối đa 1.000 ký tự, không tự sinh dữ liệu
  và không tự cấp quyền cung ứng SKU. Mở phần phụ **Quan hệ cung ứng theo SKU** trong nhóm
  Nhà cung cấp để khai báo supplier–đại lý/chủ hàng–SKU như luồng nghiệp vụ trước đây.
- **Gán phạm vi:** nút riêng mở `/admin/account-scopes`, tiếp tục gán kho/tổ chức cho tài
  khoản cũ, bao gồm nhân sự nội bộ. Admin/điều phối không nằm trong ba nhóm CRUD mới;
  không cho đổi role hoặc tự cấp quyền admin qua các endpoint mới.

### Bảo mật và giao dịch

Chỉ `accounts.manage` được đọc/thêm/sửa/xóa, giới hạn tài khoản cùng kho hoặc chưa gán.
Mọi lệnh ghi yêu cầu session, CSRF và Idempotency-Key; `users.version` chống ghi đè bản cũ.
Tên đăng nhập 3–80 ký tự chữ/số/`_`/`.`/`-`; mật khẩu mới 10–128 ký tự. Mật khẩu dùng
`SecretStr` ở input, lưu hash scrypt, không trả về DTO và không lưu plaintext vào audit,
command receipt hoặc `accounts.local.json`. Audit chứa thông tin hồ sơ trước/sau đã loại bí mật.
Đăng nhập và kiểm tra phiên đều từ chối tài khoản đã xóa, kể cả nếu cờ active không đồng nhất.

API mới:

- `GET /api/v1/directory`: ba nhóm tài khoản + đối tác cũ chưa liên kết.
- `POST /api/v1/directory`: tạo tài khoản/hồ sơ theo nhóm cố định.
- `POST /api/v1/directory/{id}/update`: sửa hồ sơ/mật khẩu, bắt buộc version.
- `POST /api/v1/directory/{id}/delete`: xóa mềm, bắt buộc version.

Code chia rõ backend `modules/directory/{schemas,service,router}.py`; frontend
`features/accounts/{DirectoryPage,SupplyRelations}.vue` và `directory-api.ts`.
Tên shipper trên danh sách điều phối ưu tiên tên hồ sơ, fallback username cho dữ liệu cũ.

### Schema, ERD và luồng lưu

Migration `20261126_04_partner_accounts.py` thêm `users.display_name`, `users.deleted_at`,
`users.version` (mặc định 1), `organizations.supplied_goods`. Không đổi hash mật khẩu,
không xóa/chuyển memberships hoặc tạo tài khoản mẫu. Schema thực tế **30 bảng / 153 cột /
40 foreign key**; metadata, từ điển mục 11, ERD SVG/Mermaid/DOT, OpenAPI và DDL đã cập nhật.

```mermaid
erDiagram
    users ||--o{ partner_memberships : user_id
    organizations ||--o{ partner_memberships : organization_id
    users ||--o{ access_sessions : user_id
    users {
        string id PK
        string username UK
        string display_name "nullable"
        string password_hash
        string role
        boolean active
        datetime deleted_at "nullable"
        int version
    }
    organizations {
        string id PK
        string name
        string kind
        string supplied_goods "nullable; supplier only"
        boolean active
    }
```

```mermaid
sequenceDiagram
    actor Admin
    participant UI as DirectoryPage
    participant API as Directory API
    participant TX as Transactional command
    participant DB as PostgreSQL
    Admin->>UI: Chọn một trong ba nhóm, nhập hồ sơ
    UI->>API: POST + session/CSRF/Idempotency-Key
    API->>API: Kiểm tra access, kho, input, version
    API->>TX: Payload fingerprint, không lưu mật khẩu thô
    TX->>DB: User + Organization + Membership + audit/receipt
    DB-->>TX: Commit toàn bộ hoặc rollback
    TX-->>UI: DTO không có mật khẩu/hash
```

Kiểm thử: 53 backend tests đạt trên PostgreSQL riêng; 15 browser tests đạt, gồm CRUD từng
nhóm, supplier goods, password input trống khi sửa, reload/mobile, liên kết đối tác cũ,
quan hệ cung ứng và luồng nhập–xuất–bàn giao. Build/type-check và 11 frontend unit tests đạt.
Database sử dụng vẫn 5 tài khoản có sẵn, không có tổ chức/kho/hàng tồn được tạo tự động;
toàn bộ dữ liệu test nằm ở database cô lập. Không thực hiện đổi mật khẩu, xóa hoặc tạo
tài khoản thật trong khi triển khai chức năng này.

Kiểm tra giao diện cuối: đã sửa giới hạn chiều rộng vùng nội dung và form trên mobile;
ba nhóm vẫn hiển thị đủ, bảng dài cuộn ngang trong khung thay vì làm tràn cả trang.
Đã kiểm tra ảnh chụp mobile nhóm Nhà cung cấp và chạy lại 15 browser tests,
11 unit tests cùng build/type-check thành công sau thay đổi này.
Nếu PostgreSQL đang tắt, khởi động lại đúng container có sẵn bằng
`docker start distriflow-real-db-1`; không xóa volume hoặc khởi tạo dữ liệu mẫu.
Trang kiểm tra kết nối database: `http://127.0.0.1:8000/health/ready`.

## 17. Cung ứng theo nhà cung cấp và mã SKU

Phần **Quan hệ cung ứng theo SKU** có hai trường nhập: **Nhà cung cấp** và
**Mã SKU** nhập tay, có gợi ý mã sản phẩm hiện có. **Tên sản phẩm** tự điền theo
SKU, **Đơn vị tính** mặc định **Thùng**, đều chỉ đọc; danh sách quan hệ cũng hiển thị
tên và đơn vị. Sản phẩm cũ có đơn vị khác vẫn hiển thị đơn vị thật, không tự quy đổi
hoặc sửa tồn kho. Nhập mã không tồn tại xóa tên tự điền để tránh giữ thông tin SKU cũ.
Không còn chọn/hiển thị cột
chủ hàng ở phần này. Mỗi nhà cung cấp có thể được khai báo nhiều SKU; mỗi SKU
cũng có thể được nhiều nhà cung cấp cung ứng.

- Admin khai báo sản phẩm đầy đủ trong Danh mục trước, sau đó chọn nhà cung cấp
  và nhập đúng mã SKU để lưu quan hệ. Mã chưa tồn tại bị từ chối, không tự tạo
  sản phẩm thiếu tên, đơn vị hay chủ sở hữu. Mã được bỏ khoảng trắng đầu/cuối,
  đối chiếu chính xác theo mã trong danh mục.
- API mới `POST /api/v1/supply-relationships/by-code` nhận `supplier_id`,
  `sku_code`; server tự tra `sku_id` và `owner_id`, không nhận chủ hàng từ form.
  Chỉ `catalog.manage` được ghi, yêu cầu CSRF và Idempotency-Key; nhà cung cấp
  và chủ hàng của sản phẩm phải còn hoạt động. Lưu lại cặp đã có trả về quan hệ cũ.
- Phiếu nhập chỉ hiển thị SKU nằm trong danh sách cung ứng của nhà cung cấp
  đã chọn và thuộc chủ hàng của phiếu. Đổi nhà cung cấp/chủ hàng xóa lựa chọn
  dòng cũ. Backend tiếp tục từ chối SKU ngoài quan hệ, kể cả khi admin tạo phiếu
  hoặc client cố gửi trực tiếp API. Khai báo quan hệ không tăng tồn kho.
- Chủ hàng vẫn được lưu trong cơ sở dữ liệu và trên phiếu nhập để quản lý đúng
  sở hữu hàng tồn. Không thay đổi bảng/FK, không cần migration, không sửa quan hệ
  hoặc chứng từ đã có. Endpoint cũ được giữ tương thích và kiểm tra trạng thái hoạt động.

```mermaid
flowchart LR
    A[Admin: Nhà cung cấp + mã SKU] --> B[Tra sản phẩm thật theo mã]
    B --> C[Lấy SKU ID và chủ hàng tự động]
    C --> D[Quan hệ cung ứng PostgreSQL]
    D --> E[Phiếu nhập: lọc SKU theo nhà cung cấp]
    E --> F[API kiểm tra quan hệ và chủ sở hữu]
    F --> G[Tạo phiếu nhập, chưa tăng tồn]
```

Kiểm chứng lần cập nhật này: **60 backend tests đạt trên PostgreSQL test riêng**,
**15 browser tests đạt**, build/type-check thành công. Có kiểm tra nhập mã thủ công,
tự xác định chủ hàng, lưu lặp không nhân bản, từ chối mã lạ/đối tác ngừng hoạt động,
CSRF/quyền ghi và SKU ngoài quan hệ trên phiếu nhập. API mới đã được nạp trên
backend local; readiness PostgreSQL OK và website trả HTTP 200. Không nhập dữ liệu
test vào database sử dụng thật.

## 18. Mô hình nhà phân phối: nhà cung cấp → kho admin → đại lý

### Quyết định nghiệp vụ hiện tại

Theo xác nhận ngày 28/11/2026: **admin là chủ kho**, kho nhận hàng từ nhiều nhà cung
cấp và cung cấp sản phẩm cho nhiều đại lý bán lẻ. Đại lý không sở hữu tồn đang nằm
trong kho admin. Quyết định này thay cách gắn SKU/chủ hàng cho luồng mới ở các mục
15–17 và đặc tả legacy trước đây; không đổi tên role kỹ thuật RETAILER_OWNER để
không phá tài khoản, route hoặc client đang dùng.

```mermaid
flowchart LR
    A[Admin khai báo nhà cung cấp] --> B[Mã SKU + tên nhập tay + Thùng]
    B --> C[Danh mục sản phẩm thuộc kho]
    B --> D[Cấp SKU được cung ứng]
    D --> E[Tài khoản nhà cung cấp gửi phiếu nhập]
    E --> F[Kho duyệt, kiểm nhận, xác nhận vị trí]
    F --> G[Tồn của kho admin]
    G --> H[Đại lý xem sản phẩm và gửi yêu cầu xuất]
    H --> I[Kho duyệt, giữ khả dụng, soạn và đóng kiện]
    I --> J[Kho và shipper xác nhận cùng phiên bản]
    J --> K[Trừ tồn kho, lập biên nhận cho yêu cầu đại lý]
```

### Chức năng và cách nhập lần đầu

1. **Thiết lập kho** bằng tên kho thật và gán phạm vi cho admin, supplier, đại lý,
   shipper liên quan. Không tự sinh kho mẫu hoặc chọn kho bằng suy đoán.
2. **Tài khoản & đối tác → Nhà cung cấp → Quan hệ cung ứng theo SKU:** chọn nhà cung
   cấp, tự nhập mã SKU và **tên sản phẩm bằng tay**; đơn vị khóa **Thùng**. Lưu sẽ tạo
   sản phẩm thuộc kho và quan hệ cung ứng trong cùng transaction. Không phải tạo sản
   phẩm bên Danh mục trước nữa. Tên bắt buộc 2–150 ký tự, mã 1–60 ký tự, bỏ khoảng
   trắng đầu/cuối. SKU mới luôn lưu đơn vị Thùng ở server, không chỉ trên giao diện.
3. **Mã đã có:** cùng tên, đơn vị và chủ kho thì có thể cấp thêm cho nhà cung cấp khác;
   cùng cặp supplier–SKU không tạo bản ghi trùng. Mã trùng nhưng khác tên/đơn vị/chủ
   sở hữu báo 409, không tự đổi tên hoặc chuyển quyền sở hữu hàng/chứng từ cũ.
4. **Danh mục & vị trí:** Sản phẩm là danh sách lấy từ khai báo cung ứng, có mã, tên,
   đơn vị, kho/chủ sở hữu; nút khai báo dẫn về nhà cung cấp. Không còn form nhập sản
   phẩm độc lập trên trang này. Vị trí vẫn quản lý riêng như trước.
5. **Supplier gửi phiếu nhập:** chọn kho trong phạm vi và SKU đã được cấp, nhập số
   lượng. Chủ sở hữu tự lấy từ kho, không chọn đại lý. API xác minh supplier membership,
   kho và từng SKU; mã ngoài quan hệ hoặc giả chủ hàng bị từ chối. Admin duyệt, ghi
   nhận hàng đạt/cách ly rồi cất vào vị trí; chỉ bước cuối mới ghi tăng tồn.
6. **Đại lý:** màn `/retailer/inventory` đổi thành **Sản phẩm từ kho**, đọc API
   `/api/v1/inventory/availability`, gồm mã, tên, đơn vị, lượng khả dụng theo kho đã
   gán. Không hiển thị vị trí lưu, phiếu nhập, giao dịch hay đơn hàng của đại lý khác.
   `/retailer/outbounds` tiếp tục tạo yêu cầu nhận hàng; trường đại lý xác định bên nhận,
   không phải bên sở hữu số dư. Đại lý chỉ tạo/xem chứng từ gắn với membership của mình.
7. **Xuất hàng:** khi duyệt, số dư được giữ từ chủ sở hữu thực của SKU (kho), không
   từ đại lý nhận. Nhiều đại lý cạnh tranh cùng một lượng khả dụng; thiếu hàng rollback
   toàn bộ, hủy chỉ trả lượng giữ của chính yêu cầu. Soạn/đóng kiện không trừ tồn;
   vẫn cần hai xác nhận hợp lệ và chống ghi xuất lặp như luồng bàn giao hiện hữu.

### Cơ sở dữ liệu và tương thích

Migration **20261128_05** chỉ bổ sung `warehouses.owner_id` nullable, FK đến
`organizations.id`, UNIQUE (mỗi tổ chức chủ kho gắn tối đa một kho). Schema PostgreSQL
thực tế: **30 bảng / 154 cột / 41 FK**. Tổ chức nội bộ loại `WAREHOUSE` được tạo khi
admin lần đầu lưu hàng cung ứng thành công cho kho; đây là cấu hình sở hữu, không
phải tài khoản admin mới hay dữ liệu hàng mẫu. Không cần gán membership admin vào tổ chức này.

| Trường | Ý nghĩa trong luồng mới |
| --- | --- |
| `warehouses.owner_id` | Tổ chức sở hữu kho, không phải user ID đăng nhập |
| `skus.owner_id` | Tổ chức chủ kho |
| `supply_relationships.owner_id` | Chủ kho nhận hàng mà supplier được phép cung ứng |
| `inbound_requests.owner_id` | Chủ sở hữu tồn sau nhập: kho |
| `inventory_balances.owner_id` | Chủ sở hữu số dư: kho |
| `outbound_requests.owner_id` | Đại lý nhận hàng/yêu cầu xuất (giữ tên cột để tương thích) |
| `outbound_allocations.balance_id` | Số dư kho thực tế được giữ cho dòng xuất |

```mermaid
erDiagram
    organizations ||..o| warehouses : "owner_id UNIQUE nullable"
    organizations ||..o{ skus : "owner_id = kho"
    organizations ||..o{ supply_relationships : supplier_id
    skus ||..o{ supply_relationships : sku_id
    warehouses ||..o{ inbound_requests : warehouse_id
    organizations ||..o{ inbound_requests : "owner_id = kho"
    organizations ||..o{ inventory_balances : "owner_id = kho"
    warehouses ||..o{ inventory_balances : warehouse_id
    organizations ||..o{ outbound_requests : "owner_id = dai ly nhan"
    outbound_requests ||..o{ outbound_lines : request_id
    skus ||..o{ outbound_lines : sku_id
    outbound_lines ||..o{ outbound_allocations : line_id
    inventory_balances ||..o{ outbound_allocations : balance_id
```

ERD vật lý đầy đủ: [SVG](docs/diagrams/erd-full.svg),
[Mermaid](distriflow/contracts/database.erd.mmd), từ điển metadata ở mục 11.

**Dữ liệu legacy:** không backfill/chuyển sở hữu SKU, tồn hoặc chứng từ đã có. Warehouse
chưa khai báo hàng mới có owner_id NULL để giữ luồng cũ; sau khi thiết lập chủ kho,
phiếu nhập mới phải nhập cho kho. Chứng từ cũ vẫn được xem/xử lý theo ID và chủ sở hữu
cũ; dữ liệu không bị xóa, cộng gộp sang kho hoặc chuyển từ đại lý âm thầm. Muốn chuyển
số dư cũ cần nghiệp vụ điều chỉnh/chuyển quyền riêng có audit, chưa được triển khai.

### Module và class

```mermaid
classDiagram
    class SupplyRelations {
        supplier
        skuCode
        productName
        save()
    }
    class CatalogService {
        create_supply_by_code()
        warehouse_owner()
        validate_lines()
    }
    class InboundService {
        create()
        review()
        receive()
        putaway()
    }
    class OutboundService {
        create()
        approve()
        cancel()
        pack()
    }
    class DistributionCatalog {
        loadAvailability()
        searchProducts()
    }
    SupplyRelations ..> CatalogService : shared API
    InboundService ..> CatalogService : whitelist + stock owner
    OutboundService ..> CatalogService : recipient + warehouse SKU
    DistributionCatalog ..> CatalogService : scoped catalog
```

Backend giữ các module `catalog`, `inbound`, `outbound`, `inventory`; thêm migration
riêng, không tạo API server/database theo role. Frontend tách `SupplyRelations.vue`,
`CatalogPage.vue`, `RequestEditor.vue` và `DistributionCatalog.vue`. CSRF, version,
Idempotency-Key, transaction và audit vẫn áp dụng. API cũ được giữ để đọc/tương thích;
endpoint SKU legacy từ chối thêm độc lập khi kho đã có chủ sở hữu phân phối.

Chưa có bảng giá, thu tiền, công nợ, hóa đơn thuế, đặt hàng online hoặc giao đến người
mua cuối. Luồng hiện tại là cung ứng → nhập → yêu cầu xuất cho đại lý → bàn giao tại kho.

### Kết quả kiểm chứng

- 64 backend tests đạt trên PostgreSQL test riêng, gồm migration giữ nguyên số dư cũ,
  mã cấp cho supplier, phiếu nhập vào kho, hai đại lý tranh lượng khả dụng và phân quyền.
- 15 browser tests đạt trên dữ liệu cô lập; chạy bổ sung luồng hoàn chỉnh sau khi thêm
  màn Sản phẩm từ kho cũng đạt: nhập 100 Thùng → xuất/bàn giao 25 → tồn kho còn 75.
- 11 unit tests frontend, build/type-check đạt; Alembic check không phát hiện lệch schema.
- Kiểm tra API local: PostgreSQL readiness OK, trường product_name và availability đã
  được nạp, website HTTP 200. Không dùng thông tin/mật khẩu thật trong kiểm thử.
- ERD SVG/DOT/Mermaid, OpenAPI, DDL và từ điển schema đã cập nhật từ PostgreSQL.

Dữ liệu hiện dùng không được điền mẫu: vẫn 5 tài khoản; có 1 đối tác/membership đã
khai báo, chưa có kho, SKU hay tồn. Cần **Thiết lập kho** bằng thông tin thật trước
khi lưu mặt hàng cung ứng đầu tiên. Số đếm có timestamp ở docs/database-status.json.

## 19. Chỉ nhà cung cấp gửi phiếu nhập, admin tiếp nhận

Đã bỏ `inbound.create` khỏi WAREHOUSE_ADMIN. Admin không còn nút tạo phiếu nhập và
gọi trực tiếp `POST /api/v1/inbound-requests` cũng nhận 403, kể cả SKU đã được cấp
cho supplier hợp lệ. Admin giữ `inbound.read`/`inbound.manage`: xem phiếu gửi đến,
duyệt/từ chối, kiểm nhận và xác nhận vị trí. Không đổi lịch sử hoặc xóa phiếu cũ.

Nhà cung cấp đăng nhập tại [login](http://127.0.0.1:5173/login), tự chuyển tới
[/supplier/inbounds](http://127.0.0.1:5173/supplier/inbounds). Chọn **Tạo yêu cầu nhập**,
chọn mặt hàng trong danh sách mã được kho cấp, nhập **Số lượng (Thùng)** và gửi.
Nhà cung cấp không tự nhập SKU mới hoặc chọn tổ chức supplier khác; API vẫn kiểm tra
membership và kho. Hàng legacy có đơn vị khác hiển thị đơn vị thực, không tự quy đổi.

Phiếu gửi thành công xuất hiện ở danh sách supplier, và admin cùng kho thấy ngay
tại `/admin/inbounds` khi tải trang hoặc nhấn Làm mới. Chưa có cập nhật realtime/
websocket; việc gửi yêu cầu chưa tăng tồn. Chỉ khi admin kiểm nhận và xác nhận vị trí
mới có bút toán nhập như mục 18.

Ảnh giao diện **từ database kiểm thử cô lập, không phải dữ liệu nghiệp vụ thật**:

- [Form nhà cung cấp gửi phiếu](docs/screenshots/modules/supplier-inbound-form.png).
- [Phiếu đã gửi trong cổng nhà cung cấp](docs/screenshots/modules/supplier-inbound-sent.png).

Kiểm chứng: **65 backend tests đạt trên PostgreSQL test riêng**, **15 browser tests
đạt**, build/type-check thành công. Browser test đăng nhập supplier, gửi 100 Thùng,
đăng nhập admin kiểm tra phiếu hiện đúng kho và xác nhận không có nút tạo; luồng
kiểm nhận/bàn giao tiếp tục đạt. Chưa gửi phiếu test vào database sử dụng thật.

Kiểm tra cấu hình thật ở lần này: đã có 1 kho, 2 SKU và 2 quan hệ cung ứng; tài khoản
SUPPLIER `pepsi` hoạt động và có membership nhưng **chưa gán kho**. Vì vậy cổng này
chưa thấy mã hàng theo phạm vi và chưa thể gửi phiếu thật. Admin mở **Tài khoản &
đối tác → Gán phạm vi**, chọn `pepsi`, đúng kho và tổ chức nhà cung cấp; lưu rồi đăng
nhập lại `pepsi`. Không tự thay phạm vi hoặc gửi phiếu nhập vào dữ liệu thật khi kiểm thử.

## 20. Form nhà cung cấp chỉ nhập mặt hàng và số lượng

Theo yêu cầu rút gọn mới, form gửi phiếu của supplier chỉ có **Mã SKU · Tên hàng**
(chọn từ dữ liệu admin khai báo) và **Số lượng (Thùng)**, có thêm/xóa dòng. Đã bỏ
toàn bộ ô Chủ hàng/dữ liệu cũ, Kho và Nhà cung cấp. Đơn vị không nhập tự do. Phiếu
vẫn chứa metadata kho/supplier/chủ sở hữu ở server để admin nhận và kiểm nhận đúng nơi.

- `GET /api/v1/inbound-requests/supplier-context`: đọc các SKU hợp lệ từ cấu hình admin,
  chỉ trả id, mã, tên và đơn vị. Không lấy danh sách hàng từ dữ liệu tự nhập của supplier.
- `POST /api/v1/inbound-requests/from-supplier`: chỉ nhận `lines[{sku_id,quantity}]`.
  Backend từ chối warehouse_id/supplier_id/owner_id do client tự thêm; tự xác định
  supplier từ membership đang hoạt động, kho từ quan hệ cung ứng và chủ sở hữu từ kho.
- Nếu đã gán phạm vi kho, sử dụng đúng kho đó. Nếu chưa gán trực tiếp nhưng chỉ có
  **một kho nhận** được cấp qua quan hệ cung ứng, dùng đúng kho đó mà không sửa tài
  khoản. Nếu không có cấu hình hoặc có nhiều kho chưa phân định, báo lỗi rõ cho admin,
  không lấy kho đầu tiên hay kho toàn cục để gửi. Nhiều supplier membership cũng không
  được tự chọn ngầm. Chỉ áp dụng cách xác định này cho luồng nhập supplier, không cấp
  thêm quyền quản trị, xem tồn hoặc sửa dữ liệu của kho.
- Chỉ nhận SKU thuộc đúng supplier/kho, đơn vị Thùng; số lượng nguyên từ 1 đến 10.000.000,
  tối đa 100 dòng, không trùng SKU. Lệnh ghi có session, CSRF, Idempotency-Key và audit.
- Sau khi gửi thành công, supplier thấy mã phiếu và admin của kho nhận thấy cùng phiếu
  tại `/admin/inbounds` (tải trang/nhấn Làm mới). Phiếu ở trạng thái submitted/chờ duyệt,
  chưa tăng tồn. Admin vẫn không có quyền tạo phiếu nhập.

Tách code: backend `inbound/supplier_intake.py` xử lý cấu hình đích nhận;
`service.py` lưu phiếu; `schemas.py` định nghĩa input chỉ gồm lines; `router.py` ghép API.
Frontend dùng `SupplierInboundEditor.vue` và API riêng thay vì form nhiều mục dùng chung
với yêu cầu xuất. Không đổi bảng hoặc cần migration mới; ERD mục 18 vẫn đúng.

```mermaid
sequenceDiagram
    actor Supplier as Nhà cung cấp
    participant UI as Form SKU và số lượng
    participant API as Supplier Intake API
    participant Config as Cấu hình admin trong PostgreSQL
    participant Admin as Danh sách nhập kho admin
    Supplier->>UI: Mở tạo yêu cầu nhập
    UI->>API: GET supplier-context
    API->>Config: Tra membership, kho nhận, SKU đã cấp
    API-->>UI: Danh sách mã và tên hàng hợp lệ
    Supplier->>UI: Chọn SKU, nhập số Thùng
    UI->>API: POST lines + CSRF + Idempotency-Key
    API->>Config: Xác minh lại, lưu phiếu đúng kho
    API-->>UI: Mã phiếu đã lưu, chờ duyệt
    Admin->>API: Tải lại danh sách nhập
    API-->>Admin: Phiếu supplier vừa gửi
```

Đối chiếu cấu hình thật lần này (chỉ đọc): `pepsi` đã xác định được **2 mã hàng** và
**1 admin kho nhận** từ cấu hình đã có, không cần chọn lại các trường ở form. Điều
kiện phải gán kho trực tiếp ở cuối mục 19 được thay bằng quy tắc xác định duy nhất
ở mục này. Chưa gửi phiếu thử vào database thật hoặc thay đổi phạm vi tài khoản.

Kiểm thử lần cập nhật form rút gọn: **69 backend tests đạt trên PostgreSQL riêng**,
**15 browser tests đạt**, build/type-check thành công. Có kiểm tra phiếu supplier
hiện ở admin đúng kho, chặn giả metadata/SKU ngoài quyền, chặn cấu hình nhiều kho
không xác định và gửi lặp không nhân đôi phiếu. Ảnh kiểm thử ở mục 19 đã cập nhật
theo form hai trường mới; API local đã nạp và PostgreSQL readiness OK.

## 21. Xác nhận nhập kho tự xếp vào vị trí trống

> Quy tắc ban đầu dưới đây đã được bổ sung và thay thế về sức chứa/phân tầng bởi mục 22.

Sau khi admin duyệt và ghi nhận kiểm nhận, phiếu ở trạng thái `received`. Nút cuối
đổi thành **Xác nhận nhập kho & tự xếp vị trí**, không còn dropdown chọn vị trí.
Server tự phân bổ rồi ghi tăng tồn và chuyển phiếu sang `stocked` trong cùng giao dịch.
Cột **Vị trí đã xếp** trên từng dòng phiếu hiển thị mã vị trí đã lưu thực tế.

Quy tắc ban đầu:

- Mỗi dòng SKU có lượng thực nhận (đạt + cách ly) lớn hơn 0 dùng một vị trí trống riêng;
  không tự trộn vào vị trí đang có hàng. Dòng không nhận được hàng không cần vị trí.
- Chỉ chọn vị trí **đã khai báo trong đúng kho của phiếu**. Vị trí trống là không có
  số dư liên kết nào có on_hand > 0, kể cả số dư của SKU/chủ sở hữu khác. Hàng cách ly
  hoặc đã giữ vẫn chiếm chỗ. Vị trí đã xuất hết hàng có thể được dùng lại, không xóa lịch sử.
- Ưu tiên **tầng thấp → hàng → cột → mã/ID**. Vị trí khai báo thủ công không có tọa độ
  được xét sau các vị trí có tọa độ. Không tạo kệ/slot hoặc đưa hàng sang kho khác khi hết chỗ.
- Nếu không đủ chỗ cho toàn bộ dòng thực nhận, trả lỗi 409, giữ phiếu `received` và
  không ghi bất kỳ bút toán nhập/tăng tồn một phần nào. Thêm/giải phóng vị trí rồi xác nhận lại.
- Lệnh khóa bản ghi kho bằng PostgreSQL FOR UPDATE và giữ đến commit; các thao tác
  putaway cùng kho được tuần tự hóa. Hai phiếu đồng thời không cùng chiếm vị trí trống
  cuối. Version và Idempotency-Key bảo vệ việc xác nhận lại/gửi lặp không tăng tồn hai lần.

API `POST /api/v1/inbound-requests/{id}/putaway` trên giao diện mới chỉ gửi `version`.
Trường `location_id` cũ được giữ tùy chọn cho client legacy, không dùng trong giao diện
admin; các lệnh legacy cũng khóa cùng bản ghi kho để không tranh vị trí với auto-putaway.
Phản hồi dòng phiếu thêm `locationCode`, tra từ inbound_postings → balance_locations →
storage_locations, không phỏng đoán từ tên/mã chứng từ.

Code: `inbound/putaway_service.py` xử lý khóa kho và chọn vị trí; `service.py` ghi số dư,
liên kết vị trí và bút toán nhập; `InboundPage.vue` bỏ trường chọn tay và hiển thị kết quả.
Không đổi bảng/ERD, không cần migration và không xếp lại hàng/chứng từ đã hoàn tất trước đó.

```mermaid
flowchart TD
    A[Phiếu đã kiểm nhận] --> B[Xác nhận nhập kho, chỉ gửi version]
    B --> C[Kiểm tra quyền và version, khóa kho]
    C --> D[Tìm vị trí trống theo thứ tự]
    D --> E{Đủ vị trí cho các dòng thực nhận?}
    E -->|Không| F[Báo thiếu chỗ, rollback, chưa tăng tồn]
    E -->|Có| G[Gán vị trí riêng cho từng dòng SKU]
    G --> H[Ghi số dư, bút toán nhập, audit và receipt]
    H --> I[Commit, phiếu stocked, trả mã vị trí đã xếp]
```

**Giới hạn cần biết:** đây là phân bổ vị trí trên phần mềm, không tự vận chuyển hàng
vật lý trong kho thủ công. Chưa có tải trọng/thể tích/số Thùng tối đa cho từng kệ nên
không kiểm tra hàng có vừa kệ hay không, không tự chia số lượng một SKU ra nhiều vị trí.
Toàn bộ lượng của một dòng nằm ở một vị trí; nhân viên vẫn phải kiểm tra khả năng chứa
và cất hàng thực tế. Chưa có quy tắc khu cách ly riêng ngoài cờ không khả dụng trên tồn.

Kiểm chứng: **74 backend tests đạt trên PostgreSQL riêng**, gồm hai phiếu đồng thời
tranh vị trí cuối, bỏ qua vị trí có hàng/cách ly, tái dùng chỗ đã hết hàng, nhiều SKU
vào vị trí riêng, gửi lặp và thiếu chỗ rollback. **15 browser tests đạt**, luồng nhập
không chọn vị trí và hiển thị mã tự xếp, sau đó xuất/bàn giao trừ tồn đúng. Build/type-check đạt.

Đối chiếu thật ở lần này (chỉ đọc): có 1 phiếu `received`, **0 vị trí đã khai báo**.
Cần vào **Tồn kho → Bản đồ 800 vị trí → khởi tạo/xác nhận vị trí** một lần bằng
cấu hình kệ đơn đã thống nhất, rồi quay lại xác nhận nhập kho. Không tự tạo 800 vị trí,
không xác nhận phiếu hoặc ghi tồn thật trong lúc phát triển/kiểm thử.

## 22. Phân cấp sản phẩm và tự xếp đúng tầng, đúng sức chứa

Theo quy tắc đã xác nhận, **Quan hệ cung ứng theo SKU** thêm trường bắt buộc
**Cấp lưu kho** khi khai báo sản phẩm. Đơn vị vẫn khóa **Thùng**; mã và tên hàng
do admin nhập. Danh sách cung ứng và danh mục sản phẩm hiển thị cấp, tầng và sức chứa.

| Cấp sản phẩm | Tầng được phép | Sức chứa tối đa mỗi vị trí |
| --- | --- | --- |
| 5 | 1–2 | 500 Thùng |
| 4 | 3–4 | 600 Thùng |
| 3 | 5–6 | 700 Thùng |
| 2 | 7–8 | 800 Thùng |
| 1 | 9–10 | 900 Thùng |

Cấp nằm ở `skus.storage_grade`, không lưu trùng theo từng nhà cung cấp. Một mã hàng
được nhiều nhà cung cấp cung ứng vẫn dùng chung một quy tắc lưu kho. API từ chối
việc gán cấp khác cho SKU đã phân cấp (409), không âm thầm đổi cấp và di chuyển tồn.
SKU cũ được giữ NULL để admin phân loại, không tự đoán cấp từ tên hàng hoặc tồn cũ.
Để phân loại SKU cũ: chọn đúng nhà cung cấp, nhập lại đúng mã và tên đã có, chọn cấp,
rồi lưu quan hệ cung ứng; không tạo bản sao SKU hoặc nhân đôi quan hệ.

### Luồng xác nhận nhập

- Nhà cung cấp chỉ gửi SKU đã được cấp và số Thùng; không được tự chọn cấp hay vị trí.
- Sau kiểm nhận, admin xác nhận nhập kho. Server đọc cấp từ SKU trong database,
  khóa kho và lập phương án cho **toàn bộ** phiếu trước khi tăng tồn.
- Chỉ dùng vị trí trống đã khai báo, đúng kho và đúng nhóm tầng. Vị trí không có
  tọa độ không được suy diễn từ mã. Ưu tiên tầng thấp, hàng, cột, mã/ID.
- Tổng hàng đạt và cách ly đều tính vào sức chứa. Ví dụ cấp 5 nhập 1.200 Thùng sẽ
  chia thành 500 + 500 + 200 ở ba vị trí riêng thuộc tầng 1–2.
- Không trộn SKU, không dùng lại vị trí đã được chọn cho dòng khác trong cùng phiếu;
  không dồn thêm vào vị trí còn hàng dù chưa đầy. Chỗ đã hết tồn có thể được dùng lại.
- Nếu bất kỳ SKU nào chưa có cấp: lỗi 422, chưa ghi tăng tồn. Thiếu vị trí đúng tầng:
  lỗi 409, giữ phiếu `received`, rollback toàn bộ; không tự tràn sang tầng khác.
- Bút toán ghi số Thùng và lượng cách ly riêng tại từng vị trí. Phiếu hiển thị toàn bộ
  vị trí đã xếp cùng số Thùng, thay vì chỉ hiện một vị trí cuối cùng.
- Version, Idempotency-Key và khóa kho vẫn bảo vệ gửi lặp và hai phiếu tranh chỗ cuối.

```mermaid
flowchart TD
    A[Phiếu đã kiểm nhận] --> B[Khóa kho và đọc cấp từng SKU]
    B --> C{Mọi SKU đã có cấp?}
    C -->|Không| X[Rollback, chưa tăng tồn]
    C -->|Có| D[Tính số vị trí theo tổng Thùng và sức chứa]
    D --> E[Tìm vị trí trống đúng nhóm tầng, loại chỗ đã chọn]
    E --> F{Đủ chỗ cho toàn bộ phiếu?}
    F -->|Không| X
    F -->|Có| G[Chia số lượng đạt và cách ly theo từng vị trí]
    G --> H[Ghi số dư, vị trí, bút toán và trạng thái stocked]
    H --> I[Commit và hiển thị các vị trí thực tế]
```

### Cấu trúc code và cơ sở dữ liệu

- `catalog/storage_policy.py`: bảng quy tắc cấp → tầng/sức chứa, dùng chung cho DTO và planner.
- `catalog/schemas.py`, `service.py`: kiểm tra đầu vào, lưu cấp và bảo vệ tính nhất quán SKU.
- `inbound/putaway_service.py`: lập phương án phân tầng, chia lượng và khóa vị trí.
- `inbound/service.py`: ghi số dư và bút toán, trả danh sách `locations` của mỗi dòng.
- `SupplyRelations.vue`, `CatalogPage.vue`, `InboundPage.vue`: khai báo cấp, tra cứu và xem kết quả.

Migration **20261128_06** thêm `skus.storage_grade` nullable với CHECK 1–5; thay
UNIQUE đơn `inbound_postings.line_id` bằng UNIQUE ghép `(line_id, balance_id)`.
Một dòng nhập được có nhiều bút toán tại các số dư khác nhau. Không xóa hoặc viết
lại bút toán cũ; downgrade từ chối khi có cấp đã gán hoặc dòng nhập đã chia để tránh mất dữ liệu.
Schema kiểm tra trực tiếp: **30 bảng, 155 cột, 41 FK**, Alembic check không lệch model.

```mermaid
erDiagram
    SKUS ||--o{ INBOUND_LINES : sku_id
    INBOUND_REQUESTS ||--o{ INBOUND_LINES : request_id
    INBOUND_LINES ||--o{ INBOUND_POSTINGS : line_id
    INVENTORY_BALANCES ||--o{ INBOUND_POSTINGS : balance_id
    INVENTORY_BALANCES ||--o| BALANCE_LOCATIONS : balance_id
    STORAGE_LOCATIONS ||--o{ BALANCE_LOCATIONS : location_id
    SKUS {
        string id PK
        string code UK
        int storage_grade "NULL hoặc 1–5"
    }
    INBOUND_POSTINGS {
        string id PK
        string line_id FK
        string balance_id FK
        int quantity
        int quarantined
    }
```

UNIQUE ghép của bút toán xem từ điển mục 11; không hiểu nhầm từng FK là duy nhất.
ERD vật lý đầy đủ và các nhóm đã tái sinh từ PostgreSQL:
[catalog](docs/diagrams/erd-catalog.svg), [nhập kho](docs/diagrams/erd-inbound.svg),
[toàn hệ thống](docs/diagrams/erd-full.svg), [metadata](docs/database-schema.json).

Đây là giới hạn **số Thùng trên phần mềm**, không phải chứng nhận tải trọng an toàn
của kệ. Nhân viên kho thủ công vẫn cất hàng theo vị trí được chỉ định; cần kiểm tra
tải trọng, kích thước và điều kiện bảo quản thực tế. Hàng cách ly vẫn không khả dụng;
chưa có khu cách ly vật lý riêng. Hàng/phiếu đã nhập trước thay đổi này không tự xếp lại.

Đối chiếu metadata lần cập nhật này ghi nhận 800 vị trí và 2 bút toán nhập đã có
trong database thật. Việc phát triển không gửi phiếu thử, không khởi tạo lại vị trí,
không xác nhận nhập hoặc thay đổi tồn này. Dữ liệu kiểm thử nằm trong database riêng.

```mermaid
classDiagram
    class Sku {
        storage_grade : int nullable
    }
    class StoragePolicy {
        storage_policy(grade) levelsAndCapacity
    }
    class PutawayPlanner {
        lock_warehouse()
        empty_positions(levels, excluded)
        plan_putaway() segments
    }
    class InboundService {
        putaway() commitPostings
        dto() locationsWithQuantities
    }
    class InboundPosting {
        line_id
        balance_id
        quantity
        quarantined
    }
    PutawayPlanner ..> Sku : read grade
    PutawayPlanner ..> StoragePolicy : correct levels and capacity
    InboundService ..> PutawayPlanner : plan entire receipt
    InboundService ..> InboundPosting : one posting per segment
```

Kiểm chứng cuối: **95 backend tests đạt trên PostgreSQL kiểm thử riêng**, gồm giới hạn
đúng/vượt sức chứa của cả 5 cấp, chia nhiều SKU không trùng vị trí, bảo toàn hàng cách ly,
thiếu đúng tầng rollback, SKU chưa cấp, chặn đổi cấp, gửi lặp, tranh vị trí và migration
không mất dữ liệu. **15 browser tests**, **11 unit frontend** đạt; build/type-check đạt.
Backend còn 16 cảnh báo deprecation từ thư viện/mã ngày giờ cũ, không có bài kiểm thử lỗi.

## 23. Cổng đại lý theo mẫu giao diện trong Agents — 02/12/2026

Đối chiếu trực tiếp `Agents/src/App.tsx` (PartnerHeader/PartnerApp), ảnh người dùng gửi,
quy tắc trong `Agents/DistriFlow_Agent_Rules`, skill Vue FE và Excel nguồn (UI06,
M04.01, M05.01–03). Bố cục retailer trước đó dùng sidebar vận hành và bảng tồn, chưa
đúng mẫu cổng đại lý. Lần này thay bằng giao diện Vue riêng, không sao chép runtime React.

- Header ngang: thương hiệu DistriFlow, Danh mục, Đơn hàng, Theo dõi giao hàng,
  tên tổ chức đại lý thực tế và đăng xuất. Nếu chưa gán tổ chức, dùng tên đăng nhập;
  không cố định tên đại lý của demo. Mobile có ba mục điều hướng dưới.
- Mặc định sau đăng nhập `RETAILER_OWNER` mở `/retailer/inventory`: banner ảnh kho,
  nội dung giới thiệu, ô tìm mã/tên, nút làm mới và danh mục thẻ. Desktop rộng có bốn
  cột; tablet ba cột, mobile hai cột. Có loading, lỗi API, danh mục rỗng và không tìm thấy.
- Mã SKU, tên hàng, đơn vị và khả dụng lấy từ API thật. Nút cộng mở form yêu cầu xuất
  dùng chung, chọn sẵn SKU; sau khi gửi thành công mở đúng đơn vừa tạo. Gửi yêu cầu
  không giữ hoặc trừ tồn. Nút cộng bị khóa khi không có lượng khả dụng.
- `/retailer/outbounds` giữ nghiệp vụ thật, đổi nhãn theo đại lý và hỗ trợ chọn đúng
  chứng từ qua query `request`. Không thay nhãn vận hành của admin.
- `/retailer/tracking` dùng chứng từ được backend lọc quyền: tiếp nhận → duyệt → soạn
  → đóng kiện → bàn giao tại kho. Hủy hiện trạng thái riêng. Không giả GPS, ETA hoặc
  xác nhận giao tận đại lý; liên kết chi tiết mở đúng mã đơn.

Mẫu React có giá bán, ưu đãi và công nợ mẫu, nhưng PostgreSQL hiện chưa có các nguồn
dữ liệu tương ứng. Vì yêu cầu không bịa dữ liệu, giao diện ghi **Chưa có giá bán**,
không tạo số tiền, miễn phí vận chuyển hoặc trạng thái công nợ giả. Ảnh là kho minh
họa từ ba URL đã có trong `Agents/src/App.tsx`, không gán thành ảnh sản phẩm thật:
[kho](https://images.unsplash.com/photo-1586528116311-ad8dd3c8310d),
[kệ](https://images.unsplash.com/photo-1627915589334-14a3c3e3a741),
[lối đi](https://images.unsplash.com/photo-1684695749267-233af13276d0).
Ảnh được lưu local trong `frontend/public/retailer`, không phụ thuộc tải ngoài lúc mở trang.

Code chính: `portals/retailer/RetailerLayout.vue`, `features/retailer/RetailerCatalog.vue`,
`RetailerTracking.vue`, `api.ts`. Xóa component bảng cũ `DistributionCatalog.vue` không
còn dùng; form chung `RequestEditor.vue` chỉ bổ sung prop `initialSkuId` tùy chọn.
API vẫn là `/partners`, `/inventory/availability`, `/outbound-requests`; quyền theo role
và phạm vi tổ chức/kho vẫn do backend quyết định. Không thêm bảng, migration hoặc seed;
ERD ở mục 22 vẫn giữ nguyên, không thay đổi tài khoản, mật khẩu và dữ liệu nghiệp vụ thật.

Ảnh nghiệm thu từ database kiểm thử riêng, không phải sản phẩm thật của người dùng:
[desktop](docs/screenshots/modules/retailer-catalog-desktop.png),
[mobile 390px](docs/screenshots/modules/retailer-catalog-390.png),
[mobile 360px](docs/screenshots/modules/retailer-catalog-360.png),
[theo dõi](docs/screenshots/modules/retailer-tracking.png).

Build/type-check và 11 unit frontend đạt. Lệnh lint chưa thực thi kiểm tra mã được vì
repository chưa có `eslint.config.js/mjs/cjs` tương thích ESLint 9; không coi lint là đạt.

**18 browser tests đạt**, gồm kiểm tra chuyển portal và quyền chéo, toàn luồng nhập–xuất–
bàn giao hiện có, form chọn sẵn SKU gửi phiếu thật vào database test, mở đúng đơn vừa tạo,
tiến độ từ API, không giữ hàng khi gửi, trạng thái lỗi/rỗng và responsive 1024/390/360px.
Ảnh desktop đã đối chiếu ở kích thước 1887px như ảnh mẫu; không cam kết giống số liệu demo.

## 24. Bộ danh mục và tồn kho mẫu cho đại lý — 02/12/2026

Người dùng xác nhận dùng **dữ liệu mẫu nhưng đúng các trường**, thay cho yêu cầu dữ liệu
thực tế chưa có nguồn nhập. Đã nạp vào PostgreSQL đang dùng, không chỉ hardcode trên UI.
SKU có tiền tố `MAU-`, tên sản phẩm/tổ chức có `(Mẫu)`; ghi chú phiếu và audit ghi rõ mẫu.

| SKU | Tên sản phẩm mẫu | Đơn vị | Cấp | Nhập/khả dụng ban đầu | Tầng | Số vị trí |
| --- | --- | --- | --- | ---: | --- | ---: |
| MAU-NUOC-500 | Nước uống đóng chai 500 ml (Mẫu) | Thùng | 5 | 1.200 | 1–2 | 3 |
| MAU-SUA-180 | Sữa hộp 180 ml (Mẫu) | Thùng | 4 | 900 | 3–4 | 2 |
| MAU-DAU-1L | Dầu ăn chai 1 lít (Mẫu) | Thùng | 3 | 700 | 5–6 | 1 |
| MAU-CAFE-500 | Cà phê gói 500 g (Mẫu) | Thùng | 2 | 800 | 7–8 | 1 |
| MAU-BANH-400 | Bánh quy hộp 400 g (Mẫu) | Thùng | 1 | 900 | 9–10 | 1 |
| MAU-GIAT-3KG | Nước giặt can 3 kg (Mẫu) | Thùng | 5 | 450 | 1–2 | 1 |

Tổng **6 SKU, 4.950 Thùng, 9 vị trí**, kho `HUYTUANTOAN`, nhà cung cấp
`Nhà cung cấp tổng hợp (Mẫu)`. Giá bán chưa có trường cấu hình, không tự thêm giá vào
ghi chú hoặc gán số tiền ngoài contract. Cấp, tên hàng và lượng trong bảng là cấu hình
để kiểm thử, không phải khuyến nghị tải trọng hoặc thông số hàng thương mại.

Phiếu **NK-DCF9B4B3DE6E** đã qua tạo → duyệt → kiểm nhận → tự xếp và ở `stocked`.
Tồn, vị trí và bút toán được ghi bằng domain service trong một giao dịch. Ví dụ nước
uống 1.200 Thùng chia 500/500/200 tại H01-T01-C01/C02/C03; sữa 900 chia 600/300 tại
H01-T03-C01/C02. Không cập nhật số tồn trực tiếp bằng SQL hoặc bỏ qua bút toán.
Mỗi bước có audit `sample.inbound.*`; actor bảo trì được đánh dấu, không giả supplier gửi.

Tài khoản `retailer` trước đó chưa có phạm vi/membership. Đã gán vào kho hiện có và
tổ chức `Đại lý bán lẻ (Mẫu)` để đọc danh mục và gửi yêu cầu nhận hàng. Không sửa mật
khẩu, không tạo tài khoản đăng nhập mới, không gán quyền admin, không sửa hai SKU cũ
và không khởi tạo lại 800 vị trí. Supplier mẫu là tổ chức cung ứng, chưa gắn tài khoản
supplier hiện có; việc này không cần thiết để thử chọn hàng đã nhập ở cổng đại lý.

Script tách riêng: `backend/app/setup/sample_inventory.py`. Mặc định chỉ xem dữ liệu,
chỉ ghi khi có `--apply` cùng admin, retailer và warehouse ID cụ thể. Không gọi từ startup.
Receipt/idempotency theo batch và kho ngăn chạy lại làm tăng tồn; gặp mã mẫu có sẵn
nhưng không có receipt sẽ từ chối, không ghi đè dữ liệu. Thiếu vị trí rollback cả profile,
danh mục lẫn tồn. Không tự chuyển tài khoản đang thuộc kho khác.

```powershell
cd distriflow/backend
# Chỉ xem mẫu, không ghi database
python -m app.setup.sample_inventory
# Đã thực hiện trên kho hiện có; chạy lại cùng lệnh trả receipt cũ, không nhập thêm
python -m app.setup.sample_inventory --apply --admin admin --retailer retailer --warehouse-id 90c01702-9875-4b25-ba4c-19d472013ec6
```

Đã sao lưu trước nạp tại `backend/.runtime/backups/before-retailer-sample-20261202-0929df4d.dump`
(local, không đưa vào Git). Snapshot `docs/database-status.json` ghi rõ mẫu đang có,
không còn khẳng định database hiện tại chưa từng nạp mẫu.

Kiểm chứng: 3 test riêng đạt trên SQLite và PostgreSQL kiểm thử: đủ trường/đúng quyền
đại lý/đúng tầng/sức chứa; idempotency; rollback khi thiếu chỗ; chặn đổi kho đã gán.
Đã đối chiếu độc lập kết quả availability của tài khoản retailer trong database sử dụng:
6 SKU mẫu đủ 4.950 Thùng khả dụng, đơn vị Thùng và vị trí đúng cấp. Backend readiness OK.
Số lượng này là thời điểm mới nạp; thao tác xuất/giữ hàng sau đó có thể làm khả dụng thay đổi.

## 25. Giỏ hàng đại lý → một phiếu xuất nhiều SKU — 02/12/2026

Theo yêu cầu mới, cổng đại lý có **giỏ chọn hàng để gom yêu cầu xuất**, thay thao tác
ở mục 23 mở phiếu riêng ngay khi bấm cộng. Đây không phải checkout thanh toán hoặc
giao tận khách cuối; các giới hạn cũ không có giỏ được thay thế riêng cho việc gom SKU
vào yêu cầu xuất của kho theo xác nhận này.

1. Bấm **+** ở thẻ sản phẩm: chỉ thêm bản chọn tạm vào giỏ, không POST đơn lên server.
   Chọn cùng SKU nhiều lần cộng số Thùng trên cùng một dòng, không tạo dòng SKU trùng.
2. Bấm biểu tượng **Giỏ hàng** trên header, kể cả điện thoại, mở `/retailer/cart`.
   Có chỉnh số Thùng, tăng/giảm, xóa từng mặt hàng, xóa giỏ và quay lại chọn tiếp.
   Header hiển thị số Thùng đã chọn; trang giỏ hiển thị số SKU và tổng Thùng.
3. Chọn đại lý, kho và phương án nhận hàng từ dữ liệu được cấp. Một phiếu tối đa
   100 SKU theo contract hiện có; số lượng phải là số nguyên dương và không vượt
   khả dụng vừa đọc lại trước khi gửi. Mặt hàng không còn được cấp/không còn hàng
   hoặc lỗi tải sẽ không bị tự bỏ qua rồi gửi phiếu thiếu dòng.
4. Bấm **Gửi phiếu xuất lên kho**: kiểm tra lại khả dụng và POST **một**
   `/api/v1/outbound-requests` với `lines` chứa toàn bộ SKU/số lượng trong giỏ.
   Chỉ sau kết quả thành công mới xóa giỏ và mở đúng chứng từ. Kho thấy một phiếu
   có nhiều dòng, không phải một phiếu cho mỗi sản phẩm.
5. Gửi không giữ/trừ tồn. Kho vẫn duyệt, giữ hàng và xử lý theo luồng hiện có.
   Số dư, giá bán và trạng thái chứng từ không do giỏ tự ghi hoặc phỏng đoán.

Giỏ lưu tạm bằng Pinia trong bộ nhớ ứng dụng, không phải bảng tồn hoặc chứng từ đã lưu.
Chuyển các route đại lý vẫn giữ giỏ; **tải lại trang hoặc đăng xuất sẽ xóa giỏ chưa gửi**.
Đổi tài khoản xóa cả giỏ và dữ liệu gửi đang chờ, tránh chuyển bản chọn của đại lý trước.
Không bổ sung database draft/persistence hoặc thanh toán trong thay đổi này.

Nếu mất phản hồi sau POST: giữ nguyên payload và Idempotency-Key, khóa sửa/thêm/xóa
giỏ và thông tin nhận hàng. Nút **Gửi lại cùng yêu cầu** gửi đúng payload cũ để server
trả kết quả đã lưu hoặc xử lý đúng một lần. Không báo đã gửi thành công khi chưa biết
kết quả. Lỗi 4xx xác định mở lại chỉnh sửa; thiếu khả dụng trước POST giữ nguyên các
dòng để người dùng sửa, không tự giảm số lượng. Khi chưa rõ kết quả nên dùng nút gửi lại,
không tải lại trang làm mất bản chọn đang chờ.

```mermaid
sequenceDiagram
    actor Dealer as Đại lý
    participant Catalog as Danh mục
    participant Cart as Giỏ tạm Pinia
    participant API as FastAPI
    participant DB as PostgreSQL
    Dealer->>Catalog: Chọn nhiều SKU
    Catalog->>Cart: Gom SKU và số Thùng, chưa gọi API tạo đơn
    Dealer->>Cart: Chỉnh số lượng và gửi phiếu
    Cart->>API: Đọc lại khả dụng và cấu hình được cấp
    Cart->>API: POST một yêu cầu với nhiều lines và Idempotency-Key
    API->>DB: Kiểm tra quyền, ghi một outbound_request và nhiều outbound_lines
    DB-->>API: Kết quả đã lưu
    API-->>Cart: Một mã phiếu, trạng thái submitted
    Cart-->>Dealer: Xóa giỏ và mở phiếu, chưa giữ tồn
```

Code: `features/retailer/cart.ts` (draft, gom dòng, kiểm tra, khóa gửi),
`RetailerCart.vue` (xem/sửa/gửi giỏ), `RetailerCatalog.vue` (thêm hàng),
`RetailerLayout.vue` (biểu tượng và badge), `api.ts` (cấu hình nhận).
Route vẫn có guard `outbound.create`; backend kiểm tra lại quyền tổ chức/kho/SKU.
Schema đã có quan hệ `outbound_requests` 1–N `outbound_lines`, không cần migration
hoặc tạo bảng mới; ERD hiện tại vẫn đúng. Không gửi phiếu thử vào database sử dụng.

Kiểm chứng: **23 unit frontend**, **20 browser tests** đạt; build/type-check đạt.
Browser test chọn hai SKU, gửi một lần và kiểm tra kho thấy một phiếu hai dòng; tồn
không thay đổi. Có test khả dụng giảm, xóa dòng, giỏ mobile không tràn, server đã lưu
nhưng mất phản hồi rồi retry cùng key chỉ sinh một phiếu. Lint vẫn thiếu cấu hình như mục 23.
Ảnh kiểm thử riêng: [giỏ desktop](docs/screenshots/modules/retailer-cart.png),
[giỏ mobile](docs/screenshots/modules/retailer-cart-mobile.png).

## 26. Quản lý phiếu xuất và chọn số lượng từ sản phẩm

Mục này thay thế giao diện giỏ hàng ở mục 25 theo yêu cầu mới: đây là cổng nghiệp vụ
xuất kho, không phải website bán hàng. Đã bỏ biểu tượng giỏ, giá bán và nội dung mua hàng/doanh thu.

- Bấm sản phẩm mở **Thêm hàng vào phiếu xuất**, nhập số lượng nguyên dương theo **Thùng**.
  Kiểm tra khả dụng trước khi thêm; cùng SKU cộng vào một dòng, không sinh dòng trùng.
- **Quản lý phiếu xuất** có hai tab **Phiếu đang soạn** và **Phiếu đã gửi**.
  Phiếu đang soạn cho chỉnh số lượng, xóa dòng và chọn tiếp nhiều SKU; chuyển tab giữ
  các dòng cùng thông tin kho, đại lý và phương án nhận hàng.
- Chỉ **Gửi phiếu xuất lên kho** mới tạo một chứng từ chứa nhiều dòng. Đọc lại khả dụng
  trước khi gửi; backend vẫn kiểm tra quyền và phạm vi kho/SKU. Gửi chưa giữ/trừ tồn;
  kho duyệt và xử lý theo luồng có sẵn.
- Nếu mất phản hồi, khóa chỉnh sửa và gửi lại nguyên payload/cùng Idempotency-Key,
  tránh tạo phiếu trùng. Thành công mở đúng phiếu trong tab đã gửi.
- Phiếu chưa gửi chỉ lưu trong bộ nhớ phiên ứng dụng: tải lại hoặc đăng xuất sẽ mất.
  Không bổ sung bảng nháp, migration hay thay đổi ERD; không gửi phiếu thử vào database sử dụng.

```mermaid
flowchart LR
    A[Danh mục kho] --> B[Chọn sản phẩm và số Thùng]
    B --> C[Phiếu đang soạn nhiều SKU]
    C --> D[Kiểm tra và gửi một phiếu]
    D --> E[Phiếu đã gửi]
    E --> F[Kho duyệt và xử lý xuất]
```

Cấu trúc module tại `frontend/src/features/retailer/`:

| File | Trách nhiệm |
| --- | --- |
| `ProductOutboundDialog.vue` | Chọn số Thùng trước khi thêm sản phẩm |
| `outboundDraft.ts` | Store phiếu tạm, gộp SKU, kiểm tra và khóa gửi; thay `cart.ts` |
| `RetailerExportDraft.vue` | Sửa dòng và gửi phiếu; thay `RetailerCart.vue` |
| `RetailerOutboundManagement.vue` | Điều phối tab đang soạn/đã gửi tại `/retailer/outbounds` |
| `RetailerCatalog.vue` | Danh mục kho và mở hộp chọn số lượng |

`/retailer/cart` cũ chỉ chuyển tiếp về tab đang soạn, không còn trang giỏ hàng.
Đã bỏ biểu tượng mở nhanh phiếu đang soạn và badge trên header vì trùng chức năng;
đại lý vào **Quản lý phiếu xuất** từ menu trên desktop hoặc thanh điều hướng dưới trên mobile.
Các quyền API và quan hệ `outbound_requests` 1–N `outbound_lines` giữ nguyên.

Kiểm chứng: build/type-check đạt, **28 unit tests**, **20 browser tests** đạt.
Browser test kiểm tra nhập số lượng, hủy, số không hợp lệ/vượt tồn, gộp SKU, chuyển tab
giữ phương án nhận, gửi một phiếu hai dòng, kho nhận đúng dòng, retry không trùng và mobile không tràn.
Kiểm thử dùng database riêng; không sửa tồn thực tế. Lint vẫn thiếu cấu hình như mục 23.

Ảnh kiểm thử: [chọn số lượng](docs/screenshots/modules/retailer-product-quantity.png),
[quản lý phiếu xuất](docs/screenshots/modules/retailer-outbound-management.png),
[mobile](docs/screenshots/modules/retailer-outbound-mobile.png).

## 27. Rà soát và chuẩn hóa Android shipper — 02/12/2026

Role `SHIPPER` đã có ứng dụng Android native riêng tại `distriflow/android-shipper`, dùng
chung tài khoản/API/PostgreSQL với website; không phải WebView và không đóng gói trang admin.
Bản cập nhật **0.2.0-debug (versionCode 2)** dành cho Android 8/API 26 trở lên.
[APK cài thử](distriflow/artifacts/DistriFlow-Shipper-debug.apk) và
[hướng dẫn USB/API/build](distriflow/android-shipper/README.md).

Phạm vi: shipper đang hoạt động, chỉ nhiệm vụ được phân; nhận nhiệm vụ → báo đến kho →
đối chiếu đủ kiện → xác nhận nhận hàng → chờ kho xác nhận → đọc biên nhận. Nhận nhiệm vụ,
báo đến và quét không trừ tồn; tồn chỉ thay đổi qua giao dịch bàn giao của backend.
Không bổ sung GPS, giao tới khách cuối, COD hoặc dữ liệu nghiệp vụ giả.

### Những phần đã sửa

| Phần | Hành vi mới / điều kiện |
| --- | --- |
| Điều hướng | Đúng bốn tab Nhiệm vụ / Quét mã / Lịch sử / Tài khoản; tab Quét mã chỉ chọn nhiệm vụ đã nhận và đã báo đến kho |
| Trạng thái | Phân biệt chờ nhận việc, đã nhận việc, đang đối chiếu, chờ kho và đã bàn giao; enum chưa hỗ trợ không bị gán thành sẵn sàng |
| Camera | Google Code Scanner `16.1.0`, có nhập mã/đầu đọc dự phòng; camera lỗi hoặc hủy không tăng tiến độ |
| Kiểm tra mã | Mã tối đa 80 ký tự theo API; sai/trùng không tăng đếm; mã hợp lệ vẫn phải được API xác thực theo nhiệm vụ và version |
| Quyền | Nút thao tác kiểm tra access từ profile; backend vẫn quyết định quyền từng bản ghi, không tin mã quét |
| Biên nhận | Lịch sử mở chứng từ chính thức qua API, gồm mã, hai xác nhận, thời điểm, danh sách kiện và SKU/số lượng ghi xuất |
| Mất mạng | Không báo thành công; khóa lệnh mới, giữ nguyên payload/version/key để retry; đọc trạng thái trước replay và ưu tiên trạng thái server mới hơn phản hồi đã lưu |
| Giao diện | Màu primary `#087F8C`, một cột, nút chính tối thiểu 50dp, tôn trọng safe area; xác nhận trước nhận việc/đóng ứng dụng |
| Chuông | Tải việc cần làm từ danh sách nhiệm vụ thật; không giả lập thông báo đẩy/số chưa đọc |
| Build | Chạy assemble, JVM test, Android lint và compile test APK; tự cập nhật version/checksum/thông tin kiểm chứng của artifact |

Cấu trúc trách nhiệm:

```text
android-shipper/app/src/main/java/com/distriflow/shipper/
├── api/ApiClient.java          HTTP, cookie RAM, CSRF, timeout, giới hạn phản hồi
├── config/ServerAddress.java  HTTPS / HTTP nội bộ cho bản debug
├── data/ShipperRepository.java  Tasks, quyền, commands/retry và receipt API
├── data/TaskRules.java        Điều kiện quét/xác nhận, nhãn trạng thái, kiểm tra mã
└── ui/
    ├── MainActivity.java     Điều phối bốn tab và thao tác nền
    ├── PackageScanner.java   Camera QR/barcode, xử lý hủy/lỗi
    └── ReceiptDialog.java    Chứng từ máy chủ chỉ đọc
```

API tái sử dụng: `/auth/shipper-login`, `/pickup-tasks`, `/{id}/respond`, `/{id}/arrive`,
`/{id}/scan`, `/{id}/shipper-confirm`, `/{id}/receipt`, `/auth/logout` (prefix `/api/v1`).
Không sửa schema/migration, dữ liệu tồn, tài khoản hoặc mật khẩu local. APK không chứa
mật khẩu tài khoản thật; đăng nhập lấy thông tin hiện hành từ backend. Camera theo
[tài liệu Google](https://developers.google.com/ml-kit/vision/barcode-scanning/code-scanner),
cần Google Play services và mô-đun scanner trên thiết bị.

### Kiểm chứng và giới hạn

- `assembleDebug`, `testDebugUnitTest`, `lintDebug` và `assembleDebugAndroidTest` đều
  thành công. Lint không còn lỗi, còn 4 cảnh báo đã nêu bên dưới.
- **23 JVM tests** (URL và điều kiện nhiệm vụ/mã kiện), **18 backend tests** về access,
  Android login, quy trình nhập–xuất–bàn giao và retry. Backend test dùng database cô lập,
  không tạo phiếu thử trong PostgreSQL đang sử dụng.
- Có test native `ShipperApiDeviceTest` và fixture riêng tại cổng **8002**, tránh cổng 8000
  đang sử dụng và cổng 8001 dành cho browser test. Test APK được compile, **chưa chạy trên
  thiết bị** vì chưa có Android kết nối; camera và UI điện thoại thật **chưa nghiệm thu**.
- Chi tiết build/hash và cờ kiểm chứng: [shipper-build.json](distriflow/artifacts/shipper-build.json).
  Android lint giữ cảnh báo phiên bản SDK/Gradle đã pin và cấu hình backup cũ; không tự nâng
  toolchain. Ruff Python không có trong môi trường nên chưa chạy lint Python cho test bổ sung.
- Các UC **từ chối nhiệm vụ có lý do**, **báo thiếu/sai/hỏng kiện kèm ảnh** và xử lý sự cố
  chặn chưa có API đầy đủ. Chưa triển khai nút giả; khi có sai lệch phải dừng và liên hệ kho.
  Vì vậy chưa thể coi toàn bộ M08.01–05 đã nghiệm thu đầy đủ theo Excel.
- Chưa có push, offline queue bền vững hoặc bản release ký keystore production. Phiên và
  lệnh chờ nằm trong RAM; đóng app có thể mất, cần đăng nhập và đọc lại trạng thái server.
  Bản hiện tại vẫn theo thứ tự shipper xác nhận trước, kho chốt sau; chưa mở rộng backend
  sang hai thứ tự xác nhận độc lập trong lần chỉnh mobile này.

## 28. Logo TTH Logistics dùng chung

Đã nhận ảnh gốc tại `distriflow/frontend/public/logo-tth.png` và thay nhận diện trên
trang đăng nhập, admin/điều phối, nhà cung cấp, đại lý, web shipper, favicon và tiêu đề tab.
Không vẽ lại hoặc ghi đè ảnh người dùng. `DistriFlowLogo.vue` được giữ tên file để không
phá import cũ, nhưng hiển thị nhận diện **TTH Logistics — Tuấn · Toàn · Huy** dùng chung.

- Đăng nhập dùng ảnh đầy đủ, giữ đúng tỉ lệ, kích thước 220px trên desktop/190px trên mobile.
- Header/sidebar dùng cửa sổ SVG hiển thị phần biểu trưng từ chính ảnh gốc, kèm chữ
  thương hiệu dễ đọc; không tạo bản raster khác, không thay đổi màu/chi tiết logo gốc.
- Có màu chữ phù hợp nền tối của web shipper, nhãn accessible và kiểm tra tràn màn hình.
- Android dùng bản sao nguyên ảnh trong `drawable-nodpi`, đổi icon/header/tên hiển thị;
  APK mới **0.2.1-debug, versionCode 3**, vẫn giữ package/API hiện hành. Không sửa tài khoản,
  phân quyền, nghiệp vụ, mã chứng từ hoặc database vì đây là thay đổi nhận diện.

Kiểm chứng: frontend build/type-check đạt; **6 browser tests** xác nhận logo/favicon,
5 vai trò, desktop/mobile và đăng nhập ở 1440/390/360px. Kiểm thử dùng API SQLite riêng
cổng 8004, frontend 5176; chạy lại bằng `pnpm run test:brand`, không dùng dữ liệu thật.
Đã xem ảnh QA: [đăng nhập mobile](docs/screenshots/branding/login-390.png),
[admin](docs/screenshots/branding/admin-desktop.png),
[đại lý mobile](docs/screenshots/branding/retailer-mobile.png).
Android assemble/lint/test APK và 23 JVM tests đạt; **chưa kiểm thử UI/icon Android trên thiết bị thật**.
[APK cập nhật](distriflow/artifacts/DistriFlow-Shipper-debug.apk),
[metadata/checksum](distriflow/artifacts/shipper-build.json).

## 29. Rút gọn nội dung giao diện và bỏ tên cá nhân khỏi logo

Đã bỏ subtitle mô tả lặp dưới tiêu đề trang, lời chào/đoạn giới thiệu chung, thông tin
kỹ thuật nguồn database trên dashboard và các menu chưa hoạt động. Câu chữ nhập–xuất,
phân quyền và thông báo trống được rút ngắn; thông tin SKU/kho/đối tác trên chứng từ,
điều kiện xác nhận, cảnh báo mất kết nối và mất phiếu chưa lưu vẫn giữ.

Không xóa dữ liệu mẫu trong database hoặc biến chúng thành hàng thật. Không đổi tên
SKU, tài khoản, mật khẩu, API contract hay trạng thái nghiệp vụ. Việc bỏ từ ngữ thử nghiệm
trên giao diện không có nghĩa hệ thống đã được nghiệm thu production.

Logo mới: [logo-tth-clean.png](distriflow/frontend/public/logo-tth-clean.png).
Ảnh gốc `logo-tth.png` được giữ nguyên. Bản mới được chỉnh bằng **ImageGen built-in**;
prompt: “Xóa dòng tên Tuấn · Toàn · Huy cùng hai nét trang trí hai bên, phục hồi nền;
giữ nguyên biểu trưng, màu sắc và chữ TTH Logistics, không thêm nội dung.”
Đã xem ảnh kết quả và thay toàn bộ đường dẫn hiển thị/favicons/ảnh Android sang bản mới.
Nhãn accessible và dòng chữ cạnh logo chỉ còn **TTH Logistics**.

Android cập nhật **0.2.2-debug, versionCode 4**; bỏ hậu tố Test ở tên hiển thị nhưng vẫn
giữ cờ debug trong version/metadata và tài liệu cài đặt. Không coi đây là APK release.
Build/lint và 23 JVM tests đạt; chưa kiểm chứng UI trên thiết bị thật.
Web build/type-check và 6 browser tests nhận diện desktop/mobile đạt; test kiểm tra
không còn tagline, từ demo và đoạn phụ dưới tiêu đề trang trên các cổng được kiểm tra.

## 30. Popup thông báo và phân trang theo vai trò — 02/12/2026

Đã bổ sung bộ phản hồi dùng chung trong `frontend/src/shared/feedback` và
`frontend/src/shared/components`; giữ nguyên backend, PostgreSQL, tài khoản, mật khẩu
và quy tắc nhập–xuất–bàn giao. Không thêm dữ liệu nghiệp vụ trong lần sửa này.

| Cổng | Danh sách được phân trang |
| --- | --- |
| Admin/kho | Tài khoản–đối tác, phạm vi tài khoản, cung ứng SKU, sản phẩm, vị trí, kho, phiếu nhập/xuất, tồn kho, giao dịch, bàn giao |
| Điều phối | Phiếu phân bổ, phân công hiện tại và bàn giao trong quyền được cấp |
| Nhà cung cấp | Phiếu nhập của nhà cung cấp |
| Đại lý | Danh mục sản phẩm, phiếu xuất đã gửi, phiếu theo dõi |
| Shipper web | Danh sách nhiệm vụ và lịch sử đã bàn giao |
| Shipper Android | Danh sách nhiệm vụ/lịch sử theo tab, 10/20/50 dòng |

### Phân trang

- Web mặc định 10 dòng; có 10/20/50, Trước/Sau, trang hiện tại/tổng trang và khoảng kết quả.
- Đổi bộ lọc hoặc số dòng quay về trang đầu. Xóa dữ liệu ở trang cuối tự lùi về trang hợp lệ.
- Điều phối: “Chọn tất cả trên trang” chỉ tác động trang đang xem; lựa chọn ở trang khác vẫn giữ.
- Chi tiết chứng từ, các dòng phiếu đang soạn, bản đồ kệ và widget tổng quan không chia trang:
  cần giữ toàn bộ ngữ cảnh để kiểm nhận, rà phiếu hoặc đọc sơ đồ.
- **Hiện phân trang tại client trên danh sách API đã giới hạn theo quyền.** Không có
  SQL `LIMIT/OFFSET`, không giảm lượng dữ liệu API tải về. Khi dữ liệu lớn cần bổ sung
  pagination phía server và cập nhật contract; không coi lần sửa này đã tối ưu truy vấn lớn.

### Thông báo và xác nhận

- Popup kết quả thành công, lỗi API, lỗi kiểm tra dữ liệu và cảnh báo; có nút đóng,
  tự ẩn sau 6 giây (lỗi 12 giây), tối đa 4 popup đồng thời, chống lặp cùng thông báo.
- Chuông ở cả 5 cổng web mở lịch sử tối đa 30 thông báo thao tác trong bộ nhớ phiên,
  đánh dấu đã đọc, đóng bằng Escape/bấm ngoài. Đổi tài khoản xóa lịch sử này.
  Admin vẫn có liên kết việc cần xử lý lấy từ API trong phạm vi được cấp.
- Xóa tài khoản, tạo đủ vị trí kệ, hủy phiếu xuất và chốt bàn giao kho dùng hộp xác nhận
  chung. Nút mặc định là Hủy; Escape/đổi trang không gửi lệnh.
- Chỉ báo thành công sau khi API trả kết quả hợp lệ. Mất kết nối hoặc phản hồi POST
  không đọc được báo **chưa xác định kết quả**, giữ khóa retry; không giả định đã lưu.
  Điều phối có phiếu lỗi hiển thị cảnh báo kết quả từng phần, không chỉ báo thành công.
- Android dùng Toast sau kết quả thành công và dialog khi lỗi; giữ cảnh báo chưa đồng bộ.
  **Chưa có push nền, WebSocket, email hoặc lịch sử thông báo lưu PostgreSQL.** Chuông
  web là lịch sử thao tác của phiên hiện tại, không phải hộp thư nghiệp vụ liên tài khoản.

### Kiểm chứng và cách chạy lại

- Frontend: type-check/build đạt, **42 unit tests** đạt; kiểm tra đổi trang, lọc, xóa trang
  cuối, giới hạn/timer thông báo, hủy xác nhận và retry cùng khóa khi chưa rõ kết quả.
- **39 browser tests**: 6 nhận diện/responsive, 20 luồng nghiệp vụ/quyền, 13 phân trang/
  phản hồi. Kiểm tra đủ admin, dispatch, supplier, retailer, shipper; popup và chuông
  trên màn hình 390px; Hủy/Escape không gửi lệnh. Đã xem ảnh QA popup mobile.
- Chạy từ `distriflow/frontend`: `pnpm run test:unit`, `pnpm run test:feedback`,
  `pnpm run build`. Browser suite dùng API SQLite riêng 8004 và frontend 5176;
  dữ liệu 25 dòng giả lập chỉ tồn tại trong trình duyệt kiểm thử, không ghi vào kho thật.
- Android **0.3.0-debug, versionCode 5**: assemble APK/app test, lint và **29 JVM tests**
  đạt. Còn cảnh báo toolchain/SDK đã pin; chưa chạy UI/camera trên thiết bị Android.
  [APK](distriflow/artifacts/DistriFlow-Shipper-debug.apk),
  [checksum và trạng thái kiểm chứng](distriflow/artifacts/shipper-build.json).

Sites được dùng ở chế độ local theo cấu trúc dự án; không publish hoặc đổi hosting.
