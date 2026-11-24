/* Exact triangle raster inner loop. No geometry simplification or libc calls. */
typedef unsigned char u8;
typedef short i16;
typedef long long i64;

int t16_raster(int width,int height,i64 count,const double *projection,
               const i64 *triangles,const u8 *shades,int owner,
               u8 *pixels,double *depth,i16 *owners) {
    if(width<=0 || height<=0 || width>4096 || height>4096 || count<0) return 1;
    for(i64 triangle=0;triangle<count;triangle++) {
        const double *a=projection+3*triangles[3*triangle];
        const double *b=projection+3*triangles[3*triangle+1];
        const double *c=projection+3*triangles[3*triangle+2];
        if(a[2]<=1.0 || b[2]<=1.0 || c[2]<=1.0) continue;
        double determinant=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1]);
        if(determinant>-1e-8 && determinant<1e-8) continue;
        double xlo=a[0]<b[0]?a[0]:b[0]; if(c[0]<xlo)xlo=c[0];
        double xhi=a[0]>b[0]?a[0]:b[0]; if(c[0]>xhi)xhi=c[0];
        double ylo=a[1]<b[1]?a[1]:b[1]; if(c[1]<ylo)ylo=c[1];
        double yhi=a[1]>b[1]?a[1]:b[1]; if(c[1]>yhi)yhi=c[1];
        if(xhi<0.0 || yhi<0.0 || xlo>=width || ylo>=height)continue;
        int xmin=xlo<=0.0?0:(int)xlo;
        int ymin=ylo<=0.0?0:(int)ylo;
        int xmax=xhi>=width-1?width-1:(int)xhi+(xhi>(int)xhi);
        int ymax=yhi>=height-1?height-1:(int)yhi+(yhi>(int)yhi);
        for(int y=ymin;y<=ymax;y++) for(int x=xmin;x<=xmax;x++) {
            double xx=(double)x+.5,yy=(double)y+.5;
            double u=((b[1]-c[1])*(xx-c[0])+(c[0]-b[0])*(yy-c[1]))/determinant;
            double v=((c[1]-a[1])*(xx-c[0])+(a[0]-c[0])*(yy-c[1]))/determinant;
            if(!(u>=0.0 && v>=0.0 && u+v<=1.0))continue;
            double distance=1.0/(u/a[2]+v/b[2]+(1.0-u-v)/c[2]);
            i64 index=(i64)y*width+x;
            if(!(distance<depth[index]))continue;
            pixels[index*3]=shades[triangle*3];
            pixels[index*3+1]=shades[triangle*3+1];
            pixels[index*3+2]=shades[triangle*3+2];
            depth[index]=distance;
            if(owners)owners[index]=(i16)owner;
        }
    }
    return 0;
}
