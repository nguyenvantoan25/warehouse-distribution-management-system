package com.distriflow.inboundscanner.ui;

import android.app.Activity;
import android.app.AlertDialog;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.text.InputType;
import android.view.KeyEvent;
import android.view.View;
import android.view.HapticFeedbackConstants;
import android.view.inputmethod.EditorInfo;
import android.widget.*;
import com.distriflow.inboundscanner.BuildConfig;
import com.distriflow.inboundscanner.data.ScannerRepository;
import com.distriflow.inboundscanner.data.ScanProgress;
import com.distriflow.shipper.api.ApiException;
import com.distriflow.shipper.config.ServerAddress;
import com.distriflow.shipper.ui.PackageScanner;
import org.json.JSONArray;
import org.json.JSONObject;
import java.util.concurrent.Callable;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.function.Consumer;

/** Scan-only native UI. Server progress is authoritative; no offline success or stock controls. */
public final class MainActivity extends Activity {
    private static final int INK=0xff172b3a, MUTED=0xff64748b, TEAL=0xff087f8c, BG=0xfff4f6f8;
    private final ExecutorService network = Executors.newSingleThreadExecutor();
    private final Handler handler = new Handler(Looper.getMainLooper());
    private ScannerRepository repository;
    private LinearLayout root, content;
    private JSONObject document, listing, history;
    private EditText codeInput;
    private String message="", username="";
    private boolean busy, foreground, cameraActive, continuous, failed;
    private int page, historyPage;
    private final Runnable poll = new Runnable() {
        @Override public void run() {
            if (!foreground) return;
            if (repository != null && !busy && !cameraActive && repository.pending == null
                    && (codeInput == null || codeInput.getText().toString().isEmpty())) refresh(false);
            handler.postDelayed(this, 5000);
        }
    };

    @Override public void onCreate(Bundle state) { super.onCreate(state); render(); }
    @Override public void onResume() { super.onResume(); foreground=true; handler.removeCallbacks(poll); handler.postDelayed(poll,5000); }
    @Override public void onPause() { foreground=false; handler.removeCallbacks(poll); super.onPause(); }
    @Override public void onDestroy() { handler.removeCallbacksAndMessages(null); network.shutdownNow(); if(repository!=null)repository.clear(); super.onDestroy(); }

    private int dp(int value) { return Math.round(value*getResources().getDisplayMetrics().density); }
    private LinearLayout column(LinearLayout parent, boolean card) {
        LinearLayout box=new LinearLayout(this); box.setOrientation(LinearLayout.VERTICAL);
        box.setPadding(dp(16),dp(16),dp(16),dp(16));
        if(card){ GradientDrawable bg=new GradientDrawable();bg.setColor(0xffffffff);bg.setCornerRadius(dp(14));bg.setStroke(dp(1),0xffe2e8f0);box.setBackground(bg); }
        LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);lp.bottomMargin=dp(14);parent.addView(box,lp);return box;
    }
    private TextView text(LinearLayout parent,String value,int size,int color,boolean bold){
        TextView view=new TextView(this);view.setText(value);view.setTextSize(size);view.setTextColor(color);
        if(bold)view.setTypeface(null,Typeface.BOLD);view.setPadding(0,dp(5),0,dp(7));parent.addView(view);return view;
    }
    private Button button(LinearLayout parent,String label,Runnable action){
        Button view=new Button(this);view.setText(label);view.setAllCaps(false);view.setTextSize(15);view.setMinHeight(dp(50));
        view.setTextColor(0xffffffff);GradientDrawable bg=new GradientDrawable();bg.setColor(TEAL);bg.setCornerRadius(dp(9));view.setBackground(bg);
        LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);lp.topMargin=dp(8);parent.addView(view,lp);
        view.setEnabled(!busy&&!cameraActive);view.setAlpha(view.isEnabled()?1f:.45f);view.setOnClickListener(v->action.run());return view;
    }
    private EditText field(LinearLayout parent,String label,String value,boolean password){
        text(parent,label,13,MUTED,true);EditText input=new EditText(this);input.setSingleLine(true);input.setTextSize(16);input.setText(value);
        input.setInputType(password?InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_PASSWORD:InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);
        input.setContentDescription(label);input.setMinHeight(dp(50));input.setEnabled(!busy);parent.addView(input);return input;
    }
    private void render(){
        codeInput=null;root=new LinearLayout(this);root.setOrientation(LinearLayout.VERTICAL);root.setBackgroundColor(BG);setContentView(root);
        root.setOnApplyWindowInsetsListener((view,insets)->{ view.setPadding(0,insets.getSystemWindowInsetTop(),0,insets.getSystemWindowInsetBottom());return insets; });
        root.requestApplyInsets();ScrollView scroll=new ScrollView(this);scroll.setFillViewport(true);root.addView(scroll,new LinearLayout.LayoutParams(-1,-1));
        content=new LinearLayout(this);content.setOrientation(LinearLayout.VERTICAL);content.setPadding(dp(18),dp(14),dp(18),dp(24));scroll.addView(content);
        text(content,"TTH Logistics",17,TEAL,true);text(content,"Quét nhập kho",26,INK,true);
        if(!message.isEmpty())text(content,message,14,failed?0xffb42318:TEAL,false).setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
        if(repository==null){loginScreen();return;}
        text(content,username+" · Phiên chỉ quét nhập",13,MUTED,false);
        if(document==null)listScreen();else scanScreen();
    }
    private void loginScreen(){
        LinearLayout card=column(content,true);
        EditText server=field(card,"Địa chỉ máy chủ",getPreferences(MODE_PRIVATE).getString("server","http://127.0.0.1:8000"),false);
        server.setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_URI);
        EditText user=field(card,"Tài khoản kho",username,false),password=field(card,"Mật khẩu","",true);
        button(card,busy?"Đang đăng nhập…":"Đăng nhập để quét",()->{
            try{
                String url=ServerAddress.normalize(server.getText().toString(),BuildConfig.DEBUG);
                String name=user.getText().toString().trim(),secret=password.getText().toString();
                username=name;
                ScannerRepository candidate=new ScannerRepository(url);
                password.setText("");
                run(()->{candidate.login(name,secret);return candidate;},result->{repository=result;username=name;
                    getPreferences(MODE_PRIVATE).edit().putString("server",url).apply();message="";refresh(true);},true);
            }catch(Exception e){message=e.getMessage();failed=true;render();}
        });
        text(card,"Dùng tài khoản admin của kho. Ứng dụng không có chức năng quản trị hoặc xác nhận nhập.",14,MUTED,false);
    }
    private void listScreen(){
        LinearLayout card=column(content,true);text(card,"Phiếu đã duyệt",19,INK,true);
        if(listing==null){text(card,busy?"Đang tải phiếu…":"Chưa tải dữ liệu",14,MUTED,false);}
        else{
            JSONArray items=listing.optJSONArray("items");
            if(items!=null)for(int i=0;i<items.length();i++){
                JSONObject item=items.optJSONObject(i);if(item==null)continue;
                try{ScanProgress p=progress(item);button(card,item.getString("code")+"   "+p.label(),()->{
                    document=item;historyPage=0;history=null;message="";refresh(true);
                });text(card,item.optString("supplierName"),13,MUTED,false);}catch(Exception e){text(card,"Phiếu có dữ liệu tiến trình không hợp lệ",14,0xffb42318,false);}
            }
            if(items==null||items.length()==0)text(card,"Chưa có phiếu nhập đã duyệt để quét.",15,MUTED,false);
            text(card,"Trang "+(page+1)+" · "+listing.optInt("total")+" phiếu",13,MUTED,false);
            if(page>0)button(card,"Trang trước",()->{page--;refresh(true);});
            if((page+1)*20<listing.optInt("total"))button(card,"Trang sau",()->{page++;refresh(true);});
        }
        button(card,"Tải lại danh sách",()->refresh(true));
        button(content,"Đăng xuất",()->logout());
    }
    private ScanProgress progress(JSONObject doc)throws Exception{
        JSONObject p=doc.getJSONObject("progress");return new ScanProgress(p.getInt("scanned"),p.getInt("total"));
    }
    private void scanScreen(){
        LinearLayout card=column(content,true);
        text(card,document.optString("code"),19,INK,true);text(card,document.optString("supplierName"),14,MUTED,false);
        try{
            ScanProgress p=progress(document);
            text(card,p.label(),52,TEAL,true).setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
            text(card,"Kiện đã quét",14,MUTED,false);
            ProgressBar bar=new ProgressBar(this,null,android.R.attr.progressBarStyleHorizontal);bar.setMax(Math.max(1,p.total));bar.setProgress(p.scanned);
            bar.setContentDescription(p.label()+" kiện đã quét");card.addView(bar,new LinearLayout.LayoutParams(-1,dp(12)));
            boolean pending=repository.pending!=null;
            if(pending){
                text(card,"Chưa xác minh lần quét trước. Thử lại đúng lệnh trước khi quét tiếp.",15,0xffb42318,true);
                button(card,"Thử lại lần quét",()->send(repository.pending.code));
            }else if(document.optBoolean("canScan")&&!p.complete()){
                CheckBox repeat=new CheckBox(this);repeat.setText("Quét liên tiếp");repeat.setChecked(continuous);repeat.setEnabled(!busy);card.addView(repeat);
                repeat.setOnCheckedChangeListener((v,checked)->continuous=checked);
                button(card,cameraActive?"Đang mở camera…":"Quét mã kiện",()->openCamera());
                codeInput=field(card,"Mã kiện / đầu đọc bàn phím","",false);codeInput.setImeOptions(EditorInfo.IME_ACTION_DONE);
                EditText input=codeInput;
                input.setOnEditorActionListener((v,action,event)->{
                    if(action==EditorInfo.IME_ACTION_DONE||(event!=null&&event.getKeyCode()==KeyEvent.KEYCODE_ENTER&&event.getAction()==KeyEvent.ACTION_DOWN)){send(input.getText().toString().trim());return true;}return false;
                });
                button(card,"Ghi nhận mã",()->send(input.getText().toString().trim()));
            }else{
                continuous=false;
                text(card,p.complete()&&"approved".equals(document.optString("status"))?"Đã quét đủ · chờ admin kiểm nhận":"Phiếu đã chuyển bước xử lý. Không thể quét thêm.",16,TEAL,true);
            }
        }catch(Exception e){text(card,"Không đọc được tiến trình. Tải lại trước khi quét.",15,0xffb42318,true);}
        button(card,"Đồng bộ tiến trình",()->refresh(true));
        LinearLayout rows=column(content,true);text(rows,"Các kiện đã quét",18,INK,true);
        if(history!=null){
            JSONArray items=history.optJSONArray("items");
            if(items!=null)for(int i=0;i<items.length();i++){
                JSONObject item=items.optJSONObject(i);if(item==null)continue;
                text(rows,item.optString("skuCode")+" · "+item.optString("skuName"),14,INK,true);
                text(rows,item.optString("code"),12,MUTED,false);
            }
            text(rows,"Trang "+(historyPage+1)+" · "+history.optInt("total")+" kiện",13,MUTED,false);
            if(historyPage>0)button(rows,"Kiện trước",()->{historyPage--;refresh(true);});
            if((historyPage+1)*20<history.optInt("total"))button(rows,"Kiện tiếp",()->{historyPage++;refresh(true);});
        }else text(rows,"Đang tải lịch sử quét…",14,MUTED,false);
        Button back=button(content,"Đổi phiếu",()->{continuous=false;document=null;history=null;message="";refresh(true);});
        if(repository.pending!=null)back.setEnabled(false);
    }
    private void openCamera(){
        if(busy||cameraActive||document==null||!document.optBoolean("canScan")||repository.pending!=null)return;
        cameraActive=true;render();
        PackageScanner.open(this,code->{cameraActive=false;send(code);},()->{cameraActive=false;continuous=false;render();},error->{cameraActive=false;continuous=false;failed=true;message=error;render();});
    }
    private void send(String code){
        if(busy||cameraActive||document==null)return;
        if(repository.pending==null&&!ScanProgress.validCode(code)){message="Quét mã Thùng hợp lệ, không dùng SKU hoặc đường dẫn";failed=true;render();return;}
        run(()->repository.scan(document,code),result->{document=result;message="Đã ghi nhận "+code+" · "+result.optJSONObject("progress").optInt("scanned")+" kiện";failed=false;
            historyPage=0;history=null;render();
            root.performHapticFeedback(HapticFeedbackConstants.KEYBOARD_TAP);
            String autoDocument=result.optString("id");
            if(continuous&&document.optBoolean("canScan"))handler.postDelayed(()->{
                if(continuous&&foreground&&!busy&&document!=null&&autoDocument.equals(document.optString("id")))openCamera();
            },700);
            else refresh(false);
        },true);
    }
    private void refresh(boolean visible){
        if(repository==null||busy||cameraActive)return;
        if(document==null)run(()->repository.documents(page*20),result->{listing=result;render();},visible);
        else{
            String id=document.optString("id");
            run(()->new JSONObject().put("document",repository.detail(id)).put("history",repository.history(id,historyPage*20)),result->{
                try{document=result.getJSONObject("document");history=result.getJSONObject("history");render();}catch(Exception e){message="Không đọc được dữ liệu máy chủ";failed=true;render();}
            },visible);
        }
    }
    private <T> void run(Callable<T> operation,Consumer<T> success,boolean visible){
        if(busy)return;busy=true;if(visible)render();
        network.execute(()->{
            try{T result=operation.call();runOnUiThread(()->{if(isFinishing()||isDestroyed())return;busy=false;success.accept(result);});}
            catch(Exception e){runOnUiThread(()->{
                if(isFinishing()||isDestroyed())return;busy=false;continuous=false;failed=true;
                message=e instanceof ApiException?e.getMessage():"Chưa đồng bộ với máy chủ. Không ghi nhận offline; hãy thử lại.";
                if(e instanceof ApiException&&((ApiException)e).status==401){if(repository!=null)repository.clear();repository=null;document=null;listing=null;history=null;}
                render();
                if(e instanceof ApiException&&((ApiException)e).status==409&&repository!=null)refresh(false);
            });}
        });
    }
    private void logout(){
        new AlertDialog.Builder(this).setTitle("Đăng xuất ứng dụng quét?").setMessage("Không thay đổi trạng thái phiếu nhập.")
            .setNegativeButton("Hủy",null).setPositiveButton("Đăng xuất",(d,w)->run(()->{repository.logout();return true;},value->{repository=null;document=null;listing=null;history=null;message="";render();},true)).show();
    }
}
