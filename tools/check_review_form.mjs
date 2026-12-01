// Browser checks for REVIEW.html. Synthetic entries stay in ignored out/review-qa.
// Setup: npm install --prefix out/review-qa --no-package-lock --ignore-scripts puppeteer-core
// Run: node tools/check_review_form.mjs
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {mkdir, readFile, writeFile, readdir} from 'node:fs/promises';
import {dirname, resolve} from 'node:path';
import {fileURLToPath, pathToFileURL} from 'node:url';

const root=resolve(dirname(fileURLToPath(import.meta.url)),'..');
const require=createRequire(resolve(root,'out/review-qa/package.json'));
const puppeteer=require('puppeteer-core');
const qa=resolve(root,'out/review-qa');
const downloads=resolve(qa,'downloads-'+Date.now());
await mkdir(downloads,{recursive:true});
const browser=await puppeteer.launch({executablePath:process.env.CHROME_PATH||'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless:true});
const errors=[],network=[];
const context=await browser.createBrowserContext();
await context.setDownloadBehavior({policy:'allow',downloadPath:downloads});
const page=await context.newPage();
page.on('pageerror',error=>errors.push(error.message));
page.on('request',request=>{if(/^https?:/.test(request.url()))network.push(request.url());});
page.on('dialog',dialog=>dialog.accept());
const url=pathToFileURL(resolve(root,'REVIEW.html')).href;
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function downloaded(prefix){
  for(let i=0;i<50;i++){
    const files=await readdir(downloads);
    const name=files.find(n=>n.startsWith(prefix)&&n.endsWith('.json'));
    if(name)return {path:resolve(downloads,name),data:JSON.parse(await readFile(resolve(downloads,name),'utf8'))};
    await wait(100);
  }
  throw Error('No downloaded JSON: '+prefix);
}
async function fill(selector,text){await page.$eval(selector,(el,value)=>{el.value=value;el.dispatchEvent(new Event('input',{bubbles:true}));},text);}
try{
  await page.setViewport({width:1440,height:900});
  await page.goto(url);
  assert.equal(await page.$eval('#full-name',el=>el.value),'Nguyễn Văn Hải Quân');
  assert.equal(await page.$$eval('input[type=radio]:checked',els=>els.length),0);
  assert.equal(await page.$$eval('input[type=checkbox]:checked',els=>els.length),0);
  await page.click('[data-go=export]');
  await page.click('#export-final');
  assert.equal(await page.$eval('#validation-errors',el=>el.hidden),false);
  assert.match(await page.$eval('#validation-errors',el=>el.textContent),/19 mục/);
  await page.click('#tab-score');
  await page.click('[data-reveal="0"]');
  assert.equal(await page.$eval('#judge-0',el=>el.hidden),true);
  const scores=[0,1,0.5,1,0];
  for(let i=0;i<5;i++){
    await page.click('[data-case="'+i+'"]');
    await page.click('[data-score="'+i+'"][value="'+scores[i]+'"]');
    await fill('#reason-'+i,'Dữ liệu kiểm thử '+i+'; không phải nhận xét của học viên. <script>window.injected=true</script>');
    await page.click('[data-reveal="'+i+'"]');
    assert.equal(await page.$eval('#judge-'+i,el=>el.hidden),false);
  }
  await page.click('#tab-reflect');
  const keys=['system_choice','recall_vs_accuracy','break_even','limitations','recommendation'];
  for(const key of keys)await fill('#reflection-'+key,'Nội dung kiểm thử cho '+key+'.');
  await page.click('#tab-read');
  await page.click('#report-section-0 > summary');
  await fill('#note-0','Góp ý kiểm thử có dấu: Nguyễn Văn Hải Quân.');
  await page.click('[data-confirm=read_report]');
  await page.click('#tab-export');
  for(const key of ['checked_numbers','reviewed_five_cases','own_words'])await page.click('[data-confirm='+key+']');
  await page.waitForFunction(()=>document.getElementById('save-status').textContent.includes('Đã lưu nháp'));
  await page.reload();
  assert.equal(await page.$eval('#reason-0',el=>el.value),'Dữ liệu kiểm thử 0; không phải nhận xét của học viên. <script>window.injected=true</script>');
  assert.equal(await page.$eval('#note-0',el=>el.value),'Góp ý kiểm thử có dấu: Nguyễn Văn Hải Quân.');
  await page.click('#tab-export');
  await page.click('#export-final');
  const final=await downloaded('lab17-review-2A');
  assert.equal(final.data.complete,true);
  assert.equal(final.data.export_kind,'final');
  assert.deepEqual(final.data.manual_reviews.map(r=>r.score),scores);
  assert.deepEqual(final.data.agreement,{graded:5,total:5,agree:1});
  assert.equal(final.data.manual_reviews[0].initial_score_before_judge,0);
  assert.equal(final.data.student.full_name,'Nguyễn Văn Hải Quân');
  assert.equal(await page.evaluate(()=>Boolean(window.injected)),false);
  await page.click('#save-draft');
  const draft=await downloaded('lab17-review-draft-');
  assert.equal(draft.data.export_kind,'draft');
  await fill('#reflection-system_choice','Changed locally for the import check.');
  await (await page.$('#import-json')).uploadFile(final.path);
  await page.waitForFunction(()=>document.getElementById('import-status').textContent.includes('Đã nhập JSON'));
  assert.equal(await page.$eval('#reflection-system_choice',el=>el.value),final.data.reflections.system_choice);
  const bad=JSON.parse(JSON.stringify(final.data));
  bad.source_snapshot.files['REPORT.md']='different-snapshot';
  await writeFile(resolve(qa,'invalid-review.json'),JSON.stringify(bad));
  await (await page.$('#import-json')).uploadFile(resolve(qa,'invalid-review.json'));
  await page.waitForFunction(()=>document.getElementById('import-status').textContent.includes('Không nhập được'));
  assert.equal(await page.$eval('#reflection-system_choice',el=>el.value),final.data.reflections.system_choice);
  for(const width of [320,390,760,1280,1920]){
    await page.setViewport({width,height:900});
    for(const tab of ['read','score','reflect','export']){
      await page.click('#tab-'+tab);
      const fits=await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth);
      assert.equal(fits,true,`Horizontal overflow at ${width}/${tab}`);
    }
  }
  const blocked=await context.newPage();
  await blocked.evaluateOnNewDocument(()=>{Storage.prototype.setItem=function(){throw new DOMException('Blocked','SecurityError');};});
  await blocked.goto(url);
  await blocked.$eval('#full-name',el=>{el.value='Kiểm thử không lưu';el.dispatchEvent(new Event('input',{bubbles:true}));});
  await blocked.waitForFunction(()=>document.getElementById('save-status').textContent.includes('không lưu được'));
  assert.equal(network.length,0);
  assert.deepEqual(errors,[]);
  console.log('PASS: blank personal fields, validation, judge reveal, all scores including 0, Vietnamese text, autosave/reload, JSON downloads/import, mismatch rejection, text escaping, storage failure, 5 responsive widths, no network requests.');
  console.log('Synthetic JSON artifacts: '+downloads);
}finally{await browser.close();}
