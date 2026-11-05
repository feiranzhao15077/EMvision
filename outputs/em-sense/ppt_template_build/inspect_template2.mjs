import {FileBlob, PresentationFile} from "@oai/artifact-tool";
const p=await PresentationFile.importPptx(await FileBlob.load("D:\\ppt模板\\_template_extract\\毕业答辩.pptx"));
for (let i of [0,1,2,3,4,5,6,7,8,9,10,12,18,20,26]) { const s=p.slides.getItem(i); console.log("slide",i+1,"frame",s.frame,"shapes methods",Object.getOwnPropertyNames(Object.getPrototypeOf(s.shapes)),"shapeCount",s.shapes.items?.length,"img",s.images.items?.length,"layoutId",s.useLayoutId); }
