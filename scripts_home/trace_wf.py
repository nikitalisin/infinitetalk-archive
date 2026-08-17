import json,sys
f=sys.argv[1]
d=json.load(open(f))
nodes={n["id"]:n for n in d["nodes"]}
links={L[0]:L for L in d["links"]}
mt=[n for n in d["nodes"] if "Wav2Vec" in n.get("type","") or "MultiTalk" in n.get("type","")]
for n in mt:
    print("  MultiTalk node",n["id"],n.get("type"))
    for inp in n.get("inputs",[]):
        link=inp.get("link"); src=""
        if link is not None and link in links:
            L=links[link]; sid=L[1]; sn=nodes.get(sid,{})
            src="<- #%s %s [%s]"%(sid,sn.get("type"),sn.get("title",""))
        print("     %-26s %s"%(inp["name"],src))
