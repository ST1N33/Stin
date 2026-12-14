import math, json, os, pickle
from datetime import datetime
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss, brier_score_loss

BASE=os.path.dirname(__file__)
MODEL=os.path.join(BASE,'trained_model.pkl')

def elo_features(games):
    ratings={}; played={}; rows=[]; targets=[]; snapshots=[]
    last_date=None; pending=[]
    def apply_updates(batch):
        for h,a,rh,ra,actual in batch:
            wh,nh=played.get(h,(0,0));wa,na=played.get(a,(0,0))
            expected=1/(1+10**((ra-rh-65)/400))
            change=22*(actual-expected)
            ratings[h]=ratings.get(h,1500.)+change;ratings[a]=ratings.get(a,1500.)-change
            played[h]=(wh+actual,nh+1);played[a]=(wa+1-actual,na+1)
    for g in sorted(games,key=lambda x:(x['date'],x['id'])):
        if last_date is not None and g['date'][:10]!=last_date:
            apply_updates(pending);pending=[]
        last_date=g['date'][:10]
        h,a=g['home_id'],g['away_id']; rh=ratings.get(h,1500.); ra=ratings.get(a,1500.)
        wh,nh=played.get(h,(0,0)); wa,na=played.get(a,(0,0))
        feat=[(rh-ra)/400, (wh+1)/(nh+2)-(wa+1)/(na+2), 1.0]
        rows.append(feat); targets.append(int(g['home_score']>g['away_score'])); snapshots.append((g['date'],g['id']))
        pending.append((h,a,rh,ra,targets[-1]))
    apply_updates(pending)
    return np.array(rows),np.array(targets),ratings,played,snapshots

def train(games):
    x,y,ratings,played,snap=elo_features(games)
    if len(y)<400 or len(set(y))<2: raise ValueError('Need at least 400 completed historical games with both outcomes.')
    cut=int(len(y)*.8)
    if len(set(y[:cut]))<2: raise ValueError('Training data has only one class')
    clf=LogisticRegression(C=0.5,max_iter=1000).fit(x[:cut],y[:cut])
    p=clf.predict_proba(x[cut:])[:,1]
    report={'games':len(y),'train_games':cut,'holdout_games':len(y)-cut,'holdout_log_loss':round(float(log_loss(y[cut:],p)),4),'holdout_brier':round(float(brier_score_loss(y[cut:],p)),4),'holdout_accuracy':round(float(np.mean((p>=.5)==y[cut:])),4),'through':snap[-1][0],'note':'Chronological holdout, no odds profitability validation; team strength updates are sequential.'}
    with open(MODEL,'wb') as f:pickle.dump({'classifier':clf,'ratings':ratings,'played':played,'report':report},f)
    with open(os.path.join(BASE,'validation.json'),'w') as f:json.dump(report,f,indent=2)
    return report

def predict(home_id,away_id):
    if not os.path.isfile(MODEL):return None
    with open(MODEL,'rb') as f:m=pickle.load(f)
    rh=m['ratings'].get(home_id,1500);ra=m['ratings'].get(away_id,1500)
    wh,nh=m['played'].get(home_id,(0,0));wa,na=m['played'].get(away_id,(0,0))
    features=[[(rh-ra)/400,(wh+1)/(nh+2)-(wa+1)/(na+2),1]]
    return {'home_win_probability':float(m['classifier'].predict_proba(features)[0][1]),'model':'elo_logistic_v1','trained_through':m['report']['through'],'warning':'Ratings reflect training data cutoff, not necessarily current rosters or season.'}
