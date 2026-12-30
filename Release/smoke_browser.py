"""Optional offline smoke test, needs Playwright Python and a local Chromium."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright
from pilot import grade

def download(page):
    with page.expect_download() as context:
        page.click('#export')
    return json.loads(context.value.path().read_text())

def exercise(browser,out,folder):
    for path in [str(folder/'A.html'),str(folder/'B.html'),'AskInk.html','Turn-58.html','Turn-60.html']:
        p=browser.new_page(viewport={'width':1366,'height':768},accept_downloads=True)
        errors=[]
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.on('request',lambda req:errors.append(req.url[:60]) if req.url.startswith('http') else None)
        p.on('dialog',lambda dlg:dlg.accept())
        p.set_content(Path(path).read_text())
        p.wait_for_selector('#error',state='hidden',timeout=20000)
        letter=Path(path).stem
        if letter in ('A','B'):
            d=json.loads(p.locator('#payload').text_content())
            assert not any(d.get(s) for s in ('base','raw','truth','policy'))
            p.click('#begin')
            assert not p.is_visible('#demo') and not p.is_visible('#cropMap')
            assert p.locator('#map').bounding_box()['height']>300
            for k in 'idhbrcsz':
                p.keyboard.press(k)
            for i in range(30):
                p.keyboard.press('s')
            doc=download(p)
            assert doc['answers'][:3]==[1,0,None] and all(doc['reviewed'])
            (out/f'{letter}.json').write_text(json.dumps(doc))
        else:
            for k in 'ics':
                p.keyboard.press(k)
            doc=download(p)
            assert doc['answers'][:4]==[1,0,None,None] and doc['reviewed'][:4]==[True]*3+[False]
            assert not doc['reference_answers_shown']
            p.keyboard.press('z')
            p.click('#demo')
            p.click('#before')
            p.click('#after')
            p.click('#focus')
            doc=download(p)
            key='hecate-9.6um' if letter=='AskInk' else 'w0'+letter[-2:]
            ref=json.loads(Path('evidence/'+key+'.answers.json').read_text())['reach']
            assert doc['answers']==ref and doc['source']=='simulation'
            p.click('#demo')
            assert download(p)['reference_answers_shown']
            p.click('#reset')
        p.set_viewport_size({'width':390,'height':844})
        p.wait_for_timeout(160)
        assert p.evaluate('document.documentElement.scrollWidth')<=390
        assert not errors,errors
        print(path,'OK',flush=True)
        p.close()
    try:
        grade(folder,out/'B.json',out/'A.json')
    except ValueError:
        pass
    else:
        raise AssertionError('Python scorer accepted swapped forms')
    result=grade(folder,out/'A.json',out/'B.json')
    assert result['reach']['answered']==result['uncertain']['answered']==2
    p=browser.new_page(accept_downloads=True)
    p.set_content((folder/'Coordinator.html').read_text())
    p.set_input_files('#a',out/'B.json')
    p.set_input_files('#b',out/'A.json')
    p.click('#score')
    p.wait_for_function("document.querySelector('#err').textContent.length>0")
    assert p.is_disabled('#save')
    p.set_input_files('#a',out/'A.json')
    p.set_input_files('#b',out/'B.json')
    p.click('#score')
    p.wait_for_selector('table')
    with p.expect_download() as ctx:
        p.click('#save')
    data=json.loads(ctx.value.path().read_text())
    for row in data['results']:
        r=result['reach' if row['policy']=='AskInk' else 'uncertain']
        assert (row['inkFound'],row['inkMissed'],row['clearCorrect'],row['falseInk'])==(r['tp'],r['fn'],r['tn'],r['fp'])
        assert row['seconds']==r['seconds'] and row['skips']==r['skipped']
    print('Scored both synthetic replies in Python and browser. Swapped files rejected.')
    p.close()


if __name__=='__main__':
    with sync_playwright() as pw, TemporaryDirectory() as tmp:
        browser=pw.chromium.launch(executable_path=sys.argv[1])
        exercise(browser,Path(tmp),Path(sys.argv[2]) if len(sys.argv)>2 else Path('../Pilot'))
        browser.close()
