from pathlib import Path
code=Path('photos_trend_audio.py').read_text()
code=code.replace("Path('photos-fashion/trend').resolve()","Path('photos-fashion/source-review/update').resolve()")
for old,new in [("'04-Main-shutter.wav',3,","'04-Main-shutter.wav',3.12,"),("3.76,.45","3.52,.45"),("5.08,.42","5.64,.42"),("7.32,","7.4,"),("8.04,","8.2,"),("9.64,","10.32,"),("9.8,","10.48,"),("9.96,","10.64,"),("10.12,","10.80,"),("12.04,","12.28,"),("12.68,","13.08,"),("13.32,","13.72,")]:code=code.replace(old,new)
exec(compile(code,'source-select-audio','exec'))
