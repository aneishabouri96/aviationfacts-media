# Part 3 clock mapping: placeholder VO time (s) -> Paris local time of day (s). Edit ANCHORS when the VO changes.
# mode 'jump': clock rolls quickly (0.6 s) to tod at vo_t, then runs in real time until the next anchor.
# mode 'sync': clock is interpolated linearly between this anchor and the next (used from 16:42:17 on).
def T(h,m,s): return h*3600+m*60+s
ANCHORS=[
 (0.0,   T(15,58,0), 'jump'),   # 3.1 start: script mark 15:58
 (61.4,  T(16,12,23),'jump'),   # 3.2 CVR starts
 (93.0,  T(16,14,0), 'jump'),   # V1/VR briefing
 (126.5, T(16,20,0), 'jump'),   # 3.3 load sheet
 (132.8, T(16,22,0), 'jump'),   # "structural limit"
 (143.1, T(16,25,0), 'jump'),   # engines running (script mark 16:25)
 (147.3, T(16,34,0), 'jump'),   # 3.4 taxi
 (167.4, T(16,37,0), 'jump'),   # 3.5 seven minutes
 (188.4, T(16,40,2), 'jump'),   # 3.6 line-up
 (206.6, T(16,41,0), 'jump'),   # brakes check (script mark 16:41)
 (214.6, T(16,42,17),'sync'),   # cleared for take-off -> seconds mode
 (220.5, T(16,42,31),'sync'),   # brakes released ("top")
 (233.1, T(16,43,3.7),'sync'),  # V1
 (241.9, T(16,43,10),'sync'),   # bang (3.8 slow motion starts)
 (265.1, T(16,43,13),'sync'),   # tower: flames behind you
 (291.1, T(16,43,22),'sync'),   # lift-off
 (297.5, T(16,43,24.8),'sync'), # shut down engine two
 (310.3, T(16,43,30),'sync'),
 (313.8, T(16,43,31),'sync'),
 (335.4, T(16,43,37),'sync'),
 (340.7, T(16,43,48),'sync'),
 (344.5, T(16,43,56),'sync'),
 (356.4, T(16,44,14),'sync'),
 (364.7, T(16,44,16),'sync'),
 (367.5, T(16,44,20),'sync'),
 (370.8, T(16,44,22),'sync'),
 (379.0, T(16,44,31.6),'sync'), # end of CVR -> T-0
 (390.0, T(16,44,31.6),'sync'),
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
