# Popup quản lý tài khoản

- Admin: icon cộng mở tạo, icon bút mở sửa, bấm tên/tài khoản mở chi tiết cho ba nhóm.
- Tách editor/detail khỏi trang danh sách; BaseDialog dùng dialog native, quản lý focus, Escape và modal lồng nhau cho xác thực mật khẩu.
- Thời gian lấy từ AuditLog directory.create/update/delete, không suy ra hoặc backfill ngày giả; bản ghi cũ thiếu nhật ký hiển thị chưa ghi nhận. Không thay schema DB.
- Detail API chỉ accounts.manage, không trả hash/ciphertext/password. Mật khẩu chỉ xem qua endpoint xác thực lại đã có, không đổi cơ chế ẩn 30 giây, no-store và audit.
- Không đổi role khi sửa, không đổi tồn, memberships hoặc quyền. Kiểm thử tạo/sửa/hủy, chi tiết/thời gian, nested password dialog, bàn phím/mobile.
