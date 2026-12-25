/* 離線小票備案：把手機捷徑複製來的文字整理成 {store,date,items,shared,total}
   看得懂兩種：1. 模型整理好的「品項|名稱|金額|折扣」  2. 直接從照片擷取的原始文字 */
(function(root){
const half=s=>String(s||'').replace(/[！-～]/g,c=>String.fromCharCode(c.charCodeAt(0)-65248)).replace(/　/g,' ').replace(/[￥]/g,'¥');
const num=v=>Math.round(Number(String(v==null?'':v).replace(/[^\d.-]/g,'').replace(/(?!^)-/g,'')))||0;
const add=a=>a.reduce((s,x)=>s+x.amount,0);
const isoDate=t=>{const m=/(20\d\d)\s*[年\/.\-]\s*(\d{1,2})\s*[月\/.\-]\s*(\d{1,2})/.exec(t);return m?`${m[1]}-${m[2].padStart(2,'0')}-${m[3].padStart(2,'0')}`:''};
const NOTAX=x=>!/消費稅|消費税|稅金|外税/.test(x.name),NODISC=x=>x.amount>=0;
// 用總額核對：折扣重複列、內含稅誤列、把付的現金當總額
function check(rows,shared,total,paid,change){
  let items=rows.map(x=>({name:x.name,amount:x.price-x.off}));const gross=rows.map(x=>({name:x.name,amount:x.price}));
  if(total>0&&add(items)+add(shared)!==total){for(const f of [NODISC,NOTAX,x=>NODISC(x)&&NOTAX(x)]){const l=shared.filter(f);if(add(items)+add(l)===total){shared=l;break}}}
  if(total>0&&add(items)+add(shared)!==total&&add(gross)+add(shared)===total)items=gross;
  const sum=add(items)+add(shared);
  if(total!==sum&&sum>0&&change>0&&(paid||total)-change===sum)total=sum;
  return{items:items.filter(x=>x.amount!==0),shared:shared.filter(x=>x.amount!==0),total};
}
function table(lines){
  let store='',date='',total=0,paid=0,change=0;const rows=[],shared=[];
  for(const l of lines){
    const c=l.replace(/^[\s\-*•]+/,'').replace(/^\|/,'').split('|').map(x=>x.trim()),k=c[0];
    if(c.length<2)continue;
    if(/^店/.test(k))store=c[1];else if(/^日期/.test(k))date=isoDate(c[1]);
    else if(/^(總額|总额|合計)/.test(k))total=num(c[1]);else if(/^付現/.test(k))paid=num(c[1]);else if(/^找零/.test(k))change=num(c[1]);
    else if(/^品項|^品项/.test(k)&&c.length>2){if(c[1]&&!/^(名稱|品名)$/.test(c[1]))rows.push({name:c[1].slice(0,60),price:num(c[2]),off:Math.abs(num(c[3]))})}
    else if(/^平分/.test(k)&&c.length>2)shared.push({name:c[1].slice(0,60),amount:num(c[2])});
  }
  return rows.length||shared.length?{store:store.slice(0,40),date,...check(rows,shared,total,paid,change)}:null;
}
const SKIP=/小\s*計|課税|対象|うち|税込|内税|内消費税|内,|免税|点\s*数|点$|ポイント|クレジット|カード|PayPay|Suica|QUICPay|電子マネー|No\.?|レジ|TEL|電話|登録番号|伝票|テーブル|名$|取引/i;
const TOTAL=/^(?:商品)?合\s*計|^TOTAL|総\s*計|お会計|ご請求/,PAID=/預|現\s*金|現計/,CHANGE=/釣/,TAX=/外税|消費税|税額/;
const SHARE=/サービス料|お通し|御通し|突き?出し|席料|チャージ|深夜料|室料/,DISC=/値引|割引|クーポン|割戻/;
const PRICE=/(-?)[¥\\]?\s*(-?\d{1,3}(?:[,.]\d{3})+|-?\d+)\s*(?:円|内|外|軽|※|\*|\))*\s*$/;
function price(l){const m=PRICE.exec(l);if(!m)return null;const yen=/[¥\\円]/.test(m[0])||/\d[,]\d{3}/.test(m[0])||m[0].includes('内');const v=num(m[2].replace(/[,.]/g,''))*(m[1]?-1:1);return{v,yen,name:l.slice(0,m.index).replace(/[¥\\\s.…・-]+$/,'').trim()}}
function raw(lines){
  // 兩欄被拆開擷取時（先一整排品名、再一整排金額），數量一樣才照順序配對
  const p=lines.map(price);
  if(!p.some(x=>x&&x.name&&x.yen)){
    const vi=lines.map((l,i)=>p[i]&&!p[i].name&&p[i].yen?i:-1).filter(i=>i>=0);
    if(vi.length>1){let d=lines.findIndex(l=>isoDate(l));const first=vi[0],names=lines.slice(d+1,first).filter(l=>!/^\(|領|^TEL|\d{2}[:時]\d{2}/.test(l));
      if(names.length===vi.length)lines=[...lines.slice(0,d+1),...names.map((n,i)=>n+' '+lines[vi[i]])]}
  }
  let store='',date='',total=0,paid=0,change=0,tax=0;const rows=[],shared=[];
  for(const l of lines){
    if(!date){const d=isoDate(l);if(d){date=d;continue}}
    const q=price(l),jp=/[\u3040-\u30ff\u4e00-\u9fff\uff66-\uff9f]/;
    if(!q||!/\p{L}/u.test(q.name)||!(q.yen||DISC.test(q.name))){if(!store&&!rows.length&&!date&&jp.test(l)&&!/領|検索|〒|丁目|番地/.test(l))store=l.slice(0,40);continue}
    const n=q.name.replace(/\s+/g,' ');
    if(Math.abs(q.v)>999999)continue;
    if(TOTAL.test(n)&&!/点/.test(n)){total=total||q.v;continue}
    if(CHANGE.test(n)){change=q.v;continue}if(PAID.test(n)){paid=q.v;continue}
    if(DISC.test(n)){const r=rows[rows.length-1];if(r&&!total)r.off+=Math.abs(q.v);else shared.push({name:'折扣',amount:-Math.abs(q.v)});continue}
    if(SKIP.test(n))continue;if(TAX.test(n)){tax=q.v;continue}
    if(total)continue; // 合計之後的都不是商品
    if(SHARE.test(n)){shared.push({name:n.slice(0,60),amount:q.v});continue}
    rows.push({name:n.slice(0,60),price:q.v,off:0});
  }
  if(!rows.length)return null;
  const s=rows.reduce((a,x)=>a+x.price-x.off,0)+add(shared);
  if(tax&&total&&s+tax===total)shared.push({name:'消費稅（外加）',amount:tax});
  return{store,date,...check(rows,shared,total,paid,change)};
}
// 品名、金額被拆成兩欄（iPhone 常這樣）：前 k 個金額加起來剛好等於下一個金額，那個就是總額
function columns(lines){
  // 「¥」常被認成 · • * Y 羊 之類的符號，所以只要是「最多兩個怪字＋金額」就算
  const only=/^(?!.*[@×xX％%:\/])\D{0,3}?-?(?:\d{1,3}(?:\s?[,.]\s?\d{3})+)\D{0,2}$|^\D{0,2}[¥\\]\s*\d+\D{0,2}$|^\d+\s*(?:円|内)$/;
  const val=l=>num(l.replace(/[^\d-]/g,''));
  const amounts=lines.filter(l=>only.test(l)).map(val).filter(v=>v<=999999);
  const units=lines.map(l=>/^\D{0,2}(\d{1,3}(?:\s?[,.]\s?\d{3})+|\d{2,3})\s*[×xX]\s*(\d{0,2})\s*$/.exec(l)).filter(Boolean).map(m=>val(m[1])*(+m[2]||1));
  let list=null,total=0;
  for(let i=0,sum=0;i<amounts.length-1;i++){sum+=amounts[i];if(sum>0&&amounts[i+1]===sum){list=amounts.slice(0,i+1);total=sum;break}}
  if(!list&&units.length){const u=units.reduce((x,y)=>x+y,0);if(amounts.includes(u)){list=units;total=u}} // 小計漏抓時，用「@單價×數量」補
  let short=false;
  if(!list){const t=amounts.find((v,i)=>amounts.indexOf(v)!==i&&v===Math.max(...amounts));if(!t)return null;list=amounts.slice(0,amounts.indexOf(t));total=t;short=true;if(!list.length)return null}
  const k=list.length;
  const di=lines.findIndex(l=>isoDate(l)),names=[];
  for(const l of lines.slice(di+1)){
    if(only.test(l))continue;if(/^(?:商品)?合\s*計|^TOTAL|^小\s*計|^お預/i.test(l))break;
    if(/\d{6,}|^[\d\s().,:@×xX-]+$|^@|No\.|TEL|領|伝票|検索|\d{1,2}[:時]\d{2}/i.test(l))continue;
    names.push(l.replace(/^[・*※\s]+/,'').slice(0,60));
  }
  const jp=names.filter(n=>/[\u3040-\u30ff\u4e00-\u9fff\uff66-\uff9f]/.test(n));
  const use=names.length===k?names:jp.length===k?jp:null;
  const head=lines.slice(0,di<0?0:di).find(l=>/[\u3040-\u30ff\u4e00-\u9fff]{2,}/.test(l)&&!/伝票|伍票|領|検索|丁目|番地|〒|SLIP/i.test(l));
  const co=lines.find(l=>/株式会社|有限会社/.test(l));
  return{store:(head||co||'').slice(0,40),date:di<0?'':isoDate(lines[di]),unsure:!use&&!short,total,shared:[],
    items:list.map((v,i)=>({name:use?use[i]:'品項 '+(i+1),amount:v})).filter(x=>x.amount!==0)};
}
const okSum=r=>r&&r.total>0&&add(r.items)+add(r.shared)===r.total;
root.parseOfflineScan=t=>{const lines=half(t).replace(/```\w*/g,'').split(/\r?\n/).map(s=>s.trim()).filter(Boolean);const t1=table(lines);if(t1)return t1;const r=raw(lines);if(okSum(r))return r;const c=columns(lines);return c&&(okSum(c)||!r)?c:r||c};
})(typeof window==='undefined'?module.exports:window);
