package com.distriflow.shipper.ui;

import android.app.Activity;
import com.google.mlkit.vision.codescanner.GmsBarcodeScannerOptions;
import com.google.mlkit.vision.codescanner.GmsBarcodeScanning;
import java.util.function.Consumer;

/** Camera is delegated to Google Play services. A result is only an input, never permission or proof of receipt. */
public final class PackageScanner {
    private PackageScanner() {}
    public static void open(Activity activity, Consumer<String> result, Runnable cancelled, Consumer<String> failure) {
        GmsBarcodeScannerOptions options = new GmsBarcodeScannerOptions.Builder().enableAutoZoom().build();
        GmsBarcodeScanning.getClient(activity, options).startScan()
            .addOnSuccessListener(barcode -> {
                if (activity.isFinishing() || activity.isDestroyed()) return;
                String code = barcode.getRawValue();
                if (code == null || code.trim().isEmpty()) failure.accept("Không đọc được mã. Hãy nhập mã kiện thủ công.");
                else result.accept(code.trim());
            })
            .addOnCanceledListener(() -> { if (!activity.isFinishing() && !activity.isDestroyed()) cancelled.run(); })
            .addOnFailureListener(error -> { if (!activity.isFinishing() && !activity.isDestroyed()) failure.accept("Chưa mở được camera quét mã. Kiểm tra Google Play services/mô-đun quét mã hoặc nhập mã thủ công."); });
    }
}
