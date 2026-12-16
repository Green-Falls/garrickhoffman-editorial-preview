"""Apply the photographer's contact preferences to every rendered version."""
import json,re,sys
from pathlib import Path
def clean(s):
    s=re.sub(r'<div><dt>Phone</dt><dd>.*?</dd></div>', '',s)
    s=re.sub(r'(?:,? or call )?<a href="tel:[^"]+">[^<]+</a>', '',s)
    s=re.sub(r',?"telephone":\s*"[^"]+"', '',s)
    s=re.sub(r' or call \(\d{3}\) \d{3}-\d{4}', '',s)
    s=re.sub(r'(?m)^- Phone: [^\n]+\n?', '',s)
    s=s.replace('info@garrickhoffman.com','garrick@garrickhoffman.com')
    return s
if __name__=='__main__':
    root=Path(sys.argv[1])
    count=0
    for path in root.rglob('*'):
        if path.suffix not in ('.html','.txt','.xml','.json','.js'):continue
        s=path.read_text()
        edited=clean(s)
        if s!=edited:
            path.write_text(edited)
            count+=1
        assert not re.search(r'tel:\+1|["]telephone["]|\(\d{3}\) \d{3}-\d{4}',edited),path
        for ld in re.findall(r'<script type="application/ld\+json"[^>]*>(.*?)</script>',edited,re.S):json.loads(ld)
    print('Contact preferences verified across all editions',count)
