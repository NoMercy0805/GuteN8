"""Test the shipped UI with local story assets, isolated from personal reading data."""
from pathlib import Path
import tempfile, subprocess, json

root=Path('app/src/main/assets').resolve()
page=(root/'index.html').read_text(encoding='utf8')
catalog=json.dumps((root/'stories.json').read_text(encoding='utf8')).replace('<',r'\u003c')
bridge='<script>window.Android={version:()=>"test",stories:()=>'+catalog+'}</script>'
fixture="""
<script>
addEventListener('load',()=>{
 const expect=(ok,label)=>{if(!ok)throw Error(label)};
 try{
  expect(stories.length>0&&$('moonDialog').open,'startup');
  $('okMoon').click();
  initMoon();
  expect(!$('moonDialog').open,'once');
  const story=libraryStories[0],id=story.id;
  expect($('home').clientWidth===innerWidth,'width');
  const cta=document.querySelector('.surprise-story');
  expect(cta.offsetHeight>=40 && cta.getBoundingClientRect().bottom<= $('recent').getBoundingClientRect().top,'home layout');
  const cover=document.querySelector('.hero-reference'),art=cover.getBoundingClientRect();
  const discover=document.querySelector('#home .primary').getBoundingClientRect();
  expect(cover.currentSrc.endsWith('reference-home-hq.webp') && art.width>innerWidth*.8 && art.top>=-1 && Math.abs(art.bottom-discover.top)<2,'cover fit '+art.width+' '+art.top+' '+art.bottom+' '+discover.top);
  expect(discover.bottom<=cta.getBoundingClientRect().top && document.querySelector('#home .recent-panel').getBoundingClientRect().bottom<=document.querySelector('.nav').getBoundingClientRect().top,'home controls');
  show('library');
  expect(document.querySelector('#cards .story-duration').offsetHeight>0,'duration');
  function checkTitle(selector){
    const title=document.querySelector(selector);
    const style=getComputedStyle(title);
    expect(style.backgroundImage==='none' && style.backgroundColor==='rgba(0, 0, 0, 0)','title background '+selector);
    expect(getComputedStyle(title.closest('.story')).backgroundColor===(selector.startsWith('#cards')?'rgb(32, 54, 90)':'rgb(255, 249, 237)'),'card palette '+selector);
  }
  checkTitle('#cards .story b');
  const filters=Array.from($('chips').querySelectorAll('button'));
  expect(filters.length===5 && $('chips').scrollWidth<=$('chips').clientWidth+1,'filter overflow');
  for(const f of filters){
    const box=f.getBoundingClientRect();
    expect(box.left>=0 && box.right<=innerWidth+1 && box.height>=44 && f.scrollWidth<=f.clientWidth+1,'filter bounds '+f.dataset.category);
    f.click();
    expect(f.getAttribute('aria-pressed')==='true' && $('chips').querySelectorAll('.selected').length===1,'filter selection');
  }
  expect(!$('adventCalendar').hidden && filters[4].getBoundingClientRect().top>=filters[3].getBoundingClientRect().bottom,'calendar row');
  filters[0].click();
  expect(!$('cards').hidden && $('adventCalendar').hidden,'restore cards');
  openStory(id);
  expect($('readerText').textContent===story.text && $('readerArt').compareDocumentPosition($('readerText'))&4,'story order');
  expect(document.querySelector('.goodnight img').naturalWidth||document.querySelector('.goodnight img').src.includes('sleeping-friends'),'ending');
  $('readerText').click();
  expect($('reader').classList.contains('quiet'),'quiet');
  toggleFavorite(id);
  checkTitle('#favoriteCards .story b');
  progress[id]=0;readPercent[id]=39;updateRecentProgress(story,0);
  show('library');
  document.querySelector('[data-category="Angefangen"]').click();
  expect(libraryMatches.length===1 && document.querySelector('#cards .story-progress i').style.width==='39%','progress');
  show('settings');
  $('sepia').click();
  expect(document.body.classList.contains('warm-paper'),'sepia');
  $('spacing').value='2';$('spacing').dispatchEvent(new Event('input'));
  expect(get('spacing',0)===2,'line spacing');
  const saved=exportReading();
  let bad=false;try{importReading('{"schema":1}')}catch(e){bad=true}
  expect(bad,'invalid backup');
  toggleFavorite(id);backupReply(saved,'');$('cancelMoon').click();
  expect(!favorites.includes(id),'cancelled restore');
  backupReply(saved,'');$('okMoon').click();
  expect(favorites.includes(id)&&readPercent[id]===39,'restore');
  expect($('settings').scrollWidth<=innerWidth+1,'settings width');
  show('home');
  expect($('recentPercent').textContent==='39 %' && $('recentArt').offsetWidth>0 && $('recentProgressFill').style.width==='39%','resume');
  document.title='PASS';
 }catch(e){document.title='FAIL '+e.message}
});
</script>"""
with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)/'demo.html'
    path.write_text(page.replace('<head>','<head><base href="'+root.as_uri()+'/">'+bridge,1).replace('</body>',fixture+'</body>'))
    for width,height in [(320,640),(360,740),(380,780),(412,840)]:
        view=Path(tmp)/'view.html'
        view.write_text(f'<title>Loading</title><iframe src="demo.html" width="{width}" height="{height}"></iframe><script>window.onload=()=>document.title=document.querySelector("iframe").contentDocument.title</script>')
        proc=subprocess.run(['google-chrome','--headless','--disable-gpu','--allow-file-access-from-files','--disable-background-networking','--user-data-dir='+tmp+'/profile'+str(width),'--dump-dom',view.as_uri()],capture_output=True,text=True,timeout=60,check=True)
        if '<title>PASS</title>' not in proc.stdout:
            raise RuntimeError(proc.stdout[:210]+proc.stderr[-400:])
        print('Reading UI passed',width)
