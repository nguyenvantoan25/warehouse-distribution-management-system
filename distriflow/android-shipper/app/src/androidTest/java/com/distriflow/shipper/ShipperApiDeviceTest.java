package com.distriflow.shipper;

import android.test.InstrumentationTestCase;
import com.distriflow.shipper.api.ApiClient;
import com.distriflow.shipper.api.ApiException;
import com.distriflow.shipper.data.ShipperRepository;
import org.json.JSONArray;
import org.json.JSONObject;
import java.util.UUID;

/** Run only with tests.serve_android_e2e on host port 8002 and adb reverse tcp:8002 tcp:8002.
 * Fixed fixture identity is checked before any mutation. This never targets the working PostgreSQL API. */
public class ShipperApiDeviceTest extends InstrumentationTestCase {
    public void testNativeCookieCsrfScanAndOfficialReceipt() throws Exception {
        String server="http://127.0.0.1:8002";
        ShipperRepository shipper = new ShipperRepository(server);
        JSONObject profile=shipper.login("e2e-shipper","e2e-only-password-29");
        assertEquals("SHIPPER",profile.getString("role"));
        assertTrue(shipper.can("packages.scan"));
        assertFalse(shipper.can("handover.confirm"));
        JSONArray tasks=shipper.tasks();
        assertEquals(1,tasks.length());
        JSONObject task=tasks.getJSONObject(0);
        assertEquals("android-task",task.getString("id"));
        assertEquals("ANDROID-TEST-001",task.getString("code"));
        assertEquals("ready_for_handover",task.getString("status"));
        assertEquals(2,task.getJSONArray("packages").length());
        task=shipper.act("android-task","respond",new JSONObject().put("version",task.getInt("version")).put("accepted",true));
        task=shipper.act("android-task","arrive",new JSONObject().put("version",task.getInt("version")));
        try {
            shipper.act("android-task","scan",new JSONObject().put("version",task.getInt("version")).put("package_code","WRONG"));
            fail("Foreign package must not be accepted");
        } catch(ApiException error) { assertEquals(422,error.status); }
        assertFalse(shipper.hasPending());
        for(int i=1;i<=2;i++) task=shipper.act("android-task","scan",new JSONObject().put("version",task.getInt("version")).put("package_code","ANDROID-PKG-00"+i));
        assertEquals(2,task.getJSONArray("scannedCodes").length());
        task=shipper.act("android-task","shipper-confirm",new JSONObject().put("version",task.getInt("version")));
        assertEquals("pending_confirmations",task.getString("status"));
        try { shipper.receipt("android-task"); fail("No receipt before warehouse confirmation"); }
        catch(ApiException error) { assertEquals(409,error.status); }
        ApiClient warehouse=new ApiClient(server);
        JSONObject admin=new JSONObject(warehouse.request("POST","/auth/login",new JSONObject().put("username","e2e-admin").put("password","e2e-only-password-29").toString(),null));
        warehouse.setCsrf(admin.getString("csrfToken"));
        warehouse.request("POST","/pickup-tasks/android-task/warehouse-confirm",new JSONObject().put("version",task.getInt("version")).toString(),UUID.randomUUID().toString());
        JSONObject receipt=shipper.receipt("android-task");
        assertEquals("BBBG-ANDROID-TEST-001",receipt.getString("number"));
        assertEquals(2,receipt.getJSONArray("confirmations").length());
        assertEquals(5,receipt.getJSONArray("stockIssues").getJSONObject(0).getInt("quantity"));
        shipper.logout();
        assertNull(shipper.profile());
    }
}
