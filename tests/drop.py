"""Run with python tests/drop.py after installing Pillow, Playwright and Chromium."""
from pathlib import Path
from shutil import which
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from PIL import Image
from playwright.sync_api import sync_playwright

HTML = Path(__file__).resolve().parents[1] / 'BICS.html'


def drop(page, paths):
    session = page.context.new_cdp_session(page)
    box = page.locator('#drop').bounding_box()
    data = dict(items=[], files=list(map(str, paths)), dragOperationsMask=1)
    for event in ('dragEnter', 'dragOver', 'drop'):
        session.send('Input.dispatchDragEvent', dict(
            type=event, x=box['x'] + 20, y=box['y'] + 20, data=data))
    session.detach()
    page.wait_for_function("document.querySelector('#state').textContent.startsWith('Ready ·')")


def check_zip(page, expected):
    page.click('#start')
    with page.expect_download() as download:
        page.click('#download')
    with ZipFile(download.value.path()) as archive:
        assert sorted(archive.namelist()) == sorted(expected), archive.namelist()
        for name in expected:
            with Image.open(archive.open(name)) as image:
                assert image.format == 'JPEG' and image.size == (32, 32)


def test_files(page, root):
    files = [root / name for name in ('a # % ü.jpg', 'b.png', 'c.bmp', 'd.tif')]
    folder = root / 'folder'
    nested = folder / 'nested' / 'e.jpg'
    nested.parent.mkdir(parents=True)
    for path in files + [nested]:
        Image.new('RGB', (32, 32), 'red').save(path)

    # On about:blank Chromium rejects entry.file() with the EncodingError in #4.
    page.set_content(HTML.read_text(encoding='utf8'))
    assert page.input_value('#destination') == 'single'
    drop(page, files[:1])
    assert page.input_value('#destination') == 'single'
    assert page.locator('#list td[title]').count() == 1
    assert page.is_hidden('#notice')
    page.click('#clear')
    drop(page, files)
    assert page.input_value('#destination') == 'zip'  # No folder picker on about:blank
    assert page.is_hidden('#notice')
    expected = [path.stem + '.jpg' for path in files]
    check_zip(page, expected)

    # A normal origin allows Chromium to read directory entries.
    page.route('http://localhost/', lambda route: route.fulfill(path=HTML, content_type='text/html'))
    page.goto('http://localhost/')
    drop(page, [files[0], folder, *files[1:]])
    assert page.is_hidden('#notice')
    assert page.input_value('#destination') == 'directory'
    single = page.locator('#destination option[value=single]')
    assert single.inner_text() == 'Save as (one image)'
    assert single.is_disabled()
    page.select_option('#destination', 'zip')
    check_zip(page, expected + ['folder/nested/e.jpg'])
    page.click('#clear')
    assert single.is_enabled() and page.input_value('#destination') == 'single'
    page.set_input_files('#folders', folder)
    assert single.is_enabled() and page.input_value('#destination') == 'single'
    page.set_input_files('#files', files[0])
    assert single.is_disabled() and page.input_value('#destination') == 'directory'
    assert 'folder/nested' in page.inner_text('#list')
    page.click('#clear')
    assert single.is_enabled() and page.input_value('#destination') == 'single'


def test_fallbacks(page):
    page.evaluate("""() => {
      const file = name => new File(['data'], name);
      const broken = () => { throw new DOMException('Malformed URI', 'EncodingError'); };
      const batches = [[{name:'bad.jpg', isFile:true, file:(_, fail)=>fail(Error())}],
                       [{name:'child.jpg', isFile:true, file:ok=>ok(file('child.jpg'))}], []];
      const entries = [
        {name:'album', isDirectory:true, createReader:()=>({readEntries:ok=>ok(batches.shift())})},
        {name:'private', isDirectory:true, createReader:broken},
        {name:'fallback.jpg', isFile:true, file:ok=>ok(file('fallback.jpg'))}
      ];
      const items = entries.map(entry=>({kind:'file', webkitGetAsEntry:()=>entry, getAsFile:()=>null}));
      items.push({kind:'file', webkitGetAsEntry:broken, getAsFile:()=>file('last.jpg')});
      const event = new Event('drop');
      Object.defineProperty(event,'dataTransfer',{value:{items,files:[]}});
      document.querySelector('#drop').dispatchEvent(event);
    }""")
    page.locator('#addFiles:enabled').wait_for()
    assert page.locator('#list td[title]').evaluate_all('cells=>cells.map(c=>c.title)') == [
        'album/child.jpg', 'fallback.jpg', 'last.jpg']
    notice = page.inner_text('#notice')
    assert 'album/bad.jpg' in notice and 'private' in notice and 'Choose files' in notice, notice
    page.click('#clear')
    page.evaluate("""() => {
      const event = new Event('drop');
      const items = [{kind:'file', getAsFile:()=>null}];
      const files = [new File(['data'],'list.jpg')];
      Object.defineProperty(event,'dataTransfer',{value:{items, files}});
      document.querySelector('#drop').dispatchEvent(event);
    }""")
    assert 'list.jpg' in page.inner_text('#list')
    page.click('#clear')
    page.evaluate("""() => {
      const event = new Event('drop');
      const files = [{name:'large.jpg',size:100000001}, {name:'text.txt',size:4}];
      for(let i=0;i<11;i++)files.push({name:i+'.png',size:100000000});
      Object.defineProperty(event,'dataTransfer',{value:{files}});
      document.querySelector('#drop').dispatchEvent(event);
    }""")
    status = page.inner_text('#list')
    assert status.count('Ready') == 10 and status.count('Skipped:') == 3, status


if __name__ == '__main__':
    with TemporaryDirectory() as tmp, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which('chromium'))
        page = browser.new_page()
        page.set_default_timeout(8000)
        test_files(page, Path(tmp))
        test_fallbacks(page)
        print('Drag-and-drop regression checks passed')
