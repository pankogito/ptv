import numpy as np
from dulwich import file

import processes

class FilterCircleByLine(processes.Process):
    def __init__(self,a,b):
        self.a = np.array(a)
        self.delta = np.array(b)-self.a

    def process(self,frame,**_):
        if frame.shape[0] == 0:
            return frame
        print("filter clockwise")
        print(frame)
        test_delta = frame[:,:2] - self.a

        test = self.delta[0]*test_delta[:,1] - self.delta[1]*test_delta[:,0]

        result = []
        for i,t in enumerate(test):
            if t>=0:
                result.append(frame[i])

        result = np.array(result)
        print(result)
        print()
        return result


PROCESS = {
    "filter clockwise":FilterCircleByLine
}