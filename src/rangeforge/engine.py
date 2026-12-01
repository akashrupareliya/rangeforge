from pathlib import Path
import json
import importlib.metadata
import pandas as pd
from . import METHODOLOGY
from .data import LocalProvider,validate,calendar,reconcile
from .metrics import daily,distribution,weekly,rsi
from .intraday import analyze,summaries
from .relationships import pair,experiments,partial_correlation,conditional_outcomes,lead_lag,redundancy
from .evidence import filter_findings
from .witching import research
from .vault import Vault,fingerprint,clean
from .signals import research as signal_research
from .context import weekday_stability,weekly_intraday,level_outcomes,time_of_day

DEFAULT_MAP={'AAPL':['QQQ','SPY','XLK'],'NVDA':['QQQ','SPY','SOXX','SMH','SOXL'],
             'AMD':['QQQ','SPY','SOXX','SMH'],'TSLA':['QQQ','SPY','XLY'],'MSFT':['QQQ','SPY','XLK'],
             'AMZN':['QQQ','SPY','XLY'],'GOOGL':['QQQ','SPY','XLC'],'META':['QQQ','SPY','XLC'],
             'AVGO':['QQQ','SPY','SOXX','SMH'],'JPM':['SPY','XLF','KBE'],'XOM':['SPY','XLE'],
             'COIN':['QQQ','SPY','IBIT','BITQ'],'IWM':['SPY','QQQ']}


def run(data, symbol, as_of, vault, modules=None, config=None, expiration_file=None, provider=None):
    modules=['range','weekly','etf','intraday','witching'] if modules is None else modules
    if not modules: raise ValueError('Select at least one research module')
    if not set(modules)<= {'range','weekly','etf','intraday','witching'}:
        raise ValueError('Unknown research module')
    config=config or {}
    months=config.get('lookback_months',6)
    if isinstance(months,bool) or months not in (1,3,6,12,24,60):
        raise ValueError('Lookback must be 1, 3, 6, 12, 24 or 60 months')
    provider=provider or LocalProvider(data)
    frames,metadata,warnings={},{},[]
    symbols=[symbol]+config.get('etf_map',DEFAULT_MAP).get(symbol,[]) if 'etf' in modules else [symbol]
    if 'witching' in modules and 'SPY' not in symbols and symbol!='SPY':
        symbols.append('SPY')
    for sym in dict.fromkeys(symbols):
        for interval in (['1d','5m']+(['1h'] if config.get('download_hourly') else [])) if 'intraday' in modules else ['1d']:
            key=f'{sym}_{interval}'
            try:
                raw,meta=provider.load(sym,interval)
            except FileNotFoundError:
                if sym==symbol and interval=='1d': raise
                warnings.append(f'Missing dataset: {key}')
                continue
            if meta['symbol']!=sym: raise ValueError('Provenance symbol mismatch')
            try:
                d,schedule,issues=validate(raw,meta,interval,as_of)
            except (ValueError,KeyError) as exc:
                if not config.get('optional_data_failures') or (sym==symbol and interval=='1d'): raise
                warnings.append(f'Unavailable {key}: {exc}')
                continue
            frames[key],metadata[key]=d,meta
            warnings.extend(f'{key}: {s}' for s in issues)
    events=pd.read_csv(expiration_file,dtype=str) if expiration_file else None
    for sym in symbols:
        if f'{sym}_1d' in frames and f'{sym}_5m' in frames:
            try:
                warnings.extend(reconcile(frames[f'{sym}_1d'],frames[f'{sym}_5m']))
            except ValueError as exc:
                if not config.get('optional_data_failures'): raise
                warnings.append(f'Intraday unavailable for {sym}: {exc}')
                frames.pop(f'{sym}_5m');metadata.pop(f'{sym}_5m',None)
    if events is not None: frames['expiration_calendar']=events
    versions={name:importlib.metadata.version(name) for name in ['numpy','pandas','duckdb','exchange-calendars']}
    settings=dict(config=config,modules=modules,symbol=symbol,as_of=as_of,provenance=metadata,dependencies=versions)
    key=fingerprint(frames,settings)
    store=Vault(vault)
    try:
        cached=store.get(key)
        if cached is not None: return cached
        full=daily(frames[f'{symbol}_1d'])
        schedule=calendar(full.date.min(),full.date.max())
        cutoff=(pd.Timestamp(as_of).tz_convert('America/New_York').tz_localize(None)-pd.DateOffset(months=months)).normalize()
        recent=full[pd.to_datetime(full.date)>=cutoff].copy()
        if recent.empty: raise ValueError('No daily data within requested lookback window')
        if pd.Timestamp(full.date.min())>cutoff+pd.Timedelta(days=7):
            warnings.append(f'Daily coverage shorter than requested {months} months')
        report=dict(schema_version='1.1.0',report_kind='full',methodology=METHODOLOGY,experiment_hash=key,symbol=symbol,
                    as_of=as_of,synthetic=any(m['synthetic'] for m in metadata.values()),
                    coverage=dict(requested_daily_start=str(cutoff.date()),actual_start=full.date.min(),actual_end=full.date.max(),recent_sessions=len(recent)),
                    provenance=metadata,dependencies=versions,modules={},findings=[],warnings=warnings,
                    options_context={'absolute_delta':[.5,.65],'dte':[3,7],'use':'context only'},
                    interpretation='Historical research only; no option profits or executable signals')
        tables={'daily':full}
        if 'range' in modules:
            report['modules']['range']=distribution(recent)
            report['modules']['range']['latest']={k:full.iloc[-1][k] for k in ['date','atr14','atr_pct','adr20','adr_pct','range_low_pct','range_high_pct','range_avg_pct','ema5_prior']}
        if 'weekly' in modules:
            w=weekly(recent,schedule)
            tables['weekly']=w
            report['modules']['weekly']=dict(weeks=w.to_dict('records'),weekdays={k:distribution(g) for k,g in recent.groupby('weekday')},stability=weekday_stability(recent))
        intra={}
        if 'intraday' in modules:
            for sym in symbols:
                ik=f'{sym}_5m'
                if ik not in frames: continue
                dd=daily(frames[f'{sym}_1d']) if f'{sym}_1d' in frames else pd.DataFrame(columns=['date'])
                dates=[d for d in sorted(frames[ik].date.unique()) if pd.Timestamp(d)>=cutoff][-120:]
                part=frames[ik][frames[ik].date.isin(dates)]
                if part.empty:
                    warnings.append(f'No intraday observations in selected lookback: {sym}')
                    continue
                intra[sym]=analyze(part,dd,schedule)
                if not dd.empty:
                    weeks=weekly(dd,schedule).set_index('week')
                    weekkeys=pd.to_datetime(intra[sym].date).dt.to_period('W-FRI').astype(str)
                    intra[sym]['prior_week_high']=weekkeys.map(weeks.prior_high)
                    intra[sym]['prior_week_low']=weekkeys.map(weeks.prior_low)
                tables[f'{sym}_intraday']=intra[sym]
            if symbol in intra:
                rows=summaries(intra[symbol])
                report['modules']['intraday']=dict(n_sessions=len(rows),sessions=rows,status='exploratory',hourly_partial_bars='discarded; previous completed hourly RSI carried forward')
                report['modules']['intraday']['time_of_day']=time_of_day(intra[symbol])
                report['modules']['intraday']['prior_level_outcomes']=level_outcomes(intra[symbol])
                if 'weekly' in report['modules']:
                    report['modules']['weekly']['intraday_extremes']=weekly_intraday(intra[symbol])
                if config.get('signal_research',False):
                    report['modules']['intraday']['signal_experiments']=signal_research(intra[symbol])
                if len(rows)<60: warnings.append('Intraday coverage below 60 sessions')
            else: report['modules']['intraday']={'status':'missing_data'}
            hour_key=f'{symbol}_1h'
            if hour_key in frames:
                hours=frames[hour_key].copy()
                hours['rsi14']=rsi(hours.close)
                tables[f'{symbol}_hourly']=hours
                report['modules']['intraday']['hourly_history']={'status':'descriptive_only','bars':len(hours),'start':hours.timestamp.iloc[0],'end':hours.timestamp.iloc[-1],'latest_rsi14':hours.rsi14.iloc[-1],'note':'Independent complete hourly bars; never substituted for five-minute timing or predictive experiments.'}
        if 'etf' in modules:
            relationships={}
            for sym in symbols[1:]:
                k=f'{sym}_1d'
                if k not in frames: continue
                ed=daily(frames[k])
                relationships[sym]=dict(daily=pair(recent,ed),leveraged=sym=='SOXL',
                    mechanical_correlation='Unresolved without point-in-time constituent weights; no ex-target adjustment claimed')
                if sym in intra and symbol in intra:
                    relationships[sym]['intraday']=pair(intra[symbol],intra[sym],key='timestamp',return_col='own')
                    relationships[sym]['conditional_outcomes']=conditional_outcomes(intra[symbol],intra[sym])
                    relationships[sym]['lead_lag']=lead_lag(intra[symbol],intra[sym])
                if 'SPY_1d' in frames and sym!='SPY':
                    relationships[sym]['partial_vs_spy']=partial_correlation(recent,ed,daily(frames['SPY_1d']))
            candidates=experiments(intra[symbol],{s:f for s,f in intra.items() if s!=symbol},{},report['synthetic']) if symbol in intra else []
            report['modules']['etf']=dict(relationships=relationships,experiments=candidates,
                redundancy=redundancy({s:f for s,f in intra.items() if s!=symbol}))
            report['findings']=filter_findings(candidates)
        if 'witching' in modules:
            market=daily(frames['SPY_1d']) if 'SPY_1d' in frames else None
            timing=summaries(intra[symbol]) if symbol in intra else None
            report['modules']['witching']=research(full,events,schedule,market,timing) if events is not None else {'status':'missing_official_calendar'}
            if (pd.Timestamp(full.date.max())-pd.Timestamp(full.date.min())).days<365*5:
                warnings.append('Quarterly expiration research has less than five years of history')
        if not report['findings']: warnings.append('No findings passed the practical-effect, robustness, independence and redundancy gates')
        report['safeguards']={'point_in_time_features':'prior completed daily / completed hourly observations',
            'selection':'configured tickers; no survivorship-free universe claim',
            'corporate_actions':'provider assertion, not independently verified',
            'multiplicity':'within-run family only; human prior searches not counted',
            'execution_costs':'not modeled; no execution or profitability inference',
            'confirmation':'expanding OOS is research evidence, not untouched final confirmation'}
        report=clean(report)
        store.save(key,report,tables)
        return report
    finally:
        store.close()


def compact(report):
    # Bounded aggregate payload only. No candles, tables or automatically invoked model.
    payload={k:report[k] for k in ['symbol','synthetic','coverage','findings','experiment_hash','methodology','as_of']}
    payload.update(schema_version='1.0.0',report_kind='compact')
    payload['warnings']=report['warnings'][:8]
    payload['headline_metrics']=report['modules'].get('range',{}).get('range_avg_pct',{})
    payload['latest_indicators']=report['modules'].get('range',{}).get('latest',{})
    payload['module_status']={k:v.get('status','computed') for k,v in report['modules'].items()}
    payload['interpretation']=report['interpretation']
    text=json.dumps(payload,separators=(',',':'))
    if len(text)>3500:
        payload['findings']=[{k:x[k] for k in ['id','n_sessions','relative_mse_improvement']} for x in payload['findings']]
    return payload
