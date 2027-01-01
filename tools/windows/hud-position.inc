/* Called synchronously during a program draw, before the executor advances.
   Only a few samples are needed to decide which corner owns a small batch. */
int oak_project_bounds(float *box)
{
    unsigned n=s_gpu.idx_count;
    if (!n || n>768) return 0;
    unsigned count=n<12?n:12;
    for (unsigned k=0;k<count;k++) {
        Nv2aVshOutput v;
        unsigned i=count==1 ? 0 : k*(n-1)/(count-1);
        if (!transform_vertex(s_gpu.idx[i], &v)) return 0;
        float x=v.pos[0], y=v.pos[1];
        if (!(x>=-128 && x<=768 && y>=-128 && y<=608)) return 0;
        if (!k || x<box[0]) box[0]=x;
        if (!k || y<box[1]) box[1]=y;
        if (!k || x>box[2]) box[2]=x;
        if (!k || y>box[3]) box[3]=y;
    }
    return 1;
}
