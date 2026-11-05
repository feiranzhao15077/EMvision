import {FileBlob, PresentationFile} from "@oai/artifact-tool";
const p=await PresentationFile.importPptx(await FileBlob.load("D:\\ppt模板\\_template_extract\\毕业答辩.pptx"));
for (let i of [0,1,2,3,8,9,10,12,18,20,21,26]) { const s=p.slides.getItem(i); console.log("---SLIDE",i+1,"---"); for (const sh of s.shapes.items) { if (sh.text !== undefined && sh.text !== null) { console.log(sh.id, JSON.stringify(String(sh.text)), sh.position ?? sh.frame); } } }
