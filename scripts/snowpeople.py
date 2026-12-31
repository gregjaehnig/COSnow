"""The card at the bottom of the History tab: the people who learned to read crystals, forecast snow and understand avalanches.
Every dated fact was checked against the linked sources (December 2026); where sources disagree the text says so or stays general.
Writes data/snowpeople.html."""
import html
esc=html.escape
S=dict(  # sources, numbered in the order they are first used
 kepler=('Snowflake','https://en.wikipedia.org/wiki/Snowflake'),bentley=('Wilson Bentley','https://en.wikipedia.org/wiki/Wilson_Bentley'),nakaya=('Ukichiro Nakaya','https://en.wikipedia.org/wiki/Ukichiro_Nakaya'),
 libb=("Kenneth Libbrecht's snow crystal site",'https://www.snowcrystals.com/'),icssg=('International Classification for Seasonal Snow on the Ground, UNESCO','https://unesdoc.unesco.org/ark:/48223/pf0000186462'),
 baxter=('Baxter and others 2005, a climatology of snow-to-liquid ratio','https://www.eas.slu.edu/CIPS/PUBLICATIONS/Baxter2005.pdf'),church=('James E. Church','https://en.wikipedia.org/wiki/James_E._Church'),tahoe=('Tahoe\'s father of snow science','https://www.tahoemagazine.com/tahoes-father-of-snow-science-james-e-church/'),
 silver=('Colorado Climate Center, state records','https://climate.colostate.edu/records.html'),nwp=('History of numerical weather prediction','https://en.wikipedia.org/wiki/History_of_numerical_weather_prediction'),snotel=('SNOTEL','https://en.wikipedia.org/wiki/SNOTEL'),
 judson=('Judson and Doesken 2000, density of freshly fallen snow in the central Rocky Mountains','https://mountainscholar.org/items/d9d9c980-8e22-422b-a45c-f9f876cc5418'),alcott=('Alcott and Steenburgh 2010, summarized by the National Weather Service','https://www.weather.gov/media/wrh/online_publications/TAs/TA1303.pdf'),
 woodstock=('Colorado\'s worst avalanches','https://www.westword.com/news/the-ten-worst-avalanches-in-colorado-history-8687198'),well=('Wellington, Washington','https://en.wikipedia.org/wiki/Wellington,_Washington'),slf=('SLF, beginnings of snow and avalanche research','https://www.slf.ch/en/about-the-slf/portrait/history/beginnings-of-snow-and-avalanche-research-and-the-slf/'),
 bible=('SLF, the snow bible','https://www.slf.ch/en/news/the-snow-bible/'),bull=('SLF, history of the avalanche bulletin','https://slf.ch/en/about-the-slf/portrait/history/origins-of-the-avalanche-bulletin'),atw=('Montgomery Atwater','https://en.wikipedia.org/wiki/Montgomery_Atwater'),how=('Avalanche forecasting history, Utah','https://connect.udot.utah.gov/2012/11/17/history-of-avalanche-forecasting/'),
 terror=('Winter of Terror','https://en.wikipedia.org/wiki/Winter_of_Terror'),lach=('Edward LaChapelle','https://en.wikipedia.org/wiki/Edward_LaChapelle'),ten=('Utah Avalanche Center on the ten factors','https://utahavalanchecenter.org/blog/74768'),caic=('Colorado Avalanche Information Center, 50th anniversary','https://avalanche.state.co.us/50th-anniversary'),stats=('CAIC accident statistics','https://avalanche.state.co.us/accidents/statistics-and-reporting'),
 heier=('Heierli, Zaiser and Gumbsch 2008','https://doi.org/10.1126/science.1153948'),dyat=('Gaume and Puzrin 2021','https://doi.org/10.1038/s43247-020-00081-8'),frozen=('National Geographic on Dyatlov Pass','https://www.nationalgeographic.com/science/article/has-science-solved-history-greatest-adventure-mystery-dyatlov'),trott=('Trottet and others 2022','https://doi.org/10.1038/s41567-022-01662-4'))
CRYSTAL=[('1611','Johannes Kepler','asks in a New Year essay why every snowflake has six sides. He guesses, correctly, that it comes from how the smallest pieces pack together.','kepler'),
 ('1885','Wilson Bentley','a Vermont farmer, photographs a single snow crystal through a microscope, and goes on to photograph thousands more.','bentley'),
 ('1936','Ukichiro Nakaya','grows a snow crystal in a cold room at Hokkaido University, on a rabbit hair, then maps which shape grows at which temperature and humidity. He called snow crystals letters sent from heaven: read the shape and you know the air it fell through.','nakaya'),
 ('2000s','Kenneth Libbrecht','at Caltech refines Nakaya\'s chart with precise lab growth, and works on why the shape flips between plates and columns as the air cools.','libb'),
 ('2009','Snow scientists','agree on a revised international classification of snow on the ground. Its rounds, facets, depth hoar and surface hoar are the words avalanche forecasters use today.','icssg')]
FORECAST=[('1878','A Toronto observer','decides after a long series of experiments that ten inches of snow melt to one inch of water. By 1894 weather observers were being told it was only a rough guide. It is still in use.','baxter'),
 ('1906','James Church','a classics professor in Nevada, builds a hollow tube that cuts a core of snow so it can be weighed. Weight gives the water, which depth alone cannot.','church'),
 ('1910','Church and H. P. Boardman','use snow measured around Lake Tahoe to forecast how far the lake will rise in spring, in the middle of a fight between shoreline owners and the dam. Congress built a national snow survey on the method in 1935.','tahoe'),
 ('1921','Silver Lake, Colorado','gets 75.8 inches of snow in 24 hours on April 14 and 15, still the figure used as the national record.','silver'),
 ('1922','Lewis Fry Richardson','publishes the first weather forecast worked out from physics. Six hours of weather took him at least six weeks by hand, and the answer was wildly wrong. The method was right.','nwp'),
 ('1950','Jule Charney\'s team','runs Richardson\'s idea on ENIAC, one of the first computers. A 24-hour forecast took nearly 24 hours to compute. The GFS and ECMWF models on this page descend from it.','nwp'),
 ('1960s on','SNOTEL','puts scales under the snow. The automatic stations, now more than 900 across the West, weigh the snowpack every day. Early ones sent their readings by bouncing radio off meteor trails.','snotel'),
 ('2000','Arthur Judson and Nolan Doesken','weigh new snow at sheltered forest sites in Colorado and Wyoming. It ranges from about 100:1 to 4:1, and averages 10:1 to 14:1 depending on the site.','judson'),
 ('2010','Trevor Alcott and Jim Steenburgh','find that at Alta, Utah, the ratio follows the temperature near crest level best, with wind next. Cold and calm is fluffy; warm or windy is dense.','alcott')]
AVY=[('1884','Woodstock, Colorado','a railroad town near the Alpine Tunnel, is destroyed on March 10. At least 13 people die and the town is never rebuilt. It is the state\'s deadliest single avalanche.','woodstock'),
 ('1910','Wellington, Washington','where a slide sweeps two snowbound trains off the mountain on March 1 and kills 96, the most of any avalanche in the United States.','well'),
 ('1931','Switzerland','sets up a commission to study snow, pushed by railways, power companies and ski towns. From 1936 its scientists measure the snowpack at Weissfluhjoch, 2,540 m up above Davos.','slf'),
 ('1939','Henri Bader, Robert Haefeli and colleagues','publish <i>Der Schnee und seine Metamorphose</i>, the first book of experimental snow science. Haefeli came from soil mechanics and treated snow as a material that creeps, strains and breaks.','bible'),
 ('1945','The Swiss institute','takes over avalanche warnings from the army and prints its first public bulletin on December 21.','bull'),
 ('1945','Monty Atwater','back from the war, becomes the Forest Service\'s snow ranger at Alta, Utah, and starts the avalanche research center there. By 1949 he is setting off slides with a French 75 mm howitzer.','how'),
 ('1951','The Winter of Terror','brings some 650 avalanches to the Alps and kills more than 265 people. Switzerland expands its warnings and its avalanche barriers.','terror bull'),
 ('1952','Ed LaChapelle','a physicist, joins Atwater at Alta after a year at the Swiss institute, bringing European snow science with him. His <i>ABC of Avalanche Safety</i> and snow crystal field guide taught generations of skiers.','lach'),
 ('1954','Atwater\'s ten factors','turn a ranger\'s hunches into a checklist: old snow depth and surface, new snow depth, type, density and intensity, wind, settling, temperature. New snow <b>density</b> is the ratio at the top of the Research tab.','ten'),
 ('1973','Colorado','begins public avalanche forecasts as a Forest Service research project in Fort Collins. The state took it over in 1983, and it is now the Colorado Avalanche Information Center. No state has lost more people: 328 since 1950.','caic stats'),
 ('2008','Joachim Heierli and colleagues','explain why you can set off a slope while standing on flat ground. The buried weak layer does not only slide, it <b>collapses</b>, and the collapse travels. That is the "whumpf" you hear.','heier'),
 ('2021','Johan Gaume and Alexander Puzrin','show how a small, delayed slab could explain the Dyatlov Pass deaths of 1959. Part of the simulation grew out of the snow code made for the film <i>Frozen</i>.','dyat frozen'),
 ('2022','Bertil Trottet, Gaume and colleagues','find that on steep slopes the crack can change character and outrun sound-like shear waves in the snow, as some earthquakes do. Speeds reported from real avalanches, above 200 metres per second, fit.','trott')]
used=[]
def ref(ks): return ''.join(one(k) for k in ks.split())
def one(k):
    if k not in used: used.append(k)
    n=used.index(k)+1; return f'<sup><a href="{esc(S[k][1])}" class="refl" title="{esc(S[k][0])}">[{n}]</a></sup>'
def tl(rows): return '<ol class="pion">'+''.join(f'<li><b>{y}</b><span><strong>{esc(n)}</strong>{',' if t.split()[0] in ('a','back','where') else ''} {t}{ref(k)}</span></li>' for y,n,t,k in rows)+'</ol>'
parts=[('Avalanche science',"For most of history an avalanche was fate. It took a century to learn that slabs break on a thin buried layer, and why.",AVY,True),
 ('Forecasting snow',"Two problems: how much water will fall, and how deep it will stack up.",FORECAST,False),
 ('Reading the crystal',"What a snowflake says about the cloud it came from.",CRYSTAL,False)]
out='<section class="panel snowppl"><h3>The people who read the snow</h3><p class="rsl">Miners, farmers, a classics professor and a few physicists worked out most of what a forecaster knows today.</p>'
for t,sub,rows,o in parts: out+=f'<details class="fold"{" open" if o else ""}><summary><h4 class="rsh">{t}</h4></summary><p class="mnote">{sub}</p>{tl(rows)}</details>'
used_n=len(used)
out+='<details class="fold"><summary><h4 class="rsh">Sources</h4></summary><ol class="wrefs">'+''.join(f'<li><a href="{esc(S[k][1])}">{esc(S[k][0])}</a></li>' for k in used)+'</ol><p class="mnote">Accounts differ on some early death tolls and dates; the lower or better-supported figure is used.</p></details></section>'
open('data/snowpeople.html','w').write(out); print('snow people:',sum(len(r) for _,_,r,_ in parts),'entries,',used_n,'sources')
