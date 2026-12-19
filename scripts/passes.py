"""Pass membership. Indy list from skiloveland.com/indypass (2026/27); Telluride is a limited-day Epic partner."""
PASS={'epic':['vail','beavercreek','breckenridge','keystone','crestedbutte','telluride'],'ikon':['arapahoebasin','aspenmountain','aspenhighlands','buttermilk','snowmass','copper','eldora','steamboat','winterpark'],'indy':['loveland','sunlight','powderhorn','howelsenhill','echomountain','granbyranch','hoedownhill','cuchara']}
P={k:p for p,ks in PASS.items() for k in ks}
PL={'epic':'Epic','ikon':'Ikon','indy':'Indy','other':'Other'}   # resorts on none of these passes
def of(slug): return P.get(slug,'other')
