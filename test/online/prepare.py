"""Generate synthetic-only fixtures; never exports an institution realm or credentials."""
import json
from pathlib import Path
root = Path(__file__).parent / '.runtime'
root.mkdir(exist_ok=True)
tenant = '11111111-1111-4111-8111-111111111111'
roles = ['nextsupport.view', 'nextnotify.view', 'nextai.view', 'nextai.create']
def mapper(name, claim, value, kind='oidc-hardcoded-claim-mapper'):
    return {'name': name, 'protocol': 'openid-connect', 'protocolMapper': kind,
            'config': {'claim.name': claim, 'claim.value': value, 'jsonType.label': 'String', 'access.token.claim': 'true', 'id.token.claim': 'true'}}
aud = [{'name': a, 'protocol': 'openid-connect', 'protocolMapper': 'oidc-audience-mapper', 'config': {'included.custom.audience': a, 'access.token.claim': 'true'}} for a in ['nextsupport-api', 'nextai-api']]
clients=[]
for name, grants, scope, audiences in [('allowed',roles,tenant,aud),('wrong-tenant',roles,'22222222-2222-4222-8222-222222222222',aud),('no-module',['nextsupport.view','nextai.create'],tenant,aud),('wrong-audience',roles,tenant,[])]:
    clients.append({'clientId':name,'secret':'synthetic-pilot-only','enabled':True,'serviceAccountsEnabled':True,'protocol':'openid-connect','protocolMappers':audiences+[mapper('institution','institution_id',scope)]})
users=[{'username':'service-account-'+c['clientId'],'enabled':True,'serviceAccountClientId':c['clientId'],'realmRoles':g} for c,g in zip(clients,[roles,roles,['nextsupport.view','nextai.create'],roles])]
clients.append({'clientId':'nextlife-web','publicClient':True,'standardFlowEnabled':True,'directAccessGrantsEnabled':False,'redirectUris':['http://localhost:18294/*'],'webOrigins':['http://localhost:18294'],'protocolMappers':aud+[mapper('institution','institution_id',tenant)]})
users.append({'username':'pilot','enabled':True,'emailVerified':True,'firstName':'Synthetic','lastName':'Pilot','email':'pilot@example.invalid','credentials':[{'type':'password','value':'synthetic-pilot-only','temporary':False}],'realmRoles':roles})
realm={'realm':'nextsupport-pilot','enabled':True,'registrationAllowed':False,'roles':{'realm':[{'name':r} for r in roles]},'clients':clients,'users':users}
(root/'realm.json').write_text(json.dumps(realm))
registry={'providers':{'local':{'name':'Local Qwen','type':'LOCAL','enabled':True}},'models':{'qwen3-8b-local':{'name':'Qwen3 8B','providerId':'local','remoteId':'Qwen3-8B-Q4_K_M.gguf','enabled':True}},'connections':{'local-qwen-llamacpp':{'name':'Existing local Qwen','providerId':'local','type':'LOCAL','endpoint':'http://host.docker.internal:8210/v1/chat/completions','enabled':True,'approved':True}}}
(root/'registry.json').write_text(json.dumps(registry))
(root/'routes.json').write_text(json.dumps({'local-llm':{'name':'Qwen3 8B · Local','modelId':'qwen3-8b-local','connectionId':'local-qwen-llamacpp'}}))
(root/'runtime.json').write_text(json.dumps({'appName':'NextSupport synthetic pilot','production':True,'apiBaseUrl':'/api','auth':{'url':'http://localhost:18280','realm':'nextsupport-pilot','clientId':'nextlife-web'},'features':{'localUser':False,'globalSearch':False,'nextRoleMock':False}}))
print('Synthetic fixtures prepared')

# Synthetic test-only stand-in for the existing production support-ai profile.
# Never import this fixture into the institution realm/registry.
state = root / 'nextai-data'
state.mkdir(exist_ok=True)
state.chmod(0o777)  # Synthetic Docker fixture; permits the image's unprivileged UID.
(state/'registry.json').write_text((root/'registry.json').read_text())
(state/'workspace-registry.json').unlink(missing_ok=True)
(state/'workspace-registry.json').write_text(json.dumps({
    'agents': {'support-ai': {'name':'Synthetic support-ai fixture',
        'instructions':"Use only the provided documentation. Answer in the user's language, cite the provided sources, and explicitly state when evidence is missing. Do not execute actions.",
        'routeId':'local-llm','dataClassification':'PUBLIC','maxOutputTokens':600,'enabled':True}},
    'settings': {'generationEnabled':True,'externalEnabled':False,'maxInputCharacters':16000,'maxOutputTokens':8192,'localMaskingEnabled':False},
    'usage': {'requests':0,'successes':0,'failures':0,'latencyMs':0,'inputCharacters':0,'outputCharacters':0,'since':'2026-12-05T00:00:00Z','recent':[]}}))
