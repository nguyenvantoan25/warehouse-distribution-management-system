package com.distriflow.shipper.data;

import java.util.HashSet;
import java.util.List;
import java.util.Set;

public final class TaskRules {
    private TaskRules() {}
    public static boolean canScan(String status, boolean accepted, boolean arrived) {
        return "ready_for_handover".equals(status) && accepted && arrived;
    }
    public static boolean canConfirm(String status, boolean accepted, boolean arrived, List<String> packages, Set<String> scanned) {
        return canScan(status, accepted, arrived) && !packages.isEmpty() && scanned.equals(new HashSet<>(packages));
    }
    public static String statusLabel(String status, boolean accepted, boolean arrived) {
        switch (status) {
            case "handed_over": return "Đã xuất kho · Đang giao";
            case "destination_arrived": return "Đã đến đại lý";
            case "delivered": return "Đã giao · Chờ đại lý xác nhận";
            case "completed": return "Hoàn thành";
            case "pending_confirmations": return "Chờ kho xác nhận";
            case "ready_for_handover": return !accepted ? "Chờ nhận nhiệm vụ" : !arrived ? "Đã nhận nhiệm vụ" : "Đang đối chiếu kiện";
            default: return "Trạng thái chưa hỗ trợ — tải lại từ máy chủ";
        }
    }
    public static boolean deliveryInProgress(String status) {
        return "handed_over".equals(status) || "destination_arrived".equals(status) || "delivered".equals(status);
    }
    public static String scanIssue(String code, List<String> packages, Set<String> scanned) {
        if (code == null || code.trim().isEmpty()) return "Nhập mã trên kiện.";
        if (code.trim().length() > 80) return "Mã kiện quá dài (tối đa 80 ký tự).";
        if (!packages.contains(code.trim())) return "Mã không thuộc nhiệm vụ này; tiến độ không thay đổi.";
        if (scanned.contains(code.trim())) return "Kiện đã được đối chiếu; tiến độ không thay đổi.";
        return "";
    }
}
