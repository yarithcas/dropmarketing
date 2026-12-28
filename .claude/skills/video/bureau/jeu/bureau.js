/* La page du bureau : mémoire, menus, fiches et réunions.
   Le monde en 3D (monde.js), la vie des agents (vie.js) et le déroulé d'une réunion (reunion.js) sont à part. */
import { AGENTS, A, TENUES, nom } from './equipe.js';
import { E, fr, enPage, relatif, depot } from './texte.js';
import { Vie } from './vie.js';
import { Reunion, CAP, compter, voixPour } from './reunion.js';

const $ = id => document.getElementById(id), calme = matchMedia('(prefers-reduced-motion: reduce)').matches, etroit = matchMedia('(max-width: 860px)');
const TROIS = ['https://cdnjs.cloudflare.com/ajax/libs/three.js/0.170.0/three.module.min.js', 'https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.min.js', 'https://unpkg.com/three@0.170.0/build/three.module.min.js'];
const VIEUX = 3 * 3600e3, SUITE = { vigie: 'plume', plume: 'iris', iris: 'cut', echo: 'cut', cut: 'viral', viral: 'carl', carl: 'vous' }; // qui reçoit le travail de qui
const SUJETS = ["Fixer le cap des 90 prochains jours", "Choisir l'idée du prochain épisode", "Relire le dernier travail et l'améliorer", "Trouver ce qui bloque l'équipe"];
const RAPIDES = [['Je valide', 'Je valide, continuez.'], ["Pas d'accord", "Je ne suis pas d'accord."], ['Plus concret', 'Soyez plus concrets.'], ['Trop cher', "C'est trop cher, trouvez plus simple."], ['Quel risque ?', 'Quel est le plus grand risque ?']];
const QUESTIONS = [['Où en es-tu ?', 'Où en es-tu ?'], ['Que proposes-tu ?', 'Que proposes-tu pour la suite ?'], ['De quoi as-tu besoin ?', 'De quoi as-tu besoin ?'], ['Et si on se trompe ?', 'Et si on se trompe, quel est ton plan ?']];
const ACCUEIL = { atlas: "Je t'écoute. Qu'est-ce qu'on décide ?", vigie: 'Tu tombes bien. Tu veux que je cherche quoi ?', plume: "Je t'écoute. Une idée, une correction ?", iris: 'Viens voir. Tu imagines ça comment ?', echo: "J'enlève mon casque. Dis-moi.", cut: 'Vas-y, je coupe court.', viral: 'Oui ? Légende, horaire, chiffres ?', carl: "Rien ne part sans ton oui. Je t'écoute." };
const GENRES = { idee: 'idée', correction: 'correction', question: 'question', reponse: 'réponse', vote: 'vote', verdict: 'Atlas tranche', travail: 'travail rendu' };
const ICONES = {
  discussions: '<path d="M3 4h14v10H9l-4 4v-4H3z" fill="#ffcf5c"/><path d="M11 10h12v9h-2v4l-4-4h-6z" fill="#fffdf9"/>', travaux: '<path d="M3 6h7l3 3h10v12H3z" fill="#ff9f1a"/><path d="M3 12.500h20" fill="none"/>',
  videos: '<rect x="6.500" y="2.500" width="13" height="21" rx="3" fill="#00bfa6"/><path d="M11 9v8l6-4z" fill="#fffdf9"/>', decisions: '<circle cx="13" cy="13" r="10" fill="#f8635a"/><path d="M8 13.500l3.500 3.500 7-8" fill="none" stroke="#fffdf9" stroke-width="3"/>',
  reunions: '<circle cx="5.500" cy="9" r="3" fill="#00bfa6"/><circle cx="13" cy="5.500" r="3" fill="#8c86f0"/><circle cx="20.500" cy="9" r="3" fill="#f8635a"/><ellipse cx="13" cy="16" rx="10" ry="6" fill="#e0a062"/>', cap: '<path d="M7 3v20" fill="none" stroke-width="3"/><path d="M7 4h14l-4 5 4 5H7z" fill="#8c86f0"/>',
};
let db = null, sample = null, pret = false, monde = null, faces = {}, enSalle = false, onglet = null, choisi = null, depuis = 0;
let etat = { agents: {} }, cap = {}, travaux = [], reunions = [], echanges = [];
const vie = new Vie({ graine: Date.now() % 1e6, calme });

/* ---------- Petites choses ---------- */
const plus = (n, un, des) => n > 1 ? `${n} ${des}` : `1 ${un}`, enListe = l => l.length < 2 ? l.join('') : l.slice(0, -1).join(', ') + ' et ' + l.at(-1);
const initiale = id => id === 'vous' ? 'T' : (A[id]?.nom || '?')[0], dansFace = id => faces[id] ? `<img src="${faces[id]}" alt="">` : initiale(id);
const face = id => `<span class="face" aria-hidden="true" style="background:${TENUES[id]?.mur || '#ffd9a0'}">${dansFace(id)}</span>`;
const bouton = (texte, attrs = '', classe = '') => `<button class="b ${classe}" type="button" ${attrs}>${texte}</button>`;
let finAvis = 0; const avis = (t, duree) => { clearTimeout(finAvis); $('avis').textContent = t || ''; $('avis').hidden = !t; if (t && duree) finAvis = setTimeout(avis, duree); };
function situation(i) {
  const s = etat.agents?.[i] || {}; if (s.etat === 'travail' && Date.now() - Date.parse(s.maj || 0) < VIEUX) return { cle: 'travail', mot: s.tache || 'Au travail' };
  if (s.etat === 'attente') return { cle: 'attente', mot: s.tache || 'Attend ta réponse' };
  return { cle: 'repos', mot: s.etat === 'travail' && s.tache ? `Dernière tâche : ${s.tache}` : s.tache || 'Disponible' };
}

/* ---------- Le menu, les huit portraits et l'état de l'équipe ---------- */
const MENU = { decisions: 'Décisions', discussions: 'Discussions', travaux: 'Travaux', videos: 'Vidéos', reunions: 'Réunions', cap: 'Cap' };
$('menu').innerHTML = Object.entries(MENU).map(([k, t]) => `<button type="button" data-onglet="${k}" aria-pressed="false"><svg viewBox="0 0 26 26" fill="none" stroke="#1d2457" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true">${ICONES[k]}</svg><span>${t}</span><em hidden></em></button>`).join('');
$('dock').innerHTML = AGENTS.map(a => `<button type="button" data-agent="${a.id}">${face(a.id)}<span>${a.nom}</span></button>`).join('');
function peindreEquipe() {
  const s = Object.fromEntries(AGENTS.map(a => [a.id, situation(a.id)])), qui = cle => AGENTS.filter(a => s[a.id].cle === cle).map(a => a.nom), actifs = qui('travail'), attend = qui('attente');
  vie.etats(Object.fromEntries(AGENTS.map(a => [a.id, { etat: s[a.id].cle, tache: s[a.id].mot }])));
  for (const b of $('dock').children) { const i = b.dataset.agent; b.dataset.etat = s[i].cle; b.setAttribute('aria-label', fr(`${A[i].nom}, ${A[i].role}. ${s[i].mot}`)); b.title = fr(s[i].mot); b.setAttribute('aria-pressed', choisi === i); }
  const R = salle.R; $('resume').textContent = enSalle && R ? R.avec ? `Tu parles avec ${A[R.avec].nom}` : R.etat === 'fin' ? 'Réunion terminée' : 'Réunion en cours'
    : [actifs.length ? `${actifs.length > 3 ? actifs.length + ' agents' : enListe(actifs)} au travail` : '', attend.length ? `${enListe(attend)} ${attend.length > 1 ? "t'attendent" : "t'attend"}` : ''].filter(Boolean).join(', ') || "L'équipe est disponible";
  for (const b of $('simple').querySelectorAll('[data-agent]')) b.querySelector('small').textContent = fr(s[b.dataset.agent].mot);
}
function peindreMenu() {
  const n = { decisions: toutesDecisions().filter(d => d.statut === 'a_valider').length, reunions: etat.reunion?.sujet ? 1 : 0, cap: CAP.some(([k]) => cap[k]?.trim()) ? 0 : 1 };
  for (const b of $('menu').children) { const k = b.dataset.onglet, e = b.querySelector('em'); b.setAttribute('aria-pressed', onglet === k); e.hidden = !n[k]; e.textContent = n[k] || ''; }
}
function peindreFaces() { for (const b of $('dock').children) b.querySelector('.face').innerHTML = dansFace(b.dataset.agent); for (const b of $('simple').querySelectorAll('.face')) b.innerHTML = dansFace(b.closest('[data-agent]').dataset.agent); }

/* ---------- Le tiroir ---------- */
let ouvreur = null, dernier = '';
const PAGES = {
  discussions: () => ['Discussions', `<p class="vide">Ce que les agents se disent en travaillant. Dans le bureau, tu les vois se lever pour aller se parler.</p>${echanges.length ? `<ol class="fil">${echanges.map(e => `<li>${face(A[e.de] ? e.de : 'atlas')}<div><b>${E(nom(e.de))}${A[e.a] || e.a === 'vous' ? ` à ${E(e.a === 'vous' ? 'toi' : nom(e.a))}` : ''}</b>${GENRES[e.genre] ? `<span class="genre ${E(e.genre)}">${GENRES[e.genre]}</span>` : ''}</div><div><p>${E(e.texte)}</p><p class="meta">${[E(e.episode || ''), relatif(e.maj)].filter(Boolean).join(', ')}</p></div></li>`).join('')}</ol>` : `<p>Rien pour le moment. Dès que l'équipe travaille sur un épisode, ses idées, ses corrections et ses questions arrivent ici.</p>`}`],
  travaux: () => ['Travaux', travaux.length ? `<div>${travaux.map(t => `<button class="travail" type="button" data-travail="${E(t.id)}">${face(A[t.agent] ? t.agent : 'atlas')}<span><h3>${E(t.titre)}</h3><p>${E(t.resume)}</p><small class="meta">${E(nom(t.agent))}, ${relatif(t.date)}</small></span></button>`).join('')}</div>` : `<p class="vide">Les scripts, plans, sons et montages apparaîtront ici dès que l'équipe les aura terminés.</p>`],
  videos: () => { const l = travaux.filter(t => depot(t.video)); return ['Vidéos', l.length ? l.map(t => `<article class="film"><button class="affiche" type="button" data-travail="${E(t.id)}" aria-label="Regarder : ${E(t.titre)}">${depot(t.affiche) ? `<img src="${depot(t.affiche)}" alt="">` : ''}<svg viewBox="0 0 58 58" aria-hidden="true"><circle cx="29" cy="29" r="26" fill="#fffdf9" stroke="#1d2457" stroke-width="3"/><path d="M24 19v20l16-10z" fill="#1d2457"/></svg></button><div><h3>${E(t.titre)}</h3><p>${E(t.resume)}</p><p class="meta">${relatif(t.date)}</p><div class="ligne">${bouton('Regarder', `data-travail="${E(t.id)}"`, 'plein')}${bouton('En parler', `data-debat="${E(t.titre)}"`)}</div></div></article>`).join('') : `<p class="vide">Aucune vidéo montée pour le moment. Cut les dépose ici, et tu les regardes sans quitter le bureau.</p>`]; },
  decisions: pageDecisions,
  reunions: () => { const l = reunions.filter(r => r.messages?.length), d = etat.reunion; return ['Réunions', `${d?.sujet ? `<div class="decision"><p><b>${E(nom(d.par))} demande une réunion :</b> ${E(d.sujet)}</p><div class="ligne">${bouton('Ouvrir la réunion', `data-sujet="${E(d.sujet)}"`, 'plein')}</div></div>` : ''}<div class="ligne">${bouton('Convoquer une réunion', 'data-reunion', d?.sujet ? '' : 'plein')}</div>${l.length ? `<div>${l.map(r => `<details data-k="${E(r.id)}"><summary><span>${E(r.sujet)} <span class="meta">${relatif(r.debut)}</span></span></summary>${compteRendu(r)}</details>`).join('')}</div>` : `<p class="vide">Le compte rendu de chaque réunion se range ici : les idées, les votes, le choix d'Atlas et tout ce qui a été dit.</p>`}`]; },
  minutes: () => ['Compte rendu', salle.R ? compteRendu(salle.R) : ''],
  cap: () => { const f = CAP.filter(([k]) => cap[k]?.trim()); return ['Le cap', f.length ? `<dl class="cap">${f.map(([k, l]) => `<dt class="meta">${l}</dt><dd>${E(cap[k])}</dd>`).join('')}</dl><div class="ligne">${bouton('Modifier le cap', 'data-cap')}</div>` : `<div class="carte">${face('atlas')}<p>Atlas attend cinq réponses pour fixer la stratégie : objectif, public, temps et budget, comptes, statistiques.</p></div><p class="vide">L'équipe s'en servira à chaque réunion et à chaque vidéo.</p><div class="ligne">${bouton('Répondre à Atlas', 'data-cap', 'plein')}</div>`]; },
  agent: () => { const a = A[choisi], s = situation(choisi), w = travaux.filter(t => t.agent === choisi).slice(0, 6); return [a.nom, `<div class="carte">${face(a.id)}<div><h3>${E(a.role)}</h3><p class="meta" id="activite"></p>${s.mot === 'Disponible' ? '' : `<p>${E(s.mot)}</p>`}</div></div><div class="ligne">${bouton(`Parler à ${a.nom}`, `data-parler="${a.id}"${sample ? '' : ' disabled'}`, 'plein')}${a.id === 'atlas' ? bouton('Fixer le cap', 'data-onglet="cap"') : ''}${bouton('Voir tout', 'data-tout')}</div><p>${E(a.mission)}</p><div class="circuit"><div><small>Reçoit de</small>${E(a.recoit)}</div><div><small>Transmet à</small>${E(a.donne)}</div></div><div><h3>Façon de travailler</h3><ul class="points">${a.points.map(p => `<li>${E(p)}</li>`).join('')}</ul></div><div><h3>Derniers travaux</h3>${w.length ? w.map(t => `<button class="travail simple" type="button" data-travail="${E(t.id)}"><span><b>${E(t.titre)}</b><p>${E(t.resume)}</p><small class="meta">${relatif(t.date)}</small></span></button>`).join('') : '<p class="vide">Rien de livré pour le moment.</p>'}</div>`]; },
};
function dessinerTiroir(neuf) {
  if (!onglet) return; const [titre, html] = PAGES[onglet](), c = $('contenu'); if (!neuf && html === dernier) return; dernier = html;
  const ouverts = [...c.querySelectorAll('details[open]')].map(d => d.dataset.k), haut = neuf ? 0 : c.scrollTop; $('titre-tiroir').textContent = titre; c.innerHTML = html;
  if (!neuf) for (const d of c.querySelectorAll('details')) if (ouverts.includes(d.dataset.k)) d.open = true; c.scrollTop = haut; if (onglet === 'agent') $('activite').textContent = fr(enMouvement(choisi));
}
const enMouvement = id => { const t = vie.activite(id); return t[0].toUpperCase() + t.slice(1); };
function ouvrirTiroir(o, id = null) {
  if ($('tiroir').hidden) ouvreur = document.activeElement; onglet = o; choisi = o === 'agent' ? id : null; $('tiroir').hidden = false; document.body.classList.add('ouvert'); dessinerTiroir(true); monde?.choisir(choisi);
  peindreMenu(); peindreEquipe(); mesurer(); $('titre-tiroir').focus({ preventScroll: true });
}
function fermerTiroir() { if ($('tiroir').hidden) return; onglet = choisi = null; $('tiroir').hidden = true; document.body.classList.remove('ouvert'); monde?.choisir(enSalle ? salle.R?.avec : null); peindreMenu(); peindreEquipe(); mesurer(); if (ouvreur?.isConnected) ouvreur.focus({ preventScroll: true }); }
function choisirAgent(id) { if (enSalle || !A[id]) return; if (choisi === id && !$('tiroir').hidden) { monde?.voir(id); return; } ouvrirTiroir('agent', id); monde?.voir(id); }

/* ---------- Les décisions ---------- */
function toutesDecisions() { const R = salle.R, l = R && !reunions.some(r => r.id === R.id) ? [R, ...reunions] : reunions; return l.flatMap(r => ((r.id === R?.id ? R : r).decisions || []).map((d, n) => ({ ...d, n, r: r.id, sujet: r.sujet }))); }
function pageDecisions() {
  const l = toutesDecisions(), de = s => l.filter(d => d.statut === s && !d.appliquee), att = de('a_valider'), adop = de('adoptee'), ok = de('validee'), passees = l.filter(d => d.appliquee || d.statut === 'refusee').slice(0, 20);
  const carte = (d, boutons) => `<div class="decision"><p>${E(d.texte)}</p><p class="meta">Confié à ${E(nom(d.responsable))}. ${E(d.sujet)}</p>${boutons ? `<div class="ligne">${boutons.map(([t, s, c]) => bouton(t, `data-avis="${E(d.r)}|${d.n}|${s}"`, c)).join('')}</div>` : ''}</div>`;
  return ['Décisions', `<section><h3>En attente de ton accord</h3>${att.length ? att.map(d => carte(d, [['Valider', 'validee', 'plein'], ['Refuser', 'refusee']])).join('') : `<p class="vide">Rien à valider. Ce qui touche à l'argent, aux comptes, à une mise en ligne ou à la stratégie attend toujours ton oui ici.</p>`}</section>
${adop.length ? `<section><h3>Atlas a tranché</h3>${adop.map(d => carte(d, [['Annuler', 'refusee']])).join('')}</section>` : ''}${ok.length ? `<section><h3>Validées par toi</h3>${ok.map(d => carte(d)).join('')}</section>` : ''}
${ok.length + adop.length ? `<section class="ordre"><p>${plus(ok.length + adop.length, 'décision est prête', 'décisions sont prêtes')} à lancer. Copie l'ordre et colle-le dans ta conversation avec Claude : l'équipe se met au travail.</p><div class="ligne">${bouton("Copier l'ordre pour Claude", 'data-ordre', 'plein')}<span id="copie" class="meta" role="status"></span></div></section>` : ''}
${passees.length ? `<details data-k="passees"><summary>Déjà faites ou refusées</summary><ul class="points">${passees.map(d => `<li><span class="${d.appliquee ? 'oui' : 'non'}">${d.appliquee ? 'Faite' : 'Refusée'}</span> ${E(d.texte)}</li>`).join('')}</ul></details>` : ''}`];
}
function trancher(id, n, statut) {
  const R = salle.R, r = R?.id === id ? R : reunions.find(x => x.id === id); if (!r) return; const neuf = Reunion.trancher(r, n, statut);
  if (r === R) { salle.R = neuf; enregistrer(); } else { reunions = reunions.map(x => x.id === id ? neuf : x); const { id: _, ...doc } = neuf; ecrire('reunions/' + id, doc); } dessinerTiroir(); peindreMenu(); afficher();
}
async function copierOrdre() {
  const t = "/video applique les décisions prises au bureau :\n" + toutesDecisions().filter(d => ['validee', 'adoptee'].includes(d.statut) && !d.appliquee).map(d => `- ${d.texte} (${nom(d.responsable)})`).join('\n');
  try { await navigator.clipboard.writeText(t); $('copie').textContent = 'Copié'; } catch { ouvrir(`<div class="fiche"><header>${face('atlas')}<div><h2 id="dlg-titre">Ordre à copier</h2></div>${croix}</header><textarea rows="8" readonly aria-label="Ordre à copier">${E(t)}</textarea></div>`); dlg.querySelector('textarea').select(); }
}
async function copierBloc(b) {
  const bloc = b.previousElementSibling, dire = t => { b.textContent = t; clearTimeout(b.minuteur); b.minuteur = setTimeout(() => { b.textContent = 'Copier'; }, 2400); };
  try { await navigator.clipboard.writeText(bloc.textContent); dire('Copié'); }
  catch { const s = getSelection(), r = document.createRange(); r.selectNodeContents(bloc); s.removeAllRanges(); s.addRange(r); dire('Sélectionné'); }
}
function compteRendu(r) {
  const n = compter(r), choix = r.propositions?.find(p => p.lettre === r.choix);
  return `${r.propositions?.length ? `<ul class="idees">${r.propositions.map(p => `<li class="${p.lettre === r.choix ? 'choix' : ''}"><span class="jeton ${E(p.lettre)}">${E(p.lettre)}</span><div><b>${E(p.titre)}</b><p class="meta">Idée de ${E(nom(p.auteur))}${r.votes ? `. ${n[p.lettre] ? `${n[p.lettre]} voix : ${E(enListe(voixPour(r, p.lettre).map(nom)))}` : 'Aucune voix'}` : ''}</p></div></li>`).join('')}</ul>${choix ? `<p class="oui">Atlas a choisi l'idée ${E(choix.lettre)}.</p>` : ''}` : ''}${(r.decisions || []).length ? `<ul class="points">${r.decisions.map(d => `<li>${E(d.texte)} <span class="${d.statut === 'refusee' ? 'non' : d.statut === 'a_valider' ? 'meta' : 'oui'}">${d.appliquee ? 'Faite' : { a_valider: 'Attend ton accord', validee: 'Validée par toi', adoptee: 'Adoptée', refusee: 'Refusée' }[d.statut] || ''}</span></li>`).join('')}</ul>` : ''}
<ol class="fil">${(r.messages || []).map(m => `<li class="${m.qui === 'vous' ? 'toi' : ''}">${face(m.qui === 'vous' || A[m.qui] ? m.qui : 'atlas')}<div><b>${E(nom(m.qui))}</b>${m.verdict ? '<span class="genre verdict">Atlas tranche</span>' : m.lettre ? `<span class="genre idee">idée ${E(m.lettre)}</span>` : m.sur ? `<span class="genre correction">sur l'idée ${E(m.sur)}</span>` : ''}</div><p>${E(m.texte)}</p></li>`).join('')}</ol>${r.id !== salle.R?.id && r.etat === 'en_cours' && sample && !r.avec ? `<div class="ligne">${bouton('Reprendre cette réunion', `data-reprendre="${E(r.id)}"`)}</div>` : ''}`;
}

/* ---------- Les fiches par-dessus la page ---------- */
const dlg = $('dlg'), croix = '<button class="x" type="button" data-fermer aria-label="Fermer"><svg viewBox="0 0 24 24"><path d="M5 5l14 14M19 5L5 19"/></svg></button>';
function ouvrir(h) { dlg.innerHTML = h; if (!dlg.open) dlg.showModal(); dlg.scrollTop = 0; monde?.pause(true); }
const fermer = () => dlg.close(); dlg.addEventListener('close', () => { dlg.innerHTML = ''; monde?.pause(false); }); dlg.addEventListener('click', e => { if (e.target === dlg) fermer(); });
function ficheTravail(w) {
  const film = depot(w.video), affiche = depot(w.affiche);
  ouvrir(`<div class="fiche"><header>${face(A[w.agent] ? w.agent : 'atlas')}<div><h2 id="dlg-titre">${E(w.titre)}</h2><p class="meta">${E(nom(w.agent))}, ${relatif(w.date)}</p></div>${croix}</header>${film ? `<video class="ecran" src="${film}"${affiche ? ` poster="${affiche}"` : ''} controls autoplay playsinline></video>` : affiche ? `<img class="planche" src="${affiche}" alt="Aperçu : ${E(w.titre)}">` : ''}<div class="ligne">${bouton('En parler en réunion', `data-debat="${E(w.titre)}"`)}${A[w.agent] ? bouton(`En parler avec ${A[w.agent].nom}`, `data-parler="${w.agent}"${sample ? '' : ' disabled'}`) : ''}</div><div class="document">${enPage(w.texte || w.resume)}</div></div>`);
}
function ficheCap() {
  ouvrir(`<form class="fiche" id="form-cap"><header>${face('atlas')}<div><h2 id="dlg-titre">Cinq réponses pour Atlas</h2><p class="meta">Tu pourras les changer quand tu veux.</p></div>${croix}</header>${CAP.map(([k, l, ex]) => `<label>${l}<textarea id="cap-${k}" placeholder="${E(ex)}">${E(cap[k])}</textarea></label>`).join('')}<div class="ligne"><button class="b plein" type="submit">Enregistrer le cap</button></div></form>`);
  $('form-cap').onsubmit = e => { e.preventDefault(); cap = { ...Object.fromEntries(CAP.map(([k]) => [k, $('cap-' + k).value.trim()])), maj: new Date().toISOString() }; fermer(); dessinerTiroir(); peindreMenu(); ecrire('bureau/cap', cap); };
}
function convoquer(propose = '') {
  if (!sample) { avis("Ouvre cette page sur claude.ai pour lancer une réunion.", 6000); return; } const dem = etat.reunion;
  ouvrir(`<form class="fiche" id="form-reunion"><header>${face('vous')}<div><h2 id="dlg-titre">Convoquer une réunion</h2></div>${croix}</header><p>L'équipe rejoint la salle, propose des idées, se corrige et vote. Atlas tranche. Tu prends la parole quand tu veux.</p>${dem?.sujet && !propose ? `<p><b>${E(nom(dem.par))} demande :</b> ${E(dem.sujet)}</p>` : ''}<label>Sujet<input type="text" id="r-sujet" maxlength="200" value="${E(propose || dem?.sujet || '')}" placeholder="De quoi l'équipe doit-elle parler ?"></label><div class="puces">${SUJETS.map(s => `<button class="puce" type="button" data-s>${E(s)}</button>`).join('')}</div><div class="puces" role="group" aria-label="Durée"><button class="puce" type="button" data-l="0" aria-pressed="true">Réunion courte</button><button class="puce" type="button" data-l="1" aria-pressed="false">Réunion complète</button></div><div class="ligne"><button class="b plein" type="submit">Commencer la réunion</button><p class="meta">Une réunion utilise un peu de ton forfait Claude.</p></div></form>`);
  let longue = false; const f = $('form-reunion');
  f.addEventListener('click', e => { const s = e.target.closest('[data-s]'), l = e.target.closest('[data-l]'); if (s) $('r-sujet').value = s.textContent; if (l) { longue = l.dataset.l === '1'; for (const x of f.querySelectorAll('[data-l]')) x.setAttribute('aria-pressed', x === l); } });
  f.onsubmit = e => { e.preventDefault(); const s = $('r-sujet').value.trim(); if (!s) { $('r-sujet').focus(); return; } fermer(); commencer(s, longue); };
}

/* ---------- La réunion et le tête-à-tête ---------- */
const salle = new Reunion({
  sample: (...a) => sample(...a), dossier: () => ({ cap, decisions: toutesDecisions().filter(d => d.r !== salle.R?.id && d.statut !== 'a_valider'), travaux, echanges }),
  pretA: id => !monde || performance.now() - depuis > 9000 || (salle.R.avec ? vie.arrive() : vie.assis(id)),
  parle: m => montrer(m.qui, m.texte, m), vote: v => { vie.voter(v); if (v) { vie.parler(null); depouiller(); } }, change: suivre,
  erreur: c => avis({ not_granted: "Tu n'as pas autorisé la page à utiliser Claude : les agents ne peuvent pas parler. Recharge la page pour changer d'avis.", rate_limited: "Ta limite d'utilisation de Claude est atteinte. Reprends un peu plus tard.", session_expired: 'Ta session a expiré. Reconnecte-toi, puis recharge la page.' }[c] || 'La discussion a été coupée. Appuie sur Reprendre pour la relancer.'),
});
function commencer(sujet, longue = false) { if (!sample) return; if (etat.reunion?.sujet === sujet) { etat = { ...etat, reunion: null }; db?.doc('bureau/etat').update({ reunion: null }).catch(() => {}); } if (enSalle) quitter(); salle.commencer(sujet, { longue }); }
function teteATete(id) { if (!sample || !A[id]) return; if (dlg.open) fermer(); if (enSalle) quitter(); salle.commencer(`Tête-à-tête avec ${A[id].nom}`, { avec: id }); }
function suivre(quoi) {
  const R = salle.R; if (quoi === 'debut') { avis(''); entrerEnSalle(); } if (quoi === 'reprise') avis(''); if (['message', 'decision', 'vote', 'fin'].includes(quoi)) enregistrer();
  if (quoi === 'fin' && R.avec) { const n = R.decisions.filter(d => d.statut === 'a_valider').length; quitter(); if (n) ouvrirTiroir('decisions'); return; }
  if (quoi === 'fin') { vie.parler(null); resumer(); } if (quoi === 'parole' && !R.avec) { vie.parler('vous'); montrer('vous', "L'équipe s'est tue. Elle t'écoute.", null, true); }
  if (quoi === 'conclusion') { vie.parler(null); montrer('atlas', 'Atlas compare les idées…', null, true); } peindreMur(); dessinerTableau(); dessinerTiroir(); peindreMenu(); afficher();
  if (quoi === 'parole' && !calme) $('message').focus({ preventScroll: true });
}
function entrerEnSalle() {
  const R = salle.R; enSalle = true; depuis = performance.now(); fermerTiroir(); $('message').value = '';
  if (R.avec) { vie.allerVoir(R.avec, true); monde?.voir(R.avec, 3, 'vous'); monde?.choisir(R.avec); montrer(R.avec, ACCUEIL[R.avec], null, true); }
  else { vie.reunir(); monde?.choisir(null); monde?.piece('reunion'); montrer('atlas', "L'équipe rejoint la salle…", null, true); } dessinerTableau(); peindreMur(); afficher();
}
function quitter() { if (salle.active) { salle.arreter(); salle.R.etat = 'fin'; salle.R.fin ||= new Date().toISOString(); enregistrer(); } enSalle = false; clearInterval(frappe); if (ecoute) mic?.stop().catch(() => {}); vie.disperser(); vie.liberer(); monde?.choisir(null); monde?.ensemble(); avis(''); afficher(); }
let frappe = 0, voix = 0;
function montrer(qui, texte, m, muet) {
  texte = fr(texte); clearInterval(frappe); $('visage').innerHTML = dansFace(qui); $('visage').style.background = TENUES[qui].mur;
  const jeton = m?.choix ? [m.choix, `choisit l'idée ${m.choix}`] : m?.lettre ? [m.lettre, `idée ${m.lettre}`] : m?.sur ? [m.sur, `sur l'idée ${m.sur}`] : null;
  $('qui').innerHTML = `${E(nom(qui))}${A[qui] ? `<small>${E(A[qui].role)}</small>` : ''}${jeton ? `<span class="jeton ${jeton[0]}">${jeton[1]}</span>` : ''}`;
  const d = $('dit'); d.scrollTop = 0; d.style.minHeight = ''; if (salle.R?.avec) { d.textContent = texte; d.style.minHeight = d.offsetHeight + 'px'; } if (muet || calme) d.textContent = texte; else { let n = 0; d.textContent = ''; frappe = setInterval(() => { n += 2; d.textContent = texte.slice(0, n); if (n >= texte.length) clearInterval(frappe); }, 22); }
  if (!muet) { $('annonce').textContent = `${nom(qui)} : ${texte}`; vie.parler(qui); clearTimeout(voix); if (salle.R?.avec) { const a = vie.acteurs[qui]; a.enVoix = true; voix = setTimeout(() => { a.enVoix = false; }, 900 + texte.length * 30); } }
}
function depouiller() { const R = salle.R, n = compter(R), l = [...R.propositions].sort((a, b) => n[b.lettre] - n[a.lettre]).map(p => `${p.titre} : ${n[p.lettre]} voix.`).join(' '); montrer('atlas', l || "Personne n'a voté.", null, true); $('qui').textContent = "L'équipe vote"; $('annonce').textContent = `L'équipe vote. ${l}`; }
function resumer() {
  const R = salle.R, p = R.propositions.find(x => x.lettre === R.choix), n = R.decisions.filter(d => d.statut === 'a_valider').length, a = R.decisions.filter(d => d.statut === 'adoptee').length;
  montrer('atlas', [p ? `Je retiens l'idée ${p.lettre} : ${p.titre}.` : "La réunion s'arrête ici.", a ? `${plus(a, 'décision est adoptée', 'décisions sont adoptées')}.` : '', n ? `${plus(n, 'attend', 'attendent')} ton accord.` : ''].filter(Boolean).join(' '), null, true); $('qui').textContent = 'Réunion terminée'; $('annonce').textContent = 'Réunion terminée. ' + $('dit').textContent;
}
function dessinerTableau() {
  const R = salle.R; if (!R || R.avec) return; const n = compter(R);
  $('tableau').innerHTML = `<h2>${E(R.sujet)}</h2>${R.propositions.length ? `<ol>${R.propositions.map(p => `<li class="${R.choix === p.lettre ? 'choix' : ''}"><span class="jeton ${p.lettre}">${p.lettre}</span><b>${E(p.titre)}</b><span class="voix">${R.votes ? n[p.lettre] + ' voix' : ''}</span><span class="urne">${R.votes ? voixPour(R, p.lettre).map((i, k) => face(i).replace('style="', `title="${nom(i)}" style="animation-delay:${k * 0.12}s;`)).join('') + E(enListe(voixPour(R, p.lettre).map(nom))) : `Idée de ${E(nom(p.auteur))}${p.corrigee ? ', corrigée par l\'équipe' : ''}`}</span></li>`).join('')}</ol>` : `<p class="meta">Les idées de l'équipe s'afficheront ici.</p>`}${R.messages.length > 1 ? `<button class="puce" type="button" data-onglet="minutes">Relire la discussion</button>` : ''}`;
}
function peindreMur() { const R = salle.R; if (monde && R && !R.avec) monde.decor.mur.peindre({ titre: 'Réunion', sujet: R.sujet, propositions: R.propositions, votes: R.votes ? compter(R) : {}, choix: R.choix }); }
function afficher() {
  const R = salle.R, e = R?.etat, tete = !!R?.avec, parole = enSalle && e === 'parole', fini = e === 'fin', montre = (id, oui) => { $(id).hidden = !oui; };
  document.body.classList.toggle('reunion', enSalle); document.body.classList.toggle('parole', parole); montre('boite', enSalle); montre('tableau', enSalle && !tete); montre('socle', !(parole || (enSalle && tete))); montre('tribune', parole); montre('pupitre', enSalle && !parole);
  montre('pause', !fini && (!tete || e === 'coupee')); $('pause').textContent = e === 'joue' ? 'Pause' : 'Reprendre'; montre('suivant', e === 'joue'); $('suivant').textContent = tete ? 'Répondre' : 'Suivant'; montre('voir', fini && R.decisions.length);
  $('clore').textContent = fini ? 'Quitter la salle' : tete ? 'Terminer' : 'Atlas, conclus'; $('rendre').textContent = tete ? 'Terminer' : 'Rendre la parole'; $('message').placeholder = tete ? `Ton message à ${A[R.avec].nom}` : "Ce que tu veux dire à l'équipe"; $('message').setAttribute('aria-label', $('message').placeholder);
  $('aide').textContent = e === 'pause' ? 'Réunion en pause.' : e === 'coupee' ? 'La discussion est coupée.' : tete && e === 'joue' && R.messages.at(-1)?.qui === 'vous' ? `${A[R.avec].nom} réfléchit…` : '';
  const liste = tete ? QUESTIONS : RAPIDES; if ($('rapides').dataset.l !== String(tete)) { $('rapides').dataset.l = tete; $('rapides').innerHTML = liste.map(([c, t]) => `<button class="puce" type="button" data-t="${E(t)}">${E(c)}</button>`).join(''); }
  $('buzzer').disabled = !sample; $('buzzer-sous').textContent = !pret ? 'un instant…' : !sample ? 'indisponible ici' : enSalle ? fini ? 'reprendre la parole' : 'prendre la parole' : etat.reunion?.sujet ? `${nom(etat.reunion.par)} demande une réunion` : 'convoquer une réunion'; peindreEquipe(); mesurer();
}
$('buzzer').onclick = () => enSalle ? salle.prendre() : convoquer();
$('pause').onclick = () => salle.R.etat === 'joue' ? salle.pause() : salle.reprendre();
$('suivant').onclick = () => salle.suivant();
$('voir').onclick = () => { quitter(); ouvrirTiroir('decisions'); };
$('clore').onclick = () => { if (salle.R.etat === 'fin') quitter(); else salle.conclure(); };
$('rendre').onclick = () => { if (ecoute) mic.stop().catch(() => {}); if (salle.R.avec) return salle.conclure(); const m = salle.R.messages.at(-1); if (m) { vie.parler(m.qui); montrer(m.qui, m.texte, m, true); } salle.rendre(); };
$('rapides').onclick = e => { const b = e.target.closest('button'); if (!b) return; const m = $('message'); m.value = (m.value.trim() ? m.value.trim() + ' ' : '') + b.dataset.t; m.focus(); };
$('tribune').onsubmit = async e => { e.preventDefault(); if (ecoute) await mic.stop().catch(() => {}); const t = $('message').value.trim(); if (!t) { $('message').focus(); return; } $('message').value = dicte = ''; salle.intervenir(t); };
$('message').addEventListener('keydown', e => { if (e.key === 'Enter' && (e.metaKey || e.ctrlKey || (!e.shiftKey && !matchMedia('(pointer: coarse)').matches))) { e.preventDefault(); $('tribune').requestSubmit(); } });
let mic = null, ecoute = false, dicte = '';
$('dicter').onclick = () => { if (ecoute) { mic.stop().catch(() => {}); return; } dicte = $('message').value.trim(); if (dicte) dicte += ' '; mic.start().catch(e => { if (e?.code === 'not_granted') $('dicter').hidden = true; }); };

/* ---------- La mémoire du bureau ---------- */
const enAttente = new Map(); let vidage = null;
function ecrire(chemin, doc) { if (!db) return; enAttente.set(chemin, JSON.parse(JSON.stringify(doc))); vidage ??= vider().finally(() => { vidage = null; }); }
async function vider() { // une écriture à la fois ; seule la dernière version d'un document compte
  while (enAttente.size) { const [chemin, doc] = enAttente.entries().next().value; enAttente.delete(chemin); for (let essai = 0; ; essai++) try { await db.doc(chemin).set(doc); break; } catch (e) { if (essai || ['quota_exceeded', 'revoked', 'invalid_argument', 'permission_denied'].includes(e?.code)) { avis("Cette modification n'a pas pu être enregistrée.", 9000); break; } await new Promise(r => setTimeout(r, 1500)); } }
}
function enregistrer() { const R = salle.R; if (!R?.messages.length) return; const { id, sujet, debut, fin, messages, propositions, votes, choix, decisions, longue, avec } = R; ecrire('reunions/' + id, { sujet, debut, fin: fin || null, messages, propositions, votes: votes || null, choix: choix || null, decisions, longue: !!longue, avec: avec || null, etat: R.etat === 'fin' ? 'terminee' : 'en_cours' }); }
const court = (t, n = 150) => { t = String(t || ''); return t.length > n ? t.slice(0, n).replace(/\s+\S*$/, '') + '…' : t; };
const vus = { echanges: null, travaux: null };
/* Les nouvelles de l'équipe se jouent dans le bureau : on se lève, on va voir l'autre, on lui parle. */
function nouvelles(quoi, liste, date, jouer) { const deja = vus[quoi], neufs = deja ? liste.filter(x => !deja.has(x.id)) : liste.filter(x => Date.now() - Date.parse(x[date]) < 36 * 3600e3).slice(0, 4); vus[quoi] = new Set([...(deja || []), ...liste.map(x => x.id)]); for (const x of neufs.reverse()) jouer(x, !!deja); }
function brancher(d) {
  db = d; if (!d) { avis("Le bureau s'affiche sans sa mémoire : rien ne sera enregistré dans cette vue."); return; }
  let t = setTimeout(() => avis("Le bureau n'arrive pas à charger ses données. Elles s'afficheront dès que la connexion revient."), 10000); const recu = () => { if (t) { clearTimeout(t); t = 0; avis(''); } }, perdu = () => { recu(); avis('La connexion au bureau est perdue. Recharge la page pour la retrouver.'); }, l = s => s.docs.map(x => ({ id: x.id, ...x.data() }));
  d.doc('bureau/etat').onSnapshot(s => { if (!s.metadata?.fromCache) recu(); if (s.exists) { etat = { agents: {}, ...s.data() }; peindreMenu(); dessinerTiroir(); afficher(); } }, perdu);
  d.doc('bureau/cap').onSnapshot(s => { if (s.exists) { cap = { ...s.data() }; peindreMenu(); dessinerTiroir(); } }, () => {});
  d.collection('travaux').orderBy('date', 'desc').limit(40).onSnapshot(s => { travaux = l(s); dessinerTiroir(); nouvelles('travaux', travaux, 'date', (w, neuf) => { if (neuf && A[w.agent]) { vie.dialogue({ de: w.agent, vers: SUITE[w.agent] || null, texte: `C'est prêt : ${court(w.titre, 80)}`, genre: 'travail' }); $('annonce').textContent = `${nom(w.agent)} a rendu ${w.titre}`; } }); }, () => {});
  d.collection('reunions').orderBy('debut', 'desc').limit(20).onSnapshot(s => { reunions = l(s); peindreMenu(); dessinerTiroir(); }, () => {});
  d.collection('echanges').orderBy('maj', 'desc').limit(60).onSnapshot(s => { echanges = l(s); dessinerTiroir(); nouvelles('echanges', echanges, 'maj', e => vie.dialogue({ de: e.de, vers: A[e.a] || e.a === 'vous' ? e.a : null, texte: court(e.texte), genre: e.genre })); }, () => {});
}

/* ---------- Le monde en 3D ---------- */
let M = { haut: 62, bas: 90, gauche: 0, droite: 0 }, THREE = null, creerMonde = null, deNuit = null;
function mesurer() {
  const J = $('jeu').getBoundingClientRect(), t = $('tiroir'), b = $('tableau'), n = { haut: enSalle ? 6 : 62, bas: Math.max(0, J.bottom - $('bas').getBoundingClientRect().top), gauche: 0, droite: 0 };
  if (!t.hidden) { if (etroit.matches) n.bas = t.offsetHeight; else n.droite = t.offsetWidth; } if (!b.hidden) { if (J.width < 1000) n.haut = b.offsetHeight + 16; else n.gauche = b.offsetWidth + 20; }
  if (Object.keys(n).some(k => Math.abs(n[k] - M[k]) > 1)) { M = n; monde?.recadrer(); }
}
const regle = new ResizeObserver(mesurer); for (const i of ['jeu', 'bas', 'tiroir', 'tableau']) regle.observe($(i));
const nuit = () => { const t = document.documentElement.dataset.theme; return t ? t === 'dark' : matchMedia('(prefers-color-scheme: dark)').matches; };
const etape = (t, n) => { $('etape').textContent = t; $('barre').firstChild.style.width = n + '%'; }, souffler = () => new Promise(r => setTimeout(r, 50));
function batir() {
  monde?.arreter(); $('scene').querySelector('canvas')?.remove(); $('calque').innerHTML = ''; deNuit = nuit();
  const toile = document.createElement('canvas'); toile.tabIndex = 0; toile.setAttribute('role', 'application'); toile.setAttribute('aria-label', "Le bureau en 3D. Les flèches font marcher ton personnage. Clique sur un agent pour ouvrir sa fiche."); $('scene').prepend(toile);
  monde = creerMonde(THREE, { toile, calque: $('calque'), vie, nuit: deNuit, calme, marges: () => M, surAgent: id => { if (!enSalle) choisirAgent(id); }, surSol: (x, z) => { if (!enSalle) vie.aller(x, z); }, surPanne: () => { monde = null; vueSimple("La vue 3D s'est arrêtée. Recharge la page pour la retrouver."); } });
  faces = monde.faces; peindreFaces(); if (enSalle) { if (salle.R.avec) { monde.voir(salle.R.avec, 3, 'vous'); monde.choisir(salle.R.avec); } else { monde.piece('reunion'); peindreMur(); } } else if (choisi) { monde.voir(choisi); monde.choisir(choisi); } monde.demarrer();
}
function vueSimple(raison) {
  $('scene').hidden = $('vue').hidden = true; $('simple').hidden = false; $('simple').innerHTML = AGENTS.map(a => `<button type="button" data-agent="${a.id}">${face(a.id)}<span><b>${a.nom}</b><small></small></span></button>`).join(''); peindreEquipe(); avis(raison, 9000);
  let t = performance.now(); setInterval(() => { const m = performance.now(); if (!document.hidden) vie.maj(Math.min(1, (m - t) / 1000)); t = m; }, 250);
}
async function ouvrirMonde() {
  try {
    const x = document.createElement('canvas').getContext('webgl2'); if (!x) throw 0; x.getExtension('WEBGL_lose_context')?.loseContext(); etape('Le moteur 3D arrive…', 25);
    for (const u of TROIS) try { THREE = await import(u); break; } catch {} if (!THREE) throw 1; etape('On monte les murs et les meubles…', 65);
    ({ creerMonde } = await import('./monde.js')); await Promise.race([Promise.all(['800', '700'].map(g => document.fonts.load(g + ' 40px Inter'))).catch(() => {}), new Promise(r => setTimeout(r, 2500))]); await souffler(); batir(); etape('Tout le monde est là.', 100); await souffler(); vie.entrer(); visite();
  } catch (e) { if (typeof e === 'object') console.error(e); monde = null; vueSimple(e === 0 ? "Cet appareil ne peut pas afficher la 3D : voici l'équipe en version simple." : "La vue 3D n'a pas pu se charger : voici l'équipe en version simple."); }
  $('accueil').classList.add('parti'); setTimeout(() => { $('accueil').hidden = true; }, calme ? 0 : 550);
}
/* Sur un téléphone, l'étage entier est minuscule : on le montre, puis on s'approche de quelqu'un. */
let touche = false; addEventListener('pointerdown', () => { touche = true; }, { capture: true });
function visite() { if ($('jeu').clientWidth < 620) setTimeout(() => { if (monde && !touche && !enSalle && !onglet) monde.voir(AGENTS.find(a => situation(a.id).cle === 'travail')?.id || 'vous'); }, calme ? 0 : 2600); }
const changer = () => { if (monde && nuit() !== deNuit) batir(); }; new MutationObserver(changer).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] }); matchMedia('(prefers-color-scheme: dark)').addEventListener('change', changer);
$('vue').onclick = e => { const k = e.target.closest('[data-cam]')?.dataset.cam; if (!monde || !k) return; if (k === 'tout') monde.ensemble(); else if (k === 'tourne') monde.tourner(monde.yaw > 0.6 ? -1.4 : 0.35); else monde.zoomer(k === 'pres' ? 0.7 : 1.42); };

/* ---------- Clavier ---------- */
const TOUCHES = { ArrowUp: [0, -1], KeyW: [0, -1], ArrowDown: [0, 1], KeyS: [0, 1], ArrowLeft: [-1, 0], KeyA: [-1, 0], ArrowRight: [1, 0], KeyD: [1, 0] }, enfoncees = new Set();
function pousser() { let x = 0, z = 0; for (const c of enfoncees) { x += TOUCHES[c][0]; z += TOUCHES[c][1]; } const y = monde?.yaw || 0; vie.pousser(x * Math.cos(y) + z * Math.sin(y), z * Math.cos(y) - x * Math.sin(y)); if ((x || z) && monde && !enSalle && monde.suivi !== 'vous') monde.voir('vous'); }
addEventListener('keydown', e => {
  if (e.key === 'Escape' && !dlg.open && onglet) { fermerTiroir(); return; } if (e.ctrlKey || e.metaKey || e.altKey || dlg.open || e.target.closest?.('input,textarea,#tiroir')) return;
  if (TOUCHES[e.code] && monde && !enSalle) { e.preventDefault(); if (!enfoncees.has(e.code)) { enfoncees.add(e.code); pousser(); } } else if ((e.key === 'Enter' || e.key === ' ') && e.target.matches?.('canvas,body') && !$('parler').hidden) { e.preventDefault(); $('parler').click(); }
});
addEventListener('keyup', e => { if (enfoncees.delete(e.code)) pousser(); }); addEventListener('blur', () => { enfoncees.clear(); pousser(); });

/* ---------- Tous les boutons de la page ---------- */
document.addEventListener('click', e => {
  const b = e.target.closest('[data-onglet],[data-agent],[data-parler],[data-travail],[data-cap],[data-avis],[data-debat],[data-sujet],[data-reunion],[data-reprendre],[data-ordre],[data-copier],[data-tout],[data-fermer]'); if (!b) return; const d = b.dataset;
  if ('fermer' in d) fermer(); else if (d.onglet) { if (onglet === d.onglet) fermerTiroir(); else ouvrirTiroir(d.onglet); } else if (d.agent) choisirAgent(d.agent); else if (d.parler) teteATete(d.parler); else if (d.travail) { const w = travaux.find(t => t.id === d.travail); if (w) ficheTravail(w); } else if ('cap' in d) ficheCap();
  else if (d.avis) { const [r, n, s] = d.avis.split('|'); trancher(r, +n, s); } else if (d.debat) convoquer(`Que changer dans « ${d.debat} » ?`); else if (d.sujet) commencer(d.sujet); else if ('reunion' in d) convoquer(); else if ('ordre' in d) copierOrdre(); else if ('copier' in d) copierBloc(b); else if ('tout' in d) { fermerTiroir(); monde?.ensemble(); }
  else if (d.reprendre) { const r = reunions.find(x => x.id === d.reprendre); if (r && sample) { salle.restaurer({ propositions: [], decisions: [], messages: [], votes: null, choix: null, ...structuredClone(r), etat: 'coupee' }); entrerEnSalle(); salle.reprendre(); } }
});
$('fermer-tiroir').onclick = fermerTiroir;

/* ---------- Ce qui bat : l'activité affichée et le bouton « Parler à… » ---------- */
let proche = null;
setInterval(() => {
  if (document.hidden) return; if (onglet === 'agent' && $('activite')) { const t = fr(enMouvement(choisi)); if ($('activite').textContent !== t) $('activite').textContent = t; }
  const v = monde && !enSalle && sample && $('tiroir').hidden ? vie.voisin() : null; if (v !== proche) { proche = v; $('parler').hidden = !v; if (v) { $('parler').textContent = `Parler à ${A[v].nom}`; $('parler').dataset.parler = v; } mesurer(); }
}, 350);
setInterval(() => { if (!document.hidden) { peindreEquipe(); dessinerTiroir(); } }, 60000);

/* ---------- Démarrage ---------- */
peindreMenu(); afficher(); $('resume').textContent = 'Ouverture du bureau…'; ouvrirMonde();
const use = n => window.claude?.use ? window.claude.use(n).catch(() => null) : Promise.resolve(null);
use('sample').then(s => { sample = s; pret = true; dernier = ''; dessinerTiroir(); afficher(); });
use('dictation').then(d => { if (!d) return; mic = d; $('dicter').hidden = false; d.onPartial(({ text }) => { $('message').value = dicte + text; }); d.onFinal(({ text }) => { dicte = (dicte + text).trim() + ' '; $('message').value = dicte; }); d.onState(({ state }) => { ecoute = state === 'listening'; $('dicter').textContent = ecoute ? 'Arrêter la dictée' : 'Dicter'; $('dicter').setAttribute('aria-pressed', ecoute); }); });
use('db').then(brancher);
/* Une nouvelle version recharge la page : la réunion et le brouillon doivent survivre. */
window.claude?.hot?.snapshot?.(() => ({ R: salle.R, enSalle, message: $('message').value, onglet: onglet === 'agent' || onglet === 'minutes' ? null : onglet }));
const reprendre = d => { if (d?.R?.id) { const fini = d.R.etat === 'fin'; salle.restaurer({ ...d.R }); if (d.enSalle) { entrerEnSalle(); if (fini) resumer(); else { const m = d.R.messages?.at(-1); if (m) montrer(m.qui, m.texte, m, true); } afficher(); } } else if (d?.onglet && PAGES[d.onglet]) ouvrirTiroir(d.onglet); if (d?.message) $('message').value = d.message; };
window.claude?.hot?.ready ? window.claude.hot.ready(reprendre) : reprendre(window.claude?.hot?.data);
window.bureau = { vie, salle, get monde() { return monde; }, commencer, teteATete, quitter };
