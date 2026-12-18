"""Run production widget + resolver Java with minimal Android test doubles on a JVM.
This tests decision and Intent wiring. It does not emulate a Pixel device.
"""
from tempfile import TemporaryDirectory
from pathlib import Path
from subprocess import run

stubs = {
    'android.content.Context': """
      public static final int MODE_PRIVATE=0;
      public float density=2.08f;
      public Context getResources(){return this;}
      public Context getDisplayMetrics(){return this;}
      public android.content.pm.PackageManager pm=new android.content.pm.PackageManager();
      public android.content.pm.PackageManager getPackageManager(){return pm;}
      public int checkSelfPermission(String permission){return -1;}
      public SharedPreferences sp=new SharedPreferences();
      public java.util.Map<String,SharedPreferences> profiles=new java.util.HashMap<>();
      public SharedPreferences getSharedPreferences(String key,int flags){return key.equals("route")?sp:profiles.computeIfAbsent(key,q->new SharedPreferences());}
      public String getPackageName(){return "local.drawerrelay";}
      public String getString(int key){return "test";}
    """,
    'android.content.SharedPreferences': """
      public java.util.Map<String,Boolean> values=new java.util.HashMap<>();
      public boolean getBoolean(String k,boolean d){return values.getOrDefault(k,d);}
      public java.util.Map<String,Integer> ints=new java.util.HashMap<>();
      public int getInt(String k,int fallback){return ints.getOrDefault(k,fallback);}
      public Editor edit(){return new Editor();}
      public boolean contains(String key){return ints.containsKey(key)||values.containsKey(key);}
      public class Editor {
        public Editor clear(){values.clear();ints.clear();return this;}
        public Editor putInt(String k,int n){ints.put(k,n);return this;}
        public Editor putBoolean(String k,boolean v){values.put(k,v);return this;}
        public void apply(){}
      }
    """,
    'android.content.ComponentName': """
      public String pkg,cls;
      public ComponentName(String p,String c){pkg=p;cls=c;}
      public ComponentName(Context c,Class<?> name){this(c.getPackageName(),name.getName());}
    """,
    'android.net.Uri': """
      public String value;
      public static Uri parse(String v){Uri u=new Uri();u.value=v;return u;}
    """,
    'android.speech.RecognizerIntent': """
       public static final String ACTION_WEB_SEARCH="voice", EXTRA_WEB_SEARCH_ONLY="webOnly", EXTRA_LANGUAGE_MODEL="model", LANGUAGE_MODEL_WEB_SEARCH="web_search";
    """,
    'android.content.Intent': """
      public static final String ACTION_ALL_APPS="android.intent.action.ALL_APPS", CATEGORY_HOME="home", ACTION_MAIN="main",
         CATEGORY_LAUNCHER="launcher",ACTION_VIEW="view",ACTION_MY_PACKAGE_REPLACED="update";
      public static final int FLAG_ACTIVITY_NEW_TASK=0x10000000;
      public boolean webOnly;
      public String model;
      public Intent putExtra(String k,String v){if(k.equals("model"))model=v;return this;}
      public Intent putExtra(String k,boolean v){if(k.equals("webOnly"))webOnly=v;return this;}
      public String action,pkg,category,uri;
      public ComponentName component;
      public int flags;
      public Intent(String a){action=a;}
      public Intent(String a,android.net.Uri u){action=a;uri=u.value;}
      public Intent(Context c,Class<?> name){component=new ComponentName(c,name);}
      public Intent(Intent i){action=i.action;pkg=i.pkg;category=i.category;uri=i.uri;component=i.component;flags=i.flags;}
      public Intent setAction(String a){action=a;return this;}
      public Intent addCategory(String c){category=c;return this;}
      public Intent setComponent(ComponentName c){component=c;return this;}
      public void removeFlags(int value){flags&=~value;}
      public Intent addFlags(int value){flags|=value;return this;}
      public Intent setPackage(String value){pkg=value;return this;}
      public String getAction(){return action;}
      public android.content.pm.ActivityInfo resolveActivityInfo(android.content.pm.PackageManager m,int modes){
          return m.lookup(this);
      }
    """,
    'android.content.pm.ActivityInfo': """
      public boolean exported=true,enabled=true;
      public String packageName,name="Example",permission;
    """,
    'android.content.pm.PackageManager': """
      public static final int PERMISSION_GRANTED=0,MATCH_DEFAULT_ONLY=65536;
      public boolean voice=true,classicVoice=false;
      public int focus,drawer,lens;
      public String home="com.google.android.apps.nexuslauncher", failure="";
      public ActivityInfo lookup(android.content.Intent i){
         if(i.pkg==null && "main".equals(i.action)){if(home==null)return null; ActivityInfo h=new ActivityInfo();h.packageName=home;return h;}
         if ("throw".equals(failure))throw new SecurityException();
         ActivityInfo a=new ActivityInfo();a.packageName=i.pkg;
         if ("wrong".equals(failure))a.packageName="other";
         if ("denied".equals(failure))a.permission="private";
         if ("hidden".equals(failure))a.exported=false;
         if ("disabled".equals(failure))a.enabled=false;
         if("other.launcher".equals(i.pkg))return drawer==1 && "android.intent.action.ALL_APPS".equals(i.action)?a:null;
         if (i.pkg.equals("com.google.android.apps.nexuslauncher")){
             int kind="launcher.intent_action_all_apps_toggle".equals(i.action)? focus :
               "android.intent.action.ALL_APPS".equals(i.action)?drawer:0;
             return kind==1 || (kind==2 && i.category==null)?a:null;
         }
         if(i.pkg.equals("com.google.ar.lens"))return (lens==1 || lens==5) && "main".equals(i.action)?a:null;
         if(!i.pkg.equals("com.google.android.googlequicksearchbox"))throw new AssertionError(i.pkg);
         if("com.google.android.googlequicksearchbox.action.CLASSIC_GSA_VOICE_SEARCH".equals(i.action)){
             assert "com.google.android.googlequicksearchbox.category.SEARCH_WIDGET".equals(i.category);
             return classicVoice?a:null;
         }
         if("voice".equals(i.action))return voice && i.webOnly && "web_search".equals(i.model)?a:null;
         return (lens==4 && "main".equals(i.action)) || ((lens==2 || lens==5) && "googleapp://lens".equals(i.uri)) ||
                ((lens==3 || lens==5) && "google://lens".equals(i.uri))?a:null;
      }
    """,
    'android.os.Bundle': "",
    'android.content.ActivityNotFoundException extends RuntimeException': "",
    'android.app.Activity extends android.content.Context': """
      public android.content.Intent launched;
      public boolean finished;
      public String failure="";
      protected void onCreate(android.os.Bundle b){}
      protected void onActivityResult(int request, int result, android.content.Intent data){}
      public void startActivityForResult(android.content.Intent i, int request){
          assert launched==null && request>=0;
          if(failure.equals("gone"))throw new android.content.ActivityNotFoundException();
          if(failure.equals("blocked"))throw new SecurityException();
          launched=i;
      }
      public void finish(){finished=true;}
    """,
    'android.app.PendingIntent': """
      public static final int FLAG_IMMUTABLE=1,FLAG_UPDATE_CURRENT=2;
      public int code;
      public android.content.Intent target;
      public static PendingIntent getBroadcast(android.content.Context c,int code,android.content.Intent i,int flags){
         if((flags&1)==0 || !i.component.cls.equals("local.drawerrelay.DrawerWidget")) throw new AssertionError();
         PendingIntent p=new PendingIntent();p.target=i;p.code=code;return p;
      }
      public static PendingIntent getActivity(android.content.Context c,int code,android.content.Intent i,int flags){
         if((flags&1)==0 || i.component==null || (i.flags & 0x10000000)==0)throw new AssertionError();
         PendingIntent p=new PendingIntent();p.target=i;p.code=code;return p;
      }
    """,
    'android.appwidget.AppWidgetProvider': """
       public void onReceive(android.content.Context c,android.content.Intent i){}
       public void onDeleted(android.content.Context c,int[] ids){}
       public void onUpdate(android.content.Context c,AppWidgetManager m,int[] ids){}
    """,
    'android.appwidget.AppWidgetManager': """
       public android.widget.RemoteViews last;
       public static AppWidgetManager getInstance(android.content.Context c){return new AppWidgetManager();}
       public int[] getAppWidgetIds(android.content.ComponentName n){return new int[]{1};}
       public java.util.Map<Integer,android.widget.RemoteViews> perId=new java.util.HashMap<>();
       public void updateAppWidget(int[] ids,android.widget.RemoteViews v){last=v;for(int id:ids)perId.put(id,v);}
    """,
    'android.view.View': """
       public static final int GONE=8,VISIBLE=0;
       public int visibility=0;
       public interface Tap {void click(View v);}
       public Tap tap;
       public void setOnClickListener(Tap t){tap=t;}
       public boolean performClick(){assert visibility==0 && tap!=null;tap.click(this);return true;}
       public void setVisibility(int v){visibility=v;}
    """,
    'android.widget.TextView extends android.view.View': """
       public int label;
       public void setText(int id){label=id;}
       public void setText(String text){}
    """,
    'android.widget.ImageView extends android.widget.TextView': 'public void setImageResource(int id){}',
    'android.widget.ScrollView extends android.widget.ImageView': 'public void scrollTo(int x,int y){}',
    'android.widget.ProgressBar extends android.widget.ScrollView': 'public void setProgress(int p){}',
    'android.app.Dialog': """
       public static Dialog shown;
       public interface Cancel {void stop(Dialog d);}
       public Cancel cancel;
       public Dialog(android.content.Context c,int style){}
       public void setContentView(int id){}
       public void show(){shown=this;}
       public void dismiss(){shown=null;}
       public Dialog getWindow(){return this;}
       public void setLayout(int w,int h){}
       public void setOnCancelListener(Cancel c){cancel=c;}
       java.util.Map<Integer,android.widget.ProgressBar> controls=new java.util.HashMap<>();
       public android.view.View findViewById(int id){return control(id);}
       public android.widget.ProgressBar control(int id){
         return controls.computeIfAbsent(id,k->new android.widget.ProgressBar());
       }
    """,
    'android.widget.RemoteViews': """
       public int visible=-1;
       public java.util.Map<Integer,Integer> visibility = new java.util.HashMap<>();
       public java.util.Map<Integer,android.app.PendingIntent> actions=new java.util.HashMap<>();
       public int layout,side;
       public java.util.Map<Integer,Integer> image=new java.util.HashMap<>();
       public RemoteViews(String p,int id){layout=id;}
       public void setViewPadding(int id,int l,int t,int r,int b){assert l==r && t==0 && b==0;side=l;}
       public void setOnClickPendingIntent(int id,android.app.PendingIntent p){actions.put(id,p);}
       public void setViewVisibility(int id,int v){visible=v;visibility.put(id,v);}
       public int alpha;
       public void setInt(int id,String name,int v){assert name.equals("setImageAlpha");alpha=v;}
       public void setImageViewResource(int id,int image){this.image.put(id,image);}
       public void setTextViewText(int id,String s){}
       public void setContentDescription(int id,String s){}
    """,
    'android.widget.Toast': """
      public static int SHORT=0,LENGTH_SHORT=0, shown;
      public static Toast makeText(android.content.Context c,int id,int time){return new Toast();}
      public void show(){shown++;}
    """,
    'android.app.KeyguardManager': """
      public boolean locked;
      public boolean isKeyguardLocked(){return locked;}
    """,
    'android.view.accessibility.AccessibilityEvent': '',
    'android.view.accessibility.AccessibilityNodeInfo': """
      public static class AccessibilityAction {
        int value;
        public AccessibilityAction(int value){this.value=value;}
        public int getId(){return value;}
      }
    """,
    'android.accessibilityservice.AccessibilityService extends android.content.Context': """
      public static final int GLOBAL_ACTION_ACCESSIBILITY_ALL_APPS=14;
      public int count=0, systemId=14;
      public boolean denied, rejected;
      public android.app.KeyguardManager keyguard=new android.app.KeyguardManager();
      public android.app.KeyguardManager getSystemService(Class<android.app.KeyguardManager> cls){return keyguard;}
      public void onSystemActionsChanged(){}
      protected void onServiceConnected(){}
      public boolean onUnbind(android.content.Intent intent){return false;}
      public void onDestroy(){}
      public void onInterrupt(){}
      public void onAccessibilityEvent(android.view.accessibility.AccessibilityEvent event){}
      public java.util.List<android.view.accessibility.AccessibilityNodeInfo.AccessibilityAction> getSystemActions(){
        if(denied)throw new SecurityException();
        return java.util.List.of(new android.view.accessibility.AccessibilityNodeInfo.AccessibilityAction(systemId));
      }
      public boolean performGlobalAction(int action){
        if(action!=14)throw new AssertionError();
        count++;
        return !rejected;
      }
    """,
    'local.drawerrelay.MainActivity extends android.content.Context': """
        public int homeRequests,accessRequests,pinRequests,dockRequests;
        public void dockGuide(){dockRequests++;}
        public int[] ids=new int[0];
        public int[] widgets(){return ids;}
        public void insets(android.view.View root){}
        public void homeSettings(){homeRequests++;}
        public String getString(int k,int n){return String.valueOf(n);}
        public android.view.View findViewById(int id){
            var button=new android.view.View();
            button.setOnClickListener(v->{if(id==R.id.access)accessRequests++;else if(id==R.id.pin)pinRequests++;else throw new AssertionError();});
            return button;
        }
    """,
    'local.drawerrelay.R': """
       static class layout {static int bar=1,bar_pixel=16,bar_drawer=21,guide=40;}
       static class style {static int AppTheme=1;}
       static class id {static int tap=2,lens=3,hint=4,mic=13,lead=14,frame=17,backdrop=25,guideRoot=50,skip=51,previous=52,progress=53,stage=54,art=55,secondary=56,guideTitle=57,guideBody=58,guideStatus=59,guideNote=60,primary=61,access=62,pin=63,dockGuide=64;}
       static class string {static int name=5,setup=6,google_open=7,lens_open=8,focus_failed=9,open=10,caption=16,unavailable=50,pixel_ok=51,other_ok=52,step=53,welcome=54,welcome_desc=55,normal_note=56,no_launcher=57,next=58,open_home=59,typing=60,other_tip=61,active=62,typing_desc=63,ready=64,missing=65,focus_off=66,typing_note=67,access=68,later=69,drawer_label=70,placed_title=71,placement=72,placed_desc=73,placement_desc=74,placed=75,check_note=76,test_note=77,manual_pin=78,finish=79,pin=80,add_later=81,lens_none=82;}
       static class drawable {static int search=11,lens=12,g=15,gradient_g=18,tonal_search=19,tonal_lens=20,drawer_search=22,drawer_lens=23,hidden=24,system_pill=26,drawer_pill=27,pixel_pill=28,pill=29,guide_apps=50,guide_keys=51,guide_place=52;}
    """,
    'local.drawerrelay.Sim': """
      static boolean relay(android.content.Intent i){
        return i.component.pkg.equals("local.drawerrelay") &&
            i.component.cls.equals("local.drawerrelay.LensActivity") && i.uri==null;
      }
      static void checkLensCaller(){
        int priorToasts=android.widget.Toast.shown;
        for(int result:new int[]{0,-1}){
          var caller=new LensActivity();
          caller.pm.lens=3;
          var preview=Lens.find(caller,Lens.LINK);
          assert relay(preview) && preview.flags==0;
          caller.onCreate(null);
          var launched=caller.launched;
          assert !caller.finished && launched!=null;
          assert launched.component.pkg.equals("com.google.android.googlequicksearchbox");
          assert "google://lens".equals(launched.uri) && "view".equals(launched.action);
          assert (launched.flags & android.content.Intent.FLAG_ACTIVITY_NEW_TASK)==0;
          caller.onActivityResult(1,result,result==0?null:new android.content.Intent("ignored"));
          assert caller.finished;
        }
        var restored=new LensActivity();
        restored.pm.lens=3;
        restored.onCreate(new android.os.Bundle());
        assert restored.launched==null && !restored.finished;
        restored.onActivityResult(1,0,null);
        assert restored.finished;
        for(String why:new String[]{"missing","gone","blocked","wrong","denied","hidden","disabled","throw"}){
          var caller=new LensActivity();
          caller.pm.lens=why.equals("missing")?0:3;
          caller.pm.failure=why;
          caller.failure=why;
          caller.onCreate(null);
          assert caller.finished && caller.launched==null;
        }
        assert android.widget.Toast.shown==priorToasts+8;
        System.out.println("PASS Lens caller, cancellation, restoration, unavailable and denied launches");
      }

      public static void main(String[] args){
        int n=0;
        for(String fault:new String[]{"","wrong","denied","hidden","disabled","throw"})
        for(int f=0;f<3;f++)for(int d=0;d<3;d++)for(int l=0;l<5;l++)
        for(boolean plain:new boolean[]{false,true})for(int mode=0;mode<=4;mode++)
        for(int icon=0;icon<3;icon++)for(int mic=0;mic<3;mic++)
        for(int style=0;style<5;style++){
          android.content.Context c=new android.content.Context();
          c.pm.focus=f;c.pm.drawer=d;c.pm.lens=l;c.pm.failure=fault;
          c.pm.voice=mic!=2;
          c.sp.edit().putBoolean("pixelStyle",style!=0).putBoolean("fullWidth",style==2 || style==4).apply();
          if(style>0)c.sp.edit().putInt("appearance",style<=2 ? 1 : 0).apply();
          Bar.prefs(c).edit().putInt("lead",icon).putBoolean("mic",mic>0).apply();
          Pixel.setPreferDrawer(c,plain);assert Lens.selected(c)==0;Lens.select(c,mode);
          android.appwidget.AppWidgetManager m=new android.appwidget.AppWidgetManager();
          DrawerWidget w=new DrawerWidget();
          w.onUpdate(c,m,new int[0]);assert m.last==null;
          w.onUpdate(c,m,new int[]{8,9});
          var button=m.last.actions.get(R.id.tap);
          var camera=m.last.actions.get(R.id.lens);
          boolean ok=fault.isEmpty() && f+d>0;
          assert button.code==0;
          if(!ok)assert button.target.component.cls.equals("local.drawerrelay.MainActivity");
          else{
            assert button.target.component.pkg.equals("com.google.android.apps.nexuslauncher");
            String expected=d>0 && (plain || f==0)?"android.intent.action.ALL_APPS":"launcher.intent_action_all_apps_toggle";
            assert expected.equals(button.target.action);
            assert button.target.uri==null;
          }
          boolean lensExpected=ok && ((l>=1 && l<=3 && mode>=1 && mode<=3) || (l==4 && mode==4));
          assert (camera!=null)==lensExpected;
          assert m.last.visibility.get(R.id.lens)==(lensExpected?0:8);
          assert m.last.visibility.get(R.id.lead)==(icon==2?8:0);
          assert m.last.visibility.get(R.id.mic)==(ok && mic==1?0:8);
          var voice=m.last.actions.get(R.id.mic);
          assert (voice!=null)==(ok && mic==1);
          if(voice!=null)assert "web_search".equals(voice.target.model) && voice.target.webOnly && voice.code==20 && voice.target.component.pkg.equals("com.google.android.googlequicksearchbox");
          Bar b = new Bar(c,ok);
          assert b.caption==(icon==2 && !lensExpected && voice==null);
          int search = style==0?R.drawable.search:style<=2?R.drawable.tonal_search:R.drawable.drawer_search;
          int cameraIcon = style==0?R.drawable.lens:style<=2?R.drawable.tonal_lens:R.drawable.drawer_lens;
          assert b.icon==(icon==0?(style==0?R.drawable.g:R.drawable.gradient_g):icon==1?search:R.drawable.hidden);
          assert m.last.image.get(R.id.lead)==b.icon;
          assert m.last.layout==(style==0?R.layout.bar:style<=2?R.layout.bar_pixel:R.layout.bar_drawer);
          assert m.last.side==((style==1 || style==3)?17:0);
          if(lensExpected)assert m.last.image.get(R.id.lens)==(mode==Lens.GOOGLE_APP?search:cameraIcon);
          if(lensExpected){
            assert camera.code==(l==2?3:l==3?2:l);
            if(l==3)assert relay(camera.target);
            else {
              assert camera.target.component.pkg.equals(l==1?"com.google.ar.lens":"com.google.android.googlequicksearchbox");
              assert l==2 ? "googleapp://lens".equals(camera.target.uri) : camera.target.uri==null;
            }
          }
          n++;
        }
        var all=new android.content.Context();
        all.pm.lens=5;
        assert Lens.remembered(all)==Lens.LINK;
        all.pm.drawer=1; all.pm.classicVoice=true;
        all.sp.edit().putInt("shortcut",Lens.LINK).putBoolean("mic",true).apply();
        var manager=new android.appwidget.AppWidgetManager();
        var provider=new DrawerWidget();
        provider.onUpdate(all,manager,new int[]{21,22});
        var dock=manager.perId.get(21);
        assert relay(dock.actions.get(R.id.lens).target);
        assert dock.actions.get(R.id.mic).target.action.endsWith(".CLASSIC_GSA_VOICE_SEARCH");
        assert !dock.actions.get(R.id.mic).target.webOnly;
        all.sp.edit().putInt("voiceMode",Lens.WEB_VOICE).apply();
        Profiles.detach(all,21);
        all.sp.edit().putInt("shortcut",Lens.DEEP_LINK).putInt("voiceMode",Lens.CLASSIC_VOICE).apply();
        provider.onUpdate(all,manager,new int[]{21,22});
        assert relay(manager.perId.get(21).actions.get(R.id.lens).target);
        assert manager.perId.get(21).actions.get(R.id.mic).target.webOnly;
        assert manager.perId.get(22).actions.get(R.id.lens).target.uri.equals("googleapp://lens");
        assert manager.perId.get(22).actions.get(R.id.mic).target.action.endsWith(".CLASSIC_GSA_VOICE_SEARCH");
        all.pm.lens=3;
        assert relay(new Bar(all,true,22).lens);
        assert Lens.selected(all)==Lens.DEEP_LINK;
        all.pm.lens=5;
        all.pm.voice=false;
        assert new Bar(all,true,21).mic.action.endsWith(".CLASSIC_GSA_VOICE_SEARCH");
        all.pm.classicVoice=false;
        assert new Bar(all,true,21).mic==null;
        for (String failure : new String[]{"throw","denied","wrong","hidden","disabled"}) {
            all.pm.failure=failure;
            all.pm.classicVoice=true;
            assert Lens.voice(all)==null;
        }
        all.pm.failure="";
        System.out.println("PASS dedicated voice, deep link, per-widget confirmation, unavailable and blocked routes");
        Lens.select(all,Lens.DEEP_LINK);
        Lens.select(all,Lens.HIDDEN);
        assert Lens.remembered(all)==Lens.DEEP_LINK;
        assert Lens.suggest(all,Lens.DEEP_LINK,0)==Lens.DEEP_LINK;
        int excluded=1<<Lens.DEEP_LINK;
        assert Lens.suggest(all,Lens.DEEP_LINK,excluded)==Lens.LINK;
        excluded|=1<<Lens.LINK;
        assert Lens.suggest(all,Lens.DEEP_LINK,excluded)==Lens.ICON;
        assert Lens.suggest(all,Lens.DEEP_LINK,excluded|(1<<Lens.ICON))==Lens.HIDDEN;
        assert Lens.selected(all)==Lens.HIDDEN;
        all.pm.lens=4;
        assert Lens.suggest(all,Lens.GOOGLE_APP,0)==Lens.HIDDEN;
        all.pm.lens=5;all.pm.failure="denied";
        assert Lens.remembered(all)==Lens.HIDDEN;
        var oldClassic=new android.content.Context();
        oldClassic.sp.edit().putInt("appearance",2).putBoolean("fullWidth",false).apply();
        assert new Bar(oldClassic,true).fullWidth;
        oldClassic.sp.edit().putBoolean("fullWidth",false).apply();
        assert new Bar(oldClassic,true).inset(2)==16;
        oldClassic.sp.edit().putInt("appearance",0).apply();
        assert new Bar(oldClassic,true).inset(2)==16;
        System.out.println("PASS shortcut preference, fallbacks, failed trials, unavailable handlers and legacy Classic migration");
        var prior=new android.content.Context();
        prior.pm.lens=3;
        prior.sp.edit().putInt("shortcut",2).apply();
        Bar original=new Bar(prior,true);
        assert original.layout==R.layout.bar_drawer && original.pixelStyle && !original.fullWidth && original.inset(2.0f)==16;
        assert original.lead==0 && original.mic==null && relay(original.lens);
        Lens.select(prior,Lens.HIDDEN);
        assert Lens.selected(prior)==0 && prior.sp.getInt("lastShortcut",0)==2;
        Lens.select(prior,prior.sp.getInt("lastShortcut",0));
        assert Lens.selected(prior)==Lens.LINK;
        for(float density:new float[]{1f,2.08f,2.625f,3.5f}) {
          for(boolean full:new boolean[]{true,false}) {
            for(int sampleStyle=0;sampleStyle<3;sampleStyle++) {
                prior.sp.edit().putInt("appearance",sampleStyle).putBoolean("fullWidth",full).apply();
                Bar live=new Bar(prior,true);
                assert live.layout==Bar.layoutFor(sampleStyle) && live.inset(density)==Bar.insetFor(sampleStyle,full,density);
                assert live.inset(density)==((full)?0:Math.round(8*density));
                assert live.mode==Lens.LINK && live.lead==Bar.COLOR && live.mic==null;
            }
          }
        }
        System.out.println("PASS 24 picker and widget width checks with preserved shortcuts");
        var own=new android.content.Context();
        own.pm.drawer=1;own.pm.lens=3;
        assert new Pixel(own).isPixel && new Pixel(own).supported();
        own.sp.edit().putBoolean("mic",true).putInt("shortcut",Lens.LINK).apply();
        Profiles.detach(own,31);
        assert Profiles.custom(own,31) && !Profiles.custom(own,32);
        Profiles.read(own,31).edit().putBoolean("dynamic",true).putInt("opacity",60).apply();
        own.sp.edit().putBoolean("mic",false).putInt("shortcut",Lens.HIDDEN).apply();
        var widgetManager=new android.appwidget.AppWidgetManager();
        var widget=new DrawerWidget();
        widget.onUpdate(own,widgetManager,new int[]{31,32});
        var custom=widgetManager.perId.get(31);
        var shared=widgetManager.perId.get(32);
        assert custom.alpha==153 && shared.alpha==255;
        assert custom.actions.containsKey(R.id.lens) && !shared.actions.containsKey(R.id.lens);
        assert custom.actions.containsKey(R.id.mic) && !shared.actions.containsKey(R.id.mic);
        assert custom.image.get(R.id.backdrop)==R.drawable.system_pill && shared.image.get(R.id.backdrop)==R.drawable.drawer_pill;
        Profiles.reset(own,0);
        assert new Bar(own,true,31).opacity==60 && new Bar(own,true,32).opacity==100;
        Profiles.read(own,31).edit().putInt("opacity",-1).apply();
        assert new Bar(own,true,31).opacity==20;
        Profiles.read(own,31).edit().putInt("opacity",101).apply();
        assert new Bar(own,true,31).opacity==100;
        Profiles.detach(own,32);
        widget.onDeleted(own,new int[]{31});
        assert !Profiles.custom(own,31) && Profiles.custom(own,32);
        Profiles.reset(own,32);
        assert Profiles.read(own,32)==own.sp;
        own.pm.home="other.launcher";own.pm.focus=1;
        assert !new Pixel(own).isPixel && new Pixel(own).route(false)==Route.DRAWER;
        own.pm.drawer=0;
        assert !new Pixel(own).supported();
        own.pm.home=null;own.pm.drawer=1;
        assert !new Pixel(own).supported();
        own.pm.home="android";
        assert !new Pixel(own).supported();
        System.out.println("PASS home detection, profile isolation, reset, deletion, opacity and separate shortcuts");
        var owner=new MainActivity();
        owner.pm.drawer=1;
        var wizard=new SetupGuide(owner);
        wizard.open(0);
        var ui=android.app.Dialog.shown;
        assert wizard.step==0 && ui.control(R.id.guideStatus).label==R.string.pixel_ok;
        ui.control(R.id.primary).performClick();
        assert wizard.step==1 && ui.control(R.id.primary).label==R.string.access;
        assert ui.control(R.id.dockGuide).visibility==8;
        ui.control(R.id.primary).performClick();
        assert owner.accessRequests==1 && owner.pinRequests==0 && wizard.step==1;
        ui.control(R.id.secondary).performClick();
        assert wizard.step==2 && ui.control(R.id.primary).label==R.string.pin;
        ui.control(R.id.dockGuide).performClick();
        assert owner.dockRequests==1 && owner.pinRequests==0 && wizard.step==2;
        ui.control(R.id.previous).performClick();
        assert wizard.step==1;
        ui.control(R.id.secondary).performClick();
        ui.control(R.id.primary).performClick();
        assert owner.pinRequests==1 && wizard.step==-1 && owner.getSharedPreferences("guide",0).getBoolean("done",false);
        owner.ids=new int[]{1};
        wizard.open(2);
        ui=android.app.Dialog.shown;
        assert ui.control(R.id.primary).label==R.string.finish && ui.control(R.id.secondary).visibility==8;
        ui.control(R.id.dockGuide).performClick();
        assert owner.dockRequests==2 && owner.pinRequests==1;
        owner.pm.home="other.launcher";
        wizard.refresh();
        assert ui.control(R.id.dockGuide).visibility==8;
        owner.pm.home="com.google.android.apps.nexuslauncher";
        wizard.refresh();
        ui.control(R.id.primary).performClick();
        assert owner.pinRequests==1 && wizard.step==-1;
        owner.pm.home=null;
        wizard.open(0);
        ui=android.app.Dialog.shown;
        ui.control(R.id.primary).performClick();
        assert owner.homeRequests==1 && wizard.step==0;
        ui.control(R.id.skip).performClick();
        assert wizard.step==-1;
        owner.pm.home="com.google.android.apps.nexuslauncher";
        wizard.open(1);
        FocusService s=new FocusService();
        var m=new android.appwidget.AppWidgetManager();
        DrawerWidget w=new DrawerWidget();
        s.pm.drawer=1; s.systemId=1;
        s.pm.lens=3;
        Lens.select(s,2);
        s.sp.edit().putBoolean("mic",true).apply();
        s.onServiceConnected();
        assert !FocusService.available();
        w.onUpdate(s,m,new int[]{1});
        assert m.last.actions.get(R.id.tap).code==0;
        s.systemId=14;
        s.onSystemActionsChanged();
        assert FocusService.available();
        wizard.refresh();
        ui=android.app.Dialog.shown;
        assert ui.control(R.id.primary).label==R.string.next && ui.control(R.id.secondary).visibility==8;
        ui.control(R.id.primary).performClick();
        assert wizard.step==2;
        ui.cancel.stop(ui);
        assert wizard.step==-1;
        System.out.println("PASS setup navigation, optional access, pin, existing widget, skip, unsupported Home and return from settings");
        w.onUpdate(s,m,new int[]{1});
        var focus=m.last.actions.get(R.id.tap);
        assert relay(m.last.actions.get(R.id.lens).target);
        assert m.last.actions.get(R.id.mic).target.webOnly;
        assert focus.code==10 && s.count==0;
        w.onReceive(s,new android.content.Intent("other"));
        assert s.count==0;
        w.onReceive(s,focus.target);
        assert s.count==1 && android.widget.Toast.shown==0;
        s.keyguard.locked=true;
        w.onReceive(s,focus.target);
        assert s.count==1 && android.widget.Toast.shown==1;
        s.keyguard.locked=false;s.denied=true;
        w.onReceive(s,focus.target);
        assert s.count==1 && android.widget.Toast.shown==2;
        s.denied=false;s.rejected=true;
        w.onReceive(s,focus.target);
        assert s.count==2 && android.widget.Toast.shown==3;
        s.onUnbind(null);s.onDestroy();
        w.onReceive(s,focus.target);
        assert !FocusService.connected() && s.count==2 && android.widget.Toast.shown==4;
        w.onUpdate(s,m,new int[]{1});
        assert m.last.actions.get(R.id.tap).code==0;
        System.out.println("PASS focus route, no unsolicited calls, stale widget, locked, denied, rejected and disconnected actions");
        checkLensCaller();
        System.out.println("PASS "+n+" simulated drawer, Lens, microphone, icon, preference and denial combinations");
      }
    """,
}
with TemporaryDirectory() as td:
    root=Path(td)
    for qualified,body in stubs.items():
        pkg, name=qualified.split(' extends ')[0].rsplit('.',1)
        suffix=qualified[len(pkg)+len(name)+1:]
        (root/(name+'.java')).write_text('package '+pkg+'; public class '+name+suffix+' {\n'+body+'\n}\n')
    app=Path(__file__).resolve().parents[1]/'src/local/drawerrelay'
    run(['java','-m','jdk.compiler/com.sun.tools.javac.Main','-d',td,
         *map(str,root.glob('*.java')),*(str(app/(n+'.java')) for n in ('DrawerWidget','Route','Pixel','Lens','LensActivity','FocusService','Bar','Profiles','SetupGuide'))],check=True)
    run(['java','-ea','-cp',td,'local.drawerrelay.Sim'],check=True)
