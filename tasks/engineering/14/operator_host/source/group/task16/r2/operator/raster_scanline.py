"""Private candidate: bounded scanline batches with the original exact pixel test."""
import numpy as np


def render(meshes,cam,background=(32,43,51),include_object_ids=False):
    eye,basis,width,height,focal=cam
    pixels=np.empty((height,width,3),dtype=np.uint8);pixels[:]=background
    depth=np.full((height,width),np.inf)
    owners=np.full((height,width),-1,dtype=np.int16) if include_object_ids else None
    rgb_flat=pixels.reshape(-1,3);depth_flat=depth.ravel()
    owners_flat=owners.ravel() if owners is not None else None
    for object_index,(vertices,triangles,color) in enumerate(meshes):
        vertices=np.asarray(vertices);triangles=np.asarray(triangles,dtype=int)
        local=(vertices-eye)@basis.T
        projection=np.column_stack([width/2+focal*local[:,0]/local[:,2],height/2-focal*local[:,1]/local[:,2],local[:,2]])
        tri=projection[triangles];a,b,c=tri[:,0],tri[:,1],tri[:,2]
        determinant=(b[:,1]-c[:,1])*(a[:,0]-c[:,0])+(c[:,0]-b[:,0])*(a[:,1]-c[:,1])
        lower=tri[:,:,:2].min(axis=1);upper=tri[:,:,:2].max(axis=1)
        valid=(tri[:,:,2].min(axis=1)>1)&(abs(determinant)>=1e-8)
        valid &= (upper[:,0]>=-.5)&(lower[:,0]<=width+.5)&(upper[:,1]>=-.5)&(lower[:,1]<=height+.5)
        edge1=vertices[triangles[:,1]]-vertices[triangles[:,0]]
        edge2=vertices[triangles[:,2]]-vertices[triangles[:,0]]
        normal=np.cross(edge1,edge2)
        normal/=np.maximum(1e-12,np.linalg.norm(normal,axis=1))[:,None]
        shades=np.clip(np.asarray(color)*(.5+.5*abs(normal@np.array([.3,-.4,.866])))[:,None],0,255).astype(np.uint8)
        selected=np.flatnonzero(valid)
        # Eight triangles cap even a pathological full-screen batch at <2M
        # pixel candidates. No mesh simplification, back-face or depth culling.
        for offset in range(0,len(selected),8):
            indices=selected[offset:offset+8]
            yymin=np.maximum(0,np.floor(lower[indices,1])).astype(int)
            yymax=np.minimum(height-1,np.ceil(upper[indices,1])).astype(int)
            row_counts=np.maximum(0,yymax-yymin+1)
            row_triangle=np.repeat(indices,row_counts)
            if not len(row_triangle):continue
            row_y=np.arange(row_counts.sum())-np.repeat(np.cumsum(row_counts)-row_counts,row_counts)+np.repeat(yymin,row_counts)
            aa,bb,cc=a[row_triangle],b[row_triangle],c[row_triangle];dd=determinant[row_triangle]
            au=(bb[:,1]-cc[:,1])/dd;bu=(cc[:,0]-bb[:,0])/dd
            av=(cc[:,1]-aa[:,1])/dd;bv=(aa[:,0]-cc[:,0])/dd
            const_u=((bb[:,1]-cc[:,1])*(-cc[:,0])+(cc[:,0]-bb[:,0])*(row_y+.5-cc[:,1]))/dd
            const_v=((cc[:,1]-aa[:,1])*(-cc[:,0])+(aa[:,0]-cc[:,0])*(row_y+.5-cc[:,1]))/dd
            left=np.full(len(row_y),.5);right=np.full(len(row_y),width-.5);row_valid=np.ones(len(row_y),bool)
            for slope,constant in ((au,const_u),(av,const_v),(-au-av,1-const_u-const_v)):
                positive=slope>1e-14;negative=slope<-1e-14
                with np.errstate(divide='ignore',invalid='ignore'):
                    crossing=-constant/slope
                left=np.where(positive,np.maximum(left,crossing),left)
                right=np.where(negative,np.minimum(right,crossing),right)
                row_valid &= positive|negative|(constant>=-1e-9)
            # Conservative padding affects only candidate enumeration. The exact
            # original barycentric predicate below determines visible pixels.
            left=np.clip(left,-2,width+2);right=np.clip(right,-2,width+2)
            xstart=np.maximum(0,np.floor(left-.5).astype(int)-1)
            xend=np.minimum(width-1,np.ceil(right-.5).astype(int)+1)
            pixel_counts=np.where(row_valid,np.maximum(0,xend-xstart+1),0)
            point_rows=np.repeat(np.arange(len(row_y)),pixel_counts)
            if not len(point_rows):continue
            point_tri=row_triangle[point_rows]
            xx=np.arange(pixel_counts.sum())-np.repeat(np.cumsum(pixel_counts)-pixel_counts,pixel_counts)+xstart[point_rows]
            yy=row_y[point_rows];xp=xx+.5;yp=yy+.5
            aa,bb,cc=a[point_tri],b[point_tri],c[point_tri];dd=determinant[point_tri]
            u=((bb[:,1]-cc[:,1])*(xp-cc[:,0])+(cc[:,0]-bb[:,0])*(yp-cc[:,1]))/dd
            v=((cc[:,1]-aa[:,1])*(xp-cc[:,0])+(aa[:,0]-cc[:,0])*(yp-cc[:,1]))/dd
            inside=(u>=0)&(v>=0)&(u+v<=1)
            if not inside.any():continue
            u,v,point_tri,xx,yy=u[inside],v[inside],point_tri[inside],xx[inside],yy[inside]
            distance=1/(u/a[point_tri,2]+v/b[point_tri,2]+(1-u-v)/c[point_tri,2])
            pixel_index=yy*width+xx
            # Earliest triangle wins an exact depth tie, matching sequential <.
            order=np.lexsort((point_tri,distance,pixel_index))
            ordered_pixels=pixel_index[order]
            first=np.r_[True,ordered_pixels[1:]!=ordered_pixels[:-1]]
            nearest=order[first];indices_flat=pixel_index[nearest]
            visible=distance[nearest]<depth_flat[indices_flat]
            nearest=nearest[visible];indices_flat=indices_flat[visible]
            depth_flat[indices_flat]=distance[nearest]
            rgb_flat[indices_flat]=shades[point_tri[nearest]]
            if owners_flat is not None:owners_flat[indices_flat]=object_index
    return (pixels,depth,owners) if include_object_ids else (pixels,depth)
