import argparse, json, os, datetime, math, time
from data import scoreboard, parse
from model import train, predict
BASE=os.path.dirname(__file__); DB=os.path.join(BASE,'data','history.json'); OUT=os.path.join(BASE,'docs','slate.json')
os.makedirs(os.path.dirname(DB),exist_ok=True)
def get_day(day):
    return parse(scoreboard(day))
def main():
    p=argparse.ArgumentParser();p.add_argument('--bootstrap',action='store_true');a=p.parse_args()
    today=datetime.datetime.now(datetime.timezone.utc).date(); yesterday=today-datetime.timedelta(days=1)
    history=json.load(open(DB)) if os.path.exists(DB) else {}
    if a.bootstrap or len(history)<400:
        start=datetime.date(2025,11,1)
    else:start=yesterday-datetime.timedelta(days=3)
    errors=[]; day=start
    while day<=yesterday:
        try:
            for g in get_day(day.isoformat()):
                if g['home_score'] is not None and g['away_score'] is not None and g['home_score']!=g['away_score']:history[g['id']]=g
        except Exception as e:errors.append(f'{day}: {e}')
        day+=datetime.timedelta(days=1)
    if errors:raise RuntimeError('Incomplete historical data: '+str(errors[:5]))
    with open(DB,'w') as f:json.dump(history,f)
    games=list(history.values()); report=None
    if len(games)>=400:report=train(games)
    slate=[]
    for day in [today,today+datetime.timedelta(days=1)]:
        for g in get_day(day.isoformat()):
            prediction=predict(g['home_id'],g['away_id']) if report else None
            slate.append({k:g[k] for k in ['id','date','home','away','status','home_score','away_score']} | {'prediction':prediction})
    payload={'generated_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'model_report':report,'games':slate,'odds_status':'No verified live moneyline feed connected. No EV picks are published.','methodology':'Pregame Elo and historical win-rate logistic model. Predictions are experimental; no historical ROI validation.'}
    with open(OUT,'w') as f:json.dump(payload,f,indent=2)
    print('Published',len(slate),'games; historical',len(games),'report',report)
if __name__=='__main__':main()
