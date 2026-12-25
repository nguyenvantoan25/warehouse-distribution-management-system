# Gói chia sẻ Vercel để kiểm thử — 25/12/2026

- Hiểu “vecel” là Vercel. Chỉ tạo cấu hình và ZIP, không đăng nhập/deploy/upload code hoặc database lên tài khoản ngoài.
- Vercel Services: frontend Vue/Vite và backend FastAPI trong một project/domain. Định tuyến /api trước SPA fallback để giữ cookie HttpOnly SameSite=Strict và avatar cùng origin; giữ CSRF, RBAC, idempotency và WebSocket/SSE hiện có.
- Backend dùng entrypoint riêng, Python 3.12, yêu cầu PostgreSQL online và cookie secure khi VERCEL=1. Không chạy migration/seed trong request/build; không thay database local.
- Đóng gói allowlist nguồn, lockfile, migration, hướng dẫn; loại .env thật, accounts.local.json, dumps, DB, session, logs, node_modules, .tools, Android/APK và Git. Có manifest SHA-256 để kiểm tra gói.
- Database cloud chưa được cấp quyền: cung cấp CLI khởi tạo admin + kho trên DB PostgreSQL trống, chỉ chạy rõ ràng bằng cờ xác nhận và mật khẩu nhập kín. Không copy hoặc đặt lại tài khoản hiện có.
- Xác minh build, unit, runtime guard, bootstrap trên DB kiểm thử riêng và nội dung ZIP. Nêu rõ cloud deploy/SSL/WebSocket thực tế chưa được kiểm tra nếu không có tài khoản Vercel/PostgreSQL online.
