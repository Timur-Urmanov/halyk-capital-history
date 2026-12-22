// Lightweight DOM contract test for the embedded script; not a browser/layout test.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const h=fs.readFileSync('docs/index.html','utf8');
const ids={};
class El{
  constructor(tag){this.tag=tag;this.children=[];this.style={};this.dataset={};this.attrs={};this.value="";this.textContent="";this.checked=false;this.events={};this.open=false;}
  append(...x){this.children.push(...x)}
  replaceChildren(...x){this.children=x}
  setAttribute(k,v){this.attrs[k]=v}
  addEventListener(k,v){this.events[k]=v}
  insertRow(){let r=new El('tr');this.append(r);return r}
  insertCell(){let r=new El('td');this.append(r);return r}
  createTHead(){let r=new El('thead');this.append(r);return r}
  createTBody(){let r=new El('tbody');this.append(r);return r}
  showModal(){this.open=true}
  close(){this.open=false}
}
for(const m of h.matchAll(/<([a-z][a-z0-9]*)[^>]*\bid="([^"]+)"/gi)){
 const e=ids[m[2]]=new El(m[1]); if(['SELECT','select'].includes(m[1]))e.value='all';
}
const buttons=['amount_m','price','shares'].map(mode=>{let b=new El('button');b.dataset.mode=mode;return b})
const document={
 getElementById(id){if(!ids[id])throw Error('Missing '+id);return ids[id]},
 createElement(t){return new El(t)},createElementNS(ns,t){return new El(t)},createTextNode(x){return x},
 querySelectorAll(s){if(s==='#tradeMode button')return buttons;if(s==='.snap-row')return ids.snapshots.children;return []}
};
const ctx={document,window:{},URL,Intl,console};
vm.runInNewContext(h.match(/<script>([\s\S]*?)<\/script>/)[1],ctx);
assert.equal(ids.snapshots.children.length,16);
assert.equal(ids.tradeChart.children.length,4);
assert.equal(ids.shareChart.children.length,3);
assert.equal(ids.stateFlows.children.length,5);
assert.equal(ids.ledgerRows.children.length,34);
assert.equal(ids.hypotheses.children.length,104);
assert.ok(ids.earlyCapital.children.length>10);
assert.ok(ids.nelsonCapital.children.length>15);
assert.equal(ids.dormantProfit.children.length,3);
assert.equal(ids.dormantBonds.children.length,3);
assert.equal(ids.dormantHypotheses.children.length,40);
assert.equal(ids.contextStats.children.length,4);
assert.equal(ids.preprivGraph.children[0].tag,'svg');
assert.equal(ids.preprivEdges.children.length,13);
ids.preprivFilter.value='deal';ids.preprivFilter.onchange();assert.ok(ids.preprivEdges.children.length>0 && ids.preprivEdges.children.length<13);
assert.equal(ids.counterGraph.children[0].tag,'svg');
assert.ok(ids.npfCapitalDetails.children.length>5);
assert.ok(ids.consortiumCapital.children.length>=6);
assert.ok(ids.mercuryTrace.children.length>20);
assert.ok(ids.dostarTrace.children.length>20);
assert.ok(ids.npfPortfolio.children.length>10);
assert.ok(ids.counterNpf.children.length>5);
assert.equal(ids.counterEdges.children.length,315);
ids.counterFilter.value='post';ids.counterFilter.onchange();assert.equal(ids.counterEdges.children.length,11);
ids.counterFilter.value='npc';ids.counterFilter.onchange();assert.equal(ids.counterEdges.children.length,19);assert.ok(ids.counterNpc.children.length>1);
ids.counterFilter.value='card';ids.counterFilter.onchange();assert.equal(ids.counterEdges.children.length,7);
for (const [filter,count] of [['career',11],['telecom',30],['venture',9],['capital',184]]) {ids.counterFilter.value=filter;ids.counterFilter.onchange();assert.equal(ids.counterEdges.children.length,count);}
assert.ok(ids.contextHypotheses.children.length>=5);
assert.equal(ids.relationGraph.children[0].tag,'svg');
ids.edgeFilter.value='2004';ids.edgeFilter.onchange();assert.ok(ids.edgeRows.children.length>0);assert.ok(ids.edgeRows.children.length<25);
assert.equal(ids.heroStats.children.length,4);
assert.equal(ids.heroStats.children[1].children[1].textContent,'80,92%');
ids.snapshots.children[0].events.click();
assert.equal(ids.snapshots.children[0].attrs['aria-pressed'],'true');
buttons[1].onclick();
assert.equal(buttons[1].attrs['aria-pressed'],'true');
ids.sourceSearch.value='ALMXFS04';ids.sourceSearch.oninput();
assert.ok(ids.sources.children.length>=1);
ids.sources.children.find(x=>x.children[1].textContent==='ALMXFS04').children[1].events.click();
assert.equal(ids.sourceDialog.open,true);
ids.dialogClose.onclick();assert.equal(ids.sourceDialog.open,false);
ids.ledgerFilter.value='flow';ids.ledgerFilter.onchange();
assert.ok(ids.ledgerRows.children.length<34);
ids.claimSearch.value='H425';ids.claimSearch.oninput();
assert.equal(ids.claims.children.length,1);
console.log('Dashboard JavaScript: initialization, chart filter, selection, source and ledger filters, source modal, claim lookup PASS');
