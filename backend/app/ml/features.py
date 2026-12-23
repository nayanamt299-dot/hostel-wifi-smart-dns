import math, re
TRACKER_HINTS={"track","analytics","pixel","ads","adservice","beacon","metrics","telemetry","doubleclick","collect"}
def extract_features(domain):
    d=domain.lower().strip().rstrip('.'); labels=d.split('.'); s=d.split('.')[0]
    counts={c:s.count(c) for c in '0123456789-'}
    freq={c:s.count(c)/max(1,len(s)) for c in set(s)}
    entropy=-sum(p*math.log2(p) for p in freq.values())
    return [len(d),max(0,len(labels)-2),entropy, sum(ch.isdigit() for ch in d)/max(1,len(d)), d.count('-')/max(1,len(d)), sum(ch in '_!#$%' for ch in d), int(any(h in d for h in TRACKER_HINTS)), len(set(s))/max(1,len(s))]
