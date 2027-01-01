"use strict";
// Only selected files enter this reader. No viewer, URL input or fallback fetch.
window.BrowserPdf=(()=>{
 const version="6.5.438",engine="PDF.js "+version,side=1800;
 let loading,mode=!live;
 const issue={
  size:"PDF 须非空且不超过 24 MiB。 Choose a PDF up to 24 MiB.",
  type:"文件头不是 PDF。 Check the PDF header.",
  setup:"请完整解压并使用新版浏览器。 Extract all files and use a current browser.",
  limit:"内容过多，请缩小范围。 Document exceeds the text or layout limit.",
  password:"无法打开加密文档。 This PDF requires a password.",
  page:"页码超出范围。 Check the page number.",
  no_text:"没找到可读取的文字层。 No usable text layer. Try an accessible PDF.",
  timeout:"读取超时，请缩小文件。 Local PDF task timed out.",
  failed:"PDF 读取失败，请检查原件或改用 Poppler。 PDF unavailable. Check the original or try Poppler."
 };
 const error=code=>Object.assign(Error(issue[code]||issue.failed),{code});
 const openEngine=()=>{
  if(!loading)loading=new Promise((resolve,reject)=>{
   const el=document.createElement("script");
   el.src="pdfjs-browser.min.js";
   el.onload=()=>globalThis.pdfjsLib?.version===version&&globalThis.BylinePdfAssets?resolve(globalThis.pdfjsLib):reject(error("setup"));
   el.onerror=()=>reject(error("setup"));
   document.head.append(el)
  });
  return loading
 };
 class EmbeddedData{
  async fetch({kind,filename}){
   const dir=kind==="cMapUrl"?"cmaps":kind==="standardFontDataUrl"?"standard_fonts":"";
   if(!dir||!/^[-_a-zA-Z0-9.]+$/.test(filename))throw error("failed");
   const data=BylinePdfAssets.files[dir+"/"+filename];
   if(!data)throw error("failed");
   return Uint8Array.from(atob(data),c=>c.charCodeAt(0))
  }
 }
 function dimension(page){
  const {width,height}=page.getViewport({scale:1});
  if(![width,height].every(x=>Number.isFinite(x)&&x>0))throw error("page");
  return page.getViewport({scale:(side-0.001)/Math.max(width,height)})
 }
 async function layout(page,view){
  const content=await page.getTextContent();
  return BrowserLines.read(content,view)
 }
 async function render(page,view,lib){
  const canvas=document.createElement("canvas");
  canvas.width=Math.ceil(view.width);canvas.height=Math.ceil(view.height);
  if(!canvas.width||!canvas.height||canvas.width>side||canvas.height>side)throw error("page");
  const ctx=canvas.getContext("2d",{alpha:false});
  if(!ctx)throw error("setup");
  try{
   await page.render({canvasContext:ctx,viewport:view,annotationMode:lib.AnnotationMode.DISABLE,background:"#fff"}).promise;
   const image=canvas.toDataURL("image/png");
   if(!image.startsWith("data:image/png;base64,"))throw error("failed");
   return {image,width:canvas.width,height:canvas.height}
  }finally{canvas.width=canvas.height=0}
 }
 async function run(file,signal,work){
  signal?.throwIfAborted();
  if(!file?.size||file.size>24*1024*1024)throw error("size");
  const bytes=new Uint8Array(await file.arrayBuffer());
  if(String.fromCharCode(...bytes.subarray(0,5))!=="%PDF-")throw error("type");
  const sha256=await BylineBag.hash(bytes),lib=await openEngine();
  signal?.throwIfAborted();
  let task,url,port,worker,abort,timer,running=true;
  const deadline=new Promise((_,reject)=>{
   timer=setTimeout(()=>reject(error("timeout")),45000);
   abort=()=>reject(signal.reason||new DOMException("Cancelled","AbortError"));
   signal?.addEventListener("abort",abort,{once:true})
  });
  try{
   url=URL.createObjectURL(new Blob([BylinePdfAssets.worker],{type:"text/javascript"}));
   port=new Worker(url,{name:"Byline PDF"});
   const failure=new Promise((_,reject)=>port.addEventListener("error",()=>reject(error("setup")),{once:true}));
   worker=new lib.PDFWorker({port,verbosity:0});
   task=lib.getDocument({data:bytes,worker,verbosity:0,stopAtErrors:true,enableXfa:false,
    useSystemFonts:true,isEvalSupported:false,useWasm:false,useWorkerFetch:false,
    BinaryDataFactory:EmbeddedData,maxImageSize:24000000,canvasMaxAreaInBytes:96*1024*1024});
   const action=task.promise.then(async doc=>{
    const result=await work(doc,lib,()=>{if(!running)throw error("timeout");signal?.throwIfAborted()});
    return {...result,sha256,engine,total:doc.numPages}
   });
   return await Promise.race([action,failure,deadline])
  }catch(e){
   if(signal?.aborted)signal.throwIfAborted();
   if(e.name==="PasswordException")throw error("password");
   if(Object.hasOwn(issue,e.code))throw e;
   throw error(e.message==="limit"?"limit":"failed")
  }finally{
   running=false;clearTimeout(timer);
   signal?.removeEventListener("abort",abort);
   try{
    if(task)await Promise.race([task.destroy().catch(()=>{}),new Promise(r=>setTimeout(r,800))])
   }finally{
    try{worker?.destroy()}finally{port?.terminate();if(url)URL.revokeObjectURL(url)}
   }
  }
 }
 async function extract(file,signal){
  return run(file,signal,async(doc,lib,check)=>{
   const pages=[],notes=[],encoder=new TextEncoder();
   let size=0;
   for(let i=1;i<=Math.min(doc.numPages,160);i++){
    check();
    const page=await doc.getPage(i);
    try{
     const result=await layout(page,dimension(page));
     const text=result.lines.map(l=>l.text).join("\n");
     size+=encoder.encode(text).byteLength+1;
     if(size>4*1024*1024)throw error("limit");
     pages.push(text);
     for(const n of result.notes)notes.push("P"+i+" · "+n)
    }finally{page.cleanup()}
   }
   if(!pages.some(s=>s.trim()))throw error("no_text");
   return {pages,notes,truncated:doc.numPages>160,layoutPartial:notes.length>0}
  })
 }
 async function raster(file,n,signal,withLines=false,marks=[]){
  return run(file,signal,async(doc,lib)=>{
   if(!Number.isInteger(n)||n<1||n>doc.numPages)throw error("page");
   const page=await doc.getPage(n),view=dimension(page);
   const boxes=withLines?await layout(page,view):{};
   if(withLines&&marks.length){
    const lines=marks.map(m=>boxes.lines[m.index]);
    if(lines.every((line,i)=>line&&line.text===marks[i].text)){
     try{
      const annotations=await page.getAnnotations({intent:"display"});
      boxes.destination=BrowserLines.destination(annotations,view,lines)
     }catch{
      // Preserve the page review even when annotation decoding fails.
      boxes.destination={state:"unreadable"}
     }
    }
   }
   return {...await render(page,view,lib),...boxes,page:n}
  })
 }
 async function front(file,signal){
  return run(file,signal,async(doc,lib,check)=>{
   const page=await doc.getPage(1),view=dimension(page);
   const {lines,notes}=await layout(page,view);check();
   const data=await render(page,view,lib);
   return {...data,lines,notes,image:data.image.split(",")[1]}
  })
 }
 return Object.freeze({extract,front,raster,engine,active:()=>mode,
  choose(browser){mode=!live||browser===true}})
})();
