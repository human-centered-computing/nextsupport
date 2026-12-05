"""HTTP acceptance against the isolated pilot; uses synthetic service identities."""
import json
import urllib.request
import urllib.error
import urllib.parse
BASE = 'http://localhost:18294'
ID = 'http://localhost:18280/realms/nextsupport-pilot/protocol/openid-connect/token'
def request(url, token=None, data=None, form=False):
    headers={}
    if token: headers['Authorization']='Bearer '+token
    if data is not None:
        headers['Content-Type']='application/x-www-form-urlencoded' if form else 'application/json'
        data=(urllib.parse.urlencode(data) if form else json.dumps(data)).encode()
    try:
        with urllib.request.urlopen(urllib.request.Request(url,data,headers),timeout=90) as r:
            return r.status, r.read().decode(), dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode(), dict(e.headers)
def token(client):
    code,body,_=request(ID,data={'grant_type':'client_credentials','client_id':client,'client_secret':'synthetic-pilot-only'},form=True)
    assert code==200,(code,body)
    return json.loads(body)['access_token']
def check():
    path=BASE+'/api/nextsupport/online/nextnotify/'
    for client, expected in [(None,401),('wrong-tenant',403),('no-module',403),('wrong-audience',401)]:
        t=token(client) if client else None
        for endpoint,data in [('guides',None),('answer',{'question':'What is NextNotify?'})]:
            code,body,_=request(path+endpoint,t,data)
            assert code==expected,(client,endpoint,code,body)
        print('PASS authorization',client or 'anonymous',expected)
    t=token('allowed')
    broken=t.rsplit('.',1)[0]+'.invalid-signature'
    assert request(path+'guides',broken)[0]==401
    print('PASS forged signature rejected')
    for endpoint in ['health','openapi.json','tickets']:
        direct=request('http://localhost:8195/api/nextsupport/'+endpoint)
        proxied=request(BASE+'/api/nextsupport/'+endpoint)
        assert direct[0]==proxied[0],(endpoint,direct[0],proxied[0])
        a,b=json.loads(direct[1]),json.loads(proxied[1])
        if endpoint=='health':
            a.pop('checkedAt',None); b.pop('checkedAt',None)
        assert a==b,endpoint
    print('PASS legacy health, API contract and ticket authentication routing unchanged')
    code,body,headers=request(path+'guides',t)
    assert code==200 and headers.get('Cache-Control')=='no-store',(code,body)
    guides=json.loads(body)
    assert len(guides)==2 and all('bdfc2c495ef11d62a833d79d09013308949bd9bb' in s['url'] for s in guides)
    print('PASS authorized pinned guide access')
    for question in ['What is NextNotify?','What is the exact Wi-Fi password in the chemistry building?']:
        code,body,headers=request(path+'answer',t,{'question':question})
        assert code==200,(code,body)
        reply=json.loads(body)
        assert reply['sources']==guides and reply['answer'].strip()
        print('Q:',question,'\nA:',reply['answer'])
        if 'Wi-Fi' in question:
            assert any(s in reply['answer'].lower() for s in ['not','insufficient','cannot','no information',"don't"]),reply
        print('PASS local Qwen evidence / missing-answer case')
    for question in ['', 'x'*1601]:
        code,body,headers=request(path+'answer',t,{'question':question})
        assert code==400 and json.loads(body)=={'error':'invalid_question'} and headers.get('Cache-Control')=='no-store',(code,body)
    print('PASS request bounds')
if __name__=='__main__':
    import sys
    if '--outage' in sys.argv:
        t=token('allowed')
        path=BASE+'/api/nextsupport/online/nextnotify/'
        assert request(path+'answer',t,{'question':'What is NextNotify?'})[0]==503
        assert request(path+'guides',t)[0]==200
        print('PASS model outage returns 503; authorized guides remain 200')
    else:
        check()
