import {FileBlob, PresentationFile} from "@oai/artifact-tool";
const p=await PresentationFile.importPptx(await FileBlob.load("D:\\ppt模板\\_template_extract\\毕业答辩.pptx"));
for (let i of [0,1,2,3,8,9,10,14,20,21]) { const s=p.slides.getItem(i); const snap=await p.inspect({kind:"slide,textbox,shape,image,layout",target:{id:s.id,beforeLines:0,afterLines:100},maxChars:10000}); console.log("---SLIDE",i+1,"ID",s.id,"---"); console.log(snap.ndjson); }
