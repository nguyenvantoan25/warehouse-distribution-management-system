package com.distriflow.shipper.ui;

import android.app.Activity;
import android.app.AlertDialog;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.text.InputType;
import android.view.View;
import android.view.WindowInsets;
import android.view.inputmethod.EditorInfo;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ImageButton;
import android.widget.ImageView;
import android.widget.ProgressBar;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;
import com.distriflow.shipper.BuildConfig;
import com.distriflow.shipper.R;
import com.distriflow.shipper.api.ApiException;
import com.distriflow.shipper.config.ServerAddress;
import com.distriflow.shipper.data.ShipperRepository;
import com.distriflow.shipper.data.TaskRules;
import com.distriflow.shipper.data.PageWindow;
import org.json.JSONArray;
import org.json.JSONObject;
import java.io.IOException;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.HashMap;
import java.util.Map;
import java.util.concurrent.Callable;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.function.Consumer;

/** Native Android UI. Credentials/session/pending commands never enter persistent storage. */
public final class MainActivity extends Activity {
    private static final int INK=0xff172b3a, MUTED=0xff64748b, PRIMARY=0xff087f8c, BG=0xfff4f6f8;
    private final ExecutorService network = Executors.newSingleThreadExecutor();
    private final List<JSONObject> tasks = new ArrayList<>();
    private ShipperRepository repository;
    private LinearLayout root, content;
    private boolean busy;
    private boolean dataFresh;
    private int listSize=10;
    private final Map<String,Integer> listPages=new HashMap<>();
    private final Handler liveHandler=new Handler(Looper.getMainLooper());
    private boolean foreground, polling;
    private final Runnable livePoll=new Runnable() {
        @Override public void run() {
            if(!foreground)return;
            pollTasks();
            liveHandler.postDelayed(this,5000);
        }
    };
    private String tab="Nhiệm vụ", activeId="", message="", username="", server="";

    @Override public void onCreate(Bundle saved) {
        super.onCreate(saved);
        server = getPreferences(MODE_PRIVATE).getString("server", BuildConfig.DEBUG ? "http://127.0.0.1:8000" : "");
        if (Build.VERSION.SDK_INT >= 30) getWindow().setDecorFitsSystemWindows(false);
        render();
    }

    private boolean loggedIn() { return repository != null && repository.profile() != null; }
    @Override protected void onResume() { super.onResume(); foreground=true; liveHandler.removeCallbacks(livePoll); liveHandler.post(livePoll); }
    @Override protected void onPause() { foreground=false; liveHandler.removeCallbacks(livePoll); super.onPause(); }

    private void pollTasks() {
        if(!loggedIn() || polling || busy || repository.hasPending() || !hasWindowFocus() || getCurrentFocus() instanceof EditText)return;
        final ShipperRepository actor=repository;
        polling=true;
        network.execute(()->{
            JSONArray result=null; Exception failure=null;
            try { result=actor.tasks(); } catch(Exception e) { failure=e; }
            final JSONArray latest=result; final Exception error=failure;
            runOnUiThread(()->{
                polling=false;
                if(!foreground || isFinishing() || isDestroyed() || repository!=actor || !loggedIn() || busy || actor.hasPending() || !hasWindowFocus() || getCurrentFocus() instanceof EditText)return;
                if(error instanceof ApiException && ((ApiException)error).status==401) {
                    actor.clear();tasks.clear();activeId="";dataFresh=false;
                    message="Phiên đã hết hạn. Hãy đăng nhập lại.";render();return;
                }
                if(error!=null) {
                    if(dataFresh) {dataFresh=false;message="Tạm mất đồng bộ. Đang tự kết nối lại; chưa xác nhận thêm thao tác.";render();}
                    return;
                }
                boolean changed=!new JSONArray(tasks).toString().equals(latest.toString());
                boolean reconnect=!dataFresh;
                dataFresh=true;
                if(changed) {
                    tasks.clear();for(int i=0;i<latest.length();i++){JSONObject item=latest.optJSONObject(i);if(item!=null)tasks.add(item);}
                    if(active()==null)activeId="";
                    message="Nhiệm vụ có cập nhật từ máy chủ.";
                } else if(reconnect)message="Đã đồng bộ lại với máy chủ.";
                if(changed || reconnect) {
                    render();
                    if(changed)Toast.makeText(this,"Nhiệm vụ đã cập nhật",Toast.LENGTH_SHORT).show();
                }
            });
        });
    }
    private int dp(float value) { return (int)(getResources().getDisplayMetrics().density*value+0.5f); }

    private void render() {
        root = new LinearLayout(this); root.setOrientation(LinearLayout.VERTICAL); root.setBackgroundColor(BG);
        root.setOnApplyWindowInsetsListener((v,insets)-> {
            v.setPadding(insets.getSystemWindowInsetLeft(),insets.getSystemWindowInsetTop(),insets.getSystemWindowInsetRight(),insets.getSystemWindowInsetBottom());
            return insets;
        });
        setContentView(root); root.requestApplyInsets();
        LinearLayout header = new LinearLayout(this); header.setPadding(dp(20),dp(14),dp(20),dp(14)); header.setBackgroundColor(Color.WHITE);
        ImageView logo = new ImageView(this); logo.setImageResource(R.drawable.logo_tth); logo.setScaleType(ImageView.ScaleType.FIT_CENTER); logo.setContentDescription("Logo TTH Logistics");
        LinearLayout.LayoutParams logoParams = new LinearLayout.LayoutParams(dp(56),dp(56)); logoParams.setMarginEnd(dp(12)); header.addView(logo,logoParams);
        TextView brand = text("TTH Logistics\nSHIPPER",16,INK,true); header.addView(brand,new LinearLayout.LayoutParams(0,-2,1));
        if(loggedIn()) {
            ImageButton updates = new ImageButton(this); updates.setImageResource(R.drawable.ic_notifications); updates.setBackgroundColor(Color.TRANSPARENT); updates.setContentDescription("Thông báo nhiệm vụ");
            updates.setEnabled(!busy); updates.setOnClickListener(v->showUpdates()); header.addView(updates,new LinearLayout.LayoutParams(dp(52),dp(48)));
        }
        root.addView(header);
        ScrollView scroll = new ScrollView(this); scroll.setFillViewport(true);
        content = new LinearLayout(this); content.setOrientation(LinearLayout.VERTICAL); content.setPadding(dp(20),dp(20),dp(20),dp(28));
        scroll.addView(content); root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
        if (busy) { ProgressBar spinner = new ProgressBar(this); content.addView(spinner,new LinearLayout.LayoutParams(dp(32),dp(32))); }
        if (!message.isEmpty()) note(message);
        if (!loggedIn()) { loginForm(); return; }
        title(tab); label("Xin chào, " + repository.profile().optString("username"));
        if (repository.hasPending()) {
            note("Một lệnh chưa rõ kết quả. Không xác nhận lại bằng lệnh mới; thử lại cùng mã lệnh hoặc tải dữ liệu để kiểm tra.");
            button("Thử lại lệnh chưa rõ kết quả",()->request(repository::retry,this::acceptTask),true);
        }
        if(!dataFresh) note("Chưa có dữ liệu mới nhất. Hãy tải lại để kiểm tra trước khi thao tác.");
        if (tab.equals("Tài khoản")) account();
        else {
            button("Tải lại từ máy chủ",this::loadTasks,true);
            JSONObject task=active();
            if (task==null) taskList(tab.equals("Lịch sử")); else taskDetail(task);
        }
        navigation();
    }

    private void loginForm() {
        title("Đăng nhập shipper");
        EditText address=input("Máy chủ API",server,InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_URI);
        address.setHint("https://api.ten-mien-cua-ban"); address.setId(View.generateViewId());
        EditText user=input("Tên đăng nhập",username,InputType.TYPE_CLASS_TEXT);
        EditText password=input("Mật khẩu","",InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_PASSWORD);
        password.setSaveEnabled(false); password.setImportantForAutofill(View.IMPORTANT_FOR_AUTOFILL_NO);
        Button login=button("Đăng nhập",()-> {
            final String secret=password.getText().toString();
            username=user.getText().toString().trim();
            try { server=ServerAddress.normalize(address.getText().toString(),BuildConfig.DEBUG); }
            catch (IllegalArgumentException e) { message=e.getMessage(); render(); return; }
            if (username.isEmpty() || secret.isEmpty()) { message="Nhập tên đăng nhập và mật khẩu."; render(); return; }
            password.setText(""); getPreferences(MODE_PRIVATE).edit().putString("server",server).apply();
            repository=new ShipperRepository(server);
            request(()->repository.login(username,secret),profile->{ message=""; tab="Nhiệm vụ"; activeId=""; loadTasks(); });
        },true);
        password.setImeOptions(EditorInfo.IME_ACTION_DONE);
        password.setOnEditorActionListener((v,action,event)->{if(action==EditorInfo.IME_ACTION_DONE){login.performClick();return true;}return false;});
        label("Đóng ứng dụng sẽ kết thúc phiên đăng nhập.");
    }

    private void loadTasks() {
        request(repository::tasks,array->{
            tasks.clear(); for(int i=0;i<array.length();i++){JSONObject t=array.optJSONObject(i);if(t!=null)tasks.add(t);}
            dataFresh=true;
            if(active()==null) activeId="";
            message=repository.hasPending()?"Đã tải dữ liệu. Lệnh chưa rõ kết quả vẫn giữ nguyên để thử lại an toàn.":"Đã tải dữ liệu từ máy chủ.";
        });
    }

    private JSONObject active() { for(JSONObject t:tasks)if(t.optString("id").equals(activeId))return t;return null; }

    private void taskList(boolean history) {
        List<JSONObject> rows=new ArrayList<>();
        if(tab.equals("Quét mã")) note("Chọn nhiệm vụ đã nhận và đã báo đến kho trước khi mở quét. QR không cấp quyền nhận hàng.");
        for(JSONObject task:tasks) {
            boolean complete=task.optString("status").equals("completed"); if(complete!=history)continue;
            if(tab.equals("Quét mã") && !TaskRules.canScan(task.optString("status"),task.optBoolean("shipperAccepted"),task.optBoolean("arrivedAtWarehouse")))continue;
            rows.add(task);
        }
        int count=rows.size(), page=PageWindow.clamp(listPages.getOrDefault(tab,1),count,listSize);
        listPages.put(tab,page);
        for(JSONObject task:rows.subList(PageWindow.start(page,count,listSize),PageWindow.end(page,count,listSize))) {
            LinearLayout card=card(); card.addView(text(task.optString("code"),17,INK,true));
            card.addView(text(task.optString("warehouseName"),15,MUTED,false));
            card.addView(text(status(task)+" · "+strings(task.optJSONArray("packages")).size()+" kiện",14,MUTED,false));
            Button open=makeButton("Mở "+task.optString("code"),()->{activeId=task.optString("id");message="";render();},true);
            card.addView(open);
        }
        if(count==0) note(history?"Chưa có đơn giao nhận hoàn thành.":tab.equals("Quét mã")?"Nhận nhiệm vụ và báo đến kho trước khi quét.":"Chưa có nhiệm vụ được phân công.");
        label((count==0?0:PageWindow.start(page,count,listSize)+1)+"–"+PageWindow.end(page,count,listSize)+" / "+count+" nhiệm vụ · Trang "+page+" / "+PageWindow.pages(count,listSize));
        button(listSize+" dòng/trang",()->new AlertDialog.Builder(this).setTitle("Số dòng mỗi trang")
            .setItems(new String[]{"10","20","50"},(dialog,index)->{listSize=new int[]{10,20,50}[index];listPages.clear();render();}).show(),true);
        LinearLayout paging=new LinearLayout(this);
        Button previous=makeButton("Trang trước",()->{listPages.put(tab,page-1);render();},page>1);
        Button next=makeButton("Trang sau",()->{listPages.put(tab,page+1);render();},page<PageWindow.pages(count,listSize));
        paging.addView(previous,new LinearLayout.LayoutParams(0,dp(50),1));
        LinearLayout.LayoutParams nextParams=new LinearLayout.LayoutParams(0,dp(50),1);nextParams.setMarginStart(dp(12));paging.addView(next,nextParams);content.addView(paging);
    }

    private void taskDetail(JSONObject task) {
        button("Quay về danh sách",()->{activeId="";render();},true);
        title(task.optString("code")); label(task.optString("warehouseName"));
        label(status(task)+" · Phiên "+task.optInt("version"));
        label("Người nhận: "+task.optString("shipperName"));
        List<String> packages=strings(task.optJSONArray("packages"));
        HashSet<String> scanned=new HashSet<>(strings(task.optJSONArray("scannedCodes")));
        note("Đã đối chiếu "+scanned.size()+" / "+packages.size()+" kiện theo dữ liệu máy chủ.");
        for(String code:packages) label((scanned.contains(code)?"✓  ":"○  ")+code);
        boolean ready=task.optString("status").equals("ready_for_handover");
        boolean accepted=task.optBoolean("shipperAccepted"), arrived=task.optBoolean("arrivedAtWarehouse");
        boolean mutable=!repository.hasPending() && dataFresh;
        if(TaskRules.deliveryInProgress(task.optString("status")) || task.optString("status").equals("completed")) {
            note("Kho đã ghi xuất và trừ tồn. Đơn chỉ hoàn thành sau xác nhận đã giao của shipper và xác nhận nhận hàng của đại lý.");
            label("Đại lý nhận: "+task.optString("destinationName", "Chưa liên kết"));
            JSONObject delivery=task.optJSONObject("delivery");
            if(delivery!=null) {
                label("Đến đại lý: "+(delivery.isNull("arrivedAt")?"Chưa xác nhận":delivery.optString("arrivedAt")));
                label("Đã giao: "+(delivery.isNull("deliveredAt")?"Chưa xác nhận":delivery.optString("deliveredAt")));
                label("Đại lý nhận hàng: "+(delivery.isNull("receivedAt")?"Chưa xác nhận":delivery.optString("receivedAt")));
            }
            if(!task.isNull("outboundId") && task.has("outboundId")) {
                if(task.optString("status").equals("handed_over")) button("Tôi đã đến đại lý",()->new AlertDialog.Builder(this)
                    .setTitle("Xác nhận đã đến đại lý?").setMessage("Đây là xác nhận tự khai báo, không phải xác minh GPS.")
                    .setNegativeButton("Hủy",null).setPositiveButton("Xác nhận",(d,w)->act(task,"destination-arrive",null,null)).show(),mutable && repository.can("delivery.update"));
                if(task.optString("status").equals("destination_arrived")) button("Xác nhận đã giao hàng",()->new AlertDialog.Builder(this)
                    .setTitle("Xác nhận đã giao đủ hàng?").setMessage("Đơn vẫn chờ đại lý xác nhận đã nhận hàng; chưa chuyển Hoàn thành.")
                    .setNegativeButton("Hủy",null).setPositiveButton("Xác nhận",(d,w)->act(task,"delivery-confirm",null,null)).show(),mutable && repository.can("delivery.update"));
            }
            if(task.optString("status").equals("delivered")) note("Đang chờ đại lý xác nhận nhận hàng.");
            if(task.optString("status").equals("completed")) note("Đại lý đã xác nhận nhận hàng. Đơn hoàn thành.");
            button("Xem biên nhận chính thức",()->request(()->repository.receipt(task.optString("id")),r->ReceiptDialog.show(this,r)),repository.can("tasks.read.own"));
            return;
        }
        if(task.optString("status").equals("pending_confirmations")) {note("Shipper đã xác nhận nhận hàng. Đang chờ kho xác nhận; chưa hoàn tất bàn giao.");return;}
        if(!ready){note("Trạng thái này chưa cho phép nhận hoặc đối chiếu. Hãy tải lại hoặc liên hệ kho.");return;}
        if(!accepted) button("Nhận nhiệm vụ",()->new AlertDialog.Builder(this).setTitle("Nhận nhiệm vụ này?")
            .setMessage("Bạn đồng ý đến kho nhận hàng. Đây chưa phải xác nhận đã nhận hàng.")
            .setNegativeButton("Hủy",null).setPositiveButton("Nhận nhiệm vụ",(d,w)->act(task,"respond","accepted",true)).show(),mutable && repository.can("tasks.respond"));
        else if(!arrived) {
            label("Đến kho là tự khai báo có mặt, không phải bằng chứng GPS hoặc xác nhận nhận hàng.");
            button("Tôi đã đến kho",()->act(task,"arrive",null,null),mutable && repository.can("tasks.arrive"));
        }
        else if(TaskRules.canScan(task.optString("status"),accepted,arrived)) {
            if(!tab.equals("Quét mã")) {
                button("Mở đối chiếu kiện",()->{tab="Quét mã";render();},mutable && repository.can("packages.scan"));
                return;
            }
            button("Quét QR / mã vạch bằng camera",()->openCamera(task),mutable && repository.can("packages.scan"));
            label("Camera dùng Google Play services; lần đầu có thể cần tải mô-đun. Luôn có thể nhập mã bên dưới.");
            EditText code=input("Mã kiện","",InputType.TYPE_CLASS_TEXT);
            code.setHint("Nhập mã hoặc dùng đầu đọc mã vạch");
            Button scan=button("Đối chiếu kiện",()->{
                if(code.getText().toString().trim().isEmpty()){code.setError("Nhập mã trên kiện");return;}
                scanCode(task,code.getText().toString());
            },mutable && repository.can("packages.scan"));
            code.setImeOptions(EditorInfo.IME_ACTION_DONE);
            code.setOnEditorActionListener((v,action,event)->{if(action==EditorInfo.IME_ACTION_DONE){scan.performClick();return true;}return false;});
            boolean full=TaskRules.canConfirm(task.optString("status"),accepted,arrived,packages,scanned);
            button("Xác nhận nhận hàng",()->new AlertDialog.Builder(this).setTitle("Xác nhận nhận hàng?")
                .setMessage("Bạn đã kiểm tra đủ các kiện. Kho vẫn cần xác nhận để hoàn tất bàn giao và ghi xuất tồn.")
                .setNegativeButton("Kiểm tra lại",null).setPositiveButton("Xác nhận",(dialog,which)->act(task,"shipper-confirm",null,null)).show(),mutable && full && repository.can("handover.receive"));
            if(!full)label("Cần đối chiếu đủ mã kiện trước khi xác nhận.");
        }
        label("Nếu thiếu, sai hoặc hỏng kiện: dừng nhận hàng và liên hệ kho.");
    }

    private void scanCode(JSONObject task,String value) {
        String issue=TaskRules.scanIssue(value,strings(task.optJSONArray("packages")),new HashSet<>(strings(task.optJSONArray("scannedCodes"))));
        if(!issue.isEmpty()){message=issue;render();return;}
        act(task,"scan","package_code",value.trim());
    }

    private void openCamera(JSONObject task) {
        if(busy || repository.hasPending() || !dataFresh)return;
        busy=true; render();
        PackageScanner.open(this,code->{busy=false;if(loggedIn())scanCode(task,code);},
            ()->{busy=false;message="Đã hủy quét; chưa thay đổi tiến độ.";render();},
            error->{busy=false;message=error;render();});
    }

    private void showUpdates() {
        request(repository::tasks,array->{
            tasks.clear();int waiting=0,checking=0;for(int i=0;i<array.length();i++){
                JSONObject task=array.optJSONObject(i);if(task==null)continue;tasks.add(task);
                if("ready_for_handover".equals(task.optString("status")))waiting++;
                if("pending_confirmations".equals(task.optString("status")))checking++;
            }
            dataFresh=true;message="Đã kiểm tra nhiệm vụ từ máy chủ.";
            new AlertDialog.Builder(this).setTitle("Việc cần làm").setMessage("Nhiệm vụ chưa bàn giao: "+waiting+"\nChờ kho xác nhận: "+checking+"\n\nĐây là trạng thái hiện tại từ máy chủ, chưa có thông báo đẩy.").setPositiveButton("Đóng",null).show();
        });
    }

    private void act(JSONObject task,String action,String name,Object value) {
        request(()->{
            JSONObject payload=new JSONObject().put("version",task.getInt("version"));
            if(name!=null)payload.put(name,value);
            return repository.act(task.getString("id"),action,payload);
        },this::acceptTask);
    }

    private void acceptTask(JSONObject result) {
        boolean found=false;
        for(int i=0;i<tasks.size();i++)if(tasks.get(i).optString("id").equals(result.optString("id"))){tasks.set(i,result);found=true;break;}
        if(!found)tasks.add(result); activeId=result.optString("id");
        dataFresh=true;
        message=result.optString("status").equals("pending_confirmations")?"Shipper đã xác nhận. Đang chờ kho xác nhận.":"Máy chủ đã ghi nhận thao tác.";
    }

    private void account() {
        label("Tài khoản: "+repository.profile().optString("username"));label("Vai trò: SHIPPER");label("Máy chủ: "+server);
        label("Chỉ hiển thị nhiệm vụ được phân công cho tài khoản này.");
        button("Đăng xuất",()->new AlertDialog.Builder(this).setTitle("Đăng xuất?")
            .setMessage("Phiên và lệnh chờ trên thiết bị sẽ được xóa. Lệnh chưa rõ kết quả cần kiểm tra lại trên máy chủ khi đăng nhập.")
            .setNegativeButton("Hủy",null).setPositiveButton("Đăng xuất",(d,w)->request(()->{repository.logout();return true;},ok->{tasks.clear();activeId="";message="Đã đăng xuất.";})).show(),true);
    }

    private <T> void request(Callable<T> work,Consumer<T> success) {
        if(busy)return; busy=true; message="Đang kết nối máy chủ…"; render();
        network.execute(()->{
            T result=null; Exception failure=null;
            try{result=work.call();}catch(Exception e){failure=e;}
            final T value=result; final Exception error=failure;
            runOnUiThread(()->{
                if(isFinishing()||isDestroyed())return; busy=false;
                if(error==null){message="Đã cập nhật.";success.accept(value);}
                else if(error instanceof ApiException && ((ApiException)error).status==401){
                    repository.clear();tasks.clear();activeId="";message="Phiên hết hạn hoặc thông tin đăng nhập không đúng. Hãy đăng nhập lại.";
                } else if(error instanceof IOException){
                    dataFresh=false;
                    message=repository!=null && repository.hasPending()?"Mất kết nối/chưa rõ kết quả. Hãy thử lại cùng lệnh, không giả định đã thành công.":"Không kết nối được máy chủ. Kiểm tra địa chỉ, Wi-Fi/USB và backend đang chạy.";
                } else {dataFresh=false;message=error.getMessage()==null?"Không thực hiện được thao tác.":error.getMessage();}
                render();
                if(!busy && !message.isEmpty()) {
                    if(error==null) Toast.makeText(this,message,Toast.LENGTH_SHORT).show();
                    else new AlertDialog.Builder(this).setTitle("Cần kiểm tra").setMessage(message).setPositiveButton("Đóng",null).show();
                }
            });
        });
    }

    private void navigation() {
        LinearLayout bar=new LinearLayout(this);bar.setBackgroundColor(Color.WHITE);bar.setPadding(dp(4),dp(6),dp(4),dp(6));
        for(String name:new String[]{"Nhiệm vụ","Quét mã","Lịch sử","Tài khoản"}){
            Button b=new Button(this);b.setText(name);b.setAllCaps(false);b.setTextSize(12);b.setTextColor(tab.equals(name)?PRIMARY:MUTED);b.setSelected(tab.equals(name));
            b.setMinWidth(0);b.setPadding(0,0,0,0);b.setEnabled(!busy);b.setOnClickListener(v->{if(!name.equals("Quét mã"))activeId="";tab=name;message="";render();});
            bar.addView(b,new LinearLayout.LayoutParams(0,dp(56),1));
        }
        root.addView(bar);
    }

    private List<String> strings(JSONArray array){List<String> result=new ArrayList<>();if(array!=null)for(int i=0;i<array.length();i++)result.add(array.optString(i));return result;}
    private String status(JSONObject task){return TaskRules.statusLabel(task.optString("status"),task.optBoolean("shipperAccepted"),task.optBoolean("arrivedAtWarehouse"));}
    private TextView text(String value,int size,int color,boolean bold){TextView v=new TextView(this);v.setText(value);v.setTextSize(size);v.setTextColor(color);if(bold)v.setTypeface(null,Typeface.BOLD);v.setPadding(0,dp(6),0,dp(6));return v;}
    private void title(String value){content.addView(text(value,24,INK,true));}
    private void label(String value){content.addView(text(value,15,MUTED,false));}
    private void note(String value){TextView v=text(value,15,INK,false);v.setPadding(dp(14),dp(12),dp(14),dp(12));GradientDrawable bg=new GradientDrawable();bg.setColor(0xfffff7ed);bg.setCornerRadius(dp(10));v.setBackground(bg);LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(-1,-2);p.setMargins(0,dp(8),0,dp(12));content.addView(v,p);}
    private EditText input(String label,String value,int type){label(label);EditText v=new EditText(this);v.setText(value);v.setTextSize(16);v.setTextColor(INK);v.setInputType(type);v.setSingleLine(true);v.setSaveEnabled(false);v.setEnabled(!busy);v.setContentDescription(label);content.addView(v,new LinearLayout.LayoutParams(-1,dp(52)));return v;}
    private Button makeButton(String value,Runnable action,boolean enabled){Button b=new Button(this);b.setText(value);b.setAllCaps(false);b.setTextSize(16);b.setTextColor(Color.WHITE);GradientDrawable bg=new GradientDrawable();bg.setColor(PRIMARY);bg.setCornerRadius(dp(10));b.setBackground(bg);b.setMinHeight(dp(50));b.setEnabled(!busy&&enabled);b.setAlpha(b.isEnabled()?1f:0.4f);b.setOnClickListener(v->action.run());LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(-1,-2);p.setMargins(0,dp(10),0,dp(8));b.setLayoutParams(p);return b;}
    private Button button(String value,Runnable action,boolean enabled){Button b=makeButton(value,action,enabled);content.addView(b);return b;}
    private LinearLayout card(){LinearLayout c=new LinearLayout(this);c.setOrientation(LinearLayout.VERTICAL);c.setPadding(dp(16),dp(12),dp(16),dp(12));GradientDrawable bg=new GradientDrawable();bg.setColor(Color.WHITE);bg.setCornerRadius(dp(12));bg.setStroke(dp(1),0xffe2e8f0);c.setBackground(bg);LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(-1,-2);p.setMargins(0,dp(12),0,dp(8));content.addView(c,p);return c;}
    @Override public void onBackPressed(){
        if(busy)return;
        if(loggedIn() && !activeId.isEmpty()){activeId="";message="";render();return;}
        if(loggedIn() && !tab.equals("Nhiệm vụ")){tab="Nhiệm vụ";message="";render();return;}
        new AlertDialog.Builder(this).setTitle("Đóng ứng dụng?")
            .setMessage("Bạn cần đăng nhập lại khi mở ứng dụng. Nếu có lệnh chưa rõ kết quả, hãy kiểm tra trạng thái trên máy chủ trước khi tiếp tục.")
            .setNegativeButton("Ở lại",null).setPositiveButton("Đóng",(dialog,which)->finish()).show();
    }
    @Override protected void onDestroy(){network.shutdown();if(isFinishing()&&repository!=null)repository.clear();super.onDestroy();}
}
