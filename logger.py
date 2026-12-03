import csv
import datetime

import processes


class LogCircles(processes.Process):
    def __init__(self,name,header=False):
        self.writer = csv.writer(open(name,'w'))
        if header:
            self.writer.writerow(["time","x","y","radius"])

    def process(self,index,frame,**_):
        self.writer.writerows([[index]+list(row) for row in frame])
        return True


class LogCount(processes.Process):
    def __init__(self,name,time=None,fps=20,header=False):
        self.writer = csv.writer(open(name,'w'))

        if header:
            self.writer.writerow(["time","count"])

        self.fps = fps

        self.time = None
        if time is not None:
            self.time = datetime.datetime.fromisoformat(time)

    def process(self,index,frame,**_):
        count = int(frame.shape[0])
        time = index
        if self.time is not None:
            delta = datetime.timedelta(seconds=index/self.fps)
            time = datetime.datetime.isoformat(self.time+delta,sep=" ")

        self.writer.writerow([time,count])
        return True


PROCESS = {
    "log circles":LogCircles,
    "log count":LogCount,
}