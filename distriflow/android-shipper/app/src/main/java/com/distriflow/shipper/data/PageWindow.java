package com.distriflow.shipper.data;

/** Bounds for server-authoritative lists already scoped to the current shipper. */
public final class PageWindow {
    private PageWindow() {}
    public static int pages(int total, int size) { return Math.max(1, (Math.max(0,total) + Math.max(1,size) - 1) / Math.max(1,size)); }
    public static int clamp(int page, int total, int size) { return Math.min(Math.max(1,page),pages(total,size)); }
    public static int start(int page, int total, int size) { return (clamp(page,total,size)-1)*Math.max(1,size); }
    public static int end(int page, int total, int size) { return Math.min(Math.max(0,total),start(page,total,size)+Math.max(1,size)); }
}
