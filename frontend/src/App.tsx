import { useEffect, useRef, useState } from 'react';
import ReactMarkdown from 'react-markdown';
import { FileText, FileUp, Sparkles, Mic, FolderOpen, Search, Settings2, ArrowRight, ShieldCheck, Trash2, ExternalLink, X, Copy, Download, WandSparkles } from 'lucide-react';

type Doc = { id:string; name:string; size:number; addedAt:number; blob:Blob };
const DB='docuia-library', STORE='documents', MAX=25*1024*1024;
const API_BASE = ((import.meta as any).env?.VITE_API_BASE_URL || '').replace(/\/$/, '');
function dbOpen():Promise<IDBDatabase>{return new Promise((resolve,reject)=>{const r=indexedDB.open(DB,1);r.onupgradeneeded=()=>{if(!r.result.objectStoreNames.contains(STORE))r.result.createObjectStore(STORE,{keyPath:'id'});};r.onsuccess=()=>resolve(r.result);r.onerror=()=>reject(r.error);});}
async function getDocs():Promise<Doc[]>{const db=await dbOpen();return new Promise((resolve,reject)=>{const r=db.transaction(STORE,'readonly').objectStore(STORE).getAll();r.onsuccess=()=>{db.close();resolve((r.result as Doc[]).sort((a,b)=>b.addedAt-a.addedAt));};r.onerror=()=>{db.close();reject(r.error);};});}
async function saveDoc(doc:Doc){const db=await dbOpen();return new Promise<void>((resolve,reject)=>{const tx=db.transaction(STORE,'readwrite');tx.objectStore(STORE).put(doc);tx.oncomplete=()=>{db.close();resolve();};tx.onerror=()=>{db.close();reject(tx.error);};});}
async function removeDoc(id:string){const db=await dbOpen();return new Promise<void>((resolve,reject)=>{const tx=db.transaction(STORE,'readwrite');tx.objectStore(STORE).delete(id);tx.oncomplete=()=>{db.close();resolve();};tx.onerror=()=>{db.close();reject(tx.error);};});}

const intakeFields:Record<string,{key:string;label:string;placeholder:string}[]> = {
'Lettre administrative':[
{key:'organisation',label:'Organisation / expéditeur',placeholder:'Nom de la mairie, association ou service'},
{key:'destinataire',label:'Destinataire',placeholder:'Nom et fonction du destinataire'},
{key:'lieu',label:'Lieu concerné',placeholder:'Adresse ou lieu concerné'},
{key:'motif',label:'Motif précis',placeholder:'Pourquoi cette lettre est-elle nécessaire ?'},
{key:'date_effet',label:'Date d’effet / période',placeholder:'Date de début et de fin, si connue'},
{key:'reference',label:'Référence juridique ou administrative',placeholder:'Texte applicable ou décision (facultatif)'}],
'Rapport':[
{key:'organisation',label:'Organisation / service',placeholder:'Structure concernée'},
{key:'periode',label:'Période couverte',placeholder:'Ex. janvier à décembre 2026'},
{key:'public',label:'Public ou bénéficiaires',placeholder:'Personnes concernées'},
{key:'activites',label:'Activités et résultats',placeholder:'Actions, chiffres et résultats'},
{key:'difficultes',label:'Difficultés et recommandations',placeholder:'Contraintes et pistes proposées'}],
'Compte rendu':[
{key:'reunion',label:'Réunion / événement',placeholder:'Intitulé de la rencontre'},
{key:'date_lieu',label:'Date et lieu',placeholder:'Quand et où ?'},
{key:'participants',label:'Participants',placeholder:'Noms, fonctions ou structures'},
{key:'points',label:'Points abordés',placeholder:'Ordre du jour et échanges essentiels'},
{key:'decisions',label:'Décisions et prochaines étapes',placeholder:'Décisions, responsables et échéances'}],
'Discours':[
{key:'orateur',label:'Orateur et fonction',placeholder:'Qui prend la parole ?'},
{key:'audience',label:'Public / occasion',placeholder:'À qui et à quelle occasion ?'},
{key:'messages',label:'Messages essentiels',placeholder:'Idées et engagements à faire passer'},
{key:'duree',label:'Durée souhaitée',placeholder:'Ex. 5 minutes'}],
'Communiqué':[
{key:'organisation',label:'Organisation émettrice',placeholder:'Nom de la structure'},
{key:'date_lieu',label:'Date et lieu',placeholder:'Date et lieu du communiqué'},
{key:'faits',label:'Faits confirmés',placeholder:'Que s’est-il passé ?'},
{key:'position',label:'Position / annonce officielle',placeholder:'Ce que l’organisation souhaite annoncer'},
{key:'contact',label:'Contact presse',placeholder:'Nom, téléphone ou e-mail (facultatif)'}],
'Projet':[
{key:'porteur',label:'Structure porteuse',placeholder:'Organisation responsable'},
{key:'zone',label:'Zone d’intervention',placeholder:'Commune, quartier ou région'},
{key:'beneficiaires',label:'Bénéficiaires',placeholder:'Public cible et nombre estimé'},
{key:'objectifs',label:'Objectifs et activités',placeholder:'Objectifs et principales activités'},
{key:'budget',label:'Budget et durée',placeholder:'Montant estimé et calendrier'},
{key:'partenaires',label:'Partenaires',placeholder:'Partenaires techniques et financiers'}],
'Synthèse':[
{key:'source',label:'Document ou sujet à synthétiser',placeholder:'Précisez le contenu ou joignez le texte source'},
{key:'public',label:'Public destinataire',placeholder:'À qui s’adresse cette synthèse ?'},
{key:'longueur',label:'Longueur souhaitée',placeholder:'Ex. une page ou 10 points clés'},
{key:'priorites',label:'Éléments à privilégier',placeholder:'Messages, chiffres ou conclusions prioritaires'}],
'CV':[
{key:'identite',label:'Nom et coordonnées',placeholder:'Nom, ville, téléphone, e-mail'},
{key:'objectif',label:'Poste ou domaine visé',placeholder:'Emploi ou secteur ciblé'},
{key:'experience',label:'Expériences',placeholder:'Postes, structures et périodes'},
{key:'formation',label:'Formation',placeholder:'Diplômes, établissements et années'},
{key:'competences',label:'Compétences et langues',placeholder:'Compétences, qualités et langues'}]
};

const sizeText=(n:number)=>n<1048576?Math.round(n/1024)+' Ko':(n/1048576).toFixed(1)+' Mo';
async function apiError(response:Response){try{const data=await response.json();return data.detail||'Une erreur est survenue.';}catch{return 'Le serveur ne répond pas correctement.';}}
function saveTextFile(text:string,name:string){const blob=new Blob([text],{type:'text/plain;charset=utf-8'}),url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download=name;a.click();URL.revokeObjectURL(url);}

export default function App(){
 const picker=useRef<HTMLInputElement>(null),audioPicker=useRef<HTMLInputElement>(null);
 const [docs,setDocs]=useState<Doc[]>([]),[filter,setFilter]=useState(''),[notice,setNotice]=useState(''),[busy,setBusy]=useState(true);
 const [modal,setModal]=useState<'write'|'audio'|null>(null),[docType,setDocType]=useState('Rapport'),[subject,setSubject]=useState(''),[instructions,setInstructions]=useState(''),[tone,setTone]=useState('Professionnel'),[generated,setGenerated]=useState(''),[audioFile,setAudioFile]=useState<File|null>(null),[transcript,setTranscript]=useState(''),[working,setWorking]=useState(false),[apiErrorMessage,setApiErrorMessage]=useState(''),[intake,setIntake]=useState<Record<string,string>>({});
 useEffect(()=>{getDocs().then(setDocs).catch(()=>setNotice('Le stockage local est indisponible.')).finally(()=>setBusy(false));},[]);
 async function importFiles(list:FileList|null){if(!list)return;let count=0;const issues:string[]=[];for(const f of Array.from(list)){const ext=f.name.split('.').pop()?.toLowerCase();if(!['pdf','doc','docx','txt','md','csv'].includes(ext||'')){issues.push(f.name+': format non pris en charge');continue;}if(f.size>MAX){issues.push(f.name+': fichier supérieur à 25 Mo');continue;}try{await saveDoc({id:crypto.randomUUID(),name:f.name,size:f.size,addedAt:Date.now(),blob:f});count++;}catch{issues.push(f.name+': sauvegarde impossible');}}setDocs(await getDocs());setNotice((count?count+' fichier(s) sauvegardé(s) sur cet appareil. ':'Aucun fichier ajouté. ')+issues.join(' · '));if(picker.current)picker.current.value='';}
 async function deleteDoc(d:Doc){if(!confirm('Supprimer '+d.name+' de cet appareil ?'))return;await removeDoc(d.id);setDocs(await getDocs());setNotice('Document supprimé.');}
 function openDoc(d:Doc){const url=URL.createObjectURL(d.blob),a=document.createElement('a');a.href=url;a.target='_blank';a.rel='noopener';if(!d.name.toLowerCase().endsWith('.pdf'))a.download=d.name;document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),60000);}
 async function generate(){setApiErrorMessage('');if(subject.trim().length<3){setNotice('Décrivez le sujet du document.');return;}setWorking(true);setGenerated('');try{const res=await fetch(API_BASE+'/api/generate',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({document_type:docType,subject:subject.trim(),instructions:[instructions.trim(),...(intakeFields[docType]||[]).filter(f=>intake[f.key]?.trim()).map(f=>f.label+': '+intake[f.key].trim()),'Utilise précisément les informations fournies. N’invente aucun nom, fait, chiffre, date ou fondement juridique. Si une information essentielle manque, indique-la dans une courte section « Informations à compléter » plutôt que de créer des détails.'].filter(Boolean).join('\n\n'),tone})});if(!res.ok)throw new Error(await apiError(res));const data=await res.json();setGenerated(data.text||'');}catch(e){setApiErrorMessage(e instanceof Error?e.message:'Impossible de générer le document.');}finally{setWorking(false);}}
 async function transcribe(){setApiErrorMessage('');if(!audioFile){setNotice('Choisissez d’abord un fichier audio.');return;}setWorking(true);setTranscript('');try{const form=new FormData();form.append('file',audioFile);const res=await fetch(API_BASE+'/api/transcribe',{method:'POST',body:form});if(!res.ok)throw new Error(await apiError(res));const data=await res.json();setTranscript(data.text||'');}catch(e){setApiErrorMessage(e instanceof Error?e.message:'Impossible de transcrire cet audio.');}finally{setWorking(false);}}
 async function exportDocument(format:'docx'|'pdf'){try{setWorking(true);const res=await fetch(API_BASE+'/api/export/'+format,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({text:generated,filename:'document-docu-ia'})});if(!res.ok)throw new Error(await apiError(res));const blob=await res.blob();const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download='document-docu-ia.'+format;a.click();URL.revokeObjectURL(url);setNotice('Document '+format.toUpperCase()+' téléchargé.');}catch(e){setApiErrorMessage(e instanceof Error?e.message:'Export impossible.');}finally{setWorking(false);}}
 async function copyText(text:string){try{await navigator.clipboard.writeText(text);setNotice('Texte copié.');}catch{setNotice('Copie impossible sur ce navigateur.');}}
 const shown=docs.filter(d=>d.name.toLowerCase().includes(filter.toLowerCase()));
 return <main className="shell">
 <aside className="sidebar"><a className="brand"><span className="logo"><Sparkles/></span><span>DOCU<span className="accent">’IA</span><small>STUDIO DOCUMENTAIRE</small></span></a><p className="side-label">ESPACE DE TRAVAIL</p><button className="nav active"><FolderOpen/> Vue d’ensemble</button><button className="nav" onClick={()=>picker.current?.click()}><FileText/> Mes documents</button><button className="nav" onClick={()=>{setModal('audio');setTranscript('');}}><Mic/> Transcription audio</button><div className="side-bottom"><div className="secure"><ShieldCheck/> Vos documents restent sous votre contrôle.</div><button className="nav"><Settings2/> Paramètres</button></div></aside>
 <section className="main"><header className="top"><span>Espace de travail　/　<b>Vue d’ensemble</b></span><span>●　Version de démarrage</span></header><div className="content">
 <section className="hero"><div><span className="eyebrow">●　VOTRE ASSISTANT DOCUMENTAIRE</span><h1>Les idées prennent<br/><i>forme.</i></h1><p>Importez vos fichiers, préparez vos contenus et transformez vos documents avec l’aide de l’intelligence artificielle.</p></div><div className="hero-icon"><FileText size={65}/><Sparkles/></div></section>
 <div className="section-title"><div><small>COMMENCER</small><h2>Que souhaitez-vous faire ?</h2></div><span>01 / 03</span></div>
 <div className="cards"><button className="card" onClick={()=>picker.current?.click()}><span className="card-icon"><FileUp/></span><b>Importer un document</b><p>Ajoutez un PDF, un document Word ou un fichier texte (25 Mo maximum).</p><strong>Importer un fichier　<ArrowRight/></strong></button><button className="card" onClick={()=>{setModal('write');setGenerated('');}}><span className="card-icon purple"><Sparkles/></span><b>Créer avec l’IA</b><p>Préparez un courrier, un rapport, un compte rendu ou une synthèse.</p><strong>Rédiger un document　<ArrowRight/></strong></button><button className="card" onClick={()=>{setModal('audio');setTranscript('');}}><span className="card-icon blue"><Mic/></span><b>Transcrire un audio</b><p>Transformez vos enregistrements en texte structuré.</p><strong>Importer un audio　<ArrowRight/></strong></button></div>
 <div className="section-title docs-title"><div><small>VOTRE BIBLIOTHÈQUE</small><h2>Documents récents</h2></div><label className="search"><Search/><input placeholder="Rechercher" value={filter} onChange={e=>setFilter(e.target.value)}/></label></div><p className="storage-note">Fichiers conservés dans le navigateur de cet appareil · PDF, Word et texte</p>
 <div className="file-list">{busy?<div className="empty">Chargement de la bibliothèque…</div>:shown.length?shown.map(d=><div className="file" key={d.id}><FileText/><b>{d.name}</b><small>{sizeText(d.size)}</small><span>Sur cet appareil</span><button aria-label="Ouvrir le document" onClick={()=>openDoc(d)}><ExternalLink/></button><button aria-label="Supprimer le document" onClick={()=>deleteDoc(d)}><Trash2/></button></div>):<div className="empty"><FolderOpen/><b>{filter?'Aucun résultat':'Aucun document pour le moment'}</b><p>{filter?'Essayez un autre terme.':'Votre bibliothèque apparaîtra ici après votre premier import.'}</p><button onClick={()=>picker.current?.click()}>Importer mon premier document　<ArrowRight/></button></div>}</div>
 <footer>DOCU’IA · Votre espace documentaire intelligent</footer></div></section>
 <input ref={picker} type="file" hidden multiple accept=".pdf,.doc,.docx,.txt,.md,.csv" onChange={e=>importFiles(e.target.files)}/>
 <input ref={audioPicker} type="file" hidden accept=".mp3,.m4a,.wav,.mp4,.ogg,.flac,.webm" onChange={e=>setAudioFile(e.target.files?.[0]||null)}/>
 {modal&&<div className="modal-backdrop" onClick={()=>!working&&setModal(null)}><section className="work-modal" onClick={e=>e.stopPropagation()}><div className="modal-heading"><div><small>{modal==='write'?'ASSISTANT DE RÉDACTION':'CONVERSION AUDIO'}</small><h2>{modal==='write'?'Créer un document avec l’IA':'Transcrire un enregistrement'}</h2></div><button className="modal-close" onClick={()=>setModal(null)} disabled={working}><X/></button></div>
 {modal==='write'?<><label className="field-label">Type de document</label><select className="work-input" value={docType} onChange={e=>{setDocType(e.target.value);setIntake({});}}><option>Rapport</option><option>Lettre administrative</option><option>Discours</option><option>Compte rendu</option><option>Synthèse</option><option>Communiqué</option><option>Projet</option><option>CV</option></select><label className="field-label">Sujet ou objectif</label><textarea className="work-input" rows={3} value={subject} onChange={e=>setSubject(e.target.value)} placeholder="Ex. Rédiger un rapport sur les activités de notre association…"/><label className="field-label">Ton souhaité</label><select className="work-input" value={tone} onChange={e=>setTone(e.target.value)}><option>Professionnel</option><option>Administratif et formel</option><option>Élégant et soutenu</option><option>Simple et accessible</option><option>Convaincant</option></select><div className="intake-panel"><div className="intake-heading"><b>Précisons votre document</b><small>Ces informations aident l’IA à rédiger un document plus complet. Remplissez les champs utiles.</small></div>{(intakeFields[docType]||[]).map(field=><label className="intake-field" key={field.key}><span>{field.label}</span><input className="work-input" value={intake[field.key]||""} onChange={e=>setIntake(prev=>({...prev,[field.key]:e.target.value}))} placeholder={field.placeholder}/></label>)}</div><label className="field-label">Consignes complémentaires (facultatif)</label><textarea className="work-input" rows={2} value={instructions} onChange={e=>setInstructions(e.target.value)} placeholder="Plan, longueur, public cible, éléments à intégrer…"/><button className="primary-action" onClick={generate} disabled={working}>{working?'Génération en cours…':<><WandSparkles/> Générer le document</>}</button>{apiErrorMessage&&<div className="api-error" role="alert"><b>La génération a échoué</b><p>{apiErrorMessage}</p></div>}{generated&&<div className="result-area"><div className="result-actions"><b>Votre document</b><span><button onClick={()=>copyText(generated)}><Copy/> Copier</button><button onClick={()=>exportDocument('docx')} disabled={working}><Download/> Word</button><button onClick={()=>exportDocument('pdf')} disabled={working}><Download/> PDF</button></span></div><div className="document-preview"><ReactMarkdown>{generated}</ReactMarkdown></div><details className="source-details"><summary>Modifier le texte du document</summary><p>Cette zone permet de corriger le texte source si nécessaire.</p><textarea className="work-input result-text source-editor" value={generated} onChange={e=>setGenerated(e.target.value)} rows={10}/></details><small>Relisez le document, puis téléchargez-le en Word ou en PDF. Vous pouvez aussi modifier le texte source.</small></div>}</>:<><p className="modal-intro">Importez un enregistrement audio. DOCU’IA tentera de le convertir en texte dans sa langue d’origine.</p><div className="audio-pick" onClick={()=>audioPicker.current?.click()}><Mic/><b>{audioFile?audioFile.name:'Choisir un fichier audio'}</b><small>MP3, M4A, WAV, MP4, OGG, FLAC ou WEBM · 25 Mo maximum</small></div><button className="primary-action" onClick={transcribe} disabled={working||!audioFile}>{working?'Transcription en cours…':<><Mic/> Transcrire l’audio</>}</button>{apiErrorMessage&&<div className="api-error" role="alert"><b>La transcription a échoué</b><p>{apiErrorMessage}</p></div>}{transcript&&<div className="result-area"><div className="result-actions"><b>Transcription</b><span><button onClick={()=>copyText(transcript)}><Copy/> Copier</button><button onClick={()=>saveTextFile(transcript,'docu-ia-transcription.txt')}><Download/> Télécharger</button></span></div><textarea className="work-input result-text" value={transcript} onChange={e=>setTranscript(e.target.value)} rows={12}/></div>}</>}</section></div>}
 {notice&&<div className="toast" role="status">{notice}<button onClick={()=>setNotice('')}>×</button></div>}</main>;
}
