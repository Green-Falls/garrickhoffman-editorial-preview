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
new.update({
  "noni": "A girl in a flower crown looking up into the sunlight.",
  "baptism": "A woman holds a child in a white gown inside a church.",
  "franc-ridge-106": "Three hikers stop on the rocks above the trees on Franconia Ridge.",
  "cowboy": "A rider in a cowboy hat on horseback on a city street.",
  "shora": "A woman in black stands behind a table in a dimly lit room.",
  "blue-star": "A Blue Star CPA portrait against a brick wall.",
  "navella": "A smiling woman in a dark blouse against a textured wall.",
  "dac": "A woman wearing glasses photographed against a softly lit background.",
  "perkins": "A young man in a rust-colored jacket looking directly at the camera.",
  "candy": "A glass of beer in front of colorful lights."
})

# Reuse published photographs, with bounded downloads and local responsive variants.
from concurrent.futures import ThreadPoolExecutor
from urllib.request import urlopen
from hashlib import sha256
from io import BytesIO
remote=json.loads((here/'gallery.json').read_text())
cache=Path('.photo-cache')
cache.mkdir(exist_ok=True)
def getphoto(key):
    entry=remote[key]
    dest=cache/(sha256(entry['files'][0].encode()).hexdigest()+'.jpg')
    if dest.is_file():return key,dest
    for path in entry['files']*2:
        try:
            assert re.fullmatch(r'20\d\d/\d\d/[\w.%-]+[.](?:jpe?g|webp)',path,re.I)
            with urlopen('https://www.garrickhoffman.com/wp-content/uploads/'+path,timeout=14) as response:
                data=response.read(14000000)
            with Image.open(BytesIO(data)) as image:
                assert max(image.size)>=700
                image.verify()
            dest.write_bytes(data)
            return key,dest
        except Exception as error:
            last=error
    raise RuntimeError(f'Could not load published image {key}') from last
with ThreadPoolExecutor(max_workers=5) as pool:
    files=dict(pool.map(getphoto,remote))
new.update({name:item['alt'] for name,item in remote.items()})

for name,alt in new.items():
    file=files[name] if name in files else next(Path('dist/_astro').glob(name+'.*.jpg')) if public else Path('src/assets/photos',name+'.jpg')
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
    return opening+logos+amc+wed+people+brand+bio+more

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
    start=start.replace('I photograph your team at work and your products out in the world.','Active lifestyle, people at work and products in use. Based in Maine and available for travel.').replace('sizes="100vw"','sizes="max(100vw, 133svh)"')
    outside=roll('ghp130','ghp115 ghp117','vast-handcycle ghp129',title='Appalachian Mountain Club',intro='I spent three assignments on the trails and water in Kokadjo and Freeport. AMC used the photographs in its marketing, brand guidelines and 150th anniversary magazine.',cta=link('work/appalachian-mountain-club','See the assignment'))
    people=roll('ghp190','smith-wilkinson commercial-hallway','ghp202',title='Smith &amp; Wilkinson',tone='film-dark')
    life=roll('commercial-lifespace lifespace-chicago',title='Lifespace Communities',tone='film-light')
    work=roll('ghp128 timberhp','norridgewock shora',title='People at work',intro='I like to photograph people where they spend their day. A mill floor, a firehouse and a studio call for three very different portraits.')
    products=roll('ghp120 ghp121','ghp132 candy',title='Out in the world',tone='film-olive')
    staff=roll('woodard-curran ghp180',title='Woodard &amp; Curran')
    studio=roll('ghp235 ghp236 ghp237',title='IDEXX',tone='film-light')
    return start+outside+people+life+studio+work+products+staff+chapter('Planning a shoot in Maine?','Send me the location, timing and where the photographs will run. Licensing depends on how you’ll use the work.',[('maine-commercial-photographer','What to include in a brief'),('#inquiry','Discuss a project')])+s[s.index('<section class="chapter" aria-labelledby="faq-heading">'):]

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


# Each row shares a baseline, with individual track widths taken from the photographs.
def roll(*rows, title='',tone='',intro='',cta='',anchor=''):
    sections=[]
    for row in rows:
        names=row.split()
        tracks=[]
        for name in names:
            w,h=map(int,re.search(r'--photo-ratio:\s*(\d+)/(\d+)',frames[name]).groups())
            tracks.append(w/h)
        cols=' '.join(f'{v:.5f}fr' for v in tracks)
        pics=[]
        for name,ratio in zip(names,tracks):
            pic=photo(name)
            wide=round(91*ratio/sum(tracks))
            phone=90 if len(names)==1 or (len(names)==3 and name==names[0]) else 45
            if len(names)==2 and min(tracks)>1.15:
                phone=90
                pic=pic.replace('class="frame','class="frame landscape-pair',1)
            pics.append(re.sub(r' sizes="[^"]+"',f' sizes="(max-width:740px) {phone}vw, (min-width:1520px) {round(wide*14.5)}px, {wide}vw"',pic))
        sections.append(f'<div class="film-row film-{len(names)}" style="--columns:{cols}">'+''.join(pics)+'</div>')
    heading=('<header><h2>'+title+'</h2>'+('<p>'+intro+'</p>' if intro else '')+'</header>') if title else ''
    ident=' id="'+anchor+'"' if anchor else ''
    tag='section' if title else 'div'
    return f'<{tag} class="film {tone}" data-album{ident}><div class="film-inner">'+heading+''.join(sections)+cta+f'</div></{tag}>'

def middle(p,s):
    if p=='video':
        return s+roll('kings-queens-day3 kings-queens-153','wrong-lanes-172 kings-queens-32',title='Between takes',intro='I also photograph cast and crew on set. These are from Wrong Lanes and Kings &amp; Queens.',cta=link('work/kings-and-queens','On set in Portland'),tone='film-dark')
    if p=='about':
        return s+roll('franc-ridge-106','vast-handcycle katahdin-campfire',title='Off the clock',intro='Hiking, biking, camping. A fair number of my assignments involve the very things I’d be doing on a day off.',tone='film-dark')
    if p=='acting':
        return s+roll('kings-queens-153 kings-queens-day3',title='Behind the camera',intro='I also photograph actors and the crews around them. These are set photographs from Kings &amp; Queens.',cta=link('work/kings-and-queens','See the production'),tone='film-dark')
    if p=='portraits':
        return s+roll('perkins navella dac','ghp51 ghp53','shora',title='At work and after hours',tone='film-dark')
    if p=='journal':
        return s.replace('<ol class="journal-list',roll('maiden-cliff amc-cabin pierce-eisenhower',tone='film-light')+'<ol class="journal-list')
    if p=='work/down-east':
        return s+roll('fallfest-hikers','amc-cabin wolfes-neck',title='More from the Appalachian Mountain Club',tone='film-dark',cta=link('work/appalachian-mountain-club','See the assignment'))
    if p.startswith('2025/04/04/'):
        return s+roll('ice-fishing coastal-mood surfer',title='Three years in the field')
    if p.startswith('2025/03/19/'):
        return s+roll('ghp130','fallfest-cyclist fallfest-hikers',cta=link('work/down-east','More from FallFest'))
    if p.startswith('2021/03/24/'):
        return s+roll('kings-queens-day3 kings-queens-32',title='On set in Portland',cta=link('work/kings-and-queens','Kings &amp; Queens'))
    return s

def enrich(p,s):
    if p=='weddings':
        s=s.replace('<div class="wd-row wd-party">',roll('ghp148 ghp8','ghp13 ghp15')+'<div class="wd-row wd-party">')
        s=s.replace('<div class="wd-row wd-three">',roll('ghp26','ghp160','ghp159 ghp161')+'<div class="wd-row wd-three">')
        s=s.replace('<div class="wd-row wd-pair">',roll('ghp153 ghp154','ghp17 ghp18')+'<div class="wd-row wd-pair">')
        s=s.replace('<div class="wd-row wd-music">',roll('ghp20 ghp21','ghp143 ghp144')+'<div class="wd-row wd-music">')
        s=s.replace('Ask to see a full wedding. Look for the moments between portraits, how the room looks after dark and the faces of the people in the back row. When you write, tell me what you’d love to see and ask for my wedding guide.','I’ve photographed weddings at Migis Lodge in Casco and French’s Point in Stockton Springs, and a reception at Bissell Brothers. Getting married inland? I’d love to hear about it. I deliver the full album in six to eight weeks.')
        return s.replace('Before you pick a photographer','From the lake to the coast')
    if p=='portraits':
        s=s.replace('<div class="field-pair">',roll('ghp55 ghp59 ghp57','ghp62 ghp63','ghp249 ghp250','ghp65 ghp67')+'<div class="field-pair">',1)
        return middle(p,s)
    if p=='outdoor-lifestyle':
        return s.replace('<section class="field-band field-lake"',roll('ghp88','franc-ridge-106 franc-ridge-131','ghp115 ghp119','ghp116 ghp117','ghp94 ghp95 ghp96',title='Above the trees and back again',tone='film-light')+'<section class="field-band field-lake"').replace('<section class="field-band field-note"',roll('wolfes-neck ghp76','pierce-eisenhower katahdin-campfire',title='Winter light')+'<section class="field-band field-note"')
    if p=='events':
        opening=s.split('<h2 class="sheet-title">')[0]
        return opening+roll('ghp183 ghp184','ghp171 ghp172','ghp167 ghp168 ghp170','ghp212 ghp213','ghp176 ghp175',title='Concerts',anchor='concerts',tone='film-olive')+roll('ghp43 ghp42','ghp49 ghp50','ghp48 ghp47',title='Moonlit Ridge gala',tone='film-dark')+roll('ghp211 ghp225','roux ghp226',title='Roux Institute')+roll('ghp38 ghp39','ghp40 ghp41',title='My Maine launch')+roll('ghp30 ghp29','ghp35 bam-opening ghp34','pride-parade cowboy',title='Out in the community',tone='film-light')+roll('quinceanera ghp36','ghp37',title='The dance floor',tone='film-olive')
    if p=='editorial':
        return s.split('<h2 class="sheet-title">')[0]+roll('ghp91 ghp90','ghp182',title='The Maine Monitor',intro='I freelanced for The Maine Monitor from 2021 to 2025. My photographs have also appeared in TIME, Northern Woodlands and Down East.',tone='film-light')+roll('ghp256 ghp257','public-defenders ghp77',title='Editorial portraits')+roll('nyc ghp83','ghp78 ghp79','ghp80 ghp81',title='New York',tone='film-dark')+roll('ghp122 ghp125','editorial-harvest ghp123','ghp126 ghp124',title='Back in Maine',intro='From portraits for the paper to an afternoon at the Common Ground Fair.',cta=link('work/down-east','The Down East feature'))
    return middle(p,s)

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
            s=s.replace(old,enrich(p,revise(p,old)),1)
        s=inquiry(p,s)
    s=re.sub(r'<nav id="site-nav".*?</ul></nav>',nav,s,flags=re.S)
    s=s.replace('<nav aria-label="Footer">','<nav aria-label="Footer">'+link('faq','FAQ')+link('acting','Acting')+link('portraits','Portraits'))
    s=s.replace('</head>',f'<link rel="stylesheet" href="{base}/field/field.css?v=gallery2"><script defer src="{base}/field/field.js?v=gallery2"></script></head>')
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
