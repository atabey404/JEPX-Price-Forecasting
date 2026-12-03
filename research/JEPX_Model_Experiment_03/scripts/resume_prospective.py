"""Append one eligible forecast or score previously issued records; never backfill.

The frozen candidate implementation and specification are imported unchanged.
Use --issue-next only for an explicitly authorized new forecast. --score-pending
never fits a model and is safe to retry: existing score sidecars prevent repeats.
"""
from pathlib import Path
import argparse, datetime, hashlib, importlib.metadata, json, urllib.parse, urllib.request
import numpy as np
import pandas as pd
import joblib
from threadpoolctl import threadpool_limits
from advance_candidate import load_prices, fit_predict, csvout, AREAS, FLOOR

R = Path(__file__).resolve().parents[1]
SPEC_HASH = '55e854bac3174743b4559d627088e9dd40a4dae3506a1f2c0cb29f744c2efabb'
MODEL_ID = 'hgb_core_84d_floor001_v1'
JST = 'Asia/Tokyo'

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def json_new(path, data):
    with Path(path).open('x', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write('\n')

def fetch_snapshot():
    started = pd.Timestamp.now(tz='UTC')
    form = {'dir': 'spot_summary', 'file': f'spot_summary_{started.tz_convert(JST).year}.csv'}
    # JEPX fiscal years run April--March.
    if started.tz_convert(JST).month < 4:
        form['file'] = f'spot_summary_{started.tz_convert(JST).year - 1}.csv'
    url = 'https://www.jepx.jp/_download.php'
    req = urllib.request.Request(url, data=urllib.parse.urlencode(form).encode(),
        headers={'User-Agent': 'Mozilla/5.0', 'Referer': 'https://www.jepx.jp/en/electricpower/market-data/spot/'})
    with urllib.request.urlopen(req, timeout=60) as response:
        raw = response.read()
        headers = {k: response.headers.get(k) for k in ['Date', 'Last-Modified', 'ETag', 'Content-Type']}
    received = pd.Timestamp.now(tz='UTC')
    suffix = started.strftime('%Y%m%dT%H%M%SZ')
    p = R / 'data/raw' / (form['file'].removesuffix('.csv') + '_' + suffix + '.csv')
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open('xb') as f:
        f.write(raw)
    load_prices(p)  # Reject incomplete or duplicate delivery days before any scoring.
    receipt = dict(path=str(p.relative_to(R)), url=url, method='POST', form=form,
        retrieved_at_utc=received.isoformat(), sha256=sha(p), bytes=len(raw), response_headers=headers)
    rp = R / 'docs' / f'price_receipt_{suffix}.json'
    json_new(rp, receipt)
    return rp

def read_entries():
    return [json.loads(line) for line in (R/'docs/forward_registry.jsonl').read_text().splitlines() if line.strip()]

def validate_issued(e):
    p = R/e['file']
    assert sha(p) == e['sha256'], f"Immutable forecast changed: {p}"
    assert pd.Timestamp(e['issued_at_utc']) < pd.Timestamp(e['bid_cutoff_jst'])
    f = pd.read_csv(p)
    assert len(f) == 144 and set(f.area) == set(AREAS)
    assert not f.duplicated(['area', 'time_slot']).any()
    for area in AREAS:
        a = f[f.area == area].sort_values('time_slot')
        assert a.time_slot.tolist() == list(range(1,49))
        assert set(a.delivery_date) == {e['delivery_date']}
        assert a.model_id.eq(MODEL_ID).all()
        assert np.isfinite(a[['prediction_jpy_kwh','baseline_previous_day_jpy_kwh']].to_numpy()).all()
        actual_idx = pd.DatetimeIndex(pd.to_datetime(a.datetime_jst, utc=True)).tz_convert(JST)
        expected = pd.date_range(pd.Timestamp(e['delivery_date'], tz=JST), periods=48, freq='30min')
        assert actual_idx.equals(expected)
    return f

def score_pending(prices, receipt, receipt_path):
    already = {}
    for p in sorted((R/'docs').glob('forward_scores_*.json')):
        meta = json.loads(p.read_text())
        assert (R/'data/processed'/p.with_suffix('.csv').name).exists(), f'Missing retained score table: {p}'
        for fid in meta.get('forecast_ids', []):
            already.setdefault(fid, []).append(str(p.relative_to(R)))
    entries = read_entries()
    known = set(prices.delivery_date)
    parts, comparisons, ids = [], [], []
    for e in entries:
        f = validate_issued(e)
        if e['forecast_id'] in already or e['delivery_date'] not in known:
            continue
        assert pd.Timestamp(receipt['retrieved_at_utc']) >= pd.Timestamp(e['bid_cutoff_jst'])
        for area in AREAS:
            a = f[f.area.eq(area)].sort_values('time_slot')
            idx = pd.DatetimeIndex(pd.to_datetime(a.datetime_jst, utc=True)).tz_convert(JST)
            actual = prices[area].reindex(idx).to_numpy()
            assert len(actual) == 48 and np.isfinite(actual).all()
            pair = a[['datetime_jst','delivery_date','area','time_slot']].copy()
            pair['forecast_id'] = e['forecast_id']
            pair['actual_jpy_kwh'] = actual
            pair['candidate_jpy_kwh'] = a.prediction_jpy_kwh.to_numpy()
            pair['baseline_previous_day_jpy_kwh'] = a.baseline_previous_day_jpy_kwh.to_numpy()
            comparisons.append(pair)
            for method, col in [('issued_candidate','prediction_jpy_kwh'),
                                ('issued_previous_day','baseline_previous_day_jpy_kwh'),
                                ('issued_seven_day_median','baseline_seven_day_median_jpy_kwh')]:
                error = a[col].to_numpy() - actual
                parts.append(dict(area=area,method=method,n=48,days=1,MAE=float(np.abs(error).mean()),
                    RMSE=float(np.sqrt(np.mean(error**2))),bias=float(error.mean()),below_floor=0,
                    forecast_id=e['forecast_id'],delivery_date=e['delivery_date']))
        ids.append(e['forecast_id'])
    if not parts:
        return dict(status='no_unscored_published_outcomes', already_scored=already,
            pending=[e['forecast_id'] for e in entries if e['forecast_id'] not in already])
    now = pd.Timestamp.now(tz='UTC')
    name = 'forward_scores_' + now.strftime('%Y%m%dT%H%M%SZ')
    out = R/'data/processed'/(name+'.csv')
    assert not out.exists()
    csvout(pd.DataFrame(parts), out)
    detail = R/'data/processed'/(name+'_paired.csv')
    csvout(pd.concat(comparisons,ignore_index=True), detail)
    record = dict(scored_at_utc=now.isoformat(),scored_at_jst=now.tz_convert(JST).isoformat(),
        outcome_file_sha256=receipt['sha256'], outcome_receipt_file=str(receipt_path.relative_to(R)),
        forecast_ids=ids,prediction_files_modified=False,paired_samples_per_area=48,
        scores_file=str(out.relative_to(R)),scores_sha256=sha(out),
        paired_file=str(detail.relative_to(R)),paired_sha256=sha(detail),
        excluded_already_scored=already)
    json_new(R/'docs'/(name+'.json'), record)
    return record

def issue_next(prices, receipt, receipt_path):
    spec_path = R/'docs/frozen_candidate.json'
    assert sha(spec_path) == SPEC_HASH, 'Frozen specification changed'
    spec = json.loads(spec_path.read_text())
    assert spec['window_days'] == 84 and len(spec['features']) == 12
    entries = read_entries()
    for e in entries:
        validate_issued(e)
    now = pd.Timestamp.now(tz='UTC')
    local = now.tz_convert(JST)
    # The earliest delivery day whose auction cutoff is still in the future.
    target = local.normalize()+pd.Timedelta(days=1 if local.hour < 10 else 2)
    cutoff = target-pd.Timedelta(days=1)+pd.Timedelta(hours=10)
    latest = pd.Timestamp(prices.delivery_date.max(), tz=JST)
    assert latest == target-pd.Timedelta(days=1), 'Latest complete official price day must be D-1'
    assert target.strftime('%Y-%m-%d') not in set(prices.delivery_date), 'Target outcomes are already present'
    assert not any(e['delivery_date'] == str(target.date()) for e in entries), 'Already issued for this delivery date'
    received = pd.Timestamp(receipt['retrieved_at_utc'])
    assert received <= now < cutoff, 'Too late for a prospective forecast'
    assert now - received < pd.Timedelta(hours=2), 'Receipt too old for this run'
    versions = {p:importlib.metadata.version(p) for p in ['pandas','numpy','scikit-learn','joblib','threadpoolctl']}
    assert versions['scikit-learn'] == '1.8.0' and versions['pandas'] == '2.2.3'
    suffix = now.strftime('%Y%m%dT%H%M%SZ')
    frames, features, models = [], [], []
    with threadpool_limits(limits=2):
        for area in AREAS:
            idx,x,raw,model = fit_predict(prices,area,target,spec)
            assert np.isfinite(raw).all()
            frames.append(pd.DataFrame(dict(datetime_jst=idx,delivery_date=str(target.date()),area=area,
                time_slot=x.time_slot.to_numpy(),prediction_raw_jpy_kwh=raw,
                prediction_jpy_kwh=np.maximum(raw,FLOOR),baseline_previous_day_jpy_kwh=x.price_lag_1d.to_numpy(),
                baseline_seven_day_median_jpy_kwh=x.price_same_slot_median_7days.to_numpy(),model_id=MODEL_ID)))
            xf=x.reset_index(names='datetime_jst');xf['area']=area;features.append(xf)
            mp=R/'models'/f'{area.lower()}_forward_{target.strftime("%Y%m%d")}_{suffix}.joblib'
            mp.parent.mkdir(exist_ok=True)
            assert not mp.exists()
            joblib.dump(dict(estimator=model,features=spec['features'],offset='price_lag_1d',lower_guard=FLOOR,
                trained_through=str(latest.date()),forecast_delivery_date=str(target.date()),research_only=True),mp)
            models.append(dict(area=area,path=str(mp.relative_to(R)),sha256=sha(mp)))
    issued = pd.Timestamp.now(tz='UTC')
    assert issued < cutoff and received <= issued
    fid='forward_'+target.strftime('%Y%m%d')+'_'+issued.strftime('%Y%m%dT%H%M%SZ')
    f=pd.concat(frames,ignore_index=True)
    f['issued_at_utc']=issued.isoformat();f['issued_at_jst']=issued.tz_convert(JST).isoformat()
    f['bid_cutoff_jst']=cutoff.isoformat();f['data_as_of_jst']=received.tz_convert(JST).isoformat()
    f['latest_known_price_delivery_date']=str(latest.date());f['frozen_spec_sha256']=SPEC_HASH
    p=R/'data/processed'/(fid+'.csv');assert not p.exists();csvout(f,p)
    fp=R/'data/processed'/(fid+'_features.csv.gz');assert not fp.exists();csvout(pd.concat(features,ignore_index=True),fp)
    entry=dict(forecast_id=fid,file=str(p.relative_to(R)),sha256=sha(p),issued_at_utc=issued.isoformat(),
        issued_at_jst=issued.tz_convert(JST).isoformat(),delivery_date=str(target.date()),bid_cutoff_jst=cutoff.isoformat(),
        source_receipt_sha256=receipt['sha256'],source_received_at_utc=received.isoformat(),
        source_receipt_file=str(receipt_path.relative_to(R)),data_as_of_jst=received.tz_convert(JST).isoformat(),
        latest_known_price_delivery_date=str(latest.date()),frozen_spec_sha256=SPEC_HASH,model_id=MODEL_ID,
        source_code_sha256=sha(R/'scripts/advance_candidate.py'),rows=144,areas=AREAS,
        forecast_type='pre-auction_research_prediction',input_receipt_verified_before_cutoff=True,
        outcome_known_at_issue=False,weather_used=False,evaluated=False,
        price_policy='research lower guard 0.01; no upper clipping',features_file=str(fp.relative_to(R)),
        features_sha256=sha(fp),models=models,runtime_versions=versions,
        train_first=str((target-pd.Timedelta(days=84)).date()),train_last=str(latest.date()),train_rows_per_area=4032,
        first_feature_source_day=str((target-pd.Timedelta(days=112)).date()))
    validate_issued(entry)
    registry=R/'docs/forward_registry.jsonl'
    with registry.open('a',encoding='utf-8') as out:
        out.write(json.dumps(entry)+'\n')
    json_new(R/'docs'/(fid+'.json'),entry)
    return entry

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--receipt',type=Path)
    p.add_argument('--fetch',action='store_true')
    p.add_argument('--score-pending',action='store_true')
    p.add_argument('--issue-next',action='store_true')
    args=p.parse_args()
    assert args.score_pending or args.issue_next
    receipt_path = fetch_snapshot() if args.fetch else args.receipt
    assert receipt_path is not None
    receipt_path=receipt_path.resolve()
    receipt=json.loads(receipt_path.read_text());source=R/receipt['path']
    assert sha(source)==receipt['sha256']
    assert pd.Timestamp(receipt['retrieved_at_utc']) <= pd.Timestamp.now(tz='UTC')
    prices=load_prices(source)
    if args.score_pending:print(json.dumps({'scores':score_pending(prices,receipt,receipt_path)},indent=2))
    if args.issue_next:print(json.dumps({'forecast':issue_next(prices,receipt,receipt_path)},indent=2))

if __name__=='__main__':
    main()
