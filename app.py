"""VN30 Liquidity Terminal — read-only SSI snapshot dashboard."""
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
import numpy as np
import pandas as pd
import streamlit as st
import plotly.graph_objects as go
from config.settings import settings
from config.vn30_symbols import get_vn30_symbols
from src.data.database import DEFAULT_DATABASE_PATH
from src.data.repository import get_latest_liquidity_data, get_symbol_history

TZ=ZoneInfo('Asia/Ho_Chi_Minh')
st.set_page_config(page_title='VN30 Liquidity Terminal',layout='wide',page_icon='📊')
st.markdown("""<style>
:root{color-scheme:dark}
.stApp,[data-testid="stAppViewContainer"]{background:radial-gradient(ellipse at 75% 0%,#14253b 0%,#090f1c 48%);color:#e5edf7}
[data-testid="stHeader"]{background:#090f1c;height:2.5rem}
.block-container{max-width:1680px;padding:3.2rem 1.6rem 2rem}
h1,h2,h3,h4{color:#f1f5f9!important;letter-spacing:-.025em} h1{font-size:1.85rem!important} h2{font-size:1.35rem!important} h3{font-size:1.12rem!important}
p,label,[data-testid="stMarkdownContainer"]{color:#dce7f7} [data-testid="stCaptionContainer"] p{color:#9aacc3!important;line-height:1.5}
[data-testid="stVerticalBlock"]{gap:.75rem}
[data-testid="stMetric"]{background:linear-gradient(145deg,#18283d,#111b2b);border:1px solid #293b53;border-radius:12px;padding:16px 18px;min-height:108px;box-shadow:0 5px 16px #0002}
[data-testid="stMetricLabel"] p{color:#a9bbd0!important;font-size:.86rem}
[data-testid="stMetricValue"]{color:#f1f5f9!important;font-size:1.8rem!important;font-weight:750;font-variant-numeric:tabular-nums}
[data-testid="stButton"] button,[data-testid="stDownloadButton"] button{background:#142238;color:#dce7f7;border:1px solid #30445e;border-radius:8px;min-height:2.5rem}
[data-testid="stButton"] button:hover,[data-testid="stDownloadButton"] button:hover{border-color:#38bdf8;color:#38bdf8;background:#1a3048}
.st-key-page [role="radiogroup"]{gap:.45rem;flex-wrap:wrap;padding:.55rem 0 .8rem;border-bottom:1px solid #26364c}
.st-key-page [role="radiogroup"] label{background:#111c2d;border:1px solid #26364c;border-radius:8px;padding:.55rem .85rem;margin:0;font-size:.88rem}
.st-key-page [role="radiogroup"] label:has(input:checked){background:#16364c;border-color:#38bdf8}
.st-key-page [role="radiogroup"] label:has(input:checked) p{color:#7dd3fc!important;font-weight:650}
[data-testid="stVerticalBlockBorderWrapper"],[data-testid="stExpander"] details{border-color:#293b53!important;border-radius:12px;background:#101a2a}
[data-testid="stPlotlyChart"]{border:1px solid #26364c;border-radius:12px;background:#101a2a;overflow:hidden}
[data-testid="stDataFrame"]{border:1px solid #293b53;border-radius:8px;overflow:hidden}
[data-baseweb="select"]>div,[data-baseweb="input"],[data-baseweb="base-input"]{background:#131e30!important;color:#e5edf7!important;border-color:#30445e!important}
[data-baseweb="popover"],[role="listbox"]{background:#131e30;color:#e5edf7}
hr{border-color:#26364c!important} [data-testid="stTabs"] [role="tablist"]{gap:1rem}
@media(max-width:700px){.block-container{padding:3rem .8rem 1rem} .st-key-page [role="radiogroup"] label{padding:.4rem .55rem} }
</style>""",unsafe_allow_html=True)

def prepare(d):
    d=d.copy()
    if d.empty:return d
    d['timestamp']=pd.to_datetime(d.timestamp,utc=True,errors='coerce').dt.tz_convert(TZ)
    d=d[d.timestamp.notna()]
    if 'data_source' in d:d=d[d.data_source.astype(str).str.upper().eq('SSI')]
    if 'snapshot_valid' in d:d=d[pd.to_numeric(d.snapshot_valid,errors='coerce').eq(1)]
    for c in d.columns:
        if c.startswith(('bid','ask')) or c in ('mid_price','relative_spread_bps','total_depth_volume','obi','liquidity_score','liquidity_is_valid','slippage_bps','slippage_fill_ratio'):
            d[c]=pd.to_numeric(d[c],errors='coerce')
    cols=[f'{s}_volume{i}' for s in ('bid','ask') for i in (1,2,3)]
    if all(c in d for c in cols):d['total_depth_volume']=d[cols].sum(axis=1,min_count=6)
    if 'liquidity_score' in d:d['liquidity_score']=d.liquidity_score.where(d.liquidity_is_valid.eq(1)&d.liquidity_score.between(0,100))
    return d.sort_values('timestamp')

@st.cache_data(ttl=15,show_spinner=False,max_entries=4)
def cached_latest(path, symbols):
    # Indexed top-one lookup per symbol, rather than ranking the entire table.
    sql = """SELECT s.symbol,s.timestamp,s.data_source,s.snapshot_valid,s.bid1,s.ask1,
        m.mid_price,m.relative_spread_bps,m.obi,m.total_depth_volume,
        m.liquidity_score,m.liquidity_is_valid,m.slippage_bps,m.slippage_fill_ratio
        FROM market_snapshots s LEFT JOIN liquidity_metrics m ON s.snapshot_id=m.snapshot_id
        WHERE s.snapshot_id=(SELECT snapshot_id FROM market_snapshots
          WHERE symbol=? ORDER BY timestamp DESC,snapshot_id DESC LIMIT 1)"""
    with sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True) as conn:
        frames=[pd.read_sql_query(sql,conn,params=(sym,)) for sym in symbols]
    return prepare(pd.concat(frames,ignore_index=True)) if frames else pd.DataFrame()

@st.cache_data(ttl=30,show_spinner=False,max_entries=32)
def cached_symbol(symbol,path):
    return prepare(get_symbol_history(symbol,limit=10000,database_path=Path(path)))

def display_sample(d,limit=1200):
    if len(d)<=limit:return d
    # Preserve endpoints and gaps; display only, never used for research statistics.
    idx=np.unique(np.r_[np.linspace(0,len(d)-1,limit,dtype=int),np.flatnonzero(d.timestamp.diff().dt.total_seconds().gt(60)),np.maximum(0,np.flatnonzero(d.timestamp.diff().dt.total_seconds().gt(60))-1)])
    return d.iloc[idx]

def fmt(x,n=1):
    return f'{x:,.{n}f}' if pd.notna(x) and np.isfinite(x) else '—'

def layout(fig,height=450):
    fig.update_layout(template='plotly_dark',paper_bgcolor='#101a2a',plot_bgcolor='#101a2a',height=height,margin=dict(l=10,r=15,t=20,b=30),font=dict(color='#dce7f7'),hovermode='closest',uirevision=None)
    fig.update_xaxes(gridcolor='#26364c',showspikes=True)
    fig.update_yaxes(gridcolor='#26364c',side='right')
    return fig

def heatmap(h):
    # Each column is the last observed book in a time bucket; no forward filling.
    h=h.copy(); h['bucket']=h.timestamp.dt.floor('10s')
    h=h.drop_duplicates('bucket',keep='last').tail(900)
    prices=[]; times=[]; volumes=[]; sides=[]
    for r in h.itertuples():
        for s in ('bid','ask'):
            for i in (1,2,3):
                p=getattr(r,f'{s}{i}',np.nan); v=getattr(r,f'{s}_volume{i}',np.nan)
                if np.isfinite(p) and p>0 and np.isfinite(v) and v>=0:
                    prices.append(p);times.append(r.bucket);volumes.append(v);sides.append('Mua' if s=='bid' else 'Bán')
    if not prices:st.info('Chưa có đủ mức giá và khối lượng lịch sử.');return
    q=pd.DataFrame(dict(price=prices,time=times,volume=volumes,side=sides))
    # Scatter cells avoid inventing unobserved price levels or bridging data gaps.
    fig=go.Figure(go.Scattergl(x=q.time.dt.tz_localize(None),y=q.price,mode='markers',marker=dict(symbol='square',size=12,color=np.log1p(q.volume),colorscale=[[0,'#18274b'],[.25,'#254c92'],[.5,'#38bdf8'],[.7,'#00c8b4'],[.87,'#ffe45c'],[1,'#ff633d']],showscale=True,colorbar=dict(title='KL chờ',x=1.15,thickness=12,tickvals=[np.log1p(v) for v in [0,1000,10000,100000,1000000] if v<=q.volume.max()],ticktext=[fmt(v,0) for v in [0,1000,10000,100000,1000000] if v<=q.volume.max()])),customdata=np.column_stack([q.volume,q.side]),hovertemplate='%{x|%H:%M:%S}<br>Giá: %{y}<br>Khối lượng: %{customdata[0]}<br>Phía: %{customdata[1]}<extra></extra>',name='Lệnh chờ'))
    mid=(h.bid1+h.ask1)/2
    # Break line across missing intervals.
    mid=mid.where(h.bucket.diff().dt.total_seconds().le(30)|h.bucket.diff().isna())
    fig.add_trace(go.Scatter(x=h.bucket.dt.tz_localize(None),y=mid,mode='lines+markers',marker=dict(size=2),line=dict(color='#ffffff',width=2.4),name='Giá giữa mua–bán',connectgaps=False))
    fig.update_layout(showlegend=True,legend=dict(orientation='h'),dragmode='pan');fig.update_yaxes(title='Giá (đơn vị SSI lưu)');fig.update_xaxes(title='Giờ Việt Nam')
    layout(fig,560)
    fig.update_layout(template='plotly_dark',paper_bgcolor='#101a2c',plot_bgcolor='#101a2c',font=dict(color='#dce7f7',size=12),margin=dict(l=20,r=125,t=35,b=45),legend=dict(orientation='h',y=1.06),hoverlabel=dict(bgcolor='#17263d',font_color='white'))
    fig.update_xaxes(gridcolor='#24334a',title=None)
    fig.update_yaxes(gridcolor='#24334a',title=None,tickformat=',.0f')
    st.plotly_chart(fig,use_container_width=True,theme=None,config={'scrollZoom':True,'displaylogo':False})
    peak=q.loc[q.volume.idxmax()]
    st.caption(f'Màu sáng = nhiều lệnh chờ (thang log). Ô trống = không quan sát được mức giá đó. Mỗi ô lấy lần ghi nhận cuối trong 10 giây; không cộng dồn lệnh.')
    st.markdown(f'**Vùng thanh khoản nổi bật:** mức giá {fmt(peak.price,2)} ghi nhận {fmt(peak.volume,0)} đơn vị khối lượng chờ {peak.side.lower()} lúc {peak.time:%d/%m %H:%M:%S}. Đây là lượng đặt chờ, có thể bị hủy, không phải hỗ trợ/kháng cự đã xác nhận.')

def series(h,field,title,meaning):
    if field not in h:return
    d=h[['timestamp',field]].dropna().copy()
    if d.empty:return
    y=d[field].where(d.timestamp.diff().dt.total_seconds().le(60)|d.timestamp.diff().isna())
    f=go.Figure(go.Scatter(x=d.timestamp.dt.tz_localize(None),y=y,mode='lines+markers',marker=dict(size=2),line=dict(color='#52b9e9'),connectgaps=False))
    st.markdown('**'+title+'**');st.plotly_chart(layout(f,220),use_container_width=True,theme=None,config={'displaylogo':False})
    st.caption(meaning)
    st.write(f'Mức gần nhất: {fmt(d[field].iloc[-1],2)}; trung vị mẫu: {fmt(d[field].median(),2)}; khoảng quan sát: {fmt(d[field].min(),2)} – {fmt(d[field].max(),2)}.')

def overview(latest, symbols):
    st.title('Tổng quan thị trường VN30')
    now=pd.Timestamp.now(tz=TZ); end=latest.timestamp.max()
    recent=latest.loc[latest.timestamp.ge(end-pd.Timedelta(minutes=2))].copy()
    score=recent.liquidity_score.dropna(); spread=recent.relative_spread_bps.dropna(); obi=recent.obi.dropna()
    status='Dữ liệu lịch sử' if (now-end).total_seconds()>120 else 'Dữ liệu gần nhất'
    st.caption(f'SSI  ·  {end:%d/%m/%Y %H:%M:%S}  ·  {status}  ·  Bản ghi gần nhất từng mã trong 2 phút')
    med=score.median(); sp=spread.median(); ob=obi.median()
    group=lambda v: 'Cao' if v>=70 else 'Trung bình' if v>=40 else 'Thấp'
    a,b,c,d=st.columns(4)
    a.metric('Điểm thanh khoản',fmt(med),help='Trung vị điểm thanh khoản hợp lệ, thang 0–100; mô hình đang vận hành, đã đánh giá sơ bộ.'); a.caption(group(med)+' · Thang 100 điểm' if len(score) else 'Thiếu dữ liệu')
    b.metric('Chênh lệch mua – bán',fmt(sp/100,2)+'%' if len(spread) else '—',help='Trung vị chênh lệch giá mua và bán tốt nhất, tính theo giá giữa.'); b.caption(fmt(sp,2)+' bps · '+str(len(spread))+' mã hợp lệ')
    c.metric('Cân bằng sổ lệnh',fmt(ob,2),help='Trung vị chỉ số cân bằng sổ lệnh; âm nghiêng bán, dương nghiêng mua. Không phải giao dịch đã khớp.'); c.caption(('Nghiêng về bán' if ob<0 else 'Nghiêng về mua' if ob>0 else 'Cân bằng') if len(obi) else 'Thiếu dữ liệu')
    d.metric('Độ phủ dữ liệu',f'{len(recent)}/{len(symbols)}',help='Số mã có bản ghi trong cửa sổ 2 phút.'); d.caption(f'{len(score)} mã có điểm hợp lệ')
    st.markdown('### Nhịp thanh khoản thị trường')
    if len(score):
        high=int(score.ge(70).sum()); low=int(score.lt(40).sum()); middle=len(score)-high-low
        top=', '.join(score.nlargest(3).index); bottom=', '.join(score.nsmallest(2).index)
        note=f'Thanh khoản ở mức {group(med).lower()} theo mô hình, với {middle/len(score):.0%} cổ phiếu thuộc nhóm trung bình. {top} dẫn đầu về điểm thanh khoản; {bottom} có điểm thấp nhất.'
        if len(obi): note+=f' Lệnh chờ nghiêng về bán tại {obi.lt(0).sum()}/{len(obi)} mã và nghiêng về mua tại {obi.gt(0).sum()}/{len(obi)} mã.'
        with st.container(border=True):
            st.write(note)
        f=go.Figure()
        for label,n,color in [('Thanh khoản cao',high,GREEN),('Trung bình',middle,'#eab54a'),('Thanh khoản thấp',low,RED)]:
            f.add_trace(go.Bar(y=[''],x=[n],orientation='h',name=label,marker_color=color,text=[f'{n} mã' if n else ''],textposition='inside',hovertemplate=label+': %{x} mã<extra></extra>'))
        f.update_layout(barmode='stack',legend=dict(orientation='h',y=-.2)); f.update_xaxes(visible=False); f.update_yaxes(visible=False); chart(f,140)
    if len(spread): st.caption(f'Ước tính chênh lệch mua – bán: {fmt(100_000_000*sp/10000,0)} đồng trên 100 triệu đồng giá trị giao dịch, giả định đủ độ sâu và giá không đổi; chưa gồm phí và trượt giá.')
    left,right=st.columns([2,1])
    with left:
        st.markdown('### Bản đồ thanh khoản VN30')
        vals=recent.liquidity_score.reindex(symbols).to_numpy(dtype=float)
        labels=np.array(symbols,dtype=object); pad=(-len(labels))%5
        z=np.pad(vals,(0,pad),constant_values=np.nan).reshape(-1,5); labels=np.pad(labels,(0,pad),constant_values='').reshape(-1,5)
        f=go.Figure(go.Heatmap(z=z,zmin=0,zmax=100,colorscale=[[0,'#b42345'],[.4,'#b45335'],[.7,'#177b83'],[1,'#08764e']],xgap=4,ygap=4,customdata=labels,hovertemplate='%{customdata}: %{z:.1f}<extra></extra>',colorbar=dict(title='Điểm')))
        for i in range(z.shape[0]):
            for j in range(5):
                if labels[i,j]:f.add_annotation(x=j,y=i,text=f'{labels[i,j]}<br>{fmt(z[i,j])}',showarrow=False,font=dict(color='white' if np.isfinite(z[i,j]) else '#64748b',size=15))
        f.update_xaxes(visible=False);f.update_yaxes(visible=False,autorange='reversed');st.plotly_chart(layout(f,440),use_container_width=True,theme=None,config={'displaylogo':False})
        st.caption('Xanh: điểm cao hơn; đỏ: cần thận trọng hơn. Màu không thể hiện giá tăng giảm. Ô trống: thiếu dữ liệu phù hợp.')
    with right:
        st.markdown('### Cổ phiếu nổi bật')
        if len(score):
            st.caption('Thanh khoản dẫn đầu')
            for sym,v in score.nlargest(5).items():
                def open_symbol(sym=sym):
                    st.session_state['symbol']=sym;st.session_state['active_symbol']=sym;st.session_state['page']='Phân tích cổ phiếu'
                st.button(f'{sym}   ·   {fmt(v)} / 100',key=f'open_{sym}',use_container_width=True,on_click=open_symbol)
            st.caption('Điểm thanh khoản thấp')
            for sym,v in score.nsmallest(5).items():
                st.button(f'{sym} · {fmt(v)} điểm',key=f'low_{sym}',use_container_width=True,on_click=open_symbol,args=(sym,))
    market_charts(latest,symbols)
    if st.checkbox('So sánh lịch sử 5 phiên',key='overview_compare'):
        try:
            path=str(DEFAULT_DATABASE_PATH)
            dates=overview_days(path,end.date(),tuple(symbols))
            z=pd.concat([overview_day(path,tuple(symbols),day) for day in dates+[end.date()]],ignore_index=True)
            minute=end.hour*60+end.minute; bucket=minute//5*5-5
            days=sorted(x for x in z.day.unique() if x<end.date())[-5:] if not z.empty else []
            if not days or bucket not in list(range(540,690,5))+list(range(780,885,5)):
                st.info('Chưa có khung 5 phút hoàn tất phù hợp để so sánh.')
            else:
                st.caption(f'Khung 5 phút bắt đầu lúc {bucket//60:02}:{bucket%60:02} · Các ngày dùng để so sánh: '+', '.join(map(str,days)))
                h=z[z.day.isin(days)&z.bucket.eq(bucket)]; cur=z[z.day.eq(end.date())&z.bucket.eq(bucket)].set_index('symbol'); rows=[]; changes={}
                for field,label in {'liquidity_score':'Điểm thanh khoản','relative_spread_bps':'Chênh lệch giá (%)','total_depth_volume':'Độ sâu sổ lệnh (KL)','obi':'Cân bằng sổ lệnh','slippage_bps':'Chi phí trượt giá mô phỏng (%)'}.items():
                    ref=h.groupby('symbol')[field].agg(['median','count']); pair=cur[[field]].join(ref).dropna(); pair=pair[pair['count'].ge(3)]
                    if len(pair)<20: rows.append([label,'—','—','—',len(pair),'Chưa đủ dữ liệu']); continue
                    v=pair[field].median(); r=pair['median'].median()
                    if field in ('relative_spread_bps','slippage_bps'): v/=100; r/=100
                    delta=v-r
                    changes[field]=(v,r)
                    meaning='Cao hơn' if delta>0 else 'Thấp hơn' if delta<0 else 'Không đổi'
                    if delta and field in ('liquidity_score','relative_spread_bps','total_depth_volume','slippage_bps'):
                        favorable=(delta>0)==(field in ('liquidity_score','total_depth_volume'))
                        meaning='Thuận lợi hơn' if favorable else 'Kém thuận lợi hơn'
                    precision=4 if field=='slippage_bps' else 2
                    rows.append([label,fmt(v,precision),fmt(r,precision),f'{delta:+.{precision}f}',len(pair),meaning])
                st.markdown('**Nhận định so với lịch sử**')
                parts=[]
                for field,label in [('relative_spread_bps','Chênh lệch mua – bán'),('total_depth_volume','Độ sâu sổ lệnh')]:
                    if field in changes:
                        v,r=changes[field]
                        if r>0: parts.append(f'{label} {"tăng" if v>r else "giảm" if v<r else "không đổi"} {abs(v/r-1):.1%}')
                if parts: st.write('; '.join(parts)+'.')
                if all(k in changes for k in ('relative_spread_bps','total_depth_volume')):
                    sv,sr=changes['relative_spread_bps']; dv,dr=changes['total_depth_volume']
                    if sv>sr and dv<dr: st.write('Chênh lệch giá mở rộng đồng thời lượng lệnh chờ giảm: điều kiện thực hiện lệnh lớn có thể kém thuận lợi hơn.')
                    elif sv<sr and dv>dr: st.write('Chênh lệch giá thu hẹp đồng thời lượng lệnh chờ tăng: điều kiện thực hiện lệnh có thể thuận lợi hơn.')
                st.caption('Các số liệu dưới đây là tổng hợp khung 5 phút hoàn tất, khác với bản ghi gần nhất ở đầu trang.')
                st.dataframe(pd.DataFrame(rows,columns=['Chỉ tiêu','Phiên này','Các phiên trước','Chênh lệch','Số mã so sánh','Nhận xét']),hide_index=True,use_container_width=True)
                st.caption('So sánh cùng tập mã; tối thiểu 3 ngày hợp lệ mỗi mã và 20 mã mỗi chỉ tiêu. Chênh lệch giá nhỏ hơn và lượng chờ lớn hơn thường thuận lợi hơn nếu các yếu tố khác không đổi. Cân bằng sổ lệnh không dự báo giá. Chi phí trượt giá chỉ xét mẫu mô phỏng thực hiện hết lệnh.')
        except Exception as e: st.info(f'Chưa thể tính tham chiếu lịch sử: {e}')
    st.divider()
    st.markdown('#### Nguồn dữ liệu và phạm vi phân tích')
    st.caption('SSI · Nhóm VN30 theo danh sách cấu hình · 3 mức giá mua và bán tốt nhất mỗi bên · Lịch sử tổng hợp theo khung 5 phút.')
    st.caption('Phân tích dựa trên lệnh chờ, không phản ánh giao dịch đã khớp. Điểm thanh khoản là mô hình thử nghiệm, không phải khuyến nghị đầu tư.')
    def open_method():
        st.session_state['page']='Phương pháp & dữ liệu'
    st.button('Xem phương pháp tính toán',on_click=open_method,key='open_method')

def main():
    top, refresh = st.columns([8,1])
    top.markdown('<div style="font-size:24px;letter-spacing:.025em;font-weight:800;color:#f1f5f9">VN30 <span style="color:#38bdf8">LIQUIDITY</span> <span style="font-size:12px;color:#9aacc3"> RADAR / SSI</span></div>',unsafe_allow_html=True)
    if refresh.button('↻ Cập nhật',use_container_width=True):
        cached_latest.clear();cached_symbol.clear();history_all.clear();research_summary.clear();overview_day.clear();overview_days.clear()
    if settings.app.offline_mode:
        st.info(
            "OFFLINE | Historical SSI snapshots | "
            "No live API connection"
        )
    elif settings.app.demo_mode:
        st.error(
            "DEMO_MODE is enabled. "
            "Use run_dashboard.bat for offline access."
        )
        return
    if not Path(DEFAULT_DATABASE_PATH).is_file():
        st.error(f'Không tìm thấy SQLite: {DEFAULT_DATABASE_PATH}');return
    symbols=list(get_vn30_symbols())
    try:
        latest=cached_latest(str(DEFAULT_DATABASE_PATH),tuple(symbols))
    except Exception as e:
        st.error(f'Lỗi đọc SQLite: {e}');return
    if latest.empty:st.warning('Chưa có snapshot SSI hợp lệ.');return
    latest=latest.drop_duplicates('symbol',keep='last').set_index('symbol').reindex(symbols)
    if latest.timestamp.notna().sum()==0:st.warning('Chưa có dữ liệu hợp lệ cho nhóm VN30.');return
    page=st.radio('Điều hướng',['Tổng quan thị trường','Phân tích cổ phiếu','Xu hướng thanh khoản','Hiểu điểm thanh khoản','Phương pháp & dữ liệu'],horizontal=True,key='page',label_visibility='collapsed')
    if page=='Tổng quan thị trường':
        overview(latest,symbols);return
    if page=='Xu hướng thanh khoản': research(symbols);return
    if page=='Phương pháp & dữ liệu': methodology();return
    if page=='Hiểu điểm thanh khoản': investor_guide();return
    st.title('Phân tích cổ phiếu')
    st.caption('Đánh giá sổ lệnh, thanh khoản và chi phí dự kiến trước khi đặt lệnh.')
    left,right=st.columns([3.2,1.15],gap='medium')
    with right:
        st.markdown('**Danh sách theo dõi · VN30**')
        symbol=st.selectbox('Tìm mã',symbols,key='symbol')
        watch=latest.reset_index().rename(columns={'index':'symbol'})
        watch['mid']=(watch.bid1+watch.ask1)/2
        event=st.dataframe(watch[['symbol','mid','liquidity_score']].rename(columns={'symbol':'Mã','mid':'Giá giữa','liquidity_score':'Điểm'}),hide_index=True,use_container_width=True,height=300,on_select='rerun',selection_mode='single-row',key='watch',column_config={'Giá giữa':st.column_config.NumberColumn(format='%.2f'),'Điểm':st.column_config.NumberColumn(format='%.1f')})
        if event.selection.rows:
            selected=symbols[event.selection.rows[0]]
            if st.session_state.get('last_watch')!=selected:
                st.session_state.last_watch=selected
                symbol=selected
            elif st.session_state.get('last_picker')==symbol:
                symbol=st.session_state.get('active_symbol',symbol)
        st.session_state.last_picker=st.session_state.symbol
        st.session_state.active_symbol=symbol
        st.divider()
        x=latest.loc[symbol]
        st.markdown(f'### {symbol} · HOSE')
        st.metric('Giá giữa mua–bán',fmt((x.bid1+x.ask1)/2,2))
        st.caption('Đơn vị giá SSI lưu · Không phải giá khớp')
        st.caption(f'Ghi nhận: {x.timestamp:%d/%m %H:%M:%S} · '+('Dữ liệu lịch sử' if (pd.Timestamp.now(tz=TZ)-x.timestamp).total_seconds()>120 else 'Dữ liệu gần nhất') if pd.notna(x.timestamp) else 'Chưa có dữ liệu')
        score=x.get('liquidity_score',np.nan)
        st.metric('Điểm thanh khoản',fmt(score))
        if pd.notna(score): st.progress(float(score)/100)
        st.caption(('Thanh khoản cao' if score>=70 else 'Thanh khoản trung bình' if score>=40 else 'Thanh khoản thấp') if pd.notna(score) else 'Chưa có điểm hợp lệ')
        st.write(f"Chênh lệch mua – bán: {fmt(x.get('relative_spread_bps',np.nan),2)} bps  ·  Cân bằng sổ lệnh: {fmt(x.get('obi',np.nan),2)}")
    with left:
        a,b=st.columns([2,1]);a.markdown(f'### {symbol} / HOSE')
        mode=b.selectbox('Biểu đồ',['Độ sâu sổ lệnh','Điểm thanh khoản','Giá giữa','Chênh lệch mua – bán','Độ sâu sổ lệnh (khối lượng)','Cân bằng sổ lệnh','Nhiệt thanh khoản'],label_visibility='collapsed')
        window=st.radio('Khoảng thời gian',['15 phút','30 phút','1 giờ','Phiên gần nhất','Toàn bộ mẫu'],index=3,horizontal=True,label_visibility='collapsed')
        try:h=cached_symbol(symbol,str(DEFAULT_DATABASE_PATH))
        except Exception as e:st.error(f'Lỗi lịch sử: {e}');return
        if h.empty:st.info('Chưa có lịch sử SSI cho mã này.');return
        end=h.timestamp.max();age=max(0,(datetime.now(TZ)-end.to_pydatetime()).total_seconds()/60)
        st.caption(f'SSI · {end:%d/%m/%Y %H:%M:%S} · '+(f'Dữ liệu cũ {age:.0f} phút' if age>2 else 'Snapshot gần đây'))
        if window=='Phiên gần nhất':h=h[h.timestamp.dt.date==end.date()]
        elif window!='Toàn bộ mẫu':h=h[h.timestamp>=end-pd.Timedelta(minutes={'15 phút':15,'30 phút':30,'1 giờ':60}[window])]
        if mode=='Độ sâu sổ lệnh': depth_chart(h.iloc[-1])
        elif mode=='Nhiệt thanh khoản':heatmap(h)
        else:
            field={'Giá giữa':'mid_price','Chênh lệch mua – bán':'relative_spread_bps','Độ sâu sổ lệnh (khối lượng)':'total_depth_volume','Cân bằng sổ lệnh':'obi','Điểm thanh khoản':'liquidity_score'}[mode]
            if field=='mid_price':h=h.assign(mid_price=(h.bid1+h.ask1)/2)
            if field in h:
                d=h[['timestamp',field]].dropna().copy(); d['plot_y']=d[field].where(d.timestamp.diff().dt.total_seconds().le(60)|d.timestamp.diff().isna()); d=display_sample(d); y=d.plot_y
                f=go.Figure(go.Scattergl(x=d.timestamp.dt.tz_localize(None),y=y,mode='lines',line=dict(color='#38bdf8',width=2),connectgaps=False));st.plotly_chart(layout(f,490),use_container_width=True,theme=None,config={'scrollZoom':True,'displaylogo':False})
        st.caption('Lịch sử tối đa 10.000 snapshot; khoảng thời gian tính từ bản ghi cuối, không phải đồng hồ hiện tại.')
        execution(h.iloc[-1],symbol)
        with st.expander('Nhận định và phương pháp'):
            st.write('Màu nhiệt biểu thị lượng đặt chờ ở ba mức mỗi bên. Lệnh có thể bị hủy. Không suy ra hướng giá hay khối lượng đã khớp. Điểm thanh khoản đã được đánh giá sơ bộ; chưa xác nhận khả năng dự báo độc lập.')
    with right:
        st.markdown('**Sổ lệnh gần nhất**')
        x=h.iloc[-1]
        book=pd.DataFrame([{'Phía':'Bán' if s=='ask' else 'Mua','Giá':x.get(f'{s}{i}'),'KL chờ':x.get(f'{s}_volume{i}')} for s,levels in [('ask',[3,2,1]),('bid',[1,2,3])] for i in levels]);st.dataframe(book,hide_index=True,use_container_width=True)
    if st.checkbox('Hiện bản đồ thanh khoản VN30',value=False):
        vals=latest.liquidity_score.to_numpy(dtype=float); labels=np.array(symbols,dtype=object); pad=(-len(labels))%5
        z=np.pad(vals,(0,pad),constant_values=np.nan).reshape(-1,5); labels=np.pad(labels,(0,pad),constant_values='').reshape(-1,5)
        f=go.Figure(go.Heatmap(z=z,zmin=0,zmax=100,colorscale='RdYlGn',customdata=labels,hovertemplate='%{customdata}: %{z:.1f}<extra></extra>'))
        for i in range(z.shape[0]):
            for j in range(5):
                if labels[i,j]:f.add_annotation(x=j,y=i,text=f'{labels[i,j]}<br>{fmt(z[i,j])}',showarrow=False)
        f.update_xaxes(visible=False);f.update_yaxes(visible=False,autorange='reversed');st.plotly_chart(layout(f,360),use_container_width=True)
        st.caption('Màu là điểm thanh khoản, không phải biến động giá.')



# Research layer: read-only, separate from the production score.
import sqlite3
FIELDS={'liquidity_score':'Điểm thanh khoản','relative_spread_bps':'Chênh lệch mua – bán (bps)','total_depth_volume':'Độ sâu sổ lệnh (KL chờ)','obi':'Cân bằng sổ lệnh','slippage_bps':'Chi phí trượt giá (bps)'}
GREEN='#2dd4bf'; RED='#fb7185'; BLUE='#38bdf8'

def chart(f,h=330):
    st.plotly_chart(layout(f,h),use_container_width=True,theme=None,config={'displaylogo':False,'scrollZoom':True})

@st.cache_data(ttl=120,show_spinner=False,max_entries=2)
def history_all(path):
    # Read all observed sessions; no arbitrary per-symbol row limit.
    with sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True) as conn:
        d=pd.read_sql_query('''SELECT s.symbol,s.timestamp,s.data_source,s.snapshot_valid,
        s.bid1,s.bid2,s.bid3,s.ask1,s.ask2,s.ask3,
        s.bid_volume1,s.bid_volume2,s.bid_volume3,s.ask_volume1,s.ask_volume2,s.ask_volume3,
        m.relative_spread_bps,m.obi,m.liquidity_score,m.liquidity_is_valid,m.slippage_bps,m.slippage_fill_ratio
        FROM market_snapshots s LEFT JOIN liquidity_metrics m ON s.snapshot_id=m.snapshot_id
        WHERE UPPER(s.data_source)='SSI' AND s.snapshot_valid=1''',conn)
    d=prepare(d)
    if d.empty:return d
    d['slippage_bps']=d.slippage_bps.where(d.slippage_fill_ratio.ge(.999999))
    d['day']=d.timestamp.dt.date
    d['minute']=d.timestamp.dt.hour*60+d.timestamp.dt.minute
    d=d[d.timestamp.dt.dayofweek.lt(5)&(d.minute.between(540,689)|d.minute.between(780,884))].copy()
    d['bucket']=d.minute//5*5
    return d

def load_history(symbols):
    try:
        d=history_all(str(DEFAULT_DATABASE_PATH))
        return d[d.symbol.isin(symbols)] if not d.empty else d
    except Exception as e:
        st.error(f'Không đọc được lịch sử nghiên cứu: {e}');return pd.DataFrame()

def daily_buckets(d):
    return d.groupby(['day','symbol','bucket'],as_index=False)[list(FIELDS)].median()

@st.cache_data(ttl=120,show_spinner=False,max_entries=4)
def research_summary(path,symbols):
    d=history_all(path)
    if d.empty:return pd.DataFrame(),pd.DataFrame()
    d=d[d.symbol.isin(symbols)]
    z=daily_buckets(d)
    last=d.drop_duplicates(['day','symbol','bucket'],keep='last')
    return z,last


@st.cache_data(ttl=120,show_spinner=False,max_entries=8)
def overview_days(path, target, symbols):
    # Walk backwards using timestamp index; skip dates without eligible observations.
    from datetime import timedelta
    result=[]; before=pd.Timestamp(target,tz=TZ)
    placeholders=','.join('?' for _ in symbols)
    with sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True) as conn:
        while len(result)<5:
            row=conn.execute(f"SELECT timestamp FROM market_snapshots WHERE timestamp < ? AND UPPER(data_source)='SSI' AND snapshot_valid=1 AND symbol IN ({placeholders}) ORDER BY timestamp DESC LIMIT 1",(before.tz_convert('UTC').isoformat(),*symbols)).fetchone()
            if not row: break
            day=pd.Timestamp(row[0]).tz_convert(TZ).date()
            if day>=before.date(): break
            before=pd.Timestamp(day,tz=TZ)
            if day.weekday()<5 and not overview_day(path,symbols,day).empty: result.append(day)
    return sorted(result)

@st.cache_data(ttl=120,show_spinner=False,max_entries=16)
def overview_day(path,symbols,day):
    # Only one local session; retain exact medians of observed snapshots.
    start=pd.Timestamp(day,tz=TZ); stop=start+pd.Timedelta(days=1)
    placeholders=','.join('?' for _ in symbols)
    sql=f"""SELECT s.symbol,s.timestamp,s.data_source,s.snapshot_valid,
        s.bid_volume1,s.bid_volume2,s.bid_volume3,s.ask_volume1,s.ask_volume2,s.ask_volume3,
        m.relative_spread_bps,m.obi,m.liquidity_score,m.liquidity_is_valid,m.slippage_bps,m.slippage_fill_ratio
        FROM market_snapshots s LEFT JOIN liquidity_metrics m ON s.snapshot_id=m.snapshot_id
        WHERE s.timestamp>=? AND s.timestamp<? AND UPPER(s.data_source)='SSI'
        AND s.snapshot_valid=1 AND s.symbol IN ({placeholders})"""
    with sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True) as conn:
        d=pd.read_sql_query(sql,conn,params=(start.tz_convert('UTC').isoformat(),stop.tz_convert('UTC').isoformat(),*symbols))
    d=prepare(d)
    if d.empty:return pd.DataFrame(columns=['day','symbol','bucket',*FIELDS])
    d['slippage_bps']=d.slippage_bps.where(d.slippage_fill_ratio.ge(.999999))
    d['day']=d.timestamp.dt.date
    d['minute']=d.timestamp.dt.hour*60+d.timestamp.dt.minute
    d=d[d.timestamp.dt.dayofweek.lt(5)&(d.minute.between(540,689)|d.minute.between(780,884))].copy()
    d['bucket']=d.minute//5*5
    return daily_buckets(d)

def market_charts(latest,symbols):
    end=latest.timestamp.max(); q=latest.loc[latest.timestamp.ge(end-pd.Timedelta(minutes=2)),'liquidity_score'].dropna()
    a,b=st.columns([2,1])
    with a:
        st.subheader('Xếp hạng thanh khoản')
        v=q.sort_values(); chart(go.Figure(go.Bar(x=v.values,y=v.index,orientation='h',marker_color=[GREEN if x>=70 else '#eab54a' if x>=40 else RED for x in v],text=[fmt(x) for x in v],textposition='outside',cliponaxis=False)),max(320,19*len(v)))
        if len(v): st.write(f'**Chênh lệch xếp hạng:** {v.idxmax()} đứng đầu ({fmt(v.max())} điểm), {v.idxmin()} đứng cuối ({fmt(v.min())} điểm). Hai mã cách nhau {fmt(v.max()-v.min())} điểm về thanh khoản, không phải về lợi nhuận.')
    with b:
        st.subheader('Phân bổ thanh khoản')
        if len(q):chart(go.Figure(go.Pie(labels=['Thanh khoản cao','Trung bình','Thanh khoản thấp'],values=[q.ge(70).sum(),q.between(40,70,inclusive='left').sum(),q.lt(40).sum()],hole=.65,marker_colors=[GREEN,'#eab54a',RED])))
        if len(q): st.write(f'{q.lt(40).sum()}/{len(q)} mã cần kiểm tra kỹ trước khi đặt lệnh lớn; {q.ge(70).sum()}/{len(q)} mã có điểm tương đối cao.')
        st.caption('Các nhóm dựa trên điểm thử nghiệm, không phải khuyến nghị mua bán.')
    try:z=overview_day(str(DEFAULT_DATABASE_PATH),tuple(symbols),end.date())
    except Exception as e:st.error(f'Không đọc được lịch sử: {e}');return
    if z.empty:
        st.info('Chưa có dữ liệu trong khung giờ nghiên cứu của phiên này.');return
    day=end.date()
    g=z.groupby('bucket').liquidity_score.agg(['median','count']); g['median']=g['median'].where(g['count'].ge(20))
    st.subheader('Diễn biến thanh khoản trong phiên · '+str(day))
    ix=list(range(540,690,5))+list(range(780,885,5));g=g.reindex(ix)
    f=go.Figure(go.Scatter(x=[f'{i//60:02}:{i%60:02}' for i in ix],y=g['median'],customdata=g['count'],hovertemplate='%{x}: %{y:.1f}<br>Số mã: %{customdata}<extra></extra>',line=dict(color=BLUE,width=3),fill='tozeroy',fillcolor='rgba(41,98,255,.09)',connectgaps=False));f.update_yaxes(range=[0,100]);f.update_xaxes(nticks=12);chart(f)
    st.caption('Mỗi điểm thể hiện mức thanh khoản điển hình trong 5 phút, khi có ít nhất 20 mã đủ dữ liệu. Không phải điểm số chỉ số VN30.')
    valid=g['median'].dropna()
    if len(valid)>1:st.write(f'So với khung giờ đầu có đủ dữ liệu, điểm thanh khoản ở khung giờ cuối {"tăng" if valid.iloc[-1]>valid.iloc[0] else "giảm" if valid.iloc[-1]<valid.iloc[0] else "không đổi, chênh"} {abs(valid.iloc[-1]-valid.iloc[0]):.1f} điểm.')

def book_levels(x,side):
    levels=[]
    for i in (1,2,3):
        p=x.get(f'{side}{i}',np.nan);v=x.get(f'{side}_volume{i}',np.nan)
        if pd.notna(p) and pd.notna(v) and p>0 and v>0:levels.append((float(p),float(v)))
    return sorted(levels,reverse=side=='bid')

def depth_chart(x):
    f=go.Figure()
    for side,color,label in [('bid',GREEN,'Mua'),('ask',RED,'Bán')]:
        levels=book_levels(x,side)
        if not levels:continue
        p,v=zip(*levels); cum=np.cumsum(v)
        f.add_trace(go.Scatter(x=p,y=cum,line=dict(color=color,width=3,shape='hv'),mode='lines+markers',fill='tozeroy',name=label))
    f.update_yaxes(title='KL chờ tích lũy');f.update_xaxes(title='Giá SSI lưu');chart(f,450)
    b=sum(v for _,v in book_levels(x,'bid'));a=sum(v for _,v in book_levels(x,'ask'))
    if a+b>0:
        st.write(f'Lệnh chờ mua chiếm {b/(a+b):.1%}, bán chiếm {a/(a+b):.1%} trong các mức quan sát.')
        chart(go.Figure(go.Bar(x=[b,a],y=['Mua','Bán'],orientation='h',marker_color=[GREEN,RED])),180)
    st.caption('Chỉ ba mức giá mỗi bên; không phải khối lượng đã khớp.')

def simulate(x,side,size):
    left=float(size);cost=0.;filled=0.
    for p,v in book_levels(x,'ask' if side=='Mua' else 'bid'):
        n=min(left,v);cost+=p*n;filled+=n;left-=n
        if left<=0:break
    avg=cost/filled if filled else np.nan
    mid=(x.get('bid1',np.nan)+x.get('ask1',np.nan))/2
    slip=(avg/mid-1)*10000*(1 if side=='Mua' else -1) if filled and pd.notna(mid) and mid>0 else np.nan
    return filled/size,avg,slip

@getattr(st,"fragment",lambda f:f)
def execution(x,symbol):
    st.subheader('Mô phỏng thực hiện lệnh')
    a,b=st.columns(2);side=a.radio('Chiều lệnh',['Mua','Bán'],horizontal=True,key='exec_side');size=b.number_input('Khối lượng (đơn vị SSI lưu)',min_value=1,value=10000,step=1000,key='exec_size')
    fill,avg,slip=simulate(x,side,size);a,b,c=st.columns(3);a.metric('Tỷ lệ có thể khớp',f'{fill:.1%}');b.metric('Giá bình quân phần khớp',fmt(avg,2));c.metric('Chi phí so với giá giữa (bps)',fmt(slip,2))
    if fill<1:st.warning('Không đủ độ sâu quan sát để khớp toàn bộ lệnh; chi phí chỉ tính phần có thể khớp.')
    st.caption(f'{symbol} · Giả định sổ lệnh đứng yên, không phí, không độ trễ, không dự báo khớp thực tế.')

def research(symbols):
    st.title('Xu hướng thanh khoản')
    st.caption('Theo dõi sự cải thiện hoặc suy yếu so với tối đa 5 phiên trước, cùng cổ phiếu và khung giờ.')
    try:z,d=research_summary(str(DEFAULT_DATABASE_PATH),tuple(symbols))
    except Exception as e:st.error(f'Không đọc được lịch sử: {e}');return
    if z.empty:st.info('Chưa có dữ liệu nghiên cứu.');return
    days=sorted(z.day.unique()); a,b,c=st.columns(3)
    target=a.selectbox('Phiên phân tích',days,index=len(days)-1)
    sym=b.selectbox('Cổ phiếu',symbols)
    names={**FIELDS,'relative_spread_bps':'Chênh lệch mua – bán (%)','slippage_bps':'Trượt giá so với giá tốt nhất (%)'}
    field=c.selectbox('Chỉ tiêu',list(FIELDS),format_func=names.get)
    base=[x for x in days if x<target][-5:]
    hist=z[z.day.isin(base)];cur=z[z.day.eq(target)]
    if not base:st.info('Chưa có phiên tham chiếu trước ngày chọn.');return
    hh=hist[hist.symbol.eq(sym)];cc=cur[cur.symbol.eq(sym)]
    stats=hh.groupby('bucket')[field].agg(['median','min','max','count']);g=cc.set_index('bucket')[[field]].join(stats).sort_index()
    valid=g.index[g[field].notna()].tolist()
    if not valid:st.info('Không có chỉ tiêu hợp lệ trong phiên đánh giá.');return
    clock=lambda i:f'{i//60:02}:{i%60:02}'
    t=st.select_slider('Khung 5 phút bắt đầu lúc',options=valid,value=valid[-1],format_func=clock,key=f'research_time_{target}_{sym}_{field}')
    st.caption(f'Khung quan sát {clock(t)}–{clock(t+5)} · {len(base)} phiên có dữ liệu trước đó')
    g=g.loc[:t].copy();g.loc[g['count'].lt(3)|g['count'].isna(),['median','min','max']]=np.nan
    scale=.01 if field in ('relative_spread_bps','slippage_bps') else 1
    unit='%' if scale==.01 else ' điểm' if field=='liquidity_score' else ''
    row=g.loc[t];v=row[field];ref=row['median'];delta=v-ref
    def show(x):return fmt(x*scale,4 if scale==.01 else 2)+unit if pd.notna(x) else '—'
    a,b,c,e=st.columns(4);a.metric(names[field],show(v));b.metric('Mức tham chiếu',show(ref));c.metric('Chênh lệch',fmt(delta*scale,4 if scale==.01 else 2)+(' đpt' if scale==.01 else unit) if pd.notna(delta) else '—');e.metric('Phiên hợp lệ',f'{int(row["count"]) if pd.notna(row["count"]) else 0}/{len(base)}')
    ix=[i for i in list(range(540,690,5))+list(range(780,885,5)) if i<=t];g=g.reindex(ix);labels=list(map(clock,ix))
    st.subheader(f'Diễn biến {sym} · {names[field]}')
    f=go.Figure()
    for k,opts in [('min',dict(line=dict(width=0),showlegend=False)),('max',dict(fill='tonexty',fillcolor='rgba(41,98,255,.13)',line=dict(width=0),name='Biên độ lịch sử')),('median',dict(line=dict(color='#8295ad',dash='dash'),name='Mức tham chiếu')),(field,dict(line=dict(color=BLUE,width=3),name='Phiên phân tích'))]:
        f.add_trace(go.Scatter(x=labels,y=g[k]*scale,mode='lines',connectgaps=False,**opts))
    f.update_xaxes(nticks=12);f.update_yaxes(title=names[field]);chart(f,390)
    if pd.notna(ref):
        outside=v>row['max'] or v<row['min'];direction='cao hơn' if delta>0 else 'thấp hơn' if delta<0 else 'bằng'
        meaning={'liquidity_score':'Điều kiện thanh khoản theo mô hình','relative_spread_bps':'Chi phí chênh lệch giá','total_depth_volume':'Khả năng hấp thụ lệnh trong độ sâu quan sát','slippage_bps':'Chi phí vượt mức giá tốt nhất'}.get(field)
        st.markdown(f'**Nhận định:** {sym} có {names[field].lower()} {direction} mức tham chiếu ({show(v)} so với {show(ref)}). '+('Vượt ra ngoài biên độ lịch sử quan sát. ' if outside else 'Nằm trong biên độ lịch sử quan sát. ')+ (f'{meaning} có dấu hiệu {"cải thiện" if (delta>0)==(field in ("liquidity_score","total_depth_volume")) else "suy yếu"}.' if meaning and delta!=0 else 'Không suy luận hướng giá từ chỉ tiêu này.' if field=='obi' else ''))
    else:st.info('Cần ít nhất 3 phiên hợp lệ cùng khung giờ để so sánh.')
    st.caption('Biên độ lịch sử là khoảng thấp nhất – cao nhất quan sát được, không phải kiểm định thống kê. Chỉ sử dụng khung đã kết thúc.')
    st.subheader('Biến động thanh khoản nổi bật')
    alerts=[]
    for metric,direction in [('relative_spread_bps',1),('total_depth_volume',-1),('slippage_bps',1),('liquidity_score',-1)]:
        a=hist[hist.bucket.eq(t)].groupby('symbol')[metric].agg(['min','max','median','count']);b=cur[cur.bucket.eq(t)].set_index('symbol')[[metric]].join(a);b=b[b['count'].ge(3)]
        for code,r in b.iterrows():
            val=r[metric];med=r['median'];lo=r['min'];hi=r['max']
            if not pd.notna(val) or not (val>hi or val<lo):continue
            sc=.01 if metric in ('relative_spread_bps','slippage_bps') else 1
            pct=(val-med)/abs(med)*100 if med!=0 else np.nan
            alerts.append({'Mã':code,'Chỉ tiêu':names[metric],'Quan sát':val*sc,'Tham chiếu':med*sc,'Thay đổi':(val-med)*sc,'Thay đổi (%)':pct,'Biên thấp':lo*sc,'Biên cao':hi*sc,'Phiên hợp lệ':int(r['count']),'Xu hướng':'Suy yếu' if (val-med)*direction>0 else 'Cải thiện','_rank':abs(pct) if pd.notna(pct) else -1})
    if alerts:
        tab=pd.DataFrame(alerts).sort_values('_rank',ascending=False);st.caption(f'{len(tab)} tín hiệu vượt biên độ quan sát · Xếp theo độ lớn thay đổi tương đối, không phải xác suất rủi ro.')
        a,b=st.columns(2);trend=a.selectbox('Chiều hướng',['Tất cả','Suy yếu','Cải thiện']);met=b.selectbox('Lọc chỉ tiêu',['Tất cả']+list(tab['Chỉ tiêu'].unique()))
        if trend!='Tất cả':tab=tab[tab['Xu hướng'].eq(trend)]
        if met!='Tất cả':tab=tab[tab['Chỉ tiêu'].eq(met)]
        st.dataframe(tab.drop(columns='_rank'),hide_index=True,use_container_width=True)
        st.caption('Không tính thay đổi tương đối khi mức tham chiếu bằng 0. Các chỉ tiêu % có chênh lệch tuyệt đối tính bằng điểm phần trăm.')
    else:st.info('Không phát hiện vượt biên trong các mẫu đủ dữ liệu; không đồng nghĩa không có rủi ro.')
    sample=d[d.day.eq(target)&d.symbol.eq(sym)&d.bucket.eq(t)]
    if not sample.empty:research_execution(sample.iloc[-1],sym)
    with st.expander('Chất lượng dữ liệu tham chiếu'):
        coverage=z[z.day.isin(base+[target])].groupby('day').agg(so_ma=('symbol','nunique'),so_o=('bucket','size')).reindex(base+[target]);coverage['Độ phủ (%)']=coverage.so_o/(len(symbols)*51)*100
        chart(go.Figure(go.Bar(x=coverage['Độ phủ (%)'],y=list(map(str,coverage.index)),orientation='h',marker_color=[BLUE if x==target else GREEN for x in coverage.index],text=[f'{v:.1f}%' for v in coverage['Độ phủ (%)']],textposition='auto')),240)
        st.dataframe(coverage.rename(columns={'so_ma':'Số mã','so_o':'Số ô mã × 5 phút'}),use_container_width=True)
        st.caption('Độ phủ theo ô có snapshot, không đảm bảo liên tục từng phút hay đủ mọi chỉ tiêu. Không nội suy dữ liệu thiếu.')

@getattr(st,'fragment',lambda f:f)
def research_execution(x,symbol):
    st.subheader('Mô phỏng thực hiện giao dịch')
    st.caption(f'{symbol} · Snapshot {x.timestamp:%d/%m/%Y %H:%M:%S} · Ba mức giá mỗi bên')
    a,b=st.columns(2);side=a.radio('Chiều giao dịch',['Mua','Bán'],horizontal=True,key='research_side');size=b.number_input('Khối lượng (đơn vị SSI lưu)',min_value=1,value=12000,step=1000,key='research_size')
    fill,avg,slip=simulate(x,side,size);a,b,c=st.columns(3);a.metric('Tỷ lệ thực hiện mô phỏng',f'{fill:.1%}');b.metric('Giá bình quân phần thực hiện',fmt(avg,2));c.metric('Chi phí so với giá giữa',fmt(slip/100,4)+'%' if pd.notna(slip) else '—')
    left=size;rows=[]
    for p,v in book_levels(x,'ask' if side=='Mua' else 'bid'):
        n=min(left,v);rows.append({'Giá':p,'Khối lượng chờ':v,'Khối lượng thực hiện':n});left-=n
    if rows:
        a,b=st.columns(2)
        with a:
            st.markdown('**Phân bổ thực hiện theo mức giá**');st.dataframe(pd.DataFrame(rows),hide_index=True,use_container_width=True)
        with b:
            st.markdown('**Chi phí theo quy mô lệnh**');capacity=sum(r['Khối lượng chờ'] for r in rows);sizes=sorted(set([max(1,int(capacity*i/20)) for i in range(1,21)]+[size]));results=[simulate(x,side,q) for q in sizes];chart(go.Figure(go.Scatter(x=sizes,y=[r[2]/100 if r[0]>=.999999 else None for r in results],mode='lines+markers',line=dict(color=BLUE),connectgaps=False)),230)
        if fill<1:st.warning(f'Còn {left:,.0f} đơn vị chưa được đáp ứng trong độ sâu quan sát.')
        else:st.write('Toàn bộ khối lượng yêu cầu được đáp ứng trong mô phỏng sổ lệnh đứng yên.')
    st.caption('Không tính phí, độ trễ hoặc thanh khoản ẩn. Chưa quy đổi sang tiền do đơn vị SSI cần xác minh. Đường chi phí chỉ hiển thị quy mô thực hiện đủ.')

def methodology():
    st.title('Phương pháp và nguồn dữ liệu')
    st.caption('VN30 LIQUIDITY RADAR · Tài liệu phương pháp')
    st.write('Hệ thống đánh giá thanh khoản quan sát được thông qua chi phí giao dịch tức thời, lượng lệnh chờ và khả năng hấp thụ lệnh. Điểm số phản ánh điều kiện thực hiện giao dịch, không đánh giá triển vọng sinh lời của cổ phiếu.')
    st.subheader('01. Nguồn dữ liệu và quy trình xử lý')
    a,b,c=st.columns(3)
    a.metric('Phạm vi','VN30'); b.metric('Độ sâu quan sát','3 mức mỗi bên'); c.metric('Khung lịch sử','5 phút')
    st.caption('Nguồn SSI · Danh sách mã theo cấu hình · Giờ Việt Nam')
    cols=st.columns(4)
    for col,(title,desc) in zip(cols,[('01 · Thu thập','Giá và khối lượng chờ mua/bán'),('02 · Kiểm tra','Chuẩn hóa thời gian, lọc bản ghi hợp lệ'),('03 · Tính toán','Chỉ tiêu sổ lệnh và điểm thanh khoản'),('04 · Phân tích','Tổng quan, cổ phiếu và lịch sử')]):
        with col:
            with st.container(border=True):
                st.markdown('**'+title+'**'); st.caption(desc)
    st.write('Dữ liệu thiếu không được nội suy. Bản ghi hợp lệ được lưu trong SQLite; dashboard đọc dữ liệu và tổng hợp theo phạm vi phân tích.')
    st.subheader('02. Các chỉ tiêu thanh khoản')
    st.caption('Các ví dụ trong trang này là minh họa công thức, không phải dữ liệu thị trường thực tế.')
    a,b=st.columns(2)
    with a:
        st.markdown('**Chênh lệch mua – bán (Bid–Ask Spread)**')
        st.latex(r'M=\frac{A_1+B_1}{2},\quad Spread_{bps}=10^4\frac{A_1-B_1}{M}')
        st.write('A₁ và B₁ là giá chào bán và chào mua tốt nhất. Chênh lệch càng hẹp, chi phí giao dịch tức thời thường càng thấp.')
        st.caption('Ví dụ: giá mua 99.900, giá bán 100.100 → chênh lệch 0,20% (20 bps).')
    with b:
        st.markdown('**Cân bằng sổ lệnh (OBI)**')
        st.latex(r'OBI=\frac{Q_B-Q_A}{Q_B+Q_A}')
        st.write('Q_B và Q_A là tổng khối lượng chờ mua và bán tại ba mức. Chỉ số từ −1 đến +1; âm nghiêng bán, dương nghiêng mua. Không xác định khi tổng bằng 0.')
        st.caption('Ví dụ: 60.000 chờ mua và 40.000 chờ bán → OBI = +0,20.')
    st.markdown('**Độ sâu sổ lệnh (Market Depth)**')
    st.latex(r'Q=\sum_{i=1}^{3}(q_{B,i}+q_{A,i}),\quad D=\sum_{i=1}^{3}(B_iq_{B,i}+A_iq_{A,i})')
    st.write('Dashboard hiển thị tổng khối lượng Q; mô hình điểm sử dụng giá trị độ sâu D. Hai chỉ tiêu không đồng nhất. Độ sâu lớn thường hỗ trợ hấp thụ lệnh lớn hơn, nếu các yếu tố khác không đổi.')
    st.subheader('03. Mô hình điểm thanh khoản (Liquidity Score V2)')
    a,b=st.columns([1,2])
    with a:
        chart(go.Figure(go.Pie(labels=['Chênh lệch giá','Giá trị độ sâu','Thực hiện lệnh'],values=[45,45,10],hole=.62,marker_colors=['#38bdf8',GREEN,'#eab54a'],textinfo='percent')),270)
    with b:
        st.latex(r'LS=0.45S+0.45D_s+0.10E')
        st.write('S: điểm chênh lệch giá; Dₛ: điểm giá trị độ sâu; E: điểm thực hiện lệnh. Mỗi thành phần nằm trên thang 0–100. OBI không tham gia trực tiếp vào điểm tổng hợp.')
        st.write('Chỉ chấm điểm khi đủ ba thành phần hợp lệ; không phân bổ lại trọng số khi thiếu dữ liệu.')
    with st.expander('Công thức chuẩn hóa và tham số hiệu chỉnh',expanded=False):
        st.latex(r'z(x;l,h)=\frac{2\ln(9)}{h-l}\left(x-\frac{l+h}{2}\right),\quad \sigma(z)=\frac{1}{1+e^{-z}}')
        st.latex(r'S=100\sigma(-z(s;l_s,h_s))')
        st.latex(r'D_s=100\sigma(z(\ln(1+D);\ln(1+l_d),\ln(1+h_d)))')
        st.latex(r'E=100f\left(1-\min(1,c/10)\right)')
        st.write('s là spread (bps), c là trượt giá mô phỏng (bps), f là tỷ lệ thực hiện lệnh từ 0 đến 1. Nếu f = 0 thì E = 0. Hàm sigmoid giúp điểm biến thiên liên tục; độ sâu được biến đổi logarit.')
        st.dataframe(pd.DataFrame([['Spread (bps)','10.6213','37.1058'],['Giá trị độ sâu (đơn vị giá × KL lưu)','1,868,200,000','34,499,915,000']],columns=['Tham số mặc định','P10','P90']),hide_index=True,use_container_width=True)
        st.caption('Các mốc và trọng số lấy từ mã nguồn V2 được cung cấp; chưa xác minh mẫu hiệu chỉnh, đơn vị quy đổi SSI hoặc cấu hình thực tế của toàn bộ lịch sử.')
        st.latex(r'LS_{\mathrm{ví\ dụ}}=0.45(80)+0.45(60)+0.10(100)=73')
    st.markdown('**Phân nhóm hiển thị**')
    a,b,c=st.columns(3); a.metric('Thấp','0 – <40'); b.metric('Trung bình','40 – <70'); c.metric('Cao','70 – 100')
    st.caption('Ngưỡng mô tả trên dashboard, khác nhãn nội bộ V2 (20/40/60/80). Mô hình thử nghiệm, đã đánh giá sơ bộ; chưa xác nhận khả năng dự báo độc lập.')
    st.subheader('04. Tổng hợp và so sánh lịch sử')
    st.markdown('**Tổng quan gần nhất:** lấy bản ghi mới nhất từng mã trong cửa sổ 2 phút tính từ mốc dữ liệu mới nhất; KPI là trung vị các mã hợp lệ theo từng chỉ tiêu.')
    st.markdown('**Lịch sử 5 phút:** lấy trung vị các bản ghi của từng mã trong mỗi khung 5 phút, sau đó tính trung vị theo mã giữa tối đa 5 ngày tham chiếu trước đó, cùng khung giờ.')
    st.write('Bảng tổng quan chỉ so sánh các mã có dữ liệu ở cả hai phía và ít nhất 3 ngày tham chiếu hợp lệ; yêu cầu tối thiểu 20 mã cho mỗi chỉ tiêu. Trung vị hiện tại và tham chiếu được tính trên cùng tập mã.')
    st.caption('Khung nghiên cứu 09:00–11:30 và 13:00–14:45 (không gồm điểm kết thúc). Ngày có dữ liệu không đồng nghĩa phiên đầy đủ. KPI gần nhất và trung vị khung 5 phút có thể khác nhau.')
    st.subheader('05. Mô phỏng thực hiện giao dịch')
    st.write('Lệnh mua sử dụng lần lượt ba mức chào bán từ thấp đến cao; lệnh bán sử dụng ba mức chào mua từ cao đến thấp. Khi thiếu khối lượng, chỉ tính phần có thể thực hiện.')
    st.latex(r'\bar P=\frac{\sum_i p_i x_i}{\sum_i x_i},\quad f=\frac{\sum_i x_i}{Q_{order}}')
    st.markdown('**Hai cơ sở đo chi phí cần phân biệt:**')
    st.latex(r'c_{BUY}=10^4\frac{\bar P-A_1}{A_1},\quad c_{SELL}=10^4\frac{B_1-\bar P}{B_1}')
    st.write('Chỉ tiêu lưu trong pipeline đo trượt giá so với giá tốt nhất cùng chiều lệnh; mã nguồn pipeline mặc định mô phỏng mua 1.000 đơn vị khối lượng. Chưa xác minh cấu hình từng bản ghi lịch sử. Bảng lịch sử chỉ xét mẫu thực hiện hết lệnh.')
    st.latex(r'c_{mid}=10^4\left(\frac{\bar P}{M}-1\right)\times d,\quad d=+1\ (BUY),\ -1\ (SELL)')
    st.write('Công cụ mô phỏng tương tác trên dashboard đo chi phí so với giá giữa, nên bao gồm cả tác động của chênh lệch giá. Hai kết quả không thể so sánh trực tiếp. Trượt giá pipeline bằng 0 có thể xảy ra khi toàn bộ lệnh được đáp ứng ở mức giá tốt nhất.')
    st.subheader('06. Chất lượng dữ liệu và giới hạn')
    st.write('Chỉ quan sát ba mức giá mỗi bên, không có giao dịch đã khớp, thanh khoản ẩn hoặc toàn bộ sổ lệnh. Mô phỏng giả định sổ lệnh đứng yên, không tính phí và độ trễ. Đơn vị giá và khối lượng cần xác minh với SSI. Không suy luận hướng giá hoặc khuyến nghị mua bán từ điểm số.')
    with st.expander('07. Tài liệu nền tảng tham khảo'):
        st.markdown('''- Kyle, A. S. (1985). Continuous auctions and insider trading. *Econometrica, 53*(6), 1315–1335.
- O’Hara, M. (1995). *Market microstructure theory*. Blackwell.
- Harris, L. (2003). *Trading and exchanges: Market microstructure for practitioners*. Oxford University Press.
- Almgren, R., & Chriss, N. (2001). Optimal execution of portfolio transactions. *Journal of Risk, 3*(2), 5–39.''')
        st.caption('Tài liệu nền tảng đề xuất đọc thêm; không phải bằng chứng hiệu chỉnh hay kiểm định mô hình V2.')

    st.divider()
    validation_page()

def validation_page():
    import json
    root=Path(__file__).resolve().parent/'validation_results'
    st.subheader('08. Hồ sơ kiểm định mô hình')
    st.caption('Đánh giá thực nghiệm trên dữ liệu sổ lệnh SSI · 19–30/11/2026')
    files=['coverage.csv','calibration.json','sensitivity.csv','future_summary.csv']
    missing=[f for f in files if not (root/f).is_file()]
    if missing:
        st.warning('Thiếu kết quả: '+', '.join(missing)); st.code('python model_validation.py',language='powershell'); return
    try:
        cov=pd.read_csv(root/files[0]); cal=json.loads((root/files[1]).read_text()); sens=pd.read_csv(root/files[2]); fut=pd.read_csv(root/files[3])
        train=['2026-11-19','2026-11-23','2026-11-25','2026-11-26','2026-11-27']; test='2026-11-30'
        tr=cov[cov.day.isin(train)]; te=cov[cov.day.eq(test)]
        if len(tr)!=5 or len(te)!=1: raise ValueError('Thiếu phiên trong thiết kế nghiên cứu')
        agg=sens.groupby('scenario')[['rho','top5','rank_change','group_change']].mean()
        p=fut.pivot(index=['side','size','target'],columns='model',values='pooled'); w=fut.pivot(index=['side','size','target'],columns='model',values='within_median')
        direction=np.where(p.index.get_level_values('target')=='fill',1,-1)
        wins=((p['base']-p['old_v2'])*direction>0).sum(); ww=((w['base']-w['old_v2'])*direction>0).sum()
    except Exception as e:
        st.error(f'Không đọc được kết quả kiểm định: {e}'); return
    def vn(v,n=0):
        return f'{v:,.{n}f}'.translate(str.maketrans({',':'.','.':','}))
    st.markdown("""<style>[data-testid="stCaptionContainer"] p{color:#9aacc3!important}</style>""",unsafe_allow_html=True)
    with st.container(border=True):
        st.caption('Đánh giá sơ bộ · Mô hình đang vận hành')
        st.markdown('**Hỗ trợ đánh giá điều kiện giao dịch**')
        st.write('Điểm cao có xu hướng đi cùng tỷ lệ thực hiện lệnh cao hơn và trượt giá thấp hơn trong mô phỏng sau khoảng một phút. Phù hợp để so sánh thanh khoản, chưa đủ bằng chứng để dự báo độc lập.')
        st.caption('Đang sử dụng V2 hiện tại · Bộ tham số hiệu chỉnh mới chưa áp dụng.')
    a,b,c,d=st.columns(4)
    a.metric('Mẫu hiệu chỉnh',vn(tr.symbol_minutes.sum())); a.caption(f'{len(tr)} phiên · cổ phiếu–phút')
    b.metric('Mẫu đánh giá',vn(te.symbol_minutes.sum())); b.caption(f'{len(te)} phiên · cổ phiếu–phút')
    c.metric('Độ phủ hiệu chỉnh',vn(tr.coverage.mean()*100,2)+'%'); d.metric('Độ phủ đánh giá',vn(te.coverage.iloc[0]*100,2)+'%')
    st.caption('Phiên 30/11 đã được quan sát trước; đây chưa phải kiểm định độc lập. Độ phủ không phải độ chính xác của mô hình.')
    st.subheader('Điểm thanh khoản và điều kiện thực hiện lệnh')
    st.write('So sánh mối liên hệ giữa điểm thanh khoản và điều kiện thực hiện lệnh mô phỏng sau khoảng một phút.')
    scope=st.radio('Góc nhìn phân tích',['So sánh toàn bộ cổ phiếu','Đánh giá riêng từng cổ phiếu'],horizontal=True,key='val_scope'); col='pooled' if scope=='So sánh toàn bộ cổ phiếu' else 'within_median'
    models={'old_v1':'Phiên bản trước (V1)','old_v2':'Đang vận hành (V2)','base':'Thử nghiệm hiệu chỉnh'}
    cols=st.columns(2)
    for i,(target,title) in enumerate([('fill','Tỷ lệ thực hiện lệnh'),('slip','Chi phí trượt giá')]):
        with cols[i]:
            with st.container(border=True):
                st.markdown('**'+title+'**'); f=go.Figure()
                for model,color in zip(models,['#94a3b8',BLUE,GREEN]):
                    q=fut[(fut.target==target)&(fut.model==model)].sort_values(['side','size']); labels=[('Mua' if side=='BUY' else 'Bán')+' '+vn(n) for side,n in zip(q.side,q['size'])]; f.add_trace(go.Bar(x=labels,y=q[col],name=models[model],marker_color=color,text=[f'{v:.3f}' for v in q[col]],textposition='auto'))
                f.update_layout(barmode='group',legend=dict(orientation='h',y=-.25)); f.update_yaxes(title='Tương quan Spearman',range=[0,1] if target=='fill' else [-1,0]); chart(f,310)
                st.caption('Tương quan dương là hướng kỳ vọng.' if target=='fill' else 'Tương quan âm là hướng kỳ vọng; chỉ xét lệnh thực hiện đủ.')
    with st.container(border=True):
        a,b=st.columns(2)
        a.metric('Cải thiện khi so sánh toàn bộ mã',f'{wins}/{len(p)}'); b.metric('Cải thiện khi xét riêng từng mã',f'{ww}/{len(w)}')
        st.write('Bộ tham số thử nghiệm cải thiện tương quan gộp nhất quán hơn, nhưng lợi ích trong từng mã còn hạn chế.')
        st.caption('Số kịch bản cải thiện so với V2 hiện tại, không phải tỷ lệ dự báo đúng. Tương quan không phải xác suất khớp lệnh. Khoảng cách quan sát 50–70 giây; quy mô lệnh theo đơn vị SSI lưu.')
    st.subheader('Chất lượng dữ liệu và độ nhất quán xếp hạng')
    a,b=st.columns(2)
    with a:
        with st.container(border=True):
            st.markdown('**Độ phủ theo phiên**')
            colors=[GREEN if x in train else BLUE if x==test else '#eab54a' for x in cov.day]
            f=go.Figure(go.Bar(x=[pd.Timestamp(x).strftime('%d/%m') for x in cov.day],y=cov.coverage*100,marker_color=colors,text=[f'{v:.1%}' for v in cov.coverage],textposition='outside')); f.update_xaxes(type='category'); f.update_yaxes(range=[0,110],title='Độ phủ (%)'); chart(f,280)
            st.caption('Xanh lá: hiệu chỉnh · Xanh dương: đánh giá · Vàng: loại khỏi hiệu chỉnh.')
            st.write('Phiên 20/11 có độ phủ thấp nên không dùng hiệu chỉnh. Không nội suy dữ liệu thiếu; mỗi phiên có trọng số ngang nhau khi tính phân vị.')
    names={'balanced':'Cân bằng (34–33–33)','depth':'Ưu tiên độ sâu (30–60–10)','execution':'Ưu tiên thực hiện lệnh (35–35–30)','spread':'Ưu tiên chênh lệch giá (60–30–10)'}
    with b:
        with st.expander('Chi tiết độ nhất quán xếp hạng', expanded=False):
            st.markdown('**Mức tương đồng khi đổi trọng số**')
            f=go.Figure(go.Bar(x=agg.rho,y=[names.get(x,x) for x in agg.index],orientation='h',marker_color=BLUE,text=[f'{v:.3f}' for v in agg.rho],textposition='auto')); f.update_xaxes(range=[0,1],title='Tương đồng thứ hạng'); chart(f,280)
            st.caption('So với trọng số 45–45–10; các phút có ít nhất 20 mã.')
            st.write(f'Thứ hạng tương đồng {agg.rho.min():.2f}–{agg.rho.max():.2f}, nhưng {agg.group_change.min():.1%}–{agg.group_change.max():.1%} quan sát đổi nhóm. Không xem ngưỡng nhóm là ranh giới tuyệt đối.')
    with st.expander('Chi tiết độ nhạy trọng số'):
        table=agg.reset_index(); table['scenario']=table.scenario.map(names).fillna(table.scenario)
        for k in ['top5','group_change']: table[k]=table[k].map(lambda v:f'{v:.2%}')
        st.dataframe(table.rename(columns={'scenario':'Kịch bản','rho':'Tương quan hạng','top5':'Trùng 5 mã dẫn đầu','rank_change':'Đổi hạng TB','group_change':'Đổi nhóm'}),hide_index=True,use_container_width=True)
        st.caption('Trùng 5 mã dẫn đầu là tỷ lệ giao nhau giữa hai cách chấm điểm, không phải độ ổn định qua thời gian.')
    st.subheader('Ứng dụng trong giao dịch')
    a,b=st.columns(2)
    with a:
        with st.container(border=True):
            st.markdown('**Có thể sử dụng**')
            st.markdown('- So sánh thanh khoản giữa các mã.\n- Kiểm tra chênh lệch giá và độ sâu trước khi đặt lệnh.\n- Tham khảo mô phỏng theo quy mô lệnh.')
    with b:
        with st.container(border=True):
            st.markdown('**Giới hạn sử dụng**')
            st.markdown('- Không dự báo hướng giá hay khuyến nghị mua bán.\n- Không bảo đảm thực hiện toàn bộ lệnh.\n- Không thay thế việc kiểm tra sổ lệnh hiện tại.')
    st.caption('Chỉ một phiên đánh giá đã xem trước; chưa có khoảng tin cậy. Mô phỏng ba mức giá, không có giao dịch thực tế, phí, độ trễ hay tác động thị trường. Đơn vị SSI chưa xác minh.')
    st.subheader('Tài liệu kiểm định chuyên sâu')
    st.caption('Dành cho người muốn tìm hiểu cách mô hình được hiệu chỉnh và đánh giá. Bộ tham số thử nghiệm chưa áp dụng vào điểm đang hiển thị.')
    with st.expander("Hiệu chỉnh mô hình · tham số và đường cong điểm"):
        rows=[('P10 chênh lệch giá (bps)',10.6213,'spread_p10_bps'),('P90 chênh lệch giá (bps)',37.1058,'spread_p90_bps'),('P10 giá trị độ sâu',1868200000,'depth_p10'),('P90 giá trị độ sâu',34499915000,'depth_p90')]
        st.dataframe(pd.DataFrame([{'Tham số':n,'Đang vận hành':vn(v,2),'Thử nghiệm':vn(cal[k],2),'Thay đổi':f'{cal[k]/v-1:+.2%}'} for n,v,k in rows]),hide_index=True,use_container_width=True)
        f=go.Figure(); xs=np.linspace(0,80,200)
        for name,l,h,color in [('Đang vận hành',10.6213,37.1058,'#94a3b8'),('Thử nghiệm',cal['spread_p10_bps'],cal['spread_p90_bps'],GREEN)]:
            f.add_trace(go.Scatter(x=xs,y=100/(1+np.exp((xs-(l+h)/2)*2*np.log(9)/(h-l))),name=name,line=dict(color=color,width=3)))
        f.update_xaxes(title='Chênh lệch giá (bps)'); f.update_yaxes(title='Điểm thành phần'); chart(f,280)
        st.caption('Độ sâu tính theo đơn vị giá × khối lượng SSI lưu, chưa xác minh quy đổi. Bộ tham số ứng viên chưa được đưa vào vận hành.')
    with st.expander('Bảng kết quả chi tiết và tải dữ liệu'):
        display=fut.copy(); display['side']=display.side.map({'BUY':'Mua','SELL':'Bán'}); display['model']=display.model.map(models); display['target']=display.target.map({'fill':'Tỷ lệ thực hiện','slip':'Trượt giá'})
        st.dataframe(display.rename(columns={'side':'Chiều','size':'Quy mô','model':'Mô hình','target':'Chỉ tiêu','n':'Số mẫu','pooled':'Tương quan gộp','within_median':'Trung vị trong mã','within_symbols':'Số mã tính được'}),hide_index=True,use_container_width=True)
        for column,name,label in zip(st.columns(4),files,['Độ phủ dữ liệu','Tham số hiệu chỉnh','Độ nhạy trọng số','Kết quả thực hiện lệnh']):
            column.download_button(label,(root/name).read_bytes(),file_name=name,key='val_dl_'+name)
    st.caption('Nguồn: model_validation.py · validation_results · '+datetime.fromtimestamp((root/'future_summary.csv').stat().st_mtime,TZ).strftime('%d/%m/%Y %H:%M:%S'))


def investor_guide():
    st.title('Hiểu điểm thanh khoản')
    st.caption('Đọc điểm số · Đánh giá điều kiện giao dịch · Kiểm tra trước khi đặt lệnh')
    st.write('Điểm thanh khoản giúp so sánh mức độ thuận lợi khi giao dịch cổ phiếu, không phải điểm đánh giá triển vọng tăng giá.')
    left,right=st.columns([1,1],gap='large')
    with left:
        with st.container(border=True):
            st.markdown('**Khám phá điểm thanh khoản**')
            score=st.slider('Điểm minh họa',0,100,82,key='guide_score')
            color=GREEN if score>=70 else '#eab54a' if score>=40 else '#fb7185'
            label='Thanh khoản cao' if score>=70 else 'Thanh khoản trung bình' if score>=40 else 'Thanh khoản thấp'
            f=go.Figure(go.Indicator(mode='gauge+number',value=score,number={'suffix':' / 100','font':{'color':color,'size':32}},gauge={'axis':{'range':[0,100],'tickvals':[0,40,70,100]},'bar':{'color':color,'thickness':.22},'steps':[{'range':[0,40],'color':'#512b3c'},{'range':[40,70],'color':'#514321'},{'range':[70,100],'color':'#16483f'}],'threshold':{'line':{'color':color,'width':4},'value':score}}))
            f.update_layout(height=220,margin=dict(l=25,r=25,t=20,b=15),paper_bgcolor='#101a2a',font=dict(color='#dce7f7'))
            st.plotly_chart(f,use_container_width=True,theme=None,config={'displayModeBar':False})
            st.markdown('**'+label+'**')
            st.write('Điều kiện tương đối thuận lợi theo mô hình. Kiểm tra độ sâu phía đối ứng với quy mô lệnh dự kiến.' if score>=70 else 'Kiểm tra chênh lệch giá và chi phí mô phỏng trước khi đặt lệnh lớn.' if score>=40 else 'Lưu ý chi phí và khả năng thực hiện lệnh. Có thể cân nhắc chia nhỏ lệnh.')
            st.caption('Điểm giả định để minh họa, không phải dữ liệu của một mã cổ phiếu.')
    with right:
        st.markdown('**Điểm số phản ánh những gì?**')
        for title,desc in [('Chênh lệch giá mua – bán','Khoảng cách giữa giá mua và bán tốt nhất càng nhỏ, chi phí giao dịch tức thời thường càng thấp.'),('Độ sâu sổ lệnh','Lượng lệnh chờ lớn ở phía đối ứng thường giúp hấp thụ quy mô lệnh lớn hơn.'),('Khả năng thực hiện lệnh','Mô phỏng lượng có thể thực hiện và chi phí trượt giá trên ba mức giá quan sát được.')]:
            with st.container(border=True):
                st.markdown('**'+title+'**'); st.write(desc)
        st.caption('Điểm tổng hợp không bảo đảm từng yếu tố đều thuận lợi.')
    st.subheader('Trước khi đặt lệnh')
    for col,(title,desc,page,button) in zip(st.columns(3),[
        ('Mua hoặc bán cổ phiếu','Kiểm tra chênh lệch giá và lượng chờ phía đối ứng.','Phân tích cổ phiếu','Xem sổ lệnh'),
        ('Giao dịch khối lượng lớn','Thử quy mô lệnh dự kiến để xem lượng thực hiện và chi phí mô phỏng.','Phân tích cổ phiếu','Mô phỏng lệnh'),
        ('Thị trường biến động','So sánh thanh khoản với các phiên trước để nhận diện điều kiện bất thường.','Xu hướng thanh khoản','Xem xu hướng')]):
        with col:
            with st.container(border=True):
                st.markdown('**'+title+'**'); st.write(desc)
                st.button(button,key='guide_'+button,on_click=lambda target=page:st.session_state.update(page=target),use_container_width=True)
    st.subheader('Dữ liệu và mức độ tin cậy')
    root=Path(__file__).resolve().parent/'validation_results'
    try:
        cov=pd.read_csv(root/'coverage.csv'); tr=cov[cov.day.isin(['2026-11-19','2026-11-23','2026-11-25','2026-11-26','2026-11-27'])]; te=cov[cov.day.eq('2026-11-30')]
        if len(tr)!=5 or len(te)!=1: raise ValueError('Thiếu phiên')
        a,b,c,d=st.columns(4); a.metric('Nguồn dữ liệu','SSI'); b.metric('Phiên nghiên cứu','6'); c.metric('Độ phủ hiệu chỉnh',f'{tr.coverage.mean():.2%}'); d.metric('Độ phủ đánh giá',f'{te.coverage.iloc[0]:.2%}')
        st.caption('5 phiên hiệu chỉnh và 1 phiên đánh giá; độ phủ là tỷ lệ quan sát cổ phiếu–phút, không phải độ chính xác.')
        fut=pd.read_csv(root/'future_summary.csv'); q=fut[fut.model.eq('old_v2')]
        if len(q)==8 and (q[q.target.eq('fill')].pooled>0).all() and (q[q.target.eq('slip')].pooled<0).all():
            st.write('Trong mẫu đánh giá sơ bộ, điểm đang vận hành có xu hướng đi cùng tỷ lệ thực hiện lệnh mô phỏng cao hơn và trượt giá thấp hơn sau khoảng một phút.')
    except (OSError,ValueError,KeyError,AttributeError):
        st.caption('Chưa có đủ kết quả nghiên cứu lưu sẵn để hiển thị độ phủ và kết quả đánh giá.')
    st.caption('Chỉ một phiên đánh giá đã xem trước; chưa có kiểm định độc lập nhiều phiên. Dữ liệu gồm ba mức giá mỗi bên, không phải giao dịch đã khớp. Mô phỏng không tính phí, độ trễ hay tác động thị trường; đơn vị SSI chưa xác minh.')
    st.button('Xem phương pháp và kiểm định chi tiết',key='guide_method',on_click=lambda:st.session_state.update(page='Phương pháp & dữ liệu'))

if __name__=='__main__':main()
