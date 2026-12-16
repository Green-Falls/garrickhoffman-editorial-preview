"""6.5: publish an independent reading of the existing photography and product data."""
import re,sys,html,json,shutil,hashlib
from pathlib import Path
here=Path(__file__).parent
public='public' in sys.argv
base='/garrickhoffman-editorial-preview/6.5' if public else ''
old=base.replace('6.5','6.4')
root=Path('dist/6.5' if public else 'dist')
if public:
    shutil.copytree('dist/6.4',root,dirs_exist_ok=True)
for filename in ['folio.css','folio.js']:
    shutil.copyfile(here/filename, root/filename)
version=hashlib.sha256((here/'folio.css').read_bytes()+(here/'folio.js').read_bytes()).hexdigest()[:9]
frame=r'<div class="frame(?: [^"]*)?"[^>]*>\s*<picture>.*?</picture>\s*</div>'
mainpat=r'(<main\b[^>]*>)(.*?)(</main>)'
def txt(s):return html.unescape(re.sub(r'<[^>]+>','',s)).strip()
def link(url,label,kind='folio-link'):
    return f'<a class="{kind}" href="{base if url.startswith("/") else ""}{url}">{label}</a>'
def quote(words,author):
    return f'<figure class="voice"><blockquote>“{words}”</blockquote><figcaption>{author}</figcaption></figure>'
reviews={
 'portraits':quote('Garrick has a way of making people feel great behind the camera and feeling like yourself in the photos.','Jazmine Sanborn, company headshots'),
 'events':quote('His vibe was exactly what we were looking for and he captured the 35 guests and various moments perfectly.','Gigi Garcia Russo, birthday celebration'),
 'video':quote('The video worked perfectly on our website, and he made the process so easy from start to finish.','Beyond Fitness, brand film'),
 'home':quote('He captured moments we didn’t even realize were happening, and each photo tells a story of its own.','Michael Breed, wedding photography'),
 'weddings':quote("We just had some small candles on tables. Despite all that Garrick didn't even seem worried and he was able to take all the pics we wanted in the dark.",'Sarah Ennis, on losing power at her February reception')}
faq=[
 ('Where do you photograph weddings?','I’m based in Maine. I’ve photographed weddings at Migis Lodge in Casco and French’s Point in Stockton Springs, and a reception at Bissell Brothers. I’d love to hear about plans in Vermont or the White Mountains, too. I travel throughout the US and internationally.'),
 ('Do you photograph elopements?','Yes. Tell me where you’re headed, who’s joining you and how much of the day you’d like photographed.'),
 ('How do we get pricing?','Ask for my wedding guide below. If you already have a date and a venue in mind, include them so I can check availability, too.'),
 ('How far ahead should we book?','Most couples book a year or less before their wedding. The deposit is 25%.'),
 ('When will we see the photographs?','I deliver the full wedding album in six to eight weeks.')]
def faqhtml():
    return '<section id="questions" class="folio-faq folio-wrap"><div><h2>Before you book</h2>'+link('/maine-wedding-photographer/','Planning a wedding in Maine')+'</div><div class="faq">'+''.join(f'<details><summary>{q}</summary><p>{a}</p></details>' for q,a in faq)+'</div></section>'
def indexbutton():
    return '<button class="index-open" type="button" hidden data-grid><span aria-hidden="true"></span>View photo index</button>'
def jumps(items):
    return '<nav class="jumpbar" aria-label="On this page">'+indexbutton()+'<div>'+''.join(f'<a href="#{k}">{v}</a>' for k,v in items)+'</div></nav>'
def wedding(s):
    shots=re.findall(frame,s,re.S)
    assert len(shots)==30
    used=set()
    def photo(i,width=46):
        assert i not in used
        used.add(i)
        size='(max-width:760px) 96vw, '+str(width)+'vw'
        return re.sub('sizes="[^"]+"',f'sizes="{size}"',shots[i])
    def spread(ids,classes=''):
        tracks=[]
        for i in ids:
            w,h=map(int,re.search(r'--photo-ratio:\s*(\d+)/(\d+)',shots[i]).groups())
            tracks.append(w/h)
        return '<div class="folio-spread '+classes+'" style="--tracks:'+' '.join(f'{r:.6f}fr' for r in tracks)+'">'+''.join(photo(i,round(r/sum(tracks)*96)) for i,r in zip(ids,tracks))+'</div>'
    hero=s[:s.index('</section>')+10]
    hero=hero.replace('Check my date','Check your date')
    hero=hero.replace('Check your date</a>','Check your date</a>'+link('#inquiry','Request the guide','folio-link guide-request'))
    guide=jumps([('morning','Getting ready'),('shore','The ceremony'),('outside','Portraits'),('party','After dark'),('questions','Booking')])
    morning=f"""<section class="folio-wrap morning" id="morning">
      <div class="doorway">{photo(2,37)}<div><h2>Who’s coming?</h2>
      <p>Tell me about the friends you’ve known since kindergarten and the grandparents who’ll be first on the dance floor. I want to know who to look for when you’re busy getting married.</p></div></div>
      {spread([3,1])}{spread([4,5,6],'small-strip')}
      <div class="friendship">{photo(7,48)}{photo(8,52)}</div></section>"""
    vows=f"""<section id="shore" class="vows"><div class="folio-wrap side-intro"><h2>Down by the water</h2>
      <p>There’s a point in the ceremony when I like to step way back. You can see the whole wedding party, the stretch of shore you picked and the way your friends were looking at you.</p></div>
      <div class="coast">{photo(9,100)}</div>{spread([11,10],'shore-pair')}</section>"""
    sunset=f"""<section id="outside" class="folio-wrap outside">
      {spread([12,13,14])}
      <div class="doorway pause"><div><h2>Just the two of you.</h2>
      <p>Somewhere between the ceremony and dinner, let’s sneak outside for a few portraits. I’ll give you a little direction when it helps and leave you alone when it doesn’t.</p></div>{photo(15,36)}</div>
      {spread([17,16],'barn')}{spread([18,19,20,21],'sunset')}</section>"""
    party=f"""<section class="night" id="party"><div class="folio-wrap">
      <div class="night-intro">{photo(23,35)}<div><h2>See you on the dance floor.</h2>
      <p>Play some ’80s pop or early 2000s pop punk and I’m right there with you.</p></div></div>
      {spread([22,26],'details-pair')}{spread([24,25])}</div>
      <div class="dance-wide">{photo(27,100)}</div>
      <div class="night-end folio-wrap">{reviews['weddings']}{photo(28,40)}</div></section>"""
    bio=f"""<section class="meet folio-wrap"><a href="{base}/about/" aria-label="More about Garrick">{photo(29,30)}</a>
      <div><h2>Hi, I’m Garrick.</h2><p>I got my start photographing people for weekly papers in southern Maine. Weddings give me another excuse to keep an eye on the whole room, especially when everyone else is looking at the two of you.</p>
      {link('/about/','A little more about me')}</div></section>"""
    assert used==set(range(1,30))
    return hero+guide+'<div class="daybook" data-album>'+morning+vows+sunset+party+'</div>'+bio+faqhtml()+'</div>'

chapters={
 'commercial':[(0,'outdoors','Outdoors'),(1,'brands','Brand stories'),(3,'teams','Teams'),(5,'product','Products')],
 'portraits':[(0,'families','Families'),(1,'individuals','Individuals'),(2,'headshots','Headshots')],
 'events':[(0,'concerts','Concerts'),(1,'galas','Galas'),(2,'meetings','Conferences'),(4,'community','Community')],
 'editorial':[(0,'newsroom','Newsroom'),(1,'people','Portraits'),(2,'new-york','New York'),(3,'maine','Maine')],
 'outdoor-lifestyle':[(0,'amc','AMC'),(1,'trails','Trails'),(2,'contests','Awards'),(3,'winter','Winter')]}
def service(p,s):
    if p=='commercial':
        s=s.replace('I spent three assignments on the trails and water in Kokadjo and Freeport. AMC used the photographs in its marketing, brand guidelines and 150th anniversary magazine.','Three assignments in Kokadjo and Freeport, Maine. AMC used the photographs in its marketing, brand guidelines and 150th anniversary magazine.')
        s=s.replace('<h2>Planning a shoot in Maine?</h2>','<h2>Where will the pictures run?</h2>')
    if p=='portraits':
        s=s.replace('A little direction helps. So does having something to do with your hands, even if it’s holding the dog’s leash.','Bring your kids, your partner or the dog. If you’re coming on your own, I promise I’ll tell you what to do with your hands.')
        s=s.replace('The places you keep coming back to.','Where do you feel at home?')
    if p=='events':s=s.replace('Concerts, parades, community gatherings and family celebrations.','From the front row at Killswitch Engage to a company gala in Maine.')
    if p=='editorial':
        s=s.replace('Editorial photographs, including work featured in Down East and TIME.', 'I began at weekly papers in southern Maine. My photographs have since appeared in TIME, Northern Woodlands and Down East.')
        s=s.replace('I freelanced for The Maine Monitor from 2021 to 2025. My photographs have also appeared in TIME, Northern Woodlands and Down East.','I freelanced for The Maine Monitor from 2021 to 2025. Here are a few of the people behind the bylines.')
    if p in ['editorial','events']:
        s=s.replace('</h1><p class="lead-line">','</h1><p class="lead-line">')
        s=s.replace('</p></div></section>', '</p>'+link('#inquiry','Send an assignment' if p=='editorial' else 'Ask about an event','button')+'</div></section>',1)
    starts=list(re.finditer(r'<section class="(?:film |field-band )[^"]*"[^>]*>',s))
    links=[]
    for i,anchor,label in reversed(chapters[p]):
        match=starts[i]
        if ' id="' not in match[0]:s=s[:match.end()-1]+f' id="{anchor}"'+s[match.end()-1:]
        links.insert(0,(anchor,label))
    i=starts[0].start()
    s=s[:i]+jumps(links)+s[i:]
    if p in reviews:s+=reviews[p]
    return s
def homepage(s):
    s=s.replace('Outdoor assignments, commercial work and weddings across New England.','I photograph people outside, at work and on their wedding day.')
    s=s.replace('Three trips with the Appalachian Mountain Club','On assignment with the Appalachian Mountain Club')
    s=s.replace('Twice they put me up in my own cabin. I brought my camera along for the hikes, bike rides and paddles.','The Appalachian Mountain Club has hired me three times. Twice they put me up in my own cabin.')
    s=s.replace('The two of you, the people who got you here and whoever gets the party going.','From the first look to the last song. If the DJ plays early 2000s pop punk, I’ll be out there with you.')
    s=s.replace('On the job.','Commercial &amp; branding')
    s=s.replace('for free weekly papers','for local weekly papers')
    s=re.sub(r'<figure class="gh-review wrap">.*?</figure>',reviews['home'],s,flags=re.S)
    return s
def portfolio(s):
    s=s.replace('Outdoor lifestyle</h2>','Outdoor adventure</h2>').replace('Commercial</h2>','Commercial &amp; branding</h2>')
    s=s.replace('Events and concerts</h2>','Events</h2>').replace('Acting and modeling</h2>','Talent work</h2>')
    s=s.replace('From the front row to the back of the room.','Galas, conferences and gatherings across Maine.')
    s=s.replace('Explore events and concerts','Explore events')
    event=openpage('events')
    musician=next(pic for pic in re.findall(frame,event,re.S) if 'ghp172-' in pic)
    tile='<section class="work-entry"><div><h2>Concerts</h2><p>Periphery, Mastodon, Coheed and Cambria and more.</p>'+link('/events/#concerts','Explore concerts','text-link')+'</div>'+link('/events/#concerts',musician,'frame-link')+'</section>'
    s=s.replace('<section class="work-entry"><div><h2>Video',tile+'<section class="work-entry"><div><h2>Video')
    s=s.replace('>Film</a>', ' >Film</a>').replace('>Acting</a>','>Talent</a>')
    s=s.replace('</nav><div class="work-index">',link('/events/#concerts','Concerts','field-link')+'</nav><div class="work-index">')
    return s
def contact(p,s):
    s=re.sub(r'<label>Phone \(optional\).*?</label>', '',s)
    s=s.replace('<label>Type of work<select','<label class="span-all">Type of work<select')
    if p=='contact':
        s=s.replace('Write to Garrick','What are you planning?').replace('Tell me where you’ll be, when you’ll be there and what you’d like photographed.','A few lines about the people, place and timing are enough. I’m based in Maine and travel for work.')
        s=s.replace('</h1></header>','</h1><div class="type-links">'+link('#inquiry','Wedding','guide-request')+link('#inquiry','Commercial','project-request')+link('#inquiry','Something else','other-request')+'</div></header>')
    if p=='weddings':
        s=s.replace('A rough date and a town are plenty for now. I’ll reply with availability and pricing.','A date and a town are plenty for now. I’ll check availability and send pricing. Still deciding? You can just request the guide.')
        s=s.replace('<label class="span-all">A little about the day','<label class="span-all guide-choice"><input type="checkbox" name="Wedding guide" value="Requested">Send me the wedding guide</label><label class="span-all">A little about the day')
    s=s.replace('<p class="inquiry-direct">','<p class="reply-time">I usually reply within 24 hours.</p><p class="inquiry-direct">')
    return s
if not public or (root/'field/field.js').exists():
    draft=root/'field/field.js'
    draft.write_text(draft.read_text().replace("const body=['Hi Garrick,','',","const body=['Hi Garrick,','',...(fields.has('Wedding guide') && !String(fields.get('message')).includes('Please send me your wedding guide') ? ['Please send me your wedding guide.',''] : []),"))
def openpage(p):
    return (root/p/'index.html').read_text().replace(old+'/',base+'/') if public else (root/p/'index.html').read_text()
def update(s,p):
    match=re.search(mainpat,s,re.S)
    if not match:return s
    a,divider,b=match[2].partition('<section class="inquiry')
    if p=='weddings':a=wedding(a)
    elif p in chapters:a=service(p,a)
    elif p=='home':a=homepage(a)
    elif p=='portfolio':a=portfolio(a)
    elif p in reviews:a+=reviews[p]
    if p=='video':a=a.replace('Commercial video and work on film sets. Below is a Venture Solar spot I shot with Anchour.','I handled video and lighting on this Venture Solar spot with Anchour. The campaign won gold at the 2025 MADE Broderson Awards.')
    if p=='about':a=a.replace('My first photography job was with free weekly papers in southern Maine.','I got my first photography job in 2017, shooting for weekly papers in southern Maine.')
    if p=='shop':
        a=a.replace('Some of my favorite days in Maine and the White Mountains, ready for a spot on your wall.','Maine coastlines, mountain trails and a few of the places I’ve stopped along the way.')
    if 'id="print-shop"' in a:
        a=a.replace('<a class="s-cart"', '<button class="saved-open" hidden type="button">Saved prints</button><a class="s-cart"',1)
        if p.startswith('product/'):
            a=a.replace('<form class="s-buy"','<button type="button" class="save-print" hidden>Save this print</button><form class="s-buy"',1)
    content=contact(p,a+divider+b)
    assert len(re.findall(frame,content,re.S))>=len(re.findall(frame,match[2],re.S)),p
    s=s[:match.start(2)]+content+s[match.end(2):]
    s=s.replace('</head>',f'<link rel="stylesheet" href="{base}/folio.css?v={version}"><script src="{base}/folio.js?v={version}" defer></script></head>')
    if p=='weddings':
        def revise(obj):
            if isinstance(obj,dict):
                if obj.get('@type')=='FAQPage':
                    obj['mainEntity']=[{'@type':'Question','name':q,'acceptedAnswer':{'@type':'Answer','text':a}} for q,a in faq]
                for v in obj.values():revise(v)
            elif isinstance(obj,list):
                for v in obj:revise(v)
        def schema(m):
            data=json.loads(m[2]);revise(data)
            return m[1]+json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')+'</script>'
        s=re.sub(r'(<script type="application/ld\+json"[^>]*>)(.*?)</script>',schema,s,flags=re.S)
        s=s.replace("Wedding photography in Maine and beyond, with Garrick Hoffman's friendly approach and a portfolio of the people, places and moments that make each day its own.",'Explore weddings in Maine, ask about elopements in Vermont or the White Mountains, and request Garrick Hoffman’s wedding guide.')
        s=s.replace('Wedding photography in Maine and beyond, with Garrick Hoffman&#39;s friendly approach and a portfolio of the people, places and moments that make each day its own.','Explore weddings in Maine, ask about elopements in Vermont or the White Mountains, and request Garrick Hoffman’s wedding guide.')
    return s
for file in root.rglob('*.html'):
    p=file.parent.relative_to(root).as_posix()
    if p=='.':p='home' if file.name=='index.html' else '404'
    s=file.read_text()
    if public:s=s.replace(old+'/',base+'/')
    file.write_text(update(s,p))
