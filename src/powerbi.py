"""Generate a portable Power BI Desktop project with one local import table."""
import base64
import json
import sqlite3
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PBI = ROOT / 'powerbi'
REPORT = PBI / 'Spoke.Report'
MODEL = PBI / 'Spoke.SemanticModel'
PAGE = '8376c464cf9fa31c780a'
DEFINITION = REPORT / 'definition'
SCHEMA = 'https://developer.microsoft.com/json-schemas/fabric/'
COLS = ['Year', 'Month', 'Day type', 'Hour', 'Observations', 'Registered', 'Casual']
MEASURES = {
    'Total rides': ('SUM(Demand[Registered]) + SUM(Demand[Casual])', '#,##0'),
    'Recorded hours': ('SUM(Demand[Observations])', '#,##0'),
    'Rides per hour': ('DIVIDE([Total rides], [Recorded hours])', '#,##0.0'),
    'Registered share': ('DIVIDE(SUM(Demand[Registered]), [Total rides])', '0.0%'),
    'Registered per hour': ('DIVIDE(SUM(Demand[Registered]), [Recorded hours])', '#,##0.0'),
    'Casual per hour': ('DIVIDE(SUM(Demand[Casual]), [Recorded hours])', '#,##0.0'),
}


def save(path, data, schema=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    if schema:
        data = {'$schema': SCHEMA + schema + '/schema.json', **data}
    path.write_text(json.dumps(data, indent=2) + '\n', encoding='utf8')


def make_model(db):
    # Fixed historical snapshot. Power Query needs no file path or network credentials.
    rows = db.execute("""SELECT yr, substr(day,1,7), day_type, hour, count(*),
        sum(registered), sum(casual) FROM rides GROUP BY 1,2,3,4 ORDER BY 1,2,3,4""").fetchall()
    raw = json.dumps(rows, separators=(',', ':')).encode('utf8')
    payload = base64.b64encode(zlib.compress(raw)[2:-4]).decode('ascii')
    types = {k: 'string' if k in ('Month', 'Day type') else 'int64' for k in COLS}
    names = ', '.join(f'"{name}"' for name in COLS)
    typed = ', '.join('{"' + name + '", ' + ('type text' if kind == 'string' else 'Int64.Type')
                      + '}' for name, kind in types.items())
    m = ['let', f'    Compressed = Binary.FromText("{payload}", BinaryEncoding.Base64),',
         '    Records = Json.Document(Binary.Decompress(Compressed, Compression.Deflate)),',
         f'    Source = Table.FromRows(Records, {{{names}}}),',
         '    Typed = Table.TransformColumnTypes(Source, {' + typed + '}, "en-US")', 'in', '    Typed']
    table = dict(name='Demand',
                 columns=[dict(name=k, sourceColumn=k, dataType=t, summarizeBy='none')
                          for k, t in types.items()],
                 measures=[dict(name=k, expression=v, formatString=f)
                           for k, (v, f) in MEASURES.items()],
                 partitions=[dict(name='Demand', mode='import', source=dict(type='m', expression=m))])
    save(MODEL/'model.bim', dict(compatibilityLevel=1601, model=dict(culture='en-US',
         defaultPowerBIDataSourceVersion='powerBI_V3', sourceQueryCulture='en-US', tables=[table])))
    save(MODEL/'definition.pbism', dict(version='1.0', settings={}),
         'item/semanticModel/definitionProperties/1.0.0')


def projection(name):
    kind = 'Measure' if name in MEASURES else 'Column'
    field = {kind: {'Expression': {'SourceRef': {'Entity': 'Demand'}}, 'Property': name}}
    return dict(field=field, queryRef='Demand.'+name, nativeQueryRef=name)


def visual(i, kind, title, position, bindings):
    name = f'{i:020x}'
    x, y, width, height = position
    query = {'queryState': {role: {'projections': [projection(key) for key in keys]}
                            for role, keys in bindings.items()}}
    if 'Category' in bindings:
        field = projection(bindings['Category'][0])['field']
        query['sortDefinition'] = dict(sort=[dict(field=field, direction='Ascending')])
    body = dict(visualType=kind, query=query, drillFilterOtherVisuals=True)
    if title:
        body['visualContainerObjects'] = {'title': [{'properties': {
            'show': {'expr': {'Literal': {'Value': 'true'}}},
            'text': {'expr': {'Literal': {'Value': "'" + title + "'"}}}}}]}
    pos = dict(x=x, y=y, width=width, height=height, z=i*1000, tabOrder=i*1000)
    save(DEFINITION/'pages'/PAGE/'visuals'/name/'visual.json',
         dict(name=name, position=pos, visual=body), 'item/report/definition/visualContainer/2.1.0')


def make_report():
    save(PBI/'RideStats.pbip', dict(version='1.0', artifacts=[{'report': {'path': 'Spoke.Report'}}],
         settings=dict(enableAutoRecovery=True)), 'pbip/pbipProperties/1.0.0')
    save(REPORT/'definition.pbir', dict(version='4.0', datasetReference={
         'byPath': {'path': '../Spoke.SemanticModel'}}), 'item/report/definitionProperties/2.0.0')
    save(DEFINITION/'version.json', dict(version='2.0.0'),
         'item/report/definition/versionMetadata/1.0.0')
    save(DEFINITION/'report.json', dict(themeCollection={}), 'item/report/definition/report/2.1.0')
    save(DEFINITION/'pages/pages.json', dict(pageOrder=[PAGE], activePageName=PAGE),
         'item/report/definition/pagesMetadata/1.0.0')
    save(DEFINITION/'pages'/PAGE/'page.json', dict(name=PAGE, displayName='RideStats · Capital Bikeshare demand',
         displayOption='FitToPage', width=1280, height=720), 'item/report/definition/page/1.4.0')
    visual(1, 'slicer', '', (15, 12, 160, 112), {'Values': ['Year']})
    visual(2, 'slicer', '', (185, 12, 225, 112), {'Values': ['Day type']})
    for j, measure in enumerate(['Total rides', 'Rides per hour', 'Registered share']):
        visual(j+3, 'card', '', (420+j*285, 12, 270, 112), {'Values': [measure]})
    visual(6, 'columnChart', 'Average rides by hour and rider type', (15, 142, 820, 300),
           {'Category': ['Hour'], 'Y': ['Registered per hour', 'Casual per hour']})
    visual(7, 'clusteredBarChart', 'Rides per recorded hour by day type', (855, 142, 410, 300),
           {'Category': ['Day type'], 'Y': ['Rides per hour']})
    visual(8, 'lineChart', 'Monthly demand per recorded hour', (15, 464, 1250, 240),
           {'Category': ['Month'], 'Y': ['Rides per hour'], 'Series': ['Day type']})


if __name__ == '__main__':
    with sqlite3.connect(ROOT / 'build/rides.db') as con:
        make_model(con)
    make_report()
