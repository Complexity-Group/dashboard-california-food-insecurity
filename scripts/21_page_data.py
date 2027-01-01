"""Writes the four files that the page reads. usage: python -I 21_page_data.py OUT SOURCE DATA

county_tracker.csv, food_prices.csv and chis.csv are the figures. county_outlines.json holds the map:
Census county boundaries, drawn with an equal-area projection (Albers, parallels 34 and 40.5, center 120 W)."""
import sys, json, shutil
from math import radians, sin, cos, sqrt
import pandas as pd
OUT, SOURCE, DATA = sys.argv[1:4]
shutil.copy(f'{OUT}/county_tracker.csv', f'{DATA}/county_tracker.csv')
shutil.copy(f'{SOURCE}/chis.csv', f'{DATA}/chis.csv')
prices = pd.read_csv(f'{OUT}/food_prices_metro.csv', index_col=0)
prices.index.name = 'area'
prices.round(1).to_csv(f'{DATA}/food_prices.csv')

# Every file offered for download names the original source and who gathered it. No value may contain a comma: app.js splits on commas.
def credit(name, **columns):
    with open(f'{DATA}/{name}') as f:
        head, *lines = f.read().splitlines()
    with open(f'{DATA}/{name}', 'w') as f:
        f.write(','.join([head, *columns]) + '\n' + ''.join(','.join([line, *columns.values()]) + '\n' for line in lines))
credit('county_tracker.csv', source='US Census Bureau American Community Survey; California Employment Development Department; California Department of Social Services; US Bureau of Labor Statistics', gathered_by='Complexity Group')
credit('food_prices.csv', source='US Bureau of Labor Statistics Consumer Price Index (food at home)', gathered_by='Complexity Group')
credit('chis.csv', original_source='UCLA Center for Health Policy Research California Health Interview Survey', gathered_by='Complexity Group')

a, b = radians(34), radians(40.5)
n = (sin(a) + sin(b)) / 2
c = cos(a) ** 2 + 2 * n * sin(a)
def project(lon, lat):
    rho, theta = sqrt(c - 2 * n * sin(radians(lat))) / n, n * radians(lon + 120)
    return rho * sin(theta), rho * cos(theta)          # y grows downward, as on a screen
shapes = {f['properties']['area']: [[project(*p) for p in ring] for part in f['geometry']['coordinates'] for ring in part]
          for f in json.load(open(f'{SOURCE}/county_outlines.geojson'))['features']}
points = [p for rings in shapes.values() for ring in rings for p in ring]
x0, y0 = min(p[0] for p in points), min(p[1] for p in points)
WIDTH = 600
k = WIDTH / (max(p[0] for p in points) - x0)
height = round((max(p[1] for p in points) - y0) * k)
path = lambda ring: 'M' + 'L'.join(f'{(x - x0) * k:.1f} {(y - y0) * k:.1f}' for x, y in ring[:-1]) + 'Z'
counties = {name: ''.join(map(path, rings)) for name, rings in sorted(shapes.items())}
tracked = set(pd.read_csv(f'{OUT}/county_tracker.csv').area) - {'California'}
assert set(counties) == tracked, set(counties) ^ tracked
json.dump(dict(width=WIDTH, height=height, counties=counties), open(f'{DATA}/county_outlines.json', 'w'), separators=(',', ':'))
print(len(counties), 'counties', WIDTH, 'x', height)
