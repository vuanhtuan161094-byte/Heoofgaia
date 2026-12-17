"""Local image-specific supervised segmentation plus guided alpha refinement."""
import numpy as np
from PIL import Image, ImageFilter
from asset_compiler import require


def mean(v,r):
    # Integral box filter, with replicated boundaries.
    for axis in (0,1):
        pad=[(0,0)]*v.ndim
        pad[axis]=(r+1,r)
        u=np.pad(v,pad,mode='edge').cumsum(axis=axis,dtype=np.float64)
        v=((u[2*r+1:]-u[:-2*r-1]) if axis==0 else (u[:,2*r+1:]-u[:,:-2*r-1]))/(2*r+1)
    return v.astype('f')


def guided(gray,alpha,r=3):
    mu,ma=mean(gray,r),mean(alpha,r)
    a=(mean(gray*alpha,r)-mu*ma)/(np.maximum(0,mean(gray*gray,r)-mu*mu)+.0007)
    return (mean(a,r)*gray+mean(ma-a*mu,r)).clip(0,1)


def classify(rgb,labels):
    """Fit an RBF network with learned centers and ridge output weights per image."""
    require(rgb.shape[:2]==labels.shape,'trimap dimensions')
    gray=rgb.mean(2)
    local=mean(gray,3)
    texture=np.sqrt(np.maximum(0,mean(gray**2,3)-local**2))
    features=np.dstack((rgb,local,texture*2)).reshape(-1,5)
    rng=np.random.default_rng(18)
    train=[]
    for seed in [0,255]:
        indices=np.flatnonzero(labels.ravel()==seed)
        require(len(indices)>=8,'need 8 or more background and foreground seed pixels')
        train.append(features[rng.choice(indices,1024)])
    x=np.vstack(train)
    y=np.repeat([0.,1.],1024)
    centers=x[::64].copy()
    def dist(a):
        return sum((a[:,k,None]-centers[None,:,k])**2 for k in range(5))
    for _ in range(5):
        group=dist(x).argmin(1)
        for j in np.unique(group):
            centers[j]=x[group==j].mean(0)
    def basis(a):
        return np.exp(-dist(a)*16)
    phi=basis(x)
    w=np.linalg.solve(phi.T@phi+.03*np.eye(len(centers)),phi.T@(y-.5))
    score=labels.ravel().astype('f')/255
    unknown=np.flatnonzero((labels.ravel()!=0)&(labels.ravel()!=255))
    for i in range(0,len(unknown),32768):
        idx=unknown[i:i+32768]
        score[idx]=.5+np.einsum('ij,j->i',basis(features[idx]),w)
    return score.reshape(labels.shape).clip(0,1)


def refine(im,trimap=None,mode='edge'):
    require(im.width*im.height<=4000000,'AI matte limit 4 MP per layer')
    data=np.array(im.convert('RGBA'),dtype='f')/255
    rgb=data[:,:,:3]
    alpha=data[:,:,3]
    gray=rgb.mean(2)
    if mode=='edge':
        require(alpha.min()<.05 and alpha.max()>.2,'use trimap for solid images')
        adjusted=guided(gray,alpha)
        alpha[:]=np.where(alpha<.025,0,np.where(alpha>.965,1,.8*alpha+.2*adjusted))
    else:
        require(mode in ('segment','voile'),'invalid matte mode')
        if trimap is not None:
            require(trimap.mode=='L' and trimap.size==im.size,'trimap must be matching grayscale')
            seeds=np.asarray(trimap)
        elif mode=='segment':
            # Prior for an isolated subject against a mostly uniform backdrop.
            border=np.vstack([rgb[0],rgb[-1],rgb[:,0],rgb[:,-1]])
            bg=np.median(border,axis=0)
            delta=np.linalg.norm(rgb-bg,axis=2)
            seeds=np.where(delta<.05,0,np.where(delta>.38,255,128))
            require(alpha.min()>.98,'RGBA already present, supply trimap or refine edges')
        else:
            # Learn embroidery vs translucent fabric from texture and chroma.
            detail=np.abs(gray-mean(gray,4))
            chroma=rgb.max(2)-rgb.min(2)
            seeds=np.full(gray.shape,128,dtype='uint8')
            seeds[(chroma<.12)&(detail<.012)&(alpha>.9)]=0
            seeds[((detail>.11)|(chroma>.29))&(alpha>.9)]=255
        p=guided(gray,classify(rgb,seeds))
        p[seeds==0]=0
        p[seeds==255]=1
        if mode=='voile':
            require(alpha.min()<.05,'voile requires an isolated RGBA layer')
            alpha[:]=np.where(alpha<.025,0,alpha*(.24+.76*p))
        else:
            # Estimate mixed edge coverage from nearby known F/B colors.
            def color(label):
                mask=(seeds==label).astype('f')
                weight=mean(mask,7)
                return mean(rgb*mask[:,:,None],7)/np.maximum(weight[:,:,None],1e-6),weight
            fg,f=color(255)
            bg,b=color(0)
            v=fg-bg
            den=(v*v).sum(2)
            mix=(((rgb-bg)*v).sum(2)/np.maximum(den,1e-5)).clip(0,1)
            ok=(f>.02)&(b>.02)&(den>.01)&(seeds!=0)&(seeds!=255)
            p[ok]=.85*mix[ok]+.15*p[ok]
            rgb[ok]=((rgb[ok]-bg[ok]*(1-p[ok,None]))/np.maximum(.08,p[ok,None])).clip(0,1)
            alpha*=p
    rgb[alpha<.002]=0
    return Image.fromarray((data.clip(0,1)*255).round().astype('uint8'))
