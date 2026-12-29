import json, os
from pathlib import Path
import requests
from flask import Flask, jsonify, render_template_string, request

ROOT = Path(__file__).resolve().parent
CONFIG = ROOT / 'config.json'
DEFAULT = {'api_base_url':'https://api.openai.com/v1','model':'gpt-4o-mini','api_key':''}
SYSTEM = '''Você é Nocktal, o assistente do EL IA. Responda em português por padrão. Seja direto, preciso e útil. Não invente fatos, resultados ou capacidades. Quando não souber, diga claramente. Respeite limites de segurança e privacidade.'''
app = Flask(__name__)

HTML = r'''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name="theme-color" content="#050505"><title>EL IA</title><style>
*{box-sizing:border-box}body{margin:0;background:#050505;color:#f2f2f2;font:16px system-ui,-apple-system,Arial;height:100dvh;display:flex;flex-direction:column}header{height:68px;flex:none;border-bottom:1px solid #252525;display:flex;align-items:center;justify-content:space-between;padding:0 16px}.logo{font-size:21px;font-weight:850;letter-spacing:4px}.engine{font-size:10px;color:#777;letter-spacing:2px;margin-top:2px}button{cursor:pointer}#clear{background:#111;color:#aaa;border:1px solid #333;border-radius:9px;padding:9px 12px;font-size:11px}#chat{width:min(820px,100%);margin:0 auto;flex:1;overflow-y:auto;padding:18px 13px 16px;display:flex;flex-direction:column;gap:13px}.msg{max-width:92%;padding:12px 14px;border-radius:13px;line-height:1.55;white-space:pre-wrap;overflow-wrap:anywhere}.user{align-self:flex-end;background:#252525}.bot{align-self:flex-start;background:#111;border:1px solid #292929}.who{font-size:10px;letter-spacing:1.5px;color:#888;margin-bottom:5px}.welcome{color:#aaa;text-align:center;font-size:13px;margin:auto 0}.welcome b{display:block;color:#eee;font-size:25px;letter-spacing:5px;margin-bottom:8px}#bottom{flex:none;background:#050505;border-top:1px solid #252525;padding:10px 12px max(10px,env(safe-area-inset-bottom))}#status{font-size:11px;color:#777;text-align:center;margin:0 auto 8px;max-width:820px}form{display:flex;gap:8px;width:min(820px,100%);margin:auto}textarea{flex:1;min-width:0;min-height:48px;max-height:130px;resize:none;background:#141414;border:1px solid #333;border-radius:12px;color:white;padding:13px;font:inherit;outline:none}textarea:focus{border-color:#777}#send{border:0;border-radius:12px;background:#eee;color:#080808;font-weight:800;padding:0 16px}#send:disabled{opacity:.45}
</style></head><body><header><div><div class="logo">EL IA</div><div class="engine">NOCKTAL ENGINE</div></div><button id="clear">LIMPAR</button></header><main id="chat"><div class="welcome"><b>EL IA</b>Disciplina. Precisão. Respostas diretas.</div></main><section id="bottom"><div id="status">Verificando conexão...</div><form id="form"><textarea id="input" rows="1" placeholder="Escreva sua mensagem..."></textarea><button id="send">ENVIAR</button></form></section><script>
const chat=document.querySelector('#chat'),input=document.querySelector('#input'),send=document.querySelector('#send'),status=document.querySelector('#status');let history=[];
try{history=JSON.parse(localStorage.getItem('elia_history')||'[]');if(!Array.isArray(history))history=[];}catch{history=[]}
function draw(role,content){const el=document.createElement('div');el.className='msg '+(role==='user'?'user':'bot');const who=document.createElement('div');who.className='who';who.textContent=role==='user'?'VOCÊ':'NOCKTAL';const body=document.createElement('div');body.textContent=content;el.append(who,body);chat.append(el);chat.scrollTop=chat.scrollHeight}
function renderHistory(){chat.innerHTML='';if(!history.length){const w=document.createElement('div');w.className='welcome';w.innerHTML='<b>EL IA</b>Disciplina. Precisão. Respostas diretas.';chat.append(w)}else history.forEach(m=>draw(m.role,m.content))}renderHistory();
async function check(){try{const r=await fetch('/api/status');const d=await r.json();status.textContent=d.configured?'MOTOR CONECTADO · '+d.model:'INTERFACE ATIVA · CONFIGURE UMA CHAVE DE API NO SERVIDOR';}catch{status.textContent='SERVIDOR NÃO RESPONDE';}}check();
document.querySelector('#clear').onclick=()=>{history=[];localStorage.removeItem('elia_history');renderHistory()};
document.querySelector('#form').addEventListener('submit',async e=>{e.preventDefault();const value=input.value.trim();if(!value||send.disabled)return;history.push({role:'user',content:value});draw('user',value);input.value='';send.disabled=true;status.textContent='NOCKTAL PROCESSANDO...';try{const r=await fetch('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({messages:history.slice(-30)})});const d=await r.json();if(!r.ok)throw Error(d.error||'Falha na solicitação');history.push({role:'assistant',content:d.reply});draw('assistant',d.reply);localStorage.setItem('elia_history',JSON.stringify(history));status.textContent='CONECTADO · '+(d.model||'EL IA');}catch(err){history.pop();draw('assistant','ERRO: '+err.message);status.textContent='FALHA NA CONEXÃO';}finally{send.disabled=false;input.focus()}});
input.addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();document.querySelector('#form').requestSubmit()}});
</script></body></html>'''

@app.get('/')
def home(): return render_template_string(HTML)

def config():
    try: c = json.loads(CONFIG.read_text(encoding='utf-8')) if CONFIG.exists() else DEFAULT.copy()
    except Exception: c = DEFAULT.copy()
    c['api_base_url'] = os.getenv('ELIA_API_BASE_URL') or c.get('api_base_url') or DEFAULT['api_base_url']
    c['model'] = os.getenv('ELIA_MODEL') or c.get('model') or DEFAULT['model']
    c['api_key'] = os.getenv('ELIA_API_KEY') or c.get('api_key', '')
    return c

@app.get('/api/status')
def api_status():
    c=config(); key=os.getenv('ELIA_API_KEY') or c.get('api_key','')
    return jsonify(configured=bool(key.strip()),model=c.get('model',''))

@app.post('/api/chat')
def api_chat():
    c=config(); key=os.getenv('ELIA_API_KEY') or c.get('api_key','')
    if not key.strip(): return jsonify(error='Chave de API ausente. Configure api_key no arquivo config.json.'),503
    base=(c.get('api_base_url') or DEFAULT['api_base_url']).rstrip('/')
    model=c.get('model') or DEFAULT['model']
    body=request.get_json(silent=True) or {}; msgs=body.get('messages',[])
    if not isinstance(msgs,list) or not msgs: return jsonify(error='Nenhuma mensagem recebida.'),400
    clean=[{'role':'system','content':SYSTEM}]
    for m in msgs[-30:]:
        if isinstance(m,dict) and m.get('role') in ('user','assistant') and isinstance(m.get('content'),str) and m['content'].strip(): clean.append({'role':m['role'],'content':m['content'][:12000]})
    try:
        r=requests.post(base+'/chat/completions',headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'},json={'model':model,'messages':clean,'temperature':0.7},timeout=90)
        if r.status_code>=400:
            try: detail=r.json().get('error',{}).get('message','')
            except Exception: detail=r.text[:300]
            return jsonify(error=f'Provedor retornou HTTP {r.status_code}: {detail or "erro não detalhado"}'),502
        data=r.json(); answer=data['choices'][0]['message']['content']
        if isinstance(answer,list): answer='\n'.join(x.get('text','') for x in answer if isinstance(x,dict))
        return jsonify(reply=str(answer),model=model)
    except requests.Timeout: return jsonify(error='O provedor demorou demais para responder.'),504
    except requests.RequestException: return jsonify(error='Sem conexão com o provedor de IA.'),502
    except (KeyError,IndexError,TypeError,ValueError): return jsonify(error='O provedor enviou uma resposta inválida.'),502

if __name__=='__main__': app.run(host='0.0.0.0',port=int(os.getenv('PORT','5000')),debug=False)
