async function postDownload(url, form, status) {
  status.className = "status";
  status.textContent = "Memproses...";
  const response = await fetch(url,{method:"POST",body:form});
  if(!response.ok){const data=await response.json().catch(()=>({error:"Permintaan gagal."}));status.className="status error";status.textContent=data.error||"Permintaan gagal.";return;}
  const blob=await response.blob();
  const disposition=response.headers.get("Content-Disposition")||"";
  const match=disposition.match(/filename="?([^"]+)"?/);
  const link=document.createElement("a");
  link.href=URL.createObjectURL(blob);link.download=match?match[1]: "hasil.pdf";link.click();
  status.className="status success";status.textContent="Selesai. File sedang diunduh.";
}
const convert=document.getElementById("convert");
if(convert) convert.onclick=()=>{
  const file=document.getElementById("file").files[0];if(!file){alert("Pilih dokumen terlebih dahulu.");return;}
  const form=new FormData();form.append("file",file);form.append("target",document.getElementById("target").value);
  postDownload("/api/convert",form,document.getElementById("status"));
};
const compress=document.getElementById("compress");
if(compress) compress.onclick=()=>{
  const file=document.getElementById("file").files[0];if(!file){alert("Pilih PDF terlebih dahulu.");return;}
  const form=new FormData();form.append("file",file);
  postDownload("/api/compress",form,document.getElementById("status"));
};
