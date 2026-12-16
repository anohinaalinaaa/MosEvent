"""Pure analytics algorithms; timestamps must be timezone-aware."""
from datetime import datetime

def timestamp(value):
    t = datetime.fromisoformat(value.replace('Z', '+00:00')) if isinstance(value, str) else value
    if not isinstance(t, datetime) or t.utcoffset() is None:
        raise ValueError('Timezone required')
    return t

def merge_intervals(intervals, start, end):
    start, end = timestamp(start), timestamp(end)
    if end <= start:
        raise ValueError('Invalid event interval')
    clipped = []
    for a, b in intervals:
        a, b = timestamp(a), timestamp(b)
        if b <= a:
            raise ValueError('Invalid session')
        a, b = max(a, start), min(b, end)
        if a < b:
            clipped.append((a, b))
    merged = []
    for a, b in sorted(set(clipped)):
        if merged and a <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(b, merged[-1][1]))
        else:
            merged.append((a, b))
    return merged

def duration_seconds(intervals, start, end):
    return sum((b-a).total_seconds() for a,b in merge_intervals(intervals,start,end))

def percent(n, d):
    return round(100*n/d, 1) if d > 0 else None

def presence(seconds, duration):
    return percent(min(max(seconds, 0), duration), duration) if duration > 0 else None

def attended(seconds, duration):
    return duration > 0 and seconds >= min(300, duration)

def attendance_rate(flags):
    flags = list(flags)
    return None if any(x is None for x in flags) else percent(sum(flags), len(flags))

def coverage(eligible, visited):
    eligible = set(eligible)
    return percent(len(eligible & set(visited)), len(eligible))

def normalize(payload, start, end):
    """Full snapshot; duplicate sessions collapse, unknown users handled by importer."""
    if not isinstance(payload, dict) or payload.get('complete') is not True or not isinstance(payload.get('sessions'), list):
        raise ValueError('Incomplete statistics')
    ids = {}
    by_user = {}
    for row in payload['sessions']:
        key, user = row['id'], row['participant']
        if not isinstance(key,str) or not key or len(key)>120 or not isinstance(user,str) or not user:
            raise ValueError('Invalid identifier')
        a,b = timestamp(row['joined_at']),timestamp(row['left_at'])
        if b <= a: raise ValueError('Invalid session')
        value=(user,a,b)
        if key in ids and ids[key]!=value: raise ValueError('Conflicting duplicate')
        ids[key]=value
    for key,(user,a,b) in ids.items():
        by_user.setdefault(user,[]).append((key,a,b))
    return {u:{'sessions': rows,'seconds':duration_seconds([(a,b) for _,a,b in rows],start,end)} for u,rows in by_user.items()}
