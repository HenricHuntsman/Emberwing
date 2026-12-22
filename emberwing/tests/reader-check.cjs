const {indexLines}=require('../../browser/extensions/emberwing/extension/pages.js'),assert=require('node:assert/strict');
(async()=>{
for(let n of [1,19,20,21,40,41,20001]){
 let lines=Array.from({length:n},(_,i)=>'x'.repeat(40)+'🌙'+i+' end');
 for(let suffix of ['','\n']){
 let ix=await indexLines(new Blob([lines.join('\r\n')+suffix]));
 assert.equal(ix.count,n);
 assert.equal(await ix.search('🌙'+(n-1)+' end'),n-1);
 assert.equal(await ix.search('🌙0 end',n-1),0);
 assert.equal(await ix.search('END',0),n==1?0:1);
 assert.equal(await ix.search('absent'),-1);
 assert.equal((await ix.passages('🌙'+(n-1)+' END'))[0].number,n-1);
 assert.equal((await ix.passages('end')).length,Math.min(n,5));
 assert.equal(await ix.search('end',-1,()=>true),-1);
 assert.deepEqual(await ix.passages('end',()=>true),[]);
 assert.deepEqual(await ix.read(ix.pages-1),lines.slice((ix.pages-1)*20));
 }}
await assert.rejects(()=>indexLines(new Blob([])));
await assert.rejects(()=>indexLines(new Blob(['x'.repeat(1048577)])));
console.log("Reader checks passed")
})()
