const pdfFile=document.getElementById("pdfFile");
const signerName=document.getElementById("signerName");
const pageNumber=document.getElementById("pageNumber");
const boxWidth=document.getElementById("boxWidth");
const boxHeight=document.getElementById("boxHeight");
const pdfPage=document.getElementById("pdfPage");
const pdfImage=document.getElementById("pdfImage");
const emptyState=document.getElementById("emptyState");
const signatureBox=document.getElementById("signatureBox");
const signaturePreview=document.getElementById("signaturePreview");
const placementLayer=document.getElementById("placementLayer");
const placementList=document.getElementById("placementList");
const status=document.getElementById("status");
const serverFallback=document.getElementById("serverFallback");

let pdfInfo=null,signatureBlob=null,zoom=1;
let position={x:70,y:82};
let placements=[];
let textFields=[];
let clientMode=Boolean(window.DocuTrustSigning);

function setStatus(message,kind=""){status.textContent=message;status.className="status "+kind;}

async function loadPdfFromServer(file){
  const form=new FormData();form.append("file",file);
  setStatus(window.DOCUTRUST_I18N?.reading||"Membaca PDF...");
  const response=await fetch("/api/pdf/info",{method:"POST",body:form});
  const data=await response.json();
  if(!response.ok)throw new Error(data.error||"PDF tidak dapat dibaca.");
  pdfInfo=data;placements=[];renderPlacementList();
  textFields=[];renderTextList();
  pageNumber.innerHTML="";
  for(let i=1;i<=data.pages;i++){const option=document.createElement("option");option.value=i;option.textContent=`${i} dari ${data.pages}`;pageNumber.appendChild(option);}
  document.getElementById("documentTitle").textContent=file.name;
  position={x:70,y:82};await renderPage();
  setStatus(`${data.pages} halaman siap diposisikan.`,"success");
}

pdfFile.onchange=async()=>{
  const file=pdfFile.files[0];if(!file)return;
  placements=[];textFields=[];renderPlacementList();renderTextList();
  if(serverFallback)serverFallback.hidden=true;
  pageNumber.innerHTML="";
  clientMode=Boolean(window.DocuTrustSigning);
  if(!clientMode){
    setStatus("Penandatanganan client-side tidak tersedia. Pilih jalur server jika bersedia mengunggah PDF.","error");
    if(serverFallback)serverFallback.hidden=false;
    return;
  }
  try{
    setStatus(window.DOCUTRUST_I18N?.reading||"Membaca PDF...");
    pdfInfo=await window.DocuTrustSigning.loadDocument(file);
    for(let i=1;i<=pdfInfo.pages;i++){const option=document.createElement("option");option.value=i;option.textContent=`${i} dari ${pdfInfo.pages}`;pageNumber.appendChild(option);}
    document.getElementById("documentTitle").textContent=file.name;
    position={x:70,y:82};await renderPage();
    setStatus(`${pdfInfo.pages} halaman siap diposisikan.`,"success");
  }catch(error){
    setStatus(error.message||"PDF tidak dapat dibaca.","error");
    if(serverFallback)serverFallback.hidden=!clientMode;
  }
};

async function renderPage(){
  if(!pdfInfo||!pdfFile.files[0])return;
  let data;
  if(clientMode){
    data=await window.DocuTrustSigning.renderPage(Number(pageNumber.value),1.25*zoom);
  }else{
    const form=new FormData();form.append("file",pdfFile.files[0]);form.append("page",pageNumber.value);form.append("scale",String(1.25*zoom));
    setStatus("Memuat halaman...");
    const response=await fetch("/api/pdf/page",{method:"POST",body:form});
    data=await response.json();
    if(!response.ok)throw new Error(data.error||"Pratinjau PDF gagal.");
  }
  emptyState.hidden=true;pdfPage.hidden=false;
  pdfImage.onload=()=>updateBoxes();
  pdfImage.src=data.image;
  document.getElementById("pageLabel").textContent=`Halaman ${pageNumber.value} dari ${pdfInfo.pages}`;
  setStatus("");
}

function updateBoxes(){
  if(!pdfImage.naturalWidth)return;
  const w=pdfImage.clientWidth*Number(boxWidth.value)/100;
  const h=pdfImage.clientHeight*Number(boxHeight.value)/100;
  position.x=Math.min(100-Number(boxWidth.value),Math.max(0,position.x));
  position.y=Math.min(100-Number(boxHeight.value),Math.max(0,position.y));
  signatureBox.hidden=!signatureBlob;
  if(signatureBlob){
    signatureBox.style.width=w+"px";signatureBox.style.height=h+"px";
    signatureBox.style.left=position.x/100*pdfImage.clientWidth+"px";
    signatureBox.style.top=position.y/100*pdfImage.clientHeight+"px";
  }
  renderPlacedSignatures();
  updateSignButton();
}

function renderPlacedSignatures(){
  placementLayer.innerHTML="";
  if(pdfImage.naturalWidth){
  placements.filter(p=>p.page==Number(pageNumber.value)).forEach(p=>{
    const el=document.createElement("div");el.className="placed-signature";
    el.style.left=p.x/100*pdfImage.clientWidth+"px";
    el.style.top=p.y/100*pdfImage.clientHeight+"px";
    el.style.width=p.width/100*pdfImage.clientWidth+"px";
    el.style.height=p.height/100*pdfImage.clientHeight+"px";
    const img=document.createElement("img");img.src=signaturePreview.src;el.appendChild(img);placementLayer.appendChild(el);
  });
  textFields.filter(t=>t.page==Number(pageNumber.value)).forEach((t,index)=>{
    const el=document.createElement("div");
    el.className="editable-text";
    el.contentEditable="false";
    el.textContent=t.text;
    el.style.left=t.x/100*pdfImage.clientWidth+"px";
    el.style.top=t.y/100*pdfImage.clientHeight+"px";
    el.style.fontSize=(t.size*pdfImage.clientWidth/595)+"px";
    el.style.color=t.color;
    el.ondblclick=()=>{el.contentEditable="true";el.focus();};
    el.onblur=()=>{el.contentEditable="false";t.text=el.innerText.trim();renderTextList();};
    el.oninput=()=>{t.text=el.innerText.trim();renderTextList();};
    let draggingText=false,tx=0,ty=0;
    el.onpointerdown=e=>{
      if(el.isContentEditable)return;
      draggingText=true;el.setPointerCapture(e.pointerId);
      const rect=el.getBoundingClientRect();tx=e.clientX-rect.left;ty=e.clientY-rect.top;e.preventDefault();
    };
    el.onpointermove=e=>{
      if(!draggingText)return;
      const rect=pdfPage.getBoundingClientRect(),elRect=el.getBoundingClientRect();
      const left=Math.max(0,Math.min(e.clientX-rect.left-tx,rect.width-elRect.width));
      const top=Math.max(0,Math.min(e.clientY-rect.top-ty,rect.height-elRect.height));
      el.style.left=left+"px";el.style.top=top+"px";
      t.x=left/rect.width*100;t.y=top/rect.height*100;
    };
    el.onpointerup=()=>{draggingText=false;};
    placementLayer.appendChild(el);
  });
  }
}

function renderPlacementList(){
  placementList.innerHTML="";
  placements.forEach((p,index)=>{
    const item=document.createElement("div");item.className="placement-item";
    item.innerHTML=`<span>Posisi ${index+1} · Hal. ${p.page}</span>`;
    const remove=document.createElement("button");remove.textContent="Hapus";remove.onclick=()=>{placements.splice(index,1);renderPlacementList();renderPlacedSignatures();updateSignButton();};
    item.appendChild(remove);placementList.appendChild(item);
  });
  updateSignButton();
}

function updateSignButton(){
  const hasSignatureReady=!signatureBlob||(signatureBlob&&placements.length>0);
  const hasContent=(signatureBlob&&placements.length>0)||textFields.length>0;
  document.getElementById("signPdf").disabled=!pdfFile.files[0]||!hasContent||!hasSignatureReady;
}
pdfImage.addEventListener("load",updateBoxes);
pageNumber.onchange=()=>renderPage().catch(error=>{
  setStatus(error.message||"Pratinjau PDF gagal.","error");
  if(serverFallback)serverFallback.hidden=!clientMode;
});
boxWidth.onchange=updateBoxes;
boxHeight.onchange=updateBoxes;

let dragging=false,offsetX=0,offsetY=0;
signatureBox.onpointerdown=e=>{
  if(!signatureBlob)return;
  dragging=true;signatureBox.setPointerCapture(e.pointerId);
  const rect=signatureBox.getBoundingClientRect();offsetX=e.clientX-rect.left;offsetY=e.clientY-rect.top;e.preventDefault();
};
signatureBox.onpointermove=e=>{
  if(!dragging)return;
  const rect=pdfPage.getBoundingClientRect(),boxRect=signatureBox.getBoundingClientRect();
  const left=Math.max(0,Math.min(e.clientX-rect.left-offsetX,rect.width-boxRect.width));
  const top=Math.max(0,Math.min(e.clientY-rect.top-offsetY,rect.height-boxRect.height));
  signatureBox.style.left=left+"px";signatureBox.style.top=top+"px";
  position.x=left/rect.width*100;position.y=top/rect.height*100;
};
signatureBox.onpointerup=()=>{
  if(!dragging)return;
  dragging=false;
  updateDefaultPlacement();
};

function updateDefaultPlacement(){
  if(!signatureBlob)return;
  const currentPage=Number(pageNumber.value);
  const currentIndex=placements.findIndex(p=>p.default&&p.page===currentPage);
  const placement={
    page:currentPage,
    x:position.x,
    y:position.y,
    width:Number(boxWidth.value),
    height:Number(boxHeight.value),
    default:true,
  };
  if(currentIndex>=0)placements[currentIndex]=placement;
  else if(placements.length===0)placements.push(placement);
  renderPlacementList();
  renderPlacedSignatures();
  updateSignButton();
}

document.getElementById("addPlacement").onclick=()=>{
  if(!signatureBlob){setStatus("Gunakan atau unggah tanda tangan terlebih dahulu.","error");return;}
  const existing=placements.find(p=>p.page===Number(pageNumber.value)&&p.default);
  if(existing){
    placements.push({
      page:Number(pageNumber.value),
      x:position.x,
      y:position.y,
      width:Number(boxWidth.value),
      height:Number(boxHeight.value),
    });
  }else{
    placements.push({
      page:Number(pageNumber.value),
      x:position.x,
      y:position.y,
      width:Number(boxWidth.value),
      height:Number(boxHeight.value),
      default:true,
    });
  }
  renderPlacementList();renderPlacedSignatures();
  setStatus(existing?`Posisi tambahan ditambahkan. Total: ${placements.length}.`:`Posisi tanda tangan ditambahkan. Total: ${placements.length}.`,"success");
  updateSignButton();
};

function renderTextList(){
  const list=document.getElementById("textList");
  list.innerHTML="";
  textFields.forEach((text,index)=>{
    const item=document.createElement("div");item.className="placement-item";
    const label=document.createElement("span");label.textContent=`Teks ${index+1} · Hal. ${text.page}: ${text.text.slice(0,28)}`;
    const remove=document.createElement("button");remove.textContent="Hapus";
    remove.onclick=()=>{textFields.splice(index,1);renderTextList();renderPlacedSignatures();};
    item.appendChild(label);item.appendChild(remove);list.appendChild(item);
  });
  updateSignButton();
}

document.getElementById("addText").onclick=()=>{
  if(!pdfFile.files[0]){setStatus("Unggah PDF terlebih dahulu.","error");return;}
  const value=document.getElementById("textContent").value.trim();
  if(!value){setStatus("Masukkan teks yang ingin ditambahkan.","error");return;}
  textFields.push({
    page:Number(pageNumber.value),
    x:position.x,
    y:Math.max(2,position.y),
    text:value,
    size:Number(document.getElementById("textSize").value),
    color:document.getElementById("textColor").value,
  });
  renderTextList();renderPlacedSignatures();
  setStatus("Teks ditambahkan pada halaman. Klik dua kali teks untuk mengedit.","success");
};

document.getElementById("zoomIn").onclick=async()=>{zoom=Math.min(1.6,zoom+.1);document.getElementById("zoomValue").textContent=Math.round(zoom*100)+"%";try{await renderPage();}catch(error){setStatus(error.message||"Pratinjau PDF gagal.","error");if(serverFallback)serverFallback.hidden=!clientMode;}};
document.getElementById("zoomOut").onclick=async()=>{zoom=Math.max(.7,zoom-.1);document.getElementById("zoomValue").textContent=Math.round(zoom*100)+"%";try{await renderPage();}catch(error){setStatus(error.message||"Pratinjau PDF gagal.","error");if(serverFallback)serverFallback.hidden=!clientMode;}};

document.querySelectorAll(".tab").forEach(tab=>tab.onclick=()=>{
  document.querySelectorAll(".tab").forEach(t=>t.classList.remove("active"));tab.classList.add("active");
  document.getElementById("drawPanel").hidden=tab.dataset.tab!="draw";
  document.getElementById("uploadPanel").hidden=tab.dataset.tab!="upload";
});

const pad=document.getElementById("signaturePad"),ctx=pad.getContext("2d");
ctx.fillStyle="#ffffff";ctx.fillRect(0,0,pad.width,pad.height);ctx.strokeStyle="#111827";ctx.lineWidth=3;ctx.lineCap="round";ctx.lineJoin="round";
let drawing=false,last=null;
function padPoint(e){const r=pad.getBoundingClientRect();return{x:(e.clientX-r.left)*pad.width/r.width,y:(e.clientY-r.top)*pad.height/r.height};}
pad.onpointerdown=e=>{drawing=true;pad.setPointerCapture(e.pointerId);last=padPoint(e);e.preventDefault();};
pad.onpointermove=e=>{if(!drawing)return;const p=padPoint(e);ctx.beginPath();ctx.moveTo(last.x,last.y);ctx.lineTo(p.x,p.y);ctx.stroke();last=p;};
pad.onpointerup=()=>{drawing=false;last=null;};
document.getElementById("clearPad").onclick=()=>{
  ctx.fillStyle="#fff";ctx.fillRect(0,0,pad.width,pad.height);
  signatureBlob=null;
  signaturePreview.removeAttribute("src");
  placements=[];
  renderPlacedSignatures();
  updateBoxes();
  renderPlacementList();
};

function removeLightBackground(canvas){
  const context=canvas.getContext("2d"),image=context.getImageData(0,0,canvas.width,canvas.height),data=image.data;
  for(let i=0;i<data.length;i+=4){const lum=(data[i]+data[i+1]+data[i+2])/3;if(lum>215)data[i+3]=0;else if(lum>185)data[i+3]=Math.max(0,(215-lum)*8);}
  context.putImageData(image,0,0);
}
function canvasToBlob(canvas){return new Promise(resolve=>canvas.toBlob(resolve,"image/png"));}
async function setSignatureBlob(blob){
  signatureBlob=blob;
  signaturePreview.src=URL.createObjectURL(blob);
  signaturePreview.onload=updateBoxes;
  const currentPage=Number(pageNumber.value||1);
  if(!placements.some(p=>p.default&&p.page===currentPage)){
    placements.push({
      page:currentPage,
      x:position.x,
      y:position.y,
      width:Number(boxWidth.value),
      height:Number(boxHeight.value),
      default:true,
    });
  }
  renderPlacementList();
  setStatus("Tanda tangan siap. Posisi awal sudah ditambahkan.","success");
  updateBoxes();
}
document.getElementById("useSignature").onclick=async()=>{
  const active=document.querySelector(".tab.active").dataset.tab;
  if(active=="draw"){removeLightBackground(pad);await setSignatureBlob(await canvasToBlob(pad));}
  else if(!document.getElementById("signatureUpload").files[0])setStatus("Pilih gambar tanda tangan terlebih dahulu.","error");
};
document.getElementById("signatureUpload").onchange=e=>{
  const file=e.target.files[0];if(!file)return;
  const preview=document.getElementById("uploadPreview");preview.hidden=false;
  const url=URL.createObjectURL(file);preview.src=url;
  const image=new Image();
  image.onload=()=>{
    const canvas=document.createElement("canvas");canvas.width=420;canvas.height=150;
    const context=canvas.getContext("2d");context.fillStyle="#fff";context.fillRect(0,0,420,150);
    const scale=Math.min(420/image.width,150/image.height),w=image.width*scale,h=image.height*scale;
    context.drawImage(image,(420-w)/2,(150-h)/2,w,h);removeLightBackground(canvas);
    canvasToBlob(canvas).then(setSignatureBlob);
  };image.src=url;
};

function downloadPdf(blob,fileName){
  const link=document.createElement("a");
  link.href=URL.createObjectURL(blob);
  link.download=fileName;
  link.style.display="none";
  document.body.appendChild(link);
  link.click();
  setTimeout(()=>{URL.revokeObjectURL(link.href);link.remove();},1000);
}

async function signWithServer(){
  const form=new FormData();
  form.append("pdf",pdfFile.files[0]);
  if(signatureBlob)form.append("signature",signatureBlob,"signature.png");
  form.append("name",signerName.value);
  form.append("placements",JSON.stringify(placements));
  form.append("text_fields",JSON.stringify(textFields));
  setStatus("Mengunggah PDF ke server dan menandatangani PAdES...");
  const response=await fetch("/api/sign",{method:"POST",body:form});
  if(!response.ok){
    const data=await response.json().catch(()=>({error:"Penandatanganan gagal."}));
    throw new Error(data.error||"Penandatanganan gagal.");
  }
  downloadPdf(await response.blob(),"signed-"+pdfFile.files[0].name);
  setStatus("PDF berhasil ditandatangani dengan PAdES ephemeral.","success");
}

document.getElementById("signPdf").onclick=async()=>{
  if(!pdfFile.files[0]){setStatus("Unggah PDF terlebih dahulu.","error");return;}
  if(!signatureBlob&&!textFields.length){setStatus("Tambahkan tanda tangan atau teks terlebih dahulu.","error");return;}
  if(signatureBlob&&placements.length===0){setStatus("Tambahkan minimal satu posisi untuk tanda tangan.","error");return;}
  if(!clientMode){
    try{await signWithServer();}
    catch(error){setStatus(error.message||"Penandatanganan gagal.","error");}
    return;
  }
  try{
    setStatus("Menandatangani PDF di browser dengan kunci ephemeral...");
    const result=await window.DocuTrustSigning.signDocument({
      signatureBlob,
      placements,
      textFields,
      signerName:signerName.value,
    });
    downloadPdf(new Blob([result.bytes],{type:"application/pdf"}),"signed-"+pdfFile.files[0].name);
    if(result.warnings.length){
      setStatus(`PDF ditandatangani di browser. Peringatan: ${result.warnings.join("; ")}`,"warning");
    }else{
      setStatus("PDF berhasil ditandatangani di browser dengan PAdES ephemeral.","success");
      if(window.DocuTrustAnalytics)window.DocuTrustAnalytics.track("pdf_sign_success");
    }
  }catch(error){
    setStatus(error.message||"Penandatanganan client-side gagal.","error");
    if(serverFallback)serverFallback.hidden=false;
  }
};

if(serverFallback)serverFallback.onclick=async()=>{
  const file=pdfFile.files[0];if(!file)return;
  clientMode=false;
  serverFallback.hidden=true;
  try{
    await loadPdfFromServer(file);
    setStatus("Mode server aktif. PDF akan diunggah saat ditandatangani.","warning");
  }catch(error){
    setStatus(error.message||"Jalur server tidak dapat membaca PDF.","error");
  }
};
