import numpy as np
import math
from typing import List, Dict

def extract_features_from_session(events: List[Dict]) -> Dict:
    # events: list of event dicts collected for one session in chronological order
    keystrokes = [e for e in events if e['event_type']=='keystroke']
    mousemoves = [e for e in events if e['event_type']=='mousemove']
    clicks = [e for e in events if e['event_type']=='click']
    features = {}
    # counts
    features['num_keystrokes'] = len(keystrokes)
    features['num_mousemoves'] = len(mousemoves)
    features['num_clicks'] = len(clicks)
    # inter-key intervals (IKI)
    ikis = []
    last_ts = None
    for k in keystrokes:
        ts = k['timestamp']
        if last_ts is not None:
            ikis.append(ts - last_ts)
        last_ts = ts
    if len(ikis)>0:
        features['iki_mean'] = float(np.mean(ikis))
        features['iki_std'] = float(np.std(ikis))
        features['iki_median'] = float(np.median(ikis))
    else:
        features['iki_mean'] = features['iki_std'] = features['iki_median'] = -1.0
    # paste events detection
    paste_events = [k for k in keystrokes if k.get('payload',{}).get('isPaste')]
    features['paste_count'] = len(paste_events)
    # mouse path smoothness
    if len(mousemoves) >= 2:
        dists = []
        for i in range(1, len(mousemoves)):
            x1,y1 = mousemoves[i-1]['payload']['x'], mousemoves[i-1]['payload']['y']
            x2,y2 = mousemoves[i]['payload']['x'], mousemoves[i]['payload']['y']
            dists.append(math.hypot(x2-x1, y2-y1))
        features['mouse_move_mean_step'] = float(np.mean(dists))
        features['mouse_move_std_step'] = float(np.std(dists))
    else:
        features['mouse_move_mean_step'] = -1.0
        features['mouse_move_std_step'] = -1.0
    # session duration
    if len(events)>0:
        features['session_duration'] = events[-1]['timestamp'] - events[0]['timestamp']
    else:
        features['session_duration'] = 0.0
    return features
