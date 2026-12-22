"""Floyd Hill from orbit, evened out: one base picture and, on top of it, only what has changed along the road.

Every Sentinel-2 picture is colour-matched to the base, using ground away from the road and clouds, so differences in
season, haze and sun angle mostly cancel out. A 10-metre pixel near the road counts as changed when its plant cover has
gone or it has turned much brighter than in the base, and stays that way on the next picture too.

  history/floyd_satbase.npz      the base: a cloud-free blend of the pictures from before the main work (2023 to 2024)
  history/floyd_satraw/<date>.png  where each picture differed from the base (one bit per pixel)
  photos/floyd/base.jpg, chg_<date>.png  the base picture and one overlay per date, for the page"""
import os,json,glob,datetime
import numpy as np
from PIL import Image,ImageDraw
BB=(-105.505,39.715,-105.400,39.765); H,Wd=560,900
BASE='history/floyd_satbase.npz'; RAW='history/floyd_satraw'; OUT='photos/floyd'
def corridor():
    G=json.load(open('content/floyd_geo.json')); m=Image.new('L',(Wd,H),0); d=ImageDraw.Draw(m)
    P=lambda lon,lat:((lon-BB[0])/(BB[2]-BB[0])*Wd,(BB[3]-lat)/(BB[3]-BB[1])*H)
    for w in G['ways']:
        if w['kind'] in ('i70','constr','link') or (w['kind']=='us' and 'US 6' in (w['tags'].get('ref') or '')): d.line([P(*p) for p in w['pts']],fill=255,width=24)   # about 120 m either side
    return np.array(m)>0
def bad(scl):
    from scipy import ndimage
    return ndimage.binary_dilation(np.isin(np.round(scl),[0,1,3,8,9,10,11]),iterations=6)   # no data, cloud, cloud shadow, cirrus, snow, and their edges
def match(a,ref,mask):
    o=a.astype('float32').copy(); q=[1,10,25,50,75,90,99]
    for b in range(4): o[b]=np.interp(a[b],np.percentile(a[b][mask],q),np.percentile(ref[b][mask],q))
    return o
ndvi=lambda a:(a[3]-a[0])/(a[3]+a[0]+1e-6); bright=lambda a:a[:3].mean(0)
def fetch(day,get):
    """Red, green, blue, near-infrared and scene class for one date over the corridor, as (5,H,W)."""
    import rasterio
    from rasterio.warp import transform_bounds
    from rasterio.windows import from_bounds
    from rasterio.enums import Resampling
    fs=get('https://earth-search.aws.element84.com/v1/search',data=json.dumps(dict(collections=['sentinel-2-l2a'],bbox=list(BB),datetime=f'{day}T00:00:00Z/{day}T23:59:59Z',limit=10)).encode(),headers={'Content-Type':'application/json'})
    arr=None
    with rasterio.Env(AWS_NO_SIGN_REQUEST='YES',GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR'):
        for f in json.loads(fs)['features']:
            bands=[]
            for b in ('red','green','blue','nir','scl'):
                with rasterio.open(f['assets'][b]['href']) as src:
                    w=from_bounds(*transform_bounds('EPSG:4326',src.crs,*BB),transform=src.transform)
                    bands.append(src.read(1,window=w,boundless=True,fill_value=0,out_shape=(H,Wd),resampling=Resampling.nearest if b=='scl' else Resampling.bilinear).astype('float32'))
            a=np.stack(bands); arr=a if arr is None else np.where(arr[0:1]==0,a,arr)
    return arr
def detect(a,base,cor):
    """Pixels near the road that differ from the base: plant cover gone, or much brighter."""
    from scipy import ndimage
    stable=~cor&~bad(a[4]); n=match(a,base,stable)
    nb,bb=ndvi(base),bright(base); sd=np.std((bright(n)-bb)[stable])
    c=cor&~bad(a[4])&((((nb-ndvi(n))>0.15)&(ndvi(n)<0.25))|((bright(n)-bb)>2.5*sd))
    return ndimage.binary_opening(c,np.ones((2,2)))
def add(day,get):
    """Read one new picture into history/floyd_satraw. Snowy months are skipped: snow hides the ground."""
    if not os.path.exists(BASE) or not (4<=int(day[5:7])<=10) or os.path.exists(f'{RAW}/{day}.png'): return False
    a=fetch(day,get)
    if a is None: return False
    base=np.load(BASE)['base'].astype('float32'); m=detect(a,base,corridor())
    os.makedirs(RAW,exist_ok=True); Image.fromarray((m*255).astype('uint8')).convert('1').save(f'{RAW}/{day}.png',optimize=True); return True
def frames():
    """Changed area by date: a pixel counts once it differs on two pictures running, and stays counted."""
    from scipy import ndimage
    days=sorted(os.path.basename(f)[:-4] for f in glob.glob(f'{RAW}/*.png'))
    R={d:np.array(Image.open(f'{RAW}/{d}.png').convert('L'))>0 for d in days}
    cum=np.zeros((H,Wd),bool); out=[]
    for i,d in enumerate(days):
        prev=cum.copy()
        if d>='2024-01-01': cum|=R[d]&(R[days[i+1]] if i+1<len(days) else R[d])
        cum=ndimage.binary_opening(cum,np.ones((2,2)))|prev
        out.append((d,cum.copy(),cum&~prev))
    return out
def render():
    """Write the base picture and one overlay per date; return [(date, acres)]."""
    from scipy import ndimage
    if not os.path.exists(BASE): return []
    os.makedirs(OUT,exist_ok=True)
    if not os.path.exists(f'{OUT}/base.jpg'):
        b=np.load(BASE)['base'].astype('float32'); rgb=np.transpose(b[[0,1,2]],(1,2,0)); lo,hi=np.percentile(rgb,1),np.percentile(rgb,99.7)
        rgb=np.clip((rgb-lo)/(hi-lo),0,1)**.62; g=rgb.mean(2,keepdims=True); mut=np.clip(.6*rgb+.4*g,0,1)*.9+.08
        Image.fromarray((mut*255).astype('uint8')).resize((1800,1120),Image.LANCZOS).save(f'{OUT}/base.jpg',quality=84)
    res=[]
    for d,cum,new in frames():
        ov=np.zeros((H,Wd,4),'uint8'); halo=ndimage.binary_dilation(cum,iterations=2)&~cum
        ov[halo]=(20,20,20,200); ov[cum]=(244,123,32,235); ov[new]=(255,214,10,250)   # a dark halo keeps small patches visible on a phone
        Image.fromarray(ov).resize((1800,1120),Image.NEAREST).save(f'{OUT}/chg_{d}.png',optimize=True)
        res.append((d,round(cum.sum()*100/4046.86)))
    return res
