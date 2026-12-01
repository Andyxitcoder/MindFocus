let selectedMood = "";
let pollTimer = null;
let lastMessageCount = 0;

const $ = (id) => document.getElementById(id);
function toast(message) {
  const el = $("toast"); el.textContent = message; el.classList.add("show");
  setTimeout(() => el.classList.remove("show"), 3000);
}
function showApp() { $("home").classList.add("hidden"); $("app").classList.remove("hidden"); $("panel").classList.add("hidden"); }
function backToDashboard() {
  stopPolling(); $("panel").classList.add("hidden"); $("app").classList.remove("hidden");
}
function stopPolling() { if (pollTimer) clearInterval(pollTimer); pollTimer = null; }
function openPanel(name) {
  $("app").classList.add("hidden"); $("panel").classList.remove("hidden");
  stopPolling();
  const content = $("panel-content");
  if (name === "mood") renderMood(content);
  if (name === "journal") renderJournal(content);
  if (name === "reflection") renderReflection(content);
  if (name === "support") renderSupport(content);
}
function card(title, subtitle, body) {
  return `<div class="panel-card"><span class="eyebrow">MENTE EM FOCO</span><h2>${title}</h2><p class="muted">${subtitle}</p>${body}</div>`;
}
function renderMood(el) {
  const moods = [["Feliz","😊"],["Tranquilo(a)","😌"],["Ansioso(a)","😰"],["Triste","😔"],["Frustrado(a)","😣"],["Sobrecarregado(a)","😵"],["Prefiro não dizer","🌿"]];
  el.innerHTML = card("Termômetro emocional","Reconhecer o que sentimos pode ser um primeiro passo para compreender nossas necessidades.",`
    <p><b>Como você está se sentindo agora?</b></p><div class="choices">${moods.map(([m,e])=>`<button class="choice" data-mood="${m}" onclick="selectMood(this,'${m}')"><span>${e}</span><small>${m}</small></button>`).join("")}</div>
    <button class="btn primary" onclick="saveMood()">Salvar registro</button><p class="muted" style="font-size:12px">Registro temporário, apagado ao encerrar esta sessão.</p>`);
}
function selectMood(btn,mood){document.querySelectorAll(".choice").forEach(x=>x.classList.remove("selected"));btn.classList.add("selected");selectedMood=mood;}
async function saveMood(){
  if(!selectedMood){toast("Selecione uma emoção.");return;}
  const r=await api("/api/journal",{method:"POST",body:JSON.stringify({mood:selectedMood,note:"Registro do termômetro emocional."})});
  if(r.ok){toast("Emoção registrada temporariamente.");selectedMood="";}else toast(r.error||"Não foi possível salvar.");
}
function renderJournal(el) {
  el.innerHTML = card("Diário emocional","Escreva sobre seu dia, seus sentimentos ou algo que gostaria de compreender melhor.",`
    <label><b>Como você está se sentindo?</b></label><select id="journalMood" class="field"><option>Feliz</option><option>Tranquilo(a)</option><option>Ansioso(a)</option><option>Triste</option><option>Frustrado(a)</option><option>Sobrecarregado(a)</option><option>Prefiro não dizer</option></select>
    <label><b>O que gostaria de registrar?</b></label><textarea id="journalNote" class="field" maxlength="1000" placeholder="Escreva no seu próprio ritmo..."></textarea>
    <button class="btn primary" onclick="saveJournal()">Salvar no diário</button>
    <div id="journalEntries" style="margin-top:20px"></div>
    <p class="muted" style="font-size:12px">Seus registros ficam temporariamente nesta sessão e são apagados ao encerrá-la.</p>`);
  loadJournal();
}
async function saveJournal(){
  const mood=$("journalMood").value, note=$("journalNote").value.trim();
  if(!note){toast("Escreva algo antes de salvar.");return;}
  const r=await api("/api/journal",{method:"POST",body:JSON.stringify({mood,note})});
  if(r.ok){$("journalNote").value="";toast("Registro salvo temporariamente.");loadJournal();}else toast(r.error||"Erro ao salvar.");
}
async function loadJournal(){
  const r=await api("/api/journal");
  if(!r.entries)return;
  $("journalEntries").innerHTML="<h3>Registros desta sessão</h3>"+(r.entries.length?r.entries.map(x=>`<div class="entry"><b>${escapeHtml(x.mood)}</b><small class="muted"> • ${x.time}</small><p>${escapeHtml(x.note)}</p></div>`).join(""):"<p class='muted'>Nenhum registro ainda.</p>");
}
function renderReflection(el) {
  const questions=["O que aconteceu para despertar esse sentimento?","Que pensamentos passaram pela sua cabeça nessa situação?","Existe outra maneira de interpretar o que aconteceu?","O que estava ao seu alcance naquele momento?","O que poderia ajudar você a cuidar de si agora?"];
  el.innerHTML=card("Espaço de reflexão","Perguntas educativas inspiradas em práticas de autoconhecimento. Não são uma avaliação ou diagnóstico psicológico.",`
    <div>${questions.map((q,i)=>`<div class="reflection-q"><b>${i+1}.</b> ${q}</div>`).join("")}</div>
    <div class="notice">Não existe resposta certa. Você pode refletir mentalmente ou escrever no seu diário.</div>
    <button class="btn primary" onclick="openPanel('journal')">Ir para meu diário</button>`);
}
function renderSupport(el) {
  el.innerHTML=card("Rede de acolhimento","Escolha como deseja participar. Você receberá um identificador temporário, sem precisar informar seu nome.",`
    <div class="choices">
      <button class="choice" onclick="joinChat('student')"><span>💬</span><small>Preciso conversar</small></button>
      <button class="choice" onclick="joinChat('listener')"><span>♡</span><small>Quero ouvir alguém</small></button>
    </div>
    <div id="chatArea"></div>
    <div class="notice">Os ouvintes são colegas voluntários, não profissionais de saúde. Em uma situação de risco, procure também um adulto de confiança ou ajuda profissional. CVV: 188, 24 horas.</div>`);
}
async function api(url, options={}) {
  options.headers={...(options.headers||{}),"Content-Type":"application/json"};
  try { const res=await fetch(url,{...options,credentials:"same-origin"}); return await res.json(); }
  catch(e){return {error:"Não foi possível conectar ao servidor."};}
}
async function joinChat(role){
  const r=await api("/api/join",{method:"POST",body:JSON.stringify({role})});
  if(!r.ok){toast(r.error||"Não foi possível entrar.");return;}
  $("chatArea").innerHTML=`<div class="notice success">Identificador anônimo criado. Procurando alguém disponível...</div><div id="chatStatus" class="muted">Aguardando conexão com ${role==="student"?"um ouvinte":"um estudante"}.</div><div id="chatMessages" class="chat-box"></div><form class="chat-form" onsubmit="sendChat(event)"><input id="chatInput" class="field" maxlength="1000" placeholder="Escreva sua mensagem..." autocomplete="off"><button class="btn primary">Enviar</button></form><button class="back-link" style="margin-top:18px" onclick="endChat()">Encerrar atendimento e apagar dados</button>`;
  pollTimer=setInterval(checkChat,1500);checkChat();
}
async function checkChat(){
  const s=await api("/api/status");
  if(s.error){stopPolling();$("chatStatus").textContent=s.error;return;}
  if(s.connected){$("chatStatus").textContent="Conexão estabelecida. Converse com respeito e acolhimento.";loadMessages();}
  else $("chatStatus").textContent="Procurando alguém disponível... Esta tela pode permanecer aberta enquanto aguarda.";
}
async function loadMessages(){
  const r=await api("/api/messages");if(!r.messages)return;
  if(r.messages.length===lastMessageCount)return;lastMessageCount=r.messages.length;
  const box=$("chatMessages");if(!box)return;
  box.innerHTML=r.messages.map(m=>`<div class="bubble ${m.mine?"mine":""}">${escapeHtml(m.body)}<time>${m.time}</time></div>`).join("");
  box.scrollTop=box.scrollHeight;
  if(r.messages.some(m=>m.risk)) showRiskAlert();
}
async function sendChat(event){
  event.preventDefault();const input=$("chatInput"),body=input.value.trim();if(!body)return;
  const r=await api("/api/messages",{method:"POST",body:JSON.stringify({body})});
  if(r.ok){input.value="";await loadMessages();if(r.risk)showRiskAlert();}
  else {toast(r.error||"Mensagem não enviada.");if(r.blocked)showSafetyNotice();}
}
function showSafetyNotice(){const area=$("chatArea");const n=document.createElement("div");n.className="notice error";n.textContent="Mensagem não enviada. Mantenha uma conversa respeitosa, sem ofensas ou discriminação.";area.prepend(n);}
function showRiskAlert(){
  const area=$("chatArea");if(document.getElementById("riskAlert"))return;
  const n=document.createElement("div");n.id="riskAlert";n.className="notice";n.innerHTML="<b>Você merece apoio.</b><br>Se você estiver em perigo ou precisar de ajuda urgente, procure um adulto de confiança ou um serviço profissional. O CVV oferece apoio gratuito pelo telefone <b>188</b>, 24 horas, e em <a href='https://www.cvv.org.br/' target='_blank' rel='noopener'>cvv.org.br</a>.";
  area.prepend(n);
}
async function endChat(){
  stopPolling();await api("/api/leave",{method:"POST",body:"{}"});lastMessageCount=0;
  $("chatArea").innerHTML="<div class='notice success'>Atendimento encerrado. Os dados temporários desta conversa foram apagados.</div>";
}
function escapeHtml(s){return String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));}
