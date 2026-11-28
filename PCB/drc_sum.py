import json,collections,sys
d=json.load(open(sys.argv[1],encoding='utf-8'))
vs=d.get('violations',[])
print(collections.Counter((v['severity'],v['type']) for v in vs).most_common())
skip={'unconnected_items','silk_overlap','silk_over_copper','lib_footprint_mismatch','lib_footprint_issues','silk_edge_clearance'}
for v in vs:
    if v['type'] not in skip:
        print(v['type'],'|',[i['description'] for i in v['items']])
print("unconnected:",len(d.get('unconnected_items',[])))
