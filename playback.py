"""Timestamp-based playback of recorded numerical samples, no invented frames."""
import bisect
import math
class Playback:
    def __init__(self,times):
        self.times=tuple(float(x) for x in times)
        if not self.times or not all(map(math.isfinite,self.times)) or any(b<=a for a,b in zip(self.times,self.times[1:])):
            raise ValueError('Invalid playback timestamps')
        self.index=0;self.started=None;self.speed=0.1;self.origin=self.times[0]
    def seek(self,index):
        self.index=max(0,min(len(self.times)-1,int(index)));self.started=None
        return self.index
    def play(self,now,speed):
        if not math.isfinite(speed) or speed<=0:raise ValueError('Invalid playback speed')
        if self.index==len(self.times)-1:self.index=0
        self.origin=self.times[self.index];self.started=float(now);self.speed=speed
        return self.index
    def tick(self,now):
        if self.started is None:return self.index
        target=self.origin+max(0,float(now)-self.started)*self.speed
        self.index=min(len(self.times)-1,bisect.bisect_right(self.times,target)-1)
        if self.index==len(self.times)-1:self.started=None
        return self.index
    def pause(self):
        self.started=None
