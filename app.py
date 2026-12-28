
from pathlib import Path
from datetime import date, datetime
import sqlite3
import pandas as pd
import streamlit as st

ROOT = Path(__file__).parent
DATA = ROOT / "data"
DATA.mkdir(exist_ok=True)
DB = DATA / "safemind.db"

st.set_page_config(page_title="SafeMind AI | Industrial Safety", page_icon="🛡️", layout="wide", initial_sidebar_state="expanded")

# ---------- Reference libraries: editable/extendable starter taxonomy ----------
EQUIPMENT = {
    "تجهیزات ثابت و فرایندی": ["مخزن ذخیره","مخزن تحت فشار","راکتور","برج تقطیر","برج جذب","مبدل حرارتی","کندانسور","ریبویلر","بویلر","کوره فرایندی","فلر","سپراتور","درام فرایندی","فیلتر صنعتی"],
    "تجهیزات دوار": ["پمپ سانتریفیوژ","پمپ جابه‌جایی مثبت","کمپرسور گریز از مرکز","کمپرسور رفت‌وبرگشتی","توربین","فن صنعتی","بلوئر","گیربکس"],
    "پایپینگ و خطوط انتقال": ["خط لوله","فلنج","زانو و اتصالات","شیر دروازه‌ای","شیر توپی","شیر پروانه‌ای","شیر یک‌طرفه","شیر اطمینان (PSV)","تله بخار","رگلاتور"],
    "برق و ابزار دقیق": ["موتور الکتریکی","تابلو برق","ترانسفورماتور","کابل قدرت","سیستم ارتینگ","ترانسمیتر فشار","ترانسمیتر دما","فلومتر","لول‌گیج","دتکتور گاز","دتکتور شعله","PLC / DCS","سیستم قطع اضطراری (ESD)"],
    "ایمنی و جابه‌جایی": ["سیستم اطفای حریق","پمپ آتش‌نشانی","کپسول آتش‌نشانی","دوش و چشم‌شوی اضطراری","جرثقیل","لیفتراک","بالابر","داربست","نردبان صنعتی","مخزن هوای فشرده"]
}
EVENTS = {
    "حوادث فرایندی": ["نشتی / رهایش مواد","آتش‌سوزی","انفجار","افزایش فشار","افت فشار","افزایش دما","سرریز / اضافه‌پرشدن","از دست رفتن مهار فرایندی"],
    "حوادث شغلی و انسانی": ["سقوط از ارتفاع","لغزش و زمین‌خوردن","برخورد با جسم","گیرکردن / له‌شدگی","سوختگی","برق‌گرفتگی","مواجهه با مواد شیمیایی","مواجهه با گازهای خطرناک","آسیب ارگونومیک"],
    "حوادث تجهیزاتی": ["خرابی مکانیکی","خرابی الکتریکی","شکست خط لوله","خوردگی / نازک‌شدگی","ارتعاش غیرعادی","نقص ابزار دقیق","قطع برق / یوتیلیتی"],
    "رویدادهای بالقوه": ["شبه‌حادثه","شرایط ناایمن","عمل ناایمن","نشت بدون آسیب","فعال‌شدن ناخواسته سیستم حفاظتی"]
}
FACTORS = ["خوردگی / فرسایش","خستگی یا شکست مکانیکی","نقص طراحی یا انتخاب تجهیز","نقص ساخت / نصب","فشار یا دمای خارج از محدوده","ارتعاش / عدم هم‌محوری","نقص آب‌بندی / واشر","خطای بهره‌برداری","عدم رعایت دستورالعمل","ضعف آموزش / صلاحیت","ضعف ارتباطات / تحویل شیفت","قصور در نگهداری","تأخیر یا نقص در بازرسی","ضعف مدیریت تغییر","نقص پیمانکار","شرایط محیطی","علت نامشخص / نیازمند بررسی"]
ALL_EQUIPMENT = [x for v in EQUIPMENT.values() for x in v] + ["سایر / نامشخص"]
ALL_EVENTS = [x for v in EVENTS.values() for x in v] + ["سایر / نیازمند طبقه‌بندی"]
SEVERITY = ["ارزیابی‌نشده","کم","متوسط","زیاد","بحرانی"]
STATUS = ["جدید","در حال بررسی","اقدام اصلاحی در جریان","مختومه"]
RISK_LEVELS = ["پایین","متوسط","زیاد","بحرانی"]

# ---------- Database ----------
def db():
    con = sqlite3.connect(DB, check_same_thread=False)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with db() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS incidents(
          id INTEGER PRIMARY KEY AUTOINCREMENT, code TEXT UNIQUE, title TEXT NOT NULL,
          event_date TEXT, site TEXT, unit_name TEXT, event_type TEXT, equipment TEXT,
          equipment_tag TEXT, severity TEXT, description TEXT, factors TEXT,
          root_cause TEXT, immediate_action TEXT, status TEXT, reporter TEXT,
          likelihood INTEGER DEFAULT 1, consequence INTEGER DEFAULT 1, risk_score INTEGER DEFAULT 1,
          created_at TEXT)""")
        c.execute("""CREATE TABLE IF NOT EXISTS equipment(
          id INTEGER PRIMARY KEY AUTOINCREMENT, tag TEXT UNIQUE, name TEXT, category TEXT,
          site TEXT, unit_name TEXT, location TEXT, criticality TEXT, inspection_date TEXT,
          notes TEXT, created_at TEXT)""")
        c.execute("""CREATE TABLE IF NOT EXISTS actions(
          id INTEGER PRIMARY KEY AUTOINCREMENT, incident_code TEXT, action_text TEXT,
          action_type TEXT, owner TEXT, due_date TEXT, status TEXT, created_at TEXT)""")
        c.commit()

def read_table(table):
    with db() as c:
        return pd.read_sql_query(f"SELECT * FROM {table} ORDER BY id DESC", c)

init_db()

# ---------- Premium UI ----------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Vazirmatn:wght@400;500;600;700;800&display=swap');
html,body,[class*="css"]{font-family:'Vazirmatn',Tahoma,sans-serif}
.stApp{background:#f3f6fa;color:#172b3d}
.block-container{max-width:1500px;padding-top:1.35rem;padding-bottom:3rem}
section[data-testid="stSidebar"]{background:linear-gradient(180deg,#0b1c2d,#12364a)}
section[data-testid="stSidebar"] *{color:#eaf4f7}
section[data-testid="stSidebar"] [data-testid="stRadio"] label{font-weight:600}
.hero{background:linear-gradient(115deg,#0b1c2d 0%,#123b50 58%,#087e83 100%);padding:27px 30px;border-radius:22px;color:white;box-shadow:0 12px 35px rgba(11,28,45,.15);margin-bottom:20px}
.hero h1{font-size:31px;font-weight:800;color:#fff;margin:0}
.hero p{color:#d4e8ec;margin:7px 0 0;font-size:13px}
.eyebrow{letter-spacing:2px;text-transform:uppercase;font-size:10px;color:#8ee0d8;font-weight:700}
.card{background:#fff;border:1px solid #e6edf2;border-radius:17px;padding:17px 19px;box-shadow:0 5px 18px rgba(20,50,70,.035)}
.card-label{font-size:12px;color:#758597}
.card-value{font-size:28px;font-weight:800;color:#15394f;margin-top:3px}
.card-foot{font-size:11px;color:#91a0ad;margin-top:2px}
.section{font-size:20px;font-weight:800;color:#142f45;margin:8px 0 14px}
.small-muted{font-size:12px;color:#788b9b}
div[data-testid="stMetric"]{background:#fff;border:1px solid #e5edf2;padding:14px 16px;border-radius:15px}
.stButton>button[kind="primary"],.stDownloadButton>button{background:#087e83;border:1px solid #087e83;color:white;border-radius:10px;font-weight:700}
.stButton>button{border-radius:10px}
div[data-testid="stForm"]{background:#fff;border:1px solid #e5edf2;border-radius:16px;padding:18px}
.note{background:#e8f4f4;border-right:4px solid #087e83;padding:12px 15px;border-radius:10px;color:#28495a;font-size:13px}
.warning{background:#fff5e8;border-right:4px solid #d18a31;padding:12px 15px;border-radius:10px;color:#68491f;font-size:13px}
</style>
""", unsafe_allow_html=True)

with st.sidebar:
    st.markdown('<div style="font-size:25px;font-weight:800">🛡️ SafeMind AI</div>', unsafe_allow_html=True)
    st.caption("INDUSTRIAL SAFETY INTELLIGENCE")
    st.divider()
    page = st.radio("منوی اصلی", [
        "داشبورد مدیریتی","ثبت حادثه","بانک حوادث","بانک تجهیزات",
        "ارزیابی ریسک","علت‌یابی (5 Why)","اقدامات اصلاحی","کتابخانه خطرات",
        "گزارش‌ها و خروجی","هوش مصنوعی | نقشه راه","درباره پروژه"
    ])
    st.divider()
    st.markdown("**نسخه دانشگاهی MVP**")
    st.caption("Local database • Python • Streamlit")

st.markdown("""
<div class="hero">
 <div class="eyebrow">INDUSTRIAL INCIDENT MANAGEMENT PLATFORM</div>
 <h1>SafeMind AI</h1>
 <p>سامانه یکپارچه ثبت، مدیریت، ارزیابی و یادگیری از حوادث صنعتی</p>
 <p>نسخه اولیه قابل توسعه برای صنایع نفت، گاز و پتروشیمی</p>
</div>
""", unsafe_allow_html=True)

inc = read_table("incidents")
eq = read_table("equipment")
acts = read_table("actions")

def section(t, help_text=None):
    st.markdown(f'<div class="section">{t}</div>', unsafe_allow_html=True)
    if help_text: st.markdown(f'<div class="small-muted">{help_text}</div>', unsafe_allow_html=True)

def csv_download(df, filename, label):
    st.download_button(label, df.to_csv(index=False).encode("utf-8-sig"), filename, "text/csv", use_container_width=False)

if page == "داشبورد مدیریتی":
    section("نمای مدیریتی", "شاخص‌ها فقط از داده‌هایی محاسبه می‌شوند که در سامانه ثبت شده‌اند.")
    n=len(inc); open_n=int((inc["status"]!="مختومه").sum()) if n else 0
    critical=int((inc["risk_score"]>=15).sum()) if n else 0
    overdue=int(((pd.to_datetime(acts["due_date"],errors="coerce")<pd.Timestamp.today()) & (acts["status"]!="انجام‌شده")).sum()) if len(acts) else 0
    cols=st.columns(4)
    for col,label,val,foot in zip(cols,["کل رویدادها","پرونده‌های باز","ریسک بالا / بحرانی","اقدامات عقب‌افتاده"],[n,open_n,critical,overdue],["ثبت‌شده در سامانه","نیازمند پیگیری","بر اساس امتیاز ۱۵ به بالا","بر اساس موعد ثبت‌شده"]):
        with col: st.markdown(f'<div class="card"><div class="card-label">{label}</div><div class="card-value">{val}</div><div class="card-foot">{foot}</div></div>',unsafe_allow_html=True)
    st.write("")
    a,b=st.columns([1.1,1])
    with a:
        st.markdown("#### روند و نوع رویداد")
        if n: st.bar_chart(inc["event_type"].fillna("نامشخص").value_counts())
        else: st.info("برای شروع، یک حادثه یا شبه‌حادثه ثبت کنید.")
    with b:
        st.markdown("#### توزیع سطح ریسک")
        if n: st.bar_chart(inc["risk_score"].apply(lambda x: "بحرانی" if x>=20 else "زیاد" if x>=15 else "متوسط" if x>=6 else "پایین").value_counts())
        else: st.info("پس از ثبت رویداد، تحلیل سطح ریسک نمایش داده می‌شود.")
    st.markdown("#### آخرین رویدادها")
    if n: st.dataframe(inc[["code","title","event_date","site","event_type","equipment","severity","risk_score","status"]].head(8),use_container_width=True,hide_index=True)
    else: st.markdown('<div class="note">هنوز داده‌ای ثبت نشده است؛ از اطلاعات ساختگی برای نمایش آمار استفاده نمی‌کنیم.</div>',unsafe_allow_html=True)

elif page == "ثبت حادثه":
    section("ثبت حادثه / شبه‌حادثه","فرم ساخت‌یافته برای ثبت اطلاعات اولیه و پیگیری.")
    with st.form("incident_form",clear_on_submit=True):
        c1,c2,c3=st.columns(3)
        with c1:
            title=st.text_input("عنوان رویداد *",placeholder="مثلاً نشتی از فلنج خط انتقال")
            evdate=st.date_input("تاریخ رویداد",date.today())
            site=st.text_input("سایت / پالایشگاه")
        with c2:
            unit=st.text_input("واحد عملیاتی")
            event_type=st.selectbox("نوع رویداد",[x for v in EVENTS.values() for x in v]+["سایر / نیازمند طبقه‌بندی"])
            severity=st.selectbox("شدت اولیه",SEVERITY)
        with c3:
            equipment=st.selectbox("تجهیز درگیر",ALL_EQUIPMENT)
            tag=st.text_input("تگ تجهیز")
            status=st.selectbox("وضعیت پرونده",STATUS)
        desc=st.text_area("شرح رویداد *",height=120,placeholder="شرح مشاهدات، شرایط عملیاتی، پیامدها و اطلاعات در دسترس...")
        st.markdown("##### ارزیابی اولیه ریسک")
        r1,r2=st.columns(2)
        with r1: likelihood=st.slider("احتمال وقوع (۱ تا ۵)",1,5,2)
        with r2: consequence=st.slider("شدت پیامد (۱ تا ۵)",1,5,2)
        factors=st.multiselect("عوامل مشاهده‌شده / نیازمند بررسی",FACTORS)
        root=st.text_area("فرضیه علت ریشه‌ای (غیرقطعی)",height=75)
        immediate=st.text_area("اقدام فوری انجام‌شده",height=75)
        reporter=st.text_input("گزارش‌دهنده / واحد مسئول")
        save=st.form_submit_button("ذخیره گزارش در سامانه",type="primary",use_container_width=True)
        if save:
            if not title.strip() or not desc.strip(): st.error("عنوان و شرح رویداد الزامی است.")
            else:
                code="SM-"+datetime.now().strftime("%y%m%d-%H%M%S")
                score=likelihood*consequence
                with db() as c:
                    c.execute("""INSERT INTO incidents(code,title,event_date,site,unit_name,event_type,equipment,equipment_tag,severity,description,factors,root_cause,immediate_action,status,reporter,likelihood,consequence,risk_score,created_at)
                    VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",(code,title,evdate.isoformat(),site,unit,event_type,equipment,tag,severity,desc,"، ".join(factors),root,immediate,status,reporter,likelihood,consequence,score,datetime.now().isoformat(timespec="seconds")))
                    c.commit()
                st.success(f"گزارش با شناسه {code} ذخیره شد. امتیاز ریسک اولیه: {score}/25")
                st.rerun()

elif page == "بانک حوادث":
    section("بانک اطلاعات حوادث","جست‌وجو، فیلتر و مرور گزارش‌های ثبت‌شده.")
    if inc.empty: st.info("بانک حوادث خالی است؛ ابتدا گزارش ثبت کنید.")
    else:
        q=st.text_input("جست‌وجو در عنوان، کد، سایت، تجهیز و شرح")
        f1,f2=st.columns(2)
        with f1: typ=st.selectbox("نوع رویداد",["همه"]+sorted(inc.event_type.dropna().unique().tolist()))
        with f2: stat=st.selectbox("وضعیت",["همه"]+sorted(inc.status.dropna().unique().tolist()))
        view=inc.copy()
        if q: view=view[view.astype(str).apply(lambda s:s.str.contains(q,case=False,na=False)).any(axis=1)]
        if typ!="همه": view=view[view.event_type==typ]
        if stat!="همه": view=view[view.status==stat]
        st.dataframe(view[["code","title","event_date","site","unit_name","event_type","equipment","severity","risk_score","status"]],use_container_width=True,hide_index=True)
        if not view.empty:
            selected=st.selectbox("جزئیات گزارش",view.code.tolist())
            row=view[view.code==selected].iloc[0]
            with st.expander("مشاهده شرح و تحلیل اولیه",expanded=True):
                st.write("**شرح:**",row.description)
                st.write("**عوامل:**",row.factors or "ثبت نشده")
                st.write("**فرضیه علت ریشه‌ای:**",row.root_cause or "ثبت نشده")
                st.write("**اقدام فوری:**",row.immediate_action or "ثبت نشده")
                st.write(f"**امتیاز ریسک:** {row.risk_score}/25")
        csv_download(view,"safemind_incidents.csv","دریافت CSV نتایج")

elif page == "بانک تجهیزات":
    section("بانک تجهیزات صنعتی","ثبت شناسنامه تجهیز با قابلیت افزودن تجهیز جدید و توسعه طبقه‌بندی.")
    with st.expander("＋ افزودن تجهیز به بانک",expanded=True):
        with st.form("equipment_form",clear_on_submit=True):
            c1,c2,c3=st.columns(3)
            with c1:
                tag=st.text_input("تگ تجهیز *",placeholder="P-101")
                category=st.selectbox("گروه تجهیز",list(EQUIPMENT.keys())+["سایر"])
            with c2:
                name=st.selectbox("نام تجهیز",ALL_EQUIPMENT)
                site=st.text_input("سایت / پالایشگاه")
            with c3:
                unit=st.text_input("واحد عملیاتی")
                location=st.text_input("محل نصب")
            criticality=st.selectbox("اهمیت تجهیز",["تعیین‌نشده","عادی","مهم","حیاتی"])
            insp=st.date_input("آخرین تاریخ بازرسی (در صورت اطلاع)",value=None)
            notes=st.text_area("مشخصات / یادداشت فنی")
            save=st.form_submit_button("ثبت تجهیز",type="primary")
            if save:
                if not tag.strip(): st.error("تگ تجهیز الزامی است.")
                else:
                    try:
                        with db() as c:
                            c.execute("INSERT INTO equipment(tag,name,category,site,unit_name,location,criticality,inspection_date,notes,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)",
                            (tag.strip(),name,category,site,unit,location,criticality,insp.isoformat() if insp else "",notes,datetime.now().isoformat(timespec="seconds")))
                            c.commit()
                        st.success("تجهیز ثبت شد."); st.rerun()
                    except sqlite3.IntegrityError: st.error("این تگ تجهیز قبلاً ثبت شده است.")
    if eq.empty: st.info("هنوز تجهیزی ثبت نشده است.")
    else:
        st.dataframe(eq[["tag","name","category","site","unit_name","location","criticality","inspection_date"]],use_container_width=True,hide_index=True)
        csv_download(eq,"safemind_equipment.csv","دریافت فهرست تجهیزات CSV")

elif page == "ارزیابی ریسک":
    section("ارزیابی اولیه ریسک","روش ساده احتمال × شدت برای غربالگری اولیه؛ معیارها باید با دستورالعمل سازمان و نظر استاد تطبیق داده شوند.")
    st.markdown('<div class="warning">این امتیازدهی یک ابزار آموزشی و اولیه است و جایگزین روش رسمی ارزیابی ریسک، ماتریس مصوب سازمان یا قضاوت متخصص نیست.</div>',unsafe_allow_html=True)
    l=st.slider("احتمال وقوع",1,5,2,key="risk_l")
    c=st.slider("شدت پیامد",1,5,3,key="risk_c")
    score=l*c
    level="بحرانی" if score>=20 else "زیاد" if score>=15 else "متوسط" if score>=6 else "پایین"
    st.metric("امتیاز ریسک",f"{score} از ۲۵",level)
    st.write("**تفسیر نمایشی:**",{"پایین":"نیازمند کنترل‌های معمول و پایش","متوسط":"بازبینی کنترل‌ها و تعیین مسئول پیگیری","زیاد":"نیازمند اقدام اولویت‌دار و بررسی تخصصی","بحرانی":"توقف/ایمن‌سازی فعالیت طبق رویه مصوب و ارزیابی فوری متخصص"}[level])
    if not inc.empty:
        st.markdown("#### رویدادهای ثبت‌شده بر اساس امتیاز")
        st.dataframe(inc[["code","title","event_type","likelihood","consequence","risk_score","status"]].sort_values("risk_score",ascending=False),use_container_width=True,hide_index=True)

elif page == "علت‌یابی (5 Why)":
    section("کاربرگ علت‌یابی | روش 5 Why","پرسش‌های متوالی برای کمک به بررسی؛ پاسخ‌ها فرضیه‌اند و باید با شواهد تأیید شوند.")
    with st.form("why_form"):
        event=st.text_input("شرح کوتاه مسئله / پیامد")
        whys=[st.text_input(f"چرا؟ — مرحله {i}",key=f"why{i}") for i in range(1,6)]
        evidence=st.text_area("شواهد لازم برای تأیید فرضیه‌ها")
        conclusion=st.text_area("علت(های) ریشه‌ای احتمالی پس از بررسی")
        st.form_submit_button("ثبت در کاربرگ",type="primary")
    st.markdown('<div class="note">در این نسخه کاربرگ برای هدایت تحلیل است. ذخیره رسمی، پیوند به پرونده حادثه و نمودار علت‌ومعلول در توسعه بعدی اضافه می‌شود.</div>',unsafe_allow_html=True)

elif page == "اقدامات اصلاحی":
    section("مدیریت اقدامات اصلاحی و پیشگیرانه","برای هر اقدام، مسئول، مهلت و وضعیت پیگیری مشخص کنید.")
    codes=inc.code.tolist() if not inc.empty else []
    if not codes: st.info("ابتدا یک حادثه ثبت کنید.")
    else:
        with st.form("action_form",clear_on_submit=True):
            code=st.selectbox("پرونده مرتبط",codes)
            action=st.text_area("شرح اقدام *")
            atype=st.selectbox("نوع اقدام",["اصلاحی","پیشگیرانه","کنترلی","راستی‌آزمایی اثربخشی"])
            owner=st.text_input("مسئول اجرا")
            due=st.date_input("مهلت انجام",date.today())
            status=st.selectbox("وضعیت",["باز","در حال انجام","انجام‌شده","نیازمند بازبینی"])
            save=st.form_submit_button("ثبت اقدام",type="primary")
            if save:
                if action.strip():
                    with db() as c:
                        c.execute("INSERT INTO actions(incident_code,action_text,action_type,owner,due_date,status,created_at) VALUES(?,?,?,?,?,?,?)",(code,action,atype,owner,due.isoformat(),status,datetime.now().isoformat(timespec="seconds")))
                        c.commit()
                    st.success("اقدام ثبت شد."); st.rerun()
                else: st.error("شرح اقدام الزامی است.")
    acts=read_table("actions")
    if not acts.empty:
        st.dataframe(acts[["incident_code","action_text","action_type","owner","due_date","status"]],use_container_width=True,hide_index=True)
        csv_download(acts,"safemind_actions.csv","دریافت اقدامات CSV")

elif page == "کتابخانه خطرات":
    section("کتابخانه اولیه خطرات و سناریوهای رویداد","کتابخانه نمونه برای شروع پروژه؛ موارد قابل افزودن و اعتبارسنجی هستند.")
    left,right=st.columns(2)
    with left:
        st.markdown("#### گروه‌های تجهیزات")
        for group,items in EQUIPMENT.items():
            with st.expander(f"{group} · {len(items)} مورد"): st.write("، ".join(items))
    with right:
        st.markdown("#### گروه‌های رویداد")
        for group,items in EVENTS.items():
            with st.expander(f"{group} · {len(items)} مورد"): st.write("، ".join(items))
    with st.expander("عوامل احتمالی و زمینه‌ای"): st.write("، ".join(FACTORS))
    st.markdown('<div class="note">برای پوشش جامع صنعت باید طبقه‌بندی‌ها با دامنه فرایندی سایت، استانداردها، دستورالعمل‌ها و نظر متخصصان توسعه یابند. این فهرست ادعای جامع‌بودن ندارد.</div>',unsafe_allow_html=True)

elif page == "گزارش‌ها و خروجی":
    section("گزارش‌ها و خروجی داده","خروجی‌های CSV برای بازبینی، تحلیل بیشتر و نگهداری سوابق.")
    a,b,c=st.columns(3)
    with a:
        st.metric("گزارش حادثه",len(inc))
        if not inc.empty: csv_download(inc,"safemind_incidents.csv","دانلود حوادث")
    with b:
        st.metric("تجهیز ثبت‌شده",len(eq))
        if not eq.empty: csv_download(eq,"safemind_equipment.csv","دانلود تجهیزات")
    with c:
        st.metric("اقدام ثبت‌شده",len(acts))
        if not acts.empty: csv_download(acts,"safemind_actions.csv","دانلود اقدامات")
    st.markdown('<div class="warning">خروجی PDF و گزارش‌های قالب‌بندی‌شده در فاز بعدی توسعه اضافه می‌شوند. فعلاً خروجی CSV قابل استفاده است.</div>',unsafe_allow_html=True)

elif page == "هوش مصنوعی | نقشه راه":
    section("SafeMind AI — قابلیت‌های هوشمند در فازهای بعد","در نسخه فعلی هیچ مدل هوش مصنوعی متصل نیست؛ این صفحه نقشه توسعه و محدوده قابلیت‌های آینده را شفاف می‌کند.")
    roadmap=[
        ("۱","استخراج اطلاعات از PDF","شناسایی تاریخ، محل، تجهیز، نوع رویداد و پیامد از متن گزارش"),
        ("۲","خلاصه‌سازی و طبقه‌بندی","تبدیل گزارش طولانی به خلاصه ساخت‌یافته و برچسب‌های قابل جست‌وجو"),
        ("۳","جست‌وجوی حوادث مشابه","بازیابی پرونده‌های مشابه از آرشیو داخلی با نمایش دلیل شباهت"),
        ("۴","کمک به علت‌یابی","پیشنهاد فرضیه‌های قابل بررسی، نه اعلام علت قطعی"),
        ("۵","پیشنهاد اقدامات","پیشنهاد اولیه کنترل‌ها همراه با منبع و نیاز به تأیید متخصص")
    ]
    for n,t,d in roadmap:
        st.markdown(f'<div class="card" style="margin-bottom:10px"><span style="color:#087e83;font-weight:800">{n}</span>　<b>{t}</b><div class="small-muted" style="margin-top:5px">{d}</div></div>',unsafe_allow_html=True)
    st.markdown('<div class="warning">خروجی هوش مصنوعی در آینده صرفاً پشتیبان تصمیم خواهد بود؛ تأیید نهایی با متخصص ایمنی/فرایند است و سامانه جایگزین بازرسی میدانی یا استانداردهای مصوب نیست.</div>',unsafe_allow_html=True)

elif page == "درباره پروژه":
    section("درباره SafeMind AI")
    st.write("SafeMind AI یک نمونه اولیه نرم‌افزاری برای ثبت ساخت‌یافته، دسته‌بندی، جست‌وجو و پیگیری حوادث و شبه‌حوادث صنعتی با تمرکز بر صنایع نفت، گاز و پتروشیمی است.")
    st.markdown("#### فناوری‌ها")
    st.write("Python · Streamlit · SQLite · Pandas")
    st.markdown("#### وضعیت فعلی")
    st.write("- پیاده‌سازی: داشبورد، ثبت و آرشیو حوادث، بانک تجهیزات، ارزیابی اولیه ریسک، کاربرگ 5 Why، اقدامات اصلاحی و خروجی CSV.\n- توسعه آتی: تکمیل طبقه‌بندی‌ها، گزارش PDF، مدیریت کاربران، بارگذاری اسناد و قابلیت‌های AI.")
    st.markdown("#### محدودیت و اعتبارسنجی")
    st.write("طبقه‌بندی‌ها و ماتریس ریسک فعلی نمونه اولیه‌اند و برای استفاده عملیاتی باید با استانداردها، رویه‌های سازمان و نظر استاد/متخصص اعتبارسنجی شوند.")
    st.markdown('<div class="note">پیشنهاد برای بررسی دانشگاهی: تأیید دامنه MVP، بازبینی طبقه‌بندی تجهیزات و رویدادها، و تعیین چارچوب معتبر ارزیابی ریسک و تحلیل علل.</div>',unsafe_allow_html=True)

st.divider()
st.caption("SafeMind AI • University MVP • اطلاعات در پایگاه داده محلی SQLite ذخیره می‌شوند.")
