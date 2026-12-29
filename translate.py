"""Build localized source files without editing user content."""
import json,re
from pathlib import Path
words=json.loads(Path("english.json").read_text(encoding="utf8"))
def localize(m):
    label=m[0].strip()
    return m[0].replace(label,words[label])
for folder,pattern in [('static','*.js'),('templates','*.html')]:
    for p in Path(folder).glob(pattern):
        if p.name.startswith('en-') or p.name=='language.js': continue
        s=p.read_text(encoding="utf8")
        s=re.sub(r'[آ-ی][آ-ی\u200c ]*',localize,s)
        s=s.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹،؟؛٪←","0123456789,?;%→")).replace('ٔ','')
        s=s.replace('fa-IR','en-US').replace('lang="fa" dir="rtl"','lang="en" dir="ltr"')
        s=re.sub(r"""(['"])([a-z]+\.html)""",r'\1en-\2',s)
        s=re.sub(r'/static/(?!language)(\w+\.js)',r'/static/en-\1',s)
        s=s.replace("Expires, Up to ","Expires ").replace("Text UTF-8 Up to","UTF-8 text up to")
        s=s.replace("Password {{'Management' if admin else 'Uploads'}}","{{'Admin' if admin else 'Upload'}} password")
        s=re.sub(r'\b1 (hour|day)s\b',r'1 \1',s)
        s=s.replace("digits.format(count)+' Downloads'","digits.format(count)+(count===1?' download':' downloads')")
        s=s.replace('Updates FileDrop','FileDrop updates')
        p.with_name('en-'+p.name).write_bytes(s.encode())
