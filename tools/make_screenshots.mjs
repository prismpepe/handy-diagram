// README・取扱説明書用の画面写真を撮る（dist/HandyDiagram.exe を、一時の設定フォルダーで動かす）。
//   node tools/make_screenshots.mjs        → docs/images/HandyDiagram-*.png
// WebView2 の遠隔デバッグ（CDP）で、図の種類を切り替えて撮る。利用者自身の設定には触れない。
import { spawn } from 'node:child_process';
import { mkdtempSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const PORT = 9371, W = 1400, H = 1000;
const tmp = mkdtempSync(join(tmpdir(), 'hdshot_'));
const env = { ...process.env, APPDATA: tmp, WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS: `--remote-debugging-port=${PORT}` };
const proc = spawn(join(root, 'dist', 'HandyDiagram.exe'), [], { env, stdio: 'ignore' });
const sleep = ms => new Promise(r => setTimeout(r, ms));

let page = null;
for (let i = 0; i < 60 && !page; i++) {
  await sleep(500);
  try { page = (await (await fetch(`http://127.0.0.1:${PORT}/json`)).json()).find(p => p.type === 'page'); } catch { }
}
if (!page) { proc.kill(); throw new Error('アプリに接続できません'); }
const ws = new WebSocket(page.webSocketDebuggerUrl);
await new Promise(r => ws.addEventListener('open', r));
let id = 0; const wait = new Map();
ws.addEventListener('message', e => { const m = JSON.parse(e.data); if (m.id && wait.has(m.id)) { wait.get(m.id)(m); wait.delete(m.id); } });
const send = (method, params = {}) => new Promise(r => { const i = ++id; wait.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
const ev = async expr => (await send('Runtime.evaluate', { expression: expr, returnByValue: true, awaitPromise: true })).result.result.value;
const until = async (expr, s = 20) => { for (let i = 0; i < s * 4; i++) { if (await ev(expr)) return true; await sleep(250); } return false; };
const shot = async name => {
  const r = await send('Page.captureScreenshot', { format: 'png' });
  writeFileSync(join(root, 'docs', 'images', `HandyDiagram-${name}.png`), Buffer.from(r.result.data, 'base64'));
  console.log('撮影:', name);
};
const pick = async (k) => {
  await ev(`document.querySelector('#tabs .tab[data-k=${k}]').click(); null`);
  await sleep(600);
  await until(`!!document.querySelector('#preview svg')`, 25);
  await sleep(1500);
};

try {
  if (process.argv[2] === 'title') {
    const set = async (k, t) => { await pick(k); if (t !== undefined) { await ev(`(() => { const e = document.getElementById('title'); e.value = ${JSON.stringify(t)}; e.dispatchEvent(new Event('input', {bubbles:true})); })()`); await sleep(1200); } };
    const get = async () => await ev(`document.getElementById('title').value + ' | ' + document.querySelector('#rTitle .k').textContent + ' | ' + document.getElementById('code').value.split(String.fromCharCode(10)).filter(l => /title|root/.test(l)).join(' ; ')`);
    await set('gantt', '工程表'); console.log('gantt:', await get());
    await pick('pie'); console.log('pie:', await get());
    await set('pie', '売上'); console.log('pie設定:', await get());
    await pick('gantt'); console.log('gantt戻る:', await get());
    await pick('mindmap'); console.log('mindmap:', await get());
    throw 0;
  }
  if (process.argv[2] === 'kinds') { console.log(await ev(`JSON.stringify(Object.entries(KINDS).map(([k,d]) => ({k, label:d.label, table:!!d.table, outline:!!d.outline, heads:d.fixedHeads||null, roles:(d.roles||[]).map(r=>r[1]), opts:(d.options||[]).map(o=>o.label)})))`)); throw 0; }
  await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 1, mobile: false });
  await until(`document.querySelectorAll('#tabs .tab').length > 10`, 30);
  if (process.argv[2] === 'layout') {
    await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 1, mobile: false });
    await until(`document.querySelectorAll('#tabs .tab').length > 10`, 30);
    for (const k of (process.argv[4] ? process.argv[4].split(',') : ['usecase'])) {
      await pick(k);
      await ev(`document.getElementById('kHintBox').open = true; document.getElementById('colNote').open = true; document.getElementById('left').scrollTop = ${process.env.TOP ? 0 : 99999}`); await sleep(300);
      const r = await send('Page.captureScreenshot', { format: 'png' });
      writeFileSync(join(process.argv[3], `layout-${k}.png`), Buffer.from(r.result.data, 'base64'));
      console.log('撮影', k);
    }
    throw 0;
  }
  if (process.argv[2] === 'vsplit') {
    await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 1, mobile: false });
    await until(`document.querySelectorAll('#tabs .tab').length > 10`, 30);
    await pick('pie');
    const rc = JSON.parse(await ev(`JSON.stringify(document.getElementById('vsplit').getBoundingClientRect())`));
    const x = rc.x + 100, y = rc.y + rc.height / 2;
    const h0 = await ev(`document.getElementById('code').getBoundingClientRect().height`);
    const m = (type, yy) => send('Input.dispatchMouseEvent', { type, x, y: yy, button: 'left', buttons: type === 'mouseReleased' ? 0 : 1, clickCount: 1 });
    await m('mousePressed', y); await m('mouseMoved', y - 80); await m('mouseMoved', y - 150); await m('mouseReleased', y - 150);
    await sleep(300);
    console.log('高さ:', h0, '->', await ev(`document.getElementById('code').getBoundingClientRect().height`), '保存:', await ev(`JSON.stringify(await pywebview.api.get_prefs())`));
    throw 0;
  }
  if (process.argv[2] === 'cols') { await pick('sequence'); console.log('幅:', await ev(`[...document.querySelectorAll('#grid thead th[data-c]')].map(t=>Math.round(t.getBoundingClientRect().width)).join(',')`)); console.log('列数:', await ev(`document.querySelectorAll('#grid thead th[data-c]').length`), '見出し:', await ev(`[...document.querySelectorAll('#grid thead th[data-c]')].map(t=>t.textContent).join('|')`)); await pick('xychart'); console.log('xy列数:', await ev(`document.querySelectorAll('#grid thead th[data-c]').length`)); throw 0; }
  if (process.argv[2] === 'pop') {
    await pick('sequence');
    const q = (r, c) => `document.querySelector('#grid input[data-r="${r}"][data-c="${c}"]')`;
    await ev(`(() => { const e = ${q(0, 5)}; e.focus(); e.click(); })()`); await sleep(300);
    console.log('候補数:', await ev(`document.querySelectorAll('#gcPop div').length`), '表示:', await ev(`!document.getElementById('gcPop').hidden`));
    console.log('行の高さ:', await ev(`document.querySelector('#gcPop div').getBoundingClientRect().height`));
    const r = await send('Page.captureScreenshot', { format: 'png' });
    writeFileSync(process.argv[3], Buffer.from(r.result.data, 'base64'));
    const pickItem = t => ev(`(() => { const d = [...document.querySelectorAll('#gcPop div')].find(x => x.textContent === ${JSON.stringify(t)}); d.dispatchEvent(new MouseEvent('mousedown', {bubbles:true, cancelable:true})); return ${q(0, 5)}.value; })()`);
    console.log('注釈（左）へ:', await pickItem('注釈（左）'));
    await sleep(300); await ev(`${q(0, 5)}.click()`); await sleep(300);
    console.log('再び開いたときの候補数:', await ev(`document.querySelectorAll('#gcPop div').length`));
    console.log('空にする:', JSON.stringify(await pickItem('（空にする）')), '表示:', await ev(`!document.getElementById('gcPop').hidden`));
    throw 0;
  }
  if (process.argv[2] === 'gallery') {      // README の一覧表用: 図の種類ごとの画面写真（カンマ区切りで種類を指定。省略すると全種類）
    const all = await ev(`JSON.stringify(Object.keys(KINDS))`);
    for (const k of (process.argv[3] ? process.argv[3].split(',') : JSON.parse(all))) { await pick(k); await shot(k); }
    throw 0;
  }
  if (process.argv[2] === 'more') {      // 説明書・README に載せる、ほかの図の写真と、新しい操作の写真
    for (const k of ['usecase', 'agentflow', 'gitgraph', 'wardley', 'cynefin', 'block', 'c4', 'c4dynamic', 'c4deploy', 'journey', 'treemap', 'packet', 'sankey']) { await pick(k); await shot(k); }
    // 図の選び方: カテゴリーのタブと、その下の図のボタン
    await pick('flowchart');
    await ev(`document.querySelector('#cats .cat[data-g="システム設計"]').click(); null`); await sleep(800);
    await pick('er'); await shot('menu');
    // 図を探す
    await ev(`(() => { const e = document.getElementById('tabSearch'); e.value = 'UML'; e.dispatchEvent(new Event('input', {bubbles:true})); })()`); await sleep(600);
    await shot('menu-search');
    await ev(`(() => { const e = document.getElementById('tabSearch'); e.value = ''; e.dispatchEvent(new Event('input', {bubbles:true})); })()`);
    // 未登録の「★ よく使う」
    await ev(`document.querySelector('#cats .cat[data-g="★ よく使う"]').click(); null`); await sleep(800);
    await shot('fav-empty');
    // 登録した「★ よく使う」
    await ev(`['gantt', 'er', 'flowchart', 'sequence', 'mindmap'].forEach(k => toggleFav(k)); null`); await sleep(300);
    await ev(`document.querySelector('#cats .cat[data-g="★ よく使う"]').click(); null`); await sleep(2500);
    await shot('fav');
    // 表の行メニュー
    await pick('er');
    await ev(`(() => { const th = document.querySelector('#grid tbody tr:nth-child(2) th, #grid tbody tr:nth-child(2) td'); th.dispatchEvent(new MouseEvent('contextmenu', {bubbles:true, cancelable:true, clientX: 90, clientY: 300})); })()`); await sleep(500);
    await shot('rowmenu');
    throw 0;
  }
  if (process.argv[2] === 'seq') { await pick('sequence'); await shot('sequence'); throw 0; }
  await pick('gantt'); await shot('gantt');
  await pick('mindmap'); await shot('mindmap');
  await pick('er'); await shot('er');
  // SQL の取り込み
  await ev(`document.getElementById('sqlBox').open = true; null`);
  const sql = ['CREATE TABLE customers (', '  id INT PRIMARY KEY,', '  name VARCHAR(100) NOT NULL,', '  email VARCHAR(200) UNIQUE', ');',
    'CREATE TABLE orders (', '  id INT PRIMARY KEY,', '  customer_id INT NOT NULL REFERENCES customers(id),', '  ordered_at DATE', ');',
    'CREATE TABLE order_items (', '  order_id INT NOT NULL REFERENCES orders(id),', '  product VARCHAR(100),', '  qty INT,', '  PRIMARY KEY (order_id, product)', ');'].join('\n');
  await ev(`document.getElementById('sqlText').value = ${JSON.stringify(sql)}; document.getElementById('btnSqlReplace').click(); null`);
  await sleep(2500); await shot("er-sql");
  await pick('xychart'); await shot('xychart');
  await pick('radar'); await shot('radar');
  await pick('flowchart'); await shot('flowchart');
  await ev(`document.getElementById('btnAbout').click(); null`);
  await sleep(800); await shot('about');
} catch (e) { if (e !== 0) throw e; } finally {
  try { ws.close(); } catch { }
  spawn('taskkill', ['/PID', String(proc.pid), '/T', '/F'], { stdio: 'ignore' });
}
