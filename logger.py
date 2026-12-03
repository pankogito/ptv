import csv
import processes

class LogCircles(processes.Process):
    def __init__(self,name):
        self.writer = csv.writer(open(name,'w'))
        self.index = 0

    def process(self,frame,**_):
        self.writer.writerows([[self.index]+list(row) for row in frame])
        self.index += 1
        return True

    def finalize(self,**kwargs):
        self.writer.close()

PROCESS = {
    "log circles":LogCircles,
}