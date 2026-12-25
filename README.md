# DistriFlow — báo cáo triển khai PostgreSQL

Mã nguồn: [distriflow](./distriflow). Báo cáo nằm ngoài folder code. Cập nhật ngày 25/12/2026.

**Làm mới giao diện web — mục 46:** nền navy/teal có họa tiết kho vận, sidebar tối,
tiêu đề nổi bật; bảng và form vẫn nền trắng. Không thay đổi nghiệp vụ hoặc dữ liệu.

**Mobile quét nhập — mục 45:** APK Android riêng, dùng phiên chỉ quét của tài khoản
admin; tiến trình 0/100 → 1/100 → 100/100. Admin web theo dõi, không còn form quét nhập.

**Quy cách kho hiện hành — mục 44:** 20 kệ × 5 tầng × 100 ô = 10.000 ô,
mỗi ô một Thùng. Các mô tả 800 ô, sức chứa 500–900 hoặc một SKU/một vị trí ở phần
lịch sử đã được thay thế; địa chỉ/tồn cũ được giữ riêng, không tự di chuyển.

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
4. Vào **Tài khoản & phạm vi**, gán kho cho admin/shipper; gán kho và đúng tổ chức cho supplier/retailer. Tài khoản được thay đổi cần đăng nhập lại.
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

Đối chiếu trực tiếp ngày **13/12/2026** trên schema `public`: **34 bảng vật lý**, **192 cột**, **59 FOREIGN KEY**. Trong đó có 33 bảng ứng dụng (bao gồm bảng hạ tầng/legacy) và 1 bảng `alembic_version`. Migration `20261213_16` đang ở `head`; Alembic check không phát hiện lệch model/schema. Không chèn dữ liệu mẫu khi kiểm tra. Bảng mới `user_avatars` được mô tả ở mục 66; các số đếm cũ bên dưới thuộc lịch sử triển khai.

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
| `notification_reads` | Trạng thái đã đọc theo tài khoản và sự kiện. | `user_id, event_id` |
| `command_receipts` | Chống lặp lệnh và replay kết quả. | `id` |
| `stock_movements` | Lịch sử tồn legacy. | `id` |
| `idempotency_requests` | Chống lặp legacy. | `id` |
| `alembic_version` | Phiên bản schema. | `version_num` |

### ERD tổng thể và giới hạn được ghi đúng thực tế

[Mở ERD toàn bộ 34 bảng](./docs/diagrams/erd-full.svg). Các file [DOT](./docs/diagrams/erd-full.dot) và [Mermaid](./distriflow/contracts/database.erd.mmd) có thể chỉnh sửa/tái xuất.

`pickup_tasks.warehouse_name`, `pickup_tasks.shipper_id`, `outbound_requests.shipper_id` và các actor/object ID dạng chuỗi **chưa có FK vật lý** nếu không được liệt kê trong metadata. ERD không tự nối chúng như đã có ràng buộc. `status`, `kind`, `side` là cột chuỗi, không phải PostgreSQL ENUM. Hai bảng legacy được giữ lại, không xóa lịch sử.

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
| Platform | Dashboard 30 ngày, audit API | Admin xem dashboard và audit |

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

Phiên đăng nhập, CSRF và hạn sử dụng. purpose=web giữ quyền thông thường; inbound-scanner giới hạn API chỉ quét nhập, không kế thừa quyền quản trị của tài khoản gốc.

| Cột | Kiểu PostgreSQL | NULL | Khóa | DEFAULT tại DB |
| --- | --- | --- | --- | --- |
| `token_hash` | `VARCHAR` | Không | PK | — |
| `user_id` | `VARCHAR` | Không | FK | — |
| `csrf_token` | `VARCHAR` | Không | — | — |
| `expires_at` | `TIMESTAMP` | Không | — | — |
| `purpose` | `VARCHAR(30)` | Không | — | 'web'::character varying |

Ràng buộc đã kiểm tra:

- PRIMARY KEY: `token_hash`.
- FOREIGN KEY `user_id` → `users(id)`.
- CHECK `ck_session_purpose`: `purpose::text = ANY (ARRAY['web'::character varying, 'inbound-scanner'::character varying]::text[])`.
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

### `cartons`

Mỗi dòng là một Thùng có QR riêng. slot_id UNIQUE là ô đang chiếm và được giải phóng khi xuất; location_id giữ địa chỉ lịch sử. Không backfill tồn cũ.

| Cột | Kiểu PostgreSQL | NULL | Khóa | DEFAULT tại DB |
| --- | --- | --- | --- | --- |
| `id` | `VARCHAR` | Không | PK | — |
| `code` | `VARCHAR(80)` | Không | UK | — |
| `sku_id` | `VARCHAR` | Không | FK | — |
| `warehouse_id` | `VARCHAR` | Không | FK | — |
| `inbound_line_id` | `VARCHAR` | Không | FK | — |
| `location_id` | `VARCHAR` | Có | FK | — |
| `balance_id` | `VARCHAR` | Có | FK | — |
| `outbound_line_id` | `VARCHAR` | Có | FK | — |
| `state` | `VARCHAR` | Không | — | — |
| `inbound_scanned_at` | `TIMESTAMP` | Có | — | — |
| `inbound_scanned_by` | `VARCHAR` | Có | FK | — |
| `outbound_scanned_at` | `TIMESTAMP` | Có | — | — |
| `outbound_scanned_by` | `VARCHAR` | Có | FK | — |
| `slot_id` | `VARCHAR` | Có | FK, UK | — |

Ràng buộc đã kiểm tra:

- PRIMARY KEY: `id`.
- FOREIGN KEY `balance_id` → `inventory_balances(id)`.
- FOREIGN KEY `inbound_line_id` → `inbound_lines(id)`.
- FOREIGN KEY `inbound_scanned_by` → `users(id)`.
- FOREIGN KEY `location_id` → `storage_locations(id)`.
- FOREIGN KEY `outbound_line_id` → `outbound_lines(id)`.
- FOREIGN KEY `outbound_scanned_by` → `users(id)`.
- FOREIGN KEY `sku_id` → `skus(id)`.
- FOREIGN KEY `warehouse_id` → `warehouses(id)`.
- FOREIGN KEY `slot_id` → `storage_locations(id)`.
- UNIQUE: `code`.
- UNIQUE: `slot_id`.
- CHECK `ck_carton_active_slot`: `slot_id IS NULL OR location_id IS NOT NULL AND location_id::text = slot_id::text AND (state::text = ANY (ARRAY['stocked'::character varying, 'reserved'::character varying, 'quarantined'::character varying]::text[]))`.
- CHECK `ck_carton_state`: `state::text = ANY (ARRAY['expected'::character varying, 'received'::character varying, 'quarantined'::character varying, 'stocked'::character varying, 'reserved'::character varying, 'issued'::character varying]::text[])`.
- INDEX `ix_cartons_balance_id`: `balance_id`.
- INDEX `ix_cartons_inbound_line_id`: `inbound_line_id`.
- INDEX `ix_cartons_outbound_line_id`: `outbound_line_id`.
- INDEX `ix_cartons_sku_id`: `sku_id`.
- INDEX `ix_cartons_warehouse_id`: `warehouse_id`.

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
| `carton_tracking` | `BOOLEAN` | Không | — | false |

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

### `notification_reads`

Trạng thái đã đọc thông báo của từng tài khoản; khóa ghép user_id/event_id chống ghi trùng. Nội dung được chiếu từ sự kiện audit đã commit theo quyền hiện tại.

| Cột | Kiểu PostgreSQL | NULL | Khóa | DEFAULT tại DB |
| --- | --- | --- | --- | --- |
| `user_id` | `VARCHAR` | Không | PK, FK | — |
| `event_id` | `VARCHAR` | Không | PK, FK | — |
| `read_at` | `TIMESTAMP` | Không | — | — |

Ràng buộc đã kiểm tra:

- PRIMARY KEY: `user_id, event_id`.
- FOREIGN KEY `event_id` → `audit_logs(id)`.
- FOREIGN KEY `user_id` → `users(id)`.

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

Phiếu xuất cho đại lý (owner_id là bên nhận), phương án shipper, trạng thái/version và ba mốc giao nhận kèm người xác nhận. Xuất kho không đồng nghĩa hoàn thành đơn.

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
| `destination_arrived_at` | `TIMESTAMP` | Có | — | — |
| `destination_arrived_by` | `VARCHAR` | Có | FK | — |
| `delivered_at` | `TIMESTAMP` | Có | — | — |
| `delivered_by` | `VARCHAR` | Có | FK | — |
| `received_at` | `TIMESTAMP` | Có | — | — |
| `received_by` | `VARCHAR` | Có | FK | — |
| `carton_tracking` | `BOOLEAN` | Không | — | false |

Ràng buộc đã kiểm tra:

- PRIMARY KEY: `id`.
- FOREIGN KEY `delivered_by` → `users(id)`.
- FOREIGN KEY `destination_arrived_by` → `users(id)`.
- FOREIGN KEY `received_by` → `users(id)`.
- FOREIGN KEY `owner_id` → `organizations(id)`.
- FOREIGN KEY `warehouse_id` → `warehouses(id)`.
- UNIQUE: `code`.
- CHECK `ck_delivery_arrival_actor`: `destination_arrived_at IS NULL) = (destination_arrived_by IS NULL`.
- CHECK `ck_delivery_arrival_first`: `delivered_at IS NULL OR destination_arrived_at IS NOT NULL AND delivered_at >= destination_arrived_at`.
- CHECK `ck_delivery_delivered_actor`: `delivered_at IS NULL) = (delivered_by IS NULL`.
- CHECK `ck_delivery_received_actor`: `received_at IS NULL) = (received_by IS NULL`.
- CHECK `ck_delivery_received_last`: `received_at IS NULL OR delivered_at IS NOT NULL AND received_at >= delivered_at`.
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

### `sku_locations`

Liên kết một SKU/một vị trí của quy cách cũ; chỉ giữ lịch sử, không dùng xếp ô một Thùng mới.

| Cột | Kiểu PostgreSQL | NULL | Khóa | DEFAULT tại DB |
| --- | --- | --- | --- | --- |
| `id` | `VARCHAR` | Không | PK | — |
| `warehouse_id` | `VARCHAR` | Không | FK | — |
| `sku_id` | `VARCHAR` | Không | FK | — |
| `location_id` | `VARCHAR` | Không | FK, UK | — |

Ràng buộc đã kiểm tra:

- PRIMARY KEY: `id`.
- FOREIGN KEY `location_id` → `storage_locations(id)`.
- FOREIGN KEY `sku_id` → `skus(id)`.
- FOREIGN KEY `warehouse_id` → `warehouses(id)`.
- UNIQUE: `location_id`.
- UNIQUE: `warehouse_id, sku_id`.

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

Vị trí: layout 2 gồm 20 kệ × 5 tầng × 100 ô, một Thùng/ô; layout 1 giữ địa chỉ cũ. is_blocked khóa nhập/xếp mới, không giữ tồn hay ngăn xuất; version chống sửa đồng thời.

| Cột | Kiểu PostgreSQL | NULL | Khóa | DEFAULT tại DB |
| --- | --- | --- | --- | --- |
| `id` | `VARCHAR` | Không | PK | — |
| `warehouse_id` | `VARCHAR` | Không | FK | — |
| `code` | `VARCHAR` | Không | — | — |
| `rack_row` | `INTEGER` | Có | — | — |
| `rack_level` | `INTEGER` | Có | — | — |
| `rack_bay` | `INTEGER` | Có | — | — |
| `rack_depth` | `INTEGER` | Có | — | — |
| `layout_version` | `INTEGER` | Không | — | 1 |
| `is_blocked` | `BOOLEAN` | Không | — | false |
| `version` | `INTEGER` | Không | — | 1 |

Ràng buộc đã kiểm tra:

- PRIMARY KEY: `id`.
- FOREIGN KEY `warehouse_id` → `warehouses(id)`.
- UNIQUE: `warehouse_id, code`.
- UNIQUE: `warehouse_id, layout_version, rack_row, rack_level, rack_bay, rack_depth`.
- CHECK `ck_storage_layout_version`: `layout_version = ANY (ARRAY[1, 2])`.
- CHECK `ck_storage_rack_coordinate`: `rack_row IS NULL AND rack_level IS NULL AND rack_bay IS NULL AND rack_depth IS NULL OR rack_row IS NOT NULL AND rack_level IS NOT NULL AND rack_bay IS NOT NULL AND rack_depth IS NOT NULL AND rack_depth = 1 AND (layout_version = 1 AND rack_row >= 1 AND rack_row <= 8 AND rack_level >= 1 AND rack_level <= 10 AND rack_bay >= 1 AND rack_bay <= 10 OR layout_version = 2 AND rack_row >= 1 AND rack_row <= 20 AND rack_level >= 1 AND rack_level <= 5 AND rack_bay >= 1 AND rack_bay <= 100)`.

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

Tài khoản, hash đăng nhập, bản mật khẩu mã hóa tùy chọn để admin xác thực lại khi xem, vai trò. Kho vận hành được xác định ở cấp hệ thống, không lưu trên tài khoản. Không lưu mật khẩu nguyên văn.

| Cột | Kiểu PostgreSQL | NULL | Khóa | DEFAULT tại DB |
| --- | --- | --- | --- | --- |
| `id` | `VARCHAR` | Không | PK | — |
| `username` | `VARCHAR` | Không | UK | — |
| `password_hash` | `VARCHAR` | Không | — | — |
| `role` | `VARCHAR` | Không | — | — |
| `active` | `BOOLEAN` | Không | — | — |
| `display_name` | `VARCHAR` | Có | — | — |
| `deleted_at` | `TIMESTAMP` | Có | — | — |
| `version` | `INTEGER` | Không | — | 1 |
| `password_ciphertext` | `VARCHAR` | Có | — | — |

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

## 31. Gộp role điều phối vào admin — 03/12/2026

Theo yêu cầu mới, hệ thống còn **4 role**: `WAREHOUSE_ADMIN`, `SUPPLIER`,
`RETAILER_OWNER`, `SHIPPER`. Admin quản lý kho và điều phối trên cùng cổng `/admin`;
menu **Điều phối vận chuyển** và module/API dispatch vẫn giữ, chỉ bỏ role điều phối riêng.
Quyết định này thay thế danh sách 5 tác nhân trong đặc tả Excel ban đầu; chỉ đối chiếu
file đặc tả theo hướng dẫn Spreadsheets, không sửa workbook. Sites dùng ở chế độ local,
không đăng ký hoặc publish website mới.

### Tài khoản và chuyển đổi

- Migration `20261203_07` chuyển mọi tài khoản `DISPATCH_MANAGER` thành `WAREHOUSE_ADMIN`,
  tăng version, thu hồi phiên cũ và ghi audit `account.role.merge` trong cùng giao dịch.
- Giữ nguyên ID, username, mật khẩu/hash, trạng thái hoạt động/xóa mềm, phạm vi kho,
  liên kết và lịch sử. Tài khoản tên `dispatch` cũ vẫn đăng nhập bằng mật khẩu cũ,
  nhưng có đầy đủ quyền admin trong kho đã gán. Không gộp hai ID thành một hoặc xóa tài khoản.
- Đã chuyển **1 tài khoản** trên PostgreSQL đang dùng; lúc chuyển không có phiên cũ
  của tài khoản này. Đã so sánh trước/sau: các trường tài khoản khác không đổi; số lượng
  bản ghi nghiệp vụ giữ nguyên; thêm đúng một log đổi role.
- `accounts.local.json` chỉ thay trường role tương ứng, không thay mật khẩu. Cấu hình
  khởi tạo SQLite không tạo dispatch riêng nữa; import tài khoản từ SQLite cũ chuyển
  role cũ sang admin để tránh tái tạo role đã bỏ trên database mới.
- Role cũ không còn trong backend `ROLE_ACCESS`, frontend portal guard hay nhãn role.
  Supplier/đại lý/shipper vẫn không được gọi API quản trị hoặc truy cập kho ngoài phạm vi.
- Migration không tự downgrade: không thể đoán an toàn quyền nào cần thu hồi sau khi
  tài khoản đã thao tác dưới quyền admin. Cần rà soát quyền cụ thể nếu muốn đổi ngược.

### Kiểm chứng

- Backend SQLite: **96 passed, 4 skipped**; test điều kiện PostgreSQL/concurrency không
  được tính là đã chạy trong suite SQLite. Có cảnh báo deprecation hiện hữu.
- PostgreSQL riêng `distriflow_module_tests`: **12 passed** cho access và migration;
  kiểm tra giữ mật khẩu/phạm vi, tài khoản bị khóa không tự mở lại, chỉ thu hồi phiên
  của tài khoản đổi role, audit đúng một lần và không đổi nhiệm vụ hiện có.
- Web: type-check, build và **42 unit tests** đạt; **36 browser tests** đạt cho 4 role,
  cả luồng nhập → xuất → điều phối bởi admin → shipper → kho chốt bàn giao, responsive,
  popup và phân trang. Các fixture không còn tạo role dispatch riêng.
- Đã đăng nhập API thật qua proxy web cho cả `admin` và username cũ `dispatch`: trả
  `WAREHOUSE_ADMIN`, có quyền điều phối/bàn giao/quản lý tài khoản; đăng xuất các phiên
  kiểm tra ngay sau đó. Không đưa mật khẩu/token vào báo cáo hoặc đầu ra công cụ.
- Ruff chưa có trong môi trường nên chưa chạy Python lint. Không thay đổi Android,
  API schema hay bảng nghiệp vụ; `docs/database-schema.json` và `docs/database-status.json`
  cập nhật revision/tình trạng quan sát thực tế.

Để áp dụng ở môi trường khác: chạy `python -m app.setup.migrate` từ `backend`, khởi động
lại backend, tải lại frontend và đăng nhập lại. Không chạy seed để áp dụng thay đổi role.

## 32. Tự đồng bộ dữ liệu giữa các tài khoản — 03/12/2026

Rà soát ban đầu: chưa có WebSocket, SSE hoặc polling tự động; dữ liệu chỉ tải khi mở
trang, bấm Làm mới hoặc sau thao tác của chính phiên đó. Popup/chuông ở mục 30 không
phải thông báo liên tài khoản. Đã bổ sung đồng bộ cho các màn hình nghiệp vụ hiện có.

| Phạm vi | Cơ chế cập nhật khi đang sử dụng |
| --- | --- |
| Admin | Phiếu nhập/xuất, điều phối, đối chiếu/bàn giao, dashboard, danh mục/cung ứng, tài khoản/phạm vi, tồn/giao dịch và bản đồ vị trí |
| Nhà cung cấp | Trạng thái phiếu nhập và các mã hàng được admin cấp |
| Đại lý | Danh mục, tồn khả dụng, phiếu xuất/tiến độ; cập nhật khả dụng của phiếu đang soạn mà không tự sửa số lượng |
| Shipper web | Nhiệm vụ được giao, tiến độ đối chiếu, xác nhận kho và trạng thái biên nhận |
| Shipper Android | Đọc lại nhiệm vụ mỗi 5 giây khi Activity đang mở, không nhập liệu/quét/xác nhận và không còn lệnh chưa rõ kết quả |

### Backend và frontend

- `GET /api/v1/realtime/events`: SSE dùng cookie phiên HttpOnly hiện hành, không đưa
  token vào URL. Mỗi vòng kiểm tra xác thực lại phiên/tài khoản và tính fingerprint
  từ các projection REST **đã lọc theo quyền/phạm vi hiện có**, không dùng bộ đếm audit
  toàn hệ thống. Chỉ gửi tên nhóm dữ liệu thay đổi, không gửi chứng từ, mật khẩu hoặc token.
- Server kiểm tra khoảng **3 giây/lần**, sau đó phát tín hiệu; frontend tải lại nhóm
  liên quan qua API sẵn có. Đây là **near-realtime**, độ trễ còn phụ thuộc truy vấn/mạng,
  không cam kết tức thời dưới một giây. `GET /api/v1/realtime/revision` hỗ trợ kiểm tra
  fingerprint có xác thực, mô tả trong `contracts/openapi.json`.
- Mỗi lần kiểm tra dùng một DB session ngắn và đóng trước khi chờ; stream có thời hạn
  120 giây rồi nối lại. Không có event bus chỉ nằm trong RAM của một worker, nên các
  worker/instance cùng đọc PostgreSQL vẫn nhận ra thay đổi đã commit.
- `shared/realtime/client.ts` quản lý một SSE cho mỗi tab đang hoạt động; đóng khi ẩn
  tab/mất mạng/đăng xuất, tự nối lại với backoff tối đa 30 giây. Handshake luôn làm mới
  dữ liệu để bù thay đổi trong lúc mất kết nối, không cần lưu lịch sử event để replay.
- `useLiveRefresh` gom các tín hiệu, cập nhật nền không remount trang, giữ bộ lọc/phân
  trang/lựa chọn hợp lệ. Hoãn khi có lệnh đang gửi, popup xác nhận, modal chọn số lượng,
  form kiểm nhận chưa xong hoặc phiếu xuất đang chờ xác định kết quả. Không tự gửi lệnh.
- Form kiểm nhận chỉ reset theo ID/version phiếu, không reset vì danh sách khác đổi.
  Khi ghi chú/số lượng còn chỉnh dở, hiển thị có cập nhật đang chờ; người dùng hoàn tất
  hoặc bỏ phần đang chỉnh để đồng bộ. Backend vẫn kiểm tra version và giữ/chốt tồn.
- Chuông có trạng thái kết nối và thông báo khi nhóm phiếu/nhiệm vụ thực sự thay đổi,
  giảm lặp theo nhóm trong 15 giây; lịch sử vẫn chỉ ở RAM của phiên. Thu hồi phiên hoặc
  khóa tài khoản sẽ kết thúc stream và đưa web về đăng nhập.

### Android và giới hạn

APK mới **0.4.0-debug, versionCode 6** tự đọc nhiệm vụ khi ứng dụng ở foreground, so
sánh dữ liệu rồi mới vẽ lại. Không làm mất ô mã kiện đang nhập, không vẽ lại dưới popup
xác nhận và không tự retry POST chưa rõ kết quả. Mất đồng bộ đánh dấu dữ liệu không
còn mới, khóa thao tác cần xác nhận; nhận lại dữ liệu hợp lệ mới mở lại.

**Chưa có FCM/Web Push khi đóng app, email/SMS, inbox thông báo lưu PostgreSQL hoặc
offline queue bền vững.** Polling Android không phải push nền. Web ẩn tab tạm ngưng và
tải lại khi mở. Đồng bộ là trạng thái mới nhất, không phải một bản tin cho mọi bước
trung gian trong cùng khoảng 3 giây. Các biểu mẫu vẫn được kiểm tra lại trên server.

Không thay dữ liệu kho, tài khoản hoặc bảng DB cho tính năng này. Chưa đo tải lớn:
fingerprint hiện đọc projection danh sách, sẽ cần tối ưu/outbox khi số bản ghi hoặc
người dùng tăng. Reverse proxy triển khai thật cần cho phép SSE, tắt buffering/cache
và không cắt stream quá sớm; môi trường local được kiểm tra qua proxy Vite.

### Kiểm chứng

- Backend: **107 passed, 4 skipped** trong SQLite; **11 test realtime đạt trên PostgreSQL**
  riêng. Kiểm tra 4 role, fingerprint ổn định/không lộ nội dung, kho/nhiệm vụ khác,
  cookie auth, SSE header, thay đổi dữ liệu và thu hồi phiên/khóa tài khoản.
- Web: **49 unit tests**, type-check/build đạt; **41 browser tests** tổng cộng, gồm
  **5 browser test realtime nhiều phiên**
  cho gửi/duyệt nhập, giữ form đang sửa, danh mục/tồn đại lý, mất mạng–nối lại, điều phối–
  quét–chốt bàn giao và thu hồi phiên; chạy cùng bộ kiểm thử nghiệp vụ/popup/phân trang
  bằng `pnpm run test:feedback`. Dùng SQLite/cổng 8004–5176 riêng, không seed vào kho thật.
- Android assemble/app test APK, lint và **29 JVM tests** đạt; **chưa kiểm chứng UI,
  polling, camera trên thiết bị Android**. Ruff chưa có trong môi trường; không tự nâng
  thư viện/toolchain để chạy lint. [APK](distriflow/artifacts/DistriFlow-Shipper-debug.apk),
  [metadata/checksum](distriflow/artifacts/shipper-build.json).


## 33. Hoàn thành giao hàng phải có xác nhận của đại lý

Cập nhật theo yêu cầu ngày 03/12/2026: mở rộng từ bàn giao tại kho sang giao cho đại lý. Quy tắc mới thay thế giới hạn kết thúc tại kho trong đặc tả cũ. Không triển khai thanh toán, COD hoặc GPS.

### Luồng và tác động tồn kho

| Trạng thái | Người thực hiện | Ý nghĩa | Tác động tồn |
| --- | --- | --- | --- |
| `packed` | Kho | Đã đóng kiện, chờ bàn giao | Chỉ giữ hàng |
| `handed_over` | Shipper nhận tại kho và kho xác nhận | Đã xuất kho, đang giao; **chưa hoàn thành đơn** | Ghi xuất đúng một lần |
| `destination_arrived` | Shipper được phân công | Tự khai báo đã đến đại lý, không phải bằng chứng GPS | Không thay đổi |
| `delivered` | Shipper được phân công | Đã giao hàng, chờ đại lý kiểm tra/xác nhận | Không thay đổi |
| `completed` | Tài khoản đại lý thuộc bên nhận của phiếu | Đại lý đã xác nhận nhận đủ; đơn hoàn thành | Không thay đổi |

```mermaid
stateDiagram-v2
    direction LR
    [*] --> packed
    state "Đã đóng kiện" as packed
    state "Chờ kho xác nhận" as pendingConfirmations
    state "Đã xuất kho - Đang giao" as handedOver
    state "Đã đến đại lý" as destinationArrived
    state "Đã giao - Chờ đại lý" as delivered
    state "Hoàn thành" as completed
    packed --> pendingConfirmations: Shipper nhận hàng
    pendingConfirmations --> handedOver: Kho ghi xuất
    handedOver --> destinationArrived: Shipper đến nơi
    destinationArrived --> delivered: Shipper giao hàng
    delivered --> completed: Đại lý nhận hàng
    completed --> [*]
```

### Cấu trúc triển khai

- Backend tách riêng `backend/app/modules/delivery/{router,service,projections}.py`; không đưa logic giao hàng vào giao dịch trừ tồn.
- Mỗi bước kiểm tra role, phiếu thuộc phạm vi, version và thứ tự; shipper chỉ thao tác nhiệm vụ của chính mình. Đại lý chỉ xác nhận phiếu có `owner_id` thuộc tổ chức của mình và đúng kho. Admin/nhà cung cấp/shipper không xác nhận thay đại lý.
- Ghi thời điểm UTC bằng `timestamptz` và ID người xác nhận; audit trước/sau; cập nhật đồng thời task và phiếu xuất. Khóa task rồi khóa phiếu theo cùng thứ tự, chống cập nhật đồng thời. Gửi lại cùng Idempotency-Key trả kết quả cũ; lệnh mới trùng bước bị chặn.
- Mốc bàn giao tại kho và biên nhận vẫn được bảo toàn khi tiến sang bước giao đại lý; không tạo lại bút toán/biên nhận và không thay đổi tồn ở các mốc giao nhận.
- Realtime dùng các topic `tasks` và `outbound` hiện có: admin, shipper, đại lý nhận cập nhật theo phạm vi.

### API

| Endpoint POST | Quyền | Version gửi lên |
| --- | --- | --- |
| `/api/v1/pickup-tasks/{id}/destination-arrive` | `delivery.update` - SHIPPER được phân công | Task version |
| `/api/v1/pickup-tasks/{id}/delivery-confirm` | `delivery.update` - SHIPPER được phân công | Task version |
| `/api/v1/outbound-requests/{id}/confirm-receipt` | `delivery.receive` - RETAILER_OWNER bên nhận | Phiếu xuất version |

Body chỉ chứa `version`; không cho client tự khai người xác nhận hoặc thời gian. Cần cookie session, X-CSRF-Token, Idempotency-Key như các lệnh nghiệp vụ khác.

### Cách sử dụng

1. Kho thực hiện soạn, đóng kiện và phân công; shipper nhận việc, đến kho, đối chiếu kiện, xác nhận nhận. Kho xác nhận để ghi xuất như trước.
2. Trên web shipper hoặc APK **0.5.0-debug / versionCode 7**, mở nhiệm vụ, bấm **Tôi đã đến đại lý**, rồi **Xác nhận đã giao hàng**. Cả hai bước có popup xác nhận.
3. Đại lý mở **Quản lý phiếu xuất → Phiếu đã gửi → mã phiếu**, đối chiếu hàng thực nhận rồi bấm **Xác nhận đã nhận hàng**. Nút chỉ hiện khi shipper đã báo giao.
4. Admin xem trạng thái tại **Xuất kho** hoặc chi tiết **Phiếu bàn giao**; ba mốc và thời gian xác nhận hiển thị riêng. Shipper chỉ đưa đơn `completed` vào Lịch sử hoàn thành.

### PostgreSQL và ERD

Migration `20261203_08` đã áp dụng: thêm sáu cột nullable trên `outbound_requests`: `destination_arrived_at/by`, `delivered_at/by`, `received_at/by`. Ba cột `_by` là FK đến `users.id`; năm CHECK bảo đảm thời gian/người đi đôi và thứ tự đến → giao → nhận. Không tạo dữ liệu mẫu và không tự backfill xác nhận vào phiếu cũ.

- [ERD nhóm xuất kho](docs/diagrams/erd-outbound.svg), [ERD đầy đủ](docs/diagrams/erd-full.svg), [Mermaid](distriflow/contracts/database.erd.mmd).
- [Metadata PostgreSQL](docs/database-schema.json), từ điển chi tiết ở mục 11; [DDL bổ sung](distriflow/contracts/delivery-migration.sql), [OpenAPI](distriflow/contracts/openapi.json).
- Các phiếu cũ `handed_over` giữ nguyên đã xuất kho; phải xác nhận giao/nhận thật để chuyển hoàn thành. Phiếu legacy không liên kết đơn xuất/đại lý không được tự suy đoán bên nhận.

### Kiểm chứng

- Backend toàn bộ: 115 tests đạt, 5 bỏ qua (các kiểm thử riêng PostgreSQL); bộ delivery mới đạt 9/9 trên PostgreSQL, gồm hai lệnh đồng thời chỉ ghi một lần, quyền chéo, sai thứ tự/version, khóa tài khoản và replay.
- PostgreSQL: migration ở head `20261203_08`; `alembic check` không phát hiện lệch model/schema. Bộ delivery + realtime đạt 19 tests; delivery + schema-report đạt 12 tests (gồm case đồng thời bổ sung).
- Frontend: type-check/build và 49 unit tests đạt. 31 E2E module/phân trang/popup đạt; chỉ số Hoàn thành trên dashboard chỉ tính đơn có đại lý xác nhận. 5 E2E realtime đạt, có luồng thực trên database kiểm thử riêng từ nhập → xuất → shipper giao → đại lý nhận; ba phiên tự đồng bộ và tồn không bị trừ thêm.
- Android: assembleDebug, lintDebug, assembleDebugAndroidTest và 32 JVM tests đạt; APK đã cập nhật tại `distriflow/artifacts/DistriFlow-Shipper-debug.apk`. Chưa kiểm chứng UI/camera trên điện thoại thật; không tự cài lên thiết bị.

Giới hạn kiểm tra lint: frontend chưa có `eslint.config.*`, môi trường Python chưa cài Ruff nên hai lệnh lint này chưa chạy được; không coi là đã đạt lint. Android lintDebug đã đạt.

Sơ đồ trạng thái được giới hạn vào các bước có thật trong code; ERD sinh lại từ PostgreSQL thay vì thêm quan hệ suy đoán. Các kiểm thử nghiệp vụ không gửi phiếu thử vào database đang sử dụng.


## 34. Admin xem mật khẩu tài khoản được quản lý

Theo yêu cầu người dùng, admin có thể xem lại mật khẩu trong form sửa tài khoản shipper, nhà cung cấp và đại lý. Không hiển thị hash như mật khẩu và không tự đổi mật khẩu cũ để lấp trường trống.

### Cách sử dụng

- Vào **Tài khoản & đối tác → chọn nhóm → Sửa tài khoản → Xem mật khẩu hiện tại**.
- Nhập **mật khẩu của admin đang đăng nhập**, bấm **Xác thực và xem**. Mật khẩu tài khoản được chọn hiện ở ô chỉ đọc riêng, không điền vào ô Mật khẩu mới và không tự gửi lại khi lưu hồ sơ.
- Tự ẩn sau 30 giây, khi đổi tài khoản/đóng form/rời cửa sổ/tab. Có nút Ẩn mật khẩu. Khi tạo/đặt lại mật khẩu có thêm nút Hiện/Ẩn mật khẩu đang nhập.
- Với tài khoản chỉ còn hash, nút xem bị vô hiệu và hướng dẫn đặt lại một lần. Không thể khôi phục từ hash. Để trống Mật khẩu mới vẫn giữ nguyên mật khẩu hiện tại.

### Lưu trữ và quyền truy cập

- Đăng nhập vẫn dùng hash scrypt trong `users.password_hash`. Migration `20261203_09` thêm `users.password_ciphertext VARCHAR NULL` cho bản mã hóa có thể giải mã khi admin xác thực lại; không có backfill ngẫu nhiên trong migration.
- Bản mã hóa chứa ID tài khoản, kiểm tra khớp ID và hash đăng nhập khi giải mã. Nếu mật khẩu được đổi ngoài luồng hoặc khóa bị đổi, không hiển thị bản cũ; yêu cầu đặt lại. Xóa tài khoản sẽ xóa bản mã hóa, giữ nguyên lịch sử nghiệp vụ.
- `ACCOUNT_PASSWORD_KEY` cấu hình trong môi trường hoặc `backend/.env` đã bị Git bỏ qua; không đặt vào frontend, OpenAPI hay nhật ký. Không tự sinh khóa mỗi lần chạy server và không thay khóa cũ một cách tùy tiện. Giữ bản sao khóa riêng và kiểm soát quyền đọc cả database lẫn khóa.
- Mã hóa dùng Fernet của thư viện cryptography hiện có trong môi trường, được khai báo phụ thuộc để cài đặt nhất quán. Ai có khóa có thể giải mã; mất khóa thì không giải mã được, nhưng đăng nhập bằng hash vẫn hoạt động. [Tài liệu Fernet chính thức](https://cryptography.io/en/latest/fernet/).
- Đây là lựa chọn lưu bản mật khẩu có thể phục hồi theo yêu cầu quản trị, tăng rủi ro so với chỉ lưu hash. Không xem đây là cơ chế khôi phục an toàn tương đương hash một chiều. Khi triển khai qua mạng phải dùng HTTPS và bảo vệ khóa như một bí mật quản trị.

### API và audit

`POST /api/v1/directory/{user_id}/password/reveal`: body `version`, `admin_password`; yêu cầu cookie session, CSRF và quyền `accounts.manage`. Chỉ tài khoản trong ba nhóm được quản lý và đúng phạm vi kho; không xem mật khẩu admin hoặc tài khoản đã xóa. Giới hạn 5 lần xác thực sai trong 15 phút theo admin, lưu trong DB để không phụ thuộc bộ đếm một process.

- Chỉ endpoint xem mới trả mật khẩu; các API danh sách, CRUD, auth, realtime chỉ có cờ `passwordViewAvailable`, không có plaintext/ciphertext/hash.
- Phản hồi xem có `Cache-Control: no-store, private`; frontend dùng `cache: no-store`. Không đi qua command receipts, không lưu vào localStorage/sessionStorage hoặc thông báo.
- Ghi audit `directory.password.view` chỉ gồm người xem, tài khoản được xem và việc đã xem. Audit xác thực sai không chứa mật khẩu. Không ghi bản trả lời chứa bí mật vào bảng idempotency.

### Chuyển đổi local có kiểm chứng

`python -m app.setup.import_viewable_passwords` chỉ đọc `accounts.local.json` trên máy chủ, so mật khẩu với hash đăng nhập, chỉ nhập bản mã hóa khi khớp và chưa có bản lưu. Không đổi hash/mật khẩu đăng nhập, không nhập mật khẩu admin, không in bí mật ra console.

Lần áp dụng này: nhập **1 tài khoản `retailer`** có bản khớp. `pepsi` và `shipper` không có bản khớp theo username trong file nên giữ nguyên và không suy đoán mật khẩu. Mật khẩu tạo/đặt lại sau đó bằng giao diện hoặc CLI `app.manage` sẽ lưu bản mã hóa nếu có khóa cấu hình. Không tự sửa `accounts.local.json`.

### File và kiểm thử

- Backend: `directory/passwords.py`, schemas/router/service; `auth/models.py`; migration `20261203_09`; `setup/import_viewable_passwords.py`; CLI `manage.py`.
- Frontend: `AccountPasswordViewer.vue` tách biệt với `DirectoryPage.vue`; dữ liệu xem chỉ tồn tại trong RAM giao diện, không coi việc xem là thay đổi mật khẩu.
- Backend toàn bộ: **125 đạt, 5 bỏ qua**; bộ directory/password: **22 đạt**; riêng password **10 đạt trên PostgreSQL**. Kiểm tra xác thực/quyền/phạm vi, giữ mật khẩu khi sửa tên, reset, thiếu khóa/sai khóa, hash thay đổi, giới hạn sai, audit không lộ bí mật và import chỉ khi khớp.
- Frontend: type-check/build và **49 unit tests đạt**; E2E kiểm tra hiện/ẩn, xác thực sai/đúng, không sửa mật khẩu khi lưu tên, không lưu trình duyệt và tài khoản legacy không có mật khẩu giả.
- PostgreSQL ở head `20261203_09`, `alembic check` không phát hiện lệch model/schema. Metadata, từ điển ở mục 11, ERD và OpenAPI đã cập nhật; không tạo phiếu nghiệp vụ thử trên database đang sử dụng.
- Giới hạn lint có sẵn: chưa có `eslint.config.*` và chưa cài Ruff; không báo hai bước này đã đạt.


## 35. Làm mới giao diện đăng nhập (08/12/2026)

- Nền ảnh kho toàn màn hình, dùng ảnh sẵn có `frontend/public/retailer/warehouse.jpg`; lớp phủ xanh đậm để chữ dễ đọc, không phụ thuộc ảnh từ dịch vụ bên ngoài.
- Desktop bố cục hai cột: phần nhận diện TTH Logistics bên trái, form trắng bên phải. Mobile thu gọn phần giới thiệu, ưu tiên form; giữ logo đã làm sạch.
- Input có nhãn, icon, trạng thái focus và autocomplete. Nút hiện/ẩn mật khẩu là `type=button`, không gửi form; Enter vẫn đăng nhập. Khóa thao tác trong lúc gửi và chặn gửi lặp khi đang xử lý.
- Giữ API đăng nhập, phân quyền và điều hướng bốn vai trò; không thay tài khoản, mật khẩu hoặc dữ liệu PostgreSQL. Không thêm nút quên mật khẩu/đăng ký giả chưa có API.
- CSS đăng nhập nằm tại `frontend/src/features/auth/LoginPage.vue`, bỏ lớp theme đăng nhập cũ gây trùng lặp trong `portal-theme.css`; không đổi theme các cổng khác.
- Đã build/type-check, 49 unit tests và 7 E2E trình duyệt đạt. Kiểm tra nền/logo, bố cục 1440/1024/390/360px, đăng nhập bằng Enter, hiện/ẩn mật khẩu, lỗi API và đăng nhập bốn vai trò.
- Đã xem ảnh chụp: [desktop](docs/screenshots/branding/login-1440.png), [tablet](docs/screenshots/branding/login-1024.png), [mobile](docs/screenshots/branding/login-390.png). Web hiện phục vụ ở http://127.0.0.1:5173/login.

## 36. Bản đồ kho vị trí 2D (08/12/2026)

Vào **Tồn kho → Bản đồ 800 vị trí** bằng tài khoản quản trị kho.

- Mặc định là mặt bằng 2D: 8 hàng kệ × 10 cột tại tầng đang chọn, tương ứng 80 vị trí/tầng. Bộ chọn 10 tầng bao phủ đủ 800 vị trí kệ đơn, không nhân đôi chiều sâu.
- Giữ chế độ **Mặt đứng hàng**: chọn một trong 8 hàng để xem đồng thời 10 tầng × 10 cột. Tầng 10 ở trên, tầng 1 ở dưới.
- Trạng thái lấy từ API tồn kho hiện có, có màu, biểu tượng và nhãn: xanh lá = có hàng; vàng = có hàng đã giữ; đỏ/hồng = có hàng không khả dụng; trắng/xám = chưa ghi nhận hàng; nét đứt = tọa độ chưa khai báo. “Không khả dụng” là trạng thái của hàng tại vị trí, không khẳng định kệ bị hỏng hay bị khóa.
- Chú giải hiển thị số vị trí theo trạng thái trong toàn kho, bấm để lọc và bấm lần nữa để bỏ lọc. Một vị trí có nhiều trạng thái áp dụng ưu tiên không khả dụng → đã giữ → có hàng, không đếm trùng.
- Tìm theo mã vị trí, SKU, tên hàng hoặc chủ hàng trên toàn kho; có kết quả để chuyển tới đúng hàng/tầng. Các ô không phù hợp được làm mờ, không xóa hoặc đổi trạng thái dữ liệu.
- Bấm ô để xem mã, tọa độ, từng SKU, chủ hàng và số lượng tồn ghi sổ/khả dụng/đã giữ/không khả dụng theo đơn vị thực tế. Giữ vị trí đang chọn khi nhận cập nhật tồn kho trực tiếp.
- Khi tải lại lỗi, giữ dữ liệu thành công gần nhất và hiện cảnh báo có thể chưa cập nhật; không hiển thị lỗi thành kho trống. Điện thoại cuộn ngang riêng vùng bản đồ, không làm tràn trang; các ô dùng nút có nhãn và focus bàn phím.

Đây là **bố cục logic, không theo tỷ lệ đo đạc**. Khoảng cách giữa các hàng mang tính minh họa; không tự bịa cổng, khu vực nhập/xuất hoặc lối đi thực tế. Không đổi schema PostgreSQL, không di chuyển hàng, không tạo tồn kho. Khai báo vị trí còn thiếu vẫn cần thao tác và xác nhận riêng; tọa độ chưa khai báo không được coi là vị trí trống đã tồn tại.

### Cấu trúc phần thay đổi

- `frontend/src/features/inventory/RackMap.vue`: điều phối dữ liệu, hai chế độ xem, chọn tầng/hàng, tìm kiếm, lọc, thống kê và chi tiết; dùng API và cơ chế realtime sẵn có.
- `frontend/src/features/inventory/RackFloorPlan.vue`: thành phần vẽ mặt bằng 2D bằng Vue/CSS, chỉ phát sự kiện chọn vị trí, không tự ghi dữ liệu.
- `frontend/tests/e2e/rack-map.spec.ts`: kiểm tra màu, chi tiết, tìm xuyên tầng, tọa độ chưa khai báo, lỗi API, responsive và cập nhật qua nghiệp vụ nhập kho thật trong database kiểm thử riêng.
- `frontend/tests/e2e/modules-workflow.spec.ts`: cập nhật kiểm thử chế độ mặt đứng sau khi đổi chế độ mặc định sang mặt bằng 2D.

### Kết quả kiểm tra

- Type-check/build frontend thành công; **49 unit tests đạt**.
- Backend bản đồ kệ: **15 đạt, 1 bỏ qua** theo điều kiện môi trường của test hiện có.
- **6 E2E trình duyệt đạt**, gồm khởi tạo đúng 800 vị trí và nhập kho qua API thật để bản đồ đổi trạng thái mà không tải lại trang. Các lệnh nghiệp vụ thử chỉ chạy trên database cô lập, không tác động database đang sử dụng.
- Đã xem ảnh ở 1440px và 390px; kiểm tra không tràn trang ở 1440/1024/390/360px. Ảnh minh họa trạng thái dùng fixture giao diện riêng: [desktop](docs/screenshots/rack-map/floor-1440.png), [tablet](docs/screenshots/rack-map/floor-1024.png), [mobile](docs/screenshots/rack-map/floor-390.png).

## 37. Rút gọn nội dung giao diện (08/12/2026)

- Bỏ mô tả lặp lại dưới tiêu đề, lời chào và các đoạn giải thích thao tác đã rõ từ nút bấm trên trang đăng nhập, tài khoản/đối tác, danh mục, thiết lập kho, bàn giao, đại lý và shipper.
- Rút ngắn hướng dẫn phân bổ shipper, gán phạm vi, cấp SKU, nhập kho tự xếp vị trí và chọn số lượng xuất. Bản đồ kho giữ chú giải màu và ghi chú ngắn về sơ đồ quy ước, bỏ giải thích kỹ thuật lặp lại.
- Giữ nhãn trường, dữ liệu chủ hàng/kho, trạng thái, lỗi tải, thông báo thành công, điều kiện thao tác, cảnh báo mất phiếu nháp, mật khẩu, giữ/trừ tồn và xác nhận giao nhận.
- Chỉ sửa nội dung hiển thị trong 16 thành phần Vue; không đổi API, phân quyền, tài khoản hoặc dữ liệu PostgreSQL.
- Type-check/build và 49 unit tests đạt; 12 E2E đạt, gồm đăng nhập/giao diện bốn vai trò, responsive, bản đồ kho, xử lý lỗi và cập nhật tồn kho trực tiếp. Đã xem lại ảnh desktop sau khi rút gọn.

## 38. Thông báo nghiệp vụ hoạt động cho bốn vai trò (08/12/2026)

### Nguyên nhân và cách sửa

Chuông cũ chỉ lưu phản hồi thao tác trong RAM của phiên; thông tin realtime chủ yếu là thông báo chung. Riêng admin còn cộng số phiếu chờ xác nhận vào badge, nên không phản ánh số thông báo chưa đọc. Mở chuông tự đánh dấu đọc, tải lại trang mất lịch sử và không mở được đúng phiếu từ các cổng khác.

- Hộp thông báo mới chiếu từ các sự kiện nghiệp vụ đã commit trong `audit_logs`: tạo/duyệt/kiểm nhận/nhập kho, xử lý xuất, phân công/phản hồi shipper và các mốc giao nhận. Lịch sử đã lưu trước đây cũng hiện nếu còn thuộc phạm vi truy cập. Không tạo thông báo hoặc sự kiện giả.
- Admin chỉ thấy sự kiện thuộc kho; nhà cung cấp thấy phiếu nhập đúng đối tác; đại lý thấy phiếu xuất của mình; shipper thấy nhiệm vụ còn được phân công. Tái dùng phạm vi của API nghiệp vụ, kiểm tra lại cả khi đánh dấu đọc. Không trả payload audit, mật khẩu hay dữ liệu tổ chức khác.
- Hộp nghiệp vụ không lặp các thao tác do chính tài khoản thực hiện; phản hồi thao tác đó vẫn nằm ở phần **Thao tác trong phiên**. Popup báo thay đổi realtime không cộng thêm một lượt chưa đọc cho cùng sự kiện.
- `GET /api/v1/notifications?offset=0&limit=20` trả danh sách phân trang, tổng số và số chưa đọc; thứ tự thời gian giảm dần, ID sự kiện ổn định. Đọc danh sách không thay đổi dữ liệu.
- `POST /api/v1/notifications/read` nhận `ids` hoặc `all: true`, yêu cầu phiên và CSRF. Ghi idempotent bằng khóa ghép, hỗ trợ nhiều tab; không sửa chứng từ hoặc tồn kho. Đọc tất cả bao gồm các trang chưa mở.
- Thêm `notification_reads(user_id, event_id, read_at)` và migration **20261208_10**; hai FK tới `users` và `audit_logs`. Trạng thái đã đọc lưu riêng cho mỗi tài khoản, không mất khi tải lại trang/đăng nhập lại.
- Mở chuông không tự đánh dấu đọc. Bấm nội dung để đọc và mở đúng phiếu/nhiệm vụ; nút đánh dấu đọc riêng, đóng bằng Escape/ngoài hộp, có focus bàn phím. Deep link của shipper không kéo người dùng khỏi tab Quét mã khi nhận cập nhật tiếp theo.
- Tự tải lại theo sự kiện realtime; kiểm tra bổ sung mỗi 15 giây khi trang đang hiển thị để đồng bộ trạng thái đọc giữa các phiên và bù khoảng mất kết nối. Lỗi tải/ghi có thông báo và cho thử lại; không báo thành công giả hoặc thay dữ liệu lỗi bằng danh sách trống.

### Xác minh và triển khai

- Đã áp dụng migration trên PostgreSQL đang sử dụng; API đang chạy có cả hai endpoint, Alembic check không phát hiện lệch schema. Chỉ bổ sung bảng trạng thái đọc, không đổi mật khẩu, dữ liệu tồn hoặc trạng thái phiếu thực tế.
- Backend toàn bộ: **135 đạt, 5 bỏ qua** theo điều kiện môi trường; riêng thông báo **10 đạt trên PostgreSQL**. Bao phủ xác thực/CSRF, phạm vi đối tác/kho/nhiệm vụ, thu hồi quyền, không lộ audit, phân trang, đọc lặp, đọc tất cả và không đổi trạng thái phiếu.
- Frontend type-check/build, **50 unit tests**, **6 E2E** đạt: luồng thông báo thật giữa bốn tài khoản trong database kiểm thử riêng, mở đúng phiếu, lưu trạng thái đọc, không đếm trùng, giữ tab quét, lỗi API và mobile 390/360px.
- Đã xem ảnh [nhà cung cấp nhận kết quả duyệt](docs/screenshots/notifications/supplier-inbound-approved.png), [shipper nhận phân công](docs/screenshots/notifications/shipper-assigned.png) và [lỗi tải trên mobile](docs/screenshots/notifications/inbox-390.png). Các ảnh chỉ chứa dữ liệu kiểm thử.
- Metadata, từ điển dữ liệu, ERD tổng thể/hạ tầng và OpenAPI đã cập nhật: **31 bảng, 165 cột, 46 FK**. Phần đọc workbook theo skill Spreadsheets dùng để đối chiếu UC M10.01/UI15; không sửa workbook, không mở rộng sang email/push P1.
- Phạm vi lần này là thông báo **trong website** của bốn vai trò; không tự bật email, push hệ điều hành hoặc phát hành APK Android mới. Giới hạn lint có sẵn của repo không thay đổi.

## 39. Quét QR bằng camera cho shipper (08/12/2026)

### Sử dụng

1. Kho mở **Phiếu bàn giao → Chi tiết → Tem QR kiện hàng → In tem QR**. Mỗi tem chứa đúng mã kiện từ API, kèm mã phiếu và tên kho để đối chiếu. QR không chứa mật khẩu, quyền truy cập hoặc lệnh xác nhận.
2. Shipper chọn nhiệm vụ, **Nhận nhiệm vụ → Tôi đã đến kho → Quét mã → Mở camera quét QR**. Cho phép camera, ưu tiên camera sau; đưa tem vào khung. Sau mỗi mã, camera dừng để chờ đối chiếu. Bấm mở camera để quét kiện tiếp theo.
3. Có thể nhập mã kiện thủ công khi camera không hoạt động. Khi đủ kiện, shipper vẫn phải bấm **Xác nhận nhận hàng**; quét QR không tự xác nhận, không tự ghi xuất hoặc hoàn tất đơn.

### Cách triển khai và kiểm soát

- `features/shipper/QrCamera.vue` quản lý camera/video và giải mã QR ngay trên thiết bị. Không tải hình lên máy chủ, không lưu hình hoặc kết quả nghiệp vụ vào localStorage; không tự mở camera khi vào trang.
- Camera dừng khi chuyển tab/nhiệm vụ/phiên bản, rời trang, ẩn trang, mất mạng, đủ kiện hoặc đang xử lý. Hủy trong lúc chờ quyền camera vẫn dừng được luồng nếu quyền được cấp muộn; track được giải phóng khi component bị hủy.
- `scan-rules.ts` kiểm tra nhiệm vụ đã nhận, đã đến kho, đang sẵn sàng; mã không rỗng, tối đa 80 ký tự, không chứa ký tự điều khiển, đúng danh sách và chưa quét. QR chứa URL chỉ được coi là chuỗi mã, không tự mở liên kết.
- Camera và nhập tay dùng chung `POST /api/v1/pickup-tasks/{id}/scan` với phiên bản nhiệm vụ, session/CSRF và Idempotency-Key hiện có. Chỉ cập nhật bộ đếm sau phản hồi API; backend tiếp tục kiểm tra người được phân công, phiên bản, mã sai/trùng. Chặn phản hồi đọc cũ ghi đè kết quả lệnh mới.
- Mất phản hồi hoặc phiên xung đột hiển thị chưa xác minh, chặn quét/xác nhận tiếp cho tới khi đọc được dữ liệu máy chủ. Retry cùng nội dung giữ cùng idempotency key. Không báo nhận hàng thành công chỉ vì đọc được QR.
- `features/handover/PackageQrLabels.vue` tạo tem tại máy người dùng, xem trước và in riêng phần tem; giữ khoảng trắng quanh QR, hỗ trợ nhiều kiện. Không gọi dịch vụ QR bên ngoài. `jsqr@1.4.0` giải mã và `qrcode@1.5.4` tạo tem, tải mã thư viện khi cần; không nâng các thư viện cũ.
- Không đổi API/schema PostgreSQL, không seed hoặc sửa dữ liệu kho đang sử dụng. Bộ quét camera Google Play services trong Android hiện có được giữ nguyên; lần này không phát hành APK mới.

### Kiểm tra và giới hạn

- Type-check/build thành công; **56 unit tests đạt**, gồm kiểm tra điều kiện quét và giải mã lại QR sinh ra thành đúng mã gốc.
- **3 E2E QR** và **1 E2E bàn giao/realtime hồi quy** đạt: luồng video giả lập chứa QR thật + API thật trong database kiểm thử cô lập, mã trùng/sai, nhập tay, lỗi quyền camera, mất mạng/retry, hủy quyền đang chờ, tắt camera và không đổi tồn khi quét. Kiểm tra in bằng print media, không gửi lệnh tới máy in thật.
- **18 kiểm thử backend** về phân quyền, bàn giao, workflow và API Android đạt; không thay cơ chế kiểm tra nghiệp vụ phía server.
- Đã xem ảnh [camera shipper](docs/screenshots/qr-scan/shipper-camera.png), [đủ kiện](docs/screenshots/qr-scan/shipper-scanned-390.png), [tem QR của kho](docs/screenshots/qr-scan/warehouse-qr-labels.png); kiểm tra không tràn ở 390/360px. Các ảnh là dữ liệu kiểm thử; chưa kiểm tra trực tiếp camera trên điện thoại vật lý hoặc in tem giấy.
- Web camera yêu cầu HTTPS hoặc ngữ cảnh localhost an toàn và quyền camera. Truy cập bằng IP LAN qua HTTP không đáp ứng điều kiện này; dùng HTTPS hoặc nhập tay, không tắt cơ chế bảo vệ của trình duyệt. Xem [tài liệu getUserMedia](https://developer.mozilla.org/en-US/docs/Web/API/MediaDevices/getUserMedia), [jsQR](https://github.com/cozmo/jsQR), [bộ tạo QR](https://github.com/soldair/node-qrcode).
- Skill Spreadsheets được dùng để đọc/đối chiếu UC M08.03 và tiêu chí nghiệm thu, bảo đảm nhập tay và camera áp dụng cùng quy tắc; không sửa workbook. Giới hạn lint có sẵn của repo không thay đổi.


## 67. Gói chia sẻ kiểm thử Vercel (25/12/2026)

- Hiểu yêu cầu “vecel” là Vercel. Đã tạo cấu hình [vercel.json](distriflow/vercel.json), gói ZIP nguồn và [hướng dẫn triển khai](distriflow/README-VERCEL.md); **chưa đăng nhập/publish lên Vercel, chưa tạo PostgreSQL cloud hoặc link test công khai**.
- Gói frontend Vue/Vite + backend FastAPI dùng Vercel Services trong một project/domain. Route `/api` được chọn trước SPA fallback, giữ cookie HttpOnly/SameSite, CSRF, avatar cùng origin, RBAC, version và idempotency. Giữ WebSocket/SSE/reconnect hiện có; giới hạn thời lượng Function cần kiểm tra trên deployment thực tế. Đối chiếu [Services](https://vercel.com/docs/services), [cấu hình](https://vercel.com/docs/services/config-reference), [FastAPI](https://vercel.com/docs/frameworks/backend/fastapi) và [WebSocket](https://vercel.com/docs/functions/websockets) ngày 25/12/2026; JSON đã qua schema chính thức của Vercel.
- Entrypoint `backend/vercel_app.py` chỉ kiểm tra/cấu hình môi trường cloud rồi xuất app hiện có. PostgreSQL URL dạng provider được chuyển sang psycopg; từ chối SQLite/localhost/Docker và cookie không secure trên Vercel. Origin WebSocket chỉ gồm domain HTTPS chính xác do người quản trị/platform cung cấp, không wildcard. Không thay `.env` thật, không migration/seed tự động trong request/build.
- `app/setup/cloud_bootstrap.py` là lệnh tùy chọn, yêu cầu cờ xác nhận và mật khẩu nhập kín; chỉ tạo một admin + một kho/owner trong DB mới trống, từ chối mọi dữ liệu có sẵn. Không có mật khẩu mặc định, không tự copy/reset tài khoản hoặc dữ liệu local. Migration vẫn chạy rõ ràng qua CLI trên PostgreSQL test do người dùng cấu hình.
- Đóng gói bằng `distriflow/tools/package-vercel.ps1` theo allowlist, có manifest SHA-256 và verifier riêng. Loại `.env` thật, `accounts.local.json`, database/dump/backup, logs, session/token, Git, `.tools`, node_modules, APK/Android. ZIP chỉ giữ `.env.example`/`.env.vercel.example` giá trị mẫu và nguồn cần build. Không xuất dữ liệu hay ảnh đại diện từ database đang dùng.
- Kiểm tra: build/type-check + **82 unit frontend** đạt; **18 test backend môi trường/bootstrap** đạt; JSON Vercel hợp lệ; kiểm manifest/đường dẫn ZIP đạt. Bản giải nén build frontend thành công với dependency đã cài; entrypoint backend trả health và nạp API được mà không query database. Bài diễn tập migration PostgreSQL mới chưa hoàn tất vì PostgreSQL test không kết nối được trong phiên này; đã dừng tiến trình test chờ, không tuyên bố cloud/migration test thành công. Có test riêng giới hạn connect timeout cho lần chạy khi DB test sẵn sàng. Chưa clean-install/build trên Vercel hoặc kiểm HTTPS/SSL/WebSocket thật trên cloud.
- Người nhận cần giải nén, tạo PostgreSQL test riêng, migrate/khởi tạo admin và đặt biến server trên Vercel theo README; bạn bè chỉ cần link deployment + tài khoản test riêng sau khi triển khai. Đừng gửi mật khẩu admin thật hoặc connection string. Không thay ERD/schema nghiệp vụ trong yêu cầu đóng gói này.

```mermaid
flowchart LR
    Z[ZIP nguồn đã loại file riêng tư] --> V[Vercel Services]
    V --> F[Vue frontend / SPA]
    V -->|api + health| B[FastAPI]
    F -->|Cùng origin: REST / WebSocket| B
    B --> P[(PostgreSQL online riêng cho test)]
    S[Setup CLI chạy rõ ràng] -->|Migration + admin đầu tiên| P
```

## 66. Đổi ảnh đại diện tài khoản admin (13/12/2026)

- Cách dùng: bấm avatar góc trên bên phải → **Thông tin tài khoản** → **Chọn ảnh** → xem trước → **Lưu ảnh đại diện**. Có nút icon xóa ảnh để quay về chữ viết tắt. Ảnh đã lưu được lấy lại khi reload hoặc đăng nhập lại, không dùng localStorage. Popup hiển thị họ tên, tên đăng nhập và vai trò; không thay mật khẩu hoặc quyền.
- Chấp nhận PNG/JPG/WebP tối đa 3 MiB; cắt vuông ở giữa thành 256×256. Trình duyệt gửi đúng pixel RGBA; server kiểm tra base64/độ dài, tự tạo PNG cố định, không lưu file gốc, EXIF, SVG, URL ngoài hoặc tên file người dùng. Không thêm dependency xử lý ảnh phía backend.
- API `GET/POST /api/v1/auth/avatar` chỉ truy cập ảnh của chính người trong session. POST giữ CSRF/Idempotency-Key; phiên scanner bị chặn. GET riêng tư `no-store`/`nosniff`; digest trong URL chỉ để đổi nguồn ảnh, không phải quyền truy cập. Audit và receipt không chứa pixel/ảnh.
- Popup khóa thay ảnh khi đang gửi hoặc kết quả chưa rõ; retry giữ cùng body/key. Lỗi không thay avatar hiện tại, đóng khi còn thay đổi phải xác nhận. Mở popup đọc lại profile để kiểm tra trạng thái server. UI hiện gắn ở menu admin như ảnh người dùng gửi; component dùng lại được, không tự thay bố cục portal khác.
- Tách `features/accounts/avatar.ts`, `AccountProfileDialog.vue`, `backend/app/modules/auth/avatar.py`; bổ sung public profile `displayName/avatarUrl`, router, model registry và migration `20261213_16`. Đã sao lưu riêng trước migration tại `backend/backups/before-avatar-20261213.dump` (Git-ignored), không sửa credential hoặc dữ liệu nghiệp vụ đang có.
- Đã cập nhật OpenAPI, metadata PostgreSQL, nguồn Mermaid/DOT, SVG ERD đầy đủ và nhóm tài khoản. PostgreSQL hiện có 34 bảng / 192 cột / 59 FK; `alembic check` không phát hiện lệch schema.
- Kiểm tra: build/type-check và **82 unit tests** đạt; **12 test backend SQLite**, **20 test PostgreSQL cô lập** (avatar + auth/access) đạt; **2 E2E Edge** qua API thật/database riêng đạt: chọn/xem trước/lưu/reload/xóa, tệp không hợp lệ, mất phản hồi sau commit và retry đúng key/pixel. Responsive 1440/1024/390/360px, đã xem ảnh popup. Không upload ảnh mẫu vào database đang dùng, không build lại APK. Lint vẫn có giới hạn cấu hình ESLint 9 đã ghi ở mục trước.
- Ảnh: [Popup desktop](docs/screenshots/account-avatar/profile-1440.png), [Popup mobile](docs/screenshots/account-avatar/profile-390.png). Hợp đồng: [account-avatar.md](distriflow/contracts/account-avatar.md).

### ERD và bảng mới

```mermaid
erDiagram
    users ||--o| user_avatars : user_id
    user_avatars {
        varchar user_id PK,FK
        bytea png
        varchar digest
        timestamp updated_at
    }
```

| Cột | Quy tắc / ý nghĩa |
| --- | --- |
| `user_id` | PK/FK → `users.id`, một ảnh/tài khoản; ON DELETE CASCADE khi xóa vật lý |
| `png` | BYTEA NOT NULL, PNG 256×256 do server tạo từ pixel đã kiểm tra |
| `digest` | VARCHAR(64) NOT NULL, SHA-256 ảnh; đổi URL khi nội dung thay đổi |
| `updated_at` | TIMESTAMP NOT NULL, thời điểm cập nhật theo UTC |

## 65. Nhập / xuất kho xử lý trong popup (13/12/2026)

### Sửa thanh tìm kiếm / bộ lọc sau phản hồi

- Nguyên nhân: input kế thừa `width:100%` và margin từ CSS chung, kết hợp flex-wrap đẩy select xuống dòng làm header quá cao. Chuyển thanh công cụ sang grid, đặt hai control cùng cao 44px và reset margin; desktop tiêu đề/tìm kiếm/trạng thái cùng hàng, tablet giữ hai bộ lọc ngang nhau, mobile xếp dọc.
- Hai E2E bố cục bổ sung cho nhập/xuất đạt ở 1920/1440/1024/390/360px, kiểm tra tọa độ cùng hàng, chiều cao và không tràn ngang. Ảnh: [Thanh công cụ đã sửa](docs/screenshots/stock-document-dialogs/inbound-toolbar-1440.png). Không đổi logic lọc/phân trang, API hoặc database.

- Trang chính chỉ giữ danh sách toàn chiều rộng, tìm mã phiếu/đối tác/SKU, lọc trạng thái và phân trang. Không tự mở phiếu đầu tiên; bấm mã để mở popup, đóng quay về đúng trang danh sách và nút vừa chọn. Deep link `?request=` vẫn mở đúng phiếu, đóng xóa tham số này.
- Dùng chung `StockDocumentDialog` trên `BaseDialog`: header và X luôn hiện, nội dung cuộn riêng, vùng xử lý ghim cuối popup. Bảng cuộn ngang trên điện thoại, chữ trong bảng chi tiết lớn hơn. Màu trạng thái không còn phụ thuộc popup nằm trong AppShell.
- Nhập: duyệt/từ chối, theo dõi quét chỉ đọc, kiểm nhận và tự xếp vị trí giữ nguyên quyền và điều kiện. Xuất: duyệt giữ, quét/soạn, đóng kiện, liên kết bàn giao và đại lý xác nhận nhận giữ nguyên quy trình. Không thêm quét nhập trên web admin, không tăng/giảm tồn khi quét.
- Chặn X/Escape khi đang ghi/quét; hỏi trước khi bỏ ghi chú/kiểm nhận hoặc số kiện chưa lưu. Hộp xác nhận hủy/nhận hàng lồng popup có thể hủy rồi thao tác lại, không khóa giao diện. Realtime tiếp tục cập nhật tiến trình khi không có thay đổi chưa lưu.
- Lệnh thành công cập nhật từ DTO server trả về, không tải lại toàn danh sách và không đóng/mở popup ở mỗi bước. Lỗi tải hiện cảnh báo/Thử lại, giữ dữ liệu cũ nếu có và khóa lệnh xử lý khi chưa tải thành công; lỗi không giả thành danh sách trống.
- Phạm vi: `InboundPage.vue`, `OutboundPage.vue`, `DocumentList.vue`, `StockDocumentDialog.vue`, bổ sung truyền class vào dialog và màu trạng thái dùng chung. Không thay API/schema, mật khẩu, dữ liệu PostgreSQL hoặc phát hành APK. Proposal: `docs/proposals/stock-document-dialogs.md`.
- Kiểm tra: build/type-check, 75 unit tests và 10 E2E liên quan đạt. E2E dùng database cô lập, không seed/reset dữ liệu đang dùng: popup 1440/1024/390/360px, giữ phân trang/bộ lọc/focus, ghi chú chưa lưu, chặn đóng lúc ghi, xác nhận hủy/nhận hàng, deep link, lỗi tải; hồi quy quét nhập mobile → kiểm nhận/xếp vị trí → quét xuất/bàn giao và WebSocket. Lint vẫn bị chặn bởi cấu hình ESLint 9 thiếu `eslint.config.*` có sẵn trong repo.
- Ảnh kiểm thử: [Nhập kho mobile](docs/screenshots/stock-document-dialogs/inbound-390.png), [Xuất kho desktop](docs/screenshots/stock-document-dialogs/outbound-1440.png).

```mermaid
flowchart LR
    L[Danh sách + tìm kiếm + lọc + phân trang] -->|Bấm mã phiếu| P[Popup chi tiết]
    P --> D[Hàng hóa / tiến trình quét / giao nhận]
    P --> A[Vùng xử lý luôn hiện]
    A --> C[Lệnh API hiện có + version + idempotency]
    C -->|DTO đã xác nhận| P
    W[WebSocket] -->|Không ghi / không có dữ liệu chưa lưu| P
    P -->|X / Escape, kiểm tra thay đổi chưa lưu| L
```

## 64. Điều phối phân bổ bằng popup, không cuộn tìm form (13/12/2026)

- Bỏ cột form phân bổ dài bên phải. Trang dùng bảng toàn chiều ngang với hai mục **Có thể phân bổ / Đã phân công**, tìm mã phiếu/shipper/đại lý và phân trang. Nút icon tại từng dòng mở popup cho một phiếu; chọn nhiều phiếu sẽ hiện thanh thao tác **sticky**, không cần cuộn xuống cuối trang để tìm nút gán.
- Popup **Phân bổ shipper** có số phiếu, số kiện, chọn shipper, danh sách phiếu cuộn riêng và nút xác nhận. Reuse `BaseDialog` (native dialog, focus trap, X/Escape); chặn đóng khi đang lưu, trả focus về nút mở hoặc tab hiện tại khi đóng. Không thêm nút Đóng dư thừa.
- Giữ lựa chọn xuyên trang, chọn tất cả chỉ áp dụng trang đang xem. Phiếu không còn ready hoặc shipper đã nhận/đến kho không thể phân bổ lại. Backend vẫn quyết định version, quyền, scope và shipper do chủ hàng chỉ định; không tự vượt qua lỗi 409.
- Ghi từng phiếu riêng, không giả là một batch nguyên tử. Chỉ bỏ chọn phiếu đã gán thành công; lỗi một phần giữ lại trong popup và trong lựa chọn. Khi mất phản hồi/5xx, giữ shipper + body + version và Idempotency-Key để thử lại cùng lệnh; có **Đọc lại trạng thái** qua GET để xác minh trước khi xử lý tiếp, không tự nâng phiên rồi ghi đè. Lỗi xác định cần đóng và kiểm tra lại thay vì retry vô hạn phiên cũ.
- Dữ liệu trang tải cùng tasks/shippers; realtime hoãn khi popup mở, giữ snapshot đang xác nhận. Làm mới thất bại vẫn hiển thị dữ liệu cũ có cảnh báo và khóa lệnh phân bổ cho tới khi tải thành công.
- Tách `features/dispatch/api.ts`, `dispatch-rules.ts`, `DispatchAssignmentDialog.vue`, `DispatchPage.vue`. Không sửa backend/schema hay tồn kho. Proposal: `docs/proposals/dispatch-assignment-dialog.md`.
- Build/type-check, 75 unit tests (thêm ba test điều kiện phân bổ) và sáu E2E liên quan đạt: popup desktop/mobile 1440/1024/390/360px, focus/Escape, chọn nhiều xuyên trang, lỗi một phần, retry cùng key/body/version, mất phản hồi + đọc lại, khóa thao tác khi đang ghi, chứng từ thật được chuẩn bị/quét từng mã qua API rồi phân bổ và reload vẫn giữ. Workflow thật chạy trên DB cô lập, kiểm tra tồn không đổi khi phân công; không seed/sửa dữ liệu đang dùng. Lint còn giới hạn ESLint 9 đã ghi trước đó.
- Ảnh: [Danh sách mới](docs/screenshots/dispatch-dialog/dispatch-desktop.png), [Popup desktop](docs/screenshots/dispatch-dialog/popup-1440.png), [Popup điện thoại](docs/screenshots/dispatch-dialog/popup-360.png).

```mermaid
flowchart LR
    A[Icon tại một phiếu] --> C[Popup shipper + danh sách xác nhận]
    B[Chọn nhiều xuyên trang] --> S[Thanh thao tác luôn hiện]
    S --> C
    C --> D[REST assign từng phiếu với version và key]
    D --> E[Thành công: cập nhật và bỏ chọn phiếu đó]
    D --> F[Lỗi: giữ phiếu và thông báo riêng]
    F --> G[Chưa rõ kết quả: GET xác minh hoặc retry cùng lệnh]
```

## 63. Sắp xếp lại dashboard theo công việc vận hành (13/12/2026)

- Thay hero lớn và bố cục biểu đồ chiếm phần đầu bằng header gọn, bốn thẻ chỉ số, hàng đợi xử lý tại kho cạnh bảng trạng thái, biểu đồ bàn giao 30 ngày, rồi danh sách phiếu toàn chiều ngang. Desktop hai cột cho vùng ưu tiên, điện thoại chuyển một cột; bảng chỉ cuộn bên trong, không tràn toàn trang.
- Bốn thẻ **Sẵn sàng bàn giao / Chờ đủ xác nhận / Chờ đại lý xác nhận / Đơn hoàn thành** liên kết đúng bộ lọc trạng thái. Hàng đợi ưu tiên xác nhận hai bên, chưa phân công, chờ shipper nhận và đang đối chiếu; không coi đơn đang giao là đã hoàn thành và không gọi tất cả kiện trong phiếu là hàng đang ở kho.
- Bỏ donut và phần trăm gây khó đối chiếu; sáu trạng thái loại trừ nhau có số phiếu và thanh tỷ trọng. Phạm vi “30 ngày” chỉ áp dụng cho biểu đồ theo ngày bàn giao, không gán nhầm cho các chỉ số tổng hiện có. Không bịa phần trăm tăng trưởng, thời gian tạo phiếu hay số liệu nhập/xuất.
- Dashboard dùng một API `/dashboard` cho tasks + flow + thời gian cập nhật, không tự tải thêm `/pickup-tasks` như phiên bản cũ. Thanh điều hướng dùng chung vẫn có lượt đọc riêng. Giữ WebSocket invalidation, refresh không xóa dữ liệu đang hiển thị; lỗi ban đầu không hiện 0 giả, lỗi tải lại có nhãn dữ liệu lần thành công gần nhất và nút thử lại.
- Tách `features/dashboard/api.ts`, `dashboard-metrics.ts`, `DashboardWorkQueue.vue`, `DashboardStatusBreakdown.vue`; reuse `TaskTable`, `FlowChart`, API và phân quyền hiện có. Không sửa backend, schema, tồn kho hoặc quy ước kệ.
- Build/type-check, 72 unit tests và bốn E2E dashboard đạt (thêm bốn unit tests phân loại/trạng thái/hàng đợi). E2E kiểm tra bố cục tại 1440/1024/390/360px, số liệu và bộ lọc, tải lại, lỗi/empty và đối chiếu API thật trong môi trường cô lập. Ảnh có dữ liệu đa trạng thái sử dụng fixture riêng trên browser để kiểm tra bố cục, không seed vào kho đang dùng.
- Ảnh: [Desktop](docs/screenshots/dashboard-redesign/dashboard-1440.png), [Điện thoại](docs/screenshots/dashboard-redesign/dashboard-360.png). Lint còn giới hạn cấu hình ESLint 9 đã ghi trước đó.

```mermaid
flowchart TD
    A[Header gọn: cập nhật và làm mới] --> B[4 chỉ số có link lọc]
    B --> C[Hàng đợi công việc tại kho]
    B --> D[6 trạng thái bàn giao]
    C --> E[Biểu đồ số kiện bàn giao 30 ngày]
    D --> E
    E --> F[Danh sách phiếu và liên kết chi tiết]
```

## 62. WebSocket đồng bộ các trang và giảm tải kiểm tra realtime (13/12/2026)

### Kết quả và phạm vi

- Web ưu tiên **WebSocket** `/api/v1/realtime/ws`, tự nối lại, heartbeat và **SSE dự phòng**. Admin, nhà cung cấp, đại lý và shipper nhận tín hiệu khi dữ liệu liên quan thay đổi, cập nhật qua API mà không reload trang; giữ nội dung form bẩn và bộ lọc. Không thay APK hoặc thêm quyền cho phiên mobile chỉ quét nhập.
- Thay snapshot realtime dựng lại toàn bộ DTO bằng `backend/app/modules/platform/revisions.py`: truy vấn theo lô, giới hạn bản ghi cùng scope nghiệp vụ, chữ ký ổn định, không đọc cột mật khẩu vào fingerprint. REST `/revision` và SSE dùng chung snapshot nhẹ. Mỗi chu kỳ kiểm tra lại cookie/session, purpose và tài khoản.
- Đo đọc trực tiếp PostgreSQL, chỉ read-only, cùng dữ liệu local: một lần snapshot cũ **11,489 giây / 8.394 SQL**, bản mới **0,582 giây / 39 SQL**. Đây là số đo một lần của **kiểm tra đồng bộ**, không phải cam kết toàn trang nhanh gấp tương ứng. Các API số dư/danh sách phiếu vẫn còn N+1 và phân trang phía browser, chưa được tối ưu trong task này.
- Chu kỳ mặc định hai giây sau mỗi lần đọc; đây vẫn là polling DB nhẹ rồi push WebSocket, không phải transactional outbox/NOTIFY tức thời. Không thêm bảng, migration, broker hoặc seed; ERD không thay đổi. Nếu nhiều người dùng/worker, bước tiếp theo là revision/outbox và pub-sub để giảm snapshot riêng cho từng connection.

### Cấu trúc, bảo mật và vận hành

- `platform/realtime.py`: kênh read-only; cookie web + Origin allowlist chính xác, từ chối Origin thiếu/null/lạ và phiên scanner. Frame chỉ có loại sự kiện và topic, không phát chứng từ hay ID bản ghi. Frame client gửi lên bị từ chối; thao tác nghiệp vụ vẫn qua REST/CSRF/version/idempotency. Khi thu hồi/hết phiên, đóng ở lần kiểm tra kế tiếp.
- `frontend/src/shared/realtime/client.ts`: WS/WSS theo URL, SSE sau hai lần lỗi, timeout thiếu frame 15 giây, reconnect backoff 1–30 giây, pause khi ẩn/offline và resync sau reconnect. Reuse `useLiveRefresh` hoãn tải khi đang nhập/thực hiện lệnh.
- `frontend/vite.config.ts`: bật WebSocket upgrade trong proxy `/api`. `backend/.env.example` có `REALTIME_ALLOWED_ORIGINS`; không sửa `.env` thật hay tài khoản. Khi deploy HTTPS cần thêm đúng origin, chuyển tiếp Upgrade/cookie/Origin và cấu hình CORS HTTP tương ứng. Các tiến trình không có hot reload cần khởi động lại; Compose không tự cập nhật image backend cũ.
- Hợp đồng frame, giới hạn và sơ đồ trình tự: [contracts/realtime.md](distriflow/contracts/realtime.md). Proposal: `docs/proposals/websocket-realtime.md`.

```mermaid
flowchart LR
    A[Admin / Supplier / Retailer / Shipper] -->|REST command hợp lệ| B[Transaction PostgreSQL]
    B --> C[Commit + audit]
    C --> D[Snapshot theo scope, truy vấn theo lô]
    D --> E[WebSocket: chỉ topic thay đổi]
    E --> F[Trang liên quan: hoãn khi form bẩn]
    F -->|GET đúng quyền| G[API dữ liệu hiện có]
    D -. WS bị chặn .-> H[SSE dự phòng]
    H --> F
```

### Kiểm thử

- 30 kiểm thử PostgreSQL realtime/WebSocket/khóa vị trí đạt, gồm không thấy transaction chưa commit, rollback không đổi revision, giới hạn truy vấn, scope, Origin, scanner, frame chỉ đọc và thu hồi phiên.
- 68 unit tests frontend đạt; sáu E2E qua WS thật/SSE dự phòng đạt: gửi/duyệt nhập và giữ form, danh mục sang đại lý, nối lại offline, luồng quét/giữ/xuất/bàn giao/giao nhận/đại lý hoàn tất không trừ tồn lại, thu hồi shipper. Các bước quét trong test vẫn quét từng mã qua API thật trên database cô lập.
- Build/type-check đã đạt; lint có giới hạn ESLint 9 thiếu `eslint.config.*` như ghi trước đó. Không tuyên bố toàn bộ test suite đã chạy.

## 61. Tồn kho không lặp lịch sử nhập/xuất (13/12/2026)

- Bỏ tab **Lịch sử nhập / xuất**, bảng **Giao dịch đã ghi nhận** và phân trang lịch sử khỏi `frontend/src/features/inventory/InventoryPage.vue`. Trang giữ **Bản đồ 10.000 vị trí** và **Số dư tồn kho**, tìm kiếm, phân trang số dư, khóa/mở hàng và realtime.
- Bỏ state, type và hàm frontend `getMovements` không còn dùng; tải trang/làm mới chỉ lấy số dư, không gọi `/inventory/movements` từ trang này nữa. Không thay API backend, không xóa lịch sử ghi sổ/audit, không sửa các trang Nhập kho/Xuất kho và không thay quy ước vị trí.
- Hồi quy bổ sung trong `tests/e2e/rack-map.spec.ts`: đúng hai tab, số dư tải được và làm mới được, không phát sinh request movements từ trang, lịch sử API trước/sau giữ nguyên. Proposal: `docs/proposals/inventory-without-movement-tab.md`.
- Kết quả: build/type-check đạt, 65 unit tests đạt và hai E2E liên quan đạt (bỏ lịch sử + hồi quy bản đồ/trạng thái/responsive). Ảnh: [Tồn kho không có tab lịch sử](docs/screenshots/rack-map/inventory-without-history.png). Không chạy lại lint vì giới hạn thiếu cấu hình ESLint 9 đã ghi ở mục 58.

## 60. 100 kệ, sáu kệ mỗi hàng và đầy đủ số vị trí (12/12/2026)

- Bản **Xem thử 100 kệ** được sửa thành 17 hàng: 16 hàng sáu kệ và hàng cuối bốn kệ, có lối đi giữa từng kệ và từng hàng. Không dùng thẻ thu gọn chỉ có tên kệ nữa.
- Mỗi kệ hiện đủ 100 số vị trí của tầng đang chọn thành lưới 10 × 10 trong thẻ kệ, không phải mười tầng mới. Số hiển thị là **1–100**, tên kệ **K1–K100**, tầng **1–5**, bỏ số 0 đệm ở nhãn. Mã nghiệp vụ như `K01-T01-C001` trong API, QR, tìm kiếm và popup vẫn giữ nguyên để không đứt liên kết dữ liệu.
- Chỉ vị trí có bản ghi API mới là nút khóa/mở. Kệ chưa khai báo có nhãn rõ và 100 số ô màu xám không bấm được; không gán trạng thái giả hay tạo thêm dữ liệu. Hiện có 2.000 nút vị trí thật và 8.000 nhãn mô phỏng tại mỗi tầng; chỉ render một tầng, không render cả năm tầng đồng thời.
- Giữ nút thu/phóng, cuộn nội bộ và chế độ **Kệ đã khai báo**. Màn hình rộng tự điều chỉnh nhẹ bề ngang thẻ để vừa sáu kệ; màn hình nhỏ cuộn sơ đồ thay vì ép nhỏ chữ. Component thử nghiệm `RackLayoutPreview.vue` ở mục 59 được bỏ, dùng lại sơ đồ có các ô vị trí trong `LocationManagementMap.vue`.
- Kiểm tra build/type-check, 65 unit tests và hai E2E cô lập: đủ 100 kệ, 17 hàng, 99 lối đi, 100 số không đệm trên K1/K100, không thay cấu hình API, không tràn trang ở 360px, khóa/mở và xử lý lỗi vẫn hoạt động. Không đổi schema/tồn kho. Giới hạn lint ESLint 9 vẫn như mục 58.
- Ảnh mới: [Sáu kệ mỗi hàng với số ô](docs/screenshots/location-management/preview-100-racks.png).

## 59. Xem thử toàn cảnh 100 kệ đơn (12/12/2026)

- Mặc định trong **Danh mục & vị trí → Vị trí kho** mở **Xem thử 100 kệ**: lưới 10 × 10, mã K01–K100, khoảng cách giữa kệ và các hàng để thể hiện lối đi. Điện thoại cuộn ngang riêng vùng toàn cảnh, không kéo tràn trang.
- Đây là bản xem thử bố cục, không phải khai báo kho 100 kệ. Kệ có vị trí từ API mới bấm được; K21–K100 hiện **Chưa khai báo**, không tạo vị trí giả, không gán trạng thái Đang dùng/Khóa cho dữ liệu chưa có và không gửi lệnh ghi từ toàn cảnh.
- Bấm K01–K20 để xem các ô của kệ đó bên dưới theo tầng/đoạn đang chọn. Khóa/mở vẫn qua popup và API thật. Nút **Kệ đã khai báo** quay lại sơ đồ quản lý tất cả kệ thực tế, giữ các tùy chọn xếp ngang và thu phóng trước đó.
- Component mới `frontend/src/features/catalog/RackLayoutPreview.vue` chỉ nhận các số kệ thực tế, phát sự kiện chọn; `LocationManagementMap.vue` giữ API và thao tác nghiệp vụ. Không đổi schema, tồn kho hoặc quy tắc tự xếp hàng.
- Build/type-check và 65 unit tests đạt. Hai E2E cô lập đạt: đủ 100 thẻ, 80 thẻ chưa khai báo không bấm được, chọn K20 đúng vị trí, đọc lại API xác nhận cấu hình không đổi, không tràn ở 360px; hồi quy bố cục/thu phóng/khóa mở và lỗi lưu. Lint còn giới hạn cấu hình ESLint 9 đã ghi ở mục 58.
- Ảnh: [Toàn cảnh 100 kệ](docs/screenshots/location-management/preview-100-racks.png), [Điện thoại](docs/screenshots/location-management/preview-100-racks-mobile.png).

## 58. Thử bố cục nhiều kệ và thu phóng sơ đồ (12/12/2026)

- Trong **Danh mục & vị trí → Vị trí kho**, bố cục mặc định tự tính số kệ mỗi hàng theo chiều rộng vùng sơ đồ, không cố định ba kệ ngang. Màn hình 1920px kiểm thử hiển thị năm kệ mỗi hàng; điện thoại tự giảm số kệ để không tràn trang.
- Có thể chọn thủ công 2, 3, 4, 5, 6 hoặc 8 kệ mỗi hàng; khi rộng hơn màn hình chỉ cuộn trong sơ đồ. Các kệ đơn vẫn có lối đi ngang/dọc ngăn cách.
- Nút **Phóng to kệ / Thu nhỏ kệ** thay đổi chiều rộng thẻ kệ trong khoảng 240–400px. **Vừa màn hình** khôi phục bố cục tự động. Đây là điều chỉnh hiển thị, không phải thay đổi bản vẽ hay tọa độ lưu kho.
- Giữ nguyên 20 kệ và 10.000 vị trí hiện có; không tạo K21 trở đi, không đổi mã, di chuyển tồn hoặc thay đổi API/database. Chỉ hiển thị hai trạng thái Đang dùng / Khóa; chức năng khóa/mở và lý do vẫn lưu qua API hiện có.
- Sửa `frontend/src/features/catalog/LocationManagementMap.vue` và kiểm thử `tests/e2e/location-navigation.spec.ts`. ResizeObserver theo dõi vùng sơ đồ và được ngắt khi component rời trang.
- Kiểm tra: build/type-check đạt, 65 unit tests đạt; 2 E2E với API/database cô lập đạt, gồm bố cục 8 kệ ngang, tự co ở 1440/1024/390/360px, màn hình 1920px, thu phóng, khóa/mở được lưu và lỗi không báo thành công giả. Không sửa dữ liệu kho đang dùng. Lint vẫn bị chặn do dự án chưa có cấu hình ESLint 9 `eslint.config.*`.
- Ảnh kiểm thử: [Sơ đồ màn hình lớn](docs/screenshots/location-management/layout-1920.png).

## 57. Quản lý vị trí độc lập: Đang dùng / Khóa và bố cục nhiều kệ ngang (12/12/2026)

### Giao diện và chức năng hiện hành

- **Danh mục & vị trí → Vị trí kho** dùng `catalog/LocationManagementMap.vue` và API cấu hình riêng, không dùng bản đồ tồn `inventory/RackMap.vue`. Quyết định này thay thế chế độ dùng chung/ẩn overview và nhận định chưa có khóa riêng ở mục 56.
- Chỉ có **Đang dùng** (ô được phép nhận/xếp hàng mới) và **Khóa** (ngừng xếp hàng mới). Đây không phải trạng thái có hàng/trống/đã giữ/cách ly. Không hiển thị mã Thùng, SKU, chủ hàng, số tồn hoặc sức chứa tại vị trí. Màn Tồn kho vẫn giữ dữ liệu tồn như trước.
- Mặc định **3 kệ nằm ngang mỗi hàng**, chọn 2/3/4 kệ mỗi hàng; có lối đi dọc giữa các kệ cùng hàng và lối đi ngang giữa các hàng. Bố cục này chỉ là cách xem sơ đồ minh họa, không đổi tọa độ hoặc di chuyển hàng. Vẫn 20 kệ đơn × 5 tầng × 100 ô; mỗi đoạn 10 cột, 200 ô/tầng, không render 10.000 nút cùng lúc.
- Có chọn tầng/đoạn, tìm mã và lọc hai trạng thái. Tìm mã legacy vẫn mở được popup cấu hình, không tự đưa địa chỉ cũ vào sơ đồ layout 2. Tọa độ chưa khai báo chỉ là placeholder, không giả thành một vị trí đang dùng.
- Bấm một ô mở popup chỉ gồm mã, trạng thái, kệ/tầng/cột và lý do thay đổi. **Khóa vị trí / Mở vị trí** lưu thực vào PostgreSQL, không đổi màu chỉ ở trình duyệt. Đang lưu khóa đóng popup; lỗi giữ nội dung để thử lại, version xung đột phải tải lại dữ liệu. Không có nút khóa giả hay thay bằng thao tác giữ tồn.

### Nghiệp vụ, API và dữ liệu

- Chính sách đã thông báo khi triển khai: khóa chỉ ngăn nhập/xếp mới, kể cả ô đang có hàng; không làm thay đổi số tồn, cách ly, reservation, quét hoặc ngăn xuất hàng đã có. Mở lại cho phép xếp vào ô nếu các điều kiện vị trí trống/cấp lưu kho vẫn thỏa mãn.
- `GET /api/v1/locations/management`: chỉ `catalog.manage`, projection cấu hình có DTO/OpenAPI rõ ràng, không truy vấn/phát hàng tồn. `POST /api/v1/locations/{id}/availability`: cần version, boolean `is_blocked`, lý do 3–300 ký tự, CSRF và Idempotency-Key. Admin chỉ đổi vị trí thuộc kho tổng; các role khác bị từ chối ở server.
- Lệnh khóa/mở khóa bản ghi kho rồi vị trí, cùng thứ tự với putaway; version cũ trả 409, retry cùng key trả kết quả cũ, audit `location.availability` giữ trạng thái trước/sau và lý do. Digest catalog realtime gồm `isBlocked` và `version`, nên các tab khác được làm mới sau commit, không ghi thành công offline.
- Auto putaway một Thùng/ô và putaway legacy đều bỏ qua ô khóa; chọn ô khóa thủ công bị từ chối. Hết ô đang dùng đúng tầng trả lỗi và rollback, không xếp sang tầng sai hoặc bỏ qua giới hạn khóa. Chỉ thêm cấu hình, không backfill hay sửa chứng từ/tồn cũ.
- Đã sao lưu database trước thay đổi vào `distriflow/backend/backups/before-location-availability-20261212.dump` (gitignore, không chia sẻ/commit). Đã áp dụng migration **20261212_15** thêm `storage_locations.is_blocked NOT NULL DEFAULT false` và `version NOT NULL DEFAULT 1`; toàn bộ 10.800 địa chỉ cũ giữ nguyên, mặc định chưa khóa. Downgrade từ chối khi còn ô khóa để tránh âm thầm mở lại.
- PostgreSQL hiện hành: **33 bảng, 188 cột, 58 FK**. Metadata, từ điển dữ liệu mục 11, Mermaid ERD, ERD [catalog](docs/diagrams/erd-catalog.svg)/[đầy đủ](docs/diagrams/erd-full.svg), OpenAPI và database-status đã được cập nhật từ schema thực tế. Các SQL snapshot lịch sử vẫn được đánh dấu lịch sử, không dùng để ghi đè DB hiện tại.

```mermaid
flowchart LR
    View[Danh mục: cấu hình vị trí] --> Read[GET locations/management]
    Read --> Location[StorageLocation: is_blocked + version]
    View --> Change[Khóa / mở + version + lý do]
    Change --> Guard[RBAC + scope + CSRF + idempotency]
    Guard --> Lock[Lock kho rồi lock vị trí]
    Lock --> Location
    Location --> Audit[Audit + realtime catalog]
    Location -. bỏ qua ô khóa .-> Putaway[Xếp nhập mới]
    Inventory[Tồn kho: hàng / mã Thùng / lượng tồn] -. màn riêng .-> RackMap[RackMap]
```

### Kiểm chứng và giới hạn

- Build/type-check và **65 unit frontend** đạt; **7 E2E liên quan** đạt: ba kệ cùng hàng, đổi bốn kệ/hàng, 19 lối đi, hai trạng thái không hiện inventory, lưu khóa/mở/reload, lỗi giữ nội dung, tìm ô cuối kho/địa chỉ legacy, hồi quy sản phẩm và sơ đồ Tồn kho. Kiểm tra 1440/1024/390/360px; điện thoại cuộn trong vùng sơ đồ, không tràn toàn trang.
- **37 kiểm thử PostgreSQL** đạt cho vị trí/putaway/kệ/Thùng, gồm sửa đồng thời cùng version chỉ một lệnh commit, bỏ qua ô khóa, rollback hết chỗ và vẫn xuất được Thùng đã có trong ô khóa. **6 kiểm thử SQLite đạt, 1 ca đồng thời dành riêng PostgreSQL được skip**. `alembic check` không phát hiện schema drift. Các lệnh test khóa/mở chỉ chạy trong database test, không tự khóa bất kỳ ô nào của kho đang dùng.
- Ảnh: [bố cục desktop](docs/screenshots/location-management/layout-1440.png), [mobile](docs/screenshots/location-management/layout-390.png), [popup sau khi khóa](docs/screenshots/location-management/locked-location-dialog.png). Proposal: [phạm vi và chính sách](docs/proposals/location-availability.md). Lint vẫn vướng cấu hình ESLint 9 có sẵn; không tuyên bố toàn bộ test suite đạt hay đã khảo sát bản vẽ kho vật lý.

## 56. Danh mục vị trí không hiển thị tổng quan tồn kho (12/12/2026)

- Catalog truyền `showOverview=false` vào RackMap dùng chung: ẩn khối tiêu đề/tên kho/mô tả, 4 thẻ thống kê và banner đếm vị trí/tồn ngoài sơ đồ. Không hiện số ô có hàng, thanh tỷ lệ theo tầng, số lượng theo kệ và bộ đếm trên chú giải. Giữ chọn tầng/kệ, 19 lối đi, tìm kiếm, trạng thái ô và chi tiết ô.
- Nút icon tải lại chuyển vào thanh chế độ sơ đồ; lỗi API và cảnh báo dữ liệu cũ do tải lỗi vẫn hiển thị, không biến lỗi thành dữ liệu rỗng. Phần Tồn kho giữ overview mặc định; không xóa hay đổi dữ liệu legacy.
- Chỉ thay giao diện và props dùng chung, không sửa DB/API. **Chưa có khóa/mở StorageLocation độc lập trong schema/API hiện tại**; tính năng khóa tồn không phải khóa ô. Chưa thêm nút khóa giả hoặc tự thay đổi quy tắc putaway/xuất hàng. Cần chốt khóa chỉ chặn nhập vào ô hay chặn cả xuất trước khi triển khai phần này.
- Proposal: [phạm vi](docs/proposals/catalog-map-overview.md). Kiểm thử phân biệt Catalog không có overview và Inventory vẫn có overview, sơ đồ/tìm ô/đổi tầng hoạt động; build/type-check và 3 E2E liên quan đạt. Giới hạn lint có sẵn của repo không đổi.

## 55. Vị trí kho chỉ giữ sơ đồ kệ đơn và lối đi giữa các kệ (12/12/2026)

- **Danh mục & vị trí → Vị trí kho** mở thẳng sơ đồ; bỏ công tắc Danh sách/Sơ đồ, bảng vị trí, bộ lọc danh sách, phân trang/nhảy trang vị trí và form thêm mã vị trí rời. Bảng sản phẩm và phân trang sản phẩm giữ nguyên. Quyết định này thay thế phần giao diện danh sách ở mục 51/53.
- `RackFloorPlan.vue` dùng chung với Tồn kho: 20 kệ đơn, có **19 lối đi** nằm giữa mọi hai kệ liền nhau, không còn xếp hai kệ thành một cặp. Lối đi có nền nhạt, viền nét đứt và nhãn rõ ràng; không tính là vị trí lưu hàng.
- Giữ 5 tầng/kệ × 100 ô = 10.000 vị trí, một Thùng/ô; mỗi đoạn hiển thị 20 cột. Giữ tìm mã/SKU, trạng thái màu kèm ký hiệu, chọn ô, đổi tầng/đoạn và mặt đứng. Không đổi cấp lưu kho hoặc thuật toán xếp hàng để khớp hình minh họa.
- Không xóa địa chỉ legacy, SKU, tồn, mã Thùng hoặc dữ liệu test; cảnh báo vị trí/tồn ngoài sơ đồ vẫn hiển thị. Không sửa schema/ERD/API hoặc mở rộng quyền; thiếu cấu hình kho không tải/cho khởi tạo sơ đồ, người không có `inventory.manage` không được xem.
- Kiểm chứng: build/type-check và **65 unit** đạt; **10 E2E liên quan** đạt cho sơ đồ trực tiếp, 20 kệ/19 lối/thứ tự lối đi, 400 ô/phân đoạn, tìm ô cuối K20-T05-C100, mặt đứng, trạng thái/lỗi API và hồi quy danh mục. Test vị trí xác nhận API địa chỉ trước/sau xem sơ đồ không thay đổi; chỉ khởi tạo vị trí trong database test cô lập.
- Ảnh: [kệ đơn desktop](docs/screenshots/location-navigation/single-racks-1440.png), [điện thoại](docs/screenshots/location-navigation/single-racks-390.png). Phạm vi: [proposal](docs/proposals/map-only-single-racks.md). Giới hạn lint cấu hình ESLint 9 của repo vẫn còn; không tuyên bố toàn bộ test suite đạt.

## 54. Nạp dữ liệu ảo kiểm thử toàn hệ thống (12/12/2026)

Đã áp dụng batch **synthetic-load-20261212-v1** vào PostgreSQL theo yêu cầu người dùng. Đây là dữ liệu tổng hợp, không phải hàng tồn hoặc giao dịch thực tế. Không xóa/ghi đè dữ liệu cũ và không đổi mật khẩu hiện có. Schema/ERD không thay đổi, revision vẫn `20261212_14`.

| Nhóm dữ liệu | Thêm mới | Tổng sau khi nạp |
| --- | ---: | ---: |
| Tài khoản | 60: mỗi nhóm supplier/retailer/shipper 20 | 65 |
| SKU | 120, đủ 5 cấp lưu kho, đơn vị Thùng | 128 |
| Quan hệ cung ứng | 240 | 246 |
| Phiếu nhập | 180 | 181 |
| Mã Thùng riêng | 1.800 | 1.800 |
| Dòng tồn/vị trí ghi sổ | 1.440 | 1.449 |
| Phiếu xuất | 120, mỗi phiếu 3 mặt hàng | 121 |
| Nhiệm vụ bàn giao/giao nhận | 84 | 85 |
| Biên bản đã bàn giao | 40 | 41 |

### Cách tìm và test

- Làm mới trang. Sản phẩm mang mã `TEST-V1-*`; nhập `NK-TEST-V1-*`, xuất `XK-TEST-V1-*`, bàn giao `BG-TEST-V1-*`. Tài khoản mới có tên `[TEST] ...`, username `test.v1.supplier.*`, `test.v1.retailer.*`, `test.v1.shipper.*`.
- Tài khoản hiện tại **pepsi** xem được 120 phiếu nhập; **retailer** xem được 81 phiếu xuất gồm 1 phiếu cũ; **shipper** xem được 51 nhiệm vụ gồm 1 nhiệm vụ cũ. Admin thấy toàn bộ dữ liệu trong kho tổng. Không gán thêm role hoặc chuyển đối tác của tài khoản đang sử dụng.
- Có phiếu nhập chờ duyệt, từ chối, đã duyệt chưa quét, quét dở, quét đủ chưa kiểm nhận, đã kiểm nhận chờ xếp và đã nhập kho. Dùng app quét nhập trên các phiếu đã duyệt còn mã chưa quét, xem tem/mã từ phiếu tương ứng; không quét lại mã của phiếu đã nhập.
- Có phiếu xuất chờ duyệt, đã hủy, đã giữ, đã soạn; nhiệm vụ chưa phân công, chờ shipper, đến kho, chờ kho xác nhận, đang giao, đã đến đại lý, chờ đại lý xác nhận và hoàn thành. Dùng các phiếu chưa hoàn tất để tiếp tục test; không sửa lịch sử đã chốt.
- Thêm 1.440 Thùng qua luồng kiểm nhận/xếp vị trí; đã xuất mô phỏng 120 Thùng đúng tại bàn giao. Còn **1.320 Thùng tại 1.320 ô riêng**: 1.122 khả dụng, 186 đang giữ, 12 cách ly. Tầng lưu kho đúng cấp 5→1, 4→2, 3→3, 2→4, 1→5. Không trộn/tự tách tồn legacy cũ.
- Mật khẩu tài khoản test mới được sinh ngẫu nhiên và lưu bằng cơ chế bảo mật hiện có; admin xem trong popup sau khi xác thực lại hoặc đặt lại mật khẩu qua giao diện. Không ghi vào báo cáo/log hoặc sửa `accounts.local.json`. Mật khẩu tài khoản chính giữ nguyên.
- Thông báo lấy từ audit các chuyển bước chuẩn, có dữ liệu cho cả bốn role; không thêm bộ đếm giả. Thời gian là lúc tạo dữ liệu mô phỏng, không dựng lịch sử lùi ngày. Mọi quét/xác nhận tự tạo trong batch là mô phỏng, không phải bằng chứng người dùng đã quét/giao hàng vật lý.

### Công cụ và kiểm chứng

- Công cụ: `backend/app/setup/synthetic_load.py`, mặc định chỉ dry-run; không tự nạp khi startup. Có transaction toàn batch, khóa kho, receipt idempotent và kiểm tra bản ghi cũ không đổi trước commit; lỗi rollback toàn bộ. Chạy lại cùng batch không thêm trùng. Không có lệnh tự xóa/reset dữ liệu.
- Từ `distriflow/backend`, xem kế hoạch: `python -m app.setup.synthetic_load`. Nạp/chạy lại: `python -m app.setup.synthetic_load --apply --confirm-synthetic --admin admin --supplier pepsi --retailer retailer --shipper shipper`.
- Đã sao lưu trước khi nạp vào `distriflow/backend/backups/before-synthetic-load-20261212.dump` (được gitignore; chứa dữ liệu riêng tư, không chia sẻ/commit). Không tự phục hồi hoặc xóa backup.
- **3 kiểm thử SQLite và 3 kiểm thử PostgreSQL cô lập đạt**, gồm luồng thật qua service, chạy lặp, rollback khi lỗi muộn, chống trùng tiền tố, một Thùng/ô, đúng tầng, số giữ/cách ly/ghi xuất và phạm vi các role. Sau nạp đã chạy lặp không tăng số bản ghi và đối chiếu tồn theo từng mã Thùng trên database đang dùng.
- Kết quả batch: [synthetic-load-result.json](docs/synthetic-load-result.json). Số dòng thực tế sau nạp: [database-status.json](docs/database-status.json). Proposal: [phạm vi và an toàn dữ liệu](docs/proposals/synthetic-load-data.md). Không khẳng định camera điện thoại vật lý đã được kiểm thử trong đợt nạp này.

## 53. Thanh phân trang thống nhất, gọn theo vùng hiển thị (12/12/2026)

- Chỉnh `shared/components/PaginationBar.vue` dùng chung tại danh mục, tài khoản, nhập/xuất, bàn giao, điều phối, tồn kho, portal đại lý và shipper. Không thay API hoặc lọc phạm vi của từng role.
- Vùng rộng: tổng kết quả bên trái, chọn 10/20/50 dòng và cụm mũi tên/số trang bên phải. Trang hiện tại có nền xanh và `aria-current=page`; dải số tối đa 7 mục gồm dấu lược, luôn giữ trang đầu/cuối. Không tạo hàng nghìn nút cho danh sách 10.000 vị trí.
- Vùng hẹp: dùng container query theo bề rộng thực tế của bảng/popup, đổi thành **‹ Trang x/y ›**, xuống tối đa hai hàng cho thông tin và điều khiển trên điện thoại. Nhãn chọn số dòng ẩn ở vùng rất hẹp nhưng giữ tên truy cập; có focus bàn phím và vùng bấm 44px trên thiết bị cảm ứng.
- Tổng 0 ẩn thanh. Một trang ẩn cụm chuyển trang nhưng giữ chọn số dòng: người dùng vẫn có thể giảm từ 50 xuống 10. Tìm kiếm/đổi số dòng/xóa dữ liệu giữ cơ chế reset và giới hạn trang hiện có. Ô Đến trang vị trí giữ khi có nhiều trang, không hiện cho danh sách rỗng hoặc một trang.
- Cố định kiểu hiển thị của thanh, không kế thừa grid 4 cột của CSS `nav` mobile toàn cục. Popup cung ứng giữ nút thử lại ổn định khi lỗi thay vì để live refresh thay khối lỗi lúc người dùng đang thao tác.
- Không sửa database, schema, ERD, quyền hoặc ghi tồn; không thay phân trang frontend thành server pagination. Proposal: [phạm vi thay đổi](docs/proposals/compact-pagination.md).
- Kiểm chứng: build/type-check, **65 unit** và **19 E2E liên quan** đạt. Kiểm tra admin/supplier/retailer/shipper, điều phối giữ lựa chọn qua trang, tìm kiếm, đổi số dòng, trang đầu/cuối, nhập nhảy trang, trạng thái rỗng/một trang, popup và 1440/1024/390/360px không tràn. Fixture trình bày chỉ chặn API trong trình duyệt test; lệnh tạo vị trí chỉ dùng database test cô lập.
- Ảnh: [máy tính](docs/screenshots/pagination/pager-1440.png), [1024px](docs/screenshots/pagination/pager-1024.png), [điện thoại 360px](docs/screenshots/pagination/pager-360.png). Lint vẫn bị chặn bởi cấu hình có sẵn thiếu `eslint.config.*` của ESLint 9; không tuyên bố toàn bộ test suite đạt.

## 52. Mặt hàng cung ứng trong tài khoản nhà cung cấp (12/12/2026)

- Các thao tác Làm mới mặt hàng, Thêm mặt hàng và Sửa thông tin dùng icon; có tooltip, tên truy cập cho trình đọc màn hình và vùng bấm 44px. Giữ chữ cho hai tab và các thao tác lưu/hủy để dễ hiểu. Bỏ nút Đóng phía dưới popup chi tiết; dùng dấu × phía trên hoặc Esc, vẫn chặn đóng khi đang lưu.
- Vào **Tài khoản & đối tác → Nhà cung cấp → bấm tài khoản → Mặt hàng cung ứng**. Popup có hai phần thông tin tài khoản và danh sách mặt hàng; không còn khối quan hệ cung ứng riêng ở cuối trang.
- Bấm **Thêm mặt hàng** để nhập tên, mã SKU tùy chọn và cấp lưu kho. Đơn vị khóa **Thùng**; bỏ trống mã để API cấp mã hoặc chọn mã có sẵn để liên kết sản phẩm. Nhà cung cấp lấy từ tổ chức đã liên kết với tài khoản, không phải chọn lại.
- Danh sách chỉ hiển thị mặt hàng của nhà cung cấp đang mở, có tìm kiếm và phân trang 10/20/50 dòng. Lọc theo tổ chức trước khi phân trang; đây là phân trang frontend trên API danh mục quản trị hiện có, không phải API phân trang mới.
- Khi tài khoản chưa liên kết hoặc liên kết nhiều tổ chức, hiển thị cảnh báo và không cho khai báo nhầm. Đối tác chưa có tài khoản vẫn giữ nguyên, có thể liên kết khi tạo tài khoản qua chức năng hiện có. Nhà cung cấp ngừng hoạt động không được thêm mặt hàng.
- Lưu lỗi giữ dữ liệu để thử lại; đang lưu khóa đóng popup/đổi phần. Chuyển khỏi thông tin tài khoản sẽ hủy component xem mật khẩu và xóa giá trị hiển thị tạm thời. Không bỏ xác thực lại để xem mật khẩu.
- Không đổi schema PostgreSQL, API, phân quyền hoặc tồn kho; không xóa SKU/quan hệ hiện có. Supplier vẫn gửi phiếu nhập bằng các SKU được cấp; luồng lưu quan hệ không phát sinh tồn. Cấu trúc dữ liệu vẫn nhiều-nhiều qua bảng liên kết, không nhét danh sách SKU vào bảng tài khoản.

```mermaid
flowchart LR
    User[Tài khoản supplier] --> Membership[PartnerMembership]
    Membership --> Organization[Tổ chức nhà cung cấp]
    Organization --> Relationship[SupplyRelationship]
    Relationship --> Sku[SKU sản phẩm]
    Organization -. tổ chức cố định trong popup .-> Form[Mặt hàng cung ứng]
    Form -. đọc / lưu qua API hiện có .-> Relationship
```

- Mã chính: `AccountDetailDialog.vue`, `SupplyRelations.vue`, `supply-api.ts`; tái sử dụng `BaseDialog` với tùy chọn rộng và `PaginationBar`. Proposal: [phạm vi thay đổi](docs/proposals/supplier-account-supplies.md).
- Kiểm chứng: build/type-check và **61 unit frontend** đạt; **9 E2E liên quan** đạt, gồm lưu SKU tự cấp/thủ công, đơn vị cố định, supplier gửi phiếu nhập đúng mã, hai nhà cung cấp độc lập, phân trang/tìm kiếm, lỗi API và hồi quy tài khoản/mật khẩu. Kiểm thử chỉ ghi vào database test cô lập, không thêm hàng vào PostgreSQL đang sử dụng.
- Ảnh kiểm thử: [desktop](docs/screenshots/supplier-account-supplies/desktop.png), [mobile](docs/screenshots/supplier-account-supplies/mobile.png). Lint chưa chạy được do cấu hình có sẵn thiếu `eslint.config.*` cho ESLint 9; không khẳng định toàn bộ test suite đạt.

## 51. Phân trang vị trí và mở sơ đồ tại Danh mục (12/12/2026)

- Tab **Vị trí kho → Danh sách** có thanh phân trang ngay trên bảng, chọn 10/20/50 dòng và ô **Đến trang**. Trang không hợp lệ không làm vượt danh sách; thay số dòng/tìm kiếm/bộ lọc đưa về trang đầu.
- Bộ lọc **Quy cách vị trí**: tất cả, ô một Thùng của layout 2 hoặc vị trí cũ/ngoài sơ đồ. Không ẩn hay xóa địa chỉ lịch sử mặc định; số kết quả theo API và điều kiện đang lọc.
- Chế độ **Sơ đồ kho** tái sử dụng `inventory/RackMap.vue`: 20 kệ × 5 tầng × 100 ô, xem mặt bằng/mặt đứng, trạng thái tồn thực tế, tìm ô. Chỉ tài khoản có `inventory.manage` thấy nút. Tải component khi mở sơ đồ, không render cả 10.000 ô cùng lúc.
- Sơ đồ chỉ vẽ layout 2; vị trí lịch sử vẫn nằm ngoài sơ đồ và được thông báo bởi component hiện có. Không tự khởi tạo ô, di chuyển hàng hoặc sửa dữ liệu khi đổi chế độ. Nếu chưa có vị trí, chức năng khai báo của RackMap vẫn yêu cầu xác nhận rõ ràng.
- Phân trang là phía frontend trên danh mục API đã giới hạn quyền: chỉ render số dòng của trang đang chọn, không thay API thành server pagination. Không thay schema, ERD hoặc tồn kho. Proposal: `docs/proposals/location-pagination-map.md`.
- Kiểm chứng: build/type-check, 61 unit và 5 E2E liên quan đạt; test tạo 10.000 ô bằng API thật chỉ trong database test cô lập, kiểm tra trang 500, 50 dòng/trang, trang không hợp lệ, lọc địa chỉ cũ, tìm ô cuối kho, chuyển sơ đồ/danh sách và bố cục điện thoại. Ảnh kiểm thử: [danh sách](docs/screenshots/location-navigation/list-desktop.png), [sơ đồ](docs/screenshots/location-navigation/map-desktop.png), [mobile](docs/screenshots/location-navigation/list-mobile.png). Không thay dữ liệu đang vận hành.

```mermaid
flowchart LR
    Locations[Vị trí kho] --> List[Danh sách]
    Locations --> Map[Sơ đồ kho dùng chung RackMap]
    List --> Filter[Lọc mới / cũ và tìm mã]
    Filter --> Page[10 / 20 / 50 dòng, nhảy trang]
    Map --> Current[Layout 2: 10.000 ô]
    Map --> Notice[Thông báo địa chỉ / tồn ngoài sơ đồ]
```

## 50. Chỉnh bố cục Danh mục & vị trí (12/12/2026)

- Nguyên nhân hiển thị: `module-grid` chia bảng/khối thao tác thành hai cột; bảng cũ không xuống dòng nên cột cuối phải cuộn ngang dù màn hình rộng.
- Cho bảng dùng toàn chiều ngang, chuyển **Khai báo hàng cung ứng** lên thanh công cụ cạnh tìm kiếm. Giữ nguyên tất cả thông tin sản phẩm và chủ sở hữu; không xóa tên kho, đổi mã, phân cấp hoặc sửa dữ liệu mẫu/hàng tồn.
- Cột có độ rộng rõ ràng, tên hàng/quy cách/chủ sở hữu dài xuống dòng, chữ nội dung 14px. Màn nhỏ cuộn ngang trong vùng bảng có thể focus bằng bàn phím, không làm tràn cả trang. Thanh tìm kiếm và nút thao tác tự xuống hàng.
- Tab Vị trí có form thêm địa chỉ gọn phía trên bảng. Giữ phân trang, tìm kiếm, kho tổng tự xác định, kiểm tra quyền và cảnh báo thiếu cấu hình. Không thay luồng tạo 10.000 ô hoặc tự xếp Thùng.
- Khi API lỗi chỉ hiện lỗi và nút Thử lại, không hiện bảng trống/số 0 gây hiểu nhầm; không báo thiếu kho khi lỗi thực tế là chưa tải được API. Không đổi schema, API hay ERD.
- Mã chính: `frontend/src/features/catalog/CatalogPage.vue`; kiểm thử bố cục dùng fixture chỉ trong trình duyệt test, không ghi dữ liệu giả vào PostgreSQL. Phạm vi: `docs/proposals/catalog-layout-fix.md`.
- Kiểm chứng: build/type-check và 61 unit frontend đạt; 4 E2E đạt cho bố cục 1440/1024/390/360px, nội dung dài không cắt trên desktop, cuộn vùng bảng mobile, tìm kiếm/phân trang, lỗi API/thử lại và hồi quy lưu vị trí/thiếu kho. Ảnh kiểm thử [desktop](docs/screenshots/catalog-layout/products-1440.png), [mobile](docs/screenshots/catalog-layout/products-390.png). Giới hạn lint của repo không thay đổi.

## 49. Popup tài khoản và thông tin chi tiết (12/12/2026)

- Bỏ form cố định bên phải; bảng tài khoản dùng toàn chiều ngang. Icon **+** cạnh Làm mới mở popup tạo theo tab đang chọn: shipper, nhà cung cấp hoặc đại lý. Icon bút mở popup sửa, không thay đổi role. Thông tin loại hàng của supplier vẫn giữ.
- Bấm tên/dòng tài khoản hoặc nút tên đăng nhập để mở **Thông tin tài khoản**: tên, tên đăng nhập, vai trò (nhãn + mã role), trạng thái, thời gian tạo, cập nhật gần nhất và phần xem mật khẩu. Chi tiết lấy mới qua `GET /api/v1/directory/{user_id}`, chỉ admin có `accounts.manage`, no-store, không trả mật khẩu/hash/ciphertext.
- Hai mốc thời gian lấy từ nhật ký `directory.create/update/delete` thực tế theo `object_id`. Dữ liệu cũ không có nhật ký hiện **Chưa ghi nhận**. Không gán thời điểm triển khai làm ngày tạo; không thêm cột DB hoặc backfill ngày giả.
- Mật khẩu giữ quy trình xác thực lại mật khẩu admin qua endpoint cũ; popup xác thực mở lồng trên popup chi tiết/sửa. Chỉ giải mã khi server cho phép, ẩn sau 30 giây hoặc khi rời cửa sổ, không lưu browser storage và không đưa vào thông báo/command receipt. Tài khoản chỉ có hash cũ không được suy ra mật khẩu.
- Tách `AccountEditorDialog.vue`, `AccountDetailDialog.vue`; dùng `shared/components/BaseDialog.vue` dựa trên dialog native: modal/focus bàn phím, Escape, trả focus về nút mở, cuộn nội dung trên màn nhỏ. Lỗi lưu nằm trong popup, không đóng hoặc báo thành công khi API lỗi; xóa vẫn cần xác nhận.
- Không đổi bảng/FK/migration; ERD mục 11 vẫn đúng. Cập nhật API contract và proposal `docs/proposals/account-dialogs.md`. Các thao tác tạo/sửa trong kiểm thử chỉ dùng database test cô lập, không tạo tài khoản thật.
- Kiểm chứng: build/type-check, 61 unit frontend, 24 backend tests trên SQLite và chạy lại 24 test trên PostgreSQL đạt. E2E popup ba nhóm, chi tiết/thời gian, sửa từ chi tiết, Escape/focus, xem mật khẩu lồng nhau và hồi quy bảo vệ mật khẩu đạt. Ảnh [desktop](docs/screenshots/account-dialogs/detail-desktop.png), [mobile](docs/screenshots/account-dialogs/detail-mobile.png). Các giới hạn lint đã nêu ở mục 48 không thay đổi.
- Tổng 8 E2E liên quan đạt qua hai lượt: bổ sung lỗi lưu trùng tài khoản giữ popup, lỗi tải chi tiết/thử lại và hồi quy tạo–sửa–xóa của cả ba nhóm.

```mermaid
flowchart LR
    List[Danh sách tài khoản] --> Plus[Icon cộng]
    Plus --> Editor[AccountEditorDialog]
    List --> Detail[AccountDetailDialog]
    Detail --> ReadAPI[GET directory / id]
    ReadAPI --> Audit[Ngày giờ từ AuditLog thực tế]
    Detail --> Reauth[Xác thực lại admin]
    Reauth --> Password[Hiện tạm mật khẩu được phép xem]
    Detail --> Editor
    Editor --> SaveAPI[API tạo / sửa hiện có]
```

## 48. Bỏ kho khỏi dữ liệu tài khoản (12/12/2026)

Cập nhật UI: hai nút Sửa/Xóa trên ba nhóm tài khoản dùng icon bút/thùng rác,
có tooltip, nhãn hỗ trợ trình đọc màn hình và focus bàn phím. Xóa vẫn cần xác nhận;
không thay đổi API, dữ liệu hoặc quyền. Vùng bấm 36px, thiết bị cảm ứng 44px.
Build/type-check và E2E cho icon trên cả ba nhóm đã đạt: sửa bằng bàn phím,
mở/hủy xác nhận xóa, giữ nguyên tài khoản; ảnh desktop/mobile bên dưới đã cập nhật.

- Đã xóa vật lý cột `users.warehouse_scope` bằng migration `20261212_14`, bỏ trường `warehouseName` khỏi API `/directory`, `/accounts`, DTO frontend và giao diện ba nhóm Shipper/Nhà cung cấp/Đại lý. Chỉ còn cột **Trạng thái**; không thay bằng cột kho khác trên tài khoản.
- Kho vận hành lấy từ `core/warehouse.py`: database có đúng một kho thì tự dùng kho đó. Nếu giữ nhiều kho lịch sử, người vận hành phải đặt `CENTRAL_WAREHOUSE_ID` ở backend, dùng chung toàn hệ thống. Thiếu/sai/trùng tên cấu hình trả lỗi, không đoán kho. Đây không phải trường tài khoản.
- Bỏ cơ chế tự ghi kho khi đăng nhập của mục 47. API gán phạm vi cũ trả **410 Gone**, không thay đổi tổ chức hoặc cấp quyền. Admin quản lý ba nhóm tài khoản; đại lý/nhà cung cấp vẫn giới hạn bởi membership và quan hệ SKU, shipper theo nhiệm vụ được giao.
- Giữ Warehouse, tên kho trong dữ liệu kho/chứng từ, FK kho trên tồn/vị trí/phiếu và audit lịch sử. Không xóa kho HUYTUANTOAN, tài khoản, mật khẩu, chứng từ hay tồn. Bỏ trường tài khoản không có nghĩa bỏ thực thể kho.
- Migration chỉ xóa khi mọi phạm vi cũ khác rỗng khớp kho tổng. Nếu không khớp sẽ dừng, không tự chuyển tài khoản khác kho. Downgrade dựng lại cột với kho tổng chung, **không khôi phục chính xác khác biệt rỗng/đã gán trước đây**; muốn nguyên trạng cần bản sao lưu database trước migration.
- Đối chiếu PostgreSQL trước/sau: 5 tài khoản, 1 kho, 10.800 địa chỉ (10.000 ô mới + 800 địa chỉ lịch sử), 1 phiếu nhập, 1 phiếu xuất, 1 nhiệm vụ, 9 dòng số dư, tổng tồn 4.900 và 0 mã Thùng đều không đổi. Schema hiện tại **33 bảng, 186 cột, 58 FK**, Alembic check không còn thay đổi chờ áp dụng. Đây là số đếm kiểm chứng, không khẳng định dữ liệu mẫu cũ là dữ liệu kinh doanh thật.
- Đã cập nhật từ điển dữ liệu mục 11, metadata và ERD. Quan hệ vật lý không đổi vì cột bị bỏ vốn là chuỗi, không phải FK. Chi tiết: `docs/proposals/remove-account-warehouse-field.md`.

Kiểm chứng:

- 61 backend tests đạt trên PostgreSQL test cô lập: migration upgrade/downgrade, từ chối phạm vi cũ khác kho, tài khoản/API không còn trường kho, phân quyền, mật khẩu, supplier intake và scanner. Thêm 9 test supplier intake/phân phối đạt trong lượt PostgreSQL riêng. Không dùng database vận hành cho dữ liệu kiểm thử.
- Hai nhóm SQLite liên quan đạt 34 test mỗi nhóm, mỗi nhóm bỏ qua một test cạnh tranh yêu cầu PostgreSQL. Build/type-check và 61 unit frontend đạt.
- 11 E2E liên quan đạt qua các lượt chạy: trạng thái trên cả ba nhóm tài khoản, API không chứa trường kho, desktop/mobile không tràn trang, bốn ranh giới role, danh mục/vị trí, kho mặc định, phiếu nhiều SKU, mobile quét nhập và bàn giao shipper. Lượt đầu test bảng tài khoản chọn nhầm hai bảng ở tab supplier; đã sửa selector và chạy lại đạt.
- Ảnh: [tài khoản desktop](docs/screenshots/central-warehouse/account-status-desktop.png), [mobile](docs/screenshots/central-warehouse/account-status-mobile.png).
- Giới hạn công cụ: frontend ESLint chưa chạy được vì repo thiếu `eslint.config.*` cho ESLint 9; Python hiện tại chưa cài Ruff. Không tuyên bố lint hoặc toàn bộ test suite đạt; các giới hạn test legacy nêu ở mục 47 vẫn giữ.

```mermaid
flowchart LR
    Config[Kho tổng cấp hệ thống] --> Warehouse[Warehouse]
    Account[Tài khoản: tên, đăng nhập, role, trạng thái] --> Membership[Tổ chức đối tác]
    Membership --> Permission[Quyền trên chứng từ / SKU]
    Warehouse --> Documents[Phiếu nhập / xuất, tồn, vị trí]
    Permission --> Documents
    Account --> Task[Nhiệm vụ shipper được giao]
```

## 47. Vận hành một kho tổng (12/12/2026)

> Lịch sử: mục 48 thay thế phần lưu và tự gán phạm vi trên tài khoản bên dưới.

- Bỏ nút **Thiết lập kho**, **Gán phạm vi** trong Tài khoản & đối tác. Bookmark cũ `/admin/warehouses` chuyển về Danh mục, `/admin/account-scopes` chuyển về Tài khoản; không còn tải hai màn cấu hình này.
- Bỏ chọn kho khi thêm vị trí, tạo yêu cầu xuất và soạn phiếu xuất đại lý; bỏ bộ lọc nhiều kho trên danh sách bàn giao. Tự lấy đúng một kho được API cho phép. Không có hoặc có nhiều kho khả dụng thì chặn lưu/gửi và thông báo lỗi cấu hình, không chọn ngẫu nhiên.
- Tài khoản mới tiếp tục kế thừa kho admin khi tạo. Tài khoản cũ chưa có phạm vi tự nhận kho khi **đăng nhập thành công**, chỉ nếu database có đúng một kho. Có audit `account.default-warehouse`; không ghi đè phạm vi đã có, không đổi tổ chức, mật khẩu hay nhiệm vụ. Phiên cũ của tài khoản chưa có kho cần đăng nhập lại.
- Giữ bản đồ **20 kệ × 5 tầng × 100 ô = 10.000 vị trí**, một Thùng/ô, tự xếp theo cấp. Bỏ gán *phạm vi kho* không có nghĩa bỏ địa chỉ vật lý hoặc tự di chuyển tồn cũ.
- Không xóa bảng Warehouse, tài khoản, vị trí, tồn hay chứng từ; không có migration/seed mới, ERD không đổi. Backend vẫn kiểm tra kho, tổ chức và nhiệm vụ từng bản ghi. API cấu hình cũ giữ tương thích cho vận hành kỹ thuật; không xuất hiện trong luồng hằng ngày. Hệ thống mới chưa có bản ghi kho cần được cấu hình bởi người vận hành, không tự sinh kho giả.
- Kiểm tra read-only PostgreSQL khi sửa: đúng **1 kho**, **2 tài khoản hoạt động chưa gán kho**; không đăng nhập bằng tài khoản thật để thay đổi dữ liệu.

```mermaid
flowchart LR
    Supplier[Nhà cung cấp] --> Inbound[Phiếu nhập]
    Inbound --> Warehouse[Kho tổng mặc định]
    Warehouse --> Slots[10.000 ô lưu Thùng]
    Retailer[Đại lý] --> Outbound[Phiếu xuất]
    Warehouse --> Outbound
    Outbound --> Shipper[Shipper được phân công]
    Shipper --> Retailer
```

Mã chính: `shared/warehouse.ts`, form Danh mục/vị trí, RequestEditor, RetailerExportDraft,
routes operations và `auth/service.py`. Chi tiết phạm vi tích hợp: `docs/proposals/single-central-warehouse.md`.

Kiểm chứng cho thay đổi này:

- Build/type-check thành công, 61 unit frontend đạt.
- 26 backend tests kho mặc định/quyền truy cập/quản lý tài khoản đạt trên SQLite và chạy lại trên PostgreSQL test riêng (không dùng bảng nghiệp vụ đang vận hành).
- 8 E2E đạt: ranh giới bốn role, thêm vị trí không chọn kho, bookmark cũ, chặn lưu khi thiếu kho; nhập hai SKU qua quy trình quét/kiểm nhận/xếp vị trí rồi gửi một phiếu xuất từ giao diện đại lý, kho tự điền đúng.
- Hồi quy scanner: 19 backend tests đạt, một test cạnh tranh PostgreSQL bỏ qua trên lượt SQLite; 2 E2E bổ sung đạt cho mobile quét nhập → admin kiểm nhận/xếp ô → xuất/bàn giao shipper và chặn admin kiểm nhận khi quét chưa đủ. Tổng 10 E2E liên quan đạt. Không phát hành lại APK vì không thay mã native.
- Giới hạn bộ hồi quy cũ: `test_workflow.py` còn hai test dùng SKU đơn vị “chiếc” và tồn gộp chưa có mã Thùng, bị quy tắc từng Thùng hiện tại từ chối (422/409). Một số test phiếu xuất cũ trong `modules-workflow.spec.ts` phụ thuộc tồn do test chạy trước tạo, không chạy độc lập trên fixture trống. Không bỏ kiểm tra nghiệp vụ để làm các test này xanh; đã thêm E2E kho tổng tự chuẩn bị hàng qua API thật trên database test. Không tuyên bố toàn bộ test suite đạt.

## 46. Nền và giao diện các cổng web (12/12/2026)

Làm mới lớp trình bày, không đổi route, quyền, API, số tồn, phiếu hoặc các bước quét.
Không thêm thư viện, ảnh/font ngoài hoặc dữ liệu minh họa vào kho đang sử dụng.

- Admin/nhà cung cấp: sidebar navy, logo dùng biến thể chữ sáng đã có, mục đang
  chọn teal. Dải tiêu đề trang và dashboard có nét vẽ kệ kho/tuyến giao nhận;
  nền ngoài bảng chuyển sắc nhẹ. Bảng, form, popup vẫn surface trắng dễ đọc.
- Đại lý: giữ điểm nhấn xanh lá, nền xanh nhạt, phần giới thiệu có khung; banner
  kho dùng ảnh có sẵn với lớp màu để tiêu đề trắng rõ hơn.
- Shipper web: giữ màu cam và bốn tab, thêm dải tiêu đề navy với nét kho vận.
- Đăng nhập: giữ ảnh kho và form, bổ sung ánh màu teal/amber nhẹ cùng hạt nền tĩnh;
  không đổi xác thực hoặc cách báo lỗi.
- Không animation nền. Pseudo-element không bắt click; bản in bỏ nền trang trí
  và đưa chữ tiêu đề về màu tối. Đây là thay đổi **website**, không chỉnh APK Android.

Tệp chính: `frontend/src/surface-theme.css` được import sau theme cũ trong `main.ts`;
`public/brand/warehouse-lines.svg` là vector trang trí nội bộ, không phải bản đồ thực tế.
`AdminLayout.vue`/`PartnerShell.vue` dùng prop `dark` của logo dùng chung;
`LoginPage.vue` chỉ đổi lớp phủ nền. Không cần migration, ERD/class nghiệp vụ giữ nguyên.

Kiểm tra: build kèm vue-tsc qua; **58 unit tests** qua; **11 E2E** branding/surface
qua, gồm đăng nhập bằng bàn phím, lỗi API, logo, asset SVG, không tràn toàn trang
ở 1440/1024/390/360, chữ tiêu đề và chế độ in. Không chạy lại toàn bộ nghiệp vụ backend
vì lượt này không sửa backend. ESLint web vẫn có giới hạn thiếu `eslint.config.*`
đã ghi ở các mục trước, không coi build là bằng chứng lint thành công.

Đã xem ảnh desktop/mobile sau tải đầy đủ:
[Admin desktop](docs/screenshots/surfaces/admin-1440.png),
[Admin 360px](docs/screenshots/surfaces/admin-360.png),
[Đại lý](docs/screenshots/surfaces/retailer-1440.png),
[Shipper web](docs/screenshots/surfaces/shipper-390.png).
Ảnh dùng database test riêng; không coi các số đếm trong ảnh là dữ liệu thật của kho.

## 45. Ứng dụng mobile chỉ quét nhập kho (12/12/2026)

### Phạm vi hoàn thành

Đã tạo app Android native riêng **TTH Quét nhập kho**, app ID
`com.distriflow.inboundscanner.debug`, không gộp với trang admin hoặc app shipper.
[APK cài thử](distriflow/artifacts/TTH-Inbound-Scanner-debug.apk),
[hướng dẫn cài/kết nối/build](distriflow/android-inbound-scanner/README.md),
[metadata và SHA256](distriflow/artifacts/inbound-scanner-build.json).

- Đăng nhập bằng tài khoản admin của kho, chọn phiếu nhập đã được duyệt và có mã
  riêng từng Thùng. Không tạo tài khoản/role mới, không đổi mật khẩu đã có.
- 100 kiện bắt đầu **0/100**; mỗi mã đúng lần đầu tăng một: **1/100**, **2/100**…
  Không tự đánh dấu theo số kế hoạch, không có nút quét hàng loạt. Mã sai/trùng không tăng.
- Camera có chế độ quét liên tiếp; có ô mã/đầu đọc bàn phím dự phòng. Chỉ báo nhận
  thành công sau khi server trả lời. Bộ đếm luôn lấy từ PostgreSQL qua API.
- Đủ **100/100** chỉ báo **Chờ admin kiểm nhận**. App không duyệt phiếu, không kiểm
  nhận, không xếp vị trí, không nhập/xuất tồn hoặc xác nhận giao hàng.
- **Admin → Nhập kho** chỉ còn tiến trình readonly, thanh tiến độ, danh sách mã/tem
  và thao tác xử lý phiếu. Không hiện form hoặc camera quét nhập. Nút kiểm nhận vẫn
  khóa khi chưa đủ mã. Quét xuất và app shipper hiện có không đổi.
- Danh sách phiếu/lịch sử kiện phân trang SQL 20 dòng, giới hạn tối đa 50. App đồng
  bộ mỗi phản hồi quét và khoảng 5 giây khi đang mở/không nhập; web dùng realtime
  hiện có, thường khoảng 3 giây cộng thời gian tải API, không phải push nền.

### Ranh giới quyền: cùng tài khoản, khác phiên

`POST /auth/inbound-scanner-login` kiểm tra mật khẩu tài khoản kho trước khi tạo
session **purpose=inbound-scanner**; profile chỉ trả quyền **inbound.scan**.
Backend chặn session đó trên tất cả đường dẫn ngoài `/inbound-scanner`, `/auth/me`,
`/auth/logout`. Có mật khẩu admin để đăng nhập app không có nghĩa app nhận session
quản trị đầy đủ. Phiên web admin tiếp tục hoạt động riêng, không bị đăng xuất bởi app.

```mermaid
flowchart LR
    A[Tài khoản admin trong PostgreSQL] --> B[Đăng nhập web]
    A --> C[Đăng nhập app quét nhập]
    B --> D[Phiên web: duyệt / kiểm nhận / xếp vị trí]
    C --> E[Phiên inbound-scanner: chỉ xem phiếu và quét]
    E --> F[0/100 → 1/100 → 100/100]
    F --> G[Admin theo dõi realtime]
    G --> D
    E -. Bị chặn .-> X[API quản trị / kiểm nhận / xuất kho]
```

Quét nhập giữ cookie/CSRF/version/Idempotency-Key và audit theo tài khoản thực hiện.
Mất mạng/5xx giữ đúng body/version/key để thử lại, khóa mã mới tới khi đối chiếu xong;
không tự tăng bộ đếm hoặc xác nhận offline. Đóng app mất phiên/lệnh trong RAM: phải
đăng nhập và tải tiến trình server, mã đã nhận không được đếm lại.

Không ghi password/session/CSRF xuống file, chỉ lưu URL server; tắt backup/transfer.
HTTP chỉ cho localhost/IP nội bộ ở debug, release chỉ HTTPS; không bỏ TLS hoặc theo
redirect. Cùng tài khoản admin vẫn được audit cùng người dùng đó, không giả định mỗi
máy là một nhân viên khác nhau. Khóa/đổi role tài khoản có hiệu lực ở backend.

### Module, API và cơ sở dữ liệu

```text
distriflow/
  android-inbound-scanner/      APK, UI native, repository, progress, pending scan
  android-shipper/              Toolchain/helper HTTP/URL/camera dùng lại có chọn lọc
  backend/app/modules/
    auth/                      Phiên đăng nhập có purpose, chặn quyền ngoài scanner
    inbound/scanner_router.py  Chỉ các endpoint quét nhập
    inbound/scanner_schemas.py DTO tiến trình, phiếu và lịch sử có OpenAPI
    inventory/carton_service.py Luật mã đúng/trùng, version và dấu quét hiện có
  frontend/src/features/
    inbound/InboundPage.vue    Theo dõi readonly + xử lý chứng từ của admin
    inventory/CartonPanel.vue  Danh sách/tem/tiến trình dùng chung
```

| API mobile | Nội dung |
|---|---|
| `POST /auth/inbound-scanner-login` | Phiên chỉ quét bằng tài khoản kho |
| `GET /inbound-scanner?offset=0&limit=20` | Phiếu approved, có QR, đúng kho |
| `GET /inbound-scanner/{id}` | Version, trạng thái, scanned/total và canScan |
| `GET /inbound-scanner/{id}/scans` | Lịch sử mã đã nhận, có phân trang |
| `POST /inbound-scanner/{id}/scan` | Một mã + version; bắt buộc CSRF/idempotency |

Migration **20261212_13** thêm duy nhất cột `access_sessions.purpose` với CHECK
`web/inbound-scanner`. Phiên cũ mặc định web; không đổi tài khoản, không backfill mã
hoặc tăng tồn. Đã áp dụng migration và `alembic check` không thấy lệch model/schema.
Hiện có **33 bảng, 187 cột, 58 FK**; từ điển mục 11 và [ERD vật lý](docs/diagrams/erd-full.svg)
đã sinh lại từ PostgreSQL. Khi đối chiếu: 0 Carton, tổng tồn cũ 4.900 giữ nguyên;
phiếu/100 mã trong kiểm thử nằm trong database test riêng, không seed vào kho đang dùng.

```mermaid
erDiagram
    USERS ||--o{ ACCESS_SESSIONS : user_id
    USERS |o--o{ CARTONS : inbound_scanned_by
    INBOUND_REQUESTS ||--o{ INBOUND_LINES : request_id
    INBOUND_LINES ||--o{ CARTONS : inbound_line_id
    ACCESS_SESSIONS {
        string token_hash PK
        string user_id FK
        string purpose "web / inbound-scanner"
        string csrf_token
        datetime expires_at
    }
```

```mermaid
classDiagram
    MainActivity ..> ScannerRepository : login / list / scan / progress
    ScannerRepository ..> PendingScan : preserve body and key
    ScannerRepository ..> ScanProgress : validate server counts
    ScannerRepository ..> ScannerRouter : HTTPS API
    ScannerRouter ..> AccessSession : scan-only boundary
    ScannerRouter ..> CartonService : one valid code once
    CartonService ..> Carton : scan time and actor
    AdminInboundView ..> CartonService : readonly progress
```

### Kiểm chứng và giới hạn

- APK debug build, **6 JVM tests qua**, Android lint qua với cảnh báo (toolchain/SDK
  đã pin, chuỗi giao diện tiếng Việt và API Android cũ). Không tự nâng dependency.
- Backend SQLite scanner + access + shipper: **31 qua, 1 bỏ qua concurrency**;
  chạy lại riêng scanner sau khai báo response DTO: **19 qua, 1 bỏ qua**.
- PostgreSQL database test riêng: **20 scanner tests qua**, gồm hai máy cùng version
  chỉ một lần tăng, phạm vi kho, CSRF/idempotency, role/khóa/hết phiên và 100 mã không ghi tồn.
- Frontend build/vue-tsc và **58 unit tests qua**. E2E **3 tests qua**, bao gồm
  0/100→1/100→100/100 hiển thị trên admin, không còn form/camera quét nhập, chỉ admin
  mới kiểm nhận, và hồi quy xuất/shipper. Ảnh tại `docs/screenshots/inbound-scanner/`
  là dữ liệu kiểm thử. ESLint web vẫn thiếu `eslint.config.*` như giới hạn có sẵn.
- **Chưa kiểm thử UI/camera trên điện thoại hoặc emulator**: lúc kiểm tra không có
  thiết bị ADB kết nối/AVD cấu hình. APK build không phải bằng chứng camera vật lý
  đã hoạt động. Không cài lên thiết bị người dùng trong lượt này.
- Chỉ Android, chưa có iOS/store, push nền hoặc hàng đợi quét offline bền vững.

## 44. Bản đồ 10.000 ô — một Thùng mỗi ô (11/12/2026)

### Quy cách hiện hành

**20 kệ × 5 tầng × 100 ô = 10.000 vị trí**, sức chứa mỗi ô **1 Thùng**.
Một SKU có thể trải trên nhiều ô, không còn gom cả SKU vào một vị trí. Nhập 100
Thùng phải quét 100 mã và xếp 100 ô. Không dùng pallet.

| Cấp / kích cỡ quy ước | Tầng | Thùng mỗi ô | Ô mỗi tầng toàn kho |
|---|---:|---:|---:|
| 5 · Rất to | 1 | 1 | 2.000 |
| 4 · To | 2 | 1 | 2.000 |
| 3 · Vừa | 3 | 1 | 2.000 |
| 2 · Nhỏ | 4 | 1 | 2.000 |
| 1 · Rất nhỏ | 5 | 1 | 2.000 |

Ánh xạ cấp vào từng tầng là cách áp dụng yêu cầu Thùng to thấp/nhỏ cao vào 5 tầng.
Đây là cấu trúc mô phỏng theo yêu cầu, không phải bản vẽ khảo sát hoặc tính toán tải trọng.
Mã ô mới từ `K01-T01-C001` đến `K20-T05-C100`.

### Giao diện và cấu trúc module

- Vào **Admin → Tồn kho → Bản đồ 10.000 vị trí**.
- Mỗi tầng có 20 kệ. Chọn đoạn `001–020`, `021–040`, … `081–100` để xem ô nhỏ;
  mặt bằng tối đa 400 nút, mặt đứng một kệ tối đa 100 nút trong một đoạn.
- Trống / có hàng / đã giữ / không khả dụng / chưa khai báo có màu, icon và tên
  trạng thái truy cập được. Bấm ô xem SKU, mã Thùng, lượng giữ và sức chứa 0/1 hoặc 1/1.
- Tìm theo địa chỉ, SKU, tên hàng, chủ hàng hoặc mã Thùng trên toàn bộ sơ đồ, nhảy
  đúng kệ/tầng/đoạn. Realtime giữ nguyên lựa chọn, báo dữ liệu cũ nếu tải thất bại.
- `RackMap.vue`: chọn tầng/kệ/đoạn và chi tiết; `RackFloorPlan.vue`: ô nhỏ 2D;
  `rack-map.ts`: quy tắc trình bày; `rack-api.ts`: API. Không tạo tồn ở frontend.
- Backend: `catalog/storage_policy.py` cấp→tầng/sức chứa; `inventory/rack_service.py`
  tạo/đọc tọa độ; `inbound/sku_putaway.py` lập kế hoạch một Thùng/ô;
  `inventory/carton_service.py` gắn mã vào ô và giải phóng ô khi xuất.
- Danh mục và quan hệ cung ứng hiển thị chính sách mới. Vị trí ngoài sơ đồ được gắn
  nhãn riêng, tránh nhầm địa chỉ cũ với ô mới.

```mermaid
flowchart LR
    A[Nhà cung cấp gửi phiếu] --> B[Admin duyệt và quét từng Thùng]
    B --> C[Kiểm nhận đủ mã]
    C --> D{Đủ ô trống đúng tầng?}
    D -- Không --> E[409: không ghi tăng tồn một phần]
    D -- Có --> F[Khóa kho: mỗi Thùng một ô]
    F --> G[Giữ hàng / soạn / quét xuất]
    G --> H[Đủ hai xác nhận kho và shipper]
    H --> I[Trừ tồn một lần và giải phóng ô]
    I --> J[Giữ địa chỉ lịch sử của Thùng đã xuất]
```

### PostgreSQL và an toàn dữ liệu

Migration **20261211_12** đã áp dụng; Alembic check không phát hiện lệch model/schema.
Schema hiện tại **33 bảng, 186 cột, 58 FK**; [ERD đầy đủ](docs/diagrams/erd-full.svg),
[ERD nhập kho](docs/diagrams/erd-inbound.svg), từ điển vật lý tại mục 11.

- `storage_locations.layout_version`: 1 giữ địa chỉ cũ; 2 là sơ đồ ô một Thùng.
  UNIQUE tọa độ có cả phiên bản. CHECK giới hạn layout 2: kệ 1–20, tầng 1–5, ô 1–100.
- `cartons.slot_id`: FK nullable + UNIQUE cho ô đang chiếm. `location_id` vẫn giữ địa
  chỉ lịch sử sau xuất. Hai Thùng không thể cùng giữ một `slot_id`.
- Lập kế hoạch đủ tất cả dòng trước khi ghi tồn, khóa warehouse và ô trong transaction.
  Hàng cách ly vẫn chiếm một ô, không được cấp xuất; đã giữ chưa giải phóng ô.
- `sku_locations` chỉ giữ lịch sử cơ chế cũ, không tạo liên kết mới cho luồng ô một Thùng.
  Phiếu legacy không được ghi tồn gộp vào layout 2.
- Đã khai báo **10.000 ô mới** trên PostgreSQL đang chạy, có audit lệnh cấu hình.
  **800 địa chỉ cũ và tổng tồn 4.900 được giữ nguyên**, không tự tách, di chuyển,
  xóa hoặc sinh dấu quét cho tồn cũ. Khi đối chiếu lần này, bảng `cartons` đang có 0 dòng.
  Ô mới trống không có nghĩa kho không còn hàng cũ: banner chỉ rõ tồn ngoài sơ đồ.

```mermaid
erDiagram
    WAREHOUSES ||--o{ STORAGE_LOCATIONS : warehouse_id
    SKUS ||--o{ CARTONS : sku_id
    INBOUND_LINES ||--o{ CARTONS : inbound_line_id
    STORAGE_LOCATIONS |o..o| CARTONS : "slot_id UNIQUE: chiem o hien tai"
    STORAGE_LOCATIONS |o..o{ CARTONS : "location_id: dia chi lich su"
    INVENTORY_BALANCES |o--o{ CARTONS : balance_id
    STORAGE_LOCATIONS ||--o{ BALANCE_LOCATIONS : location_id
    INVENTORY_BALANCES ||--o| BALANCE_LOCATIONS : balance_id
```

```mermaid
classDiagram
    class RackMapView {
        selectedLevel
        selectedRack
        segmentOf20Columns
        jumpToLocation()
    }
    class UnitSlotPlanner {
        planAllBeforePosting()
        gradeToLevel()
    }
    class StorageLocation {
        layout_version
        rack_row
        rack_level
        rack_bay
    }
    class Carton {
        code
        slot_id_unique_nullable
        location_id_historical
        scanInbound()
        scanOutbound()
        releaseSlotOnIssue()
    }
    RackMapView ..> StorageLocation : API / realtime
    UnitSlotPlanner ..> StorageLocation : lock / select empty
    UnitSlotPlanner ..> Carton : place one carton
    Carton ..> StorageLocation : active slot and historical address
```

### Đối chiếu và kiểm thử

- Dùng skill Spreadsheets chỉ đọc đặc tả Agents (M02.03, M03.05, M04.01,
  M06.02, M08.03), giữ an toàn tồn/phân quyền; quy cách sức chứa theo yêu cầu mới.
- Frontend: 58 unit tests qua; build kèm vue-tsc qua. ESLint vẫn bị chặn bởi cấu hình
  ESLint 9 thiếu `eslint.config.*` có sẵn từ trước, không coi là đã lint thành công.
- Backend SQLite: 47 tests qua, 4 bỏ qua ở suite rack/carton/legacy putaway/cấp;
  hồi quy product-code/distribution sau cập nhật fixture: 13 qua, 1 bỏ qua.
  Suite ô một Thùng (đủ 5 cấp, thiếu chỗ, UNIQUE và biên tọa độ): 11 qua, 1 bỏ qua DDL PostgreSQL.
- PostgreSQL database kiểm thử riêng: 16 tests carton/unit-slot qua; kiểm tra bổ sung
  luồng 100 Thùng→100 ô→xuất→tái sử dụng ô và migration giữ dữ liệu cũ: 2 tests qua.
- Trình duyệt: lượt cuối **12/12 tests qua**, gồm 7 bản đồ (phân đoạn, ô cuối,
  bàn phím, trạng thái, lỗi API, realtime thật) và 5 QR/carton, camera QR giả lập,
  retry cùng lệnh.
  Không chạy toàn bộ suite legacy hoặc thử bằng máy quét/điện thoại vật lý.
- Ảnh có hàng trong `docs/screenshots/rack-map/` là fixture kiểm thử, không phải tồn
  nghiệp vụ được tạo thêm trong PostgreSQL. Đã xem ảnh desktop/mobile và kiểm tra
  không tràn ngang toàn trang ở 1440/1024/390/360 px.

## 43. QR riêng từng Thùng và một vị trí cho mỗi SKU (11/12/2026)

> Lịch sử: quy cách một SKU/một ô và sức chứa ở mục này đã được thay thế bởi mục 44. Luồng quét từng Thùng vẫn giữ nguyên.

### Quy tắc hiện hành

Quyết định mới của người dùng thay thế cách chia một SKU ra nhiều ô hoặc gom nhiều
Thùng vào một kiện của các mục lịch sử 21/22/39. **SKU nhận diện chủng loại**, mã
`TH-<32 ký tự hex>` nhận diện một Thùng riêng biệt trong suốt luồng nhập–xuất.
Không thêm tầng pallet; quản lý trực tiếp Thùng → SKU → vị trí.

1. Nhà cung cấp chọn SKU đã được admin cấp và nhập số Thùng. Server tạo đúng số mã
   Thùng dự kiến trong cùng giao dịch tạo phiếu; chưa tăng tồn, chưa coi là đã quét.
   Mỗi phiếu mới tối đa 10.000 Thùng, 100 dòng SKU.
2. Supplier hoặc admin mở phiếu để **In tem trang này** (tối đa 100 tem/trang), dán
   mỗi tem lên một Thùng. Tem có mã Thùng, SKU/tên hàng, kho và mã phiếu. QR chỉ chứa
   định danh Thùng, không chứa quyền hay lệnh xác nhận.
3. Kho duyệt phiếu, quét camera hoặc nhập tay **từng mã Thùng**, chọn Đạt/Cách ly.
   Nhập 100 Thùng phải có đủ 100 mã khác nhau. Sai phiếu, mã SKU thay mã Thùng,
   mã trùng và phiên bản cũ bị từ chối. Không có nút quét tất cả hoặc tự lấy số dự kiến
   làm lượng thực nhận; số Đạt/Cách ly trong form mới chỉ đọc từ kết quả quét server.
4. Chỉ khi đủ mã và lý do cách ly hợp lệ mới kiểm nhận. Kiểm nhận chưa tăng tồn.
   **Xác nhận nhập kho & tự xếp vị trí** mới tạo bút toán, gán từng Thùng vào số dư/vị trí.
5. Mỗi SKU trong một kho có đúng một ô riêng; SKU khác không dùng chung. Nhập thêm
   cùng SKU trở về ô đó, kể cả ô đã hết hàng. Không tự chia hoặc dời ô khi đầy; báo
   thiếu chỗ và rollback toàn bộ lần nhập, không ghi nhận một phần.
6. Cấp 5 (Thùng rất to) tầng 1–2/500 Thùng; cấp 4 (to) tầng 3–4/600; cấp 3 (vừa)
   tầng 5–6/700; cấp 2 (nhỏ) tầng 7–8/800; cấp 1 (rất nhỏ) tầng 9–10/900.
   Admin phân cấp theo quy cách; không suy diễn kích thước vật lý khi chưa có dữ liệu.
7. Kho duyệt xuất để giữ đúng các Thùng đạt, đúng SKU/số dư. Quét từng mã đã được giữ
   mới **Xác nhận soạn xong**. Thùng cách ly hoặc đã cấp cho phiếu khác không được dùng.
   Hủy phiếu ở bước cho phép giải phóng cả lượng giữ và danh sách mã Thùng.
8. Đóng kiện tạo **một kiện cho một Thùng**, giữ nguyên mã `TH-…`; số kiện bằng tổng
   Thùng, không nhập số kiện gom tùy ý cho phiếu mới. Shipper quét chính danh sách
   Thùng đó trước khi xác nhận nhận hàng. Tồn chỉ giảm một lần sau đủ hai xác nhận
   kho/shipper; xác nhận giao hàng và đại lý nhận vẫn giữ quy trình hiện hành.

### Dữ liệu cũ — không hợp thức hóa bằng mã giả

- Migration **20261211_11** thêm bảng/cột, không sinh Thùng cho số dư cũ, không sửa
  mã SKU, không xóa hoặc di chuyển tồn. Tại lúc kiểm tra: `cartons=0`, `sku_locations=0`
  trên database đang dùng; dữ liệu quét trong kiểm thử nằm ở database/schema test riêng.
- Phiếu đã tồn tại giữ `carton_tracking=false`, hiển thị nhãn phiếu cũ. Phiếu mới do
  ORM/API tạo luôn bật quản lý Thùng; client không có tham số để tắt quy tắc này.
- **Tồn ghi sổ cũ vẫn còn**, nhưng tồn đại lý được phép chọn cho phiếu xuất mới chỉ
  tính lượng có mã Thùng riêng và còn khả dụng. Không đồng nghĩa xóa tồn hoặc ghi xuất.
  Cần một đợt đối chiếu vật lý/định danh được phê duyệt riêng nếu muốn chuyển tồn cũ;
  lần này không tự triển khai hoặc chạy chuyển đổi đó.
- SKU cũ đang nằm nhiều vị trí/sai tầng/trộn SKU sẽ báo cần đối chiếu, không tự di chuyển.
  Phiếu bàn giao legacy dùng số dư đã trộn mã Thùng mới sẽ bị chặn để tránh ghi xuất
  các danh tính chưa xác định. Lịch sử phiếu hoàn tất không bị sửa lại.

### Cấu trúc và ERD

- `inventory/carton_models.py`: `Carton` và `SkuLocation` (SQLAlchemy, PostgreSQL).
- `inventory/carton_service.py`: cấp mã, tiến độ, phân trang, quét/kiểm tra/cấp phát,
  giải phóng và ghi xuất định danh trong giao dịch có sẵn; không tự commit riêng.
- `inbound/sku_putaway.py`: chọn/kiểm tra vị trí riêng, cấp/tầng và sức chứa; khóa kho
  để hai phiếu cùng SKU nhập đồng thời không tạo hai vị trí. UNIQUE bảo vệ mỗi SKU/kho
  và mỗi vị trí; không chỉ dựa vào state frontend.
- `inbound` / `outbound` giữ route guard, phạm vi bản ghi, version, CSRF,
  Idempotency-Key và audit. Thêm `GET /{id}/cartons`, `GET /{id}/detail`,
  `POST /{id}/scan-carton` dưới hai nhóm `/api/v1/inbound-requests` và
  `/api/v1/outbound-requests`. Danh sách mã phân trang SQL tối đa 100 dòng/lần.
- `CartonPanel.vue` + `carton-api.ts`: UI dùng chung nhập/xuất, camera dùng lại
  `QrCamera.vue`, in tem dùng lại `PackageQrLabels.vue`. Camera dừng khi đóng khung,
  đổi phiếu/version hoặc mất mạng; không tự bật. Retry mất phản hồi giữ cùng lệnh;
  bộ đếm chỉ lấy kết quả server. Bản đồ hiện SKU được giữ vị trí kể cả ô đã hết hàng.

```mermaid
erDiagram
    skus ||--o{ cartons : identifies_type
    inbound_lines ||--o{ cartons : supplies
    outbound_lines |o--o{ cartons : allocated_to
    inventory_balances |o--o{ cartons : records_stock
    storage_locations |o--o{ cartons : located_at
    warehouses ||--o{ sku_locations : contains
    skus ||--o{ sku_locations : dedicated_home
    storage_locations ||--o| sku_locations : exclusive_location
```

Quan hệ trên có cột nullable trước khi xếp/cấp phát; mã Thùng vẫn được giữ sau xuất.
ERD vật lý đầy đủ và từ điển mục 11 sinh lại từ PostgreSQL: **33 bảng, 184 cột, 57 FK**.
OpenAPI/metadata/DOT/SVG đã cập nhật; Alembic check không phát hiện lệch model/schema.

### Kiểm tra và giới hạn

- **9 kiểm thử PostgreSQL**: luồng 100 mã nhập/100 mã xuất/100 mã shipper và ghi xuất
  đúng một lần; chặn thiếu/trùng/sai, phân trang, CSRF/quyền, cách ly, hủy phiếu,
  một vị trí/SKU, vượt sức chứa và tranh chấp đồng thời.
- Hồi quy SQLite: **31 đạt, 1 bỏ qua** ở access/rack/role/Android; **37 đạt, 3 bỏ qua**
  ở cấp mã/cung ứng/putaway legacy/cấp hàng. Fixture putaway legacy đánh dấu rõ phiếu
  trước quy trình mã Thùng. Không tuyên bố đã chạy toàn bộ suite cũ.
- Frontend build/type-check và **58 unit tests** đạt. **12 E2E** QR Thùng, QR shipper,
  bản đồ/realtime đạt; camera giả lập cung cấp ảnh QR thật cho bộ giải mã trên trình duyệt,
  API/database test cô lập. Có kiểm thử mất mạng và retry cùng Idempotency-Key.
- Đã xem ảnh [tem nhà cung cấp](docs/screenshots/cartons/supplier-labels.png),
  [kiểm nhận kho](docs/screenshots/cartons/warehouse-inbound.png),
  [soạn xuất mobile](docs/screenshots/cartons/warehouse-outbound-mobile.png).
  Chưa thử camera điện thoại/máy quét/máy in vật lý. Chưa build lại APK; API shipper
  không đổi, danh sách kiện nay là mã từng Thùng. Web camera cần HTTPS hoặc localhost.
- Các quy trình kiểm nhận thiếu hàng phải xử lý sai lệch trước khi chốt phiếu mới;
  không cho chốt nhập một phần hoặc xác nhận hàng chưa quét. Chưa bổ sung màn đối chiếu
  để chuyển tồn legacy thành mã Thùng, vì không được giả định đã kiểm đếm vật lý.
- Skill Spreadsheets dùng đọc UC M03.04/M03.05/M06.02/M06.03/M08.03 trong Agents;
  giữ các bất biến ghi sổ và ưu tiên yêu cầu mới của người dùng về từng Thùng/vị trí.
  Không sửa workbook. Giới hạn ESLint thiếu `eslint.config.*` của repo vẫn như trước.

## 42. Thiết kế lại bản đồ tồn kho 2D (11/12/2026)

Theo yêu cầu mới, đây là **bố cục minh họa cho sản phẩm demo**, chưa phải bản vẽ kho
đo đạc. Chỉ thay cách trình bày và điều hướng; không tạo tồn mẫu, không đổi PostgreSQL,
API, quyền, sức chứa, cấp sản phẩm hoặc quy trình nhập/xuất.

### Giao diện và cách dùng

- **Tồn kho → Bản đồ 800 vị trí**: sơ đồ sáng, kệ đơn H01–H08, mỗi tầng có 80 vị trí.
  Khoảng cách/lối đi giữa các cặp dãy chỉ để đọc sơ đồ; không phải vị trí hay diện tích
  được thêm vào database. Giữ đủ 8 hàng × 10 tầng × 10 cột.
- Chọn tầng 01–10; mỗi tầng có số vị trí ghi nhận hàng và thanh tỷ lệ vị trí có hàng.
  Đây là tỷ lệ vị trí, không phải phần trăm tổng sức chứa hàng hóa của tầng.
- Ô kệ hiển thị cột, biểu tượng trạng thái, số Thùng ghi sổ và thanh mức chứa. Trống,
  có hàng, có hàng đã giữ, có hàng không khả dụng và chưa khai báo được phân biệt;
  ô chưa khai báo không được coi là vị trí trống đã tồn tại.
- Chọn ô mở địa chỉ Hàng/Tầng/Cột, trạng thái, mức chứa và từng dòng SKU: tồn ghi sổ,
  khả dụng, đã giữ, không khả dụng. Nút **Xem mặt đứng dãy này** / **Xem trên mặt bằng**
  giữ đúng tọa độ đang chọn. Bấm tên dãy H01–H08 mở mặt đứng đúng dãy.
- Mặt đứng hiển thị 100 ô theo 10 tầng (trên cao đến dưới thấp). Tìm mã vị trí/SKU/
  chủ hàng trên toàn kho, nhảy đến kết quả; lọc theo trạng thái như trước.
- Sức chứa hiển thị theo quy tắc người dùng: cấp 5 tầng 1–2/500 Thùng; cấp 4 tầng
  3–4/600; cấp 3 tầng 5–6/700; cấp 2 tầng 7–8/800; cấp 1 tầng 9–10/900. Phần trăm
  dùng **tồn ghi sổ**, không dùng tồn khả dụng. Vượt 100% vẫn hiện số và cảnh báo,
  thanh vẽ giới hạn 100%, không tự sửa dữ liệu. Dòng cũ khác đơn vị Thùng không cộng
  lẫn hoặc tự quy đổi; giữ số gốc trong chi tiết.
- SSE cập nhật dữ liệu theo API hiện có; khi tải thất bại vẫn đánh dấu dữ liệu cũ.
  Khởi tạo vị trí vẫn phải xác nhận riêng, không tự chạy khi mở bản đồ.
- Mobile cuộn ngang phần chọn tầng và vùng bản đồ độc lập, không làm tràn toàn trang;
  bảng chi tiết xuống dưới. Có focus bàn phím và không phụ thuộc riêng vào màu sắc.

### Cấu trúc code và kiểm tra

- `RackMap.vue`: bố cục, lọc/tìm, chọn tọa độ, mặt đứng và chi tiết.
- `RackFloorPlan.vue`: component mặt bằng kệ/lối đi, phát sự kiện chọn ô/chọn dãy.
- `rack-map.ts`: hàm trình bày cấp/sức chứa và tổng Thùng, không có lệnh ghi tồn.
- Type-check/build thành công; **58 unit tests** đạt. **8 E2E** gồm bộ bản đồ và hồi
  quy khởi tạo 800 vị trí: trạng thái, tìm kiếm, bàn phím, chuyển mặt bằng/mặt đứng,
  cảnh báo sức chứa, lỗi API và cập nhật tồn qua sự kiện thực trên database kiểm thử.
- Xem ảnh [mặt bằng desktop](docs/screenshots/rack-map/floor-1440.png),
  [mặt đứng](docs/screenshots/rack-map/elevation-redesign.png),
  [mobile](docs/screenshots/rack-map/floor-390.png). Đã kiểm tra 1440/1024/390/360px.
  Ảnh có dữ liệu fixture phục vụ kiểm thử giao diện, không phải hàng tồn thực tế.
- ESLint chưa chạy được do repo thiếu `eslint.config.*` cho ESLint 9; không báo lint
  đạt và không thay cấu hình lint ngoài phạm vi. Không có migration/backend thay đổi.
- Skill Spreadsheets dùng để đối chiếu UC M02.03, M04.01/UI03 về địa chỉ vị trí và
  phân tách tồn; chỉ đọc workbook Agents, không sửa đặc tả.

## 41. Khởi động website bằng một lệnh (11/12/2026)

Tại thư mục gốc `E:\Code\Class`, chạy `.\start.cmd`. Nếu terminal đang ở `distriflow`,
chạy `..\start.cmd`. Không cần mở ba terminal hay build lại khi chỉ muốn chạy website.

- `start.cmd` gọi `distriflow/start.ps1` bằng PowerShell với ExecutionPolicy Bypass chỉ
  cho tiến trình hiện tại, không đổi chính sách hệ thống.
- Launcher tự mở Docker Desktop nếu daemon chưa sẵn sàng, chờ tối đa 120 giây; dùng
  đúng `infra/.env` và `infra/compose.yaml`, chỉ bật service `db` với volume hiện có.
- Backend mới chạy migration Alembic hiện có rồi Uvicorn tại localhost:8000; frontend
  chạy Vite strictPort tại localhost:5173. Cả hai chạy nền, không mở cửa sổ terminal mới.
- Chỉ mở trình duyệt sau khi API và frontend trả HTTP 200. Dịch vụ đang chạy khỏe được
  dùng lại. Cổng bị chương trình khác chiếm sẽ báo lỗi, không kill hoặc thay cổng.
- Có khóa chống chạy hai launcher đồng thời. Timeout/lỗi không dừng các dịch vụ đã chạy;
  chạy lại tiếp tục kiểm tra. Log riêng trong `.runtime/launcher/` (được gitignore).
- Giữ cấu hình, tài khoản và dữ liệu nghiệp vụ; không seed hoặc import mật khẩu, không
  xóa volume, không tự cài/nâng dependency. Docker/Python/Node và dependencies/config
  phải có sẵn. Docker/WSL yêu cầu thao tác lần đầu thì người dùng hoàn tất rồi chạy lại.
- `backend/start.ps1` nhận đường dẫn Python do launcher phát hiện, vẫn dùng được riêng.
  Tùy chọn `-NoBrowser` phục vụ kiểm tra mà không mở trình duyệt.

Đã kiểm tra parser PowerShell, chạy khởi động thực tế database → backend → frontend,
và chạy lại đạt `Ready` với hai thông báo dùng lại dịch vụ. Nhánh tự bật Docker Desktop
chưa thử từ trạng thái Docker Desktop đóng hoàn toàn; database container đang tắt đã
được bật và chờ healthy thành công. Hướng dẫn ngắn ở đầu `distriflow/README.md`.
Không thay API/schema hoặc mã frontend, nên không cần build lại hay migration mới.

## 40. Tự cấp mã sản phẩm thống nhất nhập – xuất

### Quy tắc và cách sử dụng

- Admin vào **Tài khoản & đối tác → Nhà cung cấp → Quan hệ cung ứng theo SKU**. Chọn nhà cung cấp, nhập tên/quy cách sản phẩm, chọn cấp lưu kho; đơn vị cố định **Thùng**. Để trống Mã SKU để hệ thống cấp mã khi lưu thành công.
- Mã nội bộ có dạng `SP-` + 12 ký tự hexadecimal viết hoa, ví dụ minh họa `SP-A91F03D728BC`. Không suy ra mã từ tên, nhà cung cấp, cấp hàng hoặc vị trí kệ; mã không đổi theo các thông tin đó. Đây không phải mã GS1/EAN của nhà sản xuất.
- Cùng một mặt hàng đã có trong danh mục thì chọn lại mã đó, không cấp thêm mã theo từng nhà cung cấp hoặc từng phiếu. Chọn mã đã có sẽ điền tên và cấp lưu kho để đối chiếu. Vẫn giữ khả năng nhập mã nghiệp vụ theo yêu cầu trước đây.
- Khi tự cấp, tên trùng trong kho (bỏ khác biệt hoa/thường và khoảng trắng) bị chặn, yêu cầu chọn SKU đã có; sản phẩm khác quy cách phải ghi rõ quy cách trong tên. Không tự gộp dữ liệu hoặc kết luận hai sản phẩm cũ là một chỉ theo tên.
- Supplier chỉ chọn mã đã được admin cấp quan hệ cung ứng. Mã trên phiếu nhập, tồn khả dụng của đại lý và phiếu xuất đều được lấy từ cùng bản ghi SKU bằng `sku_id`; không tạo mã mới khi lập chứng từ.
- **Dữ liệu cũ được giữ nguyên**: kiểm tra PostgreSQL đang dùng có 8 sản phẩm, không có mã trống, không có nhóm mã trùng. Không đổi mã, không seed, không thay số lượng tồn hay lịch sử.

### Cấu trúc và kiểm soát

- `backend/app/modules/catalog/product_codes.py`: bộ sinh mã riêng. `schemas.py` cho phép thiếu/null `sku_code` để tự cấp, chuỗi trắng vẫn không hợp lệ. `service.py` cấp mã và tạo SKU + quan hệ cung ứng trong cùng giao dịch; trả `sku_code` thực tế để UI hiển thị.
- Chỉ `catalog.manage` được cấp mã; giữ CSRF, Idempotency-Key và audit hiện có. Retry cùng lệnh trả lại cùng SKU; khóa bản ghi kho tuần tự hóa khai báo tự động theo kho. PostgreSQL `UNIQUE(skus.code)` là lớp bảo vệ cuối cùng khi có cạnh tranh; xung đột mã không được liên kết nhầm sang sản phẩm khác.
- `frontend/src/features/accounts/SupplyRelations.vue`: mã không bắt buộc, chọn SKU có sẵn điền thông tin, hiển thị mã sau khi server lưu. Không tự tạo mã ở trình duyệt.
- Không thêm bảng hay migration; ERD hiện có không thay đổi. Đã cập nhật hợp đồng `distriflow/contracts/openapi.json`. Quan hệ dữ liệu giữ nguyên: `organizations → supply_relationships → skus ← inbound_lines / outbound_lines`; nhà cung cấp và đại lý không tự sở hữu SKU mới của kho.
- Đã dùng skill Spreadsheets đọc UC M02.02/UI12 trong đặc tả Agents để đối chiếu định danh hàng, chống trùng và bảo toàn chứng từ; các yêu cầu mới của người dùng về kho-admin/chủ kho và đơn vị Thùng được ưu tiên. Không sửa workbook.

### Kiểm tra

- Build/type-check frontend thành công; 56 unit tests đạt.
- 41 kiểm thử PostgreSQL cho cấp mã, quan hệ cung ứng, nhập/xuất và cấp lưu kho đạt; sau khi rút gọn định dạng mã đã chạy lại nhóm cấp mã.
- 2 E2E qua Edge + API/database kiểm thử cô lập: tự cấp SKU, reload vẫn giữ mã, supplier chọn đúng SKU và gửi phiếu đến admin; hồi quy nhập mã thủ công/khóa đơn vị Thùng. Kiểm tra không tràn trang ở 360px.
- Không phát hành lại APK; tính năng danh mục dùng backend chung, không thay luồng quét mã kiện của shipper.
