"""Build honest, anchored comparisons from the actual game sprite sheets."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'artifacts/animal-pass'
NAMES = {'sheep': 'Schaf', 'boar': 'Wildschwein', 'deer': 'Hirsch', 'hare': 'Feldhase'}

def font(size):
    return ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', size)

def board(after=False):
    sources = [('VORHER', OUT / 'before')]
    if after:
        sources.append(('NACHHER', ROOT / 'assets/beasts'))
    canvas = Image.new('RGB', (1200, 190 + len(sources) * 370), '#202b27')
    draw = ImageDraw.Draw(canvas)
    draw.text((35, 22), 'Tiere | echte Spielgrafiken', font=font(30), fill='#f2edda')
    draw.text((35, 65), 'Gleiche Blickrichtung und Animationsphase. Oben 5x, unten Spielgroesse (1x).', font=font(18), fill='#b9c8bb')
    for i, (name, label) in enumerate(NAMES.items()):
        draw.text((35 + i * 300, 120), label, font=font(23), fill='#f2edda')
    for j, (label, folder) in enumerate(sources):
        data = json.loads((folder / 'manifest.json').read_text())['beast']
        y = 175 + j * 370
        draw.text((35, y), label, font=font(17), fill='#d3dca5')
        for i, name in enumerate(NAMES):
            m = data[name]['graze']
            ss = m['ss']; cw = m['cw'] * ss; ch = m['ch'] * ss
            sheet = Image.open(folder / (m['sheet'] + '.png')).convert('RGBA')
            col = 6; row = 0
            cell = sheet.crop((col*cw, row*ch, (col+1)*cw, (row+1)*ch))
            for scale, baseline in ((5, y+265), (1, y+330)):
                sprite = cell.resize((m['cw']*scale, m['ch']*scale), Image.Resampling.LANCZOS)
                x = 150+i*300 - round(m['ax']*scale)
                yy = baseline - round(m['ay']*scale)
                canvas.paste(sprite, (x, yy), sprite)
    path = OUT / ('comparison.png' if after else 'before.png')
    canvas.save(path)
    print(path)

def studies():
    canvas = Image.new('RGB', (1440, 830), '#202b27')
    d = ImageDraw.Draw(canvas)
    d.text((28, 16), 'Blender-Modelle | vorher / nachher', font=font(30), fill='#f2edda')
    d.text((28, 58), 'Gleiche Kamera, Beleuchtung und Pose. Alle Modelle von Hand ueberarbeitet.', font=font(17), fill='#b9c8bb')
    for i, (name, label) in enumerate(NAMES.items()):
        x = i*360
        d.text((x+22, 100), label, font=font(23), fill='#f2edda')
        for j, stage in enumerate(['before', 'after']):
            y=145+j*340
            im=Image.open(OUT/stage/(name+'-study.png')).convert('RGBA')
            im.thumbnail((340, 310), Image.Resampling.LANCZOS)
            canvas.paste(im,(x+10,y+22),im)
            d.text((x+22,y), 'VORHER' if j==0 else 'NACHHER', font=font(14),fill='#d3dca5')
    canvas.save(OUT/'studies-comparison.png')

def animated():
    sources=[OUT/'before', ROOT/'assets/beasts']
    manifests=[json.loads((p/'manifest.json').read_text())['beast'] for p in sources]
    sheets=[{n:Image.open(p/(m[n]['graze']['sheet']+'.png')).convert('RGBA')
             for n in NAMES} for p,m in zip(sources,manifests)]
    frames=[]
    for frame in range(10):
        canvas=Image.new('RGB',(1200,470),'#202b27')
        d=ImageDraw.Draw(canvas)
        for i,(name,label) in enumerate(NAMES.items()):
            d.text((i*300+25,15),label,font=font(22),fill='#f2edda')
            for j in range(2):
                m=manifests[j][name]['graze'];cw=m['cw']*m['ss'];ch=m['ch']*m['ss']
                cell=sheets[j][name].crop((frame*cw,0,(frame+1)*cw,ch))
                cell=cell.resize((m['cw']*5,m['ch']*5),Image.Resampling.LANCZOS)
                canvas.paste(cell,(i*300+145-round(m['ax']*5),225+j*215-round(m['ay']*5)),cell)
        d.text((20,56),'VORHER',font=font(14),fill='#d3dca5')
        d.text((20,271),'NACHHER',font=font(14),fill='#d3dca5')
        frames.append(canvas)
    frames[0].save(OUT/'grazing-comparison.gif',save_all=True,append_images=frames[1:],duration=500,loop=0)

if __name__ == '__main__':
    import sys
    board('--after' in sys.argv)
    if '--after' in sys.argv:
        studies()
        animated()
