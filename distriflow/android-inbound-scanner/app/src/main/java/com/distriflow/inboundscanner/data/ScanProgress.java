package com.distriflow.inboundscanner.data;

/** Values come from the server; never increment this class optimistically. */
public final class ScanProgress {
    public final int scanned, total;
    public ScanProgress(int scanned, int total) {
        if (total < 0 || scanned < 0 || scanned > total) throw new IllegalArgumentException("Tiến trình máy chủ không hợp lệ");
        this.scanned = scanned; this.total = total;
    }
    public String label() { return scanned + "/" + total; }
    public boolean complete() { return total > 0 && scanned == total; }
    public static boolean validCode(String code) { return code != null && code.matches("[A-Z0-9-]{1,80}"); }
}
