"""Constructed minimal illustration: STRtree query output changed across versions."""
from shapely.geometry import Point,box
from shapely.strtree import STRtree
polys=[box(0,0,1,1),box(2,2,3,3)]
tree=STRtree(polys)
print([g.wkt for g in tree.query(Point(.5,.5))])
