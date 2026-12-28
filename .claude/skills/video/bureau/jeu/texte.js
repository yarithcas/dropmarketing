/* Du texte vers la page. Tout ce qui vient de la base est échappé ici, jamais ailleurs. */
export const fr = s => String(s ?? '').replace(/« /g, '«\u00a0').replace(/ ([»:;!?%€])/g, '\u00a0$1');
export const E = s => fr(s).replace(/[&<>"']/g, c => '&#' + c.charCodeAt(0) + ';');
export const relatif = iso => { const t = Date.parse(iso); if (!t) return ''; const m = Math.round((Date.now() - t) / 6e4); if (m < 1) return "à l'instant"; if (m < 60) return `il y a ${m}\u00a0min`; const h = Math.round(m / 60); return h < 24 ? `il y a ${h}\u00a0h` : new Date(t).toLocaleDateString('fr-FR', { day: 'numeric', month: 'long' }); };
/* Un fichier déposé au bureau, ou rien si l'identifiant est bizarre. */
export const depot = id => /^[\w.-]{6,120}$/.test(id || '') ? '/_blob/' + id : '';

/* Mise en page des travaux : tout est échappé d'abord, puis seules ces marques deviennent du HTML. */
const enLigne = s => E(s).replace(/`([^`]+)`/g,'<code>$1</code>').replace(/\*\*(.+?)\*\*/g,'<b>$1</b>').replace(/(^|[\s(«\u00a0>])[*_]([^*_\s][^*_]*)[*_](?=[\s).,;:!?»<\u00a0]|$)/g,'$1<i>$2</i>').replace(/&#60;br ?\/?&#62;/g,'<br>').replace(/\[([^\]]+)\]\((https:\/\/[^\s)]+)\)/g,'<a href="$2" target="_blank" rel="noopener">$1</a>').replace(/(^|[\s(])(https:\/\/[^\s<)]+[^\s<).,;])/g,'$1<a href="$2" target="_blank" rel="noopener">$2</a>');
export function enPage(t) {
 const L=String(t||'').replace(/\r/g,'').split('\n'),o=[],tab=/^\s*\|.*\|\s*$/,puce=/^\s*(?:[-*•]|\d+[.)])\s+/;let i=0;
 const cases=l=>l.trim().replace(/^\||\|$/g,'').split(/(?<!\\)\|/).map(c=>enLigne(c.trim().replace(/\\\|/g,'|')));
 while(i<L.length){
  const l=L[i],h=l.match(/^(#{1,6})\s+(.*)/);
  if(!l.trim())i++;
  else if(/^\s*```/.test(l)){const b=[];for(i++;i<L.length&&!/^\s*```/.test(L[i]);i++)b.push(L[i]);i++;o.push('<div class="bloc"><pre>'+b.join('\n').replace(/[&<>]/g,c=>'&#'+c.charCodeAt(0)+';')+'</pre><button class="b" type="button" data-copier aria-live="polite">Copier</button></div>')}
  else if(tab.test(l)&&/^\s*\|[\s:|-]+\|\s*$/.test(L[i+1]||'')){const t=cases(l),r=[];for(i+=2;i<L.length&&tab.test(L[i]);i++)r.push(cases(L[i]));o.push(`<div class="defile" tabindex="0"><table><thead><tr>${t.map(c=>`<th>${c}</th>`).join('')}</tr></thead><tbody>${r.map(x=>`<tr>${x.map(c=>`<td>${c}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`)}
  else if(h){const n=h[1].length<3?4:5;o.push(`<h${n}>${enLigne(h[2])}</h${n}>`);i++}
  else if(/^\s*([-*_])(\s*\1){2,}\s*$/.test(l)){o.push('<hr>');i++}
  else if(puce.test(l)){const n=/^\s*\d/.test(l),r=[];for(;i<L.length&&L[i].trim()&&(puce.test(L[i])||/^\s{2,}/.test(L[i]));i++)puce.test(L[i])?r.push(L[i].replace(puce,'')):r[r.length-1]+=' '+L[i].trim();o.push(`<${n?'ol':'ul'}>${r.map(x=>`<li>${enLigne(x.replace(/^\[ \]/,'☐').replace(/^\[x\]/i,'☑'))}</li>`).join('')}</${n?'ol':'ul'}>`)}
  else if(/^\s*>/.test(l)){const r=[];for(;i<L.length&&/^\s*>/.test(L[i]);i++)r.push(enLigne(L[i].replace(/^\s*>\s?/,'')));o.push(`<blockquote>${r.join('<br>')}</blockquote>`)}
  else{const r=[];do r.push(enLigne(L[i++]));while(i<L.length&&L[i].trim()&&!/^\s*(#{1,6}\s|>|```|\|)/.test(L[i])&&!puce.test(L[i]));o.push(`<p>${r.join('<br>')}</p>`)}
 }
 return o.join('');
}
