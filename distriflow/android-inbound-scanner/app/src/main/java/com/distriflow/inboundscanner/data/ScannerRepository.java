package com.distriflow.inboundscanner.data;

import com.distriflow.shipper.api.ApiClient;
import com.distriflow.shipper.api.ApiException;
import org.json.JSONObject;

/** The app has no method for receive/putaway/outbound or administration. */
public final class ScannerRepository {
    private final ApiClient api;
    public PendingScan pending;
    public ScannerRepository(String server) { api = new ApiClient(server); }
    public void login(String username, String password) throws Exception {
        JSONObject user = new JSONObject(api.request("POST", "/auth/inbound-scanner-login",
            new JSONObject().put("username", username).put("password", password).toString(), null));
        if (!"inbound-scanner".equals(user.getString("sessionPurpose"))) {
            api.clear(); throw new IllegalStateException("Máy chủ chưa hỗ trợ phiên chỉ quét nhập");
        }
        api.setCsrf(user.getString("csrfToken"));
    }
    public JSONObject documents(int offset) throws Exception {
        return new JSONObject(api.request("GET", "/inbound-scanner?offset=" + offset + "&limit=20", null, null));
    }
    private String path(String id) { return "/inbound-scanner/" + id; }
    private JSONObject checked(JSONObject doc) throws Exception {
        doc.getString("id"); doc.getInt("version"); doc.getString("status");
        JSONObject p=doc.getJSONObject("progress"); new ScanProgress(p.getInt("scanned"),p.getInt("total"));
        return doc;
    }
    public JSONObject detail(String id) throws Exception { return checked(new JSONObject(api.request("GET", path(id), null, null))); }
    public JSONObject history(String id, int offset) throws Exception {
        return new JSONObject(api.request("GET", path(id) + "/scans?offset=" + offset + "&limit=20", null, null));
    }
    public JSONObject scan(JSONObject document, String code) throws Exception {
        if (pending == null) {
            if (!ScanProgress.validCode(code)) throw new IllegalArgumentException("Quét mã Thùng hợp lệ, không dùng mã SKU hoặc đường dẫn");
            pending = new PendingScan(document.getString("id"), code,
                new JSONObject().put("version", document.getInt("version")).put("code", code).toString());
        }
        try {
            JSONObject result = checked(new JSONObject(api.request("POST", path(pending.documentId) + "/scan", pending.body, pending.key)));
            if (!pending.documentId.equals(result.getString("id"))) throw new IllegalStateException("Phản hồi không đúng phiếu");
            pending = null;
            return result;
        } catch (ApiException error) {
            if (error.status < 500) pending = null;
            throw error;
        }
    }
    public void logout() throws Exception { try { api.request("POST", "/auth/logout", "{}", null); } finally { api.clear(); pending = null; } }
    public void clear() { api.clear(); pending = null; }
}
