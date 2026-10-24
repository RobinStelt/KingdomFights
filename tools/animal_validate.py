"""Check rendered assets, not an imitation of the Blender implementation."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parent.parent
OUT=ROOT/'artifacts/animal-pass'
data=json.loads((ROOT/'assets/beasts/manifest.json').read_text())['beast']
contact=Image.new('RGB',(1280,800),'#263329')
draw=ImageDraw.Draw(contact)
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18)
count=0
for j,(name,moves) in enumerate(data.items()):
    for move,m in moves.items():
        image=Image.open(ROOT/'assets/beasts'/(m['sheet']+'.png')).convert('RGBA')
        cw,ch=m['cw']*m['ss'],m['ch']*m['ss']
        assert image.size==(cw*m['cols'],ch*m['rows']),(name,move,image.size)
        assert len(m['facings'])==8 and len(set(m['facings']))==8
        for row in range(m['rows']):
            for col in range(m['cols']):
                cell=image.crop((col*cw,row*ch,(col+1)*cw,(row+1)*ch))
                alpha=cell.getchannel('A').point(lambda a:255 if a>16 else 0)
                bbox=alpha.getbbox()
                assert bbox,(name,move,row,col,'empty frame')
                assert bbox[0]>0 and bbox[1]>0 and bbox[2]<cw and bbox[3]<ch,(name,move,row,col,'clipped',bbox)
                count+=1
                if move=='graze' and col==6:
                    cell=cell.resize((m['cw']*3,m['ch']*3),Image.Resampling.LANCZOS)
                    x=row*160+80-round(m['ax']*3);y=j*200+160-round(m['ay']*3)
                    contact.paste(cell,(x,y),cell)
                    draw.text((row*160+12,j*200+14),name+' / '+m['facings'][row],font=font,fill='#dce4c8')
contact.save(OUT/'all-directions.png')
print(f'PASS: {count} nonempty frames, matching manifests, 8 directions, no clipped cell edges.')
