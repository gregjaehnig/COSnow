"""Pass membership, from general knowledge of the passes (not from resort pages)."""
PASS={'epic':['vail','beavercreek','breckenridge','keystone','crestedbutte'],'ikon':['arapahoebasin','aspenmountain','aspenhighlands','buttermilk','snowmass','copper','eldora','steamboat','winterpark'],'indy':['sunlight']}
P={k:p for p,ks in PASS.items() for k in ks}
PL={'epic':'Epic','ikon':'Ikon','indy':'Indy','other':'Independent'}
def of(slug): return P.get(slug,'other')
