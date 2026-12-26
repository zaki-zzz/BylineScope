"use strict";
// Pure pixel comparison. The caller owns decoding, labels and persistence.
const FigureMatch=(()=>{
 const N=64, CELLS=N*N, PAD=4;
 const LIMITS=Object.freeze({minSide:24,minContrast:5,minCells:7,maxAspectDelta:.12,
  minScore:.83,minStructure:.78,minOverlap:.72});
 const round=n=>Math.round(n*1e5)/1e5;
 const clamp=n=>Math.min(1,Math.max(0,n));
 function check(im){
  if(!im||![im.width,im.height].every(x=>Number.isInteger(x)&&x>0&&x<=480)||
     !(im.data instanceof Uint8ClampedArray)||im.data.length!==im.width*im.height*4)
   throw new TypeError("Expected a 1–480 px RGBA ImageData region")
 }
 function rgb({data}){
  // Composite transparent pixels over white; hidden RGB is never evidence.
  const color=new Uint8ClampedArray(data.length/4*3);
  for(let i=0,k=0;i<data.length;i+=4){
   const alpha=data[i+3]/255;
   for(let c=0;c<3;c++)color[k++]=255-alpha*(255-data[i+c])
  }
  return color
 }
 function quantile(hist,n){
  for(let k=0;k<256;k++)if((n-=hist[k])<=0)return k;
  return 255
 }
 function boundary(rgb,w,h){
  // A perimeter dominated by one colour is a plausible page margin.
  const perimeter=[],hist=Array.from({length:3},()=>new Uint16Array(256));
  function add(x,y){
   const i=(y*w+x)*3;
   perimeter.push(i);
   for(let c=0;c<3;c++)hist[c][rgb[i+c]]++
  }
  for(let x=0;x<w;x++){add(x,0);add(x,h-1)}
  for(let y=1;y<h-1;y++){add(0,y);add(w-1,y)}
  const bg=hist.map(v=>quantile(v,perimeter.length/2));
  const ink=i=>Math.max(Math.abs(rgb[i]-bg[0]),Math.abs(rgb[i+1]-bg[1]),Math.abs(rgb[i+2]-bg[2]))>16;
  const full={x:0,y:0,width:w,height:h};
  // A dark axis touching two sides can dominate the perimeter of a chart.
  const tolerance=Math.min(...bg)>184 ? .38 : .10;
  if(perimeter.filter(ink).length>tolerance*perimeter.length)return full;
  const rows=new Uint16Array(h),cols=new Uint16Array(w);
  for(let y=0,i=0;y<h;y++)for(let x=0;x<w;x++,i+=3){
   if(ink(i)){rows[y]++;cols[x]++}
  }
  const x=cols.findIndex(n=>n>=Math.max(2,.006*h));
  const y=rows.findIndex(n=>n>=Math.max(2,.006*w));
  if(x<0||y<0)return full;
  const right=cols.findLastIndex(n=>n>=Math.max(2,.006*h));
  const bottom=rows.findLastIndex(n=>n>=Math.max(2,.006*w));
  return {x,y,width:right-x+1,height:bottom-y+1}
 }
 // Separable area averaging. Fractional edge pixels count proportionally.
 function spans(size){
  return Array.from({length:N},(_,k)=>{
   const a=k*size/N,b=(k+1)*size/N,result=[];
   for(let i=Math.floor(a);i<b;i++)result.push([i,(Math.min(b,i+1)-Math.max(a,i))/(b-a)]);
   return result
  })
 }
 function sample(src,stride,{x,y,width,height}){
  const cols=spans(width),rows=spans(height),line=N*3;
  const tmp=new Float32Array(height*line),out=new Float32Array(CELLS*3);
  for(let j=0;j<height;j++)for(let k=0;k<N;k++){
   const to=j*line+k*3,base=((y+j)*stride+x)*3;
   for(const [dx,weight] of cols[k]){
    const from=base+3*dx;
    for(let c=0;c<3;c++)tmp[to+c]+=weight*src[from+c]
   }
  }
  for(let j=0;j<N;j++)for(const [dy,weight] of rows[j]){
   for(let i=0;i<line;i++)out[j*line+i]+=weight*tmp[dy*line+i]
  }
  return out
 }
 function smooth(v){
  const tmp=new Float32Array(v.length),out=new Float32Array(v.length);
  for(let i=3;i<v.length-3;i++)tmp[i]=(v[i-3]+3*v[i]+v[i+3])/5;
  for(let i=N*3;i<v.length-N*3;i++)out[i]=(tmp[i-3*N]+3*tmp[i]+tmp[i+3*N])/5;
  return out
 }
 function difference(color,i,j){
  return Math.max(Math.abs(color[i]-color[j]),Math.abs(color[i+1]-color[j+1]),Math.abs(color[i+2]-color[j+2]))
 }
 function removeGrid(v){
  // Grid intensity repeats along entire rows and columns. Estimate a
  // flat background at either end of each channel's range. Short traces
  // and points are not long enough to dominate the line percentiles.
  const hist=Array.from({length:3},()=>new Uint16Array(256));
  for(let i=0;i<v.length;i++)hist[i%3][Math.round(v[i])]++;
  const high=hist.map(h=>quantile(h,.90*CELLS)),low=hist.map(h=>quantile(h,.10*CELLS));
  let bright=0,dark=0;
  for(let i=0;i<v.length;i+=3){
   if(v[i]>=high[0]-16&&v[i+1]>=high[1]-16&&v[i+2]>=high[2]-16)bright++;
   if(v[i]<=low[0]+16&&v[i+1]<=low[1]+16&&v[i+2]<=low[2]+16)dark++
  }
  if(Math.max(bright,dark)<.32*CELLS)return false;
  const inverted=dark>bright;
  if(inverted)for(let i=0;i<v.length;i++)v[i]=255-v[i];
  const white=(inverted?low.map(x=>255-x):high).map(x=>Math.max(1,x));
  function profile(horizontal){
   const values=new Float32Array(N*3),hist=new Uint16Array(256);
   for(let t=0;t<N;t++)for(let c=0;c<3;c++){
    hist.fill(0);
    for(let s=0;s<N;s++)hist[Math.round(v[3*(horizontal?t*N+s:s*N+t)+c])]++;
    values[3*t+c]=quantile(hist,.85*N)
   }
   return values
  }
  const rows=profile(true),cols=profile(false);
  for(let y=0,k=0;y<N;y++)for(let x=0;x<N;x++)for(let c=0;c<3;c++,k++)
   v[k]=Math.max(0,rows[3*y+c]*cols[3*x+c]/white[c]-v[k]);
  return true
 }
 function features(v){
  const chart=removeGrid(v),color=smooth(v);
  const avg=[0,0,0],count=(N-PAD*2)**2;
  function interior(fn){
   for(let y=PAD;y<N-PAD;y++)for(let x=PAD;x<N-PAD;x++)fn(x,y,y*N+x,(y*N+x)*3)
  }
  interior((x,y,i,k)=>{
   for(let c=0;c<3;c++)avg[c]+=color[k+c]/count
  });
  let variance=0;
  interior((x,y,i,k)=>{
   for(let c=0;c<3;c++)variance+=(color[k+c]-avg[c])**2
  });
  const contrast=Math.sqrt(variance/(count*3));
  if(contrast<LIMITS.minContrast)return {reason:"low_contrast"};
  const signal=new Float32Array(color.length),edges=new Float32Array(CELLS),tiles=new Float32Array(64);
  const center=chart?[0,0,0]:avg;
  let norm=0,mass=0,sx=0,sy=0,sxx=0,syy=0,sxy=0;
  interior((x,y,i,k)=>{
   const deviation=Math.max(Math.abs(color[k]-center[0]),Math.abs(color[k+1]-center[1]),Math.abs(color[k+2]-center[2]));
   const scale=Math.min(1,90/Math.max(1,deviation));
   for(let c=0;c<3;c++){
    signal[k+c]=(color[k+c]-center[c])*scale;
    norm+=signal[k+c]**2
   }
   const edge=Math.max(difference(color,k,k-3),difference(color,k,k+3),
    difference(color,k,k-3*N),difference(color,k,k+3*N));
   edges[i]=clamp((edge-3)/Math.max(24,contrast));
   const m=edges[i];
   mass+=m;sx+=m*x;sy+=m*y;sxx+=m*x*x;syy+=m*y*y;sxy+=m*x*y;
   if(edge>9&&(!chart||deviation>12))tiles[(y>>3)*8+(x>>3)]+=edges[i]
  });
  if(mass<30||tiles.filter(x=>x>=2).length<LIMITS.minCells||!norm)return {reason:"sparse"};
  // Reject a single nearly straight trace. Its narrowest spatial spread
  // (smaller eigenvalue of weighted edge-position covariance) is tiny.
  const vx=sxx/mass-(sx/mass)**2,vy=syy/mass-(sy/mass)**2,cov=sxy/mass-sx*sy/(mass*mass);
  if((vx+vy-Math.hypot(vx-vy,2*cov))/2<5)return {reason:"sparse"};
  return {signal,edges,norm,mass}
 }
 const orientations=[];
 for(const mirror of [false,true])for(const rotation of [0,90,180,270]){
  // Pull back an output point from A to B, reversing the forward transform.
  const indices=new Uint16Array(CELLS);
  for(let y=0;y<N;y++)for(let x=0;x<N;x++){
   let u=x,v=y;
   for(let r=0;r<rotation;r+=90)[u,v]=[v,N-1-u];
   indices[y*N+x]=v*N+(mirror?N-1-u:u)
  }
  orientations.push({mirror,rotation,indices})
 }
 function score(left,right,a,b,{mirror,rotation,indices}){
  const shapeA=a.width/a.height,shapeB=rotation%180?b.height/b.width:b.width/b.height;
  const aspectDelta=1-Math.min(shapeA,shapeB)/Math.max(shapeA,shapeB);
  let dot=0,common=0;
  for(let i=0;i<CELLS;i++){
   const j=indices[i];
   common+=Math.min(left.edges[i],right.edges[j]);
   for(let c=0;c<3;c++)dot+=left.signal[i*3+c]*right.signal[j*3+c]
  }
  const structure=clamp(dot/Math.sqrt(left.norm*right.norm));
  const overlap=clamp(2*common/(left.mass+right.mass));
  return {rotation,mirror,structure,overlap,aspectDelta,score:.6*structure+.4*overlap}
 }
 function compare(first,second){
  check(first);check(second);
  const exact=first.width===second.width&&first.height===second.height&&first.data.every((v,i)=>v===second.data[i]);
  const x=rgb(first),y=rgb(second);
  const a=boundary(x,first.width,first.height),b=boundary(y,second.width,second.height);
  const base={method:"figure-match/1",exact,a,b};
  const insufficient=reason=>({...base,status:"insufficient",reason,rotation:0,mirror:false,structure:null,
   overlap:null,score:null,aspectDelta:null});
  if(Math.min(a.width,a.height,b.width,b.height)<LIMITS.minSide)return insufficient("small");
  const left=features(sample(x,first.width,a)),right=features(sample(y,second.width,b));
  if(left.reason||right.reason)return insufficient([left.reason,right.reason].includes("low_contrast")?"low_contrast":"sparse");
  const results=orientations.map(o=>score(left,right,a,b,o));
  const eligible=results.filter(r=>r.aspectDelta<=LIMITS.maxAspectDelta);
  const best=(eligible.length?eligible:results).reduce((a,b)=>b.score>a.score+1e-12?b:a);
  const matched=eligible.length&&best.score>=LIMITS.minScore&&best.overlap>=LIMITS.minOverlap&&best.structure>=LIMITS.minStructure;
  return {...base,status:matched?"candidate":"different",reason:matched?"similar":eligible.length?"mismatch":"aspect",
   rotation:best.rotation,mirror:best.mirror,score:round(best.score),structure:round(best.structure),
   overlap:round(best.overlap),aspectDelta:round(best.aspectDelta)}
 }
 return Object.freeze({compare,limits:LIMITS})
})();
if(typeof module!=="undefined"&&module.exports)module.exports=FigureMatch;
