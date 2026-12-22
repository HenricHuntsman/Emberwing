const assert=require('node:assert/strict');
global.indexLines=require('../../browser/extensions/emberwing/extension/pages.js').indexLines;
const nodes={};
class E {
 constructor(tag){this.tag=tag;this.value="";this.children=[]}
 append(...a){this.children.push(...a)}
 replaceChildren(...a){this.children=a}
 setAttribute(){} focus(){} scrollIntoView(){}
 addEventListener(n,f){this[n]=f}
}
const by=id=>nodes[id]??=new E(id);
global.document={getElementById:by,createElement:n=>new E(n),createDocumentFragment:()=>new E("fragment")};
require('../../browser/extensions/emberwing/extension/text-view.js');
(async()=>{
 await by("text-file").onchange({target:{files:[new Blob(["hello\nworld failure"])]}});
 const [prep,note,draft]=by("text-controls").children[0].children;
 by("text-query").value="failure";
 await prep.onclick();assert.match(draft.value,/Line 2/);
 by("text-query").input();assert.equal(draft.value,"");
 await prep.onclick();by("text-close").onclick();assert.equal(draft.value,"");
 console.log("UI fixture passed");
})()
