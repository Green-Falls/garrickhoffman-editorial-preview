"""Compose the 6.4 static edition from Astro's rendered pages and store."""
from pathlib import Path
import html, re, sys, shutil, json
from PIL import Image, ImageOps

here=Path(__file__).parent
public=len(sys.argv)>1
root=Path('dist/6.4' if public else 'dist')
base='/garrickhoffman-editorial-preview/6.4' if public else ''
if public:
    shutil.copytree('dist/6.3',root,dirs_exist_ok=True)
asset=root/'field'
asset.mkdir(exist_ok=True)
for file in ['field.css','field.js']:
    shutil.copyfile(here/file,asset/file)
pages={f.relative_to(root).as_posix().removesuffix('index.html').rstrip('/'):f for f in root.rglob('index.html')}
docs={p:f.read_text().replace('/garrickhoffman-editorial-preview/6.3/',base+'/') for p,f in pages.items()}
frames={}
frame=r'<div class="frame(?: [^"]*)?"[^>]*>\s*<picture>.*?</picture>\s*</div>'
for s in docs.values():
    for match in re.findall(frame,s,re.S):
        name=re.search(r'/_astro/([^./]+)\.',match)
        if name:
            frames.setdefault(name[1],match)
new={
  "deb-headshot": "A laughing woman crouches with a book open in one hand.",
  "sarah-headshot": "Two readers seated back to back with their books.",
  "jordyn": "A young woman in front of Portland Head Light.",
  "pennells": "Parents lift a baby into the late afternoon light.",
  "engagement-tree": "An engaged couple under a tree in full sun.",
  "woodard-curran": "A group gathers around open books at Woodard & Curran.",
  "idexx": "Studio headshot of a man in glasses and a blue jacket for IDEXX.",
  "isaiah": "A young man seated beside a stone wall.",
  "emily-drago": "A woman looks back among yellow wildflowers.",
  "norridgewock": "A firefighter beside a red truck in Norridgewock.",
  "katahdin-campfire": "A campfire beneath the stars at Katahdin.",
  "ice-fishing": "A person in a fur hat and mirrored goggles at Shawnee Peak.",
  "allie-engagement": "Two cocktails on a table in warm light.",
  "addie-engagement": "Boots and a floral hem in the bright sun."
}
for name,alt in new.items():
    file=next(Path('dist/_astro').glob(name+'.*.jpg')) if public else Path('src/assets/photos',name+'.jpg')
    with Image.open(file) as raw:
        img=ImageOps.exif_transpose(raw).convert('RGB')
        w,h=img.size
        options=[]
        for width in sorted({min(w,v) for v in [480,880,1440]}):
            key=f'{name}-{width}.webp'
            img.resize((width,round(width*h/w)),Image.Resampling.LANCZOS).save(asset/key,quality=84)
            options.append(f'{base}/field/{key} {width}w')
        frames[name]=f'<div class="frame" style="--photo-ratio:{w}/{h}"><picture><img src="{options[-1].split()[0]}" srcset="{", ".join(options)}" sizes="48vw" alt="{html.escape(alt)}" width="{w}" height="{h}" loading="lazy" decoding="async"></picture></div>'

def photo(name,size='48vw',hero=False):
    s=frames[name].replace(' frame-hero','')
    s=re.sub(r' sizes="[^"]*"',lambda m:' sizes="(max-width: 740px) 94vw, '+size+'"',s)
    if hero:
        s=s.replace('class="frame','class="frame frame-hero',1)
        s=re.sub(r' sizes="[^"]*"', ' sizes="100vw"',s)
    return re.sub(r' fetchpriority="[^"]*"','',s).replace('loading="eager"','loading="lazy"')
def link(path,label,button=False):
    u=path if path.startswith('#') else base+'/'+path+'/'
    return f'<a class="{"button" if button else "field-link"}" href="{u}">{label}</a>'
def textblock(title,copy,cta=''):
    return f'<div class="field-text"><h2>{title}</h2><p>{copy}</p>{cta}</div>'
def pair(a,b,style=''):
    return f'<div class="field-row {style}">{a}{b}</div>'
def band(content,tone=''):
    return f'<section class="field-band {tone}" data-album><div class="field-shell">{content}</div></section>'
def strip(*names):
    return '<div class="field-strip">'+''.join(photo(n,'32vw') for n in names)+'</div>'
def chapter(title,copy,links):
    return band(textblock(title,copy,''.join(link(*v) for v in links)),'field-note')
def replace_frame(s,name,replacement):
    return re.sub(frame,lambda m:replacement if '/'+name+'.' in m[0] else m[0],s,flags=re.S)
def splitmain(s):
    return re.search(r'<main\b[^>]*>(.*?)</main>',s,re.S)[1]
def beforeform(s):
    return splitmain(s).split('<section class="inquiry')[0]
def lead(s):
    return re.search(r'<section class="hero-stage.*?</section>',s,re.S)[0]
def grid(names):
    return '<div class="field-pair">'+''.join(photo(n) for n in names)+'</div>'
def home(s):
    opening=lead(s).replace('Outdoor adventures, weddings and portraits in New England.','Outdoor assignments, commercial work and weddings across New England.')
    opening=opening.replace('Explore my work','View portfolio').replace('</a></div></section>','</a>'+link('contact','Get in touch')+'</div></section>')
    logos=re.search(r'<section class="names .*?</section>',s,re.S)[0]
    amc=s[s.index('<section class="gh-spread gh-outdoor'):s.index('<section class="gh-spread gh-wedding')]
    amc=amc.replace('Outdoor adventure</h2>','Three trips with the Appalachian Mountain Club</h2>').replace('The Appalachian Mountain Club has hired me three times. Twice they put me up in my own cabin.','Twice they put me up in my own cabin. I brought my camera along for the hikes, bike rides and paddles.').replace('The AMC story','Read the assignment')
    amc=replace_frame(amc,'fallfest-cyclist',photo('fallfest-hikers','60vw'))
    wed=s[s.index('<section class="gh-spread gh-wedding'):s.index('<section class="gh-spread" aria-labelledby="portraits-heading')]
    wed=replace_frame(wed,'christina-wedding',photo('addie-engagement','30vw'))
    wed=wed.replace('I’ll help you through the portraits. Once the music comes on, you’ll find me right in the middle of the dance floor.','The two of you, the people who got you here and whoever gets the party going.')
    brand=band(pair(textblock('On the job.','A firehouse in Norridgewock. A team at the Roux Institute. One of the perks of my job is getting to see where other people do theirs.',link('commercial','Commercial photography')),photo('norridgewock','58vw'),'field-wide'))
    people=band(pair(photo('coastal-portrait','40vw'),textblock('Portraits','At the shore, in your workshop or out with the dog. Let’s go somewhere you feel like yourself.',link('portraits','Plan a portrait session')),'field-narrow gh-portrait'),'field-paper')
    bio=s[s.index('<section class="gh-spread gh-about'):]

    more='<nav class="field-index" aria-label="More work">'+''.join(link(k,v) for k,v in [('editorial','Editorial'),('events','Events'),('video','Film'),('acting','Acting'),('shop','Prints')])+'</nav>'
    return opening+logos+amc+wed+brand+people+bio+more

def portraits(s):
    intro=s[s.index('<section class="gh-spread'):s.index('<div class="pair"')]
    intro=replace_frame(intro,'portland-head',photo('emily-drago'))
    intro=intro.replace('Bring your family, your partner or your dog. We can make a good picture without asking everybody to sit still.','A little direction helps. So does having something to do with your hands, even if it’s holding the dog’s leash.')
    family=band(pair(textblock('Bring the whole family.','Tell me where you take the kids on a Saturday morning. If they’d rather run than sit for a picture, we’ll go with them.'),photo('pennells','40vw'),'field-narrow')+grid(['ben-maternity','maddie-mae']),'field-olive')
    solo=band(pair(photo('jordyn'),textblock('The places you keep coming back to.','You probably have a photo of that lighthouse on your phone. When was the last time you were in it? For a senior portrait or a session on your own, bring me somewhere that means something to you.'))+grid(['isaiah','portland-head']))
    work=band(pair(textblock('A headshot with a little company.','I like a good headshot. I also like what happens when the person sitting next to you makes you laugh.',link('commercial','Photographs for your team')),photo('sarah-headshot'))+grid(['deb-headshot','idexx']),'field-paper')
    return intro+family+solo+work

def commercial(s):
    start=lead(s)+s[s.index('<div class="wrap"><ul class="logo-row'):s.index('<div class="feature">')]
    first=band(pair(photo('timberhp'),textblock('A day on the floor.','I want to see the work as it happens. Show me the tool everyone reaches for, the room where the day begins and the person who knows the place best.',link('maine-commercial-photographer','Planning a shoot in Maine')),'field-narrow')+photo('woodard-curran','90vw'))
    second=band(pair(textblock('Smith &amp; Wilkinson','A portrait at the table and a conversation on the way down the hall. I like having both when I’m introducing a team.'),photo('smith-wilkinson'))+photo('commercial-hallway','90vw'),'field-lake')
    third=band(pair(photo('commercial-lifespace'),textblock('People in their element.','A walk through a Lifespace community calls for a different pace from a group portrait at the Roux Institute. Where the pictures will run matters, too. A website banner and a staff profile need different compositions.'))+photo('roux','90vw'))
    return start.replace('sizes="100vw"','sizes="max(100vw, 133svh)"')+first+second+third+chapter('Taking the work outside?','Two photographs from my FallFest assignment for the Appalachian Mountain Club appeared in the September 2024 issue of Down East.',[('work/appalachian-mountain-club','The AMC assignment'),('work/down-east','Read the story')])+s[s.index('<section class="chapter" aria-labelledby="faq-heading">'):]

def outdoor(s):
    hero=replace_frame(lead(s),'franc-ridge-081',photo('fallfest-kayak','100vw',True))
    return hero+band(pair(textblock('Kokadjo to Freeport','I’ve photographed Appalachian Mountain Club members on the trails and gravel roads around Medawisla Lodge and down on the coast at Wolfe’s Neck.',link('work/appalachian-mountain-club','See the three assignments')),photo('vast-bike'))+photo('fallfest-hikers','90vw'))+band(pair(photo('surfer'),textblock('A surfer, an ice fisherman and an island.','Three of my photographs placed in Appalachian Mountain Club contests. The first was an ice fisherman at Shawnee Peak in 2021. Coastal Mood took first in its category in 2022 and The Surfer of Hurricane Lee took second in 2023.'))+grid(['ice-fishing','coastal-mood']),'field-lake')+chapter('Maine to the White Mountains','I’m based in Maine and work on both sides of the New Hampshire line. Tell me where the crew is meeting and how you plan to use the photographs.',[('maine-outdoor-photographer','Maine assignments'),('new-hampshire-outdoor-photography','White Mountains')])

guides={
 'maine-wedding-photographer':('Planning a wedding in Maine','How to plan family portraits, make room for the weather and keep the day moving.','Who needs to be in the same picture?','When relatives are coming from all over, it might be years before everyone is in one place again. Make a short list of the groups you want together and pick someone who knows both sides of the family to help find them.','What if it rains?','Take a look around the venue for a porch or a room with window light. Tell me about the indoor plan as well as the outdoor one. It helps me picture where we can make portraits without keeping everyone waiting.','weddings','See wedding photographs','engagement-tree','allie-engagement'),
 'maine-commercial-photographer':('Planning a commercial shoot in Maine','From the Smith &amp; Wilkinson offices to an iBec gathering under the trees, the location is part of the brief.','Where will the images appear?','A horizontal homepage image needs room for a headline. A staff directory needs consistent portraits. Send a sample layout or a few screenshots so we can plan for the crops you actually need.','What should go in the brief?','Include the location, who will be there, access restrictions, timing and where you’ll publish the photographs. If an agency or partner will use them too, include that in the conversation about licensing.','commercial','View commercial work','commercial-hallway','ibec-camp'),
 'maine-outdoor-photographer':('Outdoor assignments in Maine','I photograph people hiking, biking and paddling for outdoor organizations and tourism teams.','Kokadjo or the coast?','At Medawisla Lodge in Kokadjo, I photographed FallFest on the water and in the woods. At Wolfe’s Neck in Freeport the story moved to the coast. Two of the FallFest pictures made it into Down East.','What makes a useful route plan?','Send the trailhead or boat launch, the distance and the activities you want covered. I’m especially interested in where we’ll meet the people whose day I’m photographing.','work/appalachian-mountain-club','See the assignments','maiden-cliff','wolfes-neck'),
 'new-hampshire-outdoor-photography':('White Mountains photography','I travel from Maine for photography assignments in New Hampshire’s White Mountains.','A winter day on the ridge','On a snow-covered ridge, a pair of skis or a bright jacket gives you a sense of the scale. For a mountain shoot I’d like to know as much about the people going up as the view at the top.','What if the summit is in the clouds?','Let’s talk about a lower route and which images you need most. A story about a day in the mountains can begin at the trailhead and carry on below the trees.','outdoor-lifestyle','Explore outdoor photography','white-mountains-winter','pierce-eisenhower')}
def guide(p):
    h,sub,a,b,c,d,path,label,one,two=guides[p]
    return '<header class="field-heading"><h1>'+h+'</h1><p>'+sub+'</p></header>'+band(pair(photo(one),textblock(a,b)),'field-paper')+band(pair(textblock(c,d,link(path,label)),photo(two)))

def revise(p,s):
    if p in guides:return guide(p)
    if p=='':return home(s)
    if p=='portraits':return portraits(s)
    if p=='commercial':return commercial(s)
    if p=='outdoor-lifestyle':return outdoor(s)
    if p=='contact':return '<header class="field-heading contact-start"><h1>Get in touch</h1><a href="tel:+12079396304">(207) 939-6304</a></header>'
    if p=='weddings':
        s=s.replace('<div class="wedding-questions',chapter('Before you pick a photographer','Ask to see a full wedding. Look for the moments between portraits, how the room looks after dark and the faces of the people in the back row. When you write, tell me what you’d love to see and ask for my wedding guide.',[('maine-wedding-photographer','Planning a wedding in Maine'),('#inquiry','Ask for the guide')])+'<div class="wedding-questions')
        return s.replace('I take my work seriously, even if I don’t take myself too seriously. I’ve been a professional photographer since 2017, and I’m fully insured.','I got my start photographing people for weekly papers in southern Maine. Weddings give me another excuse to keep an eye on the whole room, especially when everyone else is looking at the two of you. I’ve worked professionally since 2017 and I’m fully insured.')
    if p=='portfolio':
        s=replace_frame(s,'franc-ridge-131',photo('katahdin-campfire'))
        s=s.replace('Outdoor lifestyle, weddings and commercial photographs. Choose a gallery to see more of the work.','From a cabin in Kokadjo to the middle of a wedding dance floor.')
        s=replace_frame(s,'fallfest-dock',photo('amc-cabin'))
        s=replace_frame(s,'concert-kse',photo('pride-parade'))
        s=replace_frame(s,'wedding-beach',photo('wedding-garden-michaela-ian') if 'wedding-garden-michaela-ian' in frames else photo('wedding-evening-michaela-ian'))
        return s.replace('<div class="work-index">','<nav class="field-index" aria-label="Browse work">'+''.join(link(a,b) for a,b in [('outdoor-lifestyle','Outdoor'),('commercial','Commercial'),('weddings','Weddings'),('portraits','Portraits'),('events','Events'),('editorial','Editorial'),('video','Film'),('acting','Acting')])+'</nav><div class="work-index">')
    if p=='about':
        s=s.replace('I’m a Maine photographer, filmmaker, actor and model. I’m also an outdoorsman, which has a lot to do with the work I’m drawn to.','My first photography job was with free weekly papers in southern Maine. I went from newspaper assignments to two years at Gritty McDuff’s. These days my camera spends a fair amount of time in a hiking pack.')
        return s+chapter('On either side of the camera','I’ve worked on lighting and video with Anchour, photographed cast and crew between takes and stepped into the frame myself.',[('work/kings-and-queens','Behind the scenes'),('acting','Acting and modeling')])
    if p=='journal':
        return s.replace('<ol class="journal-list',chapter('Notes from the field','Where to meet for family pictures, what to send with a production brief and how to plan a day outside.',[('maine-wedding-photographer','Wedding planning'),('maine-commercial-photographer','Commercial briefs'),('new-hampshire-outdoor-photography','Winter in the Whites')])+'<ol class="journal-list')
    if p=='work/appalachian-mountain-club':
        return re.sub('<p class="between">The Appalachian Mountain Club hired me.*?</p><p class="between">.*?</p>','<p class="between">Three assignments. Two stays in my own cabin. In Kokadjo I followed members from the gravel roads to the water. The third trip brought me south to Wolfe’s Neck in Freeport.</p>',s)
    if p=='events':return s+chapter('What’s happening offstage?','Tell me who’s performing, when the doors open and where I can move during the show. If the crowd is part of the story, I want to know that too.',[('#inquiry','Send the schedule')])
    if p=='editorial':return s+chapter('From assignment to print','My first photography job was for weekly papers in southern Maine. In September 2024, two photographs from a FallFest assignment appeared in Down East.',[('work/down-east','Inside the feature'),('#inquiry','Send an assignment')])
    if p=='video':return s+chapter('Between takes','There’s another story happening just outside the frame. Here’s what I photographed on the set of Kings &amp; Queens.',[('work/kings-and-queens','See the set photographs')])
    if p=='acting':return s+chapter('Have a part in mind?','Include the role, production dates and where you’re filming. Let me know if you’d like current materials.',[('#inquiry','Ask about availability')])
    return s

stories=dict(line.split('|',1) for line in (here/'prints.txt').read_text().splitlines() if line)
def plain(s):
    return html.unescape(re.sub('<[^>]+>','',s)).strip()
cards=re.findall(r'<a class="s-card".*?</a>',docs['shop/products'],re.S)
def store(p,s):
    if p=='shop':
        choices=[next(c for c in cards if '/product/'+slug+'/' in c) for slug in ['the-ridge-framed-print-vertical','golden-hour-at-cape-porpoise-framed-print','enchanted-on-the-androscoggin-canvas-print','a-cows-life-canvas-print']]
        s=re.sub(r'(<div class="s-grid s-feature">).*?</div>',lambda m:m[1]+''.join(choices)+'</div>',s,flags=re.S)
        s=s.replace('Recently added','Four views of New England')
    if p.startswith('product/') and 'PERFECT complement' in s:
        title=plain(re.search(r'<h1[^>]*>(.*?)</h1>',s,re.S)[1]).split(' (')[0]
        if title in stories:
            desc=stories[title]
            s=re.sub(r'(<div class="s-description"><p>).*?</p>',lambda m:m[1]+html.escape(desc)+'</p>',s,count=1,flags=re.S)
            s=re.sub(r'"description":"(?:[^"\\]|\\.)*PERFECT complement(?:[^"\\]|\\.)*"',lambda m:'"description":'+json.dumps(desc,ensure_ascii=False),s)
            s=re.sub(r'(<meta [^>]*description" content=")[^"]*PERFECT complement[^"]*"',lambda m:m[1]+html.escape(desc)+'"',s)
    s=re.sub('<li>[^<]*PERFECT complement[^<]*</li>','<li>From Hamlin Ridge in autumn, looking toward Pamola Peak, Knife Edge and Baxter Peak.</li>',s)
    def formatcard(m):
        kind=m[1]
        title=re.sub(r' \((?:Canvas Print|Framed Print|Framed Poster)\)$','',m[3],flags=re.I)
        return m[0].replace('<h3>'+m[3]+'</h3><small>','<h3>'+title+'</h3><small>'+kind+' · ')
    return re.sub(r'<a class="s-card" data-format="([^"]+)"([^>]*>.*?)<h3>(.*?)</h3><small>',formatcard,s,flags=re.S)

intent={
'':('What are you planning?','A day on the trail, a wedding or something else entirely? A few lines will do.'),
'contact':('Write to Garrick','Tell me where you’ll be, when you’ll be there and what you’d like photographed.'),
'weddings':('Tell me about your wedding','A rough date and a town are plenty for now. I’ll reply with availability and pricing.'),
'commercial':('Send me your brief','Where will the pictures run? Include your shoot dates, location and the people involved.'),
'portraits':('Let’s pick a place','Who’s coming along? Include your town and a couple of dates that work for you.'),
'outdoor-lifestyle':('Where are we headed?','A trail name, approximate dates and a note about the assignment will help me plan.'),
'events':('Send the lineup','Include the venue, set times and any restrictions on photography.'),
'acting':('Casting inquiry','Send the role, location and production dates.'),
'editorial':('What’s the story?','Include the publication, deadline and where the assignment takes place.'),
'video':('Tell me about your film','Include the shoot location, dates and the role you need filled.')}
def inquiry(p,s):
    if 'data-inquiry' not in s:return s
    s=s.replace('<p class="kicker">Get in touch</p>','')
    s=re.sub(r'<p class="next">[^<]*</p>','',s)
    if p in intent:
        title,lede=intent[p]
        s=re.sub(r'<h2 id="inquiry-title">.*?</h2><p class="lede">.*?</p>',f'<h2 id="inquiry-title">{title}</h2><p class="lede">{lede}</p>',s)
    if p=='':
        s=s.replace('value="Outdoor lifestyle" selected','value="Outdoor lifestyle"').replace('value="Something else">','value="Something else" selected>')
    s=s.replace('What do you have in mind?<select','Type of work<select')
    if 'data-delivery="unavailable"' in s:
        s=s.replace('data-delivery="unavailable"','data-delivery="draft"').replace('Please use the email address above until online inquiries are connected.','Email me directly at the address above.')
        s=s.replace('<noscript><p class="form-note">','<noscript><style>.form[data-delivery=draft]{display:none}</style><p class="form-note">')
        s=re.sub(r'<p class="form-note" id="form-note">.*?</p>', '<p class="form-note" id="form-note">Review and send in your email app, or copy your note and email me directly.</p>',s)
        s=re.sub(r'<button type="submit" disabled>.*?</button>', '<div class="draft-actions span-all" hidden><button type="submit">Open email draft</button><button type="button" data-copy-note>Copy note</button></div><textarea class="span-all" hidden readonly data-note aria-label="Your email draft"></textarea>',s)
    return s

metadata={
'portraits':('Maine portraits, families and headshots','Family portraits, senior pictures and professional headshots in Maine. Explore Garrick Hoffman’s portrait work and ask about a session.'),
'maine-wedding-photographer':('Planning wedding photos in Maine','A Maine photographer’s advice on making time for family photographs, planning for rain and choosing a wedding photographer.'),
'maine-commercial-photographer':('Planning a commercial photo shoot in Maine','Prepare a photography brief with locations, schedules, image formats and usage needs for a Maine brand or team.'),
'maine-outdoor-photographer':('Planning an outdoor assignment in Maine','See how Garrick Hoffman photographed the Appalachian Mountain Club in Kokadjo and Freeport, and what to include in a route plan.'),
'new-hampshire-outdoor-photography':('White Mountains photography in New Hampshire','Plan a winter photo assignment in the White Mountains with Garrick Hoffman. Discuss trailheads, alternate routes and the photographs your team needs.'),
'journal':('Field notes and photography guides','Read Garrick Hoffman’s notes on planning a wedding, briefing a photographer and working in the White Mountains, alongside stories from published assignments.')}
def metadata_for_page(p,s):
    title,desc=metadata.get(p,(None,None))
    if p.startswith('product/'):
        product=re.search(r'<div class="s-description"><p>(.*?)</p>',s,re.S)
        if product and plain(product[1]) in stories.values():
            desc=plain(product[1])
    if desc:
        s=re.sub(r'(<meta (?:property|name)="(?:og:|twitter:)?description" content=")[^"]*"',lambda m:m[1]+html.escape(desc)+'"',s)
    if title:
        s=s.replace(re.search('<title>(.*?)</title>',s)[1],title+' | Garrick Hoffman')
    if p.startswith(('product/','product-category/')):return s
    site='https://www.garrickhoffman.com'
    photos=[]
    for match in re.findall(frame,splitmain(s),re.S):
        image=re.search('<img [^>]*>',match)
        if not image:continue
        attrs=dict(re.findall(r'([a-z-]+)="([^"]*)"',image[0]))
        url=attrs.get('data-fullres',attrs.get('src','')).replace(base+'/', '/',1) if public else attrs.get('data-fullres',attrs.get('src',''))
        url=url.removeprefix('/garrickhoffman-editorial-preview')
        if not url.startswith('/') or not attrs.get('alt'):continue
        photos.append({'@type':'ImageObject','contentUrl':site+url,'description':html.unescape(attrs['alt']),'creator':{'@id':site+'/#garrick'}})
    def update(obj):
        if isinstance(obj,list):
            for v in obj:update(v)
        if not isinstance(obj,dict):return
        if obj.get('@type')=='ImageGallery' and photos:obj['image']=photos
        if obj.get('@type')=='Service' and desc:obj['description']=desc
        if p=='shop' and obj.get('@type')=='ItemList':
            items=re.findall('<a class="s-card"[^>]+href="[^"]*/product/([^/]+)/".*?<h3>(.*?)</h3>',splitmain(s),re.S)
            obj['itemListElement']=[{'@type':'ListItem','position':idx,'url':site+'/product/'+slug+'/','name':plain(name)} for idx,(slug,name) in enumerate(items,1)]
        for v in obj.values():update(v)
    def schema(m):
        obj=json.loads(m[2])
        update(obj)
        return m[1]+json.dumps(obj,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')+'</script>'
    return re.sub(r'(<script type="application/ld\+json"[^>]*>)(.*?)</script>',schema,s,flags=re.S)


def nav(m):
    links=re.findall(r'<li\b.*?</li>',m[0],re.S)
    if len(links)!=9:return m[0]
    return m[0].split('<li')[0]+''.join(links[i] for i in (0,1,2,3,4,6,8)).replace('>Portfolio<','>All work<')+'</ul></nav>'

if (root/'404.html').exists():
    pages['404']=root/'404.html'
    docs['404']=pages['404'].read_text().replace('/garrickhoffman-editorial-preview/6.3/',base+'/')
for p,file in pages.items():
    s=docs[p]
    if '<main' not in s:
        file.write_text(s)
        continue
    if 'id="print-shop"' in s:
        s=store(p,s)
    else:
        old=beforeform(s)
        if old:
            s=s.replace(old,revise(p,old),1)
        s=inquiry(p,s)
    s=re.sub(r'<nav id="site-nav".*?</ul></nav>',nav,s,flags=re.S)
    s=s.replace('<nav aria-label="Footer">','<nav aria-label="Footer">'+link('faq','FAQ')+link('acting','Acting')+link('portraits','Portraits'))
    s=s.replace('</head>',f'<link rel="stylesheet" href="{base}/field/field.css?v=64c"><script defer src="{base}/field/field.js?v=64c"></script></head>')
    s=s.replace('<main id="main">',f'<main id="main" data-page="{p or "home"}">')
    def eager(m):
        img=m[0].replace('loading="lazy"','loading="eager"')
        return re.sub(r' fetchpriority="[^"]*"','',img).replace('<img ','<img fetchpriority="high" ',1)
    if p in ['','portraits','commercial','outdoor-lifestyle',*guides]:
        first=re.search(r'<img [^>]+>',splitmain(s))
        if first:s=s.replace(first[0],eager(first),1)
    file.write_text(metadata_for_page(p,s))
print('Edited',len(pages),'routes and prepared',len(new),'photographs')

# Check the final, rewritten documents as well as the original Astro inputs.
leads={}
links=set()
for key,f in pages.items():
    body=f.read_text()
    if public:assert '/garrickhoffman-editorial-preview/6.3/' not in body, key
    if '<main' not in body:continue
    assert body.count('<h1')==1,key
    if 'data-delivery="draft"' in body:
        assert 'data-copy-note' in body and 'type="submit" disabled' not in body,key
    links.update(re.findall(r'<a [^>]*?href="([^"]+)"',body))
    if key.startswith(('product','shop/','404')):continue
    first=re.search('<img [^>]*?src="([^"]+)"',splitmain(body))
    if not first or '/brand/' in first[1] or '/logos/' in first[1]:continue
    name=re.sub(r'-\d+$','',first[1].split('/')[-1].split('.')[0]) if '/field/' in first[1] else first[1].split('/')[-1].split('.')[0]
    assert name not in leads,(name,key,leads.get(name))
    leads[name]=key
for key in [*guides,'faq']:
    assert base+'/'+key+'/' in links,key
print('6.4 unique openings',len(leads),'regional and FAQ links present')
