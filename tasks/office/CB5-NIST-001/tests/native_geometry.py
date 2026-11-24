"""Paragraph-aware text and recursive OOXML group-coordinate mapping (read only)."""
import math
from lxml import etree as E
NS={'a':'http://schemas.openxmlformats.org/drawingml/2006/main','p':'http://schemas.openxmlformats.org/presentationml/2006/main'}
IDENTITY=(1.,0.,0.,1.,0.,0.)
def mul(a,b):
 x,y,z,w,u,v=a;X,Y,Z,W,U,V=b
 return(x*X+z*Y,y*X+w*Y,x*Z+z*W,y*Z+w*W,x*U+z*V+u,y*U+w*V+v)
def point(m,x,y):return(m[0]*x+m[2]*y+m[4],m[1]*x+m[3]*y+m[5])
def translate(x,y):return(1,0,0,1,x,y)
def orient(tr,x,y,w,h):
 angle=math.radians(float(tr.get('rot','0'))/60000);co,si=math.cos(angle),math.sin(angle);fx=-1 if tr.get('flipH')in['1','true']else 1;fy=-1 if tr.get('flipV')in['1','true']else 1
 return mul(translate(x+w/2,y+h/2),mul((co*fx,si*fx,-si*fy,co*fy,0,0),translate(-x-w/2,-y-h/2)))
def text(el):
 paras=[]
 for p in el.findall('.//a:p',NS):
  paras.append(''.join(n.text or'' if E.QName(n).localname=='t'else'\n'for n in p.iter()if E.QName(n).localname in['t','br']))
 return '\n'.join(paras)
def flatten(parent,m=IDENTITY,hidden=False):
 for el in parent:
  typ=E.QName(el).localname
  if typ=='grpSp':
   props=el.find('p:nvGrpSpPr/p:cNvPr',NS);hide=hidden or(props is not None and props.get('hidden')in['1','true']);tr=el.find('p:grpSpPr/a:xfrm',NS)
   if tr is None:yield from flatten(el,m,hide);continue
   off,ext,co,ce=[tr.find('a:'+n,NS)for n in['off','ext','chOff','chExt']]
   if any(x is None for x in[off,ext,co,ce]):raise ValueError('incomplete group transform')
   x,y,w,h=float(off.get('x')),float(off.get('y')),float(ext.get('cx')),float(ext.get('cy'));cw,ch=float(ce.get('cx')),float(ce.get('cy'))
   if cw<=0 or ch<=0:raise ValueError('invalid group child extent')
   scale=(w/cw,0,0,h/ch,x-float(co.get('x'))*w/cw,y-float(co.get('y'))*h/ch)
   yield from flatten(el,mul(m,mul(orient(tr,x,y,w,h),scale)),hide)
  elif typ in['sp','cxnSp','graphicFrame','pic']:
   props=el.find('.//p:cNvPr',NS);tr=el.find('p:spPr/a:xfrm',NS);bbox=None
   if tr is None:tr=el.find('p:xfrm',NS)
   if tr is not None:
    off,ext=tr.find('a:off',NS),tr.find('a:ext',NS)
    if off is not None and ext is not None:
     x,y,w,h=float(off.get('x')),float(off.get('y')),float(ext.get('cx')),float(ext.get('cy'));transform=mul(m,orient(tr,x,y,w,h));ps=[point(transform,a,b)for a,b in[(x,y),(x+w,y),(x,y+h),(x+w,y+h)]];xx,yy=zip(*ps);bbox=(min(xx),min(yy),max(xx)-min(xx),max(yy)-min(yy))if w>0 and h>0 else None
   axis_aligned=True if tr is None or bbox is None else ((abs(transform[1])<1e-9 and abs(transform[2])<1e-9)or(abs(transform[0])<1e-9 and abs(transform[3])<1e-9))
   yield{'axis_aligned':axis_aligned,'xml':el,'type':typ,'props':props,'bbox':bbox,'hidden':hidden or(props is not None and props.get('hidden')in['1','true'])}
