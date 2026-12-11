# Part 3 clock mapping: placeholder VO v3 (stimme-teil3-george-platzhalter-v3.mp3) time (s) -> Paris local time of day (s). Edit ANCHORS when the VO changes.
# mode 'jump': clock rolls quickly (0.6 s) to tod at vo_t, then runs in real time until the next anchor.
# mode 'sync': clock is interpolated linearly between this anchor and the next (used from 16:42:17 on).
def T(h,m,s): return h*3600+m*60+s
ANCHORS=[
 (0.0,   T(15,58,0), 'jump'),   # 3.1 start: script mark 15:58
 (64.20,  T(16,12,23),'jump'),   # 3.2 CVR starts
 (95.80,  T(16,14,0), 'jump'),   # V1/VR briefing
 (129.30, T(16,20,0), 'jump'),   # 3.3 load sheet
 (135.60, T(16,22,0), 'jump'),   # "structural limit"
 (145.90, T(16,25,0), 'jump'),   # engines running (script mark 16:25)
 (150.10, T(16,34,0), 'jump'),   # 3.4 taxi
 (170.20, T(16,37,0), 'jump'),   # 3.5 seven minutes
 (191.20, T(16,40,2), 'jump'),   # 3.6 line-up
 (209.40, T(16,41,0), 'jump'),   # brakes check (script mark 16:41)
 (217.47,T(16,42,17),'sync'),   # cleared for take-off -> seconds mode (VO v2 from here)
 (223.33,T(16,42,31),'sync'),   # brakes released
 (232.45,T(16,42,54.6),'sync'),
 (234.59,T(16,43,3.7),'sync'),  # V1
 (240.92,T(16,43,10),'sync'),   # bang
 (258.59,T(16,43,13),'sync'),   # tower: flames
 (284.46,T(16,43,22),'sync'),   # lift-off
 (290.74,T(16,43,24.8),'sync'), # shut down engine two
 (303.49,T(16,43,30),'sync'),
 (307.17,T(16,43,31),'sync'),
 (328.79,T(16,43,37),'sync'),
 (333.86,T(16,43,48),'sync'),
 (337.62,T(16,43,56.7),'sync'),
 (349.67,T(16,44,14.6),'sync'),
 (357.51,T(16,44,16),'sync'),
 (360.57,T(16,44,20),'sync'),
 (364.13,T(16,44,22.8),'sync'),
 (369.10, T(16,44,31.6),'sync'), # end of CVR -> T-0
 (382.80, T(16,44,31.6),'sync'),
]
def tod(v):
    if v<=ANCHORS[0][0]: return ANCHORS[0][1]
    for i in range(len(ANCHORS)-1):
        a,b=ANCHORS[i],ANCHORS[i+1]
        if a[0]<=v<b[0]:
            if a[2]=='sync': return a[1]+(b[1]-a[1])*(v-a[0])/(b[0]-a[0])
            run=a[1]+(v-a[0])
            # roll into this anchor from previous value during first 0.6 s
            if i>0 and v-a[0]<0.6:
                prev=ANCHORS[i-1]; pv=tod(a[0]-1e-3)
                u=(v-a[0])/0.6; u=u*u*(3-2*u); return pv+(a[1]-pv)*u
            return run
    return ANCHORS[-1][1]
