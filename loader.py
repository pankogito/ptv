import csv

import cv2
import numpy as np
import processes


class FrameLoader:
    def __init__(self,name,skip=0):
        self.reader = cv2.VideoCapture(name)

        for _ in range(skip):
            self.reader.grab()

    def process(self,**_):
        ret,frame = self.reader.read()

        if ret:
            return frame
        return None

    def close(self):
        self.reader.release()

class CircleLoader(processes.Process):
    def __init__(self,name,header=False):
        self.reader = csv.reader(open(name))

        if header:
            next(self.reader)
        
        self.left = next(self.reader)

    def process(self,index,**_):
        if self.left is None:
            return None

        if int(self.left[0]) != index:
            return np.zeros(0)

        rows = [self.left[1:]]

        self.left = None

        for row in self.reader:
            if int(row[0]) != index:
                self.left = row
                break

            rows.append(row[1:])
        rows = np.array([[float(v) for v in r] for r in rows])
        return rows




PROCESS = {
    "loader":FrameLoader,
    "load circles":CircleLoader,
}

if __name__ == "__main__":
    import time

    start_time = time.time()

    loader = FrameLoader(input("Enter file name: "))

    index = 0

    while True:
        frame = loader.process()
        if frame is None:
            break
        index += 1

    loader.close()

    print("Total time:",time.time()-start_time)