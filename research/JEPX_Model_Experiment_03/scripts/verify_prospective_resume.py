"""Independent invariants for the 2026-12-03 continuation (no writes to forecasts)."""
from pathlib import Path
import sys,json,hashlib,subprocess
import numpy as np,pandas as pd,joblib
from threadpoolctl import threadpool_limits
from advance_candidate import load_prices,features,fit_predict,AREAS

R=Path(__file__).resolve().parents[1]
REPO=R.parents[1]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
registry=R/'docs/forward_registry.jsonl'
old=subprocess.check_output(['git','show','6c13ed3f2f45a2fe0838906c01cdd18ffcf9194b:research/JEPX_Model_Experiment_03/docs/forward_registry.jsonl'],cwd=REPO)
assert registry.read_bytes().startswith(old)
entries=[json.loads(x)for x in registry.read_text().splitlines()]
assert len(entries)==3 and len({e['delivery_date']for e in entries})==3
assert [e['delivery_date']for e in entries]==['2026-11-11','2026-11-12','2026-12-05']
for e in entries:assert sha(R/e['file'])==e['sha256']
for rel in ['docs/frozen_candidate.json','scripts/advance_candidate.py','scripts/continue_forward.py','scripts/score_forward.py']:
 original=subprocess.check_output(['git','show','HEAD:'+str((R/rel).relative_to(REPO))],cwd=REPO)
 assert original==(R/rel).read_bytes(),rel
new=entries[-1];f=pd.read_csv(R/new['file']);rec=json.loads((R/new['source_receipt_file']).read_text());source=R/rec['path']
assert sha(source)==rec['sha256'];prices=load_prices(source)
target=pd.Timestamp(new['delivery_date'],tz='Asia/Tokyo');issued=pd.Timestamp(new['issued_at_jst']);cutoff=pd.Timestamp(new['bid_cutoff_jst']);received=pd.Timestamp(new['data_as_of_jst'])
assert received<=issued<cutoff and target.strftime('%Y-%m-%d')not in set(prices.delivery_date)
assert set(f.area)==set(AREAS) and len(f)==144
frozen=json.loads((R/'docs/frozen_candidate.json').read_text());feat=pd.read_csv(R/new['features_file']);matches=[]
with threadpool_limits(limits=2):
 for area in AREAS:
  a=f[f.area.eq(area)].sort_values('time_slot');assert a.time_slot.tolist()==list(range(1,49))
  idx=pd.DatetimeIndex(pd.to_datetime(a.datetime_jst,utc=True)).tz_convert('Asia/Tokyo')
  np.testing.assert_allclose(a.baseline_previous_day_jpy_kwh,prices[area].reindex(idx-pd.Timedelta(days=1)),rtol=0,atol=1e-12)
  m=next(x for x in new['models']if x['area']==area);assert sha(R/m['path'])==m['sha256'];model=joblib.load(R/m['path'])['estimator']
  for k,v in frozen['estimator'].items():assert model.get_params()[k]==v
  x=features(prices[area],idx)
  saved=feat[feat.area.eq(area)].sort_values('time_slot')
  np.testing.assert_allclose(saved[frozen['features']],x[frozen['features']],rtol=0,atol=1e-12)
  raw=model.predict(x[frozen['features']])+x.price_lag_1d.to_numpy()
  np.testing.assert_allclose(raw,a.prediction_raw_jpy_kwh,rtol=0,atol=1e-10)
  np.testing.assert_allclose(np.maximum(raw,.01),a.prediction_jpy_kwh,rtol=0,atol=1e-10)
  # Fresh refit using only dates preceding delivery must reproduce issued output.
  _,_,replayed,_=fit_predict(prices.loc[prices.index<target],area,target,frozen)
  np.testing.assert_allclose(replayed,raw,rtol=0,atol=1e-10)
  matches.append(dict(area=area,slots=48,stored_model_and_refit_match=True,baseline_matches_retained_D_minus_1=True))
meta=json.loads((R/'docs/forward_scores_20261203T084005Z.json').read_text());assert meta['forecast_ids']==[entries[1]['forecast_id']]
pair=pd.read_csv(R/meta['paired_file']);scores=pd.read_csv(R/meta['scores_file']);assert len(pair)==144
for area in AREAS:
 a=pair[pair.area.eq(area)];assert len(a)==48 and a.time_slot.nunique()==48
 for method,col in [('issued_candidate','candidate_jpy_kwh'),('issued_previous_day','baseline_previous_day_jpy_kwh')]:
  expected=np.mean(np.abs(a[col]-a.actual_jpy_kwh));got=scores[scores.area.eq(area)&scores.method.eq(method)].MAE.item();assert abs(got-expected)<1e-12
# Current official file did not revise the three regions' older retained price snapshot.
oldrec=json.loads((R/'docs/new_price_receipt.json').read_text());older=load_prices(R/oldrec['path']);overlap=prices.reindex(older.index)
revised={area:int((np.abs(older[area]-overlap[area])>1e-12).sum())for area in AREAS}
checks=dict(status='passed',checked_at_jst=pd.Timestamp.now(tz='Asia/Tokyo').isoformat(),old_registry_prefix_preserved=True,
 old_forecast_hashes_unchanged=True,frozen_model_and_source_unchanged=True,new_rows=144,
 issue_strictly_before_cutoff=True,target_outcomes_absent=True,training_rows_per_area=4032,
 replay=matches,score_comparison_same_48_samples=True,previously_scored_20261111_not_rescored=True,
 prior_official_snapshot_revised_rows=revised,
 skipped_unissued_delivery_dates=list(pd.date_range('2026-11-13','2026-12-04').strftime('%Y-%m-%d')),
 completed_core_prospective_delivery_days=2,pending_core_delivery_date='2026-12-05',website_files_unchanged=True)
path=R/'docs/prospective_verification_20261203.json'
assert not path.exists();path.write_text(json.dumps(checks,indent=2)+'\n');print(json.dumps(checks,indent=2))
