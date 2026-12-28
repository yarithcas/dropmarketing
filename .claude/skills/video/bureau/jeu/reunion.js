/* Une réunion : l'équipe propose, se corrige et vote. La page compte les voix, puis Atlas tranche.
   Aucun dessin ici : la page écoute « change », « parle » et « vote ». */
import { AGENTS, A, nom } from './equipe.js';

export const CAP = [['objectif', 'Ton objectif', 'Ex. : 10 000 abonnés en 90 jours, ou vendre un produit'], ['public', 'Le public visé', 'Ex. : 18-25 ans qui aiment les histoires à suspense'], ['moyens', 'Temps et budget par semaine', 'Ex. : 5 heures et 20 €'], ['comptes', 'Tes comptes existants', 'Ex. : TikTok @…, 300 abonnés, ou aucun'], ['stats', 'Tes statistiques', "Vues, rétention, durée moyenne… ou « aucune pour l'instant »"]];
export const VOTANTS = AGENTS.map(a => a.id).filter(i => i !== 'atlas');
const LETTRES = ['A', 'B', 'C', 'D'];
/* Ces sujets-là attendent toujours l'accord de l'actionnaire, même si Atlas l'oublie. */
const SENSIBLE = /publi|mettre en ligne|mise en ligne|poster|compte (?:tiktok|instagram|pro)|(?:cré|ouvr|supprim)\w* (?:un |le |les |des )?comptes?|abonnement|pay(?:er|ant)|achet|dépens|budget|€|euro|crédit|remplac|recrut|embauch|(?:chang|modifi)\w* (?:de |la )?stratégie/i;
export const compter = R => { const n = {}; for (const p of R?.propositions || []) n[p.lettre] = 0; for (const l of Object.values(R?.votes || {})) if (l in n) n[l]++; return n; };
export const voixPour = (R, l) => VOTANTS.filter(i => R?.votes?.[i] === l);
const s = n => n > 1 ? 's' : '';

export class Reunion {
  /* sample : la fonction qui interroge Claude. dossier() : ce que l'équipe sait. pretA(id) : la personne est-elle à sa place ? */
  constructor({ sample, dossier, change = () => {}, parle = () => {}, vote = () => {}, erreur = () => {}, pretA = () => true, attendre = (f, ms) => setTimeout(f, ms), annuler = t => clearTimeout(t) }) { Object.assign(this, { sample, dossier, change, parle, vote, erreur, pretA, attendre, annuler }); this.R = null; this.file = []; this.minuteur = 0; this.ctl = null; this.flux = false; this.tache = 'debat'; }
  get active() { return !!this.R && this.R.etat !== 'fin'; }

  commencer(sujet, { longue = false, avec = null } = {}) {
    const d = new Date(); this.arreter();
    this.R = { id: 'r' + d.getTime(), sujet, longue, avec, debut: d.toISOString(), fin: null, messages: [], propositions: [], votes: null, choix: null, decisions: [], etat: avec ? 'parole' : 'joue' };
    this.change('debut'); if (!avec) this.appeler('debat');
  }
  restaurer(R) { this.arreter(); this.R = R; this.tache = R.votes && !R.choix ? 'verdict' : 'debat'; if (R.etat !== 'fin') { R.etat = R.avec ? 'parole' : 'coupee'; } this.change('reprise'); }
  arreter() { this.ctl?.abort(); this.ctl = null; this.flux = false; this.file = []; this.annuler(this.minuteur); this.minuteur = 0; }
  patienter(ms) { this.annuler(this.minuteur); this.minuteur = this.attendre(() => { this.minuteur = 0; this.avancer(); }, ms); }

  /* ---------- Demander la suite à Claude ---------- */
  async appeler(tache) {
    this.ctl?.abort(); const mien = this.ctl = new AbortController(); this.flux = true; this.tache = tache; let reste = '';
    try {
      await this.sample(this.R.avec ? this.consigneTete() : tache === 'verdict' ? this.consigneVerdict() : this.consigneDebat(), { cache: false, signal: mien.signal, onText: ({ delta }) => { if (mien !== this.ctl) return; reste += delta; const L = reste.split('\n'); reste = L.pop(); L.forEach(l => this.lire(l)); } });
      if (mien !== this.ctl) return; if (reste.trim()) this.lire(reste);
    } catch (e) {
      if (mien !== this.ctl || e?.code === 'cancelled') return;
      this.flux = false; this.file = []; this.annuler(this.minuteur); this.minuteur = 0; this.R.etat = 'coupee'; this.erreur(e?.code); this.change('coupure'); return;
    }
    if (mien !== this.ctl) return;
    if (tache === 'debat' && !this.R.avec) { this.appeler('verdict'); return; } // les voix sont là : Atlas examine
    this.flux = false; this.avancer();
  }
  enFile() { return this.file.filter(x => x.idee && x.lettre && !x.sur); }
  propositions() { return [...this.R.propositions, ...this.enFile().map(x => ({ lettre: x.lettre, titre: x.idee, auteur: x.qui }))].map(p => { const m = [...this.file].reverse().find(x => x.sur === p.lettre && x.idee); return m ? { ...p, titre: m.idee } : p; }); }
  lire(ligne) {
    const a = ligne.indexOf('{'), z = ligne.lastIndexOf('}'); if (a < 0 || z < a) return; let o; try { o = JSON.parse(ligne.slice(a, z + 1)); } catch { return; }
    const texte = typeof o.texte === 'string' ? o.texte.trim() : '', connues = this.propositions().map(p => p.lettre), lettre = l => connues.includes(String(l || '').trim().toUpperCase()) ? String(l).trim().toUpperCase() : null;
    if (o.votes && typeof o.votes === 'object') { const v = {}; for (const i of VOTANTS) if (lettre(o.votes[i])) v[i] = lettre(o.votes[i]); if (Object.keys(v).length && !this.R.avec) this.file.push({ votes: v }); }
    else if (typeof o.decision === 'string' && o.decision.trim()) this.file.push({ decision: o.decision.trim().slice(0, 400), responsable: A[o.responsable] ? o.responsable : this.R.avec || 'atlas', accord: o.accord === true || !!this.R.avec || SENSIBLE.test(o.decision) });
    else if (A[o.agent] && texte) {
      const x = { qui: this.R.avec || o.agent, texte: texte.slice(0, 900) }, idee = typeof o.idee === 'string' ? o.idee.trim().slice(0, 70) : '';
      if (this.tache === 'verdict') { x.verdict = true; x.choix = lettre(o.choix); } else if (lettre(o.sur)) { x.sur = lettre(o.sur); if (idee) x.idee = idee; } else if (idee && connues.length < LETTRES.length && !this.R.avec) { x.idee = idee; x.lettre = LETTRES[connues.length]; }
      this.file.push(x);
    }
    this.avancer();
  }

  /* ---------- Jouer la réunion, réplique après réplique ---------- */
  avancer() {
    const R = this.R; if (!R || R.etat !== 'joue' || this.minuteur) return;
    const x = this.file[0]; if (!x) { if (!this.flux) R.avec ? this.passerLaParole() : this.terminer(); return; }
    if (x.qui && !this.pretA(x.qui)) { this.minuteur = this.attendre(() => { this.minuteur = 0; this.avancer(); }, 200); return; }
    this.file.shift();
    if (x.decision) { this.noter(x); this.change('decision'); return this.avancer(); }
    if (x.votes) { R.votes = x.votes; this.vote(x.votes); this.change('vote'); return this.patienter(6800); }
    const m = this.inscrire(x); this.vote(null); this.parle(m); this.change('message'); this.patienter(1300 + m.texte.length * 42);
  }
  inscrire(x) {
    const R = this.R, m = { qui: x.qui, texte: x.texte, a: new Date().toISOString() };
    if (x.lettre) { m.lettre = x.lettre; m.idee = x.idee; R.propositions = [...R.propositions, { lettre: x.lettre, titre: x.idee, auteur: x.qui }]; }
    else if (x.sur) { m.sur = x.sur; if (x.idee) { m.idee = x.idee; R.propositions = R.propositions.map(p => p.lettre === x.sur ? { ...p, titre: x.idee, corrigee: true } : p); } }
    if (x.verdict) { m.verdict = true; if (x.choix) { m.choix = x.choix; R.choix = x.choix; } }
    R.messages = [...R.messages, m]; return m;
  }
  noter(x) { this.R.decisions = [...this.R.decisions, { texte: x.decision, responsable: x.responsable, statut: x.accord ? 'a_valider' : 'adoptee', par: this.R.avec || 'atlas' }]; }
  passerLaParole() { this.R.etat = 'parole'; this.change('parole'); }
  terminer() { if (!this.R) return; this.arreter(); this.vote(null); this.R.etat = 'fin'; this.R.fin = new Date().toISOString(); this.change('fin'); }

  /* ---------- Les boutons de l'actionnaire ---------- */
  pause() { if (this.R?.etat !== 'joue') return; this.R.etat = 'pause'; this.annuler(this.minuteur); this.minuteur = 0; this.change('pause'); }
  reprendre() { const e = this.R?.etat; if (e !== 'pause' && e !== 'coupee') return; this.R.etat = 'joue'; this.change('reprise'); if (e === 'coupee') this.appeler(this.tache); else this.avancer(); }
  suivant() { this.annuler(this.minuteur); this.minuteur = 0; this.avancer(); }
  prendre() { const R = this.R; if (!R) return; this.annuler(this.minuteur); this.minuteur = 0; R.avant = R.etat === 'fin' ? 'fin' : R.etat; R.etat = 'parole'; this.change('parole'); }
  rendre() { const R = this.R; if (R?.etat !== 'parole') return; if (R.avec || R.avant === 'fin') return this.terminer(); R.etat = R.avant === 'coupee' ? 'coupee' : 'joue'; this.change('reprise'); this.avancer(); }
  /* L'actionnaire parle : la suite prévue tombe, l'équipe lui répond et revote. */
  intervenir(texte) { const R = this.R; if (!R) return; this.arreter(); this.vote(null); R.votes = R.choix = R.fin = null; R.decisions = R.decisions.filter(d => d.statut === 'validee'); const m = { qui: 'vous', texte, a: new Date().toISOString() }; R.messages = [...R.messages, m]; R.etat = 'joue'; this.parle(m); this.change('message'); this.appeler('debat'); }
  /* « Atlas, conclus » : on passe tout de suite à son arbitrage. */
  conclure() {
    const R = this.R; if (!R) return; if (R.avec) return this.terminer(); this.annuler(this.minuteur); this.minuteur = 0; if (R.etat === 'pause') R.etat = 'joue';
    const v = this.file.find(x => x.votes); if (v) R.votes = v.votes;
    if (this.file.some(x => x.verdict) || (this.tache === 'verdict' && !this.flux)) { const f = this.file; for (const x of f) if (x.decision) this.noter(x); else if (x.verdict) this.parle(this.inscrire(x)); this.file = []; return this.terminer(); }
    this.file = []; if (this.tache !== 'verdict') { this.ctl?.abort(); this.appeler('verdict'); } this.change('conclusion');
  }
  /* Atlas a le dernier mot dans l'équipe, l'actionnaire garde le sien au-dessus. */
  static trancher(R, n, statut) { return { ...R, decisions: R.decisions.map((d, i) => i === n ? { ...d, statut } : d) }; }

  /* ---------- Les consignes ---------- */
  /* L'épisode dont on parle, et le travail de l'agent à qui l'on parle, sont donnés presque en entier. Les autres, en quelques lignes. */
  utiles(travaux) {
    const plat = s => ` ${String(s || '').toLowerCase().normalize('NFD').replace(/\p{M}/gu, '').replace(/[^a-z0-9]+/g, ' ').trim()} `, sujet = plat(this.R.sujet); let reste = 16000;
    const fort = t => t.agent === this.R.avec || t.projet && sujet.includes(plat(t.projet)), liste = travaux.slice(0, 12), ordre = [...liste.filter(fort), ...liste.filter(t => !fort(t))];
    return ordre.map((t, i) => { const texte = String(t.texte || t.resume || '').slice(0, Math.min(reste, fort(t) ? 7000 : i ? 600 : 3000)); reste -= texte.length; return [t, texte]; }).filter(([, texte]) => texte);
  }
  contexte() {
    const { cap = {}, decisions = [], travaux = [], echanges = [] } = this.dossier(), faits = CAP.filter(([k]) => cap[k]?.trim()).map(([k, l]) => `- ${l} : ${cap[k]}`).join('\n');
    return `DOSSIER
Le cap fixé par l'actionnaire :
${faits || "Aucun cap n'a encore été fixé : si le sujet en dépend, Atlas le dit et demande à l'actionnaire l'information la plus utile."}
Décisions déjà prises :
${decisions.slice(0, 10).map(d => `- ${d.texte} (${nom(d.responsable)}${d.statut === 'refusee' ? ', REFUSÉE par l\'actionnaire' : ''})`).join('\n') || 'Aucune.'}
Derniers travaux de l'équipe :
${this.utiles(travaux).map(([t, texte]) => `- ${nom(t.agent)}, « ${t.titre} » : ${texte}`).join('\n') || 'Aucun travail livré pour le moment.'}
Derniers échanges entre agents :
${echanges.slice(0, 8).map(e => `- ${nom(e.de)}${e.a ? ' à ' + nom(e.a) : ''} : ${String(e.texte || '').slice(0, 200)}`).join('\n') || 'Aucun.'}`;
  }
  equipe() { return `LES AGENTS (id, rôle, ce que chacun défend)\n${AGENTS.map(a => `- ${a.id} : ${a.nom}, ${a.role}. ${a.voix}`).join('\n')}`; }
  dit() { const suite = this.file.filter(x => x.qui); return [...this.R.messages, ...suite].map(m => `${m.qui === 'vous' ? "L'ACTIONNAIRE" : nom(m.qui)}${m.lettre ? ` (idée ${m.lettre} : ${m.idee})` : m.sur ? ` (sur ${m.sur})` : ''} : ${m.texte}`).join('\n'); }
  static REGLES = `- Chaque réplique fait 1 à 3 phrases orales, 45 mots au maximum, en français, et tutoie l'actionnaire. Pas de langue de bois.
- Chacun apporte un détail concret de son métier, jamais un résumé de ce qui vient d'être dit.
- N'invente aucun chiffre, aucune tendance, aucun résultat. Si une information manque, l'agent le dit et propose comment l'obtenir.
- Personne ne promet la viralité.
- L'actionnaire est au-dessus de tous. Une décision qu'il a prise n'est plus rediscutée.
- Seule exception : faux témoignage, imitation d'une personne réelle sans accord, vidéo IA publiée sans étiquette, chiffre inventé, compte créé par un robot. L'équipe refuse en une phrase et propose une autre voie.
- N'écris jamais de réplique à la place de l'actionnaire.
- L'actionnaire approuve ou refuse, l'équipe fait tout le reste. Ne lui demande jamais de copier, de transmettre ou de relancer quoi que ce soit.`;
  consigneDebat() {
    const R = this.R, table = this.propositions(), dit = this.dit(), vient = R.messages.at(-1)?.qui === 'vous', reste = LETTRES[table.length];
    return `Tu fais parler une équipe de huit agents IA pendant une vraie réunion de travail. L'équipe crée des vidéos courtes par IA (TikTok, Reels, Shorts). L'utilisateur est l'actionnaire : il écoute et peut intervenir.

${this.equipe()}

${this.contexte()}

SUJET DE LA RÉUNION : ${R.sujet}
${table.length ? `\nIDÉES DÉJÀ SUR LA TABLE\n${table.map(p => `${p.lettre} : ${p.titre} (${nom(p.auteur)})`).join('\n')}\n` : ''}${dit ? `\nCE QUI A DÉJÀ ÉTÉ DIT\n${dit}\n` : ''}
RÈGLES
${Reunion.REGLES}
- Les agents se contredisent et se corrigent franchement, sur le travail, jamais sur la personne. Celui qui est corrigé change son idée, ou la défend avec un argument.

DÉROULÉ
${vient ? `L'actionnaire vient de parler. Les deux premières répliques lui répondent directement et précisément, par les agents les plus concernés. Puis l'équipe adapte ses idées à ce qu'il a dit : 3 à 6 répliques.` : dit ? `Reprends la réunion là où elle en est : 3 à 6 répliques.` : `1. Atlas ouvre en une phrase, avec l'enjeu.
2. ${R.longue ? 'Trois ou quatre' : 'Deux ou trois'} agents proposent chacun une idée différente, concrète et faisable cette semaine.
3. Les autres réagissent : ils corrigent, questionnent ou complètent une idée précise. Chaque idée reçoit au moins une correction utile, et son auteur répond.
${R.longue ? '14 à 18' : '8 à 11'} répliques en tout.`}
Ensuite les sept agents votent, chacun selon son métier et pas toujours pour sa propre idée. Atlas ne vote pas et ne conclut pas : il examinera les votes juste après.

FORMAT : uniquement des objets JSON, un par ligne, sans aucun autre texte ni balise.
Une réplique simple : {"agent":"atlas","texte":"…"}
Une nouvelle idée, avec un titre de 45 caractères au plus : {"agent":"plume","idee":"…","texte":"…"}
${reste ? `Les idées prennent une lettre dans l'ordre${table.length ? ` : la prochaine sera ${reste}, et ${LETTRES.at(-1)} la dernière possible` : ' : la première est A, puis B, C, D. Quatre au plus'}.` : 'Il y a déjà quatre idées : aucune nouvelle, seulement des corrections.'}
Une correction, une question ou une réponse sur une idée : {"agent":"cut","sur":"A","texte":"…"}
Si l'auteur change son idée : {"agent":"plume","sur":"A","idee":"nouveau titre","texte":"…"}
La dernière ligne, le vote : {"votes":{${VOTANTS.map(i => `"${i}":"A"`).join(',')}}}`;
  }
  consigneVerdict() {
    const R = this.R, table = this.propositions(), votes = R.votes || this.file.find(x => x.votes)?.votes || null, faux = { propositions: table, votes }, n = compter(faux);
    return `Tu es Atlas, directeur stratège d'une équipe de huit agents IA qui crée des vidéos courtes. La réunion est finie, l'équipe a voté. Tu examines les propositions et tu as le dernier mot. L'utilisateur est l'actionnaire : tu lui dois une réponse claire.

${this.contexte()}

SUJET : ${R.sujet}

CE QUI A ÉTÉ DIT
${this.dit() || 'Rien.'}

LES IDÉES ET LES VOIX, comptées par la page. N'utilise aucun autre chiffre.
${table.length ? table.map(p => `${p.lettre} : ${p.titre} (idée ${/^[AEIOUYÉÈÊ]/.test(nom(p.auteur)) ? "d'" : 'de '}${nom(p.auteur)}), ${votes ? `${n[p.lettre]} voix${n[p.lettre] ? ' : ' + voixPour(faux, p.lettre).map(nom).join(', ') : ''}` : "pas de vote"}`).join('\n') : "Aucune idée n'a été posée."}

RÈGLES
- Compare les idées sur l'objectif de l'actionnaire, l'effort et le risque. Tu peux suivre le vote, aller contre, ou prendre une idée en y ajoutant la correction d'un autre. Si tu vas contre le vote, dis pourquoi.
- 2 à 4 phrases orales, 65 mots au maximum, en français. Tu tutoies l'actionnaire.
- N'invente aucun chiffre. Ne promets jamais la viralité.
- L'actionnaire approuve ou refuse, l'équipe fait tout le reste. Ne lui demande jamais de copier ou de transmettre quoi que ce soit.
- Puis 2 à 4 décisions concrètes, faisables cette semaine, chacune confiée à un agent (${AGENTS.map(a => a.id).join(', ')}).
- "accord" vaut true quand la décision dépense de l'argent ou des crédits, touche à un compte, met une vidéo en ligne, change la stratégie, ajoute ou remplace un agent : elle attendra le oui de l'actionnaire. Sinon false : l'équipe s'y met.

FORMAT : uniquement des objets JSON, un par ligne, sans aucun autre texte ni balise.
{"agent":"atlas","choix":${table.length ? `"${table[0].lettre}"` : 'null'},"texte":"…"}
{"decision":"…","responsable":"plume","accord":false}`;
  }
  /* En tête-à-tête, un seul agent répond. */
  consigneTete() {
    const R = this.R, a = A[R.avec];
    return `Tu es ${a.nom}, ${a.role} dans une équipe de huit agents IA qui crée des vidéos courtes. L'actionnaire est venu te parler à ton bureau.
Ton caractère : ${a.voix}
Ta mission : ${a.mission} Tu reçois de : ${a.recoit}. Tu transmets à : ${a.donne}.

${this.contexte()}

VOTRE CONVERSATION
${this.dit()}

RÈGLES
${Reunion.REGLES}
- Tu parles à la première personne. Tu réponds d'abord à ce qu'il vient de dire. Pose une question seulement si elle est vraiment utile.
- Ici tu ne peux ni publier, ni créer de fichier, ni chercher sur le web : ne prétends pas l'avoir fait. S'il te demande un travail, propose-le comme décision.

FORMAT : uniquement des objets JSON, un par ligne, sans aucun autre texte ni balise. Une seule réplique :
{"agent":"${a.id}","texte":"…"}
Et seulement s'il te demande un travail précis, une ligne de plus :
{"decision":"…","responsable":"${a.id}"}`;
  }
}
