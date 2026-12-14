import json, os, time, urllib.request, urllib.parse
from datetime import date,timedelta
BASE=os.path.dirname(__file__); CACHE=os.path.join(BASE,'cache');os.makedirs(CACHE,exist_ok=True)
BASEURL='https://site.api.espn.com/apis/site/v2/sports/basketball/mens-college-basketball/scoreboard'
def scoreboard(day,limit=500):
    path=os.path.join(CACHE,f'{day}.json');today=date.today().isoformat()
    if os.path.exists(path) and (day<today or time.time()-os.path.getmtime(path)<600):
        with open(path) as f:return json.load(f)
    url=BASEURL+'?'+urllib.parse.urlencode({'dates':day.replace('-',''),'limit':limit,'groups':50})
    req=urllib.request.Request(url,headers={'User-Agent':'StinWins/2.0 educational analytics'})
    with urllib.request.urlopen(req,timeout=25) as response:data=json.load(response)
    with open(path,'w') as f:json.dump(data,f)
    return data

def parse(data):
    out=[]
    for event in data.get('events',[]):
        comps=event.get('competitions',[])
        if not comps:continue
        c=comps[0]; teams=c.get('competitors',[])
        if len(teams)!=2:continue
        h=next((t for t in teams if t.get('homeAway')=='home'),None)
        a=next((t for t in teams if t.get('homeAway')=='away'),None)
        if not h or not a:continue
        status=event.get('status',{}).get('type',{}).get('name','')
        item={'id':str(event['id']),'date':event.get('date',''),'home_id':str(h['team']['id']),'away_id':str(a['team']['id']),'home':h['team'].get('displayName'),'away':a['team'].get('displayName'),'status':status,'home_score':None,'away_score':None}
        if status=='STATUS_FINAL':
            try:item['home_score']=int(h['score']);item['away_score']=int(a['score'])
            except (ValueError,KeyError,TypeError):pass
        out.append(item)
    return out

def historical(start,end):
    d=date.fromisoformat(start);stop=date.fromisoformat(end);games={};failures=[]
    while d<=stop:
        ds=d.isoformat()
        try:
            for g in parse(scoreboard(ds)):
                if g['home_score'] is not None and g['away_score'] is not None and g['home_score']!=g['away_score']:games[g['id']]=g
        except Exception as e:failures.append({'date':ds,'error':str(e)})
        d+=timedelta(days=1)
    return list(games.values()),failures
