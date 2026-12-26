// No npm dependencies. Test the same source loaded by the browser.
const test=require('node:test'),assert=require('node:assert/strict');
const {readFileSync}=require('node:fs'),vm=require('node:vm');
const env=vm.createContext({window:{},lookups:new Map()});
for(const f of ["synthetic.js","roles.js"])vm.runInContext(readFileSync(f,"utf8"),env);
const p=env.window.sample;
p.credit49=new Map(Object.entries(env.window.SYNTHETIC_ORDERS));
p.base49=env.window.DEMO49.items;
const role=i=>env.role49(p.works[i],p);
test('order, contribution and correspondence are independent',()=>{
 const item=role(1);
 assert.equal(item.position,2);
 assert.equal(item.alpha,true);
 assert.deepEqual(Array.from(item.evidence.filter(x=>x.target),x=>x.kind),["cofirst"]);
 assert.deepEqual(Array.from(role(2).evidence,x=>x.kind),["equal","equal"]);
 assert.equal(role(3).position,4);assert.equal(role(3).evidence.length,0);
 assert.equal(role(4).count,1);
});
test('unmarked track stays unknown',()=>{
 assert.equal(env.track49({venue:"ACL"}).track,"未标明");
 assert.equal(env.track49({venue:"ACL Findings"}).track,"Findings");
 assert.equal(env.track49({doi:"10.18653/v1/2025.acl-main.9"}).track,"Main");
 assert.equal(env.track49({venue:"SODA"}).alpha,true);
 assert.equal(env.track49({venue:"Eurocryptography"}).alpha,false)
});
test('disputed count suppresses selected-author match',()=>{
 const work=p.works[1],profile={...p,base49:{[work.key]:{position:2,count:55}}};
 const x=env.role49(work,profile);
 assert.equal(x.position,null);assert(!x.evidence.some(e=>e.target));
});
test('differing correspondence lists retain both sources for inspection',()=>{
 const w=p.works[1],entry=structuredClone(p.credit49.get(w.key));
 entry.order.openalex={state:"ok",count:4,items:[{position:2,name:p.name,roles:[{kind:"corresponding"}]}]};
 const x=env.role49(w,{...p,credit49:new Map([[w.key,entry]])});
 assert(x.correspondenceDiffers);
 const contacts=x.evidence.filter(e=>e.kind==="corresponding");
 assert.equal(contacts.length,2);assert(!contacts.some(e=>e.target));
});
test('repeated name does not highlight a person',()=>{
 const w=p.works[1],entry=structuredClone(p.credit49.get(w.key));
 entry.order.authors[2].name=p.name;
 assert(!env.role49(w,{...p,credit49:new Map([[w.key,entry]])}).evidence.some(e=>e.target))
});
