"""Read-only preliminary date-held-out validation; run from project root."""
import argparse, sqlite3, json
from pathlib import Path
from dataclasses import replace, asdict
import pandas as pd
import numpy as np
from src.finance.liquidity_score_v2 import ScoreCalibrationV2, calculate_liquidity_score_v2
from src.finance.liquidity_score import calculate_liquidity_score
from src.finance.slippage import calculate_slippage
TRAIN=['2026-11-19','2026-11-23','2026-11-25','2026-11-26','2026-11-27']
TEST='2026-11-30'
FIELDS=['relative_spread_bps','total_depth_value','slippage_bps','slippage_fill_ratio']
WEIGHTS={'base':(.45,.45,.10),'spread':(.60,.30,.10),'depth':(.30,.60,.10),'execution':(.35,.35,.30),'balanced':(.34,.33,.33)}
def rho(a,b):
    x=pd.Series(a).rank(); y=pd.Series(b).rank(); return x.corr(y) if len(x)>=3 and x.nunique()>1 and y.nunique()>1 else np.nan

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--db',default='data/vn30_liquidity.db'); p.add_argument('--out',default='validation_results'); a=p.parse_args()
    path=Path(a.db).resolve(); out=Path(a.out); out.mkdir(parents=True,exist_ok=True)
    book=[f'{prefix}{i}' for prefix in ['bid','ask','bid_volume','ask_volume'] for i in (1,2,3)]
    sql='SELECT s.symbol,s.timestamp,s.snapshot_id,'+','.join('s.'+k for k in book)+','+','.join('m.'+k for k in FIELDS)+" FROM market_snapshots s JOIN liquidity_metrics m ON s.snapshot_id=m.snapshot_id WHERE s.data_source='SSI' AND s.snapshot_valid=1 AND s.timestamp>=? AND s.timestamp<?"
    with sqlite3.connect(path.as_uri()+'?mode=ro',uri=True) as c:
        c.execute('PRAGMA query_only=ON'); df=pd.read_sql_query(sql,c,params=('2026-11-19','2026-12-01'))
    df['t']=pd.to_datetime(df.timestamp,utc=True,errors='coerce',format='mixed'); df=df.dropna(subset=['t']).copy(); local=df.t.dt.tz_convert('Asia/Ho_Chi_Minh'); df['day']=local.dt.strftime('%Y-%m-%d'); minute=local.dt.hour*60+local.dt.minute
    df=df[((minute>=540)&(minute<690))|((minute>=780)&(minute<885))].copy(); df['bin']=df.t.dt.floor('min'); df=df.sort_values(['t','snapshot_id']); df=df.drop_duplicates(['symbol','bin'],keep='last')
    coverage=df.groupby('day').size().rename('symbol_minutes').reset_index(); coverage['coverage']=coverage.symbol_minutes/(30*255); coverage.to_csv(out/'coverage.csv',index=False)
    train=df[df.day.isin(TRAIN)].copy(); test=df[df.day==TEST].copy(); print(coverage.to_string(index=False)); print('Train/test:',len(train),len(test))
    if train.empty or test.empty: raise ValueError('Missing train or test data')
    # Equal weight per available session; equal weight per observed symbol-minute within session.
    def quant(k,q):
        z=train[['day',k]].dropna(); z=z[np.isfinite(z[k]) & (z[k]>=0)].sort_values(k); w=1/z.groupby('day')[k].transform('size'); return float(np.interp(q,(w.cumsum()-.5*w)/w.sum(),z[k]))
    cal=ScoreCalibrationV2(spread_p10_bps=quant(FIELDS[0],.1),spread_p90_bps=quant(FIELDS[0],.9),depth_p10=quant(FIELDS[1],.1),depth_p90=quant(FIELDS[1],.9)); (out/'calibration.json').write_text(json.dumps(asdict(cal),indent=2)); print('Calibration:',asdict(cal))
    for name,w in WEIGHTS.items():
        cfg=replace(cal,spread_weight=w[0],depth_weight=w[1],execution_weight=w[2]); test[name]=[calculate_liquidity_score_v2(r,cfg).liquidity_score for r in test[FIELDS].to_dict('records')]
    test['old_v2']=[calculate_liquidity_score_v2(r).liquidity_score for r in test[FIELDS].to_dict('records')]; test['old_v1']=[calculate_liquidity_score(r).liquidity_score for r in test[FIELDS].to_dict('records')]
    sensitivity=[]
    for name in WEIGHTS:
        if name=='base': continue
        for t,g in test.groupby('bin'):
            g=g.dropna(subset=['base',name]).sort_values('symbol'); n=len(g)
            if n<20: continue
            x=g.base; y=g[name]; top=lambda k:set(g.nlargest(5,k).symbol); group=lambda x:np.digitize(x,[40,70]); sensitivity.append(dict(bin=t,scenario=name,n=n,rho=rho(x,y),top5=len(top('base')&top(name))/5,rank_change=(x.rank()-y.rank()).abs().mean(),group_change=(group(x)!=group(y)).mean()))
    sens=pd.DataFrame(sensitivity); sens.to_csv(out/'sensitivity.csv',index=False)
    if not sens.empty: print(sens.groupby('scenario')[['rho','top5','rank_change','group_change']].mean().to_string())
    # Exact one-minute grid neighbors, actual timestamp separation 50–70 seconds; no gap filling.
    future=[]
    for sym,g in test.groupby('symbol'):
        rows=list(g.sort_values('bin').to_dict('records'))
        for r,f in zip(rows,rows[1:]):
            if (f['bin']-r['bin']).total_seconds()!=60 or not 50<=(f['t']-r['t']).total_seconds()<=70: continue
            for side in ('BUY','SELL'):
                for size in (5000,10000):
                    s=calculate_slippage(side,size,*[[f[f'{k}{i}'] for i in (1,2,3)] for k in ('bid','ask','bid_volume','ask_volume')]);
                    if s.is_valid and s.fill_ratio is not None: future.append(dict(symbol=sym,bin=r['bin'],side=side,size=size,fill=s.fill_ratio,slip=s.slippage_bps,**{k:r[k] for k in ['base','old_v1','old_v2']}))
    f=pd.DataFrame(future); f.to_csv(out/'future_pairs.csv',index=False); results=[]
    if not f.empty:
        for (side,size),g in f.groupby(['side','size']):
            g=g.dropna(subset=['base','old_v1','old_v2']); full=g[g.fill>=1-1e-9].dropna(subset=['slip'])
            for model in ['base','old_v1','old_v2']:
                for target,h in [('fill',g),('slip',full)]:
                    within=[rho(z[model],z[target]) for _,z in h.groupby('symbol') if len(z)>=20]; within=[v for v in within if np.isfinite(v)]; results.append(dict(side=side,size=size,model=model,target=target,n=len(h),pooled=rho(h[model],h[target]),within_median=float(np.median(within)) if within else np.nan,within_symbols=len(within)))
    res=pd.DataFrame(results); res.to_csv(out/'future_summary.csv',index=False); print(res.to_string(index=False)); print('Outputs:',out.resolve()); print('Preliminary held-out date, previously inspected; simulated execution, unverified SSI units; no DB writes.')
if __name__=='__main__': main()
