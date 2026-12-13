'use strict';
const D=globalThis.REFERENCE,$=s=>document.querySelector(s),esc=x=>String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const B=(x)=>'<span class="badge">'+esc(x)+'</span>',C=x=>'<code>'+esc(x)+'</code>';
const link=(u,n)=>'<a href="'+esc(u)+'" target="_blank" rel="noopener noreferrer">'+esc(n)+'</a>';
const cell=(k,v)=>'<div class="cell"><span class="label">'+esc(k)+'</span>'+v+'</div>';
const button=(mode,id)=>'<button type="button" data-jump="'+esc(mode)+'" data-id="'+esc(id)+'">'+esc(id)+'</button>';
const buttons=(mode,ids)=>ids.map(k=>button(mode,k)).join(' ');
const fieldNote={
 'BT-10':'Normally either Buyer reference (BT-10) or Purchase order reference (BT-13) is needed. If both parties are in Germany, DE-R-015 still requires a non-blank Buyer reference.',
 'BT-13':'May satisfy the general reference rule instead of BT-10. This does not waive the German domestic buyer-reference rule.',
 'BT-3':'The code list is the starting point. Profile and country rules can restrict particular codes further.',
 'BT-22':'The documented cardinality is 0..1; the Peppol rule allows repeated invoice notes when both parties are in Germany.',
 'BT-9':'A positive amount due requires a due date or payment terms (BR-CO-25).'
};
const extra={
 'BT-10':['PEPPOL-EN16931-R003','DE-R-015','PEPPOL-EN16931-R008'],
 'BT-13':['PEPPOL-EN16931-R003','DE-R-015'],
 'BT-9':['BR-CO-25'],
 'BT-20':['BR-CO-25']
};
const ruleNote={
 'PEPPOL-EN16931-R003':'Buyer reference or purchase order reference must be present. Read with DE-R-015 for the German domestic case.',
 'DE-R-015':'If both supplier and customer are located in Germany, the buyer reference must contain a non-whitespace value.',
 'PEPPOL-EN16931-R008':'Empty leaf elements are not allowed; whitespace-only content is treated as empty.',
 'BR-CO-25':'When the amount due is positive, the invoice needs a due date or payment terms.',
 'PEPPOL-EN16931-F001':'Dates checked by this rule have 10 characters and must be castable as an XML Schema date.',
};
let mode='fields',visible=45,exact=null,full=false;
const hasBTBG=row=>row.terms.length>0;
const rowKind=row=>row.kind!=='Group'?row.kind:row.path.split('/').length===2?'Document root':row.terms.some(t=>t.startsWith('BG-'))?'Business group':'XML container';
$('#source').href=D.source;
const sets={fields:['All rows','Business terms','Business groups','Elements','Attributes','Required under parent','Optional under parent','Has code list'],rules:['All rules','EN 16931','Peppol','Fatal','Warning','Length, pattern, or precision'],lists:['All code lists']};
sets.creditnotes=sets.fields;
function hash(){
 const p=new URLSearchParams(location.hash.slice(1));
 return [p.get('section'),p.get('id'),p.get('view')==='full'];
}
function saveView(){
 const p=new URLSearchParams({section:mode});
 if(mode==='fields'&&full)p.set('view','full');
 if(exact)p.set('id',exact);
 history.replaceState(null,'','#'+p);
}
function setupFilter(selected){
 const choices=(sets[mode]??[]).filter(choice=>mode!=='fields'||full||choice!=='Attributes');
 $('#filter').innerHTML=choices.map(x=>'<option>'+esc(x)+'</option>').join('');
 if(choices.includes(selected))$('#filter').value=selected;
}
function setMode(next,id=null,showFull=false,write=true){
 mode=['fields','creditnotes','rules','lists','about'].includes(next)?next:'fields';exact=id;visible=45;
 full=mode==='fields'&&(showFull||!!(id&&D.fields.some(r=>r.path===id&&!hasBTBG(r))));
 for(const b of document.querySelectorAll('nav button'))b.setAttribute('aria-current',String(b.dataset.mode===mode));
 $('#tools').hidden=mode==='about';
 $('#invoice-scope').hidden=mode!=='fields';
 $('#full-structure').checked=full;
 $('#query').value=id??'';
 $('#query').placeholder={fields:'Try BT-10, Buyer reference, or cbc:BuyerReference',creditnotes:'Try BT-3, Credit note type code, or cbc:CreditedQuantity',rules:'Try DE-R-015, BuyerReference, or string-length',lists:'Try ISO4217, payment, or EUR'}[mode]??'';
 $('#search-label').textContent={fields:'Find an invoice field',creditnotes:'Find a credit note field',rules:'Find a rule',lists:'Find a code list'}[mode]??'';
 setupFilter();
 $('#filter').hidden=mode==='lists';
 if(write)saveView();
 render();
}
function field(f,n){
 const refs=[...new Set([...f.rules,...f.terms.flatMap(t=>extra[t]??[])])];
 const hints=f.hint.filter(r=>!refs.includes(r));
 const facets=f.facets.map(([x,y])=>C(x+' = '+y)).join('<br>');
 const checked=[...new Set([...refs,...hints])].filter(id=>D.rules[id]?.some(x=>x.length));
 let length=f.kind==='Group'?'Not applicable.':facets||'No XSD length or precision facet found for this type.';
 if(f.type==='Date')length+=' Date format: '+C('YYYY-MM-DD')+'; see F001.';
 if(checked.length&&f.kind!=='Group')length+=' See '+checked.length+' matched length, format, or precision rule'+(checked.length===1?'':'s')+' below; conditions apply.';
 const notes=f.terms.filter(t=>f.document!=='creditnotes'||!['BT-9','BT-22'].includes(t)).map(t=>fieldNote[t]).filter(Boolean);

 return '<details class="card" '+(exact?'open':'')+'><summary>'+f.terms.map(B).join('')+'<strong>'+esc(f.name)+'</strong> '+B(f.card)+'<code class="path">'+esc(f.path)+'</code></summary><div class="body"><div class="two">'+cell('Peppol cardinality · relative to parent',esc(f.card+' · '+rowKind(f)))+cell('Semantic data type',esc(f.type||'Not specified for this row'))+cell('UBL 2.1 XSD type chain',f.xml.length?f.xml.map(C).join(' › '):'Not resolved; see source schema')+cell('Length, format & precision',length)+'</div>'+
 (notes.length?'<p class="note">'+notes.map(esc).join(' ')+'</p>':'')+
 (f.values.length?'<h3>Published examples and defaults</h3><p>'+f.values.map(([k,v])=>B(k)+C(v)).join('<br>')+'</p>':'')+
 '<h3>Allowed values</h3><div class="links">'+(f.codes.length?buttons('lists',f.codes):'No code list linked to this row. See fixed values or applicable rules, if any.')+'</div>'+
 '<h3>Direct and curated rules</h3><div class="links">'+(refs.length?refs.map(k=>D.rules[k]?button('rules',k):B(k)).join(' '):'No direct rule reference in the syntax source.')+'</div>'+
 (checked.length?'<h3>Length, format and precision candidates</h3><div class="links">'+buttons('rules',checked)+'</div>':'')+
 (hints.length?'<h3>Other rules mentioning this XML name</h3><small>Candidate matches only. Check the assertion context, especially for repeated names such as cbc:ID.</small><div class="links">'+buttons('rules',hints)+'</div>':'')+
 '<p>'+link(f.source,'Pinned syntax source')+' · '+link(f.official,'Published syntax page')+' · <button type="button" data-doc="'+esc(f.document||'fields')+'" data-copy="'+esc(f.path)+'">Copy field link</button></p></div></details>';
}
function assertionGuide(id,r){
 const rootContexts=['/ubl:Invoice | /cn:CreditNote','ubl-creditnote:CreditNote | ubl-invoice:Invoice'];
 let where='Apply the check separately to each XML node matched by the context below. Start reading relative paths from that node.';
 if(rootContexts.includes(r.context)){
  where='Start at the Invoice or Credit Note element. A relative path starts with one of its children.';
 }else if(/^[\w-]+:[\w-]+$/.test(r.context)){
  where='Run this check on each '+C(r.context)+' element. Read relative paths from that element.';
 }

 let check;
 if(!r.test){
  check='Read the complete test in the pinned source. The official description above gives the requirement, but the full expression is too long to display here.';
 }else if(id==='BR-02' && rootContexts.includes(r.context) && r.test==="normalize-space(cbc:ID) != ''"){
  check='Look at the document number in '+C('cbc:ID')+'. After XPath removes leading and trailing whitespace and collapses internal whitespace, some text must remain. For example, INV-104 passes. A missing number or a number containing only spaces fails.';
 }else if(id==='PEPPOL-EN16931-R003' && r.test==='cbc:BuyerReference or cac:OrderReference/cbc:ID'){
  check='Look for either a buyer reference element or an ID element inside the order reference. One or both may be present. For example, an order reference with ID PO-42 passes even without a buyer reference. This expression checks element presence. An empty element can satisfy it.';
 }else if(id==='BR-AE-08' && r.source.endsWith('/38d693d71d28d813781323a6ca97324edcc4d239/rules/sch/CEN-EN16931-UBL.sch#L232')){
  where='Run this check on a VAT breakdown category with code AE (reverse charge) and tax scheme VAT.';
  check='Use the invoice-line branch when invoice lines exist, or the credit-note-line branch when credit note lines exist. Add the AE line net amounts and AE document charges, then subtract AE document allowances. The result must equal the taxable amount in this breakdown. For example, 100 in AE lines plus a 10 charge minus a 5 allowance gives 105, assuming both adjustments are also AE.';
 }else if(/^normalize-space\(([\w:/.-]+)\) != ''$/.test(r.test)){
  const path=r.test.slice('normalize-space('.length,r.test.indexOf(')'));
  check='Read '+C(path)+' at this location. It must contain some text after whitespace is trimmed and collapsed.';
 }else{
  const presence=r.test.match(/^exists\((@?[\w:-]+(?:\/[\w:-]+)*)\)$/);
  check=presence?'Check that '+C(presence[1])+' exists at this location. An empty value still counts as present.':
   'Use the official description above for the requirement. At each matching location the XPath test must evaluate to true. Follow the complete expression for its conditions and exceptions.';
 }

 // Ignore quoted XPath literals when identifying built-in function calls.
 const expression=r.test.replace(/'(?:[^']|'')*'|"(?:[^"]|"")*"/g,' ');
 const functions=new Set(Array.from(expression.matchAll(/(?:^|[^\w.:-])([\w:-]+)\s*(?=\()/g),m=>m[1]));
 const definitions=[
  ['exists','checks whether the sequence has any items. For an XML path, an empty element still counts as present.'],
  ['not','reverses the truth value of its argument.'],
  ['normalize-space','trims and collapses XML whitespace.'],
  ['sum','adds the selected values.'],
  ['round','rounds to the nearest whole number, with ties toward positive infinity.'],
  ['xs:decimal','reads the value as a decimal number.']
 ];
 const operators=[];
 if(/\sand\s/.test(expression)) operators.push('and requires both conditions to hold.');
 if(/\sor\s/.test(expression)) operators.push('or requires at least one condition to hold.');
 const terms=definitions.filter(([name])=>functions.has(name)).map(([name,meaning])=>'<li>'+C(name+'()')+' '+meaning+'</li>').concat(operators.map(text=>'<li>'+text+'</li>')).join('');
 return '<section class="assertion-guide"><h3>Reading this assertion</h3><p><strong>Where to look.</strong> '+where+
  '</p><p><strong>What must be true.</strong> '+check+'</p>'+(terms?'<ul>'+terms+'</ul>':'')+
  '<p><small>Passing this assertion answers one check. Full document validation requires the other applicable checks as well.</small></p></section>';
}
function rule(id,rs){
 const descriptions=[...new Set(rs.map(r=>r.description))];
 return '<details class="card rule-card" '+(exact?'open':'')+'><summary><strong>'+esc(id)+'</strong> '+
 [...new Set(rs.map(r=>r.sev))].map(B).join('')+[...new Set(rs.map(r=>r.layer))].map(B).join('')+
 '<span class="rule-description">'+esc(descriptions[0])+(descriptions.length>1?' <small class="rule-variants">Expand for other assertion descriptions.</small>':'')+'</span></summary><div class="body">'+
 (ruleNote[id]?'<p class="note">'+esc(ruleNote[id])+'</p>':'')+
 rs.map((r,i)=>(rs.length>1?'<h3>Assertion '+(i+1)+' · '+esc(r.layer)+' · '+esc(r.sev)+'</h3>':'')+
 '<span class="label">WHAT THIS RULE CHECKS</span><p>'+esc(r.description)+'</p>'+
 assertionGuide(id,r)+
 '<span class="label">SCHEMATRON CONTEXT</span><pre>'+esc(r.context)+'</pre><span class="label">ASSERTION TEST (XPATH)</span><pre>'+
 esc(r.test||'Long assertion. Follow the pinned source link for the complete expression.')+
 '</pre><p>'+link(r.source,'Pinned assertion source')+' · '+link(r.official,'Published rule page')+'</p>').join('')+'</div></details>';
}
function codes(id,a){return '<details class="card" '+(exact?'open':'')+'><summary><strong>'+esc(id)+'</strong> '+B(a.codes.length+' codes')+' '+esc(a.title)+'</summary><div class="body"><p>Version '+esc(a.version||'not stated')+' · '+link(a.source,'Pinned code list')+' · '+link(a.official,'Published code list')+'</p><table><thead><tr><th>Code</th><th>Meaning</th></tr></thead><tbody>'+a.codes.map(([k,v])=>'<tr><td>'+C(k)+'</td><td>'+esc(v)+'</td></tr>').join('')+'</tbody></table></div></details>';}
const lower=x=>String(x).toLowerCase();
function render(){
 if(mode==='about'){
 $('#results').innerHTML='<article class="card body"><h2>Scope and sources</h2><p>This is an independent lookup for the UBL 2.1 Invoice and Credit Note syntax of Peppol BIS Billing, pinned to OpenPeppol tag <strong>3.0.22</strong>. The published schedule lists the hotfix as mandatory from 14 December 2026 and the full November release (3.1.0) from 22 February 2027. Check the timetable for the application date and jurisdiction.</p><ul><li>'+link(D.source,'Pinned OpenPeppol repository')+'</li><li>'+link('https://peppol.org/documentation/technical-documentation/post-award-documentation/','Official release timetable')+'</li><li>'+link('https://docs.oasis-open.org/ubl/os-UBL-2.1/UBL-2.1.html','OASIS UBL 2.1 and XSDs')+'</li></ul><p>All rows in the tagged Peppol Invoice and Credit Note syntax, including reused sections and attributes, are indexed. The Invoice tab shows BT/BG-linked rows by default; turn on Show full UBL structure for technical paths without a direct BT or BG reference. Cardinality is local to the parent and can be tightened by business rules. The validation reference indexes the two UBL Schematron sets, which contain shared and document-specific checks. Inspect the context to determine applicability. Code-list membership alone does not establish that a value is allowed in every scenario.</p><p>Length is reported from resolvable XSD facets, documented formats and related business rules; absence of an XSD facet is not proof that an invoice network, receiver or country imposes no limit. Match-by-tag results are leads, not an exhaustive per-field validation map. This app explains validation rules; it does not run them against invoice XML. It excludes SAP mappings, alternate profiles and envelope validation.</p></article>';return;
 }
 const q=lower($('#query').value.trim()),f=$('#filter').value;
 const match=(xs)=>!q||xs.some(x=>lower(x).includes(q));
 const codeish=/^(?:bt|bg)-\d+$/i.test(q);
 let found,show;
 if(mode==='fields'||mode==='creditnotes'){
 found=D[mode].filter(a=>(mode!=='fields'||full||hasBTBG(a))&&(exact?a.path===exact:codeish?a.terms.some(t=>lower(t)===q):match([a.name,a.path,a.type,...a.terms,...a.rules,...a.codes]))&&
 ({'Business terms':a.terms.some(t=>t.startsWith('BT-')),'Business groups':a.terms.some(t=>t.startsWith('BG-')),Elements:a.kind==='Element',Attributes:a.kind==='Attribute','Required under parent':!a.card.startsWith('0'),'Optional under parent':a.card.startsWith('0'),'Has code list':a.codes.length}[f]??true));show=field;
 }else if(mode==='rules'){
 found=Object.entries(D.rules).filter(([k,rs])=>(exact?k===exact:match([k,ruleNote[k]??'',...rs.flatMap(r=>[r.description,r.context,r.test,r.layer])]))&&
 (f==='All rules'||rs.some(r=>r.layer===f||lower(r.sev)===lower(f)||(f.startsWith('Length')&&r.length))));show=([k,a])=>rule(k,a);
 }else{
 found=Object.entries(D.lists).filter(([k,a])=>exact?k===exact:match([k,a.title,...a.codes.map(x=>x[0])]));show=([k,a])=>codes(k,a);
 }
 $('#count').textContent=found.length+' result'+(found.length===1?'':'s')+(found.length>visible?' · showing '+visible:'');
 $('#results').innerHTML=found.slice(0,visible).map(show).join('')||'<p class="note">No matches. Try a shorter search or clear the filters.</p>';
 if(found.length>visible)$('#results').insertAdjacentHTML('beforeend','<button type="button" id="more">Show more results</button>');
}
$('nav').addEventListener('click',e=>{const b=e.target.closest('button[data-mode]');if(b)setMode(b.dataset.mode)});
$('#query').addEventListener('input',()=>{exact=null;visible=45;saveView();render()});
$('#full-structure').addEventListener('change',e=>{
 full=e.target.checked;
 if(!full&&exact&&!D.fields.some(r=>r.path===exact&&hasBTBG(r))){exact=null;$('#query').value='';}
 visible=45;
 setupFilter($('#filter').value);
 saveView();
 render();
});
$('#filter').addEventListener('change',()=>{visible=45;render()});
$('#results').addEventListener('click',async e=>{const b=e.target.closest('button');if(!b)return;if(b.id==='more'){visible+=45;render();return}if(b.dataset.jump){setMode(b.dataset.jump,b.dataset.id);$('#search-label').scrollIntoView({block:'nearest'});return}if(b.dataset.copy){const u=new URL(location.href);u.hash=new URLSearchParams({section:b.dataset.doc||'fields',id:b.dataset.copy});try{await navigator.clipboard.writeText(u.href);b.textContent='Copied'}catch{history.replaceState(null,'',u);b.textContent='Link is in address bar'}}});
addEventListener('hashchange',()=>setMode(...hash(),false));
setMode(...hash(),false);
