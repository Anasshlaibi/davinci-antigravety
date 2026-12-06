from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
folder=Path('parking-finish/fonts').resolve()
font=TTFont(folder/'Kufam-variable.ttf')
print([(a.axisTag,a.minValue,a.maxValue) for a in font['fvar'].axes])
font=instantiateVariableFont(font,{'wght':900},inplace=True)
for nameid,value in [(1,'Kufam Black'),(2,'Regular'),(4,'Kufam Black'),(6,'Kufam-Black'),(16,'Kufam Black'),(17,'Regular')]:
 font['name'].setName(value,nameid,3,1,0x409)
font.save(folder/'Kufam-Black.ttf')
exec(open('inspect_smile.py').read().split('report=')[0])
fm=r.Fusion().FontManager
print('SCAN',fm.ScanDir(str(folder)))
print({k:v for k,v in fm.GetFontList().items() if 'Kufam' in k})
