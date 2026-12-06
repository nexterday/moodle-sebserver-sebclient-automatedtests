// window.SafeExamBrowser as exposed by SEB. security.configKey / browserExamKey are the per-page
// hashes: SHA-256(page URL without fragment + key). Compact synchronous SHA-256 included.
(function(){
 function sha256(str){
  var K=[],H=[],p=0,n,i,j;
  function isPrime(x){for(var d=2;d*d<=x;d++)if(x%d===0)return false;return true}
  function frac(x){return((x-Math.floor(x))*4294967296)|0}
  for(n=2;p<64;n++){if(isPrime(n)){if(p<8)H[p]=frac(Math.pow(n,1/2));K[p]=frac(Math.pow(n,1/3));p++}}
  function rot(x,k){return(x>>>k)|(x<<(32-k))}
  var bytes=unescape(encodeURIComponent(str)),len=bytes.length,words=[];
  for(i=0;i<len;i++)words[i>>2]|=bytes.charCodeAt(i)<<(24-(i%4)*8);
  words[len>>2]|=0x80<<(24-(len%4)*8);
  words[(((len+8)>>6)+1)*16-1]=len*8;
  for(i=0;i<words.length;i++)if(words[i]===undefined)words[i]=0;
  for(j=0;j<words.length;j+=16){
   var w=words.slice(j,j+16),h=H.slice(0);
   for(i=16;i<64;i++){var s0=rot(w[i-15],7)^rot(w[i-15],18)^(w[i-15]>>>3),s1=rot(w[i-2],17)^rot(w[i-2],19)^(w[i-2]>>>10);w[i]=(w[i-16]+s0+w[i-7]+s1)|0}
   var a=h[0],b=h[1],c=h[2],d=h[3],e=h[4],f=h[5],g=h[6],hh=h[7];
   for(i=0;i<64;i++){
    var t1=(hh+(rot(e,6)^rot(e,11)^rot(e,25))+((e&f)^(~e&g))+K[i]+w[i])|0,
        t2=((rot(a,2)^rot(a,13)^rot(a,22))+((a&b)^(a&c)^(b&c)))|0;
    hh=g;g=f;f=e;e=(d+t1)|0;d=c;c=b;b=a;a=(t1+t2)|0}
   H[0]=(H[0]+a)|0;H[1]=(H[1]+b)|0;H[2]=(H[2]+c)|0;H[3]=(H[3]+d)|0;H[4]=(H[4]+e)|0;H[5]=(H[5]+f)|0;H[6]=(H[6]+g)|0;H[7]=(H[7]+hh)|0}
  var out='';for(i=0;i<8;i++)out+=('00000000'+(H[i]>>>0).toString(16)).slice(-8);return out}
 var CK="__CK__",BEK="__BEK__";
 function url(){return location.href.split('#')[0]}
 var sec={appVersion:"SEB_E2E_Simulator",configKey:"",browserExamKey:"",
  updateKeys:function(cb){sec.configKey=sha256(url()+CK);sec.browserExamKey=BEK?sha256(url()+BEK):"";if(cb)cb();}};
 sec.updateKeys();
 window.SafeExamBrowser={version:"E2E-Simulator",security:sec};
})();
