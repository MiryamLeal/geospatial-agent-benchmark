import json
import math
from pathlib import Path

RADIUS = 6371008.7714
LON0 = math.radians(-101.0)
LAT0 = math.radians(25.0)
EPS = 1e-12


def orientation(a, b, c):
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])


def on_segment(p, a, b):
    return abs(orientation(a,b,p)) <= EPS and min(a[0],b[0])-EPS <= p[0] <= max(a[0],b[0])+EPS and min(a[1],b[1])-EPS <= p[1] <= max(a[1],b[1])+EPS


def intersects(a,b,c,d):
    o1,o2,o3,o4 = orientation(a,b,c),orientation(a,b,d),orientation(c,d,a),orientation(c,d,b)
    if (o1 > EPS and o2 < -EPS or o1 < -EPS and o2 > EPS) and (o3 > EPS and o4 < -EPS or o3 < -EPS and o4 > EPS):
        return True
    return any((abs(o)<=EPS and on_segment(p,x,y)) for o,p,x,y in ((o1,c,a,b),(o2,d,a,b),(o3,a,c,d),(o4,b,c,d)))


def rings_of(geometry):
    if geometry['type'] == 'Polygon':
        return [geometry['coordinates']]
    if geometry['type'] == 'MultiPolygon':
        return geometry['coordinates']
    return []


def valid_geometry(geometry):
    groups = rings_of(geometry)
    if not groups:
        return False
    all_rings = []
    for group in groups:
        if not group:
            return False
        for ring in group:
            if len(ring) < 4 or ring[0] != ring[-1] or len(set(map(tuple,ring[:-1]))) < 3:
                return False
            n = len(ring)-1
            for i in range(n):
                if ring[i] == ring[i+1]:
                    return False
                for j in range(i+1,n):
                    if j == i+1 or (i == 0 and j == n-1):
                        continue
                    if intersects(ring[i],ring[i+1],ring[j],ring[j+1]):
                        return False
            all_rings.append(ring)
    for i, a in enumerate(all_rings):
        for b in all_rings[i+1:]:
            for k in range(len(a)-1):
                for j in range(len(b)-1):
                    if intersects(a[k],a[k+1],b[j],b[j+1]):
                        return False
    return True


def ring_location(p, ring):
    inside = False
    x,y = p
    for a,b in zip(ring,ring[1:]):
        if on_segment(p,a,b):
            return 2
        if (a[1] > y) != (b[1] > y):
            cross_x = a[0] + (y-a[1])*(b[0]-a[0])/(b[1]-a[1])
            if cross_x > x:
                inside = not inside
    return 1 if inside else 0


def contains(p, geometry):
    for group in rings_of(geometry):
        outer = ring_location(p,group[0])
        if outer == 0:
            continue
        if outer == 2:
            return True
        holes = [ring_location(p,h) for h in group[1:]]
        if 2 in holes:
            return True
        if not any(holes):
            return True
    return False


def project(p):
    lon,lat = map(math.radians,p)
    dl = lon-LON0
    denominator = 1+math.sin(LAT0)*math.sin(lat)+math.cos(LAT0)*math.cos(lat)*math.cos(dl)
    k = math.sqrt(2/denominator)
    return (RADIUS*k*math.cos(lat)*math.sin(dl), RADIUS*k*(math.cos(LAT0)*math.sin(lat)-math.sin(LAT0)*math.cos(lat)*math.cos(dl)))


def ring_area(ring):
    coords = [project(p) for p in ring]
    return abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(coords,coords[1:])))/2


def area_ha(geometry):
    return sum((ring_area(group[0])-sum(ring_area(h) for h in group[1:])) for group in rings_of(geometry))/10000


def bbox(geometry):
    coords = [p for group in rings_of(geometry) for ring in group for p in ring]
    return min(p[0] for p in coords),min(p[1] for p in coords),max(p[0] for p in coords),max(p[1] for p in coords)


def dump(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\n',encoding='utf-8')


def run(base=Path('.')):
    source = base/'input'
    out = base/'out'
    out.mkdir(exist_ok=True)
    polygons = json.loads((source/'polygons.geojson').read_text(encoding='utf-8'))['features']
    points = json.loads((source/'points.geojson').read_text(encoding='utf-8'))['features']
    valid,invalid = [],[]
    for feature in polygons:
        if valid_geometry(feature['geometry']):
            clean = {'type':'Feature','properties':{'id':feature['properties']['id'],'status':'valid'},'geometry':feature['geometry']}
            valid.append((clean,bbox(feature['geometry'])))
        else:
            invalid.append(feature['properties']['id'])
    valid.sort(key=lambda item:item[0]['properties']['id'])
    assignments, assigned_features = [],[]
    for point in sorted(points,key=lambda feature:feature['properties']['id']):
        x,y = point['geometry']['coordinates']
        ids = [f['properties']['id'] for f,(xmin,ymin,xmax,ymax) in valid if xmin-EPS <= x <= xmax+EPS and ymin-EPS <= y <= ymax+EPS and contains((x,y),f['geometry'])]
        point_id = point['properties']['id']
        assignments.append({'id':point_id,'polygon_ids':ids})
        assigned_features.append({'type':'Feature','properties':{'id':point_id,'polygon_ids':ids},'geometry':point['geometry']})
    dump(out/'report.json',{'invalid_polygon_ids':sorted(invalid)})
    dump(out/'assignments.json',{'points':assignments})
    dump(out/'areas_ha.json',{f['properties']['id']:area_ha(f['geometry']) for f,_ in valid})
    dump(out/'polygons_clean.geojson',{'type':'FeatureCollection','features':[f for f,_ in valid]})
    dump(out/'points_assigned.geojson',{'type':'FeatureCollection','features':assigned_features})


if __name__ == '__main__':
    run()
