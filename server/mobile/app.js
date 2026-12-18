(function(){
const $=s=>document.querySelector(s);
const S={token:localStorage.getItem('tk')||'',me:null,classe:null,eleves:[],eleve:null,bim:'Bimestre 1',mat:[],tab:'notes'};
const P=Object.assign({etab:'ENOUMECO',coef:true,total:true,dec:2,mat:true},JSON.parse(localStorage.getItem('prefs')||'{}'));
const esc=t=>String(t==null?'':t).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const num=v=>{const n=parseFloat(String(v==null?'':v).replace(',','.'));return isNaN(n)?null:n;};
const fmt=n=>n==null?'':(Math.round(n*100)/100).toFixed(P.dec).replace('.',',');
function toast(t){const d=document.createElement('div');d.className='toast';d.textContent=t;document.body.appendChild(d);setTimeout(()=>d.remove(),2200);}
async function api(path,opt){
  opt=opt||{};const h=Object.assign({},opt.headers||{});
  if(S.token)h.Authorization='Bearer '+S.token;
  const r=await fetch(path,Object.assign({},opt,{headers:h}));
  if(r.status===401){logout();throw new Error('Session expirée, reconnectez-vous.');}
  if(!r.ok){let m='Erreur '+r.status;try{const j=await r.json();m=j.detail||m;}catch(e){}throw new Error(typeof m==='string'?m:JSON.stringify(m));}
  return r.json();
}
function logout(){S.token='';S.me=null;localStorage.removeItem('tk');vLogin();}
function vLogin(err){
  $('#app').innerHTML='<div class="login"><img class="logo" src="icons/logo.png" alt=""><h1>ENOUMECO</h1><p class="sub">Espace enseignants</p>'+
  '<form id="f"><label>Matricule</label><input id="u" autocomplete="username" autocapitalize="off" required>'+
  '<label>Mot de passe</label><input id="p" type="password" autocomplete="current-password" required>'+
  '<div class="err">'+esc(err||'')+'</div><button id="go" class="primary">Se connecter</button></form></div>';
  $('#f').onsubmit=async e=>{
    e.preventDefault();$('#go').disabled=true;
    try{
      const b=new URLSearchParams({username:$('#u').value.trim(),password:$('#p').value});
      const r=await fetch('/api/auth/login',{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded'},body:b});
      const j=await r.json().catch(()=>({}));
      if(!r.ok)throw new Error(j.detail||'Connexion impossible');
      S.token=j.access_token;localStorage.setItem('tk',S.token);await boot();
    }catch(x){vLogin(x.message);}
  };
}
async function boot(){
  try{S.me=await api('/api/mobile/me');try{S.me.onglets=await api('/api/mobile/onglets');}catch(e){S.me.onglets=['Notes','Param\u00e9trage','Aper\u00e7u'];}}
  catch(x){S.token='';localStorage.removeItem('tk');vLogin(x.message);return;}
  shell();
}
const ONGLETS=[['notes','Notes','\u{1F4DD}'],['param','Param\u00e9trage','\u2699\uFE0F'],['apercu','Aper\u00e7u','\u{1F441}\uFE0F']];
const nz=t=>String(t||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
function ongletsPermis(){
  const ok=((S.me&&S.me.onglets)||[]).map(nz);
  return ONGLETS.filter(o=>ok.indexOf(nz(o[1]))>=0);
}
function navHtml(){return ongletsPermis().map(o=>'<button data-t="'+o[0]+'">'+o[2]+'<span>'+o[1]+'</span></button>').join('');}
function shell(){
  $('#app').innerHTML='<header><img src="icons/logo.png" alt=""><div><b>ENOUMECO</b><small>'+esc(S.me.full_name||S.me.username)+'</small></div><button id="out">Quitter</button></header><main id="v"></main>'+
  '<nav>'+navHtml()+'</nav>';
  $('#out').onclick=logout;
  document.querySelectorAll('nav button').forEach(b=>b.onclick=()=>{S.tab=b.dataset.t;show();});
  show();
}
async function chargerAnnees(){
  if(S.anneesOk)return;S.anneesOk=true;S.annees=S.annees||[];
  try{S.annees=await api('/api/mobile/annees');}catch(x){S.annees=[];}
  if(!S.anneeId&&S.annees.length){const a=S.annees.find(y=>y.is_active)||S.annees[0];S.anneeId=String(a.id);}
}
async function show(){
  await chargerAnnees();
  const pp=ongletsPermis();
  if(!pp.length){$('#v').innerHTML='<p class="err" style="padding:12px">Aucun onglet n\u2019est autoris\u00e9 pour votre compte. Contactez l\u2019administrateur.</p>';return;}
  if(!pp.some(o=>o[0]===S.tab))S.tab=pp[0][0];
  document.querySelectorAll('nav button').forEach(b=>b.classList.toggle('on',b.dataset.t===S.tab));
  ({notes:vNotes,param:vParam,apercu:vApercu})[S.tab]();
}
function selHtml(withBim){
  const co=S.me.classes.map(c=>'<option value="'+c.id+'"'+(S.classe&&S.classe.id==c.id?' selected':'')+'>'+esc(c.nom)+'</option>').join('');
  const el=S.eleves.map(e=>'<option value="'+e.id+'"'+(S.eleve&&S.eleve.id==e.id?' selected':'')+'>'+esc(e.nom+' '+e.prenom)+'</option>').join('');
  const bi=[1,2,3,4,5].map(i=>'<option'+(S.bim==='Bimestre '+i?' selected':'')+'>Bimestre '+i+'</option>').join('');
  const an=(S.annees||[]).map(y=>'<option value="'+y.id+'"'+(String(S.anneeId)===String(y.id)?' selected':'')+'>'+esc(y.libelle)+'</option>').join('');
  return '<section class="card sel"><label>Année scolaire</label><select id="sa">'+an+'</select><label>Classe</label><select id="sc"><option value="">— Choisir —</option>'+co+'</select>'+
  '<label>Élève</label><select id="se"><option value="">— Choisir —</option>'+el+'</select>'+
  (withBim?'<label>Bimestre</label><select id="sb">'+bi+'</select>':'')+'</section>';
}
function anneeQs(){return S.anneeId?'&annee_id='+encodeURIComponent(S.anneeId):'';}
function bindSel(redo){
  $('#sa').onchange=async e=>{S.anneeId=e.target.value;S.eleve=null;S.eleves=[];if(S.classe){try{S.eleves=await api('/api/mobile/eleves?classe_id='+S.classe.id+anneeQs());}catch(x){alert(x.message);}}redo();};
  $('#sc').onchange=async e=>{
    S.classe=S.me.classes.find(c=>c.id==e.target.value)||null;S.eleve=null;S.eleves=[];S.mat=[];
    if(S.classe){try{
      S.eleves=await api('/api/mobile/eleves?classe_id='+S.classe.id+anneeQs());
      S.mat=await api('/api/mobile/classes/'+S.classe.id+'/matieres');
    }catch(x){alert(x.message);}}
    redo();
  };
  $('#se').onchange=e=>{S.eleve=S.eleves.find(x=>x.id==e.target.value)||null;redo();};
  const b=$('#sb');if(b)b.onchange=e=>{S.bim=e.target.value;redo();};
}
const TYPES=['Devoir','Interrogation','Composition'];
const f2=n=>String(Math.round(n*100)/100).replace('.',',');
function dateFr(s){const m=/^(\d{4})-(\d{2})-(\d{2})/.exec(s||'');return m?m[3]+'/'+m[2]+'/'+m[1]:esc(s||'');}
async function vNotes(){
  const v=$('#v');
  v.innerHTML='<section class="card"><label>Matricule</label><div class="row"><div><input id="dm" autocapitalize="off" autocomplete="off" placeholder="Ex : 4638" value="'+esc(S.eleve?S.eleve.matricule:'')+'"></div><div style="flex:0 0 56px;align-self:flex-end"><button id="dg" class="primary" style="margin:0;padding:10px">🔍</button></div></div></section>'+selHtml(false)+'<div id="grid"></div>';
  bindSel(vNotes);
  const rech=async()=>{
    const mt=$('#dm').value.trim().toLowerCase();if(!mt)return;
    const g=$('#grid');g.innerHTML='<p class="muted">Recherche…</p>';
    let trouve=null,cl=null;
    try{
      for(const c of S.me.classes){
        const l=await api('/api/mobile/eleves?classe_id='+c.id+'&search='+encodeURIComponent(mt));
        const ok=x=>String(x.matricule||'').trim().toLowerCase()===mt;
        const e=l.find(x=>ok(x)&&String(x.school_year_id)===String(S.anneeId))||l.find(ok);
        if(e){trouve=e;cl=c;break;}
      }
      if(!trouve){g.innerHTML='<p class="err">Matricule introuvable dans vos classes.</p>';return;}
      if(trouve.school_year_id)S.anneeId=String(trouve.school_year_id);
      S.classe=cl;
      S.eleves=await api('/api/mobile/eleves?classe_id='+cl.id+anneeQs());
      S.eleve=S.eleves.find(x=>x.id===trouve.id)||trouve;
      S.mat=await api('/api/mobile/classes/'+cl.id+'/matieres');
    }catch(x){alert(x.message);return;}
    vNotes();
  };
  $('#dg').onclick=rech;
  $('#dm').addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();rech();}});
  if(!S.eleve||!S.classe)return;
  const g=$('#grid');
  if(S.devEleve!==S.eleve.id){S.devEleve=S.eleve.id;S.devSel=null;S.devL=null;S.devF={type:TYPES[0],mat:'',note:''};}
  if(!S.devL){
    g.innerHTML='<p class="muted">Chargement…</p>';
    try{S.devL=await api('/api/mobile/devoirs?student_id='+S.eleve.id);}
    catch(x){g.innerHTML='<p class="err">'+esc(x.message)+'</p>';return;}
  }
  if(estMaternelle(S.classe)){dessinerMaternelle();return;}
  dessinerDevoirs();
}
function estMaternelle(c){
  if(!c)return false;
  if(c.maternelle===true)return true;
  var t=String((c.nom||'')+' '+(c.niveau||'')).toLowerCase();
  return /matern|petite section|moyenne section|grande section|(^|\s)(ps|ms|gs)(\s|$)/.test(t);
}
async function dessinerMaternelle(){
  const g=$('#grid');if(!g)return;
  const e=S.eleve;
  if(!S.mbim)S.mbim=S.bim;
  if(!S.mat||!S.mat.length){try{S.mat=await api('/api/mobile/classes/'+S.classe.id+'/matieres');}catch(x){g.innerHTML='<p class="err">'+esc(x.message)+'</p>';return;}}
  const bims=[1,2,3,4,5].map(i=>'Bimestre '+i);
  const opt=(arr,s)=>arr.map(x=>'<option value="'+esc(x)+'"'+(x===s?' selected':'')+'>'+esc(x)+'</option>').join('');
  let exist={};
  try{(await api('/api/mobile/eleves/'+e.id+'/notes?bimestre='+encodeURIComponent(S.mbim))).forEach(n=>{if(n.niveau)exist[n.matiere]=n.niveau;});}catch(_){}
  const NIV=['E','A','B','C'];
  let h='<section class="card"><p style="margin:0 0 4px"><b>'+esc(e.nom+' '+e.prenom)+'</b><br><small>Classe : '+esc(S.classe.nom)+' — Maternelle</small></p>'+
    '<label>Bimestre</label><select id="mb">'+opt(bims,S.mbim)+'</select></section>'+
    '<section class="card"><b>Niveaux par matière</b><small> E = Non acquis · A = Acquis · B = En cours · C = À renforcer</small>';
  S.mat.forEach(m=>{
    const mat=m.matiere,cur=exist[mat]||'';
    h+='<label>'+esc(mat)+'</label><select class="mn" data-mat="'+esc(mat)+'"><option value="">—</option>'+
       NIV.map(v=>'<option value="'+v+'"'+(v===cur?' selected':'')+'>'+v+'</option>').join('')+'</select>';
  });
  h+='<button id="me" class="primary">Enregistrer les niveaux</button></section>';
  g.innerHTML=h;
  $('#mb').onchange=ev=>{S.mbim=ev.target.value;dessinerMaternelle();};
  $('#me').onclick=async()=>{
    const notes=[];
    g.querySelectorAll('.mn').forEach(s=>notes.push({matiere:s.dataset.mat,niveau_developpement:s.value||null}));
    const b=$('#me');b.disabled=true;
    try{
      await api('/api/mobile/eleves/'+e.id+'/notes',{method:'POST',headers:{'Content-Type':'application/json'},
        body:JSON.stringify({bimestre:S.mbim,notes:notes})});
      toast('Niveaux enregistrés.');dessinerMaternelle();
    }catch(x){alert(x.message);}
    finally{b.disabled=false;}
  };
}
function dessinerDevoirs(){
  const g=$('#grid');if(!g)return;
  const e=S.eleve,F=S.devF,sel=S.devSel,annee=String(S.anneeId||'');
  const J={'Content-Type':'application/json'};
  const opt=(arr,s)=>arr.map(x=>'<option value="'+esc(x)+'"'+(x===s?' selected':'')+'>'+esc(x)+'</option>').join('');
  const mats=S.mat.map(m=>m.matiere);
  if(!F.mat)F.mat=mats[0]||'';else if(mats.indexOf(F.mat)<0)mats.unshift(F.mat);
  const bims=[1,2,3,4,5].map(i=>'Bimestre '+i);
  let h='<section class="card"><p style="margin:0 0 4px"><b>'+esc(e.nom+' '+e.prenom)+'</b><br><small>Classe : '+esc(S.classe.nom)+' — Matricule : '+esc(e.matricule)+'</small></p>'+
    '<label>Bimestre</label><select id="db">'+opt(bims,S.bim)+'</select>'+
    '<label>Type de contrôle</label><select id="dt">'+opt(TYPES,F.type)+'</select>'+
    '<label>Matière</label><select id="dx">'+opt(mats,F.mat)+'</select>'+
    '<label>Note /10</label><input id="dn" inputmode="decimal" placeholder="Ex : 7,5" value="'+esc(F.note)+'">'+
    '<button id="de" class="primary"'+(sel?' disabled':'')+'>Enregistrer</button>'+
    '<div class="bar"><button id="dmo" class="sec"'+(sel?'':' disabled')+'>Modifier</button><button id="ds" class="sec danger"'+(sel?'':' disabled')+'>Supprimer</button><button id="dnv" class="sec">Nouveau</button></div></section>';
  const L=(S.devL||[]).filter(l=>!annee||String(l.school_year_id)===annee);
  L.sort((a,b)=>{
    const ka=String(a.matiere||'').toLowerCase(),kb=String(b.matiere||'').toLowerCase();
    if(ka!==kb)return ka<kb?-1:1;
    if(a.bimestre!==b.bimestre)return a.bimestre<b.bimestre?-1:1;
    const ta=TYPES.indexOf(a.type_controle),tb=TYPES.indexOf(b.type_controle);
    if(ta!==tb)return ta-tb;
    return a.id-b.id;
  });
  let lh='';
  if(!L.length){lh='<p class="muted">Aucun contrôle enregistré pour cette année.</p>';}
  else{
    let cur=null,notes=[];
    const fin=()=>{
      if(cur===null)return;
      const t=notes.reduce((s,x)=>s+x,0);
      lh+='<div class="ln tot"><span>Total : <b>'+f2(t)+'</b></span><span>Moyenne : <b>'+f2(t/notes.length)+'</b> /10</span></div></section>';
    };
    L.forEach(l=>{
      const k=String(l.matiere||'').toLowerCase()+'|'+l.bimestre;
      if(k!==cur){fin();cur=k;notes=[];lh+='<section class="card grp"><b>'+esc(l.matiere)+'</b> <small>— '+esc(l.bimestre)+'</small>';}
      const nv=Number(l.note)||0;notes.push(nv);
      lh+='<div class="ln'+(sel===l.id?' on':'')+'" data-id="'+l.id+'"><span>'+esc(l.type_controle)+' <small>'+dateFr(l.date_controle)+'</small></span><b>'+f2(nv)+'</b></div>';
    });
    fin();
  }
  g.innerHTML=h+lh;
  const nouveau=()=>{S.devSel=null;F.note='';dessinerDevoirs();};
  const payload=()=>{
    if(!F.mat){alert('Choisissez la matière.');return null;}
    const t=String(F.note||'').trim();
    if(t===''){alert('Saisissez la note.');return null;}
    if(!/^\d+([.,]\d+)?$/.test(t)){alert(/^-/.test(t)?'La note ne peut pas être négative.':"La note saisie n'est pas valide.");return null;}
    const n=num(t);
    if(n>10){alert('La note ne peut pas être supérieure à 10.');return null;}
    return{student_id:e.id,matricule:String(e.matricule||''),school_year_id:S.anneeId?parseInt(S.anneeId,10):null,bimestre:S.bim,type_controle:F.type,matiere:F.mat,note:n};
  };
  const doublon=(p,ign)=>(S.devL||[]).some(l=>l.id!==ign&&String(l.school_year_id)===String(p.school_year_id)&&l.bimestre===p.bimestre&&l.type_controle===p.type_controle&&String(l.matiere||'').toLowerCase()===p.matiere.toLowerCase());
  const MSGD='Ce contrôle existe déjà pour cette matière (même type, bimestre et année). Sélectionnez-le dans la liste pour le modifier.';
  const act=async(fn,msg)=>{
    try{await fn();S.devL=await api('/api/mobile/devoirs?student_id='+e.id);S.devSel=null;F.note='';dessinerDevoirs();toast(msg);}
    catch(x){alert(x.message);}
  };
  $('#db').onchange=ev=>{S.bim=ev.target.value;};
  $('#dt').onchange=ev=>{F.type=ev.target.value;};
  $('#dx').onchange=ev=>{F.mat=ev.target.value;};
  $('#dn').oninput=ev=>{F.note=ev.target.value;};
  $('#de').onclick=()=>{
    const p=payload();if(!p)return;
    if(doublon(p,null)){alert(MSGD);return;}
    act(()=>api('/api/mobile/devoirs',{method:'POST',headers:J,body:JSON.stringify(p)}),'Note enregistrée');
  };
  $('#dmo').onclick=()=>{
    if(!S.devSel)return;
    const p=payload();if(!p)return;
    if(doublon(p,S.devSel)){alert(MSGD);return;}
    act(()=>api('/api/mobile/devoirs/'+S.devSel,{method:'PUT',headers:J,body:JSON.stringify(p)}),'Note modifiée');
  };
  $('#ds').onclick=()=>{
    if(!S.devSel)return;
    if(!confirm('Supprimer cette note ?'))return;
    act(()=>api('/api/mobile/devoirs/'+S.devSel,{method:'DELETE'}),'Note supprimée');
  };
  $('#dnv').onclick=nouveau;
  g.querySelectorAll('.ln[data-id]').forEach(r=>r.onclick=()=>{
    const l=(S.devL||[]).find(x=>String(x.id)===r.dataset.id);if(!l)return;
    if(S.devSel===l.id){nouveau();return;}
    S.devSel=l.id;S.bim=l.bimestre;F.type=l.type_controle;F.mat=l.matiere;F.note=f2(Number(l.note)||0);
    dessinerDevoirs();
  });
}
function vParam(){
  $('#v').innerHTML='<section class="card"><b>Affichage du bulletin</b><p class="muted" style="text-align:left">Ces réglages sont mémorisés sur ce téléphone.</p>'+
  '<label>Nom de l\'établissement</label><input id="pe" value="'+esc(P.etab)+'">'+
  '<div class="chk"><input type="checkbox" id="pc"'+(P.coef?' checked':'')+'><span>Afficher les coefficients</span></div>'+
  '<div class="chk"><input type="checkbox" id="pt"'+(P.total?' checked':'')+'><span>Afficher les totaux</span></div>'+
  '<div class="chk"><input type="checkbox" id="pm"'+(P.mat?' checked':'')+'><span>Afficher le matricule</span></div>'+
  '<label>Décimales</label><select id="pd"><option'+(P.dec==1?' selected':'')+'>1</option><option'+(P.dec==2?' selected':'')+'>2</option></select></section>';
  const sv=()=>{P.etab=$('#pe').value||'ENOUMECO';P.coef=$('#pc').checked;P.total=$('#pt').checked;P.mat=$('#pm').checked;P.dec=parseInt($('#pd').value,10);localStorage.setItem('prefs',JSON.stringify(P));};
  ['pe','pc','pt','pm','pd'].forEach(i=>$('#'+i).addEventListener('change',()=>{sv();toast('Réglages enregistrés');}));
  infosParam();
}
const PHR={"felicitations": ["Excellent bimestre. L'élève fait preuve de curiosité, de rigueur et d'une grande autonomie dans son travail.", "Très bons résultats dans l'ensemble. Félicitations pour ce sérieux et cette participation active en classe.", "Un bimestre remarquable. L'élève assimile les notions avec aisance et aide volontiers ses camarades."], "encouragements": ["Bon bimestre. Le travail est régulier et l'attitude en classe est très positive. Continue ainsi.", "Ensemble satisfaisant. L'élève est attentif et appliqué, ce qui lui permet de progresser régulièrement.", "Des résultats encourageants. Poursuis tes efforts de concentration pour gagner encore en précision.", "Bimestre en progrès. Les efforts fournis commencent à porter leurs fruits, il faut continuer sur cette lancée.", "Des résultats encore un peu justes, mais une réelle bonne volonté. Prends confiance en toi et n'hésite pas à poser des questions.", "L'élève est volontaire mais rencontre encore quelques difficultés de lecture et de compréhension. Il faut poursuivre le travail régulier à la maison."], "avertissements": ["Des capacités certaines, mais les résultats sont freinés par un manque d'attention et de nombreux bavardages.", "Bimestre fragile. L'élève doit apprendre à canaliser son énergie et à mieux écouter les consignes pour progresser.", "Le travail manque de régularité et de soin. Une attitude plus sérieuse en classe est attendue au prochain bimestre.", "Bimestre difficile. L'élève peine à suivre le rythme de la classe et a besoin d'un accompagnement renforcé pour consolider les bases.", "Des acquis encore trop fragiles malgré une bonne attitude. Un soutien ciblé sera mis en place pour l'aider à surmonter ses blocages."]};
async function infosParam(){
  let d=$('#ib');if(!d){d=document.createElement('div');d.id='ib';$('#v').appendChild(d);}
  d.innerHTML='<section class="card"><b>Informations du bulletin (par élève)</b><p class="muted" style="text-align:left">Choisissez la classe, l\'élève et le bimestre.</p></section>'+selHtml(true)+'<div id="ibf"></div>';
  bindSel(infosParam);
  if(!S.eleve||!S.classe)return;
  const f=$('#ibf');f.innerHTML='<p class="muted">Chargement…</p>';
  let inf={};
  try{inf=await api('/api/mobile/eleves/'+S.eleve.id+'/bulletin-infos?bimestre='+encodeURIComponent(S.bim));}
  catch(x){f.innerHTML='<p class="err">'+esc(x.message)+'</p>';return;}
  f.innerHTML='<section class="card">'+
  '<label>Présences possibles</label><input id="ip2" inputmode="numeric" placeholder="Ex : 20" value="'+esc(inf.presences_possibles||'')+'">'+
  '<label>Absences</label><input id="ia2" inputmode="numeric" placeholder="Ex : 2" value="'+esc(inf.absences||'')+'">'+
  '<div class="chk"><input type="checkbox" id="cf2"'+(inf.felicitations?' checked':'')+'><span>Félicitations</span></div>'+
  '<div class="chk"><input type="checkbox" id="ce2"'+(inf.encouragement?' checked':'')+'><span>Encouragements</span></div>'+
  '<div class="chk"><input type="checkbox" id="ca2"'+(inf.avertissement?' checked':'')+'><span>Avertissements</span></div>'+
  '<label>Observations du conseil</label><select id="io2" style="width:100%"></select>'+
  '<button id="isv" class="primary">Enregistrer</button></section>';
  let choisie=inf.observations_conseil||'';
  const maj=()=>{
    const sel=$('#io2');
    const ph=[].concat($('#cf2').checked?PHR.felicitations:[],$('#ce2').checked?PHR.encouragements:[],$('#ca2').checked?PHR.avertissements:[]);
    if(ph.indexOf(choisie)<0)choisie='';
    sel.innerHTML='<option value=""></option>'+ph.map(p=>'<option value="'+esc(p)+'"'+(p===choisie?' selected':'')+'>'+esc(p)+'</option>').join('');
    sel.title=choisie;
  };
  maj();
  $('#io2').onchange=e=>{choisie=e.target.value;e.target.title=choisie;};
  ['cf2','ce2','ca2'].forEach(i=>{$('#'+i).onchange=maj;});
  $('#isv').onclick=async()=>{
    const b=$('#isv');b.disabled=true;
    try{
      await api('/api/mobile/eleves/'+S.eleve.id+'/bulletin-infos',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({bimestre:S.bim,absences:$('#ia2').value,presences_possibles:$('#ip2').value,observations_conseil:choisie,felicitations:$('#cf2').checked,encouragement:$('#ce2').checked,avertissement:$('#ca2').checked})});
      toast('Informations enregistrées');
    }catch(x){alert(x.message);}
    b.disabled=false;
  };
}
async function vApercu(){
  $('#v').innerHTML=selHtml(false)+'<div id="ap"></div>';bindSel(vApercu);
  if(!S.eleve||!S.classe)return;
  const mater=estMaternelle(S.classe);
  const a=$('#ap');a.innerHTML='<p class="muted">Chargement…</p>';
  try{
    const res=await Promise.all([1,2,3,4,5].map(i=>api('/api/mobile/eleves/'+S.eleve.id+'/notes?bimestre='+encodeURIComponent('Bimestre '+i))));
    const e=S.eleve;
    let h='<section class="card bul"><div class="bh"><img src="icons/logo.png" alt=""><div><b>'+esc(P.etab)+'</b><div>Bulletin de notes</div></div></div>'+
    '<p><b>'+esc(e.nom+' '+e.prenom)+'</b><br>Classe : '+esc(S.classe.nom)+' — Année : '+esc(e.annee)+(P.mat?'<br>Matricule : '+esc(e.matricule):'')+'</p>';
    const APPR={A:'Acquis',B:"En cours d'acquisition",C:'À renforcer',E:'Non acquis'};
    let vide=true;
    res.forEach((lst,i)=>{
      if(!lst.length)return;vide=false;
      if(mater){
        h+='<h3>Bimestre '+(i+1)+'</h3><table><tr><th>Matière</th><th>Niveau</th><th>Appréciation</th></tr>';
        lst.forEach(n=>{
          const v=String(n.niveau||'').toUpperCase();
          h+='<tr><td>'+esc(n.matiere)+'</td><td>'+esc(v)+'</td><td>'+esc(APPR[v]||'')+'</td></tr>';
        });
        h+='</table>';
      }else{
        let sn=0,sc=0;
        h+='<h3>Bimestre '+(i+1)+'</h3><table><tr><th>Matière</th><th>Note</th>'+(P.coef?'<th>Coef.</th>':'')+(P.total?'<th>Total</th>':'')+'</tr>';
        lst.forEach(n=>{
          const x=num(n.note),c=num(n.coefficient);if(x!=null&&c!=null){sn+=x*c;sc+=c;}
          h+='<tr><td>'+esc(n.matiere)+'</td><td>'+esc(n.niveau||fmt(x))+'</td>'+(P.coef?'<td>'+fmt(c)+'</td>':'')+(P.total?'<td>'+((x!=null&&c!=null)?fmt(x*c):'')+'</td>':'')+'</tr>';
        });
        h+='</table>'+(sc>0?'<p class="moy">Moyenne : <b>'+fmt(sn/sc)+'</b> /10</p>':'');
      }
    });
    if(vide)h+='<p class="muted">Aucune évaluation enregistrée pour cet élève.</p>';
    a.innerHTML=h+'</section><section class="card noprint"><label>Bimestre du PDF</label><select id="pdfb">'+[1,2,3,4,5].map(i=>'<option'+(S.bim==='Bimestre '+i?' selected':'')+'>Bimestre '+i+'</option>').join('')+'</select></section><button class="primary noprint" onclick="telechargerBulletinPdf(this)">Imprimer / enregistrer en PDF</button>';
  }catch(x){a.innerHTML='<p class="err">'+esc(x.message)+'</p>';}
}
async function telechargerBulletinPdf(btn){
  const bim=($('#pdfb')&&$('#pdfb').value)||S.bim;
  const old=btn.textContent;btn.disabled=true;btn.textContent='Génération du PDF…';
  try{
    const r=await fetch('/api/mobile/eleves/'+S.eleve.id+'/bulletin.pdf?bimestre='+encodeURIComponent(bim),{headers:{Authorization:'Bearer '+S.token}});
    if(!r.ok){let m='Erreur '+r.status;try{const j=await r.json();m=j.detail||m;}catch(_){}throw new Error(m);}
    const b=await r.blob();
    const nom='bulletin_'+(S.eleve.nom||'')+'_'+(S.eleve.prenom||'')+'_'+bim.replace(/\s+/g,'')+'.pdf';
    const f=new File([b],nom,{type:'application/pdf'});
    if(navigator.canShare&&navigator.canShare({files:[f]})){try{await navigator.share({files:[f],title:nom});return;}catch(e){if(e.name==='AbortError')return;}}
    const u=URL.createObjectURL(b);const a=document.createElement('a');a.href=u;a.download=nom;document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(u),60000);
  }catch(x){alert(x.message);}
  finally{btn.disabled=false;btn.textContent=old;}
}
window.telechargerBulletinPdf=telechargerBulletinPdf;
if(S.token)boot();else vLogin();
})();
