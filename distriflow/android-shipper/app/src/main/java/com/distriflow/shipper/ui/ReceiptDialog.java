package com.distriflow.shipper.ui;

import android.app.Activity;
import android.app.AlertDialog;
import android.widget.ScrollView;
import android.widget.TextView;
import org.json.JSONArray;
import org.json.JSONObject;
import java.time.OffsetDateTime;
import java.time.ZoneId;
import java.time.format.DateTimeFormatter;

/** Read-only official receipt; all fields come from the scoped receipt API. */
public final class ReceiptDialog {
    private ReceiptDialog() {}
    private static String time(String value) {
        try { return OffsetDateTime.parse(value).atZoneSameInstant(ZoneId.systemDefault()).format(DateTimeFormatter.ofPattern("dd/MM/yyyy HH:mm:ss")); }
        catch (Exception ignored) { return value.isEmpty() ? "Chưa có thời điểm" : value; }
    }
    public static void show(Activity activity, JSONObject receipt) {
        StringBuilder text = new StringBuilder("Mã biên nhận: ").append(receipt.optString("number"))
            .append("\nNhiệm vụ: ").append(receipt.optString("taskCode"))
            .append("\nKho: ").append(receipt.optString("warehouse"))
            .append("\nPhát hành: ").append(time(receipt.optString("issuedAt")));
        JSONArray confirmations = receipt.optJSONArray("confirmations");
        text.append("\n\nXÁC NHẬN HAI BÊN");
        if (confirmations != null) for (int i=0; i<confirmations.length(); i++) {
            JSONObject row = confirmations.optJSONObject(i); if (row == null) continue;
            text.append("\n").append("warehouse".equals(row.optString("side")) ? "Kho" : "Shipper")
                .append(": ").append(time(row.optString("at"))).append(" · Phiên ").append(row.optInt("version"));
        }
        JSONArray packages = receipt.optJSONArray("packages");
        text.append("\n\nKIỆN ĐÃ BÀN GIAO");
        if (packages != null) for (int i=0; i<packages.length(); i++) text.append("\n• ").append(packages.optString(i));
        JSONArray issues = receipt.optJSONArray("stockIssues");
        text.append("\n\nHÀNG ĐÃ GHI XUẤT");
        if (issues != null) for (int i=0; i<issues.length(); i++) {
            JSONObject row = issues.optJSONObject(i); if (row == null) continue;
            text.append("\n").append(row.optString("skuCode")).append(" · Số lượng: ").append(row.opt("quantity"));
        }
        text.append("\n\nChứng từ chỉ đọc từ máy chủ. Đã bàn giao tại kho, không phải xác nhận giao tới đại lý.");
        TextView view = new TextView(activity); view.setText(text); view.setTextSize(16); view.setTextIsSelectable(true);
        int padding = (int)(20 * activity.getResources().getDisplayMetrics().density); view.setPadding(padding,padding,padding,padding);
        ScrollView scroll = new ScrollView(activity); scroll.addView(view);
        new AlertDialog.Builder(activity).setTitle("Biên nhận bàn giao").setView(scroll).setPositiveButton("Đóng",null).show();
    }
}
