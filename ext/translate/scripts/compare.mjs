// ext/translate/scripts/compare.mjs
// Compares the readers of ext/translate with two in
// JavaScript on random texts and files, half of them
// damaged. The parts must be the same, and both must
// refuse the same ones.
//
//   sndl build -o /tmp/dump \
//     ext/translate/tools/main.sndl
//   npm install messageformat messageformat-resources
//   node compare.mjs /tmp/dump [seed] [count]
//
// Run it in the folder of `node_modules`; it writes
// `in.txt` there. The files it makes leave out what
// the two read differently on purpose, which
//
import fs from 'fs';
import { pathToFileURL } from 'url';
import { execFileSync } from 'child_process';

const load = f =>
  import(pathToFileURL(`${process.cwd()}/node_modules/${f}`));
const { parseMessage, validate } =
  await load('messageformat/lib/index.js');
const { parse } = await
  load('messageformat-resources/dist/mod.js');
const [tool, seedText, countText] =
  process.argv.slice(2);
let seed = +(seedText ?? 1);
const count = +(countText ?? 20000);

// a random number below n
const R = n => {
  seed = (seed + 0x6D2B79F5) | 0;
  let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
  return ((t ^ (t >>> 14)) >>> 0) % n;
};
const P=a=>a[R(a.length)];
const nm=()=>P(['a','b','n','x-1','é','e\u0301','u:dir','_z','a.b','名']);
const v=()=>'$'+P(['a','b','n','é','e\u0301']);
const lit=()=>P(['1','abc','|a b|','|x\\|y|','|\\\\|','-2.5','+1','0','||','a','|{}|']);
const sp=()=>P([' ',' ','  ','\n','\t','\u3000','\u200e ','']);
const o=()=>P([v,lit])();
const fn=()=>':'+nm()+Array.from({length:R(3)},()=>sp()+nm()+P(['=',' = ','='])+o()).join('');
const at=()=>P(['','','',' @x',' @y=1',' @z = |q r|']);
const e=()=>'{'+P(['','',' '])+P([()=>o(),()=>o()+sp()+fn(),()=>fn()])()+at()+P(['','',' '])+'}';
const mk=()=>'{'+P(['#','/','#'])+nm()+Array.from({length:R(2)},()=>sp()+nm()+'='+o()).join('')+at()+P(['','',' /','/'])+'}';
const w=()=>P(['hi ','x','\\{','\\}','\\|','\\\\','.',' ','|','é','\n','@','}','\\q']);
const pat=()=>Array.from({length:R(5)},()=>P([w,w,w,e,mk])()).join('');
const q=()=>'{{'+pat()+'}}';
const decl=()=>P([()=>'.input'+sp()+'{'+v()+sp()+P([fn,()=>''])()+'}',()=>'.local '+v()+sp()+'='+sp()+e()])();
const key=()=>P([()=>'*',()=>'*',lit])();
const match=()=>{const k=1+R(2);const names=Array.from({length:k},()=>P(['$a','$b']));return names.map(n=>P(['.input {'+n+' :number}\n'])).filter((x,i,a)=>a.indexOf(x)==i).join('')+'.match '+names.join(' ')+Array.from({length:1+R(4)},()=>'\n'+Array.from({length:R(12)?k:1+R(2)},key).join(' ')+sp()+q()).join('')+(R(5)?'\n'+Array(k).fill('*').join(' ')+' '+q():'')};
const mut=s=>{if(R(4))return s;const i=R(s.length+1);return P([()=>s.slice(0,i)+s.slice(i+1),()=>s.slice(0,i)+P(['{','}','|',' ','$','.','\\','@',':','=','*','/','#'])+s.slice(i)])()};
const msg=()=>mut(P([pat,()=>Array.from({length:R(3)},()=>decl()+sp()).join('')+q(),match,()=>sp()+q()+sp()])());
const h=s=>s.replaceAll('\\','\\\\').replaceAll('\n','\\n');
const N=s=>s.normalize('NFC');
const op=x=>x===undefined?'-':x.type=='variable'?`V<${N(x.name)}>`:`F<${h(x.value)}>`;
const ops=m=>m?[...(m instanceof Map?m:Object.entries(m))].map(([k,x])=>`${N(k)}=${op(x)}`).sort((a,b)=>Buffer.compare(Buffer.from(a),Buffer.from(b))).join(','):'';
const ex=x=>`{${op(x.arg)}${x.functionRef?`:${N(x.functionRef.name)}(${ops(x.functionRef.options)})`:''}}`;
const pc=x=>typeof x=='string'?`W<${h(x)}>`:x.type=='markup'?`[${x.kind} ${N(x.name)}(${ops(x.options)})]`:ex(x);
const dump=m=>{let s='';for(const d of m.declarations)s+=`${d.type} ${N(d.name)}${ex(d.value)};`;
 if(m.type=='select'){for(const x of m.selectors)s+=`sel ${N(x.name)};`;for(const a of m.variants)s+='var'+a.keys.map(k=>k.type=='*'?' *':` K<${h(N(k.value))}>`).join('')+':'+a.value.map(pc).join('')+';'}
 else s+='var:'+m.pattern.map(pc).join('')+';';return s};
const esc=()=>P(['\\n','\\t','\\x41','\\u00e9','\\U01F600','\\ ','\\{','\\}','\\|','\\r']);
const idp=()=>P(['a','b','cart','x-1','é','1','a\\u00e9','a\\ b','k_9','名']);
const id=()=>idp()+(R(4)?'':P(['.',' . '])+idp());
const wd=()=>P(['hello ','x',' ','world','{$n}','{$n :number}','=','#','@','é',esc(),esc(),'{{','\t']);
const val=()=>Array.from({length:R(6)},wd).join('');
const nl=()=>P(['\n','\n','\n','\n','\n','\r\n']);
const ent=()=>id()+P([' = ','=',' =','= ','\t=\t',' '].slice(0,R(30)?5:6))+val()+Array.from({length:R(4)?0:1+R(3)},()=>P(['','','\\'])+nl()+P(['  ',' ','\t','   \\ '])+'w'+val()).join('');
const line=()=>P([ent,ent,ent,ent,()=>'# '+val(),()=>'#',()=>'# x',()=>'# y',()=>'@'+P(['note','x-y'])+' '+val(),()=>'['+P(['',' '])+id()+P(['',' '])+']'+P(['','','',' ',' x']),()=>P(['---',' x','=','[a','é'])].slice(0,R(12)?10:11))();
const file=()=>'@locale en'+nl()+(R(6)?'':'# c'+nl())+'---'+nl()+Array.from({length:R(6)},()=>line()+nl()).join('')+(R(3)?'':line());
// Theirs keeps the blanks at the end of a line, and ours
// leaves them out as the draft says. An odd number of
// backslashes before a blank makes it a part of the text.
const trimmed = s => s.replace(
  /(?<!(?<!\\)(?:\\\\)*\\)[ \t]+(?=\r?\n|$)/g, '');

function readText(s) {
  const m = parseMessage(s);
  validate(m, t => { throw Error(t); });
  return dump(m);
}

function readFile(s) {
  let out = 'en';
  const seen = new Set();
  for (const section of parse(s).sections) {
    if (section.id.length) {
      const name = section.id.join('.');
      if (seen.has(name)) throw Error('twice');
      seen.add(name);
    }
    for (const e of section.entries) {
      if (e.type != 'entry') continue;
      const name = [...section.id, ...e.id].join('.');
      if (seen.has(name)) throw Error('twice');
      seen.add(name);
      out += '||' + h(name) + '=' + readText(e.value);
    }
  }
  return out;
}

function compare(what, make, read) {
  const texts = Array.from({ length: count }, make)
    .map(s => s.replaceAll('\x01', ''));
  const theirs = texts.map(s => {
    try { return read(s); } catch { return 'bad'; }
  });
  fs.writeFileSync('in.txt', texts.join('\x01'));
  const ours = execFileSync(tool, { maxBuffer: 1e9 })
    .toString().split('\n');
  let different = 0;
  texts.forEach((s, i) => {
    if (ours[i] === theirs[i]) return;
    if (++different <= 5)
      console.log(JSON.stringify(
        { text: s, ours: ours[i], theirs: theirs[i] },
        null, 1));
  });
  const refused = theirs.filter(x => x == 'bad').length;
  console.log(`${what}: ${count}, ${refused} refused, `
    + `${different} different`);
  return different;
}

const sum = compare('texts', msg, readText)
  + compare('files', () => trimmed(file()), readFile);
process.exit(sum ? 1 : 0);
