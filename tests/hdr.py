"""Run with python tests/hdr.py after installing Pillow, playwright and Chromium."""
from io import BytesIO
from pathlib import Path
from shutil import which
from struct import pack
from zipfile import ZipFile

from PIL import Image
from playwright.sync_api import sync_playwright


def jpeg(size, orientation=1):
    buf = BytesIO()
    exif = Image.Exif()
    exif[274] = orientation
    exif[270] = 'private caption'
    Image.new('RGB', size, (184, 93, 28)).save(buf, 'JPEG', exif=exif, progressive=True)
    return buf.getvalue()


def segment(marker, data):
    return bytes([255, marker]) + pack('>H', len(data) + 2) + data


def pair(order='>', offset_error=0, size_error=0, kind=0, apple=True):
    # Minimal MP Index IFD followed by two 16-byte MP entries.
    def fields(fmt, *values):
        return pack(order + fmt, *values)

    aux = jpeg((16, 8))
    if apple:
        xmp = (b'http://ns.adobe.com/xap/1.0/\0'
               b'<apdi:AuxiliaryImageType>urn:com:apple:photo:2020:aux:hdrgainmap'
               b'</apdi:AuxiliaryImageType>')
        aux = aux[:2] + segment(225, xmp) + aux[2:]
    base = jpeg((64, 32), 6)
    index = (b'MM' if order == '>' else b'II') + fields('HIH', 42, 8, 2)
    index += fields('HHII', 0xb001, 4, 1, 2)
    index += fields('HHII', 0xb002, 7, 32, 38) + bytes(4)
    offset = len(base) + 8 + len(index) + 32
    index += fields('IIII', 0x30000, offset + size_error, 0, 0)
    index += fields('IIII', kind, len(aux), offset - 10 + offset_error, 0)
    return base[:2] + segment(226, b'MPF\0' + index) + base[2:] + aux


def ultra(reverse=False):
    prefix = b'http://ns.adobe.com/xap/1.0/\0'
    attrs = (b'xmlns:hdrgm="http://ns.adobe.com/hdr-gain-map/1.0/" hdrgm:Version="1.0"')
    direction = b'True' if reverse else b'False'
    metadata = b'<rdf:Description ' + attrs + b' hdrgm:BaseRenditionIsHDR="' + direction + b'"/>'
    aux = jpeg((16, 8))
    aux = aux[:2] + segment(225, prefix + metadata) + aux[2:]
    container = (b'<Container:Item ' + attrs + b' Item:Semantic="GainMap" Item:Length="'
                 + str(len(aux)).encode() + b'"/>')
    base = jpeg((64, 32), 6)
    return base[:2] + segment(225, prefix + container) + base[2:] + aux


def upload(page, files):
    page.set_input_files('#files', [
        dict(name=name, mimeType='image/jpeg', buffer=data) for name, data in files.items()
    ])


def check(data):
    assert data.endswith(b'\xff\xd9') and data.count(b'\xff\xd8') == 1
    assert all(tag not in data for tag in (b'MPF\0', b'hdrgainmap', b'hdrgm', b'Exif', b'private caption'))
    image = Image.open(BytesIO(data))
    image.load()
    assert image.size == (32, 64)
    assert max(abs(a-b) for a, b in zip(image.getpixel((0, 0)), (184, 93, 28))) < 6


def test(page):
    page.set_content((Path(__file__).resolve().parents[1] / 'BICS.html').read_text(encoding='utf8'))
    upload(page, {
        'normal.jpg': jpeg((32, 32)), 'apple.jpg': pair(), 'little.jpg': pair('<'),
        'ultra.jpg': ultra(), 'reverse.jpg': ultra(True), 'apple-size.jpg': pair(size_error=70),
        'offset.jpg': pair(offset_error=1), 'size.jpg': pair(size_error=-1),
        'stereo.jpg': pair(kind=0x20002), 'unknown.jpg': pair(apple=False),
        'short.jpg': pair()[:-2], 'extra.jpg': pair() + jpeg((8, 8)),
    })
    page.click('#estimate')
    page.locator('#estimate:enabled').wait_for()
    status = page.inner_text('#list')
    assert status.count('HDR to SDR') == 4 and status.count('Skipped:') == 7, status
    assert status.count('Unsupported multi-picture JPEG') == 2, status
    page.click('#start')
    with page.expect_download() as download:
        page.click('#download')
    with ZipFile(download.value.path()) as archive:
        converted = {'apple.jpg', 'little.jpg', 'ultra.jpg', 'apple-size.jpg'}
        assert set(archive.namelist()) == converted | {'normal.jpg'}
        for name in converted:
            check(archive.read(name))
    page.click('#clear')
    upload(page, {'apple.jpg': pair()})
    page.select_option('#destination', 'single')
    page.select_option('#mode', 'target')
    page.fill('#target', '2')
    page.uncheck('#sanitize')
    page.click('#start')
    with page.expect_download() as download:
        page.click('#downloadJpeg')
    data = download.value.path().read_bytes()
    assert len(data) <= 2000
    check(data)


if __name__ == '__main__':
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which('chromium'))
        test(browser.new_page())
        print('HDR regression checks passed')
